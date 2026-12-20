# Fortress release gates

**Blocked.** The plugin default-load risk was reduced, but release security is not accepted.

| Gate | Result |
|---|---|
| Default startup avoids executable plugin import | Focused synthetic test passed |
| Explicit plugin opt-in preserves trusted local use | Focused synthetic test passed; no isolation |
| Python, Node and studio build | Passed locally |
| Local API session authentication and caller isolation | Open |
| Permission enforcement across all tools | Open |
| Encrypted credential/data/backup design and restore | Open |
| Remote pairing, revocation and replay testing | Open on physical network |
| Prompt injection, dependency and import adversarial tests | Incomplete |
| Emergency lockdown and long-session reliability | Not accepted |
| Creative asset rights and signed release package | Blocked / unavailable |

No 100/100 score or production-ready claim is assigned.
