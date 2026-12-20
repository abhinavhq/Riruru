"""Explicit learning and local API regression tests."""
import json
import tempfile
import threading
import unittest
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.request import Request, urlopen

from riko import learning, memory, privacy, viewer


class LearningTests(unittest.TestCase):
    def test_approved_preference_conflict_rollback_feedback_and_erase(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(memory, 'DATABASE', Path(folder) / 'memory.sqlite'):
            self.assertEqual(learning.prompt(), '')
            first = learning.set_preference('address', 'neutral')['history'][0]['id']
            self.assertIn('no pet name', learning.prompt())
            learning.set_preference('address', 'senpai')
            with self.assertRaisesRegex(ValueError, 'conflicts'):
                learning.rollback(first)
            newest = learning.snapshot()['history'][0]['id']
            learning.rollback(newest)
            self.assertEqual(learning.snapshot()['preferences']['address'], 'neutral')
            self.assertEqual(learning.apply_address_preference('Of course, senpai.'), 'Of course.')
            self.assertEqual(learning.apply_address_preference('Senpai, I can help.'), 'I can help.')
            self.assertEqual(learning.apply_address_preference('The word senpai means senior.'), 'The word senpai means senior.')
            cleared = learning.set_preference('address', None)['history'][0]['id']
            self.assertNotIn('address', learning.snapshot()['preferences'])
            self.assertEqual(learning.prompt(), '')
            learning.rollback(cleared)
            self.assertEqual(learning.snapshot()['preferences']['address'], 'neutral')
            learning.record_feedback('negative', 'Please avoid made-up facts.')
            self.assertEqual(learning.snapshot()['feedback'][0]['rating'], 'negative')
            with self.assertRaises(ValueError):
                learning.set_preference('permissions', 'all')
            with self.assertRaises(ValueError):
                learning.set_preference([], 'brief')
            privacy.erase('learning')
            self.assertEqual(learning.snapshot()['preferences'], {})
            self.assertEqual(learning.snapshot()['feedback'], [])

    def test_same_origin_learning_api(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(memory, 'DATABASE', Path(folder) / 'memory.sqlite'):
            server = ThreadingHTTPServer(('127.0.0.1', 0), partial(viewer._Handler, directory=str(viewer.ROOT / 'client')))
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            base = f'http://127.0.0.1:{server.server_port}'
            try:
                payload = json.dumps({'category':'length','value':'brief'}).encode()
                request = Request(base + '/api/learning/preference', data=payload,
                                  headers={'Origin':base,'Content-Type':'application/json'})
                with urlopen(request) as response:
                    self.assertEqual(json.load(response)['preferences']['length'], 'brief')
                with urlopen(base + '/api/learning') as response:
                    self.assertEqual(json.load(response)['preferences']['length'], 'brief')
                clear = Request(base + '/api/learning/preference',
                                data=json.dumps({'category':'length','value':None}).encode(),
                                headers={'Origin':base,'Content-Type':'application/json'})
                with urlopen(clear) as response:
                    self.assertNotIn('length', json.load(response)['preferences'])
            finally:
                server.shutdown()
                server.server_close()

    def test_neutral_address_applies_to_reply_pipeline(self):
        from riko import llm
        with tempfile.TemporaryDirectory() as folder, patch.object(memory, 'DATABASE', Path(folder) / 'memory.sqlite'):
            learning.set_preference('address', 'neutral')
            with patch.object(llm, '_respond', return_value=('Done, senpai.', 'neutral')), \
                 patch.object(llm.cognitive, 'begin'), \
                 patch.object(llm.cognitive, 'reflect', side_effect=lambda answer, emotion, cfg: (answer, emotion)), \
                 patch.object(llm.cognitive, 'options', return_value={'store_transcripts': False}), \
                 patch.object(llm.behavior, 'react', return_value='neutral'):
                self.assertEqual(llm.respond('hello', {})[0], 'Done.')
