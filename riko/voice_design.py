"""Optional ElevenLabs voice design and speech. Credentials stay server-side."""
import os
import re
import requests


def request(path, payload, audio=False):
    key = os.getenv('ELEVENLABS_API_KEY')
    if not key:
        raise ValueError('Set ELEVENLABS_API_KEY in .env and restart to enable cloud voice design.')
    response = requests.post('https://api.elevenlabs.io/v1/' + path, headers={'xi-api-key': key},
                             json=payload, timeout=75)
    if not response.ok:
        raise ValueError(f'ElevenLabs returned HTTP {response.status_code}. Check account permissions and credits.')
    return response.content if audio else response.json()


def design(body):
    description = body.get('description')
    if not isinstance(description, str) or not 20 <= len(description.strip()) <= 1000:
        raise ValueError('Describe the voice in 20 to 1000 characters.')
    result = request('text-to-voice/design', {'voice_description': description, 'auto_generate_text': True})
    return [{'id': p['generated_voice_id'], 'audio': p['audio_base_64']} for p in result['previews']]


def publish(body):
    name, description, identifier = (body.get(k, '') for k in ('name', 'description', 'id'))
    if not all(isinstance(v, str) for v in (name, description, identifier)) or not 1 <= len(name.strip()) <= 70 or not 20 <= len(description) <= 1000 or not re.fullmatch(r'[A-Za-z0-9_-]{1,120}', identifier):
        raise ValueError('Select a candidate and enter a voice name.')
    return request('text-to-voice', {'voice_name': name, 'voice_description': description,
                                     'generated_voice_id': identifier})['voice_id']


def speak(text, cfg):
    voice = cfg.get('eleven_voice', '')
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,120}', voice):
        raise ValueError('Select a saved ElevenLabs voice first.')
    return request('text-to-speech/' + voice, {'text': text, 'model_id': 'eleven_multilingual_v2'}, True)
