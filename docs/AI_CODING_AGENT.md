# AI Coding Agent

## Workflow
Manual workflow dispatch → clean checkout → Gemini diff proposal → JSON parsing → path policy → patch application → fixed offline tests → isolated branch → draft pull request.

## Safety boundaries
- Gemini returns a patch; its suggested shell commands are never executed.
- Changes are restricted to src/, tests/, and docs/.
- Workflow files, credentials, environment files, and repository settings are outside the allowlist.
- The working tree must be clean before each run.
- Only fixed test and compile commands execute.
- Pull requests remain drafts. The agent never merges.
- The task is passed through an environment variable, not interpolated into shell source.

## Current limitations
- Reads tracked source, tests and docs up to a 90,000-character context budget.
- Assumes the default branch is main.
- Gemini is needed to generate code; parser and path-policy tests are offline.
- No autonomous repair loop or Actions-log retrieval yet.
