from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.synfig_renderer import (
    SynfigRenderError,
    find_synfig,
    render_project,
)


class SynfigRendererTests(unittest.TestCase):
    def test_find_synfig_reports_missing_executable(self):
        with patch("scripts.synfig_renderer.shutil.which", return_value=None):
            with self.assertRaisesRegex(SynfigRenderError, "not found on PATH"):
                find_synfig()

    def test_rejects_missing_project(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(SynfigRenderError, "does not exist"):
                render_project(Path(directory) / "missing.sif", Path(directory) / "out.png")

    def test_rejects_non_synfig_project(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "project.json"
            source.write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(SynfigRenderError, "Expected a .sif"):
                render_project(source, Path(directory) / "out.png")

    def test_rejects_non_positive_timeout(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "scene.sif"
            source.write_text("<canvas/>", encoding="utf-8")
            with self.assertRaisesRegex(SynfigRenderError, "positive"):
                render_project(source, Path(directory) / "out.png", timeout=0)

    def test_success_requires_nonempty_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "scene.sif"
            source.write_text("<canvas/>", encoding="utf-8")
            with patch("scripts.synfig_renderer.find_synfig", return_value="/usr/bin/synfig"), \
                 patch("scripts.synfig_renderer.subprocess.run") as run:
                run.return_value.returncode = 0
                run.return_value.stdout = ""
                run.return_value.stderr = ""
                with self.assertRaisesRegex(SynfigRenderError, "did not create"):
                    render_project(source, root / "nested" / "out.png")
                self.assertEqual(run.call_args.args[0][0], "/usr/bin/synfig")

    def test_success_returns_rendered_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "scene.sif"
            destination = root / "nested" / "out.png"
            source.write_text("<canvas/>", encoding="utf-8")

            def fake_run(command, **kwargs):
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(b"rendered-image")
                class Result:
                    returncode = 0
                    stdout = ""
                    stderr = ""
                return Result()

            with patch("scripts.synfig_renderer.find_synfig", return_value="/usr/bin/synfig"), \
                 patch("scripts.synfig_renderer.subprocess.run", side_effect=fake_run):
                result = render_project(source, destination)
            self.assertEqual(result, destination.resolve())
            self.assertGreater(result.stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()
