"""Generate validated Hinglish Physics video scripts using the configured AI providers."""
from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path
from typing import Any

from scripts.lesson_quality import audit_lesson

from scripts.coding_agent import (
    AgentError,
    DEFAULT_MODEL,
    DEFAULT_GEMINI_FALLBACK_MODELS,
    _gemini_request,
    _pollinations_request,
    discover_free_pollinations_model,
    extract_json_object,
)

FORMATS = {"short": 60, "long": 300}
CLASSES = {f"Class {n}" for n in range(8, 13)}


def build_script_prompt(grade: str, topic: str, video_format: str) -> str:
    if video_format not in FORMATS:
        raise AgentError("Format must be short (60s) or long (300s).")
    duration = FORMATS[video_format]
    return f"""You are an expert CBSE/HBSE/NCERT-aligned Physics teacher and engaging Hinglish educational storyteller.
Create one original, ready-to-record YouTube video script.

CLASS: {grade}
TOPIC: {topic}
FORMAT: {video_format} ({duration} seconds)

LANGUAGE AND STYLE:
- Narration must be natural Hinglish in Latin script. Keep scientific terms, symbols and standard terminology in English.
- Friendly, energetic, interactive storytelling; explain as if speaking directly to a student.
- Build a narrative arc: curiosity hook → relatable problem → prediction → discovery → clear Physics explanation → satisfying payoff.
- Carry one useful analogy/story thread through the script and explain where it stops matching the real Physics.
- Include at least one meaningful viewer prediction/question in a Short and 2–3 in a Long; answer every interaction in the same video.
- Write for the ear: varied short spoken lines, natural Hinglish transitions, purposeful pauses, no robotic repetition or filler.
- Start with a strong curiosity hook, use a relatable everyday example, explain the concept clearly, and finish with an exam takeaway.
- Physics accuracy rules: distance is total path length and is non-negative (it may be zero); never call it "always positive". Displacement is the vector change in position from initial to final position. Its magnitude is the straight-line separation of those positions, not the path travelled. State that |displacement| <= distance. For one-dimensional or straight-line motion topics, every motion path and diagram must stay on one straight axis; never depict a curved, circular, or two-dimensional path. Explain the sign convention before interpreting positive/negative displacement.
- Use formulas with unambiguous symbols. For motion along a line, total distance is the sum of absolute changes between successive positions; displacement is x_final - x_initial. Define every symbol and SI unit.
- Include accurate formulae, define every symbol, and state SI units wherever relevant.
- Never invent experiment results, statistics, textbook quotations, or unsupported facts. Do not present a heuristic as a universal law.
- Use only Physics appropriate to the requested class. If a detail is beyond the class level, explain it simply or omit it.
- No channel intro, filler, fake suspense, or claims that the video guarantees marks.
- Do not narrate obvious on-screen actions. Narration and visuals must complement each other.
- Use only character/background/action IDs verified in the repository; if unavailable, mark MISSING_ASSET instead of inventing IDs.
- Keep character identity and screen direction consistent; every visual action needs an observable start, movement, and end state.
- Treat word-count timing as an estimate; never claim a spoken read or audio duration was measured unless it actually was.
- Narration should be paced for clear voiceover, not rushed.

Return exactly one JSON object with this schema:
{{
  "title": "YouTube title",
  "class_level": "{grade}",
  "topic": "{topic}",
  "video_format": "{video_format}",
  "duration_seconds": {duration},
  "learning_objectives": ["...", "..."],
  "key_formulas": [{{"formula":"...", "symbols_and_units":"..."}}],
  "scenes": [
    {{
      "scene": 1,
      "duration_seconds": 12,
      "purpose": "hook|story|concept|example|formula|interaction|recap|exam_takeaway",
      "narration": "Spoken Hinglish narration in Latin script",
      "visual_plan": {{
        "subjects": "Named objects/characters visible in this shot",
        "action": "Observable action with a clear beginning and end",
        "camera": "Shot size, angle, and framing",
        "physics_overlay": "Accurate diagram, vector, labels, units, or equation; use none if not needed",
        "transition": "How this shot connects to the next scene"
      }},
      "on_screen_text": ["short readable text"]
    }}
  ],
  "exam_takeaway": "One concise exam-focused closing point"
}}

Make scene durations add up to exactly {duration} seconds. Keep on-screen text concise. The script must be complete and ready for voiceover.
Do not wrap the JSON in Markdown fences. Do not add commentary."""


def _word_count(text: str) -> int:
    return len(re.findall(r"\b[\w]+(?:['’-][\w]+)*\b", text))


def validate_script(data: Any, *, grade: str, topic: str, video_format: str) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise AgentError("Generated script must be a JSON object.")
    required = ("title", "class_level", "topic", "video_format", "duration_seconds",
                "learning_objectives", "key_formulas", "scenes", "exam_takeaway")
    missing = [key for key in required if key not in data]
    if missing:
        raise AgentError("Generated script is missing fields: " + ", ".join(missing))
    if data["class_level"] != grade or data["video_format"] != video_format:
        raise AgentError("Generated script class or format does not match the request.")
    if not isinstance(data["title"], str) or not data["title"].strip():
        raise AgentError("Generated script title is empty.")
    if not isinstance(data["topic"], str) or not data["topic"].strip():
        raise AgentError("Generated script topic is empty.")
    if not isinstance(data["learning_objectives"], list) or not data["learning_objectives"] or not all(
        isinstance(item, str) and item.strip() for item in data["learning_objectives"]
    ):
        raise AgentError("At least one non-empty learning objective is required.")
    if not isinstance(data["key_formulas"], list) or not all(
        isinstance(item, dict) and isinstance(item.get("formula"), str)
        and isinstance(item.get("symbols_and_units"), str) for item in data["key_formulas"]
    ):
        raise AgentError("key_formulas must contain formula and symbols_and_units strings.")
    scenes = data["scenes"]
    if not isinstance(scenes, list) or not scenes:
        raise AgentError("Generated script must contain scenes.")
    total = 0
    narration_parts: list[str] = []
    for index, scene in enumerate(scenes, start=1):
        if not isinstance(scene, dict):
            raise AgentError(f"Scene {index} must be an object.")
        for field in ("duration_seconds", "purpose", "narration", "visual_plan", "on_screen_text"):
            if field not in scene:
                raise AgentError(f"Scene {index} is missing {field}.")
        duration = scene["duration_seconds"]
        if isinstance(duration, bool) or not isinstance(duration, int) or duration <= 0:
            raise AgentError(f"Scene {index} duration must be a positive integer.")
        if not all(isinstance(scene[field], str) and scene[field].strip()
                   for field in ("purpose", "narration")):
            raise AgentError(f"Scene {index} has an empty text field.")
        visual_plan = scene["visual_plan"]
        visual_fields = ("subjects", "action", "camera", "physics_overlay", "transition")
        if not isinstance(visual_plan, dict) or any(
            not isinstance(visual_plan.get(field), str) or not visual_plan[field].strip()
            for field in visual_fields
        ):
            raise AgentError(
                f"Scene {index} visual_plan must include subjects, action, camera, "
                "physics_overlay, and transition."
            )
        if len(visual_plan["action"].split()) < 5:
            raise AgentError(f"Scene {index} visual action is too vague; describe an observable action.")
        one_dimensional_topic = bool(re.search(
            r"\b(one[- ]dimensional|straight[- ]line|motion in a straight line)\b",
            topic, re.IGNORECASE,
        ))
        if one_dimensional_topic:
            visual_text = " ".join(str(visual_plan[field]) for field in visual_fields)
            if re.search(
                r"\b(curved|circular|two[- ]dimensional|2d)\s+(path|route|trajectory|motion)\b",
                visual_text, re.IGNORECASE,
            ):
                raise AgentError(
                    f"Scene {index} visual plan conflicts with one-dimensional motion; "
                    "use a straight path on a single axis."
                )
        if not isinstance(scene["on_screen_text"], list) or not all(
            isinstance(item, str) for item in scene["on_screen_text"]
        ):
            raise AgentError(f"Scene {index} on_screen_text must be a list of strings.")
        total += duration
        narration_parts.append(scene["narration"])
    expected = FORMATS[video_format]
    if total != expected or data["duration_seconds"] != expected:
        raise AgentError(f"Scene durations must total exactly {expected} seconds (got {total}).")
    words = _word_count(" ".join(narration_parts))
    low, high = ((75, 155) if video_format == "short" else (420, 760))
    if not low <= words <= high:
        raise AgentError(
            f"Voiceover length is {words} words; expected {low}-{high} for a {expected}s {video_format}."
        )
    if not isinstance(data["exam_takeaway"], str) or not data["exam_takeaway"].strip():
        raise AgentError("Exam takeaway is empty.")
    data["topic"] = topic
    quality_report = audit_lesson(data)
    critical = [item for item in quality_report["warnings"] if item.startswith("Potentially incorrect Physics claim")]
    if critical:
        raise AgentError("Physics validation found a potentially incorrect claim: " + "; ".join(critical))
    data["quality_audit"] = quality_report
    return data


def _generate(prompt: str, *, provider: str, gemini_key: str, pollinations_key: str,
              gemini_model: str, fallback_models: tuple[str, ...], pollinations_model: str) -> tuple[str, str]:
    modes = ("Gemini", "Pollinations") if provider == "auto" else (
        ("Gemini",) if provider == "gemini" else ("Pollinations",)
    )
    failures: list[str] = []
    for name in modes:
        key = gemini_key if name == "Gemini" else pollinations_key
        if not key:
            failures.append(f"{name}: API key is not configured.")
            continue
        try:
            if name == "Gemini":
                raw = _gemini_request(key, gemini_model, prompt, fallback_models=fallback_models)
            else:
                model = discover_free_pollinations_model(pollinations_model)
                raw = _pollinations_request(key, model, prompt)
            return raw, name
        except AgentError as exc:
            failures.append(f"{name}: {exc}")
    raise AgentError("Script generation providers failed. " + " | ".join(failures))


def render_markdown(data: dict[str, Any]) -> str:
    lines = [
        f"# {data['title']}", "",
        f"**Class:** {data['class_level']}  ",
        f"**Topic:** {data['topic']}  ",
        f"**Format:** {data['video_format']} — {data['duration_seconds']} seconds", "",
        "## Learning objectives",
    ]
    lines.extend(f"- {item}" for item in data["learning_objectives"])
    lines += ["", "## Key formulas"]
    if data["key_formulas"]:
        for item in data["key_formulas"]:
            lines += [f"- **{item.get('formula', 'Formula')}** — {item.get('symbols_and_units', '')}"]
    else:
        lines.append("- No formula is essential for this topic.")
    lines += ["", "## Scene-by-scene script"]
    for scene in data["scenes"]:
        lines += [
            f"### Scene {scene.get('scene', '')} — {scene['duration_seconds']}s | {scene['purpose']}",
            "", f"**Voiceover:** {scene['narration']}", "",
            "**Visual plan:**",
            f"- Subjects: {scene['visual_plan']['subjects']}",
            f"- Action: {scene['visual_plan']['action']}",
            f"- Camera: {scene['visual_plan']['camera']}",
            f"- Physics overlay: {scene['visual_plan']['physics_overlay']}",
            f"- Transition: {scene['visual_plan']['transition']}", "",
            "**On-screen text:**",
        ]
        lines.extend(f"- {item}" for item in scene["on_screen_text"])
        lines.append("")
    lines += ["## Exam takeaway", "", data["exam_takeaway"], ""]
    return "\n".join(lines)


def generate_script(grade: str, topic: str, video_format: str, *, provider: str = "auto",
                    gemini_key: str = "", pollinations_key: str = "",
                    gemini_model: str = DEFAULT_MODEL,
                    fallback_models: tuple[str, ...] = DEFAULT_GEMINI_FALLBACK_MODELS,
                    pollinations_model: str = "") -> tuple[str, str]:
    if grade not in CLASSES:
        raise AgentError("Class must be one of Class 8, Class 9, Class 10, Class 11, Class 12.")
    if not topic.strip():
        raise AgentError("Topic must not be empty.")
    if video_format not in FORMATS:
        raise AgentError("Format must be short (60s) or long (300s).")
    if provider not in ("auto", "gemini", "pollinations"):
        raise AgentError("Provider must be auto, gemini, or pollinations.")
    prompt = build_script_prompt(grade, topic.strip(), video_format)
    raw, used_provider = _generate(
        prompt, provider=provider, gemini_key=gemini_key, pollinations_key=pollinations_key,
        gemini_model=gemini_model, fallback_models=fallback_models,
        pollinations_model=pollinations_model,
    )
    script = validate_script(
        extract_json_object(raw), grade=grade, topic=topic.strip(), video_format=video_format
    )
    return render_markdown(script), used_provider


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--class-level", required=True, choices=sorted(CLASSES))
    parser.add_argument("--topic", required=True)
    parser.add_argument("--format", required=True, choices=sorted(FORMATS))
    parser.add_argument("--provider", choices=("auto", "gemini", "pollinations"), default="auto")
    parser.add_argument("--output-dir", type=Path, default=Path("generated_scripts"))
    args = parser.parse_args()
    fallback = tuple(x.strip() for x in os.getenv(
        "GEMINI_FALLBACK_MODELS", ",".join(DEFAULT_GEMINI_FALLBACK_MODELS)
    ).split(",") if x.strip())
    markdown, used = generate_script(
        args.class_level, args.topic, args.format, provider=args.provider,
        gemini_key=os.getenv("GEMINI_API_KEY", ""),
        pollinations_key=os.getenv("POLLINATIONS_API_KEY", ""),
        gemini_model=os.getenv("GEMINI_MODEL", DEFAULT_MODEL),
        fallback_models=fallback,
        pollinations_model=os.getenv("POLLINATIONS_MODEL", ""),
    )
    args.output_dir.mkdir(parents=True, exist_ok=True)
    safe_topic = re.sub(r"[^a-z0-9]+", "-", args.topic.lower()).strip("-")[:48] or "physics"
    output = args.output_dir / f"{args.class_level.lower().replace(' ', '-')}-{safe_topic}-{args.format}.md"
    output.write_text(markdown, encoding="utf-8")
    print(f"Provider: {used}")
    print(f"Script saved: {output}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AgentError as exc:
        raise SystemExit(f"SCRIPT GENERATION ERROR: {exc}")
