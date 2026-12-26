# Absolute test report

| Check | Result |
|---|---|
| New viewer diagnostic tests | 2 passed |
| Full Python suite after recovery integration | 138 passed, 0 failed |
| Two-error pause, persistent status and Resume mic | Passed with simulated transcription errors and local HTTP request |
| Studio JavaScript suite | 21 passed, 0 failed |
| Studio TypeScript and bundle build | Passed |
| `main.py --doctor --doctor-viewer` | Viewer page and state endpoint passed in-process |
| Separate in-app browser attempt | `ERR_CONNECTION_TIMED_OUT`; no avatar rendered |
| Native window and physical audio | Not verified |

The diagnostic uses a temporary local server and does not test WebGL, VRM rendering, microphone, speaker or an external provider. The recovery integration test simulates two transcription failures and verifies the viewer status remains specific while paused, then posts Resume mic through the local API; it does not test a physical microphone.
