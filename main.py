"""Talk to Riruru: press Enter, speak, and she answers out loud on the avatar page.

    your voice -> asr.py -> text -> llm.py -> her reply -> tts.py -> her voice -> viewer.py -> avatar

Run:  uv run main.py                 (uses asr / tts from character_config.yaml)
      uv run main.py --tts fish      (override the voice)
      uv run main.py --asr groq      (override the ears)
"""
import argparse
import os
from threading import Event, Thread
from time import perf_counter
from urllib.parse import urlencode

from riko import desktop, llm, memory
from riko.config import load_config


def main():
    parser = argparse.ArgumentParser(description="Talk to Riruru.")
    parser.add_argument("--text", action="store_true", help="type and read replies without loading voice models")
    parser.add_argument("--asr", choices=["local", "groq", "google"], help="speech to text (overrides the config)")
    parser.add_argument("--language", help="Groq speech language, such as en, hi, or auto")
    parser.add_argument("--tts", choices=["sovits", "fish", "windows", "cartesia", "edge"], help="her voice (overrides the config)")
    parser.add_argument("--check-ins", action="store_true", help="show a local check-in every ten minutes")
    parser.add_argument("--watch-games", action="store_true", help="show a HUD notice when supported games start or stop")
    parser.add_argument("--barge-in", action="store_true", help="interrupt speech with the microphone, for headset use")
    parser.add_argument("--mate-engine", action="store_true", help="launch a configured Mate Engine installation")
    parser.add_argument("--lite", action="store_true", help="reduce CPU and memory use on Windows")
    parser.add_argument("--list-audio", action="store_true", help="list available audio devices")
    parser.add_argument("--mic", type=int, help="input device index from --list-audio")
    parser.add_argument("--speaker", type=int, help="fallback output device index from --list-audio")
    listening = parser.add_mutually_exclusive_group()
    listening.add_argument("--wake-word", action="store_true", help='listen for "Hey Riruru"')
    listening.add_argument("--push-to-talk", action="store_true", help="use Enter to start and stop recording")
    listening.add_argument("--hotkey", action="store_true", help="hold Ctrl+Space to talk on Windows")
    args = parser.parse_args()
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

    cfg = load_config()
    cfg["text_only"] = args.text
    cfg["lite"] = args.lite
    cfg["wake_word"] = args.wake_word or (args.lite and not (args.push_to_talk or args.hotkey))
    cfg["asr_language"] = args.language or cfg.get("asr_language") or ("en" if cfg["wake_word"] else None)
    cfg["asr"] = args.asr or (
        ("groq" if os.getenv("GROQ_API_KEY") else "local") if args.lite else cfg["asr"]
    )
    cfg["tts"] = args.tts or ("windows" if args.lite else cfg["tts"])
    if args.lite:
        cfg["vrm_model"] = cfg.get("lite_vrm_model", cfg["vrm_model"])

    if args.text:
        print(f"Riruru text chat | model: {cfg['model']} | Ctrl+C to exit")
        llm.check(cfg)
        from riko import viewer

        stop = Event()
        Thread(target=memory.notify_loop, args=(viewer.notify, stop, args.check_ins, args.watch_games), daemon=True).start()
        while True:
            try:
                text = input("You: ").strip()
                if text:
                    print("Riruru:", llm.reply(text, cfg))
            except (KeyboardInterrupt, EOFError):
                stop.set()
                return
            except Exception as e:
                print(f"[error] {type(e).__name__}: {e}")

    from riko import asr, tts, viewer
    print(f"\n=== Riruru  |  model: {cfg['model']}  |  ears: {cfg['asr']}  |  voice: {cfg['tts']} ===")
    llm.check(cfg)
    try:
        asr.check(cfg)
    except Exception as exc:
        if not cfg["wake_word"]:
            raise
        raise SystemExit(f"[asr] Could not initialize hands-free listening: {exc}\n"
                         "Use --lite --push-to-talk to run without the wake-word model.") from exc
    tts.check(cfg)
    viewer.start(cfg)
    if args.mate_engine:
        try:
            desktop.start_mate()
        except (OSError, ValueError) as exc:
            print(f"[mate] {exc}")
    stop = Event()
    Thread(target=memory.notify_loop, args=(viewer.notify, stop, args.check_ins, args.watch_games), daemon=True).start()
    if args.lite:
        query = urlencode({"preview": "original-wine", "lite": 1})
        print(f"[lite] {cfg['asr']} transcription | {cfg['tts']} voice")
        print(f"[lite] Open http://{viewer.HOST}:{viewer.PORT}/?{query} and click Greet Riruru")

    awake = False
    interruption = None
    while True:
        try:
            if cfg["wake_word"]:
                recording = None
                if not awake:
                    viewer.status("Waiting for Hey Riruru", "neutral")
                    recording = asr.wait_for_wake_word()
                    awake = True
                if recording is None:
                    viewer.status("Listening for your command")
                    recording, interruption = interruption, None
                    if recording is None:
                        recording = asr.record_follow_up()
                    if recording is None:
                        awake = False
                        continue
            else:
                viewer.status("Ready to listen")
                recording = asr.record_hotkey() if args.hotkey else asr.record()
                if recording is None:
                    continue
            stopped = perf_counter()
            text = asr.transcribe(recording, cfg)
            if cfg["wake_word"]:
                text = asr.without_wake_word(text)
            transcribed = perf_counter()
            if not text:
                print("(heard nothing, try again)")
                continue
            print(f"You:  {text}")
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
                answer, emotion = llm.respond(text, cfg)
            answered = perf_counter()
            print(f"Riruru: {answer}")
            clip = tts.speak(answer, cfg, emotion=emotion)
            print(f"[time] transcription {transcribed-stopped:.1f}s | "
                  f"reply {answered-transcribed:.1f}s | voice {perf_counter()-answered:.1f}s")
            viewer.status("Speaking", emotion)
            if args.barge_in and cfg["wake_word"] and awake:
                interruption = asr.play_with_barge_in(lambda event: viewer.play(clip, event))
            else:
                viewer.play(clip)
        except (KeyboardInterrupt, EOFError):
            stop.set()
            print("\nBye!")
            return
        except Exception as e:  # one bad turn should not end the chat
            print(f"[error] {type(e).__name__}: {e}")


if __name__ == "__main__":
    main()

