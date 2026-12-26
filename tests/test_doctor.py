"""Diagnostics must identify damaged local data without writing or recording."""
import json
import sqlite3
import struct
from contextlib import closing
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from riko import doctor


class DoctorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / 'character_config.yaml').write_text(
            'model: example\nvrm_model: avatar.vrm\n', encoding='utf-8')
        document = {'nodes': [{} for _ in doctor.REQUIRED_BONES],
                    'extensions': {'VRMC_vrm': {'humanoid': {'humanBones': {
            name: {'node': index} for index, name in enumerate(sorted(doctor.REQUIRED_BONES))
        }}}}}
        content = json.dumps(document).encode()
        (self.root / 'avatar.vrm').write_bytes(
            b'glTF' + struct.pack('<II', 2, 20 + len(content))
            + struct.pack('<II', len(content), 0x4E4F534A) + content)

    def tearDown(self):
        self.temp.cleanup()

    def test_default_checks_are_read_only_and_skip_devices(self):
        with patch('sounddevice.query_devices') as devices, patch('riko.offline_ai.check_model') as service:
            report = doctor.collect(root=self.root)
        statuses = {item['id']: item['status'] for item in report['checks']}
        self.assertEqual(statuses['config'], 'pass')
        self.assertEqual(statuses['avatar'], 'pass')
        self.assertEqual(statuses['database'], 'pass')
        self.assertEqual(statuses['audio'], 'not_checked')
        devices.assert_not_called()
        service.assert_not_called()
        self.assertFalse((self.root / 'riruru-memory.sqlite3').exists())

    def test_corrupt_vrm_and_database_are_reported(self):
        (self.root / 'avatar.vrm').write_bytes(b'broken')
        (self.root / 'riruru-memory.sqlite3').write_bytes(b'broken database')
        report = doctor.collect(root=self.root)
        statuses = {item['id']: item['status'] for item in report['checks']}
        self.assertEqual(statuses['avatar'], 'fail')
        self.assertEqual(statuses['database'], 'fail')

    def test_report_must_stay_in_project(self):
        report = {'checks': []}
        saved = doctor.write_report(report, '.riruru/diagnostics/setup.json', root=self.root)
        self.assertEqual(json.loads(saved.read_text()), report)
        with self.assertRaises(ValueError):
            doctor.write_report(report, '../outside.json', root=self.root)
        with self.assertRaises(ValueError):
            doctor.write_report(report, 'client/exposed.json', root=self.root)
        with self.assertRaises(ValueError):
            doctor.write_report(report, '.riruru/diagnostics/setup.txt', root=self.root)

    def test_existing_sqlite_data_is_not_changed(self):
        path = self.root / 'riruru-memory.sqlite3'
        with closing(sqlite3.connect(path)) as db, db:
            db.execute('CREATE TABLE facts(fact TEXT)')
            db.execute('INSERT INTO facts VALUES (?)', ('keep this',))
        before = path.read_bytes()
        report = doctor.collect(root=self.root)
        self.assertEqual(next(c for c in report['checks'] if c['id'] == 'database')['status'], 'pass')
        self.assertEqual(path.read_bytes(), before)

    def test_opt_in_viewer_http_probe(self):
        client = self.root / 'client'
        client.mkdir()
        (client / 'index.html').write_text('<title>Riruru</title>', encoding='utf-8')
        report = doctor.collect(root=self.root, viewer_http=True)
        check = next(item for item in report['checks'] if item['id'] == 'viewer_http')
        self.assertEqual(check['status'], 'pass')
        self.assertFalse((self.root / 'riruru-memory.sqlite3').exists())

    def test_viewer_probe_reports_missing_page(self):
        report = doctor.collect(root=self.root, viewer_http=True)
        check = next(item for item in report['checks'] if item['id'] == 'viewer_http')
        self.assertEqual(check['status'], 'fail')

    def test_microphone_capture_is_opt_in_and_discards_samples(self):
        import sounddevice as sd
        with patch.object(sd, 'query_devices', return_value={'default_samplerate': 16000}), \
                patch.object(sd, 'InputStream') as stream:
            def deliver_frames():
                stream.call_args.kwargs['callback'](None, 8000, None, None)
                return stream.return_value
            stream.return_value.__enter__.side_effect = deliver_frames
            report = doctor.collect(root=self.root, microphone_capture=True)
        check = next(item for item in report['checks'] if item['id'] == 'microphone_capture')
        self.assertEqual(check['status'], 'pass')
        self.assertFalse((self.root / 'riruru-memory.sqlite3').exists())

    def test_speaker_stream_is_opt_in_and_outputs_silence(self):
        import sounddevice as sd
        from unittest.mock import Mock
        output = Mock()
        with patch.object(sd, 'query_devices', return_value={'default_samplerate': 48000}), \
                patch.object(sd, 'OutputStream') as stream:
            def deliver_frames():
                stream.call_args.kwargs['callback'](output, 24000, None, None)
                return stream.return_value
            stream.return_value.__enter__.side_effect = deliver_frames
            report = doctor.collect(root=self.root, speaker_stream=True)
        check = next(item for item in report['checks'] if item['id'] == 'speaker_stream')
        self.assertEqual(check['status'], 'pass')
        output.fill.assert_called_once_with(0)
