import unittest
from unittest.mock import patch
from riko import runtime, voice_library


class VoiceLibraryTests(unittest.TestCase):
    def test_preview_uses_selected_voice_without_saving_settings(self):
        with patch.object(voice_library, 'list_windows_voices', return_value=[{'name': 'Zira', 'language': 'en-US'}]), \
             patch('riko.tts.synthesize', return_value=b'wave') as synth, \
             patch.object(runtime, 'settings') as save:
            audio, kind = voice_library.preview({'text': 'Hello', 'voice': 'Zira', 'rate': 1, 'pitch': 2}, {})
        self.assertEqual((audio, kind), (b'wave', 'audio/wav'))
        self.assertEqual(synth.call_args.args[1]['windows_voice'], 'Zira')
        save.assert_not_called()

    def test_unknown_voice_is_rejected(self):
        with patch.object(voice_library, 'list_windows_voices', return_value=[]):
            with self.assertRaises(ValueError):
                voice_library.preview({'text': 'Hello', 'voice': 'unknown'}, {})

    def test_cartesia_failure_does_not_switch_speaker(self):
        from riko import tts
        import requests
        with patch('riko.tts.requests.post', side_effect=requests.ConnectionError), \
             patch('riko.tts._windows') as fallback:
            with self.assertRaises(RuntimeError):
                tts.synthesize('Hello', {'tts': 'cartesia'})
        fallback.assert_not_called()

    def test_concurrent_profile_saves_are_not_lost(self):
        import tempfile
        from pathlib import Path
        from concurrent.futures import ThreadPoolExecutor
        from riko import voice_profiles
        with tempfile.TemporaryDirectory() as folder, patch.object(runtime, 'SETTINGS', Path(folder)/'settings.json'):
            with ThreadPoolExecutor(max_workers=4) as pool:
                list(pool.map(lambda i:voice_profiles.save(str(i),{'tts':'windows'}),range(12)))
            self.assertEqual(len(voice_profiles.read()),12)

    def test_blank_speech_does_not_schedule_synthesis(self):
        from threading import Event
        from riko import tts
        with patch.object(tts,'speak') as speak:
            tts.play_sentences('  ',{},'neutral',Event(),lambda *args:None)
        speak.assert_not_called()

    def test_profile_save_select_and_delete(self):
        import tempfile
        from pathlib import Path
        from riko import voice_profiles
        with tempfile.TemporaryDirectory() as folder, patch.object(runtime, 'SETTINGS', Path(folder) / 'settings.json'):
            entry = voice_profiles.save('Calm', {'tts': 'windows', 'windows_voice': 'Zira', 'voice_rate': 1})
            self.assertEqual(voice_profiles.read(), [entry])
            self.assertEqual(voice_profiles.select(entry['id']), entry)
            self.assertEqual(runtime.load()['windows_voice'], 'Zira')
            voice_profiles.delete(entry['id'])
            self.assertEqual(voice_profiles.read(), [])
            with self.assertRaises(ValueError):
                voice_profiles.select(entry['id'])

    def test_kokoro_preview_uses_selected_real_voice_id(self):
        with patch('riko.voice_kokoro.voices', return_value=['af_heart']), \
             patch('riko.tts.synthesize', return_value=b'wave') as synth:
            audio, kind = voice_library.preview({'text': 'Hello', 'provider': 'kokoro', 'voice': 'af_heart'}, {})
        self.assertEqual((audio, kind), (b'wave', 'audio/wav'))
        self.assertEqual(synth.call_args.args[1]['kokoro_voice'], 'af_heart')


if __name__ == '__main__':
    unittest.main()
