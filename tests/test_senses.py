"""Unsupported visual claims and explicit capture authorization regressions."""
import json
import tempfile
import threading
import unittest
import urllib.request
import urllib.error
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from riko import behavior,cognitive,llm,memory,runtime,senses,viewer,vision


class GroundingTests(unittest.TestCase):
    def test_watch_and_visual_claims_are_blocked(self):
        for sentence in ["I can see a watch on your wrist.","That watch on your wrist looks nice.",
                         "You're wearing a red shirt.","Your camera shows your room.",
                         "I am watching you.","I have access to your camera."]:
            answer,blocked=senses.guard(sentence)
            self.assertTrue(blocked,sentence);self.assertIn('no camera image',answer)

    def test_honest_limits_idioms_attribution_and_code_are_preserved(self):
        for sentence in ["I can't see you.","I see what you mean.","I see three errors in your traceback.",
                         "If you are wearing a watch, check its battery.",
                         "My fictional character likes burgundy."]:
            self.assertFalse(senses.guard(sentence)[1],sentence)
        self.assertFalse(senses.guard('You mentioned a watch on your wrist.',"I wear a watch")[1])
        self.assertTrue(senses.guard('You mentioned a watch on your wrist.',"Hello")[1])

    def test_fiction_is_explicitly_labelled(self):
        answer,blocked=senses.guard("You're wearing a silver ring.","Imagine a fictional scene")
        self.assertTrue(blocked);self.assertTrue(answer.startswith('In this fictional scene'))

    def test_capability_questions_never_call_the_model(self):
        with tempfile.TemporaryDirectory() as temp,patch.object(memory,'DATABASE',Path(temp)/'memory.sqlite'),patch.object(behavior,'STATE',Path(temp)/'behavior.json'),patch.object(llm,'_complete') as complete:
            answer,_=llm.respond('What is on my wrist?',{})
            self.assertIn('cannot see',answer);complete.assert_not_called()

    def test_bad_history_and_memory_candidates_do_not_reinforce_claim(self):
        rows=[{'role':'user','content':'Hello'},{'role':'assistant','content':'You are wearing a watch.'}]
        self.assertEqual(len(senses.clean_history(rows)),1)
        cognitive.configure()
        cognitive._current['packet']={'speech':'You are wearing a watch.','memory_candidates':[{'content':'watch'}]}
        cognitive._current['candidates']=[{'content':'watch'}]
        answer,emotion=cognitive.reflect('You are wearing a watch.','joy',{'_current_user_text':'Hello'})
        self.assertEqual(emotion,'neutral');self.assertEqual(cognitive.snapshot()['candidates'],[])
        self.assertEqual(cognitive.snapshot()['packet']['speech'],answer)


class CaptureTests(unittest.TestCase):
    def setUp(self):senses._leases.clear()
    def tearDown(self):senses._leases.clear()
    def test_capture_defaults_to_off_and_tokens_expire(self):
        self.assertEqual(senses.snapshot()['active_capture_sources'],[])
        with self.assertRaises(ValueError):senses.require(None,{'camera'})
        with patch('riko.senses.time.monotonic',return_value=100):
            token=senses.capture({'action':'start','owner':'page','kind':'camera'})['token']
        with patch('riko.senses.time.monotonic',return_value=116):
            with self.assertRaises(ValueError):senses.require(token,{'camera'})
    def test_presence_never_authorizes_scene_analysis_and_stop_revokes(self):
        token=senses.capture({'action':'start','owner':'page','kind':'presence'})['token']
        with self.assertRaises(ValueError):senses.require(token,{'camera','screen','image'})
        with self.assertRaises(ValueError):senses.capture({'action':'renew','owner':'other','token':token})
        senses.capture({'action':'stop','owner':'page','token':token})
        with self.assertRaises(ValueError):senses.require(token,{'presence'})

    def test_http_analysis_requires_explicit_current_capture(self):
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(viewer._Handler,directory=str(viewer.ROOT/'client')))
        base=f'http://127.0.0.1:{server.server_port}'
        threading.Thread(target=server.serve_forever,daemon=True).start()
        def post(path,body):
            request=urllib.request.Request(base+path,data=json.dumps(body).encode(),headers={'Origin':base,'Content-Type':'application/json'})
            with urllib.request.urlopen(request,timeout=5) as response:return json.load(response)
        try:
            with patch.object(vision,'analyze',return_value='A selected test image.') as analyze:
                with self.assertRaises(urllib.error.HTTPError) as error:post('/vision',{'image':'anything','task':'describe'})
                self.assertEqual(error.exception.code,400);error.exception.close();analyze.assert_not_called()
                token=post('/api/capture',{'action':'start','owner':'test-page','kind':'image'})['token']
                self.assertEqual(post('/vision',{'image':'test','task':'describe','capture':token})['answer'],'A selected test image.')
                def revoked(*args):
                    post('/api/capture',{'action':'stop','owner':'test-page','token':token})
                    return 'An obsolete description.'
                analyze.side_effect=revoked
                with self.assertRaises(urllib.error.HTTPError) as error:post('/vision',{'image':'test','task':'describe','capture':token,'speak':True})
                self.assertEqual(error.exception.code,400);error.exception.close()
                token=post('/api/capture',{'action':'start','owner':'test-page','kind':'image'})['token']
                post('/api/capture',{'action':'stop','owner':'test-page','token':token})
                with self.assertRaises(urllib.error.HTTPError) as error:post('/api/behavior-presence',{'image':'test','capture':token})
                self.assertEqual(error.exception.code,400);error.exception.close()
        finally:server.shutdown();server.server_close()


if __name__=='__main__':unittest.main()
