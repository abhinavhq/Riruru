# Velocity benchmark results

All numbers below are isolated headless Edge observations with software rendering and a two-second sampling window. `TaskDuration` is browser main-thread task time, not total system CPU usage.

| Scenario | Before | After | Scope |
|---|---:|---:|---|
| Active Lite avatar frames | 61 / 2.01 s (30.3 FPS) | 60–61 / about 2 s (30.0–30.3 FPS across four runs) | 30 FPS cap remains effective |
| Active browser task time | 643 ms / 2 s | 614–640 ms / 2 s | Natural run-to-run variation; no claimed active improvement |
| Local image covering avatar: counted render frames | 61 / 2 s | 0 / 2 s | Same real viewer path; avatar resumes after Show avatar |
| Local image covering avatar: browser task time | 64 ms / 2 s | 25–30 ms / 2 s across four runs | One before sample; provisional reduction, not a laptop battery result |

Automated regression after the change: 117 Python tests passed (7.998 s), 17 Node tests passed (1.769 s), studio build passed, synthetic browser smoke passed UI assertions and exited 0, and the real viewer/media/resume/wardrobe check exited 0. The synthetic smoke still warned that temporary profile cleanup exceeded three seconds.
