# Aurora test report

| Check | Result |
|---|---|
| API GET foreign Origin and local Origin regression | 4 focused control API tests passed |
| Full Python suite | 142 passed, 0 failed |
| Studio JavaScript suite | 21 passed, 0 failed |
| Studio TypeScript and build | Passed |
| Real headless Edge viewer, before security edit | Passed once; screenshot captured; 60 frames in 2.01 seconds |
| Subsequent Edge checker runs | Failed to receive a `Page.navigate` DevTools reply within 30 seconds; no new screenshot or browser acceptance claimed |
| Physical voice, native window, target Intel GPU | Not tested |

The Edge run used software rendering and synthetic activity events. The latest API change is covered by HTTP integration tests, but the full visual workflow has not passed after that edit.
