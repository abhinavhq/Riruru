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

_REQUEST = re.compile(
    r"^freefall\s+(dry run|guide|control)(?:\s+in\s+([\w. -]{1,80}))?\s*:\s*(.{1,500})$",
    re.I | re.S,
)
_LIMIT_SECONDS = 300
_active = None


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


def reply(text):
    global _active
    command = text.strip()
    if command.casefold() == 'freefall status':
        return ('Freefall Windows is available. Say Freefall dry run colon, then your task.'
                if sys.platform == 'win32' and executable()
                else 'Freefall Windows is not installed or configured. See the Freefall integration guide.')
    if not command.casefold().startswith('freefall '):
        return None
    request = _REQUEST.fullmatch(command)
    if request is None:
        return ('Use Freefall dry run: task, Freefall guide in app: task, '
                'or Freefall control in app: task.')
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
    if not client:
        return 'Freefall Windows is not installed or configured. See the Freefall integration guide.'
    args = [client, '--mode', {'dry run': 'dry-run', 'guide': 'guide', 'control': 'background'}[mode]]
    if app:
        args += ['--private', app.strip()]
    args += ['--text', task]
    print('[freefall] Starting an explicit text task. Read Freefall\'s consent and result in this terminal.', flush=True)
    try:
        process = subprocess.Popen(args)
    except OSError as exc:
        print(f'[freefall] Failed to start: {exc}', flush=True)
        return 'I could not start Freefall Windows. Check its installed path.'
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
