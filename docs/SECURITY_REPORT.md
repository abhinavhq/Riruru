# Local viewer security checkpoint

## Nexus Prime pairing certificate fingerprint

The optional phone dashboard now reports the actual loaded TLS certificate's SHA-256 fingerprint in the PC terminal and private viewer pairing panel. A loopback HTTPS regression fetched the served certificate and matched its digest to `remote.details()`. This enables out-of-band comparison on a phone but does not establish that a physical user performed it or that the LAN is trusted.

## Nexus Prime P0: phone command origin

The opt-in HTTPS phone server now requires JSON POST content and checks browser origins before executing `/chat`, `/stop` or `/api/v1/command`. Cookie-only commands require the dashboard's exact origin. Explicit bearer-token clients may omit `Origin`, while a declared foreign origin is rejected. The new loopback HTTPS regression verified absent/foreign origins and a non-JSON body cannot queue a cookie-based command; a same-origin JSON request still queues it. Certificate trust on a real phone and LAN threat testing remain unverified.

## Apex P0: release path containment

The release preflight now rejects tracked symlink files and paths whose parent links resolve outside the checkout. A Windows regression creates both cases and confirms the preflight reports `unsafe release symlink` instead of reading the external file. This protects the proposed release inventory from following linked paths into private locations. It does not attest creative-asset rights or prove a packaging tool uses this exact inventory.

## Omniscience P0: voice playback state

The `/done` POST changes a voice clip's playback state. It now requires an explicit local viewer `Origin`, matching the protected control routes. The HTTP regression sends missing and foreign origins for the active clip and confirms both receive 403 without finishing playback; a local-origin report still completes the clip. This closes one cross-origin state-change path. It does not establish complete same-user process isolation.

## Hyperion P0: static asset access

The session-protected viewer previously served files under `client/` without a session. This included JavaScript, model VRMs, studio catalog data and wearable assets. The viewer now checks the per-run session on every GET, including static files. The private launch URL still claims a session and redirects to a clean URL. The preview handoff route remains separate for the existing studio-to-voice startup workflow.

The cross-process regression in `tests/test_viewer_process.py` confirms three static paths return HTTP 403 without a session and a claimed session can load `avatar.js`. It also checks API access and the launch redirect. The full local suite passed 147 Python tests, 21 studio JavaScript tests and the frontend build. These are local software checks, not an independent security review.

## Hyperion P0: preview shutdown and port ownership

The standalone studio's unauthenticated loopback handoff exposed a token that allowed a second process to stop it. That endpoint and the automatic handoff are removed. Starting Lite while the studio occupies the port now exits with instructions to stop the studio with Ctrl+C; it does not terminate the existing process. The cross-process test also caught a Windows socket issue: `SO_REUSEADDR` let a second viewer bind the occupied port. `_ViewerServer` now disables reuse and requests `SO_EXCLUSIVEADDRUSE` on Windows. The test launches a second viewer process and confirms it fails while the original remains alive.

Remaining issues: session cookies are scoped to the loopback host rather than a port, and another same-user process can still interact with the browser or local environment. A hostile local process is outside the protection demonstrated by these tests. Independent review is required before release.
