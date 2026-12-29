"""High-craft pixel-art sprite loader with lively breathing, bounce, and walking frames."""

import os
from PIL import Image, ImageDraw, ImageOps

# Chroma key used by tkinter `-transparentcolor`. Avoid using this color in art.
TRANSPARENT_HEX = "#ff00ff"
TRANSPARENT_RGBA = (255, 0, 255, 255)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HQ_DIR = os.path.join(BASE_DIR, "sprites_hq")

SKINS = {
    "panda": HQ_DIR,
    "sloth": os.path.join(BASE_DIR, "skins", "sloth"),
}

GRID_W = 160
GRID_H = 160


def _load_pose(name: str, skin: str = "panda") -> Image.Image:
    skin_dir = SKINS.get(skin, HQ_DIR)
    path = os.path.join(skin_dir, f"{name}.png")
    if not os.path.exists(path):
        path = os.path.join(HQ_DIR, f"{name}.png")
    img = Image.open(path).convert("RGBA")
    if name == "sleepy" and skin == "panda":
        # Deepen pale "zZ" slightly so it stays legible on light wallpapers too
        px = img.load()
        w, h = img.size
        for y in range(0, int(h * 0.45)):
            for x in range(int(w * 0.55), w):
                r, g, b, a = px[x, y]
                if a > 0 and b >= r and b >= 180 and r > 150:
                    px[x, y] = (92, 140, 218, a)
    return img


def _transform_frame(
    img: Image.Image,
    dx: int = 0,
    dy: int = 0,
    sx: float = 1.0,
    sy: float = 1.0,
    angle: float = 0.0,
    flip_x: bool = False,
) -> Image.Image:
    """Apply subtle squash/stretch, tilt, flip, and bob anchored at the bottom center."""
    w, h = img.size
    work = ImageOps.mirror(img) if flip_x else img

    if angle != 0.0:
        work = work.rotate(angle, resample=Image.NEAREST, expand=False)

    if sx != 1.0 or sy != 1.0:
        nw = max(1, int(round(w * sx)))
        nh = max(1, int(round(h * sy)))
        work = work.resize((nw, nh), Image.NEAREST)

    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = (w - work.width) // 2 + dx
    py = (h - work.height) - 2 + dy
    canvas.paste(work, (px, py), work)
    return canvas


def _add_badge(img: Image.Image, text: str, bg: str, fg: str = "#ffffff", pos=(122, 20)) -> Image.Image:
    out = img.copy()
    draw = ImageDraw.Draw(out)
    x, y = pos
    draw.ellipse((x - 13, y - 13, x + 13, y + 13), fill=bg, outline="#2e2422", width=2)
    draw.text((x - 3, y - 7), text, fill=fg)
    return out


def _add_sparkles(img: Image.Image, positions) -> Image.Image:
    out = img.copy()
    draw = ImageDraw.Draw(out)
    for (x, y, color) in positions:
        draw.line((x - 5, y, x + 5, y), fill=color, width=2)
        draw.line((x, y - 5, x, y + 5), fill=color, width=2)
        draw.rectangle((x - 1, y - 1, x + 1, y + 1), fill="#fffef0")
    return out


def build_sprites(skin: str = "panda"):
    """Return dict: mood -> list of RGBA PIL Images (160x160) for given skin."""
    idle = _load_pose("idle", skin)
    coding = _load_pose("coding", skin)
    happy = _load_pose("happy", skin)
    eating = _load_pose("eating", skin)
    thinking = _load_pose("thinking", skin)
    sleepy = _load_pose("sleepy", skin)

    return {
        "idle": [
            _transform_frame(idle, dy=0, sx=1.0, sy=1.0),
            _transform_frame(idle, dy=-2, sx=0.99, sy=1.015),
            _transform_frame(idle, dy=-3, sx=0.985, sy=1.02),
            _transform_frame(idle, dy=-1, sx=1.0, sy=1.0),
            _transform_frame(idle, dy=0, sx=1.015, sy=0.985),
        ],
        "coding": [
            _transform_frame(coding, dy=0, angle=0.0),
            _transform_frame(coding, dy=-2, angle=-1.2),
            _transform_frame(coding, dy=0, angle=0.0),
            _transform_frame(coding, dy=-2, angle=1.2),
        ],
        "happy": [
            _transform_frame(happy, dy=0, sx=1.03, sy=0.97),
            _transform_frame(happy, dy=-7, sx=0.97, sy=1.04, angle=-2.5),
            _transform_frame(happy, dy=-10, sx=0.98, sy=1.02, angle=0.0),
            _transform_frame(happy, dy=-6, sx=0.97, sy=1.04, angle=2.5),
        ],
        "celebrate": [
            _add_sparkles(
                _transform_frame(happy, dy=-4, sx=1.0, sy=1.02, angle=-3.0),
                [(26, 28, "#ffd452"), (134, 34, "#ff87ab")],
            ),
            _add_sparkles(
                _transform_frame(happy, dy=-11, sx=0.97, sy=1.04, angle=3.0),
                [(30, 18, "#6ee7b7"), (128, 22, "#ffd452")],
            ),
        ],
        "eating": [
            _transform_frame(eating, dy=0, angle=0.0),
            _transform_frame(eating, dy=-2, sx=1.02, sy=0.98, angle=-2.0),
            _transform_frame(eating, dy=0, sx=1.0, sy=1.0, angle=0.0),
            _transform_frame(eating, dy=-2, sx=1.02, sy=0.98, angle=2.0),
        ],
        "thinking": [
            _transform_frame(thinking, dy=0, angle=0.0),
            _transform_frame(thinking, dy=-2, angle=-1.5),
            _transform_frame(thinking, dy=-3, angle=0.0),
            _transform_frame(thinking, dy=-1, angle=1.0),
        ],
        "wave": [
            _transform_frame(happy, dy=-2, angle=-5.0),
            _transform_frame(happy, dy=-5, angle=5.0),
            _transform_frame(happy, dy=-2, angle=-4.0),
            _transform_frame(happy, dy=-4, angle=4.0),
        ],
        "walk_right": [
            _transform_frame(idle, dy=0, angle=-4.0),
            _transform_frame(idle, dy=-4, angle=0.0),
            _transform_frame(idle, dy=0, angle=4.0),
            _transform_frame(idle, dy=-3, angle=0.0),
        ],
        "walk_left": [
            _transform_frame(idle, dy=0, angle=4.0, flip_x=True),
            _transform_frame(idle, dy=-4, angle=0.0, flip_x=True),
            _transform_frame(idle, dy=0, angle=-4.0, flip_x=True),
            _transform_frame(idle, dy=-3, angle=0.0, flip_x=True),
        ],
        "sleepy": [
            _transform_frame(sleepy, dy=0, sx=1.0, sy=1.0),
            _transform_frame(sleepy, dy=1, sx=1.02, sy=0.97),
            _transform_frame(sleepy, dy=1, sx=1.025, sy=0.96),
            _transform_frame(sleepy, dy=0, sx=1.0, sy=1.0),
        ],
        "alert": [
            _add_badge(_transform_frame(thinking, dy=-6, angle=-2.0), "!", "#ff5b77"),
            _add_badge(_transform_frame(thinking, dy=-2, angle=2.0), "!", "#ff5b77"),
        ],
    }


def flatten_for_tk(rgba_img: Image.Image, scale: float = 1.0) -> Image.Image:
    """Scale sprite and replace transparent pixels with chroma key (no halo)."""
    if scale != 1.0:
        nw = max(1, int(round(rgba_img.width * scale)))
        nh = max(1, int(round(rgba_img.height * scale)))
        scaled = rgba_img.resize((nw, nh), Image.NEAREST)
    else:
        scaled = rgba_img

    bg = Image.new("RGB", scaled.size, TRANSPARENT_RGBA[:3])
    bg.paste(scaled, mask=scaled.split()[3])
    return bg
