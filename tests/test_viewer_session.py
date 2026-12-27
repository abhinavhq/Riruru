"""Independent HTTP checks for the viewer's private-session boundary."""

import json
import threading
import unittest
import urllib.error
import urllib.request
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory

from riko import viewer


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, newurl):
        return None


class ViewerSessionTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        (root / 'client').mkdir()
        (root / 'client' / 'index.html').write_text('<h1>private viewer</h1>', encoding='utf-8')
        self.server = ThreadingHTTPServer(('127.0.0.1', 0),
                                          partial(viewer._Handler, directory=str(root / 'client')))
        self.server.session_token = 'isolated-test-token'
        self.worker = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.worker.start()
        self.base = f'http://127.0.0.1:{self.server.server_port}'
        self.addCleanup(self.close_server)

    def close_server(self):
        self.server.shutdown()
        self.server.server_close()
        self.worker.join(timeout=3)

    def request(self, route, *, cookie=None, origin=None, body=None, host=None):
        headers = {'Host': host or f'127.0.0.1:{self.server.server_port}'}
        if cookie:
            headers['Cookie'] = cookie
        if origin:
            headers['Origin'] = origin
        if body is not None:
            headers['Content-Type'] = 'application/json'
        return urllib.request.Request(self.base + route, headers=headers,
                                      data=json.dumps(body).encode() if body is not None else None,
                                      method='POST' if body is not None else 'GET')

    def denied(self, request, code=403):
        with self.assertRaises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(request, timeout=3)
        self.assertEqual(caught.exception.code, code)
        caught.exception.close()

    def test_private_page_and_api_require_session_cookie(self):
        self.denied(self.request('/'))
        self.denied(self.request('/api/memory'))
        self.denied(self.request('/api/math', origin=self.base, body={'expression': '1+1'}))
        cookie = 'riruru_session=isolated-test-token'
        with urllib.request.urlopen(self.request('/', cookie=cookie), timeout=3) as response:
            self.assertIn(b'private viewer', response.read())
        with urllib.request.urlopen(self.request('/api/math', cookie=cookie, origin=self.base,
                                                     body={'expression': '1+1'}), timeout=3) as response:
            self.assertEqual(json.load(response)['exact'], '2')
        self.denied(self.request('/api/math', cookie=cookie, origin='https://outside.example',
                                 body={'expression': '1+1'}))
        self.denied(self.request('/', cookie=cookie, host='outside.example'))

    def test_private_link_claims_cookie_then_removes_token_from_url(self):
        opener = urllib.request.build_opener(NoRedirect)
        with self.assertRaises(urllib.error.HTTPError) as redirect:
            opener.open(self.request('/?lite=1&session=isolated-test-token'), timeout=3)
        response = redirect.exception
        try:
            self.assertEqual(response.code, 303)
            self.assertEqual(response.headers['Location'], '/?lite=1')
            self.assertIn('HttpOnly', response.headers['Set-Cookie'])
            self.assertIn('SameSite=Strict', response.headers['Set-Cookie'])
        finally:
            response.close()
        self.denied(self.request('/?session=wrong'))


if __name__ == '__main__':
    unittest.main()
