# Aether acceptance tests

Current evidence is bounded. Passing unit tests or a synthetic browser page does not complete the user journey.

| Gate | Acceptance test | Current result |
|---|---|---|
| Repository baseline | Python, Node, TS build, browser smoke, doctor | Python 113 passed; Node 15 passed; build passed; synthetic browser UI assertions passed at two sizes after cleanup repair; doctor five checks passed |
| Real avatar launch | Load configured VRM in actual viewer, capture front/side/back and inspect console | Studio server page and configured VRM served HTTP 200; WebGL load/captures/console not run |
| Voice turn and interruption | Wake, speak, play reply, interrupt during buffering, mouth returns to rest | Only simulated interruption test passed; physical test open |
| Wardrobe persistence | Change real mesh/appearance, save, restart, restore and export/reimport | Bundled studio unit tests only; live journey open |
| World | Import, replace, clear and observe room while avatar animates | Unit lifecycle tests only; no interactive room |
| Computer approval | Preview consequential plan, approve/cancel, verify outcome and logs | Mocked/local command tests only |
| Phone pairing | Real device verifies certificate, pairs, revokes, recovers | Loopback tests only |
| Personal data | Inspect/edit/erase approved facts/profiles, reload and confirm underlying store | Backend tests pass; live panel journey open |
| Strict offline | Deny all network, verify supported local chat/ASR/TTS and tool restrictions | Not run; existing `--offline-ai` is narrower |
| Release | Clean install, backup/restore, migration, long session, security scan and license clearance | Not ready |

The complete 15-step journey in the Aether directive remains unperformed. Do not mark the release gate complete without observed outcomes and source attribution for hardware/provider results.
