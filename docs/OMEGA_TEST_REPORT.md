# Omega test report

| Check | Result |
|---|---|
| Baseline Python suite | 133 passed |
| Baseline studio JavaScript suite | 21 passed |
| Read-only doctor | Dependencies, config, avatar, database and memory passed; audio, services and graphics not checked |
| Release preflight | Failed closed: ginkgo barrette GLB rights unknown |
| Focused wrapped-error and voice-loop tests | Passed |
| Full Python suite after fix | 135 passed, 0 failed |
| Actual studio startup | Announced `http://127.0.0.1:8080/?lite=1` |
| Separate loopback HTTP request | Timed out; server stopped |
| Physical audio, native window, visible rendering, Intel GPU | Not verified |

The first attempted voice-loop test exposed an unbounded retry and was interrupted; the corrected finite test and full suite passed. There are no valid FPS, RAM, startup or speech-latency measurements from this batch.
