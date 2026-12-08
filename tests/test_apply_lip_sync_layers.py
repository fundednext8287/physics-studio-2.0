import json
import tempfile
import unittest
from pathlib import Path

from scripts.apply_lip_sync_layers import apply_lip_sync_layers
from scripts.character_studio import generate_studio_assets

class ApplyLipSyncLayersTests(unittest.TestCase):
    def _fixture(self, root: Path):
        assets = root / "assets"
        generate_studio_assets(assets)
        actor = {
            "type": "image", "id": "student-scene-1",
            "character_id": "student_arya_v1", "character_action_id": "idle",
            "character_expression_id": "happy", "path": "assets/student_arya_v1__idle.png",
            "x": 760, "y": 155, "w": 330,
            "keys": [{"t": 0, "x": 760, "y": 155, "angle": 0},
                     {"t": 2, "x": 780, "y": 160, "angle": 0.1}],
        }
        project = {"width":1280,"height":720,"fps":30,
                   "shots":[{"start":10.0,"end":12.0,"layers":[actor]}]}
        cues = {"character_id":"student_arya_v1","timeline_seconds":12,
                "timing_source":"estimated_phrase_activity",
                "cues":[
                    {"character_id":"student_arya_v1","start":10.2,"end":10.5,"mouth_shape":"wide_open","source":"estimated_phrase_activity"},
                    {"character_id":"student_arya_v1","start":10.5,"end":10.8,"mouth_shape":"closed","source":"estimated_phrase_activity"},
                ]}
        project_path=root/"project.json"; cues_path=root/"lip-sync-cues.json"
        project_path.write_text(json.dumps(project),encoding="utf-8")
        cues_path.write_text(json.dumps(cues),encoding="utf-8")
        (root/"build-report.json").write_text(json.dumps({"lip_sync":{}}),encoding="utf-8")
        return project_path,cues_path

    def test_creates_shot_relative_layers_for_cues_and_silence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); project_path,cues_path=self._fixture(root)
            report=apply_lip_sync_layers(project_path,cues_path)
            project=json.loads(project_path.read_text())
            layers=project["shots"][0]["layers"]
            self.assertEqual(len(layers),4)
            self.assertEqual([x["lip_sync_mouth_shape"] for x in layers],
                             ["smile","wide_open","closed","smile"])
            self.assertEqual([(x["from"],x["to"]) for x in layers],
                             [(0.0,0.2),(0.2,0.5),(0.5,0.8),(0.8,2.0)])
            self.assertTrue(all((root/x["path"]).is_file() for x in layers))
            self.assertEqual(layers[1]["keys"],layers[2]["keys"])
            self.assertTrue(report["applied"])
            self.assertEqual(report["mouth_layer_count"],4)
            self.assertEqual(report["mouth_shapes_applied"],["closed","smile","wide_open"])
            metadata=json.loads(cues_path.read_text())
            self.assertEqual(metadata["renderer_mouth_frame_application"],
                             "native_renderer_pose_variants")
            build=json.loads((root/"build-report.json").read_text())
            self.assertEqual(build["lip_sync"]["renderer_mouth_frame_application"],
                             "native_renderer_pose_variants")

    def test_clips_cues_to_shot_and_rejects_overlaps(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); project_path,cues_path=self._fixture(root)
            cues=json.loads(cues_path.read_text())
            cues["cues"]=[
                {"character_id":"student_arya_v1","start":9.8,"end":10.3,"mouth_shape":"small_open","source":"test"},
                {"character_id":"student_arya_v1","start":11.7,"end":12.2,"mouth_shape":"wide_open","source":"test"},
            ]
            cues_path.write_text(json.dumps(cues))
            apply_lip_sync_layers(project_path,cues_path)
            layers=json.loads(project_path.read_text())["shots"][0]["layers"]
            self.assertEqual([(x["from"],x["to"]) for x in layers],[(0.0,0.3),(0.3,1.7),(1.7,2.0)])

    def test_portrait_descriptors_cover_all_non_background_layers(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project_path, cues_path = self._fixture(root)
            project = json.loads(project_path.read_text())
            project["style"] = "B1"
            project["width"], project["height"] = 720, 1280
            project["shots"][0]["id"] = "portrait-fixture-scene"
            project["shots"][0]["layers"][0]["x"] = 260
            bg = {"type":"image","id":"scene-background","path":"assets/background_story_portrait.png","x":0,"y":0,"w":720}
            (root/"assets/background_story_portrait.png").write_bytes(b"image")
            project["shots"][0]["layers"].insert(0,bg)
            project_path.write_text(json.dumps(project))
            apply_lip_sync_layers(project_path,cues_path)
            shot=json.loads(project_path.read_text())["shots"][0]
            covered={layer_id for region in shot["portrait"]["regions"] for layer_id in region["layer_ids"]}
            non_background={layer["id"] for layer in shot["layers"] if layer["id"] != "scene-background"}
            self.assertEqual(covered,non_background)
            self.assertEqual(shot["portrait"]["background_ids"],["scene-background"])
            self.assertTrue(shot["portrait"]["intent"])

    def test_applies_simultaneous_speaker_cues_to_each_visible_character(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project_path, cues_path = self._fixture(root)
            project = json.loads(project_path.read_text())
            kabir = dict(project["shots"][0]["layers"][0])
            kabir.update({
                "id": "kabir-scene-1", "character_id": "student_kabir_v1",
                "character_action_id": "question_confused",
                "path": "assets/student_kabir_v1__question_confused.png",
            })
            project["shots"][0]["layers"].append(kabir)
            project_path.write_text(json.dumps(project))
            cues = {
                "character_ids": ["student_arya_v1", "student_kabir_v1"],
                "timeline_seconds": 12, "timing_source": "edge_word_boundary",
                "cues": [
                    {"character_id": "student_arya_v1", "start": 10.2, "end": 10.5,
                     "mouth_shape": "wide_open", "source": "edge_word_boundary"},
                    {"character_id": "student_kabir_v1", "start": 10.2, "end": 10.5,
                     "mouth_shape": "small_open", "source": "edge_word_boundary"},
                ],
            }
            cues_path.write_text(json.dumps(cues))
            report = apply_lip_sync_layers(project_path, cues_path)
            self.assertEqual(set(report["speaking_character_ids"]),
                             {"student_arya_v1", "student_kabir_v1"})
            self.assertEqual(report["mouth_layers_by_character"]["student_arya_v1"], 3)
            self.assertEqual(report["mouth_layers_by_character"]["student_kabir_v1"], 3)
            result = json.loads(project_path.read_text())
            paths = [layer["path"] for layer in result["shots"][0]["layers"]]
            self.assertIn("assets/student_arya_v1__idle__mouth_wide_open.png", paths)
            self.assertIn("assets/student_kabir_v1__question_confused__mouth_small_open.png", paths)

    def test_unknown_mouth_shape_fails_before_render(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); project_path,cues_path=self._fixture(root)
            cues=json.loads(cues_path.read_text())
            cues["cues"][0]["mouth_shape"]="unrecognised"
            cues_path.write_text(json.dumps(cues))
            with self.assertRaisesRegex(ValueError,"Unsupported mouth shape"):
                apply_lip_sync_layers(project_path,cues_path)

if __name__=="__main__":
    unittest.main()
