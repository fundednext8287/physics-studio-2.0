"""Consistent illustrated student and reusable classroom background assets."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

INK = "#20252B"
SKIN = "#EFC09B"

def _font(size: int):
    candidates = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                  "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"]
    for candidate in candidates:
        if Path(candidate).is_file():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()

def draw_student(path: Path, expression: str = "smile", action: str = "neutral", outfit: str = "#287E91") -> None:
    """Draw the same student identity with explicit expression/action variants."""
    im = Image.new("RGBA", (520, 620), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = 260
    d.ellipse((x-78, 34, x+78, 190), fill=SKIN, outline=INK, width=10)
    d.ellipse((x-88, 105, x-65, 145), fill=SKIN, outline=INK, width=7)
    d.ellipse((x+65, 105, x+88, 145), fill=SKIN, outline=INK, width=7)
    d.pieslice((x-82, 22, x+82, 190), 178, 362, fill="#26313B", outline=INK, width=8)
    d.polygon([(x-74, 96), (x-53, 54), (x-24, 78), (x+4, 47), (x+31, 78), (x+68, 58), (x+78, 105)], fill="#26313B", outline=INK)
    d.ellipse((x-35, 103, x-18, 124), fill="white", outline=INK, width=3)
    d.ellipse((x+18, 103, x+35, 124), fill="white", outline=INK, width=3)
    d.ellipse((x-29, 109, x-20, 121), fill=INK)
    d.ellipse((x+20, 109, x+29, 121), fill=INK)
    if expression == "confused":
        d.line((x-45, 78, x-17, 68), fill=INK, width=7)
        d.line((x+16, 68, x+45, 81), fill=INK, width=7)
        d.arc((x-23, 137, x+22, 174), 205, 330, fill=INK, width=7)
    elif expression == "surprised":
        d.ellipse((x-15, 139, x+15, 171), outline=INK, width=7)
    elif expression == "thinking":
        d.line((x-21, 151, x+19, 151), fill=INK, width=7)
    else:
        d.arc((x-31, 132, x+31, 178), 8, 172, fill=INK, width=7)
        d.ellipse((x-55, 145, x-39, 156), fill="#D98978")
        d.ellipse((x+39, 145, x+55, 156), fill="#D98978")
    d.rounded_rectangle((x-91, 211, x+91, 409), radius=48, fill=outfit, outline=INK, width=11)
    d.polygon([(x-38, 211), (x, 248), (x+38, 211), (x+18, 276), (x-18, 276)], fill="#F4F0E8", outline=INK)
    d.line((x, 270, x, 385), fill="#E7ECEB", width=7)
    if action == "point":
        d.line((x+67, 245, x+116, 194), fill=INK, width=22)
        d.line((x+116, 194, x+140, 166), fill=SKIN, width=18)
        d.line((x-67, 245, x-105, 340), fill=INK, width=22)
    elif action == "push":
        d.line((x+67, 252, x+128, 292), fill=INK, width=22)
        d.line((x+128, 292, x+156, 292), fill=SKIN, width=18)
        d.line((x-67, 245, x-118, 295), fill=INK, width=22)
    elif action == "hands_up":
        d.line((x-67, 245, x-113, 165), fill=INK, width=22)
        d.line((x+67, 245, x+113, 165), fill=INK, width=22)
    else:
        d.line((x-67, 245, x-111, 338), fill=INK, width=22)
        d.line((x+67, 245, x+111, 338), fill=INK, width=22)
    d.rounded_rectangle((x-76, 395, x-7, 535), radius=20, fill="#34465A", outline=INK, width=8)
    d.rounded_rectangle((x+7, 395, x+76, 535), radius=20, fill="#34465A", outline=INK, width=8)
    d.rounded_rectangle((x-94, 518, x-27, 566), radius=17, fill="#F2A34A", outline=INK, width=8)
    d.rounded_rectangle((x+27, 518, x+94, 566), radius=17, fill="#F2A34A", outline=INK, width=8)
    im.save(path)

def draw_background(path: Path, kind: str) -> None:
    """Draw a clean 16:9 illustrated setting with readable safe-area space."""
    im = Image.new("RGBA", (1280, 720), "#F5F0E6")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 1280, 510), fill="#EAF3F4")
    d.rectangle((0, 510, 1280, 720), fill="#D8E0D8")
    d.line((0, 510, 1280, 510), fill="#9DAEAB", width=5)
    if kind in ("bus", "braking", "bus_interior", "roadway"):
        for wx in (75, 355, 635, 915, 1195):
            d.rounded_rectangle((wx, 75, wx+170, 360), radius=20, fill="#F8FBF7", outline="#9BB9BC", width=7)
            d.line((wx+85, 80, wx+85, 355), fill="#B6CBCD", width=5)
        d.rounded_rectangle((35, 390, 1245, 490), radius=28, fill="#F1C36B", outline="#34404A", width=9)
        if kind == "bus_interior":
            d.rectangle((475, 70, 805, 365), fill="#D9E9E7", outline="#52666A", width=10)
            d.line((640, 75, 640, 360), fill="#9BB9BC", width=8)
            d.rounded_rectangle((70, 420, 1210, 480), radius=18, fill="#52666A")
            for sx in range(120, 1160, 180):
                d.line((sx, 420, sx+65, 480), fill="#F6D47C", width=8)
        elif kind == "roadway":
            d.rectangle((0, 420, 1280, 720), fill="#59636B")
            for sx in range(30, 1280, 220):
                d.rounded_rectangle((sx, 555, sx+115, 570), radius=6, fill="#F8F0D2")
            d.ellipse((1030, 80, 1170, 220), fill="#F3D27A")
        elif kind == "braking":
            d.rectangle((0, 510, 1280, 720), fill="#C9D8D2")
            for sx in range(60, 1280, 250):
                d.ellipse((sx, 560, sx+90, 650), fill="#A7B8B2", outline="#71857F", width=5)
    elif kind in ("classroom", "chalkboard", "exam_desk"):
        if kind == "chalkboard":
            d.rectangle((90, 70, 1190, 440), fill="#355D55", outline="#263C38", width=16)
            d.text((150, 115), "PHYSICS", font=_font(40), fill="#F8F2D8")
            d.line((180, 220, 1060, 220), fill="#F8F2D8", width=6)
            d.ellipse((250, 265, 390, 405), outline="#F8F2D8", width=7)
            d.line((320, 265, 320, 405), fill="#F8F2D8", width=5)
        elif kind == "exam_desk":
            d.rectangle((90, 80, 1190, 400), fill="#F8F5E9", outline="#9AABA5", width=10)
            d.rounded_rectangle((210, 465, 1070, 545), radius=18, fill="#B98255", outline="#604A3C", width=8)
            d.rectangle((270, 545, 315, 700), fill="#604A3C")
            d.rectangle((965, 545, 1010, 700), fill="#604A3C")
        else:
            d.rectangle((90, 70, 1190, 440), fill="#FFFDF5", outline="#536A70", width=12)
            d.text((140, 95), "PHYSICS CLASS", font=_font(36), fill="#278A91")
            d.line((140, 170, 1110, 170), fill="#B8C7C4", width=5)
    elif kind in ("lab", "trolley_lab"):
        if kind == "trolley_lab":
            d.rectangle((65, 80, 1215, 430), fill="#E4ECE7", outline="#AEBBB4", width=7)
            d.line((100, 355, 1180, 355), fill="#536A70", width=12)
            for sx in (180, 500, 820, 1120):
                d.line((sx, 355, sx, 415), fill="#879994", width=7)
        else:
            d.rounded_rectangle((65, 80, 1215, 430), radius=28, fill="#FAF8EF", outline="#AEBBB4", width=7)
            d.text((100, 105), "MASS & INERTIA LAB", font=_font(34), fill="#278A91")
    im.save(path)

CHARACTER_ID = "physics_student_teal_hoodie_v1"

# Stable semantic IDs are consumed by scripts and tests; filenames are an implementation detail.
CHARACTER_ACTIONS = {
    "idle": {"asset": "student_idle.png", "expression": "smile", "action": "neutral"},
    "recoil_surprised": {"asset": "student_lean_back.png", "expression": "surprised", "action": "hands_up"},
    "question_confused": {"asset": "student_confused.png", "expression": "confused", "action": "point"},
    "explain_point": {"asset": "student_explaining.png", "expression": "smile", "action": "point"},
    "lean_forward": {"asset": "student_lean_forward.png", "expression": "surprised", "action": "hands_up"},
    "push_object": {"asset": "student_push.png", "expression": "smile", "action": "push"},
    "celebrate": {"asset": "student_smile.png", "expression": "smile", "action": "point"},
    "seatbelt_restrained": {"asset": "student_seatbelt.png", "expression": "surprised", "action": "hands_up"},
}

def generate_character_assets(directory: Path) -> list[Path]:
    directory.mkdir(parents=True, exist_ok=True)
    poses = [
        ("student_idle.png", "smile", "neutral"),
        ("student_lean_back.png", "surprised", "hands_up"),
        ("student_confused.png", "confused", "point"),
        ("student_explaining.png", "smile", "point"),
        ("student_lean_forward.png", "surprised", "hands_up"),
        ("student_push.png", "smile", "push"),
        ("student_smile.png", "smile", "point"),
    ]
    made = []
    for name, face, action in poses:
        target = directory / name
        draw_student(target, face, action)
        made.append(target)
    restrained = Image.open(directory / "student_lean_forward.png").convert("RGBA")
    d = ImageDraw.Draw(restrained)
    d.line((190, 222, 337, 390), fill="#D94F3D", width=31)
    d.line((190, 222, 337, 390), fill="#F7C65B", width=9)
    d.rounded_rectangle((268, 302, 319, 354), radius=10, fill="#4B5968", outline=INK, width=7)
    restrained.save(directory / "student_seatbelt.png")
    made.append(directory / "student_seatbelt.png")
    backgrounds = [("background_hook.png", "bus"), ("background_story.png", "bus_interior"),
                   ("background_interaction.png", "classroom"), ("background_concept.png", "chalkboard"),
                   ("background_law.png", "lab"), ("background_braking.png", "roadway"),
                   ("background_trolley.png", "trolley_lab"), ("background_exam.png", "exam_desk")]
    for name, kind in backgrounds:
        target = directory / name
        draw_background(target, kind)
        made.append(target)

    # Machine-readable identity/action registry consumed by the video pipeline.
    # Keep semantic IDs stable; asset filenames remain implementation details.
    manifest = {
        "schema_version": 1,
        "character_id": CHARACTER_ID,
        "display_name": "Physics Student",
        "quality_note": "Prototype illustrated assets; visual acceptance is still required.",
        "actions": {
            action_id: {
                "asset": entry["asset"],
                "expression": entry["expression"],
                "action": entry["action"],
            }
            for action_id, entry in CHARACTER_ACTIONS.items()
        },
        "backgrounds": [name for name, _kind in backgrounds],
    }
    manifest_path = directory / "character_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\\n", encoding="utf-8")
    made.append(manifest_path)
    return made
