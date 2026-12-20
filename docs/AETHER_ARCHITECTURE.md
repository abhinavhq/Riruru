# Aether architecture baseline

This documents the existing repository as of 17 December 2026. It proposes no replacement project.

| Layer | Actual modules | Boundary and current gap |
|---|---|---|
| Startup/lifecycle | `main.py`, `riko/runtime.py`, `riko/config.py` | Shared in-process state and bounded inbox; no unified versioned service event bus |
| Conversation | `riko/asr.py`, `riko/llm.py`, `riko/tts.py` | Selected local/cloud providers; real latency, full-duplex and fallback behavior unmeasured |
| Character cognition | `riko/cognitive.py`, `riko/behavior.py`, `riko/memory.py` | Approved facts, simulated behavior; no full knowledge graph or controlled continual-learning system |
| Commands | `riko/tasks.py` and specialized handlers | Bounded plans require approval; no durable autonomous task OS or general-purpose computer control |
| Local UI | `riko/viewer.py`, `client/avatar.js`, `client/studio/`, `client/orchid-studio.js` | VRM and studio controls; current full viewer journey and Intel GPU metrics open |
| Worlds | `client/world.js` | One imported static GLB scene; no interactive room/navigation |
| Phone | `riko/remote.py` | Optional paired HTTPS v1 seed; no secure multi-device sync/Android app |
| Privacy | `riko/privacy.py`, `riko/senses.py` | Local data controls/capture leases; strict network isolation and full retention/export not proven |

The local Crimson Orchid composite VRM has restricted redistribution metadata and is Git-ignored; fresh clones use the bundled studio VRM. The earlier [architecture note](ARCHITECTURE.md), [Harmony audit](HARMONY_REPORT.md), [Nexus report](NEXUS_REPORT.md) and [Genesis asset audit](ASSET_LICENSES.md) provide implementation detail. Do not bundle the local-only model into a release.
