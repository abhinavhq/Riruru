# Riruru 5.0 — Phase A implementation verification

Date: 16 December 2026. **Status: partial audit, not a 5.0 release.** The requested Phase A begins with source and report verification. Prior reports describe bounded implementations; they do not prove end-to-end quality or hardware readiness.

17 December follow-up: the privacy dashboard omitted saved personality profiles despite their persistence in `character_profiles`. The backend now counts and separately erases them; the frontend exposes the control. The focused privacy suite passed 3/3 and the complete local suites passed 113 Python and 14 Node tests. No live browser visual check or hardware acceptance was obtained. Phase A remains open.

## What exists in source

| Area | Source evidence | Verified level | Gap before 5.0 dependency |
|---|---|---|---|
| Conversation/runtime | `main.py`, `riko/llm.py`, `riko/runtime.py`, `riko/tasks.py` | Python unit paths pass | Live provider, cancellation, latency and long-task operation unverified |
| Explicit memory and simulated cognition | `riko/memory.py`, `riko/cognitive.py`, `riko/behavior.py` | Local memory and behavior tests pass | No approved continual-learning history or personal knowledge graph |
| User-approved task plans | `riko/tasks.py` previews up to eight commands with a five-minute approval window | Mocked command tests pass | No durable checkpoint/recovery, cost budget or general agent delegation |
| Sensitive capture | `riko/senses.py` uses explicit capture leases; viewer checks them | Local permission tests pass | Physical camera/screen and revocation under real use unverified |
| Avatar and customization | `client/avatar.js`, studio engine, Orchid editor and VRM assets | Node export/wardrobe tests pass | Current live rendering, clipping, lip-sync offset and GPU FPS unverified |
| Static room import | `client/world.js`, connected studio controls | Three Node lifecycle tests pass | No bundled room, navigation or live browser acceptance |
| Offline/local AI | `riko/offline_ai.py`, local provider paths | Configuration paths exist | Actual local model, strict network isolation and target-laptop performance unverified |
| Desktop/remote | `riko/window.py`, `riko/remote.py`, viewer API | Mocked/local server paths pass | Native WebView2, phone pairing and session revocation need device tests |

These rows are functional groups, not a count of all individual items in the 5.0 brief. No completion percentage is assigned without an item-by-item acceptance inventory. The previous [feature matrix](FEATURE_COVERAGE_MATRIX.md) records the older 4.0 groups and their partial status.

## Dependency and risk findings

1. Earlier 4.0 Phase 1 and 4.5 performance gates are still open. Voice, avatar, integrated graphics, native window and 15-minute stability have no current target-device measurements. Building adaptive routing on their assumed performance would hide failures.
2. `riko/cognitive.py` stores approved memories with provenance `user-approved` and supports deletion, but it has no versioned preference-learning/rollback system. 5.0 learning must not be described as implemented by this memory table.
3. `riko/tasks.py` executes approved, bounded command lists in memory. A persistent autonomous task OS or multi-agent scheduler is absent; it should not run consequential actions without the existing approval boundary.
4. The local composite VRM cannot be redistributed under its embedded source permission. Packaging and cross-device avatar sync depend on rights or a separately licensed replacement.
5. The README had stale test counts and a Crimson Noir image. Those were corrected; current evidence is 108 Python and 14 Node regressions, not a refreshed visual review.

## Checks performed

- `python -m unittest discover -s tests -q`: **108 passed**, 11.273 s while run concurrently with the Node suite and doctor.
- `node --test client/studio/tests/*.test.mjs`: **14 passed**, 5.834 s.
- `main.py --doctor`: dependencies, config, avatar, database and memory passed; audio, Ollama and graphics not checked. Available RAM at that instant: 3.2 GiB.
- No new screenshot, target-GPU frame rate, microphone/speaker capture, live provider call, installer test or sustained benchmark was obtained.

The old [production readiness report](PRODUCTION_READINESS_REPORT.md) remains applicable: Riruru is not production ready. Phase A stays open until the [next task](NEXT_TASK.md) is measured and observed. No remote push or release was performed.
