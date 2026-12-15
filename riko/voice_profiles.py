"""Locally saved voice profiles; credentials are never included."""
import json
from uuid import uuid4
from functools import wraps
from threading import RLock

_lock = RLock()

def synchronized(function):
    @wraps(function)
    def invoke(*args, **kwargs):
        with _lock:
            return function(*args, **kwargs)
    return invoke
from riko import runtime

PROFILE_KEYS = {'tts', 'windows_voice', 'edge_voice', 'kokoro_voice', 'voice_rate', 'voice_pitch'}


def _path():
    return runtime.SETTINGS.parent / 'voice-profiles.json'


@synchronized
def read():
    path = _path()
    if not path.exists():
        return []
    rows = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(rows, list):
        raise ValueError('Voice profile library is invalid.')
    return rows


@synchronized
def save(name, settings):
    if not isinstance(name, str) or not name.strip() or len(name) > 70:
        raise ValueError('Choose a profile name up to 70 characters.')
    if not isinstance(settings, dict) or set(settings) - PROFILE_KEYS:
        raise ValueError('Unsupported voice profile setting.')
    validated = runtime.validate(settings)
    if validated.get('tts') not in {'windows', 'edge', 'kokoro'}:
        raise ValueError('Voice profiles currently support Windows, Edge and Kokoro.')
    rows = read()
    entry = {'id': uuid4().hex, 'name': name.strip(), 'settings': validated}
    rows.append(entry)
    _write(rows)
    return entry


@synchronized
def delete(identifier):
    rows = read()
    remaining = [row for row in rows if row.get('id') != identifier]
    if len(remaining) == len(rows):
        raise ValueError('Voice profile not found.')
    _write(remaining)


@synchronized
def select(identifier):
    row = next((row for row in read() if row.get('id') == identifier), None)
    if not row:
        raise ValueError('Voice profile not found.')
    runtime.settings(row['settings'])
    return row


def _write(rows):
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(rows, indent=2), encoding='utf-8')
    temp.replace(path)
