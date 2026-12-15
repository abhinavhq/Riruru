# Voice engine: current capabilities

Riruru currently supports Windows speech, Edge, Cartesia, Fish Audio and GPT-SoVITS through `riko/tts.py`. Select the provider in companion settings or with `--tts`. Settings apply between turns. Windows and Edge offer rate and pitch adjustments; Cartesia receives a limited speed adjustment. These adjustments are prosody controls, not new voice identities or model-native emotional acting. Fish and GPT-SoVITS use their configured reference voices. Avatar lip sync remains audio-reactive and approximate.

Cloud synthesis errors now report the selected provider's failure instead of silently switching speaker identity. To change providers, explicitly select a different voice in settings. Windows speech needs an installed female desktop voice. Edge needs `uv sync --extra companion` and network access. Cartesia needs `CARTESIA_API_KEY` and `CARTESIA_VOICE_ID`; Fish needs `FISH_API_KEY`; GPT-SoVITS needs its separately running server and authorized reference audio.

In companion tools → Voice and settings, select **Load installed voices**, choose a listed Windows voice, and enter text to preview it. The preview player supports playback, seeking and volume; it does not overwrite the conversation clip. Save settings to use the selected voice on subsequent turns. Only installed female Windows desktop voices are listed; installing another Windows voice may add a genuine speaker identity. Preview does not change the selected conversation provider.

Edge users can load the provider's current female voice list when the optional `edge-tts` package and network connection are available. Select Edge as the provider and choose a discovered voice to preview it. Windows and Edge configurations can be saved, selected and deleted as local named profiles; selection applies between turns. Profiles contain voice IDs and settings, never credentials. They do not create new speaker identities.

Kokoro ONNX is an optional local CPU provider. On Python 3.11–3.13, install with `uv sync --extra kokoro` while Riruru is stopped. On Python 3.14 or newer, use the supported isolated runtime below. Download `kokoro-v1.0.onnx` and `voices-v1.0.bin` from the [official model release](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.1) into `models/kokoro/`. In Voice and settings, select Kokoro and load the installed voice list. It offers English female voices and speed control; pitch, native emotion and multilingual controls are not implemented. Model files are excluded from Git. The model and voice data are distributed separately under their own licenses; check the upstream release before use.

For Python 3.14+, run these commands from the project directory once:

```powershell
uv venv --python 3.12 .riruru/kokoro-runtime
uv pip install --python .riruru/kokoro-runtime/Scripts/python.exe kokoro-onnx soundfile
.\.venv\Scripts\python.exe main.py --lite --tts kokoro
```

Riruru automatically uses this local worker on Python 3.14+, keeping the model loaded between sentences. Initial model loading takes several seconds. This runtime and the downloaded models stay outside Git; another computer needs the same setup. Windows speech remains available without this optional runtime.

Generate preview A, change the voice, then generate preview B to compare the same line. Each player can replay, seek or download its own recording. Pronunciation dictionary entries are literal Unicode spelling substitutions applied before synthesis. Pronunciation depends on the selected speaker and engine.

Conversation playback generates one audio file per sentence and prepares the next sentence during playback. The avatar receives the corresponding sentence transcript. Interrupting playback discards pending audio. A synthesis request already in progress can finish before the microphone loop resumes.

Optional natural-language voice design uses ElevenLabs. Set ELEVENLABS_API_KEY in the local .env and restart. Under Voice and settings, describe an original adult voice, generate candidates, audition them, enter a name and save the preferred candidate to your ElevenLabs account. Click Save settings to select it for subsequent turns. This external service requires an eligible account and may consume credits. The local Kokoro library works independently.

Local HTTP endpoints include GET /api/voices, /api/edge-voices, /api/kokoro-voices and /api/voice-profiles. POST /api/voice-preview accepts provider, voice, text, rate and pitch. POST /api/voice-design accepts description. POST /api/voice-design/save accepts id, name and description. Profile save/select/delete requests use /api/voice-profile/ followed by the action. POST requests require a same-origin JSON request from the local viewer.

Outstanding items from the broader production brief include native emotional acting across providers, additional model-specific integrations, custom binary model import and acoustic quality evaluation. The English Kokoro library contains fifteen stock speaker IDs. Cloud voice design requires separate live verification with credentials.


GPT-SoVITS users can import a permissioned recording under Voice and settings. Select a 3–10 second segment, confirm permission, and enter the transcript and reference language. Riruru converts the selection to mono 24 kHz WAV, rejects silent clips, reports clipping and stores recordings locally under .riruru/reference-audio. Save settings before the next reply. Automatic output-language handling delegates to the configured GPT-SoVITS server via text_lang=auto. Other providers keep their own language behavior.

Saved profiles support JSON download/import. To switch voices with outfits, select a saved profile and link it to the current avatar preset. Mappings are stored in this browser. Unlinking removes the mapping.

All 15 English Kokoro IDs in the local model generated a test clip. Named presets display both their Riruru library name and their upstream speaker ID. Preview A and B show the decoded waveform and support click-to-seek. The delivery adaptation setting controls rate variation in Kokoro.
