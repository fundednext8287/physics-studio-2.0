---
name: karpathy-engineering-guidelines
description: Apply careful, simple, surgical, goal-driven engineering practices to all Physics Studio code and automation changes.
---

# Karpathy-style Engineering Guidelines for Physics Studio

These are project-adapted summaries of the publicly described engineering principles in the community repository [multica-ai/andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills). This file is an original adaptation, not a copy of its source file. The upstream repository does not declare a licence; this project therefore does not redistribute upstream text.

## 1. Understand before changing

- Inspect the relevant implementation, callers, tests, workflows, and current branch before editing.
- Write down the concrete user goal, assumptions, and acceptance checks.
- If requirements conflict or a critical detail is genuinely ambiguous, stop and ask one focused question.
- Prefer a small explanation of trade-offs over silently choosing a risky interpretation.

## 2. Keep the solution simple

- Implement only the requested behavior.
- Prefer existing dependencies, interfaces, and project conventions.
- Avoid speculative abstractions, unnecessary configuration, and dependency growth.
- Keep optional services optional; never make an untested voice or renderer the default.

## 3. Make surgical changes

- Touch only files required by the goal.
- Do not refactor unrelated code or rewrite working workflows.
- Preserve existing output contracts, asset paths, caption formats, and fallback behavior.
- Remove only dead code made obsolete by the current change.

## 4. Define observable success

- Add or update regression tests before relying on a code change.
- Run focused tests, then the relevant full test suite and CI workflow.
- For video changes, verify the produced MP4 with ffprobe and inspect duration, dimensions, frame rate, audio stream, captions, and artifact contents.
- Distinguish unit-test success from a successful render and from human visual/audio acceptance.
- Never claim word-level caption sync unless the selected TTS backend provides measured word boundaries.

## 5. Report evidence, not confidence

Every completion report must list:
- Changed files and behavior.
- Exact test and workflow results, including failures.
- Artifact names/links and measured media properties when available.
- Known limitations and remaining human-review requirements.
- Whether changes are in a draft PR or merged to main.

## Physics Studio-specific safeguards

- Keep Edge TTS as the default until offline voice quality and runtime are measured on the same Hinglish script.
- Explicitly selected offline TTS failures must be visible; never silently switch engines.
- Kokoro, Piper, and wrapper engines must be opt-in and configured with a valid local model/voice.
- Never add provider credentials, paid services, automatic YouTube upload, or model downloads without explicit project need.
- Physics correctness, narration, on-screen labels, and character actions must agree.
- Do not label prototype artwork as production-quality without review.
