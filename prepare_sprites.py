"""Slice panda_sprite_sheet into clean transparent PNG sprites with zero cyan halo."""

import os
from collections import deque
from PIL import Image, ImageDraw

SRC = r"C:\Users\minhan\.gemini\antigravity\brain\3d5bc406-74a3-417c-99b4-25d291dd991d\panda_sprite_sheet_1798016144893.jpg"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(BASE_DIR, "sprites_hq")

POSE_NAMES = [
    ["idle", "coding", "happy"],
    ["eating", "thinking", "sleepy"],
]


def color_dist(c1, c2):
    return ((c1[0] - c2[0]) ** 2 + (c1[1] - c2[1]) ** 2 + (c1[2] - c2[2]) ** 2) ** 0.5


def is_bg_cyan(rgb, bg_rgb, threshold=82):
    r, g, b = rgb
    if color_dist(rgb, bg_rgb) <= threshold:
        return True
    # Also catch JPEG-compressed cyan fringe around dark outlines/white fur
    if b > r + 55 and b > g + 25 and b >= 120:
        return True
    return False


def remove_bg_floodfill(cell_rgb: Image.Image, bg_rgb) -> Image.Image:
    w, h = cell_rgb.size
    rgba = cell_rgb.convert("RGBA")
    px = rgba.load()

    visited = [[False] * w for _ in range(h)]
    q = deque()

    # Seed from all 4 border edges
    for x in range(w):
        for y in (0, h - 1):
            if not visited[y][x] and is_bg_cyan(px[x, y][:3], bg_rgb, threshold=92):
                visited[y][x] = True
                q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if not visited[y][x] and is_bg_cyan(px[x, y][:3], bg_rgb, threshold=92):
                visited[y][x] = True
                q.append((x, y))

    while q:
        x, y = q.popleft()
        px[x, y] = (0, 0, 0, 0)
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= nx < w and 0 <= ny < h and not visited[ny][nx]:
                if is_bg_cyan(px[nx, ny][:3], bg_rgb, threshold=82):
                    visited[ny][nx] = True
                    q.append((nx, ny))

    # Also remove enclosed cyan pockets (e.g. between arm and bamboo stalk / thinking bubble)
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            if color_dist((r, g, b), bg_rgb) <= 68:
                px[x, y] = (0, 0, 0, 0)

    # Despill/clean 1px cyan fringe touching any transparent pixel
    for _ in range(2):
        to_clear = []
        to_despill = []
        for y in range(1, h - 1):
            for x in range(1, w - 1):
                r, g, b, a = px[x, y]
                if a == 0:
                    continue
                touches_bg = (
                    px[x - 1, y][3] == 0
                    or px[x + 1, y][3] == 0
                    or px[x, y - 1][3] == 0
                    or px[x, y + 1][3] == 0
                )
                if not touches_bg:
                    continue
                # Strongly cyan-tinted border pixel -> drop it
                if b > r + 42 and b > g + 15:
                    to_clear.append((x, y))
                # Mild blue spill on outline -> pull blue down to neutralize halo
                elif b > r + 18 and b > g + 8:
                    nb = min(b, max(r, g) + 6)
                    to_despill.append((x, y, (r, g, nb, 255)))
        for x, y in to_clear:
            px[x, y] = (0, 0, 0, 0)
        for x, y, val in to_despill:
            px[x, y] = val

    return rgba


def trim_and_center(rgba: Image.Image, target_size=160, bottom_pad=8) -> Image.Image:
    bbox = rgba.getbbox()
    if not bbox:
        return rgba
    cropped = rgba.crop(bbox)
    cw, ch = cropped.size

    # Scale to fit nicely while keeping crisp pixels
    max_dim = target_size - 16
    ratio = min(max_dim / cw, max_dim / ch)
    nw = max(1, int(round(cw * ratio)))
    nh = max(1, int(round(ch * ratio)))
    resized = cropped.resize((nw, nh), Image.LANCZOS)

    # Re-binarize alpha cleanly for crisp 1-bit tk chroma-key transparency
    r_px = resized.load()
    for y in range(nh):
        for x in range(nw):
            r, g, b, a = r_px[x, y]
            if a < 140:
                r_px[x, y] = (0, 0, 0, 0)
            else:
                # Neutralize any faint blue edge fringe after resize
                if b > r + 24 and b > g + 12:
                    b = max(r, g)
                r_px[x, y] = (r, g, b, 255)

    canvas = Image.new("RGBA", (target_size, target_size), (0, 0, 0, 0))
    ox = (target_size - nw) // 2
    oy = target_size - nh - bottom_pad
    canvas.paste(resized, (ox, oy), resized)
    return canvas


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    sheet = Image.open(SRC).convert("RGB")
    sw, sh = sheet.size

    # Sample background cyan from corners
    corners = [
        sheet.getpixel((4, 4)),
        sheet.getpixel((sw - 5, 4)),
        sheet.getpixel((4, sh - 5)),
        sheet.getpixel((sw - 5, sh - 5)),
    ]
    bg_rgb = tuple(sum(c[i] for c in corners) // 4 for i in range(3))
    print(f"Sheet size: {sw}x{sh}, sampled bg_rgb: {bg_rgb}")

    cw = sw // 3
    ch = sh // 2

    # Preview on light gray (like user's desktop screenshot!)
    preview = Image.new("RGB", (3 * 180 + 20, 2 * 195 + 20), (240, 240, 242))
    draw = ImageDraw.Draw(preview)

    for r_idx, row in enumerate(POSE_NAMES):
        for c_idx, name in enumerate(row):
            x0 = c_idx * cw
            y0 = r_idx * ch
            x1 = sw if c_idx == 2 else (c_idx + 1) * cw
            y1 = sh if r_idx == 1 else (r_idx + 1) * ch

            cell = sheet.crop((x0, y0, x1, y1))
            clean = remove_bg_floodfill(cell, bg_rgb)
            final = trim_and_center(clean, target_size=160, bottom_pad=8)
            out_path = os.path.join(OUT_DIR, f"{name}.png")
            final.save(out_path)
            print(f"Saved {out_path}")

            px = 16 + c_idx * 180
            py = 12 + r_idx * 195
            preview.paste(final, (px, py), final)
            draw.text((px + 55, py + 164), name, fill=(50, 50, 55))

    prev_path = os.path.join(OUT_DIR, "_preview_light.png")
    preview.save(prev_path)
    print(f"Saved preview {prev_path}")


if __name__ == "__main__":
    main()
