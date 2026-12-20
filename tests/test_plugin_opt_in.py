"""Executable plugin files must not load during default startup."""
import tempfile
import unittest
from pathlib import Path

from riko import plugins


class PluginOptInTests(unittest.TestCase):
    def tearDown(self):
        plugins.configure(False)

    def test_default_does_not_import_local_python_file(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            marker = root / 'executed.txt'
            (root / 'example.py').write_text(
                f"from pathlib import Path\nPath({str(marker)!r}).write_text('ran')\n"
                "TOOL={'name':'example','description':'test','commands':['example']}\n"
                "def handle(text,cfg): return 'hello'\n", encoding='utf-8')
            self.assertEqual(plugins.configure(False, root), [])
            self.assertFalse(marker.exists())
            self.assertEqual(plugins.catalog(), [])
            self.assertEqual(plugins.configure(True, root), [{'name':'example','description':'test'}])
            self.assertTrue(marker.exists())
            plugins.configure(False)
            self.assertIsNone(plugins.reply('example', {}))

    def test_invalid_opt_in_is_rejected(self):
        with self.assertRaises(ValueError):
            plugins.configure('yes')
