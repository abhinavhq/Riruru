"""Emotion presets shared by Riruru's voice and avatar."""
import re

# Expression weights, head tilt and pitch, gaze direction, posture, voice rate and pitch.
_PRESETS = {
    "neutral": ({}, 0, 0, 0, 0, 0, 2, 4),
    "joy": ({"happy": .84}, .08, -.05, 0, -.03, -.035, 3, 6),
    "amusement": ({"happy": .72, "relaxed": .15}, -.12, .03, .10, 0, -.025, 3, 5),
    "excitement": ({"happy": .65, "surprised": .30}, .03, -.09, 0, -.05, -.075, 4, 7),
    "affection": ({"happy": .48, "relaxed": .34}, .12, .03, 0, .04, -.045, 0, 4),
    "gratitude": ({"happy": .54, "relaxed": .28}, .045, .09, 0, .08, .025, 1, 4),
    "pride": ({"happy": .44}, -.045, -.115, -.07, -.025, -.10, 2, 3),
    "hope": ({"happy": .36, "relaxed": .22}, .035, -.085, .09, -.09, -.03, 2, 5),
    "relief": ({"relaxed": .74, "happy": .20}, -.05, .055, 0, .08, .06, 0, 3),
    "calm": ({"relaxed": .52}, .025, .015, 0, .015, .025, 0, 3),
    "curiosity": ({"surprised": .22, "happy": .14}, .145, .035, .13, -.05, -.035, 2, 5),
    "confusion": ({"surprised": .25, "sad": .16}, -.15, .07, -.20, .06, .02, 1, 4),
    "surprise": ({"surprised": .78}, -.025, -.14, 0, -.08, .075, 3, 7),
    "awe": ({"surprised": .54, "happy": .18}, .075, -.12, .06, -.12, .025, 0, 6),
    "shyness": ({"happy": .32, "sad": .15}, .14, .09, .22, .13, .065, 0, 5),
    "embarrassment": ({"happy": .25, "sad": .30}, -.13, .145, -.22, .14, .085, 1, 5),
    "sadness": ({"sad": .75}, -.055, .13, -.10, .14, .10, -1, 2),
    "grief": ({"sad": .92, "relaxed": .08}, .075, .19, 0, .18, .13, -2, 1),
    "disappointment": ({"sad": .48, "relaxed": .25}, -.05, .09, .16, .12, .09, 0, 2),
    "regret": ({"sad": .56}, .04, .135, -.08, .15, .08, -1, 2),
    "guilt": ({"sad": .62, "relaxed": .10}, -.09, .16, .18, .15, .095, 0, 2),
    "worry": ({"sad": .36, "surprised": .23}, -.07, .07, -.14, .08, .055, 1, 4),
    "fear": ({"surprised": .52, "sad": .27}, -.025, -.025, .17, -.02, .09, 2, 5),
    "anger": ({"angry": .78}, .015, .085, 0, 0, -.065, 2, 1),
    "annoyance": ({"angry": .43, "relaxed": .14}, -.09, .035, -.18, .02, -.035, 1, 2),
    "disgust": ({"angry": .44, "sad": .12}, .095, -.08, .19, -.03, .09, 0, 2),
    "envy": ({"angry": .31, "sad": .23}, -.05, .055, -.22, .02, .03, 1, 2),
    "boredom": ({"relaxed": .63}, -.12, .045, -.21, .08, .09, 0, 2),
    "tiredness": ({"relaxed": .75, "sad": .12}, .075, .14, .06, .14, .125, -2, 2),
}

_ALIASES = {
    "happy": "joy", "excited": "excitement", "sad": "sadness", "angry": "anger",
    "surprised": "surprise", "tired": "tiredness", "bored": "boredom", "shy": "shyness",
    "embarrassed": "embarrassment", "curious": "curiosity", "annoyed": "annoyance",
    "scared": "fear", "worried": "worry", "grateful": "gratitude", "loving": "affection",
}
_TAG = re.compile(r"^\[emotion:\s*([a-z]+)\]\s*", re.I)
PREVIEW_PROMPT = (
    "Start the response with exactly one emotion tag, for example [emotion: joy]. "
    "Choose the emotion Riruru should express, using gentle empathy for anything difficult. "
    "Respond normally after the tag. Valid emotions: " + ", ".join(_PRESETS) + "."
)


def split_reply(text):
    """Strip the display tag before speech, printing or saving conversation history."""
    match = _TAG.match(text)
    if not match:
        return text, "neutral"
    emotion = match[1].casefold()
    return text[match.end():], emotion if emotion in _PRESETS else "neutral"


def command(text):
    cleaned = text.casefold().strip().rstrip(".!?")
    if cleaned in {"show emotions", "list emotions", "what emotions can you show"}:
        print("Riruru emotions: " + ", ".join(_PRESETS))
        return "I printed my emotions, senpai. Try saying, show joy.", "joy"
    if cleaned in {"laugh", "giggle", "give me a giggle"}:
        return "Hehe. You got me smiling, senpai.", "amusement"
    match = re.fullmatch(r"(?:show (?:the emotion )?|act |preview emotion )([a-z]+)", cleaned)
    if match:
        name = _ALIASES.get(match[1], match[1])
        if name in _PRESETS:
            samples = {
                "joy": "That made my day, senpai!", "sadness": "I'm a little down today, senpai.",
                "surprise": "Oh! I didn't see that coming.", "shyness": "Oh, um... hi, senpai.",
                "tiredness": "I think I could use a little rest.", "neutral": "Back to myself, senpai.",
            }
            return samples.get(name, f"Here's how I express {name}, senpai."), name
    return None


def avatar(name):
    face, tilt, pitch, gaze_x, gaze_y, posture, _, _ = _PRESETS.get(name, _PRESETS["neutral"])
    return dict(name=name, face=face, tilt=tilt, pitch=pitch, gazeX=gaze_x, gazeY=gaze_y, posture=posture)


def voice(name):
    return _PRESETS.get(name, _PRESETS["neutral"])[-2:]


def user_mood(text):
    match = re.search(r"\b(?:i am|i'm|i feel|feeling)\s+(?:so |very |a little )?"
                      r"(happy|sad|angry|anxious|tired|lonely|excited|worried|bored)\b", text, re.I)
    if match:
        return match[1].lower()
    try:
        from textblob import TextBlob
    except ImportError:
        return None
    score = TextBlob(text).sentiment.polarity
    return "probably positive" if score >= .35 else "probably negative" if score <= -.35 else None
