"""Explicit handoff to an independently installed Freefall Windows client.

No screen or microphone data is captured by this module. Freefall owns its
consent screen, safety gate, and client process. Riruru passes text only.
"""

import atexit
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from riko import runtime
from riko.config import ROOT

_REQUEST = re.compile(
    r"^freefall\s+(dry run|guide|control|live)(?:\s+in\s+([\w. -]{1,80}))?\s*:\s*(.{1,500})$",
    re.I | re.S,
)
_LIMIT_SECONDS = 300
_active = None
_PROVIDER_KEYS = ('OPENAI_API_KEY', 'GROQ_API_KEY', 'ANTHROPIC_API_KEY',
                  'CLAUDE_API_KEY', 'GEMINI_API_KEY', 'GOOGLE_API_KEY',
                  'OPENROUTER_API_KEY', 'DEEPSEEK_API_KEY', 'AI_GATEWAY_API_KEY',
                  'OPENAI_COMPATIBLE_API_KEY', 'TYPESAFE_API_KEY', 'DEEPGRAM_API_KEY')


def stop():
    """Keep a launched client from outliving Riruru on normal shutdown."""
    if _active is not None and _active.poll() is None:
        _active.terminate()


atexit.register(stop)


def executable():
    configured = os.getenv('RIRURU_FREEFALL_WINDOWS_EXE')
    if configured:
        path = Path(configured).expanduser()
        if path.is_file() and path.suffix.casefold() == '.exe':
            return str(path)
        return None
    return shutil.which('freefall-windows.exe') or shutil.which('freefall-windows')


def python_cli():
    """Use an isolated Freefall Python install for explicit full-screen tasks."""
    configured = os.getenv('RIRURU_FREEFALL_PYTHON')
    path = Path(configured) if configured else ROOT / '.freefall-venv' / 'Scripts' / 'python.exe'
    return str(path) if path.is_file() and path.name.casefold() == 'python.exe' else None


def _environment():
    # Riruru's OPENAI_API_KEY normally holds a Groq key. Never pass that, or
    # any other companion key, into a different agent by accident.
    env = os.environ.copy()
    for name in _PROVIDER_KEYS:
        env.pop(name, None)
        if dedicated := os.getenv('RIRURU_FREEFALL_' + name):
            env[name] = dedicated
    if provider := os.getenv('RIRURU_FREEFALL_PROVIDER'):
        env['FREEFALL_PROVIDER'] = provider
    return env


def reply(text):
    global _active
    command = text.strip()
    if command.casefold() == 'freefall status':
        if sys.platform == 'win32' and executable():
            return 'Freefall Windows is available. Say Freefall dry run colon, then your task.'
        if sys.platform == 'win32' and python_cli():
            return ('Freefall Python is available for screen dry runs and confirmed live tasks. '
                    'Configure its model first; see the Freefall integration guide.')
        return 'Freefall Windows is not installed or configured. See the Freefall integration guide.'
    if not command.casefold().startswith('freefall '):
        return None
    request = _REQUEST.fullmatch(command)
    if request is None:
        return ('Use Freefall dry run: task, Freefall live: task, '
                'Freefall guide in app: task, or Freefall control in app: task.')
    mode, app, task = request.groups()
    mode = mode.casefold()
    task = task.strip()
    if not task or not any(ch.isalnum() for ch in task):
        return 'Tell me the task after the colon.'
    if mode == 'control' and not app:
        return 'Name one target app for control, for example Freefall control in notepad: type hello.'
    if sys.platform != 'win32':
        return 'This Freefall bridge needs the Windows client.'
    client = executable()
    if client and mode != 'live':
        args = [client, '--mode', {'dry run': 'dry-run', 'guide': 'guide', 'control': 'background'}[mode]]
        if app:
            args += ['--private', app.strip()]
        args += ['--text', task]
    elif mode in {'dry run', 'live'} and not app and (python := python_cli()):
        args = [python, '-m', 'freefall', 'run', '--live' if mode == 'live' else '--dry-run', '--text', task]
    else:
        return ('An installed Freefall Windows client is required for this mode or private app scope. '
                'The source Python CLI supports full-screen dry runs and explicitly confirmed live tasks only.')
    print('[freefall] Starting an explicit text task. Read Freefall\'s disclosures and result in this terminal.', flush=True)
    try:
        process = subprocess.Popen(args, env=_environment())
    except OSError as exc:
        print(f'[freefall] Failed to start: {exc}', flush=True)
        return 'I could not start Freefall. Check its installed path.'
    _active = process
    deadline = time.monotonic() + _LIMIT_SECONDS
    try:
        while process.poll() is None:
            if runtime.interrupt.is_set() or time.monotonic() >= deadline:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
                return 'I stopped the Freefall task. See its terminal output for details.'
            time.sleep(.1)
    except BaseException:
        if process.poll() is None:
            process.terminate()
        raise
    finally:
        _active = None
    if process.returncode == 0:
        return 'Freefall finished. Its result is in the terminal.'
    return f'Freefall exited with code {process.returncode}. Read its terminal output for the reason.'
