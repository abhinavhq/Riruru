import unittest
from types import SimpleNamespace
from riko.visemes import kokoro_cues


class KokoroTimingTests(unittest.TestCase):
    def test_vowels_pauses_and_length_marker(self):
        data = [SimpleNamespace(phoneme=p, start=a, end=b) for p,a,b in [
            ('m',0,.1),('a',.1,.2),('ː',.2,.3),(' ',.3,.4),('ɪ',.4,.5),('?',.5,.5)]]
        self.assertEqual(kokoro_cues(data), [
            {'name':'closed','start':0,'end':.1},
            {'name':'aa','start':.1,'end':.3},
            {'name':'closed','start':.3,'end':.4},
            {'name':'ih','start':.4,'end':.5}])


if __name__ == '__main__':
    unittest.main()
