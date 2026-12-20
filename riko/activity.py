"""Opt-in, low-cost fictional pose routine using motions the VRM already supports."""
import json
import threading
import time
from datetime import datetime

from riko.config import ROOT

STATE = ROOT / '.riruru' / 'activity.json'
MOTIONS = {'standing': 'idle', 'walking': 'walk', 'sitting': 'sit'}
_lock = threading.RLock()
_saved = None


def _load():
    global _saved
    if _saved is not None:
        return _saved
    try:
        value = json.loads(STATE.read_text(encoding='utf-8'))
        if value.get('version') != 1 or type(value.get('automatic')) is not bool or value.get('pose') not in (*MOTIONS, None):
            raise ValueError('Invalid saved activity')
        _saved = value
    except (OSError, ValueError, TypeError, AttributeError):
        _saved = {'version': 1, 'automatic': False, 'pose': None, 'at': 0}
    return _saved


def configure():
    global _saved
    with _lock:
        _saved = None
        return snapshot()


def snapshot(now=None):
    with _lock:
        saved = _load()
        clock = datetime.now().astimezone() if now is None else now
        if saved['automatic']:
            hour = clock.hour
            pose = 'standing' if 6 <= hour < 11 else 'walking' if 11 <= hour < 17 else 'sitting'
            reason = 'Selected by your optional local-time pose routine.'
        else:
            pose = saved['pose']
            reason = 'Selected manually.' if pose else 'No activity selected.'
        return {'automatic': saved['automatic'], 'pose': pose,
                'motion': MOTIONS.get(pose), 'active': pose is not None,
                'reason': reason, 'token': f"{saved['at']}:{pose}"}


def update(data):
    global _saved
    if not isinstance(data, dict) or set(data) - {'automatic', 'pose'} or not data:
        raise ValueError('Choose an activity or automatic pose routine.')
    with _lock:
        current = _load()
        automatic = data.get('automatic', current['automatic'])
        pose = data.get('pose', current['pose'])
        if type(automatic) is not bool or pose not in (*MOTIONS, None):
            raise ValueError('Choose standing, walking, sitting or no activity.')
        next_state = {'version': 1, 'automatic': automatic, 'pose': pose, 'at': time.time()}
        STATE.parent.mkdir(parents=True, exist_ok=True)
        temp = STATE.with_suffix('.tmp')
        temp.write_text(json.dumps(next_state), encoding='utf-8')
        temp.replace(STATE)
        _saved = next_state
        return snapshot()


def clear():
    global _saved
    with _lock:
        STATE.unlink(missing_ok=True)
        _saved = {'version': 1, 'automatic': False, 'pose': None, 'at': time.time()}
        return snapshot()
