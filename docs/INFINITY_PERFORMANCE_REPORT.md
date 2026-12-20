# Infinity performance report — initial baseline

19 December 2026: the motion handoff uses the existing state machine and adds no background worker or asset. No new Intel GPU, CPU/RAM, startup or speech-latency measurement was obtained. Edge navigation timeout prevents a defensible viewer benchmark; previous software-rendered samples are not target-laptop performance evidence.

No target-laptop application benchmark was measured in this increment. Local test elapsed times: Python 117 tests in 7.932 s; Node 17 tests in 1.844 s; synthetic browser smoke exited in a separate roughly seven-second run. These are test-suite timings, not startup, frame-rate, memory, CPU, GPU or speech-latency measurements.

Prior read-only doctor measurements are in [OPTIMIZATION_REPORT.md](OPTIMIZATION_REPORT.md). Before selecting Lite budgets, measure startup, idle/active process-tree RAM/CPU, Intel GPU frame time, voice synthesis/playback latency and interruption during a real session. Capture hardware, power mode, avatar model and provider configuration with each result.
