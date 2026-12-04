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
