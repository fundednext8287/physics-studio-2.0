---
name: directing-stickman-videos
description: "Direct and produce educational stickman animation videos for Physics Studio 2.0. Use when the user explicitly requests stickman explainers, storyboards, or stick-figure animation. The full upstream skill and its references are pinned in the upstream submodule."
---

# Directing Stickman Videos — Physics Studio 2.0

This project vendors the official upstream skill as a Git submodule. Before using this skill, read the complete upstream instructions:

`upstream/skills/directing-stickman-videos/SKILL.md`

Resolve every linked reference, script, asset, and example relative to:

`upstream/skills/directing-stickman-videos/`

Do not assume the upstream files are available until the submodule has been initialized. If the path is missing, report that the checkout needs:

`git submodule update --init --recursive`

## Physics Studio project constraints

- Use this skill only when stickman animation is requested or selected for a project. It does not replace the existing Physics Script Generator.
- Target CBSE/NCERT/HBSE Physics for Classes 8–12. Keep explanations scientifically accurate, use Hinglish when requested, define symbols and SI units, and preserve the approved 60-second Short / 300-second Long target.
- Treat the existing validated script as the source of truth. Do not invent facts, values, experiments, or unsupported visual claims.
- Prefer educational whiteboard/line-art direction when appropriate. Choose the style only after considering the topic and the user's explicit preference.
- Keep all visuals age-appropriate and educational. Do not introduce violent or dangerous-action content.
- Never trigger paid image/video generation, external API usage, or publishing without the user's explicit authorization.
- Do not upload to YouTube automatically. Deliver local render artifacts for manual review and upload.
- Do not replace or modify the existing script generator, TTS, or video pipeline merely by installing this skill. Any production integration must be a separate, tested change.

## Source and license

Official source: https://github.com/kaomei/stickman-video-director

The upstream repository is pinned as a submodule. Retain its original license and attribution notices when using or redistributing its files.
