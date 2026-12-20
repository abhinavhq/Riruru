# Genesis X known limitations

- The post-fix cloud failure pause has not been exercised with the physical microphone or a real provider outage.
- The viewer was announced by the live app, but a separate loopback page request timed out in this environment.
- Current headless Edge checks also time out on navigation; visible avatar, UI, native WebView2 and Intel GPU behavior remain unverified.
- No general agent scheduler, typed event bus, interactive room system, production installer or online marketplace was added.
- Cloud providers and credentials are required for configured Groq transcription and model replies; a local model must be installed/configured for offline AI.
- API authentication, plugin isolation, sensitive-data storage and asset rights remain release blockers.
