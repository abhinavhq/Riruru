# Elysium progress

Updated: 16 December 2026. Active phase: **1 — Foundation and stability**. Phase 1 has not passed its gate.

The [Riruru 5.0 Phase A audit](SINGULARITY_REPORT.md) reviewed these earlier claims against source and reran local regressions (108 Python, 14 Node). It did not close the live voice, viewer, hardware or production gates.

## Riruru 4.5 optimization update

[OPTIMIZATION_REPORT.md](OPTIMIZATION_REPORT.md) records a Phase A startup baseline and a measured read-only doctor improvement: median 3.560 s / 94.4 MiB sampled process-tree RSS before, 0.803 s / 44.4 MiB after (three runs each). Core voice, avatar, GPU and long-session metrics remain unmeasured. Local regressions pass 107 Python and 14 Node tests. The production gate remains open; see [PRODUCTION_READINESS_REPORT.md](PRODUCTION_READINESS_REPORT.md).

## Riruru 4.4 Immersion update

[IMMERSION_REPORT.md](IMMERSION_REPORT.md) records a partial Phase A world engine: validated static room GLB import, replacement, disposal and controls in both studio paths. Three focused world tests pass; full local suites pass 107 Python and 14 Node tests. No bundled room, interactive object, furniture, activity or pet exists yet. Browser rendering and target hardware measurements remain unverified, so the Phase A gate and the wider Elysium Phase 1 gate stay open.

## Riruru 4.3 visual update

The [Aesthetica report](AESTHETICA_REPORT.md) records actual tagged asset counts, restricted composite licensing, available pre-change screenshots and two Orchid editor performance refinements. Current local suites pass 107 Python and 11 Node tests. A post-change live viewer screenshot and target GPU benchmark remain unavailable, so no visual or performance acceptance gate is closed.

## Riruru 4.2 humanization update

The [humanization report](HUMANIZATION_REPORT.md) records behavior, memory-prompt and no-browser studio fixes plus the remaining 4.2 gaps. The latest local suites pass 107 Python and 11 Node tests. The studio command started but loopback requests timed out in this session, so live render, audio and gesture quality are not verified. Phase 1 remains open.

## Current audit update

The [functional verification report](ELYSIUM_VERIFICATION_REPORT.md) records this pass. Local regressions now pass 104 Python and 11 JavaScript tests. Memory context no longer injects unrelated saved facts. A live local VRM viewer capture exposed a mobile editor overlap; CSS was adjusted, but the post-change real-viewer check stalled in Edge and remains unverified. Strict end-to-end completion is 0 of 12 tracked deliverable groups; this is not a claim that no functionality exists. Native laptop, live services, natural voice, and performance gates remain open.

## Completed in this work session

- Audited the existing Python runtime, VRM/studio structure, privacy path, offline AI mode, tests, configuration, project docs and restricted composite asset handling. See [ARCHITECTURE.md](ARCHITECTURE.md) and the earlier [Riruru 3.0 tracker](riruru-3-roadmap.md).
- Recorded the pre-change baseline: 99 Python tests passed, 11 studio JavaScript tests passed, and the headless Edge studio smoke test passed at 442×760 and 1280×820.
- Added `main.py --doctor`, optional `--doctor-audio`, `--doctor-services` and `--doctor-report PATH`. Default diagnostics do not enumerate devices, contact Ollama or write a report.
- The diagnostic checks installed modules, configuration, selected/bundled VRM container and humanoid references, SQLite integrity, and available RAM. Audio checks list devices without recording. Model checks contact only the local configured Ollama service when requested.
- The first real local run passed dependencies, config, VRM, SQLite and memory checks. The opt-in device run listed 8 input and 8 output devices; actual recording and playback were not tested. Graphics and Ollama were not checked.
- Post-change regressions passed: 103 Python tests, 11 studio JavaScript tests, and the headless Edge smoke test at both viewports. `py_compile` and `git diff --check` passed. A JSON report was generated under the ignored `.riruru/diagnostics/` folder.

## Current gate

Open. The native desktop window, real microphone capture, actual speaker output, provider accounts, long-running stability, graphics frame rate, recovery and database migration paths need separate verification. The exact next task is [NEXT_TASK.md](NEXT_TASK.md).
