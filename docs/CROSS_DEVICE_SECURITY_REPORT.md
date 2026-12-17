# Cross-device security — Phase A

The optional remote dashboard uses HTTPS with a generated self-signed certificate, a high-entropy per-launch token and authenticated routes. The new v1 routes use the same pairing boundary. Requests without a valid paired cookie or bearer token receive HTTP 403; the test verifies this. The server is not started for normal local-only companion use.

The temporary TLS key/certificate are removed from disk after loading into the SSL context. Stopping the server removes the QR SVG that embeds the bearer token; failed QR startup also closes the bound server. A focused regression checks these files are absent at the expected points. While running, the QR and in-memory token still require local protection.

Open risks: the pairing URL embeds a bearer secret; users must keep it private. A self-signed certificate requires fingerprint verification on the phone to resist a network impersonator, which the current browser page does not automate. Tokens persist for a server launch and have no per-device scope or rotation. The deduplication window holds 256 IDs only. There is no device identity registry, revocation UI, persistent replay log, rate limit, remote audit log, synchronization encryption design or real-LAN security test. Consequently the v1 seed is **not** a production-ready cross-device trust system.

Stop the remote server to invalidate the current token. Do not expose the optional listener outside a trusted LAN or through port forwarding. Phase E/M must address these gaps before private-memory or consequential actions are offered to devices.
