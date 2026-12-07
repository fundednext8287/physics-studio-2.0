import tempfile
import unittest
from pathlib import Path
from PIL import Image, ImageChops

from scripts.character_studio import generate_studio_assets
from scripts.render_lip_sync import (
    active_cue, interpolate_actor, load_mouth_patches, mouth_position, shot_actor,
)

class RenderLipSyncTests(unittest.TestCase):
    def test_actor_keyframes_are_interpolated(self):
        layer={"x":10,"y":20,"keys":[
            {"t":0,"x":10,"y":20,"angle":0},
            {"t":4,"x":50,"y":60,"angle":0.2},
        ]}
        self.assertEqual(interpolate_actor(layer,2),(30.0,40.0,0.1))

    def test_actor_keyframes_match_renderer_smoothstep_easing(self):
        layer={"keys":[{"t":0,"x":0,"y":0},{"t":4,"x":40,"y":80}]}
        self.assertEqual(interpolate_actor(layer,1),(6.25,12.5,0.0))

    def test_actor_keyframe_clamps_before_and_after_animation(self):
        layer={"x":10,"y":20,"keys":[{"t":1,"x":15,"y":25},{"t":3,"x":35,"y":45}]}
        self.assertEqual(interpolate_actor(layer,0),(15.0,25.0,0.0))
        self.assertEqual(interpolate_actor(layer,5),(35.0,45.0,0.0))

    def test_shot_actor_uses_global_timeline_and_local_time(self):
        actor={"type":"image","character_id":"student_arya_v1","x":10,"y":20}
        project={"shots":[{"start":5,"end":9,"layers":[actor]}]}
        self.assertEqual(shot_actor(project,7),(actor,2))
        self.assertIsNone(shot_actor(project,9))

    def test_cue_selection_tracks_active_mouth_and_silence(self):
        cues=[
            {"start":0.1,"end":0.3,"mouth_shape":"wide_open"},
            {"start":0.3,"end":0.5,"mouth_shape":"closed"},
        ]
        self.assertEqual(active_cue(cues,0,0.2),(0,"wide_open"))
        self.assertEqual(active_cue(cues,0,0.4),(1,"closed"))
        self.assertEqual(active_cue(cues,0,0.7),(2,"smile"))

    def test_mouth_position_follows_interpolated_actor_and_asset_scale(self):
        actor={"x":100,"y":50,"w":280,"keys":[
            {"t":0,"x":100,"y":50,"angle":0},
            {"t":10,"x":200,"y":150,"angle":0},
        ]}
        self.assertEqual(mouth_position(actor,5),(270,192,0.0))

    def test_mouth_position_follows_actor_rotation_about_renderer_origin(self):
        actor={"x":791,"y":166,"w":330,"keys":[
            {"t":0,"x":791,"y":166,"angle":0.18},
            {"t":5,"x":791,"y":166,"angle":0.18},
        ]}
        x,y,angle=mouth_position(actor,2.5)
        self.assertEqual((x,y),(907,303))
        self.assertAlmostEqual(angle,0.18)

    def test_mouth_bank_has_distinct_shapes_and_expected_render_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            generate_studio_assets(root)
            patches=load_mouth_patches(root,"student_arya_v1",330)
            self.assertEqual(set(patches),{"closed","small_open","wide_open","smile"})
            self.assertEqual(patches["wide_open"].size,(47,36))
            self.assertIsNotNone(ImageChops.difference(
                patches["closed"].convert("RGB"),patches["smile"].convert("RGB")).getbbox())

if __name__=="__main__":
    unittest.main()
