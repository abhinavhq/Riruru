"""Behavior coordination, uncertain interpretation and privacy regressions."""
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from riko import behavior, runtime


class BehaviorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.patches = [patch.object(behavior, 'STATE', Path(self.temp.name)/'state.json'),
                        patch.object(runtime, 'SETTINGS', Path(self.temp.name)/'settings.json')]
        for p in self.patches:
            p.start()
        behavior.configure()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.temp.cleanup()

    def test_mixed_explicit_emotions_have_evidence_and_confidence(self):
        found = behavior.recognize("I'm excited but also nervous about tomorrow.")
        self.assertEqual({c['name'] for c in found['emotions']}, {'excitement','nervousness'})
        self.assertTrue(all(0 < c['confidence'] < 1 and c['evidence'] for c in found['emotions']))

    def test_uncertain_cues_do_not_drive_character_and_distress_is_not_affection(self):
        behavior.observe('She is sad', {})
        self.assertEqual(behavior.react('neutral', {}), 'neutral')
        behavior.observe("I'm sad", {})
        self.assertEqual(behavior.react('neutral', {}), 'worry')
        behavior.observe("I'm frustrated", {})
        self.assertEqual(behavior.react('neutral', {}), 'calm')

    def test_negation_third_person_and_sarcasm_are_not_certain(self):
        self.assertFalse(behavior.recognize("I'm not happy")['emotions'])
        self.assertTrue(behavior.recognize('She is sad')['uncertain'])
        self.assertTrue(behavior.recognize("I'm happy, yeah right /s")['uncertain'])

    def test_required_cue_examples(self):
        for text, name in [("I'm happy", 'happiness'),("I feel sad", 'sadness'),
                           ("I'm frustrated", 'frustration'),("I'm excited", 'excitement'),
                           ("I'm not sure", 'uncertainty')]:
            self.assertIn(name, [e['name'] for e in behavior.recognize(text)['emotions']])

    def test_mood_persists_and_decays_without_storing_text(self):
        behavior.observe("I'm excited", {})
        behavior.react('joy', {})
        before = behavior.snapshot()['mood']['joy']
        with patch('riko.behavior.time.time', return_value=behavior._last+90):
            self.assertLess(behavior.snapshot()['mood']['joy'], before*.4)
        stored = behavior.STATE.read_text()
        self.assertNotIn('excited', stored)
        self.assertEqual(json.loads(stored)['memories'], [])
        behavior.configure()
        self.assertGreater(behavior.snapshot()['mood']['joy'], 0)

    def test_memory_is_opt_in_expiring_and_deletable(self):
        cfg = {'behavior': {'emotional_memory': True}}
        behavior.observe("I'm sad", cfg)
        behavior.react('affection', cfg)
        self.assertEqual(behavior.snapshot(cfg)['memories'][0]['kind'], 'inference')
        behavior.correct_memory(0, 'relief')
        self.assertEqual(behavior.snapshot(cfg)['memories'][0]['kind'], 'user-corrected')
        with patch('riko.behavior.time.time', return_value=behavior._last+86401):
            self.assertEqual(behavior.snapshot(cfg)['memories'], [])
        behavior.clear_memory()
        self.assertEqual(behavior.snapshot(cfg)['memories'], [])

    def test_model_instructions_are_validated_and_never_spoken(self):
        text, emotion, data = behavior.split('[behavior: {"emotion":"joy","intensity":99,"gesture":"delete files","gaze":"user"}] Hello!')
        self.assertEqual((text, emotion, data['gesture']), ('Hello!', 'joy', 'none'))
        self.assertLessEqual(data['intensity'], .85)
        self.assertEqual(behavior.split('[behavior: {broken}] Hello!')[0], 'Hello!')
        self.assertEqual(behavior.split('[emotion: joy] Hello!')[:2], ('Hello!', 'joy'))

    def test_personality_settings_persist_and_influence_prompt(self):
        runtime.configure({})
        runtime.settings({'behavior': {'traits': {'playfulness': .05, 'seriousness': 1}}})
        saved = runtime.load()
        self.assertEqual(saved['behavior']['traits']['seriousness'], 1)
        self.assertIn('"playfulness": 0.05', behavior.prompt(saved))

    def test_settings_reject_nonfinite_unknown_and_wrong_types(self):
        for value in [{'intensity': float('nan')},{'traits': {'bogus': .5}},{'traits': []},
                      {'acoustic': 1},{'jaw': 5},{'quiet_start': -1}]:
            with self.assertRaises(ValueError):
                behavior.options(value)

    def test_acoustic_privacy_and_voice_identity(self):
        import numpy as np
        import soundfile as sf
        wav = io.BytesIO()
        sf.write(wav, np.zeros(16000), 16000, format='WAV')
        cfg = {'behavior': {'acoustic': True}}
        behavior.analyze_audio(wav.getvalue(), cfg)
        self.assertEqual(behavior.snapshot(cfg)['acoustic']['pause_fraction'], 1)
        behavior.analyze_audio(b'invalid, ignored when disabled', {})
        self.assertIsNone(behavior.snapshot()['acoustic'])
        self.assertEqual(behavior.delivery('joy', {'behavior': {'voice': 0}}), (0,0))
        self.assertEqual(behavior.delivery('joy', {'voice_adapt': False}), (0,0))

    def test_quiet_hours_and_dnd_gate_proactivity(self):
        self.assertFalse(behavior.proactive_allowed({}, 23))
        self.assertTrue(behavior.proactive_allowed({}, 12))
        self.assertFalse(behavior.proactive_allowed({'behavior': {'dnd': True}}, 12))
        self.assertFalse(behavior.proactive_allowed({'behavior': {'traits': {'proactivity': 0}}}, 12))


if __name__ == '__main__':
    unittest.main()
