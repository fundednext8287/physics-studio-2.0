# Physics Script Generator

The Physics Script Generator creates ready-to-record, scene-by-scene scripts for Classes 8–12.

## Generate a script in GitHub Actions

Open **Actions → Physics Script Generator → Run workflow** and enter:
- Class (8–12)
- Topic or chapter
- Format: 60-second Short or 300-second Long
- Provider: automatic (Gemini, then eligible free Pollinations), Gemini only, or Pollinations only

The workflow stores the Markdown script as a downloadable Actions artifact. It does not publish videos or commit generated scripts to the repository.

## Local use

Python 3.11+; no third-party packages are required.

```bash
export GEMINI_API_KEY="your-key"
python -m scripts.physics_script_generator --class-level "Class 9" --topic "Motion" --format short
```

Use `--format long` for a 300-second script. Use `--provider gemini`, `pollinations`, or `auto` to choose the provider.

## Quality checks

The generator validates required fields, class/format consistency, positive scene durations, exact total duration, scene narration and visual directions, and a broad voiceover word-count range. It returns a readable Markdown script with learning objectives, formulas and units, voiceover, visual direction, on-screen text, and an exam takeaway.

AI-generated educational content still needs a subject-matter review before recording. The generator does not independently prove every physics statement correct.

## Accuracy and visual direction

Prompts now explicitly distinguish non-negative distance from positive distance, define displacement as vector change in position, and require the magnitude relation |displacement| <= distance. For one-dimensional motion, the sign convention must be stated before interpreting signs. These are prompt-level safeguards, not an automated proof checker; review generated physics content before recording.

Every scene must provide a structured visual plan: subjects, observable action, camera framing, physics overlay, and transition to the next scene. The validator rejects missing fields and very short/vague action descriptions. This improves production specificity but does not guarantee animation quality or physical correctness.


## Installed scriptwriting skill

The MIT-licensed Physics Studio adaptation of Sterling Chin's `video-scriptwriter` skill is installed at `.agents/skills/video-scriptwriter/SKILL.md`. It adds a story-first spoken-narration workflow, interaction beats, a Physics accuracy gate, and a concrete scene handoff for Stickman Video Director. Script-related AI coding-agent tasks load it automatically, and the generator prompt follows its core writing rules. The skill does not render video or generate audio. See the adjacent LICENSE and upstream project: https://github.com/SterlingChin/video-production-skills.
