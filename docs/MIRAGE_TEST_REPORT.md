# Mirage test report

19 December 2026:

| Check | Result |
|---|---|
| `node --check client/studio/performance.js` | Passed |
| Node studio regression | 20 passed |
| Studio TypeScript/build | Passed |
| Real configured VRM in headless Edge | Failed before rendering: DevTools `Page.navigate` timeout; renderer fallback task provider error in stderr |
| Physical voice, native window and Intel GPU | Not tested |
| Reduced-motion visual comparison | Not tested; browser access gate open |

The browser test harness has bounded timeouts. Its failure is not evidence of a rendering or motion success. No new Python production code was changed in this increment.
