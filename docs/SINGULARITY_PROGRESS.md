# Riruru 5.0 progress

19 December 2026, new 12.0 brief: added a bounded reliability repair to `riko/tasks.py`. A handler exception in an approved plan now stops at that step, reports prior step count and exception class, and avoids leaking the private exception message; later steps do not run. Focused 32 feature tests and full 124 Python tests passed. This is not durable workflow execution, multi-agent coordination or a 12.0 release. The older 5.0 notes below are historical.

Updated 17 December 2026. **Phase A remains open.** The repeated 5.0 brief is identical to the earlier one. The required README, progress, coverage, humanization, visual, immersion, optimization, readiness and limitation reports were reviewed against relevant source. No Phase B–L completion is claimed.

Follow-up privacy repair: saved personality profiles in `character_profiles` are now counted in the local-data panel and have a separate erase action. A regression verifies the profile records are removed while factual memories remain. The local suites now pass **113 Python tests** and **14 Node tests**; `client/companion.js` syntax check passed. This is a stored-data control fix, not an adaptive-learning engine.

Current local verification: 108 Python tests passed in 11.273 s and 14 Node tests passed in 5.834 s when run concurrently; `main.py --doctor` passed five read-only checks and left audio, Ollama and graphics unchecked. These are software regressions, not native-window or real-device acceptance. The README's obsolete 90/103 test claims and Crimson Noir image were removed to keep the current status and character identity accurate.

The composite Crimson Orchid VRM remains local-only due to redistribution limits. No new AI learning, agent, capture, remote access or cloud path was enabled during this phase. No Git checkpoint or push was created.
