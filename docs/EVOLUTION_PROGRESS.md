# Evolution progress

Initial batch: added an explicit `main.py --doctor --doctor-mic-test` option. It opens the default microphone, counts at least half a second of frames, then closes the stream. Samples are neither retained nor transmitted. The default `--doctor` remains non-recording. A mocked regression test confirms opt-in behavior.

Actual run on this machine: the capture check passed. Read-only device enumeration listed eight input and eight output devices; that enumeration alone does not verify playback. Full regression after the change: **139 Python tests and 21 studio JavaScript tests passed; the frontend build passed**. Groq transcription, speaker output, speech latency and avatar lip sync were not tested in this batch.

Next: perform a real short speech transcription and speaker/avatar playback check with visible viewer access, then fix any observed failure. The in-app browser previously timed out connecting to `127.0.0.1:8080`, even though the same-process viewer HTTP probe passed. Asset-rights and local API authentication release gates remain open. No push or release was made.
