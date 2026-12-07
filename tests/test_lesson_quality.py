import unittest

from scripts.lesson_quality import (
    audit_lesson, character_asset_checks, physics_claim_checks, story_structure_checks,
)

def sample():
    return {
        "topic": "Newton's First Law and inertia",
        "exam_takeaway": "Inertia is resistance to a change in the state of motion; mass measures inertia.",
        "learning_objectives": ["Explain inertia using a bus example."],
        "key_formulas": [],
        "scenes": [
            {"purpose":"hook","narration":"Why do you lurch when a bus starts?","visual_plan":{"action":"A student stands beside a stopped bus, then notices it start."}},
            {"purpose":"interaction","narration":"Predict what happens next. Nahi, no force pulls you backward; the body resists a change.","visual_plan":{"action":"The student raises a hand and points toward the moving bus."}},
            {"purpose":"concept","narration":"Newton's First Law says zero net external force means rest or constant velocity.","visual_plan":{"action":"A law card appears beside a student pointing at the equation."}},
        ],
    }

class LessonQualityTests(unittest.TestCase):
    def test_valid_newton_law_script_has_no_physics_warning(self):
        self.assertEqual(physics_claim_checks(sample()), [])

    def test_flags_inertia_as_force(self):
        data = sample()
        data["scenes"][2]["narration"] = "Inertia is a force that pushes objects."
        self.assertTrue(any("Potentially incorrect" in x for x in physics_claim_checks(data)))

    def test_story_checks_detect_missing_interaction(self):
        data = sample()
        data["scenes"] = data["scenes"][:1]
        self.assertTrue(story_structure_checks(data))

    def test_character_ids_are_checked_against_manifest(self):
        data = sample()
        data["scenes"][0]["character_action_id"] = "teleport"
        warnings = character_asset_checks(data, {"actions":{"idle":{}}})
        self.assertIn("unknown character action ID: teleport", warnings[0])

    def test_audit_never_claims_full_physics_certification(self):
        report = audit_lesson(sample(), {"actions":{"idle":{}}})
        self.assertTrue(report["human_teacher_review_required"])
        self.assertIn("review_required", report["status"])

if __name__ == "__main__":
    unittest.main()
