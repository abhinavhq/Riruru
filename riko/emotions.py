"""Emotion presets shared by Riruru's voice and avatar."""
import json
import re
from pathlib import Path

# Expression weights, head tilt and pitch, gaze direction, posture, voice rate and pitch.
_PRESETS = json.loads((Path(__file__).resolve().parents[1] / "client" / "studio" / "emotions.json").read_text(encoding="utf-8"))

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
    return tuple(_PRESETS.get(name, _PRESETS["neutral"])[-2:])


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
