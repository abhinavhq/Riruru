# Launch compatibility matrix

| Environment | Current evidence | Status |
|---|---|---|
| Windows 11 Python development checkout | Local automated suites and headless Edge viewer check | Tested as a checkout, not an installation |
| Samsung Galaxy Book 5 Pro, Intel integrated graphics, 16 GB | User-supplied system info; no physical app FPS/audio benchmark in this increment | Hardware acceptance pending |
| Native WebView2 desktop companion | `riko/window.py` and desktop unit tests | Actual window/tray/multi-monitor verification pending |
| Browser studio | Synthetic Edge smoke and one real headless VRM/wardrobe check | Partial; visual and audio acceptance pending |
| Portable edition | No self-contained runtime package | Not available |
| Offline edition | `--offline-ai` code/tests exist; local model installation required | Partial, no packaged offline variant |
| Android/paired phone | Optional remote HTTPS loopback tests | Physical phone and sync acceptance pending |

No dedicated GPU requirement was established by the code, but smooth real-time performance on the stated laptop must still be measured.
