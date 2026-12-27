"""Explicit chat provider selection cannot be overridden by spare API keys."""

import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from riko import llm


class ProviderRoutingTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {'CEREBRAS_API_KEY': 'test-only',
                                           'GEMINI_API_KEY': 'test-only',
                                           'OPENAI_API_KEY': 'test-only'})
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_explicit_provider_does_not_spend_other_provider_key(self):
        ready = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content='ready'))])
        with patch.object(llm, '_client') as groq, patch.object(llm, '_openai') as openai, \
                patch.object(llm, '_cerebras') as cerebras, patch.object(llm, '_latency', {}), \
                patch.object(llm, '_cooldown', {}):
            for client in (groq, openai, cerebras):
                client.return_value.chat.completions.create.return_value = ready
            base = {'model': 'primary', 'fallback_models': ['backup'], 'cerebras_model': 'cerebras-primary'}
            for selected, expected in [('groq', groq), ('openai', openai), ('cerebras', cerebras)]:
                with self.subTest(provider=selected):
                    for client in (groq, openai, cerebras):
                        client.reset_mock()
                    self.assertEqual(llm._complete({**base, 'llm_provider': selected}, []), 'ready')
                    expected.assert_called_once()
                    for client in (groq, openai, cerebras):
                        if client is not expected:
                            client.assert_not_called()
            self.assertEqual(cerebras.return_value.chat.completions.create.call_args.kwargs['model'],
                             'cerebras-primary')

    def test_explicit_groq_never_silently_switches_to_gemini(self):
        with patch.dict(os.environ, {'OPENAI_API_KEY': '', 'CEREBRAS_API_KEY': '',
                                     'GEMINI_API_KEY': 'test-only'}), \
                patch.object(llm, '_gemini_complete') as gemini, patch.object(llm, '_client') as groq:
            groq.return_value.chat.completions.create.return_value = SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content='groq'))])
            self.assertEqual(llm._complete({'llm_provider': 'groq', 'model': 'one'}, []), 'groq')
            gemini.assert_not_called()
            with self.assertRaises(SystemExit):
                llm.check({'llm_provider': 'groq', 'model': 'one'})

    def test_automatic_selection_remains_available_and_invalid_provider_fails(self):
        cfg = {'model': 'groq-one', 'fallback_models': ['groq-two']}
        self.assertEqual(llm._provider_candidates(cfg)[0], ('cerebras', 'gpt-oss-120b'))
        self.assertEqual(llm._provider_candidates({**cfg, 'llm_provider': 'openai'}),
                         [('openai', 'groq-one'), ('openai', 'groq-two')])
        with self.assertRaises(ValueError):
            llm._provider_candidates({**cfg, 'llm_provider': 'unknown'})

    def test_explicit_gemini_and_cerebras_startup_require_their_own_keys(self):
        with patch.object(llm, '_gemini_complete', return_value='gemini') as gemini:
            self.assertEqual(llm._complete({'llm_provider': 'gemini'}, []), 'gemini')
            gemini.assert_called_once()
        with patch.dict(os.environ, {'GEMINI_API_KEY': '', 'CEREBRAS_API_KEY': ''}):
            for provider in ('gemini', 'cerebras'):
                with self.subTest(provider=provider), self.assertRaises(SystemExit):
                    llm.check({'llm_provider': provider, 'model': 'unused'})


if __name__ == '__main__':
    unittest.main()
