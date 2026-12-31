#!/usr/bin/env python3
"""The whole set on dark and light ground, as it is and three times enlarged: docs/ios-port/screenshots/stat-icons/set.png. Shows the files the game uses."""
import re

from PIL import Image, ImageDraw, ImageFont

from build import ROOT

ART = ROOT / "android/Images.StatArtIcons"
OUT = ROOT / "docs/ios-port/screenshots/stat-icons"
ORDER = ["Gold", "Science", "Culture", "Faith", "Food", "Production", "Population", "Specialist", "Happiness", "Content", "Malcontent", "VeryUnhappy", "GoldenAge", "Acquire",
         "CityConnection", "Resistance", "Warning", "Strength", "RangedStrength", "Range", "InterceptRange", "Movement", "ReligiousStrength"]
TEXT = ["Turn", "Death", "Automate", "Great Artist", "Great Engineer", "Great General", "Great Merchant", "Great Scientist"]


def main():
    font = ImageFont.truetype(str(ROOT / "android/assets/ThemeFonts/UncivChartText.ttf"), 17)
    w, h, columns = 236, 300, 8
    items = [(n, "StatArt") for n in ORDER] + [(n, "TextArt") for n in TEXT]
    rows = -(-len(items) // columns)
    for ground, ink, name in (((26, 48, 52), (247, 240, 222), "dark"), ((228, 208, 163), (43, 32, 19), "light")):
        sheet = Image.new("RGB", (w * columns, h * rows), ground)
        draw = ImageDraw.Draw(sheet)
        for i, (icon, folder) in enumerate(items):
            x, y = i % columns * w + 8, i // columns * h + 6
            load = lambda suffix: Image.open(ART / folder / f"{icon}{suffix}.png").convert("RGBA")
            large = load("") if folder == "StatArt" else load("")
            sizes = [load(" 72"), load(" 44")] if folder == "StatArt" else [large.resize((37, 37), Image.LANCZOS)]
            sheet.paste(large, (x, y), large)
            down = y
            for s in sizes:
                sheet.paste(s, (x + 150, down), s)
                down += s.height + 6
            # The smallest, as with a magnifying glass
            s = sizes[-1]
            glass = s.resize((s.width * 3, s.height * 3), Image.NEAREST)
            sheet.paste(glass, (x, y + 146), glass)
            draw.text((x + 134, y + 236), re.sub("(?<=[a-z])(?=[A-Z])", "\n", icon.replace(" ", "\n")), font=font, fill=ink, spacing=0)
        sheet.save(OUT / f"set-{name}.png", optimize=True)


if __name__ == "__main__":
    main()
