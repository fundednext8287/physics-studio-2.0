"""Audio-timed mouth cue generation for Physics Studio characters.

Edge TTS word-boundary events are used when available. Other engines receive
explicitly estimated phrase cues from measured audio duration; those cues are
not presented as phoneme-accurate lip sync.
"""
from __future__ import annotations

import re
from typing import Any

VOWEL_GROUPS = {
    "wide_open": re.compile(r"[aáāeéiíoóuú]+", re.I),
    "small_open": re.compile(r"[mnŋlrszfvðθ]+", re.I),
}

def _mouth_for_token(token: str, index: int) -> str:
    word = re.sub(r"[^a-záāéíóú]", "", token.lower())
    if not word:
        return "closed"
    if any(ch in word for ch in "aáāeéiíoóuú"):
        return "wide_open" if len(word) % 2 else "small_open"
    if any(ch in word for ch in "mn"):
        return "closed"
    return "small_open" if index % 2 else "closed"

def cues_from_word_boundaries(
    boundaries: list[dict[str, Any]], *, offset_seconds: float = 0.0,
    lead_seconds: float = 0.0, character_id: str = "student_arya_v1",
) -> list[dict[str, Any]]:
    """Convert Edge TTS 100-ns word offsets into deterministic mouth cues."""
    cues = []
    for index, word in enumerate(boundaries):
        token = str(word.get("text", "")).strip()
        if not token or "offset" not in word or "duration" not in word:
            continue
        start = offset_seconds + lead_seconds + float(word["offset"]) / 10_000_000
        end = start + max(0.06, float(word["duration"]) / 10_000_000)
        cues.append({
            "character_id": character_id, "start": round(start, 3),
            "end": round(end, 3), "mouth_shape": _mouth_for_token(token, index),
            "source": "edge_word_boundary", "word": token,
        })
    return cues

def estimated_phrase_cues(
    phrases: list[dict[str, Any]], *, offset_seconds: float = 0.0,
    lead_seconds: float = 0.0, character_id: str = "student_arya_v1",
) -> list[dict[str, Any]]:
    """Create phrase-level mouth activity from measured-duration estimates."""
    cues = []
    for index, phrase in enumerate(phrases):
        start = offset_seconds + lead_seconds + float(phrase.get("offset", 0)) / 10_000_000
        duration = max(0.08, float(phrase.get("duration", 0)) / 10_000_000)
        words = str(phrase.get("text", "")).split()
        # Alternate open/closed beats within each phrase. These are broad
        # animation beats, not inferred phonemes.
        beats = max(1, min(8, len(words) * 2))
        beat_duration = duration / beats
        for beat in range(beats):
            cues.append({
                "character_id": character_id,
                "start": round(start + beat * beat_duration, 3),
                "end": round(start + (beat + 1) * beat_duration, 3),
                "mouth_shape": "wide_open" if beat % 2 == 0 else "closed",
                "source": "estimated_phrase_activity",
                "word": None,
            })
    return cues

def validate_mouth_cues(cues: list[dict[str, Any]], timeline_seconds: float) -> list[str]:
    """Validate cue timing independently per character; speakers may overlap in a scene."""
    issues = []
    by_character: dict[str, list[dict[str, Any]]] = {}
    for cue in cues:
        by_character.setdefault(str(cue.get("character_id", "default")), []).append(cue)
    for character_id, character_cues in by_character.items():
        previous_end = 0.0
        for index, cue in enumerate(sorted(character_cues, key=lambda item: item["start"])):
            if cue["start"] < 0 or cue["end"] <= cue["start"]:
                issues.append(f"{character_id} cue {index} has invalid time bounds.")
            if cue["end"] > timeline_seconds + 0.02:
                issues.append(f"{character_id} cue {index} exceeds the video timeline.")
            if cue["mouth_shape"] not in {"closed", "small_open", "wide_open", "smile"}:
                issues.append(f"{character_id} cue {index} uses an unknown mouth shape.")
            if cue["start"] < previous_end - 0.02:
                issues.append(f"{character_id} cue {index} overlaps the previous cue.")
            previous_end = max(previous_end, cue["end"])
    return issues
