# AI Coding Agent

## Workflow
Manual workflow dispatch → clean checkout → Gemini proposal → Pollinations fallback if needed → JSON parsing → path policy → patch application → fixed offline tests → isolated branch → draft pull request.

## Safety boundaries
- Gemini is primary; Pollinations is fallback. The provider returns a patch; model-suggested shell commands are never executed.
- Provider keys are read only from GitHub Actions secrets and are not written into repository files or logs.
- Pollinations requests use its official OpenAI-compatible Chat Completions endpoint and a configurable model.
- The manual workflow lets the operator choose auto (Gemini then Pollinations), Gemini only, or Pollinations only.
- Changes are restricted to src/, tests/, and docs/.
- Workflow files, credentials, environment files, and repository settings are outside the allowlist.
- The working tree must be clean before each run.
- Only fixed test and compile commands execute.
- Pull requests remain drafts. The agent never merges.
- The task is passed through an environment variable, not interpolated into shell source.

## Current limitations
- Reads tracked source, tests and docs up to a 90,000-character context budget.
- Assumes the default branch is main.
- At least one provider secret is needed to generate code; parser, provider-routing and path-policy tests are offline.
- Pollinations model availability, permissions and cost depend on the user's key and current model catalog. A Pollinations-only run can verify that provider without deliberately breaking Gemini.
- No autonomous repair loop or Actions-log retrieval yet.
