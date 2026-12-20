# Fortress privacy architecture — current state and limits

`riko/privacy.py` inventories and erases selected local conversation, memory, learning, profile, activity, reminder and voice-reference data. `riko/senses.py` requires explicit capture leases; browser camera and screen controls are visible. `riko/runtime.py` keeps session messages bounded in process. `.env` stores optional provider credentials locally and is ignored by Git; cloud modes can transmit user text or audio to configured providers.

Current deletion is application-level deletion, not a guarantee of secure media erasure or removal from prior backups and third-party providers. The SQLite database is not a verified encrypted vault. There is no silent telemetry in this increment. No camera, screen or microphone access was requested for Fortress tests. Future vault, retention and export work must preserve user control and require clear consent for migration or external transmission.
