# Synfig Studio integration

## Purpose

Synfig is being introduced as a 2D animation/rendering component for Physics
Studio 2.0. It is intended for authored character rigs, reusable actions,
expressions, props and scene templates. Python remains responsible for lesson
planning, dialogue/audio timing and orchestration; FFmpeg remains responsible
for final video assembly.

Official project: https://www.synfig.org/
Source repository: https://github.com/synfig/synfig

## Current integration status

This first integration adds:

- A Python command-line adapter at `scripts/synfig_renderer.py`.
- Unit tests for executable discovery, input validation, render failures and
  successful output verification.
- A dedicated GitHub Actions smoke workflow that installs Synfig and checks
  that its command-line renderer is available.
- This integration guide.

**This is infrastructure integration, not a completed animation pipeline.**
The existing Stickman renderer is not removed or silently replaced. There are
not yet approved Synfig character rigs, action templates, scene templates or
a production Synfig render fixture in this repository.

## Local installation

Install Synfig Studio for your operating system from the official website.
Ensure the `synfig` command-line executable is available on PATH.

Check the installation:

```bash
synfig --version
```

Run adapter tests:

```bash
python -m unittest tests.test_synfig_renderer -v
```

Render an authored project:

```bash
python -m scripts.synfig_renderer path/to/scene.sif --output output/scene.png
```

The adapter uses Synfig's CLI output option and verifies that a non-empty output
file was produced. It does not rewrite project files or invent scene content.

## Asset conventions planned for the next phase

```text
synfig/
  characters/
    arya/
    kabir/
    meera/
  actions/
    idle/
    walk/
    point/
    explain/
    surprised/
  expressions/
  props/
  scenes/
  templates/
```

Each authored asset should have a short README or manifest describing its
canvas size, frame rate, duration, character/action IDs, required dependencies
and licence/provenance. Reuse should be tested before it is used in generated
videos.

## Production integration sequence

1. Prove the CLI renderer works on GitHub's Linux runner.
2. Commit one simple, original Synfig project and render it in CI.
3. Create and visually approve a reusable character rig.
4. Author a small action/pose library and expression/mouth-shape set.
5. Define a validated scene-plan schema that maps script dialogue to assets.
6. Connect speaker timings to mouth-shape cues.
7. Render scene outputs and assemble them with FFmpeg.
8. Add frame-level composition checks and human visual review before marking
   any video publish-ready.

## Quality and safety gates

- Never treat a successful process exit as visual approval.
- Fail if a render is missing, empty, corrupt or has unexpected dimensions.
- Keep authored Synfig source files with the MP4 artifact for reproducibility.
- Preserve the current no-auto-YouTube-upload policy.
- Do not remove the current renderer until the Synfig path has passed the same
  regression and visual review requirements on representative Shorts and long
  videos.
