"""What units can do, what happened, and what is built on the land. Same workshop as icons.py: brass, enamel, wood, stone, cloth."""
from icons import *

stone = lambda: mat("#e6dcc8", 0, 0.6, 0.1, dark="#b3a58c")
dark_stone = lambda: mat("#a89a84", 0, 0.65, 0.1, dark="#7d705c")
roof = lambda: mat("#e0633f", 0, 0.5, 0.3, dark="#a83a24")
oak = lambda: mat("#b9743a", 0, 0.5, 0.3, dark="#8a5126")
grass = lambda: mat("#7cc242", 0, 0.6, 0.1, dark="#4f9430")
sprout = lambda: mat("#58c040", 0, 0.45, 0.4, dark="#2c8a34")
paper = lambda: mat("#fbeec6", 0, 0.55, 0.1, dark="#e2c68c")
red = lambda: mat("#f2402f", 0, 0.38, 0.6, glow=0.05, dark="#b01622")
blue = lambda: mat("#3a9bff", 0, 0.35, 0.7, glow=0.05, dark="#1556c4")
bright_gold = lambda: mat("#ffcc45", 0.75, 0.28, glow=0.08)
bright_steel = lambda: mat("#eef2f5", 0.45, 0.30, 0.3, glow=0.06)
black = lambda: mat("#2a2624", 0, 0.55, 0.2)


def rect(x0, z0, x1, z1):
    return [[(x0, z0), (x1, z0), (x1, z1), (x0, z1)]]


def ground(material, z=-0.86, w=0.92, h=0.12):
    puff(f"M{-w} {z} C{-w} {z+h} {-w*.6} {z+h*1.6} 0 {z+h*1.6} C{w*.6} {z+h*1.6} {w} {z+h} {w} {z} C{w*.5} {z-h*.7} {-w*.5} {z-h*.7} {-w} {z}Z", material, 0.35, 0.2, y=0.05)


def house(x, z, w, h, wall, top, y=0.0, door=True):
    """From the front, its foot in the middle at x, z"""
    shape(rect(x - w / 2, z, x + w / 2, z + h), wall, 0.3, 0.02, y)
    shape([[(x - w * .66, z + h - 0.02), (x + w * .66, z + h - 0.02), (x, z + h + w * .56)]], top, 0.42, 0.04, y)
    if door:
        shape([[(x - w * .15, z), (x + w * .15, z), (x + w * .15, z + h * .45), (x, z + h * .62), (x - w * .15, z + h * .45)]], black(), 0.04, 0.005, y - 0.17)


# What units can do

def chevron(z, w, t, material, y=0.0):
    puff([[(-w, z - w * .42), (0, z), (w, z - w * .42), (w, z - w * .42 - t), (0, z - t), (-w, z - w * .42 - t)]], material, 0.14, 0.12, y=y)


@icon("Promote", kind="action")
def promote(small):
    """Two stripes and a star"""
    with at(z=0.42):
        star_relief(0.58, bright_gold(), -0.05)
    chevron(-0.04, 0.80, 0.27 if small else 0.24, red())
    chevron(-0.46, 0.80, 0.27 if small else 0.24, red())


@icon("Upgrade", kind="action")
def upgrade(small):
    puff("M0 0.92 L0.74 0.14 L0.34 0.14 L0.34 -0.36 L-0.34 -0.36 L-0.34 0.14 L-0.74 0.14Z", mat("#5fd04a", 0, 0.35, 0.7, glow=0.05, dark="#268f36"), 0.22, 0.2)
    puff(rect(-0.34, -0.86, 0.34, -0.52), bright_gold(), 0.18, 0.12)


@icon("Explore", kind="action")
def spyglass(small):
    with at(0.02, 0, 0.02, ry=52, rz=0):
        with at(rx=6):
            lathe([(0, -1.0), (0.17, -1.0), (0.20, -0.95), (0.20, -0.86), (0.16, -0.82), (0.16, -0.40), (0, -0.40)], bright_gold())
            lathe([(0, -0.42), (0.22, -0.42), (0.22, -0.34), (0.20, -0.32), (0.20, 0.20), (0, 0.20)], mat("#a8552a", 0, 0.4, 0.5, dark="#7a3517"))
            lathe([(0, 0.18), (0.27, 0.18), (0.27, 0.28), (0.25, 0.30), (0.27, 0.82), (0.33, 0.86), (0.33, 0.98), (0.27, 1.0), (0, 1.0)], bright_gold())
            lathe([(0, 0.99), (0.26, 0.99), (0.20, 1.04), (0, 1.06)], mat("#8fd4ff", 0, 0.1, 0.8, glow=0.4))


@icon("Fortify", kind="action")
def fortify(small):
    """A tower behind a shield"""
    s = stone()
    shape("M-0.62 -0.86 L-0.62 0.42 L-0.74 0.52 L-0.74 0.92 L-0.44 0.92 L-0.44 0.72 L-0.16 0.72 L-0.16 0.92 L0.16 0.92 L0.16 0.72 L0.44 0.72 L0.44 0.92 L0.74 0.92 L0.74 0.52 L0.62 0.42 L0.62 -0.86Z", s, 0.5, 0.05)
    with at(0.0, -0.5, -0.30, scale=0.66):
        shape(HEATER, bright_gold(), 0.16, 0.06)
        puff([[(x * .82, z * .82) for x, z in outline(HEATER)[0]]], blue(), 0.2, 0.5, y=-0.06)


@icon("Heal", kind="action")
def heal(small):
    shape(HEATER, bright_gold(), 0.16, 0.06)
    puff([[(x * .85, z * .85) for x, z in outline(HEATER)[0]]], mat("#fff8ea", 0, 0.4, 0.5, dark="#dccfb4"), 0.22, 0.6, y=-0.06)
    # Not a red cross on white: that sign is protected
    puff("M0 0.26 C0.12 0.54 0.56 0.52 0.54 0.16 C0.52 -0.16 0.16 -0.32 0 -0.58 C-0.16 -0.32 -0.52 -0.16 -0.54 0.16 C-0.56 0.52 -0.12 0.54 0 0.26Z", red(), 0.16, 0.24, y=-0.28)


@icon("Sleep", kind="action")
def sleep(small):
    puff("M0.18 0.90 C-0.44 0.86 -0.90 0.42 -0.88 -0.12 C-0.86 -0.62 -0.44 -0.94 0.04 -0.92 C0.40 -0.90 0.68 -0.70 0.80 -0.42 C0.40 -0.56 -0.02 -0.44 -0.16 -0.04 C-0.28 0.34 -0.12 0.68 0.18 0.90Z", mat("#ffe48a", 0.1, 0.4, 0.4, glow=0.15, dark="#f5b83c"), 0.26, 0.3)
    for x, z, r in ((0.52, 0.42, 0.34),) if small else ((0.40, 0.62, 0.24), (0.68, 0.16, 0.17), (0.26, 0.10, 0.12)):
        with at(x, 0, z):
            star_relief(r, mat("#dff0ff", 0, 0.4, 0.4, glow=0.4), 0)


@icon("FoundCity", kind="action")
def found_city(small):
    tube([(-0.52, 0, -0.80), (-0.52, 0, 0.86)], 0.075 if small else 0.06, oak())
    ball(bright_gold(), 0.12, -0.52, 0, 0.92)
    puff("M-0.48 0.80 C-0.10 0.98 0.30 0.62 0.90 0.80 C0.78 0.56 0.78 0.30 0.90 0.04 C0.30 -0.14 -0.10 0.22 -0.48 0.04Z", blue(), 0.12, 0.2, relief=lambda x, z: 0.07 * np.sin(x * 6), y=-0.02)
    with at(0.20, -0.24, 0.42):
        star_relief(0.24, bright_gold(), -0.02)
    ground(grass())


@icon("Skip", kind="action")
def skip(small):
    """Over this one and on to the next"""
    r, w = 0.62, 0.15 if small else 0.13
    a0, a1 = radians(-88), radians(48)
    arc = [(r * sin(a0 + (a1 - a0) * i / 24), r * cos(a0 + (a1 - a0) * i / 24)) for i in range(25)]
    f = lambda k: [(x * k, z * k) for x, z in arc]
    c, s = cos(a1), sin(a1)
    p = lambda rr, along: (rr * s + along * c, rr * c - along * s)
    with at(-0.06, 0, -0.12):
        puff([f(1 + w / r) + [p(r + 0.34, -0.02), p(r - 0.04, 0.58), p(r - 0.36, -0.02)] + list(reversed(f(1 - w / r)))], bright_gold(), 0.18, 0.15, back=0.1)
        ball(blue(), 0.24, 0.02, -0.02, -0.34)


@icon("More", kind="action")
def more(small):
    for x in (-0.62, 0, 0.62):
        with at(x, rx=90):
            lathe(rounded([(0, 0), (0.24, 0), (0.27, 0.04), (0.24, 0.12), (0.14, 0.19), (0, 0.21)]), bright_gold())


@icon("Stop", kind="action")
def stop(small):
    eight = lambda r: [[(r * sin(pi / 8 + i * pi / 4), r * cos(pi / 8 + i * pi / 4)) for i in range(8)]]
    shape(eight(0.98), mat("#fff4e0", 0, 0.4, 0.5), 0.16, 0.05)
    puff(eight(0.82), red(), 0.12, 0.3, y=-0.08)
    for turn in (45, -45):
        with at(ry=turn):
            box(mat("#fff4e0", 0, 0.4, 0.4, glow=0.1), 0.20 if small else 0.17, 0.12, 0.98, y=-0.26, bevel=0.04)


@icon("RoadConnection", kind="action")
def paved_road(small):
    """Through green land, towards a hill"""
    puff([circle(0.96)], grass(), 0.22, 0.5, y=0.1)
    puff("M-0.86 0.36 C-0.60 0.62 -0.36 0.66 -0.10 0.42 C0.16 0.72 0.56 0.74 0.84 0.38 C0.60 0.98 -0.58 1.02 -0.86 0.36Z", mat("#9fdcf5", 0, 0.5, 0.2, glow=0.1), 0.06, 0.1, y=-0.12)
    d = "M-0.56 -0.80 C-0.40 -0.36 0.44 -0.30 0.30 0.02 C0.22 0.20 -0.10 0.24 -0.02 0.44 L0.14 0.44 C0.16 0.32 0.62 0.26 0.68 -0.02 C0.74 -0.38 0.24 -0.52 0.36 -0.88Z"
    puff(d, mat("#fff0d2", 0, 0.6, 0.1, dark="#d9bf94"), 0.08, 0.06, y=-0.14)
    dash = mat("#a08058", 0, 0.7)
    for x0, z0, x1, z1 in ((-0.12, -0.74, -0.04, -0.56), (0.16, -0.42, 0.34, -0.28), (0.48, -0.10, 0.44, 0.06)):
        tube([(x0, -0.24, z0), (x1, -0.24, z1)], 0.045, dash, smooth=False)


def shovel():
    tube([(0, 0, -0.30), (0, 0, 0.86)], 0.075, oak())
    tube([(-0.17, 0, 0.90), (0.17, 0, 0.90)], 0.075, oak())
    puff("M-0.24 -0.24 L0.24 -0.24 C0.28 -0.60 0.18 -0.84 0 -0.98 C-0.18 -0.84 -0.28 -0.60 -0.24 -0.24Z", bright_steel(), 0.12, 0.2, y=-0.02, relief=bump(0, -0.4, 0.05, 0.3, 0.05))


@icon("Build", kind="action")
def build(small):
    with at(0, 0.10, 0, ry=40):
        shovel()
    with at(0, -0.28, 0, ry=-40, scale=0.96):
        hammer(small, bright_steel(), oak())


@icon("Repair", kind="action")
def wrench(small):
    with at(ry=45):
        puff("M-0.14 -0.62 L-0.14 0.30 C-0.40 0.42 -0.48 0.78 -0.24 1.02 L-0.24 0.66 L0 0.54 L0.24 0.66 L0.24 1.02 C0.48 0.78 0.40 0.42 0.14 0.30 L0.14 -0.62 C0.26 -0.74 0.26 -1.0 0 -1.02 C-0.26 -1.0 -0.26 -0.74 -0.14 -0.62Z", bright_steel(), 0.16, 0.14)
    with at(0, -0.26, 0, ry=-45, scale=0.94):
        hammer(small, mat("#ff8330", 0.35, 0.34, 0.5, glow=0.08, dark="#e2561a"), oak())


def flame(k=1.0, y=0.0):
    puff([[(x * k, z * k) for x, z in outline("M0.06 0.96 C-0.02 0.60 -0.54 0.34 -0.56 -0.16 C-0.57 -0.60 -0.30 -0.84 0 -0.84 C0.34 -0.84 0.60 -0.58 0.56 -0.16 C0.54 0.06 0.40 0.20 0.36 0.44 C0.22 0.34 0.18 0.24 0.16 0.10 C0.06 0.36 0.20 0.66 0.06 0.96Z")[0]]], mat("#ff7a26", 0, 0.5, 0.2, glow=0.5, dark="#e8321c"), 0.22 * k, 0.3, y=y)
    puff([[(x * k * .56 + 0.02, z * k * .58 - 0.26 * k) for x, z in outline("M0.06 0.96 C-0.02 0.60 -0.54 0.34 -0.56 -0.16 C-0.57 -0.60 -0.30 -0.84 0 -0.84 C0.34 -0.84 0.60 -0.58 0.56 -0.16 C0.54 0.30 0.20 0.50 0.06 0.96Z")[0]]], mat("#ffe06a", 0, 0.5, 0, glow=0.9), 0.1 * k, 0.2, y=y - 0.22 * k)


@icon("Pillage", kind="action")
def torch(small):
    with at(-0.12, 0, -0.18, ry=24):
        tube([(0, 0, -0.86), (0, 0, 0.10)], 0.10, oak())
        lathe([(0.10, -0.02), (0.22, 0.08), (0.26, 0.24), (0.20, 0.26), (0, 0.24)], mat("#6d6a66", 0.7, 0.4))
    with at(0.10, -0.10, 0.38, scale=0.62):
        flame()


@icon("Paradrop", kind="action")
def parachute(small):
    n = 4 if small else 6
    for i in range(n):
        a0, a1 = (-0.94 + 1.88 * i / n, -0.94 + 1.88 * (i + 1) / n)
        top = lambda x: 0.10 + 0.84 * max(0, 1 - (x / 0.96) ** 2) ** 0.5
        steps = [a0 + (a1 - a0) * k / 8 for k in range(9)]
        under = [(a1 + (a0 - a1) * k / 8, 0.10 + 0.10 * sin(pi * k / 8)) for k in range(9)]
        puff([[(x, top(x)) for x in steps] + under], red() if i % 2 else mat("#fff4e0", 0, 0.5, 0.3, dark="#e0d2b4"), 0.14, 0.12)
    for x in (-0.90, -0.34, 0.34, 0.90):
        tube([(x, 0.05, 0.12), (0, 0, -0.52)], 0.022 if small else 0.015, bright_steel(), smooth=False)
    box(oak(), 0.38, 0.36, 0.36, z=-0.70, bevel=0.04)
    box(bright_gold(), 0.40, 0.38, 0.08, z=-0.70, bevel=0.02)


@icon("SetUp", kind="action")
def cannon(small):
    with at(0.04, 0.0, 0.12, ry=66):
        lathe([(0, -0.74), (0.10, -0.78), (0.13, -0.70), (0.10, -0.62), (0.26, -0.58), (0.30, -0.50), (0.26, 0.20), (0.22, 0.70), (0.28, 0.74), (0.28, 0.86), (0.18, 0.88), (0.16, 0.70), (0, 0.70)], bright_gold())
    with at(-0.10, -0.42, -0.34):
        ring(oak(), 0.44, 0.10)
        for i in range(4 if small else 6):
            with at(ry=180 * i / (4 if small else 6)):
                tube([(0, 0, -0.42), (0, 0, 0.42)], 0.045, oak())
        ball(bright_gold(), 0.13, sy=0.8)
    with at(-0.62, 0.05, -0.56, ry=60):
        box(oak(), 0.16, 0.3, 0.9, bevel=0.04)


@icon("Star", kind="action")
def big_star(small):
    star_relief(1.0, bright_gold(), 0)


@icon("Present", kind="action")
def gift(small):
    box(blue(), 1.30, 0.8, 0.90, z=-0.42, bevel=0.05)
    box(blue(), 1.46, 0.92, 0.28, z=0.12, bevel=0.05)
    box(bright_gold(), 0.24, 0.96, 1.22, z=-0.30, bevel=0.03)
    for side in (1, -1):
        puff([[(x * side, z) for x, z in outline("M0 0.28 C0.16 0.62 0.46 0.86 0.64 0.72 C0.78 0.54 0.46 0.32 0 0.28Z")[0]]], bright_gold(), 0.16, 0.12, y=-0.1)
    ball(bright_gold(), 0.13, 0, -0.2, 0.32)


@icon("AddInCapital", kind="action")
def rocket(small):
    with at(ry=28):
        for side in (1, -1):
            puff([[(x * side, z) for x, z in outline("M0.26 -0.10 C0.56 -0.28 0.62 -0.56 0.58 -0.80 L0.22 -0.56Z")[0]]], red(), 0.1, 0.1, y=0.05)
        lathe(rounded([(0, -0.62), (0.20, -0.62), (0.32, -0.20), (0.32, 0.20), (0.24, 0.62), (0.10, 0.90), (0, 1.0)]), mat("#f6f3ec", 0, 0.35, 0.6, dark="#c9c2b4"))
        with at(0, -0.31, 0.22, rx=84):
            lathe([(0, 0), (0.17, 0), (0.17, 0.05), (0.12, 0.05), (0, 0.03)], bright_gold())
            lathe([(0, 0.03), (0.11, 0.03), (0, 0.06)], blue())
        with at(0, 0.05, -0.80, rx=0, scale=0.30):
            with at(ry=180):
                flame()


# What happened

@icon("War", kind="sign")
def war(small):
    def sword():
        puff("M0 0.98 L0.13 0.78 L0.11 -0.34 L-0.11 -0.34 L-0.13 0.78Z", bright_steel(), 0.10, 0.1, relief=lambda x, z: 0.06 * np.maximum(0, 1 - np.abs(x) / 0.1))
        box(bright_gold(), 0.56, 0.16, 0.13, z=-0.40, bevel=0.04)
        tube([(0, 0, -0.44), (0, 0, -0.78)], 0.075, red())
        ball(bright_gold(), 0.12, z=-0.86)
    with at(0, 0.08, 0, ry=42):
        sword()
    with at(0, -0.14, 0, ry=-42):
        sword()


@icon("Diplomacy", kind="sign")
def treaty(small):
    """A treaty with a seal"""
    with at(ry=10):
        shape(rect(-0.56, -0.72, 0.56, 0.72), paper(), 0.06, 0.02)
        for z in (0.74, -0.74):
            tube([(-0.62, -0.04, z), (0.62, -0.04, z)], 0.13, paper(), smooth=False)
            for x in (-0.70, 0.70):
                ball(bright_gold(), 0.12, x, -0.04, z)
        text = mat("#8a6a3c", 0, 0.7)
        for i, z in enumerate((0.40, 0.14) if small else (0.44, 0.27, 0.10, -0.07)):
            tube([(-0.38, -0.06, z), (0.38 if i % 2 == 0 else 0.22, -0.06, z)], 0.05 if small else 0.028, text, smooth=False)
        for x, turn in ((0.12, 12), (0.30, -12)):
            with at(x, -0.07, -0.42, ry=turn):
                shape([[(-0.09, 0), (0.09, 0), (0.10, -0.44), (0, -0.34), (-0.10, -0.44)]], red(), 0.03, 0.01)
        with at(0.20, -0.08, -0.34, rx=90):
            lathe(rounded([(0, 0), (0.28, 0), (0.30, 0.05), (0.24, 0.10), (0.18, 0.06), (0, 0.07)], 3), red())


@icon("CityState", kind="sign")
def small_state(small):
    """A dome with a flag"""
    s = stone()
    box(dark_stone(), 1.70, 0.8, 0.16, z=-0.80, bevel=0.03)
    box(s, 1.46, 0.7, 0.14, z=-0.64, bevel=0.03)
    for x in (-0.54, -0.18, 0.18, 0.54):
        tube([(x, -0.22, -0.60), (x, -0.22, -0.10)], 0.10, s, smooth=False)
    box(black(), 1.2, 0.2, 0.5, z=-0.34, y=0.1, bevel=0.01)
    box(s, 1.46, 0.7, 0.16, z=-0.04, bevel=0.03)
    with at(z=0.04):
        lathe(rounded([(0, 0), (0.50, 0), (0.50, 0.12), (0.46, 0.30), (0.30, 0.50), (0.10, 0.58), (0, 0.59)]), mat("#46b5a8", 0.1, 0.35, 0.6, dark="#237a78"))
    tube([(0, 0, 0.6), (0, 0, 0.98)], 0.035, bright_gold())
    puff("M0.02 0.98 L0.36 0.86 L0.02 0.74Z", red(), 0.05, 0.05)


@icon("Cities", kind="sign")
def town(small):
    house(-0.52, -0.62, 0.52, 0.66, stone(), roof(), 0.2, False)
    house(0.54, -0.62, 0.50, 0.52, paper(), roof(), 0.2, False)
    house(0.02, -0.62, 0.56, 0.96, stone(), mat("#4a8fd0", 0, 0.5, 0.3, dark="#2a5f9c"), 0.05, False)
    box(bright_gold(), 0.12, 0.05, 0.2, 0.02, -0.12, 0.14, bevel=0.02)
    w = dark_stone()
    merlons = [(-0.96, -0.84), (-0.96, -0.18), (-0.72, -0.18), (-0.72, -0.30), (-0.52, -0.30), (-0.52, -0.18), (-0.28, -0.18), (-0.28, -0.30), (0.28, -0.30), (0.28, -0.18), (0.52, -0.18), (0.52, -0.30), (0.72, -0.30), (0.72, -0.18), (0.96, -0.18), (0.96, -0.84)]
    shape([merlons], w, 0.2, 0.03, -0.30)
    shape("M-0.18 -0.84 L-0.18 -0.58 C-0.18 -0.40 0.18 -0.40 0.18 -0.58 L0.18 -0.84Z", black(), 0.04, 0.005, -0.42)


@icon("Question", kind="sign")
def question(small):
    puff("M-0.52 0.36 C-0.52 0.74 -0.24 0.96 0.06 0.94 C0.42 0.92 0.62 0.66 0.58 0.36 C0.54 0.02 0.18 -0.04 0.18 -0.36 L-0.16 -0.36 C-0.16 0.08 0.20 0.12 0.22 0.38 C0.22 0.52 0.14 0.60 0.02 0.60 C-0.12 0.60 -0.20 0.50 -0.20 0.36Z", bright_gold(), 0.20, 0.16)
    ball(bright_gold(), 0.20, 0.01, 0, -0.72, sy=0.8)


@icon("Quest", kind="sign")
def quest(small):
    """A map with a way to a cross"""
    p = paper()
    for x0, x1, tip in ((-0.94, -0.32, 0.10), (-0.32, 0.32, -0.10), (0.32, 0.94, 0.10)):
        a, b = (0.0, tip) if tip > 0 else (-tip, 0.0)
        shape([[(x0, -0.70 + a), (x1, -0.70 + b), (x1, 0.66 + b), (x0, 0.66 + a)]], p if tip > 0 else mat("#ecd9a2", 0, 0.55, 0.1, dark="#d0b176"), 0.08, 0.02)
    way = mat("#8a5a2c", 0, 0.6)
    for x, z in ((-0.72, -0.34), (-0.52, -0.08), (-0.24, 0.02), (0.02, -0.08), (0.24, 0.04)):
        ball(way, 0.085 if small else 0.06, x, -0.07, z, sy=0.5)
    for turn in (45, -45):
        with at(0.56, -0.08, 0.34, ry=turn):
            box(red(), 0.13, 0.08, 0.50, bevel=0.03)


@icon("Spy", kind="sign")
def spy(small):
    coat, cloth = mat("#5c6b8c", 0, 0.5, 0.4, dark="#36415c"), mat("#7687aa", 0, 0.5, 0.4, dark="#4a5674")
    figure(coat, mat("#ffdcae", 0, 0.45, 0.4, dark="#e0a56e"), small, cap=cloth, trim=red())
    shape(rect(-0.31, 0.38, 0.31, 0.52), black(), 0.05, 0.02, -0.43)
    for x in (-0.13, 0.13):
        ball(mat("#fff4e0", 0, 0.4, glow=0.5), 0.05, x, -0.47, 0.45, sy=0.4)


@icon("Fire", kind="sign")
def fire(small):
    flame()


@icon("Terrains", kind="sign")
def mountains(small):
    """A summit in a green valley with a river"""
    def peak(x, z, h, w, y, rock, snow=True):
        left, right = mat(rock[0], 0, 0.7), mat(rock[1], 0, 0.7)
        from kit import _mesh
        _mesh([(x - w, y, z), (x, y - 0.4, z), (x + w, y, z), (x, y, z + h)], [(0, 1, 3)], left, smooth=False)
        _mesh([(x - w, y, z), (x, y - 0.4, z), (x + w, y, z), (x, y, z + h)], [(1, 2, 3)], right, smooth=False)
        if snow:
            k = 0.38
            zig = [(x - w * k, y - 0.03, z + h * (1 - k)), (x - w * k * .45, y - 0.2, z + h * (1 - k * 1.25)), (x, y - 0.4 * k - 0.05, z + h * (1 - k * .8)), (x + w * k * .5, y - 0.2, z + h * (1 - k * 1.3)), (x + w * k, y - 0.03, z + h * (1 - k)), (x, y - 0.02, z + h * 1.01)]
            _mesh(zig, [(0, 1, 5), (1, 2, 5)], mat("#ffffff", 0, 0.5, glow=0.15), smooth=False)
            _mesh(zig, [(2, 3, 5), (3, 4, 5)], mat("#c9dcf0", 0, 0.5, glow=0.05), smooth=False)
    peak(-0.42, -0.50, 1.02, 0.60, 0.5, ("#b9a48c", "#7f6d5c"))
    peak(0.24, -0.50, 1.44, 0.76, 0.3, ("#c8b49a", "#85715e"))
    ground(grass(), -0.74, 1.0, 0.22)
    puff("M0.10 -0.42 C-0.20 -0.50 0.20 -0.60 -0.10 -0.68 C-0.30 -0.74 -0.36 -0.82 -0.34 -0.90 L0.10 -0.90 C0.12 -0.80 0.36 -0.72 0.30 -0.60 C0.26 -0.52 0.10 -0.50 0.10 -0.42Z", mat("#4bb4ff", 0, 0.25, 0.6, glow=0.1), 0.03, 0.05, y=-0.36)
    for x, z, k in ((-0.70, -0.62, 1.1), (0.66, -0.66, 1.2)) if small else ((-0.74, -0.60, 0.9), (-0.50, -0.68, 1.0), (0.58, -0.64, 1.1), (0.80, -0.58, 0.8)):
        with at(x, -0.36, z, scale=k):
            for i, r in enumerate((0.20, 0.16, 0.11)):
                with at(z=0.10 + i * 0.13):
                    lathe([(0, 0), (r, 0), (0, 0.24)], mat("#2f8a3c", 0, 0.6, 0.1, dark="#1f6a34"), sharp=60)


@icon("Ruins", kind="sign")
def ruins(small):
    s = stone()
    for x, h in ((-0.60, 1.42), (0.0, 0.86), (0.60, 1.20)):
        box(s, 0.46, 0.5, 0.14, x=x, z=-0.72, bevel=0.03)
        shape([[(x - 0.17, -0.66), (x + 0.17, -0.66), (x + 0.16, -0.66 + h * (.86 if x else 1)), (x + 0.02, -0.66 + h * .92), (x - 0.16, -0.66 + h)]], s, 0.3, 0.06)
        for d in (-0.07, 0.06):
            tube([(x + d, -0.16, -0.60), (x + d, -0.16, -0.70 + h * .82)], 0.022, dark_stone(), smooth=False)
    with at(-0.60, 0, 0.82):
        box(s, 0.50, 0.5, 0.16, bevel=0.03)
    ground(grass(), -0.88)
    leaf(sprout(), 0.10, 0.16, 30, 0.34, 0.2, -0.2)
    leaf(sprout(), 0.02, 0.14, -46, 0.30, 0.18, -0.2)


@icon("Barbarians", kind="sign")
def barbarians(small):
    for side in (1, -1):
        tube([(side * 0.42, 0.05, 0.10, 1.5), (side * 0.78, 0, 0.24, 1.25), (side * 0.90, -0.05, 0.58, .8), (side * 0.78, -0.1, 0.92, .15)], 0.13, mat("#fff0cf", 0, 0.4, 0.5, dark="#cfae78"))
    with at(z=-0.10, rx=6):
        lathe(rounded([(0, -0.10), (0.56, -0.10), (0.58, 0.05), (0.54, 0.34), (0.34, 0.62), (0, 0.74)]), mat("#c9803c", 0.7, 0.34, glow=0.04))
        lathe([(0.56, -0.20), (0.64, -0.18), (0.64, 0.02), (0.56, 0.04)], bright_steel())
    puff("M-0.10 0.06 L0.10 0.06 L0.12 -0.42 L0 -0.56 L-0.12 -0.42Z", bright_steel(), 0.06, 0.06, y=-0.58)
    puff("M-0.50 -0.22 C-0.52 -0.60 -0.24 -0.92 0 -0.96 C0.24 -0.92 0.52 -0.60 0.50 -0.22Z", mat("#b5562a", 0, 0.7, 0.1, dark="#7e3418"), 0.26, 0.3, relief=lambda x, z: 0.03 * np.sin(x * 26))
    for x in (-0.25, 0.25):
        ball(ink(), 0.10, x, -0.42, -0.20, sy=0.4, sz=0.7)


@icon("Policies", kind="sign")
def quill(small):
    k = 1.5 if small else 1
    with at(0.04, 0, 0.04, ry=36):
        puff([[(x * k, z) for x, z in outline("M0 1.02 C0.30 0.80 0.34 0.30 0.20 -0.10 L0.08 -0.34 L0 -0.40 L-0.08 -0.34 L-0.18 -0.14 L-0.08 -0.02 L-0.24 0.08 C-0.32 0.44 -0.22 0.80 0 1.02Z")[0]]], mat("#fbfaf4", 0, 0.5, 0.2, dark="#b7cbe0"), 0.12, 0.16, relief=lambda x, z: -0.02 * np.sin((np.abs(x) * 1.4 + z) * 40) * (0 if small else 1))
        tube([(0, -0.15, 0.80, .4), (0, -0.15, -0.30), (0, -0.05, -0.92, .5)], 0.05 * k, bright_gold())
    if small:
        return
    puff("M-0.90 -0.80 C-0.60 -0.70 -0.40 -0.96 -0.10 -0.86 C0.20 -0.76 0.40 -0.96 0.74 -0.82 C0.40 -0.74 0.20 -0.66 -0.10 -0.74 C-0.40 -0.84 -0.60 -0.62 -0.90 -0.80Z", bright_gold(), 0.05, 0.05)


@icon("Lens", kind="sign")
def magnifier(small):
    with at(0.10, 0, 0.14):
        with at(ry=-45 + 180):
            tube([(0, 0, 0.60), (0, 0, 1.10)], 0.13, oak())
            with at(z=0.62):
                lathe([(0.10, -0.08), (0.15, -0.05), (0.15, 0.08), (0.10, 0.1)], bright_gold())
        ring(bright_gold(), 0.56, 0.11)
        with at(rx=90):
            lathe(rounded([(0, 0), (0.50, 0), (0.42, 0.08), (0.2, 0.13), (0, 0.14)]), mat("#8fd0f5", 0, 0.12, 0.8, glow=0.25, dark="#3f8fcc"))
        with at(-0.20, -0.20, 0.22, ry=45):
            ball(mat("#ffffff", 0, 0.2, glow=1.2), 1, sx=0.17, sy=0.03, sz=0.07)


@icon("Undo", kind="sign")
def undo(small):
    r, w = 0.56, 0.15
    a0, a1 = radians(150), radians(-70)
    arc = [(r * sin(a0 + (a1 - a0) * i / 30), r * cos(a0 + (a1 - a0) * i / 30)) for i in range(31)]
    f = lambda k: [(x * k, z * k) for x, z in arc]
    c, s = cos(a1), sin(a1)
    p = lambda rr, along: (rr * s - along * c, rr * c + along * s)
    with at(0.10, 0, 0):
        puff([f(1 + w / r) + [p(r + 0.32, -0.02), p(r, 0.58), p(r - 0.34, -0.02)] + list(reversed(f(1 - w / r)))], bright_gold(), 0.16, 0.15, back=0.1)


@icon("Crown", kind="sign")
def crown(small):
    g = bright_gold()
    puff("M-0.72 -0.50 L-0.90 0.42 L-0.44 0.02 L0 0.74 L0.44 0.02 L0.90 0.42 L0.72 -0.50Z", g, 0.20, 0.2)
    for x, z in ((-0.90, 0.48), (0, 0.80), (0.90, 0.48)):
        ball(g, 0.14, x, -0.05, z)
    box(g, 1.52, 0.3, 0.20, z=-0.58, y=-0.12, bevel=0.06)
    for x, m in ((-0.40, blue()), (0, red()), (0.40, blue())):
        ball(m, 0.14, x, -0.24, -0.20 if x == 0 else -0.26, sy=0.5)


# What is built on the land

@icon("Farm", kind="land")
def farm(small):
    """A barn"""
    r = mat("#e04a34", 0, 0.5, 0.3, dark="#a82a20")
    shape("M-0.70 -0.76 L-0.70 0.24 L-0.44 0.66 L0 0.92 L0.44 0.66 L0.70 0.24 L0.70 -0.76Z", r, 0.4, 0.03)
    white = mat("#fff4e0", 0, 0.5, 0.2)
    tube([(-0.84, -0.22, 0.12), (-0.50, -0.22, 0.66), (0, -0.22, 0.94), (0.50, -0.22, 0.66), (0.84, -0.22, 0.12)], 0.08, white, smooth=False)
    shape(rect(-0.34, -0.76, 0.34, -0.06), white, 0.06, 0.01, -0.22)
    shape(rect(-0.25, -0.76, 0.25, -0.15), r, 0.06, 0.01, -0.27)
    for a, b in (((-0.25, -0.76), (0.25, -0.15)), ((-0.25, -0.15), (0.25, -0.76))):
        tube([(a[0], -0.32, a[1]), (b[0], -0.32, b[1])], 0.04, white, smooth=False)
    ball(black(), 0.15, 0, -0.22, 0.38, sy=0.3)
    ground(grass(), -0.86)


@icon("Mine", kind="land")
def mine(small):
    """The mouth of a gallery with a pick before it"""
    puff("M-0.96 -0.78 C-0.90 -0.10 -0.56 0.62 0 0.72 C0.56 0.62 0.90 -0.10 0.96 -0.78Z", mat("#b09c82", 0, 0.8, dark="#6f604f"), 0.35, 0.4, relief=lambda x, z: 0.04 * np.sin(x * 11 + z * 7))
    shape("M-0.42 -0.78 L-0.42 -0.10 C-0.42 0.30 0.42 0.30 0.42 -0.10 L0.42 -0.78Z", ink(), 0.05, 0.01, -0.40)
    for x in (-0.46, 0.46):
        box(oak(), 0.16, 0.2, 0.86, x=x, y=-0.44, z=-0.36, bevel=0.03)
    box(oak(), 1.20, 0.22, 0.18, z=0.14, y=-0.46, bevel=0.03)
    with at(0.10, -0.62, -0.20, ry=38):
        tube([(0, 0, -0.76), (0, 0, 0.56)], 0.075, mat("#d99a55", 0, 0.5, 0.3))
        puff("M-0.72 0.28 C-0.40 0.66 0.40 0.66 0.72 0.28 C0.40 0.46 -0.40 0.46 -0.72 0.28Z", bright_steel(), 0.10, 0.08, y=-0.06)


def fence(y=-0.5, z=-0.62):
    for x in (-0.80, -0.27, 0.27, 0.80):
        box(oak(), 0.14, 0.12, 0.66, x=x, y=y, z=z, bevel=0.04)
    for d in (0.14, -0.14):
        box(mat("#d99a55", 0, 0.5, 0.3), 1.84, 0.10, 0.12, y=y - 0.10, z=z + d, bevel=0.03)


@icon("Pasture", kind="land")
def pasture(small):
    """A cow behind a fence"""
    hide, patch = mat("#fff6e6", 0, 0.55, 0.2, dark="#d8c4a2"), mat("#8f5228", 0, 0.55, 0.2)
    for side in (1, -1):
        tube([(side * 0.24, 0, 0.62), (side * 0.52, 0, 0.72), (side * 0.56, -0.05, 0.96, .3)], 0.08, mat("#ffe9b8", 0, 0.4, 0.4))
        puff([[(x * side, z) for x, z in outline("M0.32 0.54 C0.60 0.66 0.86 0.52 0.88 0.34 C0.66 0.24 0.42 0.30 0.32 0.42Z")[0]]], patch, 0.1, 0.12, y=0.05)
    puff("M-0.40 0.66 C-0.20 0.80 0.20 0.80 0.40 0.66 C0.48 0.30 0.36 0.00 0.32 -0.34 C0.20 -0.60 -0.20 -0.60 -0.32 -0.34 C-0.36 0.00 -0.48 0.30 -0.40 0.66Z", hide, 0.32, 0.3)
    puff("M-0.40 0.64 C-0.30 0.74 -0.10 0.76 -0.08 0.60 C-0.06 0.36 -0.14 0.16 -0.36 0.20Z", patch, 0.12, 0.12, y=-0.24)
    puff("M-0.36 -0.12 C-0.30 0.04 0.30 0.04 0.36 -0.12 C0.40 -0.52 -0.40 -0.52 -0.36 -0.12Z", mat("#f5b39a", 0, 0.5, 0.3, dark="#d8866e"), 0.14, 0.15, y=-0.28)
    for x in (-0.14, 0.14):
        ball(ink(), 0.055, x, -0.44, -0.14, sy=0.5)
        ball(ink(), 0.075, x * 1.7, -0.36, 0.26, sy=0.5)
    fence()


@icon("Plantation", kind="land")
def plantation(small):
    for x, z, k in ((-0.62, -0.60, 0.72), (0.62, -0.60, 0.72), (0, -0.62, 1.0)):
        with at(x, -0.1 if x == 0 else 0.15, z, scale=k):
            tube([(0, 0, 0), (0, 0, 1.1)], 0.05, sprout())
            for h, l in ((0.16, 0.52), (0.52, 0.46)):
                for side in (1, -1):
                    leaf(sprout(), 0, h, side * 56, l, l * 0.56, -0.04)
            leaf(sprout(), 0, 0.86, 0, 0.62, 0.34, -0.06)
            for a in ((-0.12, 0.72), (0.13, 0.66)):
                ball(red(), 0.10, a[0], -0.2, a[1])
    ground(mat("#a06a3c", 0, 0.8, dark="#6f4423"), -0.74, h=0.16)


@icon("Camp", kind="land")
def camp(small):
    hide = mat("#e8c48a", 0, 0.65, 0.1, dark="#b08348")
    for s in (1, -1):
        tube([(s * 0.10, 0.1, 0.60), (-s * 0.16, 0.1, 0.96)], 0.045, oak(), smooth=False)
    puff("M0 0.74 C0.24 0.20 0.56 -0.34 0.92 -0.74 L-0.92 -0.74 C-0.56 -0.34 -0.24 0.20 0 0.74Z", hide, 0.40, 0.5)
    puff("M0 0.30 C0.06 -0.10 0.20 -0.44 0.36 -0.74 L-0.36 -0.74 C-0.20 -0.44 -0.06 -0.10 0 0.30Z", ink(), 0.02, 0.1, y=-0.52)
    puff("M0.02 0.34 C0.10 -0.10 0.24 -0.44 0.40 -0.74 L0.66 -0.74 C0.40 -0.40 0.16 -0.04 0.02 0.34Z", red(), 0.08, 0.1, y=-0.50)
    ground(grass(), -0.88)


@icon("Quarry", kind="land")
def quarry(small):
    with at(0, 0.1, -0.1, rx=16, rz=0):
        for x, z in ((-0.50, -0.46), (0.50, -0.46), (0, 0.10)):
            with at(x, 0, z, rz=18):
                box(stone(), 0.88, 0.70, 0.50, bevel=0.05)
    with at(0.26, -0.75, 0.10, ry=36, scale=0.92):
        tube([(0, 0, -0.86), (0, 0, 0.62)], 0.075, oak())
        puff("M-0.70 0.34 C-0.40 0.74 0.40 0.74 0.70 0.34 C0.40 0.54 -0.40 0.54 -0.70 0.34Z", bright_steel(), 0.10, 0.08, y=-0.06)


@icon("Lumber mill", kind="land")
def lumber(small):
    """Logs, and an axe in the uppermost"""
    bark, cutface = mat("#8a5a30", 0, 0.75, dark="#5e3a1c"), mat("#f0c88c", 0, 0.6, 0.1)
    for x, z in ((-0.50, -0.56), (0.50, -0.56), (0, 0.02)):
        with at(x, -0.1, z, rx=90):
            lathe([(0, -0.3), (0.43, -0.3), (0.43, 0.28), (0.38, 0.30), (0, 0.30)], bark)
            lathe([(0, 0.29), (0.36, 0.29), (0.35, 0.32), (0, 0.33)], cutface)
        for r in ((0.20,) if small else (0.26, 0.15, 0.06)):
            ring(mat("#c08a4c", 0, 0.6), r, 0.018 if not small else 0.03, x, -0.43, z)
    with at(0.34, -0.15, 0.50, ry=-34):
        axe()


def axe():
    tube([(0, 0, -0.50), (0, 0, 0.62)], 0.07, mat("#d99a55", 0, 0.5, 0.3))
    puff("M-0.06 0.62 L0.10 0.62 L0.10 0.26 L-0.06 0.26 C-0.20 0.24 -0.36 0.12 -0.46 0.00 C-0.60 0.26 -0.60 0.62 -0.46 0.88 C-0.36 0.76 -0.20 0.64 -0.06 0.62Z", bright_steel(), 0.10, 0.14, y=-0.05)


@icon("Trading post", kind="land")
def market(small):
    for x in (-0.72, 0.72):
        box(oak(), 0.11, 0.14, 1.3, x=x, z=-0.20, bevel=0.02)
    box(oak(), 1.60, 0.4, 0.46, z=-0.60, y=-0.1, bevel=0.03)
    box(mat("#d99a55", 0, 0.5, 0.3), 1.74, 0.5, 0.12, z=-0.34, y=-0.12, bevel=0.03)
    for x, m in ((-0.44, red()), (0, bright_gold()), (0.44, sprout())):
        ball(m, 0.20, x, -0.24, -0.16)
    n = 5
    for i in range(n):
        x0, x1 = -0.92 + 1.84 * i / n, -0.92 + 1.84 * (i + 1) / n
        m = (x0 + x1) / 2
        puff([[(x0 * .80, 0.86), (x1 * .80, 0.86), (x1, 0.36), (x1 * .98, 0.26)] + [(m + (x1 - x0) / 2 * cos(a), 0.28 - 0.12 * sin(a)) for a in np.linspace(0.3, pi - 0.3, 7)] + [(x0 * .98, 0.26), (x0, 0.36)]],
             red() if i % 2 == 0 else mat("#fff4e0", 0, 0.5, 0.3, dark="#e6d6b4"), 0.12, 0.1, y=-0.3)


@icon("Fishing Boats", kind="land")
def fishing(small):
    tube([(0.02, 0, -0.44), (0.02, 0, 0.94)], 0.06, oak(), smooth=False)
    puff("M0.10 0.86 C0.60 0.56 0.76 0.10 0.76 -0.24 L0.10 -0.24Z", mat("#fff6e2", 0, 0.55, 0.2, dark="#dcc79c"), 0.18, 0.3)
    puff("M-0.06 0.70 C-0.34 0.40 -0.50 0.06 -0.54 -0.24 L-0.06 -0.24Z", red(), 0.14, 0.25)
    puff("M-0.92 -0.32 C-0.40 -0.40 0.40 -0.40 0.92 -0.32 C0.84 -0.62 0.62 -0.78 0.40 -0.80 L-0.46 -0.80 C-0.70 -0.76 -0.86 -0.56 -0.92 -0.32Z", oak(), 0.30, 0.25, y=-0.1)
    tube([(-0.86, -0.42, -0.38), (0, -0.46, -0.45), (0.86, -0.42, -0.38)], 0.045, bright_gold())
    puff("M-1.0 -0.74 C-0.74 -0.62 -0.60 -0.62 -0.40 -0.74 C-0.20 -0.62 0 -0.62 0.20 -0.74 C0.40 -0.62 0.60 -0.62 0.76 -0.72 L1.0 -0.68 C0.98 -0.90 0.70 -0.98 0 -0.98 C-0.70 -0.98 -0.98 -0.92 -1.0 -0.74Z", blue(), 0.16, 0.12, y=-0.38)


@icon("Oil well", kind="land")
def oil(small):
    """A derrick"""
    s = bright_steel()
    k = 1.4 if small else 1
    for x in (-1, 1):
        tube([(x * 0.58, 0, -0.76), (x * 0.14, 0, 0.62)], 0.055 * k, s, smooth=False)
    levels = (-0.76, -0.28, 0.16, 0.56) if not small else (-0.76, -0.14, 0.5)
    half = lambda z: 0.58 - 0.44 * (z + 0.76) / 1.38
    for a, b in zip(levels, levels[1:]):
        tube([(-half(a), 0, a), (half(b), 0, b)], 0.034 * k, s, smooth=False)
        tube([(half(a), 0, a), (-half(b), 0, b)], 0.034 * k, s, smooth=False)
        tube([(-half(b), 0, b), (half(b), 0, b)], 0.034 * k, s, smooth=False)
    box(red(), 0.50, 0.4, 0.16, z=0.70, bevel=0.03)
    puff("M0 0.42 C0.20 0.10 0.28 -0.02 0.28 -0.18 C0.28 -0.36 0.14 -0.46 0 -0.46 C-0.14 -0.46 -0.28 -0.36 -0.28 -0.18 C-0.28 -0.02 -0.20 0.10 0 0.42Z", black(), 0.2, 0.2, y=-0.2)
    ball(mat("#ffffff", 0, 0.3, glow=0.9), 0.05, -0.10, -0.42, -0.10, sy=0.4, sz=1.7)
    box(dark_stone(), 1.70, 0.6, 0.16, z=-0.84, bevel=0.03)


@icon("Offshore Platform", kind="land")
def platform(small):
    for x in (-0.56, 0.56):
        tube([(x, 0, -0.80), (x, 0, -0.10)], 0.11, mat("#ffb52e", 0, 0.45, 0.4, dark="#d9821a"), smooth=False)
    tube([(-0.56, 0, -0.70), (0.56, 0, -0.16)], 0.05, bright_steel(), smooth=False)
    tube([(0.56, 0, -0.70), (-0.56, 0, -0.16)], 0.05, bright_steel(), smooth=False)
    box(bright_steel(), 1.70, 0.6, 0.20, z=-0.02, bevel=0.03)
    box(red(), 0.60, 0.5, 0.40, x=-0.46, z=0.28, bevel=0.03)
    for x in (-1, 1):
        tube([(0.36 + x * 0.26, 0, 0.08), (0.36 + x * 0.07, 0, 0.92)], 0.05, bright_steel(), smooth=False)
    for z in (0.30, 0.56):
        tube([(0.18, 0, z), (0.54, 0, z)], 0.035, bright_steel(), smooth=False)
    ball(mat("#ffd24a", 0, 0.4, glow=0.8), 0.10, 0.36, 0, 0.96)
    puff("M-1.0 -0.66 C-0.74 -0.54 -0.60 -0.54 -0.40 -0.66 C-0.20 -0.54 0 -0.54 0.20 -0.66 C0.40 -0.54 0.60 -0.54 0.76 -0.64 L1.0 -0.60 C0.98 -0.86 0.70 -0.96 0 -0.96 C-0.70 -0.96 -0.98 -0.88 -1.0 -0.66Z", blue(), 0.16, 0.12, y=-0.2)


@icon("Railroad", kind="land")
def rails(small):
    n = 4 if small else 6
    for i in range(n):
        t = i / (n - 1)
        z, w = -0.84 + 1.66 * t ** 0.86, 0.90 - 0.50 * t
        box(oak(), w * 2, 0.2, 0.19 - 0.08 * t, z=z, bevel=0.03)
    for side in (1, -1):
        tube([(side * 0.60, -0.14, -0.96, 1.2), (side * 0.24, -0.14, 0.92, .6)], 0.075, bright_steel(), smooth=False)


@icon("Road", kind="land")
def road_on_land(small):
    paved_road(small)


def tower(w, z0, z1, material, x=0.0, y=0.0, d=0.5):
    b, m = w * .62, (z1 - z0) * .2
    shape([[(x - w * .5, z0), (x + w * .5, z0), (x + w * .5, z1 - m * 1.3), (x + b, z1 - m), (x + b, z1), (x + b * .55, z1), (x + b * .55, z1 - m * .5), (x + b * .22, z1 - m * .5), (x + b * .22, z1), (x - b * .22, z1), (x - b * .22, z1 - m * .5), (x - b * .55, z1 - m * .5), (x - b * .55, z1), (x - b, z1), (x - b, z1 - m), (x - w * .5, z1 - m * 1.3)]], material, d, 0.04, y)


@icon("Fort", kind="land")
def fort(small):
    tower(1.24, -0.86, 0.90, stone())
    shape("M-0.24 -0.86 L-0.24 -0.36 C-0.24 -0.08 0.24 -0.08 0.24 -0.36 L0.24 -0.86Z", black(), 0.06, 0.01, -0.26)
    box(black(), 0.13, 0.06, 0.32, z=0.18, y=-0.26, bevel=0.03)


@icon("Citadel", kind="land")
def citadel(small):
    tower(0.72, -0.60, 0.72, stone(), 0, 0.3)
    tube([(0, 0.3, 0.7), (0, 0.3, 1.0)], 0.03, bright_gold())
    puff("M0.02 1.0 L0.40 0.88 L0.02 0.76Z", red(), 0.05, 0.05, y=0.3)
    for x in (-0.68, 0.68):
        tower(0.50, -0.86, 0.34, dark_stone(), x)
    shape(rect(-0.50, -0.86, 0.50, -0.20), stone(), 0.4, 0.03)
    shape("M-0.22 -0.86 L-0.22 -0.52 C-0.22 -0.28 0.22 -0.28 0.22 -0.52 L0.22 -0.86Z", black(), 0.06, 0.01, -0.22)


def temple(top, columns=4):
    s = stone()
    box(dark_stone(), 1.84, 0.8, 0.14, z=-0.82, bevel=0.03)
    box(s, 1.62, 0.7, 0.12, z=-0.68, bevel=0.03)
    box(black(), 1.3, 0.2, 0.7, z=-0.28, y=0.15, bevel=0.01)
    for i in range(columns):
        x = -0.62 + 1.24 * i / (columns - 1)
        tube([(x, -0.2, -0.64), (x, -0.2, 0.10)], 0.11, s, smooth=False)
    box(s, 1.62, 0.7, 0.16, z=0.16, bevel=0.03)
    shape([[(-0.92, 0.24), (0.92, 0.24), (0, 0.82)]], top, 0.6, 0.05)


@icon("Academy", kind="land")
def academy(small):
    temple(blue(), 3 if small else 4)
    with at(0, -0.36, 0.42):
        star_relief(0.17, bright_gold(), 0)


@icon("Customs house", kind="land")
def customs(small):
    temple(roof(), 3 if small else 4)
    with at(0, -0.34, 0.42, rx=90):
        coin(0.19, 0.06, 20, bright_gold())


@icon("Holy site", kind="land")
def holy(small):
    """A candle-lit shrine"""
    s = stone()
    shape([outline("M-0.72 -0.80 L-0.72 0.10 C-0.70 0.60 -0.30 0.80 0 0.96 C0.30 0.80 0.70 0.60 0.72 0.10 L0.72 -0.80Z")[0], outline("M-0.46 -0.80 L-0.46 0.04 C-0.44 0.36 -0.20 0.50 0 0.60 C0.20 0.50 0.44 0.36 0.46 0.04 L0.46 -0.80Z")[0]], s, 0.5, 0.05)
    shape(rect(-0.5, -0.8, 0.5, 0.45), mat("#2f4a78", 0, 0.7), 0.04, 0.01, 0.2)
    with at(0, -0.05, -0.80):
        lathe([(0, 0), (0.26, 0), (0.26, 0.10), (0.15, 0.14), (0.15, 0.62), (0, 0.62)], mat("#fff4e0", 0, 0.5, 0.3, soft=0.2))
    with at(0, -0.10, 0.10, scale=0.36):
        flame()
    box(dark_stone(), 1.80, 0.6, 0.14, z=-0.86, bevel=0.03)


@icon("Manufactory", kind="land")
def factory(small):
    brick = mat("#d0654a", 0, 0.6, 0.1, dark="#96382a")
    for x, h in ((0.36, 0.86), (0.70, 0.66)):
        with at(x, 0.1, -0.2):
            lathe([(0, 0), (0.15, 0), (0.11, h), (0.15, h), (0.15, h + 0.10), (0, h + 0.10)], brick)
    smoke = mat("#e9e6e0", 0, 0.8, 0, dark="#b8b2a8")
    for x, z, r in ((0.30, 0.86, 0.15), (0.08, 0.92, 0.18), (0.68, 0.64, 0.13)):
        ball(smoke, r, x, 0.1, z)
    shape([[(-0.90, -0.80), (0.90, -0.80), (0.90, -0.10), (0.16, -0.10), (0.16, 0.16), (-0.36, -0.10), (-0.36, 0.16), (-0.90, -0.10)]], brick, 0.5, 0.03)
    for x in (-0.60, -0.10, 0.44):
        box(mat("#ffe08a", 0, 0.4, glow=0.7), 0.30, 0.06, 0.26, x=x, z=-0.44, y=-0.26, bevel=0.02)
    box(dark_stone(), 1.96, 0.6, 0.12, z=-0.86, bevel=0.03)


@icon("Landmark", kind="land")
def landmark(small):
    """A triumphal arch"""
    s = stone()
    shape([outline("M-0.84 -0.80 L-0.84 0.60 L0.84 0.60 L0.84 -0.80 L0.34 -0.80 L0.34 -0.06 C0.34 0.34 -0.34 0.34 -0.34 -0.06 L-0.34 -0.80Z")[0]], s, 0.5, 0.04)
    box(s, 1.84, 0.66, 0.14, z=0.52, bevel=0.03)
    box(s, 1.56, 0.5, 0.26, z=0.72, bevel=0.03)
    box(bright_gold(), 0.90, 0.06, 0.10, z=0.72, y=-0.27, bevel=0.02)
    box(dark_stone(), 1.90, 0.62, 0.12, z=-0.84, bevel=0.03)


@icon("Moai", kind="land")
def moai(small):
    s = mat("#b7a78e", 0, 0.8, dark="#75664f")
    puff("M-0.44 0.90 C-0.20 0.98 0.20 0.98 0.44 0.90 C0.56 0.40 0.50 -0.20 0.46 -0.50 C0.40 -0.80 -0.40 -0.80 -0.46 -0.50 C-0.50 -0.20 -0.56 0.40 -0.44 0.90Z", s, 0.40, 0.3,
         relief=total(bump(0, 0.10, 0.12, 0.42, 0.26), bump(0, 0.52, 0.44, 0.10, 0.18), bump(0, -0.44, 0.24, 0.07, 0.12), bump(-0.24, 0.30, 0.13, 0.10, -0.12), bump(0.24, 0.30, 0.13, 0.10, -0.12)))
    ground(grass(), -0.84)


@icon("Polder", kind="land")
def windmill(small):
    with at(z=-0.80):
        lathe([(0, 0), (0.46, 0), (0.30, 0.96), (0, 0.96)], mat("#fff0d8", 0, 0.6, 0.1, dark="#d4b98e"))
        lathe([(0, 0.94), (0.36, 0.94), (0.20, 1.18), (0, 1.26)], roof())
    shape(rect(-0.12, -0.80, 0.12, -0.42), oak(), 0.06, 0.02, -0.46)
    with at(0, -0.52, 0.26):
        for i in range(4):
            with at(ry=45 + 90 * i):
                tube([(0, 0, 0), (0, 0, 0.90)], 0.035, oak(), smooth=False)
                shape(rect(0.03, 0.22, 0.27, 0.90), mat("#fffaf0", 0, 0.5, 0.2), 0.04, 0.01)
        ball(bright_gold(), 0.10)
    ground(blue(), -0.86)


@icon("Terrace farm", kind="land")
def terraces(small):
    for i, (w, z) in enumerate(((0.96, -0.70), (0.72, -0.28), (0.46, 0.14))):
        with at(0, 0.25 * i, z, rx=20):
            lathe([(0, -0.16), (w, -0.16), (w, 0.10), (0, 0.10)], mat("#c49a66", 0, 0.8, dark="#8a6238"))
            lathe([(0, 0.09), (w * .95, 0.09), (w * .95, 0.17), (0, 0.17)], grass())
    with at(0, 0.3, 0.30, scale=0.62):
        ear(3, 0.135, 0.215, mat("#ffd052", 0.1, 0.38, 0.4, glow=0.08, dark="#f0a42a"), sprout(), False)


@icon("Remove Forest", kind="land")
def remove_forest(small):
    with at(0, 0.1, -0.52, rx=22):
        lathe([(0, -0.34), (0.62, -0.34), (0.52, -0.16), (0.48, 0.20), (0, 0.20)], mat("#8a5a30", 0, 0.75, dark="#5e3a1c"))
        lathe([(0, 0.19), (0.46, 0.19), (0.45, 0.24), (0, 0.24)], mat("#f0c88c", 0, 0.6, 0.1))
    with at(0.22, -0.55, 0.22, ry=30, scale=1.08):
        axe()


@icon("Remove Marsh", kind="land")
def remove_marsh(small):
    puff("M-0.94 -0.56 C-0.90 -0.24 0.90 -0.24 0.94 -0.56 C0.90 -0.92 -0.90 -0.92 -0.94 -0.56Z", blue(), 0.12, 0.25)
    for x, h in ((-0.70, 0.62), (-0.48, 0.80), (0.66, 0.70)):
        tube([(x, -0.1, -0.60), (x, -0.1, h - 0.3)], 0.04, sprout())
        ball(mat("#9a5a2a", 0, 0.7), 0.09, x, -0.1, h - 0.24, sz=2.0)
    with at(0.06, -0.4, 0.10, ry=20, scale=0.92):
        shovel()


@icon("Remove Road", kind="land")
def remove_road(small):
    with at(scale=0.84):
        paved_road(small)
    ring(red(), 0.84, 0.13, y=-0.35)
    with at(0, -0.35, 0, ry=-45):
        box(red(), 0.22, 0.14, 1.60, bevel=0.05)
