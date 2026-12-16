"""Explicit local AI configuration; web tools remain separate user actions."""

LOCAL_VOICES = frozenset({'windows', 'kokoro'})


def check_model(cfg):
    """Fail before startup if the local Ollama server or selected model is absent."""
    import requests

    model = cfg['ollama_model'].strip()
    try:
        with requests.Session() as session:
            session.trust_env = False
            response = session.get('http://127.0.0.1:11434/api/tags', timeout=(2, 4))
            response.raise_for_status()
            names = {item.get('name') for item in response.json().get('models', [])}
    except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
        raise ValueError('Ollama is unavailable. Start Ollama locally and install the configured text model.') from exc
    if model not in names:
        raise ValueError(f'Ollama model {model!r} is not installed. Run: ollama pull {model}')


def configure(cfg, *, asr=None, tts=None, live=False):
    if live:
        raise ValueError('--offline-ai cannot use Gemini Live.')
    if asr not in {None, 'local'}:
        raise ValueError('--offline-ai requires --asr local.')
    if tts not in {None, *LOCAL_VOICES}:
        raise ValueError('--offline-ai supports only Windows or Kokoro voice.')
    model = cfg.get('ollama_model')
    if not isinstance(model, str) or not model.strip():
        raise ValueError('Set ollama_model to an installed local Ollama text model in character_config.yaml.')
    cfg.update(offline_ai=True, llm_provider='ollama', asr='local',
               tts=tts or 'windows', grounded_search=False)
    return cfg


def require_local(cfg, service):
    """Reject a late provider switch before voice or text leaves the process."""
    if cfg.get('offline_ai'):
        raise ValueError(f'Offline AI mode blocks cloud {service}. Restart without --offline-ai to use it.')
