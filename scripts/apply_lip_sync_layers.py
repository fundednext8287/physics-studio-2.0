"""Compile audio-timed mouth cues into native Stickman image-layer visibility.

Each mouth state uses a full action-pose sprite. The pinned renderer therefore
applies the exact same shot timing, keyframe easing, scale and rotation to the
body and mouth; no second post-render coordinate transform is involved.
"""
from __future__ import annotations
import argparse, json
from pathlib import Path
from typing import Any

MOUTH_SHAPES = {"closed", "small_open", "wide_open", "smile"}

def _segments(shot: dict[str, Any], cues: list[dict[str, Any]], character_id: str):
    shot_start, shot_end = float(shot["start"]), float(shot["end"])
    cursor, segments = shot_start, []
    for cue in cues:
        if cue.get("character_id") != character_id:
            continue
        start = max(shot_start, float(cue["start"]))
        end = min(shot_end, float(cue["end"]))
        if end <= start:
            continue
        if start < cursor - 0.02:
            raise ValueError("Lip-sync cues overlap within a shot.")
        if start > cursor + 0.001:
            segments.append((cursor, start, "smile", "silence"))
        shape = str(cue.get("mouth_shape", "closed"))
        if shape not in MOUTH_SHAPES:
            raise ValueError(f"Unsupported mouth shape in cue: {shape}")
        segments.append((start, end, shape, str(cue.get("source", "unknown"))))
        cursor = end
    if cursor < shot_end - 0.001:
        segments.append((cursor, shot_end, "smile", "silence"))
    return segments

def apply_lip_sync_layers(project_path: Path, cues_path: Path | None = None) -> dict[str, Any]:
    project_path = project_path.resolve()
    cues_path = (cues_path or project_path.with_name("lip-sync-cues.json")).resolve()
    project = json.loads(project_path.read_text(encoding="utf-8"))
    cue_data = json.loads(cues_path.read_text(encoding="utf-8"))
    cues = sorted(cue_data.get("cues", []), key=lambda cue: float(cue["start"]))
    if not cues:
        raise ValueError("No mouth cues were supplied; refusing to render a silent mouth timeline.")
    character_ids = sorted(set(cue_data.get("character_ids", [])) |
                           {str(cue.get("character_id", "")) for cue in cues} - {""})
    if not character_ids:
        raise ValueError("No speaking character IDs were declared in the mouth-cue manifest.")
    asset_root = project_path.parent
    layer_count = 0
    used_shapes = set()
    speaking_counts: dict[str, int] = {}
    for shot_index, shot in enumerate(project.get("shots", []), 1):
        layers = shot.get("layers", [])
        actor_indices = [
            i for i, layer in enumerate(layers)
            if layer.get("type") == "image" and layer.get("character_id") in character_ids
        ]
        for actor_index in reversed(actor_indices):
            actor = layers[actor_index]
            character_id = str(actor["character_id"])
            action_id = str(actor.get("character_action_id", "idle"))
            actor_cues = [cue for cue in cues if cue.get("character_id") == character_id]
            replacements = []
            for segment_index, (start, end, shape, source) in enumerate(
                    _segments(shot, actor_cues, character_id), 1):
                variant_path = f"assets/{character_id}__{action_id}__mouth_{shape}.png"
                if not (asset_root / variant_path).is_file():
                    raise FileNotFoundError(f"Missing full-pose mouth variant: {asset_root / variant_path}")
                variant = dict(actor)
                span = float(shot["end"]) - float(shot["start"])
                local_from = min(span, max(0.0, round(start - float(shot["start"]), 3)))
                local_to = min(span, max(local_from, round(end - float(shot["start"]), 3)))
                if local_to <= local_from:
                    continue
                variant.update({
                    "id": f"{actor.get('id', f'scene-{shot_index}-actor')}-{character_id}-mouth-{segment_index}",
                    "path": variant_path, "from": local_from, "to": local_to,
                    "lip_sync_mouth_shape": shape, "lip_sync_timing_source": source,
                })
                replacements.append(variant)
                used_shapes.add(shape)
            if replacements:
                layers[actor_index:actor_index+1] = replacements
                layer_count += len(replacements)
                speaking_counts[character_id] = speaking_counts.get(character_id, 0) + len(replacements)

    if layer_count == 0:
        raise ValueError("No visible speaking character layers were found in the scene plan.")

    # Add native portrait intent and complete layer coverage after mouth variants
    # exist, so every generated speaking pose is included in the visibility map.
    if project.get("style") in {"B1", "B2", "B3"} and project.get("height", 0) > project.get("width", 0):
        design_height = 1280 * project["height"] / project["width"]
        safe_x, safe_y = 1280 * 0.06, design_height * 0.08
        safe_w = 1280 * (1 - 0.06 - 0.12)
        safe_bottom = design_height * (1 - 0.08 - 0.18)
        caption_y = safe_bottom - (64 * 0.75 + 16)
        caption_band_top = caption_y - 64 * 0.5 - 18 - 48
        region = {"x": safe_x, "y": safe_y, "w": safe_w,
                  "h": caption_band_top - 24 - safe_y}
        scene_intents = {
            1: "Frame the parked school bus and Arya and Kabir together; the bus is still before the inertia demonstration begins.",
            2: "Keep the bus acceleration and Arya's backward lean visible together so the viewer can read the inertia effect.",
            3: "Stage Arya's question and Kabir's response as a clear exchange, with the question caption in its own lower band.",
            4: "Show Meera guiding Arya toward the inertia example card while keeping the complete card readable.",
            5: "Keep Newton's First Law statement legible beside the three-character explanation and straight-line motion graphic.",
            6: "Show the braking bus and Arya's restrained forward movement together without hiding the seatbelt action.",
            7: "Keep the push and the two trolley-mass comparison visible together so the difference in acceleration is easy to follow.",
            8: "Finish with all three characters visible above the exam takeaway card, then hold the result long enough to read."
        }
        for shot_index, shot in enumerate(project.get("shots", []), 1):
            background_ids, regions = [], []
            for layer_index, layer in enumerate(shot.get("layers", []), 1):
                layer.setdefault("id", f"scene-{shot_index}-layer-{layer_index}")
                if layer.get("type") == "image" and "background_" in str(layer.get("path", "")):
                    background_ids.append(layer["id"])
                    continue
                role = "actor" if layer.get("character_id") else (
                    "prop" if layer.get("type") == "image" else "information"
                )
                regions.append({
                    "id": f"scene-{shot_index}-region-{layer_index}",
                    "role": role,
                    "layer_ids": [layer["id"]],
                    "region": dict(region),
                    "intent": (
                        f"Keep {layer.get('character_id') or Path(str(layer.get('path', layer.get('type', 'visual')))).stem} "
                        f"as a readable {role} in scene {shot_index}; preserve its complete teaching action "
                        "inside the picture area and above the caption band."
                    ),
                })
            shot["portrait"] = {
                "intent": scene_intents.get(shot_index, "Keep the principal story action and its result visible in the central picture area, with the heading above and captions in a separate lower band."),
                "background_ids": background_ids,
                "regions": regions,
            }

    project_path.write_text(json.dumps(project, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    timing_source = cue_data.get("timing_source", "unknown")
    report = {
        "applied": True,
        "method": "native Stickman full-pose image layers with shot-relative from/to visibility",
        "mouth_layer_count": layer_count,
        "speaking_character_ids": sorted(speaking_counts),
        "mouth_layers_by_character": speaking_counts,
        "mouth_shapes_applied": sorted(used_shapes),
        "cue_count": len(cues),
        "timing_source": timing_source,
        "timing_accuracy": "word-boundary-based where available; otherwise measured phrase estimates; not phoneme-accurate",
        "actor_transform": "inherited directly from each original pose layer",
    }
    cue_data["renderer_mouth_frame_application"] = "native_renderer_pose_variants"
    cue_data["render_application"] = report
    cues_path.write_text(json.dumps(cue_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    build_report_path = project_path.with_name("build-report.json")
    if build_report_path.is_file():
        build_report = json.loads(build_report_path.read_text(encoding="utf-8"))
        build_report["lip_sync"]["renderer_mouth_frame_application"] = "native_renderer_pose_variants"
        build_report["lip_sync"]["render_application"] = report
        build_report_path.write_text(json.dumps(build_report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--cues", type=Path)
    args = parser.parse_args()
    print(json.dumps(apply_lip_sync_layers(args.project, args.cues), indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
