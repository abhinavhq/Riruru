"""Time questions must use the OS instant instead of a generated chat answer."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime, timezone
from unittest.mock import patch

from riko import clock, llm, memory


class ClockTests(unittest.TestCase):
    def setUp(self):
        self.folder = TemporaryDirectory()
        self.saved = patch.object(memory, "DATABASE", Path(self.folder.name) / "memory.sqlite")
        self.saved.start()

    def tearDown(self):
        self.saved.stop()
        self.folder.cleanup()

    def test_spoken_variants_use_local_clock_and_skip_chat(self):
        instant = datetime(2026, 12, 3, 12, 5, tzinfo=timezone.utc)
        with patch.object(clock, "datetime") as source, patch.object(llm.memory, "reply", return_value=None), \
                patch.object(llm, "_complete") as chat:
            source.now.return_value = instant
            for question in ["What's the time?", "What time is it?", "Tell me the time",
                             "Current time", "What is the local time now?"]:
                with self.subTest(question=question):
                    answer, _ = llm.respond(question, {})
                    self.assertIn(instant.astimezone().strftime("%I:%M %p"), answer)
                    self.assertIn("locally", answer)
            chat.assert_not_called()

    def test_bangalore_phrasing_uses_india_timezone_offline(self):
        with patch.object(clock, "datetime") as source, patch.object(clock, "_zone", wraps=clock._zone):
            source.now.return_value = datetime(2026, 12, 3, 20, 45, tzinfo=timezone.utc)
            for question in ["What's the timing? Bangalore.", "What's the time in Bangalore?",
                             "Time in Bengaluru", "Bangalore time", "Tell me time for Bangalore"]:
                with self.subTest(question=question):
                    answer = clock.reply(question)
                    self.assertIn("02:15 AM", answer)
                    self.assertIn("04 December 2026", answer)
                    self.assertIn("UTC+05:30", answer)

    def test_dst_is_calculated_for_the_current_date(self):
        for month, hour, offset in [(1, "07:00 AM", "-05:00"), (7, "08:00 AM", "-04:00")]:
            with self.subTest(month=month), patch.object(clock, "datetime") as source:
                source.now.return_value = datetime(2026, month, 10, 12, tzinfo=timezone.utc)
                answer = clock.reply("What time is it in New York?")
                self.assertIn(hour, answer)
                self.assertIn("UTC" + offset, answer)

    def test_unknown_timezone_does_not_fall_through_to_chat(self):
        with patch.object(clock, "_zone", return_value=None), patch.object(llm.memory, "reply", return_value=None), \
                patch.object(llm, "_complete") as chat:
            answer, _ = llm.respond("What's the time in Unknown City?", {})
            self.assertIn("couldn't identify the timezone", answer)
            chat.assert_not_called()

    def test_time_related_commands_keep_their_existing_routes(self):
        for question in ["Set a timer for 5 minutes", "Travel time from Mumbai to Pune",
                         "Tell me about time travel", "Open Task Manager"]:
            self.assertIsNone(clock.reply(question))
