# Synapse feature matrix

19 December 2026: explicit preference editing now includes clearing a single category and undoing that clear. Module and HTTP tests verify the backend, while the live panel remains unverified. The new 8.0 platform brief adds multi-agent, workspace, persistent queue, model orchestration, knowledge and plugin goals; none are accepted as completed by this learning fix. See [SYNAPSE_AGENT_MATRIX.md](SYNAPSE_AGENT_MATRIX.md) and [SYNAPSE_TEST_REPORT.md](SYNAPSE_TEST_REPORT.md).

| Requested area | Status | Evidence / open work |
|---|---|---|
| Aether and Lumina verification | Partial | Automated suites green; live VRM/audio/activity checks open |
| Explicit response preferences | Automatically verified, live UI unverified | Finite allowlist, local persistence, prompt adaptation, API tests |
| Feedback and rollback | Automatically verified, live UI unverified | Local log, conflict detection, erase tests; feedback not tied to a turn yet |
| Automatic extraction, confidence, expiry | Not implemented | Needs user-reviewed proposal flow and scoped data model |
| Metacognition and factual verification | Partial existing mechanisms | Existing grounding checks; no calibrated confidence evaluation |
| Skills, simulation, agents, research and search | Partial or not started | Existing commands/plugins do not meet the 8.0 acceptance criteria |
| Multimodal, time, predictive, education | Partial existing mechanisms | Permission and real-world workflow checks open |
| Marketplace, portability, recovery | Not implemented as 8.0 | No verified package or synchronization infrastructure |
| Privacy and resource management | Partial | Local erase and access controls; hardware/privacy audit open |
| Premium interface and comprehensive validation | Partial | Automated tests pass; live UI, hardware, provider tests open |

These are grouped areas, not a numerical completion percentage. No 100/100 rating is claimed.
