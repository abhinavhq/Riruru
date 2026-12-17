# Riruru 5.1 progress

Updated 16 December 2026. **Phase A is partial.** The existing `riko/remote.py` phone dashboard was audited and extended with paired HTTPS `/api/v1/health`, `/api/v1/state` and `/api/v1/command`. The command envelope has version validation and a bounded 256-ID deduplication window. Existing routes remain supported.

The new integration test verifies an unpaired request fails, a paired chat submits once on retry, and an incompatible version is rejected. The full local suites passed **109 Python tests** and **14 Node tests**. These tests use loopback and a test-only certificate context; they do not establish a secure real-phone connection or Android compatibility. No new network listener is enabled by default.

Follow-up security repair: temporary TLS key/certificate files are removed as soon as the SSL context loads, and the QR file containing the pairing token is removed when the server stops. QR startup failure now closes the bound server. The new failure-path regression passed, and the Python suite passed **110/110** after this change. Live LAN trust remains unverified.

No Nexus phase is complete. No commit, push or release was made.
