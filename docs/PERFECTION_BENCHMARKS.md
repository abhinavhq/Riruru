# Perfection benchmarks

This pass recorded **test and render check observations**, not a target-device performance profile.

| Check | Observed result | Limit |
|---|---|---|
| Python suite | 117 passed in 8.593 s | Test time, not app latency |
| Node suite | 17 passed in 1.990 s | Test time, not avatar FPS |
| Real headless viewer | 52 humanoid bones, 67,439 rendered triangles, at least 2 frames | Software Edge path; no FPS/GPU utilization measurement |
| Real wardrobe check | Formal mesh visible; original outfit hidden | One interaction, no sustained fit test |
| Synthetic browser smoke | UI assertions passed at 442×760 and 1280×820; exit 0 | Does not load configured VRM; temporary-profile cleanup warning |

Startup, CPU, RAM, Intel GPU, battery, voice latency and long-session growth must be measured on the Samsung laptop before optimization claims.
