# AI Agent + Stickman Video Director integration

## What is connected

- The AI Coding Agent checks out the pinned Stickman Video Director submodule for every manual coding-agent run.
- For tasks mentioning stickman, video, animation, storyboard or rendering, the agent receives the Physics Studio wrapper plus the upstream skill, Code Engine contract, runtime guide, B1 style reference and CLI source as additional prompt context.
- Non-video coding tasks do not require the skill checkout.
- The agent remains guardrailed: it proposes a patch, checks allowed paths, runs Python tests/compile, and opens a draft PR. It does not execute model-provided shell commands or merge its own PR.

## Runtime verification in CI

The `stickman-runtime` job initializes the pinned submodule, installs its lockfile-pinned Node dependencies, checks the local renderer prerequisites with `doctor --style B1`, runs the upstream Node test suite, and verifies the read-only B1 16:9 workflow description.

This is an installation and runtime-contract check, not a finished-video render. The upstream Code Engine expects a project with authored shots, narration audio, aligned captions and supporting assets. Its preview and visual-review gates must be followed before a full film is rendered or delivered.

## Commands

From the installed skill directory:

```bash
npm ci
npm run doctor -- --style B1
npm test
node scripts/autopilot.mjs workflow --style B1 --ratio 16:9
```

Initialize the submodule in an existing clone with:

```bash
git submodule update --init --recursive
```

## Production boundaries

- Existing validated Physics scripts remain the factual source.
- Target Classes 8–12, Hinglish when requested, 60-second Shorts and 300-second Long videos.
- No paid image/audio/video calls without explicit authorization.
- No automatic YouTube upload.
- Technical checks never imply visual quality, sample equivalence, user approval or delivery readiness.
