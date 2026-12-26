# Aurora feature matrix

| Area | Current status | Evidence and limit |
|---|---|---|
| Existing avatar, voice, memory and integrations | Partial verification | Automated regressions pass; live target-device journeys remain open |
| Conversation/activity motion priority | Automatically verified, live unverified | Director Node tests; actual VRM transition not observed |
| Facial, gaze, gesture and camera arbitration | Not yet integrated | Existing independent controllers; no shared priority validation |
| Advanced facial/voice realism | Partial existing mechanisms | Compatible morphs and speech paths exist; naturalness and sync not measured |
| Physical object interaction | Not implemented | Static world import does not imply navigation, IK or grabbing |
| Wardrobe and environment editor | Partial | Existing outfit and static room controls; real browser and asset license checks open |
| Cinematic and streaming studios | Not implemented as requested | No complete recording/export or authorized public chat workflow |
| Avatar interoperability | Partial | Existing VRM/GLB paths, no universal compatibility claim |
| Experience profiles and continuity | Partial or not implemented | Existing settings and optional phone path; no cross-device sync |
| Premium interface and distribution | Not accepted | No complete journey, current screenshots, installer or signed package |
| Stability, performance, security | Partial | Unit checks; long-session, Intel GPU, audio and privacy audit remain open |

No 100/100 score or release completion percentage is assigned.

## Advanced interaction platform checkpoint

| Capability | Status | Evidence |
|---|---|---|
| Foreign-Origin API GET rejection | VERIFIED | HTTP integration test returns 403 for foreign Origin and 200 for local Origin. |
| Post-edit visible avatar and voice | IMPLEMENTED_UNVERIFIED | No completed post-edit visual run or physical speech check. |
| Independent local API session authentication | PARTIAL | Host and Origin checks exist; independent session credential remains open. |
| Redistributable asset set | BLOCKED | Barrette asset rights unknown. |
| New Aurora creator and choreography proposals | PLANNED | No implementation claimed in this batch. |
