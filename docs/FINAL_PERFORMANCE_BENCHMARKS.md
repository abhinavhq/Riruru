# Performance benchmark ledger

Harmony 5.4 Phase A added a speech interruption logic test but **no new hardware performance measurement**. Do not treat the 113 Python / 15 Node test durations as voice latency or rendering FPS. See [HARMONY_REPORT.md](HARMONY_REPORT.md).

Status: **incomplete**. The 4.5 performance targets are engineering goals, not achieved results.

| Metric | Actual local measurement | Target-device verification |
|---|---|---|
| Read-only diagnostics startup | Median 3.560 s / 94.4 MiB sampled peak RSS before import deferral; 0.803 s / 44.4 MiB after (three runs each) | This is not voice or avatar startup. |
| Full Python suite | 108 passed, 7.285 s after avatar streaming change | Test duration only. |
| Avatar HTTP response | Exact bytes and content length verified with a ~2 MiB test payload; file copied in 1 MiB chunks | Live peak-RAM reduction not measured. |
| Full Node suite | 14 passed, 4.908 s | Test duration only. |
| Voice startup and first audio | Not measured | Microphone, speaker and provider needed. |
| AI first token and total response | Not measured | Provider and network/local model needed. |
| Avatar FPS/frame time and GPU memory | Not measured | Intel graphics and a working browser session needed. Earlier SwiftShader frame counts are excluded. |
| Core application RAM/CPU | Not measured | Live running process needed. |
| Battery, thermal, 15-minute to 8-hour stability | Not measured | Physical device and elapsed time needed. |

The benchmark script is [`tools/benchmark_startup.py`](../tools/benchmark_startup.py). It launches `main.py --doctor` three times, times process completion and samples launcher plus descendant RSS every 10 ms. Sampling can miss short peaks; results are local observations, not guaranteed performance. See [OPTIMIZATION_REPORT.md](OPTIMIZATION_REPORT.md).
