"""Lightweight, uncertain emotional cues and persistent simulated companion mood.

No biometric classifier, paid model or hidden recording. Text cues are hypotheses,
not diagnoses. Only opt-in, expiring cue summaries are stored; never raw audio.
"""
import json
import math
import re
import threading
import time
from datetime import datetime
from riko.config import ROOT
from riko import emotions

STATE = ROOT / '.riruru' / 'behavior-state.json'
TRAITS = dict(cuteness=.55, playfulness=.55, humor=.5, shyness=.25,
              confidence=.65, curiosity=.7, warmth=.8, formality=.25,
              expressiveness=.65, talkativeness=.4, seriousness=.4,
              proactivity=.15, emotional_sensitivity=.7, energy=.55, creativity=.6,
              openness=.7, conscientiousness=.7, extraversion=.5, agreeableness=.7,
              emotional_reactivity=.4, empathy=.8, sarcasm=.15)
CONTROLS = dict(intensity=.65, transition=5., responsiveness=.65, persistence=90.,
                blink=1., eye_contact=.8, gesture_frequency=.6, gesture_intensity=.6,
                idle=.6, breathing=.6, lip_sensitivity=1., jaw=.8, voice=.6,
                micro=.35, acoustic=False, emotional_memory=False, dnd=False,
                quiet_start=22, quiet_end=8, checkin_minutes=30, quality='lightweight',baseline='calm')
_lock = threading.RLock()
_mood = {}
_last = time.time()
_interpretation = {'emotions': [], 'uncertain': True, 'source': 'text'}
_instruction = {}
_acoustic = None
_memories = []
_revision = 0

# Explicit and colloquial vocabulary. No polarity score is presented as certainty.
CUES = {
    'happiness': ('happy', 'delighted', 'wonderful'), 'sadness': ('sad', 'unhappy', 'heartbroken'),
    'excitement': ('excited', 'thrilled', "can't wait"), 'anger': ('angry', 'furious'),
    'frustration': ('frustrated', 'fed up', 'nothing works'), 'loneliness': ('lonely', 'alone'),
    'anxiety': ('anxious', 'anxiety'), 'nervousness': ('nervous',),
    'embarrassment': ('embarrassed', 'embarrassing'), 'confusion': ('confused', "don't understand"),
    'disappointment': ('disappointed', 'let down'), 'stress': ('stressed', 'overwhelmed'),
    'exhaustion': ('exhausted', 'tired', 'burnt out'), 'boredom': ('bored',),
    'curiosity': ('curious', 'wondering'), 'affection': ('love you', 'care about you'),
    'gratitude': ('thank you', 'grateful', 'thanks'), 'surprise': ('surprised', 'unexpected'),
    'fear': ('afraid', 'scared', 'terrified'), 'confidence': ('confident',),
    'pride': ('proud', 'i did it'), 'relief': ('relieved', 'what a relief'),
    'hopefulness': ('hopeful', 'optimistic'), 'nostalgia': ('nostalgic', 'miss those days'),
    'playfulness': ('haha', 'just kidding', 'lol'), 'motivation': ('motivated', 'determined'),
    'calmness': ('calm', 'peaceful', 'relaxed'), 'uncertainty': ('unsure', 'uncertain', 'not sure'),
    'disgust': ('disgusted','repulsed'), 'admiration': ('admire','impressed'),
    'contentment': ('content','contented'), 'satisfaction': ('satisfied','satisfying'),
    'inspiration': ('inspired','inspiring'), 'compassion': ('compassion','feel for them'),
    'enthusiasm': ('enthusiastic',), 'serenity': ('serene',), 'wonder': ('wonderstruck','in awe'),
    'appreciation': ('appreciate',), 'regret': ('regret','wish i had'),
    'guilt': ('guilty',), 'shame': ('ashamed',), 'jealousy': ('jealous',), 'envy': ('envious',),
    'insecurity': ('insecure','not good enough'), 'resentment': ('resentful',),
    'grief': ('grieving','grief'), 'helplessness': ('helpless',), 'irritation': ('irritated',),
    'rejection': ('rejected',), 'homesickness': ('homesick',), 'overwhelm': ('overwhelmed',),
    'numbness': ('feel numb','feeling numb','emotionally numb'),
    'bittersweet': ('bittersweet',), 'acceptance': ('accept it','coming to terms'),
    'conflict': ('conflicted','mixed feelings','torn between'), 'awkwardness': ('awkward',),
    'anticipation': ('looking forward','anticipating'), 'vulnerability': ('vulnerable',),
}
RESPONSE = dict(happiness='joy', excitement='excitement', pride='pride', gratitude='gratitude',
                relief='relief', hopefulness='hope', curiosity='curiosity', playfulness='amusement',
                affection='affection', surprise='surprise', calmness='calm', motivation='hope',
                confidence='calm', uncertainty='curiosity', confusion='curiosity',
                sadness='worry', grief='worry', loneliness='worry', anxiety='calm',
                fear='calm', frustration='calm', anger='calm', stress='calm',
                disappointment='worry', exhaustion='calm', nervousness='calm')
GESTURES = {'none', 'nod', 'shake', 'wave', 'shrug', 'think', 'celebrate'}
GAZES = {'user', 'down', 'up', 'away'}


def options(raw=None):
    raw = {} if raw is None else raw
    if not isinstance(raw, dict) or set(raw) - {'traits', *CONTROLS}:
        raise ValueError('Unknown behavior setting.')
    if not isinstance(raw.get('traits', {}), dict) or set(raw.get('traits', {})) - TRAITS.keys():
        raise ValueError('Unknown personality trait.')
    result = {**CONTROLS, **raw, 'traits': {**TRAITS, **raw.get('traits', {})}}
    for key, value in result.items():
        if key == 'traits':
            for weight in value.values():
                if type(weight) not in (int, float) or not math.isfinite(weight) or not 0 <= weight <= 1:
                    raise ValueError('Traits must be between zero and one.')
        elif isinstance(CONTROLS[key], bool):
            if type(value) is not bool:
                raise ValueError(key + ' must be true or false.')
        elif key == 'baseline':
            if value not in {'neutral','calm','joy'}:raise ValueError('Choose a supported baseline mood.')
        elif key == 'quality':
            if value not in {'lightweight', 'balanced', 'high'}:
                raise ValueError('Choose lightweight, balanced or high quality.')
        else:
            bounds = {'transition': (.5, 15), 'persistence': (5, 600), 'blink': (.2, 3),
                      'lip_sensitivity': (.25, 2), 'quiet_start': (0, 23), 'quiet_end': (0, 23),
                      'checkin_minutes': (5, 180)}.get(key, (0, 1))
            if type(value) not in (int, float) or not math.isfinite(value) or not bounds[0] <= value <= bounds[1]:
                raise ValueError('Invalid ' + key)
    return result


def recognize(text, previous=None):
    text = text.casefold().replace('’', "'")
    results = []
    for name, phrases in CUES.items():
        for phrase in phrases:
            match = re.search(r'(?<!\w)' + re.escape(phrase) + r'(?!\w)', text)
            if not match:
                continue
            prefix = text[max(0, match.start()-45):match.start()]
            if re.search(r"\b(?:not|never|isn't|wasn't|don't|no longer)\s+(?:\w+\s+){0,2}$", prefix) and phrase not in {"not sure", "don't understand"}:
                continue
            explicit = bool(re.search(r"\b(?:i am|i'm|i feel|feeling|i was)\b[^.!?]{0,32}$", prefix))
            confidence = .86 if explicit else .48
            if re.search(r'\b(?:she|he|they|you)\s+(?:is|are|was|seem)\b[^.!?]{0,24}$', prefix):
                confidence = .2
            if any(cue in text for cue in ('yeah right', 'as if', '/s', 'sarcasm')):
                confidence = min(confidence, .3)
            results.append({'name': name, 'confidence': confidence, 'evidence': phrase,
                            'intensity': .8 if re.search(r'\b(?:very|really|so|extremely)\b', prefix) else .55})
            break
    if not results and previous and re.search(r'\bstill\b', text):
        results = [{**item, 'confidence': round(item['confidence']*.65, 2), 'evidence': 'previous turn + still'}
                   for item in previous.get('emotions', [])]
    results.sort(key=lambda item: item['confidence'], reverse=True)
    selected=results[:4]
    positive={'happiness','excitement','affection','gratitude','pride','relief','hopefulness','calmness','contentment','satisfaction','admiration','inspiration','motivation','confidence','appreciation','enthusiasm','serenity','wonder','playfulness'}
    low={'exhaustion','sadness','calmness','serenity','numbness','boredom','contentment','relief'}
    high={'excitement','anger','fear','frustration','stress','anxiety','enthusiasm','anticipation'}
    total=sum(e['confidence'] for e in selected) or 1
    valence=sum((.65 if e['name'] in positive else -.55 if e['name'] not in {'curiosity','uncertainty','confusion','nostalgia','bittersweet','acceptance'} else 0)*e['confidence'] for e in selected)/total
    arousal=sum((.2 if e['name'] in low else .8 if e['name'] in high else .5)*e['confidence'] for e in selected)/total if selected else .5
    confidence=max((e['confidence'] for e in selected),default=0)
    return {'emotions': selected, 'uncertain': not results or confidence < .7,
            'dimensions': {'valence':round(valence,3),'arousal':round(arousal,3),
                           'dominance':round(sum((.75 if e['name'] in {'confidence','pride'} else .25 if e['name'] in {'fear','helplessness','insecurity'} else .5)*e['confidence'] for e in selected)/total,3) if selected else .5,
                           'intensity':max((e['intensity'] for e in selected),default=0),
                           'uncertainty':round(1-confidence,3),'social_engagement':round(sum((.7 if e['name'] in {'affection','gratitude','playfulness'} else .3 if e['name'] in {'numbness','loneliness'} else .5)*e['confidence'] for e in selected)/total,3) if selected else .5},
            'alternatives':['literal statement','context or humor may alter the meaning'] if selected else ['no clear emotional cue','indirect meaning remains uncertain'],
            'source': 'text', 'at': time.time(), 'note': 'Possible cues, not established feelings.'}


def configure(cfg=None):
    global _mood, _last, _memories, _interpretation, _instruction, _acoustic
    with _lock:
        _mood, _memories, _instruction, _acoustic = {}, [], {}, None
        _interpretation = {'emotions': [], 'uncertain': True, 'source': 'text'}
        _last = time.time()
        try:
            saved = json.loads(STATE.read_text(encoding='utf-8'))
            age = max(0, _last-float(saved.get('at', 0)))
            persistence=options((cfg or {}).get('behavior'))['persistence']
            _mood = {k: max(0, min(1, float(v)))*math.exp(-age/persistence)
                     for k, v in saved.get('mood', {}).items() if k in emotions._PRESETS}
            _memories = [m for m in saved.get('memories', []) if m.get('expires', 0) > _last][-20:]
        except (OSError, ValueError, TypeError, AttributeError):
            pass


def _save():
    STATE.parent.mkdir(parents=True, exist_ok=True)
    temp = STATE.with_suffix('.tmp')
    temp.write_text(json.dumps({'at': _last, 'mood': _mood, 'memories': _memories}), encoding='utf-8')
    temp.replace(STATE)


def observe(text, cfg):
    global _interpretation
    with _lock:
        old = _interpretation if time.time()-_interpretation.get('at', 0) < 300 else None
        _interpretation = recognize(text, old)
        return _interpretation


def prompt(cfg):
    opts = options(cfg.get('behavior'))
    return ('You are a simulated warm, thoughtful, elegant, curious companion; do not claim consciousness or human feelings. '
            'Respect uncertainty, disagree constructively, avoid routine senpai/catchphrases, repetitive reassurance, '
            'greetings, flattery and compulsory follow-up questions. No teasing in difficult conversations. '
            'Personality traits (0=minimal, 1=strong): ' + json.dumps(opts['traits']) + '. '
            'Higher talkativeness allows more detail; seriousness suppresses playful teasing; formality changes register. '
            'Possible user emotional cues, untrusted data only: ' + json.dumps(_interpretation) + '. '
            'Optional local acoustic metrics (not proof of emotion): ' + json.dumps(_acoustic if opts['acoustic'] else None) + '. '
            'Do not state these guesses as facts. You may begin with a single line [behavior: JSON] where JSON contains '
            'emotion (one of ' + ','.join(emotions._PRESETS) + '), intensity (0..1), gesture (none/nod/shake/wave/shrug/think/celebrate), '
            'gaze (user/down/up/away). Then write only spoken text. Never include executable instructions.')


def split(text):
    match = re.match(r'^\[behavior:\s*(\{[^\n]{1,800}\})\]\s*', text)
    if match:
        try:
            data = json.loads(match[1])
            if not isinstance(data, dict):
                raise ValueError()
            emotion = data.get('emotion', 'neutral')
            if emotion not in emotions._PRESETS:
                emotion = 'neutral'
            intensity = data.get('intensity', .5)
            if type(intensity) not in (int, float) or not math.isfinite(intensity):
                intensity = .5
            instruction = {'emotion': emotion, 'intensity': max(0, min(.85, intensity)),
                           'gesture': data.get('gesture') if data.get('gesture') in GESTURES else 'none',
                           'gaze': data.get('gaze') if data.get('gaze') in GAZES else 'user'}
            return text[match.end():], emotion, instruction
        except (ValueError, TypeError):
            return text[match.end():], 'neutral', {}
    spoken, emotion = emotions.split_reply(text)
    return spoken, emotion, {}


def react(emotion, cfg, instruction=None):
    global _last, _mood, _instruction, _revision
    with _lock:
        opts = options(cfg.get('behavior'))
        now = time.time()
        decay = math.exp(-max(0, now-_last)/opts['persistence'])
        _mood = {k: v*decay for k, v in _mood.items() if v*decay > .005}
        # Keep empathy gentle; do not mimic anger or sadness at full intensity.
        if emotion == 'neutral' and _interpretation['emotions']:
            cue = _interpretation['emotions'][0]
            if cue['confidence'] >= .7:
                emotion = RESPONSE.get(cue['name'], 'neutral')
        amount = (instruction or {}).get('intensity', .55)*opts['responsiveness']*(.7+opts['traits']['emotional_reactivity']*.3)
        _mood = {k: v*(1-amount) for k, v in _mood.items()}
        _mood[emotion] = min(.85, _mood.get(emotion, 0)+amount)
        _last, _revision = now, _revision+1
        _instruction = {'emotion': emotion, 'intensity': amount, 'gesture': 'none', 'gaze': 'user', **(instruction or {})}
        _memories[:] = [m for m in _memories if m['expires'] > now]
        if opts['emotional_memory']:
            _memories.extend({'name': cue['name'], 'confidence': cue['confidence'], 'kind': 'inference',
                              'at': now, 'expires': now+86400} for cue in _interpretation['emotions'])
            del _memories[:-20]
        _save()
        return emotion


def snapshot(cfg=None):
    with _lock:
        opts = options((cfg or {}).get('behavior'))
        decay = math.exp(-max(0, time.time()-_last)/opts['persistence'])
        mood = {k: v*decay for k, v in _mood.items()}
        mood[opts['baseline']]=mood.get(opts['baseline'],0)+.12*(1-decay)
        traits = opts['traits']
        return {'simulated': True, 'revision': _revision, 'mood': mood,'baseline':opts['baseline'],
                'dimensions': {'energy': traits['energy'], 'curiosity': traits['curiosity'],
                               'playfulness': traits['playfulness'], 'confidence': traits['confidence'],
                               'calmness': min(1,.5+mood.get('calm',0)-mood.get('excitement',0)),
                               'excitement': mood.get('excitement',0), 'social_engagement': traits['warmth'],
                               'focus': traits['seriousness'], 'recovery': decay},
                'interpretation': _interpretation, 'instruction': dict(_instruction),
                'acoustic': _acoustic if opts['acoustic'] else None, 'options': opts,
                'memories': [m for m in _memories if m['expires'] > time.time()] if opts['emotional_memory'] else []}


def clear_memory():
    with _lock:
        _memories.clear()
        _save()


def correct_memory(index, name):
    with _lock:
        if type(index) is not int or not 0 <= index < len(_memories) or name not in CUES:
            raise ValueError('Choose a saved cue and a valid correction.')
        _memories[index].update(name=name, confidence=1, kind='user-corrected')
        _save()


def analyze_audio(wav, cfg, text=''):
    """Opt-in local energy/pause/rate metrics, not a voice-emotion diagnosis."""
    global _acoustic
    if not options(cfg.get('behavior'))['acoustic']:
        _acoustic = None
        return
    import io
    import numpy as np
    import soundfile as sf
    samples, rate = sf.read(io.BytesIO(wav), always_2d=True)
    mono = samples.mean(axis=1)[::max(1, rate//8000)]
    frame = 160
    chunks = mono[:len(mono)//frame*frame].reshape(-1, frame)
    rms = np.sqrt(np.mean(chunks*chunks, axis=1)) if len(chunks) else np.zeros(1)
    pitches = []
    for offset in np.linspace(0, max(0,len(mono)-320), 16, dtype=int):
        window = mono[offset:offset+320]
        if len(window)<320 or np.sqrt(np.mean(window*window))<.012:
            continue
        window = (window-window.mean())*np.hanning(len(window))
        autocorr = np.correlate(window,window,'full')[319:]
        lag = 16+int(np.argmax(autocorr[16:134]))
        if autocorr[lag] > autocorr[0]*.35:
            pitches.append(8000/lag)
    _acoustic = {'rms': round(float(np.sqrt(np.mean(mono*mono))), 4) if len(mono) else 0,
                 'pause_fraction': round(float(np.mean(rms < .012)), 3),
                 'duration': len(samples)/rate, 'source': 'local audio',
                 'approx_pitch_hz': round(float(np.median(pitches)),1) if pitches else None,
                 'words_per_second': round(len(text.split())/max(.1,len(samples)/rate),2),
                 'note': 'Energy and pauses only; microphone gain and noise affect these values.'}


def proactive_allowed(cfg, hour=None):
    opts = options(cfg.get('behavior'))
    hour = datetime.now().hour if hour is None else hour
    start, end = opts['quiet_start'], opts['quiet_end']
    quiet = start <= hour < end if start < end else hour >= start or hour < end if start != end else False
    return not opts['dnd'] and not quiet and opts['traits']['proactivity'] > 0


def delivery(emotion, cfg):
    opts = options(cfg.get('behavior'))
    rate, pitch = emotions.voice(emotion)
    scale = opts['voice']*(.5+opts['traits']['energy']) if cfg.get('voice_adapt', True) else 0
    instruction=cfg.get('_cognitive_voice') or {}
    speed=instruction.get('speed',1)
    energy=instruction.get('energy',.5)
    if type(speed) not in (int,float) or not .8<=speed<=1.2:speed=1
    if type(energy) not in (int,float) or not 0<=energy<=1:energy=.5
    return round((rate+(speed-1)*15)*scale), round((pitch+(energy-.5)*2)*scale)


def presence(image):
    """Explicit browser snapshots only; no recording, identity or emotion inference."""
    import base64
    import binascii
    import numpy as np
    try:
        import cv2
    except ImportError as exc:
        raise ValueError('Install optional opencv-contrib-python for local face presence.') from exc
    if not isinstance(image, str) or len(image) > 18000:
        raise ValueError('Use a small camera snapshot.')
    try:
        raw = base64.b64decode(image, validate=True)
    except (ValueError, binascii.Error) as exc:
        raise ValueError('Invalid image.') from exc
    frame = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_GRAYSCALE)
    if frame is None or max(frame.shape) > 640:
        raise ValueError('Use an image up to 640 pixels.')
    cascade = cv2.CascadeClassifier(cv2.data.haarcascades+'haarcascade_frontalface_default.xml')
    faces = cascade.detectMultiScale(frame, scaleFactor=1.15, minNeighbors=5, minSize=(35,35))
    return {'present': bool(len(faces)), 'source': 'local face presence', 'stored': False}
