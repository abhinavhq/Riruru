# Riruru 3.0 implementation tracker

Last reviewed: 16 December 2026. Source: the user-provided 33-section Riruru 3.0 brief. This tracker records actual code and tests, not design ambitions. The existing Crimson Orchid VRM remains local because donor assets restrict redistribution.

## Baseline and priorities

- Baseline: 90 Python tests and 11 JavaScript studio tests passed before 3.0 changes on 15 December 2026. The earlier headless Edge acceptance covered the configured VRM, Windows speech and mouth movement, wardrobe changes, exports, privacy defaults and desktop layout. Physical microphone, camera, XR hardware, provider accounts and sustained laptop frame rates remain unverified.
- Preserve existing voice, VRM, customization, memory and desktop commands. Do not enable camera, screen capture, proactive monitoring or transcript storage automatically.
- Prioritize user-controlled privacy and reliable startup, then state coordination and measured performance. Asset-rich, mobile and hardware-dependent work needs separate licensed assets or devices.

| Phase | Current coverage | Next acceptance gate |
|---|---|---|
| 0. Audit and foundation | In progress: baseline, this tracker and regression suites. Existing reports under `docs/` cover voice, cognition, behavior, avatar and privacy. | Run targeted browser checks; record hardware limits without invented numbers. |
| 1. Cognition and model routing | Partial: approved SQLite memory, optional semantic recall, structured cognitive responses, personality, simulated mood, Gemini/Groq/Cerebras/Ollama routing. Optional offline AI route now forces Ollama/local ASR/local voice and checks model availability at startup. | Unify task/status state, validate memory migrations and retrieval, then test a live local model on the target laptop. |
| 2. Voice and behavior | Partial: selectable Windows/Kokoro/cloud voices, timed Windows/Kokoro visemes, audio fallback, facial behavior, interruption. | Verify provider voice output and alignment with actual audio; add only supported animations. |
| 3. Avatar and customization | Partial: 3D VRM runtime, Orchid fitting/import/export, actual outfit/hair/iris switches. | Acquire licensed, rig-compatible assets; verify every garment/hairstyle and export. No claim of 50 hairs or 100 outfits yet. |
| 4. Premium experience | Partial: character studio, desktop window, imported static rooms and screenshot capture. | Build interactive room assets and a desktop behavior test on the user's laptop. |
| 5. Agent and vision | Partial: bounded command plans now require explicit approval of generated steps, log each step's outcome in session state, and support cancellation. Browser and Windows commands, optional local vision and consented capture remain. | Add durable per-action permission records, failure recovery and scoped automation before broader computer control. |
| 6. Productivity and entertainment | Partial: notes, reminders, file reading, developer chat, media controls. | Add individual tools with real workflows and tests. Song creation/singing remains excluded by the user's prior explicit removal request. |
| 7. Mobile, XR and ecosystem | Partial: phone dashboard, WebXR entry, local plugins. | Requires Android build, XR devices and a permission-safe plugin package format. |
| 8. Production readiness | Partial: unit and browser tests, privacy erase controls, local docs. | Add CI, installation packaging, backup/migration tests and hardware measurements. |

## Coverage by brief section

| Sections | Classification | Evidence or blocker |
|---|---|---|
| 3–4 Emotions and cognition | Partial | `riko/behavior.py`, `riko/cognitive.py`, behavior and cognitive studios. No validated psychological inference, automatic knowledge graph or chain-of-thought exposure. |
| 5–6 Voice and lip sync | Partial | `riko/tts.py`, `riko/visemes.py`, `riko/voice_kokoro.py`, `client/studio/speech.js`. Five VRM visemes and provider timing where available; no fully authored tongue/teeth consonants. |
| 7–9 Avatar, hair and wardrobe | Awaiting assets | Real Orchid model and imports exist. 50 hairstyles and 100 distinct fitted garments need licensed meshes, textures, rig fitting and visual checks. Recolors do not count. |
| 10–11 Motion and personality | Partial | Procedural motions, gesture scheduling, personality traits/profiles. No full-body IK, FBX/BVH retargeting or motion editor. |
| 12–13 Worlds and desktop | Partial | Static room GLB import and transparent pywebview avatar. No interactive furniture, monitor walking or tray integration. |
| 14–16 Agent, vision and models | Partial | Bounded command plans, local Ollama vision, consent leases and model fallbacks. No arbitrary computer agent or model cost dashboard. |
| 17–20 UI, entertainment, study and developer | Partial | Existing studio, media commands, notes/files and general chat. Dedicated centers, tutoring tools and content workflows are not yet implemented. |
| 21–24 Mobile, XR, routines and content | Partial / awaiting hardware | Phone dashboard, reminders, XR entry and screenshot exist. Android app, device XR interaction and video/content tooling require separate implementation and testing. |
| 25–29 Privacy, performance, plugins, engineering, sync | Partial | Transcript opt-in, local data erase, adaptive Lite rendering, plugin loading and shared runtime state. Remaining controls are tracked in phases 1, 5 and 8. |

## Current development slice

1. Implemented `--offline-ai`, forcing local Ollama chat, Faster-Whisper and Windows or Kokoro voice. Ollama service/model availability is checked before runtime startup. Explicitly requested web tools and configured plugins can still use the network.
2. Cloud AI voice previews/settings and voice design are rejected during that mode. The Privacy panel shows the active AI route.
3. Verified with 99 Python tests (including seven offline-route tests and plan approval checks) and 11 JavaScript studio tests on 16 December 2026. Python compilation, JavaScript syntax and `git diff --check` passed. Cloud boundaries were tested with mocks; no live Ollama, physical microphone, provider accounts or browser acceptance was exercised in this slice.
4. Generated multi-step plans now show their commands in the terminal and companion, wait up to five minutes for `approve plan`, and accept `cancel plan`. Direct commands still run when requested; the plan approval applies to model-generated steps.

## Release gate

Do not call Riruru 3.0 complete until each requested screen and capability has actual assets or services, user-visible controls, regression tests, visual checks and hardware/provider verification where applicable. Keep this tracker updated on each implementation pass.
