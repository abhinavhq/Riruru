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
| C13 | Exact arithmetic | `riko/math_engine.py`, authenticated `/api/math`, `tests/test_math_engine.py`, visible browser Math Studio calculation and save | Bounded arithmetic vertical slice verified; no symbolic algebra, units or scientific workflow |
| C14 | Repository engineering | `riko/repository.py`, authenticated repository API, `tests/test_repository.py`, visible browser index/search/preview/Apply/history | Bounded local source workflow verified; arbitrary project test execution absent |
| C15 | Elysium Infinite ecosystem | 270 phases in supplied brief, this registry and `docs/ELYSIUM_INFINITE_PROGRESS.md` | Most phases not implemented or not verified; no completion percentage claimed |
| C16 | Ascension Developer Studio + Privacy lifecycle | `riko/repository.py`, `riko/privacy.py`, `client/companion.js`, local API regression in `tests/test_repository.py` | Preview revocation, missing history, conflict and expiration verified locally; browser erase flow and broader application registry still unverified |
| C17 | Quantum explicit chat provider routing | `riko/llm.py`, `tests/test_provider_routing.py` | Explicit Groq/OpenAI/Cerebras/Gemini routing and key checks verified with mocked clients; real provider availability, pricing and latency unverified |
| C18 | Infinity OS local workspace | `riko/workspace.py`, authenticated `/api/workspace/*`, `client/companion.js`, `tests/test_workspace.py`, visible browser switch/search/reload | Math, Developer and Memory share a bounded local shell; app switching and last selection verified. Full OS shell, cross-device sync and app lifecycle absent |
