# Riruru

**Optional Freefall handoff:** Riruru can send an explicit text task to an
installed Freefall Windows client in dry-run, guide, or app-scoped background
mode. An isolated Freefall Python install can run full-screen dry runs and
explicitly confirmed live tasks without the Windows client. Say
`Freefall status` for availability. Installation,
consent, and model setup are separate. See [Freefall integration](docs/FREEFALL_INTEGRATION.md).

**An expressive 3D anime companion with voice conversation, a customizable VRM avatar and Windows assistant tools.**

Riruru combines a Python companion backend with a local browser character studio. Talk to her using **Hey Riruru**, type in companion tools, customize her appearance, and export the selected character as VRM or GLB.

**Current development checkpoint:** The Transcendence batch labels saved memories by source and repairs named-browser search follow-ups, live news and crypto request routing. A browser search prints a numbered result list; “open first link” opens the first **listed** result in the selected browser. The visible browser order can differ. The Omega reliability batch handles wrapped cloud failures and repeated input errors. The Absolute batch adds a temporary viewer HTTP diagnostic and tests simulated two-error microphone pause and Resume mic behavior. The Evolution batch adds an opt-in short microphone capture check; it passed locally without saving audio. The latest Transcendence batch adds an opt-in silent speaker stream check, which passed on the default output device. The First Light cross-process studio test passed. Aurora rejects API reads that explicitly declare a foreign Origin. Beta adds a per-run private viewer session; open the `[avatar]` link printed at startup if the browser does not open automatically. The local automated suite passed 147 Python and 21 studio JavaScript tests. Audible speech, visible avatar rendering, the live provider journey and public release gates remain open. RC1 and Stable Edition remain blocked; see [Stable release gate](docs/STABLE_RELEASE_GATE.md). See [Transcendence progress](docs/TRANSCENDENCE_PROGRESS.md) and its [test report](docs/TRANSCENDENCE_TEST_REPORT.md).

Horizon 10.5 adds local appearance-only character cards in Crimson Orchid Studio's **Saved Looks**. Cards do not carry memories, credentials, permissions, prompts, or imported wearables. This is not a community service or public beta. See the [creator guide](docs/HORIZON_CREATOR_GUIDE.md) and [release gates](docs/HORIZON_RELEASE_GATES.md).

Fortress 10.4 changes plugin startup: Python plugins are disabled by default. Use `--enable-plugins` only for trusted local code; enabled plugins still run in-process. See the [Fortress security audit](docs/FORTRESS_SECURITY_AUDIT.md) for remaining risks.

Launch 10.3 has begun with a fail-closed release preflight. Public packaging is currently blocked by an asset with unknown redistribution rights; no installer or release candidate exists. See the [Launch checklist](docs/LAUNCH_RELEASE_CHECKLIST.md).

Velocity 10.2 begins with a measured Lite-mode refinement: the avatar's pose, physics and rendering pause while local media covers the canvas, then resume when shown. See [Velocity benchmarks](docs/VELOCITY_BENCHMARKS.md) for headless results and target-laptop limits.

Perfection 10.1 is a quality pass. A real headless Edge check now loads the configured VRM and verifies one wardrobe mesh swap; the compact Orchid studio layout was refined after screenshot review. Physical voice and target-laptop performance remain open. See [Perfection quality report](docs/PERFECTION_QUALITY_REPORT.md).

Infinity 10.0 is a consolidation effort, not a stable release. Local regressions and the synthetic studio browser smoke pass; real avatar, audio, hardware and distribution gates remain open. See [Infinity progress](docs/INFINITY_PROGRESS.md) and the [release checklist](docs/INFINITY_RELEASE_CHECKLIST.md).

Aurora 9.0 has begun with a Character Director that pauses optional walk/sit activity while Riruru listens, thinks or speaks, then restores the pose. Live avatar, audio and hardware acceptance remain open; see [Aurora progress](docs/AURORA_PROGRESS.md).

The first Synapse 8.0 increment adds explicit local response preferences, feedback, rollback, and erase controls. It changes prompt instructions, not model weights. The broader roadmap remains in progress; see [Synapse progress](docs/SYNAPSE_PROGRESS.md).

The **Emotion & Behavior Studio** adds simulated moods, personality controls, 55 supported expression blends, native Windows speech timing and opt-in awareness controls. See the [implementation report and limitations](docs/behavior-upgrade.md).

The expanded **Cognitive & Emotion Studio** also includes fictional character preferences, personality profiles, approved memory categories, bounded character development and a validated conversational response protocol. Full transcript storage is now opt-in. See the [cognitive architecture report](docs/cognitive-upgrade.md).

The project extends [Project Riko](https://github.com/rayenfeng/riko_project). Its existing voice loop, character identity and rig remain the foundation of this version.

The [JOI, Mark LV and Riko feature audit](docs/reference-feature-audit.md) records what is implemented, what needs setup and the remaining differences.

The [Riruru 3.0 implementation tracker](docs/riruru-3-roadmap.md) records phase-by-phase coverage, acceptance gates and asset or hardware blockers from the new transformation brief.

**Riruru 3.0 status:** Work is in progress. This update adds an optional local AI route and approval before model-generated multi-step plans run. The full brief still needs licensed avatar assets, additional motion and interface work, and testing with the target laptop's microphone, desktop window and optional services. The tracker lists each remaining gate.

**Project Elysium (Riruru 4.0):** Phase 1 is underway. The [master roadmap](docs/ELYSIUM_MASTER_ROADMAP.md), [progress report](docs/ELYSIUM_PROGRESS.md) and [exact next task](docs/NEXT_TASK.md) track the sequential build and its open acceptance criteria.

The current local regression checkpoint passed **192 Python tests**, **25 studio JavaScript tests**, the JavaScript syntax check, and the studio build. Math Studio calculates bounded exact arithmetic and saves verified JSON only when requested. Developer Studio searches local source with file and line references and prepares exact-text Python or Markdown edits for a separate Apply action. Python syntax and file hashes are checked; project-specific tests still need to be run after any applied edit. The configured avatar and two outfit choices rendered in an earlier visible in-app browser check, but voice/lip sync, native desktop, microphone/speaker and graphics performance still need verification. See the [Elysium Infinite progress report](docs/ELYSIUM_INFINITE_PROGRESS.md).

Ascension's first repair closes an engineering-history erasure gap: clearing that history now revokes prepared source edits, including through the local Privacy API. See the [Ascension progress report](docs/ASCENSION_PROGRESS.md) for verification and remaining limits.

Infinity OS now has a small local Workspace for Math Studio, Developer Studio and Memory. Its selected tool survives a browser reload, and submitted searches cover bounded local records from those tools. It runs inside the existing Companion viewer; see the [Infinity OS progress report](docs/INFINITY_OS_PROGRESS.md) for tested journeys and limits.

Paragon adds a six-case offline Math Studio evaluation with explicit result persistence; it is a narrow quality baseline, not an AI or hardware certification. Eternity Prime adds an explicit, unencrypted SQLite memory snapshot and verification command. It does not yet back up every Riruru store or restore data. See the [Paragon baseline](docs/PARAGON_BASELINE.md) and [Eternity Prime progress](docs/ETERNITY_PRIME_PROGRESS.md).

**Nexus 5.1 status:** an optional paired phone dashboard now has a small [versioned Connect Protocol seed](docs/CONNECT_PROTOCOL.md) for health, state and bounded chat/stop commands. Android, browser extensions, WebSocket synchronization and a public SDK are not implemented; see the [Nexus Phase A report](docs/NEXUS_REPORT.md).

**Genesis 5.2 status:** [Phase A](docs/GENESIS_REPORT.md) added a read-only local VRM/GLB [asset rights inventory](docs/ASSET_LICENSES.md). New character generation and original music/film pipelines are not implemented. A limited persistent project task and checkpoint slice was added later under [Chronos Infinity](docs/CHRONOS_INFINITY_PROGRESS.md); it is not a creative project generator.

**Harmony 5.4 status:** [Phase A](docs/HARMONY_REPORT.md) repaired a speech interruption race and assembled an evidence-based [feature coverage matrix](docs/FINAL_FEATURE_COVERAGE.md). No production release or complete user journey is claimed.

**Aether 6.0 status:** [Phase 0](docs/AETHER_PROGRESS.md) has a verified local baseline and a [dependency-aware roadmap](docs/AETHER_MASTER_ROADMAP.md). The studio browser smoke passes at mobile and desktop sizes; the actual avatar, physical voice, device sync and release journey still need live verification.

**Lumina 7.0 status:** the first [opt-in avatar activity slice](docs/LUMINA_PROGRESS.md) supports persistent standing, walking and sitting poses with an optional local-time routine. It uses the existing VRM motions; live visual verification and broader virtual-life features remain open.

## Current capabilities

| Area | Included functionality |
|---|---|
| Conversation | Wake-word activation, follow-up conversation, typed chat, optional Enter or Ctrl+Space recording, configurable personality and opt-in persistent history |
| Speech | Local or cloud transcription; installed female Windows speech; configurable Edge, Cartesia, Fish Audio and GPT-SoVITS providers |
| Voice timing | Optional local Kokoro speech with timed mouth cues; audio-driven mouth movement for other voices |
| 3D character | Genuine rigged VRM 1.0 avatar, expression blending, blinking, eye contact, breathing, spring motion and audio-reactive mouth movement |
| Customization | Five presets, nine hair cuts with independent fringes, nine facial sculpt controls, makeup, iris colors, clothing materials and accessories |
| Character studio | Orbit/pan/zoom, five camera views, eight lighting palettes, graphics resolution controls, screenshot capture, fullscreen and automatic rotation |
| Persistence and export | Undo/redo, local preset library, JSON looks, fitted wearable GLB import, and VRM/GLB export with output reloading |
| Web tools | Search, website-name resolution, browser selection, public-page reading/scraping, controlled-site interaction and YouTube controls |
| Personal tools | Notes, SQLite memory, timers, reminders, document reading, supported file operations, undo and morning briefings |
| Windows tools | Supported app launchers, media shortcuts, volume/brightness settings, hardware readings and optional login startup |
| Freefall bridge | Explicit text handoff to the Freefall Windows client; source Python fallback for full-screen dry runs and confirmed live tasks, with Freefall's safety checks |
| Optional integrations | Gemini Live audio/search, local Ollama chat/vision/semantic memory, messaging, phone dashboard, floating desktop window and WebXR |
| Privacy controls | Pause the microphone, keep transcript storage off by default, inspect and erase local data, and authorize camera or screen capture per session |

Features that depend on a provider, installed application, sign-in session or device require that integration to be configured. Riruru handles supported commands; arbitrary autonomous computer operation is outside the current implementation. Song creation and singing commands are not included.

## Requirements

- **Windows 11** for the documented Lite setup and native desktop controls.
- **Python 3.11+**, installed directly or managed by `uv`.
- A browser with WebGL support. Current browser integration checks use Microsoft Edge.
- A microphone for voice input and an installed female Windows speech voice for `--tts windows`.
- Internet access and configured credentials for cloud chat/transcription providers.
- Node.js/npm only when rebuilding or testing the studio interface. Prebuilt browser bundles are included.

A dedicated graphics card is not required for Lite mode. The default settings target ordinary laptops with integrated graphics and 16 GB RAM, but response time depends on available memory, drivers, network and provider latency. First-run speech models may download locally.

## Install

Install Git and `uv` if needed, then open PowerShell:

```powershell
git clone https://github.com/abhinavhq/Riruru.git
cd Riruru
uv sync
```

If you downloaded a ZIP, open PowerShell inside the extracted folder containing `main.py` and run `uv sync` there.

Create your local configuration file once:

```powershell
Copy-Item .env.example .env
notepad .env
```

The default chat route uses Groq's OpenAI-compatible API. **Despite its legacy name, `OPENAI_API_KEY` stores a Groq key for this default configuration.** Set the following locally:

```dotenv
OPENAI_API_KEY=your_groq_chat_key
GROQ_API_KEY=your_groq_transcription_key
```

The same Groq account key can be assigned to both variables. `GROQ_API_KEY` is optional when using local transcription. A real OpenAI key is used only after explicitly selecting `llm_provider: openai` and a model available to that account.

`.env` is ignored by Git. Keep credentials there rather than in source code or shared screenshots. Cloud providers have their own quotas and billing; this project does not require a ChatGPT subscription.

## Start Riruru

From the folder containing `main.py`:

```powershell
.\.venv\Scripts\python.exe main.py --lite
```

The configured Riruru avatar opens automatically in a browser. If you use `--no-browser`, open the private `[avatar]` link printed in the terminal; a plain `127.0.0.1:8080` URL cannot access the session. The default is Crimson Orchid. Changing `vrm_model` in `character_config.yaml` changes the model loaded at startup; the page uses its VRM file and keeps speech, expression, motion, and companion controls connected.

The Crimson Orchid file `client/models/riruru-composite.vrm` is present in this local workspace but is Git-ignored because its source models prohibit redistribution. A fresh clone opens the bundled studio VRM instead. To use Crimson Orchid on another PC, supply the model file there only if you have redistribution rights.

1. Click **Greet Riruru** once to allow browser audio and wait for **Audio ready**.
2. When the terminal shows **Waiting for "Hey Riruru"**, say **Hey Riruru**.
3. Wait for the listening prompt, speak, and pause to send your command.
4. Continue talking after each reply. One wake phrase starts the conversation.
5. Say **Go to sleep** or leave the conversation inactive to return to wake listening. Press **Ctrl+C** to quit.

Lite mode selects Groq transcription when its key is present, otherwise local transcription. It uses installed Windows speech unless you override the voice provider or have saved a different provider in settings. Local wake detection remains on the computer.

`lite_default: true` is included in `character_config.yaml`, so `main.py` also starts Lite mode. Use `--full` to select the configured non-Lite speech services. Full mode does not install those services for you.

### Other modes

Prefix each command below with `.\.venv\Scripts\python.exe` or use `uv run`.

| Purpose | Command |
|---|---|
| Avatar editor without speech services or chat credentials | `main.py --studio` |
| Read-only setup diagnostics | `main.py --doctor` |
| Test an ephemeral local viewer page and state endpoint | `main.py --doctor --doctor-viewer` |
| List audio device availability without recording | `main.py --doctor --doctor-audio` |
| Briefly check default microphone capture and discard samples | `main.py --doctor --doctor-mic-test` |
| Briefly check the default speaker with silent output frames | `main.py --doctor --doctor-speaker-test` |
| Record observed physical Alpha checks locally | `main.py --alpha-acceptance --alpha-report .riruru/alpha-acceptance.json` |
| Check known Stable Edition release prerequisites | `tools/stable_gate.py` |
| Check the configured local Ollama model | `main.py --doctor --doctor-services` |
| Save a local JSON diagnostic report | `main.py --doctor --doctor-report .riruru/diagnostics/doctor.json` |
| Typed chat with the avatar | `main.py --text --viewer` |
| Terminal-only typed chat | `main.py --text` |
| Press Enter to start/stop recording | `main.py --lite --push-to-talk` |
| Hold Ctrl+Space to record on Windows | `main.py --lite --hotkey` |
| Local transcription | `main.py --lite --asr local` |
| Select Hindi transcription | `main.py --lite --language hi` |
| List audio devices | `main.py --list-audio` |
| Choose microphone and fallback speaker indices | `main.py --lite --mic 1 --speaker 3` |
| Keep automatic browser opening disabled | `main.py --lite --no-browser` |
| Floating desktop window, after installing the desktop extra | `main.py --desktop` |
| Optional Gemini native streaming audio | `main.py --lite --live` |

Browser voice playback uses the browser's output device. `--speaker` selects the terminal playback fallback device. `--barge-in` enables spoken interruptions and is best used with headphones.

The doctor exits with an error if a required local check fails. Its default checks do not access audio devices, contact Ollama or write files. The opt-in viewer check starts and stops a temporary loopback server in the same process. It validates the VRM container and core humanoid references; actual rendering, separate-browser access, speech recognition and audible playback still need a live test. The opt-in microphone and silent speaker checks verify device access only.

For the transparent desktop companion with the current avatar and local Kokoro voice, run `main.py --lite --tts kokoro --desktop`. Drag its top bar to reposition it; pin, resize, pause the microphone, minimize or open the full studio from the bar. Double-click Riruru to wave. Closing the desktop window also stops the Python voice loop. See the [Mate reference inspection and desktop integration](docs/mate-desktop-integration.md) for the implemented features and limits.

## Customize the avatar

The current Crimson Orchid editor supports actual outfit, bob hairstyle and sneaker replacement, separate iris colors, wearable GLB import and customized VRM export. See [Studio 2.0 implementation and acceptance results](docs/orchid-studio-2-report.md). The older preset library described below remains in the classic editor.


**Crimson Orchid** is the default character, with wine-red hair, blunt fringe, violet eyes and a black leather outfit. Previously saved looks restore automatically. Use the Crimson Orchid studio for the current character and equipment.

The separate classic studio has five built-in presets:

- **Crimson Noir** — wine layers, blunt fringe, leather jacket and silver accessories.
- **Gothic Automata** — silver bob, detachable blindfold, embroidered black dress and tall boots.
- **Midnight Elegance** — dark hime styling, crimson eyes and a black dress.
- **Soft Cherry** — shoulder-length burgundy styling, brown eyes and a cream knit palette.
- **Cyber Noir** — burgundy wolf styling, violet eyes and technical streetwear.

Hair, Face, Wardrobe and Jewelry tabs edit genuine meshes, morph targets and materials. Scene contains expression/motion previews, framing, lighting and resolution settings. Library saves named looks, imports fitted wearable GLB files, and loads/exports JSON presets.

**Export → VRM 1.0** preserves the humanoid rig, expressions and spring settings. Facial sculpt edits are baked into the exported base shape. Output bytes are reopened through the model loader before download succeeds. **GLB** provides the selected character for standard glTF tools. Neither file includes the Python assistant or procedural browser animation controller.

Start with **Low** graphics quality on integrated graphics. The four quality tiers currently change rendering resolution ceilings; they do not add advanced postprocessing.

See the [studio guide](client/studio/README.md) for controls, wearable preparation and the JavaScript companion API, and [premium brief coverage](docs/premium-avatar.md) for exact asset and implementation gaps.

## Example commands

Say or type **Show commands** for the supported command list. These examples illustrate the available handlers:

| Command | Behavior |
|---|---|
| `What's the time in Bangalore?` | Uses the OS clock with explicit timezone conversion |
| `Weather in Mumbai` | Retrieves weather data |
| `Open YouTube on Brave Browser` | Resolves the site name and selects an installed browser |
| `Search Pokémon on YouTube` | Searches YouTube; follow with supported video controls |
| `List videos`, `Click the first video`, `Pause video` | Controls the opened YouTube session |
| `Control website wikipedia in Brave` | Opens a controlled browser session |
| `Click link LABEL`, `Type TEXT into FIELD` | Acts on a matching visible element in that session |
| `Read https://example.com` | Reads and summarizes accessible public page text |
| `Remember that I like tea` | Stores a local memory |
| `Remind me to drink water in ten minutes` | Creates a reminder |
| `Remind me to stretch in ten minutes, skip if missed` | Discards the alert if it is over five minutes late |
| `Create project Riruru`, `Add project task Check readme to Riruru` | Creates a local project and task |
| `Set project task 1 operation inspect project file README.md`, `Run project task 1` | Runs a read-only file inspection and saves its result |
| `Resume project task 1`, `Project report Riruru` | Resumes a failed or interrupted checkpoint and reports saved results |
| `Load document PATH`, `Ask document QUESTION` | Reads a supported local document and answers from its excerpt |
| `Create folder PATH`, `Undo` | Uses a supported file action and its undo history |
| `Open Task Manager`, `Hardware status` | Opens a supported Windows app or reads system telemetry |
| `Switch to Soft Cherry`, `Remove blindfold` | Changes the avatar preset or accessory |
| `Plan and do: create a folder called notes` | Shows the generated steps for review; `Approve plan` runs them, `Cancel plan` discards them |

Generated plans expire after five minutes and cannot carry approval into a new session. Controlled browsing uses a separate temporary profile. Handle website consent, login and CAPTCHA screens directly. Unknown website names can fall back to search results. File undo is session-bound, and some system actions require a native confirmation.

The [companion guide](docs/companion-features.md) covers file handling, reminders, phone pairing, messaging, startup tasks and integration-specific limits.

## Configuration and optional services

Edit `character_config.yaml` for the system prompt, model/fallback IDs, avatar paths, home city and default services. Companion tools provide saved personality, voice and device preferences, which can override configuration values.

Install optional packages only when needed:

```powershell
uv sync --extra companion --extra desktop
```

| Service | Configuration |
|---|---|
| Default Groq chat | Groq key in `OPENAI_API_KEY`; `model` and `fallback_models` in YAML |
| Groq transcription | `GROQ_API_KEY` |
| Windows speech | Installed female Windows voice; `--tts windows` |
| Kokoro local speech | Install the optional package and model files as described in the [voice guide](docs/voice-engine-scope.md); `--tts kokoro` |
| Edge speech | Companion extra; `--tts edge` |
| Cerebras chat | `llm_provider: cerebras`, `CEREBRAS_API_KEY`, optional `cerebras_model` and `cerebras_fallback_models` |
| Cartesia speech | `CARTESIA_API_KEY`, `CARTESIA_VOICE_ID`; `--tts cartesia` |
| Fish Audio speech | `FISH_API_KEY`, Fish settings in YAML; `--tts fish` |
| GPT-SoVITS speech | Separately running local server, reference audio and YAML settings; `--tts sovits` |
| Gemini text/search/Live | `GEMINI_API_KEY`; Live uses `--live` |
| Local Ollama chat | Running Ollama, installed model, `llm_provider: ollama`, `ollama_model` |
| Local vision and semantic memory | Ollama models described in the companion guide; explicit feature opt-in |
| Stocks | `ALPHA_VANTAGE_API_KEY` |
| Messaging | Configured contacts and service credentials; human confirmation for sending |
| Mate Engine | Installed application, `RIRURU_MATE_ENGINE_EXE`, `--mate-engine` |

Provider model IDs and availability are configurable. Use IDs supported by your account. Voice cloning requires suitable reference audio and rights to use it; a custom anime voice is not bundled.

Set `llm_provider` explicitly to `groq`, `openai`, `cerebras`, `gemini`, or `ollama` to keep chat on that provider. When omitted, the earlier automatic key-based selection remains available. A spare provider key will not override an explicit choice. The [Quantum progress report](docs/QUANTUM_PROGRESS.md) records mocked routing tests; live provider access and pricing were not verified.

### Offline AI mode

For local chat, transcription and speech, install Ollama with a text model and set `ollama_model` in `character_config.yaml` to the exact name shown by `ollama list`. Then run:

```powershell
.\.venv\Scripts\python.exe main.py --lite --offline-ai
```

Startup checks that Ollama is running and the selected model is installed; if not, it shows how to fix the setup. This selects local Ollama chat, local Faster-Whisper transcription and an installed Windows voice. Use `--tts kokoro` if its optional local package and model are installed. The first Faster-Whisper run may download model files, so prepare those before disconnecting. Cloud chat, recognition and voice providers are rejected in this mode, including cloud voice previews. **Offline AI mode does not block internet access for website searches, news, weather, configured plugins or explicit browser commands.** See the [privacy controls guide](docs/privacy-controls.md).

## Data and privacy

Preferences and integration state are stored under the ignored `.riruru` directory. Chat history, SQLite memory, notes, audio clips and local face profiles also have Git ignore rules. Browser looks use local storage, while imported wearables use IndexedDB on the same browser origin.

Local wake detection and Windows voice run on the PC. Cloud chat receives conversation text; cloud transcription receives recorded audio. Search/page-reading tools contact the requested services. Optional screen, camera, clipboard and remote-dashboard features require the operator to enable or share them. The phone pairing link grants access to supported companion commands, so keep it private.

Open **Companion → Privacy and local data** to inspect and erase local conversations, memories, reminders, project workspaces, voice references and browser looks. Transcript storage is off by default, including in Gemini Live. Erasing local data does not remove copies already sent to a cloud provider. See the [privacy controls guide](docs/privacy-controls.md).

## Development and tests

From the project root:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

For studio changes:

```powershell
cd client\studio
npm ci
npm run build
npm test
npm run test:ui
```

The prebuilt `client/studio/dist` files are included for Python-only startup. Rebuild them when changing the studio source. Run `build_studio_assets.py` with the project Python to rebuild the fitting library from its existing source models.

Optional real-browser integration check, from the project root with Edge installed:

```powershell
uv run --isolated --no-project --python 3.12 --with playwright python tools/verify_companion_browser.py
```

The current local run passed **172 Python tests**, **24 studio JavaScript tests**, `node --check client/companion.js`, and `npm run build` in `client/studio`. Math Studio's calculation and explicit local JSON save were verified in a visible browser. Developer Studio's index, search, diff preview, Apply and history were verified in a visible browser using a disposable file that was removed afterward. A visible in-app browser rendered the configured avatar, switched gothic and formal outfits and showed the Walk pose; it did not verify audio or lip sync. External API routes, messaging and system-changing actions are mocked in unit tests; physical devices and account-specific integrations need their own checks.

## Troubleshooting

| Symptom | Check |
|---|---|
| Avatar voice is unavailable or falls back to speakers | Open the local studio, click Greet Riruru and wait for Audio ready. Keep the page open. |
| Wrong or old appearance | Choose the intended preset. Saved looks restore per browser origin; refresh after updating the project. |
| Slow response | Close memory-heavy apps, select Low graphics, use Lite mode, and inspect the terminal's transcription/reply/voice timings. |
| Missing API key or model error | Check `.env`, the selected provider and model access. Studio-only mode does not require chat credentials. |
| Microphone pauses after cloud connection errors | Two consecutive cloud transcription or chat errors pause hands-free capture. Check the provider/network, then select Resume mic in the viewer or restart Riruru with a configured offline mode. |
| Windows female voice missing | Install a compatible female Windows desktop speech voice or configure another provider. |
| Incorrectly transcribed commands | Check the microphone, reduce background noise and choose `--language en`, `hi` or `auto`. |
| Port 8080 is busy | Close the previous Riruru instance or the other service using that port. |
| Wearable import rejected | Export a wardrobe-only self-contained GLB bound to Riruru's exact skeleton/rest pose. Follow the studio preparation guide. |
| YouTube/browser action fails | Check the selected browser, controlled window, website layout and any pending sign-in or consent screen. |
| Search opened but “first link” is unavailable | Ask “open Brave browser and search Discord”; Riruru prints a numbered result list. Then say “open first result” or “open first link”. The listed results come from the public search feed and may differ from the page order in the browser. |

## Known limits

This is a working customizable 3D companion, with further art and systems still needed to meet the complete premium brief. Current garments and hairstyles reuse fitted source geometry; extreme poses and some combinations can clip. Hair/scalp joins and clothing detail need further art refinement. Not all fourteen requested hairstyles or seven requested wardrobe collections are present.

Mouth movement uses approximate audio/transcript articulation. Walk and sit are procedural poses. Full cloth simulation, motion-captured gestures, true skin subsurface scattering, SSAO/bloom, compressed lazy-loaded wardrobe bundles and full-avatar/animation-file import are not implemented. Physical WebXR, phone, microphone and device-specific behavior have separate hardware requirements.

See [the detailed coverage and asset-preparation checklist](docs/premium-avatar.md) before treating the character as a finished production asset.

## Source map

| Path | Responsibility |
|---|---|
| `main.py` | Startup, listening modes and conversation loop |
| `riko/` | Speech, chat, memory, commands, integrations and local viewer API |
| `client/avatar.js` and `client/companion.js` | Avatar runtime and companion controls |
| `client/studio/src/` | React/TypeScript studio interface and state |
| `client/studio/engine.js` and `export-model.js` | Mesh/material edits, wearable integration and model export |
| `build_studio_assets.py` and `studio_face.py` | Fitting-library and facial morph generation |
| `tests/` and `client/studio/tests/` | Python and studio regressions |
| `tools/` | Blender preparation example and real-browser verification |
| `docs/` | Companion guide, premium scope and screenshots |

## Credits and license

Based on [Project Riko by Rayen Feng](https://github.com/rayenfeng/riko_project), extended in [abhinavhq/Riruru](https://github.com/abhinavhq/Riruru). The original MIT copyright notice is retained in [LICENSE](LICENSE).

The studio uses Three.js, three-vrm, React, React Three Fiber, Zustand and Tailwind. Dependency license notices remain in the shipped bundles. Avatar models, textures, reference audio and imported assets may carry separate permissions; preserve their credits and respect their export/use restrictions.
