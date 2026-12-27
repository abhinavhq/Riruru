"""Three real local tools share one authorized, bounded record search."""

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

from riko import memory, repository, viewer, workspace


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'demo.py').write_text('ANSWER = 42\n', encoding='utf-8')
        folder = self.root / '.riruru' / 'math-exports'
        folder.mkdir(parents=True)
        (folder / 'math-test.json').write_text(json.dumps({'expression':'40+2','exact':'42'}), encoding='utf-8')
        for target, attr, value in ((workspace, 'ROOT', self.root),
                                    (repository, 'ROOT', self.root),
                                    (memory, 'DATABASE', self.root / 'memory.sqlite3')):
            context = patch.object(target, attr, value)
            context.start()
            self.addCleanup(context.stop)
        with memory._database() as db:
            memory._save_fact(db, 'The answer is 42', 'test-explicit')

    def test_registry_and_persistent_cross_application_search(self):
        registry = workspace.applications()
        self.assertEqual(registry['version'], 1)
        self.assertEqual({app['id'] for app in registry['applications']},
                         {'math', 'developer', 'memory'})
        actions = {app['id']: {action['id']: action for action in app['actions']}
                   for app in registry['applications']}
        self.assertEqual(actions['math']['calculate']['route'], '/api/math')
        self.assertEqual(actions['developer']['apply']['effect'], 'write')
        self.assertEqual(actions['memory']['list']['method'], 'GET')
        self.assertEqual(actions['developer']['preview']['required'], ['path', 'old', 'new'])
        found = workspace.search('42')
        self.assertEqual({item['app'] for item in found['matches']},
                         {'math', 'developer', 'memory'})
        self.assertEqual(workspace.search('42', ['math'])['matches'][0]['expression'], '40+2')
        self.assertEqual([item['app'] for item in workspace.search('42', ['memory'])['matches']], ['memory'])
        # The records remain discoverable when a new SQLite connection reads the saved fact.
        self.assertIn('memory', {item['app'] for item in workspace.search('42')['matches']})

    def test_invalid_queries_and_app_selection_fail_closed(self):
        for query, apps in [('x', None), ('a\nsecret', None), ('42', []),
                            ('42', ['memory', 'memory']), ('42', ['unknown'])]:
            with self.subTest(query=query, apps=apps), self.assertRaises(ValueError):
                workspace.search(query, apps)

    def test_corrupt_saved_result_and_unreadable_source_do_not_abort_search(self):
        (self.root / '.riruru' / 'math-exports' / 'math-bad.json').write_text('{invalid', encoding='utf-8')
        (self.root / '.riruru' / 'math-exports' / 'math-list.json').write_text('[]', encoding='utf-8')
        with patch.object(repository, '_source', side_effect=OSError('file disappeared')):
            found = workspace.search('42')
        self.assertEqual({item['app'] for item in found['matches']}, {'math', 'memory'})

    def test_private_api_and_origin(self):
        server = ThreadingHTTPServer(('127.0.0.1', 0),
                                     partial(viewer._Handler, directory=str(viewer.ROOT / 'client')))
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        base = f'http://127.0.0.1:{server.server_port}'
        try:
            def post(route, body, origin):
                request = urllib.request.Request(base + route, data=json.dumps(body).encode(), method='POST',
                                                 headers={'Origin':origin,'Content-Type':'application/json'})
                return urllib.request.urlopen(request, timeout=3)
            with post('/api/workspace/apps', {}, base) as response:
                remote = json.load(response)
                self.assertEqual(len(remote['applications']), 3)
                self.assertEqual(remote['version'], 1)
                for app in remote['applications']:
                    for action in app['actions']:
                        self.assertIn(action['method'], ('GET', 'POST'))
                        self.assertTrue(action['route'].startswith('/api/'))
                        self.assertIn(action['effect'], ('read', 'preview', 'write'))
            with post('/api/math', {'expression': '40+2'}, base) as response:
                self.assertEqual(json.load(response)['exact'], '42')
            with urllib.request.urlopen(base + '/api/memory', timeout=3) as response:
                self.assertTrue(json.load(response))
            with post('/api/workspace/search', {'query':'42'}, base) as response:
                self.assertEqual(len(json.load(response)['matches']), 3)
            with self.assertRaises((urllib.error.HTTPError, ConnectionAbortedError)) as denied:
                post('/api/workspace/search', {'query':'42'}, 'https://outside.example')
            if isinstance(denied.exception, urllib.error.HTTPError):
                self.assertEqual(denied.exception.code, 403)
                denied.exception.close()
        finally:
            server.shutdown()
            server.server_close()
            worker.join(timeout=3)


if __name__ == '__main__':
    unittest.main()
