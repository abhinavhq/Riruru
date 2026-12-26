# First Light evidence matrix

Statuses describe the listed acceptance criterion only; they are not overall project completion percentages.

| Capability | Status | Evidence or remaining check |
|---|---|---|
| Studio HTTP page and state across processes | VERIFIED | `tests/test_viewer_process.py` and a separate local `main.py --studio --no-browser` run returned HTTP 200 for both routes. |
| Default microphone stream access | VERIFIED | Opt-in half-second doctor capture passed locally; samples were discarded. |
| Default speaker stream access | VERIFIED | Opt-in half-second silent output passed locally. |
| Speech recognition and audible playback | IMPLEMENTED_UNVERIFIED | No live utterance or heard output verified in this batch. |
| Visible avatar rendering and lip synchronization | IMPLEMENTED_UNVERIFIED | No visible WebGL session or synchronized speech capture. |
| Native Windows overlay | IMPLEMENTED_UNVERIFIED | Unit tests exist; physical window behavior needs a manual check. |
| Independent local API session authentication | PARTIAL | Loopback host and POST Origin checks exist; independent session auth is open. |
| Redistributable default asset set | BLOCKED | Tracked barrette redistribution rights remain unknown. |
| First Light's proposed new creative and automation features | PLANNED | No implementation or verification claimed. |
