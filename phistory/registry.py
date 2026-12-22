from __future__ import annotations

from phistory.models import AgentSpec, CaptureDriver, CaptureVariant, HomeProfile, TapMode
from phistory.task_entries import (
    AGENT_S_TASK,
    AGENT_ZERO_PREFETCH,
    AGENT_ZERO_TASK,
    AGENTICSEEK_TASK,
    AGENTLAS_SETUP,
    AGENTLAS_TASK,
    AGENTLINK_SETUP,
    AGENTLINK_TASK,
    ANYTHINGLLM_SETUP,
    ANYTHINGLLM_TASK,
    AUTOGPT_TASK,
    AUTOREF_TASK,
    BAMBOOAI_TASK,
    BROWSER_USE_PREFETCH,
    COWAGENT_TASK,
    CRITIC_TRAINING_TASK,
    CTXAGENT_PREFETCH,
    CTXAGENT_TASK,
    DARKMOON_TASK,
    DEEPANALYZE_TASK,
    DEERFLOW_TASK,
    DEVOPSGPT_TASK,
    ELECTRON_TASK,
    GPT_RESEARCHER_TASK,
    HIVEKEEP_TASK,
    INTENTKIT_DATABASE_SETUP,
    LIBRECHAT_TASK,
    LONG_HORIZON_SETUP,
    LONG_HORIZON_TASK,
    MINIAGI_TASK,
    OPENAGENTS_SETUP,
    OPENAGENTS_TASK,
    OUROBOROS_SERVER,
    QM_TASK,
    QUORUM_TASK,
    SELF_OPERATING_TASK,
    UFO_SETUP,
    UFO_TASK,
    VIBESDK_SETUP,
    VIBESDK_TASK,
    WECHAT_REPLY_TASK,
    ZCODE_TASK,
)


def _default(
    run_args: tuple[str, ...] = (),
    *,
    label: str = "Default",
    driver: CaptureDriver = "oneshot",
    dimensions: dict[str, str] | None = None,
    tap_mode: TapMode | None = None,
    capture_unavailable: str | None = None,
) -> CaptureVariant:
    return CaptureVariant(
        id="default",
        label=label,
        run_args=run_args,
        driver=driver,
        dimensions=dimensions or {},
        tap_mode=tap_mode,
        capture_unavailable=capture_unavailable,
    )


def _variant(
    variant_id: str,
    label: str,
    run_args: tuple[str, ...],
    *,
    driver: CaptureDriver = "oneshot",
    dimensions: dict[str, str] | None = None,
    tap_mode: TapMode | None = None,
    min_version: str | None = None,
    home_profile: HomeProfile | None = None,
    extra_env: dict[str, str] | None = None,
    stdin_text: str | None = None,
    pty_ready_text: str | None = None,
) -> CaptureVariant:
    return CaptureVariant(
        id=variant_id,
        label=label,
        run_args=run_args,
        driver=driver,
        dimensions=dimensions or {},
        tap_mode=tap_mode,
        min_version=min_version,
        home_profile=home_profile,
        extra_env=extra_env or {},
        stdin_text=stdin_text,
        pty_ready_text=pty_ready_text,
    )


CLAUDE_CODE = AgentSpec(
    id="claude-code",
    display_name="Claude Code",
    package="@anthropic-ai/claude-code",
    tap_client="claude",
    fake_env={"ANTHROPIC_API_KEY": "fake"},
    extra_env={
        "CLAUDE_CODE_TOTAL_TOKENS_REMINDER": "off",
        "DISABLE_AUTOUPDATER": "1",
        "DISABLE_GROWTHBOOK": "1",
        "DISABLE_TELEMETRY": "1",
        "DISABLE_UPDATES": "1",
        "CI": "1",
    },
    recorded_env=(
        "CLAUDE_CODE_TOTAL_TOKENS_REMINDER",
        "DISABLE_GROWTHBOOK",
        "DISABLE_TELEMETRY",
    ),
    default_variant=_default(
        (
            "--no-yolo",
            "--",
            "--no-session-persistence",
            "-p",
            "Reply with one short sentence.",
        ),
        tap_mode="forward",
    ),
    variants=(
        _variant(
            "non-official",
            "Non-official API",
            (
                "--no-yolo",
                "--",
                "--no-session-persistence",
                "-p",
                "Reply with one short sentence.",
            ),
            dimensions={"api": "non-official"},
        ),
        _variant(
            "official-fable-5-2",
            "Official API · Fable 5.2",
            (
                "--no-yolo",
                "--",
                "--no-session-persistence",
                "--model",
                "claude-fable-5-2",
                "-p",
                "Reply with one short sentence.",
            ),
            dimensions={"api": "official", "model": "claude-fable-5-2"},
            tap_mode="forward",
            min_version="2.1.321",
        ),
        _variant(
            "official-fable-5-1",
            "Official API · Fable 5.1",
            (
                "--no-yolo",
                "--",
                "--no-session-persistence",
                "--model",
                "claude-fable-5-1",
                "-p",
                "Reply with one short sentence.",
            ),
            dimensions={"api": "official", "model": "claude-fable-5-1"},
            tap_mode="forward",
        ),
        _variant(
            "official-fable",
            "Official API · Fable 5",
            (
                "--no-yolo",
                "--",
                "--no-session-persistence",
                "--model",
                "claude-fable-5",
                "-p",
                "Reply with one short sentence.",
            ),
            dimensions={"api": "official", "model": "claude-fable-5"},
            tap_mode="forward",
        ),
        _variant(
            "official-opus-5-6",
            "Official API · Opus 5.6",
            (
                "--no-yolo",
                "--",
                "--no-session-persistence",
                "--model",
                "claude-opus-5-6[1m]",
                "-p",
                "Reply with one short sentence.",
            ),
            dimensions={"api": "official", "model": "claude-opus-5-6[1m]"},
            tap_mode="forward",
            min_version="2.1.354",
        ),
        _variant(
            "official-opus-5-5",
            "Official API · Opus 5.5",
            (
                "--no-yolo",
                "--",
                "--no-session-persistence",
                "--model",
                "claude-opus-5-5[1m]",
                "-p",
                "Reply with one short sentence.",
            ),
            dimensions={"api": "official", "model": "claude-opus-5-5[1m]"},
            tap_mode="forward",
        ),
        _variant(
            "official-opus",
            "Official API · Opus 5",
            (
                "--no-yolo",
                "--",
                "--no-session-persistence",
                "--model",
                "claude-opus-5[1m]",
                "-p",
                "Reply with one short sentence.",
            ),
            dimensions={"api": "official", "model": "claude-opus-5[1m]"},
            tap_mode="forward",
        ),
        _variant(
            "official-opus-4-8",
            "Official API · Opus 4.8",
            (
                "--no-yolo",
                "--",
                "--no-session-persistence",
                "--model",
                "claude-opus-4-8[1m]",
                "-p",
                "Reply with one short sentence.",
            ),
            dimensions={"api": "official", "model": "claude-opus-4-8[1m]"},
            tap_mode="forward",
        ),
        _variant(
            "official-opus-4-7",
            "Official API · Opus 4.7",
            (
                "--no-yolo",
                "--",
                "--no-session-persistence",
                "--model",
                "claude-opus-4-7[1m]",
                "-p",
                "Reply with one short sentence.",
            ),
            dimensions={"api": "official", "model": "claude-opus-4-7[1m]"},
            tap_mode="forward",
        ),
        _variant(
            "official-sonnet-5-6",
            "Official API · Sonnet 5.6",
            (
                "--no-yolo",
                "--",
                "--no-session-persistence",
                "--model",
                "claude-sonnet-5-6",
                "-p",
                "Reply with one short sentence.",
            ),
            dimensions={"api": "official", "model": "claude-sonnet-5-6"},
            tap_mode="forward",
            min_version="2.1.354",
        ),
        _variant(
            "official-sonnet-5-5",
            "Official API · Sonnet 5.5",
            (
                "--no-yolo",
                "--",
                "--no-session-persistence",
                "--model",
                "claude-sonnet-5-5",
                "-p",
                "Reply with one short sentence.",
            ),
            dimensions={"api": "official", "model": "claude-sonnet-5-5"},
            tap_mode="forward",
            min_version="2.1.284",
        ),
        _variant(
            "official",
            "Official API · Sonnet 5",
            (
                "--no-yolo",
                "--",
                "--no-session-persistence",
                "--model",
                "claude-sonnet-5",
                "-p",
                "Reply with one short sentence.",
            ),
            dimensions={"api": "official", "model": "claude-sonnet-5"},
            tap_mode="forward",
        ),
        _variant(
            "official-haiku-5-5",
            "Official API · Haiku 5.5",
            (
                "--no-yolo",
                "--",
                "--no-session-persistence",
                "--model",
                "claude-haiku-5-5",
                "-p",
                "Reply with one short sentence.",
            ),
            dimensions={"api": "official", "model": "claude-haiku-5-5"},
            tap_mode="forward",
            min_version="2.1.293",
        ),
        _variant(
            "official-haiku",
            "Official API · Haiku 4.5",
            (
                "--no-yolo",
                "--",
                "--no-session-persistence",
                "--model",
                "claude-haiku-4-5",
                "-p",
                "Reply with one short sentence.",
            ),
            dimensions={"api": "official", "model": "claude-haiku-4-5"},
            tap_mode="forward",
        ),
        _variant(
            "official-mythos-5-2",
            "Official API · Mythos 5.2 (verification required)",
            (
                "--no-yolo",
                "--",
                "--no-session-persistence",
                "--model",
                "claude-mythos-5-2",
                "-p",
                "Reply with one short sentence.",
            ),
            dimensions={"api": "official", "model": "claude-mythos-5-2", "availability": "verification-required"},
            tap_mode="forward",
            min_version="2.1.321",
        ),
        _variant(
            "official-mythos-5-1",
            "Official API · Mythos 5.1 (verification required)",
            (
                "--no-yolo",
                "--",
                "--no-session-persistence",
                "--model",
                "claude-mythos-5-1",
                "-p",
                "Reply with one short sentence.",
            ),
            dimensions={"api": "official", "model": "claude-mythos-5-1", "availability": "verification-required"},
            tap_mode="forward",
            min_version="2.1.296",
        ),
        _variant(
            "official-mythos",
            "Official API · Mythos 5 (verification required)",
            (
                "--no-yolo",
                "--",
                "--no-session-persistence",
                "--model",
                "claude-mythos-5",
                "-p",
                "Reply with one short sentence.",
            ),
            dimensions={"api": "official", "model": "claude-mythos-5", "availability": "verification-required"},
            tap_mode="forward",
            min_version="2.1.296",
        ),
    ),
)

CODEX = AgentSpec(
    id="codex",
    display_name="Codex CLI",
    package="@openai/codex",
    tap_client="codex",
    fake_env={},
    extra_env={
        "DISABLE_AUTOUPDATER": "1",
        "DISABLE_UPDATES": "1",
        "CI": "1",
    },
    fake_chatgpt_auth=True,
    hidden_capture_variants=("gpt-5.6",),
    default_variant=_default(
        (
            "--no-yolo",
            "--",
            "exec",
            "Reply with one short sentence.",
            "--skip-git-repo-check",
            "--json",
        ),
    ),
    variants=(
        _variant(
            "non-official",
            "Non-official · Qwen3 Coder Plus",
            (
                "--no-yolo",
                "--",
                "exec",
                "Reply with one short sentence.",
                "--model",
                "qwen3-coder-plus",
                "--skip-git-repo-check",
                "--json",
            ),
            dimensions={"model": "qwen3-coder-plus", "model_family": "non-official"},
        ),
        _variant(
            "gpt-6.3-astra",
            "GPT-6.3 Astra",
            (
                "--no-yolo",
                "--",
                "exec",
                "Reply with one short sentence.",
                "--model",
                "gpt-6.3-astra",
                "--skip-git-repo-check",
                "--json",
            ),
            dimensions={"model": "gpt-6.3-astra"},
            min_version="0.177.3",
        ),
        _variant(
            "gpt-6.2-astra",
            "GPT-6.2 Astra",
            (
                "--no-yolo",
                "--",
                "exec",
                "Reply with one short sentence.",
                "--model",
                "gpt-6.2-astra",
                "--skip-git-repo-check",
                "--json",
            ),
            dimensions={"model": "gpt-6.2-astra"},
            min_version="0.170.0",
        ),
        _variant(
            "gpt-6.2-sol",
            "GPT-6.2 Sol",
            (
                "--no-yolo",
                "--",
                "exec",
                "Reply with one short sentence.",
                "--model",
                "gpt-6.2-sol",
                "--skip-git-repo-check",
                "--json",
            ),
            dimensions={"model": "gpt-6.2-sol"},
            min_version="0.170.0",
        ),
        _variant(
            "gpt-6.1-sol",
            "GPT-6.1 Sol",
            (
                "--no-yolo",
                "--",
                "exec",
                "Reply with one short sentence.",
                "--model",
                "gpt-6.1-sol",
                "--skip-git-repo-check",
                "--json",
            ),
            dimensions={"model": "gpt-6.1-sol"},
            min_version="0.159.1",
        ),
        _variant(
            "gpt-6.1-terra",
            "GPT-6.1 Terra",
            (
                "--no-yolo",
                "--",
                "exec",
                "Reply with one short sentence.",
                "--model",
                "gpt-6.1-terra",
                "--skip-git-repo-check",
                "--json",
            ),
            dimensions={"model": "gpt-6.1-terra"},
            min_version="0.165.0",
        ),
        _variant(
            "gpt-6-astra",
            "GPT-6 Astra",
            (
                "--no-yolo",
                "--",
                "exec",
                "Reply with one short sentence.",
                "--model",
                "gpt-6-astra",
                "--skip-git-repo-check",
                "--json",
            ),
            dimensions={"model": "gpt-6-astra"},
            min_version="0.153.1",
        ),
        _variant(
            "gpt-6-sol",
            "GPT-6 Sol",
            (
                "--no-yolo",
                "--",
                "exec",
                "Reply with one short sentence.",
                "--model",
                "gpt-6-sol",
                "--skip-git-repo-check",
                "--json",
            ),
            dimensions={"model": "gpt-6-sol"},
            min_version="0.157.0-alpha.10",
        ),
        _variant(
            "gpt-6-luna",
            "GPT-6 Luna",
            (
                "--no-yolo",
                "--",
                "exec",
                "Reply with one short sentence.",
                "--model",
                "gpt-6-luna",
                "--skip-git-repo-check",
                "--json",
            ),
            dimensions={"model": "gpt-6-luna"},
            min_version="0.157.0-alpha.10",
        ),
        _variant(
            "gpt-5.6-sol",
            "GPT-5.6 Sol",
            (
                "--no-yolo",
                "--",
                "exec",
                "Reply with one short sentence.",
                "--model",
                "gpt-5.6-sol",
                "--skip-git-repo-check",
                "--json",
            ),
            dimensions={"model": "gpt-5.6-sol"},
            min_version="0.144.0",
        ),
        _variant(
            "gpt-5.6-terra",
            "GPT-5.6 Terra",
            (
                "--no-yolo",
                "--",
                "exec",
                "Reply with one short sentence.",
                "--model",
                "gpt-5.6-terra",
                "--skip-git-repo-check",
                "--json",
            ),
            dimensions={"model": "gpt-5.6-terra"},
            min_version="0.144.0",
        ),
        _variant(
            "gpt-5.6-luna",
            "GPT-5.6 Luna",
            (
                "--no-yolo",
                "--",
                "exec",
                "Reply with one short sentence.",
                "--model",
                "gpt-5.6-luna",
                "--skip-git-repo-check",
                "--json",
            ),
            dimensions={"model": "gpt-5.6-luna"},
            min_version="0.144.0",
        ),
        _variant(
            "gpt-5.5",
            "GPT-5.5",
            (
                "--no-yolo",
                "--",
                "exec",
                "Reply with one short sentence.",
                "--model",
                "gpt-5.5",
                "--skip-git-repo-check",
                "--json",
            ),
            dimensions={"model": "gpt-5.5"},
            min_version="0.125.0",
        ),
    ),
)

ANTIGRAVITY = AgentSpec(
    id="antigravity",
    display_name="Antigravity CLI",
    package="google-antigravity/antigravity-cli",
    source="github-release-asset",
    release_asset="agy_cli_linux_x64.tar.gz",
    release_asset_binary="antigravity",
    release_manifest_url="https://antigravity-cli-auto-updater-974169037036.us-central1.run.app/manifests/linux_amd64.json",
    tap_client="agy",
    fake_env={},
    extra_env={
        "DISABLE_AUTOUPDATER": "1",
        "DISABLE_UPDATES": "1",
        "CI": "1",
    },
    home_profile="antigravity",
    tap_mode="forward",
    default_variant=_default(
        (
            "--no-yolo",
            "--",
            "--print",
            "Reply with one short sentence.",
            "--print-timeout",
            "1s",
            "--dangerously-skip-permissions",
            "--model",
            "MODEL_GOOGLE_GEMINI_2_5_FLASH",
        )
    ),
)

DSH = AgentSpec(
    id="dsh",
    display_name="DeepSeek Harness",
    package="@deepseek-ai/dsh",
    tap_client="dsh",
    fake_env={"DEEPSEEK_API_KEY": "phistory-fake-api-key"},
    extra_env={
        "DISABLE_AUTOUPDATER": "1",
        "DISABLE_UPDATES": "1",
        "DSH_TELEMETRY_DISABLED": "1",
        "CI": "1",
    },
    home_profile="dsh",
    tap_mode="forward",
    default_variant=_default(
        ("--no-yolo", "--", "web"),
        driver="dsh-web",
        dimensions={"surface": "web"},
    ),
    variants=(
        _variant(
            "headless",
            "Headless",
            ("--no-yolo", "--", "--profile", "headless", "Reply with one short sentence."),
            dimensions={"surface": "headless"},
        ),
        _variant(
            "standard",
            "Standard",
            ("--no-yolo", "--", "web"),
            driver="dsh-web",
            dimensions={"surface": "web", "mode": "standard"},
        ),
        _variant(
            "code",
            "PTC",
            ("--no-yolo", "--", "web"),
            driver="dsh-web",
            dimensions={"surface": "web", "mode": "ptc"},
        ),
        _variant(
            "minimal",
            "Minimal",
            ("--no-yolo", "--", "web"),
            driver="dsh-web",
            dimensions={"surface": "web", "mode": "minimal"},
        ),
        _variant(
            "cordis",
            "Creator",
            ("--no-yolo", "--", "web"),
            driver="dsh-web",
            dimensions={"surface": "web", "mode": "cordis"},
        ),
    ),
)

GROK = AgentSpec(
    id="grok",
    display_name="Grok Build",
    package="@xai-official/grok",
    tap_client="grok",
    fake_env={
        "XAI_API_KEY": "phistory-fake-api-key",
        "GROK_CODE_XAI_API_KEY": "phistory-fake-api-key",
    },
    extra_env={
        "GROK_DISABLE_AUTOUPDATER": "1",
        "GROK_TELEMETRY_ENABLED": "false",
        "GROK_FEEDBACK_ENABLED": "false",
        "GROK_TRACE_UPLOAD": "false",
        "GROK_INSTRUMENTATION": "disabled",
        "CI": "1",
    },
    home_profile="grok",
    default_variant=_default(
        (
            "--no-yolo",
            "--",
            "--no-auto-update",
            "--single",
            "Reply with one short sentence.",
        )
    ),
)

MINIMAX_CODE = AgentSpec(
    id="minimax-code",
    display_name="MiniMax Code",
    package="MiniMax Code desktop app",
    source="minimax-code",
    tap_client="minimax-code",
    fake_env={},
    extra_env={
        "DISABLE_AUTOUPDATER": "1",
        "DISABLE_UPDATES": "1",
        "LOG_LEVEL": "fatal",
        "CI": "1",
    },
    tap_mode="reverse",
    default_variant=_default(),
)

KIMI_CODE = AgentSpec(
    id="kimi-code",
    display_name="Kimi Code",
    package="@moonshot-ai/kimi-code",
    tap_client="kimi-code",
    executable="kimi",
    fake_env={
        "KIMI_API_KEY": "phistory-fake-api-key",
        "MOONSHOT_API_KEY": "phistory-fake-api-key",
    },
    extra_env={
        "DISABLE_AUTOUPDATER": "1",
        "DISABLE_UPDATES": "1",
        "KIMI_TELEMETRY_DISABLED": "1",
        "CI": "1",
    },
    home_profile="kimi-code",
    default_variant=_default(
        (
            "--no-yolo",
            "--",
            "--prompt",
            "Reply with one short sentence.",
            "--output-format",
            "text",
        )
    ),
)

QWEN_CODE = AgentSpec(
    id="qwen-code",
    display_name="Qwen Code",
    package="@qwen-code/qwen-code",
    tap_client="qwen",
    node_runtime="node@22",
    home_profile="qwen",
    fake_env={
        "OPENAI_API_KEY": "phistory-fake-api-key",
        "OPENAI_BASE_URL": "https://api.openai.com/v1",
        "OPENAI_MODEL": "qwen3.8-max",
    },
    extra_env={
        "DISABLE_AUTOUPDATER": "1",
        "DISABLE_UPDATES": "1",
        "QWEN_CODE_SKIP_UPDATE_CHECK_ONCE": "true",
        "CI": "1",
    },
    tap_mode="reverse",
    default_variant=_default(
        (
            "--yolo",
            "--prompt",
            "Reply with one short sentence.",
            "--output-format",
            "text",
        )
    ),
)

QODER = AgentSpec(
    id="qoder",
    display_name="Qoder CLI",
    package="@qoder-ai/qodercli",
    tap_client="qoder",
    fake_env={},
    inherited_env={
        "QODER_PERSONAL_ACCESS_TOKEN": "QODER_PERSONAL_ACCESS_TOKEN",
        "QODER_ACCESS_TOKEN": "QODER_PERSONAL_ACCESS_TOKEN",
    },
    extra_env={
        "DISABLE_AUTOUPDATER": "1",
        "DISABLE_UPDATES": "1",
        "CI": "1",
        "PHISTORY_QODER_CAPTURE_BOOTSTRAP": "model-availability",
    },
    recorded_env=("PHISTORY_QODER_CAPTURE_BOOTSTRAP",),
    tap_mode="forward",
    default_variant=_default(
        (
            "--no-yolo",
            "--",
            "--print",
            "--no-session-persistence",
            "Reply with one short sentence.",
        )
    ),
)

MIMO = AgentSpec(
    id="mimo",
    display_name="MiMo Code",
    package="@mimo-ai/cli",
    tap_client="mimo",
    fake_env={
        "OPENAI_API_KEY": "phistory-fake-api-key",
        "ANTHROPIC_API_KEY": "phistory-fake-api-key",
    },
    extra_env={
        "DISABLE_AUTOUPDATER": "1",
        "DISABLE_UPDATES": "1",
        "CI": "1",
    },
    home_profile="mimo",
    tap_mode="reverse",
    default_variant=_default(
        (
            "--no-yolo",
            "--",
            "run",
            "Reply with one short sentence.",
            "--model",
            "openai/gpt-4.1",
            "--format",
            "json",
            "--dir",
            ".",
            "--dangerously-skip-permissions",
        )
    ),
)

OPENCLAW = AgentSpec(
    id="openclaw",
    display_name="OpenClaw",
    package="openclaw",
    tap_client="openclaw",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    extra_env={
        "DISABLE_AUTOUPDATER": "1",
        "DISABLE_UPDATES": "1",
        "CI": "1",
    },
    node_runtime="node@24",
    home_profile="openclaw",
    default_variant=_default(
        (
            "--no-yolo",
            "--",
            "agent",
            "--local",
            "--agent",
            "main",
            "--message",
            "Reply with one short sentence.",
            "--json",
            "--timeout",
            "20",
        )
    ),
)

HERMES = AgentSpec(
    id="hermes",
    display_name="Hermes Agent",
    package="NousResearch/hermes-agent",
    source="github-release",
    github_release_install="editable",
    tap_client="hermes",
    fake_env={
        "OPENAI_API_KEY": "phistory-fake-api-key",
        "OPENROUTER_API_KEY": "phistory-fake-api-key",
    },
    extra_env={
        "DISABLE_AUTOUPDATER": "1",
        "DISABLE_UPDATES": "1",
        "HERMES_ACCEPT_HOOKS": "1",
    },
    home_profile="hermes",
    tap_mode="reverse",
    default_variant=_default(
        (
            "--no-yolo",
            "--",
            "chat",
            "-q",
            "Reply with one short sentence.",
            "--yolo",
            "-Q",
            "--provider",
            "openrouter",
            "--model",
            "phistory-dummy",
        )
    ),
)

KIMI = AgentSpec(
    id="kimi",
    display_name="Kimi CLI",
    package="MoonshotAI/kimi-cli",
    source="github-release",
    # 1.52.0 replaced the CLI with a migration notice: MoonshotAI/kimi-cli#2666.
    track_latest=False,
    tap_client="kimi",
    fake_env={
        "OPENAI_API_KEY": "phistory-fake-api-key",
        "KIMI_API_KEY": "phistory-fake-api-key",
        "MOONSHOT_API_KEY": "phistory-fake-api-key",
    },
    extra_env={
        "DISABLE_AUTOUPDATER": "1",
        "DISABLE_UPDATES": "1",
        "KIMI_TELEMETRY_DISABLED": "1",
    },
    home_profile="kimi",
    default_variant=_default(
        (
            "--no-yolo",
            "--",
            "--print",
            "--prompt",
            "Reply with one short sentence.",
            "--model",
            "phistory-dummy",
            "--output-format",
            "text",
        )
    ),
)

OPENCODE = AgentSpec(
    id="opencode",
    display_name="opencode",
    package="opencode-ai",
    tap_client="opencode",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    extra_env={
        "DISABLE_AUTOUPDATER": "1",
        "DISABLE_UPDATES": "1",
        "CI": "1",
    },
    home_profile="opencode",
    tap_mode="reverse",
    default_variant=_default(
        (
            "--no-yolo",
            "--",
            "run",
            "Reply with one short sentence.",
            "--model",
            "openai/gpt-4.1",
            "--format",
            "json",
            "--dir",
            ".",
        )
    ),
)

PI = AgentSpec(
    id="pi",
    display_name="Pi",
    package="@earendil-works/pi-coding-agent",
    tap_client="pi",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    extra_env={
        "DISABLE_AUTOUPDATER": "1",
        "DISABLE_UPDATES": "1",
        "CI": "1",
    },
    home_profile="pi",
    default_variant=_default(
        (
            "--no-yolo",
            "--",
            "--provider",
            "phistory",
            "--model",
            "gpt-4.1",
            "--print",
            "--mode",
            "text",
            "--no-session",
            "Reply with one short sentence.",
        )
    ),
)

OMP = AgentSpec(
    id="omp",
    display_name="Oh My Pi",
    package="@oh-my-pi/pi-coding-agent",
    tap_client="omp",
    executable="omp",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    extra_env={
        "DISABLE_AUTOUPDATER": "1",
        "DISABLE_UPDATES": "1",
        "CI": "1",
    },
    binary_release_repo="can1357/oh-my-pi",
    binary_release_asset="omp-linux-x64",
    binary_release_tag="v{version}",
    home_profile="omp",
    default_variant=_default(
        (
            "--no-yolo",
            "--",
            "--print",
            "--mode",
            "text",
            "--no-session",
            "--approval-mode",
            "yolo",
            "--model",
            "phistory/gpt-4.1",
            "Reply with one short sentence.",
        )
    ),
)

GEMINI_CLI = AgentSpec(
    id="gemini-cli",
    display_name="Gemini CLI",
    package="@google/gemini-cli",
    tap_client="gemini",
    executable="gemini",
    fake_env={"GEMINI_API_KEY": "phistory-fake-api-key"},
    tap_mode="forward",
    extra_env={"CI": "1", "GEMINI_TELEMETRY_ENABLED": "false", "GEMINI_CLI_TRUST_WORKSPACE": "true"},
    recorded_env=("GEMINI_TELEMETRY_ENABLED", "GEMINI_CLI_TRUST_WORKSPACE"),
    capture_timeout_seconds=300,
    default_variant=_default(("--no-yolo", "--", "-p", "Reply with one short sentence.")),
)


GOOSE = AgentSpec(
    id="goose",
    display_name="Goose",
    package="aaif-goose/goose",
    source="github-release-asset",
    release_asset="goose-x86_64-unknown-linux-gnu.tar.gz",
    release_asset_binary="goose",
    tap_client="goose",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    extra_env={"GOOSE_DISABLE_KEYRING": "1"},
    recorded_env=("GOOSE_DISABLE_KEYRING",),
    home_profile="goose",
    tap_mode="forward",
    capture_timeout_seconds=240,
    default_variant=_default(
        ("--no-yolo", "--", "run", "--provider", "openai", "--text", "Reply with one short sentence.", "--no-session"),
        label="Default · OpenAI provider",
        dimensions={"provider": "openai", "extensions": "platform developer"},
    ),
)

CRUSH = AgentSpec(
    id="crush",
    display_name="Crush",
    package="@charmland/crush",
    tap_client="crush",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    extra_env={"CRUSH_DISABLE_PROVIDER_AUTO_UPDATE": "1", "CRUSH_DISABLE_METRICS": "1"},
    recorded_env=("CRUSH_DISABLE_PROVIDER_AUTO_UPDATE", "CRUSH_DISABLE_METRICS"),
    home_profile="crush",
    tap_mode="forward",
    capture_timeout_seconds=240,
    default_variant=_default(
        ("--no-yolo", "--", "run", "Reply with one short sentence."),
        label="Default · configured OpenAI",
        dimensions={"provider": "openai", "model": "gpt-4.1"},
    ),
)

MINI_SWE_AGENT = AgentSpec(
    id="mini-swe-agent",
    display_name="mini-swe-agent",
    package="mini-swe-agent",
    source="pypi",
    tap_client="mini",
    executable="mini",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    extra_env={
        "MSWEA_CONFIGURED": "true",
        "MSWEA_MODEL_NAME": "openai/gpt-4.1",
        "MSWEA_COST_TRACKING": "ignore_errors",
    },
    recorded_env=("MSWEA_CONFIGURED", "MSWEA_MODEL_NAME", "MSWEA_COST_TRACKING"),
    tap_mode="forward",
    capture_timeout_seconds=300,
    default_variant=_default(
        (
            "--no-yolo",
            "--",
            "--task",
            "Reply with one short sentence.",
            "--yolo",
            "--exit-immediately",
            "-c",
            "mini.yaml",
            "-c",
            "agent.step_limit=1",
        ),
        label="Default · configured OpenAI",
        dimensions={"provider": "openai", "model": "gpt-4.1", "config": "mini.yaml", "step_limit": "1"},
    ),
)

NANOBOT = AgentSpec(
    id="nanobot",
    display_name="nanobot",
    package="nanobot-ai",
    source="pypi",
    tap_client="nanobot",
    fake_env={"ANTHROPIC_API_KEY": "phistory-fake-api-key"},
    home_profile="nanobot",
    tap_mode="forward",
    capture_timeout_seconds=180,
    default_variant=_default(("--no-yolo", "--", "agent", "--message", "Reply with one short sentence.")),
)

BUB = AgentSpec(
    id="bub",
    display_name="Bub",
    package="bub",
    source="pypi",
    pypi_extras=("app",),
    tap_client="bub",
    fake_env={"BUB_API_KEY": "phistory-fake-api-key", "BUB_OPENROUTER_API_KEY": "phistory-fake-api-key"},
    extra_env={"BUB_MAX_STEPS": "1"},
    recorded_env=("BUB_MAX_STEPS",),
    home_profile="bub",
    tap_mode="forward",
    capture_timeout_seconds=180,
    default_variant=_default(("--no-yolo", "--", "run", "Reply with one short sentence.")),
)

JCODE = AgentSpec(
    id="jcode",
    display_name="Jcode",
    package="1jehuang/jcode",
    source="github-release-asset",
    release_asset="jcode-linux-x86_64.tar.gz",
    release_asset_binary="jcode-linux-x86_64",
    release_asset_layout="bundle",
    tap_client="jcode",
    fake_env={"ANTHROPIC_API_KEY": "phistory-fake-api-key"},
    extra_env={"JCODE_NON_INTERACTIVE": "1", "JCODE_RUN_AUTO_POKE": "0"},
    recorded_env=("JCODE_NON_INTERACTIVE", "JCODE_RUN_AUTO_POKE"),
    home_profile="jcode",
    tap_mode="forward",
    capture_timeout_seconds=240,
    default_variant=_default(("--no-yolo", "--", "--no-update", "run", "--json", "Reply with one short sentence.")),
)


PI_RUST = AgentSpec(
    id="pi-rust",
    display_name="pi-rust",
    package="@bigfishnpm/rpi",
    tap_client="rpi",
    fake_env={"ANTHROPIC_API_KEY": "phistory-fake-api-key"},
    extra_env={"RPI_OFFLINE": "1", "ANTHROPIC_BASE_URL": "http://api.anthropic.com"},
    recorded_env=("RPI_OFFLINE", "ANTHROPIC_BASE_URL"),
    home_profile="pi-rust",
    tap_mode="forward",
    capture_timeout_seconds=240,
    default_variant=_default(
        ("--no-yolo", "--", "-p", "Reply with one short sentence.", "--no-session"),
        dimensions={"transport": "HTTP capture-only proxy; native Anthropic provider/model"},
    ),
)

CODEWHALE = AgentSpec(
    id="codewhale",
    display_name="Codewhale",
    package="codewhale",
    tap_client="codewhale",
    fake_env={"DEEPSEEK_API_KEY": "phistory-fake-api-key"},
    home_profile="codewhale",
    tap_mode="forward",
    capture_timeout_seconds=240,
    default_variant=_default(
        ("--no-yolo", "--", "exec", "--output-format", "stream-json", "Reply with one short sentence."),
        label="Default · exec without tools",
        dimensions={"mode": "exec", "tools": "none"},
    ),
    variants=(
        _variant(
            "auto",
            "Auto · agent tools",
            ("--no-yolo", "--", "exec", "--auto", "--output-format", "stream-json", "Reply with one short sentence."),
            dimensions={"mode": "auto"},
        ),
    ),
)

OPENDEV = AgentSpec(
    id="opendev",
    display_name="OpenDev",
    package="opendev-to/opendev",
    source="github-release-asset",
    release_asset="opendev-cli-x86_64-unknown-linux-gnu.tar.xz",
    release_asset_binary="opendev",
    tap_client="opendev",
    fake_env={"FIREWORKS_API_KEY": "phistory-fake-api-key"},
    extra_env={"OPENDEV_DISABLE_REMOTE_MODELS": "1"},
    recorded_env=("OPENDEV_DISABLE_REMOTE_MODELS",),
    home_profile="opendev",
    tap_mode="forward",
    capture_timeout_seconds=240,
    default_variant=_default(("--no-yolo", "--", "-p", "Reply with one short sentence.")),
)

KILOCODE = AgentSpec(
    id="kilocode",
    display_name="Kilo Code",
    package="@kilocode/cli",
    tap_client="kilo",
    fake_env={},
    extra_env={"KILO_DISABLE_MODELS_FETCH": "1", "KILO_DISABLE_AUTOUPDATE": "1"},
    recorded_env=("KILO_DISABLE_MODELS_FETCH", "KILO_DISABLE_AUTOUPDATE"),
    home_profile="kilocode",
    tap_mode="forward",
    capture_timeout_seconds=240,
    default_variant=_default(
        ("--no-yolo", "--", "run", "--format", "json", "Reply with one short sentence."),
        label="Default · configured compatible provider",
        dimensions={"provider": "OpenAI-compatible", "model": "gpt-4.1"},
    ),
)

CLINE = AgentSpec(
    id="cline",
    display_name="Cline",
    package="cline",
    tap_client="cline",
    fake_env={},
    home_profile="cline",
    tap_mode="forward",
    capture_timeout_seconds=240,
    default_variant=_default(
        ("--no-yolo", "--", "--key", "phistory-fake-api-key", "--json", "Reply with one short sentence.")
    ),
    variants=(
        _variant(
            "anthropic",
            "Configured Anthropic",
            ("--no-yolo", "--", "--json", "Reply with one short sentence."),
            home_profile="cline-anthropic",
            dimensions={"provider": "anthropic", "model": "claude-sonnet-5-5"},
        ),
    ),
)

LETTA_CODE = AgentSpec(
    id="letta-code",
    display_name="Letta Code",
    package="@letta-ai/letta-code",
    tap_client="letta",
    fake_env={},
    home_profile="letta-code",
    tap_mode="forward",
    capture_timeout_seconds=240,
    latest_variant_ids=("local",),
    default_variant=_default(
        ("--no-yolo", "--", "-p", "Reply with one short sentence."),
        capture_unavailable="Cloud backend constructs its model request on Letta's server; local HTTP interception cannot archive the complete model system prompt and tools.",
    ),
    variants=(
        _variant(
            "local",
            "Local backend",
            ("--no-yolo", "--", "--backend", "local", "-p", "Reply with one short sentence."),
            extra_env={"ANTHROPIC_API_KEY": "phistory-fake-api-key"},
            dimensions={"backend": "local", "provider": "anthropic"},
        ),
    ),
)

PRIME_AGENT = AgentSpec(
    id="prime-agent",
    display_name="Prime Agent",
    package="PrimeIntellect-ai/prime-agent",
    source="github-release-asset",
    release_asset="prime-agent-{version_number}-linux-x64.tar.gz",
    release_asset_binary="prime-agent",
    release_asset_layout="bundle",
    tap_client="prime-agent",
    fake_env={"ANTHROPIC_API_KEY": "phistory-fake-api-key"},
    extra_env={"PI_OFFLINE": "1"},
    recorded_env=("PI_OFFLINE",),
    home_profile="prime-agent",
    bootstrap_args=("--prime-agent-bootstrap",),
    bootstrap_env={"PI_OFFLINE": "0"},
    tap_mode="forward",
    capture_timeout_seconds=300,
    default_variant=_default(("--no-yolo", "--", "--print", "--no-session", "Reply with one short sentence.")),
)

OPENINTERPRETER = AgentSpec(
    id="openinterpreter",
    display_name="OpenInterpreter",
    package="openinterpreter/openinterpreter",
    source="github-release-asset",
    release_asset="open-interpreter-package-x86_64-unknown-linux-musl.tar.gz",
    release_asset_binary="interpreter",
    release_asset_layout="bundle",
    release_tag_prefix="rust-v",
    tap_client="interpreter",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    extra_env={"OPEN_INTERPRETER_NONINTERACTIVE": "1"},
    recorded_env=("OPEN_INTERPRETER_NONINTERACTIVE",),
    home_profile="interpreter",
    tap_mode="forward",
    capture_timeout_seconds=300,
    default_variant=_default(
        ("--no-yolo", "--", "exec", "--skip-git-repo-check", "--ephemeral", "--json", "Reply with one short sentence."),
        dimensions={"transport": "native HTTP fallback after capture-only proxy refuses WebSocket with HTTP 426"},
    ),
)


FIBONA = AgentSpec(
    id="fibona-agent",
    display_name="Fibona · Python",
    package="FibonaAI/fibona-agent",
    source="github-release",
    github_release_install="editable",
    tap_client="fibona",
    fake_env={"FIBONA_API_KEY": "phistory-fake-api-key"},
    home_profile="fibona",
    tap_mode="forward",
    capture_timeout_seconds=240,
    latest_variant_ids=("minimal", "terminal"),
    default_variant=_default(
        ("--no-yolo", "--", "Reply with one short sentence."),
        capture_unavailable="The native Python CLI requires an explicit boot-mode; capture the named minimal or terminal bootstrap surface.",
    ),
    variants=tuple(
        _variant(
            mode,
            f"Python · {mode} bootstrap",
            ("--no-yolo", "--", "--boot-mode", mode, "Reply with one short sentence."),
            dimensions={"runtime": "Python source package", "bootstrap": mode},
        )
        for mode in ("minimal", "terminal")
    ),
)

CTXAGENT = AgentSpec(
    id="ctxagent",
    display_name="CTXAgent · paper runtime",
    package="MatthiasHBusch/CTXAgent",
    source="github-release",
    github_release_install="editable",
    tap_client="python",
    fake_env={"OPENROUTER_API_KEY": "phistory-fake-api-key"},
    home_profile="ctxagent",
    bootstrap_args=("-c", CTXAGENT_PREFETCH),
    tap_mode="forward",
    capture_timeout_seconds=240,
    latest_variant_ids=("paper-api",),
    default_variant=_default(
        capture_unavailable="The native GUI/server needs an interactive driver; use the named paper-api task entry for the root Python runtime.",
    ),
    variants=(
        _variant(
            "paper-api",
            "Paper runtime · AgentSession API",
            ("--no-yolo", "--", "-c", CTXAGENT_TASK),
            dimensions={
                "runtime": "root Python paper package",
                "entry": "AgentSession.run_turn",
                "provider_policy": "eu_us",
                "optional_readers": "not installed",
            },
        ),
    ),
)

REASONIX = AgentSpec(
    id="deepseek-reasonix",
    display_name="DeepSeek Reasonix · Studio",
    package="esengine/DeepSeek-Reasonix",
    source="github-release-asset",
    release_tag_prefix="studio-v",
    release_asset="reasonix-linux-amd64.tar.gz",
    release_asset_binary="reasonix",
    tap_client="reasonix",
    fake_env={"DEEPSEEK_API_KEY": "phistory-fake-api-key"},
    home_profile="reasonix",
    tap_mode="forward",
    capture_timeout_seconds=240,
    default_variant=_default(("--no-yolo", "--", "-p", "Reply with one short sentence.", "--output-format", "json")),
)

QUORUM = AgentSpec(
    id="quorum-cli",
    display_name="Quorum CLI",
    package="quorum-cli",
    source="pypi",
    tap_client="python",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    extra_env={"OPENAI_MODELS": "gpt-4.1,gpt-4.1-mini", "QUORUM_ROUNDS_PER_AGENT": "1"},
    recorded_env=("OPENAI_MODELS", "QUORUM_ROUNDS_PER_AGENT"),
    tap_mode="forward",
    capture_timeout_seconds=300,
    latest_variant_ids=("standard-api",),
    default_variant=_default(
        capture_unavailable="The native terminal UI requires configured participants and an interactive driver; use the named standard-api discussion surface."
    ),
    variants=(
        _variant(
            "standard-api",
            "Standard discussion · configured OpenAI API participants",
            ("--no-yolo", "--", "-c", QUORUM_TASK),
            dimensions={
                "entry": "FourPhaseConsensusTeam.run_stream",
                "method": "standard",
                "participants": "openai:gpt-4.1,openai:gpt-4.1-mini",
                "rounds_per_agent": "1",
                "tools": "none for API participants",
            },
        ),
    ),
)

TIANSHU = AgentSpec(
    id="tianshu-harness",
    display_name="Tianshu Harness",
    package="tianshu-harness",
    tap_client="tianshu",
    fake_env={"DEEPSEEK_API_KEY": "phistory-fake-api-key"},
    extra_env={"RIVET_NO_UPDATE_CHECK": "1"},
    recorded_env=("RIVET_NO_UPDATE_CHECK",),
    home_profile="tianshu",
    tap_mode="forward",
    capture_timeout_seconds=240,
    default_variant=_default(("--no-yolo", "--", "-p", "Reply with one short sentence.", "--json")),
    variants=(
        _variant(
            "full-tools",
            "Full tool preset",
            ("--no-yolo", "--", "-p", "Reply with one short sentence.", "--json"),
            extra_env={"RIVET_TOOL_PRESET": "full"},
            dimensions={"tool_preset": "full"},
        ),
    ),
)


OCTOMIND = AgentSpec(
    id="octomind",
    display_name="Octomind",
    package="Muvon/octomind",
    source="github-release-asset",
    release_asset="octomind-{version_number}-x86_64-unknown-linux-musl.tar.gz",
    release_asset_binary="octomind",
    tap_client="octomind",
    fake_env={"OCTOHUB_API_KEY": "phistory-fake-api-key"},
    extra_env={
        "OCTOMIND_TELEMETRY": "0",
        "PHISTORY_OCTOMIND_TAP_COMMIT": "",
        "PHISTORY_OCTOMIND_TAP_REPOSITORY": "https://github.com/muvon/octomind-tap",
        "PHISTORY_OCTOMIND_DEPENDENCIES": "",
    },
    recorded_env=(
        "OCTOMIND_TELEMETRY",
        "PHISTORY_OCTOMIND_TAP_COMMIT",
        "PHISTORY_OCTOMIND_TAP_REPOSITORY",
        "PHISTORY_OCTOMIND_DEPENDENCIES",
    ),
    home_profile="octomind",
    tap_mode="forward",
    capture_timeout_seconds=300,
    latest_variant_ids=("http",),
    default_variant=_default(
        ("--no-yolo", "--", "run", "--format", "jsonl"),
        capture_unavailable="Native OctoHub uses WebSocket transport; capture-only tap requires the named HTTP transport variant.",
    ),
    variants=(
        _variant(
            "http",
            "Native assistant role · HTTP transport",
            ("--no-yolo", "--", "run", "--format", "jsonl", "-c", "model.request_transport=http"),
            stdin_text="Reply with one short sentence.\n",
            dimensions={"transport": "HTTP", "role": "native assistant:chief", "model": "native octohub:auto"},
        ),
    ),
)


HEADLONG = AgentSpec(
    id="headlong",
    display_name="Headlong",
    package="laude-institute/headlong",
    source="github-source",
    github_source_install="scripts",
    tap_client="bash",
    fake_env={"ANTHROPIC_API_KEY": "phistory-fake-api-key"},
    extra_env={"SHELLM_THINKER_ENV": "local", "SHELLM_MAX_ITERATIONS": "1"},
    recorded_env=("SHELLM_THINKER_ENV", "SHELLM_MAX_ITERATIONS"),
    home_profile="headlong",
    tap_mode="forward",
    capture_timeout_seconds=300,
    default_variant=_default(
        ("--no-yolo", "--", "-c", '. "$HEADLONG_HOME/identities/phistory/activate"; thinkers step monolith'),
        label="Native monolith · synchronous manual wake",
        dimensions={
            "entry": "thinkers step monolith",
            "environment": "local",
            "max_iterations": "1",
            "action_protocol": "fenced Bash embedded in prompt",
        },
    ),
)


OPENAGENT = AgentSpec(
    id="openagent",
    display_name="OpenAgent",
    package="the-open-agent/openagent",
    source="github-release-asset",
    release_asset="openagent_linux_x86_64",
    release_asset_binary="openagent_linux_x86_64",
    tap_client="openagent",
    fake_env={"clientSecret": "phistory-local-client-secret"},
    extra_env={
        "clientId": "phistory-local-client",
        "casdoorApplication": "phistory",
        "casdoorEndpoint": "",
        "issuer": "",
    },
    recorded_env=("clientId", "casdoorApplication", "casdoorEndpoint", "issuer"),
    home_profile="openagent",
    tap_mode="forward",
    capture_timeout_seconds=240,
    latest_variant_ids=("store-api",),
    default_variant=_default(
        ("--no-yolo", "--", "serve"),
        capture_unavailable="The native server has no configured model provider; use the named configured local Store API surface.",
    ),
    variants=(
        _variant(
            "store-api",
            "Local Store API · configured OpenAI",
            ("--no-yolo", "--", "serve"),
            driver="openagent-store",
            dimensions={
                "entry": "native Store API; named clone of built-in defaults",
                "provider": "OpenAI",
                "model": "gpt-4.1",
                "setup_auth": "configured local application Basic; no hosted Casdoor",
            },
        ),
    ),
)


NAUSICAA = AgentSpec(
    id="nausicaa-harness",
    display_name="Nausicaa Harness",
    package="nausicaa-harness",
    tap_client="nausicaa",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    extra_env={"NAUSICAA_MODEL": "openai:gpt-5.4"},
    recorded_env=("NAUSICAA_MODEL",),
    tap_mode="forward",
    capture_timeout_seconds=240,
    default_variant=_default(
        ("--no-yolo", "--", "--print", "Reply with one short sentence."),
        label="Default · configured OpenAI",
        dimensions={"model": "openai:gpt-5.4", "observer": "native Teto enabled"},
    ),
)

CHEETAHCLAWS = AgentSpec(
    id="cheetahclaws",
    display_name="Cheetahclaws",
    package="cheetahclaws",
    source="pypi",
    tap_client="cheetahclaws",
    fake_env={},
    extra_env={"OLLAMA_BASE_URL": ""},
    recorded_env=("OLLAMA_BASE_URL",),
    home_profile="cheetah-ollama",
    tap_mode="forward",
    capture_timeout_seconds=240,
    default_variant=_default(
        ("--no-yolo", "--", "-p", "Reply with one short sentence.", "--output-format", "json", "--max-turns", "1"),
        label="Default · native Ollama",
        dimensions={
            "provider": "native Ollama",
            "model": "native gemma4:e4b",
            "transport": "HTTP capture-only endpoint override",
            "max_turns": "1",
        },
    ),
    variants=(
        _variant(
            "anthropic",
            "Configured Anthropic · headless",
            ("--no-yolo", "--", "-p", "Reply with one short sentence.", "--output-format", "json", "--max-turns", "1"),
            home_profile="cheetah-anthropic",
            extra_env={"ANTHROPIC_API_KEY": "phistory-fake-api-key"},
            dimensions={"provider": "anthropic", "model": "claude-sonnet-4-6", "max_turns": "1"},
        ),
    ),
)

TRASHCLAW = AgentSpec(
    id="trashclaw",
    display_name="Trashclaw",
    package="Scottcjn/trashclaw",
    source="github-source",
    github_source_install="scripts",
    tap_client="python3",
    fake_env={},
    extra_env={"TRASHCLAW_URL": "https://api.openai.com/v1", "TRASHCLAW_MAX_ROUNDS": "1"},
    recorded_env=("TRASHCLAW_URL", "TRASHCLAW_MAX_ROUNDS"),
    home_profile="trashclaw",
    tap_mode="forward",
    capture_timeout_seconds=240,
    default_variant=_default(
        ("--no-yolo", "--", "$PHISTORY_SOURCE_ROOT/trashclaw.py", "--exec", "Reply with one short sentence."),
        dimensions={
            "transport": "explicit remote HTTP proxy endpoint; native payload has no model/auth",
            "max_rounds": "1",
        },
    ),
)

MINIAGI = AgentSpec(
    id="mini-agi",
    display_name="MiniAGI",
    package="muellerberndt/mini-agi",
    source="github-source",
    github_source_install="requirements",
    python_runtime="3.11",
    tap_client="python",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    home_profile="mini-agi",
    bootstrap_args=("-c", "import tiktoken; tiktoken.encoding_for_model('gpt-4')"),
    tap_mode="forward",
    capture_timeout_seconds=240,
    latest_variant_ids=("think-api",),
    default_variant=_default(
        capture_unavailable="The interactive CLI retries malformed dummy action answers indefinitely; use a bounded native think() API step."
    ),
    variants=(
        _variant(
            "think-api",
            "Native think() · one step",
            ("--no-yolo", "--", "-c", MINIAGI_TASK),
            dimensions={
                "entry": "MiniAGI.think",
                "models": "gpt-4,gpt-3.5-turbo",
                "action_protocol": "native text commands",
            },
        ),
    ),
)

OPENMANUS = AgentSpec(
    id="openmanus",
    display_name="OpenManus",
    package="FoundationAgents/OpenManus",
    source="github-source",
    github_source_install="requirements",
    python_runtime="3.12",
    tap_client="python",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    extra_env={"UV_OFFLINE": "1"},
    recorded_env=("UV_OFFLINE",),
    home_profile="openmanus",
    bootstrap_args=("-c", BROWSER_USE_PREFETCH),
    bootstrap_env={"UV_OFFLINE": "0"},
    tap_mode="forward",
    capture_timeout_seconds=300,
    default_variant=_default(
        ("--no-yolo", "--", "$PHISTORY_SOURCE_ROOT/main.py", "--prompt", "Reply with one short sentence."),
        label="Default · configured OpenAI, native browser MCP startup",
        dimensions={
            "provider": "OpenAI-compatible",
            "model": "gpt-4o",
            "browser_mcp": "native startup with pre-staged public package",
        },
    ),
    variants=(
        _variant(
            "core",
            "Configured OpenAI · browser MCP disabled",
            ("--no-yolo", "--", "$PHISTORY_SOURCE_ROOT/main.py", "--prompt", "Reply with one short sentence."),
            extra_env={"OPENMANUS_DISABLE_BROWSER_USE": "1"},
            dimensions={"provider": "OpenAI-compatible", "model": "gpt-4o", "browser_mcp": "explicitly disabled"},
        ),
    ),
)

CUGA = AgentSpec(
    id="cuga-agent",
    display_name="CUGA",
    package="cuga",
    source="pypi",
    python_runtime="3.12",
    tap_client="python",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    extra_env={
        "AGENT_SETTING_CONFIG": "settings.openai.toml",
        "PHISTORY_CUGA_EXAMPLE_SOURCE": "https://raw.githubusercontent.com/cuga-project/cuga-agent/v0.4.4/docs/examples/hello_tools/main.py",
        "PHISTORY_CUGA_EXAMPLE_SHA256": "",
    },
    recorded_env=("AGENT_SETTING_CONFIG", "PHISTORY_CUGA_EXAMPLE_SOURCE", "PHISTORY_CUGA_EXAMPLE_SHA256"),
    home_profile="cuga",
    tap_mode="forward",
    capture_timeout_seconds=300,
    latest_variant_ids=("hello-tools-api",),
    default_variant=_default(
        capture_unavailable="CUGA is a caller-configured framework; the named official hello-tools SDK example supplies its real task and tool selection."
    ),
    variants=(
        _variant(
            "hello-tools-api",
            "Official hello-tools SDK example · codeact",
            ("--no-yolo", "--", "$PHISTORY_CUGA_EXAMPLE"),
            dimensions={
                "entry": "official v0.4.4 hello_tools example on current PyPI package",
                "execution_mode": "native codeact",
                "tool_scope": "two official example tools",
            },
        ),
    ),
)

AUTORESEARCHCLAW = AgentSpec(
    id="autoresearchclaw",
    display_name="AutoResearchClaw",
    package="aiming-lab/AutoResearchClaw",
    source="github-release",
    github_release_install="editable",
    python_runtime="3.12",
    tap_client="researchclaw",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    home_profile="researchclaw",
    tap_mode="forward",
    capture_timeout_seconds=300,
    latest_variant_ids=("topic-init",),
    default_variant=_default(
        capture_unavailable="The full research pipeline continues into external literature and experiments; use the named native TOPIC_INIT stage boundary for capture."
    ),
    variants=(
        _variant(
            "topic-init",
            "Native topic-init pipeline stage",
            (
                "--no-yolo",
                "--",
                "run",
                "--config",
                "$PHISTORY_SOURCE_ROOT/config.researchclaw.example.yaml",
                "--topic",
                "Reply with one short sentence.",
                "--output",
                "$PHISTORY_HOME/research-run",
                "--to-stage",
                "TOPIC_INIT",
                "--skip-preflight",
                "--auto-approve",
            ),
            dimensions={
                "stage": "TOPIC_INIT",
                "model": "native example gpt-4o",
                "preflight": "connectivity probe skipped",
                "tools": "none for this pipeline stage",
            },
        ),
    ),
)

INKOS = AgentSpec(
    id="inkos",
    display_name="Inkos",
    package="@actalk/inkos",
    tap_client="inkos",
    fake_env={"INKOS_LLM_API_KEY": "phistory-fake-api-key"},
    extra_env={
        "INKOS_LLM_SERVICE": "custom",
        "INKOS_LLM_PROVIDER": "openai",
        "INKOS_LLM_BASE_URL": "https://api.openai.com/v1",
        "INKOS_LLM_MODEL": "gpt-4o",
    },
    recorded_env=("INKOS_LLM_SERVICE", "INKOS_LLM_PROVIDER", "INKOS_LLM_BASE_URL", "INKOS_LLM_MODEL"),
    bootstrap_args=("init", "--lang", "en"),
    tap_mode="forward",
    capture_timeout_seconds=240,
    latest_variant_ids=("chat-openai",),
    default_variant=_default(
        capture_unavailable="A fresh Inkos project has no usable model/base URL; use the named configured custom/OpenAI CLI chat surface."
    ),
    variants=(
        _variant(
            "chat-openai",
            "Configured custom OpenAI · CLI chat",
            ("--no-yolo", "--", "interact", "--json", "--message", "Reply with one short sentence."),
            dimensions={"entry": "CLI interact / pi Agent session", "provider": "custom OpenAI", "model": "gpt-4o"},
        ),
    ),
)


HIVEKEEP = AgentSpec(
    id="hivekeep",
    display_name="Hivekeep",
    package="MarlBurroW/hivekeep",
    source="github-source",
    github_source_install="scripts",
    source_state="readonly",
    source_build_commands=(("bun", "install", "--frozen-lockfile"),),
    tap_client="python",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key", "PHISTORY_HIVEKEEP_PASSWORD": "phistory-owned-local-password"},
    required_system_text=("You are Queenie:",),
    required_user_text=("[A new user just finished initial setup and opened the onboarding chat.",),
    capture_min_tools=1,
    tap_mode="forward",
    capture_timeout_seconds=300,
    latest_variant_ids=("native-queenie-onboarding",),
    default_variant=_default(
        capture_unavailable="Use the real authenticated Queenie onboarding flow and its native live-catalogue model selection."
    ),
    variants=(
        _variant(
            "native-queenie-onboarding",
            "Native Queenie / compatible OpenRouter catalogue",
            ("--no-yolo", "--", "-c", HIVEKEEP_TASK),
            driver="local-task-api",
            dimensions={
                "entry": "real server, BetterAuth signup, profile, provider and configurator",
                "provider": "native openai-compatible connector",
                "models": "native model selection from unmodified actual public OpenRouter catalogue",
                "transport": "owned local gateway: live public metadata GET, model POST only to capture-only tap",
                "tools": "complete native configurator toolbox",
                "scope": "initial native Queenie onboarding turn",
            },
        ),
    ),
)

LOOPTROOP = AgentSpec(
    id="looptroop",
    display_name="LoopTroop",
    package="looptroop",
    tap_client="looptroop",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    native_host=("opencode-ai", "opencode"),
    required_user_text=(
        "You are an expert software architect performing codebase analysis for implementation planning.",
        "Reply with one short sentence.",
    ),
    tap_mode="forward",
    track_latest=True,
    capture_timeout_seconds=300,
    capture_min_tools=4,
    required_tool_name_fragments=("glob", "grep", "question", "read"),
    latest_variant_ids=("native-relevant-files-scan",),
    default_variant=_default(
        capture_unavailable="Requires a real daemon, project and OpenCode workflow; use the named native ticket interview surface."
    ),
    variants=(
        _variant(
            "native-relevant-files-scan",
            "Native ticket initial file scan / managed OpenCode",
            ("--no-yolo", "--", "start", "--foreground", "--port", "$PHISTORY_SERVER_PORT"),
            driver="local-task-api",
            dimensions={
                "entry": "real daemon, GitHub project and ticket start",
                "host": "native managed OpenCode",
                "model": "configured native two-model OpenAI council: gpt-4.1 and gpt-4.1-mini",
                "scope": "first real PROM0 file scan, native read-only tools; later interview is not captured",
            },
        ),
    ),
)

ANYTHINGLLM = AgentSpec(
    id="anything-llm",
    display_name="AnythingLLM",
    package="Mintplex-Labs/anything-llm",
    source="github-source",
    github_source_install="scripts",
    source_state="isolated",
    source_build_commands=(
        ("npx", "--yes", "yarn@1.22.19", "--cwd", "server", "install", "--frozen-lockfile", "--production"),
        ("npx", "--yes", "yarn@1.22.19", "--cwd", "collector", "install", "--frozen-lockfile", "--production"),
    ),
    tap_client="python",
    fake_env={"OPEN_AI_KEY": "phistory-fake-api-key"},
    extra_env={"LLM_PROVIDER": "openai"},
    recorded_env=("LLM_PROVIDER",),
    bootstrap_args=("-c", ANYTHINGLLM_SETUP),
    required_system_text=("Given the following conversation, relevant context, and a follow up question,",),
    capture_min_tools=1,
    tap_mode="reverse",
    tap_target="https://api.openai.com",
    track_latest=True,
    capture_timeout_seconds=300,
    latest_variant_ids=("native-workspace-agent",),
    default_variant=_default(
        capture_unavailable="Use a real workspace @agent API turn with the native collector, SQLite and default agent tools."
    ),
    variants=(
        _variant(
            "native-workspace-agent",
            "Native workspace @agent API",
            ("--no-yolo", "--", "-c", ANYTHINGLLM_TASK),
            driver="local-task-api",
            dimensions={
                "entry": "native API key, workspace and @agent turn",
                "model": "native OpenAI default / Responses",
                "storage": "native SQLite, LanceDB and local Xenova embedder",
                "tools": "native AIbitat defaults; no tool suppression",
            },
        ),
    ),
)

LIBRECHAT = AgentSpec(
    id="librechat",
    display_name="LibreChat",
    package="LibreChat-AI/LibreChat",
    source="github-source",
    github_source_install="scripts",
    source_state="isolated",
    source_build_commands=(("npm", "ci", "--no-audit", "--no-fund"), ("npm", "run", "frontend")),
    tap_client="python",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    capture_min_tools=1,
    required_tool_name_fragments=("calculator",),
    tap_mode="reverse",
    tap_target="https://api.openai.com",
    track_latest=True,
    capture_timeout_seconds=300,
    latest_variant_ids=("native-calculator-agent",),
    default_variant=_default(
        capture_unavailable="Use the named authenticated app agent with its native calculator tool."
    ),
    variants=(
        _variant(
            "native-calculator-agent",
            "Native authenticated agent / calculator",
            ("--no-yolo", "--", "-c", LIBRECHAT_TASK),
            driver="local-task-api",
            dimensions={
                "entry": "real MongoDB, registration, agent and chat APIs",
                "model": "configured OpenAI gpt-6.1-sol",
                "tools": "native calculator",
                "control_client": "native authenticated web-task API with recognized browser-compatible User-Agent",
                "scope": "configured calculator agent; optional external integrations are not configured",
            },
        ),
    ),
)

VIBESDK = AgentSpec(
    id="vibesdk",
    display_name="VibeSDK",
    package="cloudflare/vibesdk",
    source="github-source",
    github_source_install="scripts",
    source_state="isolated",
    source_build_commands=(("bun", "install", "--frozen-lockfile"),),
    tap_client="python",
    fake_env={"GOOGLE_AI_STUDIO_API_KEY": "phistory-fake-api-key"},
    bootstrap_args=("-c", VIBESDK_SETUP),
    required_system_text=("You are an autonomous project builder specializing in Cloudflare Workers",),
    capture_min_tools=1,
    tap_mode="reverse",
    tap_target="https://gateway.ai.cloudflare.com",
    track_latest=True,
    capture_timeout_seconds=360,
    latest_variant_ids=("native-general-agentic",),
    default_variant=_default(
        capture_unavailable="Use the named native General project and its authenticated agentic WebSocket task entry."
    ),
    variants=(
        _variant(
            "native-general-agentic",
            "Native General project / agentic builder",
            ("--no-yolo", "--", "-c", VIBESDK_TASK),
            driver="local-task-api",
            dimensions={
                "entry": "real Workers app, local D1/KV/R2/Durable Objects and WebSocket task",
                "provider": "native Google model through configured compatible gateway",
                "runtime": "native Vite/Cloudflare with local bindings",
                "scope": "General project first agentic request",
            },
        ),
    ),
)

DYAD = AgentSpec(
    id="dyad",
    display_name="Dyad",
    package="dyad-sh/dyad",
    source="github-source",
    github_source_install="scripts",
    source_state="isolated",
    source_build_commands=(("npm", "ci", "--no-audit", "--no-fund"), ("npm", "run", "package")),
    tap_client="python",
    fake_env={},
    required_system_text=("You are Dyad, an AI assistant that creates and modifies web applications.",),
    capture_min_tools=1,
    tap_mode="reverse",
    tap_target="https://api.openai.com",
    track_latest=True,
    capture_timeout_seconds=360,
    latest_variant_ids=("native-electron-basic-agent",),
    default_variant=_default(
        capture_unavailable="Use the real production Electron application with its native BasicAgent and an owned imported application."
    ),
    variants=(
        _variant(
            "native-electron-basic-agent",
            "Production Electron / native BasicAgent",
            ("--no-yolo", "--", "-c", ELECTRON_TASK),
            driver="first-request",
            dimensions={
                "entry": "production package; actual renderer/preload/native IPC and imported Git/SQLite app",
                "model": "native custom OpenAI-compatible gpt-4.1",
                "mode": "native non-Pro local-agent / BasicAgent",
                "instrumentation": "renderer CDP attached to the owned production Electron; original fuses retained",
                "runtime": "D-Bus/Xvfb; owned Electron --no-sandbox --disable-gpu",
            },
        ),
    ),
)

ORKAS = AgentSpec(
    id="orkas",
    display_name="Orkas",
    package="Orkas-AI/Orkas",
    source="github-source",
    github_source_install="scripts",
    source_state="isolated",
    source_build_commands=(("npm", "ci", "--no-audit", "--no-fund"), ("node", "scripts/ensure-dev-dependencies.cjs")),
    tap_client="python",
    fake_env={},
    required_system_text=("You are the **commander** of this group chat:", "## Runtime injection"),
    capture_min_tools=1,
    tap_mode="reverse",
    tap_target="https://api.openai.com",
    track_latest=True,
    capture_timeout_seconds=360,
    latest_variant_ids=("native-electron-commander",),
    default_variant=_default(
        capture_unavailable="Use the complete native Electron application and real local Commander conversation."
    ),
    variants=(
        _variant(
            "native-electron-commander",
            "Native Electron / configured Commander",
            ("--no-yolo", "--", "-c", ELECTRON_TASK),
            driver="first-request",
            dimensions={
                "entry": "real Electron bootstrap, renderer, preload and native local-user initialization",
                "model": "native custom OpenAI-compatible gpt-4.1",
                "task": "actual new-chat UI submission",
                "runtime": "full official Linux dependencies; D-Bus/Xvfb; owned Electron --no-sandbox --disable-gpu",
            },
        ),
    ),
)

DARK_MOON = AgentSpec(
    id="dark-moon",
    display_name="DarkMoon",
    package="ASCIT31/Dark-Moon",
    source="github-source",
    github_source_install="scripts",
    source_state="isolated",
    source_build_commands=(
        ("docker", "pull", "ascit/darkmoon@sha256:1d17e1d148f4e4f90f24a6904dd4d4117e8b845c573ebb7d2b00585cebe60326"),
        (
            "docker",
            "pull",
            "ascit/opencode-darkmoon@sha256:3ab36bc62953fb1ea5e1e8ee9c4ce78ee46faa3735932f9ce60b0c28385f713b",
        ),
    ),
    tap_client="python",
    fake_env={},
    required_system_text=("You are a Strategic Vulnerability Assessment Orchestrator",),
    required_tool_name_fragments=tuple(
        "darkmoon_" + name
        for name in (
            "get_session",
            "tokenize_prompt",
            "health_check",
            "check_tool",
            "diagnose",
            "execute_command",
            "list_allowed_tools",
            "list_workflows",
            "run_workflow",
            "dashboard_init_campaign",
            "dashboard_push_finding",
            "dashboard_push_infra_node",
            "dashboard_finalize_campaign",
        )
    ),
    capture_min_tools=13,
    tap_mode="reverse",
    tap_target="https://api.openai.com",
    track_latest=True,
    capture_timeout_seconds=1200,
    latest_variant_ids=("native-compatible-pentest",),
    default_variant=_default(
        capture_unavailable="Use the complete native Docker/OpenCode/MCP stack with a configured compatible provider and explicit primary pentest role."
    ),
    variants=(
        _variant(
            "native-compatible-pentest",
            "Native full stack / configured pentest role",
            ("--no-yolo", "--", "-c", DARKMOON_TASK),
            driver="local-task-api",
            dimensions={
                "entry": "native darkmoon.sh headless wrapper; complete two-container stack",
                "role": "native pentest primary agent",
                "model": "configured compatible openai/gpt-4.1",
                "tools": "all 13 native MCP functions plus host tools",
                "privacy": "actual persistent MCP tokenizer/socket; native plugins",
                "provenance": "published image digests; main role/privacy/server file hashes verified",
            },
        ),
    ),
)

AUTOGPT = AgentSpec(
    id="autogpt",
    display_name="AutoGPT",
    package="Significant-Gravitas/AutoGPT",
    source="github-release",
    release_tag_prefix="autogpt-platform-beta-",
    github_release_install="docker",
    docker_image="significantgravitas/autogpt:{version}",
    tap_client="python",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    required_system_text=("You are Otto, the AI assistant inside AutoGPT.",),
    capture_min_tools=1,
    tap_mode="reverse",
    tap_target="https://openrouter.ai",
    track_latest=True,
    capture_timeout_seconds=1200,
    latest_variant_ids=("native-baseline-copilot",),
    default_variant=_default(
        capture_unavailable="Use the named complete official appliance with its supported baseline Copilot configuration."
    ),
    variants=(
        _variant(
            "native-baseline-copilot",
            "Native appliance / baseline Copilot",
            ("--no-yolo", "--", "-c", AUTOGPT_TASK),
            driver="local-task-api",
            dimensions={
                "entry": "official full appliance; native Better Auth and chat session",
                "engine": "native baseline Copilot; server-owned per-flag configuration",
                "model": "native standard OpenRouter model",
                "tools": "complete native baseline registry and Graphiti memory",
                "scope": "first ordinary Copilot request",
            },
        ),
    ),
)

QM = AgentSpec(
    id="qm",
    display_name="QM",
    package="@yc-software/qm",
    tap_client="python",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    required_system_text=("a helpful org-wide assistant for",),
    capture_min_tools=1,
    tap_mode="reverse",
    tap_target="https://api.openai.com",
    track_latest=True,
    capture_timeout_seconds=1200,
    latest_variant_ids=("native-local-web-turn",),
    default_variant=_default(
        capture_unavailable="Use the named native Docker deployment with local sandbox and real signed admin login."
    ),
    variants=(
        _variant(
            "native-local-web-turn",
            "Native local deployment / web turn",
            ("--no-yolo", "--", "-c", QM_TASK),
            driver="local-task-api",
            dimensions={
                "entry": "published native CLI; Docker/PostgreSQL/local sandbox and web task",
                "provider": "configured native OpenAI default",
                "authentication": "native admin-login one-use token and actual cookie",
                "tools": "native complete sandbox toolbox; no browser execution",
            },
        ),
    ),
)

AGENTLINK = AgentSpec(
    id="agentlink",
    display_name="AgentLink",
    package="reefbarman/agentlink",
    source="github-source",
    github_source_install="scripts",
    source_state="readonly",
    source_build_commands=(("npm", "ci", "--no-audit", "--no-fund"), ("npm", "run", "build:workspaces")),
    tap_client="python",
    fake_env={"AGENTLINK_OPENAI_API_KEY": "phistory-fake-api-key"},
    extra_env={"NODE_USE_ENV_PROXY": "1"},
    recorded_env=("NODE_USE_ENV_PROXY",),
    bootstrap_args=("-c", AGENTLINK_SETUP),
    capture_min_tools=1,
    tap_mode="forward",
    track_latest=True,
    capture_timeout_seconds=300,
    latest_variant_ids=("native-tui-openai",),
    default_variant=_default(
        capture_unavailable="The native CLI requires a real terminal and model configuration; use its complete TUI task session."
    ),
    variants=(
        _variant(
            "native-tui-openai",
            "Native TUI / configured OpenAI",
            ("--no-yolo", "--", "-c", AGENTLINK_TASK),
            driver="interactive-pty",
            pty_ready_text="What would you like AgentLink to work on?",
            dimensions={
                "entry": "source-built CLI TUI / native WorkspaceHost",
                "model": "configured direct OpenAI gpt-5.6-sol",
                "provider_config": "native API-only model inventory; HTTP transport; no Codex OAuth lane",
                "terminal": "owned POSIX PTY 100x30; actual Enter after native ready prompt",
                "scope": "initial CLI task; default Codex OAuth not claimed",
            },
        ),
    ),
)

DB_GPT = AgentSpec(
    id="db-gpt",
    display_name="DB-GPT",
    package="eosphoros-ai/DB-GPT",
    source="github-source",
    source_state="isolated",
    source_sync_package="dbgpt-app",
    python_runtime="3.11",
    tap_client="python",
    fake_env={"SILICONFLOW_API_KEY": "phistory-fake-api-key"},
    bootstrap_args=("-c", "import tiktoken; tiktoken.get_encoding('cl100k_base'); tiktoken.get_encoding('o200k_base')"),
    required_system_text=("You are a ReActToolMaster", "# ACTION SPACE Simple Description #"),
    tap_mode="forward",
    capture_timeout_seconds=300,
    latest_variant_ids=("official-react-example",),
    default_variant=_default(
        capture_unavailable="The application is configurable; use its complete official ReAct task example with native memory and tool registration."
    ),
    variants=(
        _variant(
            "official-react-example",
            "Official native ReAct / HybridMemory example",
            ("--no-yolo", "--", "$PHISTORY_SOURCE_ROOT/examples/agents/react_agent_example.py"),
            driver="first-request",
            dimensions={
                "entry": "complete official react_agent_example.py",
                "model": "native SiliconFlow Qwen/Qwen2.5-Coder-32B-Instruct",
                "memory": "native HybridMemory / persistent Chroma",
                "tools": "official calculator, directory count, Terminate",
                "protocol": "native text actions; native_function_calling unchanged",
                "scope": "first ReAct request of official example",
            },
        ),
    ),
)

UFO = AgentSpec(
    id="ufo",
    display_name="UFO LinuxAgent",
    package="microsoft/UFO",
    source="github-source",
    github_source_install="requirements",
    source_state="isolated",
    python_runtime="3.10",
    tap_client="python",
    fake_env={
        "OPENAI_API_KEY": "phistory-fake-api-key",
        "UFO_MCP_API_KEY": "phistory-local-mcp-control",
        "PHISTORY_UFO_CONTROL_KEY": "phistory-local-ufo-control",
    },
    bootstrap_args=("-c", UFO_SETUP),
    required_system_text=("You are **LinuxAgent**",),
    tap_mode="forward",
    capture_timeout_seconds=300,
    latest_variant_ids=("linux-device-agent",),
    default_variant=_default(
        capture_unavailable="Windows UI agents require their platform; use the official native LinuxAgent session and real local Bash MCP."
    ),
    variants=(
        _variant(
            "linux-device-agent",
            "Native LinuxAgent / authenticated UFO and Bash MCP",
            ("--no-yolo", "--", "-c", UFO_TASK),
            driver="first-request",
            dimensions={
                "entry": "native server, Linux MCP, WebSocket client request",
                "model": "native APP_AGENT OpenAI gpt-4o",
                "auth": "real isolated server token and UFO_MCP_API_KEY",
                "config": "complete official agents template with fake model key",
                "visual": "native Linux text-only; no screenshot or X server",
                "scope": "LinuxAgent; Windows HostAgent/AppAgent not claimed",
            },
        ),
    ),
)

AGENTLAS_OS = AgentSpec(
    id="agentlas-os",
    display_name="Agentlas OS",
    package="agentlas-ai/Agentlas-OS",
    source="github-source",
    github_source_install="scripts",
    source_state="readonly",
    tap_client="python",
    fake_env={"ANTHROPIC_API_KEY": "phistory-fake-api-key"},
    hidden_capture_variants=("claude-core-session",),
    extra_env={
        "HEPHAESTUS_AUTO_UPDATE": "0",
        "HEPHAESTUS_UPDATE_CHECK": "0",
        "ENABLE_TOOL_SEARCH": "false",
        "MCP_CONNECTION_NONBLOCKING": "0",
        "MCP_CONNECT_TIMEOUT_MS": "60000",
    },
    recorded_env=(
        "HEPHAESTUS_AUTO_UPDATE",
        "HEPHAESTUS_UPDATE_CHECK",
        "ENABLE_TOOL_SEARCH",
        "MCP_CONNECTION_NONBLOCKING",
        "MCP_CONNECT_TIMEOUT_MS",
    ),
    native_host=("@anthropic-ai/claude-code", "claude"),
    capture_min_tools=1,
    bootstrap_args=("-c", AGENTLAS_SETUP),
    required_tool_name_fragments=("agentlas_tool_search", "hephaestus_search", "preflight_work_order"),
    required_user_text=(
        "# Agentlas Core & Unified Command System",
        "Single entry point for every Agentlas subsystem and capability.",
    ),
    tap_mode="forward",
    track_latest=True,
    capture_timeout_seconds=300,
    latest_variant_ids=("claude-core-ready-inline",),
    default_variant=_default(
        capture_unavailable="The outer runtime needs a real host and verified standalone generation; use its native Claude core host-session lane."
    ),
    variants=(
        _variant(
            "claude-core-ready-inline",
            "Native core / complete inline MCP tools after startup",
            ("--no-yolo", "--", "-c", AGENTLAS_TASK),
            driver="first-request",
            dimensions={
                "entry": "native remote-release installer and host session claude",
                "host": "actual Claude Code / host_runtime provenance",
                "activation": "/agentlas-os-core:agentlas native skill body required",
                "features": "native optional defaults; memory retained",
                "tool_loading": "native MCP startup wait and inline schemas; no tool registration suppressed",
                "scope": "standalone core activation; no desktop/One workflow claim",
            },
        ),
    ),
)

LONG_HORIZON = AgentSpec(
    id="longhorizon-harness",
    display_name="LongHorizon-Harness",
    package="lh-harness",
    source="pypi",
    python_runtime="3.12",
    tap_client="python",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    native_host=("@openai/codex", "codex"),
    capture_min_tools=1,
    bootstrap_args=("-c", LONG_HORIZON_SETUP),
    required_user_text=("You are the LongHorizon-Harness manager agent.", "Current management round: 1"),
    tap_mode="forward",
    capture_timeout_seconds=300,
    latest_variant_ids=("codex-manager-initial",),
    default_variant=_default(
        capture_unavailable="A task needs a configured real host CLI; use the native Codex API-key manager lane."
    ),
    variants=(
        _variant(
            "codex-manager-initial",
            "Native initial manager / real Codex host",
            ("--no-yolo", "--", "-c", LONG_HORIZON_TASK),
            driver="first-request",
            dimensions={
                "entry": "native lh-harness run",
                "host": "actual separately installed Codex / host_runtime provenance",
                "model": "native harness Codex gpt-5.6-sol",
                "max_rounds": "1",
                "scope": "first native outer-manager request; later executor/auditor not claimed",
            },
        ),
    ),
)

OPENAGENTS = AgentSpec(
    id="openagents",
    display_name="OpenAgents",
    package="OpenAgentsInc/openagents",
    source="github-source",
    github_source_install="scripts",
    source_state="readonly",
    source_build_commands=(
        ("bash", "-c", 'COAX_MUTATION=0 COAX_RELEASE_CACHE="$HOME/.cache/coax-release-fast" exec bash coax/build.sh'),
    ),
    tap_client="python",
    fake_env={"OPENROUTER_API_KEY": "phistory-fake-api-key"},
    bootstrap_args=("-c", OPENAGENTS_SETUP),
    required_system_text=("You are Microcoder, a small coding agent.",),
    tap_mode="forward",
    track_latest=True,
    capture_timeout_seconds=180,
    latest_variant_ids=("plain-microcoder",),
    default_variant=_default(
        capture_unavailable="The full application and memory/compiler-aware Mammoth modes differ; use the native plain Microcoder task API."
    ),
    variants=(
        _variant(
            "plain-microcoder",
            "Native Coax plain Microcoder task API",
            ("--no-yolo", "--", "-c", OPENAGENTS_TASK),
            driver="first-request",
            dimensions={
                "entry": "native mc_init / mc_run_start / mc_run_poll",
                "provider": "native OpenRouter route",
                "model": "native google/gemini-4-hydrogen",
                "environment": "actual Linux architecture and owned cwd",
                "schema": "native next_action structured response",
                "scope": "plain Microcoder; not full Mammoth application",
            },
        ),
    ),
)

MARKUS = AgentSpec(
    id="markus",
    display_name="Markus",
    package="@markus-global/cli",
    tap_client="markus",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key", "ADMIN_PASSWORD": "phistory-local-admin-password-123"},
    extra_env={"NO_BROWSER": "1"},
    recorded_env=("NO_BROWSER",),
    capture_min_tools=1,
    required_user_text=("Reply with one short sentence.",),
    tap_mode="forward",
    track_latest=True,
    capture_timeout_seconds=300,
    latest_variant_ids=("secretary-openai-api",),
    default_variant=_default(
        capture_unavailable="The native Markus Cloud default requires an account; use the explicitly configured direct OpenAI Secretary API."
    ),
    variants=(
        _variant(
            "secretary-openai-api",
            "Native seeded Secretary / direct OpenAI API",
            ("--no-yolo", "--", "--config", "$PHISTORY_HOME/.markus/markus.json", "start"),
            driver="local-task-api",
            dimensions={
                "entry": "native server / seeded Secretary message API",
                "model": "configured direct OpenAI gpt-4.1",
                "auth": "native local admin login and session cookie",
                "browser": "NO_BROWSER suppresses dashboard opener",
            },
        ),
    ),
)

WECHAT_MAC_RPA = AgentSpec(
    id="wechat-mac-rpa",
    display_name="WeChat Mac RPA",
    package="wq19901103wq/wechat-mac-rpa",
    source="github-source",
    github_source_install="requirements",
    source_state="isolated",
    source_requirement_files=(),
    source_python_dependencies=(
        "openai>=2.45.0",
        "defusedxml>=0.7.1",
        "numpy==1.24.3",
        "sqlalchemy>=2.0.51,<3.0.0",
        "scikit-learn==1.2.1",
        "scipy>=1.10.0,<1.16",
        "Pillow>=12.3.0,<13.0.0",
        "requests>=2.34.2",
        "httpx>=0.28.1",
        "beautifulsoup4>=4.15.0",
        "tinytuya>=1.19.0",
        "paho-mqtt>=2.1.0",
    ),
    python_runtime="3.11",
    tap_client="python",
    fake_env={"DEEPSEEK_API_KEY": "phistory-fake-api-key"},
    required_system_text=("<instructions>",),
    capture_min_tools=1,
    tap_mode="forward",
    track_latest=True,
    capture_timeout_seconds=180,
    latest_variant_ids=("portable-reply-api",),
    default_variant=_default(
        capture_unavailable="The full WeChat bot requires macOS permissions; the source-owned portable ReplyGenerator can run on Linux."
    ),
    variants=(
        _variant(
            "portable-reply-api",
            "Native portable reply API / built-in tool registry",
            ("--no-yolo", "--", "-c", WECHAT_REPLY_TASK),
            driver="first-request",
            dimensions={
                "entry": "ReplyGenerator.generate / ChatMessage",
                "model": "native DeepSeek v4 flash",
                "dependencies": "declared portable core and tool dependencies; no macOS UI spine",
                "scope": "native reply engine; no WeChat send",
            },
        ),
    ),
)

AUTOREF = AgentSpec(
    id="autoref",
    display_name="AutoRef",
    package="KuOnoda/AutoRef",
    source="github-source",
    source_state="isolated",
    python_runtime="3.12",
    tap_client="python",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    extra_env={"HF_HUB_OFFLINE": "1"},
    recorded_env=("HF_HUB_OFFLINE",),
    required_user_text=("Reference images, numbered in order:", "1. SETTING:"),
    tap_mode="forward",
    track_latest=True,
    capture_timeout_seconds=180,
    latest_variant_ids=("scene-planner-initial",),
    default_variant=_default(
        capture_unavailable="Full image refinement requires native GPU generation; use its initial reference-scene planner before generator execution."
    ),
    variants=(
        _variant(
            "scene-planner-initial",
            "Native initial scene planner / owned reference image",
            ("--no-yolo", "--", "-c", AUTOREF_TASK),
            driver="first-request",
            dimensions={
                "entry": "autoref.generate CLI / native autoref_harness",
                "model": "native gpt-5.5-2026-04-23",
                "reference": "owned actual 64x64 PNG task input",
                "scope": "first scene reasoning before GPU generator",
                "protocol": "native user multimodal messages; zero JSON tools",
            },
        ),
    ),
)

AGENT_S = AgentSpec(
    id="agent-s",
    display_name="Agent-S S3",
    package="simular-ai/Agent-S",
    source="github-source",
    source_state="readonly",
    python_runtime="3.11",
    tap_client="python",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    required_system_text=("You are an expert in graphical user interfaces and Python code.",),
    tap_mode="forward",
    track_latest=True,
    capture_timeout_seconds=300,
    latest_variant_ids=("s3-linux-desktop",),
    default_variant=_default(
        capture_unavailable="The native task requires a real desktop and grounding configuration; use the owned Linux S3 display lane."
    ),
    variants=(
        _variant(
            "s3-linux-desktop",
            "Native S3 first action / owned Linux screenshot",
            ("--no-yolo", "--", "-c", AGENT_S_TASK),
            driver="first-request",
            dimensions={
                "entry": "native agent_s --task",
                "model": "native OpenAI gpt-5-2025-08-07",
                "display": "actual owned Xvfb 1280x800",
                "grounding": "configured capture-only UI-TARS HuggingFace endpoint; no live deployment claimed",
                "reflection": "native enabled",
                "scope": "first main action request before execution",
            },
        ),
    ),
)

DEVOPSGPT = AgentSpec(
    id="devopsgpt",
    display_name="DevOpsGPT",
    package="kuafuai/DevOpsGPT",
    source="github-source",
    github_source_install="requirements",
    source_python_dependencies=("httpx==0.27.2",),
    source_state="isolated",
    required_user_text=("Role: You are a professional software engineer, Your task is to review the code.",),
    python_runtime="3.11",
    tap_client="python",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    tap_mode="forward",
    track_latest=True,
    capture_timeout_seconds=180,
    latest_variant_ids=("code-review",),
    default_variant=_default(
        capture_unavailable="The web app requires application setup; use the native CodeBasic review API."
    ),
    variants=(
        _variant(
            "code-review",
            "Native CodeBasic review API",
            ("--no-yolo", "--", "-c", DEVOPSGPT_TASK),
            driver="first-request",
            dimensions={
                "entry": "CodeBasic.aiReviewCode",
                "config": "complete official env template / OpenAI only",
                "model": "native gpt-3.5-turbo-16k-0613",
                "protocol": "native user-role review text",
            },
        ),
    ),
)

CRITIC_TRAINING = AgentSpec(
    id="critic-training",
    display_name="Critic-training",
    package="shubhamrgandhi/critic-training",
    source="github-source",
    source_project="mini-swe-agent",
    source_state="readonly",
    required_system_text=("You are a helpful assistant that can interact with a computer.",),
    python_runtime="3.11",
    tap_client="python",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    tap_mode="forward",
    track_latest=True,
    latest_variant_ids=("prm-actor-initial",),
    default_variant=_default(
        capture_unavailable="The full critic pipeline needs trained model services; use the fork's native initial PRM actor."
    ),
    variants=(
        _variant(
            "prm-actor-initial",
            "Native PRM fork · initial configured actor",
            ("--no-yolo", "--", "-c", CRITIC_TRAINING_TASK),
            driver="first-request",
            dimensions={
                "entry": "DefaultPRMAgent.run",
                "model": "configured OpenAI gpt-4.1",
                "step_limit": "1",
                "scope": "initial actor before interval-five critic",
                "protocol": "native bash text grammar",
            },
        ),
    ),
)

EMPRYO = AgentSpec(
    id="empryo",
    display_name="Empryo / public SoulForge v2",
    package="proxysoul/Empryo",
    source="github-source",
    github_source_install="scripts",
    source_state="readonly",
    required_system_text=("<persistence>", "<tool_preambles>"),
    source_build_commands=(("bun", "install", "--frozen-lockfile"),),
    tap_client="bun",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    tap_mode="forward",
    track_latest=True,
    latest_variant_ids=("public-soulforge-v2",),
    default_variant=_default(
        capture_unavailable="The fresh model is unconfigured and Empryo v3 is private; use the public SoulForge v2 configured lane."
    ),
    variants=(
        _variant(
            "public-soulforge-v2",
            "Public SoulForge v2 · native headless task",
            (
                "--no-yolo",
                "--",
                "run",
                "$PHISTORY_SOURCE_ROOT/src/boot.tsx",
                "--headless",
                "--events",
                "--model",
                "openai/gpt-4.1",
                "--max-steps",
                "1",
                "--timeout",
                "60000",
                "Reply with one short sentence.",
            ),
            driver="first-request",
            dimensions={
                "entry": "native public headless CLI",
                "model": "configured OpenAI gpt-4.1",
                "mode": "native default",
                "repomap": "native enabled",
                "scope": "public SoulForge v2 only",
            },
        ),
    ),
)

WEB3GPT = AgentSpec(
    id="web3gpt",
    display_name="Web3GPT",
    package="markeljan/web3gpt",
    source="github-source",
    github_source_install="scripts",
    source_state="isolated",
    source_build_commands=(("bun", "install", "--frozen-lockfile"),),
    tap_client="bun",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key", "AUTH_SECRET": "phistory-owned-local-auth-secret-123456789"},
    tap_mode="forward",
    capture_min_tools=3,
    required_system_text=("Current Settings:",),
    track_latest=True,
    capture_timeout_seconds=300,
    latest_variant_ids=("builtin-agent-api",),
    default_variant=_default(capture_unavailable="Use the real local app HTTP task route for its built-in agent."),
    variants=(
        _variant(
            "builtin-agent-api",
            "Native anonymous built-in agent API",
            (
                "--no-yolo",
                "--",
                "run",
                "--cwd",
                "$PHISTORY_SOURCE_ROOT",
                "dev",
                "--hostname",
                "127.0.0.1",
                "--port",
                "$PHISTORY_SERVER_PORT",
            ),
            driver="local-task-api",
            dimensions={
                "entry": "POST /api/chat / agent_web3gpt",
                "model": "native gpt-6.1-terra / medium",
                "auth": "native anonymous local route",
                "redis": "native fail-open missing Redis; raw warning preserved",
                "wallet": "no transaction submitted",
            },
        ),
    ),
)

ATOMIC_AGENT = AgentSpec(
    id="atomic-agent",
    display_name="Atomic Agent",
    package="AtomicBot-ai/atomic-agent",
    source="github-release-asset",
    release_asset="atomic-agent-linux-x64.tar.gz",
    release_asset_binary="atomic-agent",
    release_asset_layout="bundle",
    tap_client="atomic-agent",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    home_profile="atomic-cloud",
    capture_min_tools=1,
    tap_mode="forward",
    track_latest=True,
    capture_timeout_seconds=300,
    latest_variant_ids=("cloud-openai",),
    default_variant=_default(
        capture_unavailable="Fresh native defaults bootstrap local llama models; use the explicitly configured native cloud text/embedding lane."
    ),
    variants=(
        _variant(
            "cloud-openai",
            "Native stdin task · configured cloud OpenAI",
            ("--no-yolo", "--", "run", "--cwd", "$PHISTORY_HOME/work", "--max-steps", "1"),
            driver="first-request",
            stdin_text="Reply with one short sentence.\n",
            dimensions={
                "entry": "native piped stdin run",
                "chat_model": "gpt-4.1",
                "embedding_model": "text-embedding-3-small",
                "max_steps": "1",
                "resources": "complete official SEA bundle",
            },
        ),
    ),
)

SELF_OPERATING_COMPUTER = AgentSpec(
    id="self-operating-computer",
    display_name="Self-Operating Computer",
    package="self-operating-computer",
    source="pypi",
    pypi_extra_requirements=("httpx==0.25.2", "setuptools==80.9.0"),
    python_runtime="3.11",
    tap_client="python",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    tap_mode="forward",
    track_latest=True,
    capture_timeout_seconds=300,
    default_variant=_default(
        ("--no-yolo", "--", "-c", SELF_OPERATING_TASK),
        driver="first-request",
        dimensions={
            "entry": "native operate --prompt",
            "mode": "native gpt-4-with-ocr",
            "model": "native gpt-4o",
            "display": "owned Xvfb 1280x800; real screenshot",
            "scope": "first vision request before actions",
        },
    ),
)

HIVE = AgentSpec(
    id="hive",
    display_name="Hive",
    package="aden-hive",
    source="pypi",
    pypi_extras=("tools",),
    python_runtime="3.12",
    tap_client="hive",
    fake_env={},
    home_profile="hive",
    capture_min_tools=1,
    required_system_text=("You are a queen agent",),
    tap_mode="forward",
    track_latest=True,
    capture_timeout_seconds=300,
    latest_variant_ids=("queen-api",),
    default_variant=_default(
        capture_unavailable="The interactive app opens a dashboard; use its real Queen session API without launching a browser."
    ),
    variants=(
        _variant(
            "queen-api",
            "Native Queen DM · local server API",
            ("--no-yolo", "--", "serve", "--host", "127.0.0.1", "--port", "$PHISTORY_SERVER_PORT"),
            driver="local-task-api",
            dimensions={
                "entry": "native Queen independent session",
                "model": "native preferred default",
                "tools": "native full installed tools extra",
            },
        ),
    ),
)

INTENTKIT = AgentSpec(
    id="intentkit",
    display_name="IntentKit",
    package="crestalnetwork/intentkit",
    source="github-source",
    source_state="isolated",
    required_system_text=("Your name is Team Lead.",),
    source_dependency_groups=("app",),
    python_runtime="3.13",
    tap_client="python",
    fake_env={"DEEPSEEK_API_KEY": "phistory-fake-api-key"},
    extra_env={
        "ENV": "local",
        "DB_HOST": "127.0.0.1",
        "DB_PORT": "5432",
        "DB_USERNAME": "postgres",
        "DB_PASSWORD": "phistory-local-db",
        "DB_NAME": "phistory",
        "DB_AUTO_MIGRATE": "true",
        "REDIS_HOST": "127.0.0.1",
        "REDIS_PORT": "6379",
    },
    recorded_env=("ENV", "DB_HOST", "DB_PORT", "DB_USERNAME", "DB_NAME", "DB_AUTO_MIGRATE", "REDIS_HOST", "REDIS_PORT"),
    home_profile="intentkit",
    bootstrap_args=("-c", INTENTKIT_DATABASE_SETUP),
    tap_mode="forward",
    track_latest=True,
    capture_timeout_seconds=300,
    latest_variant_ids=("local-lead-api",),
    default_variant=_default(
        capture_unavailable="A Lead task requires initialized application database state; use the official single-user local API with real PostgreSQL and Redis."
    ),
    variants=(
        _variant(
            "local-lead-api",
            "Native single-user Lead API",
            (
                "--no-yolo",
                "--",
                "-m",
                "uvicorn",
                "app.api:app",
                "--host",
                "127.0.0.1",
                "--port",
                "$PHISTORY_SERVER_PORT",
            ),
            driver="local-task-api",
            dimensions={
                "entry": "official app.api / native Lead",
                "provider": "native first available DeepSeek",
                "database": "real isolated PostgreSQL and Redis",
            },
        ),
    ),
)

MIRIX = AgentSpec(
    id="mirix",
    display_name="MIRIX",
    package="Mirix-AI/MIRIX",
    source="github-source",
    source_state="readonly",
    required_system_text=("You are the Episodic Memory Manager",),
    python_runtime="3.12",
    tap_client="python",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key", "GEMINI_API_KEY": "phistory-fake-api-key"},
    home_profile="mirix",
    bootstrap_args=("-c", "import tiktoken; tiktoken.get_encoding('cl100k_base'); tiktoken.get_encoding('o200k_base')"),
    tap_mode="forward",
    track_latest=True,
    capture_timeout_seconds=300,
    latest_variant_ids=("episodic-api",),
    default_variant=_default(
        capture_unavailable="The memory framework needs native agent initialization and a task; use the official config and local authenticated episodic-agent API."
    ),
    variants=(
        _variant(
            "episodic-api",
            "Native episodic memory agent · SQLite server API",
            (
                "--no-yolo",
                "--",
                "-m",
                "uvicorn",
                "mirix.server.rest_api:app",
                "--host",
                "127.0.0.1",
                "--port",
                "$PHISTORY_SERVER_PORT",
            ),
            driver="local-task-api",
            dimensions={
                "entry": "native meta initialization then episodic-agent message",
                "config": "complete official mirix.yaml",
                "database": "native SQLite fallback",
                "auth": "native local first-admin registration / JWT",
            },
        ),
    ),
)

OUROBOROS = AgentSpec(
    id="ouroboros",
    display_name="Ouroboros",
    package="razzant/ouroboros",
    source="github-release",
    github_release_install="editable",
    source_state="isolated",
    python_runtime="3.12",
    tap_client="python",
    fake_env={"OPENROUTER_API_KEY": "phistory-fake-api-key"},
    home_profile="ouroboros",
    required_system_text=("# I Am Ouroboros",),
    required_user_text=("Reply with one short sentence.", "[HEADLESS_WORKSPACE]"),
    tap_mode="forward",
    track_latest=True,
    capture_timeout_seconds=300,
    latest_variant_ids=("headless-task",),
    default_variant=_default(
        capture_unavailable="The interactive application and detached startup are separate from a bounded native managed task; use its headless task CLI with an owned local server."
    ),
    variants=(
        _variant(
            "headless-task",
            "Native managed headless task",
            ("--no-yolo", "--", "-c", OUROBOROS_SERVER),
            driver="local-task-api",
            dimensions={
                "entry": "native server and CLI run task",
                "models": "native main/light/fallback",
                "task_timeout": "60 seconds",
            },
        ),
    ),
)

ZCODE = AgentSpec(
    id="zcode",
    display_name="ZCode",
    package="zai-org/ZCode",
    source="github-source",
    github_source_install="scripts",
    source_state="readonly",
    tap_client="python",
    fake_env={},
    source_build_commands=(
        ("npx", "--yes", "pnpm@10.33.2", "install", "--frozen-lockfile"),
        ("npx", "--yes", "pnpm@10.33.2", "--filter", "@zcode/cli...", "build"),
    ),
    home_profile="zcode",
    tap_mode="forward",
    capture_timeout_seconds=300,
    latest_variant_ids=("personal-openai",),
    default_variant=_default(
        capture_unavailable="No Linux desktop release asset; the source CLI needs a configured personal provider. Use the named official source-built CLI lane."
    ),
    variants=(
        _variant(
            "personal-openai",
            "Source CLI · configured personal OpenAI",
            ("--no-yolo", "--", "-c", ZCODE_TASK),
            dimensions={
                "entry": "official Linux source CLI --prompt",
                "model": "gpt-4.1",
                "features": "native defaults",
                "permission_mode": "native prompt yolo",
            },
        ),
    ),
)

AGENT_ZERO = AgentSpec(
    id="agent-zero",
    display_name="Agent Zero",
    package="agent0ai/agent-zero",
    required_system_text=("Agent Zero System Manual",),
    source="github-source",
    github_source_install="requirements",
    source_state="isolated",
    python_runtime="3.12",
    tap_client="python",
    fake_env={"OPENROUTER_API_KEY": "phistory-fake-api-key", "RFC_PASSWORD": "phistory-local-rfc-password"},
    extra_env={"A0_SET_MAX_CONSECUTIVE_UNUSABLE_RESPONSES": "1", "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1"},
    recorded_env=("A0_SET_MAX_CONSECUTIVE_UNUSABLE_RESPONSES", "HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE"),
    bootstrap_args=("-c", AGENT_ZERO_PREFETCH),
    bootstrap_env={"HF_HUB_OFFLINE": "0", "TRANSFORMERS_OFFLINE": "0"},
    tap_mode="forward",
    track_latest=True,
    capture_timeout_seconds=300,
    latest_variant_ids=("context-api",),
    default_variant=_default(
        capture_unavailable="The application needs startup provisioning; the named context API follows the native HTTP task path after public preset/embedding bootstrap."
    ),
    variants=(
        _variant(
            "context-api",
            "Native AgentContext task API · owned UI/RFC worker",
            ("--no-yolo", "--", "-c", AGENT_ZERO_TASK),
            dimensions={
                "entry": "AgentContext.communicate",
                "runtime": "native development topology with real owned UI/RFC service; no Docker-mode override",
                "models": "native resolved public preset",
                "dummy_retry_bound": "1",
                "memory": "preserved; public MiniLM weights prefetched",
            },
        ),
    ),
)

RAVEN = AgentSpec(
    id="raven",
    display_name="Raven",
    package="EverMind-AI/Raven",
    source="github-release-asset",
    release_asset="raven-{version_number}-py3-none-any.whl",
    release_asset_layout="wheel",
    release_requirement_assets=("raven-plugins.txt",),
    release_constraint_asset="raven-constraints.txt",
    python_runtime="3.12",
    tap_client="raven",
    fake_env={},
    home_profile="raven",
    tap_mode="forward",
    capture_timeout_seconds=300,
    default_variant=_default(
        (
            "--no-yolo",
            "--",
            "agent",
            "-m",
            "Reply with one short sentence.",
            "--config",
            "$PHISTORY_HOME/raven/config.json",
            "--home",
            "$PHISTORY_HOME/raven",
            "--workspace",
            "$PHISTORY_HOME/work",
            "--no-markdown",
        ),
        dimensions={
            "provider": "Anthropic credential provider",
            "model": "native schema default",
            "plugins": "official release constraints and plugin requirements",
        },
    ),
)

GPT_RESEARCHER = AgentSpec(
    id="gpt-researcher",
    display_name="GPT Researcher",
    package="assafelovic/gpt-researcher",
    source="github-source",
    source_state="isolated",
    source_extra_requirements=("deep_agents/requirements.txt",),
    python_runtime="3.12",
    tap_client="python",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    tap_mode="forward",
    capture_timeout_seconds=300,
    latest_variant_ids=("deep-agent",),
    default_variant=_default(
        capture_unavailable="The framework requires a task surface; the named Deep Agent uses the surveyed official graph."
    ),
    variants=(
        _variant(
            "deep-agent",
            "Native Deep Agent task API",
            ("--no-yolo", "--", "-c", GPT_RESEARCHER_TASK),
            dimensions={
                "entry": "deep_agents.main.run_research_task",
                "model": "native strategic model",
                "source": "web",
            },
        ),
    ),
)

OPENEVOLVE = AgentSpec(
    id="openevolve",
    display_name="OpenEvolve",
    package="algorithmicsuperintelligence/openevolve",
    source="github-source",
    source_state="readonly",
    python_runtime="3.12",
    tap_client="openevolve-run",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    tap_mode="forward",
    capture_timeout_seconds=300,
    latest_variant_ids=("function-minimization",),
    default_variant=_default(
        capture_unavailable="Evolution requires a program, evaluator and model config; use the unchanged official function-minimization example."
    ),
    variants=(
        _variant(
            "function-minimization",
            "Official function-minimization example",
            (
                "--no-yolo",
                "--",
                "$PHISTORY_SOURCE_ROOT/examples/function_minimization/initial_program.py",
                "$PHISTORY_SOURCE_ROOT/examples/function_minimization/evaluator.py",
                "--config",
                "$PHISTORY_SOURCE_ROOT/examples/function_minimization/config.yaml",
                "--iterations",
                "1",
                "--output",
                "$PHISTORY_HOME/evolution",
            ),
            dimensions={
                "entry": "official example / native controller",
                "iterations": "1",
                "model": "native weighted Gemini ensemble",
            },
        ),
    ),
)

DEERFLOW = AgentSpec(
    id="deer-flow",
    display_name="DeerFlow",
    package="bytedance/deer-flow",
    source="github-source",
    source_project="backend",
    source_state="isolated",
    python_runtime="3.12",
    tap_client="python",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    home_profile="deerflow",
    tap_mode="forward",
    capture_timeout_seconds=300,
    latest_variant_ids=("embedded-openai",),
    default_variant=_default(
        capture_unavailable="The native example has no enabled model; use the configured embedded SDK surface."
    ),
    variants=(
        _variant(
            "embedded-openai",
            "Configured embedded SDK · OpenAI",
            ("--no-yolo", "--", "-c", DEERFLOW_TASK),
            dimensions={
                "entry": "DeerFlowClient.chat",
                "model": "gpt-4.1",
                "config": "complete official example with one enabled model",
            },
        ),
    ),
)

OMNI_REWRITER = AgentSpec(
    id="omni-rewriter",
    display_name="Omni-Rewriter",
    package="WayneJin0918/Omni-Rewriter",
    source="github-source",
    source_state="readonly",
    python_runtime="3.12",
    tap_client="omni-rewriter",
    fake_env={"OMNI_WRITER_BACKEND_API_KEY": "phistory-fake-api-key"},
    extra_env={"OMNI_WRITER_BACKEND_BASE_URL": "https://api.openai.com/v1", "OMNI_WRITER_BACKEND_MODEL": "gpt-5.6"},
    recorded_env=("OMNI_WRITER_BACKEND_BASE_URL", "OMNI_WRITER_BACKEND_MODEL"),
    tap_mode="forward",
    capture_timeout_seconds=240,
    latest_variant_ids=("api-writer-analysis",),
    default_variant=_default(
        capture_unavailable="Native default requires a local Qwen Writer server; use the documented configured API Writer lane."
    ),
    variants=(
        _variant(
            "api-writer-analysis",
            "Configured API Writer · initial analysis",
            ("--no-yolo", "--", "expand", "$PHISTORY_SOURCE_ROOT/examples/requests/t2va_kite.json", "--output", "h3"),
            dimensions={
                "entry": "expand pipeline / official text-only fixture",
                "stage": "initial AnalysisPlan request",
                "model": "gpt-5.6",
            },
        ),
    ),
)

AGENTICSEEK = AgentSpec(
    id="agenticseek",
    display_name="AgenticSeek",
    package="Fosowl/agenticSeek",
    source="github-source",
    github_source_install="requirements",
    source_state="isolated",
    python_runtime="3.11",
    tap_client="python",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    extra_env={"PULSE_SERVER": "unix:/tmp/phistory-pulse.sock"},
    recorded_env=("PULSE_SERVER",),
    tap_mode="forward",
    capture_timeout_seconds=240,
    latest_variant_ids=("coder-openai",),
    default_variant=_default(
        capture_unavailable="The interactive application starts browser/audio/router services; use its actual configured coder task API."
    ),
    variants=(
        _variant(
            "coder-openai",
            "Configured OpenAI · Jarvis coder API",
            ("--no-yolo", "--", "-c", AGENTICSEEK_TASK),
            dimensions={
                "entry": "CoderAgent.process",
                "model": "gpt-4.1",
                "persona": "Jarvis",
                "tools": "native fenced text protocol",
            },
        ),
    ),
)

NANOMUSE = AgentSpec(
    id="nanomuse",
    display_name="nanoMuse",
    package="nano-muse/nanoMuse",
    source="github-release",
    github_release_install="editable",
    python_runtime="3.12",
    tap_client="nanomuse",
    fake_env={"DEEPSEEK_API_KEY": "phistory-fake-api-key"},
    extra_env={"NANOMUSE_NO_UPDATE_CHECK": "1"},
    recorded_env=("NANOMUSE_NO_UPDATE_CHECK",),
    home_profile="nanomuse",
    tap_mode="forward",
    capture_timeout_seconds=240,
    default_variant=_default(
        ("--no-yolo", "--", "run", "Reply with one short sentence."),
        dimensions={"entry": "native app task loop", "model": "native DeepSeek default", "tools": "native auto"},
    ),
)

PR_AGENT = AgentSpec(
    id="pr-agent",
    display_name="PR-Agent",
    package="pr-agent",
    source="pypi",
    python_runtime="3.12",
    tap_client="pr-agent",
    fake_env={"OPENAI_API_KEY": "phistory-fake-api-key"},
    home_profile="pr-agent",
    tap_mode="forward",
    capture_timeout_seconds=240,
    latest_variant_ids=("plain-diff-review",),
    bootstrap_args=("--help",),
    default_variant=_default(
        capture_unavailable="A review requires a target; the named local plain-diff provider exercises native review without remote publication."
    ),
    variants=(
        _variant(
            "plain-diff-review",
            "Native plain-diff review",
            (
                "--no-yolo",
                "--",
                "--diff-file",
                "$PHISTORY_HOME/input.diff",
                "--output",
                "$PHISTORY_HOME/review.md",
                "--json-output",
                "$PHISTORY_HOME/review.json",
                "review",
            ),
            dimensions={
                "entry": "PlainDiffProvider / PRAgent review",
                "model": "native primary and fallback",
                "publication": "local files only",
            },
        ),
    ),
)

DEEPANALYZE = AgentSpec(
    id="deepanalyze",
    display_name="DeepAnalyze",
    package="ruc-datalab/DeepAnalyze",
    source="github-source",
    github_source_install="requirements",
    source_state="readonly",
    python_runtime="3.12",
    tap_client="python",
    fake_env={},
    tap_mode="forward",
    capture_timeout_seconds=240,
    latest_variant_ids=("vllm-client",),
    default_variant=_default(
        capture_unavailable="The application requires a local model server; use the actual vLLM client with a capture-only endpoint."
    ),
    variants=(
        _variant(
            "vllm-client",
            "Native vLLM client · initial round",
            ("--no-yolo", "--", "-c", DEEPANALYZE_TASK),
            dimensions={
                "entry": "DeepAnalyzeVLLM.generate",
                "model": "documented DeepAnalyze-8B alias",
                "max_rounds": "1",
                "transport": "HTTP capture endpoint",
            },
        ),
    ),
)

LOCALGPT = AgentSpec(
    id="localgpt",
    display_name="localGPT",
    package="PromtEngineer/localGPT",
    source="github-source",
    github_source_install="requirements",
    source_state="isolated",
    python_runtime="3.12",
    tap_client="python",
    fake_env={},
    extra_env={"OLLAMA_HOST": "http://ollama.phistory.invalid"},
    recorded_env=("OLLAMA_HOST",),
    home_profile="localgpt",
    tap_mode="forward",
    capture_timeout_seconds=240,
    default_variant=_default(
        ("--no-yolo", "--", "-m", "rag_system.main", "chat", "Reply with one short sentence."),
        dimensions={
            "entry": "native chat / initial triage",
            "model": "native Ollama defaults",
            "transport": "HTTP capture endpoint",
        },
    ),
)

BAMBOOAI = AgentSpec(
    id="bambooai",
    display_name="BambooAI",
    package="bambooai",
    source="pypi",
    python_runtime="3.12",
    tap_client="python",
    fake_env={"OPENROUTER_API_KEY": "phistory-fake-api-key"},
    home_profile="bambooai",
    bootstrap_args=("-c", "import tiktoken; tiktoken.get_encoding('cl100k_base')"),
    tap_mode="forward",
    capture_timeout_seconds=300,
    latest_variant_ids=("sdk-free-quick",),
    default_variant=_default(
        capture_unavailable="A caller chooses analysis budget and model tier; use the named native SDK free-tier quick analysis."
    ),
    variants=(
        _variant(
            "sdk-free-quick",
            "Native SDK · free tier quick analysis",
            ("--no-yolo", "--", "-c", BAMBOOAI_TASK),
            dimensions={
                "entry": "BambooAI.pd_agent_converse",
                "budget": "quick",
                "models": "native free-tier template",
            },
        ),
    ),
)

COWAGENT = AgentSpec(
    id="cowagent",
    display_name="CowAgent",
    package="zhayujie/CowAgent",
    source="github-source",
    github_source_install="requirements",
    source_state="isolated",
    python_runtime="3.12",
    tap_client="python",
    fake_env={},
    home_profile="cowagent",
    tap_mode="forward",
    capture_timeout_seconds=300,
    latest_variant_ids=("bridge-api",),
    default_variant=_default(
        capture_unavailable="The channel application requires channel configuration; use its native default-profile Bridge task API."
    ),
    variants=(
        _variant(
            "bridge-api",
            "Native Bridge API · default agent profile",
            ("--no-yolo", "--", "-c", COWAGENT_TASK),
            dimensions={
                "entry": "Bridge.fetch_agent_reply",
                "model": "native DeepSeek default",
                "config": "complete config template with fake credential",
            },
        ),
    ),
)


AGENTS: dict[str, AgentSpec] = {
    agent.id: agent
    for agent in (
        CLAUDE_CODE,
        CODEX,
        DSH,
        ANTIGRAVITY,
        GROK,
        MINIMAX_CODE,
        KIMI_CODE,
        QWEN_CODE,
        QODER,
        MIMO,
        OPENCLAW,
        HERMES,
        KIMI,
        OPENCODE,
        PI,
        OMP,
        GEMINI_CLI,
        GOOSE,
        CRUSH,
        MINI_SWE_AGENT,
        NANOBOT,
        BUB,
        JCODE,
        PI_RUST,
        CODEWHALE,
        OPENDEV,
        KILOCODE,
        CLINE,
        LETTA_CODE,
        PRIME_AGENT,
        OPENINTERPRETER,
        FIBONA,
        CTXAGENT,
        REASONIX,
        QUORUM,
        TIANSHU,
        OCTOMIND,
        HEADLONG,
        OPENAGENT,
        NAUSICAA,
        CHEETAHCLAWS,
        TRASHCLAW,
        MINIAGI,
        OPENMANUS,
        CUGA,
        AUTORESEARCHCLAW,
        INKOS,
        DB_GPT,
        LOOPTROOP,
        HIVEKEEP,
        ANYTHINGLLM,
        LIBRECHAT,
        VIBESDK,
        DARK_MOON,
        AUTOGPT,
        QM,
        ORKAS,
        DYAD,
        AGENTLINK,
        UFO,
        AGENTLAS_OS,
        LONG_HORIZON,
        OPENAGENTS,
        MARKUS,
        WECHAT_MAC_RPA,
        AUTOREF,
        AGENT_S,
        DEVOPSGPT,
        CRITIC_TRAINING,
        EMPRYO,
        WEB3GPT,
        ATOMIC_AGENT,
        SELF_OPERATING_COMPUTER,
        HIVE,
        INTENTKIT,
        MIRIX,
        OUROBOROS,
        ZCODE,
        AGENT_ZERO,
        RAVEN,
        GPT_RESEARCHER,
        OPENEVOLVE,
        DEERFLOW,
        OMNI_REWRITER,
        AGENTICSEEK,
        NANOMUSE,
        PR_AGENT,
        DEEPANALYZE,
        LOCALGPT,
        BAMBOOAI,
        COWAGENT,
    )
}
AGENT_ORDER = tuple(AGENTS)
LATEST_AGENT_IDS = tuple(agent.id for agent in AGENTS.values() if agent.track_latest)


def agent_sort_key(agent_id: str) -> tuple[int, str]:
    try:
        return (AGENT_ORDER.index(agent_id), "")
    except ValueError:
        return (len(AGENT_ORDER), agent_id)


def get_agent(agent_id: str) -> AgentSpec:
    try:
        return AGENTS[agent_id]
    except KeyError as exc:
        known = ", ".join(sorted(AGENTS))
        raise ValueError(f"unknown agent {agent_id!r}; known agents: {known}") from exc


def parse_agent_ids(value: str | None) -> list[str]:
    if not value:
        return list(LATEST_AGENT_IDS)
    ids = [item.strip() for item in value.split(",") if item.strip()]
    for agent_id in ids:
        get_agent(agent_id)
    return ids
