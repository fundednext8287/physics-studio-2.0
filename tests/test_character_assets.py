import tempfile
import unittest
from pathlib import Path
from PIL import Image
from scripts.character_assets import generate_character_assets

class CharacterAssetTests(unittest.TestCase):
    def test_generates_consistent_pose_set_and_scene_backgrounds(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            files = generate_character_assets(root)
            names = {p.name for p in files}
            expected = {
                "student_idle.png", "student_lean_back.png", "student_confused.png",
                "student_explaining.png", "student_lean_forward.png", "student_push.png",
                "student_smile.png", "student_seatbelt.png",
                "background_hook.png", "background_story.png", "background_interaction.png",
                "background_concept.png", "background_law.png", "background_braking.png",
                "background_trolley.png", "background_exam.png",
            }
            self.assertTrue(expected.issubset(names))
            for name in expected:
                with Image.open(root / name) as image:
                    self.assertEqual(image.format, "PNG")
                    self.assertGreaterEqual(image.width, 100)
                    self.assertGreaterEqual(image.height, 100)

    def test_character_poses_keep_transparency_and_same_canvas(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            generate_character_assets(root)
            for name in ("student_idle.png", "student_confused.png", "student_push.png", "student_seatbelt.png"):
                with Image.open(root / name) as image:
                    self.assertEqual(image.mode, "RGBA")
                    self.assertEqual(image.size, (520, 620))
                    self.assertIsNotNone(image.getchannel("A").getbbox())

    def test_backgrounds_are_landscape(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            generate_character_assets(root)
            with Image.open(root / "background_hook.png") as image:
                self.assertEqual(image.size, (1280, 720))

if __name__ == "__main__":
    unittest.main()
