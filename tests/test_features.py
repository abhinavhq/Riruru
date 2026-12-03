"""Regression checks for the added companion routes, persistence and control surface."""
import json
import os
import queue
import tempfile
import ssl
import threading
import unittest
import urllib.error
import urllib.request
from types import SimpleNamespace
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from riko import background, companion, files, llm, memory, messaging, plugins, runtime, system_settings, tasks, viewer, web


class FeatureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.patches = [patch.object(files, "ROOT", self.root), patch.object(files, "_undo", []),
                        patch.object(runtime, "SETTINGS", self.root / "settings.json"),
                        patch.object(memory, "DATABASE", self.root / "memory.sqlite"),
                        patch.object(companion, "WATCHES", self.root / "topics.json")]
        for p in self.patches:
            p.start()
        runtime.configure({"runtime_mode": "text", "tts": "windows"})
        while runtime.take():
            pass
        runtime.interrupt.clear()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        plugins._skills.clear()
        runtime.configure({})
        self.temp.cleanup()

    def test_file_write_move_copy_delete_and_conflict_aware_undo(self):
        self.assertIn("Saved", files.reply("write file one.txt containing hello"))
        self.assertEqual((self.root / "one.txt").read_text(), "hello")
        files.reply("copy file one.txt to two.txt")
        files.reply("move file two.txt to three.txt")
        self.assertIn("Undid", files.undo())
        self.assertTrue((self.root / "two.txt").exists())
        files.undo()
        self.assertFalse((self.root / "two.txt").exists())
        files.reply("delete file one.txt")
        self.assertFalse((self.root / "one.txt").exists())
        files.undo()
        self.assertEqual((self.root / "one.txt").read_text(), "hello")
        (self.root / "one.txt").write_text("user changed this")
        self.assertIn("changed", files.undo())
        self.assertEqual((self.root / "one.txt").read_text(), "user changed this")

    def test_json_settings_queue_and_exact_memory_deletion(self):
        runtime.settings({"personality": "soft", "voice_rate": 2})
        self.assertEqual(runtime.load()["personality"], "soft")
        with self.assertRaises(ValueError):
            runtime.settings({"system_prompt": "untrusted"})
        runtime.submit("current time")
        self.assertEqual(runtime.take(), "current time")
        self.assertFalse(runtime.input_pending.is_set())
        memory.reply("Remember that I like tea")
        self.assertEqual(memory.facts()[0]["fact"], "I like tea")
        self.assertTrue(memory.forget("I like tea"))
        self.assertEqual(memory.facts(), [])

    def test_plugins_are_discovered_and_failures_are_isolated(self):
        (self.root / "broken.py").write_text("raise RuntimeError('example')")
        (self.root / "hello.py").write_text(
            "TOOL={'name':'hello','description':'example','commands':['hello plugin']}\n"
            "def handle(text,cfg): return 'Hello from plugin'\n")
        self.assertEqual(plugins.discover(self.root)[0]["name"], "hello")
        self.assertEqual(plugins.reply("hello plugin", {}), "Hello from plugin")
        self.assertIsNone(plugins.reply("unmatched", {}))

    def test_bounded_plan_uses_real_handlers_and_stops_on_failure(self):
        result = tasks.reply("do these tasks: save my note", {}, lambda _: json.dumps({
            "steps": ["write file note.txt containing tea", "move file absent.txt to failed.txt", "create folder skipped"]
        }), lambda text: text)
        self.assertTrue((self.root / "note.txt").exists())
        self.assertFalse((self.root / "skipped").exists())
        self.assertIn("couldn't", result)

    def test_avatar_and_topic_commands_use_the_shared_event_state(self):
        self.assertIn("Switching", companion.reply("switch to gothic automata", {}, None))
        self.assertEqual(runtime.snapshot()["avatar"]["value"], "gothic-automata")
        companion.reply("remove blindfold", {}, None)
        self.assertFalse(runtime.snapshot()["avatar"]["enabled"])
        companion.reply("watch news about space", {}, None)
        self.assertIn("space", companion.reply("show watched topics", {}, None))
        companion.reply("stop watching news about space", {}, None)
        self.assertEqual(companion._watches(), {})

    @unittest.skipUnless(os.name == "nt", "Windows settings")
    def test_settings_undo_reads_actual_previous_values_and_message_confirmation_is_human(self):
        with patch.object(system_settings, "volume", side_effect=[(.35, False), (.4, False)]), \
                patch.object(system_settings, "set_volume") as write:
            self.assertIn("40 percent", system_settings.reply("volume up"))
            files.undo()
            self.assertEqual(write.call_args.args, (.35, False))
        with patch.dict(os.environ, {"TELEGRAM_BOT_TOKEN": "example",
                                    "RIRURU_TELEGRAM_CONTACTS": '{"mom":123}'}), \
                patch.object(messaging, "_confirm", return_value=False), patch.object(messaging.requests, "post") as post:
            self.assertIn("canceled", messaging.reply("send Telegram message to mom saying hello"))
            post.assert_not_called()

    def test_compound_browser_request_and_weather_phrasing(self):
        with patch.object(web, "_open_in", return_value="Opened") as opener:
            self.assertEqual("Opened", web.reply("open Brave browser and search Discord", None))
            self.assertEqual(opener.call_args.args[0], "brave")
            self.assertIn("Discord", opener.call_args.args[1])
        from riko import info
        with patch.object(info, "_weather", return_value="verified weather"), \
                patch.object(info, "_city_from_connection", return_value="Bengaluru"):
            for text in ["How's the weather?", "What's the temperature?"]:
                self.assertEqual(info.reply(text, {}), "verified weather")

    def test_live_config_uses_native_audio_and_reconnect_handle(self):
        from riko.live import config
        value = config({"system_prompt": "You are Riruru"}, "session-handle")
        self.assertEqual(value.session_resumption.handle, "session-handle")
        self.assertEqual(value.speech_config.voice_config.prebuilt_voice_config.voice_name, "Kore")
        self.assertIsNotNone(value.context_window_compression)

    def test_local_semantic_retrieval_uses_embeddings_and_deletes_the_cache_with_the_fact(self):
        from riko import semantic
        memory.reply("Remember that I like tea")
        memory.reply("Remember that I like coding")
        with patch.object(semantic.requests, "Session") as session, patch.object(semantic, "_retry_at", 0):
            response = session.return_value.__enter__.return_value.post.return_value
            response.json.return_value = {"embeddings": [[1, 0], [0, 1], [1, 0]]}
            result = semantic.recall("What do I enjoy drinking?", ["I like coding", "I like tea"])
            self.assertEqual(result[0], "I like tea")
            memory.forget("I like tea")
            with memory._database() as db:
                self.assertIsNone(db.execute("SELECT vector FROM embeddings WHERE fact='I like tea'").fetchone())

    def test_session_recap_is_consumed_once(self):
        finish = memory.start_session()
        memory.record_turn("Help with my project", "Let's work on it.")
        finish()
        with memory._database() as db:
            db.execute("UPDATE sessions SET ended='2020-01-01'")
        self.assertIn("Help with my project", memory.previous_summary())
        self.assertEqual(memory.previous_summary(), "")

    def test_model_ladder_skips_a_cooled_down_empty_model(self):
        empty = SimpleNamespace(choices=[])
        success = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="hello"))])
        with patch.dict(os.environ, {"CEREBRAS_API_KEY":"", "GEMINI_API_KEY":""}), \
                patch.object(llm, "_cooldown", {}), patch.object(llm, "_latency", {}), \
                patch.object(llm, "_client") as client:
            create = client.return_value.chat.completions.create
            create.side_effect = [empty, success, success]
            cfg = {"model":"first", "fallback_models":["second"]}
            self.assertEqual(llm._complete(cfg, []), "hello")
            self.assertEqual(llm._complete(cfg, []), "hello")
            self.assertEqual([call.kwargs["model"] for call in create.call_args_list], ["first", "second", "second"])

    @unittest.skipUnless(os.name == "nt", "Windows scheduled tasks")
    def test_native_reminder_registration_only_invokes_the_task_scheduler(self):
        with patch.object(background, "ROOT", self.root), patch.object(background.subprocess, "run") as run:
            self.assertTrue(background.schedule(5, 1900000000))
            command = run.call_args.args[0]
            self.assertEqual(command[:2], ["schtasks.exe", "/Create"])
            self.assertIn("Riruru-Reminder-5", command)
            self.assertFalse(list((self.root / ".riruru").glob("*.xml")))

    def test_remote_pairing_uses_https_and_rejects_unpaired_commands(self):
        from riko import remote
        with patch.object(remote, "ROOT", self.root):
            try:
                link = remote.start(host="127.0.0.1", port=0)
                self.assertTrue(link.startswith("https://"))
                base = link.split("/?")[0]
                ctx = ssl._create_unverified_context()  # Local test verifies auth with a fresh self-signed certificate.
                with urllib.request.urlopen(link, context=ctx) as response:
                    self.assertIn(b"Riruru", response.read())
                with self.assertRaises(urllib.error.HTTPError) as caught:
                    urllib.request.urlopen(base + "/state", context=ctx)
                self.assertEqual(caught.exception.code, 403)
                caught.exception.close()
                self.assertIn("<svg", remote.details()["qr"])
            finally:
                remote.stop()

    def test_main_lite_launch_opens_the_connected_gothic_studio(self):
        import main as entry
        from riko import asr, tts
        with patch("sys.argv", ["main.py", "--lite"]), patch.object(entry.Thread, "start"), \
                patch.object(entry.runtime, "load", return_value={}), patch.object(entry.runtime, "apply_devices"), \
                patch.object(entry.plugins, "discover"), patch.object(entry.llm, "check"), \
                patch.object(asr, "check"), patch.object(asr, "wait_for_wake_word", side_effect=EOFError), \
                patch.object(tts, "check"), patch.object(viewer, "start") as start, \
                patch.object(entry.webbrowser, "open") as open_browser:
            entry.main()
            self.assertEqual(start.call_args.args[0]["vrm_model"], "client/models/riruru-studio.vrm")
            self.assertIn("preview=studio", open_browser.call_args.args[0])
            self.assertEqual(runtime.snapshot()["mode"], "voice")


class ControlApiTests(unittest.TestCase):
    def setUp(self):
        self.owner_patch = patch.object(viewer, "_audio_owner", None)
        self.owner_patch.start()
        runtime.configure({"runtime_mode": "text"})
        self.server = ThreadingHTTPServer(("127.0.0.1", 0),
                                         partial(viewer._Handler, directory=str(viewer.ROOT / "client")))
        self.base = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.owner_patch.stop()
        runtime.configure({})
        while runtime.take():
            pass

    def test_hybrid_input_requires_same_origin_and_does_not_execute_on_http_thread(self):
        data = json.dumps({"text": "current time"}).encode()
        foreign = urllib.request.Request(self.base + "/api/chat", data=data,
                                         headers={"Origin":"https://example.com", "Content-Type":"application/json"})
        with self.assertRaises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(foreign)
        self.assertEqual(caught.exception.code, 403)
        caught.exception.close()
        request = urllib.request.Request(self.base + "/api/chat", data=data,
                                         headers={"Origin":self.base, "Content-Type":"application/json"})
        with urllib.request.urlopen(request) as response:
            self.assertTrue(json.load(response)["queued"])
        self.assertEqual(runtime.take(), "current time")

    def test_only_the_explicitly_selected_audio_page_can_claim_voice(self):
        request = urllib.request.Request(self.base + "/api/audio-claim", data=b'{"id":"page-a"}',
            headers={"Origin":self.base,"Content-Type":"application/json"})
        with urllib.request.urlopen(request) as response:
            self.assertTrue(json.load(response)["claimed"])
        with urllib.request.urlopen(self.base + "/next") as response:
            self.assertFalse(json.load(response)["owner"])
        request = urllib.request.Request(self.base + "/next", headers={"X-Riruru-Audio-Owner":"page-a"})
        with urllib.request.urlopen(request) as response:
            self.assertNotIn("owner", json.load(response))
