"""Optional CPU Kokoro ONNX voice provider; model files remain local."""
import io
import threading
from pathlib import Path
import soundfile as sf
from riko.config import ROOT

MODEL = ROOT / 'models' / 'kokoro' / 'kokoro-v1.0.onnx'
VOICES = ROOT / 'models' / 'kokoro' / 'voices-v1.0.bin'
_lock = threading.RLock()
_engine = None


def available():
    try:
        from kokoro_onnx import Kokoro
    except ImportError as exc:
        raise RuntimeError('Kokoro is not installed. Run uv sync --extra kokoro, then install its model files as documented.') from exc
    if not MODEL.is_file() or not VOICES.is_file():
        raise RuntimeError('Kokoro model files are missing from models/kokoro. See docs/voice-engine-scope.md for setup.')
    return Kokoro


def engine():
    global _engine
    with _lock:
        cls = available()
        if _engine is None:
            _engine = cls(str(MODEL), str(VOICES))
        return _engine


def voices():
    with _lock:
        return [str(v) for v in engine().get_voices() if str(v).startswith(('af_', 'bf_'))]


def synthesize(text, cfg, emotion='neutral'):
    voice = cfg.get('kokoro_voice') or 'af_heart'
    with _lock:
        model = engine()
        if voice not in voices():
            raise ValueError('Choose an available female Kokoro voice.')
        from riko.emotions import voice as emotional_delivery
        mood_rate = emotional_delivery(emotion)[0] if cfg.get('voice_adapt', True) else 0
        speed = max(.7, min(1.3, 1 + cfg.get('voice_rate', 0) * .03 + mood_rate * .025))
        samples, rate = model.create(text, voice=voice, speed=speed, lang='en-gb' if voice.startswith('bf_') else 'en-us')
        output = io.BytesIO()
        sf.write(output, samples, rate, format='WAV')
        return output.getvalue()
