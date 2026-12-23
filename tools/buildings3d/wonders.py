"""World wonders after the real monuments (or what is known of lost ones). Each stands within 0.20 of its middle in every direction."""
import functools
import math
import numpy as np
from mesh import Model, Paint, STOREY, FOOT, WALL, ROOF, NATION1, NATION2
import cultures
import houses
import roman
from cultures import (BLUE, BRICK, COPPER, FIELD, GREY, GREYTILE, IMPERIAL, JADE, LEAD, SAND, SLATE, THATCH, TURQUOISE, VERMILION, WHITE, balustrade, cathedral, hall, minaret, onion, rose,
                      round_tower, sahel_mosque, shikhara, skirt, spire)
from houses import DARK, TIMBER, swept
from roman import BRONZE, FLUTED, GOLD, MARBLE, PAVING, TERRACOTTA, figure

MODELS = {}
STEEL = Paint("steel", (0.80, 0.83, 0.86))
LAWN = Paint("garden", (1.0, 1.05, 0.98))
POOL = Paint("pool", (1, 1, 1))
LIMESTONE = Paint("ashlar", (1.0, 0.90, 0.70))


def stretched(make, x, y, z):
    """The same model, scaled differently along each axis to match the real one's proportions"""
    def stretch(m):
        make(m)
        m.pos = [(a * x, b * y, c * z) for a, b, c in m.pos]
        for i, (a, b, c) in enumerate(m.nor):
            a, b, c = a / x, b / y, c / z
            k = math.sqrt(a * a + b * b + c * c) or 1.0
            m.nor[i] = (a / k, b / k, c / k)
    return stretch


def wonder(name, stretch=None):
    def register(make):
        MODELS["wonder/" + name] = stretched(make, *stretch) if stretch else make
        return make
    return register


def opening(m, x, y0, y1, z, half, paint=DARK, arched=True, parts=6):
    """Dark doorway or niche on a wall facing +z"""
    if m.far: parts = 2
    points = [(x - half, y0), (x + half, y0)]
    if arched:
        spring = y1 - half
        points += [(x + math.cos(math.pi * i / parts) * half, spring + math.sin(math.pi * i / parts) * half) for i in range(parts + 1)]
    else: points += [(x + half, y1), (x - half, y1)]
    m.face([(a, b, z) for a, b in points], [(0.01 + (a - x) * 0.8, min(0.95, (b - y0) * 14)) for a, b in points], paint, (0, 0, 1))


def tapered(m, w, d, w1, d1, y0, y1, paint, x=0.0, z=0.0, top=None, cover=True):
    o, t = m.ring(w, d, x, z), m.ring(w1, d1, x, z)
    for i in range(4):
        j = (i + 1) % 4
        m.sheet((o[i][0], y0, o[i][1]), (o[j][0], y0, o[j][1]), (t[j][0], y1, t[j][1]), (t[i][0], y1, t[i][1]), paint)
    if cover and w1 > 0.001: m.cover(t, y1, top or paint)


def turned(m, turn): return m.at(0, 0, 0, turn)


def person(m, x, y, z, h, paint, robe=True, arms=None):
    """Statue with some anatomy; [arms]: end points of right and left arm relative to its height"""
    with m.at(x, z, y, 0, h):
        if robe: m.lathe([(0.15, 0), (0.12, 0.22), (0.115, 0.42), (0.10, 0.54), (0.135, 0.70), (0.13, 0.78), (0.05, 0.84)], 10, paint)
        else:
            for s in (-1, 1):
                m.bar((s * 0.065, 0, 0.0), (s * 0.055, 0.26, 0.012), 0.036, paint, 0.050, 7)
                m.bar((s * 0.055, 0.25, 0.012), (s * 0.045, 0.50, 0), 0.050, paint, 0.066, 7)
            m.lathe([(0.105, 0.46), (0.095, 0.56), (0.125, 0.70), (0.135, 0.77), (0.05, 0.83)], 10, paint)
        m.lathe([(0.042, 0.82), (0.040, 0.86), (0.066, 0.91), (0.058, 0.97), (0, 1.0)], 9, paint)
        for s, end in zip((-1, 1), arms or ((-0.19, 0.44, 0.03), (0.19, 0.44, 0.03))):
            end = np.array(end)
            shoulder = np.array((s * 0.135, 0.755, 0))
            elbow = (shoulder + end) / 2 + np.array((s * 0.02, -0.02, 0))
            m.bar(shoulder, elbow, 0.040, paint, 0.034, 6)
            m.bar(elbow, end, 0.034, paint, 0.024, 6)


# --- ancient ---

@wonder("The Pyramids")
def pyramids(m):
    sand = Paint("dirt", (1.30, 1.18, 0.96))
    m.lathe([(0.205, FOOT), (0.20, 0.006), (0, 0.006)], 16, sand, smooth=False)
    def pyramid(x, z, w, casing=0.0, turn=0.0, slope=0.636):
        steps = 14 if m.fine else 1
        h = w * slope
        with m.at(x, z, 0.004, turn):
            top = 0.86 if casing else 0.97
            if steps == 1: tapered(m, w, w, 0.0001, 0.0001, 0, h, LIMESTONE.sized(0.8))
            else:
                for i in range(steps):
                    a, b = i / steps * top, (i + 1) / steps * top
                    k = w * (1 - a)
                    o = m.ring(k, k)
                    m.walls(o, h * a, h * b, LIMESTONE.shade(0.92 + 0.06 * ((i * 7) % 3) / 2).sized(0.8), below=0.05 if i == 0 else 0)
                    n = m.ring(w * (1 - b), w * (1 - b))
                    for e in range(4):
                        j = (e + 1) % 4
                        m.sheet((o[e][0], h * b, o[e][1]), (o[j][0], h * b, o[j][1]), (n[j][0], h * b, n[j][1]), (n[e][0], h * b, n[e][1]), LIMESTONE.shade(1.05))
                k = w * (1 - top) * (1.12 if casing else 1)
                tapered(m, k, k, 0.0001, 0.0001, h * top - (0.004 if casing else 0), h, Paint("plaster", (1.02, 0.95, 0.80)), cover=False)
    pyramid(-0.040, -0.080, 0.190)
    pyramid(0.092, 0.000, 0.177, casing=1, slope=0.667)      # Khafre's is steeper
    pyramid(-0.110, 0.080, 0.090)
    for i in range(3): pyramid(-0.176 + i * 0.030, 0.146, 0.026)
    # Causeway, temple and the Sphinx
    m.box(0.012, 0.010, 0.110, LIMESTONE, 0.085, 0, 0.130)
    m.box(0.044, 0.016, 0.030, LIMESTONE.shade(0.95), 0.085, 0, 0.180)
    body = LIMESTONE.shade(0.96)
    with m.at(0.020, 0.150, 0.004, -0.2):
        m.vault(0.056, 0.020, 0.0, 0.019, body, body)
        for s in (-1, 1): m.box(0.034, 0.007, 0.006, body, 0.040, 0, s * 0.007)
        m.lathe([(0.010, 0.012), (0.012, 0.022), (0.009, 0.034), (0, 0.036)], 8, body, 0.028)
        m.box(0.004, 0.020, 0.022, body.shade(1.06), 0.024, 0.014)


@wonder("Stonehenge")
def stonehenge(m):
    stone = Paint("ashlar", (0.74, 0.74, 0.72), scale=3)
    m.lathe([(0.20, FOOT), (0.196, 0.004), (0.180, 0.010), (0.168, 0.004), (0, 0.004)], 22, LAWN, smooth=False)
    count, r, h = 30, 0.120, 0.040      # 30 m across, 4.1 m high, here a fifth higher
    missing = {4, 5, 9, 14, 17, 18, 19}
    def slab(x, z, turn, w, d, h, y=0.0, k=0):
        with m.at(x, z, y, turn):
            tapered(m, w, d, w * 0.86, d * 0.84, -0.03 if y == 0 else 0, h, stone.shade(0.90 + 0.05 * (k % 4)))
    for i in range(count):
        a = i * 2 * math.pi / count
        x, z = math.sin(a) * r, math.cos(a) * r
        if i in missing:
            if i % 2 == 0:
                with m.at(x * 1.05, z * 1.05, 0.004, a + 0.7): m.box(0.017, 0.010, h, stone.shade(0.92))
            continue
        slab(x, z, a, 0.017, 0.009, h, 0, i)
        if (i + 1) % count not in missing and i not in (0, 11, 23, 24):
            b = a + math.pi / count
            with m.at(math.sin(b) * r, math.cos(b) * r, h, b): m.box(0.0262, 0.008, 0.010, stone.shade(1.06), bottom=True)
    for i, a in enumerate((-2.4, -2.9, math.pi, 2.9, 2.4)):       # horseshoe, open to the front
        a = a * (1.0 if i != 2 else 1)
        a = [-1.75, -2.45, math.pi, 2.45, 1.75][i]
        k = (0.82, 0.90, 1.02, 0.90, 0.82)[i]
        with m.at(math.sin(a) * 0.062, math.cos(a) * 0.062, 0, a):
            for s in (-1, 1):
                if i == 4 and s > 0: continue
                with m.at(s * 0.013): tapered(m, 0.018, 0.012, 0.016, 0.010, -0.03, 0.060 * k, stone.shade(0.96))
            if i != 4: m.box(0.044, 0.010, 0.013, stone.shade(1.08), y=0.060 * k, bottom=True)
    for i in range(18):
        a = i * 2 * math.pi / 18 + 0.1
        if i % 5 != 2: slab(math.sin(a) * 0.092, math.cos(a) * 0.092, a, 0.008, 0.006, 0.016 + 0.006 * (i % 3), 0, i)
    m.box(0.026, 0.006, 0.010, stone, 0.0, 0.004, -0.010)
    slab(0.030, 0.186, 0.2, 0.014, 0.012, 0.034)


@wonder("The Great Library")
def great_library(m):
    stone = Paint("marble", (1.02, 0.97, 0.88))
    red = Paint("plaster", (0.82, 0.46, 0.34))
    m.box(0.38, 0.010, 0.34, PAVING, foot=FOOT)
    m.steps(0.300, 0.190, 3, 0.007, 0.007, stone, 0, -0.050, 0.010)
    y = 0.031
    m.box(0.200, 0.074, 0.120, stone.shade(0.95), 0, y, -0.060)
    m.box(0.194, 0.040, 0.004, red, 0, y + 0.016, 0.0005)
    m.colonnade(-0.088, 0.026, 0.088, 0.026, 8, y, 0.066, 0.0064, FLUTED, 8)
    m.box(0.200, 0.010, 0.036, stone, 0, y + 0.066, 0.016, bottom=True)
    with m.at(0, 0.012): m.gable(0.044, 0.200, y + 0.076, 0.028, TERRACOTTA, stone, 0.005, turn=math.pi / 2, thick=0.005)
    opening(m, 0, y, y + 0.046, 0.0030, 0.011, BRONZE.shade(0.5), False)
    # Reading room under a dome with an eye of light
    m.lathe([(0.062, y + 0.074), (0.062, y + 0.112)], 20, Paint("stucco_ground", (1.0, 0.94, 0.84)), 0, 0, -0.062, repeat=16)
    m.lathe([(0.067, y + 0.112), (0.067, y + 0.118), (0.060, y + 0.120)], 20, stone, 0, 0, -0.062, smooth=False)
    m.lathe([(0.060, y + 0.120), (0.055, y + 0.138), (0.040, y + 0.154), (0.014, y + 0.164), (0.012, y + 0.160)], 20, Paint("sheet", (0.62, 0.72, 0.66)), 0, 0, -0.062, fit=True, repeat=0.6)
    # Wings with scroll stores
    for s in (-1, 1):
        x = s * 0.140
        m.walls(m.ring(0.072, 0.150, x, -0.050), y - 0.014, y + 0.026, Paint("stucco_ground", (1.0, 0.94, 0.84)), 0.8, below=0.05)
        m.walls(m.ring(0.072, 0.150, x, -0.050), y + 0.026, y + 0.052, Paint("roman_upper", (1.0, 0.94, 0.84)))
        m.gable(0.150, 0.072, y + 0.052, 0.018, TERRACOTTA, stone, 0.006, x, -0.050, math.pi / 2)
    # Court with pool, statues, trees
    m.box(0.050, 0.004, 0.030, stone, 0, 0.010, 0.110, top=POOL)
    for s in (-1, 1):
        m.box(0.016, 0.018, 0.016, stone, s * 0.060, 0.010, 0.080)
        person(m, s * 0.060, 0.028, 0.080, 0.034, stone if s < 0 else BRONZE)
        m.tree(s * 0.110, 0.110, 0.09, 0.008, kind="palm")
        m.tree(s * 0.160, 0.120, 0.07, 0.008, kind="cypress")
        m.colonnade(s * 0.180, 0.045, s * 0.180, 0.155, 5, 0.010, 0.036, 0.004, FLUTED, 6)
        m.box(0.012, 0.006, 0.120, stone, s * 0.180, 0.046, 0.100, bottom=True)


@wonder("The Great Lighthouse")
def pharos(m):
    stone = Paint("ashlar", (1.06, 1.02, 0.92))
    m.lathe([(0.175, -0.12), (0.165, 0.004), (0.140, 0.012), (0, 0.012)], 11, Paint("rubble", (0.80, 0.76, 0.68)), smooth=False)
    m.box(0.200, 0.030, 0.200, stone.shade(0.96), 0, 0.010, 0, top=PAVING)
    if m.fine: roman.merlons(m, 0.200, 0.200, 0.040, stone, 12, 12, 0.008, 0.007)
    m.stairs(0.034, 0, 0.010, 0.040, 0.132, 0.100, stone, 5)
    tapered(m, 0.096, 0.096, 0.076, 0.076, 0.040, 0.225, stone)      # tiers of 56, 27 and 7 m
    for k in range(4):
        with turned(m, k * math.pi / 2):
            for i in range(6 if m.fine else 0):
                y = 0.072 + i * 0.025
                z = 0.048 - 0.010 * (y - 0.040) / 0.185 + 0.0008
                for x in (-0.017, 0, 0.017): m.sheet((x - 0.0026, y, z), (x + 0.0026, y, z), (x + 0.0026, y + 0.011, z - 0.0004), (x - 0.0026, y + 0.011, z - 0.0004), DARK, fit=True)
    opening(m, 0, 0.040, 0.066, 0.0486, 0.008)
    m.box(0.088, 0.008, 0.088, stone.shade(1.06), 0, 0.225, 0, bottom=True)
    for a in (-1, 1):
        for b in (-1, 1): figure(m, a * 0.039, b * 0.039, 0.233, 0.020, BRONZE)
    m.lathe([(0.0310, 0.233), (0.0260, 0.325)], 8, stone, turn=math.pi / 8)
    m.lathe([(0.029, 0.325), (0.029, 0.331), (0.017, 0.332), (0.016, 0.365), (0.021, 0.366), (0.021, 0.370)], 8, stone.shade(1.06), smooth=False)
    for i in range(6): m.bar((math.sin(i * math.pi / 3) * 0.015, 0.370, math.cos(i * math.pi / 3) * 0.015), (math.sin(i * math.pi / 3) * 0.015, 0.392, math.cos(i * math.pi / 3) * 0.015), 0.0022, stone, sides=4)
    m.lathe([(0.009, 0.370), (0.011, 0.376), (0, 0.390)], 6, Paint("metal", (1.0, 0.62, 0.18)))
    m.lathe([(0.020, 0.391), (0.020, 0.394), (0.012, 0.404), (0, 0.408)], 10, stone.on("marble"))
    person(m, 0, 0.406, 0, 0.036, BRONZE.shade(1.3), arms=((-0.10, 0.96, 0.06), (0.24, 0.50, 0.05)))


@wonder("Colossus")
def colossus(m):
    bronze = Paint("metal", (0.62, 0.47, 0.28))
    m.lathe([(0.120, -0.12), (0.115, 0.008), (0, 0.008)], 12, Paint("rubble", (0.84, 0.80, 0.72)), smooth=False)
    m.lathe([(0.080, 0.008), (0.080, 0.036), (0.069, 0.036), (0.069, 0.066), (0.057, 0.066), (0.057, 0.100), (0.061, 0.100), (0.061, 0.106), (0, 0.106)], 14, MARBLE, smooth=False)
    h = 0.295      # 33 m on a base of 15
    person(m, 0, 0.106, 0, h, bronze, robe=False, arms=((-0.13, 1.06, 0.06), (0.21, 0.50, 0.02)))
    # Torch, crown of rays, cloak over the arm
    m.lathe([(0.006, 0.106 + h * 1.05), (0.013, 0.106 + h * 1.10), (0.013, 0.106 + h * 1.115)], 8, bronze, -0.13 * h, 0, 0.06 * h)
    m.lathe([(0.010, 0.106 + h * 1.11), (0.012, 0.106 + h * 1.14), (0, 0.106 + h * 1.22)], 6, Paint("metal", (1.0, 0.62, 0.18)), -0.13 * h, 0, 0.06 * h)
    for i in range(-3, 4):
        a = i * 0.45
        m.bar((math.sin(a) * 0.017, 0.106 + h * 0.955 + math.cos(a) * 0.006, 0), (math.sin(a) * 0.036, 0.106 + h * 0.965 + math.cos(a) * 0.024, 0), 0.0024, GOLD, 0.0006, 4)
    for s in (1, -1):
        q = [(0.040, 0.106 + h * 0.15, -0.010), (0.074, 0.106 + h * 0.17, 0.004), (0.074, 0.106 + h * 0.60, 0.006), (0.052, 0.106 + h * 0.72, -0.004)]
        m.face(q if s > 0 else q[::-1], [(0, 0), (.06, 0), (.06, 1), (0, 1)], bronze.on("cloth"))


@wonder("Hanging Gardens")
def hanging_gardens(m):
    brick = Paint("mudbrick", (1.0, 0.82, 0.58))
    arches = Paint("arcade", (1.0, 0.84, 0.62))
    m.box(0.36, 0.010, 0.36, PAVING, foot=FOOT)
    green = [Paint("foliage", (0.62, 0.80, 0.42)), Paint("foliage", (0.46, 0.62, 0.38)), Paint("foliage", (0.80, 0.86, 0.46))]
    y, w, d, z = 0.010, 0.310, 0.250, -0.030
    rng = np.random.default_rng(4)
    for level in range(4):
        h = 0.050
        o = m.ring(w, d, 0, z)
        m.walls(o, y, y + h, arches, 0.62)
        m.box(w + 0.006, 0.010, d + 0.006, brick, 0, y + h - 0.002, z, top=LAWN, bottom=True)
        y += h + 0.008
        n = int(w / 0.026) if m.fine else 5
        for i in range(n):
            x = (i + 0.5) / n * w - w / 2
            m.crown(x, y - 0.004, z + d / 2 - 0.010, 0.012 + rng.uniform(0, 0.005), 0.016 + rng.uniform(0, 0.012), green[int(rng.integers(0, 3))], 6)
            if i % 2 == level % 2 and m.fine:      # hanging down over the arches
                for s in (1,):
                    a = z + d / 2 + 0.0045
                    m.face([(x - 0.009, y - 0.010 - rng.uniform(0.016, 0.036), a), (x + 0.008, y - 0.010 - rng.uniform(0.010, 0.030), a), (x + 0.011, y, a), (x - 0.011, y, a)], [(0, 0), (.03, 0), (.03, 1), (0, 1)], green[int(rng.integers(0, 3))])
        for s in (-1, 1):
            for i in range(int(d / 0.05)): m.crown(s * (w / 2 - 0.010), y - 0.004, z - d / 2 + 0.03 + i * 0.05, 0.013, 0.022, green[i % 3], 6)
        if level < 3:
            for s in (-1, 1): m.tree(s * w * 0.36, z + d / 2 - 0.026, 0.070 + 0.01 * level, y - 0.002, kind="palm" if (level + s) % 2 else "round")
        w, d, z = w - 0.076, d - 0.060, z - 0.022
    m.box(0.050, 0.026, 0.040, brick.shade(1.05), 0, y, z + 0.022)
    m.box(0.056, 0.006, 0.046, BLUE, 0, y + 0.026, z + 0.022)
    m.tree(-0.045, z + 0.03, 0.08, y, kind="palm")
    m.tree(0.048, z + 0.02, 0.09, y, kind="palm")
    # Stairs with water beside them
    m.stairs(0.030, 0, 0.010, 0.068, 0.150, 0.092, brick.on("paving"), 7)
    for s in (-1, 1): m.sheet((s * 0.023 - 0.005, 0.012, 0.152), (s * 0.023 + 0.005, 0.012, 0.152), (s * 0.023 + 0.005, 0.070, 0.094), (s * 0.023 - 0.005, 0.070, 0.094), POOL)
    m.box(0.120, 0.004, 0.022, brick, 0, 0.010, 0.166, top=POOL)


@wonder("Temple of Artemis")
def artemision(m):
    stone = Paint("marble", (1.04, 1.02, 0.96))
    m.box(0.300, 0.008, 0.380, PAVING, foot=FOOT)
    w, d = 0.160, 0.310      # 55 by 110 m
    m.steps(w + 0.070, d + 0.050, 5, 0.006, 0.0065, stone.shade(0.97), 0, -0.010, 0.008)
    y, h, r = 0.038, 0.066, 0.0056      # 18 m, a third more here
    z = -0.010
    for row in (0, 1):      # two rows of columns all round
        a, b = w / 2 - row * 0.020, d / 2 - row * 0.020
        for s in (-1, 1):
            m.colonnade(-a, z + s * b, a, z + s * b, 8 - 2 * row, y, h, r, FLUTED, 8 if row == 0 else 4, capital=row == 0)
            if row == 0 or m.fine: m.colonnade(s * a, z + b, s * a, z - b, 20 - 2 * row, y, h, r, FLUTED, 7 if row == 0 else 4, ends=False, capital=row == 0)
    if m.fine:      # carved drums
        for i in range(8): m.lathe([(r * 1.22, y + 0.004), (r * 1.18, y + 0.018)], 8, GOLD.shade(0.9), -w / 2 + i * w / 7, 0, z + d / 2)
    m.box(w - 0.076, h, d - 0.110, stone.shade(0.88), 0, y, z - 0.010)
    opening(m, 0, y, y + 0.050, z - 0.010 + (d - 0.110) / 2 + 0.001, 0.013, BRONZE.shade(0.5), False)
    top = y + h
    m.box(w + 0.018, 0.010, d + 0.018, stone, 0, top, z, bottom=True)
    m.box(w + 0.014, 0.012, d + 0.014, BLUE.on("plaster"), 0, top + 0.010, z)
    m.box(w + 0.024, 0.006, d + 0.024, stone, 0, top + 0.022, z, bottom=True)
    with m.at(0, z): m.gable(d + 0.022, w + 0.022, top + 0.028, 0.034, Paint("glazed", (0.94, 0.62, 0.42)), stone, 0.004, turn=math.pi / 2, thick=0.007)
    if m.fine:
        f = z + d / 2 + 0.0125
        for i in range(-4, 5): figure(m, i * 0.015, f, top + 0.030, 0.024 * (1 - abs(i) / 5.5), stone.shade(1.05))
        for x in (-w / 2 - 0.008, 0, w / 2 + 0.008): m.lathe([(0.006, top + (0.062 if x == 0 else 0.030)), (0.009, top + (0.072 if x == 0 else 0.040)), (0, top + (0.086 if x == 0 else 0.054))], 6, GOLD, x, 0, f - 0.006)


@wonder("Mausoleum of Halicarnassus")
def mausoleum(m):
    stone = Paint("marble", (1.04, 1.01, 0.94))
    m.box(0.300, 0.010, 0.280, PAVING, foot=FOOT)
    m.steps(0.230, 0.200, 3, 0.008, 0.010, stone, 0, 0, 0.010)
    m.box(0.180, 0.078, 0.150, Paint("ashlar", (1.02, 0.98, 0.90)), 0, 0.034, 0)
    if m.fine:
        for y, p in ((0.106, BLUE.on("plaster")), (0.070, Paint("plaster", (0.80, 0.42, 0.32)))):
            m.box(0.183, 0.008, 0.153, p, 0, y, 0)
        for s in (-1, 1):
            for i in range(5): figure(m, (i - 2) * 0.034, s * 0.083, 0.034, 0.032, stone)
            for i in range(4): figure(m, s * 0.098, (i - 1.5) * 0.034, 0.034, 0.032, stone)
    y = 0.116
    m.box(0.190, 0.006, 0.160, stone, 0, y - 0.004, 0, bottom=True)
    h = 0.064
    m.box(0.120, h, 0.092, stone.shade(0.88), 0, y, 0)
    for s in (-1, 1):
        m.colonnade(-0.082, s * 0.067, 0.082, s * 0.067, 11, y, h, 0.0046, FLUTED, 7)
        m.colonnade(s * 0.082, 0.067, s * 0.082, -0.067, 9, y, h, 0.0046, FLUTED, 7, ends=False)
    m.box(0.182, 0.012, 0.152, stone, 0, y + h, 0, bottom=True)
    y += h + 0.012
    n = 24 if m.fine else 4
    for i in range(n):
        k = 1 - i / n * 0.80
        m.box(0.178 * k, 0.052 / n, 0.148 * k, stone.shade(0.96 + 0.05 * (i % 2)), 0, y + i * 0.052 / n, 0)
    y += 0.052
    # Chariot with four horses
    m.box(0.044, 0.008, 0.034, stone, 0, y, 0)
    for i in range(4):
        x = -0.015 + i * 0.010
        m.vault(0.018, 0.006, y + 0.016, 0.007, stone, stone, x, 0.012, math.pi / 2)
        m.bar((x, y + 0.020, 0.020), (x, y + 0.032, 0.026), 0.0028, stone, 0.002, 5)
        for zz in (0.006, 0.018): m.bar((x, y + 0.008, zz), (x, y + 0.018, zz), 0.0014, stone, sides=3)
    m.box(0.020, 0.012, 0.014, stone, 0, y + 0.010, -0.008)
    person(m, 0.0, y + 0.014, -0.008, 0.034, stone)


@wonder("Statue of Zeus")
def zeus(m):
    """The temple at Olympia, its roof partly taken away to show the god of gold and ivory"""
    stone = Paint("marble", (1.02, 0.97, 0.86))
    w, d = 0.160, 0.330      # 28 by 64 m
    m.box(0.290, 0.008, 0.380, Paint("dirt", (1.1, 1.05, 0.9)), foot=FOOT)
    m.steps(w + 0.044, d + 0.040, 3, 0.009, 0.010, stone, 0, 0, 0.008)
    y, h, r = 0.035, 0.070, 0.0072
    for s in (-1, 1):
        m.colonnade(-w / 2, s * d / 2, w / 2, s * d / 2, 6, y, h, r, FLUTED, 9)
        m.colonnade(s * w / 2, d / 2, s * w / 2, -d / 2, 13, y, h, r, FLUTED, 8, ends=False)
        m.box(0.008, h, d * 0.66, stone.shade(0.92), s * 0.050, y, -0.020)
        m.box(0.024, 0.020, d + 0.024, stone, s * w / 2, y + h, 0, bottom=True)
        m.box(w, 0.020, 0.024, stone, 0, y + h, s * d / 2, bottom=True)
    m.box(0.100, h, 0.008, stone.shade(0.92), 0, y, -0.020 - d * 0.33)
    m.cover(m.ring(0.092, d * 0.64, 0, -0.020), y + 0.003, Paint("paving", (0.42, 0.42, 0.46)))
    m.box(0.050, 0.002, 0.060, POOL.shade(0.5), 0, y + 0.004, 0.030)
    # Roof over the back only
    with m.at(0, -0.098, 0):
        m.gable(0.110, w + 0.024, y + h + 0.020, 0.040, TERRACOTTA, stone, 0.004, turn=math.pi / 2, thick=0.006)
    with m.at(0, d / 2 - 0.004, 0): m.gable(0.022, w + 0.024, y + h + 0.020, 0.040, TERRACOTTA, stone, 0.004, turn=math.pi / 2, thick=0.006)
    ivory, gold = Paint("marble", (1.10, 0.98, 0.84)), Paint("metal", (1.0, 0.76, 0.30))
    with m.at(0, 0.004, y + 0.004, 0, 0.86):      # larger than its 12 m, or it could not be made out
        m.box(0.062, 0.018, 0.060, BRONZE.shade(0.7), 0, 0, 0)
        m.box(0.052, 0.034, 0.030, gold, 0, 0.018, -0.012)
        m.box(0.054, 0.056, 0.006, gold.shade(0.9), 0, 0.050, -0.026)
        for s in (-1, 1):
            m.bar((s * 0.011, 0.018, 0.026), (s * 0.011, 0.054, 0.022), 0.0075, gold, 0.0085, 7)
            m.bar((s * 0.011, 0.054, 0.024), (s * 0.010, 0.056, -0.006), 0.0088, gold, 0.0100, 7)
        m.lathe([(0.018, 0.052), (0.016, 0.066), (0.020, 0.084), (0.007, 0.094)], 9, ivory, 0, 0, -0.008)
        m.lathe([(0.007, 0.092), (0.011, 0.102), (0.009, 0.111), (0, 0.115)], 8, ivory, 0, 0, -0.006)
        m.lathe([(0.0118, 0.104), (0.0118, 0.109)], 8, gold, 0, 0, -0.006)
        m.bar((-0.020, 0.084, -0.008), (-0.030, 0.068, 0.010), 0.005, ivory, 0.004, 6)
        m.bar((0.020, 0.084, -0.008), (0.032, 0.090, 0.006), 0.005, ivory, 0.004, 6)
        m.bar((0.032, 0.022, 0.008), (0.032, 0.128, 0.008), 0.0018, gold, sides=5)
        person(m, -0.030, 0.070, 0.012, 0.020, gold)


@wonder("Terracotta Army")
def terracotta_army(m):
    earth = Paint("dirt", (0.92, 0.74, 0.56))
    clay = Paint("plaster", (0.80, 0.60, 0.46))
    w, d, deep = 0.360, 0.300, 0.034
    # Raised bank around the pits
    m.walls(m.ring(w, d), 0, deep, earth, below=0.07)
    lanes = 5
    lane = (w - 0.024) / lanes
    m.cover(m.ring(w - 0.02, d - 0.02), 0.003, earth.shade(0.8))
    for s in (-1, 1): m.box(w, deep, 0.012, earth, 0, 0, s * (d / 2 - 0.006))
    for i in range(lanes + 1): m.box(0.012, deep, d - 0.02, earth.shade(1.04), -w / 2 + 0.012 + i * lane, 0, 0)
    rows = 8 if m.fine else 4
    for i in range(lanes):
        for k in range(rows):
            for c in (-1, 0, 1) if m.fine else (0,):
                x, z = -w / 2 + 0.012 + (i + 0.5) * lane + c * 0.016, d / 2 - 0.030 - k * (d - 0.055) / rows
                if (i * 5 + k * 3 + c) % 17 == 0: continue
                p = clay.shade(0.90 + 0.07 * ((i + k * 2 + c) % 4))
                if k in (3, 7) and i % 2 == 1:
                    if c == 0:      # team of horses
                        for s in (-1, 1):
                            m.vault(0.024, 0.009, 0.014, 0.009, p, p, x + s * 0.009, z, math.pi / 2)
                            m.bar((x + s * 0.009, 0.019, z + 0.010), (x + s * 0.009, 0.035, z + 0.018), 0.0038, p, 0.003, 5)
                            for q in (-0.008, 0.008): m.bar((x + s * 0.009, 0.002, z + q), (x + s * 0.009, 0.016, z + q), 0.002, p, sides=3)
                    continue
                m.lathe([(0.0052, 0.003), (0.0048, 0.014), (0.0062, 0.023), (0.0024, 0.028), (0.0036, 0.032), (0, 0.037)], 5 if m.fine else 4, p, x, 0, z)
    # Hall over the back
    m.vault(w + 0.02, 0.110, 0.050, 0.036, Paint("sheet", (0.80, 0.84, 0.86)), Paint("curtain", (0.9, 1, 1)), 0, -0.105)
    for s in (-1, 1): m.colonnade(-w / 2, -0.105 + s * 0.052, w / 2, -0.105 + s * 0.052, 6, 0.030, 0.022, 0.004, Paint("concrete", (1, 1, 1)), 4, capital=False)


@wonder("The Oracle")
def oracle(m):
    """Delphi: the temple of Apollo, treasury, theatre above, on a terrace held by a wall"""
    rock, stone = Paint("rock", (1.0, 0.95, 0.84)), Paint("marble", (1.02, 0.96, 0.84))
    m.box(0.360, 0.022, 0.330, Paint("ashlar", (0.88, 0.82, 0.70), scale=1.3), 0, 0, 0.005, foot=FOOT, top=Paint("dirt", (1.1, 1.05, 0.88)))
    m.box(0.330, 0.044, 0.150, Paint("ashlar", (0.90, 0.84, 0.72), scale=1.3), 0, 0.022, -0.080, top=Paint("dirt", (1.1, 1.05, 0.88)))
    with m.at(-0.020, -0.070, 0.066, math.pi / 2 * 0 + 0.0):
        w, d, h = 0.210, 0.083, 0.048      # 60 by 24 m, 6 by 15 columns
        m.steps(w + 0.024, d + 0.024, 3, 0.004, 0.005, stone)
        for s in (-1, 1):
            m.colonnade(-w / 2, s * d / 2, w / 2, s * d / 2, 15, 0.012, h, 0.0050, FLUTED, 7)
            m.colonnade(s * w / 2, d / 2, s * w / 2, -d / 2, 6, 0.012, h, 0.0050, FLUTED, 7, ends=False)
        m.box(w - 0.036, h, d - 0.030, stone.shade(0.88), 0, 0.012, 0)
        m.box(w + 0.012, 0.012, d + 0.012, stone, 0, 0.012 + h, 0, bottom=True)
        m.gable(w + 0.014, d + 0.014, 0.024 + h, 0.022, TERRACOTTA, stone, 0.004, thick=0.005)
    # Treasury, round temple in the lower court
    with m.at(0.115, 0.075, 0.022, 0.3):
        m.steps(0.054, 0.066, 2, 0.004, 0.004, stone)
        m.box(0.040, 0.034, 0.050, stone, 0, 0.008, -0.003)
        for s in (-1, 1): m.column(s * 0.007, 0.024, 0.008, 0.034, 0.0036, FLUTED, 7)
        m.box(0.044, 0.006, 0.056, stone, 0, 0.042, 0, bottom=True)
        m.gable(0.056, 0.044, 0.048, 0.013, TERRACOTTA, stone, 0.003, turn=math.pi / 2)
    x, z = -0.105, 0.090
    m.lathe([(0.046, 0.022), (0.046, 0.027), (0.041, 0.027), (0.041, 0.032), (0, 0.032)], 18, stone, x, 0, z, smooth=False)
    for i in range(10): m.column(x + math.sin(i * math.pi / 5) * 0.034, z + math.cos(i * math.pi / 5) * 0.034, 0.032, 0.042, 0.0038, FLUTED, 6)
    m.lathe([(0.022, 0.032), (0.022, 0.074)], 14, stone.shade(0.9), x, 0, z)
    m.lathe([(0.039, 0.074), (0.039, 0.082)], 18, stone, x, 0, z)
    m.lathe([(0.042, 0.081), (0, 0.102)], 18, TERRACOTTA, x, 0, z, fit=True)
    # Way up, tripod with smoke, olives and cypresses
    m.stairs(0.030, 0.020, 0.022, 0.066, 0.035, -0.006, stone, 7)
    for i in range(3): m.bar((0.020 + math.sin(i * 2.1) * 0.008, 0.022, 0.092 + math.cos(i * 2.1) * 0.008), (0.020 + math.sin(i * 2.1) * 0.005, 0.046, 0.092 + math.cos(i * 2.1) * 0.005), 0.0014, GOLD, sides=4)
    m.lathe([(0.003, 0.043), (0.010, 0.050), (0.009, 0.050), (0, 0.046)], 9, GOLD, 0.020, 0, 0.092)
    for x, z, k in ((0.165, -0.020, "cypress"), (0.155, 0.150, "cypress"), (-0.165, 0.030, "cypress"), (-0.020, 0.135, "round"), (0.060, 0.140, "round")): m.tree(x, z, 0.085, 0.020, kind=k)
    for i in range(5): m.lathe([(0.030 - 0.004 * i, -0.02), (0.024 - 0.003 * i, 0.040 + 0.022 * i), (0, 0.050 + 0.026 * i)], 6, rock.shade(0.9 + 0.04 * i), -0.15 + 0.075 * i, 0, -0.160, turn=i)


# --- classical and medieval ---

def cliff(m, w, d, h, paint, z=0.0, seed=2, steps=5):
    """Rough rock wall with a flat front (+z)"""
    rng = np.random.default_rng(seed)
    n = 12 if m.fine else 6
    rows = []
    for k in range(steps + 1):
        t = k / steps
        row = []
        for i in range(n + 1):
            a = math.pi * (1 + i / n)
            r = 1 - 0.30 * t ** 1.6 + (rng.uniform(-0.05, 0.05) if 0 < i < n else 0)
            row.append((math.cos(a) * w / 2 * (1 - 0.10 * t), h * t * (1 + (rng.uniform(-0.10, 0.10) if k == steps else 0)), z + math.sin(a) * d * r))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for i in range(n): m.sheet(np.array(a[i + 1]) - (0, 0.05 if a is rows[0] else 0, 0), np.array(a[i]) - (0, 0.05 if a is rows[0] else 0, 0), b[i], b[i + 1], paint, fit=True)
    top = rows[-1]
    m.face([top[0], top[-1]] + [top[i] for i in range(n - 1, 0, -1)], [(0.1 + p[0] * 0.8, 0.5 + p[2]) for p in [top[0], top[-1]] + [top[i] for i in range(n - 1, 0, -1)]], paint.shade(1.1), (0, 1, 0))
    return top


@wonder("Petra")
def petra(m):
    rock = Paint("rock", (1.18, 0.70, 0.52), scale=2)
    carved = Paint("marble", (1.02, 0.68, 0.52))
    m.box(0.360, 0.006, 0.160, Paint("dirt", (1.25, 0.98, 0.76)), 0, 0, 0.110, foot=FOOT)
    w, h, z = 0.330, 0.290, 0.020
    top = cliff(m, w, 0.180, h, rock, z)
    m.face([(-w / 2, FOOT, z), (w / 2, FOOT, z), top[-1], top[0]], [(0, 0), (.4, 0), (.4, 1), (0, 1)], rock.shade(0.92))
    # Bands of colour in the sandstone
    if m.fine:
        for i in range(5):
            y = 0.225 + 0.014 * i
            m.sheet((-w * 0.46, y, z + 0.0006), (w * 0.46, y + 0.006, z + 0.0006), (w * 0.46, y + 0.012, z + 0.0006), (-w * 0.46, y + 0.005, z + 0.0006), rock.shade(0.78 if i % 2 else 1.12))
    # The Treasury: six columns with a broken pediment and a round temple above
    m.box(0.170, 0.010, 0.026, carved, 0, 0, z + 0.013, foot=FOOT)
    m.box(0.156, 0.100, 0.006, carved.shade(0.82), 0, 0.010, z + 0.003)
    for x in (-0.068, -0.044, -0.018, 0.018, 0.044, 0.068): m.column(x, z + 0.018, 0.010, 0.082, 0.0062, carved, 9)
    m.box(0.160, 0.012, 0.022, carved, 0, 0.092, z + 0.012, bottom=True)
    with m.at(0, z + 0.012): m.gable(0.022, 0.098, 0.104, 0.022, carved, carved, 0.003, turn=math.pi / 2, thick=0.004)
    opening(m, 0, 0.010, 0.070, z + 0.0066, 0.012, DARK, False)
    for x in (-0.056, 0.056): opening(m, x, 0.018, 0.060, z + 0.0066, 0.008, carved.shade(0.6), False)
    y = 0.116
    m.box(0.156, 0.080, 0.006, carved.shade(0.82), 0, y - 0.012, z + 0.003)
    for s in (-1, 1):
        for x in (0.040, 0.068): m.column(s * x, z + 0.016, y + 0.004, 0.056, 0.0052, carved, 8)
        m.box(0.040, 0.010, 0.020, carved, s * 0.054, y + 0.060, z + 0.012, bottom=True)
        # Half a gable on each side
        q = [(s * 0.034, y + 0.070, z + 0.022), (s * 0.075, y + 0.070, z + 0.022), (s * 0.034, y + 0.092, z + 0.022)]
        m.face(q if s > 0 else q[::-1], [(0, 0), (.06, 0), (0, .8)], carved)
        q = [(s * 0.075, y + 0.070, z + 0.022), (s * 0.075, y + 0.070, z), (s * 0.034, y + 0.092, z), (s * 0.034, y + 0.092, z + 0.022)]
        m.face(q if s > 0 else q[::-1], [(0, 0), (.03, 0), (.03, 1), (0, 1)], carved.shade(1.1))
        person(m, s * 0.054, y + 0.006, z + 0.009, 0.036, carved.shade(0.95))
    m.lathe([(0.016, y), (0.016, y + 0.056)], 12, carved.shade(0.85), 0, 0, z + 0.010)
    for a in (-1.0, -0.35, 0.35, 1.0): m.column(math.sin(a) * 0.021, z + 0.010 + math.cos(a) * 0.021, y + 0.004, 0.052, 0.0040, carved, 7)
    m.lathe([(0.027, y + 0.056), (0.027, y + 0.064)], 14, carved, 0, 0, z + 0.010)
    m.lathe([(0.028, y + 0.063), (0.010, y + 0.082), (0.004, y + 0.088)], 14, carved.shade(1.05), 0, 0, z + 0.010)
    m.lathe([(0.005, y + 0.086), (0.009, y + 0.096), (0.004, y + 0.106), (0, y + 0.108)], 8, carved, 0, 0, z + 0.010)
    for x, zz in ((-0.130, 0.120), (0.120, 0.150)):
        with m.at(x, zz, 0.006): m.vault(0.026, 0.010, 0.012, 0.010, Paint("felt", (0.80, 0.60, 0.40)), TIMBER)
    m.tree(0.150, 0.060, 0.06, 0.004)
    m.tree(-0.150, 0.060, 0.05, 0.004)


@wonder("Great Wall")
def great_wall(m):
    stone = Paint("ashlar", (0.92, 0.86, 0.74))
    brick = Paint("brick", (0.86, 0.82, 0.76))
    points = [(-0.200, 0.120), (-0.120, 0.060), (-0.040, 0.085), (0.040, 0.010), (0.110, -0.030), (0.165, -0.120), (0.190, -0.190)]
    ground = [0.010, 0.044, 0.060, 0.082, 0.112, 0.120, 0.100]
    grass = Paint("garden", (0.92, 1.0, 0.86))
    # The ridge it runs along
    for (x0, z0), (x1, z1), g0, g1 in zip(points, points[1:], ground, ground[1:]):
        le = math.hypot(x1 - x0, z1 - z0)
        nx, nz = -(z1 - z0) / le, (x1 - x0) / le
        for s in (1, -1):
            a, b = (x0 + s * nx * 0.090, z0 + s * nz * 0.090), (x1 + s * nx * 0.090, z1 + s * nz * 0.090)
            q = [(a[0], FOOT, a[1]), (b[0], FOOT, b[1]), (x1, g1 + 0.004, z1), (x0, g0 + 0.004, z0)]
            if np.cross(np.array(q[1]) - q[0], np.array(q[2]) - q[0])[1] < 0: q = [q[1], q[0], q[3], q[2]]
            m.face(q, [(0, 0), (.2, 0), (.2, 1), (0, 1)], grass if s > 0 else grass.shade(0.9))
    h, t = 0.034, 0.013
    for (x0, z0), (x1, z1), g0, g1 in zip(points, points[1:], ground, ground[1:]):
        le = math.hypot(x1 - x0, z1 - z0)
        dx, dz = (x1 - x0) / le, (z1 - z0) / le
        nx, nz = -dz, dx
        n = max(2, int(le / 0.026)) if m.fine else 1
        for i in range(n):
            a, b = i / n, (i + 1) / n
            g = g0 + (g1 - g0) * (a + b) / 2       # in level steps, as it climbs
            p, q = (x0 + (x1 - x0) * a, z0 + (z1 - z0) * a), (x0 + (x1 - x0) * b, z0 + (z1 - z0) * b)
            o = [(p[0] + nx * t, p[1] + nz * t), (q[0] + nx * t, q[1] + nz * t), (q[0] - nx * t, q[1] - nz * t), (p[0] - nx * t, p[1] - nz * t)]
            m.walls(o, g, g + h, stone, below=0.03)
            m.cover(o, g + h, Paint("paving", (0.92, 0.88, 0.80)))
            if m.fine:
                turn = math.atan2(-dz, dx)
                for s in (1, -1):
                    for k in (0.25, 0.75): m.box(0.0075, 0.008, 0.003, brick, p[0] + (q[0] - p[0]) * k + s * nx * (t - 0.0015), g + h, p[1] + (q[1] - p[1]) * k + s * nz * (t - 0.0015), turn=turn)
    for i in (0, 2, 4, 6):
        (x, z), g = points[i], ground[i]
        x, z = max(-0.18, min(0.18, x)), max(-0.18, min(0.18, z))
        with m.at(x, z, g - 0.006, 0.5 if i < 4 else 1.1):
            m.box(0.046, 0.060, 0.046, brick, foot=-0.05)
            for k in range(4):
                with turned(m, k * math.pi / 2):
                    for xx in (-0.012, 0, 0.012): opening(m, xx, 0.040, 0.051, 0.0236, 0.0032)
            m.box(0.050, 0.004, 0.050, brick.shade(1.1), 0, 0.060, 0, bottom=True)
            roman.merlons(m, 0.050, 0.050, 0.064, brick, 5, 5, 0.006, 0.007)
            if i in (2, 6):
                m.box(0.026, 0.014, 0.022, Paint("asian_upper", (0.98, 0.72, 0.62)), 0, 0.064, 0)
                swept(m, None, 0.028, 0.024, 0.078, 0.013, 0.006, roof_paint=GREYTILE, ends=VERMILION)
    for x, z in ((-0.150, 0.170), (0.020, 0.120), (0.120, 0.070), (-0.060, -0.040), (0.050, -0.110)): m.tree(x, z, 0.055, 0.0, kind="cypress")


@wonder("Hagia Sophia")
def hagia_sophia(m):
    wall = Paint("stucco_ground", (1.02, 0.76, 0.60))
    plain = Paint("plaster", (1.02, 0.76, 0.60))
    lead = Paint("sheet", (0.66, 0.72, 0.76))
    m.box(0.360, 0.008, 0.340, PAVING, foot=FOOT)
    w, d, y = 0.220, 0.200, 0.008
    m.walls(m.ring(w, d), y, y + 0.034, wall, 0.9, below=0.05)
    m.walls(m.ring(w, d), y + 0.034, y + 0.066, wall, 0.9)
    m.cover(m.ring(w, d), y + 0.066, lead)
    # Great piers and the arches between them
    s2 = 0.066
    m.box(2 * s2, 0.056, 2 * s2, plain, 0, y + 0.066, 0, top=lead)
    for s in (-1, 1):
        with m.at(s * (s2 + 0.001), 0, 0, s * math.pi / 2):
            opening(m, 0, y + 0.068, y + 0.120, 0.0005, 0.050, Paint("stucco_ground", (0.96, 0.72, 0.56)), True, 10)
        for t in (-1, 1): m.box(0.034, 0.116, 0.022, plain.shade(0.95), s * (s2 + 0.022), y, t * (s2 - 0.004), top=lead)
    # Half domes to front and back, small ones beside them
    for s in (-1, 1):
        r = 0.060
        m.lathe([(r, y + 0.066), (r, y + 0.080)], 14, wall, 0, 0, s * s2, repeat=12)
        m.dome(r, 0.040, y + 0.080, lead, 16, 0, s * s2, 5)
        for t in (-1, 1): m.dome(0.028, 0.026, y + 0.066, lead, 12, t * 0.050, s * (s2 + 0.034), 4)
    top = y + 0.122
    m.lathe([(0.060, top), (0.058, top + 0.014)], 20, wall, repeat=16)
    if m.fine:
        for i in range(20): m.box(0.004, 0.014, 0.006, plain, math.sin(i * math.pi / 10) * 0.060, top, math.cos(i * math.pi / 10) * 0.060, turn=i * math.pi / 10)
    m.dome(0.059, 0.040, top + 0.014, lead, 22, rings=6, tip=0.022)
    # Porch, tombs, four minarets
    m.walls(m.ring(w * 0.94, 0.030, 0, d / 2 + 0.015), y, y + 0.036, wall, 0.9)
    m.lean(w * 0.94, 0.030, y + 0.036, y + 0.046, lead, plain, 0, d / 2 + 0.015)
    for x in (-0.145, 0.142): 
        m.lathe([(0.026, y), (0.026, y + 0.030)], 8, plain, x, 0, 0.060)
        m.dome(0.027, 0.020, y + 0.030, lead, 12, x, 0.060, 4, 0.008)
    for a in (-1, 1):
        for b in (-1, 1):
            x, z = a * 0.142, b * 0.126 - (0.010 if b < 0 else 0)
            r = 0.0100 if b < 0 else 0.0085
            m.box(0.028, 0.046, 0.028, plain if a < 0 and b < 0 else MARBLE, x, y, z)
            m.lathe([(r, y + 0.046), (r * 0.92, y + 0.142), (r * 1.6, y + 0.148), (r * 1.6, y + 0.153), (r * 0.8, y + 0.153), (r * 0.78, y + 0.176)], 10, MARBLE.on("plaster"), x, 0, z)
            m.lathe([(r * 1.05, y + 0.175), (0, y + 0.212)], 10, lead, x, 0, z)


MODELS["wonder/Great Mosque of Djenne"] = stretched(sahel_mosque, 1, 0.65, 1)


def _fit(m, make, scale, z=0.0):
    with m.at(0, z, 0, 0, scale): make(m)


@wonder("Chichen Itza")
def castillo(m):
    stone = Paint("ashlar", (0.98, 0.95, 0.86))
    m.box(0.360, 0.006, 0.360, LAWN, foot=FOOT)
    w, y, step = 0.270, 0.006, 0.0132      # 55 m wide, 24 high without the temple
    n = 9
    for i in range(n):
        k, k2 = w - i * 0.0225, w - i * 0.0225 - 0.012
        tapered(m, k, k, k2, k2, y, y + step, stone.shade(0.93 + 0.03 * (i % 3)), top=stone.shade(1.08))
        if m.fine:      # panels in the terraces
            for q in range(4):
                with turned(m, q * math.pi / 2):
                    for s in (-1, 1):
                        for c in range(max(1, (9 - i) // 3 + 1)):
                            x = s * (0.040 + c * 0.020)
                            if abs(x) < k2 / 2 - 0.010: m.sheet((x - 0.006, y + 0.004, k / 2 - 0.0008), (x + 0.006, y + 0.004, k / 2 - 0.0008), (x + 0.006, y + 0.010, k / 2 - 0.0036), (x - 0.006, y + 0.010, k / 2 - 0.0036), stone.shade(0.72), fit=True)
        y += step
    top = w - (n - 1) * 0.0225 - 0.012
    for q in range(4):
        with turned(m, q * math.pi / 2):
            m.stairs(0.040, 0, 0.006, y, w / 2 + 0.022, top / 2 - 0.004, stone.shade(1.05), 22 if q in (0, 3) else 10)
            for s in (-1, 1):
                x = s * 0.0235
                a, b = np.array((x, y + 0.003, top / 2 - 0.004)), np.array((x, 0.010, w / 2 + 0.024))
                m.bar(b, a, 0.0045, stone.shade(1.1), sides=4)
            if q == 0:
                for s in (-1, 1): m.lathe([(0.007, 0.006), (0.008, 0.014), (0.004, 0.018), (0, 0.018)], 6, stone, s * 0.0235, 0, w / 2 + 0.028)
    m.box(0.062, 0.030, 0.056, stone, 0, y, 0)
    m.box(0.066, 0.008, 0.060, stone.shade(1.08), 0, y + 0.018, 0)
    m.box(0.058, 0.006, 0.052, stone.shade(1.05), 0, y + 0.030, 0)
    for x in (-0.014, 0, 0.014): opening(m, x, y, y + 0.016, 0.0286, 0.0045, DARK, False)
    # Skull platform and a jaguar altar
    m.box(0.050, 0.014, 0.028, stone, -0.125, 0.006, 0.150)
    m.box(0.020, 0.010, 0.014, Paint("plaster", (0.86, 0.36, 0.26)), 0.120, 0.006, 0.155)
    for x, z in ((0.165, 0.165), (-0.168, 0.105), (0.168, -0.168)): m.tree(x, z, 0.07, kind="round")


@wonder("Machu Picchu")
def machu_picchu(m):
    stone = Paint("rubble", (0.92, 0.90, 0.86))
    rock = Paint("rock", (0.92, 0.92, 0.88), scale=1.5)
    grass = Paint("garden", (0.95, 1.10, 0.90))
    # Terraced spur between two peaks
    w, d = 0.340, 0.330
    y = 0.0
    for i in range(6):
        h = 0.014
        z = -(0.330 - d) / 2
        m.box(w, h, d, stone.shade(0.86 + 0.02 * i), 0, y, z, foot=FOOT if i == 0 else 0, top=grass if i % 3 else grass.shade(0.9))
        y += h
        w, d = w - 0.030, d - 0.034
    # Huayna Picchu
    for x, z, r, h in ((-0.050, -0.135, 0.070, 0.250), (0.045, -0.150, 0.050, 0.160), (-0.120, -0.145, 0.044, 0.140)):
        rng = np.random.default_rng(int(h * 1000))
        ks = [(1.0, 0), (0.82, 0.24), (0.66, 0.48), (0.42, 0.74), (0.20, 0.92), (0, 1.0)]
        m.lathe([(r * a * (1 + rng.uniform(-0.08, 0.08)), 0.03 + h * b) for a, b in ks[:3]], 9, Paint("foliage", (0.62, 0.72, 0.46), scale=2), x, 0, z, turn=x * 30)
        m.lathe([(r * a, 0.03 + h * b) for a, b in ks[2:]], 9, rock.shade(1.05), x, 0, z, turn=x * 30)
    # Roofless houses, a few thatched again, along lanes around the green
    for i, (x, z, a, b) in enumerate(((-0.075, 0.000, 0.040, 0.026), (-0.080, 0.036, 0.034, 0.024), (-0.072, -0.040, 0.044, 0.026), (0.070, 0.006, 0.040, 0.026), (0.076, 0.040, 0.034, 0.024), (0.070, -0.036, 0.046, 0.028), (-0.034, -0.062, 0.040, 0.026), (0.022, -0.066, 0.040, 0.026))):
        with m.at(x, z - 0.02, y - 0.014 if abs(z) > 0.03 and z > 0 else y, 0.05 * (i % 3 - 1)):
            h = 0.020
            if i % 3 == 0:
                m.box(a, h, b, stone)
                m.gable(a, b, h, b * 0.60, THATCH, stone, 0.005, thick=0.005)
            else:
                for s in (-1, 1):
                    m.box(a, h * 0.8, 0.005, stone, 0, 0, s * (b / 2 - 0.0025))
                    m.box(0.005, h * 0.8, b, stone, s * (a / 2 - 0.0025), 0, 0)
                    m.face([(s * a / 2, h * 0.8, s * b / 2), (s * a / 2, h * 0.8, -s * b / 2), (s * a / 2, h * 0.8 + b * 0.55, 0)], [(0, 0), (.05, 0), (.02, .5)], stone)
                    m.face([(s * (a / 2 - 0.005), h * 0.8, -s * b / 2), (s * (a / 2 - 0.005), h * 0.8, s * b / 2), (s * (a / 2 - 0.005), h * 0.8 + b * 0.55, 0)], [(0, 0), (.05, 0), (.02, .5)], stone.shade(0.85))
            opening(m, 0, 0, 0.013, b / 2 + 0.0008, 0.004, DARK, False)
    # Temple of the Sun: a curved tower
    m.lathe([(0.021, y - 0.014), (0.018, y + 0.022)], 12, stone.shade(1.08), 0.010, 0, 0.046)
    m.lathe([(0.018, y + 0.022), (0.014, y + 0.022), (0.014, y + 0.004)], 12, stone, 0.010, 0, 0.046, smooth=False)
    m.stairs(0.016, 0.0, 0.0, 0.070, 0.168, 0.088, stone.shade(1.05), 12)
    for x, z in ((-0.140, 0.150), (0.130, 0.140), (0.150, 0.060)):
        for k in range(1):      # llamas
            with m.at(x, z, 0.014, x * 9):
                m.vault(0.018, 0.008, 0.007, 0.008, WHITE.on("felt"), WHITE)
                m.bar((0.008, 0.012, 0), (0.011, 0.025, 0), 0.0024, WHITE.on("felt"), 0.002, 5)
                for a in (-0.006, 0.006): m.bar((a, 0, 0), (a, 0.009, 0), 0.0018, WHITE.on("felt"), sides=3)


@wonder("Angkor Wat", (1, 0.66, 1))
def angkor_wat(m):
    stone = Paint("ashlar", (0.80, 0.76, 0.66))
    m.box(0.400, 0.004, 0.400, POOL, foot=FOOT)
    m.box(0.330, 0.012, 0.330, stone.shade(0.92), 0, 0, -0.020, top=LAWN)
    m.box(0.030, 0.013, 0.100, stone.shade(1.05), 0, 0, 0.158, top=PAVING)
    def gallery(size, y, h, z0, towers, r, th):
        t = 0.018
        for k in range(4):
            with m.at(0, z0, y, k * math.pi / 2):
                m.box(size, h * 0.35, t, stone, 0, 0, size / 2 - t / 2)
                m.walls(m.ring(size, t, 0, size / 2 - t / 2), h * 0.35, h, Paint("stucco_ground", (0.82, 0.78, 0.68)), 0.9)
                m.vault(size, t, h, 0.010, stone.on("slates").shade(1.1), stone, 0, size / 2 - t / 2)
                m.box(0.026, h * 1.3, 0.030, stone, 0, 0, size / 2 - 0.004)
                m.gable(0.030, 0.026, h * 1.3, 0.012, stone, stone, 0.002, 0, size / 2 - 0.004, math.pi / 2)
                opening(m, 0, 0, h * 0.95, size / 2 + 0.0116, 0.006, DARK, False)
        if towers:
            for a in (-1, 1):
                for b in (-1, 1): shikhara(m, a * (size / 2 - t / 2), z0 + b * (size / 2 - t / 2), r, th, y + h * 0.8, stone.shade(1.04), 12)
    gallery(0.290, 0.012, 0.022, -0.020, False, 0, 0)
    m.box(0.200, 0.018, 0.200, stone, 0, 0.012, -0.030, top=PAVING)
    gallery(0.190, 0.030, 0.024, -0.030, True, 0.014, 0.046)
    m.steps(0.118, 0.118, 3, 0.012, 0.005, stone, 0, -0.030, 0.030)
    gallery(0.098, 0.066, 0.022, -0.030, True, 0.0165, 0.078)
    m.box(0.036, 0.040, 0.036, stone, 0, 0.066, -0.030)
    shikhara(m, 0, -0.030, 0.023, 0.120, 0.100, stone.shade(1.08), 16)
    for k in range(4):
        with m.at(0, -0.030, 0.030, k * math.pi / 2): m.stairs(0.018, 0, 0, 0.036, 0.074, 0.050, stone.shade(1.08), 6)
    for x in (-0.13, -0.05, 0.05, 0.13): m.tree(x, 0.125, 0.055, 0.010, kind="palm")


@wonder("Alhambra")
def alhambra(m):
    red = Paint("plaster", (1.02, 0.66, 0.48))
    stone = red
    m.lathe([(0.205, FOOT), (0.180, 0.030), (0.172, 0.036), (0, 0.036)], 14, Paint("garden", (0.88, 0.96, 0.80)), smooth=False)
    y = 0.034
    def tower(x, z, w, d, h, roofed=False):
        m.box(w, h, d, stone, x, y, z, foot=-0.03)
        if roofed: m.hip(w, d, y + h, 0.018, TERRACOTTA, 0.005, x, z)
        else:
            with m.at(x, z): roman.merlons(m, w, d, y + h, red, max(3, int(w / 0.014)), max(3, int(d / 0.014)), 0.007, 0.009)
        with m.at(x, z):
            for i in range(max(1, int(w / 0.024))): opening(m, (i + 0.5) * w / max(1, int(w / 0.024)) - w / 2, y + h - 0.030, y + h - 0.012, d / 2 + 0.0007, 0.0046)
    # Citadel to the left, palaces, tower of Comares
    tower(-0.130, 0.040, 0.050, 0.050, 0.105)
    tower(-0.150, -0.060, 0.036, 0.036, 0.075)
    tower(-0.070, -0.075, 0.034, 0.034, 0.070)
    tower(0.045, -0.070, 0.062, 0.058, 0.110)
    tower(0.140, -0.040, 0.040, 0.040, 0.076, True)
    tower(0.120, 0.070, 0.038, 0.038, 0.066, True)
    for x0, z0, x1, z1 in ((-0.150, 0.040, -0.150, -0.060), (-0.150, -0.078, -0.070, -0.090), (-0.070, -0.088, 0.045, -0.095), (0.076, -0.080, 0.140, -0.055), (-0.105, 0.060, -0.030, 0.082), (0.150, -0.040, 0.136, 0.070)):
        le = math.hypot(x1 - x0, z1 - z0)
        with m.at((x0 + x1) / 2, (z0 + z1) / 2, y, math.atan2(-(z1 - z0), x1 - x0)):
            m.box(le, 0.042, 0.010, stone, foot=-0.03)
            if m.fine: roman.merlons(m, le, 0.012, 0.042, red, max(2, int(le / 0.014)), size=0.006, h=0.007)
    # Court of the Lions
    cx, cz, w, d = 0.045, 0.022, 0.130, 0.092
    for x, z, a, b, turn in ((0, -d / 2, w, 0.026, 0), (0, d / 2, w, 0.026, 0), (-w / 2, 0, d, 0.024, 1), (w / 2, 0, d, 0.024, 1)):
        with m.at(cx + x, cz + z, y, math.pi / 2 if turn else 0):
            m.walls(m.ring(a, b), 0, 0.028, Paint("stucco_ground", (1.04, 0.90, 0.74)), 0.55)
            m.gable(a, b, 0.028, 0.010, TERRACOTTA, red, 0.004)
    m.cover(m.ring(w - 0.024, d - 0.026, cx, cz), y + 0.003, PAVING)
    m.lathe([(0.010, y + 0.003), (0.010, y + 0.008), (0.003, y + 0.009), (0.003, y + 0.014), (0.008, y + 0.016), (0, y + 0.015)], 10, MARBLE, cx, 0, cz, smooth=False)
    m.box(0.044, 0.050, 0.044, red, -0.030, y, -0.018)
    m.hip(0.044, 0.044, y + 0.050, 0.020, TERRACOTTA, 0.006, -0.030, -0.018)
    for x, z in ((-0.060, 0.020), (-0.085, 0.000), (-0.045, 0.045), (-0.100, 0.100), (0.040, 0.105), (0.080, 0.120), (0.165, 0.020), (-0.020, 0.120)): m.tree(x, z, 0.075, y - 0.006 if z < 0.09 else 0.020, kind="cypress")


def _moved(m, make, z):
    with m.at(0, z): make(m)


MODELS["wonder/Notre Dame"] = stretched(lambda m: _moved(m, notre_dame, 0.014), 0.95, 1.04, 1.15)      # 128 by 48 m, towers 69 m


def notre_dame(m):
    """Square towers, rose, gallery of kings, flèche, flying buttresses"""
    stone = Paint("ashlar", (0.98, 0.94, 0.85))
    lancets = Paint("gothic", (1.02, 0.98, 0.90))
    m.box(0.300, 0.008, 0.344, Paint("cobbles", (1, 0.99, 0.96)), 0, 0, -0.014, foot=FOOT)
    y = 0.008
    front, back = 0.105, -0.140
    nw, nh, rise = 0.058, 0.104, 0.040
    mid, length = (front + back) / 2, front - back
    m.walls(m.ring(nw, length, 0, mid), y, y + nh, stone)
    for s in (1, -1): m.storey(s * (nw / 2 + 0.0004), front if s > 0 else back, s * (nw / 2 + 0.0004), back if s > 0 else front, y + 0.056, y + nh, lancets, 0.60)
    m.gable(length, nw, y + nh, rise, LEAD, stone, 0.003, 0, mid, math.pi / 2, end=0.002)
    for s in (1, -1):
        m.storey(s * 0.066, front - 0.010 if s > 0 else back + 0.020, s * 0.066, back + 0.020 if s > 0 else front - 0.010, y, y + 0.040, lancets, 0.70, below=0.05)
        with m.at(s * 0.0475, mid, 0, s * math.pi / 2): m.slope((-length / 2 + 0.01, y + 0.039, 0.0215), (length / 2 - 0.01, y + 0.039, 0.0215), (length / 2 - 0.01, y + 0.052, -0.0185), (-length / 2 + 0.01, y + 0.052, -0.0185), LEAD, 0.003)
        if m.fine:
            for i in range(9):
                z = front - 0.034 - i * 0.0245
                if abs(z + 0.030) < 0.026: continue
                m.box(0.013, 0.062, 0.005, stone, s * 0.073, y, z, foot=FOOT)
                m.lathe([(0.004, y + 0.062), (0, y + 0.078)], 4, stone, s * 0.073, 0, z)
                m.bar((s * 0.071, y + 0.058, z), (s * nw / 2, y + 0.090, z), 0.0022, stone, sides=4)
    # Transept with its own rose
    m.walls(m.ring(0.144, 0.044, 0, -0.030), y, y + nh, stone, below=0.05)
    m.gable(0.144, 0.044, y + nh, 0.036, LEAD, stone, 0.003, 0, -0.030, end=0.002)
    if m.fine:
        for s in (-1, 1):
            with m.at(0, -0.030, 0, s * math.pi / 2): rose(m, 0, y + 0.076, 0.0724, 0.013)
    # Round choir with a ring of buttresses
    m.lathe([(0.066, FOOT), (0.066, y + 0.040)], 16, lancets, 0, 0, back + 0.020, repeat=16)
    m.lathe([(0.068, y + 0.039), (nw / 2, y + 0.052)], 16, LEAD, 0, 0, back + 0.020)
    m.lathe([(nw / 2, y + 0.05), (nw / 2, y + nh)], 14, lancets, 0, 0, back, repeat=8)
    m.lathe([(nw / 2 + 0.003, y + nh), (0, y + nh + rise)], 14, LEAD, 0, 0, back)
    spire(m, 0, -0.030, 0.013, y + nh + 0.030, 0.105, LEAD, 8)
    # West front in three storeys
    fw, fz = 0.136, front + 0.020
    m.box(fw, 0.100, 0.044, stone, 0, y, front, foot=FOOT)
    z = front + 0.0222
    for x, k in ((0, 1.12), (-0.044, 1.0), (0.044, 1.0)):
        for q, p, o in ((1.45, stone.shade(1.08), 0.0004), (1.15, stone.shade(0.80), 0.0010), (0.85, Paint("planks", (0.50, 0.32, 0.22)), 0.0016)):
            r = 0.0115 * k * q
            m.face([(x - r, y, z + o), (x + r, y, z + o), (x + r, y + 0.022 * k, z + o), (x + r * 0.6, y + 0.022 * k + r * 0.95, z + o), (x, y + 0.022 * k + r * 1.35, z + o), (x - r * 0.6, y + 0.022 * k + r * 0.95, z + o), (x - r, y + 0.022 * k, z + o)], [(0.01, .5)] * 7, p)
    m.box(fw + 0.004, 0.009, 0.048, stone.shade(0.82), 0, y + 0.044, front)
    if m.fine:
        for i in range(24): m.box(0.0030, 0.008, 0.003, stone.shade(1.1), -0.064 + i * 0.00557, y + 0.0445, front + 0.0245)
        rose(m, 0, y + 0.074, z, 0.0150)
        for s in (-1, 1):
            for t in (-1, 1): opening(m, s * 0.044 + t * 0.0075, y + 0.058, y + 0.086, z + 0.0004, 0.0055)
    m.walls(m.ring(fw, 0.044, 0, front), y + 0.100, y + 0.116, Paint("stucco_ground", (1.0, 0.95, 0.86)), 0.62)
    m.cover(m.ring(fw, 0.044, 0, front), y + 0.116, LEAD)
    for s in (-1, 1):
        x = s * 0.0455
        m.box(0.044, 0.060, 0.044, stone, x, y + 0.112, front)
        for k in range(4):
            with m.at(x, front, 0, k * math.pi / 2):
                for t in (-1, 1): opening(m, t * 0.0088, y + 0.120, y + 0.162, 0.0224, 0.0062)
        m.box(0.048, 0.006, 0.048, stone.shade(1.06), x, y + 0.170, front, bottom=True)
        roman.merlons(m, 0.046, 0.046, y + 0.176, stone, 5, 5, 0.004, 0.004)
    for x in (-0.115, 0.115):
        for zz in (0.060, -0.020, -0.100): m.tree(x, zz, 0.07, y)


@wonder("Sistine Chapel")
def sistine(m):
    wall = Paint("brick", (1.0, 0.80, 0.62))
    trim = Paint("marble", (1.04, 1.0, 0.92))
    m.box(0.300, 0.008, 0.360, PAVING, foot=FOOT)
    w, d, h, y = 0.100, 0.260, 0.130, 0.008
    z = -0.030
    m.box(w, h, d, wall, 0, y, z)
    if m.fine:
        for s in (-1, 1):
            with m.at(0, z, 0, s * math.pi / 2):
                for i in range(6):
                    x = (i - 2.5) * 0.041
                    opening(m, x, y + 0.074, y + 0.108, w / 2 + 0.0012, 0.0085, trim)
                    opening(m, x, y + 0.076, y + 0.106, w / 2 + 0.0020, 0.0068, Paint("pool", (0.35, 0.42, 0.55)))
                    m.box(0.006, h - 0.006, 0.006, wall.shade(0.94), x + 0.0205, y, w / 2 + 0.003)
        roman.merlons(m, w + 0.004, d + 0.004, y + h + 0.004, wall, 8, 20, 0.008, 0.010)
    m.box(w + 0.006, 0.005, d + 0.006, trim, 0, y + h - 0.001, z, bottom=True)
    m.gable(d - 0.014, w - 0.014, y + h + 0.004, 0.022, TERRACOTTA, wall, 0, 0, z, math.pi / 2, end=0)
    front = z + d / 2
    for x in (-0.026, 0.026): opening(m, x, y + 0.074, y + 0.108, front + 0.0012, 0.0078, Paint("pool", (0.35, 0.42, 0.55)))
    m.box(0.036, 0.050, 0.006, trim, 0, y, front + 0.003)
    opening(m, 0, y, y + 0.036, front + 0.0066, 0.010, Paint("planks", (0.46, 0.30, 0.20)), False)
    with m.at(0, front + 0.004): m.gable(0.008, 0.042, y + 0.050, 0.010, TERRACOTTA, trim, 0.002, turn=math.pi / 2)
    m.lathe([(0.0020, y + h + 0.020), (0.0020, y + h + 0.056), (0.0034, y + h + 0.057), (0, y + h + 0.062)], 6, Paint("metal", (0.60, 0.44, 0.34)), 0.024, 0, z + 0.040)
    # Palace wings and a cloister court with a fountain
    for s in (-1, 1):
        x = s * 0.100
        o = m.ring(0.056, 0.220, x, -0.060)
        m.walls(o, y, y + 0.034, Paint("stucco_ground", (1.04, 0.88, 0.68)), 0.9, below=0.05)
        m.walls(o, y + 0.034, y + 0.068, Paint("stucco_upper", (1.04, 0.88, 0.68)), 0.9)
        m.gable(0.220, 0.056, y + 0.068, 0.014, TERRACOTTA, OCHRE, 0.005, x, -0.060, math.pi / 2)
    m.lathe([(0.030, y), (0.030, y + 0.008), (0.026, y + 0.008), (0.026, y + 0.005), (0, y + 0.005)], 14, trim, 0.080, 0, 0.120, smooth=False)
    m.lathe([(0.005, y + 0.005), (0.004, y + 0.018), (0.012, y + 0.021), (0, y + 0.020)], 9, trim, 0.080, 0, 0.120)
    for x, zz in ((-0.110, 0.080), (-0.085, 0.120), (-0.120, 0.150)): m.tree(x, zz, 0.085, y, kind="cypress")


OCHRE = Paint("plaster", (1.04, 0.88, 0.68))


@wonder("Forbidden Palace")
def forbidden_palace(m):
    m.box(0.390, 0.008, 0.390, Paint("paving", (0.94, 0.92, 0.88)), foot=FOOT)
    # Moat and red walls with corner towers
    for k in range(4):
        with turned(m, k * math.pi / 2):
            if k: m.box(0.350, 0.034, 0.012, VERMILION, 0, 0.008, 0.169)
            if k: m.gable(0.350, 0.014, 0.042, 0.007, IMPERIAL, VERMILION, 0.003, 0, 0.169, ridge=False)
            with m.at(0.169, 0.169, 0.008):
                m.box(0.034, 0.036, 0.034, VERMILION)
                hall(m, 0.032, 0.032, 0.014, 0.018, IMPERIAL, y=0.036, bays=3, double=True, over=0.006)
    # Meridian gate: a U of red with halls on top
    m.box(0.350, 0.036, 0.022, VERMILION, 0, 0.008, 0.165)
    for x in (-0.024, 0, 0.024): opening(m, x, 0.008, 0.032, 0.1766, 0.0072)
    hall(m, 0.120, 0.030, 0.020, 0.024, IMPERIAL, 0, 0.165, 0.044, bays=7, double=True, over=0.008)
    # River with bridges
    m.box(0.300, 0.0025, 0.012, MARBLE, 0, 0.008, 0.122, top=POOL)
    for x in (-0.020, 0, 0.020): m.vault(0.018, 0.008, 0.008, 0.006, MARBLE, MARBLE, x, 0.122, math.pi / 2, parts=5)
    # Hall of Supreme Harmony on three marble terraces, smaller halls behind
    y = 0.008
    for i in range(3):
        a, b = 0.210 - i * 0.022, 0.170 - i * 0.022
        m.box(a, 0.012, b, MARBLE.shade(0.98), 0, y, -0.010, top=PAVING)
        y += 0.012
        with m.at(0, -0.010): balustrade(m, a, b, y)
    m.stairs(0.044, 0, 0.008, y, 0.102, 0.062, MARBLE, 9)
    hall(m, 0.152, 0.082, 0.030, 0.038, IMPERIAL, 0, 0.004, y, bays=11, double=True, over=0.013)
    hall(m, 0.050, 0.044, 0.024, 0.024, IMPERIAL, 0, -0.068, y, bays=3, over=0.009)
    hall(m, 0.120, 0.048, 0.030, 0.034, IMPERIAL, 0, -0.128, 0.008, bays=9, double=True, over=0.010)
    for s in (-1, 1):
        for z in (0.055, -0.045):
            with m.at(s * 0.142, z, 0.008, -s * math.pi / 2): hall(m, 0.080, 0.024, 0.020, 0.016, IMPERIAL, bays=5, over=0.006)
    if m.fine:
        for s in (-1, 1):
            for z in (0.085, 0.100): m.lathe([(0.004, 0.008), (0.003, 0.014), (0.006, 0.020), (0, 0.024)], 7, BRONZE, s * 0.036, 0, z)


@wonder("Leaning Tower of Pisa")
def pisa(m):
    stone = Paint("marble", (1.06, 1.04, 0.99))
    m.lathe([(0.180, FOOT), (0.176, 0.004), (0, 0.004)], 18, LAWN, smooth=False)
    lean = math.radians(4.0)
    first = len(m.pos)
    r = 0.041
    x0 = -0.030
    m.lathe([(r * 1.10, -0.02), (r * 1.10, 0.010), (r, 0.012), (r, 0.052)], 24, stone, x0)
    if m.fine:
        for i in range(15):
            a = i * 2 * math.pi / 15
            m.column(x0 + math.sin(a) * r * 1.03, math.cos(a) * r * 1.03, 0.012, 0.030, 0.0030, stone, 5, base=False)
    m.lathe([(r * 1.10, 0.050), (r * 1.10, 0.055), (r * 0.9, 0.056)], 24, stone.shade(1.05), x0, smooth=False)
    y = 0.056
    for level in range(6):
        h = 0.0345
        m.lathe([(r * 0.82, y), (r * 0.82, y + h)], 20, stone.shade(0.72), x0)
        n = 26 if m.fine else 0
        for i in range(n):
            a = i * 2 * math.pi / n
            m.bar((x0 + math.sin(a) * r, y, math.cos(a) * r), (x0 + math.sin(a) * r, y + h * 0.72, math.cos(a) * r), 0.0020, stone, sides=4)
        if n:      # the arches' solid part
            m.lathe([(r * 0.95, y + h * 0.70), (r * 1.04, y + h * 0.80), (r * 1.04, y + h * 0.9)], 26, stone, x0)
        m.lathe([(r * 1.05, y + h * 0.90), (r * 1.09, y + h), (r * 0.82, y + h + 0.0005)], 24, stone.shade(1.06), x0, smooth=False)
        y += h
    r2 = r * 0.74
    m.lathe([(r2, y), (r2, y + 0.032), (r2 * 1.10, y + 0.034), (r2 * 1.10, y + 0.038), (0, y + 0.038)], 20, stone, x0, smooth=False)
    for i in range(6):
        with m.at(x0, 0, 0, i * math.pi / 3): opening(m, 0, y + 0.004, y + 0.028, r2 + 0.0010, 0.0075)
    # Everything so far leans
    c, s = math.cos(lean), math.sin(lean)
    for i in range(first, len(m.pos)):
        px, py, pz = m.pos[i]
        m.pos[i] = (x0 + (px - x0) * c + py * s, py * c - (px - x0) * s, pz)
        nx, ny, nz = m.nor[i]
        m.nor[i] = (nx * c + ny * s, ny * c - nx * s, nz)
    # Cathedral behind it
    with m.at(0.105, -0.055, 0.004, 0.25):
        for w, d, z in ((0.058, 0.190, 0), (0.130, 0.046, -0.030)):
            o = m.ring(w, d, 0, z)
            m.walls(o, 0, 0.034, Paint("stucco_ground", (1.06, 1.04, 0.99)), 0.62, below=0.05)
            m.walls(o, 0.034, 0.062, Paint("stucco_ground", (1.02, 1.0, 0.95)), 0.62)
            m.gable(max(w, d), min(w, d), 0.062, 0.018, Paint("sheet", (0.82, 0.86, 0.90)), stone, 0.003, 0, z, math.pi / 2 if d > w else 0)
        m.lathe([(0.026, 0.066), (0.026, 0.084)], 14, stone, 0, 0, -0.030)
        m.dome(0.027, 0.032, 0.084, Paint("sheet", (0.80, 0.84, 0.88)), 14, 0, -0.030, 5, 0.010)


@wonder("Himeji Castle")
def himeji(m):
    stone = Paint("rubble", (0.88, 0.86, 0.82), scale=1.4)
    white = Paint("asian_upper", (1.10, 1.10, 1.08))
    plaster = Paint("plaster", (1.10, 1.09, 1.06))
    tile = Paint("glazed", (0.66, 0.70, 0.76))
    m.box(0.370, 0.006, 0.370, LAWN, foot=FOOT)
    tapered(m, 0.300, 0.280, 0.276, 0.256, 0.0, 0.036, stone, 0, -0.020, top=Paint("dirt", (1.05, 1, 0.9)))
    def keep(x, z, w, d, floors, base, y):
        tapered(m, w + 0.030, d + 0.030, w + 0.004, d + 0.004, y, y + base, stone, x, z)
        y += base
        for i in range(floors):
            k = 1 - i * 0.60 / floors
            a, b, h = w * k, d * k, 0.019
            m.walls(m.ring(a, b, x, z), y, y + h, plaster)
            if m.fine:
                for q in range(4):
                    with m.at(x, z, 0, q * math.pi / 2):
                        half = (b if q % 2 == 0 else a) / 2
                        n = max(2, int((a if q % 2 == 0 else b) / 0.014))
                        for j in range(n): m.sheet(*[(px, py, half + 0.0006) for px, py in (((j + 0.5) / n * 2 * (a if q % 2 == 0 else b) / 2 - (a if q % 2 == 0 else b) / 2 - 0.0022, y + 0.008), ((j + 0.5) / n * (a if q % 2 == 0 else b) - (a if q % 2 == 0 else b) / 2 + 0.0022, y + 0.008), ((j + 0.5) / n * (a if q % 2 == 0 else b) - (a if q % 2 == 0 else b) / 2 + 0.0022, y + 0.016), ((j + 0.5) / n * (a if q % 2 == 0 else b) - (a if q % 2 == 0 else b) / 2 - 0.0022, y + 0.016))], DARK, fit=True)
            y += h
            with m.at(x, z):
                if i < floors - 1:
                    skirt(m, a, b, y, 0.011, 0.012, tile)
                    if i % 2 == 0:     # gables on the skirts
                        for q in (0, 2):
                            with m.at(0, 0, 0, q * math.pi / 2): m.gable(0.024, a * 0.42, y + 0.001, 0.020, tile, plaster, 0.004, 0, b / 2 + 0.002, math.pi / 2)
                    y += 0.008
                else: swept(m, None, a, b, y, 0.030, 0.012, roof_paint=tile, ends=plaster)
    keep(0.020, -0.040, 0.120, 0.096, 5, 0.056, 0.036)
    keep(-0.090, -0.070, 0.050, 0.046, 3, 0.022, 0.036)
    keep(-0.085, 0.035, 0.044, 0.042, 2, 0.020, 0.036)
    for x, z, le, turn in ((0.0, 0.092, 0.250, 0), (-0.122, 0.0, 0.170, math.pi / 2), (0.128, -0.010, 0.190, math.pi / 2)):
        with m.at(x, z, 0.036, turn):
            m.box(le, 0.018, 0.008, plaster)
            m.gable(le, 0.010, 0.018, 0.006, tile, plaster, 0.003, ridge=False)
    with m.at(0.070, 0.092, 0.030): hall(m, 0.040, 0.024, 0.022, 0.016, tile, bays=3, wall=TIMBER, over=0.007)
    m.stairs(0.026, 0.070, 0.006, 0.036, 0.152, 0.112, stone, 6)
    pink = Paint("foliage", (1.5, 1.0, 1.65))
    for x, z in ((-0.150, 0.150), (-0.100, 0.160), (-0.030, 0.152), (0.140, 0.150), (0.165, 0.080), (-0.168, 0.060)):
        m.bar((x, 0, z), (x, 0.030, z), 0.0024, TIMBER, sides=3)
        m.crown(x, 0.018, z, 0.022, 0.034, pink, 7)


@wonder("Taj Mahal", (1, 0.88, 1))
def taj_mahal(m):
    white = Paint("marble", (1.12, 1.10, 1.07))
    plain = Paint("plaster", (1.10, 1.08, 1.05))
    red = Paint("ashlar", (0.98, 0.58, 0.44))
    m.box(0.390, 0.006, 0.390, LAWN, foot=FOOT)
    m.box(0.390, 0.010, 0.246, red, 0, 0.004, -0.075, top=Paint("paving", (1.0, 0.82, 0.70)))
    m.box(0.232, 0.018, 0.232, white, 0, 0.014, -0.075, top=Paint("paving", (1.10, 1.08, 1.04)))
    y, z0 = 0.032, -0.075
    s, c = 0.134, 0.028      # chamfered square
    o = [(-s / 2 + c, s / 2), (s / 2 - c, s / 2), (s / 2, s / 2 - c), (s / 2, -s / 2 + c), (s / 2 - c, -s / 2), (-s / 2 + c, -s / 2), (-s / 2, -s / 2 + c), (-s / 2, s / 2 - c)]
    o = [(a, b + z0) for a, b in o]
    h = 0.070
    m.walls(o, y, y + h, plain)
    m.cover(o, y + h, white)
    for k in range(4):
        with m.at(0, z0, 0, k * math.pi / 2):
            m.box(0.044, h + 0.012, 0.006, white, 0, y, s / 2 + 0.001)
            opening(m, 0, y, y + 0.066, s / 2 + 0.0046, 0.0165, plain.shade(0.62), True, 8)
            opening(m, 0, y, y + 0.030, s / 2 + 0.0054, 0.006, DARK)
            for t in (-1, 1):
                for yy in (0.004, 0.036): opening(m, t * 0.036, y + yy, y + yy + 0.026, s / 2 + 0.0010, 0.0056, plain.shade(0.60))
        with m.at(0, z0, 0, k * math.pi / 2 + math.pi / 4):
            for yy in (0.004, 0.036): opening(m, 0, y + yy, y + yy + 0.026, (s - c) / math.sqrt(2) + 0.0008, 0.0085, plain.shade(0.60))
    top = y + h
    m.lathe([(0.038, top), (0.038, top + 0.020), (0.040, top + 0.022)], 20, white, 0, 0, z0)
    m.lathe([(0.038, top + 0.021), (0.0440, top + 0.034), (0.0430, top + 0.050), (0.032, top + 0.070), (0.014, top + 0.083), (0.004, top + 0.090)], 22, plain, 0, 0, z0, fit=True, repeat=0.4)
    m.lathe([(0.005, top + 0.088), (0.007, top + 0.092), (0.002, top + 0.098), (0.003, top + 0.104), (0, top + 0.118)], 7, GOLD, 0, 0, z0)
    for a in (-1, 1):
        for b in (-1, 1):
            x, z = a * 0.042, z0 + b * 0.042
            for i in range(6 if m.fine else 0): m.bar((x + math.sin(i * 1.047) * 0.0095, top, z + math.cos(i * 1.047) * 0.0095), (x + math.sin(i * 1.047) * 0.0095, top + 0.014, z + math.cos(i * 1.047) * 0.0095), 0.0012, white, sides=3)
            m.lathe([(0.013, top + 0.013), (0.013, top + 0.0155), (0.0105, top + 0.016)], 10, white, x, 0, z)
            m.dome(0.0105, 0.013, top + 0.016, plain, 10, x, z, 4, 0.006)
            # Minarets at the corners of the plinth
            mx, mz = a * 0.108, z0 + b * 0.108
            m.lathe([(0.0088, y - 0.004), (0.0064, y + 0.088)], 10, plain, mx, 0, mz)
            for yy in (0.029, 0.058, 0.087): m.lathe([(0.0072, y + yy - 0.004), (0.0112, y + yy), (0.0112, y + yy + 0.002), (0.006, y + yy + 0.0025)], 10, white, mx, 0, mz)
            for i in range(4 if m.fine else 0): m.bar((mx + math.sin(i * 1.57) * 0.005, y + 0.089, mz + math.cos(i * 1.57) * 0.005), (mx + math.sin(i * 1.57) * 0.005, y + 0.099, mz + math.cos(i * 1.57) * 0.005), 0.0010, white, sides=3)
            m.dome(0.0072, 0.010, y + 0.099, plain, 9, mx, mz, 3, 0.005)
    # Mosque and guest house in red stone
    for s2 in (-1, 1):
        with m.at(s2 * 0.166, z0, 0.014, -s2 * math.pi / 2):
            m.walls(m.ring(0.100, 0.038), 0, 0.036, Paint("stucco_ground", (1.0, 0.62, 0.48)), 0.9)
            m.cover(m.ring(0.100, 0.038), 0.036, red)
            for x, r in ((-0.032, 0.013), (0, 0.016), (0.032, 0.013)): m.dome(r, r * 1.1, 0.038, plain, 10, x, 0, 4, 0.005)
    # Long pool between cypresses
    m.box(0.022, 0.004, 0.135, white, 0, 0.004, 0.115, top=POOL)
    for s2 in (-1, 1):
        m.box(0.110, 0.002, 0.010, PAVING, s2 * 0.070, 0.005, 0.110)
        for i in range(6 if m.fine else 3): m.tree(s2 * 0.022, 0.058 + i * (0.024 if m.fine else 0.05), 0.030, 0.004, kind="cypress")
        for i in range(3): m.tree(s2 * (0.080 + i * 0.035), 0.160, 0.055, 0.004)


@wonder("Porcelain Tower", (1, 0.90, 1))
def porcelain_tower(m):
    white = Paint("stucco_ground", (1.12, 1.14, 1.12))
    green = Paint("glazed", (0.36, 0.72, 0.52))
    m.box(0.300, 0.008, 0.300, Paint("paving", (0.96, 0.95, 0.90)), foot=FOOT)
    m.lathe([(0.098, 0.008), (0.098, 0.018), (0.090, 0.018), (0.090, 0.028), (0, 0.028)], 8, MARBLE, smooth=False, turn=math.pi / 8)
    y, r = 0.028, 0.060
    for i in range(9):
        h = 0.030 - i * 0.0008
        m.lathe([(r, y), (r * 0.985, y + h)], 8, white, turn=math.pi / 8, repeat=8, smooth=False)
        m.lathe([(r * 1.34, y + h - 0.003), (r * 0.96, y + h + 0.010)], 8, green, turn=math.pi / 8, smooth=False)
        if m.fine:
            m.lathe([(r * 1.04, y + h - 0.004), (r * 1.33, y + h - 0.0035)], 8, VERMILION, turn=math.pi / 8, smooth=False)
            for k in range(8):
                a = k * math.pi / 4 + math.pi / 8
                m.bar((math.sin(a) * r * 1.02, y + h + 0.008, math.cos(a) * r * 1.02), (math.sin(a) * r * 1.40, y + h + 0.001, math.cos(a) * r * 1.40), 0.0018, GOLD, 0.0012, 4)
        y += h + 0.006
        r *= 0.935
    m.lathe([(r * 1.30, y - 0.002), (r * 0.5, y + 0.014), (0.004, y + 0.022)], 8, green, turn=math.pi / 8)
    m.lathe([(0.004, y + 0.018), (0.009, y + 0.028), (0.003, y + 0.034), (0.007, y + 0.040), (0.0025, y + 0.046), (0.005, y + 0.051), (0, y + 0.070)], 8, GOLD)
    with m.at(0, 0.124, 0.008): hall(m, 0.080, 0.034, 0.024, 0.022, GREYTILE, bays=5, over=0.009)
    for x, z in ((-0.115, 0.090), (0.115, 0.095), (-0.120, -0.090), (0.118, -0.100)): m.tree(x, z, 0.085, 0.006, kind="pine")


@wonder("Kremlin")
def kremlin(m):
    red = Paint("brick", (0.96, 0.46, 0.36))
    white = Paint("plaster", (1.08, 1.06, 1.0))
    green = Paint("glazed", (0.30, 0.56, 0.42))
    m.box(0.380, 0.006, 0.370, Paint("cobbles", (0.9, 0.86, 0.84)), foot=FOOT)
    def spasskaya(x, z, k=1.0):
        with m.at(x, z, 0, 0, k):
            m.box(0.044, 0.090, 0.040, red, foot=FOOT)
            m.box(0.048, 0.006, 0.044, white, 0, 0.088, 0, bottom=True)
            m.box(0.032, 0.040, 0.030, red, 0, 0.094, 0)
            m.face([(math.sin(-i * math.pi / 5) * 0.011, 0.116 + math.cos(i * math.pi / 5) * 0.011, 0.0156) for i in range(10)], [(0.01, .5)] * 10, Paint("plaster", (0.16, 0.16, 0.18)))
            m.box(0.0012, 0.009, 0.0004, GOLD, 0, 0.116, 0.0160)
            m.box(0.006, 0.0012, 0.0004, GOLD, 0.003, 0.116, 0.0160)
            m.box(0.034, 0.004, 0.032, white, 0, 0.134, 0, bottom=True)
            m.lathe([(0.018, 0.138), (0.014, 0.158), (0.013, 0.162)], 8, red)
            m.lathe([(0.016, 0.160), (0.006, 0.192), (0, 0.212)], 8, green)
            m.lathe([(0.001, 0.208), (0.007, 0.217), (0.001, 0.226), (0, 0.226)], 5, Paint("metal", (0.95, 0.20, 0.16)))
            opening(m, 0, 0, 0.034, 0.0206, 0.009)
    spasskaya(0.070, 0.165)
    for (x0, z0), (x1, z1) in (((-0.180, 0.165), (0.180, 0.165)), ((-0.180, 0.165), (-0.180, -0.060)), ((0.180, 0.165), (0.180, -0.060))):
        le = math.hypot(x1 - x0, z1 - z0)
        with m.at((x0 + x1) / 2, (z0 + z1) / 2, 0, math.atan2(-(z1 - z0), x1 - x0)):
            m.box(le, 0.040, 0.010, red, foot=FOOT)
            n = int(le / 0.012)
            for i in range(n if m.fine else 0): m.box(0.007, 0.008, 0.003, red.shade(1.06), (i + 0.5) / n * le - le / 2, 0.040, 0.002)
    for x, z, h in ((-0.180, 0.165, 0.074), (0.180, 0.165, 0.074), (-0.060, 0.165, 0.060), (-0.180, 0.020, 0.060), (0.180, 0.010, 0.060)):
        m.lathe([(0.018, FOOT), (0.017, h)], 10, red, x, 0, z)
        m.lathe([(0.019, h), (0.019, h + 0.004), (0.009, h + 0.022), (0.009, h + 0.028), (0.011, h + 0.029), (0, h + 0.064)], 10, green, x, 0, z)
    # St Basil's
    with m.at(-0.080, 0.050, 0.004):
        m.box(0.150, 0.016, 0.140, red.shade(0.9), top=PAVING)
        m.walls(m.ring(0.130, 0.120), 0.016, 0.036, Paint("stucco_ground", (1.0, 0.56, 0.44)), 0.8)
        m.cover(m.ring(0.130, 0.120), 0.036, green)
        m.lathe([(0.021, 0.036), (0.020, 0.088), (0.024, 0.090)], 8, red)
        m.lathe([(0.022, 0.090), (0.007, 0.150), (0.006, 0.158)], 8, Paint("shingles", (0.96, 0.60, 0.42)))
        onion(m, 0, 0, 0.156, 0.007, GOLD, red, 0.006)
        domes = [(0.30, 0.56, 0.80), (0.92, 0.72, 0.28), (0.84, 0.30, 0.24), (0.36, 0.66, 0.44), (0.90, 0.88, 0.82), (0.30, 0.52, 0.72), (0.86, 0.46, 0.26), (0.40, 0.62, 0.36)]
        for i in range(8):
            a = i * math.pi / 4 + 0.39
            big = i % 2 == 0
            x, z = math.sin(a) * 0.044, math.cos(a) * 0.044
            rr, h = (0.0125, 0.052) if big else (0.0095, 0.030)
            m.lathe([(rr * 1.05, 0.036), (rr, 0.036 + h)], 8, red.shade(1.05), x, 0, z)
            start = len(m.col)
            onion(m, x, z, 0.034 + h, rr * 1.02, Paint("glazed", domes[i]), white, 0.008)
    # Cathedral of the Dormition and the bell tower of Ivan the Great
    with m.at(0.085, -0.060, 0.004):
        m.walls(m.ring(0.090, 0.066), 0, 0.034, Paint("stucco_ground", (1.08, 1.06, 1.0)), 0.8)
        m.box(0.090, 0.030, 0.066, white, 0, 0.034, 0, top=LEAD)
        for x, z, r in ((0, 0, 0.0125), (-0.028, 0.018, 0.0095), (0.028, 0.018, 0.0095), (-0.028, -0.018, 0.0095), (0.028, -0.018, 0.0095)): onion(m, x, z, 0.064, r, GOLD, white, 0.020)
    m.lathe([(0.020, 0.004), (0.018, 0.070), (0.020, 0.072), (0.015, 0.074), (0.014, 0.124), (0.016, 0.126), (0.011, 0.128), (0.010, 0.154)], 8, white, 0.010, 0, -0.060)
    onion(m, 0.010, -0.060, 0.152, 0.010, GOLD, white, 0.006)
    # Senate
    with m.at(0.030, -0.140, 0.004):
        o = m.ring(0.240, 0.050)
        m.walls(o, 0, 0.030, Paint("stucco_ground", (1.08, 0.92, 0.62)), 0.8)
        m.walls(o, 0.030, 0.058, Paint("stucco_upper", (1.08, 0.92, 0.62)), 0.8)
        m.hip(0.240, 0.050, 0.058, 0.014, green, 0.004)


# --- renaissance to now ---

@wonder("The Louvre")
def louvre(m):
    base, upper = Paint("stucco_ground", (1.02, 0.94, 0.80)), Paint("stucco_upper", (1.02, 0.94, 0.80))
    stone, slate = Paint("ashlar", (1.02, 0.94, 0.80)), Paint("slates", (0.56, 0.62, 0.72))
    m.box(0.390, 0.006, 0.380, Paint("paving", (1.0, 0.97, 0.90)), foot=FOOT)
    def wing(x, z, w, d, floors=2, roof=0.022):
        o = m.ring(w, d, x, z)
        m.walls(o, 0.006, 0.036, base, 0.72, below=0.05)
        for i in range(1, floors): m.walls(o, 0.006 + 0.030 * i, 0.036 + 0.030 * i, upper, 0.72)
        y = 0.006 + 0.030 * floors
        with m.at(x, z): m.box(w + 0.004, 0.004, d + 0.004, stone, y=y - 0.002, bottom=True)
        tapered(m, w, d, w - 0.024, d - 0.024, y + 0.002, y + roof, slate, x, z, top=LEAD)
        if m.fine:
            for k in range(int(max(w, d) / 0.05)):
                a = (k + 0.5) * 0.05 - max(w, d) / 2
                if w > d: m.box(0.006, 0.012, 0.006, stone, x + a, y + roof - 0.002, z)
                else: m.box(0.006, 0.012, 0.006, stone, x, y + roof - 0.002, z + a)
    wing(0, -0.155, 0.360, 0.046)
    for s in (-1, 1): wing(s * 0.160, 0.010, 0.044, 0.290)
    # Pavilions with taller domed roofs
    for x, z in ((0, -0.150), (-0.160, -0.150), (0.160, -0.150), (-0.160, 0.030), (0.160, 0.030), (-0.160, 0.160), (0.160, 0.160)):
        w = 0.060 if x == 0 else 0.052
        wing(x, z, w, 0.056, 3, 0.002)
        y = 0.096
        prev = None
        for k, (a, h) in enumerate(((1.0, 0), (0.90, 0.016), (0.68, 0.028), (0.44, 0.034))):
            o = [(px, y + h, pz) for px, pz in m.ring(w * a, 0.056 * a, x, z)]
            if prev:
                for e in range(4): m.sheet(prev[e], prev[(e + 1) % 4], o[(e + 1) % 4], o[e], slate, fit=True)
            prev = o
        m.cover([(p[0], p[2]) for p in prev], y + 0.034, LEAD)
        if m.fine: m.lathe([(0.003, y + 0.034), (0.0008, y + 0.056)], 5, STEEL, x, 0, z)
    # Glass pyramid with small ones and pools
    glass = Paint("curtain", (0.86, 1.02, 1.12))
    for x, z, w in ((0, 0.040, 0.092), (-0.066, 0.030, 0.022), (0.066, 0.030, 0.022), (0, -0.046, 0.022)):
        h = w * 0.61
        o = m.ring(w, w, x, z)
        for i in range(4):
            a, b = o[i], o[(i + 1) % 4]
            m.face([(a[0], 0.006, a[1]), (b[0], 0.006, b[1]), (x, 0.006 + h, z)], [(0, 0), (w * 1.6, 0), (w * 0.8, min(1, w * 9))], glass)
            m.bar((a[0], 0.006, a[1]), (x, 0.006 + h, z), 0.0010, STEEL, sides=3)
    for s in (-1, 1):
        for q in (0, 1):
            z = 0.040 + (q * 2 - 1) * 0.052
            m.face([(s * 0.012, 0.0085, z), (s * 0.090, 0.0085, z), (s * 0.052, 0.0085, z + (q * 2 - 1) * 0.026)][:: (1 if (s > 0) == (q == 0) else -1)], [(0, 0), (.1, 0), (.05, 1)], POOL, (0, 1, 0))
    m.arch(0.040, 0.034, 0.016, 0.013, 0.022, Paint("marble", (1.05, 0.90, 0.80)), 0, 0.006, 0.150)
    for s in (-1, 1): m.tree(s * 0.080, 0.140, 0.05, 0.004)


@wonder("Big Ben", (1, 0.85, 1))
def big_ben(m):
    stone, gothic = Paint("ashlar", (1.02, 0.86, 0.60)), Paint("gothic", (1.04, 0.88, 0.62))
    slate = Paint("slates", (0.50, 0.54, 0.58))
    m.box(0.380, 0.010, 0.300, Paint("paving", (0.96, 0.94, 0.88)), foot=FOOT)
    # Parliament along the river
    z0 = -0.050
    o = m.ring(0.300, 0.070, 0.030, z0)
    m.walls(o, 0.010, 0.040, gothic, 0.50, below=0.06)
    m.walls(o, 0.040, 0.070, gothic, 0.50)
    m.gable(0.300, 0.070, 0.070, 0.030, slate, stone, 0.002, 0.030, z0, end=0.002)
    if m.fine:
        for i in range(17):
            for s in (-1, 1): m.lathe([(0.0034, 0.010), (0.0034, 0.078), (0, 0.092)], 4, stone, -0.114 + i * 0.018, 0, z0 + s * 0.037)
    spire(m, 0.050, z0, 0.016, 0.090, 0.085, slate, 8)
    # Victoria Tower
    m.box(0.050, 0.225, 0.050, stone, 0.160, 0.010, z0)
    for k in range(4):
        with m.at(0.160, z0, 0, k * math.pi / 2): m.storey(-0.025, 0.0256, 0.025, 0.0256, 0.050, 0.225, gothic, 0.25)
    for a in (-1, 1):
        for b in (-1, 1): m.lathe([(0.0055, 0.010), (0.0055, 0.245), (0.007, 0.246), (0, 0.270)], 8, stone, 0.160 + a * 0.025, 0, z0 + b * 0.025)
    m.flag(0.160, 0.233, z0, 0.045, 0.034)
    # The clock tower
    x, z, w = -0.130, 0.000, 0.040
    m.box(w, 0.200, w, stone, x, 0.010, z, foot=FOOT)
    for k in range(4):
        with m.at(x, z, 0, k * math.pi / 2):
            for i in range(4): m.storey(-w / 2 + 0.003, w / 2 + 0.0007, w / 2 - 0.003, w / 2 + 0.0007, 0.030 + i * 0.044, 0.072 + i * 0.044, gothic, 0.27)
            for i in (-1, 1): m.box(0.004, 0.200, 0.004, stone.shade(1.05), i * w / 2, 0.010, w / 2)
    y = 0.210
    m.box(w + 0.008, 0.044, w + 0.008, stone.shade(1.02), x, y, z, bottom=True)
    for k in range(4):
        with m.at(x, z, 0, k * math.pi / 2):
            f = w / 2 + 0.0046
            m.box(0.040, 0.040, 0.0006, GOLD.shade(0.9), 0, y + 0.002, f - 0.0003)
            m.face([(math.sin(-i * math.pi / 9) * 0.0175, y + 0.022 + math.cos(i * math.pi / 9) * 0.0175, f + 0.0006) for i in range(18)], [(0.01, .5)] * 18, Paint("plaster", (0.20, 0.24, 0.40)))
            m.face([(math.sin(-i * math.pi / 9) * 0.0158, y + 0.022 + math.cos(i * math.pi / 9) * 0.0158, f + 0.0012) for i in range(18)], [(0.01, .5)] * 18, Paint("plaster", (1.15, 1.14, 1.06)))
            m.face([(-0.0008, y + 0.022, f + 0.0018), (0.0008, y + 0.022, f + 0.0018), (0.0006, y + 0.036, f + 0.0018), (-0.0006, y + 0.036, f + 0.0018)], [(0, .5)] * 4, DARK)
            m.face([(0, y + 0.0212, f + 0.0018), (0.009, y + 0.0172, f + 0.0018), (0.0092, y + 0.0184, f + 0.0018), (0, y + 0.0228, f + 0.0018)], [(0, .5)] * 4, DARK)
            opening(m, 0, y + 0.047, y + 0.064, w / 2 + 0.0008, 0.005, DARK)
            for i in (-1, 1): opening(m, i * 0.012, y + 0.047, y + 0.062, w / 2 + 0.0008, 0.004, DARK)
    m.box(w, 0.024, w, stone, x, y + 0.044, z)
    y += 0.068
    tapered(m, w + 0.004, w + 0.004, 0.022, 0.022, y, y + 0.028, slate, x, z)
    m.walls(m.ring(0.018, 0.018, x, z), y + 0.028, y + 0.040, Paint("stucco_ground", GOLD.color), 0.5)
    m.lathe([(0.0155, y + 0.040), (0.005, y + 0.066), (0, y + 0.086)], 4, slate, x, 0, z, turn=math.pi / 4)
    m.lathe([(0.001, y + 0.082), (0.0026, y + 0.090), (0, y + 0.100)], 5, GOLD, x, 0, z)
    for xx in (-0.070, -0.030, 0.010, 0.060, 0.110): m.tree(xx, 0.050, 0.055, 0.008)
    m.box(0.380, 0.003, 0.050, Paint("ashlar", (0.8, 0.78, 0.7)), 0, 0.008, 0.120, top=Paint("pool", (0.8, 0.9, 0.9)))


@wonder("Brandenburg Gate", (1, 0.80, 1))
def brandenburg(m):
    stone = Paint("marble", (1.0, 0.92, 0.76))
    m.box(0.360, 0.006, 0.300, Paint("cobbles", (0.98, 0.95, 0.92)), foot=FOOT)
    w, d, h = 0.220, 0.066, 0.088
    z = -0.030
    m.box(w, 0.006, d + 0.010, stone, 0, 0.004, z)
    xs = [-0.100, -0.062, -0.022, 0.022, 0.062, 0.100]
    for x in xs:
        m.box(0.009, h, d - 0.022, stone.shade(0.92), x, 0.010, z)
        for s in (-1, 1): m.column(x, z + s * (d / 2 - 0.008), 0.010, h, 0.0072, Paint("flutes", (1.0, 0.92, 0.76)), 10)
    y = 0.010 + h
    m.box(w, 0.018, d, stone, 0, y, z, bottom=True)
    if m.fine:
        for s in (-1, 1):
            for i in range(18): m.box(0.005, 0.009, 0.002, stone.shade(0.82), (i - 8.5) * w / 18, y + 0.007, z + s * d / 2)
    m.box(w + 0.010, 0.005, d + 0.010, stone.shade(1.05), 0, y + 0.018, z, bottom=True)
    m.box(w * 0.92, 0.012, d * 0.76, stone, 0, y + 0.023, z)
    m.box(w * 0.42, 0.016, d * 0.70, stone.shade(1.03), 0, y + 0.035, z)
    # Quadriga
    copper = Paint("metal", (0.42, 0.66, 0.56))
    top = y + 0.051
    for i in range(4):
        x = -0.021 + i * 0.014
        m.vault(0.030, 0.009, top + 0.016, 0.010, copper, copper, x, z + 0.010, math.pi / 2)
        m.bar((x, top + 0.022, z + 0.022), (x + (i - 1.5) * 0.001, top + 0.038, z + 0.031), 0.0042, copper, 0.003, 6)
        m.bar((x, top + 0.037, z + 0.030), (x, top + 0.033, z + 0.038), 0.003, copper, 0.002, 5)
        for zz in (-0.002, 0.020): m.bar((x, top, z + zz + (0.004 if zz > 0 else 0)), (x, top + 0.018, z + zz), 0.0018, copper, sides=4)
    m.box(0.024, 0.016, 0.014, copper, 0, top + 0.006, z - 0.014)
    person(m, 0, top + 0.014, z - 0.014, 0.046, copper, arms=((-0.24, 0.70, 0.14), (0.20, 0.86, 0.16)))
    m.bar((0.009, top + 0.020, z - 0.007), (0.009, top + 0.078, z - 0.007), 0.0010, copper, sides=4)
    m.lathe([(0.001, top + 0.072), (0.006, top + 0.078), (0.001, top + 0.084), (0, top + 0.084)], 8, copper, 0.009, 0, z - 0.007)
    # Side pavilions
    for s in (-1, 1):
        with m.at(s * 0.145, z, 0.004):
            m.steps(0.060, 0.092, 2, 0.004, 0.004, stone)
            m.box(0.034, 0.044, 0.062, stone.shade(0.94), 0, 0.008, 0)
            for t in (-1, 1): m.colonnade(-0.022, t * 0.038, 0.022, t * 0.038, 4, 0.008, 0.044, 0.0040, FLUTED, 7)
            m.box(0.054, 0.008, 0.086, stone, 0, 0.052, 0, bottom=True)
            m.gable(0.086, 0.054, 0.060, 0.013, LEAD, stone, 0.003, turn=math.pi / 2)
    for x in (-0.150, -0.110, 0.110, 0.150): m.tree(x, 0.110, 0.06, 0.004)


@wonder("Eiffel Tower")
def eiffel(m):
    iron = Paint("steel", (0.62, 0.46, 0.36))
    m.box(0.320, 0.006, 0.320, LAWN, foot=FOOT)
    m.box(0.060, 0.0066, 0.320, Paint("paving", (1, 0.96, 0.88)), 0, 0, 0)
    H = 0.560
    def half(y):        # half width of the tower at a height
        t = y / H
        return 0.105 * math.exp(-t * 4.3) + 0.004 * (1 - t) + 0.002
    leg = lambda y: 0.021 * math.exp(-y / H * 3.2) + 0.0035
    levels = [0.004, 0.034, 0.066, 0.094, 0.126, 0.158, 0.186, 0.222, 0.262, 0.306, 0.352, 0.400, 0.448, 0.500] if m.fine else [0.004, 0.094, 0.186, 0.340, 0.500]
    bar = lambda a, b, r: m.bar(a, b, r, iron, sides=3 if r < 0.0016 else 4)
    for y0, y1 in zip(levels, levels[1:]):
        a0, a1 = half(y0), half(y1)
        i0, i1 = max(0.0015, a0 - 2 * leg(y0)), max(0.0015, a1 - 2 * leg(y1))
        r = 0.0026 * (1 - y0 / H) + 0.0009
        for sx in (-1, 1):
            for sz in (-1, 1):
                c0 = [(sx * p, y0, sz * q) for p, q in ((a0, a0), (i0, a0), (i0, i0), (a0, i0))]
                c1 = [(sx * p, y1, sz * q) for p, q in ((a1, a1), (i1, a1), (i1, i1), (a1, i1))]
                if y0 > 0.30: # legs have merged
                    bar(c0[0], c1[0], r)
                    continue
                for k in range(4): bar(c0[k], c1[k], r)
                if m.fine:
                    for k in range(4):
                        bar(c0[k], c1[(k + 1) % 4], r * 0.55)
                        bar(c0[(k + 1) % 4], c1[k], r * 0.55)
        if y0 > 0.18 and m.fine:
            for k in range(4):
                with turned(m, k * math.pi / 2):
                    bar((-a0, y0, a0), (a1, y1, a1), r * 0.5)
                    bar((a0, y0, a0), (-a1, y1, a1), r * 0.5)
                    bar((-a1, y1, a1), (a1, y1, a1), r * 0.5)
    for y, extra, h in ((0.094, 0.010, 0.010), (0.186, 0.007, 0.008)):
        a = half(y) + extra
        m.box(2 * a, h, 2 * a, iron.shade(1.1), 0, y, 0, bottom=True)
        m.box(2 * a - 0.006, 0.003, 2 * a - 0.006, iron.shade(0.7), 0, y + h, 0)
    # Arches between the feet
    for k in range(4):
        with turned(m, k * math.pi / 2):
            z = half(0.05) - 0.004
            n = 10 if m.fine else 4
            pts = [(-math.cos(math.pi * i / n) * (half(0.02) - 2 * leg(0.02) + 0.004), 0.024 + math.sin(math.pi * i / n) * 0.058) for i in range(n + 1)]
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                zz0, zz1 = half(y0) - 0.001, half(y1) - 0.001
                bar((x0, y0, zz0), (x1, y1, zz1), 0.0024)
                if m.fine: bar((x0 * 0.92, y0 - 0.005, zz0), (x1 * 0.92, y1 - 0.005, zz1), 0.0014)
    for sx in (-1, 1):
        for sz in (-1, 1): m.box(0.052, 0.010, 0.052, Paint("ashlar", (1.0, 0.94, 0.82)), sx * 0.088, 0, sz * 0.088, foot=FOOT)
    m.box(0.018, 0.008, 0.018, iron.shade(1.1), 0, 0.498, 0, bottom=True)
    m.dome(0.007, 0.009, 0.506, iron, 8)
    m.bar((0, 0.512, 0), (0, H + 0.012, 0), 0.0018, iron, 0.0006, 4)
    for x, z in ((-0.135, 0.020), (0.135, 0.020), (-0.135, -0.030), (0.135, -0.030), (-0.060, 0.140), (0.060, 0.140)): m.tree(x, z, 0.045, 0.004)


@wonder("Statue of Liberty")
def liberty(m):
    copper = Paint("metal", (0.50, 0.76, 0.66))
    stone = Paint("ashlar", (0.98, 0.88, 0.74))
    m.lathe([(0.170, -0.12), (0.164, 0.006), (0, 0.006)], 16, LAWN, smooth=False)
    # Eleven-pointed fort
    n = 11
    star = [(math.sin(i * math.pi / n) * (0.125 if i % 2 == 0 else 0.092), math.cos(i * math.pi / n) * (0.125 if i % 2 == 0 else 0.092)) for i in range(2 * n)]
    m.walls(star, 0.004, 0.030, stone.shade(0.9))
    m.star_cover(star, 0.030, LAWN)
    m.box(0.100, 0.012, 0.100, stone, 0, 0.030, 0, top=PAVING)
    tapered(m, 0.070, 0.070, 0.054, 0.054, 0.042, 0.165, stone)
    for k in range(4):
        with turned(m, k * math.pi / 2):
            m.box(0.040, 0.034, 0.004, stone.shade(1.06), 0, 0.110, 0.0275)
            for i in range(4): m.box(0.005, 0.030, 0.003, stone.shade(1.12), (i - 1.5) * 0.010, 0.112, 0.0300)
            opening(m, 0, 0.042, 0.062, 0.0352, 0.006, DARK, False)
    m.box(0.060, 0.008, 0.060, stone.shade(1.05), 0, 0.165, 0, bottom=True)
    y, h = 0.173, 0.160      # 46 m on a base of 47
    with m.at(0, 0, y, 0.0, h):
        # Folds of the robe
        sides = 18
        rings = []
        for r, yy in ((0.165, 0), (0.150, 0.16), (0.135, 0.34), (0.125, 0.50), (0.128, 0.62), (0.145, 0.72), (0.100, 0.80), (0.045, 0.83)):
            row = []
            for i in range(sides + 1):
                a = 2 * math.pi * i / sides
                k = r * (1 + (0.07 if i % 2 == 0 else -0.05) * (1 - yy))
                row.append(m.vertex((math.sin(a) * k, yy, math.cos(a) * k * 0.88), (math.sin(a), 0.1, math.cos(a)), i / sides * 0.5, 0.2 + 0.6 * yy, copper if i % 2 == 0 else copper.shade(0.80)))
            rings.append(row)
        for a, b in zip(rings, rings[1:]):
            for i in range(sides): m.tri += [(a[i], a[i + 1], b[i + 1]), (a[i], b[i + 1], b[i])]
        m.lathe([(0.044, 0.81), (0.042, 0.85), (0.066, 0.90), (0.060, 0.955), (0, 0.99)], 10, copper)
        m.lathe([(0.066, 0.935), (0.078, 0.955), (0.066, 0.965)], 12, copper.shade(0.95))
        for i in range(-3, 4):
            a = i * 0.42
            m.bar((math.sin(a) * 0.062, 0.955 + math.cos(a) * 0.02, 0.0), (math.sin(a) * 0.150, 0.985 + math.cos(a) * 0.095, 0.02), 0.011, copper, 0.003, 4)
        m.bar((-0.120, 0.735, 0), (-0.170, 0.90, 0.03), 0.046, copper, 0.038, 7)
        m.bar((-0.170, 0.89, 0.03), (-0.150, 1.11, 0.04), 0.036, copper, 0.024, 7)
        m.lathe([(0.018, 1.10), (0.026, 1.15), (0.046, 1.17), (0.046, 1.19)], 9, copper, -0.150, 0, 0.04)
        m.lathe([(0.028, 1.19), (0.040, 1.23), (0, 1.33)], 8, GOLD, -0.150, 0, 0.04)
        m.bar((0.125, 0.72, 0), (0.165, 0.56, 0.05), 0.044, copper, 0.036, 7)
        m.bar((0.165, 0.565, 0.05), (0.130, 0.60, 0.15), 0.034, copper, 0.028, 7)
        with m.at(0.145, 0.150, 0.50, -0.5): m.box(0.100, 0.170, 0.030, copper.shade(1.05), bottom=True)
    m.box(0.024, 0.005, 0.070, TIMBER.shade(1.4), 0, 0.002, 0.160)


@wonder("Neuschwanstein")
def neuschwanstein(m):
    wall = Paint("stucco_upper", (1.10, 1.08, 1.02))
    stone = Paint("ashlar", (1.08, 1.06, 1.0))
    blue = Paint("slates", (0.46, 0.54, 0.70))
    rock = Paint("rock", (1.0, 1.0, 0.96), scale=1.5)
    rng = np.random.default_rng(5)
    m.lathe([(0.190, FOOT), (0.165, 0.030), (0.150, 0.052), (0.128, 0.060)], 13, rock, turn=0.3)
    m.lathe([(0.129, 0.060), (0, 0.062)], 13, Paint("garden", (0.92, 1, 0.88)), turn=0.3, smooth=False)
    y = 0.058
    def tower(x, z, r, h, cap, sides=10, crown=True):
        m.lathe([(r, y - 0.02), (r, y + h)], sides, stone, x, 0, z)
        if crown: m.lathe([(r, y + h - 0.010), (r * 1.25, y + h - 0.004), (r * 1.25, y + h + 0.006)], sides, stone.shade(1.04), x, 0, z)
        m.lathe([(r * 1.36, y + h + 0.004), (0, y + h + cap)], sides, blue, x, 0, z, fit=True)
        for k in range(3 if m.fine else 0):
            for a in (-0.7, 0.5):
                with m.at(x, z, 0, a): opening(m, 0, y + h * (0.35 + 0.2 * k), y + h * (0.35 + 0.2 * k) + 0.010, r * 1.01, 0.0024)
    def wing(x, z, w, d, floors, rise, turn=0.0):
        with m.at(x, z, y, turn):
            for i in range(floors): m.walls(m.ring(w, d), i * 0.026, (i + 1) * 0.026, wall, 0.9, below=0.03 if i == 0 else 0)
            m.gable(w, d, floors * 0.026, rise, blue, stone, 0.003)
    wing(-0.040, -0.030, 0.150, 0.052, 4, 0.036)
    wing(0.062, 0.010, 0.080, 0.040, 2, 0.026, 0.3)
    wing(0.020, 0.052, 0.060, 0.032, 1, 0.022, -0.2)
    tower(0.026, -0.058, 0.0150, 0.200, 0.066, 12)
    tower(-0.116, -0.004, 0.0105, 0.130, 0.050)
    tower(-0.116, -0.056, 0.0105, 0.130, 0.050)
    tower(0.036, 0.000, 0.0085, 0.140, 0.044)
    tower(-0.040, 0.000, 0.0065, 0.128, 0.034, 8)
    # Red gatehouse
    red = Paint("brick", (1.0, 0.58, 0.44))
    m.box(0.048, 0.044, 0.030, red, 0.098, y - 0.008, 0.052, turn=0.5)
    with m.at(0.098, 0.052, y - 0.008, 0.5):
        m.gable(0.030, 0.048, 0.044, 0.022, blue, red, 0.003, turn=math.pi / 2)
        opening(m, 0, 0, 0.022, 0.0158, 0.007)
    tower(0.074, 0.066, 0.0090, 0.052, 0.030, 9)
    tower(0.124, 0.044, 0.0090, 0.052, 0.030, 9)
    for i in range(16 if m.fine else 7):
        a, r = rng.uniform(0, 6.28), rng.uniform(0.140, 0.185)
        m.crown(math.sin(a) * r, 0.036 - (r - 0.140) * 0.8, math.cos(a) * r, 0.013, 0.050, Paint("foliage", (0.40, 0.54, 0.40)), 6, upright=True)


@wonder("Cristo Redentor")
def cristo(m):
    soap = Paint("marble", (1.06, 1.06, 1.02))
    rock = Paint("rock", (0.94, 0.88, 0.80), scale=1.5)
    m.lathe([(0.185, FOOT), (0.150, 0.060), (0.110, 0.120), (0.070, 0.165)], 13, Paint("foliage", (0.66, 0.86, 0.52), scale=2))
    m.lathe([(0.086, 0.144), (0.064, 0.186), (0.050, 0.196)], 11, rock, turn=0.4)
    m.lathe([(0.056, 0.190), (0.056, 0.202), (0, 0.202)], 16, PAVING, smooth=False)
    if m.fine:
        for i in range(16): m.box(0.002, 0.006, 0.002, WHITE, math.sin(i * math.pi / 8) * 0.054, 0.202, math.cos(i * math.pi / 8) * 0.054)
    m.stairs(0.018, 0, 0.140, 0.202, 0.112, 0.052, PAVING, 10)
    m.box(0.030, 0.040, 0.030, Paint("marble", (0.40, 0.42, 0.44)), 0, 0.202, 0)
    y, h = 0.242, 0.150      # 30 m on 8, arms 28 m wide
    with m.at(0, 0, y, 0, h):
        sides = 14
        rings = []
        for r, yy, k in ((0.120, 0, 1), (0.105, 0.20, 1), (0.100, 0.45, 1), (0.108, 0.62, 1), (0.128, 0.74, 0.8), (0.060, 0.80, 0.9), (0.040, 0.83, 1)):
            row = []
            for i in range(sides + 1):
                a = 2 * math.pi * i / sides
                f = 1 + (0.05 if i % 2 == 0 else -0.05) * (1 - yy)
                row.append(m.vertex((math.sin(a) * r * f, yy, math.cos(a) * r * f * 0.80 * k), (math.sin(a), 0.1, math.cos(a)), i / sides * 0.4, 0.2 + 0.6 * yy, soap if i % 2 == 0 else soap.shade(0.86)))
            rings.append(row)
        for a, b in zip(rings, rings[1:]):
            for i in range(sides): m.tri += [(a[i], a[i + 1], b[i + 1]), (a[i], b[i + 1], b[i])]
        m.lathe([(0.040, 0.82), (0.060, 0.88), (0.066, 0.93), (0.050, 0.98), (0, 1.0)], 10, soap)
        m.box(0.062, 0.070, 0.030, soap.shade(0.92), 0, 0.84, -0.035)
        for s in (-1, 1):
            # Wide sleeves hanging from outstretched arms
            for t in (1, -1):
                q = [(s * 0.10, 0.60, t * 0.042), (s * 0.35, 0.670, t * 0.026), (s * 0.37, 0.775, t * 0.026), (s * 0.10, 0.790, t * 0.050)]
                if (s > 0) != (t > 0): q = q[::-1]
                m.face(q, [(0, 0), (.1, 0), (.1, 1), (0, 1)], soap)
            q = [(s * 0.10, 0.790, 0.050), (s * 0.37, 0.775, 0.026), (s * 0.37, 0.775, -0.026), (s * 0.10, 0.790, -0.050)]
            m.face(q if s > 0 else q[::-1], [(0, 0), (.1, 0), (.1, 1), (0, 1)], soap.shade(1.05))
            q = [(s * 0.10, 0.60, -0.042), (s * 0.35, 0.670, -0.026), (s * 0.35, 0.670, 0.026), (s * 0.10, 0.60, 0.042)]
            m.face(q if s > 0 else q[::-1], [(0, 0), (.1, 0), (.1, 1), (0, 1)], soap.shade(0.8))
            m.bar((s * 0.35, 0.735, 0), (s * 0.470, 0.735, 0.0), 0.026, soap, 0.016, 6)
    rng = np.random.default_rng(9)
    for i in range(22 if m.fine else 8):
        a, t = rng.uniform(0, 6.28), rng.uniform(0, 1)
        r, yy = 0.180 - 0.085 * t, 0.010 + 0.110 * t
        m.crown(math.sin(a) * r, yy, math.cos(a) * r, 0.018, 0.026, Paint("foliage", (0.60 + 0.2 * t, 0.84, 0.50)), 6)


@wonder("Pentagon")
def pentagon(m):
    wall = Paint("ribbon", (1.02, 0.98, 0.88))
    m.lathe([(0.205, FOOT), (0.200, 0.005), (0, 0.005)], 20, LAWN, smooth=False)
    def ring(r): return [(math.sin(i * 2 * math.pi / 5 + math.pi) * r, math.cos(i * 2 * math.pi / 5 + math.pi) * r) for i in range(5)]
    h = 0.024
    radii = [0.180, 0.164, 0.156, 0.140, 0.132, 0.116, 0.108, 0.092, 0.084, 0.070]
    for a, b in zip(radii[::2], radii[1::2]):       # five rings
        outer, inner = ring(a), ring(b)
        m.walls(outer, 0.004, 0.004 + h / 2, wall, 1.3, below=0.05)
        m.walls(outer, 0.004 + h / 2, 0.004 + h, wall, 1.3)
        m.walls(inner[::-1], 0.004, 0.004 + h, wall.shade(0.85), 0.7)
        mid = ring((a + b) / 2)
        for i in range(5):
            j = (i + 1) % 5
            for p, q in ((outer, mid), (mid, inner)):
                lo = 0.004 + h if p is outer else 0.011 + h
                hi = 0.011 + h if p is outer else 0.004 + h
                m.sheet((p[i][0], lo, p[i][1]), (p[j][0], lo, p[j][1]), (q[j][0], hi, q[j][1]), (q[i][0], hi, q[i][1]), Paint("slates", (0.74, 0.76, 0.76)))
    for i in range(10):     # corridors like spokes
        a = i * math.pi / 5 + math.pi / 2
        r0, r1 = 0.068, 0.168 * (1.0 if i % 2 == 0 else 0.86)
        with m.at(math.sin(a) * (r0 + r1) / 2, math.cos(a) * (r0 + r1) / 2, 0.004, a - math.pi / 2):
            m.box(r1 - r0, h + 0.002, 0.009, wall.on("concrete").shade(0.98))
            m.gable(r1 - r0, 0.009, h + 0.002, 0.004, Paint("slates", (0.74, 0.76, 0.76)), wall.on("concrete"), 0.001, ridge=False)
    m.cover(ring(0.069), 0.006, LAWN)
    for i in range(5): m.tree(math.sin(i * 1.257) * 0.040, math.cos(i * 1.257) * 0.040, 0.035, 0.005)
    m.box(0.014, 0.012, 0.014, WHITE, 0, 0.005, 0)
    with m.at(0, 0.1475, 0.004):
        m.colonnade(-0.030, 0.006, 0.030, 0.006, 8, 0, 0.024, 0.003, MARBLE, 5, capital=False)
        m.box(0.070, 0.005, 0.014, MARBLE, 0, 0.024, 0.002, bottom=True)
        m.stairs(0.070, 0, 0, 0.004, 0.026, 0.010, MARBLE, 3)
    m.flag(0.060, 0.004, 0.172, 0.075, 0.045)
    for i in range(12 if m.fine else 0): m.box(0.006, 0.003, 0.003, Paint("metal", [(0.8, 0.2, 0.2), (0.85, 0.85, 0.88), (0.25, 0.35, 0.6)][i % 3]), -0.120 + (i % 6) * 0.010, 0.005, 0.160 + (i // 6) * 0.010)


@wonder("Sydney Opera House", (0.86, 0.76, 1))
def opera_house(m):
    shell = Paint("glazed", (1.22, 1.20, 1.14))
    granite = Paint("ashlar", (0.98, 0.78, 0.66))
    glass = Paint("curtain", (0.62, 0.52, 0.46))
    m.box(0.300, 0.020, 0.340, granite, 0, 0, 0, foot=-0.12, top=Paint("paving", (1.0, 0.84, 0.74)))
    m.box(0.240, 0.018, 0.250, granite.shade(1.03), 0, 0.020, -0.030, top=Paint("paving", (1.0, 0.84, 0.74)))
    m.stairs(0.200, 0, 0.020, 0.038, 0.132, 0.095, granite.shade(1.06), 6)
    def sail(x, z, w, h, length, turn, y=0.036):
        """Two pieces of a sphere leaning together, open at the front (+z)"""
        with m.at(x, z, y, turn):
            n, k = (8, 5) if m.fine else (4, 2)
            for s in (-1, 1):
                grid = []
                for i in range(n + 1):
                    t = i / n                      # from the foot at the back to the peak over the mouth
                    row = []
                    for j in range(k + 1):
                        q = j / k                  # from the ridge down to the rim
                        ridge = np.array((0, h * math.sin(math.pi / 2 * min(1, t * 1.02)) ** 0.9, -length * 0.5 + length * t ** 1.25))
                        rim = np.array((s * w / 2 * math.sin(math.pi * min(0.5, 0.10 + 0.40 * t)), 0.0, -length * 0.5 + length * 0.46 * t))
                        p = ridge * (1 - q) + rim * q
                        bulge = math.sin(math.pi * q) * w * 0.17 * (0.3 + 0.7 * t)
                        p += np.array((s * bulge, bulge * 0.65, 0))
                        row.append(p)
                    grid.append(row)
                for i in range(n):
                    for j in range(k):
                        q = [grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]]
                        for side in (1, -1):
                            f = q if (s < 0) == (side > 0) else q[::-1]
                            m.face(f, [(i * 0.05, j / k), (i * 0.05, (j + 1) / k), (i * 0.05 + 0.05, (j + 1) / k), (i * 0.05 + 0.05, j / k)][::1 if (s < 0) == (side > 0) else -1], shell if side > 0 else shell.shade(0.62))
                if m.fine:
                    for i in range(n): m.bar(grid[i][0], grid[i + 1][0], 0.0016, shell.shade(1.05), sides=3)
            # Glass in the mouth
            m.face([(-w * 0.42, 0, -length * 0.06), (w * 0.42, 0, -length * 0.06), (0, h * 0.80, length * 0.16)], [(0, 0), (.12, 0), (.06, 1)], glass)
    for x, turn, k in ((-0.055, 0.10, 1.12), (0.058, -0.10, 0.94)):
        sail(x, 0.010, 0.092 * k, 0.130 * k, 0.120 * k, turn)
        sail(x + math.sin(turn) * 0.05, 0.062, 0.070 * k, 0.086 * k, 0.084 * k, turn)
        sail(x - math.sin(turn) * 0.05, -0.060, 0.076 * k, 0.096 * k, 0.100 * k, turn + math.pi)
        sail(x - math.sin(turn) * 0.08, -0.118, 0.056 * k, 0.060 * k, 0.070 * k, turn + math.pi)
    sail(-0.120, 0.105, 0.036, 0.036, 0.044, 0.2, 0.020)
    sail(-0.120, 0.075, 0.034, 0.032, 0.040, 0.2 + math.pi, 0.020)


@wonder("CN Tower")
def cn_tower(m):
    concrete = Paint("concrete", (1.0, 0.99, 0.96))
    m.lathe([(0.120, FOOT), (0.118, 0.008), (0, 0.008)], 20, Paint("paving", (0.96, 0.95, 0.92)), smooth=False)
    m.lathe([(0.050, 0.008), (0.050, 0.022), (0.044, 0.026), (0, 0.026)], 16, Paint("ribbon", (0.95, 1, 1.05)), smooth=False)
    H = 0.400
    n = 8 if m.fine else 3
    prev = None
    for i in range(n + 1):      # three ribs growing together
        t = i / n
        y = 0.008 + H * t
        r = 0.030 * (1 - t) ** 1.7 + 0.0085
        core = 0.0062
        row = []
        for k in range(3):
            a = k * 2 * math.pi / 3
            for da, rr in ((-0.13 - 0.35 * t, r), (0.13 + 0.35 * t, r), (math.pi / 3, core + 0.002 * t)): row.append((math.sin(a + da) * rr, y, math.cos(a + da) * rr))
        if prev:
            for k in range(9):
                j = (k + 1) % 9
                m.sheet(prev[k], prev[j], row[j], row[k], concrete, fit=True)
        prev = row
    y = H - 0.050
    m.lathe([(0.012, y), (0.030, y + 0.010), (0.034, y + 0.016), (0.034, y + 0.020), (0.030, y + 0.022)], 20, WHITE.on("metal"))
    m.lathe([(0.031, y + 0.021), (0.031, y + 0.034)], 20, Paint("curtain", (0.5, 0.6, 0.7)))
    m.lathe([(0.033, y + 0.034), (0.033, y + 0.038), (0.024, y + 0.042), (0.022, y + 0.048), (0, y + 0.050)], 20, concrete, smooth=False)
    m.lathe([(0.0085, y + 0.048), (0.0070, y + 0.110)], 8, concrete)
    m.lathe([(0.0070, y + 0.108), (0.0125, y + 0.114), (0.0125, y + 0.122), (0.006, y + 0.126)], 14, Paint("metal", (0.80, 0.84, 0.88)))
    m.bar((0, y + 0.124, 0), (0, y + 0.170, 0), 0.0032, Paint("plaster", (1.05, 1.05, 1.05)), 0.0022, 6)
    m.bar((0, y + 0.170, 0), (0, y + 0.205, 0), 0.0022, Paint("plaster", (0.90, 0.25, 0.20)), 0.0010, 5)
    # The domed stadium at its foot, and towers
    m.lathe([(0.058, 0.004), (0.058, 0.026)], 20, Paint("ribbon", (1, 1, 1)), -0.105, 0, 0.055)
    m.lathe([(0.059, 0.026), (0.052, 0.040), (0.032, 0.052), (0, 0.057)], 20, WHITE.on("sheet"), -0.105, 0, 0.055)
    from modern import tower
    tower(m, 0.034, 0.034, 0.150, Paint("curtain", (0.80, 0.94, 1.08)), 0.105, -0.050)
    tower(m, 0.030, 0.036, 0.110, Paint("curtain", (1.04, 0.92, 0.78)), 0.120, 0.025)
    tower(m, 0.034, 0.030, 0.090, Paint("ribbon", (1, 1, 1)), -0.100, -0.070)
    for x, z in ((0.040, 0.095), (0.075, 0.080), (0.010, 0.105)): m.tree(x, z, 0.04, 0.004)


@wonder("United Nations")
def united_nations(m):
    from modern import tower
    marble = Paint("marble", (1.05, 1.04, 1.0))
    m.box(0.370, 0.008, 0.330, Paint("paving", (0.98, 0.97, 0.94)), foot=FOOT)
    m.box(0.180, 0.010, 0.120, LAWN, 0.080, 0, 0.090)
    # Secretariat: a thin slab, glass to front and back, marble at the ends
    w, d, h = 0.150, 0.036, 0.272      # 87 by 22 by 154 m
    n = 4
    glass = Paint("curtain", (0.62, 0.92, 0.92))
    with m.at(-0.070, -0.070, 0.008):
        for i in range(n):
            for s in (0, math.pi):
                with turned(m, s): m.storey(-w / 2, d / 2, w / 2, d / 2, h * i / n, h * (i + 1) / n, glass, 0.36)
        for s in (-1, 1): m.box(0.007, h + 0.008, d + 0.004, marble, s * w / 2, 0, 0)
        m.box(w, 0.008, d, marble, 0, h, 0)
        for y in (0.083, 0.168, 0.257): m.box(w, 0.008, d + 0.002, Paint("concrete", (0.70, 0.76, 0.76)), 0, y, 0)
    # General Assembly with its swept roof and dome
    n = 10 if m.fine else 4
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append((0.010 + 0.160 * t, 0.030 + 0.040 * (2 * t - 1) ** 2 + 0.006 * t, 0.034 + 0.018 * (2 * t - 1) ** 2))
    z0 = -0.040
    for (x0, y0, b0), (x1, y1, b1) in zip(pts, pts[1:]):
        for s in (1, -1):
            q = [(x0, 0.008, z0 + s * b0), (x1, 0.008, z0 + s * b1), (x1, 0.008 + y1, z0 + s * b1), (x0, 0.008 + y0, z0 + s * b0)]
            m.face(q if s > 0 else [q[1], q[0], q[3], q[2]], [(0, 0), (.05, 0), (.05, 1), (0, 1)], marble)
        m.face([(x0, 0.008 + y0, z0 + b0), (x1, 0.008 + y1, z0 + b1), (x1, 0.008 + y1, z0 - b1), (x0, 0.008 + y0, z0 - b0)], [(0, 0), (.05, 0), (.05, 1), (0, 1)], Paint("sheet", (0.90, 0.92, 0.92)))
    for (x, y, b), s in ((pts[0], -1), (pts[-1], 1)):
        q = [(x, 0.008, z0 + s * b), (x, 0.008, z0 - s * b), (x, 0.008 + y, z0 - s * b), (x, 0.008 + y, z0 + s * b)]
        m.face(q, [(0, 0), (.18, 0), (.18, 1), (0, 1)], Paint("curtain", (0.8, 0.95, 1)))
    m.dome(0.022, 0.014, 0.040, Paint("sheet", (0.84, 0.88, 0.90)), 14, 0.090, z0, 4)
    m.box(0.200, 0.026, 0.040, Paint("ribbon", (1.05, 1.05, 1.05)), 0.040, 0.008, -0.130)
    # Flags of the members in a row, a fountain
    colours = [(0.85, 0.20, 0.20), (0.20, 0.35, 0.70), (0.25, 0.60, 0.35), (0.95, 0.80, 0.25), (0.95, 0.95, 0.95), (0.90, 0.50, 0.20)]
    count = 16 if m.fine else 6
    for i in range(count):
        x = -0.170 + i * 0.340 / (count - 1)
        m.bar((x, 0.008, 0.140), (x, 0.052, 0.140), 0.0011, STEEL, sides=3)
        c = colours[i % 6]
        for s in (1, -1):
            q = [(x, 0.040, 0.140), (x + 0.013, 0.039, 0.142), (x + 0.013, 0.049, 0.142), (x, 0.051, 0.140)]
            m.face(q if s > 0 else q[::-1], [(0, 0), (.02, 0), (.02, 1), (0, 1)], Paint("cloth", c))
    m.lathe([(0.024, 0.008), (0.024, 0.013), (0.021, 0.013), (0.021, 0.011), (0, 0.011)], 14, marble, -0.075, 0, 0.055, smooth=False)
    m.lathe([(0.0205, 0.0115), (0, 0.0116)], 14, POOL, -0.075, 0, 0.055, smooth=False)
    for x, z in ((0.030, 0.090), (0.070, 0.110), (0.110, 0.075), (0.150, 0.105), (-0.150, 0.020)): m.tree(x, z, 0.055, 0.008)


def tube(m, a, b, r, paint, r1=None, sides=12, ends=None):
    """Closed cylinder or cone between two points, in any direction"""
    if m.far: sides = max(5, sides // 2)
    m.bar(a, b, r, paint, r1, sides)
    a, b = np.array(a, float), np.array(b, float)
    along = (b - a) / np.linalg.norm(b - a)
    side = np.cross(along, (0, 1, 0) if abs(along[1]) < 0.9 else (1, 0, 0))
    side /= np.linalg.norm(side)
    up = np.cross(side, along)
    for p, radius, s in ((a, r, 1), (b, r if r1 is None else r1, -1)):
        if radius < 0.0005: continue
        ring = [p + (side * math.cos(s * 2 * math.pi * i / sides) + up * math.sin(s * 2 * math.pi * i / sides)) * radius for i in range(sides)]
        m.face(ring, [(0.02 + i * 0.001, 0.5) for i in range(sides)], ends or paint, -along * s)


def plate(m, points, thick, front, back=None, edge=None):
    """Flat piece of any outline, counterclockwise seen from its front, with some thickness behind it. If it has a bend inwards, that comes first."""
    p = np.array(points, float)
    n = np.cross(p[1] - p[0], p[2] - p[0])
    n /= np.linalg.norm(n)
    q = p - n * thick
    uvs = [(0.01 * i, 0.2 + 0.6 * (i % 2)) for i in range(len(p))]
    m.face(p, uvs, front, n)
    m.face(np.concatenate([q[:1], q[:0:-1]]), uvs, back or front, -n)
    for i in range(len(p)):
        j = (i + 1) % len(p)
        m.face([q[i], q[j], p[j], p[i]], [(0, 0), (.02, 0), (.02, .3), (0, .3)], edge or front)


def shuttle(m):
    """Orbiter, tank and boosters on end, 1 m = 0.00536: 56 m in all, tank 46.9 by 8.4 m, boosters 45.5 by 3.7 m, orbiter 37.2 m with wings of 23.8 m"""
    white, black = Paint("plaster", (1.10, 1.10, 1.10)), Paint("plaster", (0.17, 0.17, 0.19))
    foam = Paint("plaster", (0.98, 0.50, 0.20))
    m.lathe([(0.008, 0.049), (0.019, 0.053), (0.0225, 0.062), (0.0225, 0.205), (0.0205, 0.232), (0.0150, 0.262), (0.0070, 0.287), (0, 0.300)], 18, foam)
    m.lathe([(0.0229, 0.186), (0.0229, 0.201)], 18, foam.shade(0.86))      # between the two tanks inside
    for s in (-1, 1):
        x = s * 0.0335
        m.lathe([(0.0145, 0.0), (0.0100, 0.017), (0.0100, 0.218), (0.0095, 0.222), (0.0035, 0.240), (0, 0.244)], 12, white, x)
        if m.fine:
            for y in (0.060, 0.108, 0.156): m.lathe([(0.0103, y), (0.0103, y + 0.002)], 12, white.shade(0.72), x)
            m.lathe([(0.0103, 0.196), (0.0103, 0.203)], 12, black, x)
    # Orbiter: its back to the viewer, its dark belly to the tank
    z, y0 = 0.0425, 0.026
    def hull(y, w, d, shift=0.0):
        """Flat below, round above"""
        k = 7 if m.fine else 4
        top = [(math.cos(math.pi * i / k) * w, y, z + shift + 0.002 + math.sin(math.pi * i / k) * d) for i in range(k + 1)]
        return top[::-1] + [(w, y, z + shift - 0.013), (-w, y, z + shift - 0.013)]
    rows = [hull(y0, 0.0145, 0.0125), hull(y0 + 0.030, 0.0145, 0.0125), hull(y0 + 0.140, 0.0142, 0.0120), hull(y0 + 0.158, 0.0128, 0.0105), hull(y0 + 0.172, 0.0105, 0.0070, -0.001), hull(y0 + 0.186, 0.0068, 0.0025, -0.003), hull(y0 + 0.194, 0.0025, 0.0005, -0.004)]
    n = len(rows[0])
    for level, (low, high) in enumerate(zip(rows, rows[1:])):
        for i in range(n):
            j = (i + 1) % n
            paint = black if i == n - 2 or level == 5 else white
            m.sheet(low[i], low[j], high[j], high[i], paint, u0=0.1, fit=True)
    m.face(rows[-1], [(0, 0)] * n, black, (0, 1, 0))
    m.face(rows[0][::-1], [(0, 0)] * n, black, (0, -1, 0))
    if m.fine:
        def on_back(y, x0, x1, h, out, paint): m.box(x1 - x0, h, 0.0022, paint, (x0 + x1) / 2, y, z + out)
        on_back(y0 + 0.036, -0.0011, 0.0011, 0.098, 0.0135, white.shade(0.62))        # where the doors of the hold meet
        for y in (0.060, 0.086, 0.112): on_back(y0 + y, -0.010, 0.010, 0.0010, 0.0110, white.shade(0.80))
        for s in (-1, 1): m.box(0.0050, 0.0050, 0.0030, black, s * 0.0036, y0 + 0.160, z + 0.0085)      # windows
    for s in (-1, 1):       # wings, white above and dark below
        # Begins at the bend, or it could not be cut into a fan
        points = [(s * 0.0290, y0 + 0.068, z - 0.0085), (s * 0.0130, y0 + 0.118, z - 0.0085), (s * 0.0130, y0 + 0.004, z - 0.0085), (s * 0.0635, y0 + 0.004, z - 0.0085), (s * 0.0635, y0 + 0.024, z - 0.0085)]
        plate(m, points if s > 0 else points[:1] + points[:0:-1], 0.0035, white, black, black)
        m.lathe([(0.0058, 0), (0.0062, 0.018), (0.0040, 0.028), (0, 0.032)], 8, white.shade(0.96), s * 0.0098, y0 + 0.002, z + 0.0085)   # pods of the small engines
    fin = [(0.0014, y0 + 0.046, z + 0.012), (0.0014, y0 + 0.006, z + 0.012), (0.0014, y0 - 0.004, z + 0.052), (0.0014, y0 + 0.010, z + 0.052)]
    plate(m, fin[::-1], 0.0028, white, white, black)
    for x, dz in ((0, 0.008), (-0.0068, -0.004), (0.0068, -0.004)): m.lathe([(0.0062, y0 - 0.014), (0.0042, y0 - 0.006), (0.0028, y0 + 0.001)], 9, Paint("metal", (0.48, 0.46, 0.46)), x, 0, z + dz)


def hubble(m, k):
    """The telescope itself, 1 m = [k]: 13.2 by 4.2 m, wings of 12 by 2.5 m. It looks up over the viewer's right shoulder."""
    foil, gold = Paint("metal", (1.12, 1.14, 1.18)), Paint("metal", (1.18, 0.92, 0.42))
    axis = np.array((0.50, 0.80, 0.30))
    axis /= np.linalg.norm(axis)
    wing = np.cross(axis, (0.2, 0.0, 1.0))          # to both sides, broadside to the viewer
    wing /= np.linalg.norm(wing)
    face = np.cross(wing, axis)
    if face[2] < 0: face = -face
    def at(t): return axis * t * k
    tube(m, at(-6.6), at(-2.9), 2.1 * k, foil.shade(0.94), sides=14)
    tube(m, at(-2.9), at(5.6), 1.55 * k, foil, sides=14, ends=DARK)
    if m.fine:
        for t in (-6.0, -4.3, -2.95): tube(m, at(t), at(t + 0.22), 2.16 * k, foil.shade(0.72), sides=14)
        for t in (0.2, 2.9, 5.35): tube(m, at(t), at(t + 0.2), 1.61 * k, foil.shade(0.72), sides=14)
    lid = at(5.6) - face * 1.5 * k                  # the open door over the mouth
    tube(m, lid + axis * 1.5 * k - face * 0.12 * k, lid + axis * 1.5 * k + face * 0.12 * k, 1.5 * k, foil.shade(0.9), sides=12)
    for s in (-1, 1):
        m.bar(at(-0.6), at(-0.6) + wing * s * 2.9 * k, 0.16 * k, foil.shade(0.7), sides=4)
        inner, outer = at(-0.6) + wing * s * 2.6 * k, at(-0.6) + wing * s * 5.0 * k
        for a, b in ((-6.0, -0.15), (0.15, 6.0)):   # each wing two blankets, along the tube
            q = [inner + axis * a * k, outer + axis * a * k, outer + axis * b * k, inner + axis * b * k]
            if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), face) < 0: q = q[::-1]
            plate(m, [p + face * 0.1 * k for p in q], 0.18 * k, Paint("steel", (0.34, 0.44, 0.92)), gold, gold)
        dish = at(-1.4) + face * s * 2.9 * k
        m.bar(at(-1.4), dish, 0.12 * k, foil.shade(0.7), sides=3)
        tube(m, dish, dish + axis * 0.25 * k, 0.7 * k, gold, sides=8)


@wonder("Hubble Space Telescope")
def hubble_launch(m):
    """Nothing in orbit can stand in a city. So: the pad from which the shuttle took it up in 1990, and a copy of the telescope on show."""
    concrete = Paint("concrete", (0.98, 0.97, 0.94))
    iron, red = Paint("steel", (0.62, 0.64, 0.68)), Paint("steel", (0.78, 0.36, 0.26))
    m.lathe([(0.198, FOOT), (0.196, 0.005), (0, 0.005)], 20, LAWN, smooth=False)
    # The mound with its trench for the flames, the way up for the crawler
    with m.at(-0.030, -0.045, 0.0):
        tapered(m, 0.215, 0.180, 0.165, 0.130, 0.004, 0.026, concrete)
        m.box(0.030, 0.0012, 0.130, DARK, 0.010, 0.0255, 0)
        q = [(-0.022, 0.0055, 0.178), (0.042, 0.0055, 0.178), (0.042, 0.0265, 0.062), (-0.022, 0.0265, 0.062)]
        m.face(q, [(0, 0), (.12, 0), (.12, 1), (0, 1)], Paint("dirt", (1.10, 1.04, 0.94)))
        for s, x in ((-1, -0.022), (1, 0.042)):
            side = [(x, 0.0, 0.178), (x, 0.0, 0.062), (x, 0.0265, 0.062), (x, 0.0055, 0.178)]
            m.face(side if s < 0 else side[::-1], [(0, 0), (.2, 0), (.2, 1), (0, .1)], concrete.shade(0.85))
        # Launch platform on its legs
        for x in (-0.050, 0.070):
            for z in (-0.045, 0.050): m.box(0.010, 0.020, 0.010, iron, x, 0.026, z)
        m.box(0.150, 0.014, 0.116, iron.shade(1.10), 0.010, 0.044, 0.004, bottom=True, top=Paint("steel", (0.84, 0.85, 0.86)))
        with m.at(0.012, -0.008, 0.058, 0.0): shuttle(m)
        # The tower beside it, with arms and a mast against lightning
        with m.at(-0.066, -0.026, 0.026):
            w, h = 0.0165, 0.300
            for x in (-w, w):
                for z in (-w, w): m.bar((x, 0, z), (x, h, z), 0.0024, red, sides=4)
            levels = 12 if m.fine else 4
            for i in range(1, levels + 1):
                y = h * i / levels
                m.box(2 * w + 0.004, 0.0028, 2 * w + 0.004, iron, 0, y - 0.0028, 0, bottom=True)
                if m.fine:
                    low, high = h * (i - 1) / levels, y
                    k = 1 if i % 2 else -1
                    m.bar((-w * k, low, w), (w * k, high, w), 0.0013, red, sides=3)
                    m.bar((w, low, -w * k), (w, high, w * k), 0.0013, red, sides=3)
            m.box(0.014, h, 0.014, iron.shade(0.8), -0.004, 0, -0.004)        # lift
            m.lathe([(0.0048, h), (0.0026, h + 0.066), (0, h + 0.070)], 7, WHITE, 0, 0, 0)
            m.bar((w, 0.225, 0.006), (0.060, 0.225, 0.034), 0.0030, iron, sides=4)       # the way in for the crew
            m.box(0.013, 0.014, 0.013, WHITE, 0.058, 0.217, 0.036, bottom=True)
            m.bar((w, 0.322 - 0.030, 0), (0.078, 0.322 - 0.030, 0.018), 0.0024, iron, sides=4)
            m.box(0.030, 0.0032, 0.010, iron, w + 0.012, 0.140, 0.004, bottom=True)
    # Water against the noise, and fuel
    for a in range(4): m.bar((0.128 + math.cos(a * 1.57 + 0.8) * 0.018, 0.004, -0.112 + math.sin(a * 1.57 + 0.8) * 0.018), (0.128 + math.cos(a * 1.57 + 0.8) * 0.008, 0.108, -0.112 + math.sin(a * 1.57 + 0.8) * 0.008), 0.0022, WHITE, sides=4)
    m.lathe([(0.004, 0.104), (0.016, 0.110), (0.022, 0.122), (0.022, 0.130), (0.015, 0.142), (0, 0.147)], 14, WHITE, 0.128, 0, -0.112)
    m.dome(0.022, 0.024, 0.004, WHITE, 14, -0.155, 0.050, 5)
    # The copy of the telescope, twice as large as it would be beside the shuttle
    m.lathe([(0.046, 0.004), (0.046, 0.010), (0.040, 0.010), (0.040, 0.016), (0, 0.016)], 16, MARBLE, 0.122, 0, 0.076, smooth=False)
    m.bar((0.122, 0.014, 0.076), (0.122, 0.066, 0.076), 0.0050, iron, 0.0036, 6)
    with m.at(0.122, 0.076, 0.074): hubble(m, 0.0098)
    m.flag(-0.120, 0.004, 0.120, 0.085, 0.048)
    for x, z in ((-0.155, 0.095), (-0.085, 0.160), (0.165, 0.010)): m.tree(x, z, 0.045, 0.004)


@wonder("Great Firewall")
def great_firewall(m):
    """It has no building: filters in the exchanges of Beijing, Shanghai and Guangzhou. After its name, a Great Wall, built of the cabinets it runs on,
    before a telephone exchange with a dish for each of the three."""
    case, rim = Paint("metal", (0.24, 0.26, 0.31)), Paint("metal", (0.42, 0.45, 0.52))
    lights = [Paint("cloth", c) for c in ((0.30, 1.22, 0.55), (0.30, 0.95, 1.24), (1.22, 0.42, 0.26))]
    m.box(0.380, 0.008, 0.340, Paint("paving", (0.86, 0.87, 0.90)), foot=FOOT)
    rng = np.random.default_rng(11)
    def lit(w, y0, y1, z, rows, x=0.0):
        """Rows of lamps, well before the front of the cabinet, or from afar the two would flicker into each other"""
        if m.far: rows = 1
        for i in range(rows):
            y = y0 + (y1 - y0) * (i + 0.5) / rows
            half = w * (0.30 + 0.16 * rng.random()) if m.fine else w * 0.42
            shift = (w * 0.44 - half) * (1 if rng.random() < 0.5 else -1) if m.fine else 0
            m.face([(x + shift - half, y - 0.0026, z), (x + shift + half, y - 0.0026, z), (x + shift + half, y + 0.0026, z), (x + shift - half, y + 0.0026, z)], [(0, 0.3), (.02, 0.3), (.02, 0.6), (0, 0.6)],
                   lights[0] if rng.random() < 0.72 else lights[1] if rng.random() < 0.75 else lights[2])
    # The wall, winding across the front
    points = [(-0.172, 0.118), (-0.066, 0.076), (0.050, 0.098), (0.166, 0.040)]
    h, t = 0.066, 0.013
    for (x0, z0), (x1, z1) in zip(points, points[1:]):
        le = math.hypot(x1 - x0, z1 - z0)
        with m.at((x0 + x1) / 2, (z0 + z1) / 2, 0.008, math.atan2(-(z1 - z0), x1 - x0)):
            n = 5 if m.fine else 1
            w = le / n
            for i in range(n):
                x = -le / 2 + (i + 0.5) * w
                m.box(w - 0.0016 if m.fine else w, h, 2 * t, case, x, 0, 0, top=rim)
                lit(w, 0.006, h - 0.004, t + 0.0030, 4, x)
                with m.at(x, 0, 0, math.pi): lit(w, 0.006, h - 0.004, t + 0.0030, 3)
                if m.fine:
                    for s in (-1, 1):
                        for k in (-0.25, 0.25): m.box(0.0080, 0.009, 0.0036, rim, x + k * w, h, s * (t - 0.0018))
    for i, (x, z) in enumerate(points):         # towers of taller cabinets, with the roofs of the old wall
        tall = 0.108 if i in (1, 2) else 0.092
        with m.at(x * 0.99, z, 0.008, 0.12):
            m.box(0.044, tall, 0.044, case.shade(0.9), top=rim)
            for k in range(4):
                with turned(m, k * math.pi / 2): lit(0.042, 0.008, tall - 0.012, 0.0250, 6 if k == 0 else 4)
            m.box(0.050, 0.004, 0.050, rim, 0, tall, 0, bottom=True)
            roman.merlons(m, 0.050, 0.050, tall + 0.004, rim, 5, 5, 0.006, 0.007)
            if i in (1, 2):
                m.box(0.028, 0.016, 0.024, Paint("asian_upper", (0.98, 0.62, 0.52)), 0, tall + 0.004, 0)
                swept(m, None, 0.032, 0.028, tall + 0.020, 0.015, 0.007, roof_paint=GREYTILE, ends=VERMILION)
    # The exchange behind it
    white = Paint("ribbon", (1.02, 1.04, 1.08))
    m.box(0.250, 0.075, 0.090, white, 0.010, 0.008, -0.085, top=Paint("flat", (0.86, 0.87, 0.90)))
    m.box(0.074, 0.165, 0.066, Paint("curtain", (0.62, 0.84, 1.05)), -0.030, 0.008, -0.090, top=Paint("flat", (0.86, 0.87, 0.90)))
    for x, y, r in ((0.052, 0.083, 0.030), (0.108, 0.083, 0.024), (-0.092, 0.083, 0.022)):
        m.bar((x, y, -0.080), (x, y + r * 0.75, -0.080), 0.0044, rim, 0.0030, 6)
        axis = np.array((0.30, 0.72, 0.62)) / np.linalg.norm((0.30, 0.72, 0.62))
        c = np.array((x, y + r * 0.85, -0.080))
        tube(m, c, c + axis * r * 0.36, r * 0.18, Paint("plaster", (0.90, 0.91, 0.94)), r, 14, ends=Paint("plaster", (1.12, 1.12, 1.12)))
        m.bar(c + axis * r * 0.36, c + axis * r * 1.0, 0.0012, rim, sides=3)
        m.box(0.004, 0.004, 0.004, rim, *(c + axis * r * 1.0))
    # Mast in the national colours of radio towers
    n = 5 if m.fine else 1
    for i in range(n):
        a, b = 0.173 + 0.130 * i / n, 0.173 + 0.130 * (i + 1) / n
        ra, rb = 0.0085 * (1 - i / n) + 0.0012, 0.0085 * (1 - (i + 1) / n) + 0.0012
        m.bar((-0.030, a, -0.090), (-0.030, b, -0.090), ra, Paint("plaster", (0.92, 0.26, 0.20) if i % 2 == 0 else (1.08, 1.08, 1.08)), rb, 4)
    m.flag(0.140, 0.008, 0.120, 0.085, 0.048)
    for x, z in ((-0.150, -0.040), (-0.160, -0.120), (0.166, -0.030), (0.080, 0.145), (-0.080, 0.140)): m.tree(x, z, 0.045, 0.008)
