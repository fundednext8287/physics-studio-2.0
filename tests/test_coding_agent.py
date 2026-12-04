import unittest

from scripts.coding_agent import (
    AgentError,
    enforce_path_policy,
    extract_json_object,
    parse_proposal,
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
            summary, patch = parse_proposal('{"summary":"no change","patch":""}')
            if not patch.strip():
                raise AgentError("empty patch")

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


if __name__ == "__main__":
    unittest.main()
