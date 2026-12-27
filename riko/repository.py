"""Bounded local source search and explicitly approved exact-text changes."""

import ast
import difflib
import hashlib
import os
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from riko import memory, runtime
from riko.config import ROOT

_READABLE = {'.py', '.js', '.ts', '.tsx', '.md', '.json', '.yaml', '.toml'}
_EDITABLE = {'.py', '.md'}
_SKIP = {'.git', '.riruru', '.venv', 'node_modules', '__pycache__', 'dist', 'assets', 'models'}
_lock = threading.RLock()
_pending = {}


def _files():
    root = ROOT.resolve()
    seen = 0
    for folder, subdirs, names in os.walk(root, followlinks=False):
        subdirs[:] = sorted(d for d in subdirs if d not in _SKIP and not d.startswith('.')
                             and not (Path(folder) / d).is_symlink())
        for name in sorted(names):
            path = Path(folder) / name
            try:
                eligible = (not name.startswith('.') and path.suffix.lower() in _READABLE
                            and not path.is_symlink() and path.stat().st_size <= 512_000)
            except OSError:
                continue
            if not eligible:
                continue
            yield path
            seen += 1
            if seen >= 1500:
                return


def _source(path):
    return path.read_text(encoding='utf-8-sig', errors='replace')


def index():
    """Return actual file and Python symbol counts from this authorized checkout."""
    files = symbols = bytes_read = 0
    samples = []
    for path in _files():
        try:
            size = path.stat().st_size
        except OSError:
            continue
        files += 1
        bytes_read += size
        if path.suffix.lower() != '.py':
            continue
        try:
            tree = ast.parse(_source(path), filename=str(path))
        except (SyntaxError, OSError):
            continue
        for node in ast.walk(tree):
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                symbols += 1
                if len(samples) < 30:
                    samples.append({'name': node.name, 'kind': type(node).__name__,
                                    'source': f'{path.relative_to(ROOT).as_posix()}:{node.lineno}'})
    return {'files': files, 'pythonSymbols': symbols, 'bytesRead': bytes_read,
            'symbolSamples': samples, 'limits': 'Local text only, 1500 files, 512 KB per file; Python AST symbols.'}


def search(query):
    if not isinstance(query, str) or not 2 <= len(query.strip()) <= 80 or not query.isprintable():
        raise ValueError('Use a printable code search query of 2–80 characters.')
    needle = query.strip().casefold()
    matches = []
    for path in _files():
        try:
            lines = _source(path).splitlines()
        except OSError:
            continue
        for line_number, line in enumerate(lines, 1):
            if needle in line.casefold():
                matches.append({'source': f'{path.relative_to(ROOT).as_posix()}:{line_number}',
                                'line': line.strip()[:240]})
                if len(matches) >= 30:
                    return {'query': query.strip(), 'matches': matches, 'truncated': True}
    return {'query': query.strip(), 'matches': matches, 'truncated': False}


def _editable_path(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 180:
        raise ValueError('Choose a relative Python or Markdown file path.')
    relative = Path(value)
    if relative.is_absolute() or any(part in {'..', '.'} or part.startswith('.') for part in relative.parts):
        raise ValueError('Choose a visible file inside this project.')
    path = ROOT / relative
    if path.suffix.lower() not in _EDITABLE or not path.is_file() or path.is_symlink():
        raise ValueError('Only existing Python and Markdown files can be edited here.')
    if any(parent.is_symlink() for parent in path.parents if parent != ROOT):
        raise ValueError('Linked folders cannot be edited.')
    path = path.resolve()
    if not path.is_relative_to(ROOT.resolve()) or path.stat().st_size > 200_000:
        raise ValueError('Choose a project file under 200 KB.')
    return path


def _hash(data):
    return hashlib.sha256(data).hexdigest()


def _set_status(change_id, from_status, to_status):
    with memory._database() as db:
        db.execute('UPDATE engineering_changes SET status=? WHERE id=? AND status=?',
                   (to_status, change_id, from_status))


def preview(path, old, new):
    if not isinstance(old, str) or not isinstance(new, str) or not 1 <= len(old) <= 500 or len(new) > 500:
        raise ValueError('Choose one old and new text segment under 501 characters each.')
    if old == new:
        raise ValueError('The proposed text must differ from the old text.')
    target = _editable_path(path)
    before = target.read_bytes()
    try:
        text = before.decode('utf-8-sig')
    except UnicodeDecodeError as exc:
        raise ValueError('Only UTF-8 source files are supported.') from exc
    if before.startswith(b'\xef\xbb\xbf'):
        raise ValueError('Files with a UTF-8 signature are not editable here.')
    if text.count(old) != 1:
        raise ValueError('Old text must match exactly once; no change was prepared.')
    proposed = text.replace(old, new, 1)
    if '\x00' in proposed:
        raise ValueError('NUL bytes are not supported in project text.')
    if target.suffix.lower() == '.py':
        try:
            ast.parse(proposed, filename=str(target))
        except SyntaxError as exc:
            raise ValueError(f'Proposed Python has a syntax error on line {exc.lineno}.') from exc
    diff = ''.join(difflib.unified_diff(text.splitlines(keepends=True), proposed.splitlines(keepends=True),
                                        fromfile='before/' + path, tofile='after/' + path, n=3))
    token = uuid4().hex
    session = runtime.snapshot()['session']
    with _lock:
        for key, item in list(_pending.items()):
            if time.monotonic() > item['expires']:
                _set_status(item['change_id'], 'proposed', 'expired')
                _pending.pop(key, None)
        if len(_pending) >= 20:
            raise ValueError('Too many pending changes; apply or cancel one first.')
        with memory._database() as db:
            cursor = db.execute('INSERT INTO engineering_changes(path,old_hash,new_hash,status,created) VALUES (?,?,?,?,?)',
                                (path, _hash(before), _hash(proposed.encode('utf-8')), 'proposed',
                                 datetime.now(timezone.utc).isoformat(timespec='seconds')))
            change_id = cursor.lastrowid
        _pending[token] = {'path': target, 'before': _hash(before), 'proposed': proposed,
                           'session': session, 'expires': time.monotonic() + 300, 'change_id': change_id}
    return {'token': token, 'changeId': change_id, 'path': path, 'diff': diff[:12000],
            'verification': 'Preview only; Python syntax checked. No file changed.'}


def apply(token):
    if not isinstance(token, str):
        raise ValueError('Choose a pending change token.')
    with _lock:
        item = _pending.get(token)
        if not item or item['session'] != runtime.snapshot()['session']:
            raise ValueError('The change is missing, expired or from another session.')
        if time.monotonic() > item['expires']:
            _set_status(item['change_id'], 'proposed', 'expired')
            _pending.pop(token, None)
            raise ValueError('The change expired. Prepare a new diff.')
        path = item['path']
        try:
            valid_source = (_editable_path(str(path.relative_to(ROOT))) == path
                            and _hash(path.read_bytes()) == item['before'])
        except (ValueError, OSError):
            valid_source = False
        if not valid_source:
            _set_status(item['change_id'], 'proposed', 'conflicted')
            _pending.pop(token, None)
            raise ValueError('The source changed after preview. Prepare a new diff.')
        proposed = item['proposed'].encode('utf-8')
        with memory._database() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT old_hash,new_hash,status FROM engineering_changes WHERE id=?',
                             (item['change_id'],)).fetchone()
            if row != (item['before'], _hash(proposed), 'proposed'):
                _pending.pop(token, None)
                raise ValueError('The preview history is no longer valid. Prepare a new diff.')
            temporary = None
            try:
                with tempfile.NamedTemporaryFile('wb', dir=path.parent, suffix='.riruru-tmp', delete=False) as stream:
                    temporary = stream.name
                    stream.write(proposed)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temporary, path)
            finally:
                if temporary is not None and os.path.exists(temporary):
                    os.unlink(temporary)
            if _hash(path.read_bytes()) != _hash(proposed):
                raise OSError('The saved file failed hash verification.')
            db.execute("UPDATE engineering_changes SET status='applied' WHERE id=?", (item['change_id'],))
        _pending.pop(token, None)
    return {'path': str(path.relative_to(ROOT)), 'changeId': item['change_id'],
            'verified': True, 'note': 'Hash verified. Run relevant project tests before relying on the change.'}


def cancel(token):
    with _lock:
        item = _pending.pop(token, None)
        if item:
            _set_status(item['change_id'], 'proposed', 'canceled')
    return {'canceled': bool(item)}


def history():
    with memory._database() as db:
        rows = db.execute('SELECT id,path,status,created FROM engineering_changes ORDER BY id DESC LIMIT 20').fetchall()
    return [{'id': id, 'path': path, 'status': status, 'created': created} for id, path, status, created in rows]


def erase_history():
    """Invalidate previews and erase their audit records as one locked action."""
    with _lock:
        with memory._database() as db:
            db.execute('DELETE FROM engineering_changes')
        _pending.clear()
