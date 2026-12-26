"""Human acceptance results must not be misreported or leak notes."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from riko import alpha_acceptance


class AlphaAcceptanceTests(unittest.TestCase):
    def test_skipped_checks_are_not_counted_as_passed_and_notes_are_redacted(self):
        answers = iter(['p', 'my private note', 'f', 'device problem', 's', '', 'q'])
        lines = []
        with tempfile.TemporaryDirectory(dir=alpha_acceptance.ROOT) as directory:
            target = Path(directory) / 'acceptance.json'
            report = alpha_acceptance.run(input_fn=lambda prompt: next(answers),
                                          output=lines.append, report_path=target)
            saved = json.loads(target.read_text(encoding='utf-8'))
        self.assertEqual(report['counts'], {'pass': 1, 'fail': 1, 'skip': 1})
        self.assertFalse(report['completed'])
        self.assertEqual(saved['results'][1]['id'], 'speaker')
        self.assertTrue(saved['results'][1]['noteProvided'])
        self.assertNotIn('my private note', json.dumps(saved))
        self.assertNotIn('device problem', json.dumps(saved))

    def test_report_must_stay_inside_project(self):
        with self.assertRaises(ValueError):
            alpha_acceptance.run(input_fn=lambda prompt: 'q', output=lambda line: None,
                                 report_path=Path(tempfile.gettempdir()) / 'outside.json')

    def test_failed_replace_preserves_previous_report(self):
        with tempfile.TemporaryDirectory(dir=alpha_acceptance.ROOT) as directory:
            target = Path(directory) / 'acceptance.json'
            target.write_text('{"previous":true}\n', encoding='utf-8')
            with patch('riko.alpha_acceptance.os.replace', side_effect=OSError('replace failed')):
                with self.assertRaises(OSError):
                    alpha_acceptance.run(input_fn=lambda prompt: 'q', output=lambda line: None,
                                         report_path=target)
            self.assertEqual(target.read_text(encoding='utf-8'), '{"previous":true}\n')
            self.assertEqual(list(Path(directory).glob('.alpha-acceptance-*')), [])
