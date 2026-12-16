# Elysium acceptance criteria

## Phase 1 gate

- All existing Python, JavaScript, browser smoke, avatar export and privacy regressions pass on a clean checkout.
- `--doctor` reports broken configuration, missing/corrupt VRM, corrupt SQLite and missing dependencies without changing user data.
- Audio enumeration happens only with `--doctor-audio`; no recording or camera permission is requested by diagnostics.
- The native desktop window opens/closes cleanly on the target laptop, real microphone input and speaker output work, and the viewer reflects the actual avatar state.
- Remaining Riruru 3.0 features are classified with evidence and assigned to later Elysium phases or a precise external blocker.
- Configuration and database upgrade/recovery behavior have regression coverage; startup failures give a usable fix.

Current result: the automated and first diagnostic criteria pass; device, recovery and migration criteria remain open. Later phase gates are in the user's 4.0 brief and will be broken into testable feature cases before implementation. A capability is marked **Verified** only after its applicable real output or device behavior has been observed.
