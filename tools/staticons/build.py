#!/usr/bin/env python3
"""
Renders the stat icons and finishes them for the sizes the game draws them in.

    pip install bpy pillow numpy scipy
    tools/staticons/build.py                       all of them, into android/Images.StatArtIcons and Images.MapMarkers
    tools/staticons/build.py --only Gold,Science   some
    tools/staticons/build.py --only Gold --preview out.png    a sheet instead: true size, 3x, on dark, paper and grass

What each is made of is in icons.py. Renders are kept in build/staticons; --reuse only finishes them again.
"""
import argparse
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import distance_transform_edt, gaussian_filter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT / "build/staticons"
RENDER = 640
OUTLINE = (13, 17, 19)


def linear(a):
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def display(a):
    a = np.clip(a, 0, 1)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)


def cut(path):
    """The object alone, in premultiplied linear light, in a square around it"""
    a = np.asarray(Image.open(path).convert("RGBA")).astype(np.float32) / 255
    alpha = a[..., 3]
    ys, xs = np.where(alpha > 0.06)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    side = max(y1 - y0, x1 - x0)
    square = np.zeros((side, side, 4), np.float32)
    dy, dx = (side - (y1 - y0)) // 2, (side - (x1 - x0)) // 2
    part = a[y0:y1, x0:x1]
    square[dy:dy + y1 - y0, dx:dx + x1 - x0, :3] = linear(part[..., :3]) * part[..., 3:]
    square[dy:dy + y1 - y0, dx:dx + x1 - x0, 3] = part[..., 3]
    return square


def resize(a, size):
    return np.stack([np.asarray(Image.fromarray(a[..., c]).resize((size, size), Image.LANCZOS)) for c in range(4)], -1)


def finish(square, size, fit=1.0, line=1.0, seen=None):
    """
    One picture of [size] pixels. Worked out at four times that, so that the outline is as thick in every size as the eye wants it there:
    a dark edge close to the object, a soft shadow below, and light brought back that scaling down has mixed away.
    @param seen the size it is looked at, for pictures that are stored larger, as those in text are
    """
    big = size * 4
    seen = seen or size
    k = 4 * size / seen  # a pixel as the player sees it
    edge = (0.9 + seen * 0.0085) * line * k
    room = edge + k * (0.7 + seen * 0.008)
    inner = int(round((big - 2 * room) * fit))
    body = np.zeros((big, big, 4), np.float32)
    at = (big - inner) // 2
    up = max(0, at - int(k * (0.3 + seen * 0.008)))  # room for the shadow
    body[up:up + inner, at:at + inner] = np.clip(resize(square, inner), 0, 1)
    alpha = body[..., 3]
    color = body[..., :3] / np.maximum(alpha, 1e-4)[..., None]
    shown = display(color)
    # Local contrast, more where little is left of the detail
    blurred = gaussian_filter(shown * alpha[..., None], (k * 1.1, k * 1.1, 0)) / np.maximum(gaussian_filter(alpha, k * 1.1), 1e-3)[..., None]
    shown = shown + (shown - blurred) * (0.75 if seen < 100 else 0.45)
    grey = shown.mean(-1, keepdims=True)
    shown = grey + (shown - grey) * 1.10
    shown = np.clip((shown - 0.5) * 1.10 + 0.52, 0, 1)
    away = distance_transform_edt(alpha < 0.5)
    outline = np.clip((edge - away) / k + 0.5, 0, 1) * 0.92
    drop = gaussian_filter(np.roll(np.clip((edge * 0.7 - away) / k + 0.5, 0, 1), int(k * (0.5 + seen * 0.012)), 0), k * (0.5 + seen * 0.010)) * 0.45
    out = np.zeros((big, big, 4), np.float32)
    under = outline + drop * (1 - outline)
    out[..., 3] = alpha + under * (1 - alpha)
    out[..., :3] = shown * alpha[..., None] + (np.array(OUTLINE) / 255) * (under * (1 - alpha))[..., None]
    small = out.reshape(size, 4, size, 4, 4).mean((1, 3))
    rgb = small[..., :3] / np.maximum(small[..., 3:], 1e-4)
    # Colour also where nothing is seen, or the edge turns dark or light when the picture is scaled
    rgb = np.where(small[..., 3:] < 0.004, np.array(OUTLINE) / 255, rgb)
    return Image.fromarray((np.clip(np.concatenate([rgb, small[..., 3:]], -1), 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")


def render_all(names, reuse):
    WORK.mkdir(parents=True, exist_ok=True)
    jobs = [(n, s) for n in names for s in ("large", "small") if not (reuse and (WORK / f"{n}-{s}.png").exists())]
    # Side by side, one thread each: much of the time goes into setting up a scene
    groups = [jobs[i::4] for i in range(4)]
    running = [subprocess.Popen([sys.executable, __file__, "--render", ";".join(f"{n}:{s}" for n, s in g)], stdout=subprocess.DEVNULL) for g in groups if g]
    if any(p.wait() for p in running):
        sys.exit("Rendering failed")


def render_here(jobs):
    sys.path.insert(0, str(HERE))
    import kit
    from signs import ICONS
    for job in jobs.split(";"):
        name, size = job.split(":")
        kit.reset(RENDER, threads=1)
        ICONS[name]["draw"](size == "small")
        kit.render(WORK / f"{name}-{size}.png")


def sheet(names, out, meta):
    grounds = [(26, 48, 52), (228, 208, 163), (110, 140, 70)]
    w = 40 + 40 + 72 + 88 + 200
    picture = Image.new("RGB", (w * len(grounds), 210 * len(names)), (0, 0, 0))
    for row, name in enumerate(names):
        large, small = (cut(WORK / f"{name}-{s}.png") for s in ("large", "small"))
        m = meta[name]
        parts = [finish(small, s, m["fit"], m["outline"]) for s in (26, 37, 64)] + [finish(small, 80, m["fit"], m["outline"]), finish(large, 190, m["fit"], m["outline"])]
        for column, ground in enumerate(grounds):
            tile = Image.new("RGBA", (w, 210), (*ground, 255))
            x = 6
            for p in parts:
                tile.alpha_composite(p, (x, (210 - p.height) // 2))
                x += p.width + 6
            picture.paste(tile.convert("RGB"), (column * w, row * 210))
    picture.save(out)


# The sizes on a phone with three pixels per point: 20 units of the interface are 40 pixels, the top bar's 36 are 72, and few pictures are larger
SIZES = {"": ("large", 144), " 72": ("small", 72), " 44": ("small", 44)}
KINDS = {
    "stat": ("StatArtIcons/StatArt", SIZES),
    # On buttons and in lists only
    "action": ("SignArtIcons/SignArt", {"": ("small", 72), " 44": ("small", 44)}),
    # Also large on the cards that tell what happened
    "sign": ("SignArtIcons/SignArt", SIZES),
    # Also characters in text, and the encyclopedia's pictures
    "land": ("SignArtIcons/SignArt", {"": ("large", 88), " 44": ("small", 44)}),
}
YIELDS = ["Gold", "Science", "Culture", "Happiness", "Food", "Production", "Faith"]
# In text only
TEXT = ["Automate", "Death", "Turn", "Great Artist", "Great Engineer", "Great General", "Great Merchant", "Great Scientist"]
ALSO_TEXT = YIELDS + ["Strength", "RangedStrength", "Range", "Movement"]


def write(names, meta):
    art, markers = ROOT / "android/Images.StatArtIcons", ROOT / "android/Images.MapMarkers/MapMarkers"
    for folder in ("StatArt", "TextArt"):
        (art / folder).mkdir(parents=True, exist_ok=True)
    for name in names:
        squares = {s: cut(WORK / f"{name}-{s}.png") for s in ("large", "small")}
        fit, line = meta[name]["fit"], meta[name]["outline"]
        if name not in TEXT:
            folder, sizes = KINDS[meta[name]["kind"]]
            (ROOT / f"android/Images.{folder}").mkdir(parents=True, exist_ok=True)
            for suffix, (detail, size) in sizes.items():
                finish(squares[detail], size, fit, line).save(ROOT / f"android/Images.{folder}/{name}{suffix}.png", optimize=True)
        if name in TEXT + ALSO_TEXT:
            # Characters are kept at 100 pixels a line and mostly read at 36
            finish(squares["small"], 92, fit, line, seen=38).save(art / f"TextArt/{name}.png", optimize=True)
        if name in YIELDS:
            finish(squares["small"], 64, fit, line, seen=52).save(markers / f"Art Yield {name}.png", optimize=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", default="")
    parser.add_argument("--preview")
    parser.add_argument("--reuse", action="store_true")
    parser.add_argument("--render")
    options = parser.parse_args()
    if options.render:
        return render_here(options.render)
    sys.path.insert(0, str(HERE))
    from signs import ICONS
    names = options.only.split(",") if options.only else list(ICONS)
    render_all(names, options.reuse)
    if options.preview:
        sheet(names, options.preview, ICONS)
    else:
        write(names, ICONS)


if __name__ == "__main__":
    main()
