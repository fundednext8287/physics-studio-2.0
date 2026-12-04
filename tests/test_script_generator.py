import unittest
from unittest.mock import patch

from scripts.coding_agent import AgentError
from scripts.physics_script_generator import (
    build_script_prompt, generate_script, render_markdown, validate_script,
)


def sample_script(fmt="short"):
    duration = 60 if fmt == "short" else 300
    count = 100 if fmt == "short" else 500
    narration = " ".join(["Imagine karo ek simple physics situation."] * (count // 6 + 1))
    scenes = []
    remaining = duration
    scene_count = 4 if fmt == "short" else 10
    for i in range(scene_count):
        seconds = remaining if i == scene_count - 1 else duration // scene_count
        remaining -= seconds
        scenes.append({
            "scene": i + 1, "duration_seconds": seconds, "purpose": "concept",
            "narration": narration if i == 0 else " ".join(["Ab is concept ko samjho."] * 5),
            "visual_direction": "Show a clear everyday example.",
            "on_screen_text": ["Physics concept"],
        })
    return {
        "title": "Physics made simple", "class_level": "Class 9", "topic": "Motion",
        "video_format": fmt, "duration_seconds": duration,
        "learning_objectives": ["Understand motion"],
        "key_formulas": [{"formula": "v = u + at", "symbols_and_units": "m/s, m/s², s"}],
        "scenes": scenes, "exam_takeaway": "Remember the SI units.",
    }


class ScriptGeneratorTests(unittest.TestCase):
    def test_prompt_requires_hinglish_formula_units_and_scene_visuals(self):
        prompt = build_script_prompt("Class 10", "Light", "long")
        self.assertIn("Hinglish", prompt)
        self.assertIn("SI units", prompt)
        self.assertIn("visual_direction", prompt)
        self.assertIn("300 seconds", prompt)

    def test_valid_script_is_accepted(self):
        data = sample_script()
        result = validate_script(data, grade="Class 9", topic="Motion", video_format="short")
        self.assertEqual(result["duration_seconds"], 60)

    def test_wrong_scene_duration_is_rejected(self):
        data = sample_script()
        data["scenes"][0]["duration_seconds"] += 1
        with self.assertRaises(AgentError):
            validate_script(data, grade="Class 9", topic="Motion", video_format="short")

    def test_missing_visual_direction_is_rejected(self):
        data = sample_script()
        del data["scenes"][0]["visual_direction"]
        with self.assertRaises(AgentError):
            validate_script(data, grade="Class 9", topic="Motion", video_format="short")

    def test_wrong_class_is_rejected(self):
        with self.assertRaises(AgentError):
            validate_script(sample_script(), grade="Class 10", topic="Motion", video_format="short")

    def test_render_contains_voiceover_and_visuals(self):
        text = render_markdown(sample_script())
        self.assertIn("**Voiceover:**", text)
        self.assertIn("**Visual direction:**", text)
        self.assertIn("Exam takeaway", text)

    @patch("scripts.physics_script_generator._generate")
    def test_generate_script_returns_markdown_and_provider(self, generate):
        import json
        generate.return_value = (json.dumps(sample_script()), "Gemini")
        markdown, provider = generate_script(
            "Class 9", "Motion", "short", gemini_key="test", provider="gemini"
        )
        self.assertEqual(provider, "Gemini")
        self.assertIn("Physics made simple", markdown)

    def test_invalid_format_rejected(self):
        with self.assertRaises(AgentError):
            build_script_prompt("Class 9", "Motion", "medium")


if __name__ == "__main__":
    unittest.main()
