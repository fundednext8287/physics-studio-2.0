import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from scripts.tts_backends import TTSBackendError, synthesize

class TTSBackendTests(unittest.TestCase):
    def test_unknown_backend_fails(self):
        with tempfile.TemporaryDirectory() as tmp, self.assertRaisesRegex(TTSBackendError,"Unsupported"):
            synthesize("hello",Path(tmp)/"out.wav","unknown")
    def test_piper_requires_model(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict("os.environ",{},clear=True):
            with self.assertRaisesRegex(TTSBackendError,"PIPER_MODEL"):
                synthesize("hello",Path(tmp)/"out.wav","piper")
    def test_piper_requires_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            model=Path(tmp)/"voice.onnx"; model.write_bytes(b"model")
            with patch("scripts.tts_backends.shutil.which",return_value=None):
                with self.assertRaisesRegex(TTSBackendError,"piper-tts"):
                    synthesize("hello",Path(tmp)/"out.wav","piper",piper_model=str(model))
    def test_kokoro_requires_dependencies_or_voice(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict("sys.modules",{"kokoro":None}):
            with self.assertRaises(TTSBackendError):
                synthesize("hello",Path(tmp)/"out.wav","kokoro")
    def test_ttsgen_requires_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch("scripts.tts_backends.shutil.which",return_value=None):
                with self.assertRaisesRegex(TTSBackendError,"ttsgen CLI"):
                    synthesize("hello",Path(tmp)/"out.wav","ttsgen")
if __name__=="__main__": unittest.main()
