"""Optional CPU Kokoro ONNX voice provider; model files remain local."""
import io
import threading
import atexit
import base64
import json
import os
import queue
import subprocess
import sys
from pathlib import Path
import soundfile as sf
from riko.config import ROOT
from riko.visemes import kokoro_cues

MODEL = ROOT / 'models' / 'kokoro' / 'kokoro-v1.0.onnx'
VOICES = ROOT / 'models' / 'kokoro' / 'voices-v1.0.bin'
_lock = threading.RLock()
_engine = None
_worker = None
_responses = None


class TimedWav(bytes):
    def __new__(cls, data, visemes):
        result = super().__new__(cls, data)
        result.visemes = visemes
        return result


def _stop_worker():
    global _worker
    if _worker is not None:
        _worker.terminate()
        try:
            _worker.wait(timeout=5)
        except subprocess.TimeoutExpired:
            _worker.kill()
        _worker = None


atexit.register(_stop_worker)


def _request(payload):
    """Keep the supported Python 3.12 model warm when the app uses Python 3.14+."""
    global _worker, _responses
    with _lock:
        if _worker is None or _worker.poll() is not None:
            python = ROOT / '.riruru' / 'kokoro-runtime' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
            if not python.is_file():
                raise RuntimeError('Run uv venv --python 3.12 .riruru/kokoro-runtime, then uv pip install --python .riruru/kokoro-runtime/Scripts/python.exe kokoro-onnx soundfile. See docs/voice-engine-scope.md.')
            _responses = queue.Queue()
            _worker = subprocess.Popen([str(python), '-u', str(Path(__file__).with_name('kokoro_worker.py')), str(MODEL), str(VOICES)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding='utf-8', creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
            process, responses = _worker, _responses

            def read():
                for line in process.stdout:
                    responses.put(line)
                responses.put(None)

            threading.Thread(target=read, daemon=True).start()
        try:
            _worker.stdin.write(json.dumps(payload) + '\n')
            _worker.stdin.flush()
            line = _responses.get(timeout=120)
            if line is None:
                raise RuntimeError('Kokoro voice worker exited unexpectedly.')
            result = json.loads(line)
            if 'error' in result:
                raise RuntimeError(result['error'])
            return result
        except (OSError, ValueError, queue.Empty):
            _stop_worker()
            raise RuntimeError('Kokoro voice worker failed or timed out.') from None


def available():
    if not MODEL.is_file() or not VOICES.is_file():
        raise RuntimeError('Kokoro model files are missing from models/kokoro. See docs/voice-engine-scope.md for setup.')
    if sys.version_info >= (3, 14):
        python = ROOT / '.riruru' / 'kokoro-runtime' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
        if not python.is_file():
            raise RuntimeError('Kokoro requires its Python 3.12 runtime. See docs/voice-engine-scope.md for setup.')
        return python
    try:
        from kokoro_onnx import Kokoro
    except ImportError as exc:
        raise RuntimeError('Kokoro is not installed. Run uv sync --extra kokoro, then install its model files as documented.') from exc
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
        if sys.version_info >= (3, 14):
            return _request({'action': 'voices'})['voices']
        return [str(v) for v in engine().get_voices() if str(v).startswith(('af_', 'bf_'))]


def synthesize(text, cfg, emotion='neutral'):
    voice = cfg.get('kokoro_voice') or 'af_heart'
    with _lock:
        if voice not in voices():
            raise ValueError('Choose an available female Kokoro voice.')
        from riko.behavior import delivery
        mood_rate = delivery(emotion, cfg)[0]
        speed = max(.7, min(1.3, 1 + cfg.get('voice_rate', 0) * .03 + mood_rate * .025))
        if sys.version_info >= (3, 14):
            result = _request({'action': 'synthesize', 'text': text, 'voice': voice, 'speed': speed})
            return TimedWav(base64.b64decode(result['wav']), result.get('visemes', []))
        model = engine()
        samples, rate, timings = model.create_timed(text, voice=voice, speed=speed, lang='en-gb' if voice.startswith('bf_') else 'en-us')
        output = io.BytesIO()
        sf.write(output, samples, rate, format='WAV')
        return TimedWav(output.getvalue(), kokoro_cues(timings))
