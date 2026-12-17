# Project Harmony — Phase A ecosystem audit

Date: 17 December 2026. **Partial audit, not a release candidate.** The repository has working local modules and regressions but does not yet meet Harmony's end-to-end acceptance gates. See [FINAL_FEATURE_COVERAGE.md](FINAL_FEATURE_COVERAGE.md) for evidence-based classifications and [UNIFIED_ARCHITECTURE.md](UNIFIED_ARCHITECTURE.md) for the actual state path.

## Concrete defect fixed

In `client/studio/speech.js`, `voice.play()` can be pending when the user interrupts. The old code could resume and report the clip as playing after `stop()`. The runtime now checks the interruption revision after `play()` resolves, pauses a stale clip, reports it failed and keeps polling. `stop()` also reports the current clip as failed so the Python playback waiter can release promptly. A new Node regression covers the pending-play ordering and confirms a later poll is scheduled. This is a logic repair; it does **not** establish measured audiovisual synchronization accuracy on speakers or the VRM.

## Verification and limits

| Check | Result | Scope limit |
|---|---|---|
| Python regression | 113 passed in 8.033 s | External devices/providers mostly mocked |
| Node studio regression | 15 passed in 2.096 s | Includes new delayed-play test, no browser audio device |
| Focused speech regression | 2 passed | Simulated `AudioContext`, fetch and media element |
| Screenshots and visual refinement | None this pass | No current real viewer observation |
| Speech, FPS, RAM, battery and long-session metrics | None this pass | Target hardware acceptance open |

No Sentinel source/report was located in this repository, so its requested contribution cannot be verified. The local Crimson Orchid composite remains restricted from redistribution. Earlier [production readiness](PRODUCTION_READINESS_REPORT.md) remains **not ready**. Phase A needs live viewer and device checks before broader redesign or a Riruru 6.0 release candidate.
