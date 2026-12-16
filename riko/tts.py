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
    if cfg['tts'] == 'elevenlabs':
        need_key('ELEVENLABS_API_KEY', 'ElevenLabs voice')
        return
    if cfg['tts'] == 'kokoro':
        from riko.voice_kokoro import available
        available()
        return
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
    if cfg.get("reference_id"):
        from riko.voice_reference import filename
        ref_audio = filename(cfg["reference_id"])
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


def synthesize(text, cfg, *, emotion="neutral"):
    """Return encoded audio without modifying the active conversation clip."""
    if cfg.get('offline_ai') and cfg['tts'] not in {'windows', 'kokoro'}:
        from riko.offline_ai import require_local
        require_local(cfg, 'voice')
    if cfg.get("voice_adapt") is False:
        emotion = "neutral"
    dictionary = cfg.get("pronunciations") or {}
    if dictionary:
        words = "|".join(re.escape(word) for word in sorted(dictionary, key=len, reverse=True))
        text = re.sub(r"(?<!\w)(?:" + words + r")(?!\w)", lambda match: dictionary[match[0]], text)
    if cfg["tts"] == "elevenlabs":
        from riko.voice_design import speak as eleven_speak
        return eleven_speak(text, cfg)
    if cfg["tts"] == "kokoro":
        from riko.voice_kokoro import synthesize as kokoro_synthesize
        audio = kokoro_synthesize(text, cfg, emotion)
    elif cfg["tts"] == "windows":
        audio = _windows(text, emotion, cfg)
    elif cfg["tts"] in {"cartesia", "edge"}:
        audio = _cloud_voice(text, cfg, emotion)
    elif cfg["tts"] == "fish":
        audio = _fish(text, cfg["fish"])
    elif cfg["tts"] == "sovits":
        settings = dict(cfg["sovits"])
        language = cfg.get("speech_language")
        if language:
            settings["text_lang"] = language
        if cfg.get("reference_id"):
            from riko.voice_reference import filename
            settings.update(ref_audio_path=str(filename(cfg["reference_id"])), prompt_text=cfg.get("reference_text",""),
                            prompt_lang=cfg.get("reference_language","en"))
        audio = _sovits(text, settings)
    else:
        raise ValueError('Unsupported voice provider: ' + str(cfg['tts']))

    return audio


def speak(text, cfg, *, emotion="neutral", destination=None):
    """Make her say `text`. Returns the path of the WAV file."""
    audio = synthesize(text, cfg, emotion=emotion)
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

    destination = destination or VOICE_FILE
    destination.parent.mkdir(parents=True, exist_ok=True)
    sf.write(destination, data, sample_rate)
    sidecar = Path(str(destination)+'.visemes.json')
    cues = getattr(audio, 'visemes', [])
    if cues:
        import json
        sidecar.write_text(json.dumps(cues), encoding='utf-8')
    else:
        sidecar.unlink(missing_ok=True)
    print(f"[tts] {cfg['tts']}: {len(data) / sample_rate:.1f}s of audio")
    return destination


def play_sentences(text, cfg, emotion, stop, play):
    """Synthesize one sentence ahead while the previous clip is playing."""
    from concurrent.futures import ThreadPoolExecutor
    from uuid import uuid4
    if not text.strip() or stop.is_set():
        return
    segments = iter(re.split(r'(?<=[.!?。！？])\s+(?=\S)', text.strip()))
    folder = VOICE_FILE.parent
    executor = ThreadPoolExecutor(max_workers=1)
    paths = []

    def queue(sentence):
        path = folder / (uuid4().hex + '.wav')
        paths.append(path)
        return executor.submit(speak, sentence, cfg, emotion=emotion, destination=path)

    try:
        sentence = next(segments)
        pending = queue(sentence)
        while not stop.is_set():
            path = pending.result()
            if stop.is_set():
                break
            following = next(segments, None)
            if following is not None:
                pending = queue(following)
            play(sentence, path, stop)
            if following is None:
                break
            sentence = following
    finally:
        executor.shutdown(wait=True, cancel_futures=True)
        for path in paths:
            path.unlink(missing_ok=True)
            Path(str(path)+'.visemes.json').unlink(missing_ok=True)


def _cloud_voice(text, cfg, emotion):
    from riko.behavior import delivery
    rate, _ = delivery(emotion, cfg)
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
            raise RuntimeError("Cartesia returned invalid audio; the selected voice was not changed.")
        except requests.RequestException as exc:
            raise RuntimeError(f"Cartesia is unavailable ({type(exc).__name__}); check your connection and credentials.") from exc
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
        raise RuntimeError(f"Edge speech is unavailable ({type(exc).__name__}); install edge-tts and check the selected voice and connection.") from exc
    raise RuntimeError("Edge returned no audio. Check the selected voice and connection.")


class TimedAudio(bytes):
    """Encoded audio with optional engine-produced articulation timestamps."""
    def __new__(cls, data, visemes):
        result = super().__new__(cls, data)
        result.visemes = visemes
        return result


def _windows(text, emotion="neutral", cfg=None):
    """Render with the installed SAPI voice for speaker and avatar playback."""
    text = re.sub(r'https?://\S+', '', text)
    text = re.sub(r'[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]', '', text)
    text = ' '.join(text.split()) or "I'm here, senpai."
    from riko.behavior import delivery
    rate, pitch = delivery(emotion, cfg or {})
    rate = max(-10, min(10, rate + (cfg or {}).get("voice_rate", 0)))
    pitch = max(-10, min(10, pitch + (cfg or {}).get("voice_pitch", 0)))
    script = r"""
$ErrorActionPreference = 'Stop'
$text = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($env:RIRURU_SPEECH_TEXT))
[Console]::Error.WriteLine('Initializing Windows speech')
Add-Type -AssemblyName System.Speech
$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer
$subscription = $null
try {
    $subscription = Register-ObjectEvent -InputObject $voice -EventName VisemeReached -SourceIdentifier RiruruViseme
} catch {
    [Console]::Error.WriteLine('Viseme timing unavailable; using audio-driven articulation')
}
[Console]::Error.WriteLine('Selecting installed voice')
$femaleVoices = $voice.GetInstalledVoices() | Where-Object { $_.Enabled -and $_.VoiceInfo.Gender -eq 'Female' }
$selected = $femaleVoices | Sort-Object @{Expression = { $_.VoiceInfo.Name -notlike '*ZIRA*' }} |
    Select-Object -First 1
if ($env:RIRURU_WINDOWS_VOICE) {
    $selected = $femaleVoices | Where-Object { $_.VoiceInfo.Name -eq $env:RIRURU_WINDOWS_VOICE } | Select-Object -First 1
}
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
    $events = @(Get-Event -SourceIdentifier RiruruViseme -ErrorAction SilentlyContinue | ForEach-Object {
        $v = $_.SourceEventArgs
        @{id=[int]$v.Viseme; start=$v.AudioPosition.TotalSeconds; duration=$v.Duration.TotalSeconds}
    })
    [IO.File]::WriteAllText($env:RIRURU_SPEECH_CUES, (ConvertTo-Json -InputObject $events -Compress))
    [Console]::Error.WriteLine('Voice rendered')
} finally {
    Unregister-Event -SourceIdentifier RiruruViseme -ErrorAction SilentlyContinue
    Remove-Event -SourceIdentifier RiruruViseme -ErrorAction SilentlyContinue
    $voice.Dispose()
}
"""
    with TemporaryDirectory(prefix="riruru-speech-") as folder:
        wav = Path(folder) / "speech.wav"
        env = {
            **os.environ,
            "RIRURU_SPEECH_TEXT": base64.b64encode(text.encode("utf-8")).decode("ascii"),
            "RIRURU_SPEECH_WAV": str(wav),
            "RIRURU_SPEECH_CUES": str(wav.with_suffix('.json')),
            "RIRURU_SPEECH_RATE": str(rate),
            "RIRURU_SPEECH_PITCH": str(pitch),
            "RIRURU_WINDOWS_VOICE": (cfg or {}).get("windows_voice", ""),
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
        import json
        mapping = ['closed','aa','aa','oh','ee','ih','ih','ou','oh','aa','oh','aa','aa','ou','ih','ih','oh','ih','ee','ih','aa','closed']
        cues = []
        try:
            raw = json.loads(wav.with_suffix('.json').read_text(encoding='utf-8-sig'))
            for event in raw:
                index, start, duration = int(event['id']), float(event['start']), float(event['duration'])
                if 0 <= index < len(mapping) and start >= 0 and duration > 0:
                    cues.append({'name': mapping[index], 'start': start, 'end': start+duration})
        except (OSError, ValueError, KeyError, TypeError):
            cues = []
        cues.sort(key=lambda cue: cue['start'])
        return TimedAudio(wav.read_bytes(), cues)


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
