"""Exercise the actual studio HTTP server across a process boundary."""
import json
import http.client
import queue
import socket
import subprocess
import sys
import threading
import unittest
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import HTTPCookieProcessor, Request, build_opener, urlopen
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]


class ViewerProcessTests(unittest.TestCase):
    def test_studio_page_and_state_are_reachable_from_another_process(self):
        with socket.socket() as reservation:
            reservation.bind(('127.0.0.1', 0))
            port = reservation.getsockname()[1]
        code = ('import sys; from riko import viewer; '
                'viewer.PORT = int(sys.argv[1]); viewer.serve_studio(open_browser=False)')
        process = subprocess.Popen(
            [sys.executable, '-u', '-c', code, str(port)], cwd=ROOT,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        try:
            base = f'http://127.0.0.1:{port}'
            lines = queue.Queue()
            threading.Thread(target=lambda: lines.put(process.stdout.readline()), daemon=True).start()
            launched = lines.get(timeout=8).decode().strip()
            self.assertTrue(launched.startswith('[studio] '), launched)
            private_url = launched.split()[1]
            with self.assertRaises(HTTPError) as denied:
                urlopen(base + '/?lite=1&session=wrong', timeout=2)
            self.assertEqual(denied.exception.code, 403)
            denied.exception.close()
            with self.assertRaises(HTTPError) as denied:
                urlopen(base + '/api/state', timeout=2)
            self.assertEqual(denied.exception.code, 403)
            denied.exception.close()
            handoff = Request(base + '/studio-session', headers={'X-Riruru-Desktop': '1'})
            with self.assertRaises(HTTPError) as denied:
                urlopen(handoff, timeout=2)
            self.assertEqual(denied.exception.code, 403)
            denied.exception.close()
            shutdown = Request(base + '/studio-session', data=b'',
                               headers={'X-Riruru-Desktop': '1'})
            with self.assertRaises(HTTPError) as denied:
                urlopen(shutdown, timeout=2)
            self.assertEqual(denied.exception.code, 403)
            denied.exception.close()
            self.assertIsNone(process.poll())
            attempt = subprocess.run(
                [sys.executable, '-c',
                 ('import sys; from riko import viewer; viewer.PORT=int(sys.argv[1]); '
                  'viewer.start({"vrm_model":"client/models/riruru-studio.vrm"})'),
                 str(port)], cwd=ROOT, capture_output=True, text=True, timeout=8)
            self.assertNotEqual(attempt.returncode, 0)
            self.assertIn('Stop the standalone studio with Ctrl+C', attempt.stderr)
            self.assertIsNone(process.poll())
            for asset in ('/avatar.js', '/models/riruru-original-wine.vrm',
                          '/studio/assets/catalog.json'):
                with self.subTest(asset=asset), self.assertRaises(HTTPError) as denied:
                    urlopen(base + asset, timeout=2)
                self.assertEqual(denied.exception.code, 403)
                denied.exception.close()
            connection = http.client.HTTPConnection('127.0.0.1', port, timeout=2)
            try:
                route = urlsplit(private_url)
                connection.request('GET', route.path + '?' + route.query)
                redirect = connection.getresponse()
                self.assertEqual(redirect.status, 303)
                self.assertEqual(redirect.getheader('Referrer-Policy'), 'no-referrer')
                self.assertEqual(redirect.getheader('X-Content-Type-Options'), 'nosniff')
                self.assertNotIn('session=', redirect.getheader('Location'))
                redirect.read()
            finally:
                connection.close()
            command = Request(base + '/api/chat', data=b'{"text":"hello"}',
                              headers={'Origin': base, 'Content-Type': 'application/json'})
            with self.assertRaises(HTTPError) as denied:
                urlopen(command, timeout=2)
            self.assertEqual(denied.exception.code, 403)
            denied.exception.close()
            opener = build_opener(HTTPCookieProcessor(CookieJar()))
            with opener.open(private_url, timeout=3) as response:
                self.assertEqual(response.status, 200)
                self.assertEqual(response.headers['Referrer-Policy'], 'no-referrer')
                self.assertEqual(response.headers['X-Content-Type-Options'], 'nosniff')
                self.assertIn(b'Riruru', response.read(120_000))
            with opener.open(base + '/api/state', timeout=2) as response:
                self.assertEqual(response.status, 200)
                self.assertEqual(response.headers['Referrer-Policy'], 'no-referrer')
                self.assertIn('mode', json.load(response))
            with opener.open(base + '/avatar.js', timeout=2) as response:
                self.assertEqual(response.status, 200)
                self.assertIn(b'avatar', response.read(200_000).lower())
            authorized = Request(base + '/api/audio-claim', data=b'{"id":"test-page"}',
                                 headers={'Origin': base, 'Content-Type': 'application/json'})
            with opener.open(authorized, timeout=2) as response:
                self.assertEqual(response.status, 200)
                self.assertTrue(json.load(response)['claimed'])
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
            process.stdout.close()
