# letta-code — Toolset source

Complete copies of the selected upstream source files, including prompt templates and tool registration code. These are source archives, not assembled system messages or captured API tool schemas. No CLI or model request was executed.

Source tool declarations and registration code; enabled runtime tool schemas are not inferred.

## src/tools/impl/bash.ts

Source: https://github.com/letta-ai/letta-code/blob/a298489ba9cec144b551fbffd3d75b3791bd1db6/src/tools/impl/bash.ts

SHA-256: `2d7191d64d5cb1b812c9b088d18eb2c3c2fae246664f70509377c53b7bc2acc3`

```
import { rmSync } from "node:fs";
import { INTERRUPTED_BY_USER } from "@/constants";
import {
  consumeWorkingDirectoryRecovery,
  getCurrentWorkingDirectory,
} from "@/runtime-context";
import { resolveForegroundYieldMs } from "@/tools/foreground-yield";
import {
  captureSecretRedactions,
  createSecretStreamScrubber,
  scrubSecretsFromString,
} from "@/tools/secret-substitution";
import {
  addToMessageQueue,
  isQueueBridgeConnected,
} from "@/utils/message-queue-bridge.js";
import {
  formatTaskNotification,
  resolveNotificationScope,
} from "@/utils/task-notifications.js";
import { noteExpectedWorktreeForLauncher } from "@/websocket/listener/worktree-ownership";
import {
  commandRunsForegroundSleep,
  FOREGROUND_SLEEP_BLOCKED_MESSAGE,
} from "./foreground-sleep.js";
import {
  appendBackgroundProcessOutput,
  appendToOutputFile,
  assertBackgroundProcessCapacity,
  type BackgroundProcess,
  backgroundProcesses,
  createBackgroundOutputFile,
  getNextBashId,
  notifyBackgroundProcessStateChanged,
  scheduleBackgroundProcessCleanup,
  scrubCompletedBackgroundOutput,
} from "./process_manager.js";
import {
  findSelfMatchingPgrepPattern,
  selfMatchingPgrepMessage,
} from "./self-matching-pgrep.js";
import { getShellEnv } from "./shell-env.js";
import {
  buildShellLaunchers,
  selectAvailableShellLauncher,
  withStrictShellPrelude,
} from "./shell-launchers.js";
import {
  FORCE_KILL_GRACE_MS,
  type ShellExecutionError,
  spawnWithLauncher,
  startShellProcess,
} from "./shell-runner.js";
import { applyShellSandbox } from "./shell-sandbox.js";
import { startTaskHeartbeat } from "./task-heartbeat";
import { LIMITS, truncateByChars } from "./truncation.js";
import { validateRequiredParams } from "./validation.js";
import { assertSafeWindowsCommand } from "./windows-command-safety.js";

let cachedWorkingLauncher: string[] | null = null;

const NON_YIELDING_DEFAULT_TIMEOUT_MS = 120_000;
const MAX_FOREGROUND_TIMEOUT_MS = 600_000;

type ShellProcessStarter = typeof startShellProcess;
let shellProcessStarter: ShellProcessStarter = startShellProcess;

export function __setShellProcessStarterForTests(
  starter: ShellProcessStarter | null,
): void {
  shellProcessStarter = starter ?? startShellProcess;
}

function rebuildCachedLauncher(
  command: string,
  secretEnv?: Record<string, string>,
): string[] | null {
  if (!cachedWorkingLauncher) return null;
  const cachedExecutable = cachedWorkingLauncher[0]?.toLowerCase();
  if (!cachedExecutable) return null;

  const launchers = buildShellLaunchers(command, {
    powershellEnvAliases: secretEnv ? Object.keys(secretEnv) : undefined,
  });
  return (
    launchers.find(
      (launcher) => launcher[0]?.toLowerCase() === cachedExecutable,
    ) ?? null
  );
}

export async function getBackgroundLauncher(
  command: string,
  env: NodeJS.ProcessEnv,
  secretEnv?: Record<string, string>,
): Promise<string[]> {
  const launchers = buildShellLaunchers(command, {
    env,
    powershellEnvAliases: secretEnv ? Object.keys(secretEnv) : undefined,
  });
  return (await selectAvailableShellLauncher(launchers, env)) || [];
}

export async function spawnCommand(
  command: string,
  options: {
    cwd: string;
    env: NodeJS.ProcessEnv;
    timeout: number;
    signal?: AbortSignal;
    onOutput?: (chunk: string, stream: "stdout" | "stderr") => void;
    secretEnv?: Record<string, string>;
  },
): Promise<{ stdout: string; stderr: string; exitCode: number | null }> {
  assertSafeWindowsCommand(command, {
    cwd: options.cwd,
    env: options.secretEnv
      ? { ...options.env, ...options.secretEnv }
      : options.env,
  });
  const env = options.secretEnv
    ? { ...options.env, ...options.secretEnv }
    : options.env;
  const commandToRun = withStrictShellPrelude(command, env);

  if (process.platform !== "win32") {
    const executable = process.platform === "darwin" ? "/bin/zsh" : "bash";
    const innerLauncher = [executable, "-c", commandToRun];
    const sandboxed = await applyShellSandbox(innerLauncher, options.cwd, env);
    if (sandboxed.backend) {
      noteExpectedWorktreeForLauncher(innerLauncher, options.cwd);
    }
    return spawnWithLauncher(sandboxed.launcher, {
      cwd: options.cwd,
      env: sandboxed.env,
      timeoutMs: options.timeout,
      sourceCommand: command,
      signal: options.signal,
      onOutput: options.onOutput,
    });
  }

  if (cachedWorkingLauncher) {
    const newLauncher = rebuildCachedLauncher(commandToRun, options.secretEnv);
    if (newLauncher) {
      try {
        const result = await spawnWithLauncher(newLauncher, {
          cwd: options.cwd,
          env,
          timeoutMs: options.timeout,
          sourceCommand: command,
          signal: options.signal,
          onOutput: options.onOutput,
        });
        return result;
      } catch (error) {
        const err = error as ShellExecutionError;
        if (err.code !== "ENOENT" || err.reason === "cwd_missing") {
          throw error;
        }
        cachedWorkingLauncher = null;
      }
    }
  }

  const launchers = buildShellLaunchers(commandToRun, {
    powershellEnvAliases: options.secretEnv
      ? Object.keys(options.secretEnv)
      : undefined,
  });
  if (launchers.length === 0) {
    throw new Error("No shell launchers available");
  }

  const tried: string[] = [];
  let lastError: Error | null = null;

  for (const launcher of launchers) {
    try {
      const result = await spawnWithLauncher(launcher, {
        cwd: options.cwd,
        env,
        timeoutMs: options.timeout,
        sourceCommand: command,
        signal: options.signal,
        onOutput: options.onOutput,
      });
      cachedWorkingLauncher = launcher;
      return result;
    } catch (error) {
      const err = error as ShellExecutionError;
      if (err.code === "ENOENT" && err.reason !== "cwd_missing") {
        tried.push(launcher[0] || "unknown");
        lastError = err;
        continue;
      }
      throw error;
    }
  }

  const suffix = tried.filter(Boolean).join(", ");
  const reason = lastError?.message || "Shell unavailable";
  throw new Error(suffix ? `${reason} (tried: ${suffix})` : reason);
}

const NOTIFICATION_TAIL_LINES = 50;

function formatStreamTail(
  label: "stdout" | "stderr",
  retainedLines: string[],
  totalLines: number,
): string | undefined {
  if (retainedLines.length === 0) {
    return undefined;
  }
  const tail = retainedLines.slice(-NOTIFICATION_TAIL_LINES);
  const header =
    tail.length < totalLines
      ? `[${label} - last ${tail.length} of ${totalLines} lines]`
      : `[${label}]`;
  return `${header}\n${tail.join("\n")}`;
}

function formatBackgroundOutputTail(bgProcess: BackgroundProcess): string {
  const sections = [
    formatStreamTail(
      "stdout",
      bgProcess.stdout ?? [],
      bgProcess.totalStdoutLines ?? bgProcess.stdout?.length ?? 0,
    ),
    formatStreamTail(
      "stderr",
      bgProcess.stderr ?? [],
      bgProcess.totalStderrLines ?? bgProcess.stderr?.length ?? 0,
    ),
  ].filter(Boolean);

  return sections.length > 0 ? sections.join("\n\n") : "(no output)";
}

function notifyBackgroundCompletion(params: {
  bashId: string;
  description?: string;
  outputFile: string;
  bgProcess: BackgroundProcess;
  scope: ReturnType<typeof resolveNotificationScope>;
  status: "completed" | "failed";
  detail: string;
}): void {
  const { bashId, description, outputFile, bgProcess, scope, status, detail } =
    params;
  if (bgProcess.completionNotificationSuppressed) {
    return;
  }

  const label = description?.trim() || bgProcess.command;
  const durationMs = bgProcess.startTime
    ? Math.max(0, Date.now() - bgProcess.startTime.getTime())
    : undefined;

  const { content: result } = truncateByChars(
    scrubSecretsFromString(
      [`$ ${bgProcess.command}`, detail, formatBackgroundOutputTail(bgProcess)]
        .filter(Boolean)
        .join("\n\n"),
      bgProcess.secrets ?? {},
    ),
    LIMITS.BASH_NOTIFICATION_CHARS,
    "Bash",
    { useMiddleTruncation: true },
  );

  addToMessageQueue({
    kind: "task_notification",
    text: formatTaskNotification({
      taskId: bashId,
      status,
      summary: `Background command "${label}" ${status}`,
      result,
      outputFile,
      usage: durationMs === undefined ? undefined : { durationMs },
    }),
    ...scope,
  });
}

interface BashArgs {
  command: string;
  timeout?: number;
  description?: string;
  run_in_background?: boolean;
  signal?: AbortSignal;
  onOutput?: (chunk: string, stream: "stdout" | "stderr") => void;
  secretEnv?: Record<string, string>;
  variableEnv?: Record<string, string>;
  parentScope?: { agentId: string; conversationId: string };
  foregroundYieldMs?: number;
}

interface BashResult {
  content: Array<{
    type: string;
    text: string;
  }>;
  status: "success" | "error";
}

export async function bash(args: BashArgs): Promise<BashResult> {
  validateRequiredParams(args, ["command"], "Bash");
  const {
    command,
    timeout,
    description,
    run_in_background = false,
    signal,
    onOutput,
    secretEnv: invocationSecrets,
    parentScope,
    foregroundYieldMs = resolveForegroundYieldMs(),
  } = args;
  const secretEnv = { ...args.variableEnv, ...invocationSecrets };
  const userCwd = getCurrentWorkingDirectory();
  const bgEnv = { ...(await getShellEnv(signal, userCwd)), ...secretEnv };
  assertSafeWindowsCommand(command, {
    cwd: userCwd,
    env: bgEnv,
  });
  const redactions = captureSecretRedactions(
    parentScope?.agentId,
    invocationSecrets ?? {},
  );
  const sanitizeOutput = (text: string) =>
    scrubSecretsFromString(text, redactions);
  const streamScrubbers = {
    stdout: createSecretStreamScrubber(redactions),
    stderr: createSecretStreamScrubber(redactions),
  };

  if (command === "/bg") {
    const processes = Array.from(backgroundProcesses.entries());
    if (processes.length === 0) {
      return {
        content: [{ type: "text", text: "(no content)" }],
        status: "success",
      };
    }
    let output = "";
    for (const [id, proc] of processes) {
      const runtime = proc.startTime
        ? `${Math.floor((Date.now() - proc.startTime.getTime()) / 1000)}s`
        : "unknown";
      output += `${id}: ${proc.command} (${proc.status}, runtime: ${runtime})\n`;
    }
    return {
      content: [{ type: "text", text: output.trim() }],
      status: "success",
    };
  }

  if (!run_in_background && commandRunsForegroundSleep(command)) {
    return {
      content: [{ type: "text", text: FOREGROUND_SLEEP_BLOCKED_MESSAGE }],
      status: "error",
    };
  }

  const selfMatchingPattern = findSelfMatchingPgrepPattern(command);
  if (selfMatchingPattern !== null) {
    return {
      content: [
        { type: "text", text: selfMatchingPgrepMessage(selfMatchingPattern) },
      ],
      status: "error",
    };
  }

  const recoveredFrom = consumeWorkingDirectoryRecovery();
  const recoveryNote = recoveredFrom
    ? `Note: working directory ${recoveredFrom} no longer exists; running in ${userCwd} instead.\n`
    : "";

  const bashId = getNextBashId();
  const launcher = await getBackgroundLauncher(command, bgEnv, secretEnv);
  const [executable] = launcher;
  if (!executable) {
    return {
      content: [{ type: "text", text: "No shell available" }],
      status: "error",
    };
  }
  noteExpectedWorktreeForLauncher(launcher, userCwd);
  const sandboxed = await applyShellSandbox(launcher, userCwd, bgEnv);
  signal?.throwIfAborted();
  try {
    assertBackgroundProcessCapacity(parentScope);
  } catch (error) {
    return {
      content: [
        {
          type: "text",
          text: error instanceof Error ? error.message : String(error),
        },
      ],
      status: "error",
    };
  }

  const outputFile = createBackgroundOutputFile(bashId);
  let bgProcess: BackgroundProcess;
  let outputWriteFailed = false;
  const foregroundOutput = { stdout: "", stderr: "" };
  const canYield = !run_in_background && isQueueBridgeConnected();
  const effectiveTimeout = run_in_background
    ? timeout !== undefined && timeout > 0
      ? timeout
      : 0
    : timeout !== undefined
      ? Math.min(Math.max(timeout, 1), MAX_FOREGROUND_TIMEOUT_MS)
      : canYield
        ? 0
        : NON_YIELDING_DEFAULT_TIMEOUT_MS;
  const runningProcess = shellProcessStarter(sandboxed.launcher, {
    cwd: userCwd,
    env: sandboxed.env,
    timeoutMs: effectiveTimeout,
    sourceCommand: command,
    signal: run_in_background ? undefined : signal,
    waitForProcessGroupOnClose: !run_in_background,
    captureOutput: false,
    onOutput(text, stream) {
      const sanitizedText = streamScrubbers[stream].push(text);
      if (!run_in_background) {
        foregroundOutput[stream] += text;
        onOutput?.(text, stream);
      }
      if (!sanitizedText) return;
      appendBackgroundProcessOutput(bgProcess, stream, sanitizedText);
      const wrote = appendToOutputFile(
        outputFile,
        stream === "stderr" ? `[stderr] ${sanitizedText}` : sanitizedText,
      );
      if (!wrote && bgProcess.status === "running") {
        outputWriteFailed = true;
        appendBackgroundProcessOutput(
          bgProcess,
          "stderr",
          "[output file write failed; output may be incomplete]",
        );
        bgProcess.status = "failed";
        try {
          runningProcess.process.kill("SIGTERM");
        } catch {}
      }
    },
  });
  const startTime = new Date();
  bgProcess = {
    process: runningProcess.process,
    completion: runningProcess.completion,
    terminate: runningProcess.terminate,
    foregroundBash: !run_in_background,
    command,
    stdout: [],
    stderr: [],
    status: "running",
    exitCode: null,
    startTime,
    outputFile,
    totalStdoutLines: 0,
    totalStderrLines: 0,
    runtimeScope: parentScope,
    secrets: redactions,
  };
  backgroundProcesses.set(bashId, bgProcess);

  const notificationScope = resolveNotificationScope(parentScope);
  const flushStreamScrubbers = () => {
    for (const stream of ["stdout", "stderr"] as const) {
      const rest = streamScrubbers[stream].flush();
      if (!rest) continue;
      appendBackgroundProcessOutput(bgProcess, stream, rest);
      appendToOutputFile(
        outputFile,
        stream === "stderr" ? `[stderr] ${rest}` : rest,
      );
    }
  };
  const settled = runningProcess.completion.then(
    ({ exitCode }) => {
      flushStreamScrubbers();
      bgProcess.status =
        exitCode === 0 && !outputWriteFailed ? "completed" : "failed";
      bgProcess.exitCode = exitCode;
      appendToOutputFile(outputFile, `\n[exit code: ${exitCode}]\n`);
      scrubCompletedBackgroundOutput(bgProcess);
      return {
        status:
          exitCode === 0 && !outputWriteFailed
            ? ("completed" as const)
            : ("failed" as const),
        detail: outputWriteFailed
          ? "Output file write failed; output may be incomplete"
          : exitCode === null
            ? "Terminated by signal before exiting"
            : `Exit code: ${exitCode}`,
        exitCode,
      };
    },
    (error: unknown) => {
      flushStreamScrubbers();
      const err = error as Error & { killed?: boolean };
      const message = sanitizeOutput(
        err.killed
          ? `Command timed out after ${effectiveTimeout}ms`
          : err.message,
      );
      bgProcess.status = "failed";
      appendBackgroundProcessOutput(bgProcess, "stderr", message);
      appendToOutputFile(
        outputFile,
        err.killed
          ? `\n[timeout after ${effectiveTimeout}ms]\n`
          : `\n[error] ${message}\n`,
      );
      scrubCompletedBackgroundOutput(bgProcess);
      return {
        status: "failed" as const,
        detail: err.killed ? message : `Error: ${message}`,
        error: err,
      };
    },
  );

  const notifyWhenSettled = () => {
    const startedAt = startTime.getTime();
    const cancel = startTaskHeartbeat(startedAt, (now) => {
      if (
        bgProcess.status !== "running" ||
        bgProcess.completionNotificationSuppressed
      ) {
        stopProgress();
        return;
      }
      const durationMs = now - startedAt;
      const tail = [bgProcess.stdout, bgProcess.stderr]
        .map((lines) => lines?.slice(-3).join("\n").slice(-300))
        .filter(Boolean)
        .join("\n");
      addToMessageQueue({
        kind: "task_notification",
        text: formatTaskNotification({
          taskId: bashId,
          status: "running",
          summary: `Background command still running (${Math.floor(durationMs / 1000)}s elapsed)`,
          result: tail,
          outputFile,
          usage: { durationMs },
        }),
        ...notificationScope,
      });
    });
    function stopProgress() {
      cancel();
      signal?.removeEventListener("abort", stopProgress);
      bgProcess.stopProgress = undefined;
    }
    bgProcess.stopProgress = stopProgress;
    if (signal?.aborted) stopProgress();
    else signal?.addEventListener("abort", stopProgress, { once: true });
    void settled.then(({ status, detail }) => {
      stopProgress();
      notifyBackgroundCompletion({
        bashId,
        description,
        outputFile,
        bgProcess,
        scope: notificationScope,
        status,
        detail,
      });
      if (bgProcess.completionNotificationSuppressed) {
        notifyBackgroundProcessStateChanged(bgProcess.runtimeScope);
      } else {
        queueMicrotask(() =>
          notifyBackgroundProcessStateChanged(bgProcess.runtimeScope),
        );
      }
      scheduleBackgroundProcessCleanup(bashId);
    });
  };

  if (!run_in_background) {
    const settledOutcome = settled.then((result) => ({
      type: "settled" as const,
      result,
    }));
    const outcome = canYield
      ? await Promise.race([
          settledOutcome,
          new Promise<{ type: "yield" }>((resolve) => {
            const timer = setTimeout(
              () => resolve({ type: "yield" }),
              Math.max(0, foregroundYieldMs),
            );
            if (
              typeof timer === "object" &&
              timer !== null &&
              "unref" in timer
            ) {
              timer.unref();
            }
          }),
        ])
      : await settledOutcome;

    if (outcome.type === "settled") {
      backgroundProcesses.delete(bashId);
      rmSync(outputFile, { force: true });
      const { result } = outcome;
      const output = [foregroundOutput.stdout, foregroundOutput.stderr]
        .filter(Boolean)
        .join("\n");
      const failed = result.status === "failed";
      const { content: truncatedOutput } = truncateByChars(
        output || "(Command completed with no output)",
        failed ? LIMITS.BASH_FAILURE_OUTPUT_CHARS : LIMITS.BASH_OUTPUT_CHARS,
        "Bash",
        {
          workingDirectory: userCwd,
          secrets: redactions,
          ...(failed
            ? { useMiddleTruncation: true }
            : { previewChars: LIMITS.OVERFLOW_PREVIEW_CHARS }),
        },
      );
      if (failed) {
        const isAbort =
          signal?.aborted ||
          ("error" in result &&
            (result.error.name === "AbortError" ||
              (result.error as NodeJS.ErrnoException).code === "ABORT_ERR"));
        return {
          content: [
            {
              type: "text",
              text: isAbort
                ? INTERRUPTED_BY_USER
                : `${recoveryNote}${result.detail}\n${truncatedOutput}`,
            },
          ],
          status: "error",
        };
      }
      return {
        content: [{ type: "text", text: `${recoveryNote}${truncatedOutput}` }],
        status: "success",
      };
    }

    bgProcess.foregroundBash = false;
    notifyWhenSettled();
    return {
      content: [
        {
          type: "text",
          text: `${recoveryNote}Command is still running with task ID: ${bashId}\nOutput file: ${outputFile}\nYou will be notified when it completes. Do not poll unless you need intermediate output.`,
        },
      ],
      status: "success",
    };
  }

  notifyWhenSettled();
  return {
    content: [
      {
        type: "text",
        text: `${recoveryNote}Command running in background with ID: ${bashId}\nOutput file: ${outputFile}`,
      },
    ],
    status: "success",
  };
}

export async function waitForForegroundBashCleanup(): Promise<void> {
  const active = [...backgroundProcesses.values()].filter(
    (entry) => entry.foregroundBash,
  );
  if (active.length === 0) return;
  for (const entry of active) entry.terminate?.();
  let timer: ReturnType<typeof setTimeout> | undefined;
  try {
    await Promise.race([
      Promise.allSettled(active.map((entry) => entry.completion)),
      new Promise<void>((resolve) => {
        timer = setTimeout(resolve, FORCE_KILL_GRACE_MS + 250);
      }),
    ]);
  } finally {
    clearTimeout(timer);
  }
}

```

## src/tools/impl/code-mode.ts

Source: https://github.com/letta-ai/letta-code/blob/a298489ba9cec144b551fbffd3d75b3791bd1db6/src/tools/impl/code-mode.ts

SHA-256: `d458ab64ec586c21717fa09c2d19ca3cf8f84e9929732fe359522615ba9a20b7`

```
import { rmSync } from "node:fs";
import { INTERRUPTED_BY_USER } from "@/constants";
import { getRuntimeContext } from "@/runtime-context";
import { resolveForegroundYieldMs } from "@/tools/foreground-yield";
import {
  createScriptToolScope,
  resolveScriptParentAgentId,
} from "@/tools/script-tool-scope";
import {
  captureSecretRedactions,
  scrubSecretsFromString,
} from "@/tools/secret-substitution";
import { retainToolContext } from "@/tools/tool-context-retention";
import { formatWorkflowDuration } from "@/tools/workflow/format-stats";
import { executeToolScript } from "@/tools/workflow/workflow-engine";
import {
  addToMessageQueue,
  isQueueBridgeConnected,
} from "@/utils/message-queue-bridge";
import {
  formatTaskNotification,
  resolveNotificationScope,
} from "@/utils/task-notifications";
import {
  boundedOutput,
  codeModeCells,
  codeModeScope,
  MAX_OUTPUT_CHARS,
  observeScript,
  type ScriptOutcome,
} from "./code-mode-wait";
import {
  appendToOutputFile,
  assertBackgroundProcessCapacity,
  type BackgroundProcess,
  backgroundProcesses,
  createBackgroundOutputFile,
  getNextCodeModeId,
  notifyBackgroundProcessStateChanged,
  scheduleBackgroundProcessCleanup,
} from "./process_manager.js";

interface CodeModeArgs {
  code: string;
  args?: unknown;
  yield_time_ms?: number;
  max_output_chars?: number;
  run_in_background?: boolean;
  signal?: AbortSignal;
  parentScope?: { agentId: string; conversationId: string };
  foregroundYieldMs?: number;
}

const MAX_SESSIONS = 64;
const sessions = new Map<string, ReturnType<typeof createSession>>();

function createSession() {
  const values = new Map<string, string>();
  return {
    store(key: string, value: unknown) {
      const json = JSON.stringify(value);
      if (
        typeof key !== "string" ||
        json === undefined ||
        json.length + key.length > 65536 ||
        (!values.has(key) && values.size >= 64)
      ) {
        throw new Error(
          "store requires a string key and JSON data within the session limit (64 entries, 64 KiB each).",
        );
      }
      values.set(key, json);
    },
    load(key: string) {
      const json = values.get(key);
      return json === undefined ? undefined : JSON.parse(json);
    },
  };
}

function sessionFor(key?: string) {
  if (!key) return createSession();
  const session = sessions.get(key) ?? createSession();
  sessions.delete(key);
  sessions.set(key, session);
  if (sessions.size > MAX_SESSIONS) {
    const oldest = sessions.keys().next();
    if (!oldest.done) sessions.delete(oldest.value);
  }
  return session;
}

export async function code_mode(
  input: string,
): Promise<{ content: string; status: string }>;
export async function code_mode(
  input: CodeModeArgs,
): Promise<{ content: string; status: string }>;
export async function code_mode(input: CodeModeArgs | string) {
  const args = typeof input === "string" ? { code: input } : input;
  const {
    run_in_background = false,
    signal,
    foregroundYieldMs = args.yield_time_ms ?? resolveForegroundYieldMs(),
  } = args;
  if (typeof args.code !== "string" || !args.code.trim()) {
    return {
      content: "Provide a non-empty JavaScript function body in code.",
      status: "error",
    };
  }
  const controller = new AbortController();
  const forwardAbort = () => controller.abort(signal?.reason);
  if (!run_in_background) {
    if (signal?.aborted) forwardAbort();
    else signal?.addEventListener("abort", forwardAbort, { once: true });
  }
  const approvals = new Set<Promise<unknown>>();
  const requestApproval = getRuntimeContext()?.requestScriptApproval;
  let scope: Awaited<ReturnType<typeof createScriptToolScope>>;
  try {
    assertBackgroundProcessCapacity(args.parentScope);
    scope = await createScriptToolScope(
      await resolveScriptParentAgentId(args),
      controller.signal,
      {
        parentScope: args.parentScope,
        disableAutoBackground: true,
        requestApproval:
          requestApproval &&
          (async (request) => {
            const pending = requestApproval(request);
            approvals.add(pending);
            try {
              return await pending;
            } finally {
              approvals.delete(pending);
            }
          }),
      },
    );
  } catch (error) {
    signal?.removeEventListener("abort", forwardAbort);
    return {
      content: controller.signal.aborted
        ? INTERRUPTED_BY_USER
        : error instanceof Error
          ? error.message
          : String(error),
      status: "error",
    };
  }

  const taskId = getNextCodeModeId();
  const outputFile = createBackgroundOutputFile(taskId);
  const firstLine = args.code.trim().split("\n")[0] ?? "";
  const processState: BackgroundProcess = {
    kind: "tool",
    process: {
      kill() {
        controller.abort(new Error("CodeMode stopped via TaskStop"));
      },
    },
    command: `CodeMode: ${firstLine.slice(0, 80)}`,
    status: "running",
    exitCode: null,
    startTime: new Date(),
    outputFile,
    runtimeScope: args.parentScope,
  };
  backgroundProcesses.set(taskId, processState);
  const notificationScope = resolveNotificationScope(args.parentScope);

  const scopeKey = codeModeScope();
  const redactions = captureSecretRedactions(
    getRuntimeContext()?.agentId ?? undefined,
  );
  const scrub = (value: string) => scrubSecretsFromString(value, redactions);
  const output: string[] = [];
  let outputSize = 0;
  let logs = "";
  const settled: Promise<ScriptOutcome> = executeToolScript({
    ...scope,
    script: args.code,
    globals: sessionFor(scopeKey),
    args: args.args,
    signal: controller.signal,
    onProgress: (event) => {
      if (event.kind !== "log") return;
      const message = scrub(event.message);
      if (outputSize < MAX_OUTPUT_CHARS) {
        const part = boundedOutput(message, MAX_OUTPUT_CHARS - outputSize);
        output.push(part);
        outputSize += part.length + 1;
      }
      logs = `${logs}${message.slice(-MAX_OUTPUT_CHARS)}\n`.slice(
        -MAX_OUTPUT_CHARS,
      );
      appendToOutputFile(outputFile, `${message}\n`);
    },
  })
    .finally(retainToolContext(getRuntimeContext()?.toolContextId))
    .then((result): ScriptOutcome => {
      try {
        return { ok: true, text: scrub(JSON.stringify({ result, output })) };
      } catch (error) {
        return {
          ok: false,
          error: `Script result is not JSON-serializable: ${String(error)}`,
        };
      }
    })
    .catch(
      (error: unknown): ScriptOutcome => ({
        ok: false,
        error: controller.signal.aborted
          ? "CodeMode script stopped."
          : error instanceof Error
            ? error.message
            : String(error),
      }),
    )
    .then((outcome) => {
      processState.status = outcome.ok ? "completed" : "failed";
      processState.exitCode = outcome.ok ? 0 : 1;
      appendToOutputFile(
        outputFile,
        outcome.ok
          ? `\n[result]\n${outcome.text}\n`
          : `\n[error] ${scrub(outcome.error)}\n`,
      );
      return outcome.ok
        ? { ok: true as const, text: boundedOutput(outcome.text) }
        : { ok: false as const, error: boundedOutput(scrub(outcome.error)) };
    })
    .finally(() => scope.cleanup());

  processState.completion = settled;
  const notifyWhenSettled = () => {
    if (scopeKey)
      codeModeCells.set(processState, {
        scope: scopeKey,
        completed: settled,
        takeLogs() {
          const chunk = logs;
          logs = "";
          return chunk;
        },
      });
    notifyBackgroundProcessStateChanged(notificationScope);
    void settled.then((outcome) => {
      notifyBackgroundProcessStateChanged(notificationScope);
      scheduleBackgroundProcessCleanup(taskId);
      if (processState.completionNotificationSuppressed) return;
      const status = outcome.ok ? "completed" : "failed";
      const durationMs = Date.now() - (processState.startTime?.getTime() ?? 0);
      addToMessageQueue({
        kind: "task_notification",
        text: formatTaskNotification({
          taskId,
          status,
          summary: `CodeMode script ${status} after ${formatWorkflowDuration(durationMs)}`,
          result: boundedOutput(
            outcome.ok ? outcome.text : `CodeMode failed: ${outcome.error}`,
            args.max_output_chars,
          ),
          outputFile,
          usage: { durationMs },
        }),
        ...notificationScope,
      });
    });
  };

  if (!run_in_background) {
    let first =
      isQueueBridgeConnected() || args.yield_time_ms !== undefined
        ? await observeScript(settled, foregroundYieldMs)
        : await settled;
    while (first === "yield" && approvals.size) {
      await Promise.allSettled([...approvals]);
      first = await observeScript(settled, foregroundYieldMs);
    }
    signal?.removeEventListener("abort", forwardAbort);
    if (first !== "yield") {
      backgroundProcesses.delete(taskId);
      rmSync(outputFile, { force: true });
      if (first.ok)
        return {
          content: boundedOutput(first.text, args.max_output_chars),
          status: "success",
        };
      return {
        content: signal?.aborted
          ? INTERRUPTED_BY_USER
          : boundedOutput(first.error, args.max_output_chars),
        status: "error",
      };
    }
    notifyWhenSettled();
    return {
      content: `CodeMode script is still running with task ID: ${taskId}\nOutput file: ${outputFile}\nUse CodeModeWait to collect output or terminate the task.`,
      status: "success",
    };
  }

  notifyWhenSettled();
  return {
    content: `CodeMode script running in background with ID: ${taskId}\nOutput file: ${outputFile}`,
    status: "success",
  };
}

```

## src/tools/impl/truncation.ts

Source: https://github.com/letta-ai/letta-code/blob/a298489ba9cec144b551fbffd3d75b3791bd1db6/src/tools/impl/truncation.ts

SHA-256: `b31cb78b2d49d3288165e9af9fb21d1ccc715cb5a35d5cc2d6503e961b397894`

```
import { debugLog } from "@/utils/debug.js";
import { OVERFLOW_CONFIG, writeOverflowFile } from "./overflow.js";

export const LIMITS = {
  BASH_OUTPUT_CHARS: 30_000,
  BASH_FAILURE_OUTPUT_CHARS: 10_000,
  TASK_OUTPUT_CHARS: 30_000,
  HOOK_OUTPUT_CHARS: 10_000,
  OVERFLOW_PREVIEW_CHARS: 2_000,
  BASH_NOTIFICATION_CHARS: 10_000,

  READ_MAX_LINES: 2_000,
  READ_MAX_CHARS_PER_LINE: 2_000,
  READ_OUTPUT_CHARS: 30_000,

  GREP_OUTPUT_CHARS: 10_000,
  GLOB_MAX_FILES: 2_000,
  LS_MAX_ENTRIES: 1_000,
  MEMORY_MAX_ENTRIES: 10,

  TOOL_RETURN_MAX_CHARS: 32_000,
} as const;

export interface TruncationOptions {
  workingDirectory?: string;
  useMiddleTruncation?: boolean;
  previewChars?: number;
  secrets?: Readonly<Record<string, string>>;
}

function writeOverflow(
  getContent: () => string,
  toolName: string,
  options?: TruncationOptions,
): string | undefined {
  if (!OVERFLOW_CONFIG.ENABLED || !options?.workingDirectory) {
    return undefined;
  }
  try {
    return writeOverflowFile(
      getContent(),
      options.workingDirectory,
      toolName,
      options.secrets,
    );
  } catch (error) {
    debugLog("truncation", "Failed to write overflow file: %O", error);
    return undefined;
  }
}

export function truncateByChars(
  text: string,
  limit: number,
  toolName: string = "output",
  options?: TruncationOptions,
): { content: string; wasTruncated: boolean; overflowPath?: string } {
  const maxChars = Math.max(0, limit);
  if (text.length <= maxChars) {
    return { content: text, wasTruncated: false };
  }

  const overflowPath = writeOverflow(() => text, toolName, options);

  const filePreviewChars = overflowPath ? options?.previewChars : undefined;
  const shownChars = Math.min(maxChars, filePreviewChars ?? maxChars);
  const useMiddleTruncation =
    filePreviewChars === undefined &&
    (options?.useMiddleTruncation ?? OVERFLOW_CONFIG.MIDDLE_TRUNCATE);

  let truncated: string;
  if (useMiddleTruncation) {
    const startLen = Math.ceil(shownChars / 2);
    const endLen = shownChars - startLen;
    const beginning = text.slice(0, startLen);
    const end = endLen > 0 ? text.slice(text.length - endLen) : "";
    const omittedChars = text.length - shownChars;
    const middleNotice = `\n... [${omittedChars.toLocaleString()} characters omitted] ...\n`;
    truncated = beginning + middleNotice + end;
  } else {
    truncated = text.slice(0, shownChars);
  }

  const noticeLines = [
    `[Output truncated: showing ${shownChars.toLocaleString()} of ${text.length.toLocaleString()} characters.]`,
  ];

  if (overflowPath) {
    noticeLines.push(`[Full output written to: ${overflowPath}]`);
  }

  const notice = `\n\n${noticeLines.join("\n")}`;

  return {
    content: truncated + notice,
    wasTruncated: true,
    overflowPath,
  };
}

export function truncateArray<T>(
  items: T[],
  limit: number,
  formatter: (items: T[]) => string,
  itemType: string = "items",
  toolName: string = "output",
  options?: TruncationOptions,
): { content: string; wasTruncated: boolean; overflowPath?: string } {
  const maxItems = Math.max(0, limit);
  if (items.length <= maxItems) {
    return { content: formatter(items), wasTruncated: false };
  }

  const useMiddleTruncation =
    options?.useMiddleTruncation ?? OVERFLOW_CONFIG.MIDDLE_TRUNCATE;

  let selectedItems: T[];
  if (useMiddleTruncation) {
    const startLen = Math.ceil(maxItems / 2);
    const endLen = maxItems - startLen;
    const beginning = items.slice(0, startLen);
    const end = endLen > 0 ? items.slice(items.length - endLen) : [];
    selectedItems = [...beginning, ...end];
  } else {
    selectedItems = items.slice(0, maxItems);
  }

  const overflowPath = writeOverflow(() => formatter(items), toolName, options);

  const content = formatter(selectedItems);
  const noticeLines = [
    `[Output truncated: showing ${maxItems.toLocaleString()} of ${items.length.toLocaleString()} ${itemType}.]`,
  ];

  if (useMiddleTruncation) {
    const omitted = items.length - maxItems;
    noticeLines.push(
      `[${omitted.toLocaleString()} ${itemType} omitted from middle.]`,
    );
  }

  if (overflowPath) {
    noticeLines.push(`[Full output written to: ${overflowPath}]`);
  }

  const notice = `\n\n${noticeLines.join("\n")}`;

  return {
    content: content + notice,
    wasTruncated: true,
    overflowPath,
  };
}

```

## src/tools/toolset-catalog.ts

Source: https://github.com/letta-ai/letta-code/blob/a298489ba9cec144b551fbffd3d75b3791bd1db6/src/tools/toolset-catalog.ts

SHA-256: `e17104c14b7f80229672b53a357315438ca02ab73efc0f28a85f45ba622e09ba`

```
import type { ToolName } from "./tool-definitions";
import type {
  ToolsetName,
  ToolsetOption,
  ToolsetPreference,
} from "./toolset-types";

interface ToolsetDefinition extends Omit<ToolsetOption, "id"> {
  tools: readonly ToolName[];
}

export const WORKTREE_TOOL_NAMES = new Set<ToolName>([
  "EnterWorktree",
  "ExitWorktree",
]);

export const TOOLSET_CATALOG: Readonly<Record<ToolsetName, ToolsetDefinition>> =
  {
    letta: {
      display_name: "Letta",
      label: "Letta toolset",
      description: "Experimental unified toolset for every model",
      is_featured: true,
      tools: [
        "EnterWorktree",
        "ExitWorktree",
        "SetWorkingDirectory",
        "TrustWorkspace",
        "Handoff",
        "Agent",
        "SendAgentMessage",
        "ListAgents",
        "Monitor",
        "WatchPR",
        "Wake",
        "TaskStop",
        "Skill",
        "Memory",
        "CodeMode",
        "CodeModeWait",
        "Workflow",
        "exec_command",
        "write_stdin",
        "Read",
        "Edit",
        "Write",
        "ViewImage",
        "UpdatePlan",
      ],
    },
    none: {
      display_name: "None",
      label: "None",
      description: "Empty built-in preset; keeps connected tools",
      is_featured: true,
      tools: [],
    },
    default: {
      display_name: "Claude",
      label: "Claude toolset",
      description:
        "Optimized for Anthropic models, recommended for all non-OpenAI models",
      is_featured: true,
      tools: [
        "Bash",
        "Monitor",
        "WatchPR",
        "Wake",
        "EnterWorktree",
        "ExitWorktree",
        "SetWorkingDirectory",
        "TrustWorkspace",
        "Edit",
        "TaskStop",
        "Read",
        "Skill",
        "Memory",
        "CodeMode",
        "CodeModeWait",
        "Workflow",
        "Handoff",
        "Agent",
        "SendAgentMessage",
        "ListAgents",
        "TaskCreate",
        "TaskGet",
        "TaskList",
        "TaskUpdate",
        "Write",
      ],
    },
    codemode: {
      display_name: "Code Mode",
      label: "Code Mode only (experimental)",
      description: "Expose CodeMode and call other tools from scripts",
      is_featured: false,
      tools: ["CodeMode", "CodeModeWait"],
    },
    codex: {
      display_name: "Codex",
      label: "Codex toolset",
      description: "Optimized for GPT/Codex models",
      is_featured: true,
      tools: [
        "EnterWorktree",
        "ExitWorktree",
        "SetWorkingDirectory",
        "TrustWorkspace",
        "Handoff",
        "Agent",
        "SendAgentMessage",
        "ListAgents",
        "Monitor",
        "WatchPR",
        "Wake",
        "TaskStop",
        "Skill",
        "Memory",
        "CodeMode",
        "CodeModeWait",
        "Workflow",
        "exec_command",
        "write_stdin",
        "ViewImage",
        "ApplyPatch",
        "UpdatePlan",
      ],
    },
  };

export const TOOLSET_OPTIONS: readonly ToolsetOption[] = [
  {
    id: "auto",
    display_name: "Auto",
    label: "Auto",
    description: "Auto-select based on the model",
    is_featured: true,
  },
  ...(Object.keys(TOOLSET_CATALOG) as ToolsetName[]).map((id) => {
    const { tools: _tools, ...option } = TOOLSET_CATALOG[id];
    return { id, ...option };
  }),
];

export function isToolsetPreference(
  value: unknown,
): value is ToolsetPreference {
  return TOOLSET_OPTIONS.some((option) => option.id === value);
}

```

## src/tools/workflow/workflow-engine.ts

Source: https://github.com/letta-ai/letta-code/blob/a298489ba9cec144b551fbffd3d75b3791bd1db6/src/tools/workflow/workflow-engine.ts

SHA-256: `91dcc93977e19d4106359f3d59a9b629280da611b2459dca27c9bcc4d80d7634`

```
import { setTimeout as delay } from "node:timers/promises";
import { format } from "node:util";
import vm from "node:vm";
import {
  addWorkflowRunCost,
  runBudgetExceeded,
  runBudgetLimit,
} from "@/usage/run-budget";
import { isRecord } from "@/utils/type-guards";
import { submitWorkflowDecision } from "./decide.ts";
import { formatUsd } from "./format-stats.ts";
import { appendJournalEntry } from "./journal.ts";
import { parseWorkflowMeta, stripMetaExport } from "./meta.ts";
import type {
  AgentCallOptions,
  RunWorkflowOptions,
  SubagentSpawner,
  WorkflowExecutionResult,
  WorkflowMeta,
  WorkflowProgressEvent,
  WorkflowToolInfo,
  WorkflowToolResult,
} from "./types.ts";

export const DEFAULT_MAX_CONCURRENT = 16;
const DEFAULT_MAX_TOTAL_AGENTS = 1000;
const DEFAULT_MAX_TOTAL_DECISIONS = 1000;
const DEFAULT_MAX_TOTAL_TOOL_CALLS = 1000;
const MAX_ITEMS_PER_HELPER = 4096;

class Semaphore {
  private available: number;
  private waiters: Array<() => void> = [];

  constructor(slots: number) {
    this.available = Math.max(1, slots);
  }

  async acquire(): Promise<void> {
    if (this.available > 0) {
      this.available--;
      return;
    }
    await new Promise<void>((resolve) => this.waiters.push(resolve));
  }

  release(): void {
    const next = this.waiters.shift();
    if (next) next();
    else this.available++;
  }
}

function mcpText(content: unknown[]): string[] {
  return content.flatMap((part) =>
    part &&
    typeof part === "object" &&
    (part as { type?: unknown }).type === "text" &&
    typeof (part as { text?: unknown }).text === "string"
      ? [(part as { text: string }).text]
      : [],
  );
}

function mcpContentValue(content: unknown[]): unknown {
  const text = mcpText(content);
  if (text.length !== content.length || text.length === 0) return content;
  const joined = text.join("\n");
  try {
    return JSON.parse(joined);
  } catch {
    return joined;
  }
}

function mcpErrorText(result: { content: unknown[] }): string {
  return mcpText(result.content).join("\n").slice(0, 2000) || "MCP tool error";
}

function defaultLabel(prompt: string): string {
  const oneLine = prompt.replace(/\s+/g, " ").trim();
  return oneLine.length <= 48 ? oneLine : `${oneLine.slice(0, 45)}...`;
}

export async function executeWorkflow(
  spawner: SubagentSpawner,
  options: RunWorkflowOptions,
): Promise<WorkflowExecutionResult> {
  const meta = parseWorkflowMeta(options.script);
  return executeScript(spawner, options, meta);
}

export async function executeToolScript(
  options: Pick<
    RunWorkflowOptions,
    | "script"
    | "args"
    | "signal"
    | "callTool"
    | "builtinToolNames"
    | "listTools"
    | "onProgress"
    | "env"
    | "maxTotalToolCalls"
    | "maxTotalDecisions"
  > & {
    globals?: Record<string, unknown>;
  },
): Promise<unknown> {
  const run = await executeScript(
    undefined,
    options,
    { name: "code-mode", description: "Combine tools with JavaScript" },
    options.globals,
  );
  return run.result;
}

async function executeScript(
  spawner: SubagentSpawner | undefined,
  options: RunWorkflowOptions,
  meta: WorkflowMeta,
  extraGlobals?: Record<string, unknown>,
): Promise<WorkflowExecutionResult> {
  const budgetController = new AbortController();
  const workerController = new AbortController();
  const workerSignal = workerController.signal;
  const signal = AbortSignal.any([workerSignal, budgetController.signal]);
  const maxCostUsd = options.maxCostUsd;
  const abortRun = Promise.withResolvers<never>();
  void abortRun.promise.catch(() => {});
  let budgetError: Error | undefined;
  let budgetRejectionDelivered = false;
  let workflowBudgetReached = false;
  const abortError = () => budgetError ?? new Error("Workflow aborted.");
  let settled = false;
  const emit = (event: WorkflowProgressEvent) => {
    if (!settled) options.onProgress?.(event);
  };
  const inFlight = new Set<Promise<unknown>>();
  const maxTotalAgents = options.maxTotalAgents ?? DEFAULT_MAX_TOTAL_AGENTS;
  const maxTotalDecisions =
    options.maxTotalDecisions ?? DEFAULT_MAX_TOTAL_DECISIONS;
  const maxTotalToolCalls =
    options.maxTotalToolCalls ?? DEFAULT_MAX_TOTAL_TOOL_CALLS;
  const semaphore = new Semaphore(
    options.maxConcurrent ?? DEFAULT_MAX_CONCURRENT,
  );

  let currentPhase: string | null = null;
  let callCounter = 0;
  let decisionCounter = 0;
  let toolCallCounter = 0;
  let agentsSpawned = 0;
  let totalTokens = 0;
  let totalCostUsd = 0;
  let costUnavailable = false;

  function stopForBudget(message: string, code: string): void {
    if (budgetError) return;
    budgetError = Object.assign(new Error(message), { code });
    budgetController.abort(budgetError);
    if (!spawner || code !== "budget_exceeded") abortRun.reject(budgetError);
  }

  function chargeCost(deltaUsd: number): void {
    totalCostUsd += deltaUsd;
    addWorkflowRunCost(deltaUsd);
    if (
      !budgetError &&
      maxCostUsd !== undefined &&
      totalCostUsd >= maxCostUsd
    ) {
      workflowBudgetReached = true;
      stopForBudget(
        `Workflow cost budget of ${formatUsd(maxCostUsd)} reached.`,
        "budget_exceeded",
      );
    } else if (runBudgetExceeded()) {
      stopForBudget(
        `Run cost budget of ${formatUsd(runBudgetLimit() ?? 0)} reached.`,
        "budget_exceeded",
      );
    }
  }

  function markCostUnavailable(source: string): void {
    costUnavailable = true;
    if (maxCostUsd !== undefined) {
      stopForBudget(
        `Workflow cost budget cannot be enforced: ${source} reported usage without a cost estimate.`,
        "cost_unavailable",
      );
    }
  }

  function agentCostMeter(label: string) {
    let charged = 0;
    let unavailable = false;
    return (costUsd: number | null | undefined) => {
      if (costUsd === undefined || unavailable) return;
      if (costUsd === null) {
        unavailable = true;
        markCostUnavailable(`agent "${label}"`);
        return;
      }
      if (costUsd > charged) {
        chargeCost(costUsd - charged);
        charged = costUsd;
      }
    };
  }

  const budget = Object.freeze({
    get limit() {
      return maxCostUsd ?? null;
    },
    get spent() {
      return costUnavailable ? null : totalCostUsd;
    },
    get remaining() {
      return maxCostUsd === undefined || costUnavailable
        ? null
        : Math.max(0, maxCostUsd - totalCostUsd);
    },
  });

  class WorkflowCall<T> extends Promise<T> {
    // biome-ignore lint/suspicious/noThenProperty: Only script rejection handlers count as observing a budget stop.
    override then<R = T, E = never>(
      fulfilled?: ((value: T) => R | PromiseLike<R>) | null,
      rejected?: ((reason: unknown) => E | PromiseLike<E>) | null,
    ): Promise<R | E> {
      if (typeof rejected !== "function") return super.then(fulfilled);
      return super.then(fulfilled, (error) => {
        if (budgetError && error === budgetError)
          budgetRejectionDelivered = true;
        return rejected(error);
      });
    }
  }

  function trackCall<T>(pending: Promise<T>): Promise<T> {
    inFlight.add(pending);
    void pending.finally(() => inFlight.delete(pending)).catch(() => {});
    if (!spawner) return pending;
    const call = new WorkflowCall<T>((resolve, reject) => {
      void pending.then(resolve, reject);
    });
    void Promise.prototype.then.call(call, undefined, () => {});
    return call;
  }

  function agent(prompt: unknown, callOptions?: unknown) {
    if (!isRecord(prompt) || callOptions !== undefined) {
      return trackCall(callAgent(prompt, callOptions));
    }

    const defaults: AgentCallOptions = { ...prompt };
    let previous: Promise<unknown> | undefined;
    function turn(turnPrompt: string, turnOptions?: AgentCallOptions) {
      const run = () => callAgent(turnPrompt, turnOptions, defaults);
      previous = previous ? previous.then(run, run) : run();
      return trackCall(previous);
    }
    return Object.defineProperty(turn, "conversationId", {
      get: () => defaults.conversationId,
    });
  }

  function decide(
    state: unknown,
    questions: unknown,
    callOptions?: unknown,
  ): Promise<unknown> {
    return trackCall(callDecision(state, questions, callOptions));
  }

  const builtinToolNames = new Set(options.builtinToolNames ?? []);
  const isCallable = (name: string) =>
    builtinToolNames.has(name) || name.startsWith("mcp__");
  const tools = new Proxy(Object.freeze({}), {
    get: (_target, name) =>
      typeof name === "string" && isCallable(name)
        ? (args?: unknown) => trackCall(callTool(name, args))
        : undefined,
  });

  const sleepController = new AbortController();
  const sleepSignal = AbortSignal.any([signal, sleepController.signal]);

  function sleep(ms: number): Promise<void> {
    const pending = delay(ms, undefined, { signal: sleepSignal });
    void pending.catch(() => {});
    return pending;
  }

  async function sh(
    command: string | TemplateStringsArray,
    ...values: unknown[]
  ): Promise<unknown> {
    const cmd =
      typeof command === "string" ? command : String.raw(command, ...values);
    if (builtinToolNames.has("exec_command")) {
      return trackCall(callTool("exec_command", { cmd }));
    }
    if (builtinToolNames.has("Bash")) {
      return trackCall(callTool("Bash", { command: cmd }, true));
    }
    throw new Error("sh() requires exec_command or Bash in the tool scope.");
  }

  let toolInfo: Promise<WorkflowToolInfo[]> | undefined;
  function loadToolInfo(): Promise<WorkflowToolInfo[]> {
    if (!options.listTools) return Promise.resolve([]);
    toolInfo ??= options.listTools().catch((error: unknown) => {
      toolInfo = undefined;
      throw error;
    });
    return toolInfo;
  }

  async function listTools(): Promise<
    Array<{ name: string; description: string }>
  > {
    return (await loadToolInfo()).map(({ name, description }) => ({
      name,
      description,
    }));
  }

  async function describeTool(
    name: unknown,
  ): Promise<WorkflowToolInfo | undefined> {
    if (typeof name !== "string" || !name) {
      throw new Error("describeTool() requires a tool name string.");
    }
    return (await loadToolInfo()).find((tool) => tool.name === name);
  }

  async function callTool(
    toolName: string,
    args?: unknown,
    allowNonZeroExit = false,
  ): Promise<unknown> {
    const call = options.callTool;
    if (!call) {
      throw new Error("tools are unavailable: no invoking tool scope.");
    }
    if (
      args !== undefined &&
      (!args || typeof args !== "object" || Array.isArray(args))
    ) {
      throw new Error(`tools.${toolName}() arguments must be an object.`);
    }
    if (signal.aborted) throw abortError();
    if (toolCallCounter >= maxTotalToolCalls) {
      throw new Error(
        `Lifetime tool call cap of ${maxTotalToolCalls} reached.`,
      );
    }
    toolCallCounter++;
    const startedAt = Date.now();
    const journal = (isError: boolean, error?: string) => {
      if (!options.journalPath) return;
      appendJournalEntry(options.journalPath, {
        kind: "tool_call",
        toolName,
        isError,
        durationMs: Date.now() - startedAt,
        ...(error ? { error } : {}),
      });
    };
    let result: WorkflowToolResult;
    try {
      result = await call(toolName, (args ?? {}) as Record<string, unknown>);
    } catch (error) {
      journal(true, error instanceof Error ? error.message : String(error));
      throw error;
    }
    if (result.isError) {
      const message = mcpErrorText(result);
      journal(true, message);
      const shellExited =
        allowNonZeroExit &&
        /^(?:Note: working directory [^\n]* instead\.\n)?Exit code: [1-9]\d*(?:\n|$)/.test(
          message,
        );
      if (!shellExited || signal.aborted) {
        throw new Error(`${toolName} failed: ${message}`);
      }
    } else {
      journal(false);
    }
    if (builtinToolNames.has(toolName))
      return mcpText(result.content).join("\n");
    return result.structuredContent ?? mcpContentValue(result.content);
  }

  async function callDecision(
    state: unknown,
    questions: unknown,
    callOptions?: unknown,
  ): Promise<unknown> {
    if (signal.aborted) throw abortError();
    if (decisionCounter >= maxTotalDecisions) {
      throw new Error(`Lifetime decision cap of ${maxTotalDecisions} reached.`);
    }
    if (
      callOptions !== undefined &&
      (!callOptions ||
        typeof callOptions !== "object" ||
        Array.isArray(callOptions))
    ) {
      throw new Error("decide() options must be an object.");
    }
    decisionCounter++;
    await semaphore.acquire();
    try {
      if (signal.aborted) throw abortError();
      const decision = await submitWorkflowDecision(
        {
          ...(callOptions as Record<string, unknown> | undefined),
          state,
          questions,
        },
        signal,
        (result) => {
          totalTokens += result.totalTokens;
          if (typeof result.cost === "number" && Number.isFinite(result.cost)) {
            chargeCost(result.cost);
          } else {
            markCostUnavailable("decide()");
          }
          emit({ kind: "decision_usage", totalTokens: result.totalTokens });
          if (options.journalPath) {
            appendJournalEntry(options.journalPath, {
              kind: "decision",
              ...result,
            });
          }
        },
      );
      if (signal.aborted) throw abortError();
      return decision;
    } catch (error) {
      throw budgetError ?? error;
    } finally {
      semaphore.release();
    }
  }

  async function callAgent(
    prompt: unknown,
    callOptions?: unknown,
    defaults?: AgentCallOptions,
  ): Promise<unknown> {
    if (signal.aborted) throw abortError();
    if (typeof prompt !== "string" || !prompt.trim()) {
      throw new Error("agent() requires a non-empty prompt string.");
    }
    if (callCounter >= maxTotalAgents) {
      throw new Error(`Lifetime agent cap of ${maxTotalAgents} reached.`);
    }
    if (callOptions !== undefined && !isRecord(callOptions)) {
      throw new Error("agent() options must be an object.");
    }
    const opts: AgentCallOptions = { ...defaults, ...callOptions };
    if (
      opts.conversationId !== undefined &&
      (typeof opts.conversationId !== "string" ||
        !/^(?:conv-|local-conv-)[A-Za-z0-9_-]+$/.test(opts.conversationId))
    ) {
      throw new Error(
        "agent() conversationId must be a conv-... or local-conv-... ID.",
      );
    }
    if (
      opts.skills !== undefined &&
      (!Array.isArray(opts.skills) ||
        !opts.skills.every((id) => typeof id === "string" && id.trim()))
    ) {
      throw new Error("agent() skills must be an array of skill names.");
    }
    const callIndex = callCounter++;
    const label = opts.label ?? defaultLabel(prompt);
    const phase = opts.phase ?? currentPhase;

    emit({ kind: "agent", callIndex, label, phase, status: "queued" });
    const meterCost = agentCostMeter(label);
    await semaphore.acquire();
    try {
      if (signal.aborted) throw abortError();
      emit({ kind: "agent", callIndex, label, phase, status: "running" });
      agentsSpawned++;
      if (!spawner)
        throw new Error("Subagents are unavailable in tool scripts.");
      const outcome = await spawner(
        { prompt, options: opts, callIndex },
        workerSignal,
        {
          budgetSignal: budgetController.signal,
          onStarted: (conversationId) => {
            if (options.journalPath) {
              appendJournalEntry(options.journalPath, {
                kind: "agent_started",
                callIndex,
                conversationId,
              });
            }
          },
          onUsage: (totalTokens, costUsd) => {
            meterCost(costUsd);
            emit({
              kind: "agent",
              callIndex,
              label,
              phase,
              status: "running",
              totalTokens,
            });
          },
        },
      );
      if (defaults && outcome.conversationId) {
        defaults.conversationId = outcome.conversationId;
        delete defaults.systemPrompt;
      }
      totalTokens += outcome.totalTokens ?? 0;
      meterCost(outcome.costUsd);
      if (options.journalPath) {
        appendJournalEntry(options.journalPath, {
          callIndex,
          label,
          prompt,
          ...(opts.conversationId
            ? { resumedConversationId: opts.conversationId }
            : {}),
          outcome,
        });
      }
      emit({
        kind: "agent",
        callIndex,
        label,
        phase,
        status: outcome.failed ? "error" : "done",
        detail: outcome.error,
        durationMs: outcome.durationMs,
        totalTokens: outcome.totalTokens,
      });
      if (signal.aborted) throw abortError();
      if (outcome.failed) {
        const worker = outcome.conversationId
          ? ` (${outcome.conversationId})`
          : "";
        throw Object.assign(
          new Error(
            `Workflow agent "${label}"${worker} failed: ${outcome.error ?? "unknown error"}`,
          ),
          { callIndex, conversationId: outcome.conversationId },
        );
      }
      return outcome.value;
    } finally {
      semaphore.release();
    }
  }

  async function collectResults(tasks: Promise<unknown>[]): Promise<unknown[]> {
    const outcomes = await Promise.allSettled(tasks);
    return outcomes.map((outcome) => {
      if (outcome.status === "rejected") throw outcome.reason;
      return outcome.value;
    });
  }

  async function parallel(thunks: unknown): Promise<unknown[]> {
    if (!Array.isArray(thunks)) {
      throw new Error("parallel() takes an array of zero-arg functions.");
    }
    if (thunks.length > MAX_ITEMS_PER_HELPER) {
      throw new Error(
        `parallel() accepts at most ${MAX_ITEMS_PER_HELPER} items, got ${thunks.length}.`,
      );
    }
    return collectResults(
      thunks.map(async (thunk) => {
        if (typeof thunk !== "function") {
          throw new Error("parallel() takes an array of zero-arg functions.");
        }
        return await thunk();
      }),
    );
  }

  async function pipeline(
    items: unknown,
    ...stages: unknown[]
  ): Promise<unknown[]> {
    if (!Array.isArray(items)) {
      throw new Error(
        "pipeline() takes an array of items followed by stage functions.",
      );
    }
    if (items.length > MAX_ITEMS_PER_HELPER) {
      throw new Error(
        `pipeline() accepts at most ${MAX_ITEMS_PER_HELPER} items, got ${items.length}.`,
      );
    }
    const stageFns = stages.map((stage, index) => {
      if (typeof stage !== "function") {
        const hint = Array.isArray(stage)
          ? " Pass stages separately as pipeline(items, stage1, stage2)."
          : "";
        throw new TypeError(
          `pipeline() stage ${index + 1} must be a function.${hint}`,
        );
      }
      return stage;
    });
    return collectResults(
      items.map(async (item, index) => {
        let value: unknown = item;
        for (const stage of stageFns) {
          value = await stage(value, item, index);
        }
        return value;
      }),
    );
  }

  function phase(title: unknown): void {
    if (typeof title !== "string" || !title) {
      throw new Error("phase() requires a title string.");
    }
    currentPhase = title;
    emit({ kind: "phase", title });
  }

  function log(...messages: unknown[]): void {
    emit({ kind: "log", message: format(...messages) });
  }

  const context = vm.createContext({
    tools,
    listTools,
    describeTool,
    decide,
    sleep,
    ...(builtinToolNames.has("Bash") || builtinToolNames.has("exec_command")
      ? { sh }
      : {}),
    ...(spawner ? { agent, parallel, pipeline, phase, log, budget } : {}),
    args: options.args,
    console: { log, warn: log, error: log, info: log },
    process: Object.freeze({ env: Object.freeze({ ...options.env }) }),
    ...extraGlobals,
  });
  const wrapped = `(async () => { "use strict";\n${spawner ? stripMetaExport(options.script) : options.script}\n})()`;
  const parseError = (error: unknown) =>
    new Error(
      `${spawner ? "Workflow" : "CodeMode"} script failed to parse (scripts are plain JavaScript, not TypeScript): ${String(error)}`,
    );
  let script: vm.Script;
  try {
    script = new vm.Script(wrapped, { filename: `${meta.name}.workflow.js` });
  } catch (error) {
    throw parseError(error);
  }

  const abortFromCaller = () => {
    const reason: unknown = options.signal?.reason;
    if (isRecord(reason) && reason.code === "budget_exceeded") {
      stopForBudget(
        typeof reason.message === "string"
          ? reason.message
          : "Run budget exceeded.",
        reason.code,
      );
    } else {
      workerController.abort(reason);
      abortRun.reject(new Error("Workflow aborted."));
    }
  };
  if (options.signal?.aborted) abortFromCaller();
  else
    options.signal?.addEventListener("abort", abortFromCaller, { once: true });

  let pending: Promise<unknown>;
  try {
    pending = script.runInContext(context) as Promise<unknown>;
  } catch (error) {
    options.signal?.removeEventListener("abort", abortFromCaller);
    if ((error as { name?: string }).name === "SyntaxError") {
      throw parseError(error);
    }
    throw error;
  }

  const drain = async () => {
    while (inFlight.size > 0) await Promise.allSettled([...inFlight]);
  };
  const runCost = () => (costUnavailable ? null : totalCostUsd);
  try {
    const result = await Promise.race([pending, abortRun.promise]);
    const recovered = budgetRejectionDelivered;
    await drain();
    if (budgetError && !recovered) throw budgetError;
    return {
      meta,
      result,
      agentsSpawned,
      totalTokens,
      totalCostUsd: runCost(),
    };
  } catch (error) {
    await drain();
    if (
      budgetError &&
      error === budgetError &&
      workflowBudgetReached &&
      maxCostUsd !== undefined &&
      !costUnavailable
    ) {
      budgetError.message = `${budgetError.message} ${formatUsd(totalCostUsd)} spent of ${formatUsd(maxCostUsd)}.${
        options.journalPath
          ? ` Completed calls are in ${options.journalPath}.`
          : ""
      }`;
    }
    throw error;
  } finally {
    sleepController.abort();
    settled = true;
    options.signal?.removeEventListener("abort", abortFromCaller);
  }
}

```
