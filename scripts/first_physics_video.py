"""Build a review-only first Physics Short with the pinned Stickman B1 renderer."""
from __future__ import annotations
import argparse, asyncio, json, os, re, shutil, subprocess, wave
from pathlib import Path
from typing import Any
if __package__:
    from .character_assets import generate_character_assets
    from .character_studio import generate_studio_assets
    from .tts_backends import synthesize as synthesize_offline_tts
    from .lip_sync import cues_from_word_boundaries, estimated_phrase_cues, validate_mouth_cues
else:
    from character_assets import generate_character_assets
    from character_studio import generate_studio_assets
    from tts_backends import synthesize as synthesize_offline_tts
    from lip_sync import cues_from_word_boundaries, estimated_phrase_cues, validate_mouth_cues

VOICE = "en-IN-PrabhatNeural"
LEAD, TAIL = 0.12, 0.30
VOICE_RATE = "+8%"
SCENES = [
 ("Bus achanak start hoti hai—and tum peeche jhukte ho! Aisa kyun?", "WHY DO YOU LURCH?", "student_idle.png", "hook"),
 ("Bus aage badhti hai, tumhara body purani state maintain karta hai. Isliye peeche jhukte ho.", "BUS ACCELERATES", "student_lean_back.png", "story"),
 ("Socho: kya koi force tumhe peeche kheenchti hai? Nahi! Body motion maintain karta hai.", "PREDICT: A FORCE?", "student_confused.png", "interaction"),
 ("Motion ki state change ka virodh inertia hai—rest aur motion, dono mein.", "THIS IS INERTIA", "student_explaining.png", "concept"),
 ("Newton's First Law: net external force zero ho, object rest ya constant velocity mein rahega.", "NEWTON'S FIRST LAW", "student_explaining.png", "formula"),
 ("Bus brake lagati hai, body aage badhta rehta hai. Seat belt external force se rokta hai.", "WHEN THE BUS BRAKES", "student_lean_forward.png", "example"),
 ("Same push par heavier trolley kam accelerate karti hai. Zyada mass, zyada inertia.", "MORE MASS, MORE INERTIA", "student_push.png", "example"),
 ("Exam recap: inertia motion change ka virodh hai. Mass iska measure hai; separate SI unit nahi.", "EXAM TAKEAWAY", "student_smile.png", "exam_takeaway"),
]
SCENE_VISUALS = [
 "Wide establishing shot: Arya and Kabir wait beside the school bus; both notice it is stationary.",
 "The bus moves forward while Arya and Kabir visibly lag relative to it; show a forward-motion arrow on the bus, not a backward force arrow on either student.",
 "Kabir asks whether a backward force is acting; Arya considers the prediction and the misleading arrow is crossed out.",
 "Meera joins the students and demonstrates inertia with a before/after motion-state card: REST or CONSTANT VELOCITY.",
 "Meera teaches Newton's First Law while Kabir points to the law and Arya compares rest with constant velocity.",
 "The bus visibly slows; Arya and Kabir move forward relative to the bus before the seat belt restrains them; Meera identifies the external force.",
 "Arya and Kabir compare two trolleys under the same push; Meera's visual prompt highlights that the heavier trolley gains less acceleration.",
 "Arya and Kabir share the correct recap while Meera reinforces: inertia, mass as its measure, and no separate SI unit.",
]

# Every line is assigned to the character visibly speaking in that scene.
# Edge's India voices are distinct and the measured clips form one continuous soundtrack.
DIALOGUE_BY_SCENE = {
    1: [("student_arya_v1", "Bus start hui, main peeche kyun jhuka?"),
        ("student_kabir_v1", "Bus aage gayi; body rest mein tha.")],
    2: [("student_arya_v1", "Body apni purani state maintain karta hai."),
        ("student_kabir_v1", "Toh koi peeche nahi kheench raha?")],
    3: [("student_kabir_v1", "Ye invisible force hai kya?"),
        ("student_arya_v1", "Nahi, is tendency ko inertia kehte hain.")],
    4: [("teacher_meera_v1", "Inertia rest aur motion dono ko maintain karta hai."),
        ("student_arya_v1", "Rest aur constant velocity—dono?")],
    5: [("teacher_meera_v1", "Newton's First Law: zero net force means rest or constant velocity."),
        ("student_kabir_v1", "Net force badle, motion change hota hai.")],
    6: [("student_arya_v1", "Brake par body aage kyun jaata hai?"),
        ("teacher_meera_v1", "Inertia! Seat belt tumhe rokta hai."),
        ],
    7: [("student_kabir_v1", "Heavy trolley kam accelerate kyun karti?"),
        ("teacher_meera_v1", "Zyada mass, zyada inertia."),
        ],
    8: [("student_arya_v1", "Inertia motion change oppose karta hai."),

        ("teacher_meera_v1", "Iski SI unit nahi!")],
}
CHARACTER_VOICES = {
    "student_arya_v1": "en-IN-PrabhatNeural",
    "student_kabir_v1": "hi-IN-MadhurNeural",
    "teacher_meera_v1": "hi-IN-SwaraNeural",
}
CHARACTER_NAMES = {
    "student_arya_v1": "Arya", "student_kabir_v1": "Kabir",
    "teacher_meera_v1": "Meera",
}
DIALOGUE_PAUSE_SEC = 0.14

def renderer_voice_config() -> dict[str, Any]:
    """Return only fields supported by the pinned Stickman B1 Voice schema.

    Multi-character dialogue is already mixed into narration.wav; speaker identity
    and timing live in the build report and mouth-cue manifest, not Voice metadata.
    """
    return {"path": "narration.wav", "lead": LEAD, "tail": TAIL}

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
        if lean:
            im = im.rotate(-lean * 0.3, resample=Image.Resampling.BICUBIC, center=(260, 540))
        im.save(directory/name)
    character("student_idle.png")
    character("student_lean_back.png",-28,"surprised")
    character("student_confused.png",0,"confused","point")
    character("student_explaining.png",0,"smile","point")
    character("student_lean_forward.png",28,"surprised")
    character("student_push.png",0,"smile","push")
    character("student_smile.png",0,"smile","point")
    # Compose the restraint onto the student's torso so it reads as worn equipment,
    # rather than a detached decorative overlay floating beside the character.
    restrained = Image.open(directory/"student_lean_forward.png").convert("RGBA")
    rd = ImageDraw.Draw(restrained)
    rd.line((205,205,330,385), fill="#D94F3D", width=28)
    rd.line((205,205,330,385), fill="#F7C65B", width=7)
    rd.rounded_rectangle((267,300,315,348), radius=9, fill="#4B5968", outline=ink, width=6)
    rd.rectangle((282,314,300,334), fill="#DCE5E8")
    restrained.save(directory/"student_seatbelt.png")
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
    # Compact two-column comparison: all labels remain inside the graphic.
    comp=Image.new("RGBA",(900,500),(0,0,0,0)); cd=ImageDraw.Draw(comp)
    cd.rounded_rectangle((8,8,892,492),radius=30,fill="#FFF8E9",outline=ink,width=8)
    cd.text((42,28),"SAME PUSH",font=font(42),fill=teal)
    cd.text((55,105),"LIGHT CART",font=font(29),fill=ink)
    cd.text((500,105),"HEAVY CART",font=font(29),fill=ink)
    for x,w,h,color in [(65,285,100,"#E97854"),(510,285,165,"#65A6A0")]:
        y=330
        cd.rounded_rectangle((x,y-h,x+w,y),radius=18,fill=color,outline=ink,width=9)
        cd.ellipse((x+35,y-8,x+105,y+62),fill="#3D4652",outline=ink,width=6)
        cd.ellipse((x+w-105,y-8,x+w-35,y+62),fill="#3D4652",outline=ink,width=6)
        ay=y-h-38
        cd.line((x+35,ay,x+160,ay),fill="#278A91",width=11)
        cd.polygon([(x+160,ay),(x+137,ay-16),(x+137,ay+16)],fill="#278A91")
    cd.text((55,425),"GREATER ACCELERATION",font=font(23),fill=ink)
    cd.text((500,425),"LESS ACCELERATION",font=font(23),fill=ink)
    comp.save(directory/"trolley_comparison.png")
    def card(name, heading, lines):
        im=Image.new("RGBA",(650,300),(0,0,0,0)); d=ImageDraw.Draw(im)
        d.rounded_rectangle((8,8,642,292),radius=28,fill="#FFF8E9",outline=ink,width=8)
        d.text((35,25),heading,font=font(42),fill=teal)
        for i,line in enumerate(lines): d.text((40,105+i*52),line,font=font(30),fill=ink)
        im.save(directory/name)
    card("inertia_card.png","INERTIA",["Resistance to change in motion"])
    card("law_card.png","NEWTON'S FIRST LAW",["Net external force = 0","Rest OR constant velocity"])
    card("takeaway_card.png","EXAM TAKEAWAY",["Inertia depends on mass","No separate SI unit"])
    # Replace placeholder poses with the consistent illustrated mascot and create scene settings.
    generate_character_assets(directory)
    generate_studio_assets(directory)
    # Create true portrait scene plates: retain the original scene as a clear
    # central panel and extend its palette vertically, rather than stretching it.
    from PIL import ImageOps, ImageFilter
    for source in sorted(directory.glob("background_*.png")):
        original = Image.open(source).convert("RGB")
        panel = ImageOps.contain(original, (720, 430), method=Image.Resampling.LANCZOS)
        canvas = Image.new("RGB", (720, 1280), original.getpixel((original.width // 2, 0)))
        # A softened, darkened full-height backdrop avoids empty letterbox bars.
        backdrop = ImageOps.fit(original, (720, 1280), method=Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(24))
        backdrop = Image.blend(backdrop, Image.new("RGB", backdrop.size, "#172A36"), 0.42)
        canvas.paste(backdrop, (0, 0))
        panel_x = (720 - panel.width) // 2
        canvas.paste(panel, (panel_x, 420))
        canvas.save(source.with_name(source.stem + "_portrait.png"), quality=92)

EDGE_TTS_UNAVAILABLE = False

async def _synthesize_selected(text: str, voice: str, output: Path, rate: str = VOICE_RATE,
                            backend: str | None = None) -> tuple[list[dict[str, Any]], str, Path]:
    """Select Edge (default) or an explicitly configured local WAV backend.

    Offline backends do not expose verified word-boundary events, so captions
    are estimated from measured audio duration. An explicitly selected backend
    failure is surfaced; it never silently changes the user's voice engine.
    """
    selected = (backend or os.getenv("TTS_BACKEND", "edge")).strip().lower()
    if selected in {"edge", "gtts"}:
        mp3 = output.with_suffix(".mp3")
        boundaries, label = await _synthesize(text, voice, mp3, rate)
        return boundaries, label, mp3
    if selected not in {"kokoro", "piper", "ttsgen"}:
        raise ValueError(f"Unsupported TTS_BACKEND: {selected}")
    wav_path = output.with_name("narration-offline.wav")
    metadata = synthesize_offline_tts(
        text, wav_path, selected,
        voice=os.getenv("KOKORO_VOICE") or None,
        speed=float(os.getenv("TTS_SPEED", "1.0")),
        piper_model=os.getenv("PIPER_MODEL") or None,
    )
    return [], f"{selected} local ({metadata['generation_seconds']:.2f}s synthesis)", wav_path


async def _synthesize(text: str, voice: str, mp3: Path, rate: str = VOICE_RATE) -> tuple[list[dict[str, Any]], str]:
    global EDGE_TTS_UNAVAILABLE
    if not EDGE_TTS_UNAVAILABLE:
        import edge_tts
        for attempt in range(2):
            try:
                boundaries=[]
                with mp3.open("wb") as out:
                    async for chunk in edge_tts.Communicate(text, voice=voice, rate=rate).stream():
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

async def _synthesize_character_dialogue(output: Path, rate: str = VOICE_RATE):
    """Create distinct per-character Edge voices, measured dialogue timing and one mixed timeline.

    Deliberately fails closed if Edge TTS cannot provide the requested voices: a
    generic fallback would falsely claim that characters have distinct voices.
    """
    import edge_tts
    clips_dir = output / "dialogue-clips"
    clips_dir.mkdir(parents=True, exist_ok=True)
    concat_entries: list[Path] = []
    captions: list[dict[str, Any]] = []
    mouth_cues: list[dict[str, Any]] = []
    scene_durations: list[float] = []
    scene_cursor = 0.0
    silence = clips_dir / "pause.wav"
    with wave.open(str(silence), "wb") as wav:
        wav.setnchannels(2); wav.setsampwidth(2); wav.setframerate(48000)
        wav.writeframes(b"\x00\x00\x00\x00" * int(48000 * DIALOGUE_PAUSE_SEC))
    for scene_number in range(1, len(SCENES) + 1):
        scene_start = scene_cursor
        for line_index, (speaker_id, text) in enumerate(DIALOGUE_BY_SCENE[scene_number]):
            if speaker_id not in CHARACTER_VOICES:
                raise ValueError(f"Unknown dialogue speaker: {speaker_id}")
            clip_mp3 = clips_dir / f"scene-{scene_number:02d}-line-{line_index+1:02d}.mp3"
            clip_wav = clip_mp3.with_suffix(".wav")
            boundaries: list[dict[str, Any]] = []
            last_error: Exception | None = None
            for attempt in range(4):
                boundaries.clear()
                try:
                    communicator = edge_tts.Communicate(
                        text, voice=CHARACTER_VOICES[speaker_id], rate=rate
                    )
                    with clip_mp3.open("wb") as stream:
                        async for chunk in communicator.stream():
                            if chunk.get("type") == "audio":
                                stream.write(chunk["data"])
                            elif chunk.get("type") == "WordBoundary":
                                data = chunk.get("data", chunk)
                                if isinstance(data, dict) and "offset" in data:
                                    boundaries.append(data)
                    if clip_mp3.is_file() and clip_mp3.stat().st_size >= 1000:
                        last_error = None
                        break
                    last_error = RuntimeError("TTS returned an empty audio stream.")
                except Exception as exc:
                    last_error = exc
                if attempt < 3:
                    await asyncio.sleep(1.5 * (attempt + 1))
            if last_error is not None:
                raise RuntimeError(
                    f"Could not synthesize {CHARACTER_NAMES[speaker_id]} "
                    f"with {CHARACTER_VOICES[speaker_id]} after 4 attempts: {last_error}"
                ) from last_error
            _run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(clip_mp3),
                  "-ar", "48000", "-ac", "2", str(clip_wav)])
            clip_duration = _duration(clip_wav)
            line_start = scene_cursor
            concat_entries.append(clip_wav)
            if boundaries:
                captions.extend(group_word_boundaries(boundaries, line_start, LEAD))
                mouth_cues.extend(cues_from_word_boundaries(
                    boundaries, offset_seconds=line_start, lead_seconds=LEAD,
                    character_id=speaker_id))
            else:
                phrases = approximate_phrase_boundaries(text, clip_duration)
                captions.extend(group_word_boundaries(phrases, line_start, LEAD))
                mouth_cues.extend(estimated_phrase_cues(
                    phrases, offset_seconds=line_start, lead_seconds=LEAD,
                    character_id=speaker_id))
            scene_cursor += clip_duration
            if line_index < len(DIALOGUE_BY_SCENE[scene_number]) - 1:
                concat_entries.append(silence)
                scene_cursor += DIALOGUE_PAUSE_SEC
        scene_durations.append(scene_cursor - scene_start)
    concat_file = clips_dir / "concat.txt"
    concat_file.write_text(
        "".join(f"file '{path.as_posix()}'\n" for path in concat_entries),
        encoding="utf-8",
    )
    narration = output / "narration.wav"
    _run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
          "-i", str(concat_file), "-c:a", "pcm_s16le", str(narration)])
    measured = _duration(narration)
    if abs(measured - scene_cursor) > 0.08:
        raise RuntimeError(
            f"Dialogue timeline mismatch: measured {measured:.3f}s vs planned {scene_cursor:.3f}s."
        )
    return narration, scene_durations, captions, mouth_cues, measured


def approximate_phrase_boundaries(text: str, duration: float) -> list[dict[str, Any]]:
    """Estimate short phrase timings proportionally across measured audio duration."""
    words = re.findall(r"\S+", text)
    groups, current = [], []
    for word in words:
        candidate = " ".join(current + [word])
        if current and (len(current) >= 4 or len(candidate) > 30):
            groups.append(current); current = []
        current.append(word)
    if current:
        groups.append(current)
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

# Every Short scene has a planned cast, not just a character registry.
# Arya is the learner experiencing the event; Kabir challenges/predicts;
# Meera enters as the teacher to explain and consolidate the law.
CAST_BY_SCENE = {
    1: [{"character_id":"student_kabir_v1","action_id":"idle","expression":"happy","x":210,"y":185,"reason":"classmate observes the bus with Arya"}],
    2: [{"character_id":"student_kabir_v1","action_id":"surprised_recoil","expression":"surprised","x":190,"y":180,"reason":"Kabir reacts and compares his motion with Arya"}],
    3: [{"character_id":"student_kabir_v1","action_id":"question_confused","expression":"confused","x":190,"y":175,"reason":"Kabir asks whether a backward force is acting"}],
    4: [{"character_id":"teacher_meera_v1","action_id":"explain_point","expression":"happy","x":470,"y":155,"reason":"Meera introduces inertia while Arya listens"}],
    5: [
        {"character_id":"student_kabir_v1","action_id":"explain_point","expression":"happy","x":190,"y":175,"reason":"Kabir points to the law statement"},
        {"character_id":"teacher_meera_v1","action_id":"explain_point","expression":"happy","x":480,"y":155,"reason":"Meera teaches the formal statement"},
    ],
    6: [
        {"character_id":"student_kabir_v1","action_id":"seatbelt_restrained","expression":"surprised","x":180,"y":175,"reason":"Kabir demonstrates why the seat belt matters"},
        {"character_id":"teacher_meera_v1","action_id":"explain_point","expression":"happy","x":470,"y":155,"reason":"Meera identifies the restraining external force"},
    ],
    7: [
        {"character_id":"student_kabir_v1","action_id":"push_object","expression":"happy","x":190,"y":180,"reason":"Kabir joins the trolley comparison"},
        {"character_id":"teacher_meera_v1","action_id":"explain_point","expression":"happy","x":470,"y":155,"reason":"Meera guides the same-force trolley comparison"},
    ],
    8: [
        {"character_id":"student_kabir_v1","action_id":"celebrate","expression":"happy","x":170,"y":175,"reason":"Kabir celebrates the correct exam takeaway"},
        {"character_id":"teacher_meera_v1","action_id":"explain_point","expression":"happy","x":470,"y":155,"reason":"Meera reinforces the final concept"},
    ],
}

def _supporting_actor(scene_index: int, character_id: str, action_id: str,
                      expression_id: str, x: int, y: int, reason: str) -> dict[str, Any]:
    return {
        "type": "image",
        "id": f"{character_id}-scene-{scene_index}",
        "character_id": character_id,
        "character_action_id": action_id,
        "character_expression_id": expression_id,
        "path": f"assets/{character_id}__{action_id}.png",
        "x": x, "y": y, "w": 270,
        "motion": {"role": "actor", "reason": reason},
        "keys": [
            {"t": 0, "x": x, "y": y, "angle": 0},
            {"t": 0.5, "x": x + (12 if scene_index % 2 else -12), "y": y - 4, "angle": 0.015},
        ],
    }

def _layers(index: int, title: str, pose: str, props: list[str], duration: float) -> list[dict[str, Any]]:
    angle_targets = [0.04, -0.12, 0.06, 0.05, 0.04, 0.12, -0.08, 0.04]
    motion_reasons = [
        "The student shifts attention toward the parked bus.",
        "The student's upper body leans back as the bus accelerates.",
        "The student raises a questioning gesture toward the viewer.",
        "The student leans into the explanation while pointing at inertia.",
        "The student gestures toward the straight-line law diagram.",
        "The student's upper body leans forward as the bus stops.",
        "The student leans into the loaded trolley push.",
        "The student settles into the final exam takeaway pose.",
    ]
    background_names = ["background_hook.png","background_story.png","background_interaction.png","background_concept.png","background_law.png","background_braking.png","background_trolley.png","background_exam.png"]
    end_t = max(0.1, round(duration, 3) - 0.02)
    # Animate the character's position as well as its pose. The movement is
    # deliberately small and scene-specific so it reads as acting, not jitter.
    actor_start = {"x": 760, "y": 155, "angle": 0}
    actor_end = {"x": 760, "y": 155, "angle": angle_targets[index-1]}
    if index == 2:       # bus accelerates; student lags relative to bus
        actor_end.update({"x": 725, "y": 170})
    elif index == 3:     # questioning beat: lean toward the viewer
        actor_end.update({"x": 790, "y": 145})
    elif index == 6:     # braking beat: upper body moves forward
        actor_end.update({"x": 815, "y": 175, "angle": 0.18})
    elif index == 7:     # push demonstration: move into the trolley
        actor_end.update({"x": 820, "y": 155, "angle": -0.14})
    elif index == 8:     # settle into the final recap
        actor_end.update({"x": 775, "y": 155, "angle": 0})
    action_ids = {
        1: "idle",
        2: "surprised_recoil",
        3: "question_confused",
        4: "explain_point",
        5: "explain_point",
        6: "seatbelt_restrained",
        7: "push_object",
        8: "celebrate",
    }
    action_id = action_ids[index]
    actor_asset = f"assets/student_arya_v1__{action_id}.png"
    layers=[
      {"type":"image","path":"assets/" + background_names[index-1],"x":0,"y":0,"w":1280},
      {"type":"text","text":title,"x":70,"y":18,"w":1120,"size":38,"bold":True,"color":"#263B52"},
      {"type":"image","id":f"student-scene-{index}","character_id":"student_arya_v1",
       "character_action_id":action_id,"character_expression_id":(
          "confused" if index == 3 else "surprised" if index in (2,6) else "happy"),
       "path":actor_asset,"x":actor_start["x"],"y":actor_start["y"],"w":330,
       "motion":{"role":"actor","reason":motion_reasons[index-1]},
       "keys":[{"t":0,**actor_start},{"t":end_t,**actor_end}]},
    ]
    # Add the supporting cast as visible, full-body actors in the actual shot.
    # Their semantic action and motion reason describe a story beat, not decoration.
    for actor in CAST_BY_SCENE[index]:
        layers.append(_supporting_actor(
            index, actor["character_id"], actor["action_id"],
            actor["expression"], actor["x"], actor["y"], actor["reason"]))
    if index in (1,2,6):
        layers.append({"type":"image","id":f"bus-motion-scene-{index}","path":"assets/bus.png","x":90,"y":340,"w":500,
          "motion":{"role":"prop","reason":"The school bus position changes to demonstrate its acceleration or braking relative to the students."},
          "keys":[{"t":0,"x":70},{"t":max(0.2,duration-0.25),"x":180 if index==2 else 100}]})
    if index == 2:
        layers.append({"type":"arrow","x":450,"y":520,"w":150,"color":"#C65B3E"})
    if index == 6:
        layers.append({"type":"arrow","x":740,"y":520,"w":150,"color":"#C65B3E"})
    if index==4: layers.append({"type":"image","path":"assets/inertia_card.png","x":90,"y":310,"w":560})
    if index==5:
        layers.extend([{"type":"image","path":"assets/law_card.png","x":80,"y":300,"w":600},
                       {"type":"arrow","x":700,"y":470,"w":180,"color":"#278A91"}])
    if index==7:
        layers.append({"type":"image","id":"trolley-comparison-motion-scene-7","path":"assets/trolley_comparison.png","x":45,"y":285,"w":690,
          "motion":{"role":"information","reason":"The comparison graphic shifts slightly as the narration contrasts acceleration for light and heavy carts under the same push."},
          "keys":[{"t":0,"x":35},{"t":max(0.1,round(duration,3)-0.02),"x":65}]})
    if index==8:
        layers.append({"type":"image","path":"assets/takeaway_card.png","x":80,"y":330,"w":600})
    # Recompose every scene for a 9:16 canvas. Characters occupy the middle
    # band, the story prop sits below them, and learning cards stay in the lower
    # third. Three-person scenes use separate left/centre/right staging.
    for layer in layers:
        if layer.get("type") == "text":
            layer.update({"x": 100, "y": 230, "w": 1020, "size": 56})
            continue
        if layer.get("type") == "arrow":
            layer.update({"x": 600, "y": 850, "w": 200})
            continue
        if layer.get("type") != "image":
            continue
        path = str(layer.get("path", ""))
        if path.startswith("assets/background_"):
            layer["path"] = path.replace(".png", "_portrait.png")
            layer.update({"x": 0, "y": 0, "w": 720})
        elif layer.get("character_id") == "student_arya_v1":
            layer.update({"x": 500, "y": 400, "w": 280})
            for key in layer.get("keys", []):
                key.update({"x": 500, "y": 400})
                if key.get("t", 0) > 0:
                    key["x"] = 510
        elif layer.get("character_id") == "student_kabir_v1":
            layer.update({"x": 100, "y": 400, "w": 280})
            for key in layer.get("keys", []):
                key.update({"x": 100, "y": 400})
                if key.get("t", 0) > 0: key["x"] = 110
        elif layer.get("character_id") == "teacher_meera_v1":
            layer.update({"x": 870, "y": 400, "w": 250})
            for key in layer.get("keys", []):
                key.update({"x": 870, "y": 400})
                if key.get("t", 0) > 0: key["x"] = 860
        elif path.endswith("/bus.png"):
            layer.update({"x": 150, "y": 900, "w": 970})
            for key in layer.get("keys", []):
                key["x"] = 150 if key.get("x", 0) < 100 else 190
        elif "trolley_comparison.png" in path:
            layer.update({"x": 150, "y": 850, "w": 970})
            for key in layer.get("keys", []):
                key["x"] = 150 if key.get("x", 0) < 50 else 160
        elif any(name in path for name in ("inertia_card.png", "law_card.png", "takeaway_card.png")):
            layer.update({"x": 180, "y": 950, "w": 900})
    # Stable IDs are required for native portrait visibility evidence.
    for layer_index, layer in enumerate(layers, 1):
        layer.setdefault("id", f"scene-{index}-layer-{layer_index}")
    # Keep the heading inside the phone-safe picture area.
    for layer in layers:
        if layer.get("type") == "text":
            layer["y"] = 230
    return layers

def validate_three_character_scene_cast(shots: list[dict[str, Any]]) -> None:
    """Fail the build if the rendered scene plan does not stage the full cast."""
    required = {"student_arya_v1", "student_kabir_v1", "teacher_meera_v1"}
    observed: set[str] = set()
    for scene_number, shot in enumerate(shots, 1):
        scene_ids = {
            layer.get("character_id")
            for layer in shot.get("layers", [])
            if layer.get("type") == "image" and layer.get("character_id")
        }
        observed.update(scene_ids)
        if len(scene_ids) < 2:
            raise RuntimeError(
                f"Scene {scene_number} has fewer than two visible story characters."
            )
    missing = required - observed
    if missing:
        raise RuntimeError(
            "Three-character cast gate failed; missing from scene plan: "
            + ", ".join(sorted(missing))
        )


async def build(output: Path, voice: str = VOICE, rate: str = VOICE_RATE) -> dict[str, Any]:
    output.mkdir(parents=True, exist_ok=True)
    assets = output / "assets"
    _draw_assets(assets)
    music_source = (Path(__file__).resolve().parents[1] /
        ".agents/skills/directing-stickman-videos/upstream/skills/directing-stickman-videos/assets/b-audio-library/audio/music/bgm-morning.mp3")
    if not music_source.is_file():
        raise RuntimeError("Pinned renderer music asset bgm-morning.mp3 is missing.")
    music_target = assets / "music" / "bgm-morning.mp3"
    music_target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(music_source, music_target)

    # Each visible character records their own dialogue with a distinct India voice.
    narration, durations, captions, mouth_cues, audio_sec = await _synthesize_character_dialogue(
        output, rate
    )
    lip_sync_issues = validate_mouth_cues(
        sorted(mouth_cues, key=lambda cue: (cue["character_id"], cue["start"])),
        audio_sec + LEAD
    )
    if lip_sync_issues:
        raise RuntimeError("Lip-sync cue validation failed: " + "; ".join(lip_sync_issues))

    total = audio_sec + LEAD + TAIL
    if total > 60:
        raise RuntimeError(f"Measured character dialogue plus lead/tail is {total:.2f}s; exceeds the Short target.")
    if total < 38:
        raise RuntimeError(f"Measured character dialogue is only {audio_sec:.2f}s; refusing to pad it into a fake 60s video.")

    shots = []
    cursor = 0.0
    for index, ((_, title, pose, _), duration) in enumerate(zip(SCENES, durations), 1):
        end = cursor + duration
        shots.append({"id": f"newtons-scene-{index}", "start": round(cursor, 3), "end": round(end, 3),
                      "layers": _layers(index, title, pose, [], duration)})
        cursor = end
    shots[-1]["end"] = round(total, 3)
    validate_three_character_scene_cast(shots)

    project = {
        "version": 1, "style": "B1", "width": 720, "height": 1280, "fps": 30,
        "voice": renderer_voice_config(),
        "captions": captions, "shots": shots, "sfx": [],
        "character_cast": {
            "required_character_ids": ["student_arya_v1", "student_kabir_v1", "teacher_meera_v1"],
            "scene_cast": {
                str(scene_index): ["student_arya_v1"] + [entry["character_id"] for entry in CAST_BY_SCENE[scene_index]]
                for scene_index in range(1, 9)
            },
            "meaningful_interaction_required": True,
            "dialogue_speakers": CHARACTER_VOICES,
            "dialogue_turns": sum(map(len, DIALOGUE_BY_SCENE.values())),
            "dialogue_speakers": CHARACTER_VOICES,
            "dialogue_turns": sum(map(len, DIALOGUE_BY_SCENE.values())),
        },
        "ambience": [{
            "path": "assets/music/bgm-morning.mp3", "start": 0, "end": round(total - 0.001, 3),
            "gain": 0.08, "offset": 0, "loop": True, "fadeIn": 1.0, "fadeOut": 2.0,
        }],
        "reference_review": {
            "author_id": "Physics Studio automated prototype",
            "capability": {
                "mode": "sample_target",
                "environment": "GitHub Actions; Pillow-authored character art; pinned Stickman B1 renderer",
                "limitations": [
                    "No independent visual or audio acceptance has been performed.",
                    "Prototype character art is not claimed to match the approved Ryan V4 B1 reference.",
                ],
            },
        },
    }
    (output / "project.json").write_text(json.dumps(project, indent=2), encoding="utf-8")
    (output / "lip-sync-cues.json").write_text(json.dumps({
        "character_ids": sorted(CHARACTER_VOICES), "timeline_seconds": round(total, 3),
        "timing_source": "edge_word_boundary_or_measured_phrase_estimate",
        "renderer_mouth_frame_application": "pending_native_renderer_layers",
        "cues": mouth_cues, "validation_issues": lip_sync_issues,
    }, indent=2), encoding="utf-8")
    (output / "CREDITS.md").write_text(
        '"Morning" by Kevin MacLeod (incompetech.com)\n'
        'Licensed under Creative Commons Attribution 4.0 (CC BY 4.0): https://creativecommons.org/licenses/by/4.0/\n'
        'Source: https://incompetech.com/music/royalty-free/index.html?isrc=USUAN2300003\n'
        'Used as a quiet background bed, looped to the video timeline, mixed at gain 0.08, with 1s fade-in and 2s fade-out.\n',
        encoding="utf-8",
    )
    script = [
        "# Newton's First Law: Why Do You Lurch in a Bus?", "",
        "**Class:** Class 9  ", "**Topic:** Inertia and Newton's First Law  ",
        "**Format:** Short — target 60 seconds", "", "## Learning objectives",
        "- Explain inertia using a familiar bus example.",
        "- State Newton's First Law and connect inertia with mass.", "",
        "## Scene-by-scene character dialogue",
    ]
    for i, (_, title, _, _) in enumerate(SCENES, 1):
        script += [f"### Scene {i}: {title}", ""]
        for speaker_id, line in DIALOGUE_BY_SCENE[i]:
            script.append(f"**{CHARACTER_NAMES[speaker_id]}:** {line}")
        script += ["", "**Visual direction:** " + SCENE_VISUALS[i - 1], ""]
    script += [
        "## Exam takeaway", "",
        "Inertia is resistance to a change in the state of motion. It depends on mass and has no separate SI unit.", "",
        f"**Measured character dialogue:** {audio_sec:.2f}s; **measured timeline:** {total:.2f}s. "
        "Each character has a separate voice track and speaker-specific mouth timeline.",
    ]
    (output / "script.md").write_text("\n".join(script), encoding="utf-8")
    (output / "measured-duration.txt").write_text(f"{total:.2f}", encoding="utf-8")
    report = {
        "voice_backend": "Edge TTS with three distinct en-IN voices", "requested_voice": CHARACTER_VOICES,
        "tts_synthesis_rate": rate, "tts_rate_status": "passed_to_all_character_voices",
        "character_voice_map": CHARACTER_VOICES, "dialogue_turn_count": sum(map(len, DIALOGUE_BY_SCENE.values())),
        "preview_post_rate": "unchanged; source narration preserved", "voice_rate": rate,
        "caption_timing": "per-line Edge word boundaries with measured-duration fallback",
        "narration_seconds": round(audio_sec, 3), "timeline_seconds": round(total, 3),
        "caption_count": len(captions), "scene_count": len(shots),
        "lip_sync": {"cue_count": len(mouth_cues), "speaking_characters": sorted({cue["character_id"] for cue in mouth_cues}), "timing_source": "per-speaker word boundaries or phrase estimates",
                     "validated": not lip_sync_issues, "renderer_mouth_frame_application": "pending_post_render_compositor",
                     "compositor_module": "scripts/apply_lip_sync_layers.py",
                     "post_render_compositing_required": False,
                     "actor_transform_model": "inherited from native renderer pose layers"},
        "quality_status": "technical_candidate_only", "visual_audio_review": "not_performed",
        "gemini_api_used": False,
    }
    (output / "build-report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir",type=Path,required=True)
    parser.add_argument("--voice",default=VOICE)
    parser.add_argument("--rate",default=VOICE_RATE, help="Edge TTS speaking-rate adjustment, e.g. +8% or +12%")
    args=parser.parse_args()
    if not re.fullmatch(r"[+-]\d{1,2}%", args.rate):
        parser.error("--rate must look like +8% or -5%")
    print(json.dumps(asyncio.run(build(args.output_dir.resolve(),args.voice,args.rate)),indent=2))
    return 0

if __name__=="__main__": raise SystemExit(main())