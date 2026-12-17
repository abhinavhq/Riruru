# Phase 1 security audit

4.5 update: this pass deferred unused service imports for the read-only `--doctor` path. No security vulnerability scan, penetration test, credential-store review or strict offline network-isolation test was run. The existing agent approval and local API controls remain code/test observations, not production security certification. See [OPTIMIZATION_REPORT.md](OPTIMIZATION_REPORT.md). The local-only composite VRM still carries redistribution restrictions.

Scope: code and configuration inspection plus existing automated tests on 16 December 2026. This is not a penetration test.

| Boundary | Observed control | Open verification |
|---|---|---|
| Local viewer API | Binds to `127.0.0.1` and validates Host/Origin for control requests | Browser and Windows-user threat model review |
| Credentials | `.env` excluded from Git; diagnostics never print credential values | Secret scanning in release automation |
| Memory/privacy | Transcript storage opt-in; user can erase local conversations, memories, reminders and voice references | Backup/restore and database migration behavior |
| Generated agent plans | Preview, five-minute approval window, cancellation and per-step results | Durable action audit and finer permissions in Phase 7 |
| Camera/audio | Camera requires explicit viewer action; doctor audio check only enumerates | Physical-device permission and shutdown checks |
| Offline AI | Cloud AI boundaries reject late provider switches | Network isolation cannot be claimed while web tools/plugins remain enabled |
| Diagnostic report | Saved only on explicit request to `.json` under ignored `.riruru/diagnostics/` | Review report content when more checks are added |
| Assets | Restricted composite VRM is Git-ignored | Confirm license of each new asset before distribution |

Open risks are tracked in [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md) and [NEXT_TASK.md](NEXT_TASK.md). The diagnostic command does not run repair commands or modify configuration.
