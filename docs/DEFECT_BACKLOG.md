# Observed defect backlog

| Priority | Defect | Evidence | Next verification |
|---|---|---|---|
| Environment diagnostic | Studio requests time out across separate sandbox sessions | Sandbox-to-browser timed out; the loopback-only process launched outside command isolation rendered visibly in the in-app browser. The process was stopped after testing. | Keep this distinction in diagnostics; no application socket defect is established. |
| P0 release | Tracked barrette redistribution rights unknown | `docs/ASSET_LICENSES.md`, `tools/stable_gate.py` | Verify rights or replace with proven original asset. |
| P0 release | Physical Alpha acceptance missing | `docs/STABLE_RELEASE_GATE.md` | Run physical voice, avatar, native window and performance checks on the Samsung laptop. |
| P1 | Project runtime lacks heartbeat and cancellation for long operations | PID plus process creation time now blocks resuming a live owner, and conditional claim blocks concurrent stale recovery. The only automatic operation remains read-only file inspection. | Design heartbeat, cancellation and reconciliation before adding side-effecting or long tasks. |
