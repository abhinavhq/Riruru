"""Exact arithmetic, verification, command routing and private viewer API."""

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

from riko import llm, math_engine, privacy, viewer


class MathEngineTests(unittest.TestCase):
    def test_exact_arithmetic_and_command_route(self):
        report = math_engine.calculate("(1/3 + 1/6) * 12")
        self.assertEqual(report["exact"], "6")
        self.assertEqual(report["approximate"], "6")
        self.assertTrue(report["verified"])
        self.assertEqual(math_engine.calculate("0.1 + 0.2")["exact"], "3/10")
        self.assertEqual(math_engine.calculate("2 ** -3")["exact"], "1/8")
        self.assertIn("Verified", llm._respond("calculate 1/3 + 1/6", {})[0])

    def test_invalid_and_unbounded_inputs_fail_closed(self):
        for expression in ("1/0", "0 ** -1", "2 ** 13", "2 ** 0.5", "2 ** 12 ** 12",
                           "__import__('os').system('echo bad')", "[1,2]", "1j", "1e1000000",
                           "9" * 100, "(" * 25 + "1" + ")" * 25):
            with self.subTest(expression=expression), self.assertRaises(ValueError):
                math_engine.calculate(expression)
        self.assertIn("couldn't calculate", math_engine.reply("calculate 1/0"))
        self.assertIsNone(math_engine.reply("Tell me a joke"))

    def test_explicit_export_and_privacy_erasure(self):
        with TemporaryDirectory() as folder, patch.object(math_engine, 'ROOT', Path(folder)), \
                patch.object(privacy, 'ROOT', Path(folder)):
            saved = math_engine.save('0.1 + 0.2')
            target = Path(saved['path'])
            self.assertTrue(target.is_relative_to(Path(folder)))
            self.assertEqual(json.loads(target.read_text(encoding='utf-8'))['exact'], '3/10')
            self.assertEqual(privacy.status()['mathExports'], 1)
            privacy.erase('math-exports')
            self.assertFalse(target.exists())
            self.assertEqual(privacy.status()['mathExports'], 0)

    def test_private_math_endpoint_and_error_response(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0),
                                     partial(viewer._Handler, directory=str(viewer.ROOT / "client")))
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        base = f"http://127.0.0.1:{server.server_port}"
        try:
            def post(expression, origin):
                request = urllib.request.Request(base + "/api/math",
                    data=json.dumps({"expression": expression}).encode(), method="POST",
                    headers={"Origin": origin, "Content-Type": "application/json"})
                return urllib.request.urlopen(request, timeout=3)
            with post("7*(8-3)", base) as response:
                self.assertEqual(json.load(response)["exact"], "35")
            with patch.object(math_engine, 'save', return_value={'path':'local-test.json','report':{'exact':'35'}}) as save:
                request = urllib.request.Request(base + '/api/math/export',
                    data=b'{"expression":"7*(8-3)"}', method='POST',
                    headers={'Origin':base,'Content-Type':'application/json'})
                with urllib.request.urlopen(request, timeout=3) as response:
                    self.assertEqual(json.load(response)['path'], 'local-test.json')
                save.assert_called_once_with('7*(8-3)')
            with self.assertRaises(urllib.error.HTTPError) as invalid:
                post("1/0", base)
            self.assertEqual(invalid.exception.code, 400)
            invalid.exception.close()
            with self.assertRaises((urllib.error.HTTPError, ConnectionAbortedError)) as forbidden:
                post("2+2", "https://example.com")
            if isinstance(forbidden.exception, urllib.error.HTTPError):
                self.assertEqual(forbidden.exception.code, 403)
                forbidden.exception.close()
        finally:
            server.shutdown()
            server.server_close()
            worker.join(timeout=3)
