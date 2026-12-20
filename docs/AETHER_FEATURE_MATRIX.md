# Aether feature matrix — Phase 0

Statuses follow the 6.0 directive. “Automatically verified” denotes local tests only; it is not live device acceptance. This is a deliverable-group inventory, not an item-by-item completion percentage.

| Area / directive phase | Status | Evidence | Main open gate |
|---|---|---|---|
| Setup diagnostics (0, 19) | Automatically verified for read-only checks | `main.py --doctor`, `tests/test_doctor.py` | Audio, graphics, installer and recovery |
| Browser studio controls (4, 15, 20) | Automatically verified in synthetic browser UI | 442×760 and 1280×820 smoke assertions; real server page/model HTTP 200 | Real VRM WebGL/edit/save/reload and visual review |
| Voice/ASR/TTS (3) | In progress | Existing adapters and unit tests | Physical audio, expressive quality and latency |
| Speech interruption/lip sync (3, 5) | Automatically verified for simulated interruption | `client/studio/tests/speech.test.mjs` | Mouth/audio timing on actual model and device |
| Cognition and approved memory (1, 2) | In progress | `riko/cognitive.py`, `riko/memory.py`, `tests/test_privacy.py` | Grounding evaluation, consented learning and graph provenance |
| Computer commands (9) | In progress | `riko/tasks.py` preview/approval tests | Durable execution, action verification and permission review |
| Avatar wardrobe/export (4) | Automatically verified for bundled studio path | Studio Node export tests | Live Crimson Orchid fit, clipping, asset rights |
| Worlds (6) | Automatically verified for static-room lifecycle | `client/world.js` tests | Interactive rooms, navigation and real rendering |
| Desktop overlay (7) | Implemented, live unverified | `riko/window.py`, desktop tests | Native WebView2/audio/multimonitor |
| Vision permissions (8) | Automatically verified for lease logic | `riko/senses.py` tests | Physical capture and visible indicator acceptance |
| Productivity/education/gaming (10, 11) | In progress | Existing specific command handlers | Actual complete user workflows and account integrations |
| Genesis creative pipeline (12) | Not started as requested | Existing editing/export only | Original generation and versioned creative projects |
| Nexus cross-platform (13) | In progress | Paired HTTPS v1 seed, loopback tests | Android, sync, device identity and revocation |
| Plugin ecosystem (14) | In progress | `riko/plugins.py` | Manifest permissions and sandbox verification |
| Premium UI/accessibility (15) | In progress | Synthetic studio smoke | Current screenshots, keyboard/screen reader review |
| Strict privacy/security (17) | In progress | Local controls, capture leases, ignored secrets | Network isolation, credential storage and threat testing |
| Integrated-GPU performance (18) | Blocked by hardware measurement | Doctor-only benchmark exists | Actual avatar FPS/RAM/GPU/battery on target laptop |
| Production release (19, 20) | Not started as accepted release | [readiness report](PRODUCTION_READINESS_REPORT.md) | Installer, assets, migration, stability, full journey |

The private composite VRM and imported VRMs remain excluded from Git. [ASSET_LICENSES.md](ASSET_LICENSES.md) records metadata signals, not definitive rights clearance.
