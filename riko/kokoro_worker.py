"""Private newline-JSON worker for Kokoro's supported Python runtime."""
import base64
import contextlib
import io
import json
import sys
from visemes import kokoro_cues


def main():
    output = sys.stdout
    with contextlib.redirect_stdout(sys.stderr):
        from kokoro_onnx import Kokoro
        import soundfile as sf
        model = Kokoro(sys.argv[1], sys.argv[2])
        voices = [str(v) for v in model.get_voices() if str(v).startswith(('af_', 'bf_'))]
        for line in sys.stdin:
            try:
                request = json.loads(line)
                if request['action'] == 'voices':
                    response = {'voices': voices}
                elif request['action'] == 'synthesize':
                    voice = request['voice']
                    if voice not in voices:
                        raise ValueError('Unknown female voice')
                    samples, rate, timings = model.create_timed(request['text'], voice=voice, speed=max(.7, min(1.3, float(request['speed']))), lang='en-gb' if voice.startswith('bf_') else 'en-us')
                    wav = io.BytesIO()
                    sf.write(wav, samples, rate, format='WAV')
                    response = {'wav': base64.b64encode(wav.getvalue()).decode('ascii'), 'visemes': kokoro_cues(timings)}
                else:
                    raise ValueError('Unknown voice action')
            except Exception as exc:
                response = {'error': f'{type(exc).__name__}: {exc}'}
            output.write(json.dumps(response) + '\n')
            output.flush()


if __name__ == '__main__':
    main()
