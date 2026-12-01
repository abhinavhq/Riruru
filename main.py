"""Talk to Riruru: press Enter, speak, and she answers out loud on the avatar page.

    your voice -> asr.py -> text -> llm.py -> her reply -> tts.py -> her voice -> viewer.py -> avatar

Run:  uv run main.py                 (uses asr / tts from character_config.yaml)
      uv run main.py --tts fish      (override the voice)
      uv run main.py --asr groq      (override the ears)
"""
import argparse
import os
from time import perf_counter
from urllib.parse import urlencode

from riko import llm
from riko.config import load_config


def main():
    parser = argparse.ArgumentParser(description="Talk to Riruru.")
    parser.add_argument("--text", action="store_true", help="type and read replies without loading voice models")
    parser.add_argument("--asr", choices=["local", "groq"], help="speech to text (overrides the config)")
    parser.add_argument("--tts", choices=["sovits", "fish", "windows"], help="her voice (overrides the config)")
    parser.add_argument("--lite", action="store_true", help="reduce CPU and memory use on Windows")
    args = parser.parse_args()

    cfg = load_config()
    cfg["lite"] = args.lite
    cfg["asr"] = args.asr or (
        ("groq" if os.getenv("GROQ_API_KEY") else "local") if args.lite else cfg["asr"]
    )
    cfg["tts"] = args.tts or ("windows" if args.lite else cfg["tts"])
    if args.lite:
        cfg["vrm_model"] = cfg.get("lite_vrm_model", cfg["vrm_model"])

    if args.text:
        print(f"Riruru text chat | model: {cfg['model']} | Ctrl+C to exit")
        llm.check(cfg)
        while True:
            try:
                text = input("You: ").strip()
                if text:
                    print("Riruru:", llm.reply(text, cfg))
            except (KeyboardInterrupt, EOFError):
                return
            except Exception as e:
                print(f"[error] {type(e).__name__}: {e}")

    from riko import asr, tts, viewer
    print(f"\n=== Riruru  |  model: {cfg['model']}  |  ears: {cfg['asr']}  |  voice: {cfg['tts']} ===")
    llm.check(cfg)
    asr.check(cfg)
    tts.check(cfg)
    viewer.start(cfg)
    if args.lite:
        query = urlencode({"preview": "original-wine", "lite": 1})
        print(f"[lite] {cfg['asr']} transcription | {cfg['tts']} voice")
        print(f"[lite] Open http://{viewer.HOST}:{viewer.PORT}/?{query} and click Greet Riruru")

    while True:
        try:
            recording = asr.record()
            if recording is None:
                continue
            stopped = perf_counter()
            text = asr.transcribe(recording, cfg)
            transcribed = perf_counter()
            if not text:
                print("(heard nothing, try again)")
                continue
            print(f"You:  {text}")
            answer = llm.reply(text, cfg)
            answered = perf_counter()
            print(f"Riruru: {answer}")
            clip = tts.speak(answer, cfg)
            print(f"[time] transcription {transcribed-stopped:.1f}s | "
                  f"reply {answered-transcribed:.1f}s | voice {perf_counter()-answered:.1f}s")
            viewer.play(clip)
        except (KeyboardInterrupt, EOFError):
            print("\nBye!")
            return
        except Exception as e:  # one bad turn should not end the chat
            print(f"[error] {type(e).__name__}: {e}")


if __name__ == "__main__":
    main()

