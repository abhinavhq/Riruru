# Project Quantum: provider routing and computation checkpoint

The supplied Quantum brief contains 234 phases. This checkpoint repairs one existing model-routing defect and rechecks the previously built exact-arithmetic workflow. It does not add a new AI framework or claim a general intelligence upgrade.

## Defect repaired

Previously, `riko/llm.py` could insert Cerebras ahead of a configured OpenAI or Groq provider whenever `CEREBRAS_API_KEY` was present. If only a Gemini key was present, an explicit Groq setting could silently route to Gemini. The routing now treats an explicit `llm_provider` (`groq`, `openai`, `cerebras`, `gemini`, or `ollama`) as authoritative. Legacy automatic selection remains when no provider is set. Startup checks require the selected provider's own key. Cerebras fallbacks, if configured, use `cerebras_fallback_models`; Groq/OpenAI retain `fallback_models`.

## Configured model inventory from source

| Provider | Source configuration | Verified here | Unknown without a live account check |
|---|---|---|---|
| Groq | `character_config.yaml`: `openai/gpt-oss-120b`, fallback `openai/gpt-oss-20b`; OpenAI-compatible endpoint in `riko/llm.py` | Routing through mocked client and existing regression tests | Current model access, quota, price, latency, context, tool and structured-output support |
| OpenAI | `llm_provider: openai`, `model` and `fallback_models` | Explicit selection uses OpenAI client in mocked test | Account models, availability, price and capabilities |
| Cerebras | `CEREBRAS_API_KEY`, default `cerebras_model: gpt-oss-120b` when selected or automatic; optional `cerebras_fallback_models` | Explicit selection uses Cerebras client in mocked test | Account models, availability, price and capabilities |
| Gemini | `llm_provider: gemini` or legacy automatic selection when only its key is configured; `gemini_text_models` default in code | Explicit routing and key check in mocked tests | Account models, availability, price and capabilities |
| Ollama | `llm_provider: ollama`, `ollama_model` is an installed local model | Existing local-model configuration tests | Actual installed models, memory footprint and inference speed on this laptop |

No live provider request was sent in this checkpoint. No provider price, context window, streaming or tool capability is asserted from a model name alone.

## Deterministic computation

`riko/math_engine.py` accepts bounded arithmetic, evaluates exact fractions, and independently checks results with a 70-digit decimal pass. The existing local API, command route and visible Math Studio result/save journey were verified in the preceding Elysium Infinite checkpoint. Invalid code-like expressions, zero division, excessive powers and excessive nesting are rejected by tests. The synchronous bounded expression path does not run a long job or expose a cancellation state.

Three 1,000-call local microbenchmarks in this checkout returned: `(1/3+1/6)*12 = 6` in 57.9 ms total, `0.1+0.2 = 3/10` in 25.2 ms, and `2**-3 = 1/8` in 29.5 ms. The benchmark process RSS moved from 24.90 to 25.00 MiB. These are Python arithmetic measurements, not AI inference, speech or GPU benchmarks.

## Tests and remaining work

- Baseline before this repair: 164 Python tests passed.
- After repair: 168 Python tests and 24 studio JavaScript tests passed; the provider tests use mocked clients.
- No real cloud provider, physical microphone/speaker, avatar lip sync, native desktop or Intel acceleration check was performed.
- The next work is live provider verification with explicit credentials/cost controls, then bounded model capability discovery and broader cognitive evaluation. See [NEXT_TASK.md](NEXT_TASK.md).
