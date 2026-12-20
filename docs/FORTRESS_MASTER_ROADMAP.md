# Project Fortress roadmap

Updated 18 December 2026. Security work is sequenced by verified boundary risk.

1. **Stop implicit code execution.** Keep Python plugins off by default. Require explicit launch opt-in, then design package review and process isolation before accepting untrusted extensions.
2. **Protect local and remote APIs.** Threat-model loopback callers, token/session design, origin and host checks, remote pairing, replay, revocation and rate limits. Add contract tests before changing the viewer's many clients.
3. **Enforce action permissions.** Audit computer, file, browser and external-message tools for user-origin authorization, previews, cancellation and deterministic policy checks.
4. **Protect data.** Review secrets, approved memory, transcripts, captures, deletion, backup encryption and logging. Use operating-system backed keys when implementing a vault; no custom cryptography.
5. **Supply chain and recovery.** Validate extension/asset imports, dependency versions, release rights, signed updates, isolated restore and fault-injection tests.
6. **Hardware and long sessions.** Verify the actual desktop, voice and viewer under interrupted operations before release acceptance.

The 10.4 target scores are aspirational. No complete zero-trust or security certification is claimed.
