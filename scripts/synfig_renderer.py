"""Small, testable adapter for rendering authored Synfig .sif projects.

This adapter deliberately does not synthesize scenes or edit .sif XML. Scene
templates and character rigs must be authored and visually approved in Synfig.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
from pathlib import Path
from typing import Sequence


class SynfigRenderError(RuntimeError):
    """Raised when Synfig is unavailable or a render fails."""


def find_synfig(executable: str | None = None) -> str:
    """Resolve the Synfig executable without assuming a platform-specific path."""
    candidate = executable or "synfig"
    resolved = shutil.which(candidate)
    if not resolved:
        raise SynfigRenderError(
            f"Synfig executable {candidate!r} was not found on PATH. "
            "Install Synfig Studio and its command-line renderer."
        )
    return resolved


def render_project(
    project: str | Path,
    output: str | Path,
    *,
    executable: str | None = None,
    timeout: int = 600,
    extra_args: Sequence[str] = (),
) -> Path:
    """Render one authored .sif project to an output file using Synfig CLI."""
    source = Path(project).expanduser().resolve()
    destination = Path(output).expanduser().resolve()
    if not source.is_file():
        raise SynfigRenderError(f"Synfig project does not exist: {source}")
    if source.suffix.lower() != ".sif":
        raise SynfigRenderError(f"Expected a .sif project, got: {source.name}")
    if timeout <= 0:
        raise SynfigRenderError("timeout must be a positive number")

    binary = find_synfig(executable)
    destination.parent.mkdir(parents=True, exist_ok=True)
    command = [binary, *extra_args, "-o", str(destination), str(source)]
    try:
        completed = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise SynfigRenderError(
            f"Synfig render exceeded the {timeout}s timeout: {source.name}"
        ) from exc
    except OSError as exc:
        raise SynfigRenderError(f"Could not start Synfig: {exc}") from exc

    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "").strip()
        raise SynfigRenderError(
            f"Synfig exited with status {completed.returncode}."
            + (f" Renderer output: {detail[-2000:]}" if detail else "")
        )
    if not destination.is_file() or destination.stat().st_size == 0:
        raise SynfigRenderError(
            "Synfig returned success but did not create a non-empty output file."
        )
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="Authored Synfig .sif project")
    parser.add_argument("--output", type=Path, required=True, help="Rendered output path")
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--executable", default=None)
    args = parser.parse_args()
    result = render_project(
        args.project,
        args.output,
        executable=args.executable,
        timeout=args.timeout,
    )
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
