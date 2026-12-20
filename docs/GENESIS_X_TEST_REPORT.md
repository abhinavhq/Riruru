# Genesis X test report

19 December 2026:

| Check | Result |
|---|---|
| Pre-fix live Lite run | Started and listened; repeated Groq/OpenAI-compatible `APIConnectionError` after recordings |
| Post-fix cloud guard tests | 2 passed, using synthetic API exceptions |
| Full Python regression | 126 passed |
| Studio JavaScript regression | 21 passed |
| Studio build | TypeScript check and bundle passed |
| Release preflight | Failed closed as expected: ginkgo barrette GLB redistribution rights unknown |
| Python compilation and diff whitespace | Passed |
| Post-fix physical microphone, provider recovery and Resume mic | Not tested |
| Real avatar/browser, native WebView2, Intel GPU | Not verified; existing access/navigation blockers |

The guard tests verify threshold/reset and provider/phase boundaries. They do not prove real network recovery or speaker playback.
