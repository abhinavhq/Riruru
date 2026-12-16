"""Her ears: record your voice (push-to-talk) and turn it into text.

asr: local -> Faster-Whisper on your PC
asr: groq  -> Groq's online Whisper
"""
import io
import os
import re
from collections import deque
from functools import lru_cache
from threading import Event, Thread
from time import sleep

import numpy as np
import sounddevice as sd
import soundfile as sf
from openai import OpenAI

from riko.config import need_key
from riko import runtime

SAMPLE_RATE = 16000                # what Whisper expects
WHISPER_MODEL = "base.en"          # bigger = more accurate, slower: small.en, medium.en
WHISPER_DEVICE = "cpu"             # "cuda" for an NVIDIA GPU (needs CUDA + cuDNN)
GROQ_MODEL = "whisper-large-v3-turbo"
CONVERSATION_IDLE_BLOCKS = 4000  # two minutes of 30 ms blocks

_whisper = None  # Faster-Whisper model, loaded once by check()
_wake_model = None
_WAKE = re.compile(r"^hey[\s,!.:-]+(?:ri[\s-]*ru[\s-]*ru|ree[\s-]*roo[\s-]*roo|rirou)"
                   r"(?=$|[\s,.!?:-])[\s,.!?:-]*", re.IGNORECASE)


def check(cfg):
    global _whisper, _wake_model
    if cfg["asr"] == "groq":
        need_key("GROQ_API_KEY", "asr: groq")
    elif cfg["asr"] == "google":
        try:
            import speech_recognition  # noqa: F401
        except ImportError as exc:
            raise RuntimeError("Install SpeechRecognition to use --asr google.") from exc
    else:
        from faster_whisper import WhisperModel

        model = "tiny.en" if cfg.get("lite") else WHISPER_MODEL
        options = {"cpu_threads": 2} if cfg.get("lite") else {}
        print(f"[asr] loading Faster-Whisper {model} on {WHISPER_DEVICE} (first run may download it)...")
        _whisper = WhisperModel(model, device=WHISPER_DEVICE, compute_type="int8", **options)
    if cfg.get("wake_word"):
        if cfg["asr"] == "local" and cfg.get("lite"):
            _wake_model = _whisper
        else:
            from faster_whisper import WhisperModel

            print("[asr] Loading local wake-word model (first run may download it)...")
            _wake_model = WhisperModel("tiny.en", device="cpu", compute_type="int8", cpu_threads=2)


def _enter(prompt, stop):
    if stop is None:
        input(prompt)
        return True
    print(prompt, end="", flush=True)
    if os.name == "nt":
        import msvcrt
        while not stop.is_set():
            if msvcrt.kbhit():
                key = msvcrt.getwch()
                if key in {"\r", "\n"}:
                    print()
                    return True
                if key == "\x03":
                    raise KeyboardInterrupt
            sleep(.025)
    else:
        import select
        import sys
        while not stop.is_set():
            if select.select([sys.stdin], [], [], .05)[0]:
                if not sys.stdin.readline():
                    raise EOFError
                return True
    return False


def record(stop=None):
    """Push-to-talk: Enter to start, Enter to stop. Returns WAV bytes, or None if nothing was recorded."""
    if not _enter("\nPress ENTER to talk...", stop):
        return None
    chunks = []
    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32",
                        callback=lambda data, *_: chunks.append(data.copy())):
        if not _enter("Recording... press ENTER to stop", stop):
            return None
    if not chunks:
        return None
    audio = np.concatenate(chunks)
    return _wav(audio)


def _wav(audio):
    print(f"[asr] recorded {len(audio) / SAMPLE_RATE:.1f}s")
    wav = io.BytesIO()
    sf.write(wav, audio, SAMPLE_RATE, format="WAV")
    return wav.getvalue()


def record_hotkey(stop=None):
    """Hold Ctrl+Space to capture a command on Windows."""
    from ctypes import windll

    def held():
        return all(windll.user32.GetAsyncKeyState(key) & 0x8000 for key in (0x11, 0x20))

    print("\nHold Ctrl+Space to talk...", flush=True)
    while not held():
        if stop is not None and stop.is_set():
            return None
        sleep(0.025)
    chunks = []
    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32", blocksize=480) as stream:
        while held() and len(chunks) < 665:
            if stop is not None and stop.is_set():
                return None
            block, _ = stream.read(480)
            chunks.append(block)
    while held():
        if stop is not None and stop.is_set():
            return None
        sleep(0.025)
    return _wav(np.concatenate(chunks)) if len(chunks) >= 5 else None


def _listen(stream, *, wait_blocks, max_blocks, pause_blocks, stop=None, on_start=None):
    """Capture one utterance with pre-roll and an adaptive silence threshold."""
    recent = deque(maxlen=8)
    captured = []
    noise = 0.0015
    quiet = voiced = onset = 0
    for _ in range(wait_blocks + max_blocks):
        if stop is not None and stop.is_set() and not captured:
            return None
        block, overflow = stream.read(480)  # 30 ms at 16 kHz
        if overflow:
            recent.clear()
        level = float(np.sqrt(np.mean(np.square(block - block.mean()))))
        runtime.microphone_level(level)
        speaking = level > max(0.003, noise * 3.2)
        if not captured:
            recent.append(block)
            noise = noise * 0.96 + min(level, noise * 1.6) * 0.04
            onset = onset + 1 if speaking else 0
            if onset >= (6 if on_start else 3):
                captured.extend(recent)
                voiced = onset
                if on_start:
                    on_start()
            elif _ >= wait_blocks:
                return None
            continue
        captured.append(block)
        if speaking:
            voiced += 1
            quiet = 0
        else:
            quiet += 1
        if quiet >= pause_blocks or len(captured) >= max_blocks:
            if voiced >= 7:
                tail = max(0, quiet - 4)
                return np.concatenate(captured[:-tail] if tail else captured).ravel()
            captured.clear()
            recent.clear()
            quiet = voiced = onset = 0
    return None


def play_with_barge_in(play):
    """Play a reply while capturing a possible interruption on a headset mic."""
    interrupt = Event()
    playback_done = Event()
    ready = Event()
    captured = []

    def listen():
        try:
            with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32", blocksize=480) as stream:
                ready.set()
                audio = _listen(stream, wait_blocks=4000, max_blocks=665, pause_blocks=26,
                                stop=playback_done, on_start=interrupt.set)
                if audio is not None:
                    captured.append(_wav(audio))
        except sd.PortAudioError as exc:
            print(f"[asr] Interruption mic unavailable: {exc}")
        finally:
            ready.set()

    monitor = Thread(target=listen, daemon=True)
    monitor.start()
    try:
        ready.wait(2)
        play(interrupt)
    finally:
        playback_done.set()
        monitor.join(22 if interrupt.is_set() else 2)
    return captured[0] if captured else None


def _wake_text(audio):
    segments, _ = _wake_model.transcribe(
        audio, language="en", beam_size=1, condition_on_previous_text=False,
        temperature=0, without_timestamps=True,
        hotwords="Hey " + runtime.snapshot()["name"],
    )
    return "".join(segment.text for segment in segments).strip()


def wait_for_wake_word(stop=None):
    """Wait for local detection and return audio only for an inline command."""
    print(f'\nWaiting for "Hey {runtime.snapshot()["name"]}"...', flush=True)
    while True:
        if stop is not None and stop.is_set():
            return None
        with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32", blocksize=480) as stream:
            audio = _listen(stream, wait_blocks=200, max_blocks=400, pause_blocks=19, stop=stop)
        if audio is None:
            continue
        wake_text = _wake_text(audio)
        wake = _wake_pattern().match(wake_text)
        if not wake:
            continue
        if wake_text[wake.end():].strip():
            return _wav(audio)
        if os.name == "nt":
            import winsound
            try:
                winsound.Beep(850, 95)
            except RuntimeError:
                pass
        return None


def record_follow_up(stop=None):
    """Record the next turn, or return None when the active session goes idle."""
    print("Listening... speak when ready, or say 'go to sleep'.", flush=True)
    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32", blocksize=480) as stream:
        audio = _listen(stream, wait_blocks=CONVERSATION_IDLE_BLOCKS, max_blocks=665, pause_blocks=26, stop=stop)
    return _wav(audio) if audio is not None else None


def without_wake_word(text):
    return _wake_pattern().sub("", text, count=1).strip()


def _wake_pattern():
    name = runtime.snapshot()["name"]
    if name.casefold() == "riruru":
        return _WAKE
    return re.compile(_WAKE.pattern + r"|^hey[\s,!.:-]+" + re.escape(name)
                      + r"(?=$|[\s,.!?:-])[\s,.!?:-]*", re.I)


@lru_cache(maxsize=1)
def _groq_client(api_key):
    return OpenAI(api_key=api_key, base_url="https://api.groq.com/openai/v1", timeout=12, max_retries=0)


def transcribe(wav_bytes, cfg):
    if cfg.get('offline_ai') and cfg['asr'] != 'local':
        from riko.offline_ai import require_local
        require_local(cfg, 'transcription')
    if cfg["asr"] == "groq":
        groq = _groq_client(os.getenv("GROQ_API_KEY"))
        language = cfg.get("asr_language")
        options = {"language": language} if language and language != "auto" else {}
        text = groq.audio.transcriptions.create(model=GROQ_MODEL, file=("you.wav", wav_bytes), **options).text
    elif cfg["asr"] == "google":
        import speech_recognition as sr

        recognizer = sr.Recognizer()
        recognizer.operation_timeout = 8
        with sr.AudioFile(io.BytesIO(wav_bytes)) as source:
            audio = recognizer.record(source)
        language = cfg.get("asr_language")
        try:
            text = recognizer.recognize_google(audio, language=language if language not in {None, "auto"} else "en-US")
        except sr.UnknownValueError:
            return ""
    else:
        segments, _ = _whisper.transcribe(io.BytesIO(wav_bytes), beam_size=1)
        text = "".join(s.text for s in segments)  # each segment already starts with a space
    from riko.behavior import analyze_audio
    analyze_audio(wav_bytes, cfg, text)
    return text.strip()


if __name__ == "__main__":
    # Talk into your mic and see what she hears: uv run python -m riko.asr
    from riko.config import load_config
    cfg = load_config()
    check(cfg)
    print("You said:", transcribe(record(), cfg))
