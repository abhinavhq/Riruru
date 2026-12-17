# Riruru 4.2 humanization verification — 16 December 2026

## Scope and implementation

The 4.2 brief contains 15 large work areas. This pass focused on the existing conversation and behavior coordinator, as requested by the brief's first step. It did **not** complete the full 4.2 roadmap. The existing simulated emotion system, cognitive response schema, VRM expression controller, speech adapter and animation runtime were inspected. A shared runtime exists, but naturalness and synchronization have not been verified on hardware.

Three functional defects were repaired:

1. `riko/behavior.py`: a neutral response to any weak negative text cue could select the `affection` preset. Only high-confidence explicit cues can now influence a neutral character emotion. Explicit sadness maps to concern (`worry` preset), while frustration, anxiety and similar distress map to calm; unsupported cues remain neutral. These are **simulated** reactions, never claims about the user's actual feelings.
2. `riko/llm.py`: keyword-matched saved facts were omitted from the model prompt unless `semantic_memory` was enabled. They now reach the prompt whenever memory is enabled, while unrelated facts remain filtered by the earlier `riko/memory.py` relevance repair. The facts are labeled as untrusted data.
3. `main.py` and `riko/viewer.py`: `--studio --no-browser` still launched the default browser before entering the HTTP server loop. The flag now suppresses that launch. A regression checks that the HTTP loop is entered without a browser call.

Focused regressions were added in `tests/test_behavior.py`, `tests/test_companion.py` and `tests/test_features.py`. These changes preserve the Crimson Orchid VRM and do not alter its assets.

## Actual test results

| Check | Result | Limit |
|---|---|---|
| Focused behavior and companion tests | 26 passed, 1.581 s | Mocks external model and device paths. |
| Full Python suite after studio flag repair | 107 passed, 6.433 s | Local automated regression only. |
| Studio Node suite | 11 passed, 3.668 s | Unit/export tests; no physical GPU or speaker. |
| `main.py --doctor` | Dependencies, config, VRM, SQLite and memory checks passed; 4.5 GiB RAM available at that instant | Audio, Ollama and graphics deliberately not checked. |
| `main.py --studio --no-browser` | Entered the studio path without launching a browser in a unit test; manual process printed the URL | Loopback HTTP requests timed out even when the server was started in the same Python process. `Test-NetConnection` also failed to reach `127.0.0.1`; this session cannot isolate application behavior from local network restrictions. |

No live provider account, physical microphone or speaker was used. The above test durations are not conversational response times.

## Voice, lip sync, animation, visuals and performance

- **Voice quality:** no new audio capture or listening evaluation. Windows voice, Kokoro and other configured providers remain available, but a premium original anime voice is unverified. No voice comparison or pronunciation sample was recorded.
- **Lip sync:** no timestamp error or audiovisual offset was measured. Existing viseme tests do not establish phoneme accuracy. The requested waveform and phoneme timeline studio is not implemented by this pass.
- **Animation:** no new motion benchmark or visual proof. The existing procedural system and authored clip tests run; gesture meaning and physical smoothness on the actual VRM still require observation.
- **Screenshots:** no new 4.2 screenshots. Earlier pre-fix app captures are linked in [ELYSIUM_VERIFICATION_REPORT.md](ELYSIUM_VERIFICATION_REPORT.md). A previous mobile CSS repair still awaits a reliable post-change capture.
- **Performance:** the diagnostics command saw 4.5 GiB available RAM; no application RAM/CPU/GPU, FPS, speech latency, or long-session figure was obtained. No optimization claim is made.

## Remaining work and dependencies

The following are partial or unverified: full-duplex conversation and interruption on real audio hardware; expressive original voice; accurate timed visemes; facial micro-expressions supported by actual morphs; eye and gesture quality; user-controlled interactions; a connected Humanization Studio; long conversational evaluation; and integrated-graphics optimization. Some requested effects need compatible VRM morphs, rig controls, licensed authored motion/voice assets, or provider credentials. Camera, screen and microphone features must remain explicit opt-ins.

Next: restore reliable local viewer HTTP/browser verification, confirm the earlier mobile layout change, then test a synchronized response through speech, face and motion on the target laptop. Use recorded, consented and non-sensitive evaluation samples to measure latency and lip-sync offset. Continue one acceptance gate at a time rather than marking the 4.2 design ambitions as achieved.
