"""The other works of the land through the ages: plantations, woods, quarries, hunting, trade, forts, boats and oil. Same rules as land.py."""
import math
import numpy as np
import works
import roman
from cultures import BRICK, FIELD, GREY, GREYTILE, MUD, SAND, SHINGLE, SLATE, THATCH, WHITE, JADE, ger, hut, longhouse
from houses import DARK, TIMBER, Style, block, roof, swept
from land import (BAY, CLIFF, COAT, EARTH, IRON, ORE, OX, RED, SPOIL, WATTLE, bank, basket, beast, frame, loft, man, pit, portal, rails, shed, sweep, truck, tub, tyre)
from mesh import Paint, FOOT, WALL, ROOF, NATION1, NATION2
from modern import ASPHALT, CONCRETE, FLAT, RUST, SHEET, chimney
from roman import TERRACOTTA, PAVING, goods, stall
from wonders import STEEL, opening
from works import HAY, HIDE, OLD_WOOD, WOOD, crag, fire, heap, log, wheel, work

LEAF = Paint("foliage", (0.56, 0.70, 0.42))
POOL = Paint("pool", (0.92, 0.96, 0.98))
JAR = Paint("plaster", (0.80, 0.50, 0.34))
STANDING = Paint("rock", (0.86, 0.84, 0.80), scale=2.0)
GLASSY = Paint("curtain", (0.8, 0.9, 1.0))


# --- rows of plants, 0.5 long; Works.kt gives fruit and blossom their colour through ROOF ---

def ridge(m, w, h, paint, seed, parts=8, length=0.5):
    """Plants grown together into one uneven row"""
    rng = np.random.default_rng(seed)
    parts = parts if m.fine else 1
    rows = []
    for i in range(parts + 1):
        k = 1.0 if m.far else rng.uniform(0.80, 1.20)
        ring = [(w, -0.012), (w * 1.05, h * 0.45), (w * 0.45, h * k), (-w * 0.45, h * k), (-w * 1.05, h * 0.45), (-w, -0.012)] if m.fine else [(w, -0.012), (0, h * 1.05), (-w, -0.012)]
        x = -length / 2 + length * i / parts
        rows.append([m.vertex((x, y, z + (0 if m.far else rng.uniform(-0.003, 0.003))), (0, 0.6 if y > 0.01 else 0.1, math.copysign(0.75, z) if z else 0), i / parts * 0.6, 0.1 + 0.8 * j / (len(ring) - 1), paint.shade(0.58 if y < 0 else 0.85 if y < h * 0.6 else 1.12)) for j, (z, y) in enumerate(ring)])
    for a, b in zip(rows, rows[1:]):
        for j in range(len(a) - 1): m.tri += [(a[j], b[j], b[j + 1]), (a[j], b[j + 1], a[j + 1])]


def fruit(m, x, y, z, r, paint=Paint("plaster", (1, 1, 1), ROOF)): m.lathe([(r * 0.9, y), (0, y + r * 1.7)], 4, paint, x, 0, z)


@work("vines")
def vines(m):
    """Each vine on its own stake, as in the vineyards of Pompeii"""
    ridge(m, 0.011, 0.030, LEAF.shade(1.04), 2)
    if m.fine:
        rng = np.random.default_rng(4)
        for i in range(9): m.bar((-0.24 + i * 0.06, 0.01, 0), (-0.24 + i * 0.06, 0.043, 0), 0.0016, TIMBER, sides=3)
        for i in range(12): fruit(m, -0.235 + i * 0.043, rng.uniform(0.008, 0.016), 0.0115, 0.0050)


@work("vines@4")
def wired_vines(m):
    """Trained along wires between posts"""
    ridge(m, 0.007, 0.036, LEAF.shade(1.04), 3)
    if m.fine:
        for i in range(5): m.box(0.004, 0.050, 0.004, OLD_WOOD, -0.24 + i * 0.12, 0, 0, foot=-0.02)
        m.box(0.5, 0.0010, 0.0010, IRON.shade(1.3), 0, 0.044, 0)
        for i in range(12): fruit(m, -0.235 + i * 0.043, 0.012, 0.0085, 0.0048)


@work("bushes")
def bushes(m):
    ridge(m, 0.015, 0.030, LEAF.shade(0.94), 5)
    rng = np.random.default_rng(6)
    if m.far: return m.box(0.5, 0.003, 0.006, Paint("plaster", (0.66, 0.68, 0.62), ROOF), 0, 0.026, 0)
    for i in range(26):
        a = rng.uniform(-1.1, 1.1)
        fruit(m, rng.uniform(-0.24, 0.24), 0.014 + 0.014 * math.cos(a), math.sin(a) * 0.014, 0.0052)


@work("canes")
def canes(m):
    rng = np.random.default_rng(8)
    n = 17 if m.fine else 5
    for i in range(n):
        x, z, h = (i + 0.5) / n * 0.5 - 0.25, rng.uniform(-0.012, 0.012), rng.uniform(0.056, 0.080)
        w, lean = 0.013 if m.fine else 0.044, rng.uniform(-0.014, 0.014)
        p = Paint("foliage", (0.84, 0.90, 0.50)).shade(rng.uniform(0.85, 1.12))
        for turn in (0.5, 2.1) if m.fine else (0.2,):
            c, s = math.cos(turn) * w, math.sin(turn) * w
            q = [(x - c, -0.02, z + s), (x + c, -0.02, z - s), (x + c * 1.6 + lean, h, z - s * 1.6), (x - c * 1.6 + lean, h, z + s * 1.6)]
            m.face(q, [(0, 0), (.03, 0), (.04, 1), (0, 1)], p, (0.2, 0.6, 0.75))
            m.face(q[::-1], [(0, 1), (.04, 1), (.03, 0), (0, 0)], p.shade(0.85), (0.2, 0.6, 0.75))


@work("orchard")
def orchard(m):
    rng = np.random.default_rng(12)
    for i in range(3):
        x = (i - 1) * 0.165
        m.bar((x, -0.02, 0), (x, 0.036, 0), 0.0052, Paint("planks", (0.46, 0.35, 0.26)), 0.0040, 3)
        m.crown(x, 0.026, 0, 0.046, 0.070, LEAF.shade(0.92 + 0.1 * (i % 2)), 6)
        for _ in range(9 if m.fine else 0):
            a, y = rng.uniform(-1.7, 1.7), rng.uniform(0.042, 0.078)
            r = 0.046 * math.sqrt(max(0.05, 1 - ((y - 0.058) / 0.040) ** 2))
            fruit(m, x + math.sin(a) * r, y, math.cos(a) * r, 0.0062)


@work("palms")
def bananas(m):
    """Bananas: wide ragged leaves from one stem, the bunch hanging"""
    rng = np.random.default_rng(14)
    leaf = Paint("foliage", (0.60, 0.78, 0.36))
    for i in range(4):
        x, z = (i - 1.5) * 0.125, rng.uniform(-0.01, 0.01)
        m.bar((x, -0.02, z), (x, 0.050, z), 0.0052, Paint("planks", (0.60, 0.62, 0.38)), 0.0036, 3)
        n = 6 if m.fine else 4
        for k in range(n):
            a = k * 2 * math.pi / n + i
            dx, dz = math.cos(a), math.sin(a)
            c = np.array((x, 0.050, z))
            mid, tip, side = c + (dx * 0.026, 0.022, dz * 0.026), c + (dx * 0.056, 0.004, dz * 0.056), np.array((-dz, 0, dx)) * 0.013
            q = [c, mid - side, tip, mid + side]
            m.face(q if np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))[1] > 0 else q[::-1], [(0, 0), (.02, .5), (.05, 1), (.03, .5)], leaf.shade(rng.uniform(0.85, 1.15)), (dx * 0.3, 0.95, dz * 0.3))
        if m.fine: fruit(m, x + 0.012, 0.030, z + 0.012, 0.0075)


# --- where the harvest is worked up ---

def jars(m, n, x, z, step=0.016):
    for i in range(n): m.lathe([(0.0045, 0), (0.0070, 0.010), (0.0036, 0.018), (0, 0.018)], 6, JAR, x + i * step, 0, z + 0.004 * (i % 2))


@work("press")
def treading_floor(m):
    """Vat to tread grapes in under a mat, jars"""
    m.box(0.060, 0.014, 0.044, Paint("plaster", (0.92, 0.82, 0.66)), -0.02, 0, 0, foot=FOOT, top=Paint("plaster", (0.52, 0.30, 0.40), ROOF))
    for x in (-0.054, 0.014):
        for z in (-0.026, 0.026): m.bar((x, -0.02, z), (x, 0.040, z), 0.0022, TIMBER, sides=3)
    m.box(0.080, 0.003, 0.064, THATCH, -0.02, 0.040, 0, bottom=True)
    jars(m, 4, 0.034, 0.012)


@work("press@1")
def lever_press(m):
    """Lever press in a two-roomed hut, jars sunk into the ground in front"""
    shed(m, 0.110, 0.060, 0.034, Paint("plaster", (0.96, 0.86, 0.68)), TERRACOTTA, 0.016, 0, -0.012, 0, 0.012)
    m.bar((0.030, 0.030, 0.020), (0.084, 0.012, 0.036), 0.0030, WOOD, sides=4)
    for i in range(6): m.lathe([(0.0080, 0.0), (0.0080, 0.004), (0, 0.004)], 7, JAR.shade(0.9), -0.050 + (i % 3) * 0.022, 0, 0.034 + (i // 3) * 0.020)


@work("press@3")
def winery(m):
    s = Style("rubble", "plaster", "tiles", 0.7, 0.007, plain="rubble", wall_slot=0, roof_slot=0)
    s.roof = Paint("tiles", (0.76, 0.48, 0.38))
    h = block(m, s, 0.120, 0.070, 1)
    roof(m, s, 0.120, 0.070, h)
    opening(m, 0, -0.01, 0.036, 0.0358, 0.013, DARK)
    for i in range(4): m.lathe([(0.0062, 0), (0.0080, 0.008), (0.0062, 0.016), (0, 0.016)], 7, WOOD.shade(0.85), 0.044 + (i % 2) * 0.017, 0, 0.044 + (i // 2) * 0.016)


@work("press@4")
def works_with_stack(m):
    red = Paint("brick_ground", (0.92, 0.62, 0.50))
    m.walls(m.ring(0.110, 0.060), 0, 0.050, red, below=0.05)
    m.gable(0.110, 0.060, 0.050, 0.024, SLATE, BRICK, 0.004)
    shed(m, 0.050, 0.050, 0.034, BRICK, SLATE, 0.018, 0.082, 0, 0, 0.012, 0.004)
    chimney(m, 0.086, -0.036, 0.110, 0.0065)
    goods(m, 0.030, 0.046)


@work("press@6")
def tank_hall(m):
    m.box(0.100, 0.044, 0.070, Paint("corrugated", (0.86, 0.86, 0.80)), -0.020, 0, 0, foot=FOOT, top=Paint("sheet", (0.84, 0.88, 0.90)))
    for i in range(4): m.lathe([(0.012, FOOT), (0.012, 0.044), (0.004, 0.052), (0, 0.052)], 9, Paint("steel", (0.94, 0.98, 1.0)), 0.048 + (i % 2) * 0.027, 0, -0.014 + (i // 2) * 0.028)
    tyre(m, -0.050, 0.052, 0.006, 0.014)
    m.box(0.044, 0.018, 0.016, Paint("metal", (0.92, 0.92, 0.90)), -0.036, 0.004, 0.052)


@work("sugar")
def ox_mill(m):
    """Upright rollers turned by an ox, a boiling hut"""
    m.lathe([(0.046, 0.003), (0, 0.004)], 12, EARTH)
    for i in range(3): m.lathe([(0.0055, 0), (0.0055, 0.024), (0, 0.024)], 7, WOOD, -0.010 + i * 0.011, 0, 0)
    m.bar((0.001, 0.028, 0), (0.044, 0.024, 0.022), 0.0024, WOOD, sides=4)
    beast(m, 0.046, OX, "cow", 0.026, 0.036, 2.2)
    shed(m, 0.062, 0.044, 0.028, WATTLE, THATCH, 0.028, 0.094, -0.016)
    m.lathe([(0.012, 0), (0.014, 0.010), (0, 0.010)], 8, Paint("metal", (0.32, 0.28, 0.24)), 0.090, 0, 0.030)


@work("sugar@3")
def sugar_windmill(m):
    """Tower mill of the Caribbean with its boiling house"""
    stone = Paint("rubble", (0.96, 0.90, 0.80))
    m.lathe([(0.030, FOOT), (0.028, 0.012), (0.019, 0.088)], 11, stone, -0.05)
    m.lathe([(0.023, 0.086), (0.014, 0.104), (0, 0.112)], 10, SHINGLE, -0.05)
    shed(m, 0.100, 0.044, 0.034, stone, SHINGLE, 0.020, 0.044, 0)
    chimney(m, 0.094, -0.012, 0.070, 0.0065, Paint("rubble", (0.90, 0.84, 0.74)))


@work("part-canesails")
def part_canesails(m):
    for i in range(4):
        a = i * math.pi / 2 + 0.6
        dx, dy = math.cos(a), math.sin(a)
        m.bar((0, 0, 0), (dx * 0.074, dy * 0.074, 0), 0.0018, TIMBER, sides=3)
        q = [(dx * t - dy * w, dy * t + dx * w, 0.001) for t, w in ((0.014, 0), (0.072, 0), (0.072, 0.016), (0.014, 0.016))]
        m.face(q, [(0, 0), (.1, 0), (.1, 1), (0, 1)], Paint("cloth", (0.96, 0.93, 0.84)))
        m.face(q[::-1], [(0, 1), (.1, 1), (.1, 0), (0, 0)], Paint("cloth", (0.78, 0.75, 0.68)))


@work("sugar@4")
def steam_sugar(m): works_with_stack(m)


@work("dyes")
def vats(m):
    """Vats sunk in a paved yard, cloth or skins drying in their colours"""
    m.box(0.096, 0.007, 0.060, Paint("paving", (0.94, 0.86, 0.72)), -0.018, 0, 0, foot=FOOT)
    for i in range(8): m.lathe([(0.0092, 0.007), (0.0088, 0.011), (0.0072, 0.011), (0.0072, 0.008), (0, 0.008)], 8, Paint("plaster", (0.7, 0.7, 0.7), ROOF) if i % 3 else Paint("plaster", (0.86, 0.80, 0.70)), -0.054 + (i % 4) * 0.024, 0, -0.014 + (i // 4) * 0.028)
    for x in (0.044, 0.104): m.bar((x, -0.02, 0), (x, 0.044, 0), 0.0020, TIMBER, sides=3)
    m.bar((0.040, 0.042, 0), (0.108, 0.042, 0), 0.0014, TIMBER, sides=3)
    for i in range(3):
        q = [(0.049 + i * 0.019, 0.010, 0.001), (0.064 + i * 0.019, 0.010, 0.001), (0.064 + i * 0.019, 0.042, 0.001), (0.049 + i * 0.019, 0.042, 0.001)]
        p = Paint("cloth", (1, 1, 1), ROOF) if i != 1 else Paint("cloth", (0.96, 0.92, 0.80))
        m.face(q, [(0, 0), (.03, 0), (.03, 1), (0, 1)], p)
        m.face(q[::-1], [(0, 1), (.03, 1), (.03, 0), (0, 0)], p.shade(0.8))


@work("drying")
def drying(m):
    """The crop spread on mats in the sun"""
    for i in range(6):
        m.box(0.030, 0.003, 0.024, Paint("wattle", (0.96, 0.86, 0.62)), -0.036 + (i % 3) * 0.036, 0, -0.015 + (i // 3) * 0.030, foot=-0.02, top=Paint("dirt", (1.0, 1.0, 1.0), ROOF))
    man(m, 0.070, 0.0, (0.90, 0.84, 0.70))
    basket(m, 0.066, 0.018); basket(m, -0.064, -0.012)


@work("tunnel")
def polytunnel(m):
    """Film over hoops, 0.5 long"""
    m.vault(0.46, 0.066, 0.004, 0.034, Paint("felt", (0.74, 0.80, 0.80)), Paint("felt", (0.60, 0.66, 0.66)), over=0.0, parts=6)


# --- woods ---

@work("sawmill")
def saw_pit(m):
    """One man above, one below, a trunk across the pit; hewn beams, a lean-to"""
    for s in (-1, 1): m.box(0.110, 0.010, 0.012, EARTH, 0, 0, s * 0.024, foot=-0.03)
    m.box(0.104, 0.002, 0.036, DARK.shade(0.5), 0, 0.001, 0)
    for x in (-0.040, 0.040): m.box(0.008, 0.008, 0.066, WOOD.shade(0.8), x, 0.010, 0)
    log(m, (-0.066, 0.027, 0), (0.066, 0.027, 0), 0.0095)
    man(m, 0.006, 0.0, (0.60, 0.44, 0.32), 0.034) if False else None
    with m.at(0.010, 0, 0.036): man(m, 0, 0, (0.64, 0.46, 0.32))
    m.bar((0.016, 0.062, 0.004), (0.016, 0.006, 0.004), 0.0013, IRON, sides=3)
    for i in range(5): m.box(0.090, 0.006, 0.009, Paint("planks", (0.98, 0.80, 0.56)), -0.010, 0.006 * (i // 3), 0.062 + (i % 3) * 0.011, foot=0)
    with m.at(-0.090, -0.030, 0, 0.5):
        m.slope((-0.030, -0.004, 0.022), (0.030, -0.004, 0.022), (0.030, 0.040, -0.014), (-0.030, 0.040, -0.014), Paint("shingles", (0.70, 0.58, 0.44)), 0.004)
        for s in (-1, 1): m.bar((s * 0.027, -0.02, -0.014), (s * 0.027, 0.040, -0.014), 0.0024, TIMBER, sides=3)


@work("sawmill@2")
def water_sawmill(m): works.sawmill(m)


@work("sawmill@4")
def steam_mill(m):
    """Long shed, boiler house with a tall stack, logs drawn up a ramp, sawdust"""
    w = 0.190
    for x in (-0.090, -0.030, 0.030, 0.090):
        for s in (-1, 1): m.box(0.006, 0.046, 0.006, WOOD, x, 0, s * 0.036, foot=FOOT)
    m.box(w * 0.5, 0.044, 0.066, WOOD.shade(0.9), -0.046, 0, 0, foot=FOOT)
    m.gable(w, 0.078, 0.046, 0.028, Paint("sheet", (0.62, 0.50, 0.44)), WOOD, 0.006)
    m.box(0.050, 0.036, 0.044, BRICK, -0.070, 0, 0.062, foot=FOOT, top=FLAT)
    m.lathe([(0.0075, 0.03), (0.0062, 0.130), (0.0080, 0.134), (0, 0.134)], 8, Paint("metal", (0.34, 0.32, 0.32)), -0.070, 0, 0.062)
    m.bar((0.090, 0.028, 0), (0.160, -0.004, 0.020), 0.0060, WOOD, sides=4)
    log(m, (0.100, 0.032, 0.0), (0.150, 0.012, 0.016), 0.0070)
    m.lathe([(0.034, -0.02), (0.018, 0.020), (0, 0.030)], 9, Paint("dirt", (1.24, 1.06, 0.76)), 0.010, 0, 0.074)
    rails(m, -0.110, -0.054, 0.130, -0.060)


@work("sawmill@6")
def modern_mill(m):
    m.box(0.180, 0.044, 0.080, Paint("corrugated", (0.52, 0.66, 0.58)), 0, 0, 0, foot=FOOT)
    m.gable(0.180, 0.080, 0.044, 0.014, Paint("sheet", (0.82, 0.86, 0.88)), SHEET, 0.004)
    m.bar((0.090, 0.024, 0.0), (0.160, 0.006, 0.030), 0.0050, RUST, sides=4)
    m.lathe([(0.017, FOOT), (0.017, 0.040), (0.005, 0.060), (0.005, 0.074), (0, 0.074)], 10, Paint("sheet", (0.84, 0.88, 0.90)), -0.114, 0, -0.010)
    m.lathe([(0.030, -0.02), (0.016, 0.018), (0, 0.028)], 9, Paint("dirt", (1.24, 1.06, 0.76)), -0.120, 0, 0.044)
    for i in range(6): m.box(0.030, 0.010, 0.016, Paint("planks", (1.05, 0.88, 0.62)), -0.050 + (i % 3) * 0.036, 0.011 * (i // 3), 0.064, foot=0)


@work("harvester")
def ox_team(m):
    """Trunk dragged out of the wood"""
    for s in (-1, 1): beast(m, 0.050, OX.shade(1 + 0.12 * s), "cow", 0.050, s * 0.012)
    log(m, (-0.080, 0.006, 0), (0.010, 0.009, 0), 0.0080)
    m.bar((0.010, 0.010, 0), (0.044, 0.030, 0), 0.0010, IRON, sides=3)
    man(m, 0.014, 0.022, (0.56, 0.42, 0.30))


@work("harvester@6")
def feller(m):
    """Harvester on eight wheels with its boom out"""
    y = Paint("metal", (0.92, 0.68, 0.16))
    m.box(0.034, 0.016, 0.018, y, -0.020, 0.010, 0)
    m.box(0.016, 0.020, 0.017, GLASSY, 0.010, 0.010, 0, top=y)
    for x in (-0.032, -0.014, 0.008, 0.024):
        for s in (-1, 1): tyre(m, x, s * 0.012, 0.0085, 0.007)
    m.bar((0.018, 0.018, 0.010), (0.040, 0.050, 0.012), 0.0022, y, sides=4)
    m.bar((0.040, 0.050, 0.012), (0.074, 0.030, 0.014), 0.0018, y, sides=4)
    m.box(0.009, 0.016, 0.010, IRON, 0.075, 0.014, 0.014)
    log(m, (0.075, 0.004, -0.030), (0.075, 0.004, 0.060), 0.0056)


# --- quarries: Works.kt gives the stone its colour through WALL ---

STONE = Paint("ashlar", (1, 1, 1), WALL, scale=1.7)
RAW = Paint("rock", (1, 1, 1), WALL)
SMOOTH = Paint("concrete", (1.06, 1.06, 1.05), WALL)


def benches(m, steps, face, seed, w=0.40):
    """Steps cut back into the hill, uneven, with rock left standing at the sides"""
    rng = np.random.default_rng(seed)
    y, z = 0.0, 0.060
    n = 5 if m.fine else 2
    for k in range(steps):
        rise = 0.034 + 0.008 * (k % 2)
        d = 0.052
        cuts = np.linspace(-w / 2, w / 2, n + 1)
        for a, b in zip(cuts, cuts[1:]):
            off = rng.uniform(-0.012, 0.012) if m.fine else 0
            m.box(b - a, y + rise, z + 0.17 - off, face.shade(rng.uniform(0.88, 1.06)), (a + b) / 2, 0, (z - off - 0.17) / 2, foot=FOOT if k == 0 else 0, top=RAW.shade(1.08))
        y += rise
        z -= d
        w -= 0.045
    for s in (-1, 1): crag(m, s * 0.200, -0.110, 0.070, y * 0.98, RAW.shade(0.86), seed + s + 2, 7)


def blocks(m, places, seed=2):
    rng = np.random.default_rng(seed)
    for x, z in places:
        a = rng.uniform(0.018, 0.030)
        m.box(a, a * 0.62, a * 0.70, STONE.shade(1.08), x, 0, z, turn=rng.uniform(-0.5, 0.5), foot=-0.01)


@work("quarry")
def first_quarry(m):
    """Stone pounded and levered loose, a block on a sledge with men at the ropes"""
    benches(m, 2, RAW, 3)
    blocks(m, ((-0.140, 0.110), (-0.100, 0.126), (0.150, 0.100)))
    with m.at(0.020, 0.140, 0, -0.1):
        for s in (-1, 1): m.box(0.060, 0.005, 0.005, WOOD, 0, 0, s * 0.011)
        m.box(0.036, 0.022, 0.024, STONE.shade(1.1), 0, 0.005, 0)
        for i in range(4 if m.fine else 2): man(m, 0.062 + i * 0.017, 0.006 * (-1) ** i, (0.88, 0.82, 0.70))
        m.bar((0.028, 0.010, 0), (0.118, 0.020, 0), 0.0009, DARK, sides=3)
    for x, z in ((-0.060, 0.070), (0.090, 0.066)): man(m, x, z, (0.70, 0.52, 0.38))


@work("quarry@1")
def treadwheel_quarry(m):
    """Rows of wedges, columns lying half finished, crane with a treadwheel"""
    benches(m, 3, STONE, 5)
    blocks(m, ((-0.150, 0.104), (-0.116, 0.122), (-0.060, 0.132), (0.170, 0.110)))
    for i in range(3): m.bar((-0.020 + i * 0.022, 0.009, 0.090), (-0.020 + i * 0.022, 0.009, 0.140), 0.0090, SMOOTH, 0.0082, 8)
    x, z = 0.110, 0.100
    m.bar((x - 0.014, -0.02, z), (x - 0.050, 0.124, z), 0.0040, WOOD, 0.0030, 4)
    m.bar((x + 0.014, -0.02, z), (x - 0.048, 0.122, z), 0.0040, WOOD, 0.0030, 4)
    m.bar((x - 0.050, 0.124, z), (x + 0.070, 0.010, z), 0.0009, DARK, sides=3)
    m.bar((x - 0.050, 0.122, z), (x - 0.050, 0.050, z), 0.0009, DARK, sides=3)
    m.box(0.022, 0.014, 0.016, STONE.shade(1.12), x - 0.050, 0.036, z, bottom=True)
    for s in (-1, 1): wheel(m, x + 0.004, 0.032, z + s * 0.008, 0.028, 8, WOOD.shade(0.8))


@work("quarry@4")
def derrick_quarry(m):
    """High straight faces, derricks held by guys, stone trucks on rails, a steam engine"""
    benches(m, 4, STONE, 7)
    for x, z, t in ((-0.110, 0.080, 0.5), (0.120, 0.090, 2.4)):
        m.bar((x, -0.02, z), (x, 0.170, z), 0.0036, WOOD, 0.0026, 5)
        ex, ez = x + math.cos(t) * 0.090, z + math.sin(t) * 0.020
        m.bar((x, 0.020, z), (ex, 0.120, ez), 0.0030, WOOD, 0.0022, 4)
        m.bar((x, 0.168, z), (ex, 0.120, ez), 0.0009, DARK, sides=3)
        m.bar((ex, 0.120, ez), (ex, 0.040, ez), 0.0009, DARK, sides=3)
        m.box(0.020, 0.013, 0.015, STONE.shade(1.12), ex, 0.028, ez, bottom=True)
        if m.fine:
            for a in (0.8, 2.6, 4.6): m.bar((x, 0.168, z), (x + math.cos(a) * 0.110, 0.0, z + math.sin(a) * 0.060), 0.0007, DARK, sides=3)
    rails(m, -0.180, 0.150, 0.180, 0.150)
    for i in range(3): m.box(0.030, 0.005, 0.018, IRON, -0.060 + i * 0.044, 0.005, 0.150), m.box(0.022, 0.012, 0.014, STONE.shade(1.06), -0.060 + i * 0.044, 0.010, 0.150)
    shed(m, 0.050, 0.036, 0.028, BRICK, SLATE, 0.014, 0.020, 0.108, 0, 0.009, 0.003)
    chimney(m, 0.054, 0.104, 0.080, 0.0050)
    blocks(m, ((-0.170, 0.110), (-0.020, 0.122), (0.180, 0.120)))


@work("quarry@6")
def wire_quarry(m):
    """Faces cut smooth by wire in blocks as big as houses, a loader, a gantry over the stock"""
    benches(m, 4, SMOOTH, 9)
    y = Paint("metal", (0.95, 0.70, 0.16))
    with m.at(-0.060, 0.104, 0, 0.3):
        m.box(0.036, 0.016, 0.017, y, -0.004, 0.008, 0)
        m.box(0.013, 0.014, 0.014, GLASSY, 0.002, 0.024, 0, top=y)
        for x in (-0.016, 0.014):
            for s in (-1, 1): tyre(m, x, s * 0.012, 0.0095, 0.007)
        for s in (-1, 1): m.bar((0.012, 0.018, s * 0.006), (0.040, 0.006, s * 0.006), 0.0016, y, sides=3)
        m.box(0.022, 0.014, 0.022, STONE.shade(1.12), 0.054, 0.004, 0)
    for i in range(6): m.box(0.030, 0.018, 0.020, SMOOTH.shade(1.02 + 0.03 * (i % 2)), 0.070 + (i % 3) * 0.036, 0.018 * (i // 3), 0.116, foot=0)
    blue = Paint("steel", (0.36, 0.52, 0.76))
    for x in (0.044, 0.172):
        for s in (-1, 1): m.bar((x, -0.02, 0.116 + s * 0.026), (x, 0.070, 0.116 + s * 0.006), 0.0024, blue, sides=4)
    m.box(0.142, 0.007, 0.008, blue, 0.108, 0.070, 0.116, bottom=True)
    truck(m, 0.0, 0.150, 0.1)


# --- hunting ---

@work("lodge")
def hunters(m):
    """Skins over poles, game hung up, a fire"""
    works.tent(m)


@work("Steppe/lodge")
def ger_camp(m): ger(m)


@work("America/lodge")
def tipi(m): works.tipi(m)


@work("NorthAmerica/lodge")
def bark_lodge(m):
    """The Iroquois were no people of the plains: a short house of bark over bent poles instead of a tipi"""
    longhouse(m, 0.080, 0.056)


@work("Oceania/lodge", "SubSaharan/lodge", "SouthAsia/lodge", "Mesoamerica/lodge")
def leaf_hut(m):
    m.lathe([(0.050, -0.02), (0.046, 0.022), (0.024, 0.052), (0, 0.062)], 10, THATCH.shade(0.80))
    opening(m, 0, -0.01, 0.028, 0.0472, 0.010, DARK)


@work("lodge@2")
def trappers_cabin(m):
    """Notched logs, a stone chimney, a store on stilts out of reach of bears"""
    s = Style("logs", "logs", "shingles", 0.9, 0.012, plain="planks", wall_slot=0, roof_slot=0)
    s.roof = SHINGLE
    h = block(m, s, 0.094, 0.066, 1)
    roof(m, s, 0.094, 0.066, h)
    m.box(0.016, 0.080, 0.016, FIELD, -0.056, 0, 0, foot=FOOT)
    for a in (-1, 1):
        for b in (-1, 1): m.bar((0.090 + a * 0.012, -0.03, b * 0.010), (0.090 + a * 0.010, 0.040, b * 0.009), 0.0024, TIMBER, sides=3)
    m.box(0.032, 0.018, 0.026, Paint("planks", (0.62, 0.48, 0.36)), 0.090, 0.040, 0, bottom=True)
    m.gable(0.032, 0.026, 0.058, 0.014, SHINGLE, TIMBER, 0.005, 0.090, 0)


@work("lodge@4")
def hunting_lodge(m):
    """Stone below, timber above, wide eaves, a veranda"""
    s = Style("rubble", "timbered_upper", "shingles", 0.8, 0.016, plain="planks", wall_slot=0, roof_slot=0)
    s.roof = Paint("shingles", (0.62, 0.42, 0.34))
    h = block(m, s, 0.110, 0.074, 2)
    roof(m, s, 0.110, 0.074, h)
    m.slope((-0.060, 0.030, 0.060), (0.060, 0.030, 0.060), (0.060, 0.044, 0.036), (-0.060, 0.044, 0.036), s.roof, 0.003)
    for x in (-0.054, -0.018, 0.018, 0.054): m.bar((x, -0.02, 0.056), (x, 0.032, 0.056), 0.0022, TIMBER, sides=3)
    m.box(0.012, 0.030, 0.012, FIELD, 0.032, h + 0.010, -0.010)


@work("lodge@6")
def ranger_station(m):
    """Cabin with solar roof, a watch tower, a car"""
    m.box(0.084, 0.034, 0.056, Paint("planks", (0.56, 0.42, 0.32)), foot=FOOT)
    m.lean(0.088, 0.060, 0.034, 0.050, Paint("sheet", (0.34, 0.44, 0.38)), Paint("planks", (0.56, 0.42, 0.32)))
    m.sheet((-0.030, 0.0395, 0.012), (0.030, 0.0395, 0.012), (0.030, 0.0490, -0.018), (-0.030, 0.0490, -0.018), Paint("curtain", (0.34, 0.42, 0.70)), fit=True)
    for a in (-1, 1):
        for b in (-1, 1): m.bar((0.094 + a * 0.016, -0.03, b * 0.016), (0.094 + a * 0.010, 0.088, b * 0.010), 0.0020, TIMBER, sides=4)
    m.box(0.030, 0.018, 0.030, Paint("planks", (0.62, 0.48, 0.36)), 0.094, 0.088, 0, bottom=True)
    m.gable(0.030, 0.030, 0.106, 0.010, Paint("sheet", (0.34, 0.44, 0.38)), TIMBER, 0.006, 0.094, 0)
    with m.at(0.020, 0.056, 0, 0.3):
        m.box(0.036, 0.011, 0.016, Paint("metal", (0.40, 0.48, 0.36)), 0, 0.005, 0)
        m.box(0.022, 0.010, 0.015, GLASSY, -0.004, 0.016, 0, top=Paint("metal", (0.40, 0.48, 0.36)))
        for x in (-0.011, 0.012):
            for s in (-1, 1): tyre(m, x, s * 0.008, 0.0055, 0.003)


# --- trade ---

@work("post")
def barter_ground(m):
    """Goods on mats around a fire, pack animals"""
    for i, (x, z) in enumerate(((-0.060, -0.020), (-0.012, -0.040), (0.040, -0.026), (0.058, 0.024))):
        m.box(0.034, 0.002, 0.026, Paint("awning" if i % 2 else "cloth", ((0.88, 0.60, 0.44), (0.90, 0.80, 0.60), (0.60, 0.66, 0.72), (0.86, 0.74, 0.52))[i]), x, 0, z, turn=0.3 * i, foot=-0.01)
        if i % 2: jars(m, 2, x - 0.008, z, 0.013)
        else: basket(m, x, z); basket(m, x + 0.011, z + 0.004, full=HAY)
        man(m, x + 0.004, z - 0.018, ((0.70, 0.50, 0.36), (0.88, 0.82, 0.70), (0.56, 0.36, 0.28), (0.76, 0.62, 0.40))[i])
    fire(m, 0.004, 0.012, 0.8)
    beast(m, 0.044, Paint("felt", (0.52, 0.46, 0.40)), "horse", -0.060, 0.040, 0.4)


@work("post@1")
def forum(m):
    """Shops behind a portico around a paved court"""
    m.box(0.190, 0.005, 0.110, Paint("paving", (1.0, 0.94, 0.82)), foot=FOOT)
    wall = Paint("plaster", (1.0, 0.88, 0.70))
    m.box(0.190, 0.040, 0.030, wall, 0, 0, -0.050, foot=FOOT)
    m.slope((-0.100, 0.034, -0.012), (0.100, 0.034, -0.012), (0.100, 0.052, -0.050), (-0.100, 0.052, -0.050), TERRACOTTA, 0.003)
    m.slope((0.100, 0.040, -0.070), (-0.100, 0.040, -0.070), (-0.100, 0.052, -0.050), (0.100, 0.052, -0.050), TERRACOTTA, 0.003)
    n = 8 if m.fine else 4
    for i in range(n): m.bar((-0.090 + 0.180 * i / (n - 1), 0.004, -0.016), (-0.090 + 0.180 * i / (n - 1), 0.034, -0.016), 0.0036, WHITE, sides=5)
    if m.fine:
        for i in range(6): opening(m, -0.078 + i * 0.031, 0, 0.026, -0.0342, 0.009, DARK, False)
    for i in range(4):
        with m.at(-0.066 + i * 0.044, 0.028, 0.005, 0, 1.15): stall(m, 0, 0, 0.1 * i, i)
    jars(m, 4, 0.050, 0.004)


def khan(m, wall, top, dome=None):
    """Caravanserai: rooms and stables around a court, one tall gate, camels"""
    w, d, t = 0.170, 0.140, 0.030
    for x, z, a, b in ((0, -d / 2 + t / 2, w, t), (-w / 2 + t / 2, t / 2, t, d - t), (w / 2 - t / 2, t / 2, t, d - t)):
        m.box(a, 0.036, b, wall, x, 0, z, foot=FOOT, top=top)
    for s in (-1, 1): m.box(w / 2 - 0.020, 0.036, 0.012, wall, s * (w / 4 + 0.010), 0, d / 2 - 0.006, foot=FOOT, top=top)
    m.arch(0.044, 0.056, 0.020, 0.022, 0.042, wall, 0, 0, d / 2 - 0.006, foot=FOOT)
    m.cover(m.ring(w - 2 * t, d - t - 0.012, 0, t / 2 - 0.006), 0.004, Paint("paving", (0.98, 0.88, 0.70)))
    if m.fine:
        for i in range(5): opening(m, -0.044 + i * 0.022, 0, 0.024, -d / 2 + t + 0.0008, 0.0075, DARK)
        for x, z in ((-w / 2 + 0.01, d / 2 - 0.01), (w / 2 - 0.01, d / 2 - 0.01)): m.lathe([(0.012, FOOT), (0.010, 0.046), (0, 0.050)], 8, wall, x, 0, z)
    m.box(0.024, 0.006, 0.016, wall, 0, 0.004, 0.004, top=POOL)
    if dome: m.dome(0.016, 0.014, 0.036, dome, 9, 0, -d / 2 + t / 2, 3)
    camel = Paint("felt", (0.80, 0.62, 0.42))
    beast(m, 0.040, camel, "camel", -0.030, 0.026, 0.5); beast(m, 0.040, camel.shade(0.85), "camel", 0.034, 0.030, 2.4)
    beast(m, 0.042, camel, "camel", -0.040, 0.098, 0.1); beast(m, 0.042, camel.shade(1.1), "camel", 0.014, 0.102, 0.0)


@work("NearEast/post@1")
def persian_khan(m): khan(m, Paint("brick", (1.0, 0.80, 0.58)), Paint("flat", (1.0, 0.88, 0.68)), Paint("glazed", (0.30, 0.62, 0.66)))


@work("Egypt/post@1", "SubSaharan/post@1")
def mud_khan(m): khan(m, MUD, Paint("flat", (1.0, 0.86, 0.64)))


@work("Steppe/post@1")
def steppe_market(m):
    for x, z in ((-0.066, -0.030), (0.010, -0.044), (0.076, -0.024)): ger(m, 0.036, 0.025, x, z)
    for i in range(3):
        with m.at(-0.040 + i * 0.044, 0.026, 0, 0, 1.2): stall(m, 0, 0, 0.2 * i, i)
    camel = Paint("felt", (0.80, 0.62, 0.42))
    for i in range(3): beast(m, 0.046, camel.shade(0.9 + 0.1 * i), "camel", -0.070 + i * 0.052, 0.062, 0.0)


@work("EastAsia/post@1")
def market_street(m):
    """Two rows of open shops under tiled eaves, a gate"""
    s = Style("asian_ground", "asian_upper", "glazed", 0.68, 0.014, "swept", wall_slot=0, roof_slot=0)
    s.roof = GREYTILE
    m.box(0.200, 0.004, 0.120, Paint("paving", (0.90, 0.88, 0.82)), foot=FOOT)
    for x, z in ((-0.056, -0.040), (0.056, -0.040)):
        h = block(m, s, 0.092, 0.040, 1, x, z)
        swept(m, s, 0.092, 0.040, h, 0.020, 0.012, x, z)
    for i in range(4):
        with m.at(-0.070 + i * 0.046, 0.022, 0.004, 0, 1.15): stall(m, 0, 0, 0.0, i)
    for s_ in (-1, 1): m.box(0.007, 0.054, 0.007, RED, s_ * 0.026, 0, 0.056, foot=FOOT)
    m.box(0.070, 0.006, 0.007, RED, 0, 0.044, 0.056, bottom=True)
    swept(m, s, 0.066, 0.012, 0.054, 0.010, 0.008, 0, 0.056)


@work("post@2")
def market_hall(m):
    """Hall on oak posts, open below, stalls under and around it, a market cross"""
    m.box(0.200, 0.004, 0.130, Paint("cobbles", (0.92, 0.88, 0.80)), foot=FOOT)
    for x in (-0.052, -0.017, 0.017, 0.052):
        for z in (-0.056, -0.012): m.box(0.006, 0.034, 0.006, TIMBER, x, 0, z)
    m.walls(m.ring(0.124, 0.060, 0, -0.034), 0.034, 0.074, Paint("timbered_upper", (1.0, 0.95, 0.84)))
    m.face([(-0.062, 0.034, -0.064), (0.062, 0.034, -0.064), (0.062, 0.034, -0.004), (-0.062, 0.034, -0.004)], [(0, 0), (.1, 0), (.1, 1), (0, 1)], DARK, (0, -1, 0))
    m.gable(0.124, 0.060, 0.074, 0.040, Paint("tiles", (0.74, 0.46, 0.36)), Paint("timbered_upper", (1.0, 0.95, 0.84)), 0.010, 0, -0.034)
    m.lathe([(0.007, 0.112), (0.006, 0.124), (0, 0.140)], 6, SLATE, 0, 0, -0.034)
    for i in range(4):
        with m.at(-0.072 + i * 0.048, 0.034, 0.004, 0, 1.15): stall(m, 0, 0, 0.12 * i, i)
    m.lathe([(0.012, 0.004), (0.012, 0.010), (0.007, 0.010), (0.007, 0.016), (0.0024, 0.017), (0.002, 0.050), (0, 0.052)], 8, GREY, 0.090, 0, 0.004)


@work("post@3")
def company_factory(m):
    """Trading company's compound: warehouses, counting house with a flag, a wall"""
    white = Paint("stucco_ground", (1.0, 0.96, 0.88))
    m.box(0.200, 0.004, 0.140, Paint("paving", (0.96, 0.90, 0.80)), foot=FOOT)
    for x in (-0.058, 0.058): shed(m, 0.084, 0.044, 0.040, Paint("plaster", (0.98, 0.90, 0.76)), Paint("tiles", (0.78, 0.46, 0.36)), 0.022, x, -0.040, 0, 0.014)
    s = Style("stucco_ground", "stucco_upper", "tiles", 0.6, 0.006, "hip", wall_slot=0, roof_slot=0)
    s.roof = Paint("tiles", (0.78, 0.46, 0.36))
    h = block(m, s, 0.060, 0.044, 2, 0, 0.018)
    roof(m, s, 0.060, 0.044, h, 0, 0.018)
    m.flag(0.044, 0.004, 0.030, 0.110, 0.046)
    for sgn in (-1, 1): m.box(0.076, 0.016, 0.006, white.on("plaster"), sgn * 0.060, 0, 0.067, foot=FOOT)
    for x, z in ((-0.060, 0.012), (-0.078, 0.034), (0.066, 0.008), (0.080, 0.036)): goods(m, x, z, 0.004)
    for i in range(3): m.lathe([(0.0056, 0.004), (0.0074, 0.011), (0.0056, 0.018), (0, 0.018)], 7, WOOD.shade(0.85), -0.046 + i * 0.015, 0, 0.044)


@work("post@4")
def general_store(m):
    """False fronts along a boardwalk, a livery yard, a water tower"""
    for i, (x, w, h, c) in enumerate(((-0.064, 0.056, 0.074, (0.80, 0.62, 0.44)), (-0.002, 0.060, 0.088, (0.62, 0.70, 0.66)), (0.060, 0.056, 0.070, (0.86, 0.80, 0.66)))):
        p = Paint("planks", c)
        m.box(w, h * 0.66, 0.066, p, x, 0, -0.030, foot=FOOT, top=SHINGLE)
        m.box(w, h, 0.004, p.shade(1.1), x, 0, 0.005, foot=FOOT)
        opening(m, x, 0, 0.034, 0.0078, 0.008, DARK, False)
        if m.fine:
            m.box(w * 0.7, 0.010, 0.002, Paint("plaster", (0.96, 0.92, 0.80)), x, h * 0.78, 0.0075)
            for s in (-1, 1): m.sheet((x + s * w * 0.30 - 0.006, 0.012, 0.0076), (x + s * w * 0.30 + 0.006, 0.012, 0.0076), (x + s * w * 0.30 + 0.006, 0.030, 0.0076), (x + s * w * 0.30 - 0.006, 0.030, 0.0076), GLASSY, fit=True)
    m.box(0.190, 0.005, 0.024, WOOD, 0, 0, 0.020, foot=-0.02)
    m.slope((-0.094, 0.038, 0.032), (0.094, 0.038, 0.032), (0.094, 0.044, 0.007), (-0.094, 0.044, 0.007), SHINGLE, 0.003)
    for x in (-0.090, -0.045, 0.0, 0.045, 0.090): m.bar((x, 0.0, 0.030), (x, 0.039, 0.030), 0.0016, WOOD, sides=3)
    for a in range(4): m.bar((0.112 + math.cos(a * 1.57 + 0.78) * 0.015, -0.02, -0.034 + math.sin(a * 1.57 + 0.78) * 0.015), (0.112 + math.cos(a * 1.57 + 0.78) * 0.011, 0.064, -0.034 + math.sin(a * 1.57 + 0.78) * 0.011), 0.0022, WOOD, sides=3)
    m.lathe([(0.017, 0.062), (0.017, 0.090), (0, 0.102)], 10, WOOD.shade(0.9), 0.112, 0, -0.034)
    for x in (-0.030, 0.040): beast(m, 0.048, BAY.shade(1 + x * 6), "horse", x, 0.046, 0.2)


def car(m, x, z, turn, colour):
    with m.at(x, z, 0, turn):
        p = Paint("metal", colour)
        m.box(0.030, 0.007, 0.013, p, 0, 0.003, 0)
        m.box(0.016, 0.006, 0.012, GLASSY.shade(0.6), -0.001, 0.010, 0, top=p)


CARS = ((0.70, 0.20, 0.16), (0.24, 0.36, 0.58), (0.92, 0.92, 0.90), (0.20, 0.21, 0.23), (0.62, 0.66, 0.68), (0.80, 0.66, 0.30))


@work("post@5")
def filling_station(m):
    """Roadside: canopy with pumps, diner, painted signs"""
    m.box(0.200, 0.004, 0.130, ASPHALT.shade(1.1), foot=FOOT)
    m.box(0.076, 0.034, 0.044, Paint("plaster", (0.98, 0.95, 0.88)), -0.050, 0, -0.036, foot=FOOT, top=FLAT)
    m.box(0.078, 0.006, 0.046, RED, -0.050, 0.028, -0.036)
    m.box(0.060, 0.032, 0.040, Paint("ribbon", (0.86, 0.90, 0.92)), 0.056, 0, -0.038, foot=FOOT, top=FLAT)
    m.box(0.070, 0.005, 0.044, Paint("plaster", (0.98, 0.96, 0.92)), -0.040, 0.034, 0.020, bottom=True)
    for x in (-0.064, -0.016):
        m.bar((x, 0, 0.020), (x, 0.034, 0.020), 0.0022, STEEL, sides=4)
        m.box(0.006, 0.014, 0.005, RED, x + 0.008, 0.004, 0.020)
    m.bar((0.090, 0, 0.040), (0.090, 0.064, 0.040), 0.0022, STEEL, sides=4)
    m.box(0.030, 0.018, 0.004, RED, 0.090, 0.056, 0.040, bottom=True)
    for i, (x, z, t) in enumerate(((-0.040, 0.042, 0.1), (0.040, 0.012, 1.4), (0.064, 0.014, 1.5))): car(m, x, z, t, CARS[i])


@work("post@6")
def shopping_centre(m):
    """Low boxes around a car park, loading bays, solar panels"""
    m.box(0.250, 0.004, 0.150, ASPHALT, foot=FOOT)
    m.box(0.150, 0.036, 0.056, Paint("sheet", (0.92, 0.93, 0.94)), -0.040, 0, -0.046, foot=FOOT, top=FLAT)
    m.box(0.070, 0.044, 0.062, Paint("ribbon", (0.90, 0.92, 0.94)), 0.082, 0, -0.042, foot=FOOT, top=FLAT)
    m.box(0.040, 0.042, 0.010, Paint("curtain", (0.9, 1.0, 1.1)), -0.040, 0, -0.016, foot=FOOT)
    m.box(0.150, 0.007, 0.002, Paint("metal", (0.20, 0.42, 0.70)), -0.040, 0.027, -0.0175)
    if m.fine:
        for i in range(8): m.box(0.012, 0.003, 0.018, Paint("curtain", (0.30, 0.38, 0.66)), -0.098 + i * 0.016, 0.036, -0.050)
        for x in (0.066, 0.096): m.box(0.012, 0.007, 0.012, Paint("sheet", (0.8, 0.84, 0.86)), x, 0.044, -0.046)
    rng = np.random.default_rng(3)
    for row in range(2):
        for i in range(9 if m.fine else 4):
            if rng.random() < 0.72: car(m, -0.100 + i * (0.022 if m.fine else 0.050), 0.012 + row * 0.044, math.pi / 2, CARS[rng.integers(0, 6)])


# --- defence ---

def merlons(m, length, y, z, paint, n):
    for i in range(n if m.fine else 0): m.box(length / n * 0.55, 0.010, 0.006, paint, (i + 0.5) / n * length - length / 2, y, z)


@work("fort")
def hill_fort(m):
    """Bank and ditch with a stockade on top, round houses inside, a gate with a walk above it"""
    a0, a1 = -math.pi / 2 + 0.20, 1.5 * math.pi - 0.20
    earth = Paint("garden", (0.86, 0.78, 0.62))
    sweep(m, [(0.225, -0.04), (0.196, 0.030), (0.180, 0.030), (0.160, 0.0)], a0, a1, 22, [earth, EARTH, earth], 0.84)
    sweep(m, [(0.192, 0.028), (0.191, 0.066)], a0, a1, 22, [Paint("planks", (0.66, 0.52, 0.40))], 0.84)
    sweep(m, [(0.187, 0.028), (0.188, 0.066)][::-1], a0, a1, 22, [Paint("planks", (0.56, 0.44, 0.34))], 0.84)
    for x in (-0.042, 0.042): m.box(0.012, 0.084, 0.012, TIMBER.shade(1.2), x, 0, 0.158, foot=FOOT)
    m.box(0.100, 0.006, 0.026, WOOD, 0, 0.060, 0.158, bottom=True)
    m.box(0.100, 0.014, 0.003, WATTLE, 0, 0.066, 0.170)
    for x, z, k in ((-0.070, -0.040, 1.0), (0.050, -0.066, 0.9), (0.076, 0.020, 0.8), (-0.036, 0.040, 0.7)): hut(m, 0.034 * k, 0.022 * k, WATTLE, THATCH.shade(0.94), 0.046 * k, x, z)
    m.flag(0.006, 0, -0.010, 0.120, 0.060)


@work("fort@1")
def castra(m):
    """Playing-card shape, turf and timber rampart with a tower at each corner and over the gate, barracks in rows"""
    w, d = 0.210, 0.160
    turf, plank = Paint("garden", (0.84, 0.80, 0.62)), Paint("planks", (0.74, 0.58, 0.42))
    for x, z, n, t in ((0, -d, 2 * w, 0), (-w, 0, 2 * d, math.pi / 2), (w, 0, 2 * d, -math.pi / 2), (-w / 2 - 0.014, d, w - 0.028, math.pi), (w / 2 + 0.014, d, w - 0.028, math.pi)):
        with m.at(x, z, 0, t + math.pi):
            m.box(n, 0.026, 0.026, turf, foot=FOOT)
            m.box(n, 0.018, 0.004, plank, 0, 0.026, 0.010)
    def tower(x, z):
        for a in (-1, 1):
            for b in (-1, 1): m.box(0.005, 0.066, 0.005, WOOD.shade(0.8), x + a * 0.014, 0, z + b * 0.014, foot=FOOT)
        m.box(0.036, 0.014, 0.036, plank, x, 0.054, z, bottom=True)
        m.gable(0.036, 0.036, 0.080, 0.014, SHINGLE, plank, 0.005, x, z) if False else None
    for x in (-w, w):
        for z in (-d, d): tower(x, z)
    for x in (-0.032, 0.032): tower(x, d)
    m.cover(m.ring(2 * w - 0.03, 2 * d - 0.03), 0.003, EARTH)
    for i, x in enumerate((-0.150, -0.100, 0.100, 0.150)): shed(m, 0.170, 0.032, 0.024, Paint("plaster", (0.98, 0.88, 0.70)), TERRACOTTA if i % 3 else THATCH, 0.012, x, -0.020, math.pi / 2, 0.006, 0.004)
    m.box(0.080, 0.032, 0.060, Paint("plaster", (0.98, 0.90, 0.76)), 0, 0, -0.080, foot=FOOT, top=TERRACOTTA)
    m.gable(0.080, 0.060, 0.032, 0.018, TERRACOTTA, WHITE, 0.005, 0, -0.080)
    m.flag(0, 0, -0.020, 0.120, 0.060)


@work("fort@2")
def stone_castle(m): works.fort(m)


def walled(m, stone, tower_top, hall, roof_paint, square=True):
    """Fort of other countries: battered walls, towers, a gatehouse, a hall"""
    a = 0.180
    m.cover(m.ring(2 * a, 2 * a), 0.005, Paint("dirt", (1.05, 0.98, 0.88)))
    for k in range(4):
        with m.at(0, 0, 0, k * math.pi / 2):
            if k == 0:
                for s in (-1, 1): m.box(0.144, 0.062, 0.028, stone, s * 0.108, 0, a, foot=FOOT, top=PAVING)
                m.arch(0.080, 0.086, 0.040, 0.030, 0.050, stone, 0, 0, a, foot=FOOT)
            else: m.box(2 * a, 0.062, 0.028, stone, 0, 0, a, foot=FOOT, top=PAVING)
            merlons(m, 2 * a, 0.062, a + 0.011, stone, 18)
            with m.at(a, a):
                if square: m.box(0.050, 0.086, 0.050, stone, foot=FOOT, top=PAVING)
                else: m.lathe([(0.034, FOOT), (0.027, 0.086), (0.030, 0.088), (0.030, 0.096), (0, 0.096)], 9, stone)
                tower_top(m)
    hall(m, roof_paint)
    m.flag(0.060, 0, 0.040, 0.150, 0.080)


def pavilion(m, y, w, d, paint):
    s = Style("asian_upper", "asian_upper", "glazed", 0.7, 0.014, "swept", wall_slot=0, roof_slot=0)
    s.roof = paint
    m.walls(m.ring(w, d), y, y + 0.026, Paint("asian_upper", (0.86, 0.52, 0.42)))
    swept(m, s, w, d, y + 0.026, 0.020, 0.012)


@work("EastAsia/fort@1")
def rammed_fort(m):
    """Rammed earth faced with brick, a tower house over the gate"""
    def hall(m, p):
        with m.at(0, -0.050): block(m, Style("asian_ground", "asian_upper", "glazed", 0.7, 0.012, "swept", wall_slot=0), 0.130, 0.060, 1); s = Style("asian_ground", "asian_upper", "glazed", 0.7, 0.012, "swept", roof_slot=0); s.roof = p; swept(m, s, 0.130, 0.060, 0.050, 0.030, 0.014)
        with m.at(0, 0.180, 0): pavilion(m, 0.086, 0.070, 0.034, p)
    walled(m, Paint("brick", (0.74, 0.72, 0.68)), lambda m: pavilion(m, 0.086, 0.042, 0.042, GREYTILE), hall, GREYTILE)


@work("NearEast/fort@1", "Egypt/fort@1", "SubSaharan/fort@1")
def desert_fort(m):
    def hall(m, p):
        m.box(0.110, 0.070, 0.070, MUD, 0, 0, -0.060, foot=FOOT)
        with m.at(0, -0.060): m.terrace(0.110, 0.070, 0.070, Paint("flat", (1.0, 0.88, 0.68)), MUD, 0.012)
        for x in (-0.080, 0.090): m.box(0.060, 0.032, 0.050, MUD.shade(0.95), x, 0, 0.030, foot=FOOT, top=Paint("flat", (1.0, 0.88, 0.68)))
    walled(m, MUD, lambda m: None, hall, None, False)


@work("SouthAsia/fort@1")
def red_fort(m):
    red = Paint("ashlar", (0.86, 0.46, 0.34))
    def cap(m):
        m.dome(0.026, 0.024, 0.096, Paint("plaster", (1.0, 0.96, 0.90)), 9, 0, 0, 3)
    def hall(m, p):
        m.box(0.130, 0.044, 0.070, red, 0, 0, -0.060, foot=FOOT, top=PAVING)
        for x in (-0.050, 0.050): m.dome(0.014, 0.014, 0.044, WHITE, 8, x, -0.060, 3)
        m.dome(0.028, 0.026, 0.044, WHITE, 10, 0, -0.060, 4)
    walled(m, red, cap, hall, None, False)


@work("EastEurope/fort@1")
def log_fort(m):
    logs = Paint("logs", (0.88, 0.76, 0.60))
    def cap(m): m.lathe([(0.040, 0.082), (0.020, 0.104), (0, 0.140)], 4, SHINGLE, turn=math.pi / 4)
    def hall(m, p):
        s = Style("logs", "logs", "shingles", 1.0, 0.012, plain="planks", wall_slot=0, roof_slot=0)
        s.roof = SHINGLE
        with m.at(0, -0.050): roof(m, s, 0.130, 0.070, block(m, s, 0.130, 0.070, 2))
    walled(m, logs, cap, hall, None)


@work("Andes/fort@1", "Mesoamerica/fort@1")
def terraced_fort(m):
    """Three zigzag walls of great stones one above the other"""
    big = Paint("rubble", (0.92, 0.84, 0.74), scale=2.2)
    for k, (r, h) in enumerate(((0.215, 0.034), (0.170, 0.066), (0.124, 0.098))):
        n = 16
        pts = [(math.cos(i * 2 * math.pi / n) * r * (1.05 if i % 2 else 0.90), -math.sin(i * 2 * math.pi / n) * r * 0.82 * (1.05 if i % 2 else 0.90)) for i in range(n)]
        for i in range(n):
            a, b = pts[i], pts[(i + 1) % n]
            m.sheet((a[0], FOOT if k == 0 else 0, a[1]), (b[0], FOOT if k == 0 else 0, b[1]), (b[0] * 0.98, h, b[1] * 0.98), (a[0] * 0.98, h, a[1] * 0.98), big)
        for i in range(n): m.face([(0, h, 0), (pts[i][0] * 0.98, h, pts[i][1] * 0.98), (pts[(i + 1) % n][0] * 0.98, h, pts[(i + 1) % n][1] * 0.98)], [(0, 0), (.2, 0), (.2, 1)], Paint("garden", (0.94, 0.88, 0.66)), (0, 1, 0))
    with m.at(0, 0, 0.098):
        m.lathe([(0.034, 0), (0.031, 0.034)], 12, big.sized(1.0))
        m.lathe([(0.040, 0.030), (0.018, 0.058), (0, 0.070)], 12, THATCH, fit=True)
        for x, z in ((-0.070, 0.010), (0.066, -0.006)): shed(m, 0.040, 0.030, 0.022, big.sized(1.0), THATCH, 0.020, x, z, 0, 0.006)
        m.flag(0.036, 0, 0.040, 0.080, 0.050)


@work("Oceania/fort", "NorthAmerica/fort")
def pa(m): hill_fort(m)


@work("fort@4")
def polygonal_fort(m):
    """Low, sunk behind a ditch and grass; brick casemates, heavy guns on top"""
    n = 6
    grass, red = Paint("garden", (0.90, 0.94, 0.76)), Paint("arcade", (0.92, 0.62, 0.50))
    def ring(r, h): return [(math.sin((i + 0.5) * 2 * math.pi / n) * r, h, math.cos((i + 0.5) * 2 * math.pi / n) * r * 0.86) for i in range(n)]
    for (r0, h0), (r1, h1), p in (((0.235, -0.04), (0.205, 0.022), grass), ((0.205, 0.022), (0.200, 0.0), Paint("brick", (0.80, 0.52, 0.42))), ((0.176, 0.0), (0.174, 0.044), red), ((0.174, 0.044), (0.140, 0.056), grass), ((0.140, 0.056), (0.096, 0.056), grass.shade(0.95)), ((0.096, 0.056), (0.095, 0.004), red)):
        a, b = ring(r0, h0), ring(r1, h1)
        for i in range(n):
            j = (i + 1) % n
            m.sheet(a[i], a[j], b[j], b[i], p, fit=p.strip == "arcade")
    m.cover([(p[0], p[2]) for p in ring(0.200, 0)], 0.001, Paint("dirt", (0.86, 0.80, 0.68)))
    shed(m, 0.090, 0.040, 0.036, BRICK, SLATE, 0.018, 0, -0.010, 0, 0.010, 0.004)
    for i in range(6):
        a = (i + 0.0) * math.pi / 3
        with m.at(math.sin(a) * 0.128, math.cos(a) * 0.110, 0.055, a - math.pi / 2):
            m.box(0.018, 0.006, 0.012, IRON)
            m.bar((-0.006, 0.010, 0), (0.030, 0.013, 0), 0.0036, IRON.shade(0.8), 0.0024, 6)
    m.flag(0.050, 0, 0.020, 0.130, 0.070)


@work("fort@5")
def bunkers(m):
    """Pillboxes under earth, trenches with sandbags, wire, a gun turret"""
    grass = Paint("garden", (0.88, 0.90, 0.74))
    for x, z, k, t in ((0.0, -0.060, 1.25, 0.0), (-0.140, 0.030, 0.9, 0.4), (0.140, 0.040, 0.9, -0.4)):
        with m.at(x, z, 0, t, k):
            m.lathe([(0.075, -0.04), (0.050, 0.026), (0, 0.034)], 9, grass)
            m.box(0.060, 0.030, 0.050, CONCRETE.shade(0.86), 0, 0, 0.026, foot=FOOT)
            m.box(0.068, 0.007, 0.056, CONCRETE.shade(0.94), 0, 0.030, 0.026, bottom=True)
            opening(m, 0, 0.016, 0.023, 0.0516, 0.020, DARK, False)
    bags = Paint("felt", (0.80, 0.70, 0.52))
    pts = [(-0.200, 0.110), (-0.130, 0.128), (-0.080, 0.108), (-0.010, 0.132), (0.050, 0.110), (0.120, 0.134), (0.200, 0.112)]
    for a, b in zip(pts, pts[1:]):
        for off, p in ((0, bags), (-0.018, bags.shade(0.9))): m.bar((a[0], 0.006, a[1] + off), (b[0], 0.006, b[1] + off), 0.0085, p, sides=5)
        m.bar((a[0], 0.0, a[1] - 0.009), (b[0], 0.0, b[1] - 0.009), 0.0055, DARK, sides=4)
        if m.fine:
            m.bar((a[0], 0.012, a[1] + 0.040), (b[0], 0.012, b[1] + 0.040), 0.0010, IRON, sides=3)
            m.bar((a[0], -0.01, a[1] + 0.034), (a[0], 0.020, a[1] + 0.046), 0.0014, IRON, sides=3)
            m.bar((a[0], -0.01, a[1] + 0.046), (a[0], 0.020, a[1] + 0.034), 0.0014, IRON, sides=3)
    with m.at(0, -0.050, 0.044):
        m.lathe([(0.026, 0), (0.022, 0.014), (0, 0.018)], 10, Paint("metal", (0.44, 0.47, 0.42)))
        for s in (-1, 1): m.bar((s * 0.007, 0.009, 0.014), (s * 0.007, 0.013, 0.066), 0.0026, IRON.shade(0.8), sides=5)
    m.flag(-0.060, 0, -0.080, 0.130, 0.066)


@work("fort@7")
def forward_base(m):
    """Walls of earth-filled wire baskets, containers, tents, a tower, a helicopter pad"""
    w, d = 0.190, 0.140
    fill = Paint("felt", (0.84, 0.74, 0.56))
    m.cover(m.ring(2 * w, 2 * d), 0.003, Paint("spoil", (1.10, 1.0, 0.84)))
    for x, z, n, t in ((0, -d, 2 * w, 0), (-w, 0, 2 * d, math.pi / 2), (w, 0, 2 * d, math.pi / 2), (-w / 2 - 0.02, d, w - 0.04, 0), (w / 2 + 0.02, d, w - 0.04, 0)):
        with m.at(x, z, 0, t):
            k = max(1, int(n / 0.026)) if m.fine else 1
            for i in range(k): m.box(n / k * 0.94, 0.030, 0.020, fill.shade(0.94 + 0.08 * (i % 2)), ((i + 0.5) / k - 0.5) * n, 0, 0, foot=FOOT)
    for i, (x, z) in enumerate(((-0.130, -0.090), (-0.130, -0.058), (-0.072, -0.090))): m.box(0.052, 0.024, 0.022, Paint("corrugated", ((0.50, 0.56, 0.42), (0.78, 0.68, 0.50), (0.44, 0.52, 0.60))[i]), x, 0, z)
    for x in (0.060, 0.110, 0.150): m.vault(0.070, 0.038, 0.0, 0.028, Paint("felt", (0.78, 0.72, 0.54)), Paint("felt", (0.62, 0.56, 0.42)), x, -0.076, math.pi / 2)
    for x in (-w + 0.016, w - 0.016):
        for a in (-1, 1):
            for b in (-1, 1): m.bar((x + a * 0.012, 0, d - 0.018 + b * 0.012), (x + a * 0.009, 0.066, d - 0.018 + b * 0.009), 0.0020, STEEL, sides=3)
        m.box(0.028, 0.014, 0.028, fill, x, 0.066, d - 0.018, bottom=True)
        m.box(0.034, 0.003, 0.034, Paint("sheet", (0.52, 0.56, 0.46)), x, 0.092, d - 0.018, bottom=True)
    m.lathe([(0.042, 0.004), (0, 0.005)], 14, CONCRETE.shade(0.8), 0.080, 0, 0.044)
    m.lathe([(0.030, 0.0052), (0.027, 0.0056)], 14, WHITE, 0.080, 0, 0.044)
    m.lathe([(0.008, 0), (0.008, 0.018)], 7, STEEL, -0.050, 0, 0.020)
    m.lathe([(0.004, 0.020), (0.020, 0.034), (0.018, 0.036)], 10, WHITE, -0.050, 0, 0.020)
    for x, z in ((-0.120, 0.030), (-0.088, 0.062)): car(m, x, z, 0.4, (0.66, 0.60, 0.44))
    m.flag(0.0, 0, -0.100, 0.130, 0.066)


@work("citadel@5")
def fortress_modern(m):
    """The bunkers of a fort around a command block with aerials"""
    bunkers(m)
    m.box(0.090, 0.060, 0.060, CONCRETE.shade(0.84), 0, 0, -0.130, foot=FOOT, top=FLAT)
    m.box(0.060, 0.026, 0.044, CONCRETE.shade(0.90), 0, 0.060, -0.130, top=FLAT)
    opening(m, 0, 0.066, 0.076, -0.1078, 0.026, DARK, False)
    m.bar((0.022, 0.086, -0.130), (0.022, 0.170, -0.130), 0.0016, STEEL, sides=3)
    m.lathe([(0.003, 0.090), (0.018, 0.104), (0.016, 0.106)], 9, WHITE, -0.016, 0, -0.130)


# --- boats; y = 0 is the water ---

def hull(m, length, beam, depth, paint, y=0.0, sheer=0.35, deck=None, stern=0.7, keel=-0.012):
    """Bow towards +x"""
    n = 6 if m.fine else 3
    rows = []
    for i in range(n + 1):
        t = i / n
        w = beam / 2 * min(1.0, (stern + (1 - stern) * min(1, t * 3)) * (1 - max(0, (t - 0.45) / 0.55) ** 2.2))
        top = y + depth * (1 + sheer * (2 * t - 0.8) ** 2)
        rows.append(((t - 0.5) * length, max(w, 0.0005), top))
    for (x0, w0, h0), (x1, w1, h1) in zip(rows, rows[1:]):
        for s in (1, -1):
            q = [(x0, keel, s * w0 * 0.72), (x1, keel, s * w1 * 0.72), (x1, h1, s * w1), (x0, h0, s * w0)]
            m.sheet(*(q if s > 0 else [q[1], q[0], q[3], q[2]]), paint)
        k = 0.82
        m.face([(x0, h0 * k, w0), (x1, h1 * k, w1), (x1, h1 * k, -w1), (x0, h0 * k, -w0)], [(0, 0), (.05, 0), (.05, 1), (0, 1)], deck or paint.shade(0.7), (0, 1, 0))
    x, w, h = rows[0]
    m.sheet((x, keel, -w * 0.72), (x, keel, w * 0.72), (x, h, w), (x, h, -w), paint)


def sail(m, a, b, c, d, paint=Paint("cloth", (0.98, 0.94, 0.84))):
    """Four corners, seen from both sides; c == d for a triangle"""
    q = [a, b, c] if c == d else [a, b, c, d]
    uv = [(0, 0), (.1, 0), (.1, 1), (0, 1)][:len(q)]
    m.face(q, uv, paint)
    m.face(q[::-1], uv[::-1], paint.shade(0.86))


def fisherman(m, x, z, y=0.006): 
    with m.at(x, z, y): man(m, 0, 0, (0.80, 0.70, 0.54), 0.030)


@work("fisher")
def dugout(m):
    """Hollowed trunk, a man with a net"""
    hull(m, 0.100, 0.020, 0.013, Paint("planks", (0.60, 0.44, 0.32)), stern=0.4, sheer=0.5)
    fisherman(m, -0.012, 0); fisherman(m, 0.020, 0)
    m.bar((0.020, 0.026, 0), (0.050, 0.030, 0.016), 0.0010, TIMBER, sides=3)


@work("Oceania/fisher")
def outrigger(m):
    hull(m, 0.110, 0.018, 0.014, Paint("planks", (0.66, 0.40, 0.28)), stern=0.3, sheer=0.6)
    m.bar((-0.040, 0.004, 0.036), (0.042, 0.004, 0.036), 0.0036, WOOD, 0.0024, 4)
    for x in (-0.020, 0.020): m.bar((x, 0.014, 0), (x, 0.006, 0.036), 0.0014, WOOD, sides=3)
    m.bar((0.010, 0.0, 0), (0.014, 0.084, 0), 0.0016, WOOD, sides=3)
    sail(m, (0.012, 0.016, 0.001), (-0.052, 0.074, 0.001), (0.020, 0.088, 0.001), (0.020, 0.088, 0.001), Paint("wattle", (1.05, 0.88, 0.60)))
    fisherman(m, -0.030, 0)


@work("fisher@1")
def coaster(m):
    """Broad boat with one square sail"""
    hull(m, 0.110, 0.034, 0.020, Paint("planks", (0.70, 0.52, 0.36)), sheer=0.55, stern=0.55)
    m.bar((0.004, 0, 0), (0.004, 0.096, 0), 0.0018, TIMBER, sides=4)
    m.bar((0.004, 0.090, -0.036), (0.004, 0.090, 0.036), 0.0014, TIMBER, sides=3)
    sail(m, (0.008, 0.030, 0.034), (0.008, 0.030, -0.034), (0.006, 0.090, -0.035), (0.006, 0.090, 0.035))
    fisherman(m, -0.034, 0, 0.012); basket(m, -0.018, 0.006, 0.014, STEEL)


@work("NearEast/fisher@1", "Egypt/fisher@1", "SubSaharan/fisher@1")
def felucca(m):
    hull(m, 0.120, 0.032, 0.018, Paint("planks", (0.80, 0.68, 0.52)), sheer=0.5, stern=0.6)
    m.bar((0.018, 0, 0), (0.022, 0.066, 0), 0.0018, TIMBER, sides=4)
    m.bar((0.052, 0.018, 0.002), (-0.030, 0.128, 0.002), 0.0014, TIMBER, sides=3)
    sail(m, (0.050, 0.022, 0.003), (-0.028, 0.124, 0.003), (-0.044, 0.026, 0.010), (-0.044, 0.026, 0.010))
    fisherman(m, -0.040, 0, 0.012)


@work("EastAsia/fisher@1", "SouthAsia/fisher@1")
def junk(m):
    hull(m, 0.120, 0.036, 0.022, Paint("planks", (0.62, 0.46, 0.34)), sheer=0.6, stern=0.8)
    m.vault(0.036, 0.030, 0.022, 0.014, Paint("wattle", (0.90, 0.74, 0.50)), WATTLE, -0.030, 0)
    m.bar((0.012, 0, 0), (0.012, 0.110, 0), 0.0018, TIMBER, sides=4)
    mat = Paint("wattle", (0.96, 0.66, 0.46))
    n = 4 if m.fine else 1
    for i in range(n):
        y0, y1 = 0.030 + 0.072 * i / n, 0.030 + 0.072 * (i + 1) / n
        sail(m, (0.026, y0, 0.002), (-0.030 + y0 * 0.12, y0 + 0.004, 0.002), (-0.030 + y1 * 0.12, y1 + 0.004, 0.002), (0.024, y1, 0.002), mat.shade(0.94 + 0.10 * (i % 2)))
    fisherman(m, 0.036, 0, 0.012)


@work("fisher@3")
def buss(m):
    """Herring buss: round bow, high stern, square sails on the main mast, a gaff sail on the mizzen, a long bowsprit with a jib, barrels on a broad deck"""
    hull(m, 0.130, 0.040, 0.026, Paint("planks", (0.46, 0.33, 0.24)), sheer=0.55, stern=0.75)
    m.box(0.022, 0.018, 0.026, Paint("planks", (0.62, 0.42, 0.27)), -0.052, 0.026, 0)
    cloth = Paint("cloth", (0.94, 0.88, 0.74))
    m.bar((0.008, 0, 0), (0.008, 0.136, 0), 0.0021, TIMBER, sides=4)
    m.bar((-0.042, 0.02, 0), (-0.042, 0.092, 0), 0.0016, TIMBER, sides=3)
    m.bar((0.052, 0.030, 0), (0.096, 0.044, 0), 0.0014, TIMBER, sides=3)
    for low, high, w0, w1 in ((0.044, 0.090, 0.036, 0.034), (0.096, 0.126, 0.028, 0.020)):
        sail(m, (0.014, low, w0), (0.014, low, -w0), (0.011, high, -w1), (0.011, high, w1), cloth)
        m.bar((0.010, high, -w1 - 0.004), (0.010, high, w1 + 0.004), 0.0014, TIMBER, sides=3)
    sail(m, (-0.044, 0.050, 0.001), (-0.080, 0.050, 0.004), (-0.066, 0.092, 0.004), (-0.044, 0.080, 0.001), cloth.shade(0.94))
    sail(m, (0.094, 0.046, 0.0), (0.024, 0.048, 0.003), (0.012, 0.112, 0.0), (0.012, 0.112, 0.0), cloth.shade(1.05))
    if m.fine:
        for x, z in ((0.026, 0.008), (0.026, -0.006), (-0.014, 0.008), (-0.022, -0.006)): m.lathe([(0.0050, 0.020), (0.0050, 0.032), (0, 0.032)], 6, WOOD.shade(1.2), x, 0, z)
        fisherman(m, -0.030, 0.004, 0.020)


@work("fisher@4")
def steam_trawler(m):
    hull(m, 0.140, 0.038, 0.026, Paint("metal", (0.20, 0.22, 0.26)), sheer=0.4)
    m.box(0.038, 0.016, 0.022, Paint("planks", (0.84, 0.70, 0.50)), -0.018, 0.022, 0, top=WHITE)
    m.box(0.012, 0.014, 0.018, WHITE, 0.002, 0.036, 0)
    m.lathe([(0.0062, 0.036), (0.0058, 0.074), (0, 0.074)], 8, Paint("metal", (0.30, 0.26, 0.24)), -0.014)
    for x in (0.040, -0.050): m.bar((x, 0.02, 0), (x, 0.090, 0), 0.0016, TIMBER, sides=3)
    sail(m, (-0.052, 0.034, 0.001), (-0.072, 0.034, 0.001), (-0.052, 0.080, 0.001), (-0.052, 0.080, 0.001), Paint("cloth", (0.62, 0.36, 0.26)))
    for i in range(3): basket(m, 0.026 + i * 0.012, 0.004, 0.022, STEEL)


@work("fisher@5")
def side_trawler(m):
    hull(m, 0.150, 0.042, 0.030, Paint("metal", (0.18, 0.34, 0.52)), sheer=0.45)
    m.box(0.036, 0.022, 0.028, WHITE, -0.036, 0.026, 0)
    m.box(0.020, 0.012, 0.024, Paint("ribbon", (1.0, 1.0, 1.0)), -0.028, 0.048, 0, top=WHITE)
    m.lathe([(0.0070, 0.048), (0.0070, 0.070), (0, 0.070)], 8, RED, -0.048)
    m.bar((0.034, 0.02, 0), (0.034, 0.094, 0), 0.0020, STEEL, sides=4)
    m.bar((0.034, 0.050, 0), (0.002, 0.080, 0), 0.0014, STEEL, sides=3)
    for s in (-1, 1): m.bar((0.010, 0.026, s * 0.018), (0.010, 0.048, s * 0.022), 0.0016, IRON, sides=3)


@work("fisher@6")
def stern_trawler(m):
    hull(m, 0.170, 0.046, 0.034, Paint("metal", (0.68, 0.20, 0.17)), sheer=0.45, stern=0.95)
    m.box(0.044, 0.024, 0.036, WHITE, 0.030, 0.030, 0)
    m.box(0.028, 0.013, 0.032, Paint("ribbon", (0.9, 1.0, 1.1)), 0.034, 0.054, 0, top=WHITE)
    m.bar((0.034, 0.066, 0), (0.034, 0.100, 0), 0.0014, STEEL, sides=3)
    for s in (-1, 1): m.bar((-0.070, 0.026, s * 0.018), (-0.070, 0.076, s * 0.014), 0.0024, Paint("steel", (0.90, 0.74, 0.24)), sides=4)
    m.box(0.005, 0.005, 0.034, Paint("steel", (0.90, 0.74, 0.24)), -0.070, 0.074, 0, bottom=True)
    m.box(0.020, 0.008, 0.024, Paint("foliage", (0.30, 0.62, 0.56)), -0.046, 0.028, 0)


@work("catch")
def weir(m):
    """Stakes and wattle in the shallows that lead fish into a trap"""
    for s in (-1, 1):
        m.bar((0.0, 0.004, 0.0), (0.090, 0.004, s * 0.062), 0.0052, WATTLE, sides=4)
        for i in range(7 if m.fine else 3):
            t = i / (6 if m.fine else 2)
            m.bar((0.090 * t, -0.02, s * 0.062 * t), (0.090 * t, 0.026, s * 0.062 * t), 0.0018, TIMBER, sides=3)
    m.lathe([(0.018, -0.01), (0.018, 0.020)], 9, WATTLE, -0.014)
    m.lathe([(0.0175, 0.020), (0.0175, -0.01)], 9, WATTLE.shade(0.7), -0.014)


@work("catch@3")
def buoys(m): works.buoys(m)


@work("catch@6")
def fish_farm(m):
    """Round cages of floats, a feeding barge"""
    for x, z in ((-0.066, -0.040), (0.0, -0.040), (-0.066, 0.030), (0.0, 0.030)):
        m.lathe([(0.030, -0.006), (0.031, 0.004), (0.027, 0.005), (0.027, -0.004)], 14, Paint("concrete", (0.26, 0.27, 0.28)), x, 0, z)
        if m.fine:
            m.lathe([(0.028, 0.015), (0.028, 0.017)], 14, STEEL, x, 0, z)
            m.lathe([(0.026, 0.002), (0, 0.002)], 12, Paint("pool", (0.50, 0.66, 0.62)), x, 0, z)
    m.box(0.036, 0.012, 0.026, IRON, 0.064, -0.004, 0)
    m.box(0.022, 0.016, 0.018, WHITE, 0.064, 0.008, 0, top=RED)


# --- oil ---

@work("oil")
def wooden_derrick(m):
    """After Drake: boarded engine house, timber derrick, walking beam, barrels"""
    x = -0.020
    for a in (-1, 1):
        for b in (-1, 1): m.bar((x + a * 0.036, -0.03, b * 0.036), (x + a * 0.010, 0.180, b * 0.010), 0.0032, WOOD, 0.0024, 4)
    for k in range(5 if m.fine else 2):
        y = 0.030 + k * (0.032 if m.fine else 0.075)
        w = 0.036 - 0.026 * y / 0.180
        for s in (-1, 1): m.box(2 * w, 0.004, 0.0026, WOOD.shade(0.9), x, y, s * w); m.box(0.0026, 0.004, 2 * w, WOOD.shade(0.9), x + s * w, y, 0)
    m.box(0.026, 0.005, 0.026, WOOD, x, 0.178, 0, bottom=True)
    shed(m, 0.084, 0.044, 0.034, Paint("planks", (0.66, 0.54, 0.42)), SHINGLE, 0.022, 0.076, 0.004, 0, 0.011)
    m.lathe([(0.0060, 0.03), (0.0050, 0.082), (0, 0.082)], 7, IRON, 0.104, 0, -0.004)
    m.bar((0.036, 0.0, 0), (0.036, 0.044, 0), 0.0036, WOOD, sides=4)
    m.bar((-0.018, 0.040, 0), (0.078, 0.050, 0), 0.0036, WOOD, sides=4)
    for i in range(9 if m.fine else 4): m.lathe([(0.0056, 0), (0.0072, 0.007), (0.0056, 0.015), (0, 0.015)], 7, WOOD.shade(0.8), -0.088 + (i % 3) * 0.016, 0, 0.044 + (i // 3) * 0.016)
    m.lathe([(0.026, FOOT), (0.026, 0.030), (0, 0.032)], 11, WOOD.shade(0.9), 0.040, 0, 0.066)
    m.lathe([(0.026, 0.002), (0, 0.003)], 10, Paint("metal", (0.10, 0.09, 0.10)), -0.030, 0, 0.066)


def pump_jack(m, x, z, turn, paint, tilt=0.12):
    with m.at(x, z, 0, turn):
        m.box(0.076, 0.004, 0.020, CONCRETE, 0, 0, 0, foot=-0.03)
        for s in (-1, 1): m.bar((-0.010, 0.0, s * 0.008), (0.002, 0.046, 0), 0.0022, paint, sides=4); m.bar((0.014, 0.0, s * 0.008), (0.002, 0.046, 0), 0.0022, paint, sides=4)
        m.box(0.013, 0.013, 0.012, IRON, -0.030, 0.006, 0)


def pump_beam(m, paint):
    """Turns around the top of its frame"""
    m.bar((-0.034, 0.002, 0), (0.032, 0.002, 0), 0.0032, paint, sides=4)
    m.box(0.007, 0.022, 0.007, paint.shade(0.9), 0.034, -0.010, 0, bottom=True)          # horse head
    m.bar((0.037, -0.006, 0), (0.037, -0.036, 0), 0.0008, IRON, sides=3)
    for s in (-1, 1): m.bar((-0.032, 0.0, s * 0.004), (-0.031, -0.028, s * 0.007), 0.0014, paint, sides=3)


@work("part-beam")
def part_beam(m): pump_beam(m, Paint("metal", (0.24, 0.40, 0.32)))


@work("part-beam-blue")
def part_beam_blue(m): pump_beam(m, Paint("metal", (0.16, 0.34, 0.60)))


@work("part-beam-red")
def part_beam_red(m): pump_beam(m, Paint("metal", (0.80, 0.26, 0.18)))


@work("oil@5")
def oil_field(m):
    """Steel derrick over the newest hole, nodding pumps over the others, tanks"""
    x, z = -0.050, -0.040
    st = STEEL.shade(0.72)
    for a in (-1, 1):
        for b in (-1, 1): m.bar((x + a * 0.032, -0.03, z + b * 0.032), (x + a * 0.007, 0.210, z + b * 0.007), 0.0024, st, 0.0018, 4)
    n = 6 if m.fine else 2
    for k in range(n):
        y0, y1 = 0.190 * k / n + 0.006, 0.190 * (k + 1) / n + 0.006
        w0, w1 = 0.032 - 0.025 * y0 / 0.21, 0.032 - 0.025 * y1 / 0.21
        for s in (-1, 1):
            m.bar((x - w0, y0, z + s * w0), (x + w1, y1, z + s * w1), 0.0012, st, sides=3)
            m.bar((x + s * w0, y0, z - w0), (x + s * w1, y1, z + w1), 0.0012, st, sides=3)
    m.box(0.022, 0.006, 0.022, st, x, 0.206, z, bottom=True)
    m.box(0.058, 0.012, 0.050, WOOD.shade(0.8), x, 0, z, foot=FOOT)
    pump_jack(m, 0.050, 0.040, 0.2, Paint("metal", (0.24, 0.40, 0.32)))
    pump_jack(m, -0.050, 0.074, 2.8, Paint("metal", (0.24, 0.40, 0.32)), -0.15)
    for i in range(3): m.lathe([(0.022, FOOT), (0.022, 0.030), (0, 0.035)], 12, Paint("steel", (0.78, 0.76, 0.72)), 0.060 + (i % 2) * 0.048, 0, -0.056 + (i // 2) * 0.046)


@work("oil@6")
def oil_pad(m):
    """Levelled pad: pump jacks in a row, wellheads, separators, white tanks behind a bund, a flare"""
    for i, x in enumerate((-0.088, 0.000, 0.088)): pump_jack(m, x, 0.040, 0.0, Paint("metal", ((0.16, 0.34, 0.60), (0.80, 0.26, 0.18), (0.16, 0.34, 0.60))[i]), (0.14, -0.16, 0.02)[i])
    for i in range(4): m.lathe([(0.021, 0), (0.021, 0.044), (0, 0.050)], 12, Paint("steel", (0.98, 0.98, 0.96)), -0.100 + i * 0.047, 0, -0.050)
    for a, b, c, d in ((-0.030, -0.080, 0.200, 0.005), (-0.030, -0.018, 0.200, 0.005)): m.box(c, 0.012, d, CONCRETE, a, 0.003, b)
    for z in (-0.060, -0.036): m.bar((0.088, 0.016, z), (0.124, 0.016, z), 0.0085, Paint("steel", (0.80, 0.86, 0.90)), sides=7)
    m.bar((0.126, 0, 0.000), (0.126, 0.130, 0.000), 0.0020, STEEL, sides=4)
    m.lathe([(0.0034, 0.130), (0.0060, 0.142), (0, 0.164)], 6, Paint("metal", (1.25, 0.72, 0.20)), 0.126)
    for x in (-0.110, -0.030, 0.050):
        m.bar((x, 0.003, 0.074), (x, 0.022, 0.074), 0.0022, RED, sides=4)
        m.bar((x - 0.007, 0.013, 0.074), (x + 0.007, 0.013, 0.074), 0.0016, RED, sides=3)


@work("rig")
def first_platform(m):
    """Small deck of timber and steel on many piles, a tender alongside, as off Louisiana in 1947"""
    for x in (-0.072, -0.024, 0.024, 0.072):
        for z in (-0.040, 0.0, 0.040): m.bar((x, -0.05, z), (x, 0.046, z), 0.0032, STEEL.shade(0.6), sides=4)
    m.box(0.170, 0.007, 0.104, WOOD.shade(0.8), 0, 0.046, 0, bottom=True)
    for a in (-1, 1):
        for b in (-1, 1): m.bar((-0.030 + a * 0.024, 0.053, b * 0.024), (-0.030 + a * 0.006, 0.200, b * 0.006), 0.0024, STEEL.shade(0.7), 0.0018, 4)
    for k in range(5 if m.fine else 2):
        y = 0.075 + k * (0.026 if m.fine else 0.060)
        w = 0.024 - 0.018 * (y - 0.053) / 0.147
        for s in (-1, 1): m.box(2 * w, 0.002, 0.002, STEEL.shade(0.7), -0.030, y, s * w); m.box(0.002, 0.002, 2 * w, STEEL.shade(0.7), -0.030 + s * w, y, 0)
    m.box(0.044, 0.022, 0.034, SHEET, 0.050, 0.053, -0.024, top=RUST)
    for i in range(4): m.bar((0.024, 0.056 + 0.0, 0.022 + i * 0.006), (0.076, 0.056, 0.022 + i * 0.006), 0.0024, RUST, sides=4)
    with m.at(0.0, 0.092): hull(m, 0.150, 0.040, 0.022, Paint("metal", (0.34, 0.36, 0.38)), sheer=0.2, stern=0.9); m.box(0.030, 0.018, 0.026, WHITE, -0.040, 0.020, 0)


@work("rig@6")
def jacket_platform(m): works.rig(m)


@work("rig@7")
def gravity_platform(m):
    """Deck as large as a village on concrete shafts"""
    for x in (-0.056, 0.056):
        for z in (-0.036, 0.036): m.lathe([(0.021, -0.06), (0.013, 0.040), (0.018, 0.080)], 10, CONCRETE, x, 0, z)
    m.box(0.190, 0.018, 0.130, Paint("steel", (0.92, 0.72, 0.24)), 0, 0.080, 0, bottom=True)
    m.box(0.060, 0.038, 0.100, Paint("corrugated", (0.80, 0.84, 0.86)), 0.010, 0.098, -0.006, top=FLAT)
    m.box(0.044, 0.056, 0.080, Paint("ribbon", (0.96, 0.96, 0.94)), -0.066, 0.098, 0, top=FLAT)
    m.lathe([(0.030, 0.158), (0.030, 0.161), (0, 0.161)], 10, Paint("concrete", (0.34, 0.50, 0.42)), -0.066)
    for a in (-1, 1):
        for b in (-1, 1): m.bar((0.062 + a * 0.018, 0.098, b * 0.018), (0.062 + a * 0.006, 0.230, b * 0.006), 0.0020, RED, sides=3)
    if m.fine:
        for k in range(5):
            y, w = 0.116 + k * 0.022, 0.018 - 0.012 * (0.018 + k * 0.022) / 0.132
            for s in (-1, 1): m.box(2 * w, 0.002, 0.002, RED, 0.062, y, s * w)
    m.bar((0.090, 0.100, 0.050), (0.166, 0.170, 0.070), 0.0022, STEEL, sides=4)
    m.lathe([(0.0034, 0.170), (0.0060, 0.182), (0, 0.204)], 6, Paint("metal", (1.25, 0.72, 0.20)), 0.166, 0, 0.070)
    m.bar((-0.030, 0.136, 0.052), (0.030, 0.190, 0.060), 0.0024, Paint("steel", (0.92, 0.72, 0.24)), sides=4)


# --- great people's works ---

@work("manufactory")
def kilns(m):
    """Potters and smiths: domed kilns with smoke holes, open workshops, stacks of wood"""
    for x, z, k in ((-0.060, -0.050, 1.0), (0.010, -0.070, 1.15), (0.080, -0.046, 0.9)):
        m.lathe([(0.032 * k, FOOT), (0.031 * k, 0.018 * k), (0.018 * k, 0.044 * k), (0.008 * k, 0.050 * k), (0.008 * k, 0.060 * k), (0, 0.058 * k)], 11, Paint("mudbrick", (0.86, 0.64, 0.48)), x, 0, z)
        opening(m, x, 0, 0.016 * k, z + 0.0318 * k, 0.007 * k, Paint("metal", (1.25, 0.56, 0.16)))
    for x, z in ((-0.080, 0.036), (0.070, 0.036)):
        for a in (-1, 1):
            for b in (-1, 1): m.bar((x + a * 0.030, -0.02, z + b * 0.020), (x + a * 0.030, 0.034, z + b * 0.020), 0.0024, TIMBER, sides=3)
        m.gable(0.070, 0.050, 0.034, 0.026, THATCH, WATTLE, 0.008, x, z)
        man(m, x, z + 0.004, (0.60, 0.40, 0.30))
    for i in range(3): jars(m, 5, -0.030, 0.020 + i * 0.016, 0.014)
    for i in range(6): log(m, (0.108 + 0.004 * (i % 2), 0.005 + 0.008 * (i // 3), 0.004 + 0.009 * (i % 3)), (0.150, 0.005 + 0.008 * (i // 3), 0.004 + 0.009 * (i % 3)), 0.0042)


@work("manufactory@2")
def guild_works(m):
    """Fulling and forging by water: workshops around a yard, wheels in a race"""
    s = Style("timbered_ground", "timbered_upper", "tiles", 1.0, 0.010, plain="plaster", wall_slot=0, roof_slot=0)
    s.roof = Paint("tiles", (0.76, 0.46, 0.36))
    m.box(0.290, 0.004, 0.190, Paint("cobbles", (0.92, 0.88, 0.80)), foot=FOOT)
    for x, z, w, d, f in ((-0.030, -0.066, 0.190, 0.060, 2), (-0.116, 0.024, 0.056, 0.110, 1)):
        with m.at(x, z): roof(m, s, w, d, block(m, s, w, d, f))
    m.box(0.022, 0.006, 0.200, FIELD, 0.112, 0, -0.004, foot=FOOT, top=POOL)
    for z in (-0.066, 0.000): 
        with m.at(0.112, z, 0, math.pi / 2):
            for zz in (-0.007, 0.007): wheel(m, 0, 0.030, zz, 0.034, 8, WOOD.shade(0.75))
    for x, z in ((-0.050, 0.012), (0.010, 0.030), (0.050, -0.010)): goods(m, x, z, 0.004)
    m.box(0.016, 0.110, 0.016, BRICK, 0.036, 0, -0.092, foot=FOOT)


@work("manufactory@4")
def mill(m): works.manufactory(m)


@work("manufactory@6")
def plant(m):
    """Clean halls, a loading dock with lorries, wind and sun for power"""
    m.box(0.320, 0.004, 0.220, ASPHALT, foot=FOOT)
    m.box(0.200, 0.056, 0.110, Paint("sheet", (0.92, 0.94, 0.95)), -0.030, 0, -0.040, foot=FOOT, top=FLAT)
    m.box(0.202, 0.010, 0.112, Paint("metal", (0.18, 0.42, 0.62)), -0.030, 0.040, -0.040)
    m.box(0.060, 0.076, 0.070, Paint("curtain", (0.9, 1.0, 1.1)), 0.106, 0, -0.050, foot=FOOT, top=FLAT)
    for i in range(10 if m.fine else 0): m.box(0.026, 0.003, 0.016, Paint("curtain", (0.30, 0.38, 0.66)), -0.110 + (i % 5) * 0.034, 0.057, -0.060 + (i // 5) * 0.036)
    for i in range(4):
        with m.at(-0.100 + i * 0.036, 0.046, 0.004, math.pi / 2):
            m.box(0.044, 0.018, 0.014, Paint("metal", ((0.94, 0.94, 0.92), (0.80, 0.30, 0.20))[i % 2]), -0.004, 0.005, 0)
            m.box(0.010, 0.013, 0.013, Paint("metal", (0.20, 0.36, 0.58)), -0.034, 0.004, 0)
    m.lathe([(0.0044, 0), (0.0024, 0.180), (0, 0.182)], 7, WHITE, 0.130, 0, 0.060)
    for i in range(3):
        a = i * 2 * math.pi / 3 + 0.4
        q = [(0.130, 0.180, 0.006 + 0.060), (0.130 + math.cos(a - 0.10) * 0.030, 0.180 + math.sin(a - 0.10) * 0.030, 0.066), (0.130 + math.cos(a) * 0.080, 0.180 + math.sin(a) * 0.080, 0.066), (0.130 + math.cos(a + 0.05) * 0.030, 0.180 + math.sin(a + 0.05) * 0.030, 0.066)]
        m.face(q, [(0, 0), (.02, 0), (.05, 1), (.02, 1)], WHITE, (0, 0, 1)); m.face(q[::-1], [(0, 0), (.02, 0), (.05, 1), (.02, 1)], WHITE.shade(0.8), (0, 0, -1))


@work("academy")
def first_school(m):
    """Teacher under a tree, tablets kept in a small house"""
    m.tree(0.0, -0.020, 0.150)
    for i in range(7):
        a = math.pi * (0.12 + 0.76 * i / 6)
        man(m, math.cos(a) * 0.060, -0.010 + math.sin(a) * 0.060, ((0.88, 0.82, 0.70), (0.66, 0.44, 0.34), (0.80, 0.68, 0.46))[i % 3], 0.026)
    man(m, 0.0, 0.014, (0.96, 0.94, 0.88), 0.038)
    m.box(0.070, 0.036, 0.044, MUD, -0.090, 0, -0.050, foot=FOOT, top=Paint("flat", (1.0, 0.90, 0.72)))
    opening(m, -0.090, -0.01, 0.028, -0.0272, 0.008, DARK, False)
    for i in range(3): m.box(0.044, 0.008, 0.012, FIELD, 0.090, 0, -0.030 + i * 0.024, foot=-0.02)


@work("academy@1")
def stoa(m): works.academy(m)


@work("EastAsia/academy@1")
def shuyuan(m):
    """Halls one behind the other, a pond, pines"""
    s = Style("asian_ground", "asian_upper", "glazed", 0.68, 0.014, "swept", wall_slot=0, roof_slot=0)
    s.roof = GREYTILE
    m.box(0.260, 0.005, 0.210, Paint("paving", (0.92, 0.90, 0.84)), foot=FOOT)
    for z, w, f in ((-0.076, 0.150, 2), (0.006, 0.110, 1)):
        with m.at(0, z, 0.005): swept(m, s, w, 0.050, block(m, s, w, 0.050, f), 0.030, 0.014)
    for x in (-0.106, 0.106):
        with m.at(x, -0.030, 0.005): swept(m, s, 0.034, 0.120, block(m, s, 0.034, 0.120, 1), 0.018, 0.010)
    m.lathe([(0.030, 0.007), (0, 0.007)], 12, POOL, 0, 0, 0.070)
    for x, z in ((-0.066, 0.070), (0.070, 0.066)): m.tree(x, z, 0.080, kind="pine")


@work("NearEast/academy@2", "Egypt/academy@2", "SubSaharan/academy@2")
def madrasa(m):
    """Cells around a court, a tall portal, tiled dome and minaret"""
    wall = Paint("brick", (1.0, 0.82, 0.60))
    w, d, t = 0.220, 0.180, 0.038
    for x, z, a, b in ((0, -d / 2 + t / 2, w, t), (-w / 2 + t / 2, t / 2, t, d - t), (w / 2 - t / 2, t / 2, t, d - t)): m.box(a, 0.056, b, wall, x, 0, z, foot=FOOT, top=Paint("flat", (1.0, 0.90, 0.72)))
    for s in (-1, 1): m.box(w / 2 - 0.034, 0.050, 0.020, wall, s * (w / 4 + 0.017), 0, d / 2 - 0.010, foot=FOOT, top=Paint("flat", (1.0, 0.90, 0.72)))
    m.arch(0.070, 0.092, 0.028, 0.034, 0.066, Paint("glazed", (0.32, 0.62, 0.70)), 0, 0, d / 2 - 0.010, foot=FOOT)
    m.dome(0.034, 0.040, 0.056, Paint("glazed", (0.24, 0.66, 0.70)), 12, 0, -d / 2 + t / 2, 5, 0.010)
    m.cover(m.ring(w - 2 * t, d - t - 0.02, 0, t / 2 - 0.01), 0.004, PAVING)
    m.box(0.034, 0.006, 0.026, PAVING, 0, 0.004, 0.006, top=POOL)
    for i in range(6 if m.fine else 0): opening(m, -0.060 + i * 0.024, 0, 0.038, -d / 2 + t + 0.0008, 0.008, DARK)
    m.lathe([(0.011, FOOT), (0.008, 0.130), (0.012, 0.132), (0.012, 0.138), (0.006, 0.139), (0.006, 0.152), (0, 0.166)], 9, wall, w / 2 - 0.012, 0, d / 2 - 0.012)


@work("academy@4")
def college(m):
    """University: long brick front with a portico and dome, lawns, an observatory"""
    red = Paint("brick_upper", (0.92, 0.62, 0.50))
    for x, w in ((-0.080, 0.090), (0.080, 0.090)):
        m.walls(m.ring(w, 0.056, x, -0.050), 0, 0.080, red, below=0.05)
        m.hip(w, 0.056, 0.080, 0.018, SLATE, 0.004, x, -0.050)
    m.box(0.080, 0.086, 0.070, WHITE, 0, 0, -0.046, foot=FOOT, top=FLAT)
    m.colonnade(-0.032, -0.002, 0.032, -0.002, 6, 0.004, 0.056, 0.0044, Paint("flutes", (1, 0.98, 0.94)), 7)
    m.gable(0.080, 0.030, 0.062, 0.016, SLATE, WHITE, 0.002, 0, -0.004) if False else m.box(0.080, 0.012, 0.018, WHITE, 0, 0.062, -0.006, bottom=True)
    m.lathe([(0.026, 0.086), (0.026, 0.104)], 12, WHITE, 0, 0, -0.046)
    m.dome(0.027, 0.028, 0.104, Paint("sheet", (0.46, 0.66, 0.58)), 12, 0, -0.046, 5, 0.010)
    for x in (-0.024, 0.024): m.box(0.007, 0.002, 0.090, PAVING, x * 0, 0.004, 0.050)
    with m.at(0.106, 0.056):
        m.lathe([(0.022, FOOT), (0.022, 0.034)], 11, WHITE)
        m.dome(0.022, 0.020, 0.034, Paint("sheet", (0.80, 0.84, 0.86)), 11, 0, 0, 4)
        m.bar((0.0, 0.044, 0.006), (0.016, 0.062, 0.022), 0.0036, IRON, sides=5)
    for x, z in ((-0.100, 0.050), (-0.060, 0.070), (0.050, 0.070)): m.tree(x, z, 0.066)


@work("academy@6")
def campus(m):
    """Glass laboratories, a ring for particles, a dish"""
    glass = Paint("curtain", (0.86, 0.96, 1.04))
    m.box(0.070, 0.120, 0.050, glass, -0.090, 0, -0.060, foot=FOOT, top=FLAT)
    m.box(0.120, 0.050, 0.050, Paint("ribbon", (0.96, 0.97, 0.98)), 0.010, 0, -0.066, foot=FOOT, top=FLAT)
    m.lathe([(0.052, 0.004), (0.052, 0.022), (0.034, 0.024), (0.034, 0.004)], 18, Paint("sheet", (0.90, 0.92, 0.94)), 0.040, 0, 0.040)
    m.lathe([(0.012, FOOT), (0.008, 0.040), (0, 0.040)], 8, CONCRETE, -0.086, 0, 0.044)
    with m.at(-0.086, 0.044, 0.044): 
        for a, b in (((0.004, 0.0), (0.034, 0.020)),): m.lathe([(0.004, 0.0), (0.022, 0.006), (0.036, 0.020)], 13, Paint("plaster", (1.05, 1.05, 1.05))); m.lathe([(0.035, 0.0205), (0.021, 0.0068), (0, 0.001)][::1], 13, Paint("plaster", (0.92, 0.94, 0.96)))
        m.bar((0, 0, 0), (0, 0.032, 0), 0.0012, STEEL, sides=3)
    for x, z in ((-0.020, 0.060), (-0.034, 0.020), (0.110, -0.030), (0.120, 0.070)): m.tree(x, z, 0.060)


@work("customs")
def toll_post(m):
    """Bar across the way, a shelter for the scribe, tribute in jars and bales"""
    m.box(0.090, 0.042, 0.050, MUD, -0.030, 0, -0.050, foot=FOOT, top=Paint("flat", (1.0, 0.90, 0.72)))
    opening(m, -0.030, -0.01, 0.030, -0.0242, 0.010, DARK, False)
    for s in (-1, 1): m.bar((0.040 + s * 0.030, -0.02, 0.014), (0.040 + s * 0.030, 0.036, 0.014), 0.0030, TIMBER, sides=4)
    m.bar((0.004, 0.026, 0.016), (0.080, 0.030, 0.016), 0.0026, WOOD, sides=4)
    jars(m, 5, -0.080, 0.006); jars(m, 5, -0.074, 0.024)
    for x in (0.040, 0.062): basket(m, x, -0.030); 
    man(m, -0.010, 0.004, (0.94, 0.90, 0.82)); man(m, 0.030, 0.034, (0.70, 0.40, 0.30))
    beast(m, 0.046, Paint("felt", (0.52, 0.46, 0.40)), "horse", 0.074, 0.048, 2.8)


@work("customs@2")
def counting_house(m): works.customs(m)


@work("customs@5")
def container_yard(m):
    """Boxes stacked by the hundred, a crane astride them, a scanning gate, offices"""
    m.box(0.320, 0.004, 0.200, ASPHALT, foot=FOOT)
    rng = np.random.default_rng(7)
    colours = ((0.76, 0.26, 0.20), (0.20, 0.36, 0.60), (0.30, 0.52, 0.36), (0.88, 0.60, 0.20), (0.80, 0.80, 0.78))
    for row in range(3):
        for i in range(5):
            for level in range(int(rng.integers(1, 4)) if m.fine else 2): m.box(0.034, 0.014, 0.013, Paint("corrugated", colours[rng.integers(0, 5)]), -0.120 + i * 0.037, 0.004 + level * 0.0145, -0.070 + row * 0.018)
    blue = Paint("steel", (0.90, 0.72, 0.20))
    for x in (-0.040, 0.0):
        for z in (-0.090, -0.012): m.bar((x, 0, z), (x, 0.090, z), 0.0030, blue, sides=4)
        m.box(0.005, 0.007, 0.090, blue, x, 0.088, -0.051, bottom=True)
    m.box(0.046, 0.006, 0.014, blue, -0.020, 0.094, -0.046, bottom=True)
    m.box(0.060, 0.070, 0.046, Paint("ribbon", (0.94, 0.95, 0.96)), 0.110, 0, -0.060, foot=FOOT, top=FLAT)
    for i in range(3):
        with m.at(-0.090 + i * 0.066, 0.050, 0.004, 0): m.box(0.040, 0.015, 0.013, Paint("corrugated", colours[i]), 0, 0.005, 0), m.box(0.010, 0.013, 0.012, WHITE, 0.028, 0.004, 0)
    m.box(0.050, 0.006, 0.050, WHITE, 0.110, 0.034, 0.050, bottom=True)
    for s in (-1, 1): m.box(0.004, 0.034, 0.004, STEEL, 0.110 + s * 0.020, 0, 0.050)
    m.flag(0.146, 0, -0.030, 0.120, 0.060)


@work("landmark")
def standing_stones(m):
    """Ring of rough stones around a carved one"""
    rng = np.random.default_rng(11)
    for i in range(11):
        a = i * 2 * math.pi / 11
        with m.at(math.cos(a) * 0.110, math.sin(a) * 0.092, 0, -a): m.box(0.012, rng.uniform(0.040, 0.064), 0.022, STANDING.shade(rng.uniform(0.85, 1.05)), foot=FOOT)
    m.lathe([(0.032, 0), (0.028, 0.008), (0, 0.008)], 9, STANDING)
    m.box(0.016, 0.100, 0.020, STANDING.shade(1.08), 0, 0.006, 0)


@work("Egypt/landmark", "SubSaharan/landmark")
def obelisks(m):
    from wonders import tapered
    m.box(0.180, 0.006, 0.130, Paint("paving", (1.0, 0.90, 0.72)), foot=FOOT)
    for x, h in ((-0.050, 0.150), (0.050, 0.150)):
        m.box(0.034, 0.014, 0.034, SAND, x, 0.006, -0.010)
        tapered(m, 0.020, 0.020, 0.013, 0.013, 0.020, h, Paint("ashlar", (0.94, 0.66, 0.50)), x, -0.010)
        tapered(m, 0.013, 0.013, 0.0005, 0.0005, h, h + 0.014, Paint("metal", (1.10, 0.84, 0.36)), x, -0.010)
    for x in (-0.076, -0.026, 0.026, 0.076): m.box(0.030, 0.012, 0.012, SAND.shade(0.95), x, 0.006, 0.044, turn=math.pi / 2), m.lathe([(0.007, 0.012), (0.006, 0.024), (0, 0.028)], 6, SAND, x, 0, 0.056)


@work("EastAsia/landmark")
def pagoda_garden(m):
    m.box(0.170, 0.006, 0.140, Paint("paving", (0.92, 0.90, 0.84)), foot=FOOT)
    s = Style("asian_ground", "asian_upper", "glazed", 0.7, 0.010, "swept", wall_slot=0, roof_slot=0)
    y, w = 0.006, 0.058
    for i in range(5):
        s.roof = JADE if i % 2 else GREYTILE
        m.walls(m.ring(w, w), y, y + 0.024, Paint("asian_upper", (0.84, 0.44, 0.34)))
        swept(m, s, w, w, y + 0.024, 0.014, 0.011, gablets=False)
        y += 0.033
        w -= 0.007
    m.bar((0, y, 0), (0, y + 0.026, 0), 0.0018, Paint("metal", (1.0, 0.78, 0.30)), 0.0008, 4)
    for x, z in ((-0.062, 0.040), (0.064, 0.030), (-0.056, -0.044)): m.tree(x, z, 0.064, kind="pine")


@work("landmark@1")
def column(m): works.landmark(m)


@work("landmark@6")
def sculpture(m):
    """Steel arch over a pool, planted square"""
    m.lathe([(0.130, FOOT), (0.130, 0.006), (0, 0.006)], 22, Paint("concrete", (0.98, 0.97, 0.94)))
    m.lathe([(0.070, 0.0068), (0, 0.0068)], 18, POOL)
    n = 14 if m.fine else 7
    for i in range(n):
        a, b = math.pi * i / n, math.pi * (i + 1) / n
        def p(t): return (math.cos(t) * 0.086, 0.004 + math.sin(t) * 0.150, 0.012 * math.cos(t))
        m.bar(p(a), p(b), 0.0085 - 0.0045 * math.sin(a), Paint("steel", (1.0, 1.02, 1.05)), 0.0085 - 0.0045 * math.sin(b), 5)
    for i in range(8): m.crown(math.cos(i * math.pi / 4 + 0.4) * 0.108, 0.004, math.sin(i * math.pi / 4 + 0.4) * 0.108, 0.013, 0.020)


@work("tower")
def wind_turbine(m):
    """For the polders of our time"""
    m.lathe([(0.0056, FOOT), (0.0030, 0.200), (0, 0.202)], 8, WHITE)
    m.box(0.010, 0.007, 0.018, WHITE, 0, 0.197, 0.002)


@work("part-rotor")
def part_rotor(m):
    for i in range(3):
        a = i * 2 * math.pi / 3 + 0.5
        q = [(0, 0, 0.0), (math.cos(a - 0.10) * 0.034, math.sin(a - 0.10) * 0.034, 0.0), (math.cos(a) * 0.098, math.sin(a) * 0.098, 0.0), (math.cos(a + 0.05) * 0.034, math.sin(a + 0.05) * 0.034, 0.0)]
        m.face(q, [(0, 0), (.02, 0), (.05, 1), (.02, 1)], WHITE, (0, 0, 1)); m.face(q[::-1], [(0, 0), (.02, 0), (.05, 1), (.02, 1)], WHITE.shade(0.8), (0, 0, -1))


@work("station")
def pumping_station(m):
    """Steam pumping house of a polder"""
    red = Paint("gothic", (0.86, 0.58, 0.46))
    m.walls(m.ring(0.090, 0.056), 0, 0.060, red, below=0.05)
    m.gable(0.090, 0.056, 0.060, 0.026, SLATE, BRICK, 0.004)
    chimney(m, 0.064, -0.012, 0.130, 0.0075)
    m.box(0.070, 0.006, 0.030, BRICK, 0, 0, 0.044, foot=FOOT, top=POOL)


@work("citadel")
def great_hill_fort(m): hill_fort(m)


@work("citadel@2")
def citadel(m): works.citadel(m)
