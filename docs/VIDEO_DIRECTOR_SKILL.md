# Stickman Video Director Skill

Physics Studio 2.0 includes the official `directing-stickman-videos` Agent Skill from [kaomei/stickman-video-director](https://github.com/kaomei/stickman-video-director), pinned as a Git submodule at:

`.agents/skills/directing-stickman-videos/upstream`

## Initialize the skill

Clone this repository with submodules:

```bash
git clone --recurse-submodules https://github.com/fundednext8287/physics-studio-2.0.git
```

If the repository is already cloned:

```bash
git submodule update --init --recursive
```

The project-level skill entrypoint is:

`.agents/skills/directing-stickman-videos/SKILL.md`

It directs the agent to the complete upstream `SKILL.md`, references, scripts, examples, assets, and original license within the submodule.

## Use in this project

Invoke the `directing-stickman-videos` skill when explicitly creating a stickman explainer or storyboard. The Physics Studio wrapper adds project constraints: accurate Classes 8–12 Physics, the existing 60-second Short / 300-second Long targets, age-appropriate educational visuals, no automatic YouTube publishing, and no paid generation without approval.

This installation does **not** yet integrate the upstream Code Engine into the production workflow. It makes the skill and its source available to compatible coding agents. Runtime dependencies and any external generation services must be configured separately and reviewed before use.

## Updating the upstream source

To update the pinned version, run:

```bash
git submodule update --remote --merge .agents/skills/directing-stickman-videos/upstream
```

Review the upstream changelog, license notices, runtime requirements, and changed files before committing an update.

## License

The upstream skill is distributed under the MIT License. Its original license and third-party asset/audio notices remain in the submodule. Third-party media may have separate attribution or usage conditions.
