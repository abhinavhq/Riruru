# Elysium progress

Updated: 16 December 2026. Active phase: **1 — Foundation and stability**. Phase 1 has not passed its gate.

## Completed in this work session

- Audited the existing Python runtime, VRM/studio structure, privacy path, offline AI mode, tests, configuration, project docs and restricted composite asset handling. See [ARCHITECTURE.md](ARCHITECTURE.md) and the earlier [Riruru 3.0 tracker](riruru-3-roadmap.md).
- Recorded the pre-change baseline: 99 Python tests passed, 11 studio JavaScript tests passed, and the headless Edge studio smoke test passed at 442×760 and 1280×820.
- Added `main.py --doctor`, optional `--doctor-audio`, `--doctor-services` and `--doctor-report PATH`. Default diagnostics do not enumerate devices, contact Ollama or write a report.
- The diagnostic checks installed modules, configuration, selected/bundled VRM container and humanoid references, SQLite integrity, and available RAM. Audio checks list devices without recording. Model checks contact only the local configured Ollama service when requested.
- The first real local run passed dependencies, config, VRM, SQLite and memory checks. The opt-in device run listed 8 input and 8 output devices; actual recording and playback were not tested. Graphics and Ollama were not checked.
- Post-change regressions passed: 103 Python tests, 11 studio JavaScript tests, and the headless Edge smoke test at both viewports. `py_compile` and `git diff --check` passed. A JSON report was generated under the ignored `.riruru/diagnostics/` folder.

## Current gate

Open. The native desktop window, real microphone capture, actual speaker output, provider accounts, long-running stability, graphics frame rate, recovery and database migration paths need separate verification. The exact next task is [NEXT_TASK.md](NEXT_TASK.md).
