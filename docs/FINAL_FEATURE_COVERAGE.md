# Harmony feature coverage — Phase A baseline

These are deliverable groups, not every item in the 5.4 brief. “Verified” would require the relevant full workflow, including real device/provider or browser evidence where applicable. The 113 Python and 15 Node regressions are local checks and do not confer end-to-end verification.

| Group | Current status | Source/test evidence | Main gap |
|---|---|---|---|
| Read-only diagnostics | Partially implemented | `main.py --doctor`, `riko/doctor.py`, `tests/test_doctor.py` | Audio, graphics and services require opt-in or live checks |
| Conversation/cognition | Partially implemented | `riko/llm.py`, `riko/cognitive.py`, `riko/memory.py` tests | Live provider quality, grounding and long conversations |
| Approved memory/privacy | Partially implemented | `riko/privacy.py`, `tests/test_privacy.py`; saved profiles now counted/erasable | Browser verification, backup/restore and full data inventory |
| Voice playback and lip sync | Partially implemented | `riko/viewer.py`, `client/studio/speech.js`; delayed-play race fixed and tested | Physical audio, timed mouth accuracy, interruptions on device |
| Character motion/emotion | Partially implemented | `client/studio/performance.js`, `riko/behavior.py`, motion tests | Current VRM visual review and naturalness measurements |
| Crimson Orchid wardrobe/studio | Partially implemented | Orchid editor, studio engine/export tests | Live control-by-control check, clipping, restricted composite rights |
| Static room import | Partially implemented | `client/world.js`, three lifecycle tests | Real browser render; no bundled interactive room |
| Desktop companion | Implemented but untested on hardware | `riko/window.py`, `client/desktop-companion.js`, mocked tests | Native WebView2 drag/audio/closure acceptance |
| Agent commands | Partially implemented | `riko/tasks.py` bounded approval plans and command handlers | Durable long tasks, outcome verification and full permissions |
| Phone connection | Partially implemented | `riko/remote.py` HTTPS v1 seed, loopback tests | Real phone, trust, device registry, sync |
| Adaptive learning/knowledge graph | Not implemented as requested | Explicit memory and profiles exist | Versioned learning, graph provenance and rollback |
| Native Android/browser extension | Not implemented | No app or extension source | Platform builds and device tests |
| Genesis creative production | Not implemented as requested | Existing editing/export is narrower | Original character/voice/film/music pipelines |
| Sentinel contribution | Blocked by missing evidence | No Sentinel report/source located | Locate brief or implementation before claiming integration |
| Production release | Blocked | [readiness report](PRODUCTION_READINESS_REPORT.md) | Asset rights, hardware acceptance, installer, stability/security |

No group is marked fully verified end to end. This is a coverage assessment, not a measured completion percentage. The prior [Elysium matrix](FEATURE_COVERAGE_MATRIX.md) provides finer older group references.
