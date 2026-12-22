# Phistory Agent Guide

Phistory archives versioned system prompt snapshots from agent CLIs. It installs a specific CLI release, runs it once through `claude-tap`, captures the prompt-bearing HTTP request, and stores normalized Markdown plus raw trace evidence under `captures/`.

This file is for future coding agents. Read it before changing the project.

## Project Shape

- `phistory/registry.py`: supported agent definitions. Add or adjust CLI support here first.
- `phistory/models.py`: shared dataclasses and type literals for package sources, tap modes, and capture results.
- `phistory/packages.py`: version discovery and installation for public package and release sources.
- `phistory/capture.py`: installs an agent, creates an isolated HOME, runs `claude-tap`, exports `prompt.md`, copies `trace.jsonl`, writes `meta.json`, and normalizes volatile text in prompt Markdown only.
- `phistory/workflow.py`: orchestration for latest captures and backfills.
- `phistory/storage.py`: capture directory preparation, cleanup, trace copying, and metadata writing.
- `phistory/render.py`: regenerates `README.md` from capture metadata.
- `phistory/site.py`: regenerates the single-file static web UI in `index.html`.
- `phistory/static_prompts/`: static prompt extraction for package-embedded prompt strings. It currently targets Claude Code and is structured so other agents can be added later.
- `phistory/cli.py`: CLI entrypoint for `capture`, `backfill`, `extract-static`, `render-index`, and `render-site`.
- `phistory/source_archive.py` and `phistory/source_catalog.json`: separate prompt/tool source-file archives for the 95-agent survey. Existing request integrations are skipped; source archives never fabricate runtime traces. See `docs/harness-sources.md`.
- `tests/`: focused unit and local integration tests for package sources, registry contracts, capture behavior, and rendering.
- `.github/workflows/capture.yml`: daily capture workflow. It runs lint, tests, build, latest captures for actively tracked agents, Claude Code static prompt extraction, rendering, and commits updates. Manual dispatch also runs a fresh smoke capture after committing archives.
- `.github/workflows/backfill.yml`: manually triggered stable-history backfill for all eight downstream atlas agents and MiniMax Code, with explicit version ranges and variants.
- `.github/workflows/recapture-claude-history.yml`: manually triggered, sharded Linux recapture for the complete Claude Code history with remote experiment fetching disabled.
- `.github/workflows/pages.yml`: GitHub Pages deployment for the static site.
- `.github/workflows/archive-sources.yml`: Linux source archival and hash verification, with separate `source-captures/` artifacts and `sources.html` viewer.
- `.github/workflows/capture-selected.yml`: bounded captures and fresh smoke for an explicit list of agents, without running the other integrations.

Generated capture artifacts live in:

```text
captures/<agent>/<version>/variants/<variant>/prompt.md
captures/<agent>/<version>/variants/<variant>/trace.jsonl
captures/<agent>/<version>/variants/<variant>/meta.json
```

`prompt.md` is normalized for human reading and diffs. `trace.jsonl` is raw evidence and should not be rewritten for presentation-only cleanup.
New captures also keep `client.log` with the actual child/proxy stdout and stderr, redacting inherited secrets. Use it to verify optional MCP startup and native fallback conditions rather than inferring them only from tool counts. Older snapshots without this optional log remain valid.

Claude Code captures may also include:

```text
captures/claude-code/<version>/static/candidates.json
captures/claude-code/<version>/static/prompts.json
captures/claude-code/<version>/static/prompts.md
```

`static/candidates.json` is the archived raw candidate set after broad resource filtering. Keep it deterministic and useful for future rematching. `static/prompts.*` is the matched/readable output derived from those candidates and the local catalog in `phistory/static_prompts/catalogs/`.

## Capture Principle

Phistory does not call the real model provider when exporting prompts. It relies on `claude-tap --export-prompt`, which captures the request body and returns a protocol-specific dummy response.

Run all real CLI captures, recaptures, backfills, and smoke captures in Linux GitHub Actions (`ubuntu-latest`). This is the user's standing preference. Local machines may run lint, unit tests with fake CLIs, rendering, and read-only analysis; do not publish locally captured snapshots. macOS paths and shells differ from Linux and must not be interpreted as model or version changes.

New request captures record the actual host platform and GitHub Actions run link in `meta.json.capture_host`. The child CLI's `CI` / `GITHUB_ACTIONS` flags are also set for local probes, so those flags alone are not evidence of CI provenance. Keep the raw trace from the actual Linux run; do not edit a Mac trace to look like Linux.

Dispatch the latest capture on the repository's main branch:

```bash
gh workflow run capture.yml -R DragonnZhang/phistory --ref main
```

For each agent/version/variant, the flow is:

1. Discover versions through `phistory.packages`.
2. Install the exact release into `.phistory-cache/installs/<agent>/<version>/`.
3. Create a temporary isolated HOME and XDG directories.
4. Write only the minimal fake auth/config needed for the CLI to emit a prompt-bearing request.
5. Dispatch the variant's capture driver. Most variants launch `python -m claude_tap run <tap_client> --export-prompt ... -- <agent command>`; interactive surfaces can use a focused driver such as `dsh-web`.
6. Save `prompt.md`, raw `trace.jsonl`, and `meta.json`.
7. For Claude Code, also extract package-embedded static prompt candidates and matched static prompts.
8. Remove temporary tap output unless `--keep-tap` is used.

Do not add direct model API calls to Phistory. The capture boundary is `claude-tap`.

Static prompt extraction is separate from request capture. It parses installed package code, keeps plausible prompt-like string/template candidates, matches known catalog entries by hash or anchor, and writes deterministic Markdown/JSON. Prefer improving general filters and catalog anchors over adding version-specific special cases.

## Supported Agents

Current agents are defined in `phistory/registry.py`:

Claude Code tracks `official-opus-5-6` and `official-sonnet-5-6` from the verified 2.1.354 release. See `docs/research/trace-atlas-models-2026-12-22.md`.

Claude Code also tracks `official-fable-5-2` and `official-mythos-5-2` from `2.1.321`, with the latter retaining `availability=verification-required`. The exact-binary evidence and scoped support boundaries are in `docs/research/trace-atlas-models-2026-11-16.md`.

- `claude-code`: npm package `@anthropic-ai/claude-code`, tap client `claude`; `default` uses transparent
  forward capture with no explicit model or `ANTHROPIC_BASE_URL` override, while `non-official` preserves
  the historical custom-base-URL compatibility path. Both avoid calling the real provider. `official` pins
  `claude-sonnet-5` with forward capture; the fixed-model official
  variants are ordered Fable, Opus, Sonnet, then Haiku: `official-fable-5-1`, `official-fable`, `official-opus-5-5`, `official-opus`,
  `official-opus-4-8`, `official-opus-4-7`, `official`, and `official-haiku` use `claude-fable-5-1`,
  `claude-fable-5`, `claude-opus-5-5[1m]`, `claude-opus-5[1m]`, `claude-opus-4-8[1m]`, `claude-opus-4-7[1m]`, `claude-sonnet-5`,
  and `claude-haiku-4-5`, respectively. `official-sonnet-5-5` adds `claude-sonnet-5-5` from `2.1.284`, before the preserved Sonnet 5 lane.
  `official-haiku-5-5` adds `claude-haiku-5-5` from the earliest verified release `2.1.293`, before the preserved Haiku 4.5 lane. Evidence is in `docs/research/trace-atlas-models-2026-10-09.md`.
  `official-mythos-5-1` and `official-mythos` pin `claude-mythos-5-1` and `claude-mythos-5` from the earliest verified `2.1.296`. Both carry `availability=verification-required`; captures do not verify provider account access. See `docs/research/trace-atlas-models-2026-10-10.md`.
- `codex`: npm package `@openai/codex`, tap client `codex`, fake ChatGPT auth enabled; archives the real default, a `non-official` Qwen3 Coder Plus model-ID lane, plus pinned GPT-6.1 Sol, GPT-6 Astra, GPT-6 Sol, GPT-6 Luna, GPT-5.6 Sol, GPT-5.6 Terra, GPT-5.6 Luna, and GPT-5.5 variants. The retired `gpt-5.6` alias capture remains archived but is hidden from the site because the CLI treated it as unknown local model metadata.
  GPT-6.1 Sol begins at stable `0.159.1`; GPT-6 Luna begins at the already-published `0.157.0-alpha.10` preview. Their support evidence is recorded in `docs/research/trace-atlas-models-2026-10-07.md`.
  GPT-6.1 Terra begins at stable `0.165.0`, the first stable release whose bundled model catalog includes it; the CLI compatibility minimum is not its capture-history boundary.
  The non-official lane pins `qwen3-coder-plus` under the same capture-only transport/auth setup; it measures Codex's non-GPT model fallback, not a live third-party service or a distinct authentication mode. It is ordered after default and before the fixed GPT-model lanes.
  Fixed GPT-model lanes begin at the first Codex CLI release whose bundled model catalog includes that model: 0.125.0 for GPT-5.5, 0.144.0 for the GPT-5.6 family, and 0.153.1 for GPT-6 Astra. GPT-6 Sol begins at the published `0.157.0-alpha.10` preview; stable `0.156.0` has no Sol entry and must not be captured as a valid Sol lane. Use explicit `--include-prerelease` for that initial capture; normal latest captures pick it up once a supporting stable release ships.
- `dsh`: npm package `@deepseek-ai/dsh`, tap client `dsh`, isolated DSH home and forward capture mode; uses a Web RPC driver for default, Standard, PTC, Minimal, and Creator snapshots, plus the headless snapshot.
- `antigravity`: GitHub release asset source `google-antigravity/antigravity-cli`, tap client `agy`, isolated Antigravity config and forward capture mode.
- `grok`: npm package `@xai-official/grok`, tap client `grok`, isolated Grok home and fake xAI API key.
- `minimax-code`: official MiniMax Code desktop updater source, tap client `minimax-code`; Phistory extracts the bundled Mavis runtime, installs matching Linux native dependencies (plus the pinned OpenCode engine for legacy releases), and launches it headlessly through an isolated provider.
- `kimi-code`: npm package `@moonshot-ai/kimi-code`, tap client `kimi-code`, executable `kimi`, isolated Kimi Code config.
- `qwen-code`: npm package `@qwen-code/qwen-code`, first-class tap client `qwen`, Node 22 wrapper, isolated OpenAI-compatible fake provider.
- `qoder`: npm package `@qoder-ai/qodercli`, tap client `qoder`; requires `QODER_PERSONAL_ACCESS_TOKEN` through the repository secret of the same name for startup authentication. Its capture-only bootstrap mocks the availability flag of an existing official Auto catalog entry, leaving all other model metadata and the CLI's default selection intact. This isolates prompt construction from account entitlements; it does not verify live model access. The Node preload is active only with claude-tap's capture marker, leaves the installed CLI unchanged, and records the mock condition in `capture_environment` and `compatibility_patches`. Missing catalog entries still fail normally. Keep this condition visible in downstream methodology and preserve the real emitted request and Linux host provenance.
- `mimo`: npm package `@mimo-ai/cli`, tap client `mimo`, reverse tap mode with OpenAI-compatible provider config.
- `openclaw`: npm package `openclaw`, tap client `openclaw`, Node 24 wrapper, isolated OpenClaw config.
- `hermes`: GitHub release source `NousResearch/hermes-agent`, tap client `hermes`, OpenRouter provider path.
- `kimi`: archived GitHub release source `MoonshotAI/kimi-cli`, tap client `kimi`, isolated Kimi TOML config. Historical captures end at `1.51.0`. The final `1.52.0` release replaced the CLI entry point with a migration notice ([upstream change](https://github.com/MoonshotAI/kimi-cli/pull/2666)), so `track_latest=False` excludes it from default latest capture and CI. Keep its history and explicit backfill support; its successor is `kimi-code`.
- `opencode`: npm package `opencode-ai`, tap client `opencode`, reverse tap mode so opencode can fetch its model registry while the model request is redirected locally.
- `pi`: npm package `@earendil-works/pi-coding-agent`, tap client `pi`, isolated Pi provider config.
- `omp`: npm package `@oh-my-pi/pi-coding-agent` for version discovery, official `can1357/oh-my-pi` release binary for installation, tap client `omp`, isolated Oh My Pi provider config.
- `gemini-cli`: official npm package `@google/gemini-cli`, tap client `gemini`, fake `GEMINI_API_KEY`, transparent forward capture. The default model is not overridden; keeping `GOOGLE_GEMINI_BASE_URL` unset preserves the native API-key prompt surface rather than selecting gateway auth. `GEMINI_CLI_TRUST_WORKSPACE=true` trusts only Phistory's isolated empty work directory and is recorded in capture metadata.
- `goose`, `crush`, `mini-swe-agent`, `nanobot`, and `bub` use generic typed-protocol forward capture and have passed independent fresh Linux smoke captures. Goose selects the OpenAI provider's default model and the platform Developer extension. Crush and mini require an explicitly configured model, recorded in variant dimensions/environment. Nanobot and Bub retain their package's model selection; Bub installs the official `app` extra. Configurations and temporary homes are isolated.
- Jcode, pi-rust, OpenDev, Kilo, Codewhale, Cline, Letta local, Prime Agent, Interpreter, Fibona, CTXAgent, Reasonix, Quorum, Tianshu and Headlong also passed independent fresh Linux smoke captures and track latest. Release bundle installations preserve launchers, native sidecars and resources. Prime's bootstrap provisions its kernel before intercepted capture without model generation. Codewhale preserves its tool-less `exec` default and a separate `auto` variant. Cline's configured Anthropic variant does not stand in for its gateway default. Letta's Cloud default is unavailable to client-side interception; latest captures select the real `local` backend. Interpreter retains its native provider/model configuration: capture-only tap refuses WebSocket upgrades locally with HTTP 426, which activates the product's normal HTTP fallback. Do not override the reserved built-in provider. New candidates remain explicit-selection until their full latest policy passes Linux capture and fresh smoke. See `docs/research/harness95-integration-audit.md`.
- Octomind HTTP, Nausicaa, Trashclaw, MiniAGI think API, CUGA's official hello-tools SDK example, AutoResearchClaw TOPIC_INIT and Inkos configured chat also passed independent fresh Linux smoke captures. Their named API/stage surfaces are recorded explicitly; they do not stand in for every application stage. A native text action grammar can legitimately have zero JSON tools, and Nausicaa puts its instructions in the developer role.
- Cheetahclaws native Ollama and configured Anthropic, OpenManus default Browser Use MCP and explicit core, and OpenAgent's local Store API passed capture and independent fresh Linux smoke. OpenManus logs confirm the browser MCP connected and registered four tools in addition to the four core tools; it did not need to launch a browser for this task. OpenAgent uses local application Basic setup and its normal Store bearer task API, preserving the built-in Store prompt/tools.
- GPT Researcher's Deep Agent, OpenEvolve's official function-minimization example, DeerFlow's configured embedded SDK, Omni-Rewriter's initial analysis stage, nanoMuse, PR-Agent's plain-diff review, DeepAnalyze's native vLLM client and localGPT's native Ollama triage passed independent fresh Linux smoke and track latest. Preserve their stage/example labels: localGPT's triage is not the later RAG main prompt, and Omni's plain dummy stops after the real AnalysisPlan request. DeepAnalyze's initial request genuinely has only a user message, with no system prompt or JSON tools. Source workspace installations retain the repository, select its actual Python project and install declared extra requirements without replacing native task construction.
- Raven's official wheel with release constraints/plugins, ZCode's full official source build, CowAgent's default-profile Bridge, BambooAI's native free-tier quick analysis and AgenticSeek's configured coder API passed fresh Linux smoke and track latest. AgenticSeek needs PortAudio and an owned PulseAudio endpoint even for eager imports; `.github/actions/setup-agent-runtimes` prepares native OS libraries consistently for selected, daily and historical captures. CowAgent keeps its native keyword memory when no embedding provider is configured. Its bash description includes the actual isolated workspace path; compare that path as environment noise while keeping raw schemas unchanged.

When adding another CLI, prefer extending the existing abstractions:

- Add a `PackageSource` only if `npm`, `pypi`, or `github-release` cannot model the release channel.
- Add a `HomeProfile` only when the CLI needs isolated config files. Keep config minimal and deterministic.
- Add a `TapMode` only when the existing `auto`, `reverse`, or `forward` modes are insufficient.
- Keep each `CaptureVariant.run_args` as the normal user-facing CLI command that makes the tool send one prompt-bearing request.
- Every agent must keep a real `default` variant with no explicit CLI model or user-facing mode override. Capture transport may be configured separately. Add named variants only for stable, meaningful prompt surfaces.
- A genuinely unsupported default must carry a concrete `capture_unavailable` reason; never launch a known unsupported model transport. `latest_variant_ids` may choose supported named surfaces without relabeling them as the native default. Explicit variant requests and backfills remain explicit.
- Source-only projects use `github-source` with a full immutable commit SHA resolved from the official repository HEAD. Its current version list is that HEAD snapshot, not an invented release history. Editable Python installations retain their source trees; script installations retain sibling templates/resources and link the source's executable commands. Named API drivers call upstream public task loops and never assemble system prompts themselves. Octomind's HTTP driver supplies the task on stdin and records the separately cloned official tap commit.
- Source requirements can use an explicitly recorded Python version for legacy dependencies. Mutable source-root applications copy the source into their isolated HOME before writing configuration or creating workspace/log files; the cached source remains unchanged. Command arguments may begin with an explicit `$PHISTORY_*` path placeholder, expanded as an argv element without a shell. Bootstrap steps only provision public packages/assets or local project state and never call model generation APIs.

## Design Rules

Native application captures retain actual startup, storage, authentication and task admission. GitHub release installations may use `github_release_install="docker"` with an official `docker_image` template: archive the inspected immutable identity and OCI provenance in `container-image.json`, and send model requests only to the owned capture-only endpoint reachable from the container. Use the application's complete readiness predicate, not a frontend or liveness response.

The Electron controllers in `phistory/drivers/*_task.cjs` launch the real application with a private profile and its native renderer/preload/task flow. Orkas retains its full upstream dependency bootstrap; Dyad uses its production package and existing renderer CDP, preserving its original fuses. Run `node --check` on modified controllers and retain their native Electron version sidecar. Validate their primary prompt and actually emitted tool schemas rather than UI completion or a catalogue count.

- Do not patch around broken historical releases with bespoke compatibility hacks. If a package cannot install or start far enough to emit a request, let that version fail and move on.
- Do not add one-off version maps unless there is a stable upstream rule behind them.
- Prefer official release metadata: npm registry for npm packages, PyPI JSON for Python packages, GitHub Releases for release-tagged projects.
- Keep raw traces raw. Normalize `prompt.md` via the sanitizer in `capture.py`; browser diff normalization is display-only and must never rewrite capture artifacts.
- Keep generated files deterministic enough for CI and GitHub Pages. After changing capture, render, registry, or package logic, run both render commands.
- Avoid “insert-only” changes. If a new agent exposes a weakness in the architecture, refactor the shared abstraction cleanly instead of stacking special cases.
- Keep the CLI boring and scriptable. The GitHub Action depends on predictable exit codes and printed result lines.
- Keep comments sparse and useful. Prefer clear names and small helpers over explanatory comments.

## Validation

The project's `.python-version` pins Python 3.13 for local development and all uv-based CI jobs. The pinned claude-tap dependency's `backports-zstd` does not support Python 3.14. Agent installations still follow their own release's Python pin. Editable GitHub releases with `uv.lock` are synced from that lock, including upstream dependency overrides, into their isolated install environment without development groups; releases without a lock retain the editable pip path.

Before committing code changes, run:

```bash
uv run ruff format --check phistory tests
uv run ruff check phistory tests
uv run pytest
```

For capture-affecting changes, validate the affected agents through the Linux CI capture or backfill workflow. `Capture prompts` includes the full latest smoke when manually dispatched:

```bash
gh workflow run capture.yml -R DragonnZhang/phistory --ref main
```

For generated artifacts:

```bash
uv run phistory render-index
uv run phistory render-site
```

For Claude Code static prompt artifacts:

```bash
uv run phistory extract-static claude-code --latest-captured 10
```

Use `--refresh-candidates` only when the extractor/filtering logic changed and the raw candidate archives should be regenerated from installed packages.

For a targeted historical check, use the Linux backfill workflow (select explicit variants for Codex and Claude Code):

```bash
gh workflow run backfill.yml -R DragonnZhang/phistory --ref main \
  -f agent=codex -f variants=gpt-6-astra -f from=0.153.1 -f to=0.153.4 -f force=true
```

Large historical recaptures can add `--skip-static --prune-installs` and split the stable version list with paired zero-based `--shard-index` / `--shard-count` arguments. Claude Code captures set `DISABLE_GROWTHBOOK=1`, `DISABLE_TELEMETRY=1`, and `CLAUDE_CODE_TOTAL_TOKENS_REMINDER=off`; their metadata records this deterministic baseline.

Historical Claude Code custom-API `default` snapshots were moved to `non-official` with
`python -m phistory.migrate_claude_non_official` before collecting the new default history. The migration changes
the directory and variant classification, retaining the original variant/requested fields in `reclassified_from`;
raw traces, capture times, and available host provenance stay intact. Early archives did not yet annotate the API path.

The dedicated Claude Code history recapture workflow accepts `default`, `non-official`, `official-fable-5-2`, `official-fable-5-1`, `official-fable`,
`official-opus-5-6`, `official-opus-5-5`, `official-opus`, `official-opus-4-8`, `official-opus-4-7`, `official-sonnet-5-6`, `official-sonnet-5-5`, `official`, `official-haiku-5-5`, `official-haiku`, `official-mythos-5-2`, `official-mythos-5-1`, or `official-mythos` and defaults to `default`.
Select `official-fable-5-1` for Fable 5.1, `official-fable` for Fable 5, `official-opus-5-6` for Opus 5.6 1M, `official-opus-5-5` for Opus 5.5 1M, `official-opus` for Opus 5 1M, `official-opus-4-8` for Opus 4.8 1M,
`official-opus-4-7` for Opus 4.7 1M, `official-sonnet-5-6` for Sonnet 5.6, `official-sonnet-5-5` for Sonnet 5.5, `official` for Sonnet 5, `official-haiku-5-5` for Haiku 5.5, `official-haiku` for Haiku 4.5, `official-mythos-5-1` for Mythos 5.1, or `official-mythos` for the same-CLI Mythos 5 comparison.
Each official lane is a compatibility snapshot of every historical CLI explicitly targeting its configured model, not a
reconstruction of the model that was the official default at the time. For older releases that cannot consume inline `--settings` JSON,
the oneshot driver detects the CLI capability and temporarily strips claude-tap's redundant settings argument while keeping
the same forward-proxy and CA environment; affected metadata records this compatibility adjustment.

After dispatch, wait for completion and verify the capture/backfill result and Pages deployment with `gh run list` / `gh run watch`, always specifying `-R DragonnZhang/phistory`. Fetch the committed CI artifacts before refreshing downstream trace atlases. Workflow dispatch alone does not complete a capture task.

For a targeted repair, `backfill.yml` accepts `smoke=true` to repeat just the selected version range and variants with a fresh capture root and install cache, then upload the checked smoke artifacts. This avoids rerunning every agent after an isolated failure.

## Known Failure Semantics

Backfill can legitimately fail for some historical versions. Examples seen in this project:

- Package installs but exposes no CLI binary.
- The CLI crashes before making a model request because upstream package dependencies are missing.
- The CLI starts plugin/runtime setup but never emits a request before Phistory's timeout.
- The CLI's historical provider model does not support an interceptable local base URL.

These should remain normal failed captures, not Phistory compatibility branches, unless there is a general fix that also improves future captures.

## Web UI Notes

The site is a single generated `index.html` using manifest data embedded by `phistory/site.py`. It is intentionally static so GitHub Pages can serve it directly.

When modifying UI:

- Keep the diff view as the primary experience.
- Compare the main request's top-level prompts and ordered messages, including user, system, and developer roles. `scope=system` must include injected system/developer messages and exclude user messages and tool declarations; `scope=messages` includes all message roles. Keep captured raw values available in Trace detail.
- Regression-check message-only changes and runtime-only noise, including Claude Code non-official `2.1.222` → `2.1.223` (removed review skill) and `2.1.291` → `2.1.292` (unchanged system context).
- Preserve mobile usability.
- Do not add frameworks or build steps unless there is a strong reason.
- Regenerate `index.html` with `uv run phistory render-site`.
- Keep SEO metadata aligned with the project description in `README.md`.

## Git Hygiene

- The repository may contain many generated capture files. Do not delete or rewrite existing captures unless the task explicitly requires it.
- Ignore unrelated dirty files if present; do not revert user work.
- Commit generated `README.md`, `index.html`, and `captures/` changes together when they are part of the same capture/update.
- Prefer small, focused commits. For large backfills, one generated-data commit is acceptable after validation.
