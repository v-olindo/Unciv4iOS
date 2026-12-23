"""What people build on the land: farms, mines, forts, wells. In the size they have on the map; Works.kt puts them together on a tile."""
import functools
import math
import numpy as np
import cultures
import modern
import roman
from cultures import BRICK, COPPER, FIELD, GREY, SAND, SLATE, THATCH, WHITE, fale, ger, palisade, round_tower, spire, watchtower
from houses import DARK, TIMBER
from mesh import Model, Paint, FOOT, WALL, ROOF, NATION1, NATION2
from modern import CONCRETE, FLAT, RUST, SHEET, chimney
from roman import BRONZE, FLUTED, GOLD, MARBLE, PAVING, TERRACOTTA, figure, goods, stall
from wonders import LAWN, POOL, STEEL, opening, person, tapered

MODELS = {}
WOOD = Paint("planks", (0.78, 0.60, 0.43))
OLD_WOOD = Paint("planks", (0.66, 0.60, 0.54))
ROCK = Paint("rock", (1.0, 0.97, 0.90))
HAY = Paint("thatch", (1.02, 0.86, 0.50))
HIDE = Paint("felt", (0.88, 0.70, 0.50))


def work(*names):
    def register(make):
        for name in names: MODELS["works/" + name] = make
        return make
    return register


def log(m, a, b, r, end=True):
    m.bar(a, b, r, Paint("planks", (0.58, 0.42, 0.30)), r * 0.94, 7 if m.fine else 4)


def crag(m, x, z, r, h, paint=ROCK, seed=0, sides=9):
    rng = np.random.default_rng(seed)
    ks = [(1.0, 0), (0.90, 0.30), (0.70, 0.62), (0.40, 0.88), (0, 1.0)]
    if m.far: ks = [ks[0], ks[2], ks[4]]
    start = len(m.pos)
    m.lathe([(r * a, h * b) for a, b in ks], sides, paint, x, 0, z, turn=rng.uniform(0, 6))
    # Knock it about: the same way for points that coincide
    moved = {}
    for i in range(start, len(m.pos)):
        p = m.pos[i]
        key = (round(p[0], 5), round(p[1], 5), round(p[2], 5))
        if key not in moved: moved[key] = tuple(c + rng.uniform(-0.13, 0.13) * r for c in p)
        m.pos[i] = moved[key]
    # New normals from the new shape
    acc = {}
    for t in m.tri:
        if t[0] < start: continue
        a, b, c = (np.array(m.pos[k]) for k in t)
        n = np.cross(b - a, c - a)
        for k in t: acc[k] = acc.get(k, 0) + n
    sums = {}
    for k, n in acc.items():
        key = tuple(round(c, 5) for c in m.pos[k])
        sums[key] = sums.get(key, 0) + n
    for k in acc:
        n = sums[tuple(round(c, 5) for c in m.pos[k])] * 0.5 + acc[k]
        le = np.linalg.norm(n)
        if le > 1e-12: m.nor[k] = tuple(n / le)


def heap(m, x, z, r, h, paint): m.lathe([(r, -0.03), (r * 0.80, h * 0.30), (r * 0.32, h * 0.84), (0, h)], 10, paint, x, 0, z)


# --- farms ---

@work("hedge")
def hedge(m):
    """0.2 long"""
    green = Paint("foliage", (0.52, 0.66, 0.44))
    n = 5 if m.fine else 2
    rng = np.random.default_rng(3)
    for i in range(n): m.crown((i + 0.5) / n * 0.2 - 0.1, -0.012, rng.uniform(-0.004, 0.004), 0.1 / n * 1.35, 0.046 + rng.uniform(-0.008, 0.010), green.shade(rng.uniform(0.88, 1.1)), 6)


@work("fence")
def fence(m):
    """0.2 long, two rails"""
    for y in (0.018, 0.036): m.box(0.2, 0.005, 0.004, WOOD.shade(1.1), 0, y, 0, bottom=True)
    if m.fine:
        for x in (-0.098, -0.033, 0.033, 0.098): m.box(0.008, 0.046, 0.008, WOOD.shade(0.85), x, 0, 0, foot=FOOT)


@work("drystone")
def drystone(m): m.box(0.2, 0.028, 0.014, FIELD, foot=FOOT)


@work("barn")
def barn(m):
    w, d, h = 0.100, 0.150, 0.056
    red = Paint("planks", (0.80, 0.50, 0.38))
    m.box(w, h, d, WOOD, foot=FOOT)
    m.gable(d, w, h, 0.052, THATCH, WOOD, 0.012, turn=math.pi / 2, thick=0.007)
    m.sheet((-0.022, 0, d / 2 + 0.001), (0.022, 0, d / 2 + 0.001), (0.022, 0.044, d / 2 + 0.001), (-0.022, 0.044, d / 2 + 0.001), DARK, fit=True)
    if m.fine:
        for s in (-1, 1): m.box(0.022, 0.044, 0.003, WOOD.shade(0.8), s * 0.034, 0, d / 2 + 0.004)
        for i in range(3): m.lathe([(0.010, 0), (0.010, 0.012), (0, 0.012)], 8, HAY, 0.066, 0, 0.02 + i * 0.022)


@work("barn@4")
def red_barn(m):
    w, d, h = 0.100, 0.150, 0.056
    red = Paint("planks", (0.94, 0.38, 0.30))
    m.box(w, h, d, red, foot=FOOT)
    # Gambrel roof
    roof = Paint("sheet", (0.72, 0.76, 0.80))
    for s in (1, -1):
        with m.at(0, 0, 0, math.pi / 2 * s):
            m.slope((-d / 2 - 0.006, h - 0.006, w / 2 + 0.006), (d / 2 + 0.006, h - 0.006, w / 2 + 0.006), (d / 2 + 0.006, h + 0.032, w / 2 - 0.018), (-d / 2 - 0.006, h + 0.032, w / 2 - 0.018), roof, 0.004)
            m.slope((-d / 2 - 0.006, h + 0.032, w / 2 - 0.018), (d / 2 + 0.006, h + 0.032, w / 2 - 0.018), (d / 2 + 0.006, h + 0.050, 0), (-d / 2 - 0.006, h + 0.050, 0), roof, 0)
    for s in (1, -1):
        with m.at(0, 0, 0, 0 if s > 0 else math.pi):
            m.face([(-w / 2, h, d / 2), (w / 2, h, d / 2), (w / 2 - 0.018, h + 0.032, d / 2), (0, h + 0.050, d / 2), (-w / 2 + 0.018, h + 0.032, d / 2)], [(0, 0), (.12, 0), (.1, .6), (.06, 1), (.02, .6)], red)
    m.sheet((-0.020, 0, d / 2 + 0.001), (0.020, 0, d / 2 + 0.001), (0.020, 0.040, d / 2 + 0.001), (-0.020, 0.040, d / 2 + 0.001), WHITE, fit=True)
    m.sheet((-0.017, 0, d / 2 + 0.002), (0.017, 0, d / 2 + 0.002), (0.017, 0.037, d / 2 + 0.002), (-0.017, 0.037, d / 2 + 0.002), red.shade(0.75), fit=True)
    for z in (0.02, -0.04):
        m.lathe([(0.021, FOOT), (0.021, 0.105)], 12, Paint("corrugated", (0.90, 0.92, 0.94)), 0.080, 0, z)
        m.dome(0.0215, 0.018, 0.105, Paint("sheet", (0.92, 0.94, 0.96)), 12, 0.080, z, 3)


@work("ricks")
def ricks(m):
    for x, z, k in ((-0.030, 0, 1.0), (0.022, 0.014, 0.85), (0.014, -0.034, 0.75)):
        m.lathe([(0.018 * k, -0.02), (0.023 * k, 0.022 * k), (0.017 * k, 0.040 * k), (0, 0.056 * k)], 9, HAY, x, 0, z)


@work("scarecrow")
def scarecrow(m):
    m.bar((0, -0.02, 0), (0, 0.056, 0), 0.0024, TIMBER, sides=4)
    m.bar((-0.020, 0.040, 0), (0.020, 0.040, 0), 0.0050, Paint("cloth", (0.60, 0.34, 0.26)), sides=5)
    m.lathe([(0.006, 0.050), (0.007, 0.058), (0, 0.064)], 6, HAY)
    m.lathe([(0.012, 0.060), (0.005, 0.063), (0, 0.072)], 7, HAY.shade(0.8))


@work("well")
def well(m):
    m.lathe([(0.018, FOOT), (0.018, 0.018), (0.013, 0.018), (0.013, 0.004), (0, 0.005)], 10, FIELD, smooth=False)
    for s in (-1, 1): m.bar((s * 0.015, 0.016, 0), (s * 0.015, 0.046, 0), 0.0024, TIMBER, sides=4)
    m.gable(0.040, 0.030, 0.044, 0.014, THATCH, WOOD, 0.004)


@work("windmill")
def windmill(m, sails=True):
    m.lathe([(0.042, FOOT), (0.040, 0.010), (0.029, 0.110)], 12, WHITE)
    m.lathe([(0.033, 0.108), (0.022, 0.130), (0, 0.142)], 12, SLATE.on("shingles").shade(0.9))
    z = 0.036
    m.bar((0, 0.118, 0.010), (0, 0.120, z + 0.004), 0.0046, TIMBER, sides=6)
    if sails: windmill_sails(m, 0.119, z)
    opening(m, 0, 0, 0.030, 0.0405, 0.009, DARK, False)


@work("windmill-body")
def windmill_body(m): windmill(m, False)


@work("part-sails")
def part_sails(m): windmill_sails(m, 0, 0)


def windmill_sails(m, y, z):
    cloth = Paint("cloth", (0.98, 0.95, 0.86))
    for i in range(4):
        a = i * math.pi / 2 + 0.5
        dx, dy = math.cos(a), math.sin(a)
        m.bar((0, y, z), (dx * 0.096, y + dy * 0.096, z), 0.0024, TIMBER, 0.0014, 4)
        q = [(dx * 0.018, y + dy * 0.018, z + 0.001), (dx * 0.094, y + dy * 0.094, z + 0.001), (dx * 0.094 - dy * 0.022, y + dy * 0.094 + dx * 0.022, z + 0.001), (dx * 0.018 - dy * 0.022, y + dy * 0.018 + dx * 0.022, z + 0.001)]
        m.face(q, [(0, 0), (.1, 0), (.1, 1), (0, 1)], cloth)
        m.face(q[::-1], [(0, 1), (.1, 1), (.1, 0), (0, 0)], cloth.shade(0.8))


# --- plantations: rows 0.5 long, tinted by the caller ---

@work("vines")
def vines(m):
    n = 11 if m.fine else 4
    leaf, grape = Paint("foliage", (0.62, 0.80, 0.42)), Paint("foliage", (1, 1, 1), ROOF)
    for i in range(n):
        x = (i + 0.5) / n * 0.5 - 0.25
        m.crown(x, 0.014, 0, 0.026 if m.fine else 0.064, 0.036, leaf.shade(0.9 + 0.2 * (i % 2)), 6)
        if m.fine:
            m.bar((x, -0.02, 0), (x, 0.040, 0), 0.0018, TIMBER, sides=3)
            for s in (-1, 1): m.lathe([(0.001, 0.014), (0.0062, 0.022), (0, 0.027)], 5, grape, x + s * 0.010, 0, 0.018)
    if m.fine: m.bar((-0.25, 0.036, 0), (0.25, 0.036, 0), 0.0010, TIMBER, sides=3)


@work("bushes")
def bushes(m):
    """Low shrubs with blossoms or bolls in the colour of the crop"""
    n = 9 if m.fine else 4
    rng = np.random.default_rng(6)
    for i in range(n):
        x = (i + 0.5) / n * 0.5 - 0.25
        m.crown(x, -0.008, 0, 0.026, 0.046, Paint("foliage", (0.60, 0.78, 0.46)), 6)
        if m.fine:
            for k in range(5):
                a, y = rng.uniform(-1.4, 1.4), rng.uniform(0.014, 0.036)
                r = 0.025 * math.sin(math.pi * min(1, (y + 0.02) / 0.066))
                m.lathe([(0.0060, y), (0.0068, y + 0.006), (0, y + 0.011)], 4, Paint("plaster", (1, 1, 1), ROOF), x + math.sin(a) * r, 0, math.cos(a) * r)
        else: m.lathe([(0.014, 0.026), (0, 0.042)], 5, Paint("plaster", (1, 1, 1), ROOF), x, 0, 0.004)


@work("canes")
def canes(m):
    rng = np.random.default_rng(8)
    n = 26 if m.fine else 7
    for i in range(n):
        x, z = (i + 0.5) / n * 0.5 - 0.25, rng.uniform(-0.012, 0.012)
        h = rng.uniform(0.060, 0.082)
        w = 0.010 if m.fine else 0.030
        lean = rng.uniform(-0.012, 0.012)
        for turn in (0.6, 2.2):
            c, s = math.cos(turn) * w, math.sin(turn) * w
            q = [(x - c, -0.02, z + s), (x + c, -0.02, z - s), (x + c * 1.6 + lean, h, z - s * 1.6), (x - c * 1.6 + lean, h, z + s * 1.6)]
            p = Paint("foliage", (0.94, 1.02, 0.52)).shade(rng.uniform(0.85, 1.1))
            m.face(q, [(0, 0), (.03, 0), (.04, 1), (0, 1)], p, (0.2, 0.6, 0.75))
            m.face(q[::-1], [(0, 1), (.04, 1), (.03, 0), (0, 0)], p.shade(0.85), (0.2, 0.6, 0.75))


@work("orchard")
def orchard(m):
    """Three trees in a row with fruit in the colour of the crop"""
    rng = np.random.default_rng(12)
    for i in range(3):
        x = (i - 1) * 0.165
        m.bar((x, -0.02, 0), (x, 0.040, 0), 0.0058, Paint("planks", (0.46, 0.35, 0.26)), 0.0044, 4)
        m.crown(x, 0.028, 0, 0.052, 0.078, Paint("foliage", (0.56, 0.74, 0.42)), 8)
        for k in range(9 if m.fine else 2):
            a, y = rng.uniform(-1.7, 1.7), rng.uniform(0.045, 0.088)
            r = 0.053 * math.sqrt(max(0.05, 1 - ((y - 0.064) / 0.044) ** 2))
            m.lathe([(0.004, y - 0.004), (0.0068, y + 0.002), (0, y + 0.009)], 5, Paint("plaster", (1, 1, 1), ROOF), x + math.sin(a) * r, 0, math.cos(a) * r)


# --- mines and quarries ---

@work("mine")
def mine(m):
    """Portal into a crag, headframe over a shaft, track, spoil"""
    for i, (x, z, r, h) in enumerate(((0.000, -0.150, 0.130, 0.190), (-0.120, -0.130, 0.090, 0.120), (0.115, -0.140, 0.095, 0.135), (0.050, -0.100, 0.075, 0.105), (-0.055, -0.095, 0.070, 0.100))): crag(m, x, z, r, h, ROCK.shade(0.92 + 0.04 * (i % 3)), i + 1)
    # Portal
    z = -0.020
    m.box(0.074, 0.070, 0.060, ROCK, 0, 0, z - 0.034, foot=FOOT)
    opening(m, 0, -0.01, 0.052, z - 0.0030, 0.022, Paint("planks", (0.06, 0.05, 0.05)), False)
    for s in (-1, 1): m.box(0.010, 0.056, 0.012, WOOD, s * 0.026, 0, z, foot=FOOT)
    m.box(0.074, 0.011, 0.014, WOOD.shade(1.1), 0, 0.054, z, bottom=True)
    # Track with a loaded cart
    for s in (-1, 1): m.box(0.0036, 0.004, 0.200, STEEL.shade(0.7), s * 0.011, 0.002, z + 0.100)
    if m.fine:
        for i in range(10): m.box(0.034, 0.003, 0.007, WOOD.shade(0.7), 0, 0, z + 0.012 + i * 0.020)
    cart(m, 0, z + 0.120)
    # Headframe
    x, zz = -0.165, 0.040
    for a in (-1, 1):
        for b in (-1, 1): m.bar((x + a * 0.034, -0.03, zz + b * 0.030), (x + a * 0.012, 0.165, zz + b * 0.010), 0.0050, WOOD, 0.0040, 4)
    m.bar((x + 0.095, -0.03, zz), (x + 0.014, 0.150, zz), 0.0050, WOOD, 0.0040, 4)
    if m.fine:
        for y in (0.045, 0.095): m.box(0.052 - y * 0.16, 0.005, 0.048 - y * 0.16, WOOD.shade(0.9), x, y, zz, bottom=True)
    wheel(m, x, 0.168, zz + 0.0, 0.026)
    m.box(0.044, 0.020, 0.040, WOOD.shade(0.8), x, 0, zz, foot=FOOT, top=DARK)
    # Shed and heaps
    with m.at(0.170, 0.030, 0, -0.4):
        m.box(0.078, 0.042, 0.060, WOOD, foot=FOOT)
        m.gable(0.078, 0.060, 0.042, 0.026, Paint("shingles", (0.66, 0.58, 0.50)), WOOD, 0.008)
        opening(m, 0, 0, 0.030, 0.0308, 0.009, DARK, False)
    spoil = Paint("dirt", (0.78, 0.74, 0.70))
    heap(m, 0.090, 0.120, 0.052, 0.044, spoil)
    heap(m, 0.150, 0.135, 0.040, 0.032, spoil.shade(0.88))
    heap(m, -0.080, 0.130, 0.040, 0.030, Paint("rock", (1, 1, 1), ROOF))       # the ore


def cart(m, x, z):
    m.box(0.032, 0.022, 0.044, OLD_WOOD, x, 0.010, z, bottom=True)
    m.lathe([(0.016, 0.030), (0.010, 0.040), (0, 0.043)], 7, Paint("rock", (1, 1, 1), ROOF), x, 0, z)
    if m.fine:
        for s in (-1, 1):
            for q in (-0.013, 0.013):
                with m.at(x + s * 0.0165, z + q, 0.008, s * math.pi / 2): m.face([(math.sin(-k * math.pi / 4) * 0.008, math.cos(k * math.pi / 4) * 0.008, 0.001) for k in range(8)], [(0.01, .5)] * 8, STEEL.shade(0.45))


def wheel(m, x, y, z, r, spokes=6, paint=None):
    paint = paint or STEEL.shade(0.5)
    n = 12 if m.fine else 6
    for i in range(n):
        a, b = i * 2 * math.pi / n, (i + 1) * 2 * math.pi / n
        m.bar((x + math.cos(a) * r, y + math.sin(a) * r, z), (x + math.cos(b) * r, y + math.sin(b) * r, z), 0.0024, paint, sides=4)
    for i in range(spokes // 2 if m.fine else 0):
        a = i * 2 * math.pi / spokes
        m.bar((x - math.cos(a) * r, y - math.sin(a) * r, z), (x + math.cos(a) * r, y + math.sin(a) * r, z), 0.0013, paint, sides=3)


@work("mine@4")
def colliery(m):
    """Steel headframe, brick engine house with a stack, conveyor to a bunker"""
    for i, (x, z, r, h) in enumerate(((-0.020, -0.165, 0.115, 0.135), (0.110, -0.170, 0.095, 0.105), (-0.140, -0.160, 0.085, 0.095))): crag(m, x, z, r, h, ROCK.shade(0.92), i + 7)
    x, z = -0.060, -0.020
    red = Paint("steel", (0.86, 0.40, 0.30))
    for a in (-1, 1):
        for b in (-1, 1): m.bar((x + a * 0.030, -0.03, z + b * 0.026), (x + a * 0.018, 0.215, z + b * 0.016), 0.0042, red, 0.0036, 4)
        m.bar((x + 0.120, -0.03, z + a * 0.026), (x + 0.018, 0.205, z + a * 0.016), 0.0046, red, 0.0036, 4)
    if m.fine:
        for k in range(4):
            y0, y1 = 0.02 + k * 0.045, 0.065 + k * 0.045
            for b in (-1, 1):
                m.bar((x - 0.028, y0, z + b * 0.024), (x + 0.026, y1, z + b * 0.022), 0.0018, red, sides=3)
                m.bar((x + 0.028, y0, z + b * 0.024), (x - 0.026, y1, z + b * 0.022), 0.0018, red, sides=3)
    m.box(0.050, 0.006, 0.044, red, x, 0.212, z, bottom=True)
    for s in (-1, 1): wheel(m, x + 0.004, 0.236, z + s * 0.010, 0.024)
    m.box(0.060, 0.036, 0.056, BRICK, x, 0, z, foot=FOOT)
    with m.at(0.105, -0.020):
        m.walls(m.ring(0.086, 0.062), 0, 0.050, Paint("brick_ground", (0.92, 0.58, 0.48)), below=0.05)
        m.gable(0.086, 0.062, 0.050, 0.020, SLATE, BRICK, 0.004)
    chimney(m, 0.168, -0.050, 0.170, 0.0085)
    # Conveyor and bunker
    m.box(0.050, 0.060, 0.044, SHEET, -0.150, 0.014, 0.075)
    for a in (-1, 1):
        for b in (-1, 1): m.box(0.006, 0.020, 0.006, STEEL, -0.150 + a * 0.020, 0, 0.075 + b * 0.016, foot=FOOT)
    m.bar((x - 0.022, 0.050, z + 0.026), (-0.140, 0.082, 0.062), 0.0085, RUST, sides=4)
    ore = Paint("rock", (1, 1, 1), ROOF)
    heap(m, 0.030, 0.105, 0.058, 0.050, Paint("rock", (0.52, 0.50, 0.50)))
    heap(m, 0.110, 0.110, 0.044, 0.036, ore)
    for i in range(3 if m.fine else 1): cart(m, -0.080 + i * 0.050, 0.155)


@work("quarry")
def quarry(m):
    """Benches cut into the rock, blocks, a crane"""
    stone = Paint("ashlar", (1, 1, 1), WALL, scale=1.7)
    raw = Paint("rock", (1, 1, 1), WALL)
    for i, (w, d, h, z) in enumerate(((0.440, 0.300, 0.026, -0.030), (0.400, 0.220, 0.058, -0.075), (0.350, 0.140, 0.092, -0.115), (0.280, 0.070, 0.122, -0.150))):
        y = 0 if i == 0 else (0.026, 0.058, 0.092)[i - 1]
        m.box(w, h - y, d, stone.shade(0.90 + 0.04 * i), 0.01 * (i % 2), y, z, foot=FOOT if i == 0 else 0, top=Paint("rock", (1.1, 1.1, 1.08), WALL))
    crag(m, -0.170, -0.140, 0.070, 0.120, raw.shade(0.92), 3)
    crag(m, 0.175, -0.150, 0.075, 0.135, raw.shade(0.92), 4)
    rng = np.random.default_rng(2)
    for i in range(13 if m.fine else 7):   # cut blocks waiting
        level = i % 4
        x, z = rng.uniform(-0.17, 0.17), (0.090, 0.022, -0.052, 0.160)[level]
        y = (0.026, 0.058, 0.092, 0.0)[level]
        a = rng.uniform(0.020, 0.034)
        m.box(a, a * 0.66, a * 0.72, stone.shade(1.06), x, y, z, turn=rng.uniform(-0.4, 0.4))
    # Timber crane with a treadwheel
    x, z = 0.085, 0.110
    m.bar((x, -0.02, z), (x, 0.130, z), 0.0050, WOOD, 0.0040, 5)
    m.bar((x, 0.040, z), (x - 0.090, 0.150, z + 0.004), 0.0042, WOOD, 0.0030, 5)
    m.bar((x, 0.128, z), (x - 0.090, 0.150, z + 0.004), 0.0010, DARK, sides=3)
    m.bar((x - 0.090, 0.150, z + 0.004), (x - 0.090, 0.070, z + 0.004), 0.0010, DARK, sides=3)
    m.box(0.024, 0.016, 0.018, stone.shade(1.1), x - 0.090, 0.054, z + 0.004, bottom=True)
    wheel(m, x + 0.012, 0.034, z + 0.012, 0.030, paint=WOOD)
    with m.at(-0.160, 0.130, 0, 0.3):
        m.box(0.064, 0.034, 0.048, WOOD, foot=FOOT)
        m.gable(0.064, 0.048, 0.034, 0.024, THATCH, WOOD, 0.007, thick=0.005)
        opening(m, 0, 0, 0.026, 0.0248, 0.008, DARK, False)


# --- woods and hunting ---

@work("tent")
def tent(m):
    w, d, h = 0.090, 0.110, 0.074
    for s in (1, -1):
        m.slope((-d / 2 * s, -0.01, w / 2 * s), (d / 2 * s, -0.01, w / 2 * s), (d / 2 * s, h, 0), (-d / 2 * s, h, 0), HIDE, 0)
    for s in (1, -1): m.face([(s * d / 2 * 0.97, 0, s * w / 2), (s * d / 2 * 0.97, 0, -s * w / 2), (s * d / 2 * 0.97, h, 0)], [(0, 0), (.1, 0), (.05, 1)], HIDE.shade(0.55))
    for s in (-1, 1):
        for t in (-1, 1): m.bar((s * d / 2, -0.01, t * w * 0.52), (s * d / 2, h * 1.14, -t * w * 0.08), 0.0022, TIMBER, sides=3)


@work("tipi")
def tipi(m):
    m.lathe([(0.056, -0.01), (0.032, 0.056), (0.010, 0.108)], 11, HIDE, repeat=1)
    for i in range(6 if m.fine else 3):
        a = i * math.pi / 3
        m.bar((math.sin(a) * 0.012, 0.100, math.cos(a) * 0.012), (-math.sin(a) * 0.012, 0.140, -math.cos(a) * 0.012), 0.0016, TIMBER, sides=3)
    m.sheet((-0.012, 0, 0.056), (0.012, 0, 0.056), (0.003, 0.050, 0.037), (-0.003, 0.050, 0.037), DARK, fit=True)


@work("racks")
def racks(m):
    """Skins stretched to dry, a fire"""
    for x, turn in ((-0.050, 0.3), (0.050, -0.3)):
        with m.at(x, -0.02, 0, turn):
            for s in (-1, 1): m.bar((s * 0.026, -0.02, 0), (s * 0.026, 0.066, 0), 0.0024, TIMBER, sides=4)
            for y in (0.010, 0.062): m.bar((-0.030, y, 0), (0.030, y, 0), 0.0020, TIMBER, sides=4)
            q = [(-0.018, 0.012, 0.001), (0.018, 0.012, 0.001), (0.022, 0.054, 0.001), (0.0, 0.060, 0.001), (-0.022, 0.054, 0.001)]
            m.face(q, [(0.01 * i, 0.3 + 0.1 * i) for i in range(5)], HIDE.shade(1.1))
            m.face(q[::-1], [(0.01 * i, 0.3 + 0.1 * i) for i in range(5)], HIDE.shade(0.8))
    fire(m, 0.0, 0.050)


def fire(m, x, z, k=1.0):
    for i in range(7 if m.fine else 0): m.lathe([(0.0055 * k, -0.01), (0.005 * k, 0.005 * k), (0, 0.007 * k)], 5, FIELD, x + math.sin(i * 0.9) * 0.017 * k, 0, z + math.cos(i * 0.9) * 0.017 * k)
    for i in range(3): m.bar((x + math.sin(i * 2.1) * 0.012 * k, 0, z + math.cos(i * 2.1) * 0.012 * k), (x, 0.012 * k, z), 0.0024 * k, TIMBER.shade(0.6), sides=4)
    m.lathe([(0.007 * k, 0.003), (0.008 * k, 0.012 * k), (0, 0.034 * k)], 6, Paint("metal", (1.25, 0.66, 0.18)), x, 0, z)


@work("sawmill")
def sawmill(m):
    """Open shed with a saw, wheel at its side, timber stacked around"""
    w, d = 0.180, 0.090
    cap = Paint("shingles", (0.80, 0.66, 0.52))
    m.box(w, 0.006, d, WOOD.shade(0.9), foot=FOOT)
    for x in (-0.084, -0.028, 0.028, 0.084):
        for s in (-1, 1): m.box(0.008, 0.052, 0.008, WOOD, x, 0, s * 0.040)
    m.box(w * 0.42, 0.050, d * 0.86, WOOD, -0.050, 0.004, 0)
    m.gable(w, d, 0.054, 0.042, cap, WOOD, 0.012, thick=0.005)
    log(m, (0.000, 0.026, 0.012), (0.120, 0.026, 0.012), 0.010)
    m.box(0.090, 0.012, 0.024, OLD_WOOD, 0.050, 0.006, 0.012)
    with m.at(0.040, 0.012, 0.034): m.face([(math.sin(-k * math.pi / 8) * 0.017, math.cos(k * math.pi / 8) * 0.017, 0) for k in range(16)], [(0.01, .5)] * 16, STEEL)
    # Water wheel
    for z in (-0.056, -0.070): wheel(m, -0.060, 0.030, z, 0.042, paint=WOOD)
    if m.fine:
        for i in range(12):
            a = i * math.pi / 6
            m.box(0.010, 0.002, 0.014, WOOD.shade(0.9), -0.060 + math.cos(a) * 0.040, 0.030 + math.sin(a) * 0.040, -0.063, bottom=True)


@work("sawmill@4")
def steam_sawmill(m):
    sawmill(m)
    m.box(0.050, 0.040, 0.044, BRICK, -0.075, 0, 0.070, foot=FOOT, top=FLAT)
    chimney(m, -0.075, 0.074, 0.140, 0.008)


@work("logs")
def logs(m):
    """Stack of trunks, planks"""
    r = 0.0125
    for row, count in enumerate((4, 3, 2)):
        for i in range(count):
            z = (i - (count - 1) / 2) * r * 2.05
            log(m, (-0.070, r + row * r * 1.75, z), (0.070, r + row * r * 1.75, z), r)


@work("planks")
def plank_stack(m):
    for i in range(4): m.box(0.090 - 0.004 * (i % 2), 0.007, 0.040, WOOD.shade(1.1 + 0.06 * (i % 2)), 0, i * 0.0095, 0, bottom=True)


@work("stumps")
def stumps(m):
    for x, z, k in ((0, 0, 1), (0.055, 0.020, 0.8), (-0.050, 0.030, 0.9), (0.020, -0.045, 0.7)):
        m.lathe([(0.013 * k, -0.02), (0.010 * k, 0.012 * k)], 7, Paint("planks", (0.56, 0.42, 0.30)), x, 0, z)
        m.disc(0.010 * k, 0.012 * k, Paint("plaster", (0.96, 0.80, 0.58)), 7, x, z)


# --- trade ---

@work("stalls")
def stalls(m):
    m.box(0.250, 0.004, 0.130, Paint("cobbles", (0.98, 0.94, 0.86)), foot=FOOT)
    for i, (x, z, t) in enumerate(((-0.085, -0.030, 0.1), (-0.020, -0.036, -0.1), (0.050, -0.030, 0.1), (-0.060, 0.034, 0.3), (0.020, 0.036, -0.2), (0.090, 0.024, -0.3))):
        with m.at(x, z, 0.004, 0, 1.35): stall(m, 0, 0, t, i)
    goods(m, 0.100, -0.030, 0.004)
    goods(m, -0.112, 0.030, 0.004)


@work("wagon")
def wagon(m): cultures.wagon(m, 0, 0, 0.0)


# --- military ---

@work("fort")
def fort(m, stone=FIELD):
    """Curtain walls between round towers, barracks inside"""
    a = 0.190
    m.cover(m.ring(2 * a, 2 * a), 0.006, Paint("dirt", (1.05, 1, 0.92)))
    for k in range(4):
        with m.at(0, 0, 0, k * math.pi / 2):
            if k == 0:
                for s in (-1, 1):
                    with m.at(s * 0.112, a): _wall(m, 0.156, 0.070, stone)
                with m.at(0, a, 0, 0, 0.86): m.arch(0.090, 0.110, 0.050, 0.036, 0.062, stone, foot=FOOT)
                with m.at(0, a, 0, 0, 0.86): roman.merlons(m, 0.090, 0.050, 0.110, stone, 5, 3)
            else:
                with m.at(0, a): _wall(m, 2 * a, 0.070, stone)
        with m.at(a if k % 3 == 0 else -a, a if k < 2 else -a): round_tower(m, stone, None, 0.108, 0.034)
    for x, z, turn in ((-0.080, -0.080, 0), (0.090, -0.050, math.pi / 2)):
        with m.at(x, z, 0.004, turn):
            m.box(0.130, 0.040, 0.056, Paint("timbered_ground", (1, 1, 1)), foot=FOOT) if False else m.walls(m.ring(0.130, 0.056), 0, 0.042, Paint("timbered_ground", (1.0, 0.98, 0.92)), below=0.05)
            m.gable(0.130, 0.056, 0.042, 0.030, SLATE, stone, 0.006)
    m.flag(0.0, 0.006, -0.010, 0.190, 0.095)


def _wall(m, length, h, stone, d=0.026):
    m.box(length, h, d, stone, foot=FOOT, top=PAVING)
    n = max(2, int(length / 0.026))
    if m.fine:
        for i in range(n): m.box(0.014, 0.013, 0.007, stone.shade(1.04), (i + 0.5) / n * length - length / 2, h, d / 2 - 0.0035)


@work("fort@3")
def star_fort(m):
    """Low bastions against cannon"""
    brick, grass = Paint("brick", (0.98, 0.66, 0.52)), Paint("garden", (0.95, 1.05, 0.90))
    points = []
    for k in range(5):
        a = k * 2 * math.pi / 5 + math.pi
        for da, r in ((-0.36, 0.165), (-0.27, 0.200), (0, 0.262), (0.27, 0.200), (0.36, 0.165)): points.append((math.sin(a + da) * r, math.cos(a + da) * r))
    m.walls(points, 0, 0.046, brick, below=0.05)
    inner = [(x * 0.80, z * 0.80) for x, z in points]
    for i in range(len(points)):
        j = (i + 1) % len(points)
        m.sheet((points[i][0], 0.046, points[i][1]), (points[j][0], 0.046, points[j][1]), (inner[j][0], 0.052, inner[j][1]), (inner[i][0], 0.052, inner[i][1]), grass)
        m.sheet((inner[j][0], 0.014, inner[j][1]), (inner[i][0], 0.014, inner[i][1]), (inner[i][0], 0.052, inner[i][1]), (inner[j][0], 0.052, inner[j][1]), brick.shade(0.8))
    m.lathe([(0.160, 0.014), (0, 0.0141)], 20, Paint("dirt", (1.1, 1.05, 0.95)))
    for i in range(3):
        a = i * 2 * math.pi / 3 + 0.4
        with m.at(math.sin(a) * 0.070, math.cos(a) * 0.070, 0.014, a):
            m.walls(m.ring(0.090, 0.040), 0, 0.034, Paint("brick_ground", (1.0, 0.70, 0.56)), 1.2)
            m.hip(0.090, 0.040, 0.034, 0.018, SLATE, 0.005)
    for k in range(5):      # cannon
        a = k * 2 * math.pi / 5 + math.pi
        for da in (-0.13, 0.13): m.bar((math.sin(a + da) * 0.185, 0.058, math.cos(a + da) * 0.185), (math.sin(a + da) * 0.222, 0.062, math.cos(a + da) * 0.222), 0.0052, Paint("metal", (0.30, 0.30, 0.32)), 0.0040, 6)
    m.flag(0, 0.014, 0, 0.170, 0.095)


@work("fort@5")
def bunkers(m):
    grey = Paint("concrete", (0.86, 0.86, 0.80))
    for x, z, k, turn in ((0, -0.060, 1.3, 0), (-0.150, 0.060, 1.0, 0.5), (0.150, 0.060, 1.0, -0.5)):
        with m.at(x, z, 0, turn, k):
            m.lathe([(0.066, FOOT), (0.060, 0.026), (0.044, 0.042), (0, 0.048)], 14, grey)
            for a in (-0.7, 0, 0.7):
                with m.at(0, 0, 0, a): m.sheet((-0.014, 0.018, 0.0630), (0.014, 0.018, 0.0630), (0.014, 0.027, 0.0610), (-0.014, 0.027, 0.0610), DARK, fit=True)
            m.lathe([(0.020, 0.044), (0.018, 0.056), (0, 0.060)], 10, STEEL.shade(0.6))
            m.bar((0, 0.052, 0.010), (0, 0.058, 0.062), 0.0036, STEEL.shade(0.5), 0.0028, 6)
    bags = Paint("felt", (0.88, 0.80, 0.62))
    for i in range(22 if m.fine else 0):
        a = -1.2 + i * 2.4 / 21
        m.box(0.024, 0.010, 0.012, bags.shade(0.92 + 0.08 * (i % 2)), math.sin(a) * 0.215, 0.010 * (i % 2), 0.0 + math.cos(a) * 0.190, turn=a)
    for i in range(16 if m.fine else 5):    # wire
        a = -1.3 + i * 2.6 / (15 if m.fine else 4)
        m.bar((math.sin(a) * 0.245, -0.01, math.cos(a) * 0.222), (math.sin(a) * 0.245, 0.030, math.cos(a) * 0.222), 0.0016, STEEL.shade(0.5), sides=3)
    m.flag(0, 0.056, -0.060, 0.150, 0.090)


@work("citadel")
def citadel(m):
    with m.at(0, 0, 0, 0, 1.12): fort(m, Paint("ashlar", (0.98, 0.94, 0.86)))
    stone = Paint("ashlar", (1.0, 0.96, 0.88))
    m.box(0.105, 0.150, 0.095, stone, -0.010, 0, -0.030, foot=FOOT)
    with m.at(-0.010, -0.030):
        roman.merlons(m, 0.108, 0.098, 0.150, stone, 6, 5)
        for s in (-1, 1): round_tower_at(m, s * 0.052, 0.047, stone)
        for x in (-0.026, 0, 0.026):
            for y in (0.080, 0.116): opening(m, x, y, y + 0.018, 0.0482, 0.0052)
        opening(m, 0, 0, 0.040, 0.0482, 0.011)


def round_tower_at(m, x, z, stone):
    with m.at(x, z): round_tower(m, stone, SLATE, 0.190, 0.022, 0.060)


@work("palisade")
def palisade_piece(m): palisade(m, 0.2, 0.070)


@work("lookout")
def lookout(m): watchtower(m)


@work("warband")
def warband(m):
    """Tents, a great fire, trophies"""
    red = Paint("felt", (0.86, 0.36, 0.28))
    for x, z, t, k, p in ((-0.150, -0.090, 0.5, 1.15, red), (0.140, -0.110, -0.6, 1.0, HIDE), (0.0, -0.170, 0.0, 1.2, HIDE.shade(0.85))):
        with m.at(x, z, 0, t + math.pi / 2, k):
            w, d, h = 0.090, 0.110, 0.074
            for s in (1, -1): m.slope((-d / 2 * s, -0.01, w / 2 * s), (d / 2 * s, -0.01, w / 2 * s), (d / 2 * s, h, 0), (-d / 2 * s, h, 0), p, 0)
            for s in (1, -1): m.face([(s * d / 2 * 0.97, 0, s * w / 2), (s * d / 2 * 0.97, 0, -s * w / 2), (s * d / 2 * 0.97, h, 0)], [(0, 0), (.1, 0), (.05, 1)], p.shade(0.5))
            for s in (-1, 1):
                for q in (-1, 1): m.bar((s * d / 2, -0.01, q * w * 0.52), (s * d / 2, h * 1.2, -q * w * 0.10), 0.0024, TIMBER, sides=3)
    fire(m, 0, 0.020, 2.0)
    bone = Paint("plaster", (1.0, 0.95, 0.82))
    for x, z in ((-0.070, 0.090), (0.080, 0.085), (0.165, 0.030)):
        m.bar((x, -0.02, z), (x, 0.086, z), 0.0030, TIMBER, sides=4)
        m.lathe([(0.004, 0.080), (0.010, 0.090), (0.008, 0.100), (0, 0.105)], 7, bone, x, 0, z)
        for s in (-1, 1): m.bar((x + s * 0.006, 0.098, z), (x + s * 0.026, 0.112, z), 0.0026, bone, 0.0006, 4)
    for s in (-1, 1): m.bar((-0.19 + 0.02 * s, -0.01, 0.06), (-0.19 - 0.02 * s, 0.075, 0.06), 0.0018, STEEL, sides=4)


# --- great works ---

@work("academy")
def academy(m):
    """Marble hall with a dome, a court of columns, an orrery"""
    stone = Paint("marble", (1.05, 1.02, 0.95))
    m.box(0.420, 0.010, 0.340, PAVING, foot=FOOT)
    m.steps(0.250, 0.150, 3, 0.007, 0.007, stone, 0, -0.070, 0.010)
    y = 0.031
    m.walls(m.ring(0.210, 0.110, 0, -0.080), y, y + 0.064, Paint("stucco_upper", (1.06, 1.02, 0.94)), 1.1)
    m.colonnade(-0.096, -0.012, 0.096, -0.012, 8, y, 0.058, 0.0056, FLUTED, 8)
    m.box(0.222, 0.012, 0.130, stone, 0, y + 0.058, -0.072, top=Paint("sheet", (0.72, 0.78, 0.80)), bottom=True)
    with m.at(0, -0.020): m.gable(0.034, 0.120, y + 0.070, 0.024, TERRACOTTA, stone, 0.003, turn=math.pi / 2)
    m.lathe([(0.048, y + 0.070), (0.048, y + 0.094)], 18, Paint("stucco_ground", (1.05, 1.0, 0.92)), 0, 0, -0.085, repeat=14)
    m.dome(0.050, 0.044, y + 0.094, COPPER, 18, 0, -0.085, 6, 0.018)
    for s in (-1, 1):
        m.colonnade(s * 0.190, -0.080, s * 0.190, 0.140, 8, 0.010, 0.044, 0.0044, stone, 6)
        m.box(0.030, 0.008, 0.240, stone, s * 0.190, 0.054, 0.030, top=TERRACOTTA, bottom=True)
        m.tree(s * 0.130, 0.090, 0.100, 0.008, kind="cypress")
        m.box(0.022, 0.020, 0.022, stone, s * 0.070, 0.010, 0.060)
        person(m, s * 0.070, 0.030, 0.060, 0.044, stone if s > 0 else BRONZE)
    # Armillary sphere
    m.lathe([(0.018, 0.010), (0.010, 0.020), (0.006, 0.044)], 9, stone, 0, 0, 0.105)
    for turn in (0.0, 1.05, 2.1):
        for i in range(12 if m.fine else 6):
            n = 12 if m.fine else 6
            a, b = i * 2 * math.pi / n, (i + 1) * 2 * math.pi / n
            f = lambda t: (math.cos(t) * 0.028 * math.cos(turn), 0.074 + math.sin(t) * 0.028, 0.105 + math.cos(t) * 0.028 * math.sin(turn))
            m.bar(f(a), f(b), 0.0020, GOLD, sides=3)
    m.lathe([(0.004, 0.068), (0.008, 0.074), (0, 0.081)], 8, GOLD, 0, 0, 0.105)


@work("landmark")
def landmark(m):
    stone = Paint("marble", (1.06, 1.04, 0.98))
    m.lathe([(0.190, FOOT), (0.190, 0.008), (0, 0.008)], 24, PAVING, smooth=False)
    for r, y in ((0.090, 0.008), (0.074, 0.018), (0.058, 0.028)): m.lathe([(r, y), (r, y + 0.010), (r * 0.7, y + 0.010)], 20, stone, smooth=False)
    m.box(0.060, 0.044, 0.060, stone, 0, 0.038, 0)
    m.box(0.066, 0.006, 0.066, stone.shade(1.05), 0, 0.082, 0, bottom=True)
    m.lathe([(0.017, 0.088), (0.014, 0.220)], 14, FLUTED, repeat=1)
    m.lathe([(0.015, 0.218), (0.022, 0.230), (0.022, 0.234), (0, 0.234)], 12, stone, smooth=False)
    person(m, 0, 0.234, 0, 0.080, GOLD, arms=((-0.16, 1.02, 0.08), (0.24, 0.62, 0.10)))
    for s in (-1, 1):       # wings
        for t in (1, -1):
            q = [(s * 0.004, 0.290, -0.008), (s * 0.034, 0.275, -0.022), (s * 0.046, 0.318, -0.028), (s * 0.010, 0.302, -0.010)]
            m.face(q if (s > 0) == (t > 0) else q[::-1], [(0, 0), (.05, 0), (.05, 1), (0, 1)], GOLD)
    for i in range(12):
        a = i * math.pi / 6
        m.column(math.sin(a) * 0.160, math.cos(a) * 0.160, 0.008, 0.052, 0.0050, stone, 6)
    n = 24 if m.fine else 12
    for i in range(n):
        if i % (n // 4) == 0 and i in (0,): continue
        a = (i + 0.5) * 2 * math.pi / n
        with m.at(math.sin(a) * 0.160, math.cos(a) * 0.160, 0.060, a): m.box(0.0425 * 24 / n, 0.008, 0.015, stone, bottom=True)
    for i in range(8): m.tree(math.sin(i * 0.785 + 0.39) * 0.120, math.cos(i * 0.785 + 0.39) * 0.120, 0.045, 0.006, kind="cypress")


@work("customs")
def customs(m):
    base, upper = Paint("stucco_ground", (1.05, 0.88, 0.66)), Paint("stucco_upper", (1.05, 0.88, 0.66))
    m.box(0.420, 0.008, 0.300, Paint("cobbles", (1, 0.97, 0.92)), foot=FOOT)
    with m.at(-0.020, -0.075, 0.008):
        w, d = 0.250, 0.090
        m.walls(m.ring(w, d), 0, 0.040, base, 0.85, below=0.05)
        m.walls(m.ring(w, d), 0.040, 0.076, upper, 0.85)
        m.box(w + 0.006, 0.004, d + 0.006, MARBLE, 0, 0.075, 0, bottom=True)
        m.hip(w, d, 0.079, 0.024, TERRACOTTA, 0.006)
        m.box(0.040, 0.124, 0.040, upper.on("plaster"), 0, 0, 0.034, foot=FOOT)
        m.walls(m.ring(0.036, 0.036, 0, 0.034), 0.124, 0.146, base, 1)
        m.dome(0.022, 0.024, 0.146, COPPER, 12, 0, 0.034, 4, 0.014)
        opening(m, 0, 0, 0.036, 0.0546, 0.010)
    with m.at(0.160, -0.060, 0.008, -math.pi / 2):
        for x in (-0.034, 0.034):
            m.box(0.060, 0.044, 0.090, BRICK, x, 0, 0)
            m.gable(0.090, 0.060, 0.044, 0.026, SLATE, BRICK, 0.004, x, 0, math.pi / 2)
            opening(m, x, 0, 0.032, 0.0458, 0.013, Paint("planks", (0.50, 0.38, 0.28)))
    for i in range(8): goods(m, -0.160 + (i % 4) * 0.055 + 0.01 * (i // 4), 0.055 + (i // 4) * 0.045, 0.008)
    with m.at(0.080, 0.060, 0.008):
        m.bar((0, 0, 0), (0, 0.110, 0), 0.0046, WOOD, 0.0036, 5)
        m.bar((0, 0.030, 0), (0.070, 0.120, 0.004), 0.0040, WOOD, 0.0028, 5)
        m.bar((0.070, 0.120, 0.004), (0.070, 0.050, 0.004), 0.0010, DARK, sides=3)
        m.box(0.022, 0.018, 0.022, WOOD, 0.070, 0.034, 0.004, bottom=True)
    m.flag(-0.170, 0.008, -0.010, 0.140, 0.085)


@work("manufactory")
def manufactory(m):
    m.box(0.400, 0.006, 0.300, Paint("cobbles", (0.84, 0.80, 0.76)), foot=FOOT)
    with m.at(-0.050, -0.030, 0.006, 0, 1.25): modern.factory(m)
    with m.at(0.135, 0.000, 0.006):
        m.walls(m.ring(0.070, 0.110), 0, 0.044, Paint("brick_ground", (0.94, 0.60, 0.48)), 1, below=0.05)
        m.gable(0.110, 0.070, 0.044, 0.028, SLATE, BRICK, 0.005, turn=math.pi / 2)
    chimney(m, 0.140, -0.090, 0.260, 0.011)
    for i in range(4): goods(m, -0.150 + i * 0.045, 0.110, 0.006)
    cart(m, 0.060, 0.115)


@work("holy")
def holy_site(m):
    """White stupa in a garden with prayer flags"""
    stone = Paint("plaster", (1.10, 1.08, 1.03))
    m.box(0.380, 0.008, 0.340, PAVING, foot=FOOT)
    for w, y in ((0.200, 0.008), (0.168, 0.022), (0.138, 0.036)): m.box(w, 0.014, w, stone.shade(0.96), 0, y, -0.030)
    m.stairs(0.040, 0, 0.008, 0.050, 0.110, 0.040, stone, 7)
    m.lathe([(0.064, 0.050), (0.070, 0.066), (0.066, 0.094), (0.046, 0.118), (0.018, 0.128)], 22, stone, 0, 0, -0.030, fit=True, repeat=0.4)
    m.box(0.032, 0.022, 0.032, GOLD, 0, 0.126, -0.030)
    for i in range(7 if m.fine else 3):
        k = i if m.fine else i * 2.4
        m.lathe([(0.016 - 0.0019 * k, 0.148 + 0.0085 * k), (0.013 - 0.0019 * k, 0.155 + 0.0085 * k)], 10, GOLD, 0, 0, -0.030)
    m.lathe([(0.010, 0.208), (0.002, 0.212), (0.004, 0.218), (0, 0.230)], 8, GOLD, 0, 0, -0.030)
    colours = [(0.30, 0.46, 0.78), (0.96, 0.96, 0.94), (0.86, 0.28, 0.24), (0.34, 0.62, 0.40), (0.95, 0.80, 0.30)]
    for s in (-1, 1):
        for z in (0.130, -0.160):
            m.bar((s * 0.170, 0, z), (s * 0.170, 0.080, z), 0.0024, TIMBER, sides=4)
            a, b = np.array((0, 0.200, -0.030)), np.array((s * 0.170, 0.078, z))
            m.bar(a, b, 0.0007, DARK, sides=3)
            n = 9 if m.fine else 0
            for i in range(n):
                p = a + (b - a) * (i + 1.2) / (n + 1.4)
                q = p + (b - a) * 0.055
                c = Paint("cloth", colours[i % 5])
                m.face([p - (0, 0.013, 0), q - (0, 0.013, 0), q, p], [(0, 0), (.02, 0), (.02, 1), (0, 1)], c)
                m.face([q - (0, 0.013, 0), p - (0, 0.013, 0), p, q], [(0, 0), (.02, 0), (.02, 1), (0, 1)], c)
        for i in range(4): m.lathe([(0.0066, 0.008), (0.0058, 0.030), (0.0080, 0.032), (0, 0.036)], 7, Paint("metal", (0.80, 0.50, 0.26)), s * 0.045, 0, 0.075 + i * 0.024 if i < 3 else 0.147)
        m.tree(s * 0.140, 0.060, 0.080, 0.006)


@work("moai")
def moai(m):
    tuff = Paint("rock", (0.72, 0.70, 0.66))
    m.box(0.420, 0.022, 0.075, Paint("rubble", (0.70, 0.68, 0.64)), 0, 0, -0.010, foot=FOOT)
    m.sheet((-0.21, -0.01, 0.110), (0.21, -0.01, 0.110), (0.21, 0.020, 0.028), (-0.21, 0.020, 0.028), Paint("rubble", (0.76, 0.74, 0.70)))
    for i, k in enumerate((0.92, 1.08, 1.0, 1.16, 0.88)):
        with m.at(-0.160 + i * 0.080, -0.010, 0.020, 0.06 * (i % 3 - 1), k):
            tapered(m, 0.052, 0.036, 0.046, 0.032, 0, 0.056, tuff)
            for s in (-1, 1): m.box(0.008, 0.040, 0.020, tuff.shade(0.92), s * 0.026, 0.010, 0.002)
            tapered(m, 0.034, 0.030, 0.038, 0.034, 0.056, 0.128, tuff.shade(1.04), 0, 0.003)
            m.box(0.040, 0.009, 0.010, tuff.shade(1.0), 0, 0.103, 0.0205, bottom=True)
            for s in (-1, 1):
                m.box(0.010, 0.008, 0.002, DARK, s * 0.0095, 0.094, 0.0195)
                m.box(0.005, 0.040, 0.012, tuff.shade(0.95), s * 0.0195, 0.074, 0.000)
            tapered(m, 0.013, 0.012, 0.007, 0.004, 0.074, 0.106, tuff.shade(1.1), 0, 0.023)
            m.box(0.020, 0.005, 0.004, tuff.shade(0.8), 0, 0.066, 0.0195)
            if i in (1, 3): m.lathe([(0.021, 0.128), (0.022, 0.148), (0.012, 0.152), (0, 0.154)], 11, Paint("rock", (0.92, 0.46, 0.34)))


@work("ancient")
def ancient_ruins(m):
    """Temple fallen in long ago"""
    stone = Paint("marble", (0.92, 0.90, 0.80))
    m.box(0.300, 0.014, 0.220, stone.shade(0.92), 0, 0, -0.040, foot=FOOT, top=Paint("paving", (0.88, 0.88, 0.76)))
    m.box(0.270, 0.012, 0.190, stone.shade(0.96), 0, 0.014, -0.040, top=Paint("paving", (0.92, 0.92, 0.80)))
    rng = np.random.default_rng(21)
    heights = [0.105, 0.105, 0.062, 0.105, 0.030, 0.084, 0.018]
    for i, h in enumerate(heights):
        m.column(-0.120 + i * 0.040, -0.115, 0.026, h, 0.0088, FLUTED.shade(0.92), 9, capital=h > 0.1)
        if i % 2 == 0: m.column(-0.120 + i * 0.040, 0.040, 0.026, heights[(i + 3) % 7] * 0.8, 0.0088, FLUTED.shade(0.92), 9, capital=False)
    m.box(0.060, 0.014, 0.020, stone, -0.100, 0.131, -0.115, bottom=True)
    # Drums and blocks lying about
    for x, z, t in ((0.060, 0.085, 0.4), (-0.050, 0.095, 1.2), (0.150, 0.010, 2.0), (-0.170, 0.050, 0.8)):
        dx, dz = math.cos(t) * 0.024, math.sin(t) * 0.024
        m.bar((x - dx, 0.008, z - dz), (x + dx, 0.008, z + dz), 0.0095, FLUTED.shade(0.85), sides=8)
        m.box(0.030, 0.018, 0.020, stone.shade(0.9), x + 0.050, 0, z - 0.020, turn=t)
    for s in (-1, 1): m.box(0.012, 0.050 + 0.02 * s, 0.090, stone.shade(0.86), s * 0.060, 0.026, -0.050)
    ivy = Paint("foliage", (0.50, 0.68, 0.40))
    for i in range(12 if m.fine else 4): m.crown(rng.uniform(-0.16, 0.16), rng.uniform(-0.005, 0.02), rng.uniform(-0.15, 0.08), rng.uniform(0.010, 0.022), rng.uniform(0.014, 0.026), ivy, 6)
    with m.at(0.165, -0.110, 0, 0.5): person(m, 0, -0.012, 0, 0.090, stone.shade(0.9))


@work("razed")
def razed(m):
    """Walls without roofs, charred beams"""
    soot = Paint("plaster", (0.52, 0.46, 0.42))
    rng = np.random.default_rng(17)
    for w, d, x, z, t in ((0.110, 0.080, -0.055, 0.0, 0.1), (0.080, 0.070, 0.070, 0.016, -0.3)):
        with m.at(x, z, 0, t):
            for s, le, turn in ((1, w, 0), (-1, w, math.pi), (1, d, math.pi / 2), (-1, d, -math.pi / 2)):
                half = (d if turn in (0, math.pi) else w) / 2
                with m.at(0, 0, 0, turn):
                    n = 4
                    hs = [rng.uniform(0.014, 0.060) for _ in range(n + 1)]
                    for i in range(n):
                        a, b = (i / n - 0.5) * le, ((i + 1) / n - 0.5) * le
                        for zz, flip in ((half, False), (half - 0.007, True)):
                            q = [(a, FOOT, zz), (b, FOOT, zz), (b, hs[i + 1], zz), (a, hs[i], zz)]
                            m.face(q[::-1] if flip else q, [(0, 1), (.04, 1), (.04, 0), (0, 0)] if flip else [(0, 0), (.04, 0), (.04, 1), (0, 1)], soot.shade(0.8 if flip else 1.0))
                        m.face([(a, hs[i], half), (b, hs[i + 1], half), (b, hs[i + 1], half - 0.007), (a, hs[i], half - 0.007)], [(0, 0), (.04, 0), (.04, .1), (0, .1)], soot.shade(1.2))
            for i in range(4): m.bar((rng.uniform(-w / 2, w / 2), 0.002, rng.uniform(-d / 2, d / 2)), (rng.uniform(-w / 2, w / 2), rng.uniform(0.02, 0.06), rng.uniform(-d / 2, d / 2)), 0.0030, Paint("planks", (0.16, 0.13, 0.12)), sides=4)
            heap(m, 0, 0, min(w, d) * 0.36, 0.014, Paint("rubble", (0.56, 0.52, 0.50)))


# --- oil ---

def derrick(m, x, y, z, h, paint):
    for a in (-1, 1):
        for b in (-1, 1): m.bar((x + a * 0.034, y - 0.02, z + b * 0.034), (x + a * 0.009, y + h, z + b * 0.009), 0.0032, paint, 0.0024, 4)
    n = 6 if m.fine else 0
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        r0, r1 = 0.034 - 0.025 * t0, 0.034 - 0.025 * t1
        for k in range(4):
            with m.at(x, z, y, k * math.pi / 2):
                m.bar((-r0, h * t0, r0), (r1, h * t1, r1), 0.0013, paint, sides=3)
                m.bar((r0, h * t0, r0), (-r1, h * t1, r1), 0.0013, paint, sides=3)
                m.bar((-r1, h * t1, r1), (r1, h * t1, r1), 0.0013, paint, sides=3)
    m.box(0.030, 0.008, 0.030, paint.shade(0.8), x, y + h, z, bottom=True)
    m.bar((x, y, z), (x, y + h, z), 0.0022, STEEL.shade(0.5), sides=4)


@work("oil")
def oil(m):
    derrick(m, -0.070, 0, -0.080, 0.230, STEEL.shade(0.85))
    m.box(0.060, 0.030, 0.050, SHEET, -0.070, 0, -0.020, foot=FOOT)
    for x, z, t in ((0.060, 0.030, 0.3), (-0.060, 0.090, -0.2)):   # nodding pumps
        with m.at(x, z, 0, t):
            m.box(0.110, 0.006, 0.026, CONCRETE, foot=FOOT)
            for s in (-1, 1): m.bar((s * 0.013, 0.006, 0.010 * s), (0, 0.062, 0), 0.0030, Paint("steel", (0.92, 0.60, 0.22)), sides=4)
            m.bar((-0.046, 0.052, 0), (0.046, 0.074, 0), 0.0044, Paint("steel", (0.92, 0.60, 0.22)), sides=4)
            m.box(0.014, 0.026, 0.010, STEEL.shade(0.55), 0.048, 0.056, 0, bottom=True)
            m.bar((0.054, 0.006, 0), (0.054, 0.060, 0), 0.0012, STEEL.shade(0.5), sides=3)
            m.box(0.024, 0.026, 0.018, STEEL.shade(0.6), -0.044, 0.006, 0)
            m.bar((-0.044, 0.030, 0), (-0.044, 0.054, 0), 0.0020, STEEL.shade(0.5), sides=3)
    for x, z in ((0.110, -0.090), (0.165, -0.070), (0.150, -0.135)):
        m.lathe([(0.027, FOOT), (0.027, 0.044), (0.014, 0.050), (0, 0.051)], 14, Paint("corrugated", (0.98, 0.98, 0.96)), x, 0, z)
        m.lathe([(0.0274, 0.030), (0.0274, 0.036)], 14, RUST, x, 0, z)
    m.bar((-0.040, 0.006, -0.020), (0.100, 0.006, -0.080), 0.0032, RUST, sides=5)


@work("rig")
def rig(m):
    yellow = Paint("steel", (0.96, 0.72, 0.24))
    y = 0.120
    for a in (-1, 1):
        for b in (-1, 1): m.lathe([(0.018, -0.12), (0.018, y)], 10, yellow, a * 0.110, 0, b * 0.080)
        m.bar((a * 0.110, 0.010, -0.080), (a * 0.110, y - 0.010, 0.080), 0.0044, yellow, sides=4)
        m.bar((-0.110, 0.010, a * 0.080), (0.110, y - 0.010, a * 0.080), 0.0044, yellow, sides=4)
    m.box(0.290, 0.016, 0.220, STEEL.shade(0.8), 0, y, 0, bottom=True, top=FLAT)
    y += 0.016
    derrick(m, -0.050, y, -0.010, 0.200, Paint("steel", (0.90, 0.36, 0.26)))
    for i in range(3): m.walls(m.ring(0.090, 0.070, 0.085, -0.060), y + i * 0.022, y + (i + 1) * 0.022, Paint("ribbon", (1.08, 1.08, 1.06)), 1.3)
    m.box(0.094, 0.004, 0.074, WHITE, 0.085, y + 0.066, -0.060)
    m.lathe([(0.046, y + 0.078), (0.046, y + 0.082), (0, y + 0.082)], 16, Paint("concrete", (0.40, 0.56, 0.44)), 0.100, 0, -0.080, smooth=False)
    for x in (0.040, 0.080, 0.120): m.lathe([(0.014, y), (0.014, y + 0.034), (0, y + 0.040)], 10, WHITE.on("corrugated"), x, 0, 0.060)
    m.bar((-0.135, y, 0.080), (-0.240, y + 0.100, 0.100), 0.0036, yellow, 0.0024, 4)
    m.lathe([(0.004, y + 0.098), (0.010, y + 0.112), (0, y + 0.150)], 7, Paint("metal", (1.3, 0.70, 0.20)), -0.240, 0, 0.100)
    m.bar((0.010, y, 0.090), (0.010, y + 0.060, 0.090), 0.0050, yellow, sides=5)
    m.bar((0.010, y + 0.058, 0.090), (-0.060, y + 0.110, 0.130), 0.0032, yellow, 0.0020, 4)


# --- on the water ---

def hull(m, L, half, paint, inside=Paint("planks", (0.82, 0.68, 0.50)), high=0.020):
    n = 6
    rows = []
    for i in range(n + 1):
        t = i / n
        b = half * math.sin(math.pi * min(1, 0.16 + 0.80 * t)) ** 0.7
        z = (t - 0.5) * L
        up = high + 0.014 * abs(2 * t - 1) ** 2.5
        rows.append([(b * 0.5, -0.012, z), (b, up, z)])
    for s in (1, -1):
        for i in range(n):
            a, b, c, d = rows[i + 1][0], rows[i][0], rows[i][1], rows[i + 1][1]
            q = [(s * p[0], p[1], p[2]) for p in ((a, b, c, d) if s > 0 else (b, a, d, c))]
            m.face(q, [(0, 0), (.06, 0), (.06, .8), (0, .8)], paint)
            m.face(q[::-1], [(0, .8), (.06, .8), (.06, 0), (0, 0)], paint.shade(0.7))
    for i in range(n):
        a, b = rows[i][1], rows[i + 1][1]
        y0, y1 = high * 0.45, high * 0.45
        m.face([(-a[0] * 0.86, y0, a[2]), (a[0] * 0.86, y0, a[2]), (b[0] * 0.86, y1, b[2]), (-b[0] * 0.86, y1, b[2])], [(0, 0), (.04, 0), (.04, 1), (0, 1)], inside)


@work("fisher")
def fisher(m):
    hull(m, 0.150, 0.026, Paint("planks", (0.36, 0.52, 0.62)))
    m.bar((0, 0, 0.008), (0, 0.130, 0.008), 0.0026, TIMBER, 0.0018, 5)
    sail = Paint("cloth", (1.0, 0.78, 0.52))
    for s in (1, -1):
        q = [(0.002 * s, 0.026, 0.006), (0.010 + 0.002 * s, 0.032, -0.066), (0.002 * s, 0.128, 0.004)]
        m.face(q if s > 0 else q[::-1], [(0, 0), (.1, 0), (0, 1)], sail)
    m.bar((0, 0.026, 0.008), (0.010, 0.032, -0.068), 0.0018, TIMBER, sides=4)
    net = Paint("wattle", (0.66, 0.60, 0.46))
    m.lathe([(0.012, 0.010), (0.010, 0.020), (0, 0.024)], 7, net, 0, 0, 0.042)
    for s, z in ((-1, -0.020), (1, 0.030)): m.lathe([(0.0060, 0.010), (0.0050, 0.028), (0.0055, 0.034), (0, 0.042)], 6, Paint("cloth", (0.70, 0.40, 0.30) if s > 0 else (0.86, 0.80, 0.66)), s * 0.008, 0, z)
    if m.fine:      # floats of the net
        for i in range(9): m.lathe([(0.0040, -0.003), (0.0046, 0.002), (0, 0.006)], 5, Paint("plaster", (1.0, 0.56, 0.24)), 0.060 + 0.040 * math.sin(i * 0.36), 0, -0.080 + i * 0.020)


@work("fisher@5")
def trawler(m):
    hull(m, 0.180, 0.028, Paint("plaster", (0.24, 0.44, 0.62)), FLAT, 0.026)
    m.box(0.034, 0.034, 0.044, Paint("ribbon", (1.1, 1.1, 1.08)), 0, 0.010, 0.022)
    m.box(0.026, 0.014, 0.024, Paint("ribbon", (1.1, 1.1, 1.08)), 0, 0.044, 0.026)
    m.lathe([(0.006, 0.044), (0.006, 0.074), (0.004, 0.074)], 8, Paint("plaster", (0.90, 0.30, 0.22)), 0, 0, 0.004)
    m.bar((0, 0.010, -0.040), (0, 0.090, -0.046), 0.0026, STEEL, sides=5)
    for s in (-1, 1): m.bar((0, 0.080, -0.044), (s * 0.056, 0.094, -0.060), 0.0018, STEEL, sides=4)
    m.lathe([(0.013, 0.012), (0.011, 0.024), (0, 0.028)], 7, Paint("wattle", (0.36, 0.62, 0.50)), 0, 0, -0.066)


@work("buoys")
def buoys(m):
    for i, (x, z) in enumerate(((0, 0), (0.07, 0.03), (-0.06, 0.05), (0.02, 0.09))):
        m.lathe([(0.008, -0.01), (0.009, 0.004), (0.004, 0.010), (0.002, 0.026), (0, 0.028)], 7, Paint("plaster", [(1.0, 0.44, 0.24), (0.98, 0.90, 0.60)][i % 2]), x, 0, z)
