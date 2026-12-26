# Chronos Infinity progress

The first pasted Chronos Infinity brief ended partway through section 6.6. The second copy includes the full 32-part brief and its required first batch. This report records verified work in the current checkout; it is not a completion claim for the brief.

## Implemented in this slice

- Existing SQLite reminder rows migrate to explicit `run_once` semantics without losing pending reminders.
- Voice commands can add `skip if missed` or `expire if missed` to a relative reminder. Those policies discard an alert when it is more than five minutes late. Ordinary reminders still run once after a restart.
- The in-app loop and Windows scheduled task entry point use the same atomic claim and missed-run rule, so concurrent delivery cannot alert twice from the same row.
- Focused tests cover migration, on-time and missed claims, and the Windows task entry point. The full Python suite passed: 150 tests. The existing studio JavaScript suite passed: 24 tests (no frontend code changed in this slice).

## Still open

- The wider intelligence kernel, temporal knowledge graph, project workspaces, durable agent runtime, scheduling policies beyond reminders, and notification UI in the brief are not implemented by this slice. Existing modules require feature-by-feature audit before any completion claim.
- The `skip` and `expire` command choices currently have the same five-minute cutoff; richer policies need a defined user experience.
- Windows Task Scheduler behavior, physical notifications, voice recognition, and sleep/wake timing were not tested on hardware. A powered-off computer cannot execute a local reminder; Windows may run a native task after startup when that option is enabled.
- Existing release blockers remain: unknown tracked barrette redistribution rights, missing physical Alpha acceptance, and unverified live viewer/audio behavior. See `STABLE_RELEASE_GATE.md` and `NEXT_TASK.md`.

## First full-brief batch: local project checkpoints

- Added local `projects` and `project_tasks` SQLite tables through the existing memory database. No cloud service or new credential is required.
- Explicit commands now create a project, add a task, attach a bounded read-only `inspect project file` operation, run it, resume an interrupted or failed checkpoint, and show a saved report. Inspection is limited to visible text files within the checkout and records byte length and SHA-256, not the file contents.
- The project command handler is connected to the existing conversation and approved-plan routes. A run writes its `running` checkpoint before file inspection and its result afterward. A new session can explicitly resume a stale `running` task. Completed tasks cannot run again through that command.
- Privacy status includes project record counts, and the companion privacy panel can erase project workspaces. Erasure deletes tasks before their parent projects.
- Regression tests simulate a crash between the two checkpoints, then spawn a separate Python process that recovers and reports the result from the saved database. They also verify hidden and outside paths are rejected, routing works, and privacy erasure works. **153 Python tests pass**, **24 studio JavaScript tests pass**, `node --check client/companion.js` passes, and `main.py --doctor --doctor-viewer` passes.
- `main.py --studio --no-browser` printed a private viewer URL. Requests from separate tool command sessions timed out, but an independent child process spawned in the same command session reached the private page and `/api/state` with HTTP 200 using the required session cookie. The existing `tests/test_viewer_process.py` also passes this process-boundary case. This points to command-session isolation in this environment, not a confirmed Riruru HTTP defect. The studio process was stopped after probing. No screenshot, physical voice result, graphics measurement or external-provider result was produced in this batch.

### Limits and next defect

The project executor supports only read-only file inspection. It is not a general autonomous agent or a complete project manager. Process ownership is checked in the continuation below; long-running side-effecting operations still require a broader execution protocol. The highest-priority release blockers are the tracked asset's unknown rights and missing physical acceptance. Release gates in `STABLE_RELEASE_GATE.md` remain blocked.

## Continuation: live viewer and checkpoint ownership

- The full Chronos attachment was pasted again unchanged (SHA-256 matched the preceding full copy). No new feature list was introduced.
- Launched `main.py --studio --no-browser` as a loopback-only process outside the command sandbox. The visible in-app browser loaded `Riruru · Character Studio` at 1280×720. The configured VRM rendered in the canvas; the Wardrobe panel switched from the gothic outfit to the formal dress and back; Walk visibly changed the leg pose; 360° rotation toggled in the UI. Browser error and warning logs were empty. The test tab and studio process were closed. The earlier in-app browser attempt against a sandboxed process timed out, confirming an execution-isolation limit in that configuration.
- Clicking `Greet Riruru` caused no visible error, but computer audio recording was unavailable in this model. Audible output and mouth synchronization were **not verified**. The screenshots were inspected in the browser tool but not saved as a standalone file. No physical microphone, native desktop window or Intel GPU measurement was performed.
- Project task checkpoints now record the owning PID and process creation time. A different session is refused while the owner process is still alive; a terminated owner can be resumed explicitly. Existing project task rows migrate with default identity fields. A compare-and-swap update prevents two resumptions from claiming the same stale checkpoint. Tests cover a live owner, a terminated child process, restart recovery, path restrictions and privacy erasure.
- Latest results: **155 Python tests passed**, **24 studio JavaScript tests passed**. `tools/stable_gate.py` exited **1 as intended**: `ginkgo-barrette.glb` redistribution is uncleared, and the physical acceptance report is missing.
