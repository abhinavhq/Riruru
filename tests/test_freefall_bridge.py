"""Freefall handoff is explicit, bounded, and never invokes a shell."""
import unittest
from unittest.mock import Mock, patch

from riko import freefall_bridge, llm, runtime


class FreefallBridgeTests(unittest.TestCase):
    def test_unrelated_chat_does_not_start_client(self):
        self.assertIsNone(freefall_bridge.reply('open the browser'))

    def test_missing_client_is_explained(self):
        with patch.object(freefall_bridge.sys, 'platform', 'win32'), \
             patch.object(freefall_bridge, 'executable', return_value=None):
            self.assertIn('not installed', freefall_bridge.reply('freefall dry run: find a button'))

    def test_control_requires_private_app(self):
        self.assertIn('Name one target app', freefall_bridge.reply('freefall control: type hello'))

    def test_explicit_task_passes_as_one_argument_and_reports_exit(self):
        child = Mock()
        child.poll.return_value = 0
        child.returncode = 0
        with patch.object(freefall_bridge.sys, 'platform', 'win32'), \
             patch.object(freefall_bridge, 'executable', return_value=r'C:\Freefall\freefall-windows.exe'), \
             patch.object(freefall_bridge.subprocess, 'Popen', return_value=child) as launch:
            answer = freefall_bridge.reply('freefall control in notepad: type "hello there"')
        self.assertIn('finished', answer)
        launch.assert_called_once_with([r'C:\Freefall\freefall-windows.exe', '--mode', 'background',
                                        '--private', 'notepad', '--text', 'type "hello there"'])

    def test_dry_run_stays_dry_run_and_routes_before_model(self):
        child = Mock()
        child.poll.return_value = 0
        child.returncode = 0
        with patch.object(freefall_bridge.sys, 'platform', 'win32'), \
             patch.object(freefall_bridge, 'executable', return_value=r'C:\Freefall\freefall-windows.exe'), \
             patch.object(freefall_bridge.subprocess, 'Popen', return_value=child) as launch, \
             patch.object(llm, '_complete', side_effect=AssertionError('model called')):
            answer, _ = llm._respond('freefall dry run: scroll down', {})
        self.assertIn('finished', answer)
        self.assertIn('dry-run', launch.call_args.args[0])

    def test_interrupt_stops_client(self):
        child = Mock()
        child.poll.return_value = None
        runtime.interrupt.set()
        try:
            with patch.object(freefall_bridge.sys, 'platform', 'win32'), \
                 patch.object(freefall_bridge, 'executable', return_value=r'C:\Freefall\freefall-windows.exe'), \
                 patch.object(freefall_bridge.subprocess, 'Popen', return_value=child):
                self.assertIn('stopped', freefall_bridge.reply('freefall guide in notepad: find Save'))
            child.terminate.assert_called_once()
        finally:
            runtime.interrupt.clear()


if __name__ == '__main__':
    unittest.main()
