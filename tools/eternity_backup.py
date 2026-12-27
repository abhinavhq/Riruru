"""Explicit, unencrypted SQLite snapshot and integrity verification for Riruru."""

import argparse
import hashlib
import json
import os
import sqlite3
import tempfile
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT = 'riruru-memory.sqlite3'
MANIFEST = 'manifest.json'


def _digest(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def _check_database(path):
    with closing(sqlite3.connect(f'{path.as_uri()}?mode=ro', uri=True, timeout=5)) as db:
        result = db.execute('PRAGMA integrity_check').fetchone()[0]
        if result != 'ok':
            raise ValueError(f'SQLite integrity check failed: {result}')
        return db.execute('PRAGMA user_version').fetchone()[0]


def verify(folder):
    folder = Path(folder).resolve()
    snapshot, manifest = folder / SNAPSHOT, folder / MANIFEST
    if not folder.is_dir() or snapshot.is_symlink() or manifest.is_symlink():
        raise ValueError('Backup folder is missing or contains a linked file.')
    try:
        record = json.loads(manifest.read_text(encoding='utf-8'))
        if record.get('format') != 1 or record.get('files') != [SNAPSHOT]:
            raise ValueError('Unsupported or incomplete backup manifest.')
        if not isinstance(record.get('created_utc'), str) or not isinstance(record.get('sha256'), str):
            raise ValueError('Backup manifest is incomplete.')
        if snapshot.stat().st_size != record['size_bytes'] or _digest(snapshot) != record['sha256']:
            raise ValueError('Backup checksum or size mismatch.')
        version = _check_database(snapshot)
        if version != record['sqlite_user_version']:
            raise ValueError('Backup database schema version mismatch.')
    except (OSError, KeyError, TypeError, json.JSONDecodeError, sqlite3.DatabaseError) as exc:
        raise ValueError('Backup is missing, corrupt, or unreadable.') from exc
    return {'valid': True, 'size_bytes': record['size_bytes'],
            'sha256': record['sha256'], 'sqlite_user_version': version,
            'created_utc': record['created_utc']}


def create(source, destination):
    source = Path(source)
    if not source.is_file() or source.is_symlink():
        raise ValueError('Source must be an existing regular SQLite database.')
    source, destination = source.resolve(), Path(destination).resolve()
    if destination.exists():
        raise ValueError('Choose a new backup folder; existing data will not be overwritten.')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.riruru-backup-', dir=destination.parent) as temporary:
        folder = Path(temporary)
        snapshot = folder / SNAPSHOT
        with closing(sqlite3.connect(f'{source.as_uri()}?mode=ro', uri=True, timeout=5)) as live:
            with closing(sqlite3.connect(snapshot, timeout=5)) as output:
                live.backup(output)
        version = _check_database(snapshot)
        record = {'format': 1, 'files': [SNAPSHOT],
                  'created_utc': datetime.now(timezone.utc).isoformat(),
                  'size_bytes': snapshot.stat().st_size, 'sha256': _digest(snapshot),
                  'sqlite_user_version': version, 'sqlite_runtime': sqlite3.sqlite_version,
                  'encryption': 'none'}
        (folder / MANIFEST).write_text(json.dumps(record, indent=2), encoding='utf-8')
        verify(folder)
        os.replace(folder, destination)
    return verify(destination)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    backup = sub.add_parser('create', help='Create a new local, unencrypted backup folder')
    backup.add_argument('destination', type=Path)
    backup.add_argument('--source', type=Path, default=ROOT / SNAPSHOT)
    check = sub.add_parser('verify', help='Verify a backup without restoring it')
    check.add_argument('folder', type=Path)
    args = parser.parse_args()
    try:
        result = create(args.source, args.destination) if args.command == 'create' else verify(args.folder)
    except (ValueError, OSError, sqlite3.DatabaseError) as exc:
        parser.exit(1, f'Backup error: {exc}\n')
    print(json.dumps(result, indent=2))
