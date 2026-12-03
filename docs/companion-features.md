# Integrated Riruru companion

Riruru uses the existing Gothic Automata VRM fitting library for her main voice companion, studio and optional desktop window. Her rig, expressions, outfits and integrations share one browser viewer.

## Start

```powershell
cd D:\riko_project-main\riko_project-main
.\.venv\Scripts\python.exe main.py
```

`lite_default: true` is configured for this Windows laptop. The command opens the avatar page automatically, selects lightweight speech/rendering and listens for **Hey Riruru**. Click **Greet Riruru** once in the opened page to allow browser audio. One wake phrase starts a conversation. Say **Go to sleep** to end it. Ctrl+C exits.

`main.py --lite` remains supported. Use `--full` to select non-Lite rendering and the speech services from the character config. A look saved in the studio restores on the same browser origin. Crimson Noir is the fresh-browser default. Gothic Automata, Midnight Elegance, Soft Cherry and Cyber Noir remain selectable.

| Mode | Command |
|---|---|
| Main companion | `main.py` or `main.py --lite` |
| Character editing | `main.py --studio` |
| Typed browser chat | `main.py --text --viewer` |
| Terminal chat | `main.py --text` |
| Enter to record | `main.py --lite --push-to-talk` |
| Hold Ctrl+Space | `main.py --lite --hotkey` |
| Spoken interruptions with a headset | `main.py --lite --barge-in` |
| Native streaming voice | `main.py --lite --live` |
| Floating desktop window | `main.py --desktop` |
| Run without opening a browser | Add `--no-browser` |
| Morning briefing | Add `--briefing` |

Use the project Python executable before each command. Browser audio needs a user gesture after a new page opens. Physical microphone capture, cloud transcription and reply generation still depend on their devices, network and provider quotas.

## Controls

Open **companion tools** beside the avatar status. It contains typed chat, conversation/tool output, stop speech, microphone pause, memory, voice settings, audio-device selection, clipboard tools, telemetry, phone pairing, room import and VR.

Voice and typed messages use the same serialized command loop. Text can interrupt an idle wake-word, Enter or hotkey wait. Device preferences save by name and apply between turns. Windows speech rate/pitch and Edge voice are adjustable. Browser audio continues to use the browser's output device. Check-ins, gaming notices, clipboard watching, local semantic memory, native background reminders and login startup are configurable features.

Preferences, pairing material, topic watches and recoverable deleted files live in the ignored `.riruru` directory. SQLite memory and conversation history remain in their existing ignored files.

## Commands

| Say or type | Result |
|---|---|
| What's the time? / What's the timing? Bangalore | OS clock and explicit timezone conversion |
| How's the weather? / What's the temperature in Mumbai? | Verified Open-Meteo data |
| Open Brave browser and search Discord | Browser selection plus search |
| Control website wikipedia in Brave | Isolated browser window with DOM controls |
| Click link LABEL / Click button LABEL | Clicks one exact visible matching element |
| Type TEXT into FIELD | Fills one field matching its name, placeholder or accessible label |
| Search this site for QUERY | Uses one visible search field in the controlled window |
| Research SUBJECT / Compare SUBJECT / Price search SUBJECT / News search SUBJECT | Grounded Gemini search when configured, otherwise public sources and page excerpts |
| Load document PATH / Ask document QUESTION | Local text, PDF and DOCX reading with source-grounded answers |
| Summarize file PATH / Read file PATH | Document processing |
| Write file PATH containing TEXT | Writes text, with previous content available to undo |
| Move file SOURCE to TARGET / Rename file SOURCE to NAME | Moves or renames an explicit file |
| Copy file SOURCE to TARGET / Create folder PATH | Copies or creates without overwriting a destination |
| Delete file PATH | Moves a file to Riruru's recovery folder |
| Organize my desktop / Undo | Groups desktop files by extension, with a move journal |
| Set volume to 35 percent / Brightness up / Dark mode | Windows settings with read-before-write undo |
| Toggle WiFi / Shutdown / Restart | Native human confirmation before the action |
| Summarize my clipboard / Explain my clipboard / Fix my clipboard | Acts on copied text |
| Translate my clipboard into Hindi | Translates the selected copied text using the configured chat provider |
| Switch to Gothic Automata / Switch to Crimson Noir | Changes the main model's preset |
| Set hair to Silver bob / Set outfit to cyberpunk | Selects fitted meshes |
| Remove blindfold / Wear locket / Set animation to sit | Accessory and animation control |
| Read this / Describe the scene / Which character is this | Analyzes the shared camera, screen or image and queues a spoken result |
| Hardware status / Battery status | CPU, RAM, disk and available battery readings |
| Watch news about TOPIC / Stop watching news about TOPIC | Daily topic monitoring while the process runs |
| Morning briefing | Time, previous-session topic recap, news and configured-city weather |
| Use playful mode / Use professional mode | Persistent personality selection |
| Rename yourself to NAME | Changes display/prompt identity and adds the new name as a wake phrase |
| List plugins | Lists discovered user-authored skills |
| Do these tasks: GOAL | Plans up to eight supported steps and executes them through the same command handlers |

The existing app launchers, YouTube controls, browser shortcuts, notes, timers, reminders, maps, finance, emotions, screen sharing, local face recognition and custom voice providers remain available. **Show commands** lists the original commands. A controlled window has its own temporary browser profile. Sign in directly in that window when a site requires an account.

File undo checks for later changes before restoring files. Copied files are removed only when unchanged, folders only while empty, and delete operations retain the original file in recovery. Undo history lasts for the running process. Overwrites are limited to 1 MB for retained content. Document input is limited to 10 MB and a 30,000-character excerpt.

## Optional services

Install the optional integrations with the existing uv tool.

```powershell
uv sync --extra companion --extra desktop
```

| Integration | Configuration |
|---|---|
| Default Groq chat | Existing `OPENAI_API_KEY` containing the Groq key, `model` and `fallback_models` |
| Groq transcription | `GROQ_API_KEY` |
| Cerebras | `CEREBRAS_API_KEY`, optional `cerebras_model` |
| OpenAI chat | `llm_provider: openai`, real OpenAI key in `OPENAI_API_KEY`, model IDs available to that account |
| Local Ollama chat | `llm_provider: ollama`, `ollama_model` naming an installed text model |
| Gemini text fallback | `GEMINI_API_KEY`, optional `llm_provider: gemini` and `gemini_text_models` list |
| Gemini native audio | `GEMINI_API_KEY` and `--live`; optional `gemini_live_model`, `gemini_live_fallback_model` |
| Grounded search | `GEMINI_API_KEY`, optional `gemini_search_model`; `grounded_search: false` selects public-search fallback |
| Cartesia | `CARTESIA_API_KEY` and `CARTESIA_VOICE_ID` |
| Fish Audio | `FISH_API_KEY` and existing Fish config |
| GPT-SoVITS | Existing local service, reference audio and config |
| Local vision and OCR | Ollama running with `gemma3:4b` installed |
| Local semantic memory | Ollama with `nomic-embed-text`; enable the checkbox in settings |
| Face recognition | OpenCV contrib from the companion extra, plus at least three local enrollment samples |
| Stocks | `ALPHA_VANTAGE_API_KEY`; daily prices are labelled with their reported date |
| Mate Engine | Installed application and `RIRURU_MATE_ENGINE_EXE`, then `--mate-engine` |

The standard Groq/Cerebras ladder records successful response durations and uses cooldowns for failures. Model IDs and access change independently of the project. Configure only IDs available to your accounts. The code supports a configurable ladder and separate Live fallback. The source README's nine-model timing measurements are specific to its application.

Gemini Live streams microphone audio after activation and streams PCM output to the avatar or fallback speakers. It retains session-resumption handles across reconnects, preserves recent conversation during voice changes, and uses context compression. Five voice choices are exposed in settings. With wake-word mode it returns to local wake listening after inactivity. Spoken interruption is intended for headset use.

Live configuration follows the [official capabilities guide](https://aistudio.google.com/docs/live-api/capabilities) and [session management guide](https://aistudio.google.com/docs/live-api/session-management).

Semantic embeddings are generated locally and cached for saved facts. If Ollama is unavailable, keyword retrieval stays available and the service receives a retry cooldown. Facts are retained independently of the prompt budget. Familiarity and time-of-day context influence conversation style. Statements about preferences and habits can be stored as facts.

## Messaging and phone dashboard

**Draft WhatsApp message to mom saying TEXT** opens a prefilled draft. For controlled sending, use **Open WhatsApp messaging**, sign in directly, then **Send WhatsApp message to mom saying TEXT**. The contact must be in `RIRURU_WHATSAPP_CONTACTS`. Riruru asks for native human confirmation before pressing Send. Delivery still depends on WhatsApp.

Telegram sending uses `TELEGRAM_BOT_TOKEN` and `RIRURU_TELEGRAM_CONTACTS`, containing recipient chat IDs. Recipients must have started the bot. A native confirmation is required before the request is sent.

**Enable remote dashboard** starts the optional HTTPS server on the computer's LAN address. Open **Phone and startup → Show pairing QR** in companion tools, then scan it from a phone on the same network. The private link is also printed in the terminal. The locally generated certificate is self-signed, so the phone may request trust confirmation. Re-pair after a dashboard restart. The link grants command access to the running companion. **Disable remote dashboard** stops it.

**Enable auto start** registers a current-user Windows login task. **Disable auto start** removes it. The background-reminders checkbox registers individual Windows tasks for newly created reminders. When registration fails, Riruru reports that the app must stay running. Task registration can depend on Windows permissions.

## 3D and visual behaviour

The browser retains the rigged Gothic Automata and Crimson Noir models, studio presets, modular clothing and accessories, expression blending, eye contact, breathing, spring motion and VRM/GLB export. See the [character studio guide](../client/studio/README.md).

The companion uses actual voice energy and frequency bands, plus estimated transcript articulation, to drive five visemes. Mouth movement is approximate. The browser verification checks active expression weights during real Windows speech. Idle, walk and sit previews use procedural poses.

The optional desktop host opens the same viewer in a floating window. Room import accepts a static, self-contained GLB in metres. Enter VR requires a WebXR-compatible browser and headset. Avatar export includes the character, and room geometry belongs to the scene.

## Verification and boundaries

Run the Python suite from the repository root.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Run the studio suite and responsive controls checks.

```powershell
cd client\studio
npm ci
npm test
npm run build
npm run test:ui
```

Run the optional real-audio browser check from the repository root.

```powershell
uv run --isolated --no-project --python 3.12 --with playwright python tools/verify_companion_browser.py
```

The last command uses installed Edge, an isolated local server, a simulated waiting microphone and actual Windows speech synthesis. It checks Crimson Noir, all five preset exports/reimports, PNG capture, a typed clock command, browser audio playback and nonzero visemes. System-changing commands, messaging, scheduled-task registration and external API routes use mocks in the unit tests.

External cloud services, a real microphone recording, a physical phone/headset and every native device/driver are separate integration checks. Required credentials, sign-in sessions, local Ollama models and hardware are supplied by the operator. Native desktop settings and scheduled tasks currently target Windows. Other operating systems retain the Python/browser components, while equivalent native automation adapters would need further implementation.

The source briefs' software-only holographic head and Qt-specific video pipeline are represented by the requested rigged 3D VRM and browser media surface. Hand-sculpted AAA art, phoneme-aligned lip sync, full fabric simulation and arbitrary unsupervised computer tasks remain outside this build. The feature brief's timing and unlimited-free-service claims are properties of external services and operating conditions.
