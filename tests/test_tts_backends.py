import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.tts_backends import TTSBackendError, synthesize


class TTSBackendTests(unittest.TestCase):
    def test_unknown_backend_fails_clearly(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(TTSBackendError, "Unsupported"):
                synthesize("hello", Path(tmp) / "out.wav", backend="unknown")

    def test_piper_requires_explicit_model(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict("os.environ", {}, clear=True):
            with self.assertRaisesRegex(TTSBackendError, "PIPER_MODEL"):
                synthesize("hello", Path(tmp) / "out.wav", backend="piper")

    def test_piper_requires_installed_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            model = Path(tmp) / "voice.onnx"
            model.write_bytes(b"model")
            with patch("scripts.tts_backends.shutil.which", return_value=None):
                with self.assertRaisesRegex(TTSBackendError, "Piper CLI"):
                    synthesize("hello", Path(tmp) / "out.wav", backend="piper", piper_model=str(model))

    def test_kokoro_requires_voice_selection(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict("os.environ", {}, clear=True):
            with patch.dict("sys.modules", {"kokoro": None}):
                with self.assertRaises(TTSBackendError):
                    synthesize("hello", Path(tmp) / "out.wav", backend="kokoro")

    def test_ttsgen_requires_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch("scripts.tts_backends.shutil.which", return_value=None):
                with self.assertRaisesRegex(TTSBackendError, "ttsgen CLI"):
                    synthesize("hello", Path(tmp) / "out.wav", backend="ttsgen")


if __name__ == "__main__":
    unittest.main()
