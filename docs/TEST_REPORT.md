# Elysium Phase 1 test report

Date: 16 December 2026. Worktree was clean before Phase 1 changes. Pre-change baseline:

| Command | Result |
|---|---|
| `.\.venv\Scripts\python.exe -m unittest discover -s tests -q` | 99 tests passed |
| `node --test client/studio/tests/*.test.mjs` | 11 tests passed |
| `node client/studio/tests/browser-smoke.mjs` | Passed at 442×760 and 1280×820 in headless Edge |

After adding diagnostics, `tests.test_doctor` passed four checks: default no-device/no-service behavior, corrupt VRM and database reporting, private report path confinement, and SQLite read-only integrity check. The complete Python suite passed 103 tests (unittest reported 10.139 s), the studio JS suite passed 11 tests, and the headless Edge smoke test passed at both viewports. Python compilation and `git diff --check` passed. A real `main.py --doctor` run passed dependencies, config, VRM, database and memory; the opt-in audio check listed devices without capture. An ignored local JSON diagnostic report was generated successfully.

No physical microphone/camera capture, speaker playback, native desktop interaction, live cloud provider, live Ollama or sustained FPS test was run. These remain explicit acceptance gaps.
