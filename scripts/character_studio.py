"""Original cel-shaded 2.5D character studio for Physics Studio.

Creates reusable, identity-consistent transparent character poses plus a semantic
manifest. Artwork is authored locally with Pillow; no external image service or
unlicensed character artwork is required.
"""
from __future__ import annotations

import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

W, H = 560, 700
INK = "#202634"

CHARACTERS = {
    "student_arya_v1": {
        "name": "Arya", "skin": "#C98258", "hair": "#25202A",
        "shirt": "#247D86", "shirt_shadow": "#17535F",
        "pants": "#34465E", "accent": "#F2B65E", "hair_style": "bob",
        "glasses": False,
    },
    "student_kabir_v1": {
        "name": "Kabir", "skin": "#E7B58D", "hair": "#30251F",
        "shirt": "#D96E4D", "shirt_shadow": "#994834",
        "pants": "#34465E", "accent": "#F3C86C", "hair_style": "spikes",
        "glasses": True,
    },
    "teacher_meera_v1": {
        "name": "Meera", "skin": "#A96849", "hair": "#24212B",
        "shirt": "#765A9C", "shirt_shadow": "#4C3C70",
        "pants": "#39465A", "accent": "#E7C46B", "hair_style": "bun",
        "glasses": True,
    },
}

ACTIONS = {
    "idle": "idle",
    "explain_point": "point",
    "question_confused": "question",
    "surprised_recoil": "recoil",
    "push_object": "push",
    "celebrate": "celebrate",
    "talking": "talk",
    "seatbelt_restrained": "recoil",
}

EXPRESSIONS = ("neutral", "happy", "confused", "surprised", "talking")
MOUTH_SHAPES = ("closed", "small_open", "wide_open", "smile")

def _font(size: int):
    for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
    ):
        if Path(p).is_file():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def _outlined(draw, xy, fill, width=9, radius=20):
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=INK, width=width)

def draw_character(path: Path, character_id: str, action: str = "idle",
                   expression: str = "happy", mouth: str = "smile") -> None:
    """Render one consistent character identity in a cel-shaded action pose."""
    spec = CHARACTERS[character_id]
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = 280
    # Soft cast shadow and shoes create a grounded, dimensional silhouette.
    d.ellipse((110, 640, 450, 682), fill=(30, 39, 51, 38))
    d.ellipse((178, 612, 264, 666), fill="#273344", outline=INK, width=8)
    d.ellipse((300, 612, 386, 666), fill="#273344", outline=INK, width=8)
    # Legs with shaded side planes.
    d.polygon([(220, 475), (278, 480), (263, 625), (205, 625)], fill=spec["pants"], outline=INK)
    d.polygon([(282, 480), (340, 475), (359, 625), (300, 625)], fill=spec["pants"], outline=INK)
    d.polygon([(220, 490), (239, 490), (224, 610), (207, 610)], fill="#FFFFFF", outline=None)
    # Neck and ears.
    d.rounded_rectangle((246, 170, 314, 260), radius=22, fill=spec["skin"], outline=INK, width=8)
    d.ellipse((174, 100, 220, 176), fill=spec["skin"], outline=INK, width=7)
    d.ellipse((340, 100, 386, 176), fill=spec["skin"], outline=INK, width=7)
    # Face silhouette, warm shadow plane and highlight.
    d.ellipse((185, 35, 375, 245), fill=spec["skin"], outline=INK, width=10)
    d.pieslice((185, 38, 375, 245), 90, 270, fill=spec["skin"])
    d.ellipse((205, 48, 263, 130), fill="#FFFFFF", outline=None)
    d.polygon([(318, 54), (370, 80), (365, 175), (337, 206), (327, 120)], fill="#000000", outline=None)
    # Hair identity.
    if spec["hair_style"] == "spikes":
        d.polygon([(185, 112), (177, 43), (226, 67), (247, 18), (278, 64),
                   (320, 15), (333, 70), (383, 42), (370, 139), (345, 95),
                   (215, 100)], fill=spec["hair"], outline=INK)
    elif spec["hair_style"] == "bun":
        d.ellipse((231, 0, 329, 90), fill=spec["hair"], outline=INK, width=8)
        d.pieslice((175, 20, 385, 190), 180, 360, fill=spec["hair"], outline=INK, width=8)
        d.polygon([(190, 90), (214, 53), (248, 82), (280, 44), (321, 82), (360, 57), (377, 130)], fill=spec["hair"])
    else:
        d.pieslice((175, 8, 385, 190), 180, 360, fill=spec["hair"], outline=INK, width=8)
        d.polygon([(184, 96), (194, 48), (228, 72), (255, 38), (292, 70), (335, 39), (378, 92), (360, 155)], fill=spec["hair"])
    # Eyes and brows are expressive but preserve identity proportions.
    eye_y = 137
    if expression == "surprised":
        d.ellipse((225, eye_y-12, 257, eye_y+28), fill="white", outline=INK, width=5)
        d.ellipse((303, eye_y-12, 335, eye_y+28), fill="white", outline=INK, width=5)
        d.line((216, 112, 258, 102), fill=INK, width=7)
        d.line((300, 102, 343, 112), fill=INK, width=7)
    else:
        d.ellipse((228, eye_y, 254, eye_y+25), fill="white", outline=INK, width=4)
        d.ellipse((306, eye_y, 332, eye_y+25), fill="white", outline=INK, width=4)
        d.ellipse((237, eye_y+8, 248, eye_y+21), fill=INK)
        d.ellipse((315, eye_y+8, 326, eye_y+21), fill=INK)
        if expression == "confused":
            d.line((218, 113, 256, 102), fill=INK, width=8)
            d.line((304, 106, 342, 120), fill=INK, width=8)
        else:
            d.line((220, 117, 258, 111), fill=INK, width=7)
            d.line((302, 111, 340, 117), fill=INK, width=7)
    if spec["glasses"]:
        d.rounded_rectangle((213, 122, 269, 169), radius=12, outline=INK, width=6)
        d.rounded_rectangle((291, 122, 347, 169), radius=12, outline=INK, width=6)
        d.line((269, 143, 291, 143), fill=INK, width=6)
    # Nose, cheek lights and mouth phoneme/expression.
    d.line((280, 157, 270, 181, 286, 184), fill="#8D5547", width=5)
    d.ellipse((204, 180, 230, 194), fill="#E99583")
    d.ellipse((330, 180, 356, 194), fill="#E99583")
    if mouth in ("small_open", "wide_open") or expression == "surprised":
        box = (264, 192, 296, 220) if mouth != "wide_open" else (250, 187, 310, 233)
        d.ellipse(box, fill="#6B2932", outline=INK, width=5)
        if mouth == "wide_open":
            d.arc((258, 196, 302, 229), 10, 170, fill="#E88A91", width=5)
    elif mouth == "closed":
        # A genuinely closed neutral mouth is required for the frame compositor;
        # do not silently draw the default smile for the "closed" sprite.
        d.line((262, 211, 298, 211), fill=INK, width=6)
    elif expression == "confused":
        d.arc((258, 194, 305, 228), 205, 335, fill=INK, width=6)
    else:
        d.arc((245, 184, 315, 235), 5, 175, fill=INK, width=7)
        d.arc((257, 192, 303, 225), 5, 175, fill="#FFFFFF", width=3)
    # Torso with shoulder highlight, shadow plane and clothing details.
    _outlined(d, (174, 250, 386, 500), spec["shirt"], 11, 52)
    d.polygon([(280, 260), (386, 270), (386, 485), (310, 485)], fill=spec["shirt_shadow"])
    d.polygon([(225, 254), (280, 282), (335, 254), (313, 316), (247, 316)], fill=spec["accent"], outline=INK)
    d.line((280, 318, 280, 460), fill="#FFFFFF", width=5)
    d.ellipse((266, 365, 294, 393), fill=spec["accent"], outline=INK, width=4)
    # Arms and hands change pose while body identity stays fixed.
    if action == "point":
        d.polygon([(184, 280), (220, 292), (158, 180), (128, 190), (145, 310)], fill=spec["shirt"], outline=INK)
        d.ellipse((112, 160, 158, 205), fill=spec["skin"], outline=INK, width=7)
        d.line((133, 172, 113, 132), fill=spec["skin"], width=17)
    elif action == "push":
        d.polygon([(365, 285), (405, 305), (465, 345), (445, 380), (350, 340)], fill=spec["shirt"], outline=INK)
        d.ellipse((435, 338, 482, 385), fill=spec["skin"], outline=INK, width=7)
        d.polygon([(175, 285), (140, 315), (105, 370), (135, 395), (205, 340)], fill=spec["shirt"], outline=INK)
        d.ellipse((92, 366, 139, 412), fill=spec["skin"], outline=INK, width=7)
    elif action == "recoil":
        d.line((190, 300, 128, 220), fill=spec["shirt"], width=47)
        d.ellipse((103, 188, 151, 236), fill=spec["skin"], outline=INK, width=7)
        d.line((370, 300, 432, 220), fill=spec["shirt"], width=47)
        d.ellipse((409, 188, 457, 236), fill=spec["skin"], outline=INK, width=7)
    elif action == "celebrate":
        d.line((190, 300, 128, 190), fill=spec["shirt"], width=48)
        d.line((370, 300, 432, 190), fill=spec["shirt"], width=48)
        d.ellipse((104, 157, 152, 205), fill=spec["skin"], outline=INK, width=7)
        d.ellipse((408, 157, 456, 205), fill=spec["skin"], outline=INK, width=7)
    else:
        d.line((188, 292, 135, 445), fill=spec["shirt"], width=48)
        d.line((372, 292, 425, 445), fill=spec["shirt"], width=48)
        d.ellipse((112, 420, 158, 466), fill=spec["skin"], outline=INK, width=7)
        d.ellipse((402, 420, 448, 466), fill=spec["skin"], outline=INK, width=7)
    # Small rim highlight makes the character read as cel-shaded 2.5D art.
    d.arc((180, 245, 390, 510), 185, 285, fill="#FFFFFF", width=5)
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)

def generate_studio_assets(directory: Path) -> dict:
    directory.mkdir(parents=True, exist_ok=True)
    manifest = {
        "schema_version": 2,
        "style": "original warm cel-shaded 2.5D cartoon",
        "reference_traits": ["expressive character acting", "warm light", "clean cel shading", "story-led framing"],
        "characters": {},
        "actions": {},
        "expressions": list(EXPRESSIONS),
        "mouth_shapes": list(MOUTH_SHAPES),
        "lip_sync_status": "per-action mouth sprites are selected by native renderer layer timing; cue timing is phrase-estimated or word-boundary-based, not phoneme-accurate",
    }
    for cid, spec in CHARACTERS.items():
        manifest["characters"][cid] = {"display_name": spec["name"], "consistent_identity": True}
        for action_id, pose in ACTIONS.items():
            expression = "confused" if action_id == "question_confused" else (
                "surprised" if action_id in ("surprised_recoil",) else (
                    "talking" if action_id == "talking" else "happy"))
            mouth = "wide_open" if action_id == "talking" else "smile"
            name = f"{cid}__{action_id}.png"
            draw_character(directory / name, cid, pose, expression, mouth)
            def add_seatbelt(target: Path) -> None:
                belt = Image.open(target).convert("RGBA")
                bd = ImageDraw.Draw(belt)
                bd.line((195, 270, 365, 490), fill="#D94F3D", width=34)
                bd.line((195, 270, 365, 490), fill="#F7C65B", width=10)
                bd.rounded_rectangle((270, 365, 325, 420), radius=10, fill="#4B5968", outline=INK, width=7)
                belt.save(target)
            if action_id == "seatbelt_restrained":
                add_seatbelt(directory / name)
            # Full-pose variants let the pinned renderer select mouth art using
            # its own shot-relative visibility and actor transform, avoiding a
            # second coordinate system or a post-render pixel overlay.
            for mouth_shape in MOUTH_SHAPES:
                variant = directory / f"{cid}__{action_id}__mouth_{mouth_shape}.png"
                draw_character(variant, cid, pose, expression, mouth_shape)
                if action_id == "seatbelt_restrained":
                    add_seatbelt(variant)
            manifest["actions"][action_id] = {
                "asset_template": f"<character_id>__{action_id}.png",
                "mouth_asset_template": f"<character_id>__{action_id}__mouth_<mouth_shape>.png",
            }
        # Mouth shape bank is generated for each identity and is ready for future phoneme scheduling.
        for mouth in MOUTH_SHAPES:
            name = f"{cid}__mouth_{mouth}.png"
            draw_character(directory / name, cid, "idle", "talking", mouth)
    (directory / "character_studio_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest
