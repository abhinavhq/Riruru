<picture>
  <source width="100%" srcset="./docs/banner-dark.png" media="(prefers-color-scheme: dark)" />
  <source width="100%" srcset="./docs/banner-light.png" media="(prefers-color-scheme: light), (prefers-color-scheme: no-preference)" />
  <img width="100%" src="./docs/banner-light.png" alt="Project Riko" />
</picture>

<h1 align="center">Project Riko</h1>

<p align="center">
  <b>Talk to her out loud. She talks back.</b><br />
  An anime AI companion that runs on your own PC, with her own voice and a 3D avatar that lip-syncs every word.
</p>

<p align="center">
  <a href="https://www.youtube.com/@JustRayen"><img src="https://img.shields.io/badge/YouTube-Just_Rayen-FF0000?style=for-the-badge&logo=youtube&logoColor=white" alt="YouTube: Just Rayen" /></a>
  <a href="https://patreon.com/RayenAI"><img src="https://img.shields.io/badge/Patreon-RayenAI-FF424D?style=for-the-badge&logo=patreon&logoColor=white" alt="Patreon: RayenAI" /></a>
  <a href="https://discord.gg/rayenai"><img src="https://img.shields.io/discord/1278117138909102170?style=for-the-badge&logo=discord&logoColor=white&label=Discord&color=5865F2" alt="Discord" /></a>
</p>
<p align="center">
  <img src="https://img.shields.io/badge/version-50K_snapshot-8A5CF6" alt="Version: 50K snapshot" />
  <img src="https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/uv-package_manager-DE5FE9?logo=uv&logoColor=white" alt="uv" />
  <img src="https://img.shields.io/badge/platform-Windows_%7C_Linux-555" alt="Windows | Linux" />
  <a href="LICENSE"><img src="https://img.shields.io/github/license/rayenfeng/riko_project?color=1fa669" alt="MIT license" /></a>
</p>

> [!IMPORTANT]
> **This is the 50K snapshot: a complete Riko, open source and yours to keep.** It's frozen at this release, so it stays a stable base to build on.
>
> Riko keeps growing on **[Patreon](https://patreon.com/RayenAI)**, home of the Full Source and the Desktop App. [See how they compare.](#three-ways)
>
> GitHub issues aren't monitored, so there's no support here.

## 🦊 Meet Riruru

Riruru is a voice companion you set up yourself. Press Enter and talk. She hears you, comes up with a reply (usually a snarky one), and says it out loud while her lips move along on screen.

This project extends the open-source Riko voice loop with Riruru's rigged 3D studio, companion controls and desktop tools. Speech recognition, chat, voice synthesis, memory, actions and rendering live in separate modules.

Her personality, her avatar and her voice all live in one config file. Making her yours takes a few minutes.

## ✨ What she can do

| | |
|---|---|
| 🎙️ **Listens** | Push-to-talk. Press Enter, speak, press Enter. |
| 👂 **Understands** | Speech to text with [Faster-Whisper](https://github.com/SYSTRAN/faster-whisper) on your own PC, or [Groq](https://console.groq.com)'s fast online Whisper. |
| 🧠 **Thinks** | Replies come from OpenAI GPT, in whatever personality you write for her. |
| 📝 **Keeps the conversation** | The chat is saved to `chat_history.json`, so she picks up where you left off. |
| 🗣️ **Speaks** | Clones a voice from a short clip with [GPT-SoVITS](https://github.com/RVC-Boss/GPT-SoVITS), or uses any voice on [Fish Audio](https://fish.audio/?fpr=rayen10). |
| 💃 **Shows up** | A VRM avatar in your browser that lip-syncs to her voice. Drag to spin her around, right-drag to move her, scroll to zoom. |
| 🎭 **Becomes anyone** | Personality, avatar and voice are all set in one file. |
| ✅ **Tells you what's missing** | Before she starts, a quick check catches a missing key, server or file and tells you how to fix it. |

## ⚙️ How it works

```mermaid
flowchart LR
    you(["🎙️ You talk"]) --> ears["👂 Ears<br/>Faster-Whisper or Groq"]
    ears --> brain["🧠 Brain<br/>OpenAI GPT"]
    brain --> voice["🗣️ Voice<br/>GPT-SoVITS or Fish Audio"]
    voice --> face(["💃 Face<br/>VRM avatar + lip sync"])
```

Each step is one file, and `main.py` runs them in a loop:

| Step | File | What it does |
|---|---|---|
| 👂 Ears | `riko/asr.py` | Records you between the two Enters, turns it into text |
| 🧠 Brain | `riko/llm.py` | Sends the chat to OpenAI, saves her answer to the history |
| 🗣️ Voice | `riko/tts.py` | Turns her answer into a voice clip |
| 💃 Face | `riko/viewer.py` + `client/index.html` | Plays the clip on the avatar page and moves her mouth with it |

## 🚀 Quick start

### Integrated Riruru

Run `.\.venv\Scripts\python.exe main.py` from the project folder. Lightweight mode is the configured default for this Windows laptop, and the Riruru viewer opens automatically. Crimson Noir is the fresh-browser default; previously saved looks continue restoring. Click **Greet Riruru** once to enable browser voice playback, then say **Hey Riruru**. Open **companion tools** for typed chat, memory, settings, audio devices and additional integrations.

The [integrated companion guide](docs/companion-features.md) covers the combined feature set from the supplied Riko, Mark LV and JOI briefs, configuration, commands, verification and remaining integration requirements. Existing `--lite` commands remain valid. Use `--full` for the configured full rendering/speech setup.

### Riruru character studio

Run `main.py --studio` to customize Riruru in your browser without starting voice services.
Open [the studio](http://127.0.0.1:8080/?preview=studio&lite=1) to switch between five character presets,
edit hair, sculpt the face, change outfits and accessories, try expressions and animations,
save presets, import fitted GLB wearables and export VRM 1.0 or GLB.
The studio also opens with the normal `main.py --lite` companion.
See [the studio guide](client/studio/README.md) for setup, customization, asset requirements,
the companion API and visual/physics limitations.
The [premium brief coverage](docs/premium-avatar.md) lists implemented upgrades and exact missing production assets.

### Windows without a dedicated GPU

From this project folder, run the lightweight voice mode:

```powershell
.\.venv\Scripts\python.exe main.py --lite
```

Open [Riruru's lightweight preview](http://127.0.0.1:8080/?preview=original-wine&lite=1),
click **Greet Riruru**, and wait for **Audio ready**. When the terminal says
**Waiting for "Hey Riruru"**, say **“Hey Riruru”**, wait for the chime, and speak
your command. A short pause sends it automatically. After each reply, keep
speaking when the terminal shows **Listening**. One wake phrase starts the
conversation. Say **Go to sleep** or wait two minutes without speaking to end
it. To use Enter again, run `main.py --lite --push-to-talk`.

The wake phrase is checked on your PC with Whisper Tiny English, which may
download on first launch. Listening pauses while Riruru answers. Press Ctrl+C
in the terminal to stop the app and release the microphone. When using Groq in
wake-word mode, speech recognition defaults to English. Pass `--language auto`
for language detection or `--language hi` for Hindi commands.
This mode uses an installed female Windows speech voice, preferring Microsoft Zira,
and caps the rendering resolution
and frame rate. The project still uses Groq to generate replies with its existing
LLM key. If `GROQ_API_KEY` is configured, recorded audio is sent to Groq for
transcription. Use `--lite --asr local` to keep transcription on your PC with the
smaller English Whisper model, which may download on its first run.

The terminal prints the time taken by transcription, the reply, and voice
synthesis for each turn. Speech can still take time after you stop recording,
especially on a slow connection. Use `--tts sovits` or `--tts fish` with
`--lite` to use a configured custom voice.

### Web commands

You can say or type these commands:

- **Search for Pokémon** returns a short spoken overview and prints result links.
- **Open wikipedia.org** opens your default browser.
- **Open YouTube on Brave Browser** goes directly to YouTube. Riruru remembers
  that browser for follow-up opens until you say **Open my browser**. Use the
  site name for services such as Discord, Crunchyroll or GitHub. For unknown
  names, Riruru opens search results and tells you what happened.
- **Open Chrome**, **Open wikipedia.org in Edge**, or **Search for Pokémon on
  Bing in Firefox** chooses where to open the page. **Search for Pokémon in
  Chrome** uses Google. Your named browser needs to be installed.
- **Read https://example.com** reads a short summary, while **Scrape https://example.com**
  prints the page's text in the terminal.

Search uses public search results. Page reading works with public HTML and plain
text, and uses the existing Groq connection to summarize excerpts.

### Desktop assistant

Say **Show commands** in voice mode, or type it when running `main.py --text`.

| Say or type | What Riruru does |
|---|---|
| Open Notepad, Open Calculator, Open Paint, or Open File Explorer | Starts the Windows app |
| System status | Reads available RAM and free project drive space |
| What time is it? or What date is it? | Reads your Windows clock |
| Find project file README | Displays matching project paths |
| Take a note: buy tea, then Show notes | Saves and retrieves local notes |
| Set a timer for five minutes | Prints a completion message and plays a system alert while Riruru runs |
| Search for Pokémon, then Open result one or Read the first result | Uses the most recent search in this session |

Notes stay in the local `riruru-notes.txt` file. Timers and recent search results
last for the current Riruru session.

### HUD and additional controls

For direct YouTube control, say **Open YouTube in Brave** (or Edge or Chrome).
Riruru opens a separate browser window with a temporary profile. Try **Search
Ben 10 on YouTube**, **Now search for music**, **List videos**, **Click the first
video**, **Pause video**, **Resume video**, **Video volume up**, **Scroll down**,
or **Explore YouTube**. Say **Type Ben 10 in the search box** and then **Press
enter** to fill and submit the search field. **Increase volume** and
**Decrease brightness** act on Windows. If YouTube shows a consent or sign-in
screen, handle it directly in the browser.
You can also say **Search Pokémon** and then **On YouTube** in the next turn.
After opening a controlled YouTube window, **Search Pokémon** searches that tab.

Riruru chooses an emotion for conversational replies. The avatar blends facial
expressions, gaze, and posture, and Windows speech adjusts pitch and pacing.
Say **Show emotions** to list the available states, or try **Show joy**,
**Show surprise**, **Show shyness**, or **Show neutral** in the preview.

- In voice mode, say **Play video** followed by a YouTube link, a direct
  MP4/WebM link, or a title. Say **Stop video** to return to the avatar.
  YouTube videos need to allow embedded playback. Videos start muted.
- Use the preview's **Display** menu to choose a local video, preview your
  screen or camera, or recolor the interface. Screen and camera previews open
  through the browser's permission prompt and are rendered locally.
- Use `main.py --lite --hotkey` to hold Ctrl+Space to talk on Windows.
  `main.py --list-audio` shows the device indices for `--mic` and `--speaker`.
  The speaker setting applies to terminal playback. Browser audio uses the
  browser's output device.
- Say **Recall notes about tea** to search your notes or **Summarize project file README.md**
  to send a short excerpt to the configured chat model for summarization.
- Chat and summarization use the configured Groq model and the
  `fallback_models` list, with request timeouts and temporary cooldowns.

### Companion features

Run the local command and playback regression tests with
`\.venv\Scripts\python.exe -m unittest discover -s tests -v` from the project
folder. The test suite substitutes mock functions for system actions and external services.

| Say or do | Result |
|---|---|
| **Remember that I like tea**, **Recall memory about tea**, or **Recall a conversation about tea** | Saves and searches local SQLite memory. Direct statements about a name or preference can also be remembered. |
| **Remind me to drink water in ten minutes**, **Show reminders**, or **Cancel reminder one** | Saves a reminder locally. Alerts fire while Riruru is running, including overdue reminders on restart. Use the listed ID to cancel. |
| **Weather in Mumbai**, **Where am I**, **Directions to Mumbai Airport**, **Find cafes near me**, or **Travel time from Mumbai to Pune** | Reads Open-Meteo weather, estimates your city via IP on request, opens Google Maps, or estimates city-to-city driving time without live traffic. Set `home_city` to avoid IP lookup for weather without a city name. |
| **Bitcoin price**, **Crypto market**, or **Tesla stock** | Shows CoinGecko data or the latest Alpha Vantage daily close and historical RSI. Stocks require `ALPHA_VANTAGE_API_KEY` and very recent prices may be unavailable. |
| **Headlines about space**, **Wikipedia Ada Lovelace**, or **Play jazz on Spotify** | Reads a headline or opens the requested service. |
| **Open Spotify**, **Volume down**, **Next track**, **New tab**, or **Show desktop** | Runs a supported Windows shortcut. Browser commands require a supported browser in the foreground. Power actions and Empty Recycle Bin show a Windows confirmation. |
| **Draft WhatsApp message to mom: I am on my way** | Opens a prefilled draft for a contact listed in `RIRURU_WHATSAPP_CONTACTS`. Review the draft and send it yourself. |

Run `main.py --lite --check-ins --watch-games` to opt in to ten-minute HUD
check-ins and notices when supported games start or stop. Add `--barge-in`
if using headphones and you want spoken interruptions. Speaker echo may
trigger interruptions, so it is disabled by default.

#### Optional speech and vision

- Set `CEREBRAS_API_KEY` locally to try Cerebras before Groq. For Cartesia,
  set `CARTESIA_API_KEY` and `CARTESIA_VOICE_ID` and use `--tts cartesia`.
  Edge and installed Windows voices are fallbacks. `--tts edge` selects Edge directly.
- Install optional packages in the project environment with `uv sync --extra companion`.
  `--asr google` opts in to Google transcription. Local wake detection remains active.
- With Ollama already running and `gemma3:4b` installed, select a camera,
  screen or image in **Display** and use **Analyze current frame**. The
  image goes to Ollama on your computer. The shared-screen checkbox opts in
  to local analysis every five minutes while the screen is shared.
- With OpenCV contrib installed, start **Show camera**, then use **Enroll my
  face (local)** for three or more samples of your face. Opt in to **Greet on
  camera presence** to check the profile during camera preview. Delete
  `riruru-face-profile.npz` to clear the profile. This is a greeting feature.
- To launch your installed Mate Engine companion alongside the 3D preview,
  set `RIRURU_MATE_ENGINE_EXE` in `.env` and add `--mate-engine`. Riruru
  closes the process she launches when she exits.

### Standard setup

The easiest way in uses Fish Audio for her voice: no GPU and nothing extra to install. If you'd rather generate her voice on your own PC, do this first and then see [Local voice](#local-voice).

**You need:** a Windows or Linux PC with a microphone, an [OpenAI API key](https://platform.openai.com/api-keys), and a [Fish Audio API key](https://fish.audio/?fpr=rayen10) (sign up, then create one under *API keys*).

**1. Install uv.** It sets up Python for you.

```powershell
# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

```bash
# Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
sudo apt install libportaudio2    # lets Python use your microphone
```

Close and reopen your terminal afterwards so it can find `uv`.

**2. Get the code.**

```bash
git clone https://github.com/rayenfeng/riko_project.git
cd riko_project
```

No git? Click the green **Code** button at the top of this page → **Download ZIP**, unzip it, then open a terminal in that folder. On Windows 11: right-click inside the folder → **Open in Terminal**.

**3. Install everything.**

```bash
uv sync
```

**4. Add your API keys.**

```bash
copy .env.example .env    # Linux: cp .env.example .env
notepad .env              # Linux: nano .env
```

Paste your keys after the `=` signs and save. `.env` is git-ignored, so your keys stay out of any commit.

**5. Start her.**

```bash
uv run main.py --tts fish
```

The first launch takes a minute while it downloads the speech recognition model.

**6. Say hi.**

1. Open **http://127.0.0.1:8080** and click once. Browsers only play sound after a click.
2. Back in the terminal, press **Enter**, say something, press **Enter**.
3. She answers on the page. **Ctrl+C** quits.

> [!TIP]
> Set `tts: fish` in `character_config.yaml` and a plain `uv run main.py` does the same thing.

## 🎨 Make her yours

Everything about her lives in `character_config.yaml`. Put her files (avatar, voice clip) in `character_files/`.

```yaml
system_prompt: |
  You are a helpful assistant named Riruru.
  You speak like a snarky anime girl.
  Always refer to the user as "senpai".
```

| To change her... | Edit |
|---|---|
| **Personality** | `system_prompt`. Describe her the way you'd brief an actor: who she is, how she talks, what she calls you. |
| **Look** | `vrm_model`. Any `.vrm` file works. You can make your own for free in [VRoid Studio](https://vroid.com/en/studio). |
| **Fish voice** | `fish.voice_id`. Open any voice on [fish.audio](https://fish.audio/?fpr=rayen10) and copy the ID from the page address: `fish.audio/m/<voice id>`. |
| **GPT-SoVITS voice** | `ref_audio_path`: a 3–10 second clip with no long silences. `prompt_text`: exactly what the clip says. |
| **Brain** | `model`. Any OpenAI model. Default: `gpt-4.1-mini`. |
| **Ears** | `asr: local` (Faster-Whisper, free, on your PC) or `asr: groq` (needs a free [Groq key](https://console.groq.com/keys)). |
| **Speech model size or GPU** | `WHISPER_MODEL` / `WHISPER_DEVICE` at the top of `riko/asr.py`. |
| **A fresh start** | Delete `chat_history.json`. |

You can also switch voice or ears for one run without touching the config:

```bash
uv run main.py --tts sovits    # or fish
uv run main.py --asr groq      # or local
```

<a id="local-voice"></a>
## 🎤 Local voice with GPT-SoVITS

Want her voice generated on your own machine, cloned from any clip you like? That's what GPT-SoVITS does. It runs best on an NVIDIA GPU and is installed separately.

1. Install [GPT-SoVITS](https://github.com/RVC-Boss/GPT-SoVITS) by following its guide.
2. In the GPT-SoVITS folder, start its API server and leave it running:
   ```bash
   python api_v2.py -a 127.0.0.1 -p 9880
   ```
3. Start Riruru with `uv run main.py --tts sovits`.

She starts with the sample voice in `character_files/main_sample.wav`. Swap in your own clip (see the table above) to change it.

<a id="three-ways"></a>
## 💎 Three ways to have Riko

Same Riko, three ways to have her. Each one is made for a different kind of person, so pick the one that matches how you like to work.

| | 🛠️ Open Source<br /><sub>this repo</sub> | 🧪 [Full Source](https://patreon.com/RayenAI)<br /><sub>on Patreon</sub> | 🖥️ [Desktop App](https://patreon.com/RayenAI)<br /><sub>on Patreon</sub> |
|---|---|---|---|
| **Made for** | Builders who want a clean base to make their own | Tinkerers who want every new feature and the code behind it | Anyone who wants her up and running, no code involved |
| **What you get** | This repo: open source, under 500 lines | The full source of the newest build | A Windows app with an installer and a desktop icon |
| Talks with a lip-synced VRM avatar | ✅ | ✅ | ✅ |
| Hears you | Faster-Whisper on your PC, or Groq | Groq Whisper | Groq Whisper |
| Her voice | GPT-SoVITS voice clone or Fish Audio | GPT-SoVITS voice clone or Fish Audio | Both, switched in Settings, with automatic fallback |
| Conversation | Push-to-talk, easy to rewire | Hands-free: she can tell when you've finished | Hands-free, or type to her |
| Face and body | Lip sync, ready for your own animation system | Expressions and animations she picks herself | Expressions and animations she picks herself |
| Memory | Chat history in a file you control | Long-term memory across sessions | Long-term memory you can browse, edit and reset |
| Doing things | Plug in your own tools | Tool calling with tools you write | Looks things up online when you ask |
| Backgrounds and anime scenes | A clean stage for your own | Drop in any 3D room, with lighting presets and a light editor | A clean stage, all eyes on her |
| Your own character | Edit one config file: avatar, voice, personality | Edit the config files: avatar, voice, personality, room | Guided in the app: drop in a VRM, pick a voice, write her personality |
| VR and desktop window | Yours to add | Quest VR and a transparent floating window | Transparent floating window |
| Setup | `uv` and a terminal, with a setup checker | `setup.bat`, with a setup checker | One installer; keys tested on screen as you paste them |
| Runs on | Windows and Linux | Windows | Windows 10 / 11 |
| License | [MIT](LICENSE): fork it, change it, ship what you build | Personal use, full source included | Personal use; your videos and streams are yours |
| Updates | Stays at the 50K snapshot | New features as they land | Supported updates and bug fixes for version 1 |

<p align="center"><a href="https://patreon.com/RayenAI"><b>Get the Full Source or the Desktop App on Patreon →</b></a></p>

## 📋 Requirements

| | With Fish Audio (easiest) | With GPT-SoVITS (local voice) |
|---|---|---|
| **System** | Windows 10/11 or Linux | Windows 10/11 or Linux |
| **GPU** | Not needed | NVIDIA recommended |
| **Python** | 3.11+, installed by uv | 3.11+, installed by uv |
| **API keys** | OpenAI + Fish Audio | OpenAI |
| **Also** | Microphone, speakers or headphones, a browser with WebGL, an internet connection | Same, plus a working GPT-SoVITS install |

Tested on Windows 11 and Ubuntu 22.04 (WSL2) with an RTX 3060 12 GB. Faster-Whisper runs on the CPU, so any modern processor handles the ears.

**Where the keys come from**

| Key | When | Get it |
|---|---|---|
| `OPENAI_API_KEY` | Always | [platform.openai.com](https://platform.openai.com/api-keys) |
| `FISH_API_KEY` | `tts: fish` | [fish.audio](https://fish.audio/?fpr=rayen10) |
| `GROQ_API_KEY` | `asr: groq` | [console.groq.com](https://console.groq.com/keys) (free tier) |

## 🩹 Troubleshooting

| You see | Try this |
|---|---|
| `[setup] OPENAI_API_KEY is missing` (or another key) | Add it to `.env`. Check the file is called exactly `.env`, not `.env.txt`. |
| `GPT-SoVITS is not running` | Start its API server first (see [Local voice](#local-voice)), or run with `--tts fish`. |
| `Port 8080 is busy` | Riruru is probably already running in another terminal. Close that one. |
| `Avatar not found` | Check the `vrm_model` path in `character_config.yaml`. |
| She replies in the terminal, but there's no sound | Click the avatar page once. Browsers block sound until you do. |
| `no avatar page open, playing on speakers` | That's normal: with no page open she talks through your speakers. Open the page to see her. |
| `(heard nothing, try again)` | Make sure your mic is the default recording device, and talk a little longer. |

## 🔧 Under the hood

```
main.py                the loop: record → transcribe → reply → speak → play
riko/
  config.py            loads character_config.yaml and .env
  asr.py               push-to-talk recording + speech to text
  llm.py               OpenAI reply + chat_history.json
  tts.py               GPT-SoVITS or Fish Audio → client/audio/riko.wav
  viewer.py            serves the avatar page and hands it each voice clip
client/
  index.html           three.js + three-vrm: the avatar, lip sync, rotate and zoom
character_files/       her avatar (sample_avatar.vrm) and sample voice (main_sample.wav)
character_config.yaml  her personality, avatar and voice
```

Every part also runs on its own, which helps when something isn't working:

```bash
uv run python -m riko.llm      # one reply from OpenAI
uv run python -m riko.tts      # one voice line (add --fish for Fish Audio)
uv run python -m riko.asr      # record, then print what she heard
```

**Ideas if you want to build on it**

- **Hands-free listening.** Replace `record()` in `riko/asr.py` with something that notices when you stop talking.
- **Emotions.** `client/index.html` already opens her mouth with `vrm.expressionManager.setValue('aa', ...)`. Expressions like `happy` and `angry` work the same way.

## 🙏 Credits

- Voice by [GPT-SoVITS](https://github.com/RVC-Boss/GPT-SoVITS) and [Fish Audio](https://fish.audio/?fpr=rayen10)
- Speech recognition by [Faster-Whisper](https://github.com/SYSTRAN/faster-whisper) and [Groq](https://groq.com)
- Language model by [OpenAI](https://platform.openai.com)
- Avatar rendering by [three.js](https://threejs.org) and [three-vrm](https://github.com/pixiv/three-vrm)
- Sample avatar by [pixiv Inc.](https://github.com/pixiv/three-vrm) (VRM1_Constraint_Twist_Sample)

## 📄 License

[MIT](LICENSE). Feel free to clone, modify, and build your own waifu voice companion.
