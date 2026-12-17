# Riruru Connect Protocol — local v1 seed

Status: **partial Phase A implementation**, not a general device protocol. The existing phone dashboard remains opt-in and serves HTTPS on a selected LAN address. Pairing uses one random bearer token per server launch. The current certificate is self-signed; the client must verify its fingerprint out of band before treating the connection as trusted. The existing pairing URL includes the token, so it must stay private.

Generated TLS key and certificate files are deleted after the server loads them. The QR SVG containing the token is removed when the server stops. The pairing link remains sensitive while the server runs.

## Implemented v1 routes

All routes require the existing paired cookie or bearer token. No v1 route is exposed without pairing.

| Route | Purpose | Response |
|---|---|---|
| `GET /api/v1/health` | Authenticated protocol health | `{"version":1,"status":"ready"}` |
| `GET /api/v1/state` | Current conversation messages, assistant name and runtime session | JSON with `version:1` |
| `POST /api/v1/command` | Submit a chat command or stop the current response | JSON with `version:1`, `accepted` and `duplicate` |

The POST body is JSON: `{"version":1,"id":"request-001","type":"chat","payload":{"text":"hello"}}`. `type` may be `chat` or `stop`. An ID is 8–64 ASCII letters, digits, `_` or `-`. Unknown versions, types and malformed payloads receive HTTP 400. Unpaired requests receive HTTP 403. A retry with an already accepted ID receives `duplicate:true` and is not submitted again. The server remembers the latest **256** IDs for the current server launch; this is bounded retry deduplication, not permanent replay protection. Legacy `/state`, `/chat` and `/stop` remain for the existing dashboard.

No WebSocket transport, device discovery, persistent offline queue, conflict resolution, multi-device synchronization, Android app, browser extension, short-lived token rotation, per-device identity, revocation UI or public remote-access service exists. Stop the optional phone server to revoke its current token. These are later roadmap tasks and must not be inferred from the v1 route name.
