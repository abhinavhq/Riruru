"""Regression tests for Riruru's command routing and local playback protocol."""
import json
import os
import threading
import time
import unittest
import urllib.error
import urllib.request
from datetime import datetime
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

from riko import actions, asr, desktop, emotions, info, llm, media, memory, viewer, vision, web, youtube


class CommandTests(unittest.TestCase):
    def setUp(self):
        self.memory_folder = TemporaryDirectory()
        self.memory_patch = patch.object(memory, "DATABASE", Path(self.memory_folder.name) / "memory.sqlite")
        self.memory_patch.start()

    def tearDown(self):
        self.memory_patch.stop()
        self.memory_folder.cleanup()

    def test_emotion_presets_and_dialogue(self):
        for name in emotions._PRESETS:
            with self.subTest(name=name):
                self.assertEqual(llm.respond(f"Show {name}", {})[1], name)
        with TemporaryDirectory() as folder, patch.object(memory, "DATABASE", Path(folder) / "memory.db"), \
                patch.object(llm, "ROOT", Path(folder)), patch.object(llm, "_complete", return_value="[emotion: joy] Hi!"):
            cfg = {"system_prompt": "Riruru", "history_file": "history.json", "text_only": True,"cognitive":{"store_transcripts":True}}
            self.assertEqual(llm.respond("Hello", cfg), ("Hi!", "joy"))
            history = json.loads((Path(folder) / "history.json").read_text())
            self.assertEqual(history[-1]["content"], "Hi!")

    def test_task_manager_tabs_are_not_web_searches(self):
        for command in ('can click on users', 'open performance and check it'):
            with self.subTest(command=command):
                answer = desktop.reply(command)
                self.assertIn("can't inspect or switch", answer)

    def test_notes_memory_and_reminders(self):
        with TemporaryDirectory() as folder, patch.object(memory, "DATABASE", Path(folder) / "memory.db"), \
                patch.object(actions, "NOTES", Path(folder) / "notes.txt"), patch.object(actions, "_notes_written", []):
            self.assertIn("saved", actions.reply("Take a note: drink water."))
            self.assertIn("drink water.", actions.reply("Read my notes"))
            self.assertIn("removed", actions.reply("Undo last note"))
            self.assertIn("empty", actions.reply("Show notes"))
            memory.record_turn("My name is Minerva.", "Hello!")
            self.assertIn("Minerva", memory.reply("Recall memory about Minerva"))
            self.assertIn("past conversation", memory.reply("Recall a conversation about Minerva"))
            self.assertIn("Reminder 1", memory.reply("Remind me to stretch in five minutes."))
            self.assertIn("canceled", memory.reply("Cancel reminder one"))
            memory.reply("Remind me to drink water in five minutes.")
            with memory._database() as db:
                db.execute("UPDATE reminders SET due=?", (datetime.now().timestamp() - 1,))
            stop = threading.Event()
            alerts = []

            def notify(title, message):
                alerts.append((title, message))
                stop.set()

            memory.notify_loop(notify, stop)
            self.assertEqual(alerts, [("Reminder", "drink water")])
            self.assertIn("0 pending", memory.reply("Show reminders"))

    def test_missed_reminder_policy_and_legacy_migration(self):
        from riko import background
        import sqlite3
        database = memory.DATABASE
        from contextlib import closing
        with closing(sqlite3.connect(database)) as db, db:
            db.execute("CREATE TABLE reminders (id INTEGER PRIMARY KEY AUTOINCREMENT, message TEXT NOT NULL, due REAL NOT NULL)")
            db.execute("INSERT INTO reminders(message,due) VALUES (?,?)", ("legacy", 100.0))
        with memory._database() as db:
            columns = {row[1] for row in db.execute("PRAGMA table_info(reminders)")}
        self.assertTrue({"missed_policy", "grace_seconds"} <= columns)
        self.assertEqual(memory.claim_due_reminders(now=1000), ["legacy"])
        self.assertIn("Reminder", memory.reply("Remind me to stretch in one minute, skip if missed"))
        with memory._database() as db:
            row = db.execute("SELECT id,missed_policy FROM reminders").fetchone()
            self.assertEqual(row[1], "skip")
            db.execute("UPDATE reminders SET due=? WHERE id=?", (100.0, row[0]))
        self.assertEqual(memory.claim_due_reminders(now=1000), [])
        self.assertIn("0 pending", memory.reply("Show reminders"))
        with memory._database() as db:
            db.execute("INSERT INTO reminders(message,due,missed_policy,grace_seconds) VALUES (?,?,?,?)",
                       ("near deadline", 800.0, "expire", 300))
        self.assertEqual(memory.claim_due_reminders(now=1000), ["near deadline"])
        with patch.object(background, "cancel"):
            with memory._database() as db:
                db.execute("INSERT INTO reminders(message,due,missed_policy) VALUES (?,?,?)",
                           ("expired native", 100.0, "skip"))
                identifier = db.execute("SELECT last_insert_rowid()").fetchone()[0]
            background.deliver(identifier)
            with memory._database() as db:
                self.assertIsNone(db.execute("SELECT id FROM reminders WHERE id=?", (identifier,)).fetchone())

    def test_unrelated_private_memory_is_not_injected_into_conversation(self):
        self.assertIn("remember", memory.reply("Remember that I wear a watch"))
        self.assertEqual(memory.context("How is the weather?")[2], [])
        self.assertIn("I wear a watch", memory.context("Tell me about my watch")[2])
        self.assertIn("I wear a watch", memory.reply("Recall memory about watch"))

    def test_keyword_memory_reaches_model_without_semantic_memory(self):
        from unittest.mock import Mock
        complete = Mock(return_value='I remember your watch.')
        cfg = {'system_prompt': 'Riruru', 'history_file': 'history.json',
               'text_only': True, 'semantic_memory': False}
        with patch.object(llm, 'ROOT', Path(self.memory_folder.name)), \
                patch.object(llm, '_complete', complete):
            memory.reply('Remember that I wear a watch')
            llm.respond('What did I say about my watch?', cfg)
        prompt = complete.call_args.args[1][0]['content']
        self.assertIn('I wear a watch', prompt)

    def test_project_reading_and_timer(self):
        self.assertIn("project files", actions.reply("Find project file README"))
        self.assertEqual(actions.reply("Summarize project file README.md", lambda text: "summary"), "summary")
        self.assertIn("supported project", actions.reply("Read project file .env"))
        with patch.object(actions.threading, "Timer") as timer:
            self.assertIn("5 minutes", actions.reply("Set a timer for five minutes"))
            self.assertEqual(timer.call_args.args[0], 300)
            timer.return_value.start.assert_called_once()

    def test_search_browser_and_media(self):
        with patch.object(web, "_search", return_value=[("Example", "https://example.com", "")]), \
                patch.object(web, "_last_results", []), patch.object(web, "_public_addresses"), \
                patch.object(web, "_open_in", return_value="Opened") as opener, \
                patch.object(web, "_read_page", return_value=("https://example.com", "Example Domain")):
            self.assertIn("one result", web.reply("Search for example", None))
            self.assertIn("example.com in Firefox", web.reply("Open first result in Firefox", None))
            opener.assert_called_with("firefox", "https://example.com")
            self.assertIn("extracted", web.reply("Extract the text from result one", None))
            self.assertIn("Opened a search for tea", web.reply("Search for tea on Bing in Edge", None))
            opener.assert_called_with("edge", "https://www.bing.com/search?q=tea")
        web._preferred_browser = "default"
        with patch.object(viewer, "display") as display:
            self.assertIn("HUD", media.reply("Play video https://youtu.be/dQw4w9WgXcQ"))
            display.assert_called_with("youtube", "dQw4w9WgXcQ", "YouTube")
            media.reply("Stop video")
            display.assert_called_with("avatar")

    def test_website_open_never_uses_search(self):
        with patch.object(web, "_preferred_browser", "default"), \
                patch.object(web, "_registered_browsers", return_value={"test browser": "test.exe"}), \
                patch.object(web, "_open_in", return_value="Opened") as launch, \
                patch.object(youtube, "open_window", return_value=None), \
                patch.object(web, "_search") as search:
            commands = [
                ("Open YouTube on Brave Browser.", "brave", "https://www.youtube.com"),
                ("Open YouTube.", "brave", "https://www.youtube.com"),
                ("Open the home tube.", "brave", "https://www.youtube.com"),
                ("Can you click on YouTube Home Cube?", "brave", "https://www.youtube.com"),
                ("Open https://example.com/docs?q=testing in Firefox", "firefox", "https://example.com/docs?q=testing"),
                ("Open http://localhost:8080 in Test Browser", "test browser", "http://localhost:8080"),
            ]
            for command, browser, url in commands:
                with self.subTest(command=command):
                    self.assertIn("Opening", web.reply(command, None))
                    launch.assert_called_with(browser, url)
            web.reply("Open my browser", None)
            launch.assert_called_with("default")
            self.assertIn("opened results", web.reply("Open some unfamiliar name", None))
            launch.assert_called_with("default", "https://www.google.com/search?q=some+unfamiliar+name")
            search.assert_not_called()

    def test_browser_routes_phrases_from_voice_log(self):
        with patch.object(web, "_preferred_browser", "default"), \
                patch.object(web, "last_search_query", None), \
                patch.object(web, "_open_in", return_value="Opened") as launch, \
                patch.object(web, "_search", return_value=[]), \
                patch.object(youtube, "open_window", return_value=None):
            for phrase, url in [
                ("Open YouTube and Brave browser", "https://www.youtube.com"),
                ("YouTube, one brave.", "https://www.youtube.com"),
                ("discord on play browser", "https://discord.com"),
                ("search band 10 on brave loves", "https://www.google.com/search?q=Ben+10"),
            ]:
                with self.subTest(phrase=phrase):
                    web.reply(phrase, None)
                    launch.assert_called_with("brave", url)

    def test_youtube_commands(self):
        from unittest.mock import Mock

        tab = Mock()
        tab.process.poll.return_value = None
        results = [{"title": "Ben 10", "href": "https://www.youtube.com/watch?v=abcdefghijk"}]
        with patch.object(youtube, "session", tab), patch.object(youtube, "in_context", True), \
                patch.object(web, "last_search_query", "Pokémon"):
            self.assertIn("Pokémon", youtube.reply("On YouTube."))
            tab.navigate.assert_called_with("https://www.youtube.com/results?search_query=Pok%C3%A9mon")
            for phrase in ("Search Benten on YouTube.", "Now search Benten."):
                self.assertIn("YouTube results", youtube.reply(phrase))
                tab.navigate.assert_called_with("https://www.youtube.com/results?search_query=Ben+10")
            self.assertIn("Pokémon", youtube.reply("Search Pokémon."))
            self.assertIsNone(youtube.reply("Search Pokémon in Firefox."))
            tab.evaluate.side_effect = [results, True]
            self.assertIn("Opening Ben 10", youtube.reply("Click the first video."))
            tab.evaluate.side_effect = None
            tab.evaluate.return_value = True
            self.assertIn("typed", youtube.reply("Type Ben 10 in the search box."))
            tab.evaluate.assert_called_with(youtube._TYPE, "Ben 10")
            tab.evaluate.return_value = "Ben 10"
            self.assertIn("submitted", youtube.reply("Press enter."))
            tab.navigate.assert_called_with("https://www.youtube.com/results?search_query=Ben+10")
            tab.evaluate.return_value = 70
            self.assertIn("Paused", youtube.reply("Pause video"))
            self.assertIn("Playing", youtube.reply("Resume video"))
            self.assertIn("70 percent", youtube.reply("Increase video volume"))
            self.assertIn("Scrolled", youtube.reply("Scroll down"))
            youtube.reply("Explore YouTube")
            tab.navigate.assert_called_with("https://www.youtube.com/feed/explore")

    def test_news_in_conversational_phrasing(self):
        with patch.object(info.requests, "get") as get:
            get.return_value.content = b"<rss><channel><item><title>Live headline</title></item></channel></rss>"
            self.assertEqual(info.reply("What's the news?", {}), "Live headline")
            self.assertIn("news.google.com/rss", get.call_args.args[0])

    def test_info_and_whatsapp(self):
        with patch.object(info, "_json", side_effect=[
            {"results": [{"name": "Mumbai", "latitude": 1, "longitude": 2}]},
            {"current": {"weather_code": 0, "temperature_2m": 25, "apparent_temperature": 26,
                         "relative_humidity_2m": 80, "wind_speed_10m": 6, "time": "today"}},
        ]):
            self.assertIn("25 degrees", info.reply("Weather in Mumbai", {}))
        self.assertEqual(info._rsi(list(range(25))), 100)
        with patch.object(web, "_open_in", return_value="Opened") as opener, \
                patch.dict(os.environ, {"RIRURU_WHATSAPP_CONTACTS": '{"Mom":"+919000000000"}'}):
            self.assertEqual(info.reply("Directions to Mumbai Airport", {}), "Opened")
            self.assertIn("destination=Mumbai+Airport", opener.call_args.args[1])
            self.assertIn("press Send", info.reply("Draft WhatsApp message to mom saying I am on my way.", {}))
            self.assertIn("text=I+am+on+my+way", opener.call_args.args[1])

    @unittest.skipUnless(os.name == "nt", "Windows shortcuts")
    def test_desktop_dispatch_without_side_effects(self):
        with patch.object(desktop, "_foreground_browser", return_value=True), patch.object(desktop, "_keys") as keys:
            for name, chord in {**desktop._KEYS, **desktop._BROWSER_KEYS}.items():
                with self.subTest(name=name):
                    self.assertIsNotNone(desktop.reply(name))
                    keys.assert_called_with(chord)
        with patch.object(desktop, "_open", return_value="Opened") as launch:
            for name in desktop._APPS.keys() | desktop._APP_URIS.keys():
                with self.subTest(name=name):
                    self.assertEqual(desktop.reply("Open " + name), "Opened")
                    launch.assert_called_with(name)
        with patch.object(desktop.ctypes.windll.user32, "MessageBoxW", return_value=7) as confirmation, \
                patch.object(desktop.subprocess, "run") as run:
            for command in desktop._POWER:
                self.assertIn("Canceled", desktop.reply(command))
            self.assertEqual(confirmation.call_count, len(desktop._POWER))
            run.assert_not_called()

    def test_silence_detection_and_wake_text(self):
        frames = iter([0] * 10 + [.03] * 24 + [0] * 27)

        class Input:
            def read(self, count):
                level = next(frames)
                return (level * np.sin(np.arange(count) * .14)).reshape(-1, 1), False

        self.assertGreater(asr._listen(Input(), wait_blocks=60, max_blocks=90, pause_blocks=20).size, 0)
        self.assertEqual(asr.without_wake_word("Hey, Riruru! Open Calculator"), "Open Calculator")


class ViewerTests(unittest.TestCase):
    def setUp(self):
        self.server = ThreadingHTTPServer(("127.0.0.1", 0),
                                         partial(viewer._Handler, directory=str(viewer.ROOT / "client")))
        self.base = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def fetch(self, path, method="GET", **headers):
        request = urllib.request.Request(self.base + path, method=method, headers=headers)
        with urllib.request.urlopen(request, timeout=3) as result:
            return json.load(result)

    def test_playback_matches_clip_id(self):
        self.assertIsNone(self.fetch("/next")["audio"])
        with patch.object(viewer.sf, "info") as info, patch.object(viewer.sd, "play") as speakers:
            info.return_value.duration = 1
            worker = threading.Thread(target=viewer.play, args=(Path("test.wav"),), daemon=True)
            worker.start()
            for _ in range(30):
                clip = self.fetch("/next")
                if clip["audio"]:
                    break
                time.sleep(.02)
            self.assertIn("id", clip)
            self.fetch("/done?id=stale&state=finished", method="POST", Origin=self.base)
            self.assertTrue(worker.is_alive())
            for origin in (None, 'https://example.com'):
                headers = {} if origin is None else {'Origin': origin}
                with self.assertRaises(urllib.error.HTTPError) as denied:
                    self.fetch(f"/done?id={clip['id']}&state=finished", method="POST", **headers)
                self.assertEqual(denied.exception.code, 403)
                denied.exception.close()
                self.assertTrue(worker.is_alive())
            self.fetch(f"/done?id={clip['id']}&state=playing", method="POST", Origin=self.base)
            self.fetch(f"/done?id={clip['id']}&state=finished", method="POST", Origin=self.base)
            worker.join(2)
            self.assertFalse(worker.is_alive())
            speakers.assert_not_called()

    def test_vision_rejects_external_origin(self):
        with self.assertRaises(urllib.error.HTTPError) as error:
            self.fetch("/vision", method="POST", Origin="https://example.com")
        self.assertEqual(error.exception.code, 403)
        error.exception.close()
        with self.assertRaises(ValueError):
            vision.analyze("not a jpeg", "read")


if __name__ == "__main__":
    unittest.main()
