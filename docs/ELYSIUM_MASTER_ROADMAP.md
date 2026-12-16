# Project Elysium roadmap

Source: the user-provided Riruru 4.0 directive. Work proceeds in its stated order. The [coverage matrix](FEATURE_COVERAGE_MATRIX.md) records evidence; a phase is complete only when its [acceptance criteria](ACCEPTANCE_CRITERIA.md) pass. Existing Crimson Orchid identity, VRM support and companion commands remain protected requirements.

| Phase | Scope | Current gate |
|---|---|---|
| 1 | Repository audit, Riruru 3.0 gaps, architecture, regression baseline, diagnostics | In progress. Automated baseline and first diagnostics pass; laptop desktop, microphone capture and service checks remain. |
| 2 | Conversation, cognition, personality, memory | Waiting on Phase 1. Existing features are partial. |
| 3 | Anime voice, speech, lip synchronization | Waiting on Phase 2. Existing voice routes and visemes are partial. |
| 4 | Facial expression, eyes, movement, animation studio | Waiting on Phase 3. Procedural motion exists. |
| 5 | Premium avatar, fashion, customization | Waiting on Phase 4. Licensed mesh assets and fitting work remain. |
| 6 | Virtual life, environments, desktop experience | Waiting on Phase 5. Desktop window and room import exist. |
| 7 | Autonomous assistance, automation, research, Windows control | Waiting on Phase 6. Bounded plans require approval. |
| 8 | Study, developer, entertainment, creative and wellness workflows | Waiting on Phase 7. Existing commands cover a subset. Earlier user request removed singing; do not re-enable without a new explicit request. |
| 9 | Multiple characters, mobile, XR, plugins, integrations | Waiting on Phase 8 and hardware/services. |
| 10 | Security, offline use, performance, packaging and release | Waiting on prior phases. Existing offline AI route is partial. |

## Phase 1 execution order

1. Inventory code, configuration, tests, docs and asset restrictions. Map existing Riruru 3.0 work to later phases.
2. Record baseline tests and browser checks before major edits.
3. Add read-only diagnostics for configuration, dependencies, VRM rig, database, memory, optional audio devices and local model.
4. Validate startup failures and report generation; add an opt-in safe startup path, database migration checks and clear recovery guidance.
5. Test native desktop and real input/output on the user's laptop, then close the Phase 1 gate or document precise hardware blockers.

The current implementation and test evidence is in [ELYSIUM_PROGRESS.md](ELYSIUM_PROGRESS.md). The exact next implementation step is in [NEXT_TASK.md](NEXT_TASK.md).
