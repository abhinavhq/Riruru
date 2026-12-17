# Project Optimization — Phase A audit and profiling

Date: 16 December 2026. This is a measured first pass, not production readiness or completion of the 4.5 roadmap.

## Audited paths and change

Reviewed `main.py` startup, read-only diagnostics, Python memory/history paths, browser rendering loop, avatar animation loop, room lifecycle, dependency declarations, and prior Elysium/Humanization/Aesthetica/Immersion reports. The clearest reproducible startup waste was `main.py --doctor`: it imported conversation, voice, agent and plugin modules before diagnostics exited. `main.py` now skips those imports only for standalone `--doctor`; normal voice, text and studio imports remain as before. `tools/benchmark_startup.py` measures this path reproducibly without audio capture, cloud calls or user data changes.

The configured `/avatar.vrm` route also read the whole model with `read_bytes()` for each request. The local composite model is 35.35 MiB, so concurrent page loads could allocate a separate full byte buffer per request. The route now streams from an open file in 1 MiB copy chunks, retaining the same content length and response bytes. This is a bounded-allocation code change; its live peak-RAM effect was not measured.

The local-only composite VRM and existing behavior were preserved. No system-wide performance or security setting was changed.

## Before and after, same local workspace

Three runs each using the same benchmark script and environment. It samples the Python launcher **and descendants** every 10 ms using psutil; fast transient peaks can be missed. The initial launcher-only sample was discarded before the baseline was recorded.

| Read-only `--doctor` | Before | After | Observed change |
|---|---:|---:|---:|
| Median elapsed time | 3.560 s | 0.803 s | 2.757 s faster (about 77%) |
| Median sampled peak process-tree RSS | 94.4 MiB | 44.4 MiB | 50.0 MiB lower (about 53%) |
| Checks printed | 8 | 8 | Same diagnostics |

Raw elapsed runs before: 3.560, 3.580, 3.544 s. After: 0.783, 0.866, 0.803 s. Sampled peak RSS before: 94.4, 94.0, 94.8 MiB; after: 44.4, 44.4, 44.5 MiB. These figures apply **only to diagnostics startup**. They do not measure voice mode, model loading, avatar rendering, GPU, battery, or sustained usage.

## Functional verification

- Full Python regression: 107 passed in 8.025 s after import deferral; 108 passed in 7.285 s after adding the avatar streaming regression.
- Avatar HTTP regression: 1 passed in 0.537 s after final stream error handling; verifies exact response bytes and content length.
- Full Node studio regression: 14 passed in 4.908 s.
- `main.py --doctor`: dependency, configuration, VRM, SQLite and available-memory checks passed; audio, Ollama and graphics were not requested.
- Python compilation for `main.py` and the benchmark script passed.
- `git diff --check` passed.

Mocked external services in the suites do not establish live provider behavior. Browser integration and target hardware verification remain open due to local loopback/headless browser failures recorded in prior reports.

## Risks and next gate

No claim of 30/60 FPS, sub-2 GB core RAM, sub-5 second voice startup, fast speech interruption, 15-minute stability or production security is supported yet. Before changing rendering or voice concurrency, profile actual voice startup, speaking latency, CPU/RAM, GPU frame times and a repeated room/wardrobe session on the target Samsung laptop. See [FINAL_PERFORMANCE_BENCHMARKS.md](FINAL_PERFORMANCE_BENCHMARKS.md) and [NEXT_TASK.md](NEXT_TASK.md).

No remote push or release was performed.
