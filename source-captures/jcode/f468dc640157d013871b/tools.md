# Jcode — Toolset source

Complete copies of the selected upstream source files, including prompt templates and tool registration code. These are source archives, not assembled system messages or captured API tool schemas. No CLI or model request was executed.

Source tool declarations and registration code; enabled runtime tool schemas are not inferred.

## crates/jcode-app-core/src/tool/codemode.rs

Source: https://github.com/1jehuang/jcode/blob/3cfcccca63d7eb20ec082931964bf35c00a71dd2/crates/jcode-app-core/src/tool/codemode.rs

SHA-256: `e950da3355d7dd2924e9019cac38f25f21ec395d1e450f104ee9d83885e840c6`

```
//! Opt-in `codemode` tool: run model-written JavaScript in an embedded QuickJS
//! sandbox that can call any tool available to the session.
//!
//! Enabled with `[tools] codemode = true` (or `JCODE_CODEMODE=1`). See
//! `jcode-codemode` for the sandbox itself. This module is the harness side:
//! it lists the session's tools, routes calls through [`Registry::execute`]
//! (so session policy, hooks, and MCP routing all apply), and persists the
//! script `store()` per session between runs.

use super::{Registry, Tool, ToolContext, ToolOutput, WeakRegistry};
use anyhow::Result;
use async_trait::async_trait;
use futures::future::BoxFuture;
use jcode_codemode::{Host, Limits, ToolInfo};
use serde::Deserialize;
use serde_json::{Map, Value, json};
use std::collections::BTreeMap;
use std::path::PathBuf;
use std::sync::{Arc, Mutex};
use std::time::Duration;
use tokio::time::Instant;

/// Tools never reachable from inside a script: itself (no recursion) and
/// `batch` (pointless inside a script that already has `Promise.all`).
const EXCLUDED: &[&str] = &["codemode", "batch"];

/// Maximum characters of the final report returned to the model.
const MAX_REPORT_CHARS: usize = 60_000;

// Leave time for the final status read, post-tool feedback and JS settlement.
const WAIT_SETTLEMENT_MARGIN: Duration = Duration::from_secs(15);

tokio::task_local! {
    static WAIT_DEADLINE: Instant;
    static SCRIPT_CALL: (Arc<Mutex<Dispatch>>, usize);
}

/// Apply the shared script budget at the actual built-in wait, after hooks,
/// action inference and defaults. Outside a script the tool's own limit wins.
pub(super) fn cap_wait_seconds(seconds: u64) -> u64 {
    WAIT_DEADLINE
        .try_with(|deadline| {
            seconds.min(deadline.saturating_duration_since(Instant::now()).as_secs())
        })
        .unwrap_or(seconds)
}

pub(super) const BASH_NOT_RUN: &str = "Bash command was not started: its foreground timeout and receipt do not fit the remaining codemode budget. Run the command separately or use run_in_background: true and check it with bg.";

/// A wait can be shortened, but shortening Bash can move work into the
/// worker's own background manager. Refuse before launch instead.
pub(super) fn bash_start_deadline(required: Duration) -> Result<Option<Instant>> {
    let Ok(deadline) = WAIT_DEADLINE.try_with(|deadline| *deadline) else {
        return Ok(None);
    };
    let latest = deadline
        .checked_sub(required)
        .filter(|latest| *latest > Instant::now())
        .ok_or_else(|| anyhow::anyhow!(BASH_NOT_RUN))?;
    Ok(Some(latest))
}

const DESCRIPTION: &str = "Run sandboxed JavaScript to chain, filter, or parallelize tool calls, including MCP. Supply an async function body using await/return; only returned values and console.log reach the conversation.\n\
For large or repeated searches, filter tools.agentgrep results here and return only relevant paths, line numbers, and matching lines.\n\
tools.<name>(args) or callTool(name, args) takes normal tool arguments; JSON output becomes objects, and failures throw. Use Promise.all for independent calls.\n\
listTools(filter?) and describeTool(name) give names and schemas. store(key, value), load(key), storedKeys() persist JSON for the session.\n\
No direct filesystem, network, timers, or modules. Limits: 64 MB heap, 300 s, 2000 tool calls. bg/env waits are capped.";

pub struct CodemodeTool {
    registry: WeakRegistry,
}

impl CodemodeTool {
    pub(super) fn new(registry: WeakRegistry) -> Self {
        Self { registry }
    }
}

#[derive(Deserialize)]
struct CodemodeInput {
    #[serde(alias = "script", alias = "source", alias = "js")]
    code: String,
}

struct RegistryHost {
    registry: Registry,
    ctx: ToolContext,
    dispatch: Arc<Mutex<Dispatch>>,
    wait_deadline: Instant,
}

#[derive(Default)]
struct Dispatch {
    started: usize,
    completed: usize,
    stopped: bool,
    pending_bash: BTreeMap<usize, String>,
    on_loss: Option<super::ReceiptReporter>,
}

/// A gateway admission is not the command's exit. Close new dispatches
/// before JS can handle the rejection. Already started siblings still drain.
pub(super) fn record_bash_handoff(id: &str) {
    let Ok((dispatch, n)) = SCRIPT_CALL.try_with(Clone::clone) else {
        // Outside a script there is no JS dispatch to stop.
        return;
    };
    let mut state = dispatch.lock().unwrap_or_else(|e| e.into_inner());
    state.pending_bash.insert(n, id.to_owned());
}

fn handoff_report(tasks: BTreeMap<usize, String>) -> ToolOutput {
    // Bound the notice independently of script logs. Never truncate a task ID
    // or suggest repeating an effectful script to recover a smaller result.
    const SHOWN: usize = 32;
    let mut text = String::from(
        "Bash is continuing in the background. The script stopped issuing tools. Other subcalls may have run, so do not rerun the script or commands. Use bg action=wait with the original task IDs.\n",
    );
    if tasks.len() > SHOWN {
        text.push_str(&format!(
            "Showing {SHOWN} of {} tasks. Use bg action=list for the rest.\n",
            tasks.len()
        ));
    }
    for (n, id) in tasks.into_iter().take(SHOWN) {
        text.push_str(&format!("Subcall {n} · Task ID: {id}\n"));
    }
    ToolOutput::new(text).with_title("codemode: Bash pending")
}

fn lost_receipt() -> super::remote_exec::UnknownToolOutcome {
    super::remote_exec::UnknownToolOutcome::new(
        "Script lost a tool receipt. Earlier subcalls may have completed. Do not rerun the script.",
    )
}

// A host task panic becomes a catchable JS rejection. Stop subsequent dispatches
// during unwind, before the script can handle that rejection and call again.
struct PendingReceipt<'a> {
    dispatch: &'a Mutex<Dispatch>,
    received: bool,
}

impl Drop for PendingReceipt<'_> {
    fn drop(&mut self) {
        let mut state = self.dispatch.lock().unwrap_or_else(|e| e.into_inner());
        if self.received {
            state.completed += 1;
        } else {
            state.stopped = true;
            if let Some(report) = state.on_loss.take() {
                drop(state);
                report(&lost_receipt().into());
            }
        }
    }
}

impl Host for RegistryHost {
    fn call_tool(&self, name: String, args: Value) -> BoxFuture<'static, Result<Value, String>> {
        let registry = self.registry.clone();
        let ctx = self.ctx.clone();
        let dispatch = self.dispatch.clone();
        let wait_deadline = self.wait_deadline;
        Box::pin(async move {
            let args = match args {
                Value::Object(map) => Value::Object(map),
                other => return Err(format!("arguments must be an object, got {other}")),
            };
            super::env::check_subcall(&ctx.session_id, &name, &args)
                .map_err(|error| error.to_string())?;
            let n = {
                let mut state = dispatch.lock().unwrap_or_else(|e| e.into_inner());
                if state.stopped {
                    return Err("Script stopped after losing a tool receipt".into());
                }
                if !state.pending_bash.is_empty() {
                    return Err("Script stopped while a Bash result is pending".into());
                }
                state.started += 1;
                state.started
            };
            let mut receipt = PendingReceipt {
                dispatch: &dispatch,
                received: false,
            };
            let sub_ctx = ctx.for_subcall(format!("codemode-{n}-{name}"));
            let work = WAIT_DEADLINE.scope(wait_deadline, registry.execute(&name, args, sub_ctx));
            let result = SCRIPT_CALL.scope((dispatch.clone(), n), work).await;
            let promoted = dispatch
                .lock()
                .unwrap_or_else(|e| e.into_inner())
                .pending_bash
                .contains_key(&n);
            let reply = match result {
                Ok(_) if promoted => Err("Bash result pending. Do not rerun the command.".into()),
                Ok(output) => Ok(jcode_codemode::decode_tool_output(&output.output)),
                Err(err) if err.is::<super::remote_exec::UnknownToolOutcome>() => {
                    drop(receipt);
                    return Err(crate::util::format_error_chain(&err));
                }
                Err(err) => Err(crate::util::format_error_chain(&err)),
            };
            receipt.received = true;
            reply
        })
    }
}

/// Whether the opt-in codemode tool is enabled in config.
pub(crate) fn enabled() -> bool {
    jcode_codemode::AVAILABLE && crate::config::config().tools.codemode
}

fn store_path(session_id: &str) -> Option<PathBuf> {
    let safe: String = session_id
        .chars()
        .map(|c| {
            if c.is_ascii_alphanumeric() || c == '_' || c == '-' {
                c
            } else {
                '_'
            }
        })
        .collect();
    if safe.is_empty() {
        return None;
    }
    Some(
        crate::storage::jcode_dir()
            .ok()?
            .join("codemode")
            .join(format!("{safe}.json")),
    )
}

fn load_store(session_id: &str) -> Map<String, Value> {
    store_path(session_id)
        .and_then(|path| std::fs::read_to_string(path).ok())
        .and_then(|text| serde_json::from_str::<Map<String, Value>>(&text).ok())
        .unwrap_or_default()
}

fn save_store(session_id: &str, store: &Map<String, Value>) {
    let Some(path) = store_path(session_id) else {
        return;
    };
    if store.is_empty() {
        let _ = std::fs::remove_file(&path);
        return;
    }
    if let Some(parent) = path.parent() {
        let _ = std::fs::create_dir_all(parent);
    }
    let tmp = path.with_extension("json.tmp");
    if std::fs::write(&tmp, Value::Object(store.clone()).to_string()).is_ok() {
        let _ = std::fs::rename(&tmp, &path);
    }
}

fn truncate(text: String, max: usize) -> String {
    if text.chars().count() <= max {
        return text;
    }
    let cut: String = text.chars().take(max).collect();
    format!("{cut}\n...(truncated; return a smaller value or store() the rest)")
}

pub(crate) fn render_report(out: &jcode_codemode::RunOutput) -> String {
    let mut report = String::new();
    if !out.logs.is_empty() {
        report.push_str("console:\n");
        for line in &out.logs {
            report.push_str(line);
            report.push('\n');
        }
        if out.logs_truncated {
            report.push_str("...(console output truncated)\n");
        }
        report.push('\n');
    }
    match (&out.error, &out.result) {
        (Some(err), _) => {
            report.push_str("error: ");
            report.push_str(err);
            report.push('\n');
        }
        (None, Some(value)) => {
            report.push_str("result:\n");
            let rendered = match value {
                Value::String(s) => s.clone(),
                other => serde_json::to_string_pretty(other).unwrap_or_else(|_| other.to_string()),
            };
            report.push_str(&rendered);
            report.push('\n');
        }
        (None, None) => report.push_str("result: undefined\n"),
    }
    let mut footer = format!(
        "\n[{} tool call{}, {:.1}s",
        out.tool_calls,
        if out.tool_calls == 1 { "" } else { "s" },
        out.elapsed.as_secs_f64()
    );
    if !out.store.is_empty() {
        let keys: Vec<&str> = out.store.keys().map(String::as_str).take(20).collect();
        footer.push_str(&format!(", stored: {}", keys.join(", ")));
    }
    footer.push(']');
    report.push_str(&footer);
    truncate(report, MAX_REPORT_CHARS)
}

#[async_trait]
impl Tool for CodemodeTool {
    fn name(&self) -> &str {
        "codemode"
    }

    fn description(&self) -> &str {
        DESCRIPTION
    }

    fn parameters_schema(&self) -> Value {
        json!({
            "type": "object",
            "required": ["code"],
            "properties": {
                "intent": super::intent_schema_property(),
                "code": {
                    "type": "string",
                    "description": "Body of an async JavaScript function. Use await and return."
                }
            }
        })
    }

    async fn execute(&self, input: Value, ctx: ToolContext) -> Result<ToolOutput> {
        let registry = self
            .registry
            .upgrade()
            .ok_or_else(|| anyhow::anyhow!("codemode registry is no longer available"))?;
        let params: CodemodeInput = serde_json::from_value(input)?;
        if params.code.trim().is_empty() {
            anyhow::bail!("code is empty");
        }

        let tools: Vec<ToolInfo> = registry
            .definitions_for_session(&ctx.session_id)
            .await
            .into_iter()
            .filter(|def| !EXCLUDED.contains(&def.name.as_str()))
            .map(|def| ToolInfo {
                name: def.name,
                description: def.description,
                input_schema: def.input_schema,
            })
            .collect();

        let store = load_store(&ctx.session_id);
        let limits = Limits {
            timeout: Duration::from_secs(300),
            ..Limits::default()
        };
        let host = Arc::new(RegistryHost {
            registry,
            ctx: ctx.clone(),
            dispatch: Arc::new(Mutex::new(Dispatch {
                on_loss: super::foreground_receipts::current(),
                ..Default::default()
            })),
            wait_deadline: Instant::now() + limits.timeout.saturating_sub(WAIT_SETTLEMENT_MARGIN),
        });
        let out = jcode_codemode::run(params.code, host.clone(), tools, store, limits).await;
        // A catch cannot erase a lost receipt. Even after draining sibling
        // calls, timeouts and task failures can leave outcomes missing. Close
        // admission under the same lock so a late task cannot start afterward.
        let (uncertain, pending) = {
            let mut state = host.dispatch.lock().unwrap_or_else(|e| e.into_inner());
            let uncertain = state.stopped || state.started != state.completed;
            state.stopped = true;
            (uncertain, std::mem::take(&mut state.pending_bash))
        };
        save_store(&ctx.session_id, &out.store);

        crate::logging::info(&format!(
            "[tool:codemode] session={} calls={} elapsed_ms={} error={}",
            ctx.session_id,
            out.tool_calls,
            out.elapsed.as_millis(),
            out.error.as_deref().unwrap_or("none")
        ));

        // JS can catch or filter its result. Deliver task IDs independently
        // without downgrading a genuine receipt loss in another subcall.
        let handoff = (!pending.is_empty()).then(|| handoff_report(pending));
        if uncertain {
            let mut error = lost_receipt();
            if let Some(report) = handoff {
                error = error.with_partial(report);
            }
            return Err(error.into());
        }
        if let Some(report) = handoff {
            return Ok(report);
        }
        let report = render_report(&out);
        if out.error.is_some() && out.tool_calls == 0 && out.logs.is_empty() {
            // Nothing happened: surface as a tool error so the model retries.
            anyhow::bail!("{report}");
        }
        Ok(ToolOutput::new(report).with_title(format!(
            "codemode: {} call{}",
            out.tool_calls,
            if out.tool_calls == 1 { "" } else { "s" }
        )))
    }
}

#[cfg(test)]
#[path = "codemode_tests.rs"]
mod codemode_tests;

```

## crates/jcode-app-core/src/tool/mod.rs

Source: https://github.com/1jehuang/jcode/blob/3cfcccca63d7eb20ec082931964bf35c00a71dd2/crates/jcode-app-core/src/tool/mod.rs

SHA-256: `cb5d61900b8b7ac95e295ad84acbe6d46abcfecddec1e8cb02d21df05ad8c9b1`

```
pub(crate) const BACKGROUND_WAIT_GUIDANCE: &str = "While this task runs, try to make progress on other useful work that does not depend on its result.";

mod agentgrep;
pub mod ambient;
mod apply_patch;
pub(crate) mod bash;
mod batch;
mod bg;
#[cfg(unix)]
pub(crate) mod bridge_reload;
mod browser;
mod calendar;
mod codemode;
mod communicate;
pub(crate) use communicate::CommunicateTool;
#[cfg(target_os = "macos")]
mod computer;
mod config_edit_notice;
mod conversation_search;
mod debug_socket;
mod desktop_selfdev;
mod edit;
mod edit_stats;
pub(crate) mod feedback;
mod file_diff;
pub(crate) mod file_lock;
mod gmail;
// The initiative tool is intentionally unregistered (4928a1c92) but kept for re-enable.
pub mod applet;
pub(crate) mod clock;
#[allow(dead_code)]
mod goal;
pub mod inflight;
mod jcode_docs;
pub(crate) mod load_tools;
pub use jcode_docs::{BundledDocs, bundled_docs, register_bundled_docs};
pub mod env;
pub(crate) mod inline_html;
pub mod mcp;
mod mcp_registration;
mod memory;
mod name_suggestions;
mod panel;
mod patch;
mod read;
pub mod remote_exec;
pub(crate) mod sdk;
pub mod selfdev;
pub(crate) mod serde_coerce;
pub(crate) mod session_http;
mod session_search;
pub(crate) mod session_search_index;
mod side_panel;
mod skill;
mod todo;
mod user_response;
mod webfetch;
mod websearch;
mod withheld_identity;
mod write;

use withheld_identity::withheld_call_key;

use crate::compaction::CompactionManager;
use crate::provider::Provider;
use crate::skill::SkillRegistry;
use anyhow::Result;
use jcode_message_types::ToolDefinition;
use jcode_serverless::gateway::ToolScope;
use serde_json::Value;
use std::collections::{HashMap, HashSet};
use std::sync::Arc;
use std::sync::atomic::{AtomicU64, Ordering};

mod foreground_receipts;
pub(crate) use foreground_receipts::{FOREGROUND_RECEIPTS, ReceiptReporter};

#[path = "name_policy.rs"]
mod name_policy;
pub(crate) use name_policy::{hosted_tool_scope, tool_name_is_allowed};
/// The unified schema may be exposed for a restricted MCP allowlist. That
/// must not grant management privileges or bypass a disabled legacy surface.
fn ensure_mcp_action_allowed(session_id: &str, surface: &str) -> Result<()> {
    if let Some(policy) = session_tool_policy(session_id) {
        let allowed = policy.allowed_tools.as_ref().is_none_or(|allowed| {
            if surface == "mcp" {
                allowed.contains("mcp")
            } else {
                tool_name_is_allowed(allowed, surface)
            }
        });
        anyhow::ensure!(allowed, "MCP action '{}' is not allowed", surface);
        anyhow::ensure!(
            !tool_name_is_disabled(&policy.disabled_tools, surface),
            "MCP action '{}' is disabled",
            surface
        );
    }
    Ok(())
}

pub(crate) fn tool_name_is_disabled(disabled: &HashSet<String>, name: &str) -> bool {
    disabled.contains(name) || (disabled.contains("mcp") && is_mcp_tool_name(name))
}

fn is_fixed_mcp_tool(name: &str) -> bool {
    matches!(name, "mcp_search" | "mcp_call")
}

fn is_mcp_tool_name(name: &str) -> bool {
    name == "mcp" || name.starts_with("mcp__") || is_fixed_mcp_tool(name)
}
use std::sync::{LazyLock, RwLock as StdRwLock};
use tokio::sync::RwLock;

pub(crate) use jcode_tool_core::intent_schema_property;
pub use jcode_tool_core::{StdinInputRequest, Tool, ToolContext, ToolExecutionMode};
pub use jcode_tool_types::{ToolImage, ToolOutput};
pub(crate) use session_search::spawn_recent_index_warmup;

#[derive(Clone, Debug, Default)]
struct SessionToolPolicy {
    creation_ceiling: Option<HashSet<String>>,
    allowed_tools: Option<HashSet<String>>,
    disabled_tools: HashSet<String>,
    owner: Option<u64>,
}

type SessionPolicies = HashMap<String, SessionToolPolicy>;
static SESSION_TOOL_POLICIES: LazyLock<StdRwLock<SessionPolicies>> =
    LazyLock::new(|| StdRwLock::new(HashMap::new()));
static NEXT_SESSION_TOOL_POLICY_OWNER: AtomicU64 = AtomicU64::new(1);

fn session_policies_mut() -> std::sync::RwLockWriteGuard<'static, SessionPolicies> {
    SESSION_TOOL_POLICIES
        .write()
        .unwrap_or_else(|poisoned| poisoned.into_inner())
}

/// Removes an Agent-owned policy when that Agent actually leaves memory.
///
/// The owner token prevents a stale Agent from removing the policy installed by
/// a successor connection for the same persisted session ID.
pub(crate) struct SessionToolPolicyRegistration {
    session_id: String,
    owner: u64,
}

impl Drop for SessionToolPolicyRegistration {
    fn drop(&mut self) {
        let mut policies = session_policies_mut();
        if policies
            .get(&self.session_id)
            .is_some_and(|policy| policy.owner == Some(self.owner))
        {
            policies.remove(&self.session_id);
            sdk::remove_session(&self.session_id);
        }
    }
}

pub(crate) fn register_session_tool_policy(
    session_id: &str,
    allowed_tools: Option<HashSet<String>>,
    disabled_tools: HashSet<String>,
) -> SessionToolPolicyRegistration {
    let owner = NEXT_SESSION_TOOL_POLICY_OWNER.fetch_add(1, Ordering::Relaxed);
    let mut policies = session_policies_mut();
    policies.insert(
        session_id.to_string(),
        SessionToolPolicy {
            creation_ceiling: None,
            allowed_tools,
            disabled_tools,
            owner: Some(owner),
        },
    );
    SessionToolPolicyRegistration {
        session_id: session_id.to_string(),
        owner,
    }
}

#[cfg(test)]
pub(crate) fn set_session_tool_policy(
    session_id: &str,
    allowed_tools: Option<HashSet<String>>,
    disabled_tools: HashSet<String>,
) {
    session_policies_mut().insert(
        session_id.to_string(),
        SessionToolPolicy {
            creation_ceiling: None,
            allowed_tools,
            disabled_tools,
            owner: None,
        },
    );
}

#[cfg(test)]
pub(crate) fn clear_session_tool_policy(session_id: &str) {
    session_policies_mut().remove(session_id);
}

pub(crate) fn install_creation_ceiling(session_id: &str, names: Option<&[String]>) {
    if let Some(policy) = session_policies_mut().get_mut(session_id) {
        policy.creation_ceiling = names.map(|names| names.iter().cloned().collect());
    }
}

pub(crate) fn creation_allows(session_id: &str, name: &str) -> bool {
    let policies = SESSION_TOOL_POLICIES
        .read()
        .unwrap_or_else(|e| e.into_inner());
    policies
        .get(session_id)
        .and_then(|p| p.creation_ceiling.as_ref())
        .is_none_or(|names| names.contains(name) && !sdk::custom(session_id, name))
}

/// A worker may narrow its parent policy, never widen it.
pub(crate) fn restrict_swarm_child(parent: &str, child: &str) -> Result<()> {
    let Some(source) = session_tool_policy(parent) else {
        return Ok(());
    };
    let mut map = session_policies_mut();
    let dest = map
        .get_mut(child)
        .ok_or_else(|| anyhow::anyhow!("missing worker policy"))?;
    dest.disabled_tools.extend(source.disabled_tools);
    for limit in [source.allowed_tools, source.creation_ceiling]
        .into_iter()
        .flatten()
    {
        if let Some(allowed) = &mut dest.allowed_tools {
            allowed.retain(|name| limit.contains(name));
        } else {
            dest.allowed_tools = Some(limit);
        }
    }
    dest.creation_ceiling = dest.allowed_tools.clone();
    Ok(())
}

fn session_tool_policy(session_id: &str) -> Option<SessionToolPolicy> {
    let mut policy = SESSION_TOOL_POLICIES
        .read()
        .unwrap_or_else(|e| e.into_inner())
        .get(session_id)
        .cloned();
    if let Some(config) = sdk::config(session_id) {
        let policy = policy.get_or_insert_with(SessionToolPolicy::default);
        if let Some(enabled) = config.enabled {
            policy.allowed_tools = Some(enabled.into_iter().collect());
            policy.disabled_tools.clear();
        }
        policy.disabled_tools.extend(config.disabled);
        if let Some(allowed) = policy.allowed_tools.as_mut() {
            allowed.extend(config.custom.into_iter().map(|t| t.name));
        }
    }
    policy
}

#[cfg(test)]
pub(crate) fn session_tool_policy_allows_tool_for_test(
    session_id: &str,
    tool_name: &str,
) -> Option<bool> {
    session_tool_policy(session_id).map(|policy| {
        policy
            .allowed_tools
            .as_ref()
            .is_none_or(|allowed| tool_name_is_allowed(allowed, tool_name))
            && !tool_name_is_disabled(&policy.disabled_tools, tool_name)
    })
}

/// Apply the current session policy to an MCP server tool invoked through a
/// fixed deferred surface. Explicitly enabling the fixed surface authorizes its
/// underlying MCP calls, while per-tool allow/deny entries remain effective.
#[cfg(test)]
pub(crate) fn session_mcp_dispatch_is_allowed(
    session_id: &str,
    dispatched_name: &str,
    fixed_surface: &str,
) -> bool {
    session_mcp_alias_is_allowed(session_id, dispatched_name, dispatched_name, fixed_surface)
}

/// Enforce both the actual alias and the legacy normalized identity. A deny on
/// either spelling wins, including when the caller uses the deferred surface.
pub(crate) fn session_mcp_alias_is_allowed(
    session_id: &str,
    alias: &str,
    legacy_name: &str,
    fixed_surface: &str,
) -> bool {
    let Some(policy) = session_tool_policy(session_id) else {
        return true;
    };
    let allowed = policy.allowed_tools.as_ref().is_none_or(|allowed| {
        tool_name_is_allowed(allowed, alias)
            || tool_name_is_allowed(allowed, legacy_name)
            || allowed.contains(fixed_surface)
    });
    allowed
        && !tool_name_is_disabled(&policy.disabled_tools, alias)
        && !tool_name_is_disabled(&policy.disabled_tools, legacy_name)
}

mod large_output;
use large_output::{
    OUTPUT_WITHHELD_MARKER, accepts_large_output, remember_withheld_call,
    take_repeated_withheld_call,
};

/// Aliases are surface-dependent, but policy follows original identities for
/// the lifetime of the registry, including aliases retired after a reconnect.
#[derive(Default)]
struct McpPolicyIndex {
    current: HashMap<String, (String, String)>,
    history: HashMap<(String, String), HashSet<String>>,
}

/// Registry of available tools (Arc-wrapped for sharing)
///
/// Clone creates a fresh CompactionManager so each subagent gets independent
/// message history tracking. Tools and skills are shared via Arc.
pub struct Registry {
    tools: Arc<RwLock<HashMap<String, Arc<dyn Tool>>>>,
    // Independent of session policy: detached calls can outlive their Agent.
    turn_scope: Option<Arc<ToolScope>>,
    mcp_policy: Arc<StdRwLock<McpPolicyIndex>>,
    skills: Arc<RwLock<SkillRegistry>>,
    compaction: Arc<RwLock<CompactionManager>>,
}

/// Non-owning handle used by tools stored inside a registry.
///
/// A tool cannot strongly own the registry containing it without creating an
/// Arc cycle. Upgrade this handle only for the duration of a tool call.
#[derive(Clone)]
pub(super) struct WeakRegistry {
    tools: std::sync::Weak<RwLock<HashMap<String, Arc<dyn Tool>>>>,
    turn_scope: Option<Arc<ToolScope>>,
    mcp_policy: Arc<StdRwLock<McpPolicyIndex>>,
    skills: Arc<RwLock<SkillRegistry>>,
    compaction: Arc<RwLock<CompactionManager>>,
}

impl WeakRegistry {
    pub(super) fn upgrade(&self) -> Option<Registry> {
        Some(Registry {
            tools: self.tools.upgrade()?,
            turn_scope: self.turn_scope.clone(),
            mcp_policy: Arc::clone(&self.mcp_policy),
            skills: Arc::clone(&self.skills),
            compaction: Arc::clone(&self.compaction),
        })
    }
}

impl Clone for Registry {
    fn clone(&self) -> Self {
        Self {
            tools: self.tools.clone(),
            turn_scope: self.turn_scope.clone(),
            mcp_policy: Arc::clone(&self.mcp_policy),
            skills: self.skills.clone(),
            // Each clone gets a fresh CompactionManager to prevent parallel
            // subagents from corrupting each other's message history
            compaction: Arc::new(RwLock::new(CompactionManager::new())),
        }
    }
}

#[path = "registry_touched_paths.rs"]
mod registry_touched_paths;

#[path = "registry_lifecycle.rs"]
mod registry_lifecycle;

impl Registry {
    /// Desktop opts in through its inline response renderer capability.
    /// Keep Desktop-only UI tools out of the base map so terminal/headless
    /// registries never advertise or execute them, including through batch
    /// and codemode.
    pub(crate) async fn set_desktop_ui_enabled(&self, enabled: bool) {
        if enabled {
            self.register(
                "user_response".into(),
                Arc::new(user_response::UserResponseTool),
            )
            .await;
            self.register("applet".into(), Arc::new(applet::AppletTool::new()))
                .await;
        } else {
            self.unregister("user_response").await;
            self.unregister("applet").await;
        }
    }

    fn downgrade(&self) -> WeakRegistry {
        WeakRegistry {
            tools: Arc::downgrade(&self.tools),
            turn_scope: self.turn_scope.clone(),
            mcp_policy: Arc::clone(&self.mcp_policy),
            skills: Arc::clone(&self.skills),
            compaction: Arc::clone(&self.compaction),
        }
    }

    fn shared_skills_registry() -> Arc<RwLock<SkillRegistry>> {
        SkillRegistry::shared_registry()
    }

    fn insert_tool<T>(tools: &mut HashMap<String, Arc<dyn Tool>>, name: &str, tool: T)
    where
        T: Tool + 'static,
    {
        tools.insert(name.into(), Arc::new(tool) as Arc<dyn Tool>);
    }

    fn insert_tool_timed<T>(
        tools: &mut HashMap<String, Arc<dyn Tool>>,
        timings: &mut Vec<(String, u128)>,
        name: &str,
        make_tool: impl FnOnce() -> T,
    ) where
        T: Tool + 'static,
    {
        let start = std::time::Instant::now();
        Self::insert_tool(tools, name, make_tool());
        timings.push((name.to_string(), start.elapsed().as_millis()));
    }

    /// Create a lightweight empty registry (no tools, no skill loading).
    /// Used by remote-mode clients that don't execute tools locally.
    pub fn empty() -> Self {
        Self {
            tools: Arc::new(RwLock::new(HashMap::new())),
            turn_scope: None,
            mcp_policy: Arc::default(),
            skills: Arc::new(RwLock::new(SkillRegistry::default())),
            compaction: Arc::new(RwLock::new(CompactionManager::new())),
        }
    }

    /// Base tools that are stateless and can be shared across sessions.
    /// Created once and cached in a OnceLock, then cloned (cheap Arc bumps) per session.
    fn base_tools(skills: &Arc<RwLock<SkillRegistry>>) -> HashMap<String, Arc<dyn Tool>> {
        use std::sync::OnceLock;
        static BASE: OnceLock<HashMap<String, Arc<dyn Tool>>> = OnceLock::new();
        let base = BASE.get_or_init(|| {
            let init_start = std::time::Instant::now();
            let mut timings = Vec::new();
            let mut m = HashMap::new();
            Self::insert_tool_timed(&mut m, &mut timings, "read", read::ReadTool::new);
            Self::insert_tool_timed(&mut m, &mut timings, "write", write::WriteTool::new);
            Self::insert_tool_timed(
                &mut m,
                &mut timings,
                "agentgrep",
                agentgrep::AgentGrepTool::new,
            );
            Self::insert_tool_timed(
                &mut m,
                &mut timings,
                "side_panel",
                side_panel::SidePanelTool::new,
            );
            Self::insert_tool_timed(&mut m, &mut timings, "panel", panel::PanelTool::new);
            Self::insert_tool_timed(&mut m, &mut timings, "edit", edit::EditTool::new);
            // `multiedit` merged into `edit`, and `patch` into `apply_patch`.
            // Both old names still resolve through `resolve_tool_name`.
            Self::insert_tool_timed(
                &mut m,
                &mut timings,
                "apply_patch",
                apply_patch::ApplyPatchTool::new,
            );
            Self::insert_tool_timed(&mut m, &mut timings, "bash", bash::BashTool::new);
            Self::insert_tool_timed(&mut m, &mut timings, "browser", browser::BrowserTool::new);
            Self::insert_tool_timed(
                &mut m,
                &mut timings,
                load_tools::LOAD_TOOLS_NAME,
                load_tools::LoadToolsTool::new,
            );
            #[cfg(target_os = "macos")]
            Self::insert_tool_timed(
                &mut m,
                &mut timings,
                "macos_computer_use",
                computer::ComputerTool::new,
            );
            Self::insert_tool_timed(
                &mut m,
                &mut timings,
                "webfetch",
                webfetch::WebFetchTool::new,
            );
            Self::insert_tool_timed(
                &mut m,
                &mut timings,
                "websearch",
                websearch::WebSearchTool::new,
            );
            Self::insert_tool_timed(
                &mut m,
                &mut timings,
                "maintainer_feedback",
                feedback::MaintainerFeedbackTool::new,
            );
            Self::insert_tool_timed(
                &mut m,
                &mut timings,
                "jcode_docs",
                jcode_docs::JcodeDocsTool::new,
            );
            Self::insert_tool_timed(&mut m, &mut timings, "todo", todo::TodoTool::new);
            Self::insert_tool_timed(&mut m, &mut timings, "bg", bg::BgTool::new);
            Self::insert_tool_timed(
                &mut m,
                &mut timings,
                "session_search",
                session_search::SessionSearchTool::new,
            );
            Self::insert_tool_timed(&mut m, &mut timings, "memory", memory::MemoryTool::new);
            // Initiative is temporarily unavailable. Keep its implementation and
            // saved data intact so it can be restored without a migration.
            Self::insert_tool_timed(&mut m, &mut timings, "gmail", gmail::GmailTool::new);
            Self::insert_tool_timed(
                &mut m,
                &mut timings,
                "calendar",
                calendar::CalendarTool::new,
            );
            Self::insert_tool_timed(&mut m, &mut timings, "clock", || clock::Clock);
            Self::insert_tool_timed(&mut m, &mut timings, "schedule", ambient::ScheduleTool::new);
            Self::insert_tool_timed(&mut m, &mut timings, "selfdev", selfdev::SelfDevTool::new);
            Self::insert_tool_timed(
                &mut m,
                &mut timings,
                "desktop_selfdev",
                desktop_selfdev::DesktopSelfDevTool::new,
            );
            let nonzero: Vec<String> = timings
                .iter()
                .filter(|(_, ms)| *ms > 0)
                .map(|(name, ms)| format!("{name}={ms}ms"))
                .collect();
            crate::logging::info(&format!(
                "[TIMING] registry_base_tools_init: total={}ms, nonzero=[{}]",
                init_start.elapsed().as_millis(),
                nonzero.join(", ")
            ));
            m
        });
        // Clone the Arc entries (cheap refcount bumps, not deep copies)
        let mut tools = base.clone();
        // SkillTool needs the skills registry reference (shared across sessions)
        Self::insert_tool(
            &mut tools,
            "skill_manage",
            skill::SkillTool::new(skills.clone()),
        );
        // The swarm tool captures the user-editable swarm prompt in its
        // description. Construct it once per session rather than sharing the
        // process-wide instance. Existing sessions keep their stable tool
        // definition (and provider KV cache), while newly created agents see
        // prompt edits immediately.
        Self::insert_tool(&mut tools, "swarm", communicate::CommunicateTool::new());
        tools
    }

    pub async fn new(provider: Arc<dyn Provider>) -> Self {
        Self::new_with_turn_scope(provider, None).await
    }

    pub(crate) async fn new_with_turn_scope(
        _provider: Arc<dyn Provider>,
        turn_scope: Option<Arc<ToolScope>>,
    ) -> Self {
        let start = std::time::Instant::now();
        let skills_start = std::time::Instant::now();
        let skills = Self::shared_skills_registry();
        let skills_ms = skills_start.elapsed().as_millis();
        let compaction_start = std::time::Instant::now();
        let compaction = Arc::new(RwLock::new(CompactionManager::new()));
        let compaction_ms = compaction_start.elapsed().as_millis();
        let registry_struct_start = std::time::Instant::now();
        let registry = Self {
            tools: Arc::new(RwLock::new(HashMap::new())),
            turn_scope,
            mcp_policy: Arc::default(),
            skills: skills.clone(),
            compaction: compaction.clone(),
        };
        let registry_struct_ms = registry_struct_start.elapsed().as_millis();

        let base_start = std::time::Instant::now();
        let mut tools_map = Self::base_tools(&skills);
        let base_ms = base_start.elapsed().as_millis();

        // Per-session tools that need provider/registry references
        let session_tools_start = std::time::Instant::now();
        Self::insert_tool(
            &mut tools_map,
            "batch",
            batch::BatchTool::new(registry.downgrade()),
        );
        Self::insert_tool(
            &mut tools_map,
            "conversation_search",
            conversation_search::ConversationSearchTool::new(compaction),
        );
        // Codemode is opt-in (`[tools] codemode = true`). When off, the tool
        // is never registered, so it costs nothing and never reaches a model.
        if codemode::enabled() {
            Self::insert_tool(
                &mut tools_map,
                "codemode",
                codemode::CodemodeTool::new(registry.downgrade()),
            );
        }
        let session_tools_ms = session_tools_start.elapsed().as_millis();

        let write_start = std::time::Instant::now();
        *registry.tools.write().await = tools_map;
        let write_ms = write_start.elapsed().as_millis();
        crate::logging::info(&format!(
            "[TIMING] registry_new: skills={}ms, compaction={}ms, registry_struct={}ms, base_tools={}ms, session_tools={}ms, write={}ms, total={}ms",
            skills_ms,
            compaction_ms,
            registry_struct_ms,
            base_ms,
            session_tools_ms,
            write_ms,
            start.elapsed().as_millis()
        ));
        registry
    }

    /// Get all tool definitions for the API
    pub async fn definitions(
        &self,
        allowed_tools: Option<&HashSet<String>>,
    ) -> Vec<ToolDefinition> {
        let tools = self.tools.read().await;
        let mut defs: Vec<ToolDefinition> = tools
            .iter()
            .filter(|(name, _)| self.turn_allows(name))
            .filter(|(_, tool)| tool.model_visible())
            .filter(|(name, _)| allowed_tools.is_none_or(|set| self.tool_is_allowed(set, name)))
            .map(|(name, tool)| {
                let mut def = tool.to_definition();
                // Use registry key as the tool name (important for MCP tools where
                // the registry key is "mcp__server__tool" but Tool::name() returns
                // just the raw tool name)
                if def.name != *name {
                    def.name = name.clone();
                }
                def
            })
            .collect();

        // Sort by name for deterministic ordering - critical for prompt cache hits
        defs.sort_by(|a, b| a.name.cmp(&b.name));
        defs
    }

    pub async fn tool_names(&self) -> Vec<String> {
        let tools = self.tools.read().await;
        tools.keys().cloned().collect()
    }

    /// Tool definitions a session may call, honoring its registered allow and
    /// deny policy. Per-server MCP tools are always listed individually and
    /// legacy `mcp_search`/`mcp_call` aliases stay hidden. Scripts may use
    /// unified `mcp` discovery/calls or address server tools directly.
    /// Used by `codemode`.
    pub(crate) async fn definitions_for_session(&self, session_id: &str) -> Vec<ToolDefinition> {
        let policy = session_tool_policy(session_id);
        let allowed = policy.as_ref().and_then(|p| p.allowed_tools.clone());
        let mut defs = self.definitions(allowed.as_ref()).await;
        if let Some(policy) = policy.as_ref() {
            defs.retain(|def| !self.tool_is_disabled(&policy.disabled_tools, &def.name));
        }
        defs.retain(|def| !is_fixed_mcp_tool(&def.name));
        defs.retain(|def| creation_allows(session_id, &def.name));
        defs
    }

    /// Enable test mode for memory tools (isolated storage)
    /// Called when session is marked as debug
    pub async fn enable_memory_test_mode(&self) {
        let mut tools = self.tools.write().await;

        // Replace memory tool with test version
        tools.insert(
            "memory".to_string(),
            Arc::new(memory::MemoryTool::new_test()) as Arc<dyn Tool>,
        );

        crate::logging::info("Memory test mode enabled - using isolated storage");
    }

    /// Resolve tool name aliases.
    ///
    /// When using OAuth, the API presents tools with Claude Code names
    /// (e.g. `file_grep`, `shell_exec`). The model uses those names in
    /// sub-tool calls (e.g. inside `batch`), but our registry uses internal
    /// names (`grep`, `bash`). This mapping ensures both forms resolve
    /// correctly.
    ///
    /// The canonical mapping lives in `jcode-tool-types::resolve_tool_name` so
    /// lower-level crates (e.g. config) can normalize tool names without
    /// depending on the tool subsystem; this method delegates to it.
    pub(crate) fn resolve_tool_name(name: &str) -> &str {
        jcode_tool_types::resolve_tool_name(name)
    }

    /// Estimate token count for a string (chars / 4, matching compaction heuristic)
    fn estimate_tokens(s: &str) -> usize {
        crate::util::estimate_tokens(s)
    }

    /// Maximum fraction of context budget a single tool output may occupy.
    /// Even if we have room, a single output shouldn't dominate the context.
    const SINGLE_OUTPUT_MAX_FRACTION: f32 = 0.30;

    /// Hard ceiling on a single tool output, independent of context budget.
    ///
    /// A fraction alone is not enough. On a model reporting a 1M-token window,
    /// 30% permits a 300k-token single result, so a repo-wide grep sailed
    /// through the guard and cost 233k tokens in one call. No individual tool
    /// result is worth that much of any window: past roughly 50k tokens the
    /// caller is reading a haystack, not an answer, and should narrow the query.
    /// The effective ceiling is the smaller of this and the budget fraction, so
    /// small windows still get proportional protection.
    const SINGLE_OUTPUT_MAX_TOKENS: usize = 50_000;

    /// Message returned instead of an oversized tool result.
    ///
    /// It has one job: make the price legible and the retry obvious. The caller
    /// gets the exact cost, what would survive truncation, the cheap fixes, and
    /// the exact flag to pass if they really want the whole thing.
    fn oversized_output_refusal(
        output_tokens: usize,
        affordable_tokens: usize,
        current_tokens: usize,
        budget: usize,
    ) -> String {
        let percent_of_budget = if budget > 0 {
            (output_tokens as f32 / budget as f32) * 100.0
        } else {
            0.0
        };
        format!(
            "{OUTPUT_WITHHELD_MARKER}: this result is ~{output}k tokens ({percent:.0}% of the \
             {budget}k context budget, of which {used}k is already used), so it was not \
             returned. Nothing was added to the context except this message.\n\n\
             Narrow the request first: add or tighten `path`, `glob`, or `type`, set \
             `max_files`/`max_regions`, use `paths_only` when you only need locations, or \
             read a specific line range. A targeted query is almost always the better \
             answer than a truncated dump.\n\n\
             If you genuinely need this output and accept the token cost, repeat the same \
             call unchanged as your next call (or add `\"accept_large_output\": true`). That \
             returns the first ~{affordable}k tokens and permanently spends them from this \
             session's context.",
            output = output_tokens as f32 / 1000.0,
            percent = percent_of_budget,
            budget = budget / 1000,
            used = current_tokens / 1000,
            affordable = affordable_tokens as f32 / 1000.0,
        )
    }

    /// Resolve a model-supplied tool name for a session: strips a
    /// `functions.` namespace and maps aliases, but leaves SDK custom tool
    /// names untouched so they are never rewritten to a built-in.
    pub(crate) fn resolve_tool_name_for_session<'a>(session_id: &str, name: &'a str) -> &'a str {
        let unqualified_name = name.strip_prefix("functions.").unwrap_or(name);
        if sdk::custom(session_id, unqualified_name) {
            unqualified_name
        } else {
            Self::resolve_tool_name(unqualified_name)
        }
    }

    fn check_builtin_policy(&self, session: &str, name: &str) -> Result<()> {
        if let Some(policy) = session_tool_policy(session) {
            if let Some(allowed) = policy.allowed_tools.as_ref()
                && !self.tool_is_allowed(allowed, name)
            {
                anyhow::bail!("Tool '{}' is not allowed", name);
            }
            if self.tool_is_disabled(&policy.disabled_tools, name) {
                anyhow::bail!("Tool '{}' is disabled", name);
            }
        }
        Ok(())
    }

    /// Execute a tool by name
    pub async fn execute(&self, name: &str, input: Value, ctx: ToolContext) -> Result<ToolOutput> {
        let _runtime_activity =
            crate::runtime_activity::global().try_enter_session(&ctx.session_id)?;
        // Mark this call in-flight for the whole execution so the missing
        // tool-output repair paths do not mistake a slow tool for an
        // interrupted one and inject a duplicate synthetic result. See
        // `tool::inflight`.
        let _in_flight = inflight::mark_tool_in_flight(&ctx.session_id, &ctx.tool_call_id);
        let tools = self.tools.read().await;
        let resolved_name = Self::resolve_tool_name_for_session(&ctx.session_id, name);
        self.check_turn_scope(resolved_name)?;
        remote_exec::sandbox::check(&ctx.session_id, resolved_name)?;
        let is_custom = sdk::custom(&ctx.session_id, resolved_name);
        anyhow::ensure!(
            creation_allows(&ctx.session_id, resolved_name),
            "Tool '{}' is not allowed by session creation policy",
            resolved_name
        );
        if is_custom && let Some(config) = sdk::config(&ctx.session_id) {
            let disabled = config.disabled.into_iter().collect();
            anyhow::ensure!(
                !self.tool_is_disabled(&disabled, resolved_name),
                "Tool '{}' is disabled",
                resolved_name
            );
        }
        // Enforce product separation here too: batch/subcalls dispatch through
        // the registry without going through Agent::validate_tool_allowed.
        if !is_custom
            && matches!(
                resolved_name,
                "selfdev" | "debug_socket" | "desktop_selfdev" | "jcode_docs"
            )
        {
            let desktop = ctx
                .working_dir
                .as_deref()
                .and_then(jcode_selfdev_types::desktop_repo_root)
                .is_some();
            if desktop && resolved_name == "jcode_docs" {
                anyhow::bail!(
                    "Tool 'jcode_docs' is disabled in Desktop self-development mode. Read the working tree documentation instead."
                );
            }
            if desktop && matches!(resolved_name, "selfdev" | "debug_socket") {
                anyhow::bail!(
                    "Tool '{}' targets Jcode CLI, not Desktop. Use 'desktop_selfdev'.",
                    resolved_name
                );
            }
            if !desktop && resolved_name == "desktop_selfdev" {
                anyhow::bail!("Tool 'desktop_selfdev' requires a Jcode Desktop source checkout.");
            }
        }
        if !is_custom {
            self.check_builtin_policy(&ctx.session_id, resolved_name)?;
        }
        let tool: Arc<dyn Tool> = if is_custom {
            Arc::new(sdk::CallbackTool(resolved_name.into()))
        } else if resolved_name == inline_html::NAME && inline_html::enabled(&ctx.session_id) {
            Arc::new(inline_html::InlineHtml)
        } else {
            match tools.get(resolved_name) {
                Some(tool) => tool.clone(),
                None => {
                    // List available tools so the model can recover instead of
                    // spiraling through hallucinated names like "ToolSearch" (#104).
                    let mut available: Vec<&str> = tools
                        .keys()
                        .filter(|k| self.turn_allows(k))
                        .map(|k| k.as_str())
                        .collect();
                    available.sort_unstable();
                    let suggestions = Self::closest_tool_names(name, &available);
                    let mut msg = format!("Unknown tool: {name}.");
                    if !suggestions.is_empty() {
                        msg.push_str(&format!(" Did you mean: {}?", suggestions.join(", ")));
                    }
                    msg.push_str(&format!(" Available tools: {}.", available.join(", ")));
                    return Err(anyhow::anyhow!(msg));
                }
            }
        };

        // Drop the lock before executing
        drop(tools);

        let working_dir = ctx
            .working_dir
            .as_ref()
            .map(|dir| dir.display().to_string());
        let input = crate::hooks::transform_tool_input(
            &ctx.session_id,
            working_dir.as_deref(),
            resolved_name,
            input,
        )
        .await;

        // User-configured pre_tool gate: external policy hook that can block
        // this call (exit 2 or JSON deny), rewrite its input, or attach
        // context for the model. Skipped entirely when not configured.
        let mut input = input;
        let mut gate_context: Vec<String> = Vec::new();
        if crate::hooks::hook_configured("pre_tool") {
            let input_json = input.to_string();
            let outcome = crate::hooks::run_pre_tool_gate(
                &ctx.session_id,
                working_dir.as_deref(),
                resolved_name,
                &input_json,
            )
            .await;
            gate_context = outcome.additional_context;
            if let Some(updated) = outcome.updated_input {
                input = updated;
            }
            if let crate::hooks::GateDecision::Block { mut reason } = outcome.decision {
                for context in &gate_context {
                    reason.push_str("\n\n[pre_tool context]\n");
                    reason.push_str(context);
                }
                let mut fields =
                    Self::tool_lifecycle_fields("blocked", name, resolved_name, &input, &ctx);
                fields.push(("block_reason".to_string(), reason.clone()));
                crate::logging::event_warn("TOOL_LIFECYCLE", fields);
                return Err(anyhow::anyhow!(
                    "Tool call blocked by pre_tool hook: {reason}"
                ));
            }
        }

        crate::logging::event_info(
            "TOOL_LIFECYCLE",
            Self::tool_lifecycle_fields("start", name, resolved_name, &input, &ctx),
        );

        let started_at = std::time::Instant::now();
        // Hooks, policy, telemetry and the context guard stay in the runtime.
        // Only the workspace side effect moves to the execution environment.
        let result = if !is_custom && remote_exec::routes(resolved_name, &ctx.session_id) {
            remote_exec::execute_registered(self, resolved_name, input.clone(), &ctx).await
        } else {
            tool.execute(input.clone(), ctx.clone()).await
        };
        // A compound caller may still be draining siblings when Stop arrives.
        if let Err(error) = &result
            && error.is::<remote_exec::UnknownToolOutcome>()
            && let Some(report) = foreground_receipts::current()
        {
            report(error);
        }
        let latency_ms = started_at.elapsed().as_millis().min(u128::from(u64::MAX)) as u64;

        crate::telemetry::record_tool_execution(resolved_name, &input, result.is_ok(), latency_ms);
        Self::fire_post_tool_hook(resolved_name, &input, &ctx, &result, latency_ms);

        let mut output = match result {
            Ok(output) => output,
            Err(error) => {
                let mut fields =
                    Self::tool_lifecycle_fields("error", name, resolved_name, &input, &ctx);
                fields.push(("elapsed_ms".to_string(), latency_ms.to_string()));
                fields.push(("error".to_string(), crate::util::format_error_chain(&error)));
                crate::logging::event_warn("TOOL_LIFECYCLE", fields);
                if gate_context.is_empty() || error.is::<remote_exec::UnknownToolOutcome>() {
                    return Err(error);
                }
                return Err(anyhow::anyhow!(
                    "{error:#}\n\n[pre_tool context]\n{}",
                    gate_context.join("\n")
                ));
            }
        };

        for context in &gate_context {
            if !output.output.is_empty() && !output.output.ends_with('\n') {
                output.output.push('\n');
            }
            output.output.push_str("\n[pre_tool context]\n");
            output.output.push_str(context);
        }
        Self::apply_post_tool_feedback(resolved_name, &input, &ctx, latency_ms, &mut output).await;

        // Context overflow guard: check if this output would push us over the limit
        // Opt in with the flag, or by repeating a call that was just withheld.
        let call_key = withheld_call_key(resolved_name, &input);
        let accepted =
            accepts_large_output(&input) | take_repeated_withheld_call(&ctx.session_id, call_key);
        let already_marked = output.output.starts_with(OUTPUT_WITHHELD_MARKER);
        output = self.guard_context_overflow(name, output, accepted).await;
        if !already_marked && output.output.starts_with(OUTPUT_WITHHELD_MARKER) {
            remember_withheld_call(&ctx.session_id, call_key);
        }

        let mut fields = Self::tool_lifecycle_fields("done", name, resolved_name, &input, &ctx);
        fields.push(("elapsed_ms".to_string(), latency_ms.to_string()));
        fields.push(("output_bytes".to_string(), output.output.len().to_string()));
        fields.push((
            "output_chars".to_string(),
            output.output.chars().count().to_string(),
        ));
        fields.push(("image_count".to_string(), output.images.len().to_string()));
        crate::logging::event_info("TOOL_LIFECYCLE", fields);

        Ok(output)
    }

    /// Maximum fraction of context budget a single tool output may consume.
    /// Outputs that would push total context beyond this are truncated.
    const CONTEXT_GUARD_THRESHOLD: f32 = 0.90;

    /// Check if a tool output would overflow the context window and truncate if needed.
    /// Returns the (possibly truncated) output.
    ///
    /// An oversized result is **refused** rather than truncated. Truncating by
    /// default was the worse failure: the caller still paid the full remaining
    /// context for a prefix that usually did not contain the answer, and the
    /// damage was already done by the time they read the warning. Refusing costs
    /// a few dozen tokens, states the price, and lets the caller either narrow
    /// the query or knowingly pay by passing `accept_large_output`.
    async fn guard_context_overflow(
        &self,
        tool_name: &str,
        output: ToolOutput,
        accept_large_output: bool,
    ) -> ToolOutput {
        let compaction = self.compaction.read().await;
        let budget = compaction.token_budget();
        if budget == 0 {
            return output;
        }

        let current_tokens = compaction.effective_token_count();
        let output_tokens = Self::estimate_tokens(&output.output);

        // Check 1: Would adding this output push us over the safety threshold?
        let projected = current_tokens + output_tokens;
        let threshold_tokens = (budget as f32 * Self::CONTEXT_GUARD_THRESHOLD) as usize;

        // Check 2: Is this single output unreasonably large? Proportional to the
        // budget, but also absolutely capped, because 30% of a 1M-token window is
        // 300k tokens and no single tool result is worth that.
        let single_max_tokens = ((budget as f32 * Self::SINGLE_OUTPUT_MAX_FRACTION) as usize)
            .min(Self::SINGLE_OUTPUT_MAX_TOKENS);

        let needs_truncation = projected > threshold_tokens || output_tokens > single_max_tokens;

        if !needs_truncation {
            return output;
        }

        // Past the safety threshold there is no room left to spend, so opting in
        // cannot buy anything: returning a slice would push the conversation over
        // the window instead of merely being expensive. Refuse outright, and say
        // how to make room. This is checked before computing an affordable size
        // so the outcome does not depend on budget arithmetic happening to land
        // under a character floor.
        if current_tokens >= threshold_tokens {
            crate::logging::info(&format!(
                "Context guard: refused {} output of ~{}k tokens, context exhausted \
                 ({}k/{}k)",
                tool_name,
                output_tokens / 1000,
                current_tokens / 1000,
                budget / 1000,
            ));
            return ToolOutput {
                output: format!(
                    "⚠️ CONTEXT LIMIT REACHED: cannot return this tool output (~{:.0}k tokens) \
                     because the context window is nearly full ({:.0}k/{}k tokens). \
                     accept_large_output does not apply here: there is no room left to spend. \
                     Use /compact to free space, then retry with a narrower query.",
                    output_tokens as f32 / 1000.0,
                    current_tokens as f32 / 1000.0,
                    budget / 1000,
                ),
                title: output.title,
                metadata: output.metadata,
                images: output.images,
            };
        }

        // How much of this output the remaining context could absorb.
        let max_tokens = (threshold_tokens - current_tokens).min(single_max_tokens);

        // Convert token limit back to approximate character limit
        let max_chars = max_tokens * 4;

        if output.output.len() <= max_chars {
            return output;
        }

        if !accept_large_output {
            crate::logging::info(&format!(
                "Context guard: refused {} output of ~{}k tokens \
                 (context: {}k/{}k, {:.0}% used); caller may retry with accept_large_output",
                tool_name,
                output_tokens / 1000,
                current_tokens / 1000,
                budget / 1000,
                (current_tokens as f32 / budget as f32) * 100.0,
            ));
            return ToolOutput {
                output: Self::oversized_output_refusal(
                    output_tokens,
                    max_tokens,
                    current_tokens,
                    budget,
                ),
                title: output.title,
                metadata: output.metadata,
                images: output.images,
            };
        }

        crate::logging::info(&format!(
            "Context guard: truncating {} output from ~{}k to ~{}k tokens \
             (context: {}k/{}k, {:.0}% used)",
            tool_name,
            output_tokens / 1000,
            max_tokens / 1000,
            current_tokens / 1000,
            budget / 1000,
            (current_tokens as f32 / budget as f32) * 100.0,
        ));

        // Truncate the output, keeping the beginning (usually most relevant)
        // Keep the beginning, which is usually the most relevant part, and leave
        // headroom for the notice itself. `max_chars` is at least 800 here: the
        // exhaustion check above already returned for anything tighter.
        let kept = &output.output[..output
            .output
            .floor_char_boundary(max_chars.saturating_sub(150))];
        let truncated = format!(
            "{}\n\n⚠️ OUTPUT TRUNCATED: you passed accept_large_output, so this ~{:.0}k \
             token result was returned truncated instead of withheld \
             ({:.0}k/{}k tokens were already used). Only the first ~{:.0}k tokens are \
             above, and they are now spent from this session's context. If the answer \
             is not in them, narrow the query rather than repeating this call.",
            kept,
            output_tokens as f32 / 1000.0,
            current_tokens as f32 / 1000.0,
            budget / 1000,
            max_tokens as f32 / 1000.0,
        );

        ToolOutput {
            output: truncated,
            title: output.title,
            metadata: output.metadata,
            images: output.images,
        }
    }

    /// Register a tool dynamically (for MCP tools, etc.)
    pub async fn register(&self, name: String, tool: Arc<dyn Tool>) {
        let mut tools = self.tools.write().await;
        let is_mcp = tool.mcp_identity().is_some();
        tools.insert(name, tool);
        if is_mcp {
            self.record_mcp_surface(&tools);
        }
    }

    fn record_mcp_surface(&self, tools: &HashMap<String, Arc<dyn Tool>>) {
        let mut index = self.mcp_policy.write().unwrap_or_else(|e| e.into_inner());
        index.current.clear();
        for (alias, tool) in tools {
            if let Some((server, raw)) = tool.mcp_identity() {
                let identity = (server.to_string(), raw.to_string());
                index.current.insert(alias.clone(), identity.clone());
                let names = index.history.entry(identity).or_default();
                names.insert(alias.clone());
                names.insert(crate::mcp::dispatch_name(server, raw));
            }
        }
    }

    fn mcp_alias(&self, server: &str, raw: &str) -> Option<String> {
        self.mcp_policy
            .read()
            .unwrap_or_else(|e| e.into_inner())
            .current
            .iter()
            .find(|(_, identity)| identity.0 == server && identity.1 == raw)
            .map(|(alias, _)| alias.clone())
    }

    fn mcp_policy_names(&self, server: &str, raw: &str) -> HashSet<String> {
        let index = self.mcp_policy.read().unwrap_or_else(|e| e.into_inner());
        let mut names = index
            .history
            .get(&(server.into(), raw.into()))
            .cloned()
            .unwrap_or_default();
        names.insert(crate::mcp::dispatch_name(server, raw));
        names
    }

    fn policy_names(&self, name: &str) -> HashSet<String> {
        let index = self.mcp_policy.read().unwrap_or_else(|e| e.into_inner());
        let mut names = index
            .current
            .get(name)
            .and_then(|identity| index.history.get(identity))
            .cloned()
            .unwrap_or_default();
        names.insert(name.to_string());
        names
    }

    pub(crate) fn tool_is_allowed(&self, allowed: &HashSet<String>, name: &str) -> bool {
        self.policy_names(name)
            .iter()
            .any(|name| tool_name_is_allowed(allowed, name))
    }

    pub(crate) fn tool_is_disabled(&self, disabled: &HashSet<String>, name: &str) -> bool {
        self.policy_names(name)
            .iter()
            .any(|name| tool_name_is_disabled(disabled, name))
    }

    /// Original `(server, tool)` for a registered MCP alias. Aliases are
    /// sanitized for providers, so they cannot be split back reliably.
    pub(crate) fn mcp_identity_for_alias(&self, alias: &str) -> Option<(String, String)> {
        self.mcp_policy
            .read()
            .unwrap_or_else(|e| e.into_inner())
            .current
            .get(alias)
            .cloned()
    }

    /// Whether this exact configured server has registered tools. Dispatch
    /// aliases are normalized and may be collision-suffixed, so callers must
    /// not infer server membership by matching a name prefix.
    pub fn has_mcp_tools_for_server(&self, server: &str) -> bool {
        self.mcp_policy
            .read()
            .unwrap_or_else(|e| e.into_inner())
            .current
            .values()
            .any(|(owner, _)| owner == server)
    }

    fn mcp_dispatch_is_allowed(
        &self,
        session: &str,
        server: &str,
        raw: &str,
        alias: &str,
        surface: &str,
    ) -> bool {
        let Some(policy) = session_tool_policy(session) else {
            return true;
        };
        let mut names = self.mcp_policy_names(server, raw);
        names.insert(alias.to_string());
        policy.allowed_tools.as_ref().is_none_or(|allowed| {
            allowed.contains(surface)
                || names.iter().any(|name| tool_name_is_allowed(allowed, name))
        }) && !names
            .iter()
            .any(|name| tool_name_is_disabled(&policy.disabled_tools, name))
    }

    /// True when every fresh MCP tool already exists with an identical
    /// description and input schema, so replacing it would change nothing.
    fn mcp_tools_match(
        current: &HashMap<String, Arc<dyn Tool>>,
        fresh: &[(String, Arc<dyn Tool>)],
    ) -> bool {
        let by_identity: HashMap<(&str, &str), &Arc<dyn Tool>> = current
            .values()
            .filter_map(|tool| tool.mcp_identity().map(|id| (id, tool)))
            .collect();
        fresh.iter().all(|(_, tool)| {
            tool.mcp_identity()
                .and_then(|id| by_identity.get(&id))
                .is_some_and(|existing| {
                    existing.description() == tool.description()
                        && existing.parameters_schema() == tool.parameters_schema()
                })
        })
    }

    /// Refresh connected servers, retaining cached proxies for offline servers.
    /// Recompute aliases over the combined surface, not only the live subset.
    pub async fn refresh_mcp_tools(
        &self,
        fresh: Vec<(String, Arc<dyn Tool>)>,
        refreshed_servers: &[String],
    ) {
        self.refresh_mcp_tools_inner(fresh, refreshed_servers, false)
            .await;
    }

    /// Like [`Self::refresh_mcp_tools`], for a single newly connected server.
    /// The cached proxies advertised at spawn usually match the live catalog
    /// exactly, and rebuilding every alias across ~400 tools for each of ~13
    /// connections per session was most of a reload storm's CPU. When the
    /// server's tools are already registered with identical identities and
    /// definitions, nothing about the combined surface (and so no alias) can
    /// change, so skip the rebuild. Removals still go through the full path.
    pub async fn refresh_connected_mcp_server(
        &self,
        fresh: Vec<(String, Arc<dyn Tool>)>,
        server: &str,
    ) {
        self.refresh_mcp_tools_inner(fresh, std::slice::from_ref(&server.to_string()), true)
            .await;
    }

    async fn refresh_mcp_tools_inner(
        &self,
        fresh: Vec<(String, Arc<dyn Tool>)>,
        refreshed_servers: &[String],
        skip_if_unchanged: bool,
    ) {
        let mut tools = self.tools.write().await;
        if skip_if_unchanged {
            let mut existing: Vec<(&str, &str)> = tools
                .values()
                .filter_map(|tool| tool.mcp_identity())
                .filter(|(server, _)| refreshed_servers.iter().any(|s| s == server))
                .collect();
            let mut incoming: Vec<(&str, &str)> = fresh
                .iter()
                .filter_map(|(_, tool)| tool.mcp_identity())
                .collect();
            existing.sort_unstable();
            incoming.sort_unstable();
            if existing == incoming && Self::mcp_tools_match(&tools, &fresh) {
                return;
            }
        }
        let mut proxies: Vec<Arc<dyn Tool>> = tools
            .values()
            .filter(|tool| {
                tool.mcp_identity()
                    .is_some_and(|(server, _)| !refreshed_servers.iter().any(|s| s == server))
            })
            .cloned()
            .collect();
        proxies.extend(fresh.into_iter().map(|(_, tool)| tool));
        let defs: Vec<_> = proxies
            .iter()
            .map(|tool| {
                let (server, raw) = tool.mcp_identity().expect("MCP proxy");
                (
                    server.to_string(),
                    crate::mcp::McpToolDef {
                        name: raw.to_string(),
                        description: None,
                        input_schema: Value::Null,
                    },
                )
            })
            .collect();
        let names = crate::mcp::dispatch_names(&defs);
        tools.retain(|_, tool| tool.mcp_identity().is_none());
        tools.extend(names.into_iter().zip(proxies));
        self.record_mcp_surface(&tools);
    }

    /// Atomically replace the MCP surface. Aliases depend on the complete set,
    /// so inserting only new keys leaves obsolete cached aliases callable.
    pub async fn reconcile_mcp_tools(&self, fresh: Vec<(String, Arc<dyn Tool>)>) {
        let mut tools = self.tools.write().await;
        tools.retain(|_, tool| tool.mcp_identity().is_none());
        tools.extend(fresh);
        self.record_mcp_surface(&tools);
    }

    /// Remove exact server membership, never a lossy normalized prefix.
    pub async fn unregister_mcp_server(&self, server: &str) -> Vec<String> {
        let mut tools = self.tools.write().await;
        let mut removed = Vec::new();
        tools.retain(|name, tool| {
            let keep = !tool
                .mcp_identity()
                .is_some_and(|(owner, _)| owner == server);
            if !keep {
                removed.push(name.clone());
            }
            keep
        });
        self.record_mcp_surface(&tools);
        removed
    }

    /// Register self-dev tools (only for canary/self-dev sessions)
    pub async fn register_selfdev_tools(&self) {
        // Self-dev management tool
        let selfdev_tool = selfdev::SelfDevTool::new();
        self.register(
            "selfdev".to_string(),
            Arc::new(selfdev_tool) as Arc<dyn Tool>,
        )
        .await;

        // Debug socket tool for direct debug socket access
        let debug_socket_tool = debug_socket::DebugSocketTool::new();
        self.register(
            "debug_socket".to_string(),
            Arc::new(debug_socket_tool) as Arc<dyn Tool>,
        )
        .await;
    }

    /// Register ambient-mode tools (only for ambient sessions)
    pub async fn register_ambient_tools(&self) {
        self.register(
            "end_ambient_cycle".to_string(),
            Arc::new(ambient::EndAmbientCycleTool::new()) as Arc<dyn Tool>,
        )
        .await;

        self.register(
            "schedule_ambient".to_string(),
            Arc::new(ambient::ScheduleAmbientTool::new()) as Arc<dyn Tool>,
        )
        .await;

        self.register(
            "request_permission".to_string(),
            Arc::new(ambient::RequestPermissionTool::new()) as Arc<dyn Tool>,
        )
        .await;

        self.register(
            "send_message".to_string(),
            Arc::new(ambient::SendChannelMessageTool::new()) as Arc<dyn Tool>,
        )
        .await;
    }

    /// Unregister a tool
    pub async fn unregister(&self, name: &str) -> Option<Arc<dyn Tool>> {
        let mut tools = self.tools.write().await;
        let removed = tools.remove(name);
        self.record_mcp_surface(&tools);
        removed
    }

    /// Unregister all tools matching a prefix
    pub async fn unregister_prefix(&self, prefix: &str) -> Vec<String> {
        let mut tools = self.tools.write().await;
        let to_remove: Vec<String> = tools
            .keys()
            .filter(|k| k.starts_with(prefix))
            .cloned()
            .collect();
        for name in &to_remove {
            tools.remove(name);
        }
        self.record_mcp_surface(&tools);
        to_remove
    }

    /// Get shared access to the skill registry
    pub fn skills(&self) -> Arc<RwLock<SkillRegistry>> {
        self.skills.clone()
    }

    /// Get shared access to the compaction manager
    pub fn compaction(&self) -> Arc<RwLock<CompactionManager>> {
        self.compaction.clone()
    }
}

#[cfg(test)]
#[path = "registry_mcp_allow_list_tests.rs"]
mod mcp_allow_list_tests;

#[cfg(test)]
mod tests;

```
