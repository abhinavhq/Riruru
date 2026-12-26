# Local project checkpoint slice

Commands in voice or typed chat:

1. `Create project Riruru`
2. `Add project task Check readme to Riruru`
3. `Set project task 1 operation inspect project file README.md`
4. `Run project task 1`
5. `Show project task 1` or `Project report Riruru`

After an interrupted or failed run, use `Resume project task 1`. The task IDs come from the actual creation response. `List projects` and `Show project Riruru` show the local records.

The SQLite tables are created in the existing local memory database. A run commits `running` before inspecting the file, then commits `done` or `failed` with a result. The result contains path, byte count and SHA-256. The inspector rejects hidden paths, paths outside the checkout, unsupported file types and files larger than 2 MB. It does not send project content to a provider. A different session may explicitly resume an interrupted read-only task. The privacy panel's project erase action removes both tables' records.

Each running checkpoint also stores its process ID and process creation time. Resume refuses an active owner and uses a conditional claim when the prior process has ended. Legacy rows without an owner PID remain resumable. This protects the present read-only operation from duplicate active claims; longer or side-effecting operations would still need heartbeat, cancellation and result reconciliation.

This is a bounded vertical slice. It does not execute shell commands, write files, perform long-running background work, or automatically resume on startup. A regression test resumes from a separate Python process after an injected interruption; a physical Windows restart and voice recognition were not verified.
