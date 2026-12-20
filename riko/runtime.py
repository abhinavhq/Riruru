"""Shared companion state and the bounded keyboard/voice command inbox."""
import json
import os
import platform
import queue
import threading
from datetime import datetime
from uuid import uuid4

from riko.config import ROOT

SETTINGS = ROOT / ".riruru" / "settings.json"
_lock = threading.RLock()
inbox = queue.Queue(maxsize=20)
input_pending = threading.Event()
interrupt = threading.Event()
muted = threading.Event()
media_audio = threading.Event()
_mic_level = 0
_clipboard = {"revision": 0, "text": ""}
_cfg = {}
_messages = []
_avatar = None
_revision = 0
_session = uuid4().hex
_allowed = {
    "behavior", "cognitive",
    "assistant_name", "user_name", "personality", "edge_voice", "voice_adapt", "reference_id", "reference_text", "speech_language", "reference_language", "pronunciations", "eleven_voice", "windows_voice", "kokoro_voice", "asr_language",
    "mic_name", "speaker_name", "check_ins", "watch_games", "morning_briefing",
    "home_city", "open_browser", "voice_rate", "voice_pitch", "native_reminders", "tts", "gemini_voice", "semantic_memory", "clipboard_watch",
}
_personalities = {"warm", "playful", "soft", "professional", "quiet", "energetic"}
_device_names = None


def load():
    if not SETTINGS.exists():
        return {}
    try:
        data = json.loads(SETTINGS.read_text(encoding="utf-8"))
        return validate(data)
    except (OSError, ValueError, TypeError):
        print("[settings] Saved settings could not be read. Using character_config.yaml.")
        return {}


def validate(values):
    if not isinstance(values, dict) or set(values) - _allowed:
        raise ValueError("Unsupported settings.")
    result = {}
    for key, value in values.items():
        if key == 'cognitive':
            from riko.cognitive import options
            value = options(value)
        elif key == 'behavior':
            from riko.behavior import options
            value = options(value)
        elif key in {"voice_adapt", "check_ins", "watch_games", "morning_briefing", "open_browser", "native_reminders", "semantic_memory", "clipboard_watch"}:
            if not isinstance(value, bool):
                raise ValueError(key + " must be true or false.")
        elif key == "pronunciations":
            if not isinstance(value, dict) or len(value) > 80 or any(
                not isinstance(k, str) or not isinstance(v, str) or not 1 <= len(k.strip()) <= 60
                or not 1 <= len(v.strip()) <= 100 or not k.isprintable() or not v.isprintable()
                for k, v in value.items()
            ):
                raise ValueError("Use up to 80 word-to-pronunciation entries.")
        elif key in {"voice_rate", "voice_pitch"}:
            if type(value) is not int or not -5 <= value <= 8:
                raise ValueError("Voice adjustments must be integers from -5 to 8.")
        elif not isinstance(value, str) or len(value) > 120 or any(ord(c) < 32 for c in value):
            raise ValueError("Invalid " + key + ".")
        if key in {"speech_language", "reference_language"} and value not in {"auto","en","ja","ko","zh","hi"}:
            raise ValueError("Unsupported language.")
        if key == "reference_id" and value:
            from riko.voice_reference import filename
            if not filename(value).is_file():
                raise ValueError("Reference recording is missing.")
        if key == "personality" and value not in _personalities:
            raise ValueError("Choose a supported personality.")
        if key in {"assistant_name", "edge_voice"} and not value.strip():
            raise ValueError(key + " cannot be empty.")
        if key == "asr_language" and value and not (value == "auto" or value.replace("-", "").isalpha()):
            raise ValueError("Use a language code such as en, hi, or auto.")
        if key == "tts" and value not in {"windows", "edge", "cartesia", "fish", "sovits", "kokoro", "elevenlabs"}:
            raise ValueError("Choose a supported voice service.")
        if key == "gemini_voice" and value not in {"Kore", "Aoede", "Leda", "Zephyr", "Puck"}:
            raise ValueError("Choose a supported Gemini voice.")
        result[key] = value
    return result


def configure(cfg):
    global _cfg, _session, _avatar, _revision
    with _lock:
        _cfg = cfg
        _session = uuid4().hex
        _avatar = None
        _revision = 0
    from riko import behavior
    behavior.configure(cfg)
    from riko import cognitive
    cognitive.configure()
    from riko import activity
    activity.configure()


def settings(values):
    patch = validate(values)
    if _cfg.get('offline_ai') and patch.get('tts') not in {None, 'windows', 'kokoro'}:
        raise ValueError('Offline AI mode allows only Windows or Kokoro voice. Restart without --offline-ai for cloud voices.')
    for backend, keys in {"cartesia": ["CARTESIA_API_KEY", "CARTESIA_VOICE_ID"], "fish": ["FISH_API_KEY"]}.items():
        if patch.get("tts") == backend and any(not os.getenv(k) for k in keys):
            raise ValueError("Configure " + ", ".join(keys) + " locally before selecting " + backend + ".")
    with _lock:
        saved = {**load(), **patch}
        SETTINGS.parent.mkdir(parents=True, exist_ok=True)
        temp = SETTINGS.with_suffix(".tmp")
        temp.write_text(json.dumps(saved, indent=2), encoding="utf-8")
        temp.replace(SETTINGS)
        _cfg.update(patch)
    return saved


def submit(text):
    if not isinstance(text, str) or not text.strip() or len(text) > 4000:
        raise ValueError("Enter a command between 1 and 4000 characters.")
    with _lock:
        try:
            inbox.put_nowait(text.strip())
        except queue.Full as exc:
            raise ValueError("The command queue is full. Wait for Riruru to finish.") from exc
        input_pending.set()


def take():
    with _lock:
        try:
            text = inbox.get_nowait()
        except queue.Empty:
            input_pending.clear()
            return None
        if inbox.empty():
            input_pending.clear()
        return text


def message(role, text):
    with _lock:
        _messages.append({"role": role, "text": str(text), "at": datetime.now().astimezone().isoformat()})
        del _messages[:-100]


def clear_private_session():
    """Discard conversation and clipboard text held in this process."""
    with _lock:
        _messages.clear()
        _clipboard.update(revision=_clipboard['revision'] + 1, text='')


def microphone_level(level):
    global _mic_level
    _mic_level = max(0, min(1, float(level) * 6))


def clipboard(text):
    with _lock:
        text = text[:4000]
        if _clipboard["text"] != text:
            _clipboard.update(revision=_clipboard["revision"] + 1, text=text)


def announce(text):
    submit("read notification " + text[:3900])


def avatar(action, **args):
    global _avatar, _revision
    with _lock:
        _revision += 1
        _avatar = {"revision": _revision, "action": action, **args}


def snapshot():
    from riko import behavior
    from riko import cognitive
    from riko import senses
    from riko import activity
    with _lock:
        return {
            "behavior": behavior.snapshot(_cfg),
            "cognitive": cognitive.snapshot(),
            "senses": senses.snapshot(),
            "activity": activity.snapshot(),
            "messages": list(_messages), "avatar": _avatar,
            "session": _session,
            "settings": {k: _cfg[k] for k in _allowed if k in _cfg},
            "muted": muted.is_set(), "mediaAudio": media_audio.is_set(), "micLevel": _mic_level, "queue": inbox.qsize(),
            "clipboard": dict(_clipboard),
            "name": _cfg.get("assistant_name", "Riruru"),
            "os": platform.system(), "voice": _cfg.get("tts", ""),
            "mode": _cfg.get("runtime_mode", "studio"),
            "offlineAI": bool(_cfg.get('offline_ai')),
            "services": {name: bool(os.getenv(key)) for name, key in {
                "groq": "OPENAI_API_KEY", "cerebras": "CEREBRAS_API_KEY",
                "cartesia": "CARTESIA_API_KEY", "stocks": "ALPHA_VANTAGE_API_KEY",
                "gemini": "GEMINI_API_KEY",
            }.items()},
        }


def device_list():
    import sounddevice as sd

    result = {"input": [], "output": []}
    seen = {"input": set(), "output": set()}
    devices = sd.query_devices()
    for direction, channels in [("input", "max_input_channels"), ("output", "max_output_channels")]:
        for index, device in enumerate(devices):
            name = device["name"]
            if not device[channels] or name in seen[direction] or any(x in name for x in ("Sound Mapper", "Primary Sound")):
                continue
            try:
                if direction == "input":
                    sd.check_input_settings(device=index, channels=1, samplerate=16000)
                else:
                    sd.check_output_settings(device=index, channels=1, samplerate=device["default_samplerate"])
            except (sd.PortAudioError, ValueError):
                continue
            result[direction].append({"id": index, "name": name})
            seen[direction].add(name)
    return result


def apply_devices(cfg):
    global _device_names
    import sounddevice as sd

    names = (cfg.get("mic_name", ""), cfg.get("speaker_name", ""))
    if _device_names == names:
        return
    previous = _device_names
    _device_names = names
    choices = device_list() if any(names) else {}
    for key, direction, index in [("mic_name", "input", 0), ("speaker_name", "output", 1)]:
        if not cfg.get(key):
            if previous and previous[index]:
                sd.default.device[index] = -1
            continue
        match = next((d for d in choices[direction] if d["name"] == cfg[key]), None)
        if match:
            sd.default.device[index] = match["id"]
        else:
            print(f"[audio] Saved {direction} device unavailable. Using the system default.")
