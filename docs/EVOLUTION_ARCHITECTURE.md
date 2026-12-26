# Evolution architecture increment

The optional microphone probe extends the existing read-only doctor path in `riko/doctor.py`; it does not create a second audio engine. `main.py` exposes the flag. `sounddevice.InputStream` is opened only for the explicit probe, counts frames without copying them, and closes through its context manager. The normal voice pipeline remains `riko/asr.py` → `riko/llm.py` → `riko/tts.py` → `riko/viewer.py`.
