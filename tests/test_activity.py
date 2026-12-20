"""The optional pose routine persists without a background worker or hidden data."""
import json
import tempfile
import threading
import unittest
from datetime import datetime
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.request import Request, urlopen

from riko import activity, privacy, runtime, viewer


class ActivityTests(unittest.TestCase):
    def test_opt_in_schedule_recomputes_on_reopen_and_can_be_erased(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(activity, 'STATE', Path(directory) / 'activity.json'):
            activity.configure()
            self.assertFalse(activity.snapshot()['active'])
            activity.update({'automatic': True})
            self.assertEqual(activity.snapshot(datetime(2026, 12, 17, 9)).get('motion'), 'idle')
            self.assertEqual(activity.snapshot(datetime(2026, 12, 17, 13)).get('motion'), 'walk')
            self.assertEqual(activity.snapshot(datetime(2026, 12, 17, 20)).get('motion'), 'sit')
            activity.configure()  # A new process reads the saved preference and current clock.
            self.assertTrue(activity.snapshot()['automatic'])
            self.assertTrue(privacy.status()['activitySaved'])
            privacy.erase('activity')
            self.assertFalse(activity.snapshot()['active'])
            self.assertFalse(privacy.status()['activitySaved'])
        activity.configure()

    def test_local_activity_api_updates_the_shared_runtime_snapshot(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(activity, 'STATE', Path(directory) / 'activity.json'):
            runtime.configure({'runtime_mode': 'studio'})
            server = ThreadingHTTPServer(('127.0.0.1', 0),
                                         partial(viewer._Handler, directory=str(viewer.ROOT / 'client')))
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            base = f'http://127.0.0.1:{server.server_port}'
            try:
                body = json.dumps({'automatic': False, 'pose': 'sitting'}).encode()
                request = Request(base + '/api/activity', data=body,
                                  headers={'Origin': base, 'Content-Type': 'application/json'})
                with urlopen(request) as response:
                    self.assertEqual(json.load(response)['motion'], 'sit')
                with urlopen(base + '/api/state') as response:
                    self.assertEqual(json.load(response)['activity']['motion'], 'sit')
            finally:
                server.shutdown()
                server.server_close()
        activity.configure()
