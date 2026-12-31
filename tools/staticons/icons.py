"""
The stat icons, as small objects of the time the game is about. Original work, nothing here follows another game's icons.

Each function builds one of them in front of the camera of kit.py. `small` leaves out what 24 points on a phone cannot show, and makes the rest bolder.
"""
from kit import *

ICONS = {}


def icon(name, fit=1.0, outline=1.0, kind="stat"):
    """
    @param fit size among the others, for shapes that look larger or smaller than they are
    @param kind where it is seen, which decides on its sizes, see KINDS in build.py
    """
    def register(draw):
        ICONS[name] = dict(draw=draw, fit=fit, outline=outline, kind=kind)
        return draw
    return register


# Gold: struck coins

def coin(r=0.5, t=0.13, teeth=44, material=None):
    """Lying flat"""
    material = material or gold()
    lathe([(0, 0), (r * .93, 0), (r, t * .22), (r, t * .78), (r * .95, t), (r * .84, t), (r * .79, t * .80), (0, t * .80)], material, 352, wave=(teeth, r * .035, r * .97), sharp=30)


def star_relief(r, material, y=0.0):
    """A star with five points and ridges, as on a struck coin"""
    points = star(5, r, r * .46)[0]
    vertices = [(0, y - r * .34, 0)] + [(px, y, pz) for px, pz in points]
    from kit import _mesh
    _mesh(vertices, [(0, 1 + i, 1 + (i + 1) % 10) for i in range(10)], material, smooth=False)


@icon("Gold")
def gold_coins(small):
    deep = mat("#ffbf2e", 0.9, 0.30, glow=0.06)
    bright = mat("#ffd047", 0.9, 0.26, glow=0.10)
    if small:
        # Three thick coins with a dark gap between them, and one that shows its face: a wide rim, a deep field and a bold star
        dark = mat("#7a4a08", 0.3, 0.6)
        with at(-0.34, 0.30, -0.56, rx=26):
            for i in range(3):
                with at([0, .05, -.03][i], 0, i * 0.335):
                    lathe([(0, 0), (0.58, 0), (0.62, 0.05), (0.62, 0.22), (0.58, 0.27), (0, 0.27)], deep)
                    if i < 2:
                        lathe([(0, 0.26), (0.55, 0.26), (0.55, 0.34), (0, 0.34)], dark)
        with at(0.34, -0.55, -0.22, rx=2, ry=-10, rz=12):
            with at(rx=90):
                lathe([(0, 0), (0.66, 0), (0.72, 0.05), (0.72, 0.16), (0.68, 0.21), (0.57, 0.21), (0.53, 0.10), (0, 0.10)], bright)
                lathe([(0, 0.05), (0.54, 0.05), (0.54, 0.105), (0, 0.105)], mat("#e08e12", 0.7, 0.4))
            star_relief(0.50, mat("#ffe07a", 0.6, 0.3, glow=0.25), -0.11)
        return
    with at(-0.30, 0.30, -0.62, rx=24, ry=0):
        for i in range(6):
            with at([0, .04, -.03, .05, -.02, .02][i], 0, i * 0.159, rz=i * 23):
                coin(0.56, 0.155, 44, deep)
    with at(0.34, -0.55, -0.28, rx=2, ry=-10, rz=16):
        with at(rx=90):
            coin(0.64, 0.17, 52, bright)
        star_relief(0.44, bright, -0.12)


# Science: a flask of brass and glass

FLASK = [(0.0, -0.80), (0.50, -0.80), (0.58, -0.788), (0.64, -0.755), (0.672, -0.70), (0.672, -0.64), (0.62, -0.53), (0.24, 0.18), (0.21, 0.28), (0.21, 0.50)]


def flask(liquid, light, small):
    def at_height(z):
        for (r0, z0), (r1, z1) in zip(FLASK[1:], FLASK[2:]):
            if z0 <= z <= z1:
                return r0 + (r1 - r0) * (z - z0) / max(z1 - z0, 1e-6)
    level = -0.06
    body = [(0, -0.76)] + [(r - 0.045, z + (0.04 if z == -0.80 else 0)) for r, z in FLASK[1:7]] + [(at_height(level) - 0.045, level), (0, level)]
    lathe(body, liquid, sharp=40)
    lathe([(0, level), (at_height(level) - 0.045, level), (at_height(level) - 0.05, level + 0.03), (0, level + 0.03)], light)
    lathe(FLASK, glass("#d9efff", 0.03), sharp=60)
    lathe([(0.225, 0.26), (0.225, 0.48)], glass("#c4dcec", 0.42))
    for x, z, r in ([(-0.12, -0.42, 0.085), (0.16, -0.56, 0.065)] if small else [(-0.10, -0.38, 0.06), (0.16, -0.54, 0.075), (0.05, -0.22, 0.04), (-0.24, -0.62, 0.045)]):
        ball(light, r, x, -0.62, z, sy=0.3)
    # Light on the glass
    shine = mat("#ffffff", 0, 0.2, glow=1.4)
    tube([(-0.44, -0.55, -0.60, .5), (-0.36, -0.52, -0.40, 1), (-0.24, -0.42, -0.14, .5)], 0.036 if small else 0.026, shine)
    tube([(-0.10, -0.24, 0.30, .6), (-0.10, -0.24, 0.42, .6)], 0.026, shine)
    lathe([(0.20, 0.46), (0.31, 0.46), (0.34, 0.53), (0.31, 0.61), (0.18, 0.61)], brass())
    lathe([(0.215, 0.16), (0.27, 0.16), (0.27, 0.27), (0.215, 0.27)], brass())


@icon("Science", fit=1.0)
def science(small):
    with at(z=0.03, ry=0, rx=6):
        flask(mat("#1a90ff", 0, 0.5, 0.0, glow=0.26, dark="#0846d0"), mat("#a8dcff", 0, 0.3, glow=0.7), small)


# Culture: a lyre

@icon("Culture")
def lyre(small):
    purple = mat("#b85cff", 0.1, 0.28, 0.9, glow=0.10, dark="#7a2fd6")
    arm = "M0.10 -0.80 C0.52 -0.78 0.72 -0.52 0.68 -0.20 C0.65 0.06 0.50 0.24 0.52 0.44 C0.53 0.56 0.62 0.62 0.74 0.58 C0.80 0.72 0.70 0.86 0.55 0.84 C0.36 0.82 0.26 0.64 0.28 0.42 C0.30 0.18 0.42 0.02 0.42 -0.18 C0.42 -0.30 0.36 -0.38 0.22 -0.38 L-0.02 -0.38 L-0.02 -0.80Z"
    parts = outline(arm)
    for side in (1, -1):
        puff([[(x * side, z) for x, z in parts[0]]], purple, 0.17, 0.13, back=0.10)
    puff("M-0.44 -0.38 C-0.50 -0.60 -0.30 -0.84 0 -0.84 C0.30 -0.84 0.50 -0.60 0.44 -0.38 C0.20 -0.30 -0.20 -0.30 -0.44 -0.38Z", purple, 0.24, 0.24, y=-0.03, back=0.12)
    tube([(-0.60, -0.10, 0.50), (0, -0.10, 0.53), (0.60, -0.10, 0.50)], 0.075 if small else 0.062, gold())
    for x in (-0.60, 0.60):
        ball(gold(), 0.11, x, -0.10, 0.50)
    strings = (-0.15, 0, 0.15) if small else (-0.195, -0.065, 0.065, 0.195)
    for x in strings:
        tube([(x * 1.05, -0.12, 0.50), (x * 0.85, -0.17, -0.52)], 0.034 if small else 0.02, gold(), smooth=False)
        if not small:
            ball(gold(), 0.04, x * 1.05, -0.17, 0.52)
    shape("M-0.26 -0.50 L0.26 -0.50 L0.20 -0.62 L-0.20 -0.62Z", gold(), 0.10, 0.03, -0.27)


# Happiness: masks of the theatre

FACE = "M0 -0.84 C-0.34 -0.82 -0.60 -0.50 -0.70 -0.08 C-0.78 0.28 -0.76 0.52 -0.66 0.64 C-0.44 0.78 0.44 0.78 0.66 0.64 C0.76 0.52 0.78 0.28 0.70 -0.08 C0.60 -0.50 0.34 -0.82 0 -0.84Z"


def mirror(part):
    return [(-x, z) for x, z in reversed(part)]


def mask(skin, eye, mouth, brow, small, hollow=None, cheeks=0.05):
    """@param brow how much higher the inner end of the brows is, sorrow lifts it"""
    eyes = outline(eye)[0]
    if small:
        # Larger eyes and a face without folds, which would only be grey smears
        cx, cz = (sum(p[k] for p in eyes) / len(eyes) for k in (0, 1))
        eyes = [(cx + (x - cx) * 1.22 + 0.01, cz + (z - cz) * 1.5 + 0.02) for x, z in eyes]
        cheeks = 0
    holes = [eyes, mirror(eyes)] + outline(mouth)
    face = total(bump(0, 0.02, 0.085, 0.26, 0.17), bump(0, -0.10, 0.13, 0.07, 0.07),
                 *(bump(s * 0.34, 0.43, 0.24, 0.06, 0.09, turn=-s * brow) for s in (1, -1)),
                 *(bump(s * 0.42, -0.14, 0.17, 0.14, cheeks) for s in (1, -1)))
    if small:
        face = total(bump(0, 0.02, 0.10, 0.22, 0.10), *(bump(s * 0.36, 0.46, 0.26, 0.07, 0.06, turn=-s * brow) for s in (1, -1)))
    puff(outline(FACE) + holes, skin, 0.22 if small else 0.30, 0.40 if small else 0.55, relief=face, grid=0.022, back=0.07)
    puff(outline(FACE.replace("0.84", "0.80")), hollow or ink(), 0.02, 0.2, y=0.06)


SMILE = "M-0.44 -0.26 C-0.30 -0.36 0.30 -0.36 0.44 -0.26 C0.40 -0.56 0.20 -0.70 0 -0.70 C-0.20 -0.70 -0.40 -0.56 -0.44 -0.26Z"
GLAD = "M0.14 0.18 C0.18 0.38 0.46 0.38 0.52 0.18 C0.42 0.26 0.24 0.26 0.14 0.18Z"


def wreath(material, small, y=-0.20, r=0.80, z=0.0, berries=None):
    """Laurel around the brow, open in the middle"""
    n = 4 if small else 6
    for side in (1, -1):
        for i in range(n):
            a = radians(16 + i * (78 / (n - 1)))
            x, up = side * r * sin(a) * 0.95, z + r * cos(a) * 0.98
            l = 0.42 if small else 0.30
            leaf(material, x - side * 0.02, up - 0.04, side * (degrees_of(a) - 58), l, l * 0.52, y)
            if not small:
                leaf(material, x - side * 0.02, up - 0.04, side * (degrees_of(a) - 105), l * .8, l * 0.42, y - 0.03)


def degrees_of(a):
    return a * 180 / pi


@icon("Happiness")
def happiness(small):
    mask(mat("#ffe05a", 0.10 if small else 0.35, 0.36, 0.5, glow=0.12, dark="#ffb224"), GLAD, SMILE, -6, small)
    wreath(mat("#5fc24a", 0, 0.4, 0.5, dark="#2c8a3a"), small)


DOWN = "M-0.40 -0.62 C-0.36 -0.36 -0.20 -0.24 0 -0.24 C0.20 -0.24 0.36 -0.36 0.40 -0.62 C0.26 -0.46 0.14 -0.42 0 -0.42 C-0.14 -0.42 -0.26 -0.46 -0.40 -0.62Z"
SAD = "M0.12 0.30 C0.24 0.34 0.42 0.26 0.54 0.10 C0.40 0.06 0.20 0.10 0.12 0.30Z"
EVEN = "M-0.34 -0.36 L0.34 -0.36 C0.38 -0.40 0.38 -0.48 0.34 -0.52 L-0.34 -0.52 C-0.38 -0.48 -0.38 -0.40 -0.34 -0.36Z"
OPEN = "M0.12 0.20 C0.22 0.34 0.44 0.34 0.54 0.20 C0.44 0.10 0.22 0.10 0.12 0.20Z"


@icon("Content")
def content(small):
    """Neither happy nor unhappy"""
    mask(mat("#ffe3a6", 0.1, 0.35, 0.6, dark="#d9a45c"), OPEN, EVEN, 0, small)


@icon("Malcontent")
def unhappy(small):
    mask(mat("#ff6a4a", 0.1, 0.35, 0.7, glow=0.05, dark="#b8281e"), SAD, DOWN, 26, small)


@icon("VeryUnhappy")
def very_unhappy(small):
    """The mask has cracked, and what is behind it burns"""
    fire = mat("#ffb52a", 0, 0.4, glow=1.1, dark="#ff3a10")
    for x, h, turn, w in ((-0.52, 0.62, -24, .34), (-0.20, 0.80, -7, .40), (0.20, 0.80, 7, .40), (0.52, 0.62, 24, .34)):
        with at(x, 0.12, 0.36, ry=turn):
            puff(f"M{-w/2} 0 C{-w*.8} {h*.35} {-w*.1} {h*.55} {-w*.12} {h} C{w*.5} {h*.7} {w*.75} {h*.35} {w/2} 0Z", fire, 0.10, w * .4)
    mask(mat("#c21d2b", 0.1, 0.35, 0.7, glow=0.05, dark="#7a0c1c"), SAD, DOWN, 30, small, hollow=mat("#ff7a1c", 0, 0.5, glow=0.9))
    crack = mat("#24060a", 0, 0.7)
    tube([(-0.10, -0.36, 0.74), (0.02, -0.40, 0.58), (-0.12, -0.42, 0.46), (-0.02, -0.46, 0.32)], 0.034 if small else 0.022, crack, smooth=False)
    tube([(0.66, -0.20, -0.10), (0.48, -0.36, -0.20), (0.52, -0.34, -0.34), (0.36, -0.38, -0.44)], 0.030 if small else 0.020, crack, smooth=False)


@icon("GoldenAge", fit=1.04)
def golden_age(small):
    ray = mat("#ffe27a", 0.7, 0.25, glow=0.35)
    n = 12 if small else 16
    for i in range(n):
        long = i % 2 == 0
        with at(0, 0.16, -0.02, ry=360 * i / n):
            w = (0.17 if small else 0.13) * (1 if long else .8)
            shape(f"M{-w} 0.66 L0 {1.14 if long else 0.96} L{w} 0.66Z", ray, 0.09, 0.03)
    with at(z=0.0, scale=0.86):
        mask(mat("#ffd84c", 0.5, 0.26, 0.6, glow=0.08, dark="#ffb224"), GLAD, SMILE, -6, small)
        if not small:
            wreath(gold(), small, r=0.78)


# Food: an apple and ears of grain. Three green ears alone looked like a leaf nobody should eat, once they were small.

def ear(n, w, l, grain, stem, awns):
    tube([(0, 0.02, -0.9), (0, 0.02, 0.1)], w * 0.42, stem)
    step = 0.86 / n
    for i in range(n):
        z = 0.02 + i * step * 0.92
        for side in (-1, 1):
            with at(side * w * 0.92, -0.02 * i, z, ry=side * 26):
                ball(grain, 1, sx=w, sy=w, sz=l)
        with at(0, -w * 0.8, z + step * .42):
            ball(grain, 1, sx=w * .9, sy=w * .8, sz=l * .92)
    if awns:
        for x, turn in ((-0.06, -14), (0, 0), (0.06, 14)):
            with at(x, 0, 0.78, ry=turn):
                tube([(0, 0, 0), (0, 0, 0.26, .3)], 0.016, stem)


@icon("Food")
def food(small):
    grain = mat("#ffd052", 0.1, 0.38, 0.4, glow=0.08, dark="#f0a42a")
    straw = mat("#e0a83c", 0, 0.5, 0.2)
    for x, y, turn in ((0.30, 0.5, 24),):
        with at(x, y, 0.04, ry=turn, scale=0.92):
            ear(3 if small else 4, 0.135 if small else 0.118, 0.215 if small else 0.185, grain, straw, not small)
    skin = mat("#7ee03a", 0, 0.26, 0.9, glow=0.05, dark="#2f9f2a")
    with at(-0.12, 0, -0.16, rx=16):
        # Wider at the shoulders, with a hollow for the stalk and a waist below
        lathe(rounded([(0, -0.62), (0.10, -0.66), (0.24, -0.66), (0.42, -0.56), (0.58, -0.36), (0.68, -0.10), (0.71, 0.14), (0.66, 0.36), (0.54, 0.52), (0.38, 0.58), (0.22, 0.54), (0.10, 0.44), (0, 0.36)]), skin, sharp=180)
        tube([(0, 0, 0.36, .8), (0.02, 0, 0.62), (0.10, 0, 0.86, 1.4)], 0.05 if small else 0.04, mat("#8a5a2c", 0, 0.5, 0.2))
        shine = mat("#ffffff", 0, 0.3, glow=0.9)
        with at(-0.36, -0.50, 0.24, ry=24):
            ball(shine, 1, sx=0.075, sy=0.03, sz=0.15)
    leaf(mat("#3fb52f", 0, 0.4, 0.5, dark="#2a8a2a"), -0.08, 0.42, -62, 0.56, 0.32, -0.12)


# Production: a hammer before a cog

def hammer(small, head, shaft):
    """Upright, its head up"""
    k = 1.25 if small else 1.0
    tube([(0, 0, -0.98), (0, 0, 0.60)], 0.085 * k, shaft)
    lathe_at = mat("#e8b04a", 1, 0.3)
    with at(z=-0.90):
        lathe([(0.10 * k, -0.08), (0.12 * k, -0.05), (0.12 * k, 0.05), (0.10 * k, 0.08)], lathe_at)
    box(head, 0.86, 0.34, 0.36 * (1.1 if small else 1), z=0.56, bevel=0.05)
    for side in (1, -1):
        box(head, 0.12, 0.42, 0.44 * (1.1 if small else 1), x=side * 0.42, z=0.56, bevel=0.04)
    box(lathe_at, 0.22, 0.38, 0.42, z=0.56, bevel=0.03)


@icon("Production")
def production(small):
    copper = mat("#ff8330", 0.35, 0.34, 0.5, glow=0.08, dark="#e2561a")
    with at(0.12, 0.25, -0.12, ry=11, scale=0.94 if small else 1):
        shape(gear(8 if small else 10, 0.86, 0.62, 0.24), copper, 0.26, 0.085)
        ring(mat("#ffae5e", 0.8, 0.3), 0.40, 0.045, y=-0.14)
    with at(-0.04, -0.30, 0.02, rx=12, ry=-40, scale=1.12 if small else 1):
        hammer(small, mat("#f1f5f8", 0.45, 0.28, 0.4, glow=0.06), mat("#b9713a", 0, 0.42, 0.5, dark="#8f4d22"))


# Faith: a dove

@icon("Faith")
def dove(small):
    white = mat("#ffffff", 0, 0.45, 0.4, glow=0.06, dark="#b4cdf2")
    far = mat("#c3d9f8", 0, 0.5, 0.3, dark="#8fb0e2")
    def wing(material, y, turns, length):
        """Feathers side by side, the first in front"""
        for i, turn in enumerate(turns):
            l, w = length * (1 - 0.085 * i), 0.15 if small else 0.125
            with at(0, y + 0.02 * i, 0, ry=turn):
                puff(f"M{-w*.5} 0 C{-w*1.1} {l*.5} {-w*1.2} {l*.9} 0 {l} C{w*1.2} {l*.9} {w*1.1} {l*.5} {w*.5} 0Z", material, 0.07, w * .9, back=0.04)
    with at(0.24, 0.12, 0.04):
        wing(far, 0, (26, 13) if small else (30, 20, 10), 0.98)
    puff("M0.92 0.28 L0.72 0.38 C0.66 0.54 0.42 0.56 0.32 0.40 C0.22 0.22 0.05 0.10 -0.16 0.00 C-0.42 -0.12 -0.66 -0.20 -0.96 -0.18 L-0.78 -0.36 L-0.94 -0.52 L-0.66 -0.52 L-0.62 -0.72 C-0.34 -0.50 0.04 -0.54 0.30 -0.38 C0.54 -0.24 0.70 0.00 0.74 0.22Z", white, 0.24, 0.30)
    with at(0.14, -0.18, -0.06):
        wing(white, 0, (-24, -44, -64) if small else (-20, -34, -48, -62, -76), 1.10)
    puff("M0.30 0.06 C0.28 0.36 0.10 0.52 -0.10 0.50 C-0.30 0.40 -0.34 0.10 -0.20 -0.14 C0.0 -0.28 0.26 -0.18 0.30 0.06Z", white, 0.14, 0.22, y=-0.24)
    puff("M0.98 0.27 L0.76 0.37 L0.74 0.22Z", mat("#f7a92e", 0, 0.4, 0.5), 0.05, 0.05, y=-0.08)
    ball(ink(), 0.05 if small else 0.036, 0.56, -0.24, 0.36)
    if not small:
        green = mat("#58b03c", 0, 0.45, 0.4)
        tube([(0.86, -0.12, 0.28), (0.96, -0.14, 0.10), (0.94, -0.14, -0.14)], 0.018, green)
        for x, z, a in ((0.93, 0.14, 60), (0.96, 0.02, 120), (0.94, 0.08, -110), (0.95, -0.08, -150), (0.94, -0.12, 170)):
            leaf(green, x, z, a, 0.22, 0.12, -0.15)


# People

def figure(cloak, skin, small, cap=None, trim=None):
    puff("M-0.62 -0.86 C-0.64 -0.30 -0.46 -0.02 -0.18 0.04 L0.18 0.04 C0.46 -0.02 0.64 -0.30 0.62 -0.86 C0.30 -0.94 -0.30 -0.94 -0.62 -0.86Z", cloak, 0.34, 0.45)
    ball(skin, 0.34, 0, -0.10, 0.42, sz=1.10)
    if trim:
        tube([(-0.30, -0.16, 0.00), (-0.12, -0.36, -0.12), (0, -0.40, -0.17), (0.12, -0.36, -0.12), (0.30, -0.16, 0.00)], 0.055, trim)
    if cap:
        with at(0, -0.10, 0.58, rx=8):
            lathe([(0.0, 0.0), (0.44, 0.0), (0.46, 0.04), (0.42, 0.09), (0.33, 0.10), (0.30, 0.26), (0.22, 0.34), (0, 0.36)], cap)


@icon("Population")
def population(small):
    skin = mat("#ffdcae", 0, 0.45, 0.4, soft=0.15, dark="#e0a56e")
    green = mat("#4fdc58", 0, 0.38, 0.7, glow=0.04, dark="#1c9a3a")
    if small:
        figure(green, skin, small, trim=gold())
        return
    back = mat("#2ba36a", 0, 0.42, 0.5, dark="#14684a")
    for side in (1, -1):
        with at(side * 0.52, 0.45, 0.10, scale=0.80):
            figure(back, mat("#d9a173", 0, 0.5, 0.3, dark="#a86c44"), small)
    with at(0, -0.1, -0.06):
        figure(green, skin, small, trim=gold())


@icon("Specialist")
def specialist(small):
    """Tinted with the colour of the profession, so it is all in greys"""
    figure(mat("#d8d8d8", 0, 0.42, 0.5, dark="#a8a8a8"), mat("#f4f4f4", 0, 0.5, 0.2), small, cap=mat("#a6a6a6", 0, 0.4, 0.5), trim=mat("#6e6e6e", 0.3, 0.4))


# Trade, roads, unrest

def swing(material, turn):
    """Half a turn of an arrow"""
    r, w = 0.62, 0.155
    a0, a1 = radians(20), radians(150)
    arc = [(r * sin(a0 + (a1 - a0) * i / 24), r * cos(a0 + (a1 - a0) * i / 24)) for i in range(25)]
    outer, inner = [(x * (1 + w / r), z * (1 + w / r)) for x, z in arc], [(x * (1 - w / r), z * (1 - w / r)) for x, z in arc]
    def polar(rr, a):
        return rr * sin(a), rr * cos(a)
    tip = [polar(r - 0.33, a1 - 0.10), polar(r - 0.06, a1 + 0.66), polar(r + 0.31, a1 + 0.06)]
    with at(ry=turn):
        puff([outer + list(reversed(tip)) + list(reversed(inner))], material, 0.15, 0.15, back=0.08)


@icon("Acquire")
def trade(small):
    swing(mat("#3fb0ff", 0.1, 0.3, 0.8, glow=0.08, dark="#1464d2"), 0)
    swing(mat("#ffc63c", 0.8, 0.28, glow=0.06), 180)
    if not small:
        with at(0, 0.0, 0, rx=90):
            coin(0.27, 0.1, 30)
        star_relief(0.17, gold(), -0.09)


@icon("CityConnection")
def road(small):
    """Two links of a chain"""
    def link(material):
        l, r = 0.24, 0.27
        points = [(r * cos(a), 0, l + r * sin(a)) for a in (0, pi / 4, pi / 2, pi * .75, pi)] + [(r * cos(a), 0, -l + r * sin(a)) for a in (pi, pi * 1.25, pi * 1.5, pi * 1.75, 2 * pi)]
        tube(points, 0.125 if small else 0.105, material, closed=True)
    with at(0.32, 0.0, 0.32, ry=45):
        with at(rz=24):
            link(mat("#ffc63c", 0.85, 0.26, glow=0.05))
    with at(-0.32, 0.0, -0.32, ry=45):
        with at(rz=-32):
            link(mat("#f0f3f5", 0.8, 0.26, glow=0.03))


@icon("Resistance")
def fist(small):
    red = mat("#ff4f3a", 0, 0.42, 0.6, glow=0.04, dark="#b51620")
    box(red, 0.56, 0.44, 0.62, z=-0.52, bevel=0.14)
    box(red, 0.92, 0.46, 0.62, x=0.0, y=0.05, z=0.02, bevel=0.18)
    for i, (x, h) in enumerate(((-0.36, 0.40), (-0.12, 0.47), (0.12, 0.46), (0.36, 0.38))):
        with at(x, -0.16, h, rx=0):
            box(red, 0.235, 0.46, 0.54, bevel=0.10, z=0.02)
    # Thumb across the fingers
    with at(0.06, -0.42, 0.02, ry=-72):
        ball(red, 1, sx=0.15, sy=0.15, sz=0.38)
    iron_ = mat("#b9c2ca", 0.9, 0.3)
    with at(0, 0, -0.70):
        lathe([(0.30, -0.13), (0.38, -0.12), (0.40, 0), (0.38, 0.12), (0.30, 0.13)], iron_)


@icon("Warning")
def warning(small):
    def side(k):
        return f"M0 {0.80*k} C{0.10*k} {0.80*k} {0.16*k} {0.74*k} {0.20*k} {0.66*k} L{0.84*k} {-0.50*k} C{0.92*k} {-0.66*k} {0.84*k} {-0.78*k} {0.68*k} {-0.78*k} L{-0.68*k} {-0.78*k} C{-0.84*k} {-0.78*k} {-0.92*k} {-0.66*k} {-0.84*k} {-0.50*k} L{-0.20*k} {0.66*k} C{-0.16*k} {0.74*k} {-0.10*k} {0.80*k} 0 {0.80*k}Z"
    shape(side(1.12), gold(), 0.20, 0.07)
    with at(z=-0.01):
        puff(side(0.90), mat("#f0382e", 0, 0.32, 0.8, glow=0.08, dark="#b01420"), 0.10, 0.25, y=-0.09)
    white = mat("#fff6df", 0, 0.4, 0.4, glow=0.15)
    puff("M-0.13 0.42 C-0.12 0.52 0.12 0.52 0.13 0.42 L0.075 -0.18 C0.07 -0.24 -0.07 -0.24 -0.075 -0.18Z", white, 0.08, 0.1, y=-0.20)
    ball(white, 0.115, 0, -0.24, -0.46, sy=0.6)


# In text, where the colour of the text is laid over them: greys

light_steel = lambda: mat("#dfe4e8", 0.55, 0.36, glow=0.03)
dark_steel = lambda: mat("#aab4bc", 0.6, 0.35, glow=0.04)


HEATER = "M0 {0} C0.30 {0} 0.54 0.86 0.76 0.74 C0.80 0.10 0.66 -0.52 0 -0.96 C-0.66 -0.52 -0.80 0.10 -0.76 0.74 C-0.54 0.86 -0.30 {0} 0 {0}Z".replace("{0}", "0.92")


def shield(small, field=None):
    shape(HEATER, dark_steel(), 0.16, 0.06)
    inner = [[(x * (0.80 if small else 0.86), z * (0.80 if small else 0.86)) for x, z in outline(HEATER)[0]]]
    puff(inner, field or light_steel(), 0.26, 0.60, y=-0.06, relief=lambda x, z: 0.10 * np.maximum(0, 1 - np.abs(x) / 0.45))


@icon("Strength")
def strength(small):
    if small:
        # Parted down the middle: a sword would be a smudge
        shape(HEATER, mat("#f4f6f8", 0.3, 0.4, glow=0.12), 0.16, 0.06)
        half = [(0, 0.70), (0, -0.70)] + [(x * 0.76, z * 0.76) for x, z in outline(HEATER)[0] if x > 0.02 ][::-1]
        puff([half], mat("#7c8890", 0.4, 0.4), 0.08, 0.10, y=-0.07)
        return
    shield(small)
    puff("M0 0.66 L0.15 0.46 L0.12 -0.12 L0.36 -0.12 L0.36 -0.28 L0.10 -0.28 L0.10 -0.60 L-0.10 -0.60 L-0.10 -0.28 L-0.36 -0.28 L-0.36 -0.12 L-0.12 -0.12 L-0.15 0.46Z", mat("#59636b", 0.4, 0.4), 0.05, 0.08, y=-0.40)


@icon("ReligiousStrength")
def religious_strength(small):
    shield(small)
    puff("M0.02 0.56 C0.10 0.30 0.34 0.16 0.30 -0.14 C0.27 -0.36 0.14 -0.46 0 -0.46 C-0.14 -0.46 -0.28 -0.36 -0.30 -0.14 C-0.32 0.02 -0.20 0.12 -0.16 0.28 C-0.08 0.24 -0.05 0.18 -0.04 0.10 C0.04 0.24 0.06 0.40 0.02 0.56Z", mat("#6d7880", 0.5, 0.4), 0.07, 0.12, y=-0.38)


@icon("RangedStrength")
def ranged_strength(small):
    k = 1.35 if small else 1
    with at(0.06, 0, 0.06, ry=45):
        limb = light_steel()
        tube([(-0.80, 0, -0.02, .55), (-0.70, 0, 0.16, .8), (-0.36, 0, 0.42, 1.1), (0, 0, 0.44, 1.25), (0.36, 0, 0.42, 1.1), (0.70, 0, 0.16, .8), (0.80, 0, -0.02, .55)], 0.068 * k, limb)
        tube([(-0.78, 0, 0), (0, 0, -0.42), (0.78, 0, 0)], 0.024 * k, dark_steel(), smooth=False)
        tube([(0, -0.08, -0.86), (0, -0.08, 0.78)], 0.044 * k, limb, smooth=False)
        with at(0, -0.08, 0.70, scale=1.2 if small else 1):
            puff("M0 0.36 L0.20 -0.04 L0 0.04 L-0.20 -0.04Z", limb, 0.08, 0.1)
        for z in (-0.62, -0.78):
            for side in (1, -1):
                tube([(0, -0.08, z), (side * 0.15, -0.08, z - 0.14, .6)], 0.040 * k, dark_steel(), smooth=False)


@icon("Range")
def target(small):
    ring(light_steel(), 0.80, 0.115 if small else 0.09)
    ring(light_steel(), 0.42, 0.115 if small else 0.09)
    ball(light_steel(), 0.14, sy=0.7)
    if not small:
        ring(dark_steel(), 0.62, 0.02, y=0.03)


@icon("InterceptRange")
def intercept(small):
    ring(light_steel(), 0.86, 0.10 if small else 0.075)
    with at(0, -0.05, 0, ry=45, scale=0.78):
        puff("M0 0.80 C0.10 0.70 0.11 0.50 0.11 0.30 L0.76 -0.16 L0.76 -0.34 L0.11 -0.14 L0.09 -0.50 L0.30 -0.68 L0.30 -0.80 L0 -0.72 L-0.30 -0.80 L-0.30 -0.68 L-0.09 -0.50 L-0.11 -0.14 L-0.76 -0.34 L-0.76 -0.16 L-0.11 0.30 C-0.11 0.50 -0.10 0.70 0 0.80Z", light_steel(), 0.12, 0.12)


@icon("Movement")
def movement(small):
    """A boot with a wing, as the messenger of the gods wore"""
    boot = mat("#cfc9c0", 0.05, 0.45, 0.4, dark="#a39c92")
    puff("M-0.30 0.62 L0.26 0.62 C0.24 0.30 0.22 0.02 0.36 -0.14 C0.52 -0.30 0.88 -0.34 0.92 -0.62 L0.92 -0.70 L-0.42 -0.70 C-0.52 -0.40 -0.30 0.10 -0.30 0.62Z", boot, 0.24, 0.26)
    box(mat("#77716a", 0, 0.5), 1.36, 0.34, 0.13, x=0.25, y=-0.03, z=-0.76, bevel=0.04)
    box(mat("#8f8880", 0, 0.5), 0.66, 0.34, 0.15, x=-0.02, y=-0.06, z=0.62, bevel=0.05)
    puff("M0.02 -0.22 C-0.10 0.10 -0.42 0.34 -0.96 0.40 C-0.92 0.28 -0.86 0.20 -0.78 0.16 C-0.86 0.12 -0.88 0.04 -0.84 -0.02 C-0.76 0.02 -0.72 0.00 -0.70 -0.04 C-0.76 -0.12 -0.74 -0.20 -0.70 -0.24 C-0.50 -0.18 -0.30 -0.30 -0.18 -0.42 C-0.06 -0.44 0.02 -0.36 0.02 -0.22Z",
         mat("#ffffff", 0, 0.45, 0.3, glow=0.08), 0.12, 0.14, y=-0.26)


@icon("Death")
def skull(small):
    bone = mat("#fbf3e2", 0, 0.45, 0.3, dark="#cdbf a6".replace(" ", ""))
    head = "M-0.34 -0.42 C-0.44 -0.36 -0.58 -0.34 -0.68 -0.20 C-0.80 0.00 -0.80 0.30 -0.70 0.50 C-0.56 0.80 -0.30 0.92 0 0.92 C0.30 0.92 0.56 0.80 0.70 0.50 C0.80 0.30 0.80 0.00 0.68 -0.20 C0.58 -0.34 0.44 -0.36 0.34 -0.42 L0.34 -0.80 C0.20 -0.88 -0.20 -0.88 -0.34 -0.80Z"
    eye = outline("M0.13 0.06 C0.14 0.28 0.48 0.32 0.54 0.10 C0.56 -0.14 0.20 -0.18 0.13 0.06Z")[0]
    nose = outline("M0 -0.10 L0.10 -0.32 L-0.10 -0.32Z")[0]
    puff(outline(head) + [eye, mirror(eye), nose], bone, 0.36, 0.5)
    puff(outline("M-0.56 -0.32 L0.56 -0.32 L0.56 0.4 L-0.56 0.4Z"), ink(), 0.02, 0.2, y=0.03)
    for x in ((-0.12, 0.12) if small else (-0.20, 0, 0.20)):
        tube([(x, -0.36, -0.52), (x, -0.34, -0.88)], 0.030, ink(), smooth=False)


@icon("Automate")
def automate(small):
    with at(-0.18, 0, 0.20):
        shape(gear(8, 0.76, 0.56, 0.24), light_steel(), 0.24, 0.05)
    with at(0.50, -0.12, -0.48, ry=14):
        shape(gear(8, 0.48, 0.34, 0.14), dark_steel(), 0.24, 0.045)


@icon("Turn")
def hourglass(small):
    frame = mat("#ffc94e", 0.7, 0.3, 0.3, glow=0.10)
    with at(rx=8):
        for z in (0.84, -0.84):
            with at(z=z):
                lathe([(0, -0.09), (0.62, -0.09), (0.69, -0.05), (0.69, 0.05), (0.62, 0.09), (0, 0.09)], frame)
        for x, y in ((-0.57, -0.05), (0.57, -0.05)):
            tube([(x, y, -0.8), (x, y, 0.8)], 0.065 if small else 0.05, frame)
        bulb = [(0.10, -0.76), (0.46, -0.72), (0.48, -0.50), (0.28, -0.22), (0.07, 0.0), (0.28, 0.22), (0.48, 0.50), (0.46, 0.72), (0.10, 0.76)]
        sand = mat("#ffc94a", 0, 0.6, glow=0.45)
        lathe([(0, -0.74), (0.42, -0.70), (0.42, -0.50), (0.14, -0.26), (0, -0.20)], sand)
        lathe([(0, 0.02), (0.05, 0.03), (0.25, 0.23), (0.34, 0.42), (0, 0.42)], sand)
        tube([(0, 0, 0.1), (0, 0, -0.4)], 0.03, sand)
        lathe(rounded(bulb), glass("#e6f5ff", 0.16))


# Great people, all with gold

@icon("Great Artist")
def artist(small):
    board = outline("M-0.86 0.04 C-0.90 0.52 -0.44 0.82 0.06 0.80 C0.60 0.78 0.92 0.44 0.88 0.06 C0.84 -0.26 0.52 -0.22 0.34 -0.26 C0.10 -0.32 0.24 -0.56 0.12 -0.70 C-0.02 -0.84 -0.82 -0.60 -0.86 0.04Z")
    with at(rx=0, ry=0):
        shape(board + [circle(0.13, -0.12, -0.36, 32)], mat("#ffc53f", 0.7, 0.30, glow=0.06), 0.16, 0.05)
        for x, z, c in ((-0.56, 0.10, "#e8392f"), (-0.32, 0.46, "#2f8dff"), (0.10, 0.54, "#ffffff"), (0.50, 0.32, "#3fc05a")):
            ball(mat(c, 0, 0.3, 0.8, glow=0.05), 0.17 if small else 0.14, x, -0.09, z, sy=0.5)
    with at(0.36, -0.26, -0.18, ry=-38):
        tube([(0, 0, -0.80, .6), (0, 0, 0.36, 1.1)], 0.06, wood())
        with at(z=0.42):
            lathe([(0.07, -0.12), (0.085, 0.12)], steel())
            puff("M-0.09 0.10 C-0.13 0.24 -0.04 0.36 0 0.46 C0.04 0.36 0.13 0.24 0.09 0.10Z", mat("#e8392f", 0, 0.4, 0.5), 0.08, 0.08)


@icon("Great Engineer")
def engineer(small):
    """A cog and a pair of dividers"""
    shape(gear(10, 0.88, 0.70, 0.46), mat("#ffc53f", 0.85, 0.28, glow=0.05), 0.20, 0.05)
    s = light_steel()
    for side in (1, -1):
        with at(0, -0.22, 0.62, ry=side * 157):
            puff("M-0.10 -0.08 L0.10 -0.08 L0.07 0.90 L0 1.42 L-0.07 0.90Z", s, 0.08, 0.08)
    with at(0, -0.30, 0.66, rx=90):
        lathe([(0, 0), (0.17, 0), (0.18, 0.05), (0.15, 0.10), (0, 0.12)], brass())
    tube([(-0.26, -0.26, -0.02), (0, -0.27, -0.08), (0.26, -0.26, -0.02)], 0.035, brass())


@icon("Great General")
def general(small):
    """A helmet of the hoplites"""
    bronze = mat("#ffc53f", 0.9, 0.26, glow=0.04, dark="#e08f22")
    red = mat("#e8352c", 0, 0.5, 0.3, dark="#a0121c")
    puff("M-0.86 -0.30 C-1.02 0.40 -0.62 0.98 0.06 0.98 C0.46 0.98 0.72 0.82 0.80 0.62 C0.60 0.66 0.40 0.70 0.06 0.66 C-0.36 0.60 -0.58 0.30 -0.56 -0.22Z", red, 0.12, 0.14, y=0.06)
    puff("M-0.60 -0.80 C-0.66 -0.20 -0.66 0.70 0.10 0.72 C0.56 0.72 0.72 0.36 0.70 0.06 L0.70 -0.10 C0.56 -0.02 0.44 -0.02 0.30 -0.10 C0.24 -0.20 0.26 -0.26 0.40 -0.30 L0.62 -0.24 L0.50 -0.80 C0.30 -0.90 0.10 -0.86 0.02 -0.66 C-0.10 -0.60 -0.30 -0.90 -0.60 -0.80Z", bronze, 0.34, 0.45)
    tube([(-0.52, -0.28, 0.20), (-0.1, -0.44, 0.26), (0.30, -0.42, 0.22), (0.66, -0.16, 0.20)], 0.04, mat("#fff0b4", 0.8, 0.3))


@icon("Great Merchant")
def merchant(small):
    g = mat("#ffc53f", 0.85, 0.28, glow=0.05)
    k = 1.4 if small else 1
    tube([(0, 0, -0.80), (0, 0, 0.78)], 0.055 * k, g)
    ball(g, 0.12, z=0.84)
    with at(z=-0.88):
        lathe([(0, -0.06), (0.42, -0.06), (0.44, 0), (0.20, 0.08), (0.08, 0.18), (0, 0.2)], g)
    with at(z=0.60, ry=0):
        tube([(-0.70, 0, -0.04, .8), (-0.3, 0, 0.05), (0, 0, 0.02, 1.3), (0.3, 0, 0.05), (0.70, 0, -0.04, .8)], 0.052 * k, g)
    for side in (1, -1):
        for d in (-0.26, 0.26):
            tube([(side * 0.68, 0, 0.54), (side * 0.64 + d, 0, -0.14)], 0.020 * k, g, smooth=False)
        with at(side * 0.64, 0, -0.34, rx=14):
            lathe([(0, 0), (0.16, 0.02), (0.30, 0.12), (0.34, 0.24), (0.31, 0.24), (0.27, 0.15), (0, 0.10)], g)
    if not small:
        with at(-0.64, 0, -0.16, rx=14):
            coin(0.2, 0.1, 24)


@icon("Great Scientist")
def scientist(small):
    """An armillary sphere"""
    g = mat("#ffc53f", 0.85, 0.28, glow=0.05)
    k = 1.35 if small else 1
    with at(z=0.14):
        ball(mat("#3f9dff", 0, 0.3, 0.8, glow=0.12, dark="#1450c8"), 0.30)
        ring(g, 0.72, 0.06 * k)
        with at(rx=0, rz=68):
            ring(g, 0.64, 0.045 * k)
        with at(rx=74, ry=24):
            ring(g, 0.70, 0.06 * k)
        tube([(-0.36, 0, 0.82), (0.36, 0, -0.82)], 0.03 * k, g)
    tube([(0, 0, -0.56), (0, 0, -0.86)], 0.07, g)
    with at(z=-0.90):
        lathe([(0, -0.05), (0.38, -0.05), (0.40, 0.0), (0.16, 0.10), (0, 0.12)], g)
