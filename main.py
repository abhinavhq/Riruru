"""Talk to Riruru: press Enter, speak, and she answers out loud on the avatar page.

    your voice -> asr.py -> text -> llm.py -> her reply -> tts.py -> her voice -> viewer.py -> avatar

Run:  uv run main.py                 (uses asr / tts from character_config.yaml)
      uv run main.py --tts fish      (override the voice)
      uv run main.py --asr groq      (override the ears)
"""
import argparse
import os
import sys
import webbrowser
import subprocess
import importlib.util
import atexit
from threading import Event, Thread
from time import perf_counter
from urllib.parse import urlencode

# Diagnostics exit before these services are used. Keep imports available when
# the module is imported by tests, but do not load the voice/agent stack for
# the standalone read-only doctor command.
if not (__name__ == '__main__' and ('--doctor' in sys.argv or '--alpha-acceptance' in sys.argv)):
    from riko import companion, desktop, llm, memory, offline_ai, plugins, runtime
from riko.config import available_avatar, load_config


class CloudErrorGuard:
    """Stop hands-free capture after repeated cloud chat/transcription failures."""
    def __init__(self, limit=2):
        self.limit = limit
        self.count = 0

    def reset(self):
        self.count = 0

    def failed(self, phase, cfg, error):
        if phase not in {"input", "reply"} or (phase == "input" and cfg.get("asr") != "groq") or cfg.get("offline_ai"):
            self.reset()
            return False
        from openai import APIConnectionError, APITimeoutError, APIStatusError
        transient = False
        seen = set()
        while error is not None and id(error) not in seen:
            seen.add(id(error))
            if isinstance(error, (APIConnectionError, APITimeoutError)) or (
                isinstance(error, APIStatusError) and
                (error.status_code in {408, 429} or error.status_code >= 500)
            ):
                transient = True
                break
            error = error.__cause__
        if not transient:
            self.reset()
            return False
        self.count += 1
        return self.count >= self.limit


def main():
    parser = argparse.ArgumentParser(description="Talk to Riruru.")
    parser.add_argument("--text", action="store_true", help="type and read replies without loading voice models")
    parser.add_argument("--asr", choices=["local", "groq", "google"], help="speech to text (overrides the config)")
    parser.add_argument("--language", help="Groq speech language, such as en, hi, or auto")
    parser.add_argument("--tts", choices=["sovits", "fish", "windows", "cartesia", "edge", "kokoro", "elevenlabs"], help="her voice (overrides the config)")
    parser.add_argument("--check-ins", action="store_true", help="show a local check-in every ten minutes")
    parser.add_argument("--watch-games", action="store_true", help="show a HUD notice when supported games start or stop")
    parser.add_argument("--barge-in", action="store_true", help="interrupt speech with the microphone, for headset use")
    parser.add_argument("--mate-engine", action="store_true", help="launch a configured Mate Engine installation")
    parser.add_argument("--enable-plugins", action="store_true", help="explicitly run local Python plugins in-process (trusted code only)")
    parser.add_argument("--lite", action="store_true", help="reduce CPU and memory use on Windows")
    parser.add_argument("--full", action="store_true", help="override lite_default for full rendering and configured speech services")
    parser.add_argument("--studio", action="store_true", help="open the local avatar studio without speech services")
    parser.add_argument("--viewer", action="store_true", help="show the avatar and browser chat in text mode")
    parser.add_argument("--no-browser", action="store_true", help="serve the avatar without opening a browser")
    parser.add_argument("--desktop", action="store_true", help="open the optional floating desktop avatar window")
    parser.add_argument("--briefing", action="store_true", help="show a morning briefing on startup")
    parser.add_argument("--live", action="store_true", help="use optional Gemini Live native audio (requires GEMINI_API_KEY)")
    parser.add_argument("--offline-ai", action="store_true", help="use local Ollama chat, local transcription and local voice")
    parser.add_argument("--doctor", action="store_true", help="run read-only setup diagnostics and exit")
    parser.add_argument("--doctor-audio", action="store_true", help="with --doctor, list audio devices without recording")
    parser.add_argument("--doctor-mic-test", action="store_true", help="with --doctor, capture 0.5 seconds from the default mic and discard it")
    parser.add_argument("--doctor-speaker-test", action="store_true", help="with --doctor, send 0.5 seconds of silence to the default speaker")
    parser.add_argument("--doctor-services", action="store_true", help="with --doctor, check the configured local Ollama model")
    parser.add_argument("--doctor-viewer", action="store_true", help="with --doctor, test an ephemeral local viewer HTTP endpoint")
    parser.add_argument("--doctor-report", metavar="PATH", help="with --doctor, save a JSON report inside the project")
    parser.add_argument("--alpha-acceptance", action="store_true", help="guide a physical Alpha acceptance session")
    parser.add_argument("--alpha-report", metavar="PATH", help="with --alpha-acceptance, save a redacted JSON result inside the project")
    parser.add_argument("--list-audio", action="store_true", help="list available audio devices")
    parser.add_argument("--mic", type=int, help="input device index from --list-audio")
    parser.add_argument("--speaker", type=int, help="fallback output device index from --list-audio")
    listening = parser.add_mutually_exclusive_group()
    listening.add_argument("--wake-word", action="store_true", help='listen for "Hey Riruru"')
    listening.add_argument("--push-to-talk", action="store_true", help="use Enter to start and stop recording")
    listening.add_argument("--hotkey", action="store_true", help="hold Ctrl+Space to talk on Windows")
    args = parser.parse_args()
    if args.alpha_report and not args.alpha_acceptance:
        parser.error('--alpha-report requires --alpha-acceptance.')
    if args.alpha_acceptance:
        if args.doctor:
            parser.error('--alpha-acceptance cannot run with --doctor.')
        from riko import alpha_acceptance
        try:
            alpha_acceptance.run(report_path=args.alpha_report)
        except ValueError as exc:
            parser.error(str(exc))
        return
    if (args.doctor_audio or args.doctor_mic_test or args.doctor_speaker_test or args.doctor_services or args.doctor_viewer or args.doctor_report) and not args.doctor:
        parser.error("--doctor-audio, --doctor-mic-test, --doctor-speaker-test, --doctor-services, --doctor-viewer and --doctor-report require --doctor.")
    if args.doctor:
        from riko import doctor
        report = doctor.collect(audio=args.doctor_audio, services=args.doctor_services,
                                viewer_http=args.doctor_viewer, microphone_capture=args.doctor_mic_test,
                                speaker_stream=args.doctor_speaker_test)
        for check in report['checks']:
            print(f"[{check['status']}] {check['id']}: {check['detail']}")
            if check['suggestion']:
                print(f"  Fix: {check['suggestion']}")
        if args.doctor_report:
            try:
                saved = doctor.write_report(report, args.doctor_report)
            except ValueError as exc:
                parser.error(str(exc))
            print(f"Report saved to {saved}")
        raise SystemExit(1 if any(check['status'] == 'fail' for check in report['checks']) else 0)
    if args.desktop and importlib.util.find_spec("webview") is None:
        parser.error("Install the desktop extra with uv sync --extra companion --extra desktop.")
    if args.live and (args.text or args.push_to_talk or args.hotkey):
        parser.error("--live uses native streaming audio. Use --wake-word to begin it with Hey Riruru.")
    if args.offline_ai and args.live:
        parser.error("--offline-ai cannot use Gemini Live.")
    if args.live and not os.getenv("GEMINI_API_KEY"):
        parser.error("Set GEMINI_API_KEY locally to enable --live.")
    if args.studio:
        from riko import viewer

        viewer.serve_studio(open_browser=not args.no_browser)
        return
    if args.hotkey and os.name != "nt":
        parser.error("--hotkey requires Windows.")
    if args.mate_engine and (os.name != "nt" or args.text):
        parser.error("--mate-engine is available in Windows voice mode.")
    if args.list_audio or args.mic is not None or args.speaker is not None:
        import sounddevice as sd

        if args.list_audio:
            print(sd.query_devices())
            return
        try:
            if args.mic is not None:
                sd.check_input_settings(device=args.mic, channels=1, samplerate=16000)
                sd.default.device[0] = args.mic
            if args.speaker is not None:
                if sd.query_devices(args.speaker, "output")["max_output_channels"] < 1:
                    raise ValueError("Selected device has no output channels.")
                sd.default.device[1] = args.speaker
        except (ValueError, sd.PortAudioError) as exc:
            parser.error(f"{exc} Use --list-audio to check available devices.")

    for output in (sys.stdout, sys.stderr):
        if hasattr(output, "reconfigure"):
            output.reconfigure(errors="replace")
    saved = runtime.load()
    cfg = {**load_config(), **saved}
    cfg["text_only"] = args.text
    lite_mode = args.lite or (cfg.get("lite_default", False) and not args.full)
    cfg["lite"] = lite_mode
    cfg["wake_word"] = args.wake_word or (lite_mode and not (args.push_to_talk or args.hotkey))
    cfg["asr_language"] = args.language or cfg.get("asr_language") or ("en" if cfg["wake_word"] else None)
    cfg["asr"] = args.asr or (
        ("groq" if os.getenv("GROQ_API_KEY") else "local") if lite_mode else cfg["asr"]
    )
    cfg["tts"] = args.tts or saved.get("tts") or ("windows" if lite_mode else cfg["tts"])
    cfg["runtime_mode"] = "live" if args.live else "text" if args.text else "voice"
    if args.live:
        cfg["asr"] = "local"
    cfg["check_ins"] = args.check_ins or cfg.get("check_ins", False)
    cfg["barge_in"] = args.barge_in
    cfg["watch_games"] = args.watch_games or cfg.get("watch_games", False)
    if args.offline_ai:
        try:
            offline_ai.configure(cfg, asr=args.asr, tts=args.tts, live=args.live)
            offline_ai.check_model(cfg)
        except ValueError as exc:
            parser.error(str(exc))
    runtime.configure(cfg)
    runtime.apply_devices(cfg)
    plugins.configure(args.enable_plugins)
    atexit.register(memory.start_session())
    if lite_mode:
        cfg["vrm_model"] = cfg.get("lite_vrm_model", cfg["vrm_model"])
    cfg["vrm_model"] = available_avatar(cfg["vrm_model"])
    from riko import viewer
    from riko.window import stop_when_closed
    stop = Event()
    ui_mode = args.viewer or args.desktop

    if not args.text or ui_mode:
        session_token = viewer.start(cfg)
        viewer.status("Starting Riruru")
        query = urlencode({"lite": int(lite_mode), **({"session": session_token} if isinstance(session_token, str) and session_token else {})})
        url = f"http://{viewer.HOST}:{viewer.PORT}/?{query}"
        if args.desktop:
            child = subprocess.Popen([sys.executable, "-m", "riko.window", url],
                                      creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
            atexit.register(lambda: child.terminate() if child.poll() is None else None)
            stop_when_closed(child, stop, runtime.input_pending, runtime.interrupt)
        elif not args.no_browser and cfg.get("open_browser", True):
            webbrowser.open(url)
        print(f"[avatar] Riruru character studio: {url}")
        print("[avatar] Click Greet Riruru once to enable voice and lip sync.")
    if args.briefing or cfg.get("morning_briefing"):
        viewer.notify("Morning briefing", companion.briefing(cfg))

    if args.text:
        print(f"Riruru text chat | model: {cfg.get('ollama_model') if cfg.get('offline_ai') else cfg['model']} | Ctrl+C to exit")
        llm.check(cfg)
        from riko import viewer

        Thread(target=memory.notify_loop, args=(viewer.notify, stop, cfg["check_ins"], cfg["watch_games"]), daemon=True).start()
        Thread(target=companion.monitor_loop, args=(viewer.notify, stop, cfg), daemon=True).start()
        if ui_mode:
            viewer.status("Ready for typed chat")
            def terminal_input():
                while not stop.is_set():
                    try:
                        runtime.submit(input("You: "))
                    except (KeyboardInterrupt, EOFError):
                        stop.set()
                    except ValueError as exc:
                        print(exc)
            Thread(target=terminal_input, daemon=True).start()
        while not stop.is_set():
            try:
                text = runtime.take() if ui_mode else input("You: ").strip()
                if stop.is_set():
                    return
                if ui_mode and not text:
                    if stop.wait(.1):
                        return
                    continue
                if text:
                    runtime.message("user", text)
                    viewer.status("Thinking")
                    answer, emotion = llm.respond(text, cfg)
                    runtime.message("assistant", answer)
                    viewer.status("Ready for typed chat", emotion)
                    print("Riruru:", answer)
            except (KeyboardInterrupt, EOFError):
                stop.set()
                return
            except Exception as e:
                print(f"[error] {type(e).__name__}: {e}")

    from riko import asr, tts, viewer
    model_name = cfg.get("gemini_live_model", "gemini-3.1-flash-live-preview") if args.live else cfg.get('ollama_model') if cfg.get('offline_ai') else cfg["model"]
    voice_name = "Gemini " + cfg.get("gemini_voice", "Kore") if args.live else cfg["tts"]
    print(f"\n=== Riruru  |  model: {model_name}  |  ears: {cfg['asr']}  |  voice: {voice_name} ===")
    if not args.live:
        llm.check(cfg)
    try:
        if not args.live or cfg["wake_word"]:
            asr.check(cfg)
    except Exception as exc:
        if not cfg["wake_word"]:
            raise
        raise SystemExit(f"[asr] Could not initialize hands-free listening: {exc}\n"
                         "Use --lite --push-to-talk to run without the wake-word model.") from exc
    if not args.live:
        tts.check(cfg)
    if args.mate_engine:
        try:
            desktop.start_mate()
        except (OSError, ValueError) as exc:
            print(f"[mate] {exc}")
    Thread(target=memory.notify_loop, args=(viewer.notify, stop, cfg["check_ins"], cfg["watch_games"]), daemon=True).start()
    Thread(target=companion.monitor_loop, args=(viewer.notify, stop, cfg), daemon=True).start()
    if args.live:
        import asyncio
        from riko.live import run

        try:
            asyncio.run(run(cfg, stop=stop))
        except KeyboardInterrupt:
            print("\nBye!")
        finally:
            stop.set()
        return
    if lite_mode:
        print(f"[lite] {cfg['asr']} transcription | {cfg['tts']} voice")
        print('[lite] Open the private [avatar] URL printed above and click Greet Riruru')

    awake = False
    interruption = None
    cloud_errors = CloudErrorGuard()
    input_errors = 0
    pause_reason = None
    while not stop.is_set():
        try:
            io_phase = "input"
            runtime.apply_devices(cfg)
            text = runtime.take()
            if stop.is_set():
                break
            if (runtime.muted.is_set() or runtime.media_audio.is_set()) and not text:
                viewer.status("Microphone paused for video sound" if runtime.media_audio.is_set()
                              else pause_reason or "Microphone paused")
                stop.wait(.1)
                continue
            if not runtime.muted.is_set():
                pause_reason = None
            if text:
                recording = None
            elif cfg["wake_word"]:
                recording = None
                if not awake:
                    viewer.status("Waiting for Hey Riruru", "neutral")
                    recording = asr.wait_for_wake_word(stop=runtime.input_pending)
                    if stop.is_set():
                        break
                    text = runtime.take()
                    awake = True
                if recording is None and not text and not (runtime.muted.is_set() or runtime.media_audio.is_set()):
                    viewer.status("Listening for your command")
                    recording, interruption = interruption, None
                    if recording is None:
                        recording = asr.record_follow_up(stop=runtime.input_pending)
                        if stop.is_set():
                            break
                        text = runtime.take()
                    if recording is None and not text:
                        awake = False
                        continue
            else:
                viewer.status("Ready to listen")
                recording = asr.record_hotkey(stop=runtime.input_pending) if args.hotkey else asr.record(stop=runtime.input_pending)
                if stop.is_set():
                    break
                if recording is None:
                    continue
            stopped = perf_counter()
            if stop.is_set():
                break
            if not text:
                if recording is None:
                    continue
                text = asr.transcribe(recording, cfg)
            if cfg["wake_word"]:
                text = asr.without_wake_word(text)
            transcribed = perf_counter()
            if not text:
                print("(heard nothing, try again)")
                continue
            input_errors = 0
            print(f"You:  {text}")
            if companion.is_echo(text):
                print("[asr] Ignored a repeat of Riruru's recent speech.")
                continue
            runtime.message("user", text)
            runtime.interrupt.clear()
            viewer.status("Thinking")
            if cfg["wake_word"] and text.casefold().strip(" .!?") in {
                "go to sleep", "stop listening", "go back to sleep"
            }:
                awake = False
                answer = "Going to sleep, senpai."
                emotion = "tiredness"
            else:
                if text.casefold().strip(" .!?") in {"exit riruru", "quit riruru", "goodbye riruru"}:
                    raise EOFError
                io_phase = "reply"
                answer, emotion = llm.respond(text, cfg)
            answered = perf_counter()
            print(f"Riruru: {answer}")
            runtime.message("assistant", answer)
            companion.spoken(answer)
            cloud_errors.reset()
            viewer.status("Speaking", emotion)
            io_phase = "output"

            def play_segment(sentence, path, stop_event):
                viewer.transcript(sentence)
                viewer.play(path, stop_event)

            def deliver(stop_event):
                tts.play_sentences(answer, dict(cfg), emotion, stop_event, play_segment)

            if args.barge_in and cfg["wake_word"] and awake:
                interruption = asr.play_with_barge_in(deliver)
            else:
                deliver(runtime.interrupt)
            companion.spoken(answer)
        except (KeyboardInterrupt, EOFError):
            stop.set()
            print("\nBye!")
            return
        except Exception as e:  # one bad turn should not end the chat
            import sounddevice as sd
            key = "speaker_name" if io_phase == "output" else "mic_name"
            if isinstance(e, sd.PortAudioError) and cfg.get(key):
                runtime.settings({key: ""})
                sd.default.device[1 if io_phase == "output" else 0] = -1
                print("[audio] Selected device failed. Falling back to the system default.")
            print(f"[error] {type(e).__name__}: {e}")
            viewer.status("Request failed; ready to retry")
            cloud_pause = cfg["wake_word"] and cloud_errors.failed(io_phase, cfg, e)
            if io_phase == "input":
                awake = False
                input_errors += 1
            if cloud_pause:
                runtime.muted.set()
                awake = False
                pause_reason = "Microphone paused: cloud service unavailable"
                viewer.status(pause_reason)
                print("[network] Repeated cloud errors paused the microphone. "
                      "Resume mic in the viewer after the service returns, or restart in a configured offline mode.")
                cloud_errors.reset()
                input_errors = 0
            elif cfg["wake_word"] and io_phase == "input" and input_errors >= 2:
                runtime.muted.set()
                pause_reason = "Microphone paused: repeated input errors"
                viewer.status(pause_reason)
                print("[asr] Repeated input errors paused the microphone. Check the selected audio device, "
                      "then select Resume mic in the viewer.")
                input_errors = 0
    print("\n[desktop] Window closed; Riruru stopped.")


if __name__ == "__main__":
    main()

