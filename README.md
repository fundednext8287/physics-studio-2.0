# Physics Studio 2.0

A free-first Physics education production studio for Classes 8–12. The first milestone is a guardrailed Gemini-powered AI coding agent that proposes changes on isolated branches and opens draft pull requests for human review.

## AI Coding Agent

The agent is manually triggered from GitHub Actions. It reads tracked source/tests/docs, asks Gemini first for a unified diff, and falls back to Pollinations if Gemini is unavailable or returns an invalid proposal. It validates the diff and allowed paths, runs fixed offline tests, and proposes a draft PR. It never merges automatically and never executes model-provided shell commands.

## Setup

1. Add repository Actions secrets named `GEMINI_API_KEY` and `POLLINATIONS_API_KEY`. Either provider can run independently; Gemini is tried first.
2. In Settings → Actions → General, allow read/write workflow permissions and Actions to create pull requests if that option is shown.
3. Open Actions → AI Coding Agent → Run workflow and provide a specific task.
4. Review the draft PR and CI results; merge manually only after review.

Python 3.11+ is required. The core agent uses only the Python standard library.


Pollinations uses its OpenAI-compatible API at `https://gen.pollinations.ai/v1/chat/completions`.
The default fallback model is `qwen/qwen3-coder-30b-a3b-instruct`; override it with
the `POLLINATIONS_MODEL` workflow environment setting. Check your Pollinations key budget
and model pricing before running: fallback generation may consume account balance.

## Kinematics core

A tested one-dimensional kinematics library is available in `src/kinematics.py`.
It includes displacement, average velocity/acceleration, and constant-acceleration
equations for velocity, displacement, and speed. See [the Kinematics guide](docs/KINEMATICS.md)
for SI units, sign conventions, examples, validation rules, and limitations.
Run its tests together with the full suite using `python -m unittest discover -s tests -v`.


## Physics Script Generator\n\nGenerate ready-to-record Class 8–12 Hinglish Physics scripts for 60-second Shorts or 300-second Long videos. The GitHub Actions workflow validates scene timing and script structure, then uploads the Markdown script as an artifact. See [Script Generator documentation](docs/SCRIPT_GENERATOR.md).\n\n## Interactive Kinematics lesson

A mobile-friendly, self-contained learning page is in `docs/index.html`. It includes concept explanations, a constant-acceleration motion simulator, a velocity calculator, and a short concept quiz. It has no external JavaScript or CSS dependencies.

To publish it with GitHub Pages, open **Settings → Pages**, choose **Deploy from a branch**, select **main** and the **/docs** folder, then save. The lesson will be served at the repository's GitHub Pages URL once GitHub finishes deployment. The source page can also be opened locally in a browser.


## Stickman Video Director integration

The official `directing-stickman-videos` skill is pinned under `.agents/skills/directing-stickman-videos/upstream`. The AI Coding Agent initializes the submodule and loads the skill, Code Engine contract, runtime guide, B1 style guide and CLI instructions into context for video/animation tasks. Ordinary coding tasks do not require the submodule.

The CI pipeline installs the pinned local renderer dependencies, checks Node/FFmpeg/fonts/canvas/sharp, runs the upstream runtime tests and verifies the B1 landscape workflow contract. These checks do not claim that a finished video has been rendered or visually approved.

For local use, initialize the skill with `git submodule update --init --recursive`. The runtime requires Node.js 20+, FFmpeg/FFprobe and the locked npm dependencies. A production project still needs authored shots, narration audio, aligned captions and its required visual review/approval stages. The skill does not silently generate paid media or publish to YouTube.


## Physics scriptwriting skill

An MIT-licensed Physics Studio adaptation of Sterling Chin's [video-scriptwriter skill](https://github.com/SterlingChin/video-production-skills) is installed at `.agents/skills/video-scriptwriter`. It is tailored for Classes 8–12 Hinglish Physics, story-first narration, viewer interactions, accuracy checks, and Stickman Video Director scene handoff. The AI coding agent loads it for script/video tasks. It improves script quality; it does not itself render video.
