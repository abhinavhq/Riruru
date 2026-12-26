# Transcendence test report

## Latest next-generation platform checkpoint

| Check | Result |
|---|---|
| Python regression suite | 140 passed, 0 failed |
| Studio JavaScript tests | 21 passed, 0 failed |
| Studio build | Passed |
| Opt-in default speaker stream | Passed on the real output device with at least 0.5 seconds of silent frames |
| Audible voice, live transcription, avatar mouth movement | Not verified |
| Visible viewer, Intel GPU performance, long-session stability | Not verified |

The speaker stream check verifies device access and frame delivery only. It changes neither system mute nor volume. The new unit test mocks the stream to verify opt-in behavior and zero-filled output. There is no measured speech latency or rendering benchmark from this batch.

| Check | Result |
|---|---|
| Python suite after migration fix | 133 passed, 0 failed |
| New source, legacy migration and memory API tests | 3 passed |
| Companion JavaScript syntax | Passed |
| Visible memory panel, physical devices, Intel GPU | Not tested in this batch |

The initial run had one test cleanup error from an unclosed SQLite connection in the test itself. That connection was closed and the full suite passed on rerun. No performance benchmark or visual screenshot was captured.

The later voice-log repair suite passed 133 Python tests, including mocked browser-result, live-information phrase and provider-error cases. No real Groq, news, crypto, avatar audio or physical microphone transaction was verified in that test run.
