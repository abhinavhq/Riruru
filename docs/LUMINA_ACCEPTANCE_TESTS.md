# Lumina acceptance tests

| Gate | Required observation | Current result |
|---|---|---|
| Default privacy | Fresh state does not schedule poses or write an activity file | Python test passes |
| Manual pose | Select standing/walking/sitting and see the actual VRM motion change | HTTP/runtime test passes; live viewer observation open |
| Reopen | Automatic choice recomputes from current local time, with no background service | Deterministic Python test passes |
| User control | Disable the routine, erase saved state, and confirm no activity remains | Python test passes; browser UI reload check open |
| Interruption | Voice/user interaction can interrupt a pose without animation conflict | Not tested on actual rig |
| Resource use | Measure CPU/RAM/GPU while automatic poses are enabled/disabled | Not measured |
| Full virtual life | Real authored activities, room objects, transition quality and persistence | Not implemented |

The current slice uses existing idle/walk/sit modes only. Do not describe them as reading, sleeping, cooking or real-world events.
