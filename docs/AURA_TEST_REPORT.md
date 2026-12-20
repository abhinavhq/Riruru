# Aura Phase 1 test report

2026-12-19 local results:

| Check | Result |
|---|---|
| Python `unittest discover -s tests` | 122 passed |
| Node studio tests | 20 passed |
| Studio TypeScript/build | Passed |
| Real configured VRM in headless Edge | Passed: render, wardrobe swap, card export/invalid import/valid import/undo/reload, media pause/resume |
| Studio synthetic browser UI | Failed in this run: Edge DevTools stopped responding to `Page.navigate` (an earlier attempt timed out on `Emulation.setDeviceMetricsOverride`); the test now exits with a bounded error instead of hanging |
| Read-only doctor | Dependencies, config, avatar references, database passed; audio/services/graphics not checked |
| Release preflight | Correctly failed: `client/studio/assets/ginkgo-barrette.glb` rights unknown |

The headless viewer uses a real configured VRM, but no physical microphone, speaker, native desktop window, Intel GPU, or live external provider was tested. Its screenshot is `.riruru/perfection/real-viewer.png` in the local ignored runtime directory.

The synthetic UI check passed on the previous Horizon run but is not passing today. The headless real-avatar viewer uses a separate isolated Edge profile and did pass. Reproduce the synthetic failure with browser logs and a clean Edge process tree before treating this UI gate as stable.
