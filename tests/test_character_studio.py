import json
import tempfile
import unittest
from pathlib import Path
from PIL import Image

from scripts.character_studio import (
    ACTIONS, CHARACTERS, MOUTH_SHAPES, draw_character, generate_studio_assets,
)

class CharacterStudioTests(unittest.TestCase):
    def test_generates_three_distinct_consistent_character_identities(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = generate_studio_assets(root)
            self.assertEqual(set(manifest["characters"]), set(CHARACTERS))
            for character_id in CHARACTERS:
                for action_id in ACTIONS:
                    path = root / f"{character_id}__{action_id}.png"
                    self.assertTrue(path.is_file(), path.name)
                    with Image.open(path) as im:
                        self.assertEqual(im.mode, "RGBA")
                        self.assertEqual(im.size, (560, 700))
                        self.assertIsNotNone(im.getchannel("A").getbbox())
                    for mouth_shape in MOUTH_SHAPES:
                        variant = root / f"{character_id}__{action_id}__mouth_{mouth_shape}.png"
                        self.assertTrue(variant.is_file(), variant.name)

    def test_mouth_shape_bank_and_lip_sync_limitation_are_explicit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = generate_studio_assets(root)
            self.assertEqual(set(manifest["mouth_shapes"]), set(MOUTH_SHAPES))
            self.assertIn("native renderer layer timing", manifest["lip_sync_status"])
            for cid in CHARACTERS:
                for shape in MOUTH_SHAPES:
                    self.assertTrue((root / f"{cid}__mouth_{shape}.png").is_file())
                with Image.open(root / f"{cid}__mouth_closed.png") as closed, Image.open(root / f"{cid}__mouth_smile.png") as smile:
                    self.assertNotEqual(list(closed.convert("RGBA").getdata()),
                                        list(smile.convert("RGBA").getdata()),
                                        "closed and smile mouth sprites must be visually distinct")

    def test_action_ids_are_semantic_and_have_asset_templates(self):
        with tempfile.TemporaryDirectory() as tmp:
            manifest = generate_studio_assets(Path(tmp))
            self.assertEqual(set(manifest["actions"]), set(ACTIONS))
            self.assertEqual(manifest["actions"]["push_object"]["asset_template"],
                             "<character_id>__push_object.png")

    def test_direct_draw_rejects_unknown_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(KeyError):
                draw_character(Path(tmp) / "bad.png", "unknown_character")

if __name__ == "__main__":
    unittest.main()
