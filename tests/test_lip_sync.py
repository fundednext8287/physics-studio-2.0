import unittest
from scripts.lip_sync import (
    cues_from_word_boundaries, estimated_phrase_cues, validate_mouth_cues,
)

class LipSyncTests(unittest.TestCase):
    def test_edge_word_boundaries_convert_100ns_to_video_seconds(self):
        cues = cues_from_word_boundaries([
            {"text":"Hello","offset":10_000_000,"duration":4_000_000}
        ], lead_seconds=0.12)
        self.assertEqual(cues[0]["start"], 1.12)
        self.assertEqual(cues[0]["end"], 1.52)
        self.assertEqual(cues[0]["source"], "edge_word_boundary")

    def test_estimated_phrases_are_explicitly_not_phoneme_accurate(self):
        cues = estimated_phrase_cues([
            {"text":"Physics is fun","offset":0,"duration":3_000_000}
        ])
        self.assertGreaterEqual(len(cues), 2)
        self.assertEqual({x["source"] for x in cues}, {"estimated_phrase_activity"})
        self.assertTrue(all(x["word"] is None for x in cues))

    def test_invalid_and_out_of_timeline_cues_are_flagged(self):
        cues = [{"start":0.5,"end":1.5,"mouth_shape":"open"}]
        issues = validate_mouth_cues(cues, 1.0)
        self.assertTrue(any("exceeds" in x for x in issues))
        self.assertTrue(any("unknown mouth shape" in x for x in issues))

    def test_simultaneous_dialogue_cues_are_validated_per_speaker(self):
        cues = [
            {"character_id":"student_arya_v1","start":1.0,"end":1.5,"mouth_shape":"wide_open"},
            {"character_id":"student_kabir_v1","start":1.0,"end":1.5,"mouth_shape":"small_open"},
        ]
        self.assertEqual(validate_mouth_cues(cues, 2.0), [])

    def test_cues_keep_character_identity(self):
        cues = cues_from_word_boundaries(
            [{"text":"Namaste","offset":0,"duration":2_000_000}],
            character_id="student_kabir_v1",
        )
        self.assertEqual(cues[0]["character_id"], "student_kabir_v1")

if __name__ == "__main__":
    unittest.main()
