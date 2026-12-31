#!/usr/bin/env python3
"""
The three directions that were compared for four of the icons, on one sheet: docs/ios-port/screenshots/stat-icons/directions.png

    A objects (chosen)   small things of brass, glass and enamel, each with an outline of its own: icons.py
    B medallions         the same things as gilded relief on a disc of enamel, so all have one outline
    C pictograms         drawn, not modelled: the way of the resource markers on the 3D map (tools/markers3d)
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "markers3d")]
from build import ROOT, WORK, RENDER, cut, finish, render_all

FOUR = ["Gold", "Science", "Culture", "Happiness"]
OUT = ROOT / "docs/ios-port/screenshots/stat-icons/directions.png"


def medallions():
    import kit
    from icons import ICONS
    for name, enamel, deep in zip(FOUR, ("#e8b21c", "#2a7de8", "#9a4be0", "#38b070"), ("#a06a08", "#0c3a9c", "#5a1ea0", "#0f6a44")):
        for size in ("large", "small"):
            kit.everything_of = None
            kit.reset(RENDER, threads=4)
            with kit.at(rx=90):
                kit.lathe([(0, 0), (0.98, 0), (1.0, 0.03), (1.0, 0.13), (0.96, 0.17), (0.86, 0.17), (0.82, 0.10), (0, 0.10)], kit.gold())
                kit.lathe([(0, 0.10), (0.83, 0.10), (0.70, 0.115), (0, 0.12)], kit.mat(enamel, 0.1, 0.3, 0.9, dark=deep))
            kit.everything_of = ("#ffe9b0", 0.6, 0.3, 0.3, 0.08, 0.0, 1.0, None)
            with kit.at(0, -0.45, 0, scale=0.62):
                ICONS[name]["draw"](size == "small")
            kit.everything_of = None
            kit.render(WORK / f"B {name}-{size}.png")


def pictograms():
    from pictograms import Art, INK, YIELDS, line
    def face(a):
        eye = f'<path d="M22 44 C26 32 40 32 44 44 C38 39 28 39 22 44Z" fill="{INK}"/>'
        return (a.path("M50 94 C32 92 18 74 12 52 C8 32 10 18 15 12 C28 5 72 5 85 12 C90 18 92 32 88 52 C82 74 68 92 50 94Z", "#ffe27a", "#d9861c")
                + eye + f'<g transform="translate(100 0) scale(-1 1)">{eye}</g>' + line("M50 36 L45 56 L54 57", "#8a4f12", 3)
                + a.path("M26 62 C36 67 64 67 74 62 C70 80 60 86 50 86 C40 86 30 80 26 62Z", "#5a1f12", None, 2.6))
    pictures = []
    for name in FOUR:
        a = Art(name[:2])
        body = face(a) if name == "Happiness" else YIELDS[name](a)
        pictures.append((f"C {name}", f'<svg xmlns="http://www.w3.org/2000/svg" width="{RENDER}" height="{RENDER}" viewBox="0 0 100 100"><defs>{"".join(a.defs)}</defs>{body}</svg>'))
    script = """const {chromium}=require('playwright'),fs=require('fs');(async()=>{const b=await chromium.launch(),p=await b.newPage({viewport:{width:700,height:700}});
for(const [n,s] of JSON.parse(fs.readFileSync(process.argv[2]))){await p.setContent('<style>body{margin:0}svg{display:block}</style>'+s);
for(const k of ['large','small'])await (await p.$('svg')).screenshot({path:process.argv[3]+'/'+n+'-'+k+'.png',omitBackground:true})}await b.close()})()"""
    with tempfile.TemporaryDirectory() as work:
        (Path(work) / "l.json").write_text(json.dumps(pictures))
        (Path(work) / "d.js").write_text(script)
        modules = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
        subprocess.run(["node", f"{work}/d.js", f"{work}/l.json", str(WORK)], check=True, env={**os.environ, "NODE_PATH": modules})


def main():
    render_all(FOUR, True)
    if "--reuse" not in sys.argv:
        medallions()
        pictograms()
    font = lambda s: ImageFont.truetype(str(ROOT / "android/assets/ThemeFonts/UncivChartDisplay.ttf"), s)
    old = ROOT / "android/Images.Icons/StatIcons"
    rows = [("Before", None), ("A  Objects (chosen)", ""), ("B  Medallions", "B "), ("C  Pictograms", "C ")]
    w, h = 4 * 330, 230
    sheet = Image.new("RGB", (w, h * 4 + 10), (20, 38, 42))
    draw = ImageDraw.Draw(sheet)
    for r, (title, prefix) in enumerate(rows):
        draw.text((16, r * h + 8), title + ("   64 px as in the top bar of the phone, 37 px as in text, and enlarged" if r == 0 else ""), font=font(24), fill=(241, 219, 164))
        for c, name in enumerate(FOUR):
            x = c * 330 + 16
            for side, small in ((180, False), (64, True), (37, True)):
                if prefix is None:
                    p = Image.open(old / f"{name}.png").convert("RGBA").resize((side, side), Image.LANCZOS)
                else:
                    p = finish(cut(WORK / f"{prefix}{name}-{'small' if small else 'large'}.png"), side)
                sheet.paste(p, (x, r * h + 42 + (180 - side) // 2), p)
                x += side + 8
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(OUT)


if __name__ == "__main__":
    main()
