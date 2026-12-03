"""Validate and store short, permissioned GPT-SoVITS reference clips."""
import base64
import hashlib
import io
import re
import numpy as np
import soundfile as sf
from riko.config import ROOT

DIRECTORY = ROOT / '.riruru' / 'reference-audio'


def filename(identifier):
    if not isinstance(identifier, str) or not re.fullmatch('[0-9a-f]{64}', identifier):
        raise ValueError('Invalid reference recording ID.')
    return DIRECTORY / (identifier + '.wav')


def store(body):
    if body.get('authorized') is not True:
        raise ValueError('Confirm permission to use the recording.')
    encoded = body.get('wav')
    if not isinstance(encoded, str) or len(encoded) > 900000:
        raise ValueError('Choose a short mono WAV recording.')
    raw = base64.b64decode(encoded, validate=True)
    with sf.SoundFile(io.BytesIO(raw)) as source:
        if source.format != 'WAV' or source.channels != 1 or source.samplerate != 24000 or not 72000 <= len(source) <= 240000:
            raise ValueError('Reference must be 3–10 seconds of mono 24 kHz WAV audio.')
        samples = source.read(dtype='float32')
    rms = float(np.sqrt(np.mean(samples ** 2)))
    if not np.isfinite(samples).all() or rms < .001:
        raise ValueError('The clip is silent or invalid.')
    identifier = hashlib.sha256(raw).hexdigest()
    DIRECTORY.mkdir(parents=True, exist_ok=True)
    filename(identifier).write_bytes(raw)
    return {'id': identifier, 'seconds':len(samples)/24000, 'rms':round(rms,4),
            'clipped':float(np.mean(np.abs(samples) >= .999)) > .001}
