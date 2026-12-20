# Infinity security report — initial scope

19 December 2026: this increment changes only local avatar motion arbitration. It grants no new computer, camera, microphone, plugin, network or agent permission. Fortress issues remain: forgeable loopback Host/Origin checks, in-process opted-in plugins, unverified encrypted storage and restricted or unknown-rights assets. No production security claim is made.

This is an inventory of controls and open review work, not a security certification. The local viewer binds to `127.0.0.1`; API writes check Host, Origin and JSON content type. Capture in `riko/senses.py` requires explicit leases. Learning preferences are finite and cannot grant permissions. The phone path uses optional paired HTTPS; its physical-network trust and revocation remain unverified. `riko/tasks.py` has preview/approval mechanisms but does not establish that every possible external side effect is safe.

Highest priority follow-ups: test loopback DNS rebinding/session behavior, inspect plugin isolation and imported asset handling, review credential and log redaction, verify emergency stop and data erase end to end, audit dependency vulnerabilities using an approved local/offline source, and run an isolated backup/restore test. Do not enable new remote or public integrations before those gates.
