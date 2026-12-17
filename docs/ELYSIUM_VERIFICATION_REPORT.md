# Elysium functional verification — 16 December 2026

Riruru 4.2 follow-up: see [HUMANIZATION_REPORT.md](HUMANIZATION_REPORT.md). The current local regression count is 107 Python and 11 Node tests; the 104/11 results below are the earlier audit snapshot. The live studio HTTP path timed out in the follow-up, so the visual gate remains open.

## Scope and result

The Project Elysium directive spans ten phases and hundreds of individual requirements. This pass inspected the repository inventory, runtime and studio paths, the 12 deliverable groups in [FEATURE_COVERAGE_MATRIX.md](FEATURE_COVERAGE_MATRIX.md), ran the available local suites, and exercised the actual VRM viewer in headless Edge. It does **not** establish that the full roadmap is complete. No group passes its end-to-end acceptance gate on the user's physical laptop with real audio and configured services. Thus verified completion is **0/12 groups (0%)**; this is a strict end-to-end measure, not a measure of code written. The 12 groups are an audit unit, not a count of every bullet in the source roadmap.

| Classification | Groups | Evidence / limitation |
|---|---:|---|
| Fully implemented and verified end to end | 0 | None pass hardware, service and acceptance checks together. |
| Implemented but untested in target conditions | 0 | Covered under partial groups to avoid counting them as complete. |
| Partially implemented | 11 | F01–F10 and F12, excluding F11; code and passing local tests cover subsets only. |
| Broken at time of inspection | 1 | F07 mobile classic editor overlapped the avatar. A CSS repair is present but post-change real-viewer inspection has not yet passed. This group is also partial. |
| Placeholder or not implemented | 1 | F11 cross-device/XR/multiple-character acceptance is absent; some UI and backend scaffolding exist. |
| Blocked by external dependency | 6 | F03, F05, F07, F08, F11, F12 need provider/model, licensed assets, target devices, or local model/packaging checks. These overlap partial/not implemented groups. |

The counts above are overlapping evidence categories; only the first two rows define verified completion. The roadmap contains many requirements more granular than these groups, so an individual-feature completion percentage would be misleading until each is itemized and accepted.

## Repairs and observations

- Fixed `riko.memory.context`: it previously returned up to six recent facts even with no topic match. Unrelated personal facts could therefore enter the language-model prompt. It now includes only matching facts, with optional semantic recall still controlled by its setting. A regression confirms unrelated watch data is excluded from a weather question and direct recall still works.
- The real classic viewer rendered the local composite VRM in headless Edge with 80 parts and no observed JavaScript exception on the successful run. The mobile capture at 442×760 exposed a vertical category rail and editor obscuring the avatar. Mobile CSS now uses a horizontal category strip and a bottom editing sheet, but a post-change real render has **not** been confirmed because the subsequent Edge/CDP session stalled on a blank page.
- The existing voice and viseme tests exercise data and synthetic paths. They do not prove natural voice, accurate phoneme alignment, facial quality, or speaker playback. The current system must not be described as human-realistic or fully synchronized.

## Tests and measurements

| Test | Result | What it proves |
|---|---|---|
| Python `unittest discover -s tests -q` | 104 passed, 10.331 s | Local regression suite; many external actions mocked. |
| Node studio suite | 11 passed, 6.400 s | Catalog, export/reimport, motion and capture-unit behavior. |
| Headless Edge studio smoke | Passed in earlier run at mobile and desktop sizes | Synthetic bridge, not the live avatar or native window. |
| Real viewer, headless Edge/SwiftShader | One successful pre-fix run; local composite VRM loaded; 80 parts | Actual app and model, but software rendering. Its measured 2 mobile and 8 desktop frames per 1.5 s are *not* laptop GPU FPS benchmarks. |
| Post-fix real viewer | Inconclusive: browser target stayed blank while HTTP returned 200 | Mobile layout repair still needs visual confirmation. |
| `main.py --doctor --doctor-audio` | Local checks passed; 8 input and 8 output devices enumerated | Device discovery only; no microphone recording or playback. |
| `tools/verify_companion_browser.py` | Not run: Python Playwright unavailable in environment | Live SAPI/bridge path remains unverified. |
| `node --check client/orchid-workspace.js`; `git diff --check` | Passed | Syntax and patch formatting only. |

The 10.331 s and 6.400 s values are suite durations, not response latency. No defensible measurements of production startup time, RAM, CPU, integrated GPU, speech latency, AI latency, asset loading, long-session stability or battery impact were obtained. The headless SwiftShader frame counts are not usable as an Intel graphics performance result. Expensive optional systems require a measured load/unload test on the target machine.

## Interface evidence and design work

Local captures from the successful pre-fix app run: [mobile screenshot](../.riruru/verification/mobile-real-viewer.png) and [desktop screenshot](../.riruru/verification/desktop-real-viewer.png). These are ignored local artifacts, not bundled Git assets. The mobile screenshot showed the main usability defect. The desktop screenshot showed the avatar at full body and a dense classic editor. Typography, control labels, focus order, color contrast, keyboard navigation, material lighting and animation smoothness still need a repeatable live inspection. One mobile layout iteration was made. The requested three design iterations per major interface were **not** completed or claimed.

## Security and privacy

The memory retrieval bug above was a privacy and grounding issue: a fact saved for one topic could be sent to the chosen model for an unrelated question. The new keyword filter reduces this exposure; it does not replace a complete privacy review. Existing command and browser tests use mocks for several side effects. No dependency vulnerability scan, external penetration test, live browser permission review, or full endpoint authorization audit was completed in this pass. Local model and remote provider paths must be evaluated separately, particularly for what data each receives.

## Remaining dependencies and next work

1. Build a reliable real viewer browser harness, inspect the repaired mobile screen, and test actual controls with the local VRM. Then perform the remaining design iterations with screenshots.
2. Verify Windows native WebView2 behavior, microphone and speaker capture/playback, camera permission gating, and 30-minute stability on the Samsung laptop.
3. Measure startup, idle/speaking RAM and CPU, GPU frame time, loading and end-to-end voice latency on integrated graphics. Tune assets and optional service loading from those measurements.
4. Verify live providers only with configured credentials and consent, including cancellation, errors and rate limits. Evaluate memory retrieval relevance and personality using real conversation transcripts that contain no secrets.
5. Obtain licensed fitted wardrobe meshes and authored motion clips; validate deformation, export and reimport on the target avatar. See [ASSET_REQUIREMENTS.md](ASSET_REQUIREMENTS.md).
6. Expand the matrix from 12 deliverable groups into every individual roadmap requirement with a direct acceptance test and evidence. Continue phase gates in order.

No remote push or release was performed in this audit.
