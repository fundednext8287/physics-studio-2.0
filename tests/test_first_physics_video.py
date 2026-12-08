import unittest
import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, patch
from scripts.first_physics_video import _synthesize_selected
from scripts.first_physics_video import (CAST_BY_SCENE, CHARACTER_VOICES, DIALOGUE_BY_SCENE, SCENES, SCENE_VISUALS, VOICE_RATE, _layers, approximate_phrase_boundaries, group_word_boundaries, renderer_voice_config, validate_three_character_scene_cast)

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

    def test_braking_scene_uses_a_seatbelted_character_not_a_floating_overlay(self):
        layers = _layers(6, "WHEN THE BUS BRAKES", "student_lean_forward.png", [], 8.0)
        actor = next(layer for layer in layers if layer.get("id") == "student-scene-6")
        image_paths = [layer.get("path") for layer in layers if layer.get("type") == "image"]
        self.assertEqual(actor["path"], "assets/student_arya_v1__seatbelt_restrained.png")
        self.assertEqual(actor["character_id"], "student_arya_v1")
        self.assertEqual(actor["character_action_id"], "seatbelt_restrained")
        self.assertNotIn("assets/seatbelt_overlay.png", image_paths)

    def test_trolley_scene_uses_one_self_contained_comparison_graphic(self):
        layers = _layers(7, "MORE MASS, MORE INERTIA", "student_push.png", [], 7.0)
        image_layers = [layer for layer in layers if layer.get("type") == "image"]
        self.assertTrue(any(layer.get("path") == "assets/trolley_comparison.png" for layer in image_layers))
        self.assertFalse(any(layer.get("text") == "SAME PUSH / DIFFERENT ACCELERATION" for layer in layers))
        trolley = next(layer for layer in image_layers if layer.get("path") == "assets/trolley_comparison.png")
        self.assertLessEqual(trolley["x"] + trolley["w"], 1126.4)

    def test_scene_actions_include_motion_keyframes_not_only_static_poses(self):
        for scene_index in range(1, 9):
            layers = _layers(scene_index, "SCENE", "student_idle.png", [], 5.0)
            actor = next(layer for layer in layers if layer.get("id") == f"student-scene-{scene_index}")
            self.assertEqual(len(actor["keys"]), 2)
            self.assertIn("x", actor["keys"][0])
            self.assertIn("x", actor["keys"][1])
            self.assertIn("y", actor["keys"][1])
        bus_scene = _layers(2, "BUS ACCELERATES", "student_lean_back.png", [], 5.0)
        bus = next(layer for layer in bus_scene if layer.get("path") == "assets/bus.png")
        self.assertNotEqual(bus["keys"][0]["x"], bus["keys"][1]["x"])
        self.assertLessEqual(bus["keys"][1]["x"] + bus["w"] * 720 / 760, 1126.4)

    def test_each_scene_uses_a_semantic_character_action_id(self):
        expected = {
            1: "idle", 2: "surprised_recoil", 3: "question_confused",
            4: "explain_point", 5: "explain_point", 6: "seatbelt_restrained",
            7: "push_object", 8: "celebrate",
        }
        for scene_index, action_id in expected.items():
            layers = _layers(scene_index, "SCENE", "student_idle.png", [], 5.0)
            actor = next(layer for layer in layers if layer.get("id") == f"student-scene-{scene_index}")
            self.assertEqual(actor["character_id"], "student_arya_v1")
            self.assertEqual(actor["character_action_id"], action_id)
            self.assertTrue(actor["path"].endswith(f"__{action_id}.png"))

    def test_trolley_demonstration_has_a_motion_cue(self):
        layers = _layers(7, "MORE MASS, MORE INERTIA", "student_push.png", [], 5.0)
        graphic = next(layer for layer in layers if layer.get("path") == "assets/trolley_comparison.png")
        self.assertEqual(len(graphic["keys"]), 2)
        self.assertNotEqual(graphic["keys"][0]["x"], graphic["keys"][1]["x"])
        self.assertLessEqual(graphic["keys"][1]["x"] + graphic["w"] * 892 / 900, 1126.4)

    def test_all_scenes_are_recomposed_for_vertical_shorts(self):
        for scene_index in range(1, 9):
            layers = _layers(scene_index, "PORTRAIT TEST", "student_idle.png", [], 5.0)
            background = next(layer for layer in layers if layer.get("path", "").endswith("_portrait.png"))
            self.assertEqual(background["x"], 0)
            self.assertEqual(background["y"], 0)
            self.assertEqual(background["w"], 720)
            heading = next(layer for layer in layers if layer.get("type") == "text")
            self.assertEqual((heading["x"], heading["y"], heading["w"]), (100, 230, 1020))
            for layer in layers:
                if layer.get("type") == "image" and not str(layer.get("path","")).endswith("_portrait.png"):
                    self.assertGreaterEqual(layer["x"], 76.8)
                    self.assertLessEqual(layer["x"] + layer["w"], 1126.4)
                    self.assertGreaterEqual(layer["y"], 182.0)
                    path = str(layer.get("path", ""))
                    ratio = (700 / 560 if layer.get("character_id") else
                             360 / 760 if path.endswith("/bus.png") else
                             500 / 900 if path.endswith("/trolley_comparison.png") else
                             300 / 650 if any(name in path for name in ("inertia_card.png", "law_card.png", "takeaway_card.png")) else 0.56)
                    self.assertLessEqual(layer["y"] + layer["w"] * ratio, 1497.9)
            actors = [layer for layer in layers if layer.get("character_id")]
            self.assertTrue(all(100 <= layer["x"] <= 870 for layer in actors))
            self.assertTrue(all(layer["x"] + layer["w"] <= 1126.4 for layer in actors))
            self.assertTrue(all(layer["y"] == 400 for layer in actors))
            self.assertTrue(all(layer["w"] <= 280 for layer in actors))

    def test_three_character_scenes_use_separate_portrait_columns(self):
        layers = _layers(5, "NEWTON'S FIRST LAW", "student_explaining.png", [], 5.0)
        actors = {layer["character_id"]: layer for layer in layers if layer.get("character_id")}
        self.assertEqual(set(actors), {"student_arya_v1", "student_kabir_v1", "teacher_meera_v1"})
        xs = sorted(layer["x"] for layer in actors.values())
        self.assertEqual(xs, [100, 500, 870])
        self.assertTrue(all(layer["x"] >= 76.8 for layer in actors.values()))
        self.assertTrue(all(layer["x"] + layer["w"] <= 1126.4 for layer in actors.values()))
        self.assertLess(actors["student_kabir_v1"]["x"] + actors["student_kabir_v1"]["w"],
                        actors["student_arya_v1"]["x"])
        self.assertLess(actors["student_arya_v1"]["x"] + actors["student_arya_v1"]["w"],
                        actors["teacher_meera_v1"]["x"])

    def test_three_distinct_characters_are_staged_in_real_video_scenes(self):
        cast_ids = {"student_arya_v1"}
        for scene_index in range(1, 9):
            layers = _layers(scene_index, "SCENE", "student_idle.png", [], 5.0)
            actors = [layer for layer in layers if layer.get("character_id")]
            scene_ids = {layer["character_id"] for layer in actors}
            cast_ids.update(scene_ids)
            self.assertIn("student_arya_v1", scene_ids)
            self.assertGreaterEqual(len(scene_ids), 2)
            self.assertTrue(all(layer.get("path", "").startswith("assets/") for layer in actors))
            self.assertTrue(all(layer.get("character_action_id") for layer in actors))
        self.assertEqual(cast_ids, {"student_arya_v1", "student_kabir_v1", "teacher_meera_v1"})

    def test_build_gate_rejects_scene_plans_without_all_three_characters(self):
        shots = [
            {"layers": _layers(i, "SCENE", "student_idle.png", [], 5.0)}
            for i in range(1, 9)
        ]
        validate_three_character_scene_cast(shots)
        broken = [dict(shot, layers=[layer for layer in shot["layers"]
                                    if layer.get("character_id") != "teacher_meera_v1"])
                  for shot in shots]
        with self.assertRaisesRegex(RuntimeError, "Scene 4 has fewer than two visible story characters"):
            validate_three_character_scene_cast(broken)

    def test_teacher_and_friend_have_story_specific_interaction_beats(self):
        teacher_scenes = [i for i, cast in CAST_BY_SCENE.items()
                          if any(entry["character_id"] == "teacher_meera_v1" for entry in cast)]
        friend_scenes = [i for i, cast in CAST_BY_SCENE.items()
                         if any(entry["character_id"] == "student_kabir_v1" for entry in cast)]
        self.assertTrue({4, 5, 6, 8}.issubset(set(teacher_scenes)))
        self.assertTrue({1, 2, 3, 7, 8}.issubset(set(friend_scenes)))
        for cast in CAST_BY_SCENE.values():
            for actor in cast:
                self.assertTrue(actor["character_id"] in {"student_kabir_v1", "teacher_meera_v1"})
                self.assertTrue(actor["action_id"])
                self.assertTrue(actor["expression"])
                self.assertTrue(actor["reason"].strip())

    def test_renderer_voice_config_uses_only_pinned_schema_fields(self):
        voice = renderer_voice_config()
        self.assertEqual(set(voice), {"path", "lead", "tail"})
        self.assertEqual(voice["path"], "narration.wav")
        self.assertEqual(voice["lead"], 0.12)
        self.assertEqual(voice["tail"], 0.30)

    def test_all_portrait_scene_layers_have_stable_ids(self):
        for scene_index in range(1, 9):
            layers = _layers(scene_index, "PORTRAIT TEST", "student_idle.png", [], 5.0)
            ids = [layer.get("id") for layer in layers]
            self.assertEqual(len(ids), len(set(ids)))
            self.assertTrue(all(ids))

    def test_voiceover_default_is_faster_than_original_baseline(self):
        self.assertEqual(VOICE_RATE, "+8%")

    def test_every_scene_has_dialogue_from_visible_cast_with_three_distinct_voices(self):
        self.assertEqual(set(DIALOGUE_BY_SCENE), set(range(1, 9)))
        self.assertEqual(set(CHARACTER_VOICES), {
            "student_arya_v1", "student_kabir_v1", "teacher_meera_v1"
        })
        self.assertEqual(len(set(CHARACTER_VOICES.values())), 3)
        for scene_index, lines in DIALOGUE_BY_SCENE.items():
            visible = {"student_arya_v1"} | {
                actor["character_id"] for actor in CAST_BY_SCENE[scene_index]
            }
            self.assertTrue(lines)
            self.assertTrue(all(speaker in visible for speaker, _ in lines))
            self.assertTrue(all(text.strip() for _, text in lines))

    def test_character_dialogue_has_multiple_turns_and_teacher_explains_the_law(self):
        turns = [line for scene in DIALOGUE_BY_SCENE.values() for line in scene]
        self.assertGreaterEqual(len(turns), 16)
        teacher_lines = [line for speaker, line in turns if speaker == "teacher_meera_v1"]
        self.assertTrue(any("Newton's First Law" in line for line in teacher_lines))
        self.assertTrue(any("mass" in line.lower() for line in teacher_lines))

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


    def test_edge_is_the_default_backend(self):
        with patch.dict("os.environ", {}, clear=True), patch(
            "scripts.first_physics_video._synthesize", new_callable=AsyncMock,
            return_value=([], "Edge TTS en-IN-PrabhatNeural")
        ) as edge:
            result = asyncio.run(_synthesize_selected("hello", "voice", Path("narration.wav")))
        edge.assert_awaited_once()
        self.assertEqual(result[1], "Edge TTS en-IN-PrabhatNeural")
        self.assertEqual(result[2].suffix, ".mp3")

    def test_explicit_offline_backend_uses_wav_adapter_and_no_word_alignment_claim(self):
        with TemporaryDirectory() as tmp, patch.dict("os.environ", {"TTS_BACKEND": "kokoro"}, clear=True), patch(
            "scripts.first_physics_video.synthesize_offline_tts",
            return_value={"generation_seconds": 1.25}
        ) as local:
            result = asyncio.run(_synthesize_selected("namaste physics", "voice", Path(tmp) / "narration.wav"))
            local.assert_called_once()
            self.assertEqual(result[0], [])
            self.assertIn("kokoro local", result[1])
            self.assertEqual(result[2].name, "narration-offline.wav")

    def test_unknown_tts_backend_fails_instead_of_silently_falling_back(self):
        with patch.dict("os.environ", {"TTS_BACKEND": "made-up"}, clear=True):
            with self.assertRaisesRegex(ValueError, "Unsupported TTS_BACKEND"):
                asyncio.run(_synthesize_selected("hello", "voice", Path("narration.wav")))

if __name__== "__main__": unittest.main()
