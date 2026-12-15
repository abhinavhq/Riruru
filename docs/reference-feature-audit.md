# Riruru feature audit — 5 December 2026

This compares the three user-provided README files (JOI, Mark LV, and the Project Riko 50K snapshot) with the current local Riruru project. A feature is **implemented** only when a working code path exists; provider credentials, hardware, or a signed-in site may still be required. **Partial** means the behavior differs materially from the reference.

## JOI reference

| Reference capability | Riruru status | Current implementation or gap |
|---|---|---|
| Cerebras chat and human-like personality | Implemented | Optional Cerebras route, editable personality, mood and response controls (`riko/llm.py`, `riko/behavior.py`, `riko/cognitive.py`). |
| Cartesia, Edge and emotion-sensitive voice | Implemented | Selectable providers and delivery controls (`riko/tts.py`). Cartesia requires its own account. |
| Wake word, Google speech input, interruption | Implemented | Local wake detection, Google/Groq/local input, optional barge-in (`riko/asr.py`, `main.py`). |
| SQLite memory and semantic recall | Implemented | SQLite facts, reminders and approved cognitive memories; Ollama semantic recall is optional. Transcript storage is opt-in. |
| Text emotion and voice adaptation | Implemented | Rule-based and cognitive emotion signals drive expression and voice delivery. No TextBlob dependency is required. |
| Offline camera/screen vision, OCR, anime and food identification | Implemented with setup | Explicit capture consent and local Ollama `gemma3:4b` analysis (`riko/senses.py`, `riko/vision.py`). No camera capture starts automatically. |
| Face recognition and presence greeting | Implemented with setup | Local OpenCV LBPH enrollment/recognition and consented presence control. Requires `opencv-contrib-python` and user enrollment. |
| Periodic screen and game comments | Implemented as opt-in | Screen observation needs an active capture lease; game and check-in controls are off until enabled. |
| Crypto, stock, RSI, market overview | Implemented with service | CoinGecko and optional Alpha Vantage (`riko/info.py`). No speculative price prediction is presented as fact. |
| Maps, nearby places, distance and travel time | Partial | Opens map searches/directions and gives OSRM estimates between named cities; it does not silently acquire precise GPS or calculate every nearby-place route. |
| Weather, news, Wikipedia and web reading | Implemented with service | Open-Meteo, Google News RSS, Wikipedia links and public-page extraction. |
| Windows control, apps, music playback controls, browser control | Implemented for supported commands | `riko/desktop.py`, `riko/system_settings.py`, `riko/browser.py`, `riko/youtube.py`. Commands need installed apps and a supported browser. |
| WhatsApp and reminders | Implemented with setup | WhatsApp drafts require a local contact mapping and a human press of Send; reminders can use Windows Task Scheduler. |
| Mate Engine avatar | Partial by design | Optional installed Mate Engine launcher exists; the default companion is the requested 3D VRM, not the separate Mate Engine binary. |
| Song creation and singing | Excluded by user request | The user previously asked to remove Riruru's music creation and singing command. Ordinary media controls remain. |

## Mark LV reference

| Reference capability | Riruru status | Current implementation or gap |
|---|---|---|
| Avatar, lip sync, acting and status | Implemented in 3D | The VRM has rigged facial expressions, five speech visemes, blinking, gaze, gestures, status and emotions. It is not Mark's software-rendered 2D head or its claimed ~50 mouth shapes/s. WebGL is required. |
| Wake word, push-to-talk, hybrid input, echo guard | Implemented | Local wake phrase, Ctrl+Space/Enter options, browser text queue and speech echo filter. |
| Self-knowledge and plugin skills | Implemented | Runtime context lists OS, tools and limitations; plugin catalog is discovered at startup. |
| Memory panel, session recap, undo, confirmation | Implemented with scope | Memory view/delete, optional transcript recap, bounded file/settings undo, and native human confirmation for power/Wi-Fi actions. |
| Video in HUD and audio ducking | Implemented with limits | Video/YouTube share the display surface and start muted; the microphone pauses while media sound is enabled. Embedded YouTube playback depends on site policy. |
| Gemini text model fallback | Implemented, configurable | Chat and grounded search now share a 10-second bounded, measured fallback path with cooldowns. The model list is configurable; nine named models are not hardcoded because availability differs by account and time. |
| Gemini Live native audio and reconnect | Implemented with service | Gemini Live supports a configured fallback and session resumption; it requires a Gemini key. |
| Instant spoken task acknowledgment | Partial | The viewer immediately shows task status, but no separate spoken acknowledgment is synthesized before every long task. |
| Device picker and session continuity | Partial | Devices are filtered and saved by name; driver latency is not actively measured with the reference's per-host-API silent probe. Live reconnect handles persist during the process. |
| Live theming, voice picker, waveform, controls | Implemented | Browser studio/HUD controls cover theme, voices, audio level and privacy controls. The layout differs from Mark's two Qt drawers. |
| Proactive briefing, topic watch and hardware | Implemented with opt-in | Local check-ins, watched headlines, morning briefing and CPU/RAM/battery readings. GPU/temperature depend on driver sensors. |
| Phone dashboard, auto-start, clipboard, files | Implemented with setup | Pairing dashboard, Windows Task Scheduler startup, opt-in clipboard panel, file commands and undo. |
| Autonomous tasks and cross-platform OS hooks | Partial | Riruru can run bounded plans of registered commands. Windows is the supported desktop target; it does not promise arbitrary desktop autonomy or equivalent macOS/Linux integration. |
| Silent automatic language memory | Partial | Speech recognition language can be set and saved; automatic language detection is not written to long-term settings without the user's choice. |

## Project Riko 50K reference

| Reference capability | Riruru status | Current implementation or gap |
|---|---|---|
| Voice → recognition → chat → speech → VRM mouth | Implemented | `main.py`, `riko/asr.py`, `riko/llm.py`, `riko/tts.py`, `riko/viewer.py`, `client/avatar.js`. Headless browser acceptance exercised the full path. |
| Faster-Whisper or Groq input | Implemented | Select `--asr local` or Groq. |
| Configurable persona/model/voice/avatar | Implemented | `character_config.yaml` plus saved controls. The configured VRM now loads directly at startup. |
| GPT-SoVITS or Fish voice | Implemented with setup | Both optional providers remain; Lite defaults to an installed Windows voice. |
| Persistent chat history | Implemented as opt-in | Privacy setting controls transcript storage. This intentionally differs from Riko's always-on history. |
| Avatar orbit, pan, zoom and studio | Implemented | Crimson Orchid studio includes wardrobe, materials, expressions, motions and export. |
| Setup checks | Implemented | Startup validates keys, voice service dependencies and the configured avatar file. |

## Remaining limits

The Mark 2D software renderer, exactly 50 mouth shapes/s, arbitrary computer operation, precise GPS, and identical macOS/Linux integrations are not present in this Windows VRM project. Some reference claims require external services, devices, paid quotas, site sign-in, or assets with separate licenses. Riruru's default composite VRM is local and Git-ignored; a fresh clone needs that file copied into place. No cloud account, camera, or microphone was activated for this audit.
