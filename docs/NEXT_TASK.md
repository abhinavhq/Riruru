# Exact next Elysium task

Continue **Phase 1**, not Phase 2. Add an explicit safe startup mode that disables optional plugins, proactive background watchers and network-backed extras while preserving local avatar viewing. Define its flags and test them against startup and shutdown. Then add database schema/backup compatibility tests, including an old database fixture, before making migration changes.

Current state: `--doctor` and four focused tests were added in this session. Baseline was 99 Python tests, 11 studio JS tests, and a two-viewport headless Edge smoke pass before changes. Post-change results were 103 Python tests, 11 studio JS tests and the same browser smoke check, all passing. Run the complete suite again after the safe-mode implementation. The 4.0 brief explicitly requires authorization before remote publication.

External verification still needed: native WebView2 behavior, physical microphone recording/speaker playback, actual Ollama model, graphics frame rate and restricted asset permissions on the target machine. The default doctor does not access audio hardware or network.
