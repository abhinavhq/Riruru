import base64,io,unittest,tempfile
from pathlib import Path
from unittest.mock import patch
import numpy as np
import soundfile as sf
from riko import voice_reference

class ReferenceTests(unittest.TestCase):
    def test_authorized_audio_roundtrip(self):
        stream=io.BytesIO()
        sf.write(stream,np.sin(np.arange(72000)*.1)*.3,24000,format='WAV')
        body={'wav':base64.b64encode(stream.getvalue()).decode(),'authorized':True}
        with tempfile.TemporaryDirectory() as folder,patch.object(voice_reference,'DIRECTORY',Path(folder)):
            result=voice_reference.store(body)
            self.assertEqual(voice_reference.filename(result['id']).read_bytes(),stream.getvalue())
            self.assertEqual(result['seconds'],3)
            body['authorized']=False
            with self.assertRaises(ValueError):voice_reference.store(body)
