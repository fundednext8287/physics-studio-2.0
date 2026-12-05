"""Consistent illustrated student and reusable classroom background assets."""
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
    if kind in ("bus", "braking"):
        for wx in (75, 355, 635, 915, 1195):
            d.rounded_rectangle((wx, 75, wx+170, 360), radius=20, fill="#F8FBF7", outline="#9BB9BC", width=7)
            d.line((wx+85, 80, wx+85, 355), fill="#B6CBCD", width=5)
        d.rounded_rectangle((35, 390, 1245, 490), radius=28, fill="#F1C36B", outline="#34404A", width=9)
        d.text((75, 28), "SCHOOL BUS", font=_font(26), fill="#425762")
    elif kind == "classroom":
        d.rectangle((90, 70, 1190, 440), fill="#FFFDF5", outline="#536A70", width=12)
        d.text((140, 95), "PHYSICS CLASS", font=_font(36), fill="#278A91")
        d.line((140, 170, 1110, 170), fill="#B8C7C4", width=5)
    elif kind == "lab":
        d.rounded_rectangle((65, 80, 1215, 430), radius=28, fill="#FAF8EF", outline="#AEBBB4", width=7)
        d.text((100, 105), "MASS & INERTIA LAB", font=_font(34), fill="#278A91")
    im.save(path)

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
    backgrounds = [("background_hook.png", "bus"), ("background_story.png", "bus"),
                   ("background_interaction.png", "classroom"), ("background_concept.png", "classroom"),
                   ("background_law.png", "classroom"), ("background_braking.png", "braking"),
                   ("background_trolley.png", "lab"), ("background_exam.png", "classroom")]
    for name, kind in backgrounds:
        target = directory / name
        draw_background(target, kind)
        made.append(target)
    return made
