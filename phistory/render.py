from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from phistory.models import _version_key
from phistory.registry import AGENTS, agent_sort_key

PROJECT_DESCRIPTION = (
    "Phistory automatically archives versioned system prompt snapshots from agent CLIs "
    "like Claude Code, Codex, Qwen Code, Qoder CLI, DeepSeek Harness, Antigravity, Grok Build, MiniMax Code, "
    "Kimi Code, MiMo Code, OpenClaw, Hermes, Kimi CLI, opencode, Pi, and Oh My Pi."
)
CAPTURE_DOC = Path("docs/captures.md")
CAPTURE_JSON = Path("captures/index.json")
CHINESE_README = Path("README_zh.md")


def render_index(root: Path, output: Path) -> None:
    rows = read_capture_rows(root)
    base = output.parent
    output.write_text(_readme_markdown(rows, base), encoding="utf-8")
    (base / CHINESE_README).write_text(_readme_zh_markdown(rows, base), encoding="utf-8")
    _write_capture_doc(rows, base)
    _write_capture_json(rows, output.parent)


def read_capture_rows(root: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for meta_path in sorted(root.glob("*/*/variants/*/meta.json")):
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        variant_dir = meta_path.parent
        version_dir = variant_dir.parent.parent
        variant_meta = meta.get("variant") if isinstance(meta.get("variant"), dict) else {}
        agent_id = meta.get("agent_id") or version_dir.parent.name
        version = meta.get("version") or version_dir.name
        variant_id = variant_meta.get("id") or variant_dir.name
        agent = AGENTS.get(agent_id)
        registered_variant = (
            next((item for item in agent.capture_variants if item.id == variant_id), None)
            if agent is not None
            else None
        )
        if registered_variant is not None and not registered_variant.supports_version(version):
            continue
        prompt = variant_dir / "prompt.md"
        trace = variant_dir / "trace.jsonl"
        static_prompts = version_dir / "static" / "prompts.md"
        static_prompts_json = version_dir / "static" / "prompts.json"
        static_candidates_json = version_dir / "static" / "candidates.json"
        if not prompt.exists() or not trace.exists():
            continue
        rows.append(
            {
                "agent": meta.get("agent") or meta.get("agent_id") or version_dir.parent.name,
                "agent_id": agent_id,
                "version": version,
                "variant_id": variant_id,
                "variant_label": variant_meta.get("label") or variant_dir.name,
                "variant_dimensions": variant_meta.get("dimensions") or {},
                "observed": meta.get("observed") or {},
                "capture_selection": meta.get("capture_selection") or {},
                "capture_status": meta.get("capture_status") or "captured",
                "published_at": meta.get("published_at") or "",
                "captured_at": meta.get("captured_at") or "",
                "prompt": prompt,
                "trace": trace,
                "static_prompts": static_prompts if static_prompts.exists() else None,
                "static_prompts_json": static_prompts_json if static_prompts_json.exists() else None,
                "static_candidates_json": static_candidates_json if static_candidates_json.exists() else None,
                "meta": meta_path,
            }
        )
    return rows


def _readme_markdown(rows: list[dict[str, Any]], base: Path) -> str:
    status_rows = _agent_status_rows(rows)
    last_update = _latest_capture_time(rows)
    latest_capture = _latest_capture_row(rows)
    lines = [
        "# Phistory",
        "",
        "[中文](README_zh.md)",
        "",
        "Phistory tracks how system prompts change across popular coding-agent CLIs like Claude Code, Codex, Qwen Code, Qoder CLI, DeepSeek Harness, Antigravity, Grok Build, MiniMax Code, Kimi Code, MiMo Code, OpenClaw, Hermes, Kimi CLI, opencode, Pi, and Oh My Pi.",
        "",
        (
            "Open the web viewer to compare prompt snapshots across versions and see how agent design "
            "changes through prompts, tools, policies, and runtime instructions."
        ),
        "The default diff includes the main request's prompts, all message roles, and tools. Select **System** for top-level prompts plus system/developer messages, or **Messages** for the ordered conversation. Capture paths and labelled runtime values are normalized for comparison; **Trace** retains the raw request. Links can pin `scope=system` or `scope=messages`. Version-picker change bars describe the archived `prompt.md` only.",
        "",
        "**Start here:** [phistory.cc](https://phistory.cc/)",
        "",
        "[Harness source archive](sources.html) preserves prompt templates, assembly code, and tool declarations for additional projects from the 95-agent survey. Source files have their own provenance and are kept separate from runtime request captures.",
        "",
    ]
    if latest_capture:
        lines.extend(
            [
                (
                    f"> Checks for new releases daily. Archive last updated: **{_human_time(latest_capture['captured_at'])}**."
                ),
                "",
            ]
        )
    lines.extend(
        [
            "![Phistory prompt diff viewer](docs/screenshot.png)",
            "",
            "## Why Use It",
            "",
            "- Follow how Anthropic, OpenAI, and other agent builders iterate on system prompts over time.",
            "- See when new tools, permission checks, model defaults, and user-confirmation rules are added.",
            "- Compare how different CLIs structure agent behavior, tool use, and developer-facing constraints.",
            "- Cite stable prompt snapshots in posts, research notes, audits, or debugging reports.",
            "",
            "## How It Works",
            "",
            (
                "For each supported release, Phistory installs the exact CLI package and runs each configured snapshot through "
                "[`claude-tap`](https://github.com/WEIFENG2333/claude-tap), captures the prompt-bearing HTTP "
                "request without calling the real model provider, and stores the result under "
                "`captures/<agent>/<version>/variants/<variant>/` with `prompt.md`, `trace.jsonl`, and `meta.json`. "
                "Capture configurations use a `default` snapshot as their baseline; selected models or modes are stored as additional variants."
            ),
            "",
            (
                "Claude Code's `default` snapshot uses the official API path without pinning a model; the previous "
                "custom-API capture is preserved as `non-official`. Its additional fixed-model official "
                "API snapshots pin `claude-fable-5-1` in `official-fable-5-1`, `claude-fable-5` in `official-fable`, "
                "`claude-opus-5-6[1m]` in `official-opus-5-6`, "
                "`claude-opus-5-5[1m]` in `official-opus-5-5`, `claude-opus-5[1m]` in `official-opus`, "
                "`claude-opus-4-8[1m]` in `official-opus-4-8`, `claude-opus-4-7[1m]` in `official-opus-4-7`, "
                "`claude-sonnet-5-6` in `official-sonnet-5-6`, "
                "`claude-sonnet-5-5` in `official-sonnet-5-5`, `claude-sonnet-5` in `official`, "
                "`claude-haiku-5-5` in `official-haiku-5-5`, and `claude-haiku-4-5` in `official-haiku`; default and all fixed-model lanes use "
                "transparent forward-proxy capture so "
                "`ANTHROPIC_BASE_URL` remains unset; capture-only mode returns a dummy response locally instead "
                "of calling the model provider. Historical entries in these lanes run each old CLI against the "
                "same explicit model; they do not reconstruct the model that was the official default "
                "when that CLI was released. Each lane keeps its verified model-support floor; Haiku 5.5 starts at the earliest verified release 2.1.293. "
                "Opus 5.6 and Sonnet 5.6 start at the verified 2.1.354 release. "
                "The verification-required Mythos 5.1 and Mythos 5 lanes pin `claude-mythos-5-1` and `claude-mythos-5` "
                "from the earliest verified release 2.1.296. These capture-only archives do not verify account access."
            ),
            "",
            (
                "Claude Code captures deliberately set `DISABLE_GROWTHBOOK=1` and `DISABLE_TELEMETRY=1` "
                "so remote feature assignments are not fetched, and `CLAUDE_CODE_TOTAL_TOKENS_REMINDER=off` so "
                "the internal rolling task-budget reminder does not enter archived prompts. These snapshots use a "
                "deterministic, documented baseline rather than the rollout state at capture time; the baseline is "
                "recorded in `meta.json`."
            ),
            "",
            (
                "Phistory also extracts static prompt-like strings from recent Claude Code packages and prompt material "
                "from exact official executables for retired Qoder releases, storing them under `captures/<agent>/<version>/static/`. "
                "The candidate archive keeps the raw extraction input so matching "
                "rules can be improved later without reinstalling every historical package."
            ),
            "",
            "Codex GPT-6 Sol starts at the published `0.157.0-alpha.10` preview; stable `0.156.0` does not bundle its model metadata. See [the capture boundary](docs/research/opus-5-5-gpt-6-sol.md).",
            "",
            "GitHub Actions checks automatically tracked CLI releases every day and commits new snapshots when they appear.",
            "",
            "Legacy Kimi CLI is archived through `1.51.0`. Its final `1.52.0` release only prints a migration notice ([upstream change](https://github.com/MoonshotAI/kimi-cli/pull/2666)), so it is excluded from automatic latest captures. Kimi Code continues to be tracked separately.",
            "",
            "## Local Development",
            "",
            "Use the hosted viewer at [phistory.cc](https://phistory.cc/). These commands are for local development, capture reproduction, historical backfills, and regenerating generated files.",
            "",
            "```bash",
            "# Install the locked development environment.",
            "uv sync --all-groups",
            "",
            "# Capture the latest release and every configured snapshot for each active CLI (Linux CI).",
            "uv run phistory capture --latest --agents claude-code,codex,qwen-code,dsh,antigravity,grok,minimax-code,kimi-code,mimo,openclaw,hermes,opencode,pi,omp",
            "",
            "# Capture only selected Codex snapshots.",
            "uv run phistory capture --latest --agents codex --variants default,gpt-5.6-sol,gpt-5.6-terra,gpt-5.6-luna,gpt-5.5",
            "",
            "# Capture Claude Code's actual default, custom-API, and fixed-model official snapshots.",
            f"uv run phistory capture --latest --agents claude-code --variants {','.join(variant.id for variant in AGENTS['claude-code'].capture_variants)}",
            "",
            "# Capture a historical version range for one agent.",
            "uv run phistory backfill claude-code --from 2.1.113 --to latest",
            "",
            "# Rebuild static prompt files for the latest 10 captured Claude Code versions.",
            "uv run phistory extract-static claude-code --latest-captured 10",
            "",
            "# Archive prompt material from exact official executables for retired Qoder releases.",
            "uv run phistory archive-static qoder --from 0.0.16 --to 0.2.7",
            "",
            "# Regenerate README.md, README_zh.md, docs/captures.md, and captures/index.json.",
            "uv run phistory render-index",
            "",
            "# Regenerate the static web viewer at index.html.",
            "uv run phistory render-site",
            "```",
            "",
            "## Supported Agents",
            "",
            "- Claude Code (`@anthropic-ai/claude-code`)",
            "- Codex CLI (`@openai/codex`)",
            "- Qwen Code (`@qwen-code/qwen-code`)",
            "- Qoder CLI (`@qoder-ai/qodercli`)",
            "- DeepSeek Harness (`@deepseek-ai/dsh`)",
            "- Antigravity CLI (`google-antigravity/antigravity-cli`)",
            "- Grok Build (`@xai-official/grok`)",
            "- MiniMax Code desktop app ([official download](https://agent.minimax.io/download))",
            "- Kimi Code (`@moonshot-ai/kimi-code`)",
            "- MiMo Code (`@mimo-ai/cli`)",
            "- OpenClaw (`openclaw`)",
            "- Hermes Agent (`hermes-agent`)",
            "- Kimi CLI (`MoonshotAI/kimi-cli`, historical archive through `1.51.0`)",
            "- opencode (`opencode-ai`)",
            "- Pi (`@earendil-works/pi-coding-agent`)",
            "- Oh My Pi (`@oh-my-pi/pi-coding-agent`)",
            "",
        ]
    )

    lines.extend(["## Capture Status", ""])
    if last_update:
        lines.extend([f"Last capture update: {last_update}", ""])
    if status_rows:
        lines.extend(["| Agent | Latest | Versions | Snapshots | Last Captured |", "| --- | --- | ---: | ---: | --- |"])
        for row in status_rows:
            latest = row["latest"]
            prompt = _rel(latest["prompt"], base)
            latest_label = _latest_label(latest)
            lines.append(
                f"| {latest['agent']} | [{latest_label}]({prompt}) | {row['version_count']} | {row['count']} | "
                f"{_human_time(latest['captured_at'])} |"
            )
        lines.append("")
    else:
        lines.extend(["No captures yet.", ""])

    lines.extend(
        [
            "## Project Trend",
            "",
            "![Phistory star history](https://api.star-history.com/svg?repos=WEIFENG2333/phistory&type=Date)",
            "",
        ]
    )

    return "\n".join(lines)


def _readme_zh_markdown(rows: list[dict[str, Any]], base: Path) -> str:
    status_rows = _agent_status_rows(rows)
    last_update = _latest_capture_time(rows)
    latest_capture = _latest_capture_row(rows)
    lines = [
        "# Phistory",
        "",
        "[English](README.md)",
        "",
        "Phistory 追踪 Claude Code、Codex、Qwen Code、Qoder CLI、DeepSeek Harness、Antigravity、Grok Build、MiniMax Code、Kimi Code、MiMo Code、OpenClaw、Hermes、Kimi CLI、opencode、Pi、Oh My Pi 等热门 coding-agent CLI 的系统提示词如何随版本变化。",
        "",
        (
            "打开网页查看器，可以对比不同版本的提示词快照，从 prompts、tools、策略和运行时指令里观察 "
            "agent 设计如何变化。"
        ),
        "",
        "**从这里开始：** [phistory.cc](https://phistory.cc/)",
        "",
        "[Harness 源码归档](sources.html)保存 95 项调研中新增项目的提示词模板、装配代码与工具声明，保留完整原文件和来源，单独展示，不与真实请求捕获混用。",
        "",
    ]
    if latest_capture:
        lines.extend(
            [
                (f"> 每天自动检查新版本，归档最近更新于 **{_human_time(latest_capture['captured_at'])}**。"),
                "",
            ]
        )
    lines.extend(
        [
            "![Phistory prompt diff viewer](docs/screenshot.png)",
            "",
            "## 为什么看它",
            "",
            "- 观察 Anthropic、OpenAI 等团队如何持续迭代 system prompt。",
            "- 看到新工具、权限检查、默认模型行为和用户确认规则是什么时候加入的。",
            "- 对比不同 CLI 如何组织 agent 行为、工具调用和面向开发者的约束。",
            "- 在文章、研究笔记、审计或排障记录里引用稳定的提示词快照。",
            "- 默认对比主请求中的提示词、全部角色消息和工具；**System** 筛选顶层提示词及 system/developer 消息，**Messages** 按请求顺序对比全部消息。链接支持 `scope=system` / `scope=messages`。对比时归一化采集路径和明确标注的运行环境值，**Trace** 保留原始请求。版本选择器的变化条仅反映归档 `prompt.md`。",
            "",
            "## 工作原理",
            "",
            (
                "Phistory 会安装每个受支持的具体 CLI 版本，再通过 "
                "[`claude-tap`](https://github.com/WEIFENG2333/claude-tap) 分别运行每个已配置快照，抓取包含系统提示词的 "
                "HTTP 请求，不调用真实模型服务，然后把结果保存到 "
                "`captures/<agent>/<version>/variants/<variant>/`，里面包含 `prompt.md`、`trace.jsonl` 和 "
                "`meta.json`。抓取配置以 `default` 快照为基线，显式选择的模型或模式会作为额外变体保存。"
            ),
            "",
            (
                "Claude Code 的 `default` 快照使用官方 API 路径且不指定模型；旧的非官方／自定义 API 路径保留为 `non-official`。"
                "固定模型的官方 API 快照按 Fable、Opus、Sonnet、Haiku 排列："
                "在 `official-fable-5-1` 中固定使用 `claude-fable-5-1`，在 `official-fable` 中固定使用 `claude-fable-5`，"
                "在 `official-opus-5-6` 中固定使用 `claude-opus-5-6[1m]`，"
                "在 `official-opus-5-5` 中固定使用 `claude-opus-5-5[1m]`，在 `official-opus` 中固定使用 `claude-opus-5[1m]`，"
                "在 `official-opus-4-8` 中固定使用 `claude-opus-4-8[1m]`，在 `official-opus-4-7` 中固定使用 "
                "`claude-opus-4-7[1m]`，在 `official-sonnet-5-6` 中固定使用 `claude-sonnet-5-6`，在 `official-sonnet-5-5` 中固定使用 `claude-sonnet-5-5`，在 `official` 中固定使用 `claude-sonnet-5`，"
                "在 `official-haiku-5-5` 中固定使用 `claude-haiku-5-5`，在 `official-haiku` 中固定使用 "
                "`claude-haiku-4-5`。默认线路与固定模型线路都通过透明正向代理抓取，"
                "使 `ANTHROPIC_BASE_URL` 保持未设置。capture-only 模式会在本地返回虚拟响应，不会调用真实模型服务。"
                "这些通道的历史条目会让每个旧版 CLI 显式使用同一个模型，并不还原该版本发布时的官方默认模型。"
                "每条线路保留已验证的模型支持起点；Haiku 5.5 从最早已验证的 2.1.293 开始。Opus 5.6 和 Sonnet 5.6 从已验证的 2.1.354 开始。"
                "另有需要组织验证的 Mythos 5.1 与 Mythos 5 线路，分别固定 `claude-mythos-5-1` 与 `claude-mythos-5`，"
                "从最早已验证的 2.1.296 开始；这些仅捕获请求的归档不验证账号访问资格。"
            ),
            "",
            (
                "Claude Code 抓取会固定设置 `DISABLE_GROWTHBOOK=1` 和 `DISABLE_TELEMETRY=1`，避免拉取远程灰度配置。"
                "同时设置 `CLAUDE_CODE_TOTAL_TOKENS_REMINDER=off`，避免内部滚动任务预算提醒进入归档提示词。"
                "因此快照采用明确记录的确定性基线，而不是抓取当天的灰度状态；该基线会记录在 `meta.json` 中。"
            ),
            "",
            (
                "Phistory 还会从近期 Claude Code 安装包里提取疑似静态 prompt 的字符串，并从退役 Qoder 版本的"
                "精确官方可执行文件中提取 prompt 内容，保存在 `captures/<agent>/<version>/static/`。候选文件会保留原始内容，"
                "方便以后改进匹配规则时不用重新安装所有历史包。"
            ),
            "",
            "Codex GPT-6 Sol 从已发布的 `0.157.0-alpha.10` 预览版开始归档；稳定版 `0.156.0` 尚未内置其模型元数据，详见[采集边界](docs/research/opus-5-5-gpt-6-sol.md)。",
            "",
            "GitHub Actions 每天检查一次已自动追踪的 CLI 版本；发现新版本后，会自动抓取并提交新的提示词快照。",
            "",
            "旧 Kimi CLI 的历史归档保留到 `1.51.0`。最终版 `1.52.0` 只输出迁移提示（[上游变更](https://github.com/MoonshotAI/kimi-cli/pull/2666)），因此已退出自动最新版本采集；新版 Kimi Code 继续独立追踪。",
            "",
            "## 本地开发",
            "",
            "日常查看直接使用托管网页：[phistory.cc](https://phistory.cc/)。下面这些命令主要用于本地开发、复现抓取、回填历史版本，以及重新生成项目里的生成文件。",
            "",
            "```bash",
            "# 安装锁定的开发环境。",
            "uv sync --all-groups",
            "",
            "# 在 Linux CI 中抓取每个仍在追踪的 CLI 的最新版本及其全部已配置快照。",
            "uv run phistory capture --latest --agents claude-code,codex,qwen-code,dsh,antigravity,grok,minimax-code,kimi-code,mimo,openclaw,hermes,opencode,pi,omp",
            "",
            "# 只抓取 Codex 的指定快照。",
            "uv run phistory capture --latest --agents codex --variants default,gpt-5.6-sol,gpt-5.6-terra,gpt-5.6-luna,gpt-5.5",
            "",
            "# 抓取 Claude Code 的真实默认、非官方与全部固定模型官方快照。",
            f"uv run phistory capture --latest --agents claude-code --variants {','.join(variant.id for variant in AGENTS['claude-code'].capture_variants)}",
            "",
            "# 回填某个 agent 的历史版本区间。",
            "uv run phistory backfill claude-code --from 2.1.113 --to latest",
            "",
            "# 重建最近 10 个已捕获 Claude Code 版本的静态 prompt 文件。",
            "uv run phistory extract-static claude-code --latest-captured 10",
            "",
            "# 从退役 Qoder 版本的精确官方可执行文件中归档 prompt 内容。",
            "uv run phistory archive-static qoder --from 0.0.16 --to 0.2.7",
            "",
            "# 重新生成 README.md、README_zh.md、docs/captures.md 和 captures/index.json。",
            "uv run phistory render-index",
            "",
            "# 重新生成静态网页查看器 index.html。",
            "uv run phistory render-site",
            "```",
            "",
            "## 支持的 Agent",
            "",
            "- Claude Code (`@anthropic-ai/claude-code`)",
            "- Codex CLI (`@openai/codex`)",
            "- Qwen Code (`@qwen-code/qwen-code`)",
            "- Qoder CLI (`@qoder-ai/qodercli`)",
            "- DeepSeek Harness (`@deepseek-ai/dsh`)",
            "- Antigravity CLI (`google-antigravity/antigravity-cli`)",
            "- Grok Build (`@xai-official/grok`)",
            "- MiniMax Code 桌面应用（[官方下载](https://agent.minimax.io/download)）",
            "- Kimi Code (`@moonshot-ai/kimi-code`)",
            "- MiMo Code (`@mimo-ai/cli`)",
            "- OpenClaw (`openclaw`)",
            "- Hermes Agent (`hermes-agent`)",
            "- Kimi CLI（`MoonshotAI/kimi-cli`，历史归档保留到 `1.51.0`）",
            "- opencode (`opencode-ai`)",
            "- Pi (`@earendil-works/pi-coding-agent`)",
            "- Oh My Pi (`@oh-my-pi/pi-coding-agent`)",
            "",
        ]
    )

    lines.extend(["## 抓取状态", ""])
    if last_update:
        lines.extend([f"最近抓取更新：{last_update}", ""])
    if status_rows:
        lines.extend(["| Agent | 最新版本 | 版本数 | 快照数 | 最近抓取 |", "| --- | --- | ---: | ---: | --- |"])
        for row in status_rows:
            latest = row["latest"]
            prompt = _rel(latest["prompt"], base)
            latest_label = _latest_label(latest)
            lines.append(
                f"| {latest['agent']} | [{latest_label}]({prompt}) | {row['version_count']} | {row['count']} | "
                f"{_human_time(latest['captured_at'])} |"
            )
        lines.append("")
    else:
        lines.extend(["暂无抓取。", ""])

    lines.extend(
        [
            "## 项目趋势",
            "",
            "![Phistory star history](https://api.star-history.com/svg?repos=WEIFENG2333/phistory&type=Date)",
            "",
        ]
    )

    return "\n".join(lines)


def _write_capture_doc(rows: list[dict[str, Any]], base: Path) -> None:
    output = base / CAPTURE_DOC
    output.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Capture Index",
        "",
        (
            "Full generated index of archived prompt snapshots. `static-only` rows contain prompt material extracted "
            "from the exact published executable because the retired client can no longer produce a live request; "
            "metadata distinguishes exact templates from prompt-candidate archives. "
            "The short project overview lives in [README.md](../README.md)."
        ),
        "",
    ]
    if not rows:
        lines.extend(["No captures yet.", ""])
    else:
        lines.append(
            "| Agent | Version | Variant | Status | Published | Captured | Snapshot | Static | Candidates | Raw Trace |"
        )
        lines.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
        for row in _sorted_capture_rows(rows):
            prompt = _rel(row["prompt"], output.parent)
            trace = _rel(row["trace"], output.parent)
            static = _optional_link(row.get("static_prompts"), output.parent, "prompts.md")
            candidates = _optional_link(row.get("static_candidates_json"), output.parent, "candidates.json")
            published = _human_time(row["published_at"])
            captured = _human_time(row["captured_at"])
            prompt_label = _snapshot_label(row["agent_id"], row["version"], row["variant_id"], published)
            lines.append(
                f"| {row['agent']} | `{row['version']}` | `{row['variant_id']}` | `{row['capture_status']}` | "
                f"{published} | {captured} | "
                f"[{prompt_label}]({prompt}) | {static} | {candidates} | [trace.jsonl]({trace}) |"
            )
        lines.append("")
    output.write_text("\n".join(lines), encoding="utf-8")


def _write_capture_json(rows: list[dict[str, Any]], base: Path) -> None:
    output = base / CAPTURE_JSON
    output.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "description": PROJECT_DESCRIPTION,
        "site": "https://phistory.cc/",
        "updated_at": _latest_capture_iso(rows),
        "agents": [
            {
                "agent_id": item["latest"]["agent_id"],
                "agent": item["latest"]["agent"],
                "latest_version": item["latest"]["version"],
                "latest_published_at": item["latest"]["published_at"],
                "latest_captured_at": item["latest"]["captured_at"],
                "versions": item["version_count"],
                "snapshots": item["count"],
            }
            for item in _agent_status_rows(rows)
        ],
        "captures": [_capture_json_row(row, base) for row in _sorted_capture_rows(rows)],
    }
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _capture_json_row(row: dict[str, Any], base: Path) -> dict[str, Any]:
    payload = {
        "agent_id": row["agent_id"],
        "agent": row["agent"],
        "version": row["version"],
        "variant_id": row["variant_id"],
        "variant_label": row["variant_label"],
        "variant_dimensions": row["variant_dimensions"],
        "observed": row["observed"],
        "capture_status": row["capture_status"],
        "published_at": row["published_at"],
        "captured_at": row["captured_at"],
        "prompt": _rel(row["prompt"], base),
        "trace": _rel(row["trace"], base),
        "meta": _rel(row["meta"], base),
    }
    if row.get("static_prompts"):
        payload["static_prompts"] = _rel(row["static_prompts"], base)
    if row.get("static_prompts_json"):
        payload["static_prompts_json"] = _rel(row["static_prompts_json"], base)
    if row.get("static_candidates_json"):
        payload["static_candidates_json"] = _rel(row["static_candidates_json"], base)
    return payload


def _rel(path: Path, base: Path) -> str:
    try:
        return path.resolve().relative_to(base.resolve()).as_posix()
    except ValueError:
        return Path(os.path.relpath(path.resolve(), base.resolve())).as_posix()


def _optional_link(path: Path | None, base: Path, label: str) -> str:
    if path is None:
        return ""
    return f"[{label}]({_rel(path, base)})"


def _human_time(value: str) -> str:
    dt = _parse_time(value)
    if dt is None:
        return value.strip() if value else ""
    return dt.strftime("%Y-%m-%d %H:%M UTC")


def _snapshot_label(agent_id: str, version: str, variant_id: str, published: str) -> str:
    published_part = f", published {published}" if published else ""
    return f"{agent_id} {version} [{variant_id}]{published_part}"


def _latest_label(row: dict[str, Any]) -> str:
    published = _date_only(row["published_at"])
    if not published:
        return row["version"]
    return f"{row['version']} - {published}"


def _date_only(value: str) -> str:
    dt = _parse_time(value)
    if dt is None:
        return value[:10] if value else ""
    return dt.strftime("%Y-%m-%d")


def _parse_time(value: str) -> datetime | None:
    if not value:
        return None
    text = value.strip()
    normalized = text[:-1] + "+00:00" if text.endswith("Z") else text
    try:
        dt = datetime.fromisoformat(normalized)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _latest_capture_time(rows: list[dict[str, Any]]) -> str:
    value = _latest_capture_iso(rows)
    return _human_time(value) if value else ""


def _latest_capture_iso(rows: list[dict[str, Any]]) -> str:
    times = [dt for row in rows if (dt := _parse_time(row["captured_at"])) is not None]
    latest = max(times, default=None)
    return latest.isoformat().replace("+00:00", "Z") if latest else ""


def _latest_capture_row(rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    dated_rows = [(dt, row) for row in rows if (dt := _parse_time(row["captured_at"])) is not None]
    if not dated_rows:
        return None
    return max(dated_rows, key=lambda item: item[0])[1]


def _agent_status_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_agent: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        by_agent.setdefault(row["agent_id"], []).append(row)
    status = []
    for agent_id, agent_rows in by_agent.items():
        latest_version = max(agent_rows, key=_release_order_key)["version"]
        latest_rows = [row for row in agent_rows if row["version"] == latest_version]
        latest = next((row for row in latest_rows if row["variant_id"] == "default"), latest_rows[0])
        status.append(
            {
                "agent_id": agent_id,
                "latest": latest,
                "version_count": len({row["version"] for row in agent_rows}),
                "count": len(agent_rows),
            }
        )
    return sorted(status, key=lambda item: agent_sort_key(item["agent_id"]))


def _release_order_key(row: dict[str, Any]) -> tuple:
    agent = AGENTS.get(row["agent_id"])
    published = _parse_time(row.get("published_at", ""))
    chronology = published.timestamp() if agent and agent.source == "github-release" and published else 0
    return chronology, _version_key(row["version"])


def _sorted_capture_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    ordered = []
    for agent_id in sorted({row["agent_id"] for row in rows}, key=agent_sort_key):
        ordered.extend(
            sorted(
                (row for row in rows if row["agent_id"] == agent_id),
                key=lambda item: (
                    _release_order_key(item),
                    item["variant_id"] == "default",
                    item["variant_id"],
                ),
                reverse=True,
            )
        )
    return ordered
