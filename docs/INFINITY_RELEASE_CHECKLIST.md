# Infinity release checklist

19 December 2026 status: **blocked**. A passing manual-motion unit test does not close native window, physical voice, viewer, security, asset-rights, installer or long-session gates. See [INFINITY_TEST_REPORT.md](INFINITY_TEST_REPORT.md) and [INFINITY_KNOWN_LIMITATIONS.md](INFINITY_KNOWN_LIMITATIONS.md).

**Status: blocked; no 10.0 release candidate.**

| Gate | Result |
|---|---|
| Python, Node, build and synthetic browser baseline | Passed locally |
| Actual configured avatar and physical voice journey | Not verified |
| Native desktop and Android journeys | Not verified |
| Security, privacy, backup and migration acceptance | Not verified |
| Intel GPU, CPU/RAM, audio latency and sustained session | Not measured |
| Installer, signed artifacts and asset rights | Not complete; composite VRM restricted |

Release blocking tests must not be replaced by documentation or mocked outcomes.
