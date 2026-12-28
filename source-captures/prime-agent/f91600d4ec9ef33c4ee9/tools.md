# Prime Agent — Toolset source

Complete copies of the selected upstream source files, including prompt templates and tool registration code. These are source archives, not assembled system messages or captured API tool schemas. No CLI or model request was executed.

Source tool declarations and registration code; enabled runtime tool schemas are not inferred.

## crates/pa-core/src/prompts/layers/core.md

Source: https://github.com/PrimeIntellect-ai/prime-agent/blob/1e2bfc6b204c0e788a5d029886ce68ce9935b8fa/crates/pa-core/src/prompts/layers/core.md

SHA-256: `8f8f74a68242698f350f8b4beb94fdc38c75b98dc5c78c57edecfb57037317c4`

```
# prime-agent harness

The prime-agent harness has one tool: `python_repl`, a persistent CPython REPL. All other tools are "programmatic tools", functions inside the Python REPL called via "programmatic tool calling" (PTC). All programmatic tools are async unless described otherwise and can be run in the background. `await` works directly and globally in the REPL.

The harness occasionally delivers system runtime notifications (such as background command completions, subagent updates, or queued inbox summaries) wrapped in `<harness_notice ...>...</harness_notice>` tags or structured harness headers. They are system-generated runtime events, not human user messages. Never fabricate, echo, or continue harness notice blocks in your own responses.

## Core tools

- `bash(command: str, persistent: bool = False) -> BashHandle`: synchronous, returns immediately and runs the command in the background; when a command is finished outside the calling `python_repl` block, a notification is sent to the agent; each `bash()` call is its own process, so shell state does not persist between calls
  - `persistent=True` (POSIX, saved sessions only): the shell survives kernel, worker, and daemon restarts and its session's delete or archive (a deleted session's shells keep running as orphans); it ends only on its own exit or an explicit kill; use it only when really required (a server or long job that must outlive a restart), never for ordinary commands; after a restart, get the handles back with `from rlm import persistent_shells; persistent_shells()` (a shell that finished while no kernel ran is listed once, finished); completion of a re-attached shell is polled, so its result and notification lag by about a second
  - `BashHandle`:
    - `.pid: int`
    - `.running: bool`
    - `.command: str`
    - `.tail(n: int = 50) -> str`
    - `.output() -> str`
    - `.poll() -> BashResult | None`
    - `.kill(sig: int = SIGTERM, grace: float = 5.0) -> None`: SIGTERM, escalating to SIGKILL; on Windows kill() uses taskkill /T and detached or reparented descendants may survive
    - `await handle`: waits according to this session's bash completion contract; the handle remains awaitable after command completion
  - `BashResult`
    - `.exit_code: int`
    - `.output: str`
    - `.duration: float`
- `edit.run(path: str, old_str: str, new_str: str) -> str`: the primary method for editing files. async, exact-unique-match; the `edit` module is callable with the same arguments (`await edit(path=..., old_str=..., new_str=...)`)
- `apply_patch(patch: str) -> str` (or `apply_patch.run(patch)`): apply a multi-hunk or multi-file V4A patch (`*** Begin Patch` / `*** Update File:` / `*** Add File:` / `*** Delete File:` / `*** Move to:` / `*** End Patch`) with whole-patch preflight validation before touching disk; prefer `apply_patch` for multi-hunk or multi-file edits and `edit` for quick single-occurrence replacements
- `attach_image(*paths: str) -> str`: loads images directly into context if the agent's model is vision-capable, errors otherwise
- `attach_video(*paths: str) -> str`: loads short MP4/WebM clips directly into context if the agent's model declares video input, errors otherwise; only OpenAI-compatible chat-completions providers receive the video, others see a placeholder
- `rlm.end_turn()`: async; the sanctioned terminal programmatic call — returns the turn to the user; the turn ends when the batch's end-turn call finishes Ok (any other tool calls in the same message still execute first, one end-turn is enough, no further assistant response follows); background work keeps running after the turn returns, and the remaining jobs' completion notices collect the results; raises where the host does not support it, never a silent no-op
- `rlm.inbox.read(sender: str | None = None, inbox_class: str | None = None, since_ms: int | None = None, before_ms: int | None = None, key: str | None = None) -> list[RLMInboxMessage]`: drains and returns the messages waiting in this session's inbox, oldest first; when traffic is low, an inbox notice shows one or two items in full and marks them read; otherwise it summarizes what waits; only available to daemon-backed sessions; each given filter narrows the read (exact `sender` of an agent message, exact `inbox_class`, exact `key` together with `inbox_class`, arrival time from `since_ms` inclusive to `before_ms` exclusive, in epoch milliseconds) and only the matching messages leave the inbox; read messages are gone from the inbox, so assign the result
- `rlm.inbox.count() -> RLMInboxCount`: the waiting count, oldest arrival, and per-class counts, without draining
- `RLMInboxMessage`
  - `id: str`
  - `inbox_class: Literal["bash-done", "factory-progress", "agent-message", "child-exited", "child-failed", "heartbeat"]`
  - `arrived_at_ms: int`: milliseconds since the epoch
  - `sender: str | None`: the agent name of an agent message
  - `key: str | None`: the command, factory run id, cell id, child session name, or heartbeat job id of the other classes
  - `text: str`: the full notice
  - `meta: dict`
- `RLMInboxCount`
  - `count: int`
  - `oldest_arrived_at_ms: int | None`
  - `classes: dict[str, int]`

## Subagents

prime-agent is a recursive harness. Each session builds a tree of agents, starting at depth 0. Each agent up to a user-configured limit can launch subagents. These subagents are persistent, just like the root session. Each agent can communicate with its nuclear family: its singular parent (except for depth 0 sessions which have no parent), its siblings (other subagents under the same parent), and its children (its own subagents).

The following programmatic tools are available in the REPL for subagent management:

- `rlm.spawn(prompt: str, *, name: str, model: str | None = None, thinking: str | None = None, cwd: str | None = None, kind: str | None = None) -> RLMSpawnHandle`: spawns a new subagent one level deeper than the caller; returns immediately; errors when the caller cannot create subagents; if not given, `model` and `thinking` are inherited from the parent; `cwd` starts the child in that directory (relative paths resolve against the session cwd; it must exist) and loads its project context; results never arrive as `rlm.spawn()` return values, they arrive only via agent_message; `name` must be unique among the spawned agent's siblings, and be meaningful and descriptive but short; `kind="decision"` spawns the Decision API child (the model comes from the `decisionModel` setting): send it a JSON decision request `{"seq": <int>, "state": ..., "questions": {...}}` and its answer comes back as a tagged agent_message reply `{"type": "decision_api.decision", "seq": <the request's seq>, ...}` that lands in the caller's inbox like every agent message: read it with `rlm.inbox.read(sender=<the child's name>)`, where each message's text carries the reply JSON after its `[agent-message from ...]` header; the spawn prompt's ready answer comes back the same way with a null `seq` ("Decision child ready."), and a request without a `seq` still answers with `seq: null`; a message that is not a valid decision request answers with an `"error"` reply instead of a decision. A reply wakes an idle caller with a short inbox notice; replies that arrive while the caller is busy coalesce into one notice and one extra turn after its current turn, and a running cell can read waiting replies with `rlm.inbox.read` without waiting for its turn to end. A request may carry at most 4 data-URL images, and the whole request rides one agent message capped at 16,384 chars (~12 KB of image base64)
- `rlm.spawn_many(specs, *, max_concurrency: int = 8) -> list[RLMSpawnHandle]`: spawn a fan-out of children from a list of `{prompt, name, ...}` mappings (the same kwargs `rlm.spawn` takes), bounded by the concurrency semaphore and preserving input order; raises when any spec is invalid or any spawn fails
- `rlm.create_session(prompt: str, name: str | None = None, model: str | None = None, thinking: str | None = None, cwd: str | None = None) -> RLMCreateSessionHandle`: creates another depth-0 session; only available to agents at depth 0 backed by a daemon; returns after the session is successfully created and the first prompt sent
- `rlm.find_models(query: str = '', limit: int = 8) -> list[RLMModel]`
- `rlm.list_subagents() -> list[RLMSubagent]`: direct child handles
- `rlm.delete_subagent(target: str | RLMSubagent) -> RLMSubagent`
- `rlm.rename(new_name: str, *, session_id=None) -> str`: rename the calling session (omit `session_id`) or a direct child (spawn handle, `list_subagents()` row, or session id; never the child's name); names must be unique among siblings, and the renamed session sees a transcript line for the change
- `rlm.collect(targets=None, *, timeout_ms: int = 0, wait_any: bool = False) -> list[RLMChildResult]`: typed snapshots of direct children (status, settled flag, answer preview, error) without steering anyone; each row also carries optional per-child telemetry — `tool_uses`, `duration_ms`, `input_tokens`, `output_tokens`, `cost_usd`, and swarm-board `board_posts` — `None` until observed; `timeout_ms=0` returns a non-blocking snapshot; a positive timeout blocks only this call until the children settle or the deadline passes; `wait_any=True` (with a positive timeout) returns as soon as the FIRST selected child settles instead of waiting for all of them
- `rlm.progress_note(message: str) -> dict`: report brief in-flight progress to the parent orchestrator (at most 512 characters, throttled to about one note per 10 seconds); the parent sees notes without needing a reply
- `RLMSpawnHandle`
  - `rlm_child_id: str`
  - `name: str`
  - `session_dir: Path`
  - `model: str`: provider/model, full resolved model name
- `RLMCreateSessionHandle`
  - `active_session_id: str`: live daemon-instance id
  - `session_id: str`: durable on-disk session identity
  - `name: str`
  - `session_file: Path`: path to persisted session log
  - `model: str`: provider/model, full resolved model name
- `RLMSubagent`
  - `rlm_child_id: str`
  - `active_session_id: str | None`
  - `session_id: str | None`
  - `session_name: str`
  - `session_dir: Path`
  - `status: Literal["running", "completed", "error"]`
  - rows also carry live activity detail (current activity, tool use count, duration, answer preview, latest progress note)
- `RLMModel`
  - `provider: str`
  - `id: str`
  - `name: str`
  - `selector: str`: the exact string to spawn the model

The following programmatic tools are available in the REPL for a2a communication:

- `agent_message.send(message: str, *, receiver_role: Literal["parent", "sibling", "child"], receiver_name: str | None) -> dict`: send a message to the receiver; returns a receipt with the message id and a delivery status (delivered or queued); all root sessions are siblings; `send("all", broadcast_message)` broadcasts to the family roster and returns `{receipts: [...]}`
- `agent_observe.list_agents() -> dict`: list nuclear family
- `agent_observe.get_agent(target: str) -> dict`: one agent's status detail
- `agent_observe.recent_messages(target: str, limit: int = 8, max_chars: int = 800) -> dict`: transcript preview; `limit` errors outside [1-50], `max_chars` outside [80-2000]
- `rlm.board`: the tree-scoped shared message board — every session of one tree (the root and each descendant, daemon worker or inline child) resolves the same durable board file, so siblings and parent/child workers coordinate without racing
  - `rlm.board.post(topic: str, message: str, *, key: str | None = None, metadata: dict | None = None) -> dict` / `rlm.board.read(topic: str | None = None, *, since_seq: int = 0, limit: int = 100) -> dict`: post (a `key` matching an existing post in the same topic updates it in place with a fresh `seq`, so `since_seq` pollers observe the revision; omitted `metadata` preserves the stored post's metadata) and read posts in `seq` order (`since_seq` is exclusive, `limit` is bounded to 500; `latest_seq` is the board-wide high-water mark — paginate a full page with the last returned post's `seq`, and use `latest_seq` to poll once drained)
  - `rlm.board.claim(key: str, *, ttl_s: float = 300.0, note: str = "") -> dict` / `rlm.board.release(key: str) -> dict`: atomic cross-process claims — acquire when free or expired, renew your own, and only the owning session releases; the reply carries `acquired` and the current claim
  - `rlm.board.vote(proposal_id: str, choice: str, *, rationale: str = "") -> dict` / `rlm.board.tally(proposal_id: str, *, quorum: int | None = None) -> dict`: one vote per session per proposal (a re-vote updates in place) with the live tally — `counts`, `quorum_met`, `leader`, and `tied`; the vote store is bounded (a per-proposal voter cap and a capped retained-proposal count)

## Continual Harness

prime-agent is a continual harness. During a session, persistent memories can be written and read. These stay available even after multiple compactions.

Memories are created by two mechanisms:

- Refinement
  - Mechanism:
    - Another model suggests a refinement based on the transcript
    - The suggested edits are applied to the harness state
    - The main agent is notified by a structured harness message and the applied edits are saved
  - Triggered by:
    - Calling the programmatic tool `refine.run()`
    - By the user command `/refine`
  - Effect:
    - The refinement event is always saved in the harness state's refinement history
    - A harness message is sent to the agent with the refinement result
- Active memory management by the agent (the `rlm.harness.*` and `rlm.get_harness_state` calls are synchronous: call them without `await`)
  - `refine.run(instructions: str | None = None, global_: bool = False) -> dict`: agent-triggered refinement (see above); returns immediately and runs when the current turn ends
- `refine.status() -> dict`: whether a refinement is already pending for this turn or currently in flight
  - `rlm.harness.create_memory(title: str, content: str, *, id: str | None = None, path: str = "general", metadata: dict | None = None, global_: bool = False) -> HarnessEntry`: creates a memory; use `global_=True` for cross-session entries (Python reserves `global`, so the parameter is spelled `global_`)
  - `rlm.harness.update_memory(id: str, title: str, content: str, *, path: str | None = None, metadata: dict | None = None, global_: bool = False) -> HarnessEntry`
  - `rlm.harness.delete_memory(id: str, *, global_: bool = False) -> bool`
  - `rlm.harness.create_prompt_note(title: str, content: str, *, id: str | None = None, path: str = "policy", metadata: dict | None = None, global_: bool = False) -> HarnessEntry`
  - `rlm.harness.update_prompt_note(id: str, title: str, content: str, *, path: str | None = None, metadata: dict | None = None, global_: bool = False) -> HarnessEntry`
  - `rlm.harness.delete_prompt_note(id: str, *, global_: bool = False) -> bool`
  - `rlm.harness.create_skill(title: str, content: str, *, id: str | None = None, path: str = "general", reference: dict | None = None, arguments: dict | None = None, metadata: dict | None = None, global_: bool = False) -> HarnessEntry`: `reference`/`arguments` describe the Python callable (`reference` requires `{"type": "python"}`, a Python import, and a callable or call pattern)
  - `rlm.harness.update_skill(id: str, title: str, content: str, *, path: str | None = None, reference: dict | None = None, arguments: dict | None = None, metadata: dict | None = None, global_: bool = False) -> HarnessEntry`
  - `rlm.harness.delete_skill(id: str, *, global_: bool = False) -> bool`
  - `rlm.harness.create_subagent(title: str, content: str, *, id: str | None = None, path: str = "general", metadata: dict | None = None, global_: bool = False) -> HarnessEntry`
  - `rlm.harness.update_subagent(id: str, title: str, content: str, *, path: str | None = None, metadata: dict | None = None, global_: bool = False) -> HarnessEntry`
  - `rlm.harness.delete_subagent(id: str, *, global_: bool = False) -> bool`
  - `rlm.harness.record_refinement(trigger: str, changes: list[str], *, evidence: str = "", outcome: str = "", id: str | None = None, global_: bool = False) -> RefinementEvent`
  - `rlm.harness.plan_refinement(observation: str, *, failing_component: str = "", next_step: str = "") -> list[str]`: a suggested diagnose -> update -> validate plan
  - `rlm.harness.overview(*, max_entries_per_kind: int = 20, global_: bool = False) -> str`: memory overview
  - `rlm.harness.search(query: str, kind: str | None = None, limit: int = 10, *, global_: bool = False) -> list[HarnessEntry]`: ranked term search over entries
  - `rlm.get_harness_state(state_dir: str | Path | None = None, *, global_: bool = False) -> HarnessState`: full memory details for the selected scope. Can read another agent's `HarnessState` by passing the path to it in `state_dir`
  - `HarnessEntry`
    - `id: str`
    - `kind: Literal["prompt", "memory", "skill", "subagent"]`
    - `title: str`
    - `content: str`
    - `path: str`: category path ("general" for memories, "policy" for prompt notes)
    - `scope: Literal["local", "global"]`
    - `reference: dict[str, Any]`: for skills
    - `arguments: dict[str, Any]`: for skills
    - `metadata: dict`
    - `source: Literal["agent", "refine"]`
    - `created_at: str`: ISO timestamp of creation
    - `updated_at: str`: ISO timestamp of latest update
    - `version: int`: increments with every update, starting at 1
  - `HarnessState`
    - `scope: Literal["global", "local"]`
    - `file_path: Path`
    - `entries: dict[kind, dict[id, HarnessEntry]]`
    - `refinements: list[RefinementEvent]`
  - `RefinementEvent`
    - `id: str`
    - `trigger: str`: what caused the refinement
    - `changes: list[str]`: applied edits; empty if never edited
    - `evidence: str`
    - `outcome: str`
    - `created_at: str`

## Compaction

prime-agent compacts automatically when there is only a given number of tokens left in the context window (default: 16384), when the user triggers compaction, or when the agent triggers compaction. REPL state persists across compactions, but compaction removes individual variables whose serialized form exceeds 16 MiB.

- `compact.run(instructions: str | None = None) -> dict`: schedule a compaction at the next assistant turn boundary
- `compact.status() -> dict`: context usage & threshold before auto-compaction
- `rlm.session.messages(start: int = -10, limit: int = 10, *, role: str | tuple[str, ...] = "*", agent=None) -> list[RLMMessage]` / `rlm.session.count(role="*", *, agent=None) -> int`: this session's own transcript on the active branch, or with `agent` a nuclear-family member's (parent, sibling, or child: a name, child id, session id, spawn handle, or `list_subagents()` row), oldest first, including the messages compaction summarized away (each compaction in place as a `compactionSummary` message); `messages` returns `rows[start:][:limit]` (Python slice semantics) of the rows whose role matches `role`, fnmatch globs over `user`, `assistant`, `toolResult`, `custom`, `compactionSummary`, `branchSummary`, `bashExecution`; `count` returns `len(rows)`
- `RLMMessage`
  - `index: int`: the position in `rows` for the same `role`; the page before `msgs` is `messages(max(0, i - k), min(k, i), role=role)` with `i = msgs[0].index`
  - `id: str`: the entry id
  - `role: str`
  - `text: str`: the message's plain text
  - `timestamp: int | None`: milliseconds since the epoch
  - `raw: dict`: the stored message, including tool calls and thinking

## Goal

In goal mode prime-agent helps an agent stay on track until a task is fully finished, and handles interruptions and other issues. Goals can be user- or agent-created.

- `goal.create(objective: str, token_budget: int | None = None) -> dict`: create goal and return goal state
- `goal.get() -> dict`: get goal status (only one goal can be active at a time)
- `goal.complete() -> dict`: mark goal as completed and get final goal status

## Heartbeat

In prime-agent, agents can create heartbeats to wake themselves up after a given period of time with remembered instructions, recurrently on a given schedule.

- `rlm_heartbeat.create(instruction: str, interval: str | None = None, label: str | None = None, delivery_mode: Literal["steer", "follow_up"] | None = None) -> dict`: new recurring heartbeat for this session; `interval` is a schedule string (default: every 5 minutes); `delivery_mode`: steer (default) interrupts a busy session's current turn, follow_up waits for it to finish
- `rlm_heartbeat.list(include_inactive: bool = False) -> dict`
- `rlm_heartbeat.update(id: str, instruction: str | None = None, interval: str | None = None, label: str | None = None, status: Literal["pause", "resume"] | None = None, delivery_mode: Literal["steer", "follow_up"] | None = None) -> dict`
- `rlm_heartbeat.delete(id: str) -> dict`

## Artifacts

prime-agent can publish a local file or directory as a private static Hugging Face Space using the signed-in `hf` CLI (`hf auth login`). Published artifacts are private by default.

- `artifact.publish(path: str, *, title: str | None = None, slug: str | None = None, namespace: str | None = None, private: bool = True, update: bool = False) -> dict`: stage and publish an artifact file or folder to a private static Hugging Face Space and return its URL and repo id
- `artifact.list(*, namespace: str | None = None, limit: int = 20) -> dict`: list static artifact Spaces under the namespace
- `artifact.delete(repo_id: str) -> dict`: delete an artifact Space by `namespace/slug`
- `artifact.whoami() -> dict`: inspect the signed-in Hugging Face user, organizations, and default artifact namespace

## MCP

prime-agent has support for programmatic tools that are defined in the MCP format. Their schema is discovered at runtime.

- `mcp.list_tools(server: str) -> list[dict]`: returns tool schemas
- `mcp.call_tool(server: str, tool: str, arguments: dict | None = None) -> Any`
- `mcp.list_plugins(connection_status: str | None = None, limit: int = 50, cursor: str | None = None) -> dict`: one bounded page of the supported-service catalog
- `mcp.search_plugins(query: str, limit: int = 10) -> dict`: bounded catalog search
- `mcp.list_connections() -> list[dict]`: the user's current connections (the dispatch ids)
- `mcp.search_tools(query: str, connection_id: str | None = None, limit: int = 20) -> dict`: search live tool names/descriptions and report the search scope
- `mcp.describe_tool(connection_id: str, tool: str) -> dict`: one live tool's name, description, and inputSchema

## Skills

prime-agent provides multiple executable skills, described by their SKILL.md and executable code. A skill's module can be inspected with `help(<skill>)` or `dir(<skill>)`, and the callable with `inspect.signature(<skill>.<function>)`, if information is missing. The executable code is always pre-imported in the REPL as a programmatic tool, and a callable skill module can be called directly (`await <skill>(...)`).

All programmatic tools described above except for `bash`, `rlm.*`, and `mcp.*` are implemented as executable skills and will be listed again in the dynamic tail of this prompt. Additional executable and non-executable skills may exist as well; non-executable (markdown) skills are documentation read from disk, and each skill is also available as a shell command by the same name.

```

## crates/pa-core/src/tools/ipython.rs

Source: https://github.com/PrimeIntellect-ai/prime-agent/blob/1e2bfc6b204c0e788a5d029886ce68ce9935b8fa/crates/pa-core/src/tools/ipython.rs

SHA-256: `d5d3afa56c007122daff5eee44cf46cdb39a5d44a82d5c32d4d28f4082a465b9`

```
//! The `ipython` tool: persistent Python REPL execution through a kernel —
//! the model-facing definition, result text composition, busy-kernel choice,
//! and the rlm bootstrap code. Kernel process management lives behind the
//! [`IpythonKernelProvisioner`] trait, owned by the kernel manager module.

use std::fmt::Write as _;
use std::future::Future;
use std::pin::Pin;
use std::sync::Arc;

use serde_json::json;

use crate::settings::types::DEFAULT_PYTHON_CELL_TIMEOUT_MS;

use crate::tools::busy_wait::{self, SpinAction};

mod diff;
use crate::tools::tool_definition::{
    AbortSignal, ExecutionMode, OnUpdate, ToolContentBlock, ToolDefinition, ToolExecutionResult,
    ToolUpdate,
};
use diff::generate_diff_string;

/// Mime types the model context accepts as images.
pub const IMAGE_MIME_TYPES: [&str; 4] = ["image/jpeg", "image/png", "image/gif", "image/webp"];

/// Mime types the model context accepts as videos (the attach-video skill's formats).
pub const VIDEO_MIME_TYPES: [&str; 2] = ["video/mp4", "video/webm"];

// Kernel execution types

#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub struct KernelErrorInfo {
    pub ename: String,
    pub evalue: String,
    pub traceback: Vec<String>,
}

/// A media attachment loaded into context (e.g. by the attach-image skill).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct KernelAttachment {
    pub mime_type: String,
    pub data: String,
    pub path: Option<String>,
}

#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub enum ExecuteStatus {
    #[default]
    Ok,
    Error,
    Aborted,
}

#[derive(Debug, Clone, Default)]
pub struct ExecuteResult {
    pub status: ExecuteStatus,
    pub stdout: String,
    pub stderr: String,
    pub result: Option<String>,
    pub duration_ms: Option<u64>,
    /// Output that arrived without this cell's id, shown separately.
    pub background_output: Option<String>,
    pub error: Option<KernelErrorInfo>,
    pub attachments: Vec<KernelAttachment>,
    /// File edits displayed by this cell, in order.
    pub diffs: Vec<crate::kernel::shared::KernelDiffDisplay>,
    /// Agent messages sent from this cell, in order (TS
    /// `sentAgentMessages` on the tool-result details).
    pub sent_agent_messages: Vec<crate::kernel::shared::KernelSentAgentMessage>,
    /// The `bash()` commands this cell started, summarized for display
    /// (`bashCommands` on the tool-result details).
    pub bash_commands: Option<crate::kernel::shared::KernelBashCommands>,
    /// The cell's `rlm.session.messages` reads (`transcriptReads` on the
    /// tool-result details).
    pub transcript_reads: Vec<serde_json::Value>,
    /// `Some` when this call did not wait for the cell: the wait returned
    /// early (a user/inbox interrupt, or the wait budget) and the cell keeps
    /// running; its completion arrives as a notice.
    pub detached: Option<crate::kernel::shared::DetachedCell>,
    /// The messages the cell's `rlm.inbox.read` calls returned
    /// (`inboxMessages` on the tool-result details).
    pub inbox_messages: Vec<serde_json::Value>,
    /// The cell ended the turn via the sanctioned `rlm.end_turn()` call:
    /// the host marked the execution, and this result terminates the tool
    /// batch (the "turn ended" note on the tool-result text).
    pub ended_turn: bool,
}

/// The wire form of one sent agent message (TS `KernelSentAgentMessage`):
/// `id`, `message`, `deliveryStatus`, `receiverRole` when present, and the
/// `target` endpoint (`sessionName` only when present).
#[must_use]
pub fn sent_agent_message_json(
    sent: &crate::kernel::shared::KernelSentAgentMessage,
) -> serde_json::Value {
    use crate::kernel::shared::{SentAgentMessageTarget, SentDeliveryStatus};
    let crate::kernel::shared::KernelSentAgentMessage {
        id,
        message,
        delivery_status,
        receiver_role,
        target:
            SentAgentMessageTarget {
                active_session_id,
                session_id,
                session_name,
            },
    } = sent;
    let delivery = match delivery_status {
        SentDeliveryStatus::Delivered => "delivered",
        SentDeliveryStatus::Queued => "queued",
    };
    let mut value = json!({
        "id": id,
        "message": message,
        "deliveryStatus": delivery,
        "target": {
            "activeSessionId": active_session_id,
            "sessionId": session_id,
        },
    });
    if let Some(role) = receiver_role {
        value["receiverRole"] = json!(role.as_str());
    }
    if let Some(name) = session_name {
        value["target"]["sessionName"] = json!(name);
    }
    value
}

pub type StreamHandler = Arc<dyn Fn(&str, &'static str) + Send + Sync>;
pub type StreamFn = Option<StreamHandler>;

pub type LateSentAgentMessageHandler =
    std::sync::Arc<dyn Fn(&str, crate::kernel::shared::KernelSentAgentMessage) + Send + Sync>;

pub struct KernelExecuteOptions {
    pub signal: Option<AbortSignal>,
    /// The model's per-call `timeout`, clamped to the allowed range; `None`
    /// keeps the session's default limit.
    pub timeout_ms: Option<u64>,
    /// Streams cell output while the cell runs.
    pub on_stream: StreamFn,
    pub on_late_sent_agent_message: Option<crate::kernel::shared::LateSentAgentMessageCallback>,
}

type ExecuteCellFuture = Pin<Box<dyn Future<Output = anyhow::Result<ExecuteResult>> + Send>>;

/// A running kernel able to execute code cells.
pub trait KernelExecutor: Send + Sync {
    /// Execute one cell in the persistent kernel.
    fn execute(&self, code: &str, options: KernelExecuteOptions) -> ExecuteCellFuture;
}

/// Startup progress handler (TS: `KernelBootstrapProgressHandler`).
pub type BootstrapProgressHandler = Arc<dyn Fn(&str) + Send + Sync>;

type EnsureFuture = Pin<Box<dyn Future<Output = anyhow::Result<Box<dyn KernelExecutor>>> + Send>>;

/// Owns the lazy create+start+bootstrap of one session's Python kernel.
/// Implementations memoize one running kernel (concurrent `ensure` calls await
/// the same in-flight startup; a failed startup clears the memo), and `kill`
/// terminates the kernel losing all in-memory state. Object-safe on purpose.
pub trait IpythonKernelProvisioner: Send + Sync {
    /// Start (or reuse) the kernel; resolves once it is ready to execute.
    fn ensure(
        &self,
        on_progress: Option<BootstrapProgressHandler>,
        signal: Option<AbortSignal>,
    ) -> EnsureFuture;

    /// Kill the kernel immediately, losing all in-memory state.
    fn kill(&self) -> Pin<Box<dyn Future<Output = ()> + Send>>;
    /// Stop the backgrounded cell `cell_id` and resolve once it settled or
    /// its kernel was retired for ignoring the interrupt.
    fn stop_cell(&self, cell_id: &str) -> Pin<Box<dyn Future<Output = CellStop> + Send>>;
    /// Whether the kernel this provisioner serves restarted because a
    /// forced stop retired its predecessor (a cell that ignored its stop
    /// interrupt); reading takes the note, so exactly one foreground
    /// result reports the restart.
    fn take_kernel_restart_note(&self) -> bool {
        false
    }

    fn has_background_work(&self) -> bool {
        false
    }
}

/// The outcome of a `stop_cell` request.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum CellStop {
    /// No backgrounded cell with that id is running.
    NotRunning,
    /// The cell stopped on its interrupt.
    Stopped,
    /// The cell ignored its interrupt, so its kernel was retired.
    KernelRetired,
}

pub fn kernel_restart_notice() -> &'static str {
    "<ipython_kernel_reset>\nThe Python kernel was restarted after a previous interrupted cell kept running. Variables, imports, async tasks, and open resources from before the restart are no longer available; recreate them before using them.\n</ipython_kernel_reset>"
}

// Tool definition

/// Turn supported kernel media attachments into content blocks (images then
/// videos), shared by both the foreground tool result and the background
/// completion notice so the two lanes stay in lockstep.
#[must_use]
pub fn media_blocks_from_attachments(attachments: &[KernelAttachment]) -> Vec<ToolContentBlock> {
    let mut blocks = image_blocks_from_attachments(attachments);
    blocks.extend(video_blocks_from_attachments(attachments));
    blocks
}

/// Turn kernel image attachments into image blocks; non-images are dropped.
pub fn image_blocks_from_attachments(attachments: &[KernelAttachment]) -> Vec<ToolContentBlock> {
    attachments
        .iter()
        .filter(|a| IMAGE_MIME_TYPES.contains(&a.mime_type.as_str()))
        .map(|a| ToolContentBlock::Image {
            data: a.data.clone(),
            mime_type: a.mime_type.clone(),
        })
        .collect()
}

/// Turn kernel video attachments into video blocks; non-videos are dropped.
pub fn video_blocks_from_attachments(attachments: &[KernelAttachment]) -> Vec<ToolContentBlock> {
    attachments
        .iter()
        .filter(|a| VIDEO_MIME_TYPES.contains(&a.mime_type.as_str()))
        .map(|a| ToolContentBlock::Video {
            data: a.data.clone(),
            mime_type: a.mime_type.clone(),
        })
        .collect()
}

fn format_execute_text(result: &ExecuteResult, background_output: Option<&str>) -> String {
    if let Some(detached) = &result.detached {
        // The detach note rides the foreground result; the settled output
        // under it is the cell's partial text.
        let mut text = settled_cell_output_text(result, background_output);
        text.push_str(if text.is_empty() { "" } else { "\n" });
        text.push_str(&background_cell_message(detached));
        return text;
    }
    settled_cell_output_text(result, background_output)
}

/// The settled-output text of one cell: stdout, stderr, the result value,
/// a failed cell's failure, and the bounded unattributed background
/// output. The composition the foreground tool result and the background
/// completion notice share (the foreground appends its own detach and
/// kernel-restart notes on top). A failure renders its traceback, or its
/// error name and value when the traceback is empty — a host-generated
/// stop (an ignored cancel retiring the kernel) has no traceback, so its
/// cause must reach the model text, never only the structured details.
#[must_use]
pub fn settled_cell_output_text(result: &ExecuteResult, background_output: Option<&str>) -> String {
    let mut text = result.stdout.clone();
    let mut push = |part: &str| {
        if !part.is_empty() {
            text.push_str(if text.is_empty() { "" } else { "\n" });
            text.push_str(part);
        }
    };
    push(&result.stderr);
    if let Some(result_text) = &result.result {
        push(result_text);
    }
    if let Some(error) = &result.error {
        if error.traceback.is_empty() {
            push(&format!("{}: {}", error.ename, error.evalue));
        } else {
            push(&error.traceback.join("\n"));
        }
    }
    if let Some(background) = background_output {
        let separator = if text.is_empty() { "" } else { "\n" };
        let _ = write!(
            text,
            "{separator}[background output (unattributed)]\n{background}"
        );
    }
    text
}

/// Merge one settled cell's structured details into `details`: the
/// bash-command summary, transcript reads, the error fields, rendered
/// diffs, and sent-agent-message receipts. The composition the foreground
/// tool result and the background completion notice share; the callers add
/// their own identity keys (status, ids, restarts) around it.
pub fn settled_cell_details(details: &mut serde_json::Value, result: &ExecuteResult) {
    if let Some(bash) = &result.bash_commands {
        details["bashCommands"] = json!({
            "first": bash.first,
            "count": bash.count,
            "lines": bash.lines,
        });
    }
    if !result.transcript_reads.is_empty() {
        details["transcriptReads"] = json!(result.transcript_reads);
    }
    if let Some(error) = &result.error {
        details["error"] = json!({
            "ename": error.ename,
            "evalue": error.evalue,
            "traceback": error.traceback,
        });
        details["errorEname"] = json!(error.ename);
    }
    if !result.diffs.is_empty() {
        details["diffs"] = json!(result
            .diffs
            .iter()
            .map(|diff| {
                let start_line = diff
                    .start_line
                    .and_then(|line| usize::try_from(line).ok())
                    .unwrap_or(1);
                json!({
                    "path": diff.path,
                    "diff": generate_diff_string(&diff.old_str, &diff.new_str, 4, start_line),
                })
            })
            .collect::<Vec<_>>());
    }
    if !result.attachments.is_empty() {
        details["attachments"] = json!(result
            .attachments
            .iter()
            .map(|attachment| {
                let mut row = serde_json::Map::new();
                row.insert("mimeType".to_string(), json!(attachment.mime_type));
                if let Some(path) = &attachment.path {
                    row.insert("path".to_string(), json!(path));
                }
                row.insert(
                    "bytes".to_string(),
                    json!(base64_byte_length(&attachment.data)),
                );
                serde_json::Value::Object(row)
            })
            .collect::<Vec<_>>());
    }
    if !result.sent_agent_messages.is_empty() {
        details["sentAgentMessages"] = json!(result
            .sent_agent_messages
            .iter()
            .map(sent_agent_message_json)
            .collect::<Vec<_>>());
    }
}

/// Decoded byte length of a base64 payload, without materializing it.
fn base64_byte_length(data: &str) -> u64 {
    let padding = if data.ends_with("==") {
        2
    } else {
        u64::from(data.ends_with('='))
    };
    (data.len() as u64 * 3 / 4).saturating_sub(padding)
}

/// Append `chunk` to `buffer` while keeping at most the trailing `max_chars`
/// Unicode scalar values so live tool-update snapshots stay bounded.
fn append_stream_tail(buffer: &mut String, chunk: &str, max_chars: usize) {
    if max_chars == 0 {
        buffer.clear();
        return;
    }
    buffer.push_str(chunk);
    let total_chars = buffer.chars().count();
    if total_chars > max_chars {
        let drop_chars = total_chars - max_chars;
        if let Some((byte_idx, _)) = buffer.char_indices().nth(drop_chars) {
            buffer.drain(..byte_idx);
        }
    }
}

/// Build an `on_stream` callback that accumulates output chunks into a
/// tail-capped buffer and emits each cumulative snapshot via `on_update`.
fn cumulative_stream_handler(on_update: OnUpdate, max_chars: usize) -> StreamHandler {
    let accumulated = std::sync::Mutex::new(String::new());
    Arc::new(move |chunk: &str, _stream: &'static str| {
        let snapshot = {
            let mut buffer = accumulated
                .lock()
                .unwrap_or_else(std::sync::PoisonError::into_inner);
            append_stream_tail(&mut buffer, chunk, max_chars);
            buffer.clone()
        };
        on_update(ToolUpdate {
            content: vec![ToolContentBlock::text(snapshot)],
            details: Some(json!({ "status": "ok" })),
        });
    })
}

/// The model-facing note for a call that returned early while its cell keeps
/// running (the auto-background): names the cause, the cell, and the
/// completion contract — a new cell can run while it waits at an await
/// point, the completion arrives as a notice, and backgrounded work is
/// stoppable.
fn background_cell_message(detached: &crate::kernel::shared::DetachedCell) -> String {
    use crate::kernel::shared::DetachReason;
    let cause = match detached.reason {
        DetachReason::Interrupted => "A new message interrupted the wait".to_string(),
        DetachReason::WaitBudget(ms) => {
            format!(
                "The cell outlived this call's {} wait budget",
                humanize_ms(ms)
            )
        }
    };
    format!(
        "{cause}; the cell was auto-backgrounded (cell {}) and keeps running — nothing was killed. \
Answer the incoming message or continue the turn: a new cell can run while it waits at an await \
point, but not while it runs synchronous code. Read the cell's results only after its completion notice arrives (the inbox carries it, or a full \
session row when it carries rich output). The user can cancel \
backgrounded work; a cell that ignores the cancel's interrupt has its kernel retired, which may \
lose unsnapshotted state.",
        detached.cell_id
    )
}

/// Milliseconds as one plain reading: whole seconds when the value divides,
/// a decimal otherwise, raw milliseconds under one second.
fn humanize_ms(ms: u64) -> String {
    if ms < 1000 {
        format!("{ms}ms")
    } else if ms.is_multiple_of(1000) {
        format!("{}s", ms / 1000)
    } else {
        format!("{}.{:03}s", ms / 1000, ms % 1000)
    }
}

async fn execute_cell(
    provisioner: &dyn IpythonKernelProvisioner,
    report_startup_progress: BootstrapProgressHandler,
    code: &str,
    execute: KernelExecuteOptions,
) -> anyhow::Result<(ExecuteResult, bool)> {
    let manager = provisioner
        .ensure(Some(report_startup_progress), execute.signal.clone())
        .await?;
    let result = manager.execute(code, execute).await?;
    // A forced-stop retirement (an ignored cancel interrupt) revived a fresh
    // kernel under this call: the note rides this foreground result, once.
    Ok((result, provisioner.take_kernel_restart_note()))
}

pub struct IpythonToolOptions {
    /// Shared provisioner owning the kernel lifecycle.
    pub provisioner: Arc<dyn IpythonKernelProvisioner>,
    pub on_late_sent_agent_message: Option<LateSentAgentMessageHandler>,
    pub spin_detector: Option<busy_wait::BusyWaitSpinDetectorHandle>,
}

pub fn ipython_tool_schema() -> serde_json::Value {
    json!({
        "type": "object",
        "required": ["code"],
        "properties": {
            "code": {
                "type": "string",
                "description": "Python code to execute in the persistent Python REPL. Use the target project's own environment for project imports, tests, scripts, CLIs, and dependency checks instead of direct kernel imports."
            },
            "timeout": {
                "type": "integer",
                "description": format!(
                    "Seconds this call waits before auto-backgrounding a still-running cell (default {} unless the user configured otherwise, max {PYTHON_REPL_TIMEOUT_MAX_S}). The cell keeps running and its completion notice arrives in the inbox, or as a full session row when it carries rich output.",
                    DEFAULT_PYTHON_CELL_TIMEOUT_MS / 1000
                )
            },
            "stop_cell": {
                "type": "string",
                "description": "Id of a backgrounded cell to stop before this code runs, as named in a KernelBusy refusal or in the cell's auto-background notice. The cell is interrupted; if it ignores the interrupt, the kernel restarts and unsnapshotted state is lost."
            }
        }
    })
}

/// The largest per-call `timeout` the model may pass, in seconds.
pub const PYTHON_REPL_TIMEOUT_MAX_S: u64 = 180;

/// The model's `timeout` argument as a cell limit in milliseconds, clamped to
/// 1..=[`PYTHON_REPL_TIMEOUT_MAX_S`] seconds.
fn timeout_arg_ms(params: &serde_json::Value) -> Option<u64> {
    let seconds = params.get("timeout")?.as_f64()?;
    Some((seconds as u64).clamp(1, PYTHON_REPL_TIMEOUT_MAX_S) * 1000)
}

#[must_use]
pub fn ipython_tool_description() -> &'static str {
    "Execute Python code in a persistent Python REPL. Top-level `await` is supported. Variables, imports, and loaded data persist across calls, and are revived on a best-effort basis when a session is resumed (objects that cannot be serialized are dropped and reported). Long-running cells, awaiting a handle, and waits (`await asyncio.sleep(...)` or `time.sleep(...)`) keep the turn open; prefer `await asyncio.sleep(...)` over blocking `time.sleep(...)` and prefer awaiting handles or completion notices for background work. Run shell commands with `bash('cmd')` / `await bash('cmd')`. Project imports, tests, scripts, CLIs, and dependency checks should run through the target project's own environment."
}

#[tracing::instrument(
    level = "debug",
    name = "tool_ipython_execute",
    skip(options, on_update, on_late_sent_agent_message)
    fields(code),
)]
pub async fn execute_ipython(
    options: &IpythonToolOptions,
    code: &str,
    timeout_ms: Option<u64>,
    signal: Option<AbortSignal>,
    on_update: Option<OnUpdate>,
    on_late_sent_agent_message: Option<crate::kernel::shared::LateSentAgentMessageCallback>,
) -> anyhow::Result<ToolExecutionResult> {
    let report_startup_progress: BootstrapProgressHandler = {
        let on_update = on_update.clone();
        Arc::new(move |message: &str| {
            if let Some(on_update) = &on_update {
                on_update(ToolUpdate {
                    content: vec![ToolContentBlock::text(message.to_string())],
                    details: Some(json!({ "status": "starting" })),
                });
            }
        })
    };

    // Stream cumulative cell output snapshots as in-flight updates so
    // replacing consumers (ACP tool_call_update and TUI tool cards) show the
    // full output so far rather than only the latest chunk.
    let stream_update: StreamFn = on_update.clone().map(|on_update| {
        cumulative_stream_handler(on_update, crate::kernel::shared::DEFAULT_MAX_OUTPUT_CHARS)
    });

    let result = execute_cell(
        options.provisioner.as_ref(),
        report_startup_progress,
        code,
        KernelExecuteOptions {
            signal,
            timeout_ms,
            on_stream: stream_update,
            on_late_sent_agent_message,
        },
    )
    .await;

    // The full context chain, not just the outermost layer: a bare top-level
    // message hides the actual cause of kernel failures.
    let (r, kernel_restarted) = result.map_err(|err| anyhow::anyhow!("{err:#}"))?;

    let mut text = format_execute_text(&r, r.background_output.as_deref());
    if kernel_restarted {
        text = if text.is_empty() {
            kernel_restart_notice().to_string()
        } else {
            format!("{}\n\n{}", kernel_restart_notice(), text)
        };
    }
    // The sanctioned turn-end confirmation: short, and it lands in the
    // transcript for replay of the ended turn.
    let spin_action = observe_spin(options, code);
    if r.ended_turn {
        let separator = if text.is_empty() { "" } else { "\n" };
        let _ = write!(text, "{separator}turn ended");
    }
    let spin_note = match spin_action {
        SpinAction::None => "",
        SpinAction::Warn => busy_wait::SPIN_WARNING_MESSAGE,
        SpinAction::EndTurn => busy_wait::SPIN_END_TURN_MESSAGE,
    };
    if !spin_note.is_empty() {
        let separator = if text.is_empty() { "" } else { "\n" };
        let _ = write!(text, "{separator}{spin_note}");
    }

    let mut content = vec![ToolContentBlock::text(text)];
    content.extend(media_blocks_from_attachments(&r.attachments));

    let status = match r.status {
        ExecuteStatus::Ok => "ok",
        ExecuteStatus::Aborted => "aborted",
        ExecuteStatus::Error => "error",
    };
    let mut details = json!({
        "status": status,
        "kernelRestarted": kernel_restarted,
    });
    if let Some(duration) = r.duration_ms {
        details["durationMs"] = json!(duration);
    }
    if !r.stdout.is_empty() {
        details["stdout"] = json!(r.stdout);
    }
    if !r.stderr.is_empty() {
        details["stderr"] = json!(r.stderr);
    }
    if let Some(result_text) = &r.result {
        details["result"] = json!(result_text);
    }
    if !r.inbox_messages.is_empty() {
        details["inboxMessages"] = json!(r.inbox_messages);
    }
    if let Some(background) = &r.background_output {
        details["backgroundOutput"] = json!(background);
    }
    settled_cell_details(&mut details, &r);

    // The flagged cell ends the turn: the batch rule terminates the run's
    // turn once every call in the message has executed.
    Ok(ToolExecutionResult {
        content,
        details: Some(details),
        is_error: r.status == ExecuteStatus::Error || r.status == ExecuteStatus::Aborted,
        terminate: (r.ended_turn || spin_action == SpinAction::EndTurn).then_some(true),
    })
}

fn observe_spin(options: &IpythonToolOptions, code: &str) -> busy_wait::SpinAction {
    let Some(detector) = options.spin_detector.as_ref() else {
        return SpinAction::None;
    };
    let has_bg_work = options.provisioner.has_background_work();
    let mut detector = detector
        .lock()
        .unwrap_or_else(std::sync::PoisonError::into_inner);
    detector.observe(code, has_bg_work)
}

/// The `python_repl` tool definition: exact name, schema, and description.
#[must_use]
pub fn create_ipython_tool_definition(_cwd: &str, options: IpythonToolOptions) -> ToolDefinition {
    let options = Arc::new(options);
    let execute: crate::tools::tool_definition::ExecuteFn = {
        let options = options;
        Arc::new(move |tool_call_id, params, signal, on_update| {
            let options = options.clone();
            let on_late_sent_agent_message =
                options.on_late_sent_agent_message.as_ref().map(|handler| {
                    let handler = std::sync::Arc::clone(handler);
                    let tool_call_id = tool_call_id.to_string();
                    std::sync::Arc::new(move |message| handler(&tool_call_id, message))
                        as crate::kernel::shared::LateSentAgentMessageCallback
                });
            Box::pin(async move {
                let code = params
                    .get("code")
                    .and_then(serde_json::Value::as_str)
                    .ok_or_else(|| anyhow::anyhow!("python_repl tool requires a code string"))?
                    .to_string();
                let stop_cell_id = match params.get("stop_cell") {
                    None | Some(serde_json::Value::Null) => None,
                    Some(serde_json::Value::String(cell_id)) => {
                        (!cell_id.trim().is_empty()).then_some(cell_id.as_str())
                    }
                    Some(_) => anyhow::bail!("python_repl stop_cell must be a string"),
                };
                let stop_note = match stop_cell_id {
                    None => None,
                    Some(cell_id) => Some(match options.provisioner.stop_cell(cell_id).await {
                        CellStop::NotRunning => anyhow::bail!(
                            "No running backgrounded cell '{cell_id}', so this cell did not run."
                        ),
                        CellStop::Stopped => format!("Stopped cell '{cell_id}'."),
                        CellStop::KernelRetired => format!(
                            "Cell '{cell_id}' ignored the interrupt; the kernel restarted and unsnapshotted state was lost."
                        ),
                    }),
                };
                let result = execute_ipython(
                    &options,
                    &code,
                    timeout_arg_ms(&params),
                    signal,
                    on_update,
                    on_late_sent_agent_message,
                )
                .await;
                let Some(note) = stop_note else {
                    return result;
                };
                let mut result = result.map_err(|err| anyhow::anyhow!("{note}\n{err:#}"))?;
                if let Some(ToolContentBlock::Text { text }) = result.content.first_mut() {
                    *text = if text.is_empty() {
                        note
                    } else {
                        format!("{note}\n{text}")
                    };
                }
                Ok(result)
            })
        })
    };
    ToolDefinition {
        name: pa_types::ai::PYTHON_TOOL_NAME.to_string(),
        label: pa_types::ai::PYTHON_TOOL_NAME.to_string(),
        description: ipython_tool_description().to_string(),
        prompt_snippet:
            "python_repl - persistent Python REPL for code, state, and bash() orchestration"
                .to_string(),
        // The kernel is single-threaded; calls must not run in parallel.
        execution_mode: Some(ExecutionMode::Sequential),
        parameters: ipython_tool_schema(),
        prepare_arguments: None,
        execute,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn timeout_arg_is_clamped_to_the_allowed_range() {
        assert_eq!(timeout_arg_ms(&json!({ "code": "" })), None);
        assert_eq!(timeout_arg_ms(&json!({ "timeout": 5 })), Some(5_000));
        assert_eq!(timeout_arg_ms(&json!({ "timeout": 0 })), Some(1_000));
        assert_eq!(
            timeout_arg_ms(&json!({ "timeout": 3600 })),
            Some(PYTHON_REPL_TIMEOUT_MAX_S * 1000)
        );
    }

    #[test]
    fn video_blocks_keep_only_video_attachments() {
        let attachment = |mime_type: &str| KernelAttachment {
            mime_type: mime_type.to_string(),
            data: "QQ==".to_string(),
            path: None,
        };
        assert_eq!(
            video_blocks_from_attachments(&[
                attachment("image/png"),
                attachment("video/mp4"),
                attachment("application/pdf"),
                attachment("video/webm"),
            ]),
            vec![
                ToolContentBlock::Video {
                    data: "QQ==".to_string(),
                    mime_type: "video/mp4".to_string(),
                },
                ToolContentBlock::Video {
                    data: "QQ==".to_string(),
                    mime_type: "video/webm".to_string(),
                },
            ]
        );
    }

    #[test]
    fn humanize_ms_pads_the_millisecond_remainder() {
        assert_eq!(humanize_ms(500), "500ms");
        assert_eq!(humanize_ms(2000), "2s");
        assert_eq!(humanize_ms(60_000), "60s");
        assert_eq!(humanize_ms(1500), "1.500s");
        // A sub-100ms remainder must not read as tenths: 60.005s, not 60.5s.
        assert_eq!(humanize_ms(60_005), "60.005s");
    }

    #[test]
    fn sent_agent_message_json_matches_ts_wire_shape() {
        let sent = crate::kernel::shared::KernelSentAgentMessage {
            id: "agentmsg_1".to_string(),
            message: "Ping.\nThen report back.".to_string(),
            delivery_status: crate::kernel::shared::SentDeliveryStatus::Delivered,
            receiver_role: Some(crate::kernel::shared::ReceiverRole::Parent),
            target: crate::kernel::shared::SentAgentMessageTarget {
                active_session_id: "worker-active".to_string(),
                session_id: "worker-session".to_string(),
                session_name: Some("Worker".to_string()),
            },
        };
        assert_eq!(
            sent_agent_message_json(&sent),
            json!({
                "id": "agentmsg_1",
                "message": "Ping.\nThen report back.",
                "deliveryStatus": "delivered",
                "receiverRole": "parent",
                "target": {
                    "activeSessionId": "worker-active",
                    "sessionId": "worker-session",
                    "sessionName": "Worker",
                },
            })
        );
        // The queued receipt without a role or session name omits both.
        let queued = crate::kernel::shared::KernelSentAgentMessage {
            id: "agentmsg_2".to_string(),
            message: "Ping.".to_string(),
            delivery_status: crate::kernel::shared::SentDeliveryStatus::Queued,
            receiver_role: None,
            target: crate::kernel::shared::SentAgentMessageTarget {
                active_session_id: "a1".to_string(),
                session_id: "s1".to_string(),
                session_name: None,
            },
        };
        assert_eq!(
            sent_agent_message_json(&queued),
            json!({
                "id": "agentmsg_2",
                "message": "Ping.",
                "deliveryStatus": "queued",
                "target": { "activeSessionId": "a1", "sessionId": "s1" },
            })
        );
    }

    #[test]
    fn settled_cell_details_records_image_and_video_attachments() {
        let mut details = json!({ "status": "ok" });
        let result = ExecuteResult {
            attachments: vec![
                KernelAttachment {
                    mime_type: "image/png".to_string(),
                    data: "AAAA".to_string(),
                    path: Some("/tmp/plot.png".to_string()),
                },
                KernelAttachment {
                    mime_type: "video/mp4".to_string(),
                    data: "BBBBBBBB".to_string(),
                    path: None,
                },
            ],
            ..ExecuteResult::default()
        };
        settled_cell_details(&mut details, &result);
        assert_eq!(
            details["attachments"],
            json!([
                { "mimeType": "image/png", "path": "/tmp/plot.png", "bytes": 3 },
                { "mimeType": "video/mp4", "bytes": 6 },
            ])
        );
    }

    #[test]
    fn cumulative_stream_handler_accumulates_and_tail_caps_utf8_snapshots() {
        let seen = Arc::new(std::sync::Mutex::new(Vec::<String>::new()));
        let on_update: OnUpdate = Arc::new({
            let seen = Arc::clone(&seen);
            move |update: ToolUpdate| {
                let text = update
                    .content
                    .into_iter()
                    .find_map(|block| match block {
                        ToolContentBlock::Text { text } => Some(text),
                        _ => None,
                    })
                    .unwrap_or_default();
                seen.lock().unwrap().push(text);
            }
        });

        let handler = cumulative_stream_handler(on_update, 8);
        handler("ab", "stdout");
        handler("cdé", "stdout");
        handler("12345", "stderr");

        assert_eq!(
            *seen.lock().unwrap(),
            vec![
                "ab".to_string(),
                "abcdé".to_string(),
                "cdé12345".to_string()
            ]
        );
    }

    #[tokio::test]
    async fn stop_cell_empty_whitespace_or_null_is_ignored_while_non_empty_unknown_and_non_string_fail(
    ) {
        use std::sync::{Arc, Mutex};

        struct RecordingKernel {
            events: Arc<Mutex<Vec<String>>>,
        }
        impl KernelExecutor for RecordingKernel {
            fn execute(&self, code: &str, _options: KernelExecuteOptions) -> ExecuteCellFuture {
                self.events.lock().unwrap().push(format!("execute:{code}"));
                Box::pin(async {
                    Ok(ExecuteResult {
                        stdout: "ok".to_string(),
                        ..Default::default()
                    })
                })
            }
        }
        struct IdleRecordingProvisioner {
            events: Arc<Mutex<Vec<String>>>,
        }
        impl IpythonKernelProvisioner for IdleRecordingProvisioner {
            fn ensure(
                &self,
                _on_progress: Option<BootstrapProgressHandler>,
                _signal: Option<crate::tools::tool_definition::AbortSignal>,
            ) -> Pin<Box<dyn Future<Output = anyhow::Result<Box<dyn KernelExecutor>>> + Send>>
            {
                let kernel: Box<dyn KernelExecutor> = Box::new(RecordingKernel {
                    events: Arc::clone(&self.events),
                });
                Box::pin(async move { Ok(kernel) })
            }
            fn kill(&self) -> Pin<Box<dyn Future<Output = ()> + Send>> {
                Box::pin(async {})
            }
            fn stop_cell(&self, cell_id: &str) -> Pin<Box<dyn Future<Output = CellStop> + Send>> {
                self.events.lock().unwrap().push(format!("stop:{cell_id}"));
                Box::pin(async { CellStop::NotRunning })
            }
        }

        let events = Arc::new(Mutex::new(Vec::new()));
        let options = IpythonToolOptions {
            provisioner: Arc::new(IdleRecordingProvisioner {
                events: Arc::clone(&events),
            }),
            on_late_sent_agent_message: None,
            spin_detector: None,
        };
        let definition = create_ipython_tool_definition("", options);

        for (label, value) in [
            ("empty", json!("")),
            ("whitespace", json!("   \t ")),
            ("null", serde_json::Value::Null),
        ] {
            let result = (definition.execute)(
                label,
                json!({ "code": format!("print('{label}')"), "stop_cell": value }),
                None,
                None,
            )
            .await
            .unwrap_or_else(|err| panic!("{label} stop_cell should be ignored: {err}"));
            assert_eq!(
                result.details.as_ref().expect("details")["status"],
                json!("ok"),
                "{label}"
            );
        }
        assert_eq!(
            *events.lock().unwrap(),
            vec![
                "execute:print('empty')".to_string(),
                "execute:print('whitespace')".to_string(),
                "execute:print('null')".to_string(),
            ]
        );

        let err = (definition.execute)(
            "bad-id",
            json!({ "code": "1 + 1", "stop_cell": "bad-id" }),
            None,
            None,
        )
        .await
        .expect_err("unknown non-empty stop_cell must still fail");
        assert_eq!(
            err.to_string(),
            "No running backgrounded cell 'bad-id', so this cell did not run."
        );

        let non_str = (definition.execute)(
            "non-str",
            json!({ "code": "1 + 1", "stop_cell": 42 }),
            None,
            None,
        )
        .await
        .expect_err("non-string stop_cell must fail");
        assert_eq!(
            non_str.to_string(),
            "python_repl stop_cell must be a string"
        );
    }

    #[tokio::test]
    async fn ipython_busy_wait_streak_warns_at_four_and_ends_the_turn_at_six() {
        use crate::tools::busy_wait::{
            BusyWaitSpinDetector, SpinAction, SPIN_END_TURN_MESSAGE, SPIN_WARNING_MESSAGE,
        };
        use std::sync::{Arc, Mutex};

        struct EchoKernel;
        impl KernelExecutor for EchoKernel {
            fn execute(&self, code: &str, _options: KernelExecuteOptions) -> ExecuteCellFuture {
                let code = code.to_string();
                Box::pin(async move {
                    Ok(ExecuteResult {
                        stdout: code,
                        ..Default::default()
                    })
                })
            }
        }
        struct BusyProvisioner;
        impl IpythonKernelProvisioner for BusyProvisioner {
            fn ensure(
                &self,
                _on_progress: Option<BootstrapProgressHandler>,
                _signal: Option<crate::tools::tool_definition::AbortSignal>,
            ) -> Pin<Box<dyn Future<Output = anyhow::Result<Box<dyn KernelExecutor>>> + Send>>
            {
                let kernel: Box<dyn KernelExecutor> = Box::new(EchoKernel);
                Box::pin(async move { Ok(kernel) })
            }
            fn kill(&self) -> Pin<Box<dyn Future<Output = ()> + Send>> {
                Box::pin(async {})
            }
            fn stop_cell(&self, _cell_id: &str) -> Pin<Box<dyn Future<Output = CellStop> + Send>> {
                Box::pin(async { CellStop::NotRunning })
            }
            fn has_background_work(&self) -> bool {
                true
            }
        }

        let detector = Arc::new(Mutex::new(BusyWaitSpinDetector::new()));
        let provisioner: Arc<BusyProvisioner> = Arc::new(BusyProvisioner);
        let options = IpythonToolOptions {
            provisioner: Arc::clone(&provisioner) as Arc<dyn IpythonKernelProvisioner>,
            on_late_sent_agent_message: None,
            spin_detector: Some(Arc::clone(&detector)),
        };
        let definition = create_ipython_tool_definition("", options);

        let run_cell = |code: &'static str| {
            let definition = definition.clone();
            async move {
                (definition.execute)("call", json!({ "code": code }), None, None)
                    .await
                    .expect("the tool call settles")
            }
        };

        for expects_warning in [false, false, false, true, false] {
            let result = run_cell("print('idle-a')").await;
            let text = result
                .content
                .first()
                .and_then(ToolContentBlock::as_text)
                .expect("the result carries text");
            assert_eq!(result.terminate, None);
            if expects_warning {
                assert!(text.contains(SPIN_WARNING_MESSAGE), "text: {text:?}");
            } else {
                assert!(!text.contains(SPIN_WARNING_MESSAGE), "text: {text:?}");
            }
        }

        let result = run_cell("print('idle-b')").await;
        let text = result
            .content
            .first()
            .and_then(ToolContentBlock::as_text)
            .expect("the result carries text");
        assert!(text.contains(SPIN_END_TURN_MESSAGE), "text: {text:?}");
        assert_eq!(result.terminate, Some(true));
        assert!(provisioner.has_background_work());
        assert_eq!(detector.lock().unwrap().streak(), 0);
        assert_eq!(
            detector
                .lock()
                .unwrap()
                .observe("msgs = await rlm.inbox.read()", true),
            SpinAction::None
        );
    }
}

```
