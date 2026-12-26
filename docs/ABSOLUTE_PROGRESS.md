# Absolute progress

Initial batch: added the optional `main.py --doctor --doctor-viewer` check. It starts a temporary loopback viewer within the doctor process, requests the page and `/api/state`, validates both responses, then shuts the server down. It does not open a browser, record audio or persist diagnostics unless `--doctor-report` is separately requested.

The real project check passed. The earlier timeout occurred when a separate process requested the standalone studio server; this check shows the viewer routes work in-process, but does not explain cross-process reachability or prove visible rendering. Two new tests cover success and a missing page. Full regression: **137 Python tests, 21 studio JavaScript tests and the frontend build passed**.

Next: check the viewer from a normal browser on the target laptop, capture console errors and a real avatar screenshot, then verify physical audio and microphone recovery. Asset rights and security gates remain open. No push or release was made in this batch.

A later visible in-app browser attempt to open the standalone studio at `127.0.0.1:8080` returned `ERR_CONNECTION_TIMED_OUT`. The server was then stopped. This confirms that the cross-process/browser gate remains open in this environment; no screenshot or rendering claim was made.

Repeated Absolute brief: added a simulated two-error voice-loop and local HTTP recovery test. It confirms that repeated input failures pause capture, the specific pause reason remains visible, and `/api/microphone` Resume mic clears the muted state. The first test was stopped after it exposed an unbounded retry in the test setup; the finite test and full **138-test Python suite** then passed. Physical microphone, cross-process browser and actual voice playback remain unverified.
