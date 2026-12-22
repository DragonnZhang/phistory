# Claude Opus 5.6 and Sonnet 5.6 capture boundaries

The official December 21 [model announcement](https://www.anthropic.com/claude-opus-5-6-and-sonnet-5-6) and [model catalog](https://platform.claude.com/docs/en/models/overview) identify the new API model IDs `claude-opus-5-6` and `claude-sonnet-5-6`. The [Claude Code 2.1.354 release](https://github.com/anthropics/claude-code/releases/tag/v2.1.354) introduces both models, and the [model configuration documentation](https://code.claude.com/docs/en/model-config) identifies this release as the alias transition boundary.

The exact Darwin ARM64 npm tarballs passed their registry SHA-512 integrity checks. Inspection of the native binaries yields the following model-ID anchors (zero-based byte offsets).

| Version | Binary SHA-256 | Opus 5.6 | Sonnet 5.6 |
| --- | --- | --- | --- |
| 2.1.353 | `c4b5965ddbc5a048f030e4a4ffc7afe572c85de113ecaf26f1ed1dbe2b125de5` | Absent | Absent |
| 2.1.354 | `249230c523fc20284f09e5f944511769cc4662a0e5799b37dbe545bd8d887618` | 78132994, 79944548, 325759703 | 78132625, 79945180 |

Both new fixed-model variants begin at 2.1.354. Opus retains the established explicit 1M capture setting, while Sonnet uses the exact API model ID. Both use transparent forward capture with the same deterministic environment as their preceding 5.5 lanes. These are capture-only requests, which do not establish account entitlement.

The [Codex 0.179.0 release catalog](https://github.com/openai/codex/blob/rust-v0.179.0/codex-rs/models-manager/models.json) matches the exact Darwin ARM64 npm binary (SHA-256 `dff4bebb18d09865a49a8175b4872cbeebeef752e60cdce0d061fa94ad5ab7bf`). Its 12 visible model IDs also agree with the [0.180.0-alpha.21 release catalog](https://github.com/openai/codex/blob/rust-v0.180.0-alpha.21/codex-rs/models-manager/models.json).
