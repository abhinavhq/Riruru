"""Explicit capture leases and grounding for the text-only conversation path."""
import re
import secrets
import threading
import time

POLICY = ('This conversation receives text/transcribed speech, NOT camera frames, screenshots or video. '
          'Never invent visual observations about the user, their watch, clothing, body, room or surroundings. '
          'A microphone transcript does not reveal appearance. Face presence is not an image description. '
          'Saved facts and old assistant replies are not live visual evidence. Attribute user-provided descriptions '
          'to what the user said; do not say you saw them. Do not claim camera permission or camera state. '
          'If asked what you can see, explain that no image was supplied to this conversation. '
          'Only the separate, explicitly selected image-analysis tool receives images. '
          'Distinguish fictional scenes from actual observations.')
_lock=threading.RLock()
_leases={}
TTL=15
KINDS={'camera','screen','image','presence'}
LIMIT='I have no camera image in this conversation, so I cannot see you or tell what you are wearing.'
CORRECTION='I have no camera image in this conversation, so I cannot tell what you are wearing or what is around you.'


def _expire():
    now=time.monotonic()
    for token,lease in list(_leases.items()):
        if lease['expires']<=now:_leases.pop(token,None)


def capture(body):
    if not isinstance(body,dict) or set(body)-{'action','owner','kind','token'}:
        raise ValueError('Invalid capture request.')
    action=body.get('action');owner=body.get('owner');token=body.get('token')
    if not isinstance(owner,str) or not 1<=len(owner)<=100:raise ValueError('Invalid capture owner.')
    with _lock:
        _expire()
        if action=='start':
            kind=body.get('kind')
            if not isinstance(kind,str) or kind not in KINDS:raise ValueError('Unknown capture kind.')
            if len(_leases)>=32:raise ValueError('Too many capture sessions.')
            token=secrets.token_urlsafe(32)
            _leases[token]={'owner':owner,'kind':kind,'expires':time.monotonic()+TTL}
            return {'token':token}
        lease=_leases.get(token) if isinstance(token,str) else None
        if not lease or lease['owner']!=owner:raise ValueError('Capture is inactive or expired.')
        if action=='stop':_leases.pop(token);return {'stopped':True}
        if action=='renew':lease['expires']=time.monotonic()+TTL;return {'active':True}
        raise ValueError('Unknown capture action.')


def require(token,kinds):
    with _lock:
        _expire()
        lease=_leases.get(token) if isinstance(token,str) else None
        if not lease or lease['kind'] not in kinds:
            raise ValueError('No active authorized capture. Explicitly enable a camera/screen or select an image first.')
        return lease['kind']


def snapshot():
    with _lock:
        _expire()
        return {'chat_visual_input':False,'active_capture_sources':sorted(set(l['kind'] for l in _leases.values())),
                'note':'Capture sessions are separate from text chat; no image is sent to the conversation model.'}


def reply(text):
    lower=text.casefold().replace('’',"'")
    if re.search(r"\b(?:can you see me|are you (?:seeing|watching) me|what (?:am i|i am) wearing|what(?:'s| is) on my wrist|(?:which|what) watch am i wearing|do you have (?:access to )?my camera)\b",lower):
        return LIMIT
    return None


def guard(answer,user_text='',evidence=''):
    """Conservative backstop, not a general-purpose factuality classifier."""
    if answer in {LIMIT,CORRECTION}:return answer,False
    normalized=answer.replace('’',"'")
    for sentence in re.split(r'(?<=[.!?])\s+|\n',normalized):
        lower=sentence.casefold()
        if re.search(r"\b(?:if you|if your|in (?:this|the) (?:fictional|imagined) scene)\b",lower):continue
        if re.search(r"\b(?:you (?:said|mentioned|described|told me)|from your description|according to (?:you|your description))\b",lower):
            objects=set(re.findall(r'\b(?:watch|shirt|hair|face|room|eyes|outfit|wrist|background|desk|ring|bracelet|tattoo)\b',lower))
            source=(user_text+' '+evidence).casefold()
            if not objects or any(re.search(r'\b'+word+r'\b',source) for word in objects):continue
        cleaned=re.sub(r"\bi see (?:what you mean|your point|why|how|the problem|what happened)\b",'',lower)
        perception=re.search(r"\b(?:i(?:'m| am) (?:seeing|watching|looking at) you|i have (?:access to )?your (?:camera|webcam)|through your (?:webcam|camera)|your (?:camera|webcam) (?:shows|is on|is active))\b|\bi (?:can |could )?(?:see|spot)\b.{0,80}\b(?:your (?:watch|wrist|hair|face|shirt|room|eyes|outfit|desk)|you (?:wearing|sitting|smiling|standing)|a (?:watch|bracelet|tattoo|ring))\b|\bi can see you(?:[.!?,]|$)",cleaned)
        physical=re.search(r"\b(?:you(?:'re| are) (?:wearing|holding|sitting|standing|smiling|frowning)|your (?:watch|shirt|hair|face|room|eyes|outfit|wrist|background|desk) (?:is|looks|seems)|(?:watch|ring|bracelet|tattoo) on your (?:wrist|hand|finger|arm))\b",cleaned)
        # Negated capability statements are honest, not visual claims.
        if perception and re.search(r"\bi (?:can(?:not|'t)|do not|don't) see\b",cleaned) and not physical:continue
        if perception or physical:
            if re.search(r'\b(?:imagine|fictional|roleplay|pretend)\b',user_text,re.I):
                return 'In this fictional scene, '+answer,True
            return CORRECTION,True
    return answer,False


def clean_history(rows):
    return [row for row in rows if row.get('role')!='assistant' or not guard(row.get('content',''))[1]]
