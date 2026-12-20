# Velocity progress

Updated 18 December 2026. Phase 0 is partial; Phase 6 has one verified optimization. The real viewer sample found that a local image hid the canvas while the avatar pose, VRM spring physics and camera loop still ran. `client/avatar.js` now keeps speech level feedback active but suspends those visual updates, rendering and Lite adaptive-resolution sampling until the avatar is shown again. The real verifier asserts zero rendered avatar frames during local media and confirms frames resume afterward. No voice, memory, wardrobe or character asset was removed.

Measured headless results and limits are in [VELOCITY_BENCHMARKS.md](VELOCITY_BENCHMARKS.md). Active rendering stayed near its existing 30 FPS Lite cap. The target Samsung Intel GPU, physical speech pipeline and long-session resource use were not measured. No new performance profile or unsupported hardware acceleration is claimed. No commit or push was made.
