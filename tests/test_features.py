"""Regression checks for the added companion routes, persistence and control surface."""
import json
import hashlib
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
from unittest.mock import Mock, patch

from riko import background, companion, files, llm, memory, messaging, plugins, runtime, system_settings, tasks, viewer, web, youtube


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
        preview = tasks.reply("do these tasks: save my note", {}, lambda _: json.dumps({
            "steps": ["write file note.txt containing tea", "move file absent.txt to failed.txt", "create folder skipped"]
        }), lambda text: text)
        self.assertIn('approve plan', preview)
        self.assertFalse((self.root / "note.txt").exists())
        result = tasks.reply('approve plan', {}, None, lambda text: text)
        self.assertTrue((self.root / "note.txt").exists())
        self.assertFalse((self.root / "skipped").exists())
        self.assertIn("couldn't", result)

    def test_plan_cancellation_prevents_generated_file_actions(self):
        tasks.reply('plan and do: save a note', {}, lambda _: json.dumps({
            'steps': ['write file never.txt containing secret']
        }), lambda text: text)
        self.assertIn('discarded', tasks.reply('cancel plan', {}, None, lambda text: text))
        self.assertIn('no current plan', tasks.reply('approve plan', {}, None, lambda text: text))
        self.assertFalse((self.root / 'never.txt').exists())

    def test_plan_approval_expires_without_running_steps(self):
        with patch.object(tasks, 'monotonic', return_value=100):
            tasks.reply('run these tasks: create a folder', {}, lambda _: json.dumps({
                'steps': ['create folder expired']
            }), lambda text: text)
        with patch.object(tasks, 'monotonic', return_value=401):
            self.assertIn('no current plan', tasks.reply('approve plan', {}, None, lambda text: text))
        self.assertFalse((self.root / 'expired').exists())

    def test_plan_handler_exception_stops_later_steps_without_crashing(self):
        tasks.reply('run these tasks: test failure', {}, lambda _: json.dumps({
            'steps': ['first command', 'broken command', 'third command']
        }), lambda text: text)
        with patch.object(tasks, 'execute', side_effect=['First result', RuntimeError('private detail')]) as run:
            result = tasks.reply('approve plan', {}, None, lambda text: text)
        self.assertEqual(run.call_count, 2)
        self.assertIn('Stopped at step 2', result)
        self.assertIn('reported results: 1', result)
        self.assertNotIn('private detail', result)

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
        with patch.object(web, "_open_in", return_value="Opened") as opener, \
                patch.object(web, "_search", return_value=[("Discord", "https://discord.com", "")]), \
                patch.object(web, "_last_results", []), patch.object(web, "_preferred_browser", "default"), \
                patch.object(youtube, "open_window", return_value=None):
            self.assertIn("search for Discord", web.reply("open Brave browser and search Discord", None))
            self.assertEqual(opener.call_args.args[0], "brave")
            self.assertIn("Discord", opener.call_args.args[1])
            self.assertIn("discord.com", web.reply("Can you open the first link?", None))
            opener.assert_called_with("brave", "https://discord.com")
        from riko import info
        with patch.object(info, "_weather", return_value="verified weather"), \
                patch.object(info, "_city_from_connection", return_value="Bengaluru"):
            for text in ["How's the weather?", "What's the temperature?"]:
                self.assertEqual(info.reply(text, {}), "verified weather")

    def test_live_information_phrases_from_voice_log(self):
        from riko import info
        from unittest.mock import Mock
        rss = (b'<rss><channel><item><title>Tech one</title><link>https://example.com/one</link></item>'
               b'<item><title>Tech two</title><link>https://example.com/two</link></item></channel></rss>')
        response = Mock(content=rss)
        with patch.object(info.requests, 'get', return_value=response) as get:
            answer = info.reply('Can you check for the latest tech news and tell me top 5 ones?', {})
            self.assertIn('Tech one', answer)
            self.assertIn('Tech two', answer)
            self.assertEqual(get.call_args.kwargs['params'], {'q': 'tech'})
        with patch.object(info, '_json', return_value={
                'data': {'total_market_cap': {'usd': 2_000_000_000_000},
                         'market_cap_percentage': {'btc': 55}}}):
            self.assertIn('2,000.0 billion', info.reply("Can you check the cryptocurrencies value, how it's going?", {}))
        with patch.object(info, '_city_from_connection', return_value='Bengaluru'), \
                patch.object(info, '_weather', return_value='verified weather') as weather:
            self.assertEqual(info.reply('towards the temperature', {}), 'verified weather')
            weather.assert_called_once_with('Bengaluru')

    def test_voice_log_live_requests_reach_information_before_chat_model(self):
        from riko import info
        with patch.object(info, '_headlines', return_value='five verified headlines') as news, \
                patch.object(info, '_crypto_market', return_value='verified market') as market, \
                patch.object(llm, '_complete', side_effect=AssertionError('chat model must not answer live data')):
            self.assertEqual(llm._respond('Can you check for the latest tech news and tell me top 5 ones?', {})[0],
                             'five verified headlines')
            news.assert_called_once_with('tech', 5)
            self.assertEqual(llm._respond("Can you check the cryptocurrencies value, how it's going?", {})[0],
                             'verified market')
            market.assert_called_once()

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

    def test_unavailable_provider_tool_returns_spoken_recovery(self):
        import httpx2
        from openai import APIStatusError
        request = httpx2.Request('POST', 'https://example.invalid/chat')
        response = httpx2.Response(400, request=request)
        error = APIStatusError('tool_use_failed: Tool choice is none', response=response, body={})
        with patch.dict(os.environ, {'CEREBRAS_API_KEY': '', 'GEMINI_API_KEY': ''}), \
                patch.object(llm, '_cooldown', {}), patch.object(llm, '_client') as client:
            client.return_value.chat.completions.create.side_effect = error
            answer = llm._complete({'model': 'test', 'fallback_models': []}, [])
            self.assertIn('unavailable tool', answer)

    def test_gemini_text_fallback_prefers_measured_fast_model(self):
        from google import genai
        with patch.object(llm, '_cooldown', {}), \
                patch.object(llm, '_latency', {('gemini', 'slow'): 4.0, ('gemini', 'fast'): 1.0}), \
                patch.object(genai, 'Client') as client:
            client.return_value.models.generate_content.return_value.text = 'Ready'
            answer = llm._gemini_complete({'gemini_text_models': ['slow', 'fast']},
                                           [{'role': 'user', 'content': 'Hi'}])
            self.assertEqual(answer, 'Ready')
            self.assertEqual(client.return_value.models.generate_content.call_args.kwargs['model'], 'fast')
            client.return_value.close.assert_called_once()

    def test_gemini_text_fallback_cools_unavailable_model(self):
        from google import genai
        from google.genai.errors import APIError
        fallback = SimpleNamespace(text='Fallback ready')
        with patch.object(llm, '_cooldown', {}) as cooldown, patch.object(llm, '_latency', {}), \
                patch.object(genai, 'Client') as client:
            create = client.return_value.models.generate_content
            create.side_effect = [APIError(503, {'error': {'message': 'unavailable'}}), fallback, fallback]
            models = ['unavailable', 'fallback']
            self.assertEqual(llm.gemini_generate(models, 'Hi', None).text, 'Fallback ready')
            self.assertGreater(cooldown[('gemini', 'unavailable')], llm.monotonic() + 1700)
            self.assertEqual(llm.gemini_generate(models, 'Again', None).text, 'Fallback ready')
            self.assertEqual([call.kwargs['model'] for call in create.call_args_list],
                             ['unavailable', 'fallback', 'fallback'])

    def test_grounded_research_uses_shared_gemini_fallback(self):
        answer = SimpleNamespace(text='Grounded answer', candidates=[])
        with patch.dict(os.environ, {'GEMINI_API_KEY':'test-only'}), \
                patch.object(llm, 'gemini_generate', return_value=answer) as generate, \
                patch.object(viewer, 'status'):
            result = companion.research('research', 'Riruru',
                                        {'gemini_search_models':['primary','fallback']}, lambda text: text)
        self.assertEqual(result, 'Grounded answer')
        self.assertEqual(generate.call_args.args[0], ['primary','fallback'])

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
                from urllib.parse import urlsplit
                host = urlsplit(link)
                served = ssl.PEM_cert_to_DER_cert(ssl.get_server_certificate((host.hostname, host.port)))
                expected = ':'.join(f'{value:02X}' for value in hashlib.sha256(served).digest())
                self.assertEqual(remote.details()["certificateSha256"], expected)
                self.assertFalse((self.root / ".riruru" / "remote.key").exists())
                self.assertFalse((self.root / ".riruru" / "remote.crt").exists())
            finally:
                remote.stop()
            self.assertFalse((self.root / ".riruru" / "remote-pair.svg").exists())
            self.assertFalse(remote.details()["enabled"])

    def test_remote_v1_commands_require_pairing_and_deduplicate_retries(self):
        from riko import remote
        from urllib.parse import parse_qs, urlsplit
        with patch.object(remote, "ROOT", self.root):
            try:
                link = remote.start(host="127.0.0.1", port=0)
                base = link.split("/?")[0]
                token = parse_qs(urlsplit(link).query)["token"][0]
                ctx = ssl._create_unverified_context()
                payload = json.dumps({"version": 1, "id": "request-001", "type": "chat",
                                      "payload": {"text": "hello riruru"}}).encode()
                request = urllib.request.Request(base + "/api/v1/command", data=payload,
                    headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
                with urllib.request.urlopen(request, context=ctx) as response:
                    self.assertFalse(json.load(response)["duplicate"])
                with urllib.request.urlopen(request, context=ctx) as response:
                    self.assertTrue(json.load(response)["duplicate"])
                conflict = urllib.request.Request(base + "/api/v1/command",
                    data=json.dumps({"version": 1, "id": "request-001", "type": "chat",
                                     "payload": {"text": "different command"}}).encode(),
                    headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
                with self.assertRaises(urllib.error.HTTPError) as reused:
                    urllib.request.urlopen(conflict, context=ctx)
                self.assertEqual(reused.exception.code, 409)
                reused.exception.close()
                self.assertEqual(runtime.take(), "hello riruru")
                self.assertIsNone(runtime.take())
                invalid = urllib.request.Request(base + "/api/v1/command",
                    data=json.dumps({"version": 2, "id": "request-002", "type": "chat",
                                     "payload": {"text": "should not run"}}).encode(),
                    headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
                with self.assertRaises(urllib.error.HTTPError) as incompatible:
                    urllib.request.urlopen(invalid, context=ctx)
                self.assertEqual(incompatible.exception.code, 400)
                incompatible.exception.close()
                self.assertIsNone(runtime.take())
                with self.assertRaises(urllib.error.HTTPError) as caught:
                    urllib.request.urlopen(base + "/api/v1/health", context=ctx)
                self.assertEqual(caught.exception.code, 403)
                caught.exception.close()
            finally:
                remote.stop()

    def test_remote_cookie_commands_require_local_origin_and_json(self):
        from http.cookiejar import CookieJar
        from riko import remote
        with patch.object(remote, "ROOT", self.root):
            try:
                link = remote.start(host="127.0.0.1", port=0)
                base = link.split("/?")[0]
                ctx = ssl._create_unverified_context()
                opener = urllib.request.build_opener(
                    urllib.request.HTTPCookieProcessor(CookieJar()),
                    urllib.request.HTTPSHandler(context=ctx))
                with opener.open(link) as response:
                    self.assertEqual(response.status, 200)
                for headers in ({"Content-Type": "application/json"},
                                {"Content-Type": "application/json", "Origin": "https://evil.example"},
                                {"Content-Type": "text/plain", "Origin": base}):
                    request = urllib.request.Request(base + "/chat", data=b'{"text":"do not run"}',
                                                     headers=headers)
                    with self.assertRaises(urllib.error.HTTPError) as denied:
                        opener.open(request)
                    self.assertEqual(denied.exception.code, 403)
                    denied.exception.close()
                self.assertIsNone(runtime.take())
                request = urllib.request.Request(base + "/chat", data=b'{"text":"local request"}',
                    headers={"Content-Type": "application/json", "Origin": base})
                with opener.open(request) as response:
                    self.assertTrue(json.load(response)["accepted"])
                self.assertEqual(runtime.take(), "local request")
            finally:
                remote.stop()

    def test_remote_pairing_failure_cleans_temporary_files(self):
        from riko import remote
        with patch.object(remote, "ROOT", self.root), patch("qrcode.make", side_effect=RuntimeError("QR failed")):
            with self.assertRaisesRegex(RuntimeError, "QR failed"):
                remote.start(host="127.0.0.1", port=0)
            self.assertFalse(remote.details()["enabled"])
            for name in ("remote.key", "remote.crt", "remote-pair.svg"):
                self.assertFalse((self.root / ".riruru" / name).exists())

    def test_orchid_color_command_reaches_avatar_controller(self):
        with patch.object(runtime, "avatar") as avatar:
            result=companion.reply("change your eyes to emerald green", {}, lambda text:text)
            self.assertIn("color", result)
            avatar.assert_called_once_with("color", slot="eyes", value="#24936e")

    def test_main_lite_launch_opens_the_connected_orchid_studio(self):
        import main as entry
        from riko import asr, tts
        with patch("sys.argv", ["main.py", "--lite"]), patch.object(entry.Thread, "start"), \
                patch.object(entry.runtime, "load", return_value={}), patch.object(entry.runtime, "apply_devices"), \
                patch.object(entry.plugins, "discover"), patch.object(entry.llm, "check"), \
                patch.object(asr, "check"), patch.object(asr, "wait_for_wake_word", side_effect=EOFError), \
                patch.object(tts, "check"), patch.object(viewer, "start") as start, \
                patch.object(entry.webbrowser, "open") as open_browser:
            start.return_value = 'testtoken'
            entry.main()
            self.assertEqual(start.call_args.args[0]["vrm_model"], "client/models/riruru-composite.vrm")
            self.assertEqual(open_browser.call_args.args[0], "http://127.0.0.1:8080/?lite=1&session=testtoken")
            self.assertEqual(runtime.snapshot()["mode"], "voice")

    def test_main_uses_configured_avatar_instead_of_forcing_composite_preview(self):
        import main as entry
        from riko import asr, tts
        cfg = entry.load_config()
        cfg['lite_vrm_model'] = 'client/models/riko.vrm'
        with patch("sys.argv", ["main.py", "--lite"]), patch.object(entry.Thread, "start"), \
                patch.object(entry, "load_config", return_value=cfg), \
                patch.object(entry.runtime, "load", return_value={}), patch.object(entry.runtime, "apply_devices"), \
                patch.object(entry.plugins, "discover"), patch.object(entry.llm, "check"), \
                patch.object(asr, "check"), patch.object(asr, "wait_for_wake_word", side_effect=EOFError), \
                patch.object(tts, "check"), patch.object(viewer, "start") as start, \
                patch.object(entry.webbrowser, "open") as open_browser:
            entry.main()
        self.assertEqual(start.call_args.args[0]['vrm_model'], 'client/models/riko.vrm')
        self.assertNotIn('preview=', open_browser.call_args.args[0])

    def test_main_voice_error_restores_ready_status(self):
        import main as entry
        from riko import asr, tts
        with patch('sys.argv', ['main.py', '--lite']), patch.object(entry.Thread, 'start'), \
                patch.object(entry.runtime, 'load', return_value={}), patch.object(entry.runtime, 'apply_devices'), \
                patch.object(entry.llm, 'check'), patch.object(asr, 'check'), \
                patch.object(asr, 'wait_for_wake_word', side_effect=[None, EOFError]), \
                patch.object(asr, 'record_follow_up', return_value=b'audio'), \
                patch.object(asr, 'transcribe', side_effect=RuntimeError('transcription failed')), \
                patch.object(tts, 'check'), patch.object(viewer, 'start'), \
                patch.object(viewer, 'status') as status, patch.object(entry.webbrowser, 'open'):
            entry.main()
        status.assert_any_call('Request failed; ready to retry')

    def test_repeated_input_errors_pause_and_viewer_can_resume_microphone(self):
        import main as entry
        from riko import asr, tts
        stop = threading.Event()
        statuses = []

        def observe_status(value, *args):
            statuses.append(value)
            if statuses.count('Microphone paused: repeated input errors') >= 2:
                stop.set()

        runtime.muted.clear()
        try:
            with patch('sys.argv', ['main.py', '--lite']), patch.object(entry, 'Event', return_value=stop), \
                    patch.object(entry.Thread, 'start'), patch.object(entry.runtime, 'load', return_value={}), \
                    patch.object(entry.runtime, 'apply_devices'), patch.object(entry.llm, 'check'), \
                    patch.object(asr, 'check'), patch.object(asr, 'wait_for_wake_word', return_value=None), \
                    patch.object(asr, 'record_follow_up', return_value=b'audio'), \
                    patch.object(asr, 'transcribe', side_effect=RuntimeError('device failed')) as transcribe, \
                    patch.object(tts, 'check'), patch.object(viewer, 'start'), \
                    patch.object(viewer, 'status', side_effect=observe_status), \
                    patch.object(entry.webbrowser, 'open'):
                entry.main()
            self.assertEqual(transcribe.call_count, 2)
            self.assertTrue(runtime.muted.is_set())
            self.assertGreaterEqual(statuses.count('Microphone paused: repeated input errors'), 2)

            server = ThreadingHTTPServer(('127.0.0.1', 0),
                                         partial(viewer._Handler, directory=str(viewer.ROOT / 'client')))
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                base = f'http://127.0.0.1:{server.server_port}'
                request = urllib.request.Request(base + '/api/microphone', data=b'{"muted":false}',
                    headers={'Origin': base, 'Content-Type': 'application/json'}, method='POST')
                with urllib.request.urlopen(request, timeout=3) as response:
                    self.assertEqual(json.load(response), {'muted': False})
                self.assertFalse(runtime.muted.is_set())
            finally:
                server.shutdown()
                server.server_close()
                worker.join(timeout=3)
        finally:
            runtime.muted.clear()

    def test_local_only_composite_has_bundled_startup_fallback(self):
        from riko import config
        fallback = self.root / 'client/models/riruru-studio.vrm'
        fallback.parent.mkdir(parents=True)
        fallback.write_bytes(b'vrm')
        with patch.object(config, 'ROOT', self.root):
            self.assertEqual(config.available_avatar('client/models/riruru-composite.vrm'),
                             'client/models/riruru-studio.vrm')
            self.assertEqual(config.available_avatar('client/models/missing.vrm'),
                             'client/models/missing.vrm')

    def test_studio_opens_configured_avatar_automatically(self):
        from unittest.mock import MagicMock
        server = MagicMock()
        server.session_token = 'testtoken'
        server.serve_forever.side_effect = KeyboardInterrupt
        with patch.object(viewer, '_server', return_value=server) as make_server, \
                patch('riko.config.load_config', return_value={'vrm_model':'client/models/riruru-composite.vrm'}), \
                patch.object(runtime, 'load', return_value={}), patch.object(runtime, 'configure'), \
                patch('webbrowser.open') as open_browser:
            viewer.serve_studio()
        make_server.assert_called_once_with('client/models/riruru-composite.vrm')
        open_browser.assert_called_once_with('http://127.0.0.1:8080/?lite=1&session=testtoken')

    def test_studio_no_browser_serves_without_launching_browser(self):
        from unittest.mock import MagicMock
        server = MagicMock()
        server.serve_forever.side_effect = KeyboardInterrupt
        with patch.object(viewer, '_server', return_value=server), \
                patch('riko.config.load_config', return_value={'vrm_model': 'client/models/riruru-composite.vrm'}), \
                patch.object(runtime, 'load', return_value={}), patch.object(runtime, 'configure'), \
                patch('webbrowser.open') as open_browser:
            viewer.serve_studio(open_browser=False)
        open_browser.assert_not_called()
        server.serve_forever.assert_called_once()

    def test_desktop_close_exits_voice_loop(self):
        import main as entry
        from riko import asr, tts
        def close_window(child, stop, pending, interrupt):
            stop.set()
            pending.set()
            interrupt.set()
        with patch("sys.argv", ["main.py", "--lite", "--desktop"]), \
                patch.object(entry.Thread, "start"), patch.object(entry.runtime, "load", return_value={}), \
                patch.object(entry.runtime, "apply_devices"), patch.object(entry.plugins, "discover"), \
                patch.object(entry.llm, "check"), patch.object(asr, "check"), patch.object(tts, "check"), \
                patch.object(viewer, "start"), patch.object(entry.subprocess, "Popen") as launch, \
                patch("riko.window.stop_when_closed", side_effect=close_window) as watch:
            entry.main()
        self.assertTrue(launch.called)
        self.assertTrue(watch.called)

    def test_desktop_close_interrupts_wake_wait_before_followup(self):
        import main as entry
        from threading import Event
        from riko import asr, tts
        closed = Event()
        child = Mock()
        child.wait.side_effect = lambda: closed.wait(2)
        def waiting(stop=None):
            closed.set()
            self.assertTrue(stop.wait(2))
            return None
        with patch("sys.argv", ["main.py", "--lite", "--desktop"]), \
                patch.object(entry.runtime, "load", return_value={}), \
                patch.object(entry.runtime, "apply_devices"), patch.object(entry.plugins, "discover"), \
                patch.object(entry.llm, "check"), patch.object(asr, "check"), patch.object(tts, "check"), \
                patch.object(asr, "wait_for_wake_word", side_effect=waiting), \
                patch.object(asr, "record_follow_up") as followup, \
                patch.object(entry.memory, "notify_loop"), patch.object(entry.companion, "monitor_loop"), \
                patch.object(viewer, "start"), patch.object(entry.subprocess, "Popen", return_value=child):
            entry.main()
        followup.assert_not_called()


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

    def test_avatar_route_streams_configured_model(self):
        payload = b"VRM" + bytes(range(256)) * 8192
        with tempfile.TemporaryDirectory() as directory:
            model = Path(directory) / "avatar.vrm"
            model.write_bytes(payload)
            with patch.object(viewer, "_avatar", model):
                with urllib.request.urlopen(self.base + "/avatar.vrm") as response:
                    self.assertEqual(int(response.headers["Content-Length"]), len(payload))
                    self.assertEqual(response.read(), payload)

    def test_api_reads_reject_declared_foreign_origin(self):
        foreign = urllib.request.Request(
            self.base + '/api/state', headers={'Origin': 'https://example.com'})
        with self.assertRaises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(foreign)
        self.assertEqual(caught.exception.code, 403)
        caught.exception.close()
        local = urllib.request.Request(self.base + '/api/state', headers={'Origin': self.base})
        with urllib.request.urlopen(local) as response:
            self.assertEqual(response.status, 200)
            self.assertIn('mode', json.load(response))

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
