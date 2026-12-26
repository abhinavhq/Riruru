"""Persistent project journey, recovery and privacy checks."""

import unittest
import subprocess
import sys
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from riko import llm, memory, privacy, projects, tasks


class ProjectTests(unittest.TestCase):
    def test_existing_project_checkpoint_schema_migrates_without_losing_tasks(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "memory.sqlite"
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("CREATE TABLE project_tasks (id INTEGER PRIMARY KEY, project_id INTEGER NOT NULL, "
                           "title TEXT NOT NULL, operation TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'pending', "
                           "result TEXT NOT NULL DEFAULT '', owner_session TEXT NOT NULL DEFAULT '', updated TEXT NOT NULL)")
                db.execute("INSERT INTO project_tasks(id,project_id,title,updated) VALUES (1,1,'Preserved','yesterday')")
            with patch.object(memory, "DATABASE", path):
                with memory._database() as db:
                    row = db.execute("SELECT title,owner_pid,owner_started FROM project_tasks WHERE id=1").fetchone()
            self.assertEqual(row, ("Preserved", 0, 0.0))

    def test_create_execute_restart_resume_and_erase(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "README.md").write_text("# Local project\n", encoding="utf-8")
            with patch.object(memory, "DATABASE", root / "memory.sqlite"), patch.object(projects, "ROOT", root):
                self.assertIn("Created project 1", projects.reply("create project Riruru"))
                self.assertIn("already exists", projects.reply("create project riruru"))
                self.assertIn("task 1", projects.reply("add project task Check readme to Riruru"))
                self.assertIn("operation saved", projects.reply("set project task 1 operation inspect project file README.md"))
                setup = ("import sys; from pathlib import Path; from riko import memory, projects; "
                        "memory.DATABASE=Path(sys.argv[1]); projects.ROOT=Path(sys.argv[2]); "
                        )
                crash = setup + "projects._inspect=lambda _: (_ for _ in ()).throw(KeyboardInterrupt()); projects.reply('run project task 1')"
                child = subprocess.run([sys.executable, "-c", crash, str(memory.DATABASE), str(root)],
                                       capture_output=True, text=True, timeout=10)
                self.assertNotEqual(child.returncode, 0)
                self.assertIn("interrupted", projects.reply("show project task 1"))
                self.assertIn("SHA-256", projects.reply("resume project task 1"))
                self.assertIn("done", projects.reply("show project task 1"))
                self.assertIn("SHA-256", projects.reply("project report Riruru"))
                self.assertIn("already complete", projects.reply("run project task 1"))
                self.assertEqual(privacy.status()["counts"]["projects"], 2)
                privacy.erase("projects")
                self.assertEqual(privacy.status()["counts"]["projects"], 0)
                self.assertIn("none", projects.reply("list projects"))

    def test_running_task_cannot_be_resumed_while_owner_is_alive(self):
        with TemporaryDirectory() as folder, patch.object(memory, "DATABASE", Path(folder) / "memory.sqlite"):
            projects.reply("create project Busy")
            projects.reply("add project task Inspect to Busy")
            projects.reply("set project task 1 operation inspect project file README.md")
            with patch.object(projects, "_inspect", side_effect=KeyboardInterrupt):
                with self.assertRaises(KeyboardInterrupt):
                    projects.reply("run project task 1")
            with patch.object(projects.runtime, "snapshot", return_value={"session": "another-live-session"}):
                self.assertIn("still running", projects.reply("resume project task 1"))

    def test_project_operation_restricts_hidden_and_external_files(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / ".env").write_text("SECRET=test", encoding="utf-8")
            with patch.object(memory, "DATABASE", root / "memory.sqlite"), patch.object(projects, "ROOT", root):
                projects.reply("create project Safe")
                projects.reply("add project task Check file to Safe")
                projects.reply("set project task 1 operation inspect project file .env")
                answer = projects.reply("run project task 1")
                self.assertIn("Operation failed", answer)
                self.assertNotIn("SECRET=test", answer)
                self.assertIn("failed", projects.reply("show project task 1"))
                self.assertIn("operation saved", projects.reply("set project task 1 operation inspect project file ../private.txt"))
                self.assertIn("Operation failed", projects.reply("run project task 1"))

    def test_registered_command_router_reaches_projects(self):
        with TemporaryDirectory() as folder, patch.object(memory, "DATABASE", Path(folder) / "memory.sqlite"):
            self.assertIn("Created project", tasks.execute("create project Routing", {}, lambda text: text))
            self.assertIn("Created project", llm._respond("create project Conversation", {})[0])
