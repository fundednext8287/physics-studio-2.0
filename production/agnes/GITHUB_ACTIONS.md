# Agnes video generation through GitHub Actions

This workflow lets GitHub Actions submit a new single-scene clip to the Agnes Video 2.5 Flash API, poll until completion, download the MP4, and publish it as a workflow artifact. It does not control or resume an existing job in the browser Studio; it creates a separate API job.

## One-time setup

1. In the repository, open **Settings → Secrets and variables → Actions**.
2. Add a repository secret named **AGNES_API_KEY**.
3. Paste the Agnes key from the global Agnes account. Never commit it or place it in a workflow input.
4. Keep the existing **GEMINI_API_KEY** secret unchanged; it is unrelated.

## Run a scene

1. Open **Actions → Agnes Video Generator → Run workflow**.
2. Keep the default Newton's First Law Scene 2 prompt or replace it.
3. Choose duration and aspect ratio, then run.
4. Wait for the job to finish. Download **agnes-scene-N** from the run's Artifacts section.

The workflow uses only the free `agnes-video-2.5-flash` model at 720P. Flash clips are 4–12 seconds. The free shared upstream queue can still reject requests or be busy; transient HTTP errors are retried with backoff. A failed/timeout run does not prove the key is invalid.

## Important limits

- This is a new clip, not a retry/resume of the Scene 2 task already open in Agnes Studio. The browser Studio's task ID and session are not available to GitHub.
- The raw Agnes API returns silent video. Voiceover, subtitles, and multi-scene assembly are separate production steps.
- Do not put API keys in prompts, workflow inputs, code, commits, issues, or logs.
