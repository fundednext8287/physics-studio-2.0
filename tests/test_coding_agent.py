import io
import json
import unittest
import urllib.error
import subprocess
import tempfile
from pathlib import Path
from unittest.mock import patch

from scripts.coding_agent import (
    AgentError,
    enforce_path_policy,
    extract_json_object,
    parse_proposal,
    generate_proposal,
    _is_explicitly_free_chat_model,
    _catalog_diagnostic,
    discover_free_pollinations_model,
    _gemini_request,
    tracked_context,
)


class CodingAgentTests(unittest.TestCase):
    @patch("scripts.coding_agent.time.sleep")
    @patch("scripts.coding_agent.urllib.request.urlopen")
    def test_gemini_503_retries_then_uses_fallback_model(self, urlopen, sleep):
        calls = []

        class FakeResponse:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return b'{"candidates":[{"content":{"parts":[{"text":"{\\"summary\\":\\"ok\\",\\"patch\\":\\"diff\\"}"}]}}]}'

        def fake_open(request, timeout):
            calls.append(request.full_url)
            if "gemini-3.5-flash-lite" in request.full_url:
                raise urllib.error.HTTPError(
                    request.full_url, 503, "Unavailable", {},
                    io.BytesIO(b'{"error":{"message":"temporary overload"}}'),
                )
            return FakeResponse()

        urlopen.side_effect = fake_open
        result = _gemini_request(
            "test-key",
            "gemini-3.5-flash-lite",
            "Return a JSON proposal",
            fallback_models=("gemini-3.8-flash",),
        )

        self.assertIn('"summary":"ok"', result)
        self.assertEqual(sum("gemini-3.5-flash-lite" in url for url in calls), 3)
        self.assertEqual(sum("gemini-3.8-flash" in url for url in calls), 1)
        self.assertEqual(sleep.call_count, 2)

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

    def test_proposal_strips_outer_diff_fence(self):
        raw = json.dumps({
            "summary": "Add kinematics",
            "patch": """ ```diff
diff --git a/src/a.py b/src/a.py
--- a/src/a.py
+++ b/src/a.py
@@ -0,0 +1 @@
+value = 1
``` """,
        })
        summary, patch = parse_proposal(raw)
        self.assertEqual(summary, "Add kinematics")
        self.assertTrue(patch.startswith("diff --git"))
        self.assertFalse(patch.startswith("```"))

    def test_proposal_preserves_markdown_fences_inside_diff(self):
        raw = json.dumps({
            "summary": "Document an example",
            "patch": """diff --git a/docs/example.md b/docs/example.md
+
+```python
+print('ok')
+```""",
        })
        _, patch = parse_proposal(raw)
        self.assertIn("+```python", patch)

    def test_proposal_rejects_incomplete_outer_fence(self):
        raw = json.dumps({
            "summary": "Bad fence",
            "patch": """```diff
diff --git a/a b/a""",
        })
        with self.assertRaises(AgentError):
            parse_proposal(raw)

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

    @patch("scripts.coding_agent.discover_free_pollinations_model", return_value="example/free")
    @patch("scripts.coding_agent._pollinations_request")
    @patch("scripts.coding_agent._gemini_request")
    def test_falls_back_to_pollinations_when_gemini_fails(self, gemini, pollinations, discover):
        gemini.side_effect = AgentError("Gemini unavailable")
        pollinations.return_value = '{"summary":"Pollinations change","patch":"diff"}'
        summary, patch_text, provider = generate_proposal(
            "task", "context", gemini_key="g-key", pollinations_key="p-key"
        )
        self.assertEqual((summary, patch_text, provider), ("Pollinations change", "diff", "Pollinations"))

    def test_pollinations_only_mode(self):
        with patch("scripts.coding_agent.discover_free_pollinations_model", return_value="example/free"), patch(
            "scripts.coding_agent._pollinations_request",
            return_value='{"summary":"Pollinations only","patch":"diff"}',
        ) as pollinations:
            summary, patch_text, provider = generate_proposal(
                "task", "context", gemini_key="", pollinations_key="p-key"
            )
        self.assertEqual(provider, "Pollinations")
        self.assertEqual(summary, "Pollinations only")
        pollinations.assert_called_once()

    @patch("scripts.coding_agent.discover_free_pollinations_model", return_value="example/free")
    @patch("scripts.coding_agent._pollinations_request")
    @patch("scripts.coding_agent._gemini_request")
    def test_explicit_pollinations_selection_skips_gemini(self, gemini, pollinations, discover):
        pollinations.return_value = '{"summary":"Direct Pollinations","patch":"diff"}'
        summary, patch_text, provider = generate_proposal(
            "task", "context", gemini_key="g-key", pollinations_key="p-key",
            provider_mode="pollinations",
        )
        self.assertEqual(provider, "Pollinations")
        gemini.assert_not_called()
        pollinations.assert_called_once()

    def test_catalog_free_model_requires_zero_prices_and_chat_endpoint(self):
        item = {
            "id": "community/example/free-coder",
            "pricing": {"promptTextTokens": "0", "completionTextTokens": "0"},
            "supported_endpoints": ["/v1/chat/completions"],
        }
        self.assertTrue(_is_explicitly_free_chat_model(item))
        item["pricing"]["completionTextTokens"] = "0.000001"
        self.assertFalse(_is_explicitly_free_chat_model(item))

    def test_catalog_accepts_top_level_zero_prices_with_nested_metadata(self):
        item = {
            "id": "community/example/free-coder",
            "promptTextTokens": "0",
            "completionTextTokens": "0",
            "pricing": {"currency": "pollen"},
            "supported_endpoints": ["/v1/chat/completions"],
        }
        self.assertTrue(_is_explicitly_free_chat_model(item))

    def test_catalog_rejects_conflicting_root_and_nested_prices(self):
        item = {
            "id": "community/example/not-free",
            "promptTextTokens": "0",
            "completionTextTokens": "0",
            "pricing": {"completionTextTokens": "0.000001"},
            "supported_endpoints": ["/v1/chat/completions"],
        }
        self.assertFalse(_is_explicitly_free_chat_model(item))

    def test_catalog_diagnostic_explains_rejected_model_shape(self):
        diagnostic = _catalog_diagnostic([{
            "id": "example/model",
            "pricing": {"currency": "pollen"},
            "supported_endpoints": ["legacy-endpoint"],
        }])
        self.assertIn('"catalogue_entries": 1', diagnostic)
        self.assertIn("missing explicit promptTextTokens", diagnostic)
        self.assertIn("pricing_keys", diagnostic)
        self.assertIn("Chat Completions endpoint not explicitly listed", diagnostic)

    def test_catalog_rejects_paid_only_even_with_zero_price(self):
        item = {
            "id": "example/free",
            "paid_only": True,
            "pricing": {"promptTextTokens": 0, "completionTextTokens": 0},
            "supported_endpoints": ["/v1/chat/completions"],
        }
        self.assertFalse(_is_explicitly_free_chat_model(item))

    @patch("scripts.coding_agent.urllib.request.urlopen")
    def test_discovers_free_model_from_live_catalog_shape(self, urlopen):
        class FakeResponse:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self):
                import json
                return json.dumps({"data": [{
                    "id": "example/free-coder",
                    "pricing": {"promptTextTokens": "0", "completionTextTokens": "0"},
                    "supported_endpoints": ["/v1/chat/completions"],
                }]}).encode("utf-8")
        urlopen.return_value = FakeResponse()
        self.assertEqual(discover_free_pollinations_model(), "example/free-coder")

    @patch("scripts.coding_agent.urllib.request.urlopen")
    def test_discovery_fails_closed_when_no_free_model(self, urlopen):
        class FakeResponse:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self):
                import json
                return json.dumps({"data": [{
                    "id": "example/paid",
                    "pricing": {"promptTextTokens": "0.0001", "completionTextTokens": "0.0002"},
                    "supported_endpoints": ["/v1/chat/completions"],
                }]}).encode("utf-8")
        urlopen.return_value = FakeResponse()
        with self.assertRaises(AgentError):
            discover_free_pollinations_model()

    def test_rejects_unknown_provider_selection(self):
        with self.assertRaises(AgentError):
            generate_proposal(
                "task", "context", gemini_key="g-key", pollinations_key="p-key",
                provider_mode="unknown",
            )


    def test_video_task_loads_official_stickman_skill_context(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            files = {
                ".agents/skills/video-scriptwriter/SKILL.md": "Physics Studio scriptwriter skill",
                ".agents/skills/directing-stickman-videos/SKILL.md": "Physics Studio wrapper",
                ".agents/skills/directing-stickman-videos/upstream/skills/directing-stickman-videos/SKILL.md": "Official upstream instructions",
                ".agents/skills/directing-stickman-videos/upstream/skills/directing-stickman-videos/references/autopilot.md": "Code Engine contract",
                ".agents/skills/directing-stickman-videos/upstream/skills/directing-stickman-videos/references/autopilot-runtime.md": "Runtime manifest contract",
                ".agents/skills/directing-stickman-videos/upstream/skills/directing-stickman-videos/references/b1-minimal-handdrawn.md": "B1 style guide",
                ".agents/skills/directing-stickman-videos/upstream/skills/directing-stickman-videos/scripts/autopilot.mjs": "CLI entrypoint",
                "src/example.py": "project implementation",
            }
            for name, content in files.items():
                path = repo / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
            completed = subprocess.CompletedProcess(["git", "ls-files"], 0, stdout="src/example.py\n", stderr="")
            with patch("scripts.coding_agent._run", return_value=completed):
                context = tracked_context(repo, task="Build a stickman Physics explainer video")
            for expected in (
                "Physics Studio scriptwriter skill", "Physics Studio wrapper", "Official upstream instructions",
                "Code Engine contract", "Runtime manifest contract",
                "B1 style guide", "CLI entrypoint", "project implementation",
            ):
                self.assertIn(expected, context)

    def test_script_task_loads_scriptwriter_skill_without_director_submodule(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            skill = repo / ".agents/skills/video-scriptwriter/SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.write_text("Physics Studio scriptwriter skill", encoding="utf-8")
            completed = subprocess.CompletedProcess(["git", "ls-files"], 0, stdout="", stderr="")
            with patch("scripts.coding_agent._run", return_value=completed):
                context = tracked_context(repo, task="Improve the narration script")
            self.assertIn("Physics Studio scriptwriter skill", context)
            self.assertNotIn("Official Stickman Video Director skill", context)

    def test_script_task_fails_clearly_when_scriptwriter_skill_is_missing(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(AgentError, "scriptwriter skill is not installed"):
                tracked_context(Path(temp), task="Write a narration script")

    def test_non_video_task_does_not_require_or_load_stickman_submodule(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            source = repo / "src/example.py"
            source.parent.mkdir(parents=True)
            source.write_text("plain project source", encoding="utf-8")
            completed = subprocess.CompletedProcess(["git", "ls-files"], 0, stdout="src/example.py\n", stderr="")
            with patch("scripts.coding_agent._run", return_value=completed):
                context = tracked_context(repo, task="Fix a kinematics calculation")
            self.assertIn("plain project source", context)
            self.assertNotIn("Official Stickman Video Director skill", context)

    def test_video_task_fails_clearly_when_skill_submodule_is_missing(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            script_skill = repo / ".agents/skills/video-scriptwriter/SKILL.md"
            script_skill.parent.mkdir(parents=True)
            script_skill.write_text("Physics scriptwriter skill", encoding="utf-8")
            with patch("scripts.coding_agent._run") as run:
                with self.assertRaisesRegex(AgentError, "git submodule update --init --recursive"):
                    tracked_context(repo, task="Render a stickman animation")
                run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
