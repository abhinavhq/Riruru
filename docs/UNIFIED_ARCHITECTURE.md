# Current Riruru architecture — Harmony audit

This describes the present code, not a new orchestration framework.

1. `main.py` selects text, voice, studio or diagnostic mode and loads configured services. `riko/runtime.py` owns the in-process command queue, session, settings and HUD-visible state.
2. `riko/llm.py`, `riko/cognitive.py`, `riko/behavior.py` and `riko/memory.py` prepare conversation context, simulated character behavior and approved stored facts. `riko/tasks.py` previews and runs bounded approved command plans through registered handlers.
3. `riko/viewer.py` serves the loopback web UI, status, avatar model and voice clip handoff. `client/avatar.js` loads the VRM, stage, animation behavior, studio and world modules. `client/studio/speech.js` owns browser playback and sampled/timed visemes.
4. `riko/remote.py` is an optional paired HTTPS phone dashboard with a small v1 API seed. It is not a complete sync protocol or Android app.
5. `client/world.js` imports one static room scene; studio and Orchid editors use separate control paths. Nexus, Genesis and Singularity reports identify absent cross-device, creative and adaptive systems.

The runtime state is shared, but service lifecycle, cancellation and errors are not yet governed by one versioned event bus. The delayed-play repair closes one cross-boundary race, not the larger architecture gap. See [HARMONY_REPORT.md](HARMONY_REPORT.md).
