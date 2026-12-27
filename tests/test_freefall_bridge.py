"""Freefall handoff is explicit, bounded, and never invokes a shell."""
import unittest
from unittest.mock import Mock, patch

from riko import freefall_bridge, llm, runtime


class FreefallBridgeTests(unittest.TestCase):
    def test_unrelated_chat_does_not_start_client(self):
        self.assertIsNone(freefall_bridge.reply('open the browser'))

    def test_missing_client_is_explained(self):
        with patch.object(freefall_bridge.sys, 'platform', 'win32'), \
             patch.object(freefall_bridge, 'executable', return_value=None), \
             patch.object(freefall_bridge, 'python_cli', return_value=None):
            self.assertIn('required', freefall_bridge.reply('freefall dry run: find a button'))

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
        self.assertEqual(launch.call_args.args[0],
                         [r'C:\Freefall\freefall-windows.exe', '--mode', 'background',
                          '--private', 'notepad', '--text', 'type "hello there"'])
        self.assertIn('env', launch.call_args.kwargs)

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

    def test_source_python_supports_unscoped_dry_run_only(self):
        child = Mock()
        child.poll.return_value = 0
        child.returncode = 0
        with patch.object(freefall_bridge.sys, 'platform', 'win32'), \
             patch.object(freefall_bridge, 'executable', return_value=None), \
             patch.object(freefall_bridge, 'python_cli', return_value=r'C:\Freefall\python.exe'), \
             patch.object(freefall_bridge.subprocess, 'Popen', return_value=child) as launch:
            self.assertIn('finished', freefall_bridge.reply('freefall dry run: find Save'))
            self.assertIn('required', freefall_bridge.reply('freefall control in notepad: type hello'))
            self.assertIn('required', freefall_bridge.reply('freefall dry run in notepad: find Save'))
        launch.assert_called_once()
        self.assertEqual(launch.call_args.args[0],
                         [r'C:\Freefall\python.exe', '-m', 'freefall', 'run', '--dry-run', '--text', 'find Save'])

    def test_companion_keys_are_not_inherited(self):
        with patch.dict(freefall_bridge.os.environ, {'OPENAI_API_KEY':'riruru-groq-key',
                 'GROQ_API_KEY':'riruru-asr-key', 'RIRURU_FREEFALL_PROVIDER':'fake:demo'}, clear=True):
            env = freefall_bridge._environment()
        self.assertNotIn('OPENAI_API_KEY', env)
        self.assertNotIn('GROQ_API_KEY', env)
        self.assertEqual(env['FREEFALL_PROVIDER'], 'fake:demo')

    def test_source_live_requires_freefall_terminal_confirmation(self):
        child = Mock()
        child.poll.return_value = 2
        child.returncode = 2
        with patch.object(freefall_bridge.sys, 'platform', 'win32'), \
             patch.object(freefall_bridge, 'executable', return_value=None), \
             patch.object(freefall_bridge, 'python_cli', return_value=r'C:\Freefall\python.exe'), \
             patch.object(freefall_bridge.subprocess, 'Popen', return_value=child) as launch:
            self.assertIn('code 2', freefall_bridge.reply('freefall live: open Calculator'))
        args = launch.call_args.args[0]
        self.assertIn('--live', args)
        self.assertNotIn('--yes-live', args)


if __name__ == '__main__':
    unittest.main()
