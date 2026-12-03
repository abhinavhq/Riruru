"""Her voice: turn her reply into a WAV file.

tts: sovits -> GPT-SoVITS API running on your PC
tts: fish   -> Fish Audio online
"""
import asyncio
import base64
import io
import os
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory, TemporaryFile

import requests
import soundfile as sf

from riko import emotions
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
    if cfg["tts"] in {"cartesia", "edge"}:
        if cfg["tts"] == "cartesia":
            need_key("CARTESIA_API_KEY", "tts: cartesia")
            need_key("CARTESIA_VOICE_ID", "tts: cartesia")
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


def speak(text, cfg, *, emotion="neutral"):
    """Make her say `text`. Returns the path of the WAV file."""
    if cfg["tts"] == "windows":
        audio = _windows(text, emotion, cfg)
    elif cfg["tts"] in {"cartesia", "edge"}:
        audio = _cloud_voice(text, cfg, emotion)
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


def _cloud_voice(text, cfg, emotion):
    rate, _ = emotions.voice(emotion)
    if cfg["tts"] == "cartesia":
        try:
            response = requests.post(
                "https://api.cartesia.ai/tts/bytes",
                headers={"Authorization": f"Bearer {os.getenv('CARTESIA_API_KEY')}",
                         "Cartesia-Version": "2025-04-16"},
                json={"model_id": cfg.get("cartesia_model", "sonic-2"), "transcript": text,
                      "voice": {"mode": "id", "id": os.getenv("CARTESIA_VOICE_ID")},
                      "output_format": {"container": "wav", "encoding": "pcm_s16le", "sample_rate": 24000},
                      "generation_config": {"speed": max(0.8, min(1.25, 1 + rate * 0.06))}},
                timeout=10,
            )
            response.raise_for_status()
            if response.content.startswith(b"RIFF") and response.content[8:12] == b"WAVE":
                return response.content
            print("[tts] Cartesia returned invalid audio. Trying Edge.")
        except requests.RequestException as exc:
            print(f"[tts] Cartesia unavailable ({type(exc).__name__}). Trying Edge.")
    try:
        import edge_tts

        async def speech():
            voice = edge_tts.Communicate(text, cfg.get("edge_voice") or "en-US-JennyNeural",
                                         rate=f"{rate * 6 + cfg.get('voice_rate', 0) * 3:+d}%",
                                         pitch=f"{cfg.get('voice_pitch', 0) * 4:+d}Hz")
            return b"".join([chunk["data"] async for chunk in voice.stream() if chunk["type"] == "audio"])

        audio = asyncio.run(asyncio.wait_for(speech(), 12))
        if audio:
            return audio
    except Exception as exc:
        print(f"[tts] Edge unavailable ({type(exc).__name__}).")
    if sys.platform == "win32":
        return _windows(text, emotion, cfg)
    raise RuntimeError("Cloud speech is unavailable. Install edge-tts or choose another voice.")


def _windows(text, emotion="neutral", cfg=None):
    """Render with the installed SAPI voice for speaker and avatar playback."""
    text = re.sub(r'https?://\S+', '', text)
    text = re.sub(r'[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]', '', text)
    text = ' '.join(text.split()) or "I'm here, senpai."
    rate, pitch = emotions.voice(emotion)
    rate = max(-10, min(10, rate + (cfg or {}).get("voice_rate", 0)))
    pitch = max(-10, min(10, pitch + (cfg or {}).get("voice_pitch", 0)))
    script = r"""
$ErrorActionPreference = 'Stop'
$text = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($env:RIRURU_SPEECH_TEXT))
[Console]::Error.WriteLine('Initializing Windows speech')
Add-Type -AssemblyName System.Speech
$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer
[Console]::Error.WriteLine('Selecting installed voice')
$femaleVoices = $voice.GetInstalledVoices() | Where-Object { $_.Enabled -and $_.VoiceInfo.Gender -eq 'Female' }
$selected = $femaleVoices | Sort-Object @{Expression = { $_.VoiceInfo.Name -notlike '*ZIRA*' }} |
    Select-Object -First 1
if (-not $selected) {
    throw 'No desktop female speech voice is installed in Windows.'
}
$voice.SelectVoice($selected.VoiceInfo.Name)
$voice.Rate = [int]$env:RIRURU_SPEECH_RATE
$escaped = [Security.SecurityElement]::Escape($text)
$pitchPercent = [int]([Math]::Round(([Math]::Pow(2, [int]$env:RIRURU_SPEECH_PITCH / 12.0) - 1) * 100))
$pitchValue = if ($pitchPercent -ge 0) { '+' + $pitchPercent + '%' } else { '' + $pitchPercent + '%' }
$language = $selected.VoiceInfo.Culture.Name
$styled = '<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="' + $language + '"><prosody pitch="' + $pitchValue + '">' + $escaped + '</prosody></speak>'
try {
    $voice.SetOutputToWaveFile($env:RIRURU_SPEECH_WAV)
    [Console]::Error.WriteLine('Rendering voice')
    $voice.SpeakSsml($styled)
    [Console]::Error.WriteLine('Voice rendered')
} finally {
    $voice.Dispose()
}
"""
    with TemporaryDirectory(prefix="riruru-speech-") as folder:
        wav = Path(folder) / "speech.wav"
        env = {
            **os.environ,
            "RIRURU_SPEECH_TEXT": base64.b64encode(text.encode("utf-8")).decode("ascii"),
            "RIRURU_SPEECH_WAV": str(wav),
            "RIRURU_SPEECH_RATE": str(rate),
            "RIRURU_SPEECH_PITCH": str(pitch),
        }
        # File-backed diagnostics avoid waiting on inherited pipe handles from
        # speech/COM child processes after PowerShell has finished writing the WAV.
        with TemporaryFile() as diagnostic:
            try:
                result = subprocess.run(
                    ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
                    env=env, stdout=subprocess.DEVNULL, stderr=diagnostic, timeout=20,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
            except subprocess.TimeoutExpired as exc:
                diagnostic.seek(0)
                progress = diagnostic.read().decode("utf-8", "replace").strip()
                raise RuntimeError("[tts] Windows speech timed out. " + progress) from exc
            if result.returncode:
                diagnostic.seek(0)
                error = diagnostic.read().decode("utf-8", "replace").strip()
                raise RuntimeError(f"[tts] Windows speech failed: {error}")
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
