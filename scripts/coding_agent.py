"""Guardrailed Gemini coding agent: propose diff, validate, and open a draft PR."""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
DEFAULT_MODEL = "gemini-3.5-flash-lite"
DEFAULT_GEMINI_FALLBACK_MODELS = ("gemini-3.8-flash",)
DEFAULT_POLLINATIONS_MODEL = ""  # Discover a zero-priced model from the live catalogue.
POLLINATIONS_CHAT_URL = "https://gen.pollinations.ai/v1/chat/completions"
POLLINATIONS_TEXT_MODELS_URL = "https://gen.pollinations.ai/text/models?reliability=all"
REQUIRED_FREE_PRICE_FIELDS = ("promptTextTokens", "completionTextTokens")
ALLOWED_PREFIXES = ("src/", "tests/", "docs/")
MAX_CONTEXT_CHARS = 90_000
MAX_VIDEO_CONTEXT_CHARS = 180_000
VIDEO_TASK_PATTERN = re.compile(r"\b(stickman|stick figure|video|animation|storyboard|renderer|rendering)\b", re.IGNORECASE)
SCRIPT_TASK_PATTERN = re.compile(r"\b(script|scriptwriting|narration|voiceover|spoken read|lesson script)\b", re.IGNORECASE)
MAX_RETRIES = 3


class AgentError(RuntimeError):
    """Expected, user-actionable agent failure."""


def _run(command: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(command, text=True, capture_output=True, check=False)
    if check and result.returncode:
        raise AgentError(
            f"Command failed ({result.returncode}): {' '.join(command)}\n"
            f"{result.stdout[-4000:]}\n{result.stderr[-4000:]}"
        )
    return result


def tracked_context(repo: Path, task: str = "") -> str:
    """Load repository context and the installed video-director skill when relevant."""
    is_video_task = bool(VIDEO_TASK_PATTERN.search(task))
    is_script_task = bool(SCRIPT_TASK_PATTERN.search(task)) or is_video_task
    context_limit = MAX_VIDEO_CONTEXT_CHARS if is_video_task or is_script_task else MAX_CONTEXT_CHARS
    chunks: list[str] = []
    used = 0

    if is_script_task:
        script_path = repo / ".agents/skills/video-scriptwriter/SKILL.md"
        if not script_path.is_file():
            raise AgentError("Physics scriptwriter skill is not installed in this checkout. Missing: " + str(script_path.relative_to(repo)))
        script_content = script_path.read_text(encoding="utf-8")
        block = f"\n===== Physics Studio video scriptwriter skill: {script_path.relative_to(repo)} =====\n{script_content}\n"
        if used + len(block) > context_limit:
            raise AgentError(f"Installed scriptwriter skill context exceeds the {context_limit}-character limit.")
        chunks.append(block)
        used += len(block)

    if is_video_task:
        skill_root = repo / ".agents/skills/directing-stickman-videos"
        upstream_root = skill_root / "upstream/skills/directing-stickman-videos"
        skill_files = (
            (skill_root / "SKILL.md", "Physics Studio skill wrapper"),
            (upstream_root / "SKILL.md", "Official Stickman Video Director skill"),
            (upstream_root / "references/autopilot.md", "Stickman Code Engine production contract"),
            (upstream_root / "references/autopilot-runtime.md", "Stickman runtime and project manifest"),
            (upstream_root / "references/b1-minimal-handdrawn.md", "B1 minimal hand-drawn style"),
            (upstream_root / "scripts/autopilot.mjs", "Stickman runtime CLI"),
        )
        missing = [str(path.relative_to(repo)) for path, _ in skill_files if not path.is_file()]
        if missing:
            raise AgentError(
                "Stickman Video Director is not initialized in this checkout. "
                "Missing: " + ", ".join(missing) +
                ". Check out the repository with submodules enabled or run "
                "'git submodule update --init --recursive'."
            )
        for path, label in skill_files:
            content = path.read_text(encoding="utf-8")
            block = f"\n===== {label}: {path.relative_to(repo)} =====\n{content}\n"
            if used + len(block) > context_limit:
                raise AgentError(
                    f"Installed Stickman skill context exceeds the {context_limit}-character limit."
                )
            chunks.append(block)
            used += len(block)

    tracked = _run(["git", "ls-files"], check=True).stdout.splitlines()
    selected = [
        name for name in tracked
        if name.startswith(ALLOWED_PREFIXES)
        and not name.endswith((".png", ".jpg", ".jpeg", ".mp4", ".pdf", ".zip"))
    ]
    for name in selected:
        path = repo / name
        if not path.is_file():
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        block = f"\n===== {name} =====\n{content}\n"
        if used + len(block) > context_limit:
            continue
        chunks.append(block)
        used += len(block)
    return "".join(chunks)

def extract_json_object(raw: str) -> dict[str, Any]:
    """Parse a JSON object, tolerating fences and literal controls inside strings."""
    text = raw.lstrip("\ufeff").strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.I)
        text = re.sub(r"\s*```$", "", text)
    start = text.find("{")
    if start < 0:
        raise AgentError("AI provider response did not contain a JSON object.")
    text = text[start:]
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        repaired: list[str] = []
        in_string = escaped = False
        for char in text:
            code = ord(char)
            if in_string and not escaped and code < 0x20:
                repaired.append("\\n" if char == "\n" else "\\r" if char == "\r" else "\\t" if char == "\t" else f"\\u{code:04x}")
                continue
            repaired.append(char)
            if in_string:
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == '"':
                    in_string = False
            elif char == '"':
                in_string = True
        value = json.loads("".join(repaired))
    if not isinstance(value, dict):
        raise AgentError("AI provider response must be a JSON object.")
    return value


def normalize_patch(patch: str) -> str:
    """Remove one optional outer Markdown diff fence without altering diff content."""
    normalized = patch.strip()
    if normalized.startswith("```"):
        lines = normalized.splitlines()
        opening = lines[0].strip() if lines else ""
        if len(lines) < 3 or lines[-1].strip() != "```":
            raise AgentError("Patch has an incomplete outer Markdown fence.")
        if not re.fullmatch(r"```(?:diff|patch)?", opening, flags=re.IGNORECASE):
            raise AgentError("Patch uses an unsupported Markdown fence label.")
        normalized = "\n".join(lines[1:-1]).strip("\n")
    if not normalized.strip():
        raise AgentError("AI proposal contains an empty patch after fence removal.")
    return normalized


def parse_proposal(raw: str) -> tuple[str, str]:
    data = extract_json_object(raw)
    summary, patch = data.get("summary"), data.get("patch")
    if not isinstance(summary, str) or not summary.strip():
        raise AgentError("AI proposal is missing a non-empty summary.")
    if not isinstance(patch, str) or not patch.strip():
        raise AgentError("AI proposal is missing a non-empty patch string.")
    return summary.strip(), normalize_patch(patch)


def _gemini_request(
    api_key: str,
    model: str,
    prompt: str,
    *,
    fallback_models: tuple[str, ...] = DEFAULT_GEMINI_FALLBACK_MODELS,
) -> str:
    """Try the primary Gemini model, then configured fallbacks on availability errors."""
    candidates = list(dict.fromkeys(
        candidate.strip()
        for candidate in (model, *fallback_models)
        if isinstance(candidate, str) and candidate.strip()
    ))
    failures: list[str] = []
    retryable_statuses = (429, 500, 502, 503, 504)

    for candidate in candidates:
        for attempt in range(MAX_RETRIES):
            url = API_URL.format(model=candidate) + f"?key={api_key}"
            body = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.15, "responseMimeType": "application/json"},
            }
            request = urllib.request.Request(
                url, data=json.dumps(body).encode("utf-8"),
                headers={"Content-Type": "application/json"}, method="POST",
            )
            try:
                with urllib.request.urlopen(request, timeout=90) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                content = payload["candidates"][0]["content"]["parts"][0]["text"]
                print(f"Gemini model selected: {candidate}")
                return content
            except urllib.error.HTTPError as exc:
                detail = exc.read().decode("utf-8", errors="replace")[:1500]
                if exc.code in retryable_statuses and attempt < MAX_RETRIES - 1:
                    time.sleep(2 ** attempt)
                    continue
                failures.append(f"{candidate}: HTTP {exc.code}: {detail}")
                if exc.code in retryable_statuses or exc.code == 404:
                    break
                raise AgentError(f"Gemini API HTTP {exc.code}: {detail}") from exc
            except (urllib.error.URLError, TimeoutError) as exc:
                if attempt < MAX_RETRIES - 1:
                    time.sleep(2 ** attempt)
                    continue
                failures.append(f"{candidate}: connection failed: {exc}")
                break
            except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
                raise AgentError(f"Unexpected Gemini response shape for {candidate}: {exc}") from exc

    attempted = ", ".join(candidates) if candidates else "<none>"
    details = " | ".join(failures) if failures else "No model candidates were configured."
    raise AgentError(
        f"Gemini generation failed for all configured models ({attempted}). {details}"
    )


def _catalog_models(payload: Any) -> list[dict[str, Any]]:
    """Normalize Pollinations text-model catalogue response shapes."""
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        for key in ("data", "models", "items"):
            value = payload.get(key)
            if isinstance(value, list):
                return [item for item in value if isinstance(item, dict)]
    raise AgentError("Pollinations model catalogue returned an unrecognized response shape.")


def _zero_price(value: Any) -> bool:
    try:
        return float(value) == 0.0
    except (TypeError, ValueError):
        return False


def _free_model_rejection_reasons(item: dict[str, Any]) -> list[str]:
    """Explain why a public catalogue entry is not safe to select as free chat."""
    reasons: list[str] = []
    if item.get("paid_only") is True or item.get("paidOnly") is True:
        reasons.append("marked paid-only")

    nested_pricing = item.get("pricing")
    sources = [item]
    if isinstance(nested_pricing, dict):
        sources.append(nested_pricing)

    for required_field in REQUIRED_FREE_PRICE_FIELDS:
        declared = [source[required_field] for source in sources if required_field in source]
        if not declared:
            reasons.append(f"missing explicit {required_field}")
        elif not all(_zero_price(value) for value in declared):
            reasons.append(f"{required_field} is non-zero or invalid")
        elif len(declared) > 1 and len({str(value) for value in declared}) > 1:
            reasons.append(f"conflicting {required_field} declarations")

    for source in sources:
        for field, value in source.items():
            normalized = str(field).lower()
            if "text" in normalized and ("token" in normalized or "price" in normalized):
                if not _zero_price(value):
                    reason = f"additional text-token price {field} is non-zero or invalid"
                    if reason not in reasons:
                        reasons.append(reason)

    endpoints = item.get("supported_endpoints")
    if not isinstance(endpoints, list) or "/v1/chat/completions" not in endpoints:
        reasons.append("Chat Completions endpoint not explicitly listed")
    if not (item.get("id") or item.get("name")):
        reasons.append("missing model id/name")
    return reasons


def _is_explicitly_free_chat_model(item: dict[str, Any]) -> bool:
    """Require explicit zero input/output text prices and Chat Completions support."""
    return not _free_model_rejection_reasons(item)


def _catalog_diagnostic(models: list[dict[str, Any]]) -> str:
    """Summarize public catalogue shape and rejection causes without exposing secrets."""
    from collections import Counter

    counts: Counter[str] = Counter()
    samples: list[dict[str, Any]] = []
    for item in models:
        reasons = _free_model_rejection_reasons(item)
        if reasons:
            counts.update(reasons)
            if len(samples) < 5:
                pricing = item.get("pricing")
                samples.append({
                    "model": item.get("id") or item.get("name") or "<unnamed>",
                    "root_keys": sorted(str(key) for key in item.keys())[:40],
                    "pricing_keys": sorted(str(key) for key in pricing.keys())[:40]
                    if isinstance(pricing, dict) else [],
                    "supported_endpoints": item.get("supported_endpoints"),
                    "reasons": reasons,
                })
    return json.dumps({
        "catalogue_entries": len(models),
        "rejection_counts": dict(counts),
        "rejected_samples": samples,
    }, ensure_ascii=True, sort_keys=True)


def discover_free_pollinations_model(
    preferred_model: str = "",
    *,
    timeout: int = 20,
) -> str:
    """Choose only a catalogue-listed model with explicit zero text-token prices."""
    request = urllib.request.Request(
        POLLINATIONS_TEXT_MODELS_URL,
        headers={"Accept": "application/json"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise AgentError(f"Pollinations model discovery HTTP {exc.code}.") from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise AgentError(f"Pollinations model discovery failed: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise AgentError("Pollinations model catalogue returned invalid JSON.") from exc

    catalogue = _catalog_models(payload)
    models = [item for item in catalogue if _is_explicitly_free_chat_model(item)]
    if preferred_model:
        for item in models:
            identifiers = {item.get("id"), item.get("name")}
            aliases = item.get("aliases")
            if isinstance(aliases, list):
                identifiers.update(alias for alias in aliases if isinstance(alias, str))
            if preferred_model in identifiers:
                return str(item.get("id") or item.get("name"))
        raise AgentError(
            f"Configured Pollinations model '{preferred_model}' is not currently listed "
            "with explicit zero text-token pricing and Chat Completions support."
        )
    if not models:
        diagnostic = _catalog_diagnostic(catalogue)
        raise AgentError(
            "No Pollinations text model is currently listed with explicit zero input/output "
            "text-token pricing and Chat Completions support. No generation request was sent. "
            "Catalogue diagnostic: " + diagnostic
        )
    return str(models[0].get("id") or models[0].get("name"))


def _pollinations_request(api_key: str, model: str, prompt: str) -> str:
    """Call Pollinations' OpenAI-compatible chat-completions endpoint."""
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": "You are a careful senior software engineer. Follow the user's output contract exactly."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.15,
        "response_format": {"type": "json_object"},
    }
    request = urllib.request.Request(
        POLLINATIONS_CHAT_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    for attempt in range(MAX_RETRIES):
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                payload = json.loads(response.read().decode("utf-8"))
            content = payload["choices"][0]["message"]["content"]
            if isinstance(content, list):
                content = "".join(
                    part.get("text", "") for part in content if isinstance(part, dict)
                )
            if not isinstance(content, str) or not content.strip():
                raise AgentError("Pollinations returned an empty text response.")
            return content
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:1200]
            detail = detail.replace(api_key, "[REDACTED]")
            if exc.code in (408, 429, 500, 502, 503, 504) and attempt < MAX_RETRIES - 1:
                time.sleep(2 ** attempt)
                continue
            raise AgentError(f"Pollinations API HTTP {exc.code}: {detail}") from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            if attempt < MAX_RETRIES - 1:
                time.sleep(2 ** attempt)
                continue
            raise AgentError(f"Pollinations connection failed after retries: {exc}") from exc
        except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
            raise AgentError(f"Unexpected Pollinations response shape: {exc}") from exc
    raise AgentError("Pollinations request exhausted retries.")


def generate_proposal(
    task: str,
    context: str,
    *,
    gemini_key: str,
    pollinations_key: str,
    gemini_model: str = DEFAULT_MODEL,
    gemini_fallback_models: tuple[str, ...] = DEFAULT_GEMINI_FALLBACK_MODELS,
    pollinations_model: str = DEFAULT_POLLINATIONS_MODEL,
    provider_mode: str = "auto",
) -> tuple[str, str, str]:
    """Select a provider explicitly, or try Gemini then Pollinations in auto mode."""
    if provider_mode not in ("auto", "gemini", "pollinations"):
        raise AgentError("AI_PROVIDER must be auto, gemini, or pollinations.")
    prompt = build_prompt(task, context)
    failures: list[str] = []
    providers = (
        ("Gemini", gemini_key, lambda: _gemini_request(
            gemini_key, gemini_model, prompt, fallback_models=gemini_fallback_models
        )),
        ("Pollinations", pollinations_key, lambda: _pollinations_request(pollinations_key, pollinations_model, prompt)),
    )
    if provider_mode == "gemini":
        providers = providers[:1]
    elif provider_mode == "pollinations":
        providers = providers[1:]
    for provider_name, key, request in providers:
        if not key:
            failures.append(f"{provider_name}: API key is not configured.")
            continue
        try:
            if provider_name == "Pollinations":
                selected_model = discover_free_pollinations_model(pollinations_model)
                response = _pollinations_request(key, selected_model, prompt)
            else:
                response = request()
            summary, patch = parse_proposal(response)
            return summary, patch, provider_name
        except (AgentError, json.JSONDecodeError) as exc:
            failures.append(f"{provider_name}: {exc}")
    if not gemini_key and not pollinations_key:
        raise AgentError("Set GEMINI_API_KEY or POLLINATIONS_API_KEY in repository Actions secrets.")
    raise AgentError("All configured AI providers failed. " + " | ".join(failures))


def build_prompt(task: str, context: str) -> str:
    return f"""You are the senior engineer for Physics Studio 2.0.
Implement the requested task using only the supplied repository context.

TASK:
{task}

REPOSITORY CONTEXT:
{context}

Return exactly one JSON object with string keys "summary" and "patch".
"patch" must be a valid unified diff accepted by git apply.
Do not return Markdown fences, shell commands, or prose outside JSON.
Only create or modify files under src/, tests/, or docs/.
Do not modify CI/workflow files, credentials, secrets, environment files, or repository settings.
Do not introduce paid dependencies or require network access for unit tests.
Preserve public interfaces unless the task explicitly requests a change.
Add/update tests for behavior changes. Never claim tests passed.
If the task cannot safely be completed, return a concise summary and an empty patch.
"""


def _safe_repo_path(name: str) -> bool:
    normalized = name.replace("\\", "/")
    parts = normalized.split("/")
    return (
        normalized.startswith(ALLOWED_PREFIXES)
        and all(part not in ("", ".", "..") for part in parts)
        and not normalized.startswith("/")
    )


def changed_paths(repo: Path) -> list[str]:
    diff = _run(["git", "diff", "--name-only"]).stdout
    untracked = _run(["git", "ls-files", "--others", "--exclude-standard"]).stdout
    return sorted(set(diff.splitlines() + untracked.splitlines()))


def enforce_path_policy(paths: list[str]) -> None:
    if not paths:
        raise AgentError("The proposed patch made no file changes.")
    forbidden = [path for path in paths if not _safe_repo_path(path)]
    if forbidden:
        raise AgentError("Rejected changes outside the safe path allowlist: " + ", ".join(forbidden))


def apply_proposal(repo: Path, patch: str) -> list[str]:
    patch_file = repo / ".agent-proposal.patch"
    patch_file.write_text(patch, encoding="utf-8")
    try:
        _run(["git", "apply", "--check", str(patch_file)])
        _run(["git", "apply", str(patch_file)])
    finally:
        patch_file.unlink(missing_ok=True)
    paths = changed_paths(repo)
    enforce_path_policy(paths)
    return paths


def validate(repo: Path) -> None:
    _run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"])
    _run([sys.executable, "-m", "compileall", "-q", "scripts", "tests"])


def create_draft_pr(repo: Path, summary: str, task: str, run_id: str) -> str:
    branch = f"ai-agent/task-{run_id}"
    _run(["git", "config", "user.name", "github-actions[bot]"])
    _run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"])
    _run(["git", "checkout", "-b", branch])
    _run(["git", "add", "--", *changed_paths(repo)])
    _run(["git", "commit", "-m", f"agent: {summary[:65]}"])
    _run(["git", "push", "--set-upstream", "origin", branch])
    body = (
        "## AI Coding Agent proposal\n\n"
        f"**Task:** {task}\n\n**Summary:** {summary}\n\n"
        "### Automated validation\n- Python unit tests\n- Python compile check\n\n"
        "Review the diff and CI results. This PR was not merged automatically."
    )
    result = _run([
        "gh", "pr", "create", "--draft", "--title", f"AI Agent: {summary[:70]}",
        "--body", body, "--head", branch, "--base", "main",
    ])
    return result.stdout.strip()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", default=os.environ.get("AGENT_TASK", ""))
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    args = parser.parse_args()
    if not args.task.strip():
        raise AgentError("Provide a non-empty --task or AGENT_TASK.")
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    pollinations_key = os.environ.get("POLLINATIONS_API_KEY", "").strip()
    repo = args.repo.resolve()
    if not (repo / ".git").exists():
        raise AgentError("Run the agent from a Git checkout.")
    if _run(["git", "status", "--porcelain"]).stdout.strip():
        raise AgentError("Working tree must be clean before the agent starts.")
    model = os.environ.get("GEMINI_MODEL", DEFAULT_MODEL)
    fallback_setting = os.environ.get(
        "GEMINI_FALLBACK_MODELS", ",".join(DEFAULT_GEMINI_FALLBACK_MODELS)
    )
    gemini_fallback_models = tuple(
        item.strip() for item in fallback_setting.split(",") if item.strip()
    )
    pollinations_model = os.environ.get("POLLINATIONS_MODEL", DEFAULT_POLLINATIONS_MODEL).strip()
    summary, patch, provider = generate_proposal(
        args.task,
        tracked_context(repo, task=args.task),
        gemini_key=gemini_key,
        pollinations_key=pollinations_key,
        gemini_model=model,
        gemini_fallback_models=gemini_fallback_models,
        pollinations_model=pollinations_model,
        provider_mode=os.environ.get("AI_PROVIDER", "auto").strip().lower(),
    )
    if not patch.strip():
        raise AgentError(f"No patch proposed. Model summary: {summary}")
    print(f"AI provider selected: {provider}")
    paths = apply_proposal(repo, patch)
    print("Changed files:", ", ".join(paths))
    validate(repo)
    run_id = os.environ.get("GITHUB_RUN_ID", str(int(time.time())))
    print("Draft PR created:", create_draft_pr(repo, summary, args.task, run_id))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AgentError as exc:
        print(f"AGENT ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
