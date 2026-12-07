"""Apply audio-timed mouth sprites to a rendered Physics Studio MP4.

Scene/actor keyframes and validated cue JSON are authoritative. This post-render
compositor changes only the face-mouth region and preserves the original audio.
Cue timing can be phrase-estimated or Edge word-boundary-based; it is not
phoneme-accurate viseme inference.
"""
from __future__ import annotations
import argparse, json, math, subprocess
from pathlib import Path
from typing import Any, BinaryIO
from PIL import Image

MOUTH_CROP = (240, 185, 320, 246)
MOUTH_CENTER = (280.0, 215.5)
SUPPORTED_MOUTHS = {"closed", "small_open", "wide_open", "smile"}

def interpolate_actor(layer: dict[str, Any], local_time: float) -> tuple[float, float, float]:
    keys = sorted(layer.get("keys", []), key=lambda item: float(item.get("t", 0)))
    bx, by = float(layer.get("x", 0)), float(layer.get("y", 0))
    if not keys:
        return bx, by, 0.0
    if local_time <= float(keys[0].get("t", 0)):
        k = keys[0]
        return float(k.get("x", bx)), float(k.get("y", by)), float(k.get("angle", 0))
    for left, right in zip(keys, keys[1:]):
        lt, rt = float(left.get("t", 0)), float(right.get("t", 0))
        if local_time <= rt:
            ratio = 0.0 if rt <= lt else (local_time - lt) / (rt - lt)
            ratio = ratio * ratio * (3.0 - 2.0 * ratio)  # match Stickman keyState smoothstep
            def mix(key: str, fallback: float = 0.0) -> float:
                return float(left.get(key, fallback)) + (float(right.get(key, fallback)) - float(left.get(key, fallback))) * ratio
            return mix("x", bx), mix("y", by), mix("angle")
    last = keys[-1]
    return float(last.get("x", bx)), float(last.get("y", by)), float(last.get("angle", 0))

def shot_actor(project: dict[str, Any], timestamp: float):
    for shot in project.get("shots", []):
        start, end = float(shot.get("start", 0)), float(shot.get("end", 0))
        if start <= timestamp < end:
            actor = next((layer for layer in shot.get("layers", [])
                          if layer.get("type") == "image" and layer.get("character_id")), None)
            if actor:
                return actor, timestamp - start
    return None

def load_mouth_patches(assets_dir: Path, character_id: str, width: int):
    patches, scale = {}, width / 560.0
    for shape in SUPPORTED_MOUTHS:
        path = assets_dir / f"{character_id}__mouth_{shape}.png"
        if not path.is_file():
            raise FileNotFoundError(f"Missing mouth sprite: {path}")
        with Image.open(path) as source:
            patch = source.convert("RGBA").crop(MOUTH_CROP)
        patches[shape] = patch.resize((max(1, round(patch.width*scale)),
                                      max(1, round(patch.height*scale))), Image.Resampling.LANCZOS)
    return patches

def mouth_position(actor: dict[str, Any], local_time: float):
    x, y, angle = interpolate_actor(actor, local_time)
    scale = float(actor.get("w", 330)) / 560.0
    # Stickman applies ctx.translate(x,y) then ctx.rotate(angle), i.e. rotation
    # around the image's top-left origin (not its centre).
    cx, cy = MOUTH_CENTER
    rx = cx * math.cos(angle) - cy * math.sin(angle)
    ry = cx * math.sin(angle) + cy * math.cos(angle)
    left = round(x + rx * scale - (MOUTH_CROP[2]-MOUTH_CROP[0]) * scale / 2)
    top = round(y + ry * scale - (MOUTH_CROP[3]-MOUTH_CROP[1]) * scale / 2)
    return left, top, angle

def active_cue(cues: list[dict[str, Any]], cue_index: int, timestamp: float):
    while cue_index < len(cues) and float(cues[cue_index].get("end", 0)) <= timestamp:
        cue_index += 1
    if cue_index < len(cues):
        cue = cues[cue_index]
        if float(cue.get("start", 0)) <= timestamp < float(cue.get("end", 0)):
            shape = str(cue.get("mouth_shape", "closed"))
            return cue_index, shape if shape in SUPPORTED_MOUTHS else "closed"
    return cue_index, "smile"

def read_exact(stream: BinaryIO, size: int) -> bytes:
    data = bytearray()
    while len(data) < size:
        part = stream.read(size-len(data))
        if not part: break
        data.extend(part)
    return bytes(data)

def apply_lip_sync(project_path: Path, video_path: Path, output_path: Path,
                   cue_path: Path | None = None) -> dict[str, Any]:
    project_path, video_path, output_path = project_path.resolve(), video_path.resolve(), output_path.resolve()
    cue_path = (cue_path or project_path.with_name("lip-sync-cues.json")).resolve()
    project = json.loads(project_path.read_text(encoding="utf-8"))
    cue_data = json.loads(cue_path.read_text(encoding="utf-8"))
    cues = sorted(cue_data.get("cues", []), key=lambda item: float(item.get("start", 0)))
    width, height, fps = int(project.get("width",1280)), int(project.get("height",720)), float(project.get("fps",30))
    if width <= 0 or height <= 0 or fps <= 0: raise ValueError("Project width, height and fps must be positive.")
    character_id = str(cue_data.get("character_id", "student_arya_v1"))
    actors = [layer for shot in project.get("shots",[]) for layer in shot.get("layers",[])
              if layer.get("type")=="image" and layer.get("character_id")==character_id]
    if not actors: raise ValueError(f"No actor layers for {character_id}.")
    patches = load_mouth_patches(project_path.parent/"assets", character_id,
                                 int(round(float(actors[0].get("w",330)))))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    silent = output_path.with_name(output_path.stem+".video-only.tmp.mp4")
    frame_size = width*height*3
    dec = subprocess.Popen(["ffmpeg","-v","error","-i",str(video_path),"-an","-f","rawvideo",
                            "-pix_fmt","rgb24","-vsync","0","pipe:1"],
                           stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24",
                            "-s",f"{width}x{height}","-r",str(fps),"-i","pipe:0","-an",
                            "-c:v","libx264","-preset","veryfast","-crf","17","-pix_fmt","yuv420p",
                            "-movflags","+faststart",str(silent)],
                           stdin=subprocess.PIPE,stderr=subprocess.PIPE)
    count, cue_i, states = 0, 0, set()
    try:
        assert dec.stdout is not None and enc.stdin is not None
        while True:
            raw = read_exact(dec.stdout, frame_size)
            if not raw: break
            if len(raw) != frame_size: raise RuntimeError(f"Truncated decoded frame {count}.")
            t = count/fps
            active = shot_actor(project,t)
            if active:
                actor, local_t = active
                if actor.get("character_id") == character_id:
                    cue_i, shape = active_cue(cues,cue_i,t)
                    x,y,angle = mouth_position(actor,local_t)
                    patch = patches[shape]
                    if abs(angle)>1e-5: patch=patch.rotate(math.degrees(angle),resample=Image.Resampling.BICUBIC,expand=False)
                    frame=Image.frombytes("RGB",(width,height),raw).convert("RGBA")
                    frame.alpha_composite(patch,(x,y))
                    raw=frame.convert("RGB").tobytes()
                    states.add(shape)
            enc.stdin.write(raw); count+=1
    finally:
        if dec.stdout: dec.stdout.close()
        if enc.stdin: enc.stdin.close()
    dec_err=dec.stderr.read().decode("utf-8","replace") if dec.stderr else ""
    enc_err=enc.stderr.read().decode("utf-8","replace") if enc.stderr else ""
    dc,ec=dec.wait(),enc.wait()
    if dc or ec or not count:
        silent.unlink(missing_ok=True)
        raise RuntimeError(f"Video processing failed (decode={dc}, encode={ec}): {dec_err} {enc_err}")
    mux=subprocess.run(["ffmpeg","-y","-v","error","-i",str(silent),"-i",str(video_path),
                        "-map","0:v:0","-map","1:a:0?","-c:v","copy","-c:a","copy",
                        "-shortest","-movflags","+faststart",str(output_path)],
                       capture_output=True,text=True)
    silent.unlink(missing_ok=True)
    if mux.returncode:
        output_path.unlink(missing_ok=True)
        raise RuntimeError("Could not preserve original audio: "+mux.stderr[-2000:])
    report={"applied":True,"method":"Pillow mouth-sprite frame compositor",
            "frames_processed":count,"fps":fps,"mouth_shapes_applied":sorted(states),
            "cue_count":len(cues),"timing_source":cue_data.get("timing_source","unknown"),
            "timing_accuracy":"word-boundary-based" if cue_data.get("timing_source")=="edge_word_boundary" else "estimated phrase activity; not phoneme-accurate",
            "audio_track":"preserved_from_source_mp4"}
    cue_data["renderer_mouth_frame_application"]="applied_by_post_render_compositor"
    cue_data["render_application"]=report
    cue_path.write_text(json.dumps(cue_data,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    report_path=project_path.with_name("build-report.json")
    if report_path.is_file():
        build_report=json.loads(report_path.read_text(encoding="utf-8"))
        build_report["lip_sync"]["renderer_mouth_frame_application"]="applied_by_post_render_compositor"
        build_report["lip_sync"]["render_application"]=report
        report_path.write_text(json.dumps(build_report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    return report

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project",type=Path,required=True)
    parser.add_argument("--video",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--cues",type=Path)
    args=parser.parse_args()
    print(json.dumps(apply_lip_sync(args.project,args.video,args.output,args.cues),indent=2))
    return 0

if __name__=="__main__": raise SystemExit(main())
