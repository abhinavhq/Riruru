# First Light prioritized backlog

| Priority | Issue | Dependency / measurable closure |
|---|---|---|
| P0 | Local API lacks independent session authentication | Add backend enforced session control, then verify unauthorized requests cannot read private state or execute commands. Required before wider distribution. |
| P0 | Tracked barrette asset has unknown redistribution rights | Establish a license or replace it with an original redistributable asset; rerun release preflight. |
| P1 | Live voice and avatar playback are unverified | With a visible viewer, record one real utterance, transcription, audible reply, mouth movement, timing, and failure behavior. |
| P1 | Earlier cross-process viewer timeout has no root cause | The new repeatable test passes. If it recurs, capture process logs, port owner, HTTP error, browser console, and firewall state. |
| P1 | Native overlay and Intel GPU behavior are unverified | Run the physical checklist and record screenshots plus FPS, CPU and RAM under Lite mode. |
| P2 | Long-session reliability is unmeasured | Run 30-minute and one-hour sessions, record memory trend and failures. |

Dependencies: a reachable viewer precedes visible avatar and lip-sync verification; those precede visual refinement claims. Authentication and asset rights precede release packaging. Hardware measurements precede performance claims.
