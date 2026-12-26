# Canonical capability registry — initial reconciliation

This registry groups overlapping roadmap requests. It is an initial evidence map, not a count of every subrequirement in the 32-part Chronos Infinity brief. “Tested” refers to the indicated local check, not a production or hardware acceptance result. The older [feature coverage matrix](FEATURE_COVERAGE_MATRIX.md) retains Elysium detail.

| ID | Capability | Current evidence | Status / remaining gate |
|---|---|---|---|
| C01 | Conversation and provider routing | `riko/llm.py`, Python tests | Partial; live provider and voice journey unverified |
| C02 | Local memory and reminders | `riko/memory.py`, missed-run and privacy tests | Partial; Windows sleep/restart delivery unverified |
| C03 | Project workspace/checkpoints | `riko/projects.py`, `tests/test_projects.py` | Read-only vertical slice and process-owner recovery tested; wider project management absent |
| C04 | Durable multi-step agents | `riko/tasks.py`, approval tests | Session-bound plan tested; durable agent execution absent |
| C05 | Browser/desktop controls | `riko/browser.py`, `riko/desktop.py`, mocked tests | Partial; external live website variation unverified |
| C06 | Voice and character | `riko/tts.py`, `client/studio/`, tests and visible studio browser | Partial; VRM rendered and Walk pose observed; physical audio, lip sync and native window unverified |
| C07 | Avatar customization and virtual rooms | `client/studio/`, 24 JS tests and visible studio browser | Partial; gothic/formal outfit switch observed; save/reload and room journey unverified |
| C08 | Paired phone controls | `riko/remote.py`, Python tests | Partial; physical TLS fingerprint and phone flow unverified |
| C09 | Privacy and data erasure | `riko/privacy.py`, project erase test | Partial; local project records included; independent security review open |
| C10 | Offline AI | `riko/offline_ai.py`, doctor/config tests | Partial; strict offline end-to-end journey unverified |
| C11 | Distribution | `tools/stable_gate.py`, release tests | Blocked by asset rights and physical acceptance |
| C12 | Chronos temporal graph, education/research/document studios, experimental lab | No complete vertical slice found in this batch | Not verified; require separate source audit and acceptance tests |
