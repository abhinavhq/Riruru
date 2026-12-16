"""Installed Windows voices and isolated, bounded speech previews."""
import json
import subprocess
import sys
import asyncio


def list_windows_voices():
    if sys.platform != 'win32':
        return []
    script = "Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; try { @($s.GetInstalledVoices() | Where-Object { $_.Enabled -and $_.VoiceInfo.Gender -eq 'Female' } | ForEach-Object { @{name=$_.VoiceInfo.Name; language=$_.VoiceInfo.Culture.Name} }) | ConvertTo-Json -Compress } finally { $s.Dispose() }"
    try:
        result = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', script],
                                capture_output=True, timeout=20, check=True, creationflags=subprocess.CREATE_NO_WINDOW)
        data = json.loads(result.stdout.decode('utf-8-sig'))
        return data if isinstance(data, list) else [data]
    except (subprocess.SubprocessError, ValueError, OSError) as exc:
        raise RuntimeError('Could not list installed Windows voices.') from exc


def list_edge_voices():
    try:
        import edge_tts
        voices = asyncio.run(asyncio.wait_for(edge_tts.list_voices(), 15))
        return [{'name': v['ShortName'], 'language': v['Locale']} for v in voices if v.get('Gender') == 'Female']
    except Exception as exc:
        raise RuntimeError('Edge voice discovery failed. Install the companion extra and check your connection.') from exc


def preview(body, state):
    from riko import tts, runtime
    text = body.get('text')
    name = body.get('voice', '')
    if not isinstance(text, str) or not text.strip() or len(text) > 500:
        raise ValueError('Enter preview text between 1 and 500 characters.')
    provider = body.get('provider', 'windows')
    if provider not in {'windows', 'edge', 'kokoro'}:
        raise ValueError('Choose Windows, Edge or Kokoro for preview.')
    if state.get('offlineAI') and provider == 'edge':
        raise ValueError('Offline AI mode blocks cloud voice previews.')
    if provider == 'kokoro':
        from riko.voice_kokoro import voices as kokoro_voices
        voices = [{'name': v} for v in kokoro_voices()]
    else:
        voices = list_windows_voices() if provider == 'windows' else list_edge_voices()
    if not isinstance(name, str) or name not in [v['name'] for v in voices]:
        raise ValueError('Choose a voice from the available provider list.')
    key = {'windows': 'windows_voice', 'edge': 'edge_voice', 'kokoro': 'kokoro_voice'}[provider]
    settings = runtime.validate({key: name, 'voice_rate': body.get('rate', 0), 'voice_pitch': body.get('pitch', 0)})
    emotion = body.get('emotion','neutral')
    if emotion not in {'neutral','joy','affection','shyness','excitement','sadness','curiosity','tiredness'}:
        raise ValueError('Unknown preview emotion.')
    audio = tts.synthesize(text.strip(), {'tts': provider, 'offline_ai':state.get('offlineAI',False),
        'pronunciations':state.get('settings', {}).get('pronunciations', {}), **settings}, emotion=emotion)
    return audio, 'audio/mpeg' if provider == 'edge' else 'audio/wav'
