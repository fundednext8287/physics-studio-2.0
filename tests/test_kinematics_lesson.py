from pathlib import Path
import unittest


class KinematicsLessonPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = (Path(__file__).resolve().parents[1] / "docs" / "index.html").read_text(
            encoding="utf-8"
        )

    def test_page_has_core_learning_sections(self):
        for section in (
            "The language of motion",
            "Motion simulator",
            "Equation explorer",
            "Quick concept check",
            "Exam takeaway",
        ):
            with self.subTest(section=section):
                self.assertIn(section, self.page)

    def test_page_teaches_correct_equations_and_units(self):
        for concept in ("Δx = x − x₀", "v̄ = Δx / Δt", "ā = (v − u) / t",
                        "v = u + at", "s = ut + ½at²", "v² = u² + 2as",
                        "m/s²"):
            with self.subTest(concept=concept):
                self.assertIn(concept, self.page)

    def test_interactions_are_present(self):
        for control in ('id="calculate"', 'id="nextQuestion"', 'id="cart"',
                        'aria-live="polite"', 'addEventListener'):
            with self.subTest(control=control):
                self.assertIn(control, self.page)

    def test_page_links_to_calculation_guide(self):
        self.assertIn('href="KINEMATICS.md"', self.page)


if __name__ == "__main__":
    unittest.main()
