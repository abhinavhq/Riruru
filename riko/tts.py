"""Her voice: turn her reply into a WAV file.

tts: sovits -> GPT-SoVITS API running on your PC
tts: fish   -> Fish Audio online
"""
import base64
import io
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import requests
import soundfile as sf

from riko.config import ROOT, need_key

VOICE_FILE = ROOT / "client" / "audio" / "riko.wav"  # inside client/ so the avatar page can load it

# GPT-SoVITS can take several seconds to answer its very first request
# (model load, reference-audio prep). 3 s is too tight — give it room.
_HEALTH_TIMEOUT = 15


def check(cfg):
    if cfg["tts"] == "windows":
        if sys.platform != "win32":
            sys.exit("[setup] Windows speech requires Windows. Select --tts sovits or --tts fish.")
        return
    if cfg["tts"] == "fish":
        need_key("FISH_API_KEY", "tts: fish")
        return

    ref_audio = ROOT / cfg["sovits"]["ref_audio_path"]
    if not ref_audio.exists():
        sys.exit(f"[setup] Voice sample not found: {ref_audio}")

    try:
        requests.head(cfg["sovits"]["url"], timeout=_HEALTH_TIMEOUT)
    except requests.ConnectionError:
        sys.exit(
            f"[setup] GPT-SoVITS is not running at {cfg['sovits']['url']}.\n"
            f"        Start its API first in your GPT-SoVITS folder:\n"
            f"          python api_v2.py -a 127.0.0.1 -p 9880\n"
            f"        (or run Riruru with --tts fish to use Fish Audio)."
        )
    except requests.Timeout:
        # The server accepted the connection but was too busy to answer the
        # probe in time. The real /tts POST has a 120 s budget, so keep going —
        # the first utterance may just take a little longer.
        print(
            f"[setup] GPT-SoVITS at {cfg['sovits']['url']} did not answer the health "
            f"probe within {_HEALTH_TIMEOUT}s — continuing anyway (it may still be "
            f"loading)."
        )
        return

    print(f"[setup] GPT-SoVITS is running at {cfg['sovits']['url']}")


def speak(text, cfg):
    """Make her say `text`. Returns the path of the WAV file."""
    if cfg["tts"] == "windows":
        audio = _windows(text)
    elif cfg["tts"] == "fish":
        audio = _fish(text, cfg["fish"])
    else:
        audio = _sovits(text, cfg["sovits"])

    # Re-save through soundfile: Fish's WAV header claims the clip is hours
    # long, and browsers believe it and never fire "ended". This fixes it.
    try:
        data, sample_rate = sf.read(io.BytesIO(audio))
    except Exception as exc:
        # A TTS server can return 200 with a JSON error body instead of audio.
        preview = audio[:200].decode("utf-8", "replace") if audio else "<empty>"
        raise RuntimeError(
            f"[tts] {cfg['tts']} returned something that isn't valid WAV audio.\n"
            f"      First bytes: {preview!r}"
        ) from exc

    if len(data) == 0:
        raise RuntimeError(f"[tts] {cfg['tts']} returned an empty audio clip.")

    VOICE_FILE.parent.mkdir(parents=True, exist_ok=True)
    sf.write(VOICE_FILE, data, sample_rate)
    print(f"[tts] {cfg['tts']}: {len(data) / sample_rate:.1f}s of audio")
    return VOICE_FILE


def _windows(text):
    """Render with the installed SAPI voice for speaker and avatar playback."""
    script = r"""
$ErrorActionPreference = 'Stop'
$text = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($env:RIRURU_SPEECH_TEXT))
$voice = New-Object -ComObject SAPI.SpVoice
$voicePath = 'SOFTWARE\Microsoft\Speech\Voices\Tokens'
$femaleVoices = Get-ChildItem -LiteralPath "HKLM:\$voicePath" | Where-Object {
    (Get-ItemProperty -LiteralPath ($_.PSPath + '\Attributes') -ErrorAction SilentlyContinue).Gender -eq 'Female'
}
$selected = $femaleVoices | Sort-Object @{Expression = { $_.PSChildName -notlike '*ZIRA*' }} |
    Select-Object -First 1
if (-not $selected) {
    throw 'No desktop female speech voice is installed in Windows.'
}
$token = New-Object -ComObject SAPI.SpObjectToken
$token.SetId($selected.Name)
$voice.Voice = $token
$voice.Rate = 1
$escaped = [Security.SecurityElement]::Escape($text)
$styled = '<pitch absmiddle="2">' + $escaped + '</pitch>'
$file = New-Object -ComObject SAPI.SpFileStream
$file.Open($env:RIRURU_SPEECH_WAV, 3, $false)
try {
    $voice.AudioOutputStream = $file
    $voice.Speak($styled, 8) | Out-Null
} finally {
    $file.Close()
}
"""
    with TemporaryDirectory(prefix="riruru-speech-") as folder:
        wav = Path(folder) / "speech.wav"
        env = {
            **os.environ,
            "RIRURU_SPEECH_TEXT": base64.b64encode(text.encode("utf-8")).decode("ascii"),
            "RIRURU_SPEECH_WAV": str(wav),
        }
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
            env=env, capture_output=True, text=True, errors="replace", timeout=45,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        if result.returncode:
            raise RuntimeError(f"[tts] Windows speech failed: {result.stderr.strip()}")
        return wav.read_bytes()


def _sovits(text, s):
    response = requests.post(
        s["url"],
        json={
            "text": text,
            "text_lang": s["text_lang"],
            "ref_audio_path": str(ROOT / s["ref_audio_path"]),  # GPT-SoVITS needs the full path
            "prompt_text": s["prompt_text"],
            "prompt_lang": s["prompt_lang"],
        },
        timeout=120,
    )
    response.raise_for_status()
    return response.content


def _fish(text, f):
    body = {"text": text, "format": "wav"}
    if f["voice_id"]:
        body["reference_id"] = f["voice_id"]
    response = requests.post(
        "https://api.fish.audio/v1/tts",
        headers={
            "Authorization": f"Bearer {os.getenv('FISH_API_KEY')}",
            "model": f["model"],
        },
        json=body,
        timeout=120,
    )
    response.raise_for_status()
    return response.content


if __name__ == "__main__":
    # Test her voice on its own: uv run python -m riko.tts   (add --fish for Fish Audio)
    from riko.config import load_config

    cfg = load_config()
    if "--fish" in sys.argv:
        cfg["tts"] = "fish"
    check(cfg)
    print("Wrote", speak("If you can hear this, my voice is set up correctly.", cfg))
