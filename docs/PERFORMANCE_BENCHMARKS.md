# Performance measurements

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
