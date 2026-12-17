# Performance measurements

4.5 measured doctor-only optimization: three-run median startup fell from 3.560 to 0.803 s; median sampled process-tree peak RSS from 94.4 to 44.4 MiB. The benchmark samples launcher plus descendants every 10 ms and can miss brief peaks. This is **not** core voice or graphics performance. Raw runs and open metrics: [FINAL_PERFORMANCE_BENCHMARKS.md](FINAL_PERFORMANCE_BENCHMARKS.md).

Riruru 4.4 Phase A: the Node suite including world lifecycle tests completed in 3.805 s. This is a test-suite duration, not room loading or rendering performance. The loader validates a 32 MB file cap, 2,000 node cap and 500,000 vertex cap and disposes replaced scenes; no target-device FPS, RAM or GPU result has been measured. See [IMMERSION_REPORT.md](IMMERSION_REPORT.md).

Measured on the current Windows development machine on 16 December 2026. These are command durations and test results, not avatar frame-rate measurements or a claim about the user's laptop under normal load.

| Workload | Observed result | Limits |
|---|---|---|
| Pre-change Python suite | 99 tests passed; unittest reported 7.506 s | Tests mock external providers and do not exercise sustained voice use. |
| Pre-change studio JS suite | 11 tests passed; Node reported 6.009 s | Includes headless model export/reimport tests, not desktop GPU rendering. |
| Headless Edge studio smoke | Passed at 442×760 and 1280×820; command completed in about 7.2 s | Synthetic bridge; no real VRM render frame-rate measurement. |
| `main.py --doctor` | Completed in about 4.6 s, with 4.4 GiB available RAM in that run | Read-only check, not a runtime load benchmark. |
| `main.py --doctor --doctor-audio` | Completed in about 4.5 s; 8 listed input and 8 listed output devices | Enumeration only. No input or output latency measured. |
| Post-change Python suite | 103 tests passed; unittest reported 10.139 s | Includes four doctor checks; not a runtime FPS measurement. |

Phase 1 still needs idle and speaking FPS, peak RAM, voice latency, startup time and long-running memory measurements on the target laptop. No numeric target is claimed as achieved yet.

Audit update: the current Python suite passed 104 tests in 10.331 s and the Node suite passed 11 in 6.400 s. The real viewer loaded once in headless Edge using SwiftShader; its 2 mobile and 8 desktop rendered frames per 1.5 s are diagnostic software-renderer counts, **not** target Intel GPU FPS. No new hardware performance benchmark was established.
