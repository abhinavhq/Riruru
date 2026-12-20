# Lumina test report

19 December 2026:

| Check | Result |
|---|---|
| Existing Aura baseline | 122 Python and 20 Node tests passed; TypeScript/build passed |
| Configured-avatar activity browser check | Added synthetic HUD walk/speech-hold/resume/disable assertions; **not reached** because Edge DevTools `Page.navigate` timed out |
| Studio synthetic browser smoke | Also timed out on Edge DevTools navigation in Aura run |
| Physical microphone, speaker, camera, native WebView2 | Not tested |
| Intel GPU and long-session activity performance | Not measured |

Edge stderr mentioned a renderer fallback task provider error during the failed navigation. The tests now have bounded DevTools timeouts so this failure is visible. No actual voice, screen or camera integration was exercised.
