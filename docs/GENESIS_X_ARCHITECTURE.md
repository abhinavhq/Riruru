# Genesis X architecture

The current app has one Python runtime, a loopback viewer, separate companion and studio UIs, a VRM renderer, local SQLite and optional external providers. This increment changes the existing `main.py` voice loop: a small failure guard counts consecutive cloud transcription/reply API failures and pauses hands-free microphone capture after two. Typed viewer input remains available while muted; the existing Resume mic control can re-enable capture. No new event bus, agent scheduler or database was introduced.
