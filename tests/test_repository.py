"""Bounded source inspection and reviewed, explicit local edits."""

import json
import threading
import unittest
import urllib.error
import urllib.request
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from riko import memory, privacy, repository, viewer


class RepositoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'demo.py').write_text('def greet():\n    return "hello"\n', encoding='utf-8')
        self.root_patch = patch.object(repository, 'ROOT', self.root)
        self.db_patch = patch.object(memory, 'DATABASE', self.root / 'memory.sqlite3')
        self.privacy_patch = patch.object(privacy, 'ROOT', self.root)
        for context in (self.root_patch, self.db_patch, self.privacy_patch):
            context.start()
            self.addCleanup(context.stop)
        with repository._lock:
            repository._pending.clear()

    def test_index_search_preview_apply_history_and_erase(self):
        self.assertEqual(repository.index()['pythonSymbols'], 1)
        self.assertEqual(repository.search('greet')['matches'][0]['source'], 'demo.py:1')
        before = (self.root / 'demo.py').read_text(encoding='utf-8')
        pending = repository.preview('demo.py', 'hello', 'welcome')
        self.assertIn('+    return "welcome"', pending['diff'])
        self.assertEqual((self.root / 'demo.py').read_text(encoding='utf-8'), before)
        applied = repository.apply(pending['token'])
        self.assertTrue(applied['verified'])
        self.assertIn('welcome', (self.root / 'demo.py').read_text(encoding='utf-8'))
        self.assertEqual(repository.history()[0]['status'], 'applied')
        self.assertEqual(privacy.status()['counts']['engineering'], 1)
        privacy.erase('engineering')
        self.assertEqual(repository.history(), [])

    def test_invalid_edits_conflict_and_cancel(self):
        for path, old, new in [('..\\outside.py', 'hello', 'bye'),
                               ('demo.py', 'absent', 'bye'),
                               ('demo.py', 'hello', 'hello'),
                               ('demo.py', 'hello', '"')]:
            with self.subTest(path=path, old=old, new=new), self.assertRaises(ValueError):
                repository.preview(path, old, new)
        canceled = repository.preview('demo.py', 'hello', 'bye')
        self.assertTrue(repository.cancel(canceled['token'])['canceled'])
        with self.assertRaises(ValueError):
            repository.apply(canceled['token'])
        changed = repository.preview('demo.py', 'hello', 'bye')
        (self.root / 'demo.py').write_text('def greet():\n    return "changed"\n', encoding='utf-8')
        with self.assertRaises(ValueError):
            repository.apply(changed['token'])
        self.assertIn('changed', (self.root / 'demo.py').read_text(encoding='utf-8'))
        self.assertEqual(repository.history()[0]['status'], 'conflicted')

    def test_missing_history_and_expired_preview_cannot_apply(self):
        original = (self.root / 'demo.py').read_bytes()
        missing = repository.preview('demo.py', 'hello', 'bye')
        with memory._database() as db:
            db.execute('DELETE FROM engineering_changes WHERE id=?', (missing['changeId'],))
        with self.assertRaisesRegex(ValueError, 'history is no longer valid'):
            repository.apply(missing['token'])
        expiring = repository.preview('demo.py', 'hello', 'bye')
        with repository._lock:
            repository._pending[expiring['token']]['expires'] = 0
        with self.assertRaisesRegex(ValueError, 'expired'):
            repository.apply(expiring['token'])
        self.assertEqual(repository.history()[0]['status'], 'expired')
        self.assertEqual((self.root / 'demo.py').read_bytes(), original)

    def test_erasing_history_revokes_pending_apply(self):
        original = (self.root / 'demo.py').read_bytes()
        pending = repository.preview('demo.py', 'hello', 'bye')
        self.assertEqual(repository.history()[0]['status'], 'proposed')
        privacy.erase('engineering')
        self.assertEqual(repository.history(), [])
        with self.assertRaises(ValueError):
            repository.apply(pending['token'])
        self.assertEqual((self.root / 'demo.py').read_bytes(), original)

    def test_local_api_requires_origin(self):
        server = ThreadingHTTPServer(('127.0.0.1', 0),
                                     partial(viewer._Handler, directory=str(viewer.ROOT / 'client')))
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        base = f'http://127.0.0.1:{server.server_port}'
        try:
            def post(path, body, origin):
                request = urllib.request.Request(base + path, data=json.dumps(body).encode(), method='POST',
                                                 headers={'Origin': origin, 'Content-Type': 'application/json'})
                return urllib.request.urlopen(request, timeout=3)
            with post('/api/repository/search', {'query': 'greet'}, base) as response:
                self.assertEqual(json.load(response)['matches'][0]['source'], 'demo.py:1')
            with post('/api/repository/preview', {'path':'demo.py','old':'hello','new':'welcome'}, base) as response:
                token = json.load(response)['token']
            with post('/api/privacy/erase', {'category':'engineering'}, base) as response:
                self.assertEqual(json.load(response)['counts']['engineering'], 0)
            with self.assertRaises(urllib.error.HTTPError) as revoked:
                post('/api/repository/apply', {'token':token}, base)
            self.assertEqual(revoked.exception.code, 400)
            revoked.exception.close()
            with self.assertRaises((urllib.error.HTTPError, ConnectionAbortedError)) as denied:
                post('/api/repository/preview', {'path':'demo.py','old':'hello','new':'bad'},
                     'https://outside.example')
            if isinstance(denied.exception, urllib.error.HTTPError):
                self.assertEqual(denied.exception.code, 403)
                denied.exception.close()
            self.assertIn('hello', (self.root / 'demo.py').read_text(encoding='utf-8'))
        finally:
            server.shutdown()
            server.server_close()
            worker.join(timeout=3)


if __name__ == '__main__':
    unittest.main()
