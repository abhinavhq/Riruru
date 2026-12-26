"""Read-only startup diagnostics with an optional local JSON report."""
import importlib.util
import json
import sqlite3
import struct
from contextlib import closing
from datetime import datetime
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Event, Thread
from urllib.error import HTTPError
from urllib.request import urlopen

import yaml

from riko.config import ROOT

REQUIRED_MODULES = ('yaml', 'requests', 'openai', 'sounddevice', 'soundfile', 'faster_whisper')
REQUIRED_BONES = {'hips', 'head', 'leftUpperArm', 'rightUpperArm', 'leftUpperLeg', 'rightUpperLeg'}


def _check(identifier, status, detail, suggestion=None):
    return {'id': identifier, 'status': status, 'detail': detail, 'suggestion': suggestion}


def _avatar_check(path):
    if not path.is_file():
        return _check('avatar', 'fail', 'The selected VRM is missing.', 'Check vrm_model or restore the bundled VRM.')
    try:
        with path.open('rb') as stream:
            header = stream.read(20)
            if len(header) != 20 or header[:4] != b'glTF' or struct.unpack_from('<I', header, 4)[0] != 2:
                raise ValueError('Not a GLB version 2 file.')
            if struct.unpack_from('<I', header, 8)[0] != path.stat().st_size:
                raise ValueError('GLB length does not match the file size.')
            length, chunk_type = struct.unpack_from('<II', header, 12)
            if chunk_type != 0x4E4F534A or not 0 < length <= 32_000_000:
                raise ValueError('Missing or oversized JSON chunk.')
            document = json.loads(stream.read(length))
        extensions = document.get('extensions', {})
        vrm = extensions.get('VRMC_vrm') or extensions.get('VRM')
        if not isinstance(vrm, dict):
            raise ValueError('No VRM extension.')
        bones = vrm.get('humanoid', {}).get('humanBones', {})
        if isinstance(bones, list):
            names = {item.get('bone') for item in bones if isinstance(item, dict)}
        elif isinstance(bones, dict):
            names = set(bones)
        else:
            names = set()
        missing = REQUIRED_BONES - names
        if missing:
            raise ValueError('Missing required humanoid bones: ' + ', '.join(sorted(missing)))
        nodes = document.get('nodes', [])
        references = (item.get('node') for item in bones if isinstance(item, dict)) if isinstance(bones, list) else (
            item.get('node') for item in bones.values() if isinstance(item, dict))
        if not isinstance(nodes, list) or any(type(index) is not int or not 0 <= index < len(nodes) for index in references):
            raise ValueError('Humanoid bone references invalid node indices.')
        return _check('avatar', 'pass', 'VRM container and core humanoid bone references are present.')
    except (OSError, ValueError, TypeError, KeyError, UnicodeError) as exc:
        return _check('avatar', 'fail', f'VRM validation failed: {exc}',
                      'Re-export a rigged VRM with the required humanoid bones.')


def _database_check(path):
    if not path.exists():
        return _check('database', 'pass', 'No memory database yet; Riruru creates it when needed.')
    try:
        with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, timeout=2)) as db:
            result = db.execute('PRAGMA quick_check').fetchone()
        if result != ('ok',):
            raise sqlite3.DatabaseError(str(result[0] if result else 'No result'))
        return _check('database', 'pass', 'SQLite quick check passed.')
    except (sqlite3.Error, OSError, ValueError) as exc:
        return _check('database', 'fail', f'SQLite quick check failed: {exc}',
                      'Back up the database before attempting repair.')


def _viewer_check(root):
    """Probe an ephemeral loopback viewer in this process without opening a browser."""
    from riko import viewer
    server = None
    worker = None
    try:
        server = ThreadingHTTPServer(('127.0.0.1', 0),
                                     partial(viewer._Handler, directory=str(root / 'client')))
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        base = f'http://127.0.0.1:{server.server_port}'
        with urlopen(base + '/?lite=1', timeout=3) as response:
            page = response.read(120_000)
            if response.status != 200 or b'Riruru' not in page:
                raise ValueError('Viewer page response was incomplete.')
        with urlopen(base + '/api/state', timeout=3) as response:
            state = json.load(response)
            if response.status != 200 or not isinstance(state, dict) or 'mode' not in state:
                raise ValueError('Viewer state response was incomplete.')
        return _check('viewer_http', 'pass', 'Temporary loopback viewer served its page and state endpoint. '
                      'A separate browser process and WebGL were not tested.')
    except (OSError, ValueError, TimeoutError) as exc:
        if isinstance(exc, HTTPError):
            exc.close()
        return _check('viewer_http', 'fail', f'Local viewer HTTP check failed: {type(exc).__name__}: {exc}',
                      'Check loopback access, the viewer files and local firewall or sandbox rules.')
    finally:
        if server is not None:
            if worker is not None:
                server.shutdown()
            server.server_close()
        if worker is not None:
            worker.join(timeout=3)


def _microphone_capture_check():
    """Capture half a second of frames without retaining or transmitting audio."""
    try:
        import sounddevice as sd
        device = sd.query_devices(kind='input')
        rate = int(device['default_samplerate'])
        if rate <= 0:
            raise ValueError('Input device has no sample rate.')
        ready = Event()
        received = 0
        target = rate // 2
        problems = []

        def count_frames(samples, frames, timing, status):
            nonlocal received
            if status:
                problems.append(str(status))
            received += frames
            if received >= target:
                ready.set()

        with sd.InputStream(samplerate=rate, channels=1, dtype='float32', callback=count_frames):
            if not ready.wait(3):
                raise TimeoutError('No microphone frames arrived within three seconds.')
        if problems:
            raise ValueError('Microphone stream reported ' + '; '.join(problems[:2]))
        return _check('microphone_capture', 'pass',
                      'Default microphone delivered at least 0.5 seconds of frames. '
                      'Audio was not saved or transmitted; speech recognition was not tested.')
    except Exception as exc:  # PortAudioError is not an OSError on Windows.
        return _check('microphone_capture', 'fail',
                      f'Microphone capture failed: {type(exc).__name__}: {exc}',
                      'Check Windows microphone permissions and the selected input device.')


def _speaker_stream_check():
    """Send half a second of silence; do not change system volume."""
    try:
        import sounddevice as sd
        device = sd.query_devices(kind='output')
        rate = int(device['default_samplerate'])
        if rate <= 0:
            raise ValueError('Output device has no sample rate.')
        ready = Event()
        sent = 0
        target = rate // 2
        problems = []

        def send_silence(output, frames, timing, status):
            nonlocal sent
            output.fill(0)
            if status:
                problems.append(str(status))
            sent += frames
            if sent >= target:
                ready.set()

        with sd.OutputStream(samplerate=rate, channels=1, dtype='float32', callback=send_silence):
            if not ready.wait(3):
                raise TimeoutError('No output frames were accepted within three seconds.')
        if problems:
            raise ValueError('Speaker stream reported ' + '; '.join(problems[:2]))
        return _check('speaker_stream', 'pass',
                      'Default speaker accepted at least 0.5 seconds of silent frames. '
                      'Audible voice playback was not tested.')
    except Exception as exc:  # PortAudioError is not an OSError on Windows.
        return _check('speaker_stream', 'fail',
                      f'Speaker stream failed: {type(exc).__name__}: {exc}',
                      'Check the default Windows output device and audio driver.')


def collect(*, root=ROOT, audio=False, services=False, viewer_http=False,
            microphone_capture=False, speaker_stream=False):
    """Return facts and suggestions without changing config, data or permissions."""
    root = Path(root).resolve()
    checks = []
    missing = [name for name in REQUIRED_MODULES if importlib.util.find_spec(name) is None]
    checks.append(_check('dependencies', 'fail' if missing else 'pass',
                         'Missing Python modules: ' + ', '.join(missing) if missing else 'Core Python modules are installed.',
                         'Run uv sync --extra companion --extra desktop.' if missing else None))
    config_path = root / 'character_config.yaml'
    cfg = None
    try:
        cfg = yaml.safe_load(config_path.read_text(encoding='utf-8'))
        if not isinstance(cfg, dict) or not isinstance(cfg.get('model'), str) or not cfg['model'].strip():
            raise ValueError('A nonempty model name is required.')
        if not isinstance(cfg.get('vrm_model'), str) or not cfg['vrm_model'].strip():
            raise ValueError('A VRM model path is required.')
        if cfg.get('ollama_model') is not None and not isinstance(cfg['ollama_model'], str):
            raise ValueError('ollama_model must be a text model name.')
        checks.append(_check('config', 'pass', 'Character configuration is readable and has a model and VRM path.'))
    except (OSError, yaml.YAMLError, ValueError) as exc:
        checks.append(_check('config', 'fail', f'Character configuration failed: {exc}',
                             'Restore or correct character_config.yaml.'))
    if cfg is not None and isinstance(cfg.get('vrm_model'), str):
        selected = (root / cfg['vrm_model']).resolve()
        fallback = root / 'client/models/riruru-studio.vrm'
        if not selected.is_file() and cfg['vrm_model'] == 'client/models/riruru-composite.vrm' and fallback.is_file():
            selected = fallback
            checks.append(_check('avatar_fallback', 'warn', 'Local composite VRM is absent; the bundled studio VRM will load.'))
        checks.append(_avatar_check(selected))
    checks.append(_database_check(root / 'riruru-memory.sqlite3'))
    if viewer_http:
        checks.append(_viewer_check(root))
    try:
        import psutil
        available = psutil.virtual_memory().available
        checks.append(_check('memory', 'warn' if available < 2 * 1024**3 else 'pass',
                             f'{available / 1024**3:.1f} GiB of RAM available.',
                             'Close memory-heavy apps and use --lite.' if available < 2 * 1024**3 else None))
    except (ImportError, OSError):
        checks.append(_check('memory', 'not_checked', 'Available RAM could not be measured.'))
    if audio:
        try:
            import sounddevice as sd
            devices = sd.query_devices()
            for direction, field in [('microphone', 'max_input_channels'), ('speaker', 'max_output_channels')]:
                found = sum(bool(device[field]) for device in devices)
                checks.append(_check(direction, 'pass' if found else 'fail',
                                     f'{found} {direction} device(s) listed; recording/playback was not attempted.',
                                     None if found else 'Connect a device and check Windows sound permissions.'))
        except Exception as exc:
            checks.append(_check('audio', 'not_checked', f'Audio enumeration failed: {exc}'))
    else:
        checks.append(_check('audio', 'not_checked', 'Use --doctor-audio to list device availability without recording.'))
    if microphone_capture:
        checks.append(_microphone_capture_check())
    if speaker_stream:
        checks.append(_speaker_stream_check())
    if services and cfg and cfg.get('ollama_model'):
        try:
            from riko.offline_ai import check_model
            check_model(cfg)
            checks.append(_check('ollama', 'pass', 'Configured local Ollama model is available.'))
        except ValueError as exc:
            checks.append(_check('ollama', 'fail', str(exc)))
    else:
        checks.append(_check('ollama', 'not_checked', 'Use --doctor-services after configuring ollama_model.'))
    checks.append(_check('graphics', 'not_checked', 'WebGL and frame rate need a running browser on the target PC.'))
    return {'created': datetime.now().astimezone().isoformat(timespec='seconds'), 'checks': checks}


def write_report(report, target, *, root=ROOT):
    """Save diagnostics only beneath the project's ignored private directory."""
    root = Path(root).resolve()
    private = (root / '.riruru' / 'diagnostics').resolve()
    if not private.is_relative_to(root):
        raise ValueError('The private diagnostics directory must stay inside the project.')
    path = Path(target).expanduser()
    path = (path if path.is_absolute() else root / path).resolve()
    if not path.is_relative_to(private) or path.suffix.lower() != '.json':
        raise ValueError('Choose a .json report path under .riruru/diagnostics/.')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    return path
