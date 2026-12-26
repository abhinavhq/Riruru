# Stable Edition release gate

**Status: BLOCKED.** No Stable Edition package was built or published.

Run `.\.venv\Scripts\python.exe tools\stable_gate.py` from the project root. It checks tracked creative assets with the existing fail-closed release preflight and validates every result in the saved `.riruru/alpha-acceptance.json` checklist rather than trusting its summary totals. The gate exits nonzero if either prerequisite is missing, failed, skipped or inconsistent. Passing these two checks would still require independent security, clean-install, live voice, target hardware and update/rollback reviews before a stable release claim.

Actual local result: `knownPrerequisitesPassed: false`. Asset preflight blocks `client/studio/assets/ginkgo-barrette.glb` because embedded metadata does not clear redistribution. The physical checklist file is missing. No rights, physical result or clean installation has been inferred from source code.

This batch added the gate and two tests for missing or forged physical results. **146 Python tests**, **21 studio JavaScript tests**, and the frontend build passed. The gate itself exited **1 as intended**. The earlier RC1 headless Edge viewer check passed twice, but used software rendering and synthetic activity events; that does not satisfy physical voice or Intel GPU acceptance.

Next: resolve the asset's redistribution status or replace it with a verified original asset, then run the physical checklist on the target laptop. Review the remaining security and installation gates before preparing a local stable build. See [RC1 verification](RC1_VERIFICATION_REPORT.md) and [next task](NEXT_TASK.md).

## Serenity follow-up

Saving a physical acceptance report now writes complete JSON to a temporary file in the destination directory, flushes it, and atomically replaces the prior report. A regression test simulates replacement failure and verifies the previous report remains intact and no temporary file remains. The local suite passed **147 Python tests**, **21 studio JavaScript tests**, and the frontend build. The stable gate still exits 1: asset redistribution is unresolved and no physical acceptance report exists. This data-integrity improvement does not establish Serenity conversation or voice quality.
