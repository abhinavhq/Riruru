# Riruru 7.0 — Lumina roadmap

19 December 2026 brief update: the new Lumina directive spans multimodal intelligence, character interaction, rooms, wardrobe, daily assistance, creative tools, games, memory, interface, cross-device, adaptive behavior and performance. These are planned areas, not accepted implementations. Phase 0 remains the Aura/Aether browser, native desktop, physical audio and Intel GPU acceptance gate. The existing opt-in pose slice is Phase 1 only; do not advance dependent interactive or ambient features until its visible behavior and resource use are verified. Feature flags and explicit user permission are required for future screen/camera capture, proactive behavior and remote device features.

Updated 17 December 2026. Lumina builds on the existing repository. The [Aether Phase 0 audit](AETHER_PROGRESS.md) is incomplete for physical audio, actual VRM browser rendering and a full user journey, so those gates remain open. Each Lumina subsystem advances only with behavior, interface, persistence, privacy and performance evidence.

| Order | Subsystem | Dependency | Status |
|---|---|---|---|
| 0 | Verify Aether and baseline | Existing tests, studio build/browser, real viewer | Local suites pass; actual WebGL/audio gate open |
| 1 | Virtual activity foundation | Existing rigged motions and local state | First opt-in standing/walking/sitting slice implemented; visual acceptance open |
| 2 | Behavioral intelligence and conversation | Grounded context, user boundaries | Existing behavior/cognition partial; no new acceptance |
| 3 | Memory museum, journal, knowledge | Consent, provenance and deletion | Not started |
| 4 | Shared activities and virtual objects | Actual game rules and world interaction | Not started |
| 5 | Environment, cinematic camera and spatial audio | Licensed rooms/audio, target GPU and speaker checks | Not started |
| 6 | Wardrobe, travel and developer workspace | Compatible assets, authorized repositories | Not started |
| 7 | Experience, performance and safety | Live usability, privacy and resource checks | Open |

The next implementation and acceptance step is in [NEXT_TASK.md](NEXT_TASK.md).
