"""Consistent local snapshots and corruption checks use only disposable databases."""

import json
import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from tools import eternity_backup


class EternityBackupTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / 'memory.sqlite3'
        with closing(sqlite3.connect(self.source)) as db, db:
            db.execute('CREATE TABLE facts (fact TEXT NOT NULL)')
            db.execute('INSERT INTO facts VALUES (?)', ('disposable test fact',))
            db.execute('PRAGMA user_version=3')

    def test_snapshot_is_consistent_and_does_not_overwrite(self):
        target = self.root / 'backup'
        result = eternity_backup.create(self.source, target)
        self.assertTrue(result['valid'])
        self.assertEqual(result['sqlite_user_version'], 3)
        with closing(sqlite3.connect(target / eternity_backup.SNAPSHOT)) as db:
            self.assertEqual(db.execute('SELECT fact FROM facts').fetchone()[0], 'disposable test fact')
        with closing(sqlite3.connect(self.source)) as db, db:
            db.execute('INSERT INTO facts VALUES (?)', ('newer fact',))
        with closing(sqlite3.connect(target / eternity_backup.SNAPSHOT)) as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM facts').fetchone()[0], 1)
        with self.assertRaises(ValueError):
            eternity_backup.create(self.source, target)

    def test_corruption_and_incomplete_package_are_rejected(self):
        target = self.root / 'backup'
        eternity_backup.create(self.source, target)
        snapshot = target / eternity_backup.SNAPSHOT
        with snapshot.open('ab') as stream:
            stream.write(b'corruption')
        with self.assertRaises(ValueError):
            eternity_backup.verify(target)
        (target / eternity_backup.MANIFEST).write_text(json.dumps({'format': 1, 'files': []}), encoding='utf-8')
        with self.assertRaises(ValueError):
            eternity_backup.verify(target)

    def test_committed_wal_data_is_included(self):
        with closing(sqlite3.connect(self.source)) as db:
            db.execute('PRAGMA journal_mode=WAL')
            db.execute('INSERT INTO facts VALUES (?)', ('committed WAL fact',))
            db.commit()
            target = self.root / 'wal-backup'
            eternity_backup.create(self.source, target)
            with closing(sqlite3.connect(target / eternity_backup.SNAPSHOT)) as snapshot:
                facts = [row[0] for row in snapshot.execute('SELECT fact FROM facts ORDER BY fact')]
            self.assertEqual(facts, ['committed WAL fact', 'disposable test fact'])


if __name__ == '__main__':
    unittest.main()
