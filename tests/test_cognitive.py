"""Cognitive protocol, memory approval, identity and bounded development tests."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from riko import behavior,cognitive,llm,memory,runtime


def packet(speech='That sounds like a satisfying step forward.'):
    return dict(speech=speech,intent='conversation',user_emotion=dict(primary='pride',secondary=None,confidence=.7),
      riruru_state=dict(emotion='joy',intensity=.5,mood='cheerful'),voice=dict(style='happy',energy=.6,speed=1.02),
      animation=dict(expression='happy',expression_weight=.4,gesture='nod',gaze='user'),memory_references=[],memory_candidates=[],action=None)


class CognitiveTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.patches=[patch.object(memory,'DATABASE',self.root/'memory.sqlite'),patch.object(runtime,'SETTINGS',self.root/'settings.json'),patch.object(behavior,'STATE',self.root/'behavior.json')]
        for p in self.patches:p.start()
        runtime.configure({})
    def tearDown(self):
        for p in reversed(self.patches):p.stop()
        self.temp.cleanup()

    def test_strict_envelope_and_nonexecuting_actions(self):
        text,emotion,instruction=cognitive.parse(json.dumps(packet()))
        self.assertEqual((text,emotion),(packet()['speech'],'joy'))
        self.assertEqual(instruction['face'],{'happy':.4})
        for change in [{'action':{'command':'delete all'}},{'unknown':True},{'voice':{'style':'clone','energy':9,'speed':2}}]:
            bad={**packet(),**change}
            result=cognitive.parse(json.dumps(bad))
            self.assertEqual(result[1],'confusion');self.assertFalse(result[0].startswith('{'))

    def test_array_envelope_never_reads_protocol_aloud(self):
        wrapped=[{'emotion':'curiosity','intensity':.4,'gesture':'none','gaze':'user'}, packet('Please try the Users tab.')]
        speech,emotion,_=cognitive.parse(json.dumps(wrapped))
        self.assertEqual((speech,emotion),('Please try the Users tab.','joy'))
        for malformed in ([{'speech':'unvalidated'}], [packet(),packet()]):
            speech,emotion,_=cognitive.parse(json.dumps(malformed))
            self.assertEqual(emotion,'confusion')
            self.assertFalse(speech.startswith('['))

    def test_mixed_dimensions_alternatives_and_ambiguity(self):
        for message in ["I'm happy but exhausted","I'm proud but insecure","I'm frustrated but hopeful"]:
            found=behavior.recognize(message)
            self.assertGreaterEqual(len(found['emotions']),2)
            self.assertIn('valence',found['dimensions']);self.assertIn('uncertainty',found['dimensions'])
            self.assertTrue(found['alternatives'])
        self.assertTrue(cognitive.context("I'm fine")['ambiguous'])
        self.assertTrue(cognitive.context('Yeah right, amazing /s')['sarcasm_possible'])

    def test_realistic_contexts(self):
        cases={'I just want to vent, no advice please':'listen','Please leave me alone':'space',
               'Help me debug this code':'help','I finished my project':'celebrate','Tell me a joke':'play',
               'What anime do you enjoy?':'conversation'}
        for text,intent in cases.items():self.assertEqual(cognitive.context(text)['intent'],intent)

    def test_memories_require_approval_and_resolve_subject_conflicts(self):
        data={'category':'semantic','subject':'favorite game','content':'I prefer exploration games','importance':.7}
        identifier=cognitive.save_memory(data)
        self.assertEqual(cognitive.save_memory(data),identifier)
        with self.assertRaises(ValueError):cognitive.save_memory({**data,'content':'I prefer racing games'})
        cognitive.save_memory({**data,'content':'I prefer racing games','replace':True})
        cognitive.save_memory({**data,'id':identifier,'content':'I prefer puzzle games'})
        self.assertEqual(cognitive.memories()[0]['content'],'I prefer puzzle games')
        self.assertEqual(len(cognitive.memories()),1)
        self.assertTrue(cognitive.delete_memory(identifier));self.assertFalse(cognitive.memories())

    def test_candidates_are_never_automatically_saved(self):
        data=packet();data['memory_candidates']=[dict(category='prospective',subject='Riruru project',content='Improve the avatar',importance=.8)]
        cognitive.parse(json.dumps(data))
        self.assertEqual(len(cognitive.snapshot()['candidates']),1)
        self.assertEqual(cognitive.memories(),[])

    def test_relevance_expiry_disable_and_reference_validation(self):
        relevant=cognitive.save_memory(dict(category='prospective',subject='Python project',content='Build an avatar viewer',importance=.8))
        cognitive.save_memory(dict(category='semantic',subject='Tea',content='I enjoy green tea'))
        refs=cognitive.recall('Python avatar project',{})
        self.assertEqual(refs[0]['id'],relevant)
        self.assertFalse(cognitive.recall('Python avatar project',{'cognitive':{'memory_enabled':False}}))
        cognitive.begin('Python project',{})
        data=packet();data['memory_references']=[relevant,'invented-reference']
        cognitive.parse(json.dumps(data));self.assertEqual(cognitive.snapshot()['used_references'],[relevant])
        with cognitive.database() as db:db.execute('UPDATE cognitive_memories SET expires=1')
        self.assertFalse(cognitive.memories())

    def test_working_memory_is_bounded_and_transcripts_are_opt_in(self):
        path=self.root/'history.json'
        cognitive.save_history(path,[{'role':'user','content':str(i)} for i in range(80)],{})
        self.assertFalse(path.exists());self.assertEqual(len(cognitive.history(path,{})),32)
        cognitive.save_history(path,[{'role':'user','content':'approved recording'}],{'cognitive':{'store_transcripts':True}})
        self.assertTrue(path.exists())

    def test_identity_presets_profiles_and_freeze(self):
        cfg={'cognitive':{'preferences':{'colors':'Silver and burgundy.'}}}
        runtime.configure(cfg);runtime.settings(cfg)
        cognitive.profile('save','Original',cfg)
        cognitive.profile('preset','focused',cfg)
        self.assertEqual(runtime.load()['behavior']['traits']['seriousness'],.85)
        cognitive.profile('select','Original',cfg)
        self.assertEqual(runtime.load()['cognitive']['preferences']['colors'],'Silver and burgundy.')
        self.assertIn('fictional',cognitive.prompt(cfg))
        with self.assertRaises(ValueError):cognitive.development('apply',cfg,'curiosity',1)

    def test_approved_development_is_bounded_and_resettable(self):
        cfg={'cognitive':{'development_frozen':False},'behavior':{'traits':{'curiosity':.5}}}
        runtime.configure(cfg);runtime.settings(cfg)
        for _ in range(15):cognitive.development('apply',cfg,'curiosity',1)
        self.assertLessEqual(runtime.load()['behavior']['traits']['curiosity'],.65)
        self.assertTrue(cognitive.development('history',cfg))
        cognitive.development('reset',cfg)
        self.assertEqual(runtime.load()['behavior']['traits']['curiosity'],.5)

    def test_reflection_respects_boundaries_and_uncertainty(self):
        cognitive.begin('I just want to vent, no advice',{})
        answer,emotion=cognitive.reflect('I know exactly how you feel.','amusement',{})
        self.assertNotIn('know exactly',answer);self.assertEqual(emotion,'calm')
        self.assertTrue(cognitive.snapshot()['reflection'])

    def test_recognition_and_initiative_are_explicit(self):
        cognitive.begin("I'm sad",{'cognitive':{'recognition':False}})
        self.assertFalse(behavior.snapshot()['interpretation']['emotions'])
        with patch('riko.behavior.proactive_allowed',return_value=True):
            self.assertIsNone(cognitive.initiative({}))
            self.assertIsNotNone(cognitive.initiative({'cognitive':{'initiative':True}}))
            cognitive.begin('I need space',{})
            self.assertIsNone(cognitive.initiative({'cognitive':{'initiative':True}}))

    def test_untrusted_schema_types_are_rejected(self):
        for value in [False,{'development_step':float('nan')},{'preferences':{'invalid':'x'}},{'recognition':'yes'}]:
            with self.assertRaises(ValueError):cognitive.options(value)
        with self.assertRaises(ValueError):behavior.options(False)

    def test_dialogue_integration_uses_identity_memory_and_validated_animation(self):
        cognitive.save_memory(dict(category='relationship',subject='feedback style',content='I prefer direct explanations'))
        cfg={'system_prompt':'Riruru','history_file':str(self.root/'history.json'),'text_only':True,
             'cognitive':{'preferences':{'colors':'Burgundy'}}}
        with patch.object(llm,'_complete',return_value=json.dumps(packet('Here is one concrete step.'))) as complete:
            answer,emotion=llm.respond('Help with my feedback style',cfg)
        prompt=complete.call_args.args[1][0]['content']
        self.assertIn('Burgundy',prompt);self.assertIn('direct explanations',prompt)
        self.assertEqual(answer,'Here is one concrete step.');self.assertEqual(emotion,'joy')
        self.assertIn('_cognitive_voice',cfg);self.assertFalse((self.root/'history.json').exists())

    def test_long_conversation_keeps_bounded_context_and_stable_personality(self):
        cfg={'system_prompt':'Riruru','history_file':str(self.root/'long.json'),'text_only':True,
             'behavior':{'traits':{'playfulness':.2,'seriousness':.8}}}
        samples=['happy','sad','lonely','frustrated','embarrassed','excited','confused','stressed','unsure']
        calls=[]
        def complete(config,messages):
            calls.append(messages)
            return json.dumps(packet('Here is a different thought for this part of the conversation: '+str(len(calls))))
        with patch.object(llm,'_complete',side_effect=complete):
            for i in range(25):llm.respond(f'I feel {samples[i%len(samples)]} about this part of my project, number {i}.',cfg)
        self.assertEqual(len(calls),25)
        self.assertLessEqual(len(cognitive.history(self.root/'long.json',cfg)),32)
        self.assertEqual(cfg['behavior']['traits'],{'playfulness':.2,'seriousness':.8})
        self.assertFalse((self.root/'long.json').exists())
        self.assertFalse(cognitive.memories())

    def test_concurrent_duplicate_approval_is_consolidated(self):
        from concurrent.futures import ThreadPoolExecutor
        data={'category':'episodic','subject':'Small milestone','content':'Completed the first avatar preview.'}
        with ThreadPoolExecutor(max_workers=4) as pool:ids=list(pool.map(lambda _:cognitive.save_memory(data),range(12)))
        self.assertEqual(len(set(ids)),1)
        self.assertEqual(len(cognitive.memories()),1)


if __name__=='__main__':unittest.main()
