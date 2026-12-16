"""Offline AI routes must stay local even when cloud credentials exist."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from riko import asr, companion, llm, offline_ai, runtime, tts, voice_library


class OfflineAITests(unittest.TestCase):
    def test_configure_forces_local_services(self):
        cfg = {'ollama_model': 'small:latest', 'llm_provider': 'groq',
               'asr': 'groq', 'tts': 'edge', 'grounded_search': True}
        offline_ai.configure(cfg)
        self.assertEqual((cfg['llm_provider'], cfg['asr'], cfg['tts']),
                         ('ollama', 'local', 'windows'))
        self.assertFalse(cfg['grounded_search'])
        self.assertTrue(cfg['offline_ai'])

    def test_configure_rejects_incompatible_choices(self):
        for choices in ({'asr': 'groq'}, {'tts': 'edge'}, {'live': True}):
            with self.subTest(choices=choices), self.assertRaises(ValueError):
                offline_ai.configure({'ollama_model': 'small:latest'}, **choices)
        with self.assertRaisesRegex(ValueError, 'ollama_model'):
            offline_ai.configure({})

    @patch('requests.Session')
    def test_model_preflight(self, session_type):
        session = session_type.return_value.__enter__.return_value
        response = session.get.return_value
        response.json.return_value = {'models': [{'name': 'small:latest'}]}
        offline_ai.check_model({'ollama_model': 'small:latest'})
        self.assertFalse(session.trust_env)
        with self.assertRaisesRegex(ValueError, 'ollama pull'):
            offline_ai.check_model({'ollama_model': 'missing:latest'})
        import requests
        session.get.side_effect = requests.ConnectionError('unavailable')
        with self.assertRaisesRegex(ValueError, 'Ollama is unavailable'):
            offline_ai.check_model({'ollama_model': 'small:latest'})

    def test_provider_boundaries_reject_cloud_calls(self):
        with patch.object(llm, '_client') as client, self.assertRaisesRegex(ValueError, 'cloud chat'):
            llm._complete({'offline_ai': True, 'llm_provider': 'groq'}, [])
        client.assert_not_called()
        with patch.object(asr, '_groq_client') as client, self.assertRaisesRegex(ValueError, 'cloud transcription'):
            asr.transcribe(b'', {'offline_ai': True, 'asr': 'groq'})
        client.assert_not_called()
        with self.assertRaisesRegex(ValueError, 'cloud voice'):
            tts.synthesize('hello', {'offline_ai': True, 'tts': 'edge'})

    def test_runtime_cannot_switch_to_cloud_voice(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(runtime, 'SETTINGS', Path(folder) / 'settings.json'):
            runtime.configure({'offline_ai': True, 'tts': 'windows'})
            try:
                with self.assertRaisesRegex(ValueError, 'Offline AI mode'):
                    runtime.settings({'tts': 'edge'})
                self.assertEqual(runtime.snapshot()['voice'], 'windows')
                self.assertFalse(runtime.SETTINGS.exists())
            finally:
                runtime.configure({})

    def test_edge_preview_is_blocked(self):
        with patch.object(voice_library, 'list_edge_voices') as cloud:
            with self.assertRaisesRegex(ValueError, 'cloud voice previews'):
                voice_library.preview({'provider': 'edge', 'text': 'hello'},
                                      {'offlineAI': True, 'settings': {}})
            cloud.assert_not_called()

    def test_explicit_web_search_does_not_use_gemini_grounding(self):
        with patch.dict('os.environ', {'GEMINI_API_KEY': 'test-key'}):
            with patch('riko.web._search', return_value=[]), patch('riko.viewer.status'):
                with patch.object(llm, 'gemini_generate') as cloud:
                    companion.research('search', 'example', {'offline_ai': True}, lambda text: text)
                cloud.assert_not_called()


if __name__ == '__main__':
    unittest.main()
