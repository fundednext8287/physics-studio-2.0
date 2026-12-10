# Offline TTS backends

The video renderer accepts `TTS_BACKEND=edge` (default), `kokoro`, `piper`, or `ttsgen`.

- `edge`: existing Edge TTS path, including its current gTTS fallback. Preserves Edge word-boundary captions when available.
- `kokoro`: local Kokoro inference. Install `kokoro`, `soundfile`, and `numpy`; configure `KOKORO_LANGUAGE` and a valid `KOKORO_VOICE`.
- `piper`: local Piper CLI. Install `piper-tts` and set `PIPER_MODEL` to a locally present, separately licensed ONNX voice model.
- `ttsgen`: experimental adapter for the wachawo/text-to-speech CLI; set `TTSGEN_ENGINE` to an installed offline engine. CLI/model compatibility must be verified in the target environment before use.

For Kokoro/Piper/ttsgen, the adapter writes a WAV which the renderer normalizes to its standard 48 kHz stereo narration stream. These backends currently do not supply word-boundary timestamps through this adapter; captions are estimated phrase timings over measured audio duration. The renderer does not silently fall back if an explicitly selected offline engine fails.

Example local configuration:

```bash
TTS_BACKEND=kokoro
KOKORO_LANGUAGE=h
KOKORO_VOICE=<valid-installed-hindi-voice>
python scripts/first_physics_video.py --output-dir ./output/tts-kokoro
```

```bash
TTS_BACKEND=piper
PIPER_MODEL=/path/to/licensed-voice.onnx
python scripts/first_physics_video.py --output-dir ./output/tts-piper
```

## Licensing and acceptance

Kokoro code/model licences, Piper engine licence, and each Piper voice-model licence are separate checks. The wachawo wrapper is not itself a voice model; the selected engine/model has its own terms. Do not redistribute model files unless their licences permit it.

No offline backend is the production default. A successful adapter test is not evidence of Hindi/Hinglish pronunciation, speed, CPU feasibility, or human listening acceptance. Benchmark the same script and report measured generation time, output duration, and listener review before changing the default.
