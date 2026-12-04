# Physics Studio 2.0

A free-first Physics education production studio for Classes 8–12. The first milestone is a guardrailed Gemini-powered AI coding agent that proposes changes on isolated branches and opens draft pull requests for human review.

## AI Coding Agent

The agent is manually triggered from GitHub Actions. It reads tracked source/tests/docs, asks Gemini for a unified diff, validates the diff and allowed paths, runs fixed offline tests, and proposes a draft PR. It never merges automatically and never executes model-provided shell commands.

## Setup

1. Add a repository Actions secret named `GEMINI_API_KEY`.
2. In Settings → Actions → General, allow read/write workflow permissions and Actions to create pull requests if that option is shown.
3. Open Actions → AI Coding Agent → Run workflow and provide a specific task.
4. Review the draft PR and CI results; merge manually only after review.

Python 3.11+ is required. The core agent uses only the Python standard library.
