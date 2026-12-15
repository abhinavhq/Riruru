"""Verify behavior offline by default; --live additionally checks the configured LLM."""
import argparse
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from riko import behavior, llm, memory, runtime
from riko.config import load_config

parser = argparse.ArgumentParser()
parser.add_argument('--live', action='store_true', help='call the configured cloud chat provider')
args = parser.parse_args()

with tempfile.TemporaryDirectory(prefix='riruru-behavior-') as folder:
    root = Path(folder)
    with patch.object(behavior, 'STATE', root/'behavior.json'), patch.object(memory, 'DATABASE', root/'memory.sqlite'):
        cfg = load_config()
        cfg.update(lite=True, text_only=True, history_file=str(root/'history.json'),
                   behavior={'traits': {'playfulness': .2, 'seriousness': .8}})
        runtime.configure(cfg)
        sample = json.dumps(dict(
            speech='Try a tiny Python program that prints hello, then change one line.',
            intent='help', user_emotion=dict(primary='excitement',secondary='nervousness',confidence=.6),
            riruru_state=dict(emotion='joy',intensity=.4,mood='supportive'),
            voice=dict(style='gentle',energy=.5,speed=1),
            animation=dict(expression='happy',expression_weight=.35,gesture='nod',gaze='user'),
            memory_references=[],memory_candidates=[],action=None))
        with patch.object(llm, '_complete', return_value=sample) if not args.live else patch.object(llm, '_complete', wraps=llm._complete):
            try:
                answer, emotion = llm.respond("I'm excited about learning to code, but also nervous. What is one small first step?", cfg)
            except RuntimeError as exc:
                if not args.live:
                    raise
                raise SystemExit('Live chat provider unavailable: check the configured key, network and model. ' + str(exc)) from exc
        state = behavior.snapshot(cfg)
        assert answer and not answer.startswith(('[emotion:', '[behavior:'))
        assert {c['name'] for c in state['interpretation']['emotions']} == {'excitement','nervousness'}
        assert state['simulated'] and state['mood']
        print(('Live' if args.live else 'Offline') + ' reply:', answer)
        print('Validated delivery:', emotion, state['instruction'])
        print('PASS '+('live LLM response' if args.live else 'offline chat pipeline')+', mixed cues and validated behavior instructions')
