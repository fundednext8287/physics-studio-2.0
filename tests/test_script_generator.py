import unittest
from unittest.mock import patch

from scripts.coding_agent import AgentError
from scripts.physics_script_generator import (
    build_script_prompt, generate_script, render_markdown, validate_script,
)


def sample_script(fmt="short"):
    duration = 60 if fmt == "short" else 300
    count = 60 if fmt == "short" else 420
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
            "visual_plan": {
                "subjects": "A student and a toy car on a marked track",
                "action": "The student moves the car along the marked track and stops it at the endpoint.",
                "camera": "Wide side-on shot, then close-up of the position markers",
                "physics_overlay": "Label initial and final positions with metre units",
                "transition": "Track line transforms into the position-axis diagram",
            },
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
        self.assertIn("visual_plan", prompt)
        self.assertIn("non-negative", prompt)
        self.assertIn("change in position", prompt)
        self.assertIn("300 seconds", prompt)
        self.assertIn("PROJECT SCRIPTWRITER SKILL", prompt)
        self.assertIn("Cold-open hook", prompt)
        self.assertIn("0–3 characters", prompt)
        self.assertIn("Do not invent renderer-specific", prompt)

    def test_one_dimensional_prompt_requires_straight_path_visuals(self):
        prompt = build_script_prompt("Class 11", "Motion in a Straight Line", "short")
        self.assertIn("one straight axis", prompt)
        self.assertIn("never depict a curved", prompt)

    def test_curved_path_is_rejected_for_straight_line_motion(self):
        data = sample_script()
        data["scenes"][1]["visual_plan"]["action"] = (
            "A curved path is highlighted as the student moves between marked positions."
        )
        with self.assertRaisesRegex(AgentError, "one-dimensional motion"):
            validate_script(
                data, grade="Class 9", topic="Motion in a Straight Line", video_format="short"
            )

    def test_valid_script_is_accepted(self):
        data = sample_script()
        result = validate_script(data, grade="Class 9", topic="Motion", video_format="short")
        self.assertEqual(result["duration_seconds"], 60)

    def test_wrong_scene_duration_is_rejected(self):
        data = sample_script()
        data["scenes"][0]["duration_seconds"] += 1
        with self.assertRaises(AgentError):
            validate_script(data, grade="Class 9", topic="Motion", video_format="short")

    def test_missing_visual_plan_is_rejected(self):
        data = sample_script()
        del data["scenes"][0]["visual_plan"]
        with self.assertRaises(AgentError):
            validate_script(data, grade="Class 9", topic="Motion", video_format="short")

    def test_vague_visual_action_is_rejected(self):
        data = sample_script()
        data["scenes"][0]["visual_plan"]["action"] = "Car moves."
        with self.assertRaises(AgentError):
            validate_script(data, grade="Class 9", topic="Motion", video_format="short")

    def test_missing_visual_plan_field_is_rejected(self):
        data = sample_script()
        del data["scenes"][0]["visual_plan"]["camera"]
        with self.assertRaises(AgentError):
            validate_script(data, grade="Class 9", topic="Motion", video_format="short")

    def test_wrong_class_is_rejected(self):
        with self.assertRaises(AgentError):
            validate_script(sample_script(), grade="Class 10", topic="Motion", video_format="short")

    def test_render_contains_voiceover_and_visuals(self):
        text = render_markdown(sample_script())
        self.assertIn("**Voiceover:**", text)
        self.assertIn("**Visual plan:**", text)
        self.assertIn("- Action:", text)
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
