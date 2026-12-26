# Evolution test report

| Check | Result |
|---|---|
| `main.py --doctor --doctor-audio --doctor-viewer` | Viewer HTTP passed; 8 input and 8 output devices listed |
| `main.py --doctor --doctor-mic-test` | Passed: at least 0.5 seconds of input frames arrived; samples discarded |
| New opt-in microphone unit test | Passed with a simulated stream |
| Full Python suite | 139 passed, 0 failed |
| Studio JavaScript suite | 21 passed, 0 failed |
| Studio TypeScript and bundle build | Passed |
| Real transcription, speaker, avatar playback and visible WebGL | Not verified |

The mock test checks control flow. The actual doctor run checks input frames only; it does not prove voice recognition or playback quality.
