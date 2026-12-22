#!/usr/bin/env python3
"""Builds the two theme fonts in android/assets/ThemeFonts from their OFL originals.

    pip install fonttools
    build_fonts.py <SourceSans3-Medium.ttf> <Alegreya-Bold.ttf>

The originals come from Google Fonts (npm: @expo-google-fonts/source-sans-3 and @expo-google-fonts/alegreya).
Changes, all allowed by the OFL (and the reason both are renamed; "Source" is a reserved name):
- Em size reduced, so letters are as large at a given font size as in the system fonts the layouts were made for.
- Line metrics set to common values, so both fonts share a baseline with each other and with inline icons.
- Alegreya: lining figures by default. Unciv draws single characters and cannot ask for font features.
- Hinting and layout tables dropped for the same reason.
"""
import os
import sys
from fontTools.ttLib import TTFont

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "android", "assets", "ThemeFonts")
ASCENT, DESCENT = 1.02, 0.31


def lining_figures(font):
    """Maps every character that has a lining alternative to that alternative"""
    gsub = font["GSUB"].table
    lookups = {i for f in gsub.FeatureList.FeatureRecord if f.FeatureTag == "lnum" for i in f.Feature.LookupListIndex}
    swap = {}
    for index in lookups:
        for table in gsub.LookupList.Lookup[index].SubTable:
            swap.update(getattr(getattr(table, "ExtSubTable", table), "mapping", {}))
    for table in font["cmap"].tables:
        for code, glyph in table.cmap.items():
            table.cmap[code] = swap.get(glyph, glyph)


def build(source, name, em, lining):
    font = TTFont(source)
    if lining:
        lining_figures(font)
    font["head"].unitsPerEm = em
    ascent, descent = round(ASCENT * em), round(DESCENT * em)
    hhea, os2 = font["hhea"], font["OS/2"]
    hhea.ascent, hhea.descent, hhea.lineGap = ascent, -descent, 0
    os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap = ascent, -descent, 0
    os2.usWinAscent, os2.usWinDescent = ascent, descent
    for tag in ("GSUB", "GPOS", "GDEF", "DSIG", "fpgm", "prep", "cvt ", "gasp", "STAT"):
        if tag in font:
            del font[tag]
    glyf = font["glyf"]
    for glyph in glyf.keys():
        glyf[glyph].expand(glyf)
        if hasattr(glyf[glyph], "program"):
            glyf[glyph].removeHinting()
    names = font["name"]
    postscript = name.replace(" ", "")
    for record in list(names.names):
        if record.nameID in (1, 4, 16):
            record.string = name
        elif record.nameID == 2:
            record.string = "Regular"
        elif record.nameID in (3, 6):
            record.string = postscript
        elif record.nameID in (7, 17, 21, 22, 25):  # trademark, typographic subfamily
            names.names.remove(record)
    os2.usWeightClass, os2.fsSelection, font["head"].macStyle = 400, 0x40, 0

    clipped = [chr(c) for c, g in font.getBestCmap().items() if c < 0x250 and getattr(glyf[g], "numberOfContours", 0)
               and (glyf[g].yMax > ascent or glyf[g].yMin < -descent)]
    path = os.path.join(OUT, postscript + ".ttf")
    font.save(path)
    print(f"{path}: {os.path.getsize(path) // 1024} KB, characters taller than a line: {''.join(clipped) or 'none'}")


os.makedirs(OUT, exist_ok=True)
build(sys.argv[1], "Unciv Chart Text", 920, lining=False)
build(sys.argv[2], "Unciv Chart Display", 890, lining=True)
