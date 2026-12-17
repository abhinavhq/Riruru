# Stability testing status

No 15-minute, 1-hour, 4-hour or 8-hour Riruru session was run in this work session. No memory-leak-free or long-session stability claim is made.

The short local regression suites passed: 107 Python tests in 8.025 s and 14 Node tests in 4.908 s. World lifecycle tests cover repeated replacement and disposal in simulated Three.js scenes; they do not measure WebGL memory across a live session. Browser rendering could not be observed through the current loopback/headless setup.

Next repeatable scenario: on the target laptop, capture initial process-tree RSS, CPU, GPU frame time and WebGL resource counts; run 15 minutes of idle/rendering, repeated wardrobe and room changes, and voice interruptions; sample every 10 seconds; inspect resource growth and errors. Expand to 1/4/8 hours only after the short gate passes. Do not use sensitive conversations in logs.
