# AI Coding Agent

## Workflow
Manual workflow dispatch → clean checkout → Gemini proposal → Pollinations fallback if needed → JSON parsing → path policy → patch application → fixed offline tests → isolated branch → draft pull request.

## Safety boundaries
- Gemini is primary; Pollinations is fallback. The provider returns a patch; model-suggested shell commands are never executed.
- Provider keys are read only from GitHub Actions secrets and are not written into repository files or logs.
- Pollinations model discovery reads the public text-model catalogue before generation and accepts only models with explicit zero prompt/completion text-token prices and Chat Completions support. It checks price fields both at the model root and inside a nested `pricing` object to handle catalogue response variants. An optional configured model must pass the same checks.
- If no qualifying model is listed, the agent stops before sending a generation request; it never silently falls back to a paid Pollinations model.
- The manual workflow lets the operator choose auto (Gemini then Pollinations), Gemini only, or Pollinations only.
- Gemini generation retries temporary HTTP 429/5xx and connection failures with bounded backoff, then tries configured fallback model IDs. The default fallback is `gemini-3.8-flash`; override the comma-separated list with `GEMINI_FALLBACK_MODELS`. A model HTTP 404 also advances to the next configured model. Authentication and malformed-request errors fail immediately.
- The proposal parser accepts a single optional outer ` ```diff ` or ` ```patch ` wrapper around a generated unified diff and removes only that wrapper. Markdown fences inside added documentation content are preserved; malformed outer fences are rejected before patch application.
- Changes are restricted to src/, tests/, and docs/.
- Workflow files, credentials, environment files, and repository settings are outside the allowlist.
- The working tree must be clean before each run.
- Only fixed test and compile commands execute.
- Pull requests remain drafts. The agent never merges.
- The task is passed through an environment variable, not interpolated into shell source.

## Pollinations discovery diagnostics

If no eligible free model is found, the agent stops before generation and reports a compact diagnostic containing the catalogue entry count, rejection reasons, and a small sample of public model metadata keys/endpoints. This is intended to distinguish missing price declarations from endpoint-schema changes without weakening the free-only selection rule or exposing API keys.

## Current limitations
- Reads tracked source, tests and docs up to a 90,000-character context budget.
- Assumes the default branch is main.
- At least one provider secret is needed to generate code; parser, provider-routing and path-policy tests are offline.
- A zero-priced catalogue entry is not a guarantee of account/key access or upstream availability. The authenticated generation call remains the definitive live check; HTTP 402/401 errors are reported without automatic paid-model retries.
- No autonomous repair loop or Actions-log retrieval yet.
