# Elysium Phase 1 test report

4.5 avatar streaming follow-up: 108 Python tests passed in 7.285 s. The new HTTP regression verifies exact model bytes and content length; a final focused run passed after error handling was refined. This does not measure live RAM savings.

4.5 optimization follow-up: 107 Python tests passed in 8.025 s and 14 Node tests passed in 4.908 s after deferring unused imports for `main.py --doctor`. The doctor command and Python compilation passed. No browser, live voice or hardware acceptance was established. See [OPTIMIZATION_REPORT.md](OPTIMIZATION_REPORT.md).

Riruru 4.4 Phase A follow-up: 107 Python tests passed in 6.961 s, 14 Node tests passed in 3.805 s, and the modern studio TypeScript/build step completed. The three new world tests use real GLB metadata and simulated scene parse/disposal; there is no browser render or laptop graphics verification. See [IMMERSION_REPORT.md](IMMERSION_REPORT.md).

Riruru 4.2 follow-up: 107 Python tests passed in 6.433 s and 11 Node tests passed in 3.668 s. The focused behavior/companion tests passed 26/26. `main.py --studio --no-browser` now skips browser launch, but loopback HTTP requests timed out; no live UI acceptance was obtained. See [HUMANIZATION_REPORT.md](HUMANIZATION_REPORT.md).

Date: 16 December 2026. Worktree was clean before Phase 1 changes. Pre-change baseline:

| Command | Result |
|---|---|
| `.\.venv\Scripts\python.exe -m unittest discover -s tests -q` | 99 tests passed |
| `node --test client/studio/tests/*.test.mjs` | 11 tests passed |
| `node client/studio/tests/browser-smoke.mjs` | Passed at 442×760 and 1280×820 in headless Edge |

After adding diagnostics, `tests.test_doctor` passed four checks: default no-device/no-service behavior, corrupt VRM and database reporting, private report path confinement, and SQLite read-only integrity check. The complete Python suite passed 103 tests (unittest reported 10.139 s), the studio JS suite passed 11 tests, and the headless Edge smoke test passed at both viewports. Python compilation and `git diff --check` passed. A real `main.py --doctor` run passed dependencies, config, VRM, database and memory; the opt-in audio check listed devices without capture. An ignored local JSON diagnostic report was generated successfully.

No physical microphone/camera capture, speaker playback, native desktop interaction, live cloud provider, live Ollama or sustained FPS test was run. These remain explicit acceptance gaps.

Audit update: the full Python suite passed 104 tests in 10.331 s after adding an unrelated-memory regression, and all 11 Node tests passed in 6.400 s. `node --check client/orchid-workspace.js` and `git diff --check` passed. A pre-fix real viewer screenshot identified a mobile overlap. The post-fix Edge/CDP run failed at navigation timeout while the local server returned HTTP 200, so the visual fix is pending verification. Python Playwright is not installed, so the separate companion browser script was not run. Details: [ELYSIUM_VERIFICATION_REPORT.md](ELYSIUM_VERIFICATION_REPORT.md).
