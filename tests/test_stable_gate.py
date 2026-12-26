"""Release checks must reject incomplete or inconsistent human evidence."""
import json
import tempfile
import unittest
from pathlib import Path

from riko.alpha_acceptance import STEPS
from tools.stable_gate import physical_acceptance


class StableGateTests(unittest.TestCase):
    def test_missing_and_forged_summary_do_not_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'manual.json'
            self.assertEqual(physical_acceptance(path)['status'], 'missing')
            rows = [{'id': identifier, 'status': 'skip'} for identifier, _ in STEPS]
            forged = {'schema': 'riruru-alpha-acceptance-v1', 'completed': True,
                      'counts': {'pass': len(rows), 'fail': 0, 'skip': 0}, 'results': rows}
            path.write_text(json.dumps(forged), encoding='utf-8')
            self.assertEqual(physical_acceptance(path)['status'], 'invalid')

    def test_complete_checklist_is_distinct_from_release_approval(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'manual.json'
            rows = [{'id': identifier, 'status': 'pass'} for identifier, _ in STEPS]
            data = {'schema': 'riruru-alpha-acceptance-v1', 'completed': True,
                    'counts': {'pass': len(rows), 'fail': 0, 'skip': 0}, 'results': rows}
            path.write_text(json.dumps(data), encoding='utf-8')
            result = physical_acceptance(path)
            self.assertEqual(result['status'], 'passed')
            self.assertIn('independent review', result['detail'])
