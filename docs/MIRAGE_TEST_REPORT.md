# Mirage test report

## Mirage X compact Orchid layout checkpoint

In the compact classic viewer, the category navigation now hides when the Riruru Studio panel is closed and appears when it opens. One real headless Edge workflow passed after the change and produced `.riruru/perfection/real-viewer.png`; visual inspection shows the category bar no longer crosses the avatar's face and torso. The same workflow verified the configured 52-bone, 67,439-triangle avatar, wardrobe swap, appearance-card import/export, and synthetic activity transitions. A 2.01-second sample reported 60 frames (29.8 FPS), 677 ms task duration and 16 MiB JS heap with `--disable-gpu`. These are software-rendered values, not target Intel GPU results.

Three later attempts did not reproduce the full workflow: two timed out at Edge DevTools `Page.navigate`, and a direct-URL experiment timed out waiting for the viewer. The experiment was reverted. These failures precede the changed navigation check, so they do not establish a layout regression or a reliable browser acceptance gate. The Python suite passed 149 tests, the studio JavaScript suite passed 21 tests, and the frontend build passed. No physical voice, native window or Intel GPU test was performed.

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
