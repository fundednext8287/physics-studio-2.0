import unittest
from scripts.first_physics_video import (SCENES, SCENE_VISUALS, VOICE_RATE, _layers, approximate_phrase_boundaries, group_word_boundaries)

class FirstPhysicsVideoTests(unittest.TestCase):
    def test_caption_groups_preserve_measured_timing(self):
        words=[
            {"text":"Ek","offset":0,"duration":2_000_000},
            {"text":"second,","offset":2_000_000,"duration":3_000_000},
            {"text":"socho:","offset":5_000_000,"duration":3_000_000},
            {"text":"bus","offset":8_000_000,"duration":2_000_000},
            {"text":"rest","offset":10_000_000,"duration":3_000_000},
        ]
        result=group_word_boundaries(words,4.0,0.12)
        self.assertEqual(result[0]["text"],"Ek second, socho:")
        self.assertAlmostEqual(result[0]["start"],4.12)
        self.assertAlmostEqual(result[0]["end"],4.92)
        self.assertEqual(result[1]["text"],"bus rest")

    def test_fallback_phrase_timing_uses_measured_audio_span(self):
        phrases = approximate_phrase_boundaries("one two three four five six", 12.0)
        self.assertEqual(len(phrases), 2)
        self.assertEqual(phrases[0]["offset"], 0)
        total = sum(item["duration"] for item in phrases)
        self.assertAlmostEqual(total / 10_000_000, 12.0, places=5)

    def test_estimated_phrases_remain_separate_caption_cues(self):
        phrases = approximate_phrase_boundaries("one two three four five six", 12.0)
        captions = group_word_boundaries(phrases, 0, 0.12)
        self.assertEqual(len(captions), 2)
        self.assertLessEqual(max(len(c["text"]) for c in captions), 30)

    def test_empty_boundaries(self):
        self.assertEqual(group_word_boundaries([],0,0.12),[])

    def test_script_has_a_visual_action_for_every_scene(self):
        self.assertEqual(len(SCENES), 8)
        self.assertEqual(len(SCENE_VISUALS), len(SCENES))
        self.assertTrue(all(text.strip() for text in SCENE_VISUALS))

    def test_braking_scene_contains_a_seatbelt_visual(self):
        layers = _layers(6, "WHEN THE BUS BRAKES", "student_lean_forward.png", [], 8.0)
        image_paths = [layer.get("path") for layer in layers if layer.get("type") == "image"]
        self.assertIn("assets/seatbelt_overlay.png", image_paths)

    def test_trolley_scene_compares_different_accelerations_under_same_push(self):
        layers = _layers(7, "MORE MASS, MORE INERTIA", "student_push.png", [], 7.0)
        image_paths = [layer.get("path") for layer in layers if layer.get("type") == "image"]
        texts = [layer.get("text", "") for layer in layers if layer.get("type") == "text"]
        self.assertIn("assets/trolley_comparison.png", image_paths)
        self.assertIn("SAME PUSH / DIFFERENT ACCELERATION", texts)

    def test_voiceover_default_is_faster_than_original_baseline(self):
        self.assertEqual(VOICE_RATE, "+8%")

    def test_newtons_first_law_is_stated_with_zero_net_force(self):
        law = SCENES[4][0].lower()
        self.assertIn("net external force zero", law)
        self.assertIn("constant velocity", law)

    def test_inertia_is_not_described_as_rest_only(self):
        concept = SCENES[3][0].lower()
        self.assertIn("inertia", concept)
        self.assertIn("rest", concept)
        self.assertIn("motion", concept)
        self.assertIn("dono mein", concept)

if __name__== "__main__": unittest.main()
