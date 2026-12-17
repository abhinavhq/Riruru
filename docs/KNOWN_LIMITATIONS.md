# Known Elysium limitations

- Harmony 5.4 has only a Phase A audit and one simulated speech interruption repair. No complete user journey, current visual QA, physical voice/lip-sync timing or release candidate was verified. No Sentinel implementation report was found. See [HARMONY_REPORT.md](HARMONY_REPORT.md).

- Riruru 5.0 is in Phase A verification. Adaptive learning, knowledge graph, persistent agent OS, Skill Forge, cross-device sync and the Singularity dashboard are not implemented or accepted. See [SINGULARITY_REPORT.md](SINGULARITY_REPORT.md).

- Project Optimization 4.5 has a measured improvement only for `--doctor` startup. Core voice startup, rendering FPS, integrated-GPU memory, battery, thermal behavior and long-session stability are unmeasured; the app is not production ready. See [OPTIMIZATION_REPORT.md](OPTIMIZATION_REPORT.md).

- Project Elysium is in Phase 1. No complete 4.0 release is claimed.
- The local composite Crimson Orchid model is excluded from the public repository because the donor VRM restricts redistribution. A fresh clone loads the bundled studio fallback.
- The full Riruru 3.0 hairstyle, wardrobe, physics, animation and premium rendering ambitions are not complete. See [premium-avatar.md](premium-avatar.md).
- Voice quality, real lip timing and facial/gesture coordination need target-device and provider verification. Current motion is partly procedural.
- `--offline-ai` covers built-in chat, transcription and voice routes. Web tools, plugins, weather and configured background integrations may use the internet.
- `--doctor` validates a GLB/VRM container and core bone references. It does not render the avatar, measure FPS or validate every mesh and animation. `--doctor-audio` lists devices without recording.
- Mobile, XR, multiple-character and distributed processing paths need dedicated devices, assets and integration work.
- Physical microphone, speaker, native WebView2, actual Ollama service and provider accounts were not exercised in this Phase 1 work session.
- Song creation/singing was removed at the user's earlier request. The 4.0 brief lists it again, but this project should keep it disabled until the user explicitly reauthorizes that feature.
