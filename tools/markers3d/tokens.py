#!/usr/bin/env python3
"""
Draws the markers that stand on the 3D map beside resources: original art, see pictograms.py for the pictures on them.

    tools/markers3d/tokens.py                 writes android/Images.MapMarkers/MapMarkers/*.png
    tools/markers3d/tokens.py --design B DIR  another of the designs that were tried, to a folder of your choice

Needs node with playwright, which turns SVG into PNG. The game packs the pictures into an atlas by itself.
"""
import argparse, json, os, subprocess, sys, tempfile
from math import cos, sin, pi
from pathlib import Path
from pictograms import Art, INK, RESOURCES, YIELDS, fallback, pillaged, line, dot, placed

ROOT = Path(__file__).resolve().parents[2]
WIDTH, HEIGHT = 128, 160
SCALE = 0.84  # so that all of them fit into 1024 x 1024 pixels
X, Y = 64, 62  # the middle of a token

# Face, rim and what glows around the picture, by kind. The rim's shape says it too, for those who do not see colours well.
KINDS = {
    "Bonus": dict(face=("#fff4d6", "#e2c48c"), rim=("#c98d50", "#7c4b22"), inner="#7a4d24", glow="#fff8e2"),
    "Luxury": dict(face=("#5fb3b8", "#22606b"), rim=("#fff0b4", "#d3922c"), inner="#6d4710", glow="#d3f5ee"),
    "Strategic": dict(face=("#b4c0cb", "#63707d"), rim=("#ffffff", "#8c98a4"), inner="#38424d", glow="#f4f9fc"),
    "Alarm": dict(face=("#8a3f30", "#44190f"), rim=("#ff9a66", "#b8381c"), inner="#4a120a", glow="#ffb48a"),
}


def outline(kind, r):
    """Bonus: a disc. Luxury: a flower with eight petals. Strategic: a hexagon. Alarm: a square on its corner."""
    if kind == "Bonus":
        return f"M{X-r} {Y} A{r} {r} 0 1 1 {X+r} {Y} A{r} {r} 0 1 1 {X-r} {Y}Z"
    if kind == "Luxury":
        n, inner = 8, r * 0.90
        points = [(X + inner * cos(2 * pi * (i + .5) / n), Y + inner * sin(2 * pi * (i + .5) / n)) for i in range(n)]
        petal = 2 * inner * sin(pi / n) * 0.60
        return f"M{points[-1][0]:.1f} {points[-1][1]:.1f} " + " ".join(f"A{petal:.1f} {petal:.1f} 0 0 1 {x:.1f} {y:.1f}" for x, y in points) + "Z"
    n, start, r = (6, 0, r * 1.06) if kind == "Strategic" else (4, 0, r * 1.12)
    points = [(X + r * cos(2 * pi * i / n + start), Y + r * sin(2 * pi * i / n + start)) for i in range(n)]
    # Blunt corners
    d = ""
    for i, (x, y) in enumerate(points):
        (ax, ay), (bx, by) = points[i - 1], points[(i + 1) % n]
        s = 0.14
        d += f"{'M' if i == 0 else 'L'}{x+(ax-x)*s:.1f} {y+(ay-y)*s:.1f} Q{x:.1f} {y:.1f} {x+(bx-x)*s:.1f} {y+(by-y)*s:.1f} "
    return d + "Z"


def rivets(kind, r):
    n, start = {"Bonus": (0, 0), "Luxury": (8, pi / 8), "Strategic": (6, 0), "Alarm": (4, 0)}[kind]
    r *= 0.90 if kind == "Luxury" else 0.945
    return "".join(dot(round(X + r * cos(2 * pi * i / n + start), 1), round(Y + r * sin(2 * pi * i / n + start), 1), 2.6, "#fff6dc" if kind == "Luxury" else "#2a323a", 0.9) for i in range(n))


def seal(a, kind, r=57):
    k = KINDS[kind]
    grain = ""
    if kind == "Bonus":
        grain = "".join(line(f"M{X-40} {Y+y} C{X-14} {Y+y-5} {X+12} {Y+y+5} {X+40} {Y+y}", "#a9824a", 1.6, 0.35) for y in (-22, -4, 15, 30))
    glow = f'<radialGradient id="{a.prefix}glow"><stop offset="0" stop-color="{k["glow"]}" stop-opacity="0.75"/><stop offset="1" stop-color="{k["glow"]}" stop-opacity="0"/></radialGradient>'
    a.defs.append(glow)
    return (a.path(outline(kind, r), *k["rim"], width=2.6) + f'<path d="{outline(kind, r * 0.955)}" fill="none" stroke="#fff" stroke-opacity="0.45" stroke-width="1.8"/>'
            + a.path(outline(kind, r * 0.87), *k["face"], width=2.2, ink=k["inner"]) + grain
            + f'<circle cx="{X}" cy="{Y}" r="{r*0.74}" fill="url(#{a.prefix}glow)"/>' + rivets(kind, r))


def standing(a, kind, picture):
    """A: a seal on a slim post"""
    post = a.path(f"M{X-3.6} {Y+48} L{X+3.6} {Y+48} L{X+2.6} 150 L{X-2.6} 150Z", "#c79a58", "#5a3517", 2.4)
    foot = a.path(f"M{X-10} 151 C{X-8} 143 {X+8} 143 {X+10} 151Z", "#8a6a44", "#4a321c", 2.4)
    return shadow(X + 9, 151, 25, 6.5) + post + foot + seal(a, kind) + placed(picture, X, Y, 0.86)


def inlay(a, kind, picture):
    """B: a disc let into the ground"""
    return f'<path d="{outline(kind, 58)}" transform="translate(2 4)" fill="#000" opacity="0.35"/>' + seal(a, kind) + placed(picture, X, Y, 0.86)


def tag(a, kind, picture):
    """C: a surveyor's flag of cloth or parchment on a pole"""
    k = KINDS[kind]
    pole = a.path("M15 8 L22 8 L21 152 L16 152Z", "#c79a58", "#5a3517", 2.6) + a.ball(18.5, 8, 6, "#ffe39a", "#a8711c")
    ends = {"Bonus": "L122 106", "Luxury": "L106 61 L122 106", "Strategic": "L122 61 L104 106", "Alarm": "L106 61 L122 106"}[kind]
    cloth = a.path(f"M21 16 C54 10 86 24 122 16 {ends} C86 114 54 100 21 106Z", *k["face"], width=3.6)
    hem = f'<path d="M24 25 C54 19 86 33 114 26 M24 97 C54 91 86 105 112 98" fill="none" stroke="{k["rim"][0]}" stroke-width="4"/>'
    return shadow(30, 152, 22, 6) + cloth + hem + placed(picture, 66, 61, 0.76) + pole


def shadow(x, y, rx, ry):
    return "".join(f'<ellipse cx="{x}" cy="{y}" rx="{rx*s}" ry="{ry*s}" fill="#0b0f16" opacity="0.13"/>' for s in (1, 0.8, 0.6, 0.4))


def connected(a):
    """In the corner of a token: this one is being used"""
    star = " ".join(f"{'M' if i == 0 else 'L'}{64 + r * sin(pi * i / 5):.1f} {64 - r * cos(pi * i / 5):.1f}" for i in range(10) for r in [48 if i % 2 == 0 else 22]) + "Z"
    return a.path(star, "#fff0b0", "#d98e18", 7)


def amount(a, n):
    return a.ball(64, 64, 52, "#2f4a50", "#0f2126", width=7) + f'<circle cx="64" cy="64" r="46" fill="none" stroke="#e6c473" stroke-width="5"/>' + \
        f'<text x="64" y="{64+25}" text-anchor="middle" font-family="DejaVu Sans" font-weight="bold" font-size="{70 if n < 10 else 56}" fill="#fff6dc">{n}</text>'


def svg(a, body, width, height, scale):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width*scale:.0f}" height="{height*scale:.0f}" viewBox="0 0 {width} {height}"><defs>{"".join(a.defs)}</defs>{body}</svg>'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--design", choices="ABC", default="A")
    parser.add_argument("folder", nargs="?", default=str(ROOT / "android/Images.MapMarkers/MapMarkers"))
    options = parser.parse_args()
    body = {"A": standing, "B": inlay, "C": tag}[options.design]
    folder = Path(options.folder)
    folder.mkdir(parents=True, exist_ok=True)
    size = (WIDTH, HEIGHT) if options.design != "B" else (WIDTH, 128)
    pictures = []

    def add(name, draw):
        a = Art(f"n{len(pictures)}_")
        inside, width, height, scale = draw(a)
        pictures.append((name, svg(a, inside, width, height, scale)))

    for kind, resources in RESOURCES.items():
        for name, picture in resources.items():
            add(name, lambda a: (body(a, kind, picture(a)), *size, SCALE))
        # For those a mod adds: with the sack, or without anything for the mod's own picture
        add(f"Any {kind}", lambda a: (body(a, kind, fallback(a)), *size, SCALE))
        add(f"Blank {kind}", lambda a: (body(a, kind, ""), *size, SCALE))
    add("Pillaged", lambda a: (body(a, "Alarm", pillaged(a)), *size, SCALE))
    add("Connected", lambda a: (connected(a), 128, 128, 0.4))
    for n in range(1, 21):
        add(f"Amount {n}", lambda a: (amount(a, n), 128, 128, 0.4))

    for name, picture in YIELDS.items():
        halo = '<circle cx="54" cy="56" r="50" fill="#0b0f16" opacity="0.13"/><circle cx="54" cy="56" r="43" fill="#0b0f16" opacity="0.18"/>'
        add(f"Yield {name}", lambda a: (halo + placed(picture(a), 54, 54, 0.98), 108, 108, 0.5))

    # For amounts of any size, put together from digits. Outlined, so that they need nothing behind them.
    for digit in "0123456789":
        text = f'<text x="30" y="64" text-anchor="middle" font-family="DejaVu Sans" font-weight="bold" font-size="62" stroke-linejoin="round" paint-order="stroke"'
        shadow_of = "".join(f'{text} fill="none" stroke="#0b0f16" stroke-opacity="0.10" stroke-width="{w}">{digit}</text>' for w in (24, 20, 16))
        add(f"Digit {digit}", lambda a: (shadow_of + f'{text} fill="#fff8e4" stroke="{INK}" stroke-width="12">{digit}</text>', 60, 84, 0.6))

    with tempfile.TemporaryDirectory() as work:
        (Path(work) / "list.json").write_text(json.dumps(pictures))
        script = """
const {chromium} = require('playwright'), fs = require('fs');
(async () => {
  const browser = await chromium.launch(), page = await browser.newPage({viewport: {width: 256, height: 256}});
  for (const [name, svg] of JSON.parse(fs.readFileSync(process.argv[2]))) {
    await page.setContent('<style>body{margin:0}svg{display:block}</style>' + svg);
    await (await page.$('svg')).screenshot({path: process.argv[3] + '/' + name + '.png', omitBackground: true});
  }
  await browser.close();
})();"""
        (Path(work) / "draw.js").write_text(script)
        modules = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
        subprocess.run(["node", f"{work}/draw.js", f"{work}/list.json", str(folder)], check=True, env={**os.environ, "NODE_PATH": modules})
    print(f"{len(pictures)} markers in {folder}")


if __name__ == "__main__":
    sys.exit(main())
