# Offline TTS backends

Physics Studio keeps Edge TTS as its current compatibility path. The optional
adapters in `scripts/tts_backends.py` provide local, no-provider-credit options.

## Candidate status

| Engine | Integration status | API / credits | Conditions |
|---|---|---|---|
| Kokoro-82M | Adapter implemented; Hindi/Hinglish benchmark pending | No provider API or credits | Apache-2.0 project/weights; select a compatible Hindi voice and validate pronunciation |
| Piper | Adapter implemented; model benchmark pending | No provider API or credits | Piper engine is GPL-3.0; each downloaded voice model has its own licence |
| wachawo/text-to-speech | Optional CLI adapter | Depends on selected engine | MIT wrapper; select an offline engine, never default gTTS |
| Fish Speech | Not installed | Local inference, but heavy | Repository declares "Other"/NOASSERTION; review exact model and code terms before use |
| VoiceAPI (harshil748) | Not included | Advertises local inference | Repository currently has no declared licence; do not redistribute or embed without permission |

## Use

Install the chosen backend in a dedicated environment and configure it explicitly.

Kokoro:
- Install `kokoro>=0.9.4` and `soundfile`.
- Set `KOKORO_LANGUAGE=h` for Hindi.
- Set `KOKORO_VOICE` to a voice supported by the installed model.
- Set `KOKORO_LANGUAGE=a` for English chunks; do not assume a single Hindi voice will pronounce Latin-script Hinglish naturally.

Piper:
- Install `piper-tts`.
- Download a Hindi or English ONNX voice only after checking its voice-specific licence.
- Set `PIPER_MODEL` to the local ONNX file.

Wrapper:
- Install `wachawo/text-to-speech` and the desired offline engine.
- Set `TTSGEN_ENGINE` to `kokorotts` or `pipertts`. The wrapper's default gTTS engine is online and is not suitable for the no-API requirement.

## Production gate

The adapters are not yet the default narration path. The current first-render workflow
uses Edge TTS and retains gTTS fallback. A backend becomes production-default only after
GitHub Actions measures synthesis time, validates audio output, and a human listens to
Hindi + Latin-script Hinglish + English Physics terminology. A successful unit test is
not evidence of natural voice quality.

Fish Speech is deliberately excluded until its exact licence and CPU feasibility are
cleared. VoiceAPI is excluded because its repository has no declared licence. Neither
exclusion blocks the Kokoro/Piper benchmark.
