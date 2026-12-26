# RC1 verification report

**Readiness: BLOCKED.** No release candidate package was built or published.

## Verified in this batch

- The private viewer launch redirect now sends `Referrer-Policy: no-referrer` and `X-Content-Type-Options: nosniff`. The same headers cover its page and API responses. The real cross-process HTTP test checks the redirect, a clean `Location` without the token, the page, and the API response.
- The complete local Python suite passed **144 tests**. The studio JavaScript suite passed **21 tests** and the frontend build passed.
- The per-run viewer session still rejects unauthenticated reads and commands in the cross-process test.
- The real headless Edge viewer check passed twice consecutively after the initial intermittent failure. Both runs loaded the 52-bone, 67,439-triangle avatar, changed the formal outfit, exported/imported an appearance card, exercised synthetic activity transitions, and captured `.riruru/perfection/real-viewer.png`. The two 2.02-second samples each reported 61 rendered frames (30.2 FPS). Edge was launched with `--disable-gpu`; these are software-rendered samples, not target Intel GPU measurements.

## Failed or pending release gates

| Gate | Result | Evidence or next check |
|---|---|---|
| Creative-asset redistribution | BLOCKED | `tools/release_preflight.py` reports unknown rights for tracked `client/studio/assets/ginkgo-barrette.glb`. Do not distribute it without rights clearance or a validated replacement. |
| Physical voice, speaker, wake word and lip sync | PENDING | No saved `.riruru/alpha-acceptance.json` result exists. The doctor stream tests do not verify audible speech. |
| Current visual workflow | PARTIAL | Two consecutive headless Edge workflow runs passed and a screenshot was inspected. An earlier run timed out at appearance-card export; the native window and target Intel GPU remain unverified. |
| Clean installation, update rollback and uninstallation | PENDING | No isolated install or installer validation performed. |
| Security review | PENDING | Session protection and response headers are tested, but preview handoff, same-user local process exposure, plugin isolation, remote access and credential handling require further review. |
| Target hardware performance and long-session stability | PENDING | No Intel GPU, voice latency, battery or 15–120 minute soak measurement from this batch. |

The next independent implementation task is to verify the native viewer and physical audio on the target laptop, while resolving asset rights and reviewing the remaining security boundaries. The user can run `main.py --alpha-acceptance --alpha-report .riruru/alpha-acceptance.json` for physical checks. See [next task](NEXT_TASK.md) and [Beta acceptance](BETA_ACCEPTANCE_REPORT.md).
