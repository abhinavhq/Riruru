"""Saved facts retain a source label without losing older user data."""
import sqlite3
import tempfile
import json
import unittest
from contextlib import closing
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.request import urlopen
from unittest.mock import patch

from riko import memory, viewer


class MemoryProvenanceTests(unittest.TestCase):
    def test_new_facts_identify_their_origin(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(memory, 'DATABASE', Path(directory) / 'memory.sqlite'):
            memory.reply('Remember that I like tea')
            memory.record_turn('My name is Mira.', 'Nice to meet you.')
            sources = {row['fact']: row['source'] for row in memory.facts()}
            self.assertEqual(sources['I like tea'], 'remember-command')
            self.assertEqual(sources['My name is Mira'], 'stated-preference')

    def test_old_fact_table_migrates_without_losing_data(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / 'memory.sqlite'
            with closing(sqlite3.connect(database)) as db, db:
                db.execute('CREATE TABLE facts(fact TEXT PRIMARY KEY COLLATE NOCASE, saved TEXT NOT NULL)')
                db.execute('INSERT INTO facts(fact,saved) VALUES (?,?)', ('old fact', '2026-01-01'))
            with patch.object(memory, 'DATABASE', database):
                self.assertEqual(memory.facts(), [dict(fact='old fact', saved='2026-01-01', source='legacy-unknown')])
                memory.reply('Remember that new fact')
                self.assertEqual(len(memory.facts()), 2)

    def test_memory_api_exposes_source_to_the_companion(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(memory, 'DATABASE', Path(directory) / 'memory.sqlite'):
            memory.reply('Remember that I like tea')
            server = ThreadingHTTPServer(('127.0.0.1', 0),
                                         partial(viewer._Handler, directory=str(viewer.ROOT / 'client')))
            worker = Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                with urlopen(f'http://127.0.0.1:{server.server_port}/api/memory', timeout=3) as response:
                    rows = json.load(response)
                self.assertEqual(rows[0]['source'], 'remember-command')
            finally:
                server.shutdown()
                server.server_close()
                worker.join(timeout=3)


if __name__ == '__main__':
    unittest.main()
