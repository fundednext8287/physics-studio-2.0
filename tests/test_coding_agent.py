import unittest
from unittest.mock import patch

from scripts.coding_agent import (
    AgentError,
    enforce_path_policy,
    extract_json_object,
    parse_proposal,
    generate_proposal,
)


class CodingAgentTests(unittest.TestCase):
    def test_plain_json(self):
        self.assertEqual(extract_json_object('{"summary":"ok","patch":"diff"}')["summary"], "ok")

    def test_markdown_fence(self):
        value = extract_json_object('```json\n{"summary":"ok","patch":"x"}\n```')
        self.assertEqual(value["patch"], "x")

    def test_literal_newline_in_json_string(self):
        value = extract_json_object('{"summary":"line one\nline two","patch":"diff"}')
        self.assertEqual(value["summary"], "line one\nline two")

    def test_non_object_rejected(self):
        with self.assertRaises(AgentError):
            extract_json_object('["not", "an object"]')

    def test_empty_patch_rejected(self):
        with self.assertRaises(AgentError):
            parse_proposal('{"summary":"no change","patch":""}')

    def test_valid_proposal(self):
        summary, patch = parse_proposal('{"summary":"Add tests","patch":"diff --git a/a b/a\\n"}')
        self.assertEqual(summary, "Add tests")
        self.assertIn("diff --git", patch)

    def test_forbidden_path_rejected(self):
        with self.assertRaises(AgentError):
            enforce_path_policy([".github/workflows/ci.yml"])

    def test_path_traversal_rejected(self):
        with self.assertRaises(AgentError):
            enforce_path_policy(["src/../../.github/workflows/ci.yml"])

    def test_allowed_paths(self):
        enforce_path_policy(["src/module.py", "tests/test_module.py", "docs/design.md"])

    @patch("scripts.coding_agent._pollinations_request")
    @patch("scripts.coding_agent._gemini_request")
    def test_uses_gemini_first(self, gemini, pollinations):
        gemini.return_value = '{"summary":"Gemini change","patch":"diff"}'
        summary, patch_text, provider = generate_proposal(
            "task", "context", gemini_key="g-key", pollinations_key="p-key"
        )
        self.assertEqual((summary, patch_text, provider), ("Gemini change", "diff", "Gemini"))
        pollinations.assert_not_called()

    @patch("scripts.coding_agent._pollinations_request")
    @patch("scripts.coding_agent._gemini_request")
    def test_falls_back_to_pollinations_when_gemini_fails(self, gemini, pollinations):
        gemini.side_effect = AgentError("Gemini unavailable")
        pollinations.return_value = '{"summary":"Pollinations change","patch":"diff"}'
        summary, patch_text, provider = generate_proposal(
            "task", "context", gemini_key="g-key", pollinations_key="p-key"
        )
        self.assertEqual((summary, patch_text, provider), ("Pollinations change", "diff", "Pollinations"))

    def test_pollinations_only_mode(self):
        with patch(
            "scripts.coding_agent._pollinations_request",
            return_value='{"summary":"Pollinations only","patch":"diff"}',
        ) as pollinations:
            summary, patch_text, provider = generate_proposal(
                "task", "context", gemini_key="", pollinations_key="p-key"
            )
        self.assertEqual(provider, "Pollinations")
        self.assertEqual(summary, "Pollinations only")
        pollinations.assert_called_once()

    @patch("scripts.coding_agent._pollinations_request")
    @patch("scripts.coding_agent._gemini_request")
    def test_explicit_pollinations_selection_skips_gemini(self, gemini, pollinations):
        pollinations.return_value = '{"summary":"Direct Pollinations","patch":"diff"}'
        summary, patch_text, provider = generate_proposal(
            "task", "context", gemini_key="g-key", pollinations_key="p-key",
            provider_mode="pollinations",
        )
        self.assertEqual(provider, "Pollinations")
        gemini.assert_not_called()
        pollinations.assert_called_once()

    def test_rejects_unknown_provider_selection(self):
        with self.assertRaises(AgentError):
            generate_proposal(
                "task", "context", gemini_key="g-key", pollinations_key="p-key",
                provider_mode="unknown",
            )


if __name__ == "__main__":
    unittest.main()
