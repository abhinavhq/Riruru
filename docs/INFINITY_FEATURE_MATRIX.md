# Infinity feature matrix

19 December 2026: Character Director has tested manual-pose priority and new-activity resumption in the classic/Orchid path. This is state-machine and wiring evidence, not visible VRM acceptance. Current local regression count is 21 Node tests; the older counts below are historical. Browser navigation, physical voice, native window and production release remain open.

| Area | Current classification | Evidence / gap |
|---|---|---|
| Core Python/API and studio regressions | Automated locally | 117 Python, 17 Node, build and synthetic browser smoke pass; live external paths open |
| Character Director and activity | Implemented, live unverified | State-machine tests; actual VRM transition and clipping not observed |
| Conversation, voice and lip sync | Partial | Adapters and simulated interruption tests; physical timing and naturalness unmeasured |
| Memory, learning and privacy | Partial | Explicit local storage/erase tests; UI and retention journey unverified |
| Wardrobe and VRM export | Partial | Existing tests and controls; real restricted avatar workflow and rights open |
| Static room import | Automated for lifecycle | No interactive universe, furniture, navigation or cinematic pipeline |
| Computer/browser automation | Partial | Existing bounded commands; consequential workflow and permission review open |
| Paired phone | Partial | Optional HTTPS loopback tests; no physical Android acceptance or full sync |
| Multi-character, node workflows, model lab, smart home | Not implemented as requested | No verified production infrastructure |
| Native desktop, installer, updates, recovery | Partial or not implemented | Target-device and distribution gates open |
| Security and performance | Partial | Local controls and diagnostic baseline; full threat audit and actual Intel GPU metrics open |

No quality score or completion percentage is assigned. A passing synthetic test is not an end-to-end release gate.
