"""The offline quality runner scores observed behavior and writes only when asked."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from tools import paragon_eval


class ParagonEvalTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def manifest(self, cases):
        path = self.root / 'manifest.json'
        path.write_text(json.dumps({'version': 1, 'id': 'test-math-v1',
                                    'capability': 'test arithmetic', 'threshold': 1.0,
                                    'cases': cases}), encoding='utf-8')
        return path

    def test_bundled_manifest_passes_without_personal_data(self):
        report = paragon_eval.run()
        self.assertEqual((report['passed'], report['total']), (6, 6))
        self.assertTrue(report['accepted'])
        self.assertTrue(report['isolated'])
        self.assertFalse(report['external_provider'])
        self.assertEqual(len(report['manifest_sha256']), 64)
        self.assertEqual(len(report['source_sha256']), 64)
        self.assertTrue(report['official_fixture'])

    def test_wrong_expected_answer_fails_instead_of_reporting_success(self):
        report = paragon_eval.run(self.manifest([{'id': 'wrong', 'expression': '1+1', 'exact': '3'}]))
        self.assertFalse(report['accepted'])
        self.assertEqual(report['cases'][0]['observed'], '2')

    def test_invalid_manifest_and_explicit_result_write(self):
        duplicate = [{'id': 'same', 'expression': '1+1', 'exact': '2'}] * 2
        with self.assertRaises(ValueError):
            paragon_eval.run(self.manifest(duplicate))
        path = self.root / 'results' / 'run.json'
        self.assertFalse(path.exists())
        paragon_eval.save({'accepted': False}, path)
        self.assertEqual(json.loads(path.read_text(encoding='utf-8')), {'accepted': False})

    def test_custom_fixture_cannot_impersonate_official_pass(self):
        path = self.manifest([{'id': 'easy', 'expression': '1+1', 'exact': '2'}])
        payload = json.loads(path.read_text(encoding='utf-8'))
        payload['id'] = 'paragon-math-v1'
        path.write_text(json.dumps(payload), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'Official evaluation fixture was modified'):
            paragon_eval.run(path)


if __name__ == '__main__':
    unittest.main()
