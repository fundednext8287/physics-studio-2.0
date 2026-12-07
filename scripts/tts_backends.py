"""Optional local TTS adapters for Physics Studio.

No cloud API is used by Kokoro or Piper. Models are downloaded/cached by their
respective packages or supplied explicitly. Edge TTS remains the compatibility
fallback in the video builder; this module does not silently switch providers.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any


class TTSBackendError(RuntimeError):
    """Raised when an explicitly selected TTS backend cannot synthesize."""


def synthesize(
    text: str,
    output_path: str | Path,
    backend: str = "kokoro",
    *,
    voice: str | None = None,
    speed: float = 1.0,
    piper_model: str | None = None,
) -> dict[str, Any]:
    """Synthesize speech to WAV and return measured backend metadata.

    Supported backends:
      - kokoro: offline Kokoro-82M; Hindi uses lang_code='h', English 'a'.
      - piper: offline Piper CLI; requires a compatible local .onnx voice model.
      - ttsgen: optional wachawo wrapper CLI; explicitly selects an installed engine.
    """
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    backend = backend.strip().lower()

    try:
        if backend == "kokoro":
            _kokoro(text, target, voice or os.getenv("KOKORO_VOICE"), speed)
        elif backend == "piper":
            model = piper_model or os.getenv("PIPER_MODEL")
            if not model:
                raise TTSBackendError("Piper requires PIPER_MODEL pointing to a licensed local .onnx voice model.")
            _piper(text, target, model, speed)
        elif backend == "ttsgen":
            engine = os.getenv("TTSGEN_ENGINE", "kokorotts")
            command = shutil.which("ttsgen")
            if not command:
                raise TTSBackendError("ttsgen CLI is not installed. Install wachawo/text-to-speech and its chosen offline engine.")
            subprocess.run([command, text, "-e", engine, "-f", str(target)], check=True, capture_output=True, text=True)
        else:
            raise TTSBackendError(f"Unsupported offline TTS backend: {backend}")

        if not target.is_file() or target.stat().st_size < 1000:
            raise TTSBackendError(f"{backend} produced no usable audio file.")
        return {
            "backend": backend,
            "voice": voice or os.getenv("KOKORO_VOICE") or os.getenv("PIPER_VOICE"),
            "duration_seconds": round(time.perf_counter() - started, 3),
            "output_bytes": target.stat().st_size,
            "api_key_required": False,
            "credits_required": False,
        }
    except TTSBackendError:
        raise
    except Exception as exc:
        raise TTSBackendError(f"{backend} synthesis failed: {exc}") from exc


def _kokoro(text: str, target: Path, voice: str | None, speed: float) -> None:
    try:
        import soundfile as sf
        from kokoro import KPipeline
    except ImportError as exc:
        raise TTSBackendError("Kokoro dependencies missing. Install kokoro>=0.9.4 and soundfile.") from exc

    # Hinglish is mixed-script. Hindi graphemes and English scientific terms
    # should be synthesized in separate chunks by the caller for best results.
    language = os.getenv("KOKORO_LANGUAGE", "h")
    selected_voice = voice or os.getenv("KOKORO_VOICE")
    if not selected_voice:
        raise TTSBackendError("Set KOKORO_VOICE to a voice available for the selected Kokoro language.")
    pipeline = KPipeline(lang_code=language)
    chunks = []
    for _, _, audio in pipeline(text, voice=selected_voice, speed=speed):
        chunks.append(audio)
    if not chunks:
        raise TTSBackendError("Kokoro returned no audio chunks.")
    import numpy as np
    sf.write(str(target), np.concatenate(chunks), 24000)


def _piper(text: str, target: Path, model: str, speed: float) -> None:
    command = shutil.which("piper")
    if not command:
        raise TTSBackendError("Piper CLI is not installed. Install piper-tts.")
    model_path = Path(model)
    if not model_path.is_file():
        raise TTSBackendError(f"Piper voice model does not exist: {model_path}")
    length_scale = 1.0 / max(0.5, min(2.0, speed))
    subprocess.run(
        [command, "--model", str(model_path), "--output_file", str(target),
         "--length_scale", str(length_scale)],
        input=text, check=True, capture_output=True, text=True,
    )
