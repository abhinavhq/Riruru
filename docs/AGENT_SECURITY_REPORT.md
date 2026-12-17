# Agent security — Phase A boundary review

Existing `riko/tasks.py` limits generated plans to eight command strings, previews them, ties approval to the current runtime session and expires approval after five minutes. `riko/viewer.py` binds to loopback and checks the local Host and POST Origin. `riko/senses.py` requires explicit capture leases. These code paths have local tests, but no penetration test or browser-origin threat exercise was performed in this Phase A audit.

There is **no** 5.0 multi-agent delegation engine or generated skill sandbox to approve. The planned Skill Forge and autonomous task OS must inherit the existing approval boundaries, keep generated content untrusted and be tested for permission bypass before use. Remote pairing and native-window security remain unverified. No new permission was granted in this phase.
