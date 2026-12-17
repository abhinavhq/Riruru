# Nexus developer API status

No public SDK is shipped. The current v1 seed is an **internal, optional, paired LAN API** documented in [CONNECT_PROTOCOL.md](CONNECT_PROTOCOL.md). It supports authenticated health/state reads and bounded chat/stop commands only. It has no WebSocket, MCP tools, Python or TypeScript SDK, extension registration, public compatibility guarantee or deprecation policy.

Do not expose this server to the public internet or hand its pairing URL to an untrusted client. Memory and system-operation APIs are intentionally absent from the v1 seed. A future SDK requires scoped credentials, revocation, transport trust, rate limits and compatibility tests before release.
