# Elysium Phase 1 test report

## Dreamscape X local room persistence checkpoint

The world manager now skips parsing a cancelled file read and supports explicit save/restore/forget of one static room in browser storage. Six world module tests passed, including a new manager instance and cancelled restore. The full local run passed **149 Python tests**, **24 studio JavaScript tests**, and the frontend build. The real Edge viewer check timed out at `Page.navigate` before testing IndexedDB or rendering the room, so browser integration remains unverified. `tools/stable_gate.py` exited **1** because the barrette rights and physical acceptance gates remain open. See [Immersion report](IMMERSION_REPORT.md).

## Mirage X compact character layout

The compact classic editor hides its category bar while closed. One headless Edge workflow passed and a screenshot was inspected; see [Mirage report](MIRAGE_TEST_REPORT.md). Three later Edge navigation attempts timed out before reaching the avatar, including one temporary direct-URL experiment that was reverted. The full local run passed **149 Python tests**, **21 studio JavaScript tests**, and the frontend build. The stable gate still exits 1 on barrette redistribution and missing physical acceptance.

## Nexus Prime pairing fingerprint follow-up

The loopback HTTPS pairing test compared the fingerprint returned by the local phone server with a digest of its served TLS certificate. The PC terminal and private pairing panel now show that fingerprint. The complete local run passed **149 Python tests**, **21 studio JavaScript tests**, the frontend build and `node --check client/companion.js`. `tools/stable_gate.py` exited **1** because barrette rights and physical acceptance remain open. No physical phone certificate comparison was performed.

## Nexus Prime v1 retry integrity follow-up

The loopback HTTPS v1 test now resends an accepted ID with different chat text. The server returns HTTP 409 and does not queue the changed text, while an identical retry remains a duplicate. The full local run passed **149 Python tests**, **21 studio JavaScript tests**, and the frontend build. `tools/stable_gate.py` exited **1** because barrette rights and physical acceptance remain open. Replay protection remains bounded to the latest 256 IDs in one server launch; this is not a durable cross-device journal.

## Nexus Prime P0 phone command checkpoint

An opt-in loopback HTTPS regression confirmed cookie-paired phone commands reject missing or foreign origins and non-JSON content while a same-origin JSON command succeeds. Existing bearer-token v1 retry deduplication still passed. The complete local run passed **149 Python tests**, **21 studio JavaScript tests**, and the frontend build. `tools/stable_gate.py` exited **1** as intended because the barrette rights and physical acceptance gates remain open. No physical Android device, LAN certificate trust or native desktop interaction was verified.

## Apex P0 release inventory checkpoint

The release preflight regression confirmed a tracked symlink and linked parent directory cannot lead the inventory outside the checkout. The full local run passed **148 Python tests**, **21 studio JavaScript tests**, and the frontend build. `tools/stable_gate.py` still exited **1**: the tracked barrette GLB has no cleared redistribution signal and no physical Alpha acceptance report exists. The Blender construction script is present, but this session did not reproduce the tracked binary or establish rights to distribute it.

## Omniscience P0 playback checkpoint

The local HTTP playback regression verified that `/done` rejects missing and foreign origins without ending an active voice clip and accepts a same-origin completion. The complete local run passed **147 Python tests**, **21 studio JavaScript tests**, and the frontend build. `tools/stable_gate.py` exited **1** as designed: the barrette redistribution status remains unresolved and no physical acceptance report exists. No audible speaker, microphone or avatar lip-sync check was performed.

## Hyperion P0 port ownership follow-up

The cross-process test first showed a second Windows viewer could bind the studio's port despite the studio remaining alive. The viewer now disables socket reuse and sets exclusive address use on Windows. The same test verifies the former `/studio-session` shutdown route is denied, a second viewer startup fails with a clear error, and the original studio stays alive. The complete local run passed **147 Python tests**, **21 studio JavaScript tests**, and the frontend build. `tools/stable_gate.py` exited **1** as intended because barrette redistribution remains unresolved and the physical acceptance report is missing.

## Hyperion P0 security checkpoint

The real studio server now requires the private session for static model and studio files as well as API routes. A cross-process test confirmed unauthenticated static requests return HTTP 403 and a claimed session can load JavaScript. The full local run passed **147 Python tests**, **21 studio JavaScript tests**, and the frontend build. `tools/stable_gate.py` exited **1** as intended: the ginkgo barrette redistribution status is unknown and no physical acceptance report exists. No live browser rendering, native desktop or physical voice check was performed in this batch. See [security report](SECURITY_REPORT.md).

## Serenity data-integrity checkpoint

The Alpha physical acceptance report now uses an atomic same-directory replacement. A new test injected an `os.replace` failure and verified the previous report remained byte-for-byte intact and the temporary file was removed. The complete local run passed **147 Python tests**, **21 studio JavaScript tests**, and the frontend build. `tools/stable_gate.py` exited 1 as expected because barrette redistribution remains unknown and the physical report is missing. No live Serenity conversation or character-quality evaluation was performed in this batch.

## Stable Edition gate checkpoint

The new `tools/stable_gate.py` validated the existing asset inventory and the physical acceptance report format. Two tests verified that missing or forged report summaries cannot pass. The complete local run passed **146 Python tests**, **21 studio JavaScript tests**, and the frontend build. The gate exited 1 with `knownPrerequisitesPassed: false`: the tracked barrette GLB has unknown redistribution rights and the physical acceptance report is absent. Passing this gate would not replace independent security or installation review. See [Stable release gate](STABLE_RELEASE_GATE.md).

## RC1 checkpoint

The local cross-process viewer test passed after adding `Referrer-Policy: no-referrer` and `X-Content-Type-Options: nosniff` to its redirect, page and API responses. The full Python suite passed **144 tests**, studio JavaScript passed **21 tests**, and the frontend build passed. After one timeout, the real headless Edge viewer workflow passed twice consecutively and captured an inspected screenshot; it uses software rendering and synthetic activity events. Asset preflight reported `readyForPublicPackage: false` because the tracked barrette GLB has unknown redistribution rights. Physical audio, native desktop, clean-install, Intel GPU and soak gates remain unverified. See [RC1 verification](RC1_VERIFICATION_REPORT.md).

## Project Beta checkpoint

The per-run viewer session passed a real cross-process HTTP test: unauthenticated read and command requests received 403, an invalid launch token received 403, and a valid launch link allowed a private state read plus audio-claim POST. The full local run passed **144 Python tests**, **21 studio JavaScript tests**, and the studio build. The real Edge viewer check timed out at its appearance-card download and did not pass. No physical-device or target Intel GPU acceptance was completed.

## Project Alpha checkpoint

The guided physical acceptance command passed two unit tests: skipped checks are not reported as passes, private note text is excluded from JSON output, and report paths outside the project are rejected. CLI smoke runs exited cleanly on `q` and exported a complete 16-skip report with zero passes. The complete local run passed **144 Python tests**, **21 studio JavaScript tests**, and the studio build. No real microphone conversation, audible speaker playback, avatar lip-sync, or Intel GPU acceptance was performed in this batch.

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
