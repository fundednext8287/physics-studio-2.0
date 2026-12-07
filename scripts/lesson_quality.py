"""Deterministic lesson-quality gates for Physics Studio scripts.

These checks are deliberately conservative: they flag known contradictions and
missing production structure, but do not pretend that text matching proves all
of Physics is correct. Human subject review remains required.
"""
from __future__ import annotations

import re
from typing import Any

FORMULA_RULES = {
    "newton": {
        "required_any": ["net external force", "net force"],
        "required_all": ["constant velocity"],
        "forbidden": [r"\bnet force (?:is )?zero.*object accelerates\b"],
        "units": [],
    },
    "inertia": {
        "required_any": ["resistance to a change", "resists change", "change in its state of motion"],
        "required_all": ["mass"],
        "forbidden": [r"\binertia (?:is )?(?:a )?force\b"],
        "units": [],
    },
    "speed": {
        "required_any": ["distance", "total path"],
        "required_all": ["time"],
        "forbidden": [r"\bspeed is a vector\b"],
        "units": ["m/s"],
    },
    "velocity": {
        "required_any": ["displacement"],
        "required_all": ["time"],
        "forbidden": [r"\bvelocity is scalar\b"],
        "units": ["m/s"],
    },
    "acceleration": {
        "required_any": ["change in velocity", "velocity change"],
        "required_all": ["time"],
        "forbidden": [],
        "units": ["m/s", "m/s²", "m/s^2"],
    },
    "force": {
        "required_any": ["mass", "acceleration"],
        "required_all": [],
        "forbidden": [],
        "units": ["newton", "n"],
    },
    "work": {
        "required_any": ["force", "displacement"],
        "required_all": [],
        "forbidden": [],
        "units": ["joule", "j"],
    },
}

def _text(data: dict[str, Any]) -> str:
    chunks = [str(data.get("topic", "")), str(data.get("exam_takeaway", ""))]
    chunks.extend(str(x) for x in data.get("learning_objectives", []))
    for formula in data.get("key_formulas", []):
        if isinstance(formula, dict):
            chunks.extend(str(formula.get(k, "")) for k in ("formula", "symbols_and_units"))
    for scene in data.get("scenes", []):
        if isinstance(scene, dict):
            chunks.extend(str(scene.get(k, "")) for k in ("narration", "purpose"))
            visual = scene.get("visual_plan", {})
            if isinstance(visual, dict):
                chunks.extend(str(v) for v in visual.values())
            chunks.extend(str(v) for v in scene.get("on_screen_text", []))
    return " ".join(chunks).lower()

def physics_claim_checks(data: dict[str, Any]) -> list[str]:
    """Return actionable warnings for topic-specific omissions/contradictions."""
    text = _text(data)
    topic = str(data.get("topic", "")).lower()
    matched_rules = [v for k, v in FORMULA_RULES.items() if k in topic]
    if not matched_rules:
        return ["No topic-specific rule pack exists yet; teacher review is mandatory."]
    issues = []
    formula_text = " ".join(
        str(x.get("symbols_and_units", "")) for x in data.get("key_formulas", []) if isinstance(x, dict)
    ).lower()
    for rules in matched_rules:
        if rules["required_any"] and not any(term in text for term in rules["required_any"]):
            issues.append("Missing a core concept statement: include one of " + ", ".join(rules["required_any"]) + ".")
        for term in rules["required_all"]:
            if term not in text:
                issues.append(f"Missing required concept/context term: {term}.")
        for pattern in rules["forbidden"]:
            if re.search(pattern, text, re.IGNORECASE | re.DOTALL):
                issues.append(f"Potentially incorrect Physics claim matches: {pattern}")
        if rules["units"] and data.get("key_formulas"):
            if not any(unit in formula_text for unit in rules["units"]):
                issues.append("Formula metadata does not state a recognizable SI unit.")
    return issues

def story_structure_checks(data: dict[str, Any]) -> list[str]:
    """Check retention/interactivity structure without grading creative quality as fact."""
    scenes = data.get("scenes", [])
    issues = []
    if not scenes:
        return ["No scenes supplied."]
    first = scenes[0]
    first_text = str(first.get("narration", "")).lower()
    if not ("?" in first_text or any(x in first_text for x in ("socho", "imagine", "why", "kabhi"))):
        issues.append("Opening scene lacks a curiosity question or direct hook.")
    narration = " ".join(str(s.get("narration", "")) for s in scenes)
    if "?" not in narration:
        issues.append("No explicit viewer prediction/question is present.")
    purposes = {str(s.get("purpose", "")).lower() for s in scenes}
    if not ({"interaction", "prediction"} & purposes):
        issues.append("No scene is labelled interaction/prediction.")
    if not any(x in narration.lower() for x in ("answer", "nahi", "because", "kyunki", "isliye")):
        issues.append("No visible response/explanation follows the interaction prompt.")
    visual_actions = [str(s.get("visual_plan", {}).get("action", "")).strip().lower()
                      for s in scenes if isinstance(s.get("visual_plan"), dict)]
    if len(set(visual_actions)) < min(3, len(scenes)):
        issues.append("Visual actions are repetitive; vary observable scene beats.")
    return issues

def character_asset_checks(data: dict[str, Any], manifest: dict[str, Any]) -> list[str]:
    """Validate declared character action IDs against the checked-in manifest."""
    allowed = set(manifest.get("actions", {}))
    issues = []
    for index, scene in enumerate(data.get("scenes", []), 1):
        action_id = scene.get("character_action_id")
        if action_id and action_id not in allowed:
            issues.append(f"Scene {index} references unknown character action ID: {action_id}.")
    return issues

def audit_lesson(data: dict[str, Any], manifest: dict[str, Any] | None = None) -> dict[str, Any]:
    """Return a machine-readable report; warnings do not replace expert approval."""
    warnings = physics_claim_checks(data) + story_structure_checks(data)
    if manifest is not None:
        warnings += character_asset_checks(data, manifest)
    return {
        "status": "review_required" if warnings else "checks_passed_review_required",
        "physics_warnings": physics_claim_checks(data),
        "story_warnings": story_structure_checks(data),
        "character_warnings": character_asset_checks(data, manifest) if manifest is not None else [],
        "warnings": warnings,
        "human_teacher_review_required": True,
    }
