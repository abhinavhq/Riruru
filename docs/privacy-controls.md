# Riruru privacy controls

Riruru runs from your project folder. The desktop window now stops the Python voice loop when you close it. Its microphone button pauses or resumes listening without closing the avatar. Camera capture requires a fresh action in the viewer; no camera permission is requested at startup.

Open **Companion → Privacy and local data** in the character studio to inspect local data counts, choose whether conversations are saved, and erase conversations, memories, reminders, or reference voice recordings. Each erase action asks for confirmation. **Erase browser looks and wearables** removes Riruru data stored in that browser profile. Erasing data is not automatic and cannot remove copies already sent to external services or downloaded files outside the project.

Conversation transcripts are off by default. The setting now applies to both Lite chat and Gemini Live. Riruru may still show recent messages in the current window while it is running. Erasing conversations also clears those in-process messages and the legacy `chat_history.json` file.

The `.env` file, local SQLite database, settings, reference audio, and history are excluded by `.gitignore`. Cloud chat and speech recognition still send content to the configured providers when used. Lite mode normally uses Groq for transcription and a configured cloud chat provider; Gemini Live sends voice and conversation data to Gemini. The Privacy panel describes these paths; it does not claim that the application works fully offline. Browser search, website actions, online voices, and optional integrations can also contact their services. For local-only operation, configure local Ollama chat, local Whisper recognition, and Windows or Kokoro voice before disconnecting from the network.

`main.py --lite --offline-ai` explicitly selects local Ollama chat, local Faster-Whisper recognition and Windows voice (or local Kokoro with `--tts kokoro`). Startup checks that Ollama is running and `ollama_model` names an installed model. It rejects cloud AI provider switches and voice previews during that run. This switch covers the built-in chat, transcription and voice routes; explicitly requested web tools, separately configured background integrations and local plugins can still contact the internet. It is not a network firewall.

The viewer API binds to `127.0.0.1` and checks Host and Origin for control requests. Other software running as your Windows user can still access local project files and may connect to local services. Keep your Windows account private, do not share `.env`, and rotate credentials if they were ever published.

For model-generated multi-step tasks, Riruru shows the proposed commands before acting. Say or type `approve plan` within five minutes to run them, or `cancel plan` to discard them. The companion shows each step's result during that session.
