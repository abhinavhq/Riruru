# Lumina feature matrix — first slice

19 December 2026: the new brief adds many areas beyond this first-slice matrix. They remain unverified or not implemented unless separately evidenced. In particular, screen and camera understanding, interactive rooms and furniture, expanded licensed wardrobe, multimodal conversation, creator pipelines, games, phone synchronization and public services are not accepted as functional. The configured-avatar activity browser check was added but blocked by Edge navigation; backend/unit coverage does not establish visible motion.

| Requested area | Status | Evidence and limit |
|---|---|---|
| Aether verification | In progress | 115 Python and 15 Node regressions pass; real WebGL/audio journey still open |
| Persistent pose state | Automatically verified | `riko/activity.py` and `tests/test_activity.py` cover save, reload and erase |
| Local-time automatic poses | Automatically verified for deterministic schedule | Clock-injected test covers standing/walking/sitting; fixed hours, opt-in only |
| Avatar stage connection | Implemented, live unverified | HUD activity token maps to existing idle/walk/sit motion in `client/avatar.js`; no screenshot or frame check |
| User control and deletion | Automatically verified for API/backend | Same-origin HTTP test and underlying file erase; browser UI visual check open |
| Behavior trees and utility selection | Not started | Current routine is a bounded time rule, not a behavior tree |
| Reading/cooking/sleep/furniture activities | Not started | No compatible authored clips or interactive furniture |
| Memory museum/journal/knowledge universe | Not started | Existing approved memories are narrower |
| Shared games and activities | Not started | No new game rules or saved game state |
| Cinematic/spatial audio/travel | Not started | Requires assets, hardware and performance checks |
| Production-ready character life | Blocked by visual/hardware verification | Aether/Harmony gates remain open |

No overall quality or completion percentage is assigned. Fictional activity state must remain separate from factual user memory.
