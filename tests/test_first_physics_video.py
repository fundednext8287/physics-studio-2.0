import unittest
from scripts.first_physics_video import approximate_phrase_boundaries, group_word_boundaries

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
\n    def test_empty_boundaries(self):
        self.assertEqual(group_word_boundaries([],0,0.12),[])

if __name__=="__main__": unittest.main()
