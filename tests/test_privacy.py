import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from riko import memory, privacy, runtime


class PrivacyTests(unittest.TestCase):
    def test_erase_conversations_keeps_facts_and_reminders(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch.object(memory, 'DATABASE', root / 'memory.sqlite3'), patch.object(privacy, 'ROOT', root):
                with memory._database() as db:
                    db.execute("INSERT INTO turns(prompt,answer,saved) VALUES ('hello','hi','now')")
                    db.execute("INSERT INTO facts(fact,saved) VALUES ('likes tea','now')")
                    db.execute("INSERT INTO reminders(message,due) VALUES ('drink tea',9999999999)")
                (root / 'chat_history.json').write_text('private text')
                runtime.message('user', 'private text')
                privacy.erase('conversations')
                self.assertFalse((root / 'chat_history.json').exists())
                self.assertEqual(privacy.status()['counts']['conversations'], 0)
                self.assertEqual(privacy.status()['counts']['memories'], 1)
                self.assertEqual(privacy.status()['counts']['reminders'], 1)
                self.assertEqual(runtime.snapshot()['messages'], [])

    def test_unknown_category_is_rejected(self):
        with self.assertRaises(ValueError):
            privacy.erase('../.env')

    def test_saved_personality_profiles_are_counted_and_erasable_separately(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch.object(memory, 'DATABASE', root / 'memory.sqlite3'):
                with memory._database() as db:
                    db.execute("INSERT INTO facts(fact,saved) VALUES ('likes tea','now')")
                    db.execute("CREATE TABLE character_profiles(name TEXT PRIMARY KEY, data TEXT)")
                    db.execute("INSERT INTO character_profiles VALUES ('study','{}')")
                self.assertEqual(privacy.status()['counts']['profiles'], 1)
                privacy.erase('profiles')
                self.assertEqual(privacy.status()['counts']['profiles'], 0)
                self.assertEqual(privacy.status()['counts']['memories'], 1)


if __name__ == '__main__':
    unittest.main()
