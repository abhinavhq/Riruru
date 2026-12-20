# Genesis X voice engine status

The live pre-fix Lite run used Groq transcription and Kokoro speech configuration. Repeated cloud `APIConnectionError` occurred after microphone recordings, before a successful transcript/reply. `main.py` now pauses hands-free capture after two consecutive OpenAI-compatible cloud API errors during input or reply, resets after a successful answer, and leaves typed input available. The existing viewer Resume mic action can re-enable capture. No live post-fix turn, offline model, voice quality or lip timing result is claimed.
