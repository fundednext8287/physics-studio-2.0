---
name: physics-video-scriptwriter
description: Create engaging, accurate, production-ready Hinglish Physics scripts for Classes 8-12, with a complete spoken narration and scene handoff for Stickman Video Director.
license: MIT
---

# Physics Video Scriptwriter

Adapted for Physics Studio 2.0 from Sterling Chin's MIT-licensed `video-scriptwriter` skill (https://github.com/SterlingChin/video-production-skills). See the adjacent LICENSE. This skill improves the writing and scene handoff; it does not render video or generate audio by itself.

## Mission

Write scripts students actually want to watch and can accurately learn from. The script must sound natural aloud, teach one clear idea at a time, and give the renderer concrete visual actions that demonstrate the Physics.

## Fixed channel requirements

- Audience: CBSE/HBSE/NCERT-style school Physics, Classes 8-12.
- Spoken language: natural Hinglish in Latin script. Keep standard scientific vocabulary, symbols, and formula names in English.
- Style: curiosity-led, story-driven, interactive, warm, witty, and clear. Avoid childish overacting, robotic textbook recitation, filler intros, fake suspense, and generic motivational endings.
- Typical outputs: 60-second Short or 300-second Long. Respect the requested target exactly in scene-duration totals.
- No automatic YouTube publishing. Deliver a reviewable script artifact.

## Writing workflow

1. **Find the learning story.** Establish the class, topic, prerequisites, one-sentence takeaway, and the misconception or everyday puzzle that makes the concept interesting. Use project context rather than asking the user to repeat known requirements.
2. **Build the narrative spine.** Hook → relatable problem → prediction/question → discovery → correct Physics explanation → worked example or visual demonstration → recap/exam takeaway. Use one recurring analogy or story thread where it helps; explicitly state where the analogy stops matching reality.
3. **Draft for the ear.** Write every spoken word. Use short, speakable Hinglish sentences, varied rhythm, natural transitions, purposeful pauses, and emphasis only where it helps. Avoid tongue-twisters, repeated definitions, long clauses, and saying what is already obvious on screen.
4. **Make it interactive.** Include at least one meaningful prediction or quick question in a Short and 2-3 in a Long. Give the viewer a beat to think, then explain the answer in the same video.
5. **Audit truth and payoff.** Check each factual claim, formula, unit, sign convention, assumption, example calculation, metaphor, and visual implication. Remove unsupported claims. A clear analogy is not proof of scientific accuracy.
6. **Prepare the scene handoff.** Separate narration from visual directions. Give each scene one dominant visual idea, a concrete action with a start and end state, camera framing, accurate Physics overlay, short on-screen copy, and transition.
7. **Measure honestly.** Report narration word count. Timing from word count is only an estimate. Say “duration not yet measured; spoken-read check incomplete” until a matching timed read or generated audio is actually measured.

## Physics accuracy rules

- Use the requested class level; explain prerequisites when needed.
- Define every symbol and SI unit before or immediately after first use.
- State the conditions and assumptions under which a formula or law applies.
- Distinguish scalars from vectors and distance from displacement correctly.
- Check dimensions, signs, units, and arithmetic in every worked example.
- Never invent experiment results, statistics, textbook quotations, syllabus claims, or unsupported facts.
- Never describe a diagram as to scale unless it is.
- Narration, labels, arrows, character actions, and diagrams must agree physically.
- For one-dimensional motion, all path visuals remain on one straight axis; state the sign convention before interpreting signs.

## Scene format for Stickman Video Director

For every scene include:
- Stable scene number and duration in seconds.
- Purpose / the exact learning beat.
- Exact word-for-word Hinglish narration.
- Visible subjects and selected character, if any.
- Observable action: opening state → movement → settled state.
- Character expression or emotion when relevant.
- Camera size, angle, and framing.
- Physics overlay: axes, vectors, labels, formula, units, and assumptions.
- Concise on-screen text, separate from narration.
- Transition into the next scene.
- Truth check: why the visual correctly represents the spoken concept.

Only use character, background, expression, or action IDs verified in the repository's asset registry or renderer manifest. Never invent IDs, asset names, paths, or character identities. If a required asset is unavailable, mark it `MISSING_ASSET: description` so it can be created or mapped later. Keep character identity and screen direction consistent across scenes.

## Quality gate before delivery

- A cold viewer can state what they learned after one watch.
- The opening creates curiosity without misleading the viewer.
- Each scene advances the explanation; no scene exists only to fill time.
- Every formula has defined symbols, units, and conditions.
- The narration sounds natural when read aloud.
- Interaction beats are answered, not left hanging.
- The visuals show the concept rather than merely decorating the screen.
- Scene durations add to the requested total.
- Word count and timing status are reported honestly.
- The script is a draft until Physics and narration are reviewed; do not render from an unreviewed script.
