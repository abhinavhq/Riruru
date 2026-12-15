"""Map Kokoro's timed IPA phonemes to the five VRM mouth shapes."""

VOWELS = {
    **dict.fromkeys('aɑɐæʌɒ', 'aa'),
    **dict.fromkeys('eɛɜəɘ', 'ee'),
    **dict.fromkeys('iɪɨʏy', 'ih'),
    **dict.fromkeys('oɔɞ', 'oh'),
    **dict.fromkeys('uʊʉɯ', 'ou'),
}


def kokoro_cues(timings):
    cues = []
    for timing in timings:
        phoneme = timing.phoneme
        start, end = float(timing.start), float(timing.end)
        if end <= start or start < 0:
            continue
        if phoneme in {'ː', 'ˑ'} and cues:
            cues[-1]['end'] = end
            continue
        name = VOWELS.get(phoneme)
        if name is None and phoneme in {'m', 'p', 'b', ' ', ',', '.', '!', '?', ';', ':'}:
            name = 'closed'
        if name:
            cues.append({'name': name, 'start': start, 'end': end})
    return cues
