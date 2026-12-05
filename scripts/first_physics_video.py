"""Build a review-only first Physics Short with the pinned Stickman B1 renderer."""
from __future__ import annotations
import argparse, asyncio, json, re, subprocess, wave
from pathlib import Path
from typing import Any

VOICE = "en-IN-PrabhatNeural"
LEAD, TAIL = 0.12, 0.30
SCENES = [
 ("Socho, bus rest par khadi hai.", "BUS AT REST", "student_idle.png", "hook"),
 ("Bus accelerate karti hai; tumhara body peeche jhukta hai.", "BUS ACCELERATES", "student_lean_back.png", "story"),
 ("Kya koi force tumhe peeche kheench rahi hai? Nahi.", "INVISIBLE FORCE?", "student_confused.png", "interaction"),
 ("Body rest maintain karna chahta hai. Is tendency ko inertia kehte hain.", "THIS IS INERTIA", "student_explaining.png", "concept"),
 ("Newton's First Law: net external force zero ho, object rest mein rahega ya constant velocity se straight line mein move karega.", "NEWTON'S FIRST LAW", "student_explaining.png", "formula"),
 ("Bus rukti hai, tumhara body aage badhta rehta hai. Motion change karne ke liye net force chahiye.", "BUS STOPS", "student_lean_forward.png", "example"),
 ("Same conditions mein, loaded trolley ko same acceleration dene ke liye zyada force chahiye. Mass aur inertia dono zyada.", "MORE MASS, MORE INERTIA", "student_push.png", "example"),
 ("Exam takeaway: inertia is resistance to change in motion. It depends on mass; no separate SI unit.", "EXAM TAKEAWAY", "student_smile.png", "exam_takeaway"),
]

def _run(cmd: list[str]) -> str:
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout.strip()

def _duration(path: Path) -> float:
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / w.getframerate()

def group_word_boundaries(boundaries: list[dict[str, Any]], offset: float, lead: float) -> list[dict[str, Any]]:
    """Create one-line captions from timed words or estimated phrase chunks."""
    result, group = [], []
    def flush():
        if not group: return
        text = " ".join(str(x["text"]).strip() for x in group).strip()
        start = offset + lead + float(group[0]["offset"]) / 10_000_000
        end = offset + lead + (float(group[-1]["offset"]) + float(group[-1]["duration"])) / 10_000_000
        if text: result.append({"start": round(start, 3), "end": round(max(start + 0.18, end), 3), "text": text})
        group.clear()
    for item in boundaries:
        token = str(item.get("text", "")).strip()
        if not token: continue
        group.append(item)
        phrase = " ".join(str(x["text"]).strip() for x in group)
        if item.get("phrase") or len(group) >= 4 or len(phrase) >= 31 or token.endswith((".", "?", "!", ";", ":")):
            flush()
    flush()
    return result

def _draw_assets(directory: Path) -> None:
    from PIL import Image, ImageDraw, ImageFont
    directory.mkdir(parents=True, exist_ok=True)
    ink, teal, orange = "#20252B", "#278A91", "#F2A34A"
    def font(size):
        p = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
        return ImageFont.truetype(str(p), size) if p.exists() else ImageFont.load_default()
    def character(name, lean=0, face="smile", arm="down"):
        im = Image.new("RGBA", (520, 620), (0,0,0,0)); d = ImageDraw.Draw(im); x = 260 + lean
        d.ellipse((x-72,36,x+72,180), fill="#F2C7A5", outline=ink, width=9)
        d.arc((x-78,28,x+78,190),190,350,fill=ink,width=7)
        d.ellipse((x-31,91,x-17,108),fill=ink); d.ellipse((x+17,91,x+31,108),fill=ink)
        if face == "confused":
            d.line((x-39,75,x-13,69),fill=ink,width=7); d.line((x+12,70,x+40,79),fill=ink,width=7)
            d.arc((x-20,119,x+25,153),195,330,fill=ink,width=6)
        elif face == "surprised": d.ellipse((x-15,123,x+15,151),outline=ink,width=6)
        else: d.arc((x-29,112,x+29,153),5,175,fill=ink,width=7)
        d.line((x,178,x,205),fill=ink,width=10)
        d.rounded_rectangle((x-78,200,x+78,390),radius=42,fill=teal,outline=ink,width=10)
        if arm == "point":
            d.line((x+55,224,x+120,190),fill=ink,width=12); d.ellipse((x+108,176,x+135,203),fill="#F2C7A5",outline=ink,width=6)
            d.line((x-55,224,x-90,350),fill=ink,width=12)
        elif arm == "push":
            d.line((x+55,235,x+135,280),fill=ink,width=12); d.ellipse((x+121,266,x+150,294),fill="#F2C7A5",outline=ink,width=6)
            d.line((x-55,224,x-90,350),fill=ink,width=12)
        else:
            d.line((x-55,224,x-90,350),fill=ink,width=12); d.line((x+55,224,x+92,345),fill=ink,width=12)
        d.line((x-35,390,x-55+lean//3,535),fill=ink,width=17); d.line((x+35,390,x+58+lean//3,535),fill=ink,width=17)
        d.line((x-55+lean//3,535,x-98,548),fill=orange,width=20); d.line((x+58+lean//3,535,x+105,548),fill=orange,width=20)
        im.save(directory/name)
    character("student_idle.png")
    character("student_lean_back.png",-28,"surprised")
    character("student_confused.png",0,"confused","point")
    character("student_explaining.png",0,"smile","point")
    character("student_lean_forward.png",28,"surprised")
    character("student_push.png",0,"smile","push")
    character("student_smile.png",0,"smile","point")
    bus=Image.new("RGBA",(760,360),(0,0,0,0)); d=ImageDraw.Draw(bus)
    d.rounded_rectangle((35,65,720,270),radius=50,fill="#F2B84B",outline=ink,width=12)
    for x in (95,225,355,485): d.rounded_rectangle((x,95,x+105,180),radius=15,fill="#BFE5E8",outline=ink,width=7)
    for x in (170,570):
        d.ellipse((x-55,230,x+55,340),fill="#30343B",outline=ink,width=8); d.ellipse((x-24,261,x+24,309),fill="#D8DDE0",outline=ink,width=5)
    d.text((260,190),"SCHOOL BUS",font=font(34),fill=ink); bus.save(directory/"bus.png")
    cart=Image.new("RGBA",(600,390),(0,0,0,0)); d=ImageDraw.Draw(cart)
    d.line((70,95,170,280,510,280),fill=ink,width=14); d.line((170,280,205,335),fill=ink,width=14)
    for x,c in ((195,"#E97854"),(300,"#F2B84B"),(405,"#65A6A0")): d.rectangle((x,120,x+90,260),fill=c,outline=ink,width=8)
    for x in (205,485): d.ellipse((x-30,315,x+30,375),fill="#3D4652",outline=ink,width=7)
    cart.save(directory/"trolley.png")
    def card(name, heading, lines):
        im=Image.new("RGBA",(650,300),(0,0,0,0)); d=ImageDraw.Draw(im)
        d.rounded_rectangle((8,8,642,292),radius=28,fill="#FFF8E9",outline=ink,width=8)
        d.text((35,25),heading,font=font(42),fill=teal)
        for i,line in enumerate(lines): d.text((40,105+i*52),line,font=font(30),fill=ink)
        im.save(directory/name)
    card("inertia_card.png","INERTIA",["Resistance to change in motion"])
    card("law_card.png","NEWTON'S FIRST LAW",["Net external force = 0","Rest OR constant velocity"])
    card("takeaway_card.png","EXAM TAKEAWAY",["Inertia depends on mass","No separate SI unit"])

EDGE_TTS_UNAVAILABLE = False

async def _synthesize(text: str, voice: str, mp3: Path) -> tuple[list[dict[str, Any]], str]:
    global EDGE_TTS_UNAVAILABLE
    if not EDGE_TTS_UNAVAILABLE:
        import edge_tts
        for attempt in range(2):
            try:
                boundaries=[]
                with mp3.open("wb") as out:
                    async for chunk in edge_tts.Communicate(text, voice=voice, rate="+0%").stream():
                        if chunk.get("type") == "audio": out.write(chunk["data"])
                        elif chunk.get("type") == "WordBoundary":
                            data=chunk.get("data",chunk)
                            if isinstance(data,dict) and "offset" in data: boundaries.append(data)
                if mp3.stat().st_size > 1000:
                    return boundaries, f"Edge TTS {voice}"
            except Exception:
                await asyncio.sleep(1 + attempt)
        EDGE_TTS_UNAVAILABLE = True
    # Free fallback: Google Translate TTS via gTTS. Its captions use measured
    # audio duration with proportional phrase timing, never claimed word alignment.
    from gtts import gTTS
    gTTS(text=text, lang="en", tld="co.in", slow=False).save(str(mp3))
    return [], "gTTS English-India fallback"

def approximate_phrase_boundaries(text: str, duration: float) -> list[dict[str, Any]]:
    """Estimate short phrase timings proportionally across measured audio duration."""
    words = re.findall(r"\S+", text)
    groups, current = [], []
    for word in words:
        candidate = " ".join(current + [word])
        if current and (len(current) >= 4 or len(candidate) > 30):
            groups.append(current); current = []
        current.append(word)
    if current: groups.append(current)
    total = max(1, sum(len(word) for word in words))
    cursor = 0
    result = []
    for group in groups:
        weight = sum(len(word) for word in group)
        start = duration * cursor / total
        cursor += weight
        end = duration * cursor / total
        result.append({"text": " ".join(group), "offset": int(start * 10_000_000),
                       "duration": max(1, int((end - start) * 10_000_000)), "phrase": True})
    return result

def _layers(index: int, title: str, pose: str, props: list[str], duration: float) -> list[dict[str, Any]]:
    layers=[
      {"type":"text","text":title,"x":70,"y":110,"w":1120,"size":54,"bold":True,"color":"#263B52"},
      {"type":"image","path":f"assets/{pose}","x":720 if index not in (6,7) else 610,"y":95,"w":380},
    ]
    if index in (1,2,6):
        layers.append({"type":"image","path":"assets/bus.png","x":90,"y":340,"w":500,
          "keys":[{"t":0,"x":70},{"t":max(0.2,duration-0.25),"x":180 if index==2 else 100}]})
    if index==4: layers.append({"type":"image","path":"assets/inertia_card.png","x":90,"y":310,"w":560})
    if index==5:
        layers.extend([{"type":"image","path":"assets/law_card.png","x":80,"y":300,"w":600},
                       {"type":"arrow","x":700,"y":470,"w":180,"color":"#278A91"}])
    if index==7:
        layers.extend([{"type":"image","path":"assets/trolley.png","x":80,"y":360,"w":500},
                       {"type":"text","text":"SAME ACCELERATION","x":90,"y":300,"size":34,"bold":True}])
    if index==8:
        layers.extend([{"type":"image","path":"assets/takeaway_card.png","x":80,"y":330,"w":600},
                       {"type":"text","text":"RESISTANCE TO CHANGE","x":80,"y":570,"w":1100,"size":38,"bold":True,"color":"#C65B3E"}])
    return layers

async def build(output: Path, voice: str = VOICE) -> dict[str, Any]:
    output.mkdir(parents=True,exist_ok=True); assets=output/"assets"; _draw_assets(assets)
    temp=output/"tts_parts"; temp.mkdir(exist_ok=True)
    wavs=[]; durations=[]; timed=[]; offset=0.0; estimated_captions=False
    for i,(narration,title,pose,purpose) in enumerate(SCENES,1):
        mp3=temp/f"scene-{i:02d}.mp3"; bounds, backend=await _synthesize(narration,voice,mp3)
        wav=temp/f"scene-{i:02d}.wav"
        _run(["ffmpeg","-y","-loglevel","error","-i",str(mp3),"-ar","48000","-ac","2",str(wav)])
        dur=_duration(wav); wavs.append(wav); durations.append(dur)
        if not bounds:
            estimated_captions=True
            bounds=approximate_phrase_boundaries(narration,dur)
        for b in bounds:
            timed.append({"text":b.get("text",""),"offset":int(b.get("offset",0)),
                          "duration":int(b.get("duration",0)),"scene_offset":offset})
        offset += dur
    narration=output/"narration.wav"
    with wave.open(str(narration),"wb") as dst:
        with wave.open(str(wavs[0]),"rb") as first:
            dst.setparams(first.getparams()); dst.writeframes(first.readframes(first.getnframes()))
        for p in wavs[1:]:
            with wave.open(str(p),"rb") as src: dst.writeframes(src.readframes(src.getnframes()))
    captions=[]
    cursor=0.0
    for i,dur in enumerate(durations):
        local=[{"text":b["text"],"offset":b["offset"],"duration":b["duration"]}
               for b in timed if abs(b["scene_offset"]-cursor)<0.0001]
        captions.extend(group_word_boundaries(local,cursor,LEAD)); cursor+=dur
    audio_sec=_duration(narration); total=audio_sec+LEAD+TAIL
    if total>60: raise RuntimeError(f"Measured narration plus lead/tail is {total:.2f}s; exceeds the Short target.")
    if total<38: raise RuntimeError(f"Measured narration is only {audio_sec:.2f}s; refusing to pad it into a fake 60s video.")
    shots=[]; cursor=0.0
    for i,((_,title,pose,_),dur) in enumerate(zip(SCENES,durations),1):
        end=cursor+dur
        shots.append({"start":round(cursor,3),"end":round(end,3),
                      "layers":_layers(i,title,pose,[],dur)})
        cursor=end
    shots[-1]["end"]=round(total,3)
    project={
      "version":1,"style":"B1","width":1280,"height":720,"fps":30,
      "voice":{"path":"narration.wav","lead":LEAD,"tail":TAIL},
      "captions":captions,"shots":shots,"sfx":[],
      "reference_review":{"author_id":"Physics Studio automated prototype",
        "capability":{"mode":"sample_target","environment":"GitHub Actions; Pillow-authored character art; pinned Stickman B1 renderer",
          "limitations":["No independent visual or audio acceptance has been performed.",
            "Prototype character art is not claimed to match the approved Ryan V4 B1 reference."]}}
    }
    (output/"project.json").write_text(json.dumps(project,indent=2),encoding="utf-8")
    script=["# Newton's First Law: Why Do You Lurch in a Bus?","","**Class:** Class 9  ",
      "**Topic:** Inertia and Newton's First Law  ","**Format:** Short — planned 60 seconds","","## Learning objectives",
      "- Explain inertia using a familiar bus example.","- State Newton's First Law and connect inertia with mass.","",
      "## Scene-by-scene narration"]
    for i,(n,title,_,_) in enumerate(SCENES,1): script += [f"### Scene {i}: {title}","",n,""]
    script += ["## Exam takeaway","","Inertia is resistance to a change in the state of motion. It depends on mass and has no separate SI unit.","",
      f"**Measured narration:** {audio_sec:.2f}s; **measured timeline:** {total:.2f}s. Timing is from the generated WAV, not a word-count estimate."]
    (output/"script.md").write_text("\n".join(script),encoding="utf-8")
    (output/"measured-duration.txt").write_text(f"{total:.2f}",encoding="utf-8")
    report={"voice_backend":backend,"requested_voice":voice,"caption_timing":"estimated_phrases_from_measured_audio" if estimated_captions else "edge_word_boundaries",
      "narration_seconds":round(audio_sec,3),"timeline_seconds":round(total,3),
      "caption_count":len(captions),"scene_count":len(shots),"quality_status":"technical_candidate_only",
      "visual_audio_review":"not_performed","gemini_api_used":False}
    (output/"build-report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    return report

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir",type=Path,required=True)
    parser.add_argument("--voice",default=VOICE)
    args=parser.parse_args()
    print(json.dumps(asyncio.run(build(args.output_dir.resolve(),args.voice)),indent=2))
    return 0

if __name__=="__main__": raise SystemExit(main())
