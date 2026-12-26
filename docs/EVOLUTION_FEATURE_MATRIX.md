# Evolution feature matrix

| Capability | Status | Evidence or gate |
|---|---|---|
| Opt-in default-microphone frame capture | VERIFIED | Actual `--doctor-mic-test` run and mocked regression |
| Groq speech transcription | IMPLEMENTED_UNVERIFIED | Live transcription was not exercised here |
| Speaker and avatar audio playback | IMPLEMENTED_UNVERIFIED | Device enumeration only; visible viewer still unreachable here |
| Viewer page/state HTTP within one process | VERIFIED | Absolute doctor check passed |
| Visible browser and WebGL avatar | BLOCKED | In-app browser timed out; target-laptop browser check open |
| Generative character and world pipeline | PLANNED | No compatible asset-generation-to-VRM acceptance path |
| Public package | BLOCKED | Asset rights, authentication and installer gates open |

Each status applies only to the named capability. See [Absolute feature matrix](ABSOLUTE_FEATURE_MATRIX.md) for prior scope.
