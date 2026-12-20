# Infinity progress

19 December 2026 update: fixed the classic/Orchid manual-pose handoff. A user-selected Idle, Walk, Sit, Dance or Bow motion now remains authoritative over repeated activity HUD updates. Selecting a new activity gives control back to the routine. Added a Character Director regression test; 21 Node tests, syntax checks and studio build passed. Configured-avatar browser, native desktop, physical voice and Intel GPU acceptance remain open: headless Edge times out on `Page.navigate`. The earlier 17-test result below is historical.

Updated 17 December 2026. Phase 0 inventory is partial; production release is blocked. Existing progress and release reports were reviewed. The working tree contained uncommitted Aether, Lumina, Synapse and Aurora changes; they were preserved.

**Concrete repair:** the synthetic studio browser smoke previously printed passing mobile/desktop UI assertions but hung during shutdown. Its Edge process-tree stop and temporary-profile cleanup are now bounded, and the standalone test exits explicitly while preserving assertion failures. The final rerun exited 0. Temporary profile removal exceeded three seconds in that rerun and was reported; this is still a cleanup limitation.

**Local verification:** 117 Python tests passed (7.932 s); 17 Node tests passed (1.844 s); studio TypeScript/build passed; synthetic browser smoke passed its assertions at 442×760 and 1280×820 and exited 0; syntax and `git diff --check` passed. The smoke uses a synthetic studio bridge and does not render the configured VRM. No real avatar screenshot, physical audio, provider, phone, installer, Intel GPU benchmark or long-session result was obtained. No commit or push was made.
