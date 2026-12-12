# Codex GPT-6.3 Astra capture boundary

GPT-6.3 Astra uses the model ID `gpt-6.3-astra`. OpenAI documents ChatGPT sign-in compatibility starting at Codex CLI `0.177.1`. The first published npm release with a bundled catalog entry is `0.177.3`. The atlas uses the bundled entry as the start of its fixed model lane. [Model announcement](https://openai.com/index/introducing-gpt-6-3-astra/) · [Codex compatibility](https://help.openai.com/en/articles/11165333-chatgpt-enterprise-and-edu-models-and-limits)

| Published npm version | Bundled entry | Darwin ARM64 executable SHA-256 |
| --- | --- | --- |
| `0.177.1` | No entry | `fc5f968354111f6318ab7efacac8562c464e9bbf0ea5610a10a88b71a56b2989` |
| `0.177.3` | `visibility=list`, `minimal_client_version=0.177.0` | `cc8389183181e651fcab5c92413918be51dfaf8fda5b03fb610dd52546fff377` |
| `0.178.0-alpha.3` | No entry | `381f5811ea22a31bf7fc0d4f45a7df3eaead4acd9d497da1ac5b8d27bf19a581` |

The verified npm archives contain the tagged catalog bytes verbatim. The `rust-v0.177.2` source tag already contains the entry. The npm registry has no `0.177.2` package or matching platform package. The alpha in the table predates the `0.177.3` release. The same-CLI comparison uses GPT-6.2 Astra at `0.177.3`. [First bundled release](https://github.com/openai/codex/releases/tag/rust-v0.177.3) · [Tagged catalog](https://github.com/openai/codex/blob/rust-v0.177.3/codex-rs/models-manager/models.json)
