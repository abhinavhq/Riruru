# Fortress security audit — initial prioritized findings

| Priority | Finding | Evidence | Status |
|---|---|---|---|
| High | Python plugins executed during default startup | `main.py` previously called `plugins.discover()`; discovery imports each `.py` before validating its manifest | Fixed for default startup; opt-in code still runs in-process |
| Medium | Loopback API previously relied on Host/Origin without a private viewer session | `riko/viewer.py` now requires a per-run session cookie for the real viewer, strips the token from the private URL on claim, and checks local Host/Origin; `tests/test_viewer_session.py` covers denied unauthenticated and foreign-origin requests | Browser-facing gap repaired and locally tested; local processes with the user's privileges remain outside this boundary, and independent security review is open |
| Medium | Private data at rest lacks a verified centralized encrypted vault | `.env` and SQLite memory design | Open; assess Windows key management and migration before changing storage |
| Medium | Plugin manifest validation happens after import | `riko/plugins.py` executes module before reading `TOOL` | Open; opt-in only, no sandbox or signature model |
| Medium | Public package contains an asset with unknown redistribution rights | Launch preflight blocks ginkgo GLB | Open; do not distribute without clearance |
| Unrated | Prompt injection, updater, dependency and remote-network risks | No full adversarial or production deployment audit performed | Require focused tests before rating |

Severity is a local engineering priority, not an externally validated CVSS score. No external system was probed. See [FORTRESS_TEST_REPORT.md](FORTRESS_TEST_REPORT.md) for the precise verification scope.
