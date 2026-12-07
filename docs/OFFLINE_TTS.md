# Offline TTS backends

Physics Studio retains Edge TTS as its current video-render default. Optional local adapters are available in `scripts/tts_backends.py`.

| Candidate | Status | No provider API/credits | Gate |
|---|---|---|---|
| Kokoro-82M | Adapter implemented; Hindi/Hinglish benchmark pending | Yes | Apache-2.0 code/weights; select a supported Hindi voice and test mixed-script pronunciation |
| Piper | Adapter implemented; voice benchmark pending | Yes | Engine GPL-3.0; every voice model has its own licence |
| wachawo/text-to-speech | Optional CLI wrapper adapter | Depends on selected engine | MIT wrapper; explicitly select Kokoro/Piper, never its online gTTS default |
| Fish Speech | Not installed | Local inference | Upstream repository reports Other/NOASSERTION; review exact code/model terms and CPU feasibility first |
| VoiceAPI (harshil748) | Excluded | Advertises local inference | No declared repository licence; do not embed/redistribute without permission |

## Configuration

Kokoro requires `kokoro>=0.9.4`, `soundfile`, `KOKORO_LANGUAGE=h` for Hindi, and `KOKORO_VOICE` set to a voice supported by that language. Use separate Hindi and English chunks for Hinglish where possible; natural Latin-script Hindi pronunciation is not guaranteed.

Piper requires `piper-tts` and `PIPER_MODEL` pointing to a local ONNX model whose voice licence has been checked.

The wrapper requires `wachawo/text-to-speech` plus an installed offline engine; set `TTSGEN_ENGINE=kokorotts` or `pipertts`. Its default gTTS engine is online and unsuitable for the no-API requirement.

## Production gate

These adapters do not change the current render default. An engine becomes production-default only after an Actions benchmark measures generation time and validates audio output, and a human listens to Hindi, Latin-script Hinglish, and English Physics terms. Unit tests alone cannot establish natural voice quality.

Fish Speech remains excluded until licensing and CPU feasibility are resolved. VoiceAPI remains excluded until its licence is clarified.
