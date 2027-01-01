"""What the first people made of the land: farms, folds, mines, hunting camps, quarries, boats and building sites. Sources: docs/ios-port/Buildings.md.
"works/what@0" is used in era 0 only, "works/Culture/what@0" likewise by one culture (WorkModels.kt). Around them stand the houses of first.py."""
import functools
import math
import numpy as np
from mesh import Paint, FOOT, WALL, ROOF, NATION1, NATION2
from forms import *
import first
from first import (LIME, EARTHEN, BRICKY, OCHRE, REDMUD, FIELD, ICHU, PANDANUS, PALMTHATCH, PALM, ROPE, CHALK, awning, bark_house, bent_roof, cabin, cart, fale, felt_tent, granary, latial_hut, log_house,
                   mud_wall, round_band, round_hut, round_band_at, stone_wall, thatch_gable_small, wasi)
from strong import STAKE, GRASSY, bank as heaped_bank, cloth_strip, palisade, watch

MODELS = {}
STRAW = Paint("thatch", (0.90, 0.77, 0.54))         # not in the colour of roofs, which elsewhere means that of an ore or a crop
HAY = Paint("thatch", (0.86, 0.80, 0.48))
SOIL = Paint("plaster", (0.80, 0.66, 0.48))
EARTH = Paint("plaster", (0.60, 0.46, 0.33))
STONE = Paint("rock", (0.92, 0.89, 0.84))
RAWHIDE = [Paint("felt", c) for c in ((0.86, 0.68, 0.49), (0.70, 0.52, 0.36), (0.94, 0.82, 0.64), (0.60, 0.42, 0.30))]
MEAT = Paint("felt", (0.62, 0.24, 0.18))
BONE = Paint("plaster", (0.98, 0.92, 0.80))
ORE = Paint("rock", (1, 1, 1), ROOF)
CLIFF = Paint("rock", (0.70, 0.60, 0.50))
TURF = Paint("garden", (0.70, 0.74, 0.54))
SKIN = Paint("plaster", (0.60, 0.40, 0.28))
FRESH = Paint("planks", (0.98, 0.78, 0.52))


def work(*names):
    def register(make):
        for name in names: MODELS["works/" + name] = make
        return make
    return register


# --- what there is of everywhere ---

def person(m, x, z, cloth=(0.74, 0.55, 0.40), turn=0.0, pose="stand", h=0.033, y=0.0):
    """About a hand of triangles for each limb. [pose]: stand, dig (both arms up), carry (a load on the head), pull (leaning forward), sit"""
    if m.far: return
    with m.at(x, z, y, turn):
        c = Paint("cloth", cloth)
        lean = 0.30 * h if pose == "pull" else 0.14 * h if pose == "dig" else 0.0
        low = 0.02 * h if pose == "sit" else 0.40 * h
        hip, neck = (0, low, 0), (0, low + 0.42 * h, lean)
        if pose != "sit":
            for s in (1, -1): m.bar((s * 0.055 * h, 0, s * 0.10 * h * (pose != "stand")), (s * 0.05 * h, low + 0.03 * h, 0), 0.050 * h, SKIN, sides=4)
        else:
            for s in (1, -1): m.bar((s * 0.06 * h, 0.06 * h, 0.30 * h), (s * 0.06 * h, 0.06 * h, 0), 0.055 * h, SKIN, sides=4)
        m.bar(hip, neck, 0.155 * h, c, 0.120 * h, sides=6)
        m.lathe([(0, low + 0.42 * h), (0.075 * h, low + 0.47 * h), (0.082 * h, low + 0.54 * h), (0, low + 0.62 * h)], 6, SKIN, 0, 0, lean * 1.25)
        m.lathe([(0.088 * h, low + 0.55 * h), (0.080 * h, low + 0.61 * h), (0, low + 0.66 * h)], 6, Paint("plaster", (0.18, 0.13, 0.10)), 0, 0, lean * 1.25 - 0.01 * h)
        top = low + 0.38 * h
        for s in (1, -1):
            hand = {"dig": (s * 0.05 * h, top + 0.30 * h, lean + 0.16 * h), "carry": (s * 0.10 * h, top + 0.34 * h, 0), "pull": (s * 0.05 * h, top - 0.10 * h, lean + 0.26 * h), "sit": (s * 0.08 * h, top - 0.20 * h, 0.20 * h)}.get(pose, (s * 0.20 * h, top - 0.32 * h, 0.05 * h))
            m.bar((s * 0.13 * h, top, lean * 0.9), hand, 0.038 * h, SKIN, sides=3)
        if pose == "dig": m.bar((0, top + 0.22 * h, lean + 0.10 * h), (0, top + 0.46 * h, lean - 0.26 * h), 0.022 * h, WOOD, sides=3); m.bar((0, top + 0.46 * h, lean - 0.26 * h), (0, top + 0.28 * h, lean - 0.40 * h), 0.022 * h, BONE, 0.010 * h, sides=3)
        if pose == "carry": basket(m, 0, 0, 0.17 * h, low + 0.63 * h, full=(0.60, 0.48, 0.38))


def boulder(m, x, z, r, paint=STONE, seed=1, y=0.0, flat=0.72):
    """Lump of rock with broken faces"""
    rng = np.random.default_rng(seed)
    n = 7 if m.fine else 4
    wob = Wobble(seed, r * 0.9)
    rows = []
    for k, (a, hh) in enumerate(((1.02, -0.35), (1.0, 0.25), (0.78, 0.72), (0.30, 1.0))):
        row = []
        for i in range(n):
            t = 2 * math.pi * i / n + 0.35 * k
            e = 1 + 0.34 * wob((math.cos(t) * r, hh * r, math.sin(t) * r))
            row.append((x + math.sin(t) * r * a * e, y + hh * r * flat * (1 + 0.14 * wob((t, k, 0))), z + math.cos(t) * r * a * e * 0.86))
        rows.append(row)
    for k in range(3):
        for i in range(n):
            j = (i + 1) % n
            f = rng.uniform(0.84, 1.14) * (0.86 if k == 0 else 1.0)
            m.face([rows[k][i], rows[k][j], rows[k + 1][j], rows[k + 1][i]], [(i * .1, .1), (i * .1 + .1, .1), (i * .1 + .1, .5), (i * .1, .5)], tinted(paint, f, f, f))
    m.face(rows[3], [(0.1 + 0.05 * math.cos(i), 0.6 + 0.2 * math.sin(i)) for i in range(n)], tinted(paint, 1.10, 1.10, 1.10))


def mound(m, x, z, r, h, paint, seed=1, squash=1.0, lumps=0.20, y=0.0):
    """Heap of something loose, with its own small slides and a ragged foot"""
    n, ts = (16, (0.0, 0.16, 0.42, 0.70, 0.90, 1.0)) if m.fine else (7, (0.0, 0.5, 1.0))
    wob, fine = Wobble(seed, r * 0.55), Wobble(seed + 5, r * 0.20)
    rows = []
    for t in ts:
        row = []
        for i in range(n + 1):
            a = 2 * math.pi * (i % n) / n
            e = 1 + lumps * wob((math.cos(a) * r, t * r, math.sin(a) * r))
            k = (1 - t) ** 0.86 * e
            px, pz = math.sin(a) * r * k, math.cos(a) * r * k * squash
            py = -0.012 if t == 0 else h * t * (1 + lumps * 0.8 * fine((px, 0, pz)) * (1 - t * 0.5))
            row.append((x + px, y + py, z + pz))
        rows.append(row)
    def colour(r_, c, p):
        f = 1 + 0.34 * fine(p) + 0.12 * wob(p)
        return f, f, f
    grid(m, rows, paint, [i / n * r * 8 for i in range(n + 1)], [0.02 + t * 0.9 for t in ts], colour, wrap=True)


def ground_patch(m, r, paint=SOIL, x=0.0, z=0.0, seed=1, squash=0.9, y=0.0022):
    """Trodden floor with a ragged rim that dips under the grass"""
    if m.far: return m.lathe([(r, 0.0), (0, y)], 8, paint, x, 0, z)
    wob = Wobble(seed, r * 0.5)
    n = 20
    rows = []
    for t in (0.0, 0.2, 0.45, 0.7, 1.0):
        rows.append([(x + math.sin(a) * r * (1 - t) * (1 + 0.16 * wob((math.sin(a) * r, 0, math.cos(a) * r))), y * min(1, t * 4) - (0.010 if t == 0 else 0), z + math.cos(a) * r * squash * (1 - t) * (1 + 0.16 * wob((math.sin(a) * r, 0, math.cos(a) * r)))) for a in [2 * math.pi * (i % n) / n for i in range(n + 1)]])
    grid(m, rows, paint, [i / n * r * 8 for i in range(n + 1)], [0.02, 0.2, 0.45, 0.7, 0.96], lambda q, c, p: (1 + 0.20 * wob(p * 1.7) + 0.12 * wob(p * 5.1),) * 3, wrap=True)


def haystack(m, x, z, r=0.020, h=0.044, seed=1, pole=True):
    """Built up around a pole, combed by the rain, eaten away at its foot"""
    with m.at(x, z):
        n, prof = (14, ((0.78, -0.01), (0.86, 0.06), (1.0, 0.26), (0.96, 0.44), (0.76, 0.66), (0.44, 0.86), (0.12, 1.0))) if m.fine else (7, ((0.84, -0.01), (1.0, 0.3), (0.7, 0.7), (0.1, 1.0)))
        wob, fine = Wobble(seed, r), Wobble(seed + 3, r * 0.22)
        rows = [[(math.sin(a) * r * k * (1 + 0.10 * wob((math.sin(a) * r, t * h, math.cos(a) * r))), h * t, math.cos(a) * r * k * (1 + 0.10 * wob((math.sin(a) * r, t * h, math.cos(a) * r)))) for a in [2 * math.pi * (i % n) / n for i in range(n + 1)]] for k, t in prof]
        grid(m, rows, HAY, [i / n * 0.6 for i in range(n + 1)], [0.02 + 0.94 * t for _, t in prof], lambda q, c, p: (lambda f: (f, f, f * 0.97))((1 + 0.20 * fine(p) + 0.10 * wob(p)) * (0.72 if q < 2 else 1)), wrap=True)
        if pole: m.bar((0, h * 0.9, 0), (r * 0.05, h * 1.20, 0), r * 0.06, LOG, r * 0.04, sides=4)


def sheaves(m, x, z, count=7, seed=1, turn=0.0):
    """Bundles of corn lying on a pile"""
    if m.far: return m.lathe([(0.016, -0.005), (0.012, 0.010), (0, 0.012)], 6, STRAW, x, 0, z)
    rng = np.random.default_rng(seed)
    with m.at(x, z, 0, turn):
        for i in range(count):
            level = 0 if i < (count + 1) * 0.6 else 1
            k = i if level == 0 else i - int((count + 1) * 0.6) + 0.5
            px = (k - count * 0.3) * 0.0092
            a = rng.uniform(-0.2, 0.2)
            m.bar((px - a * 0.012, 0.004 + level * 0.0075, -0.013), (px, 0.0046 + level * 0.0075, 0.000), 0.0052, tinted(STRAW, *(3 * [rng.uniform(0.85, 1.12)])), 0.0034, sides=6)
            m.bar((px, 0.0046 + level * 0.0075, 0.000), (px + a * 0.012, 0.005 + level * 0.0075, 0.014), 0.0034, tinted(STRAW, 1.10, 1.02, 0.80), 0.0062, sides=6)


def pole_shed(m, w, d, h=0.024, rise=0.020, seed=1, wall="wattle", roof=THATCH, hay=True):
    """Roof on posts, closed at the back and sides against the weather, open to the yard"""
    porch_posts(m, [(x * w * 0.46, d * 0.44) for x in ((-1, -0.33, 0.33, 1) if m.fine else (-1, 1))], h, 0.0021)
    if wall == "wattle": hurdle(m, [(-w * 0.47, d * 0.40), (-w * 0.47, -d * 0.44), (w * 0.47, -d * 0.44), (w * 0.47, d * 0.40)], h * 0.96, WATTLE, post=False)
    elif wall == "log":
        for a, b in (((w * 0.46, -d * 0.44), (-w * 0.46, -d * 0.44)), ((w * 0.46, d * 0.34), (w * 0.46, -d * 0.44)), ((-w * 0.46, -d * 0.44), (-w * 0.46, d * 0.34))): log_wall(m, a, b, h, 5)
    else: mud_wall(m, [(-w * 0.46, d * 0.40), (-w * 0.46, -d * 0.42), (w * 0.46, -d * 0.42), (w * 0.46, d * 0.40)], h * 0.98, wall, 0.009)
    if hay and m.fine: mound(m, -w * 0.22, -d * 0.16, w * 0.17, h * 0.62, HAY, seed + 1, 0.7)
    with m.at(0, 0): thatch_gable(m, w * 1.14, d * 1.42, h, rise, seed=seed, paint=roof, parts=6, thick=0.008, moss=0.6, flare=0.002)
    ridge_sticks(m, w, h + rise + 0.002, 7, 0.010)


def ring_points(r, squash=0.84, n=12, gap=(-0.28, 0.28), seed=1, wobble=0.06):
    """Around a yard, open between the angles of [gap], counted from the front"""
    rng = np.random.default_rng(seed)
    a0, a1 = gap[1], 2 * math.pi + gap[0]
    return [(math.sin(a) * r * k, math.cos(a) * r * k * squash) for a, k in ((a0 + (a1 - a0) * i / n, 1 + rng.uniform(-wobble, wobble)) for i in range(n + 1))]


def thorn_hedge(m, points, h=0.016, seed=1):
    """Cut thorn bushes heaped up into a fence"""
    wob = Wobble(seed, 0.008)
    brown = Paint("garden", (0.84, 0.62, 0.46))
    for (x0, z0), (x1, z1) in zip(points, points[1:]):
        l = math.hypot(x1 - x0, z1 - z0); ux, uz = (x1 - x0) / l, (z1 - z0) / l
        n = 4 if m.fine else 1
        rows = []
        for o, y in ((0.0095, -0.012), (0.0085, h * 0.45), (0.0035, h * 0.95), (-0.0035, h * 0.95), (-0.0085, h * 0.45), (-0.0095, -0.012)):
            row = []
            for i in range(n + 1):
                x, z = x0 + ux * l * i / n, z0 + uz * l * i / n
                e = wob((x, y, z))
                row.append((x - uz * -o * (1 + 0.5 * e) * 1, y * (1 + 0.5 * e) if y > 0 else y, z + ux * -o * (1 + 0.5 * e)))
            rows.append(row)
        grid(m, [[(px, py, pz) for px, py, pz in r] for r in rows][::-1], brown, [i / n * l * 2 for i in range(n + 1)], [0.1, 0.4, 0.8, 0.9, 0.5, 0.1], lambda r, c, p: (1 + 0.5 * wob(p * 1.9),) * 3)
        if m.fine:
            for i in range(5):
                t = m.rng.uniform(0, 1); x, z = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
                a = m.rng.uniform(0, 6.28)
                m.bar((x, h * 0.5, z), (x + math.cos(a) * 0.010, h * m.rng.uniform(1.0, 1.5), z + math.sin(a) * 0.010), 0.0007, tinted(LOG, 1.1, 0.95, 0.85), 0.0003, sides=3)


# --- farms: where the harvest is kept ---

@work("barn@0", "NorthEurope/barn@0")
def raised_stores(m):
    """Two stores on four posts each, a stack around its pole, as rebuilt at Butser"""
    ground_patch(m, 0.088, seed=301)
    stilts_store(m, -0.044, -0.012, 0.046, 0.038, 0.020, 0.024, turn=0.10, seed=302)
    stilts_store(m, 0.018, -0.030, 0.038, 0.034, 0.018, 0.022, turn=-0.18, seed=303)
    haystack(m, 0.062, 0.010, 0.020, 0.046, 304); sheaves(m, -0.008, 0.034, 7, 305, 0.3); basket(m, -0.040, 0.036); person(m, -0.026, 0.040, turn=0.6, pose="carry")


@work("Mediterranean/barn@0")
def hut_store(m):
    ground_patch(m, 0.086, seed=306)
    with m.at(-0.030, -0.014): latial_hut(m, 0.078, 0.056, 307, 0.028, 0.040, porch=False)
    stilts_store(m, 0.042, -0.018, 0.038, 0.034, 0.018, 0.022, turn=-0.15, seed=308)
    for x, z, h in ((-0.006, 0.030, 0.019), (0.008, 0.036, 0.022), (0.022, 0.030, 0.017)): jar(m, x, z, h)
    sheaves(m, 0.060, 0.030, 6, 309, -0.5); person(m, -0.020, 0.040, (0.86, 0.78, 0.64), 0.4)


@work("EastEurope/barn@0")
def log_store(m):
    ground_patch(m, 0.084, seed=311)
    with m.at(-0.032, -0.008): log_house(m, 0.066, 0.046, 312, h=0.032, rise=0.034)
    stilts_store(m, 0.032, -0.020, 0.040, 0.036, 0.022, 0.024, wall=LOG, seed=313, turn=-0.12)
    haystack(m, 0.066, 0.016, 0.018, 0.044, 314); woodpile(m, 0.010, 0.030, 0.1, 0.034)


def silo(m, x, z, r, h, paint=EARTHEN):
    """Dome of mud, filled through a hole above, emptied through a hatch below"""
    k = 14 if m.fine else 7
    m.lathe([(r * 1.04, FOOT), (r * 1.02, h * 0.06), (r * 0.98, h * 0.34), (r * 0.84, h * 0.62), (r * 0.54, h * 0.86), (r * 0.22, h * 0.97), (r * 0.20, h), (0, h * 0.985)] if m.fine else [(r, FOOT), (r * 0.9, h * 0.5), (0, h)], k, paint, x, 0, z)
    if m.fine: m.disc(r * 0.16, h * 1.004, HOLE, 7, x, z); m.box(r * 0.50, h * 0.20, 0.002, WOOD, x, h * 0.08, z + r * 0.985)


@work("Egypt/barn@0")
def silos(m):
    """Domes of mud in a walled yard, with a scribe at the count"""
    ground_patch(m, 0.090, SOIL, seed=321)
    mud_wall(m, [(-0.078, 0.044), (-0.078, -0.052), (0.078, -0.052), (0.078, 0.044), (0.026, 0.044)], 0.018, EARTHEN, 0.008)
    mud_wall(m, [(-0.078, 0.044), (-0.012, 0.044)], 0.018, EARTHEN, 0.008)
    for x, z, r, h in ((-0.052, -0.024, 0.020, 0.046), (-0.008, -0.028, 0.021, 0.050), (0.036, -0.026, 0.019, 0.044), (-0.032, 0.014, 0.016, 0.036)): silo(m, x, z, r, h)
    ladder(m, (-0.008, 0.0, 0.010), (-0.008, 0.044, -0.018), 0.009, 7)
    if m.fine: mound(m, 0.040, 0.014, 0.014, 0.011, Paint("plaster", (0.94, 0.72, 0.36)), 322)
    person(m, 0.014, 0.012, (0.98, 0.95, 0.88), 1.2); person(m, 0.058, 0.020, (0.98, 0.95, 0.88), -1.4, "sit"); jar(m, 0.062, -0.002, 0.016)


@work("NearEast/barn@0")
def brick_store(m):
    ground_patch(m, 0.088, SOIL, seed=326)
    top = mud_block(m, 0.086, 0.046, 0.030, BRICKY, -0.016, -0.028, seed=327, beams=4); first.steps_up(m, -0.070, -0.006, 0.011, 0.034, top, paint=BRICKY)
    door(m, -0.006, -0.0045, 0, 0.014, 0.022)
    for x, z, r, h in ((0.050, -0.026, 0.018, 0.040), (0.056, 0.014, 0.015, 0.034)): silo(m, x, z, r, h, BRICKY)
    if m.fine: mound(m, -0.016, -0.030, 0.016, 0.009, Paint("plaster", (0.94, 0.72, 0.36)), 328, y=top)
    sheaves(m, -0.040, 0.024, 7, 329, 0.2); person(m, 0.014, 0.022, (0.80, 0.66, 0.50), 0.5, "carry"); jar(m, 0.024, 0.004, 0.018)


@work("EastAsia/barn@0")
def millet_store(m):
    ground_patch(m, 0.086, seed=331)
    for x, z, s in ((-0.046, -0.014, 332), (0.004, -0.028, 333)):
        with m.at(x, z):        # round stores of wicker on legs
            for i in range(4): m.bar((math.sin(i * 1.571 + .78) * 0.014, FOOT, math.cos(i * 1.571 + .78) * 0.014), (math.sin(i * 1.571 + .78) * 0.014, 0.012, math.cos(i * 1.571 + .78) * 0.014), 0.0022, LOG, sides=5)
            m.lathe([(0, 0.0115), (0.019, 0.012), (0.021, 0.026), (0.020, 0.042)], 14 if m.fine else 7, REED); thatch_round(m, 0.058, 0.058, 0.038, 0.028, sides=14, thick=0.008, seed=s, moss=0.1)
    rack(m, 0.052, -0.018, -0.3, 0.036, 0.030, REED); sheaves(m, 0.042, 0.022, 8, 334, -0.2); jar(m, -0.020, 0.030, 0.017, paint=Paint("plaster", (0.80, 0.42, 0.26))); jar(m, -0.008, 0.034, 0.014, paint=Paint("plaster", (0.80, 0.42, 0.26)))
    person(m, 0.016, 0.030, (0.72, 0.60, 0.46), -0.6, "dig")


@work("SouthAsia/barn@0")
def ganga_store(m):
    ground_patch(m, 0.086, Paint("plaster", (0.86, 0.62, 0.42)), seed=336)
    stilts_store(m, -0.036, -0.018, 0.056, 0.040, 0.018, 0.022, wall=REED, turn=0.08, seed=337)
    for x, z in ((0.020, -0.026), (0.050, -0.012)): granary(m, x, z, 0.015, 0.034, 338)
    haystack(m, 0.056, 0.030, 0.017, 0.038, 339); sheaves(m, 0.004, 0.026, 6, 340, 0.4); jar(m, -0.052, 0.030, 0.017); person(m, -0.030, 0.034, (0.96, 0.92, 0.82), 0.3, "carry")


@work("SubSaharan/barn@0")
def granaries(m):
    ground_patch(m, 0.088, Paint("plaster", (0.84, 0.54, 0.34)), seed=341)
    for x, z, r, h, s in ((-0.050, -0.018, 0.019, 0.042, 342), (-0.004, -0.032, 0.021, 0.046, 343), (0.042, -0.016, 0.017, 0.038, 344), (-0.022, 0.018, 0.015, 0.032, 345)): granary(m, x, z, r, h, s)
    with m.at(0.026, 0.028): m.lathe([(0.0062, 0), (0.0072, 0.006), (0.0050, 0.012), (0.0066, 0.015)], 9, LOG) if m.fine else None     # mortar and pestle
    m.bar((0.026, 0.010, 0.028), (0.030, 0.038, 0.026), 0.0015, WOOD, sides=4); person(m, 0.038, 0.030, (0.84, 0.44, 0.24), -1.4, "dig"); basket(m, 0.056, 0.030)


@work("Andes/barn@0")
def qollqas(m):
    """Stores in a row, round ones for maize and square ones for potatoes"""
    grey = Paint("rubble", (0.84, 0.79, 0.72))
    for i, x in enumerate((-0.060, -0.020, 0.020, 0.060)):
        with m.at(x, -0.014 + 0.004 * (i % 2)):
            if i % 2: wasi(m, 0.032, 0.030, 346 + i, 0.024, 0.030)
            else:
                m.lathe([(0.0165, FOOT), (0.0150, 0.024)], 14 if m.fine else 7, grey); thatch_round(m, 0.045, 0.045, 0.021, 0.032, paint=ICHU, sides=14, seed=346 + i, thick=0.008); door(m, 0, 0.0155, 0, 0.009, 0.014, narrow=0.84, sill=False)
    ground_patch(m, 0.046, seed=351, z=0.034, squash=0.5)
    if m.fine: mound(m, -0.022, 0.030, 0.012, 0.007, Paint("rubble", (0.84, 0.62, 0.42)), 352); mound(m, 0.008, 0.034, 0.011, 0.007, Paint("rubble", (1.0, 0.80, 0.36)), 353)
    person(m, 0.034, 0.030, (0.74, 0.26, 0.22), -0.4)


@work("Mesoamerica/barn@0")
def cuezcomates(m):
    """Jars of clay as tall as a man under hats of thatch, and a crib for cobs"""
    ground_patch(m, 0.084, seed=356)
    for x, z, k in ((-0.050, -0.012, 1.0), (-0.012, -0.024, 1.12)):
        with m.at(x, z):
            m.lathe([(0.010 * k, FOOT), (0.0115 * k, 0.006), (0.0195 * k, 0.022 * k), (0.0190 * k, 0.034 * k), (0.0140 * k, 0.043 * k)], 14 if m.fine else 7, Paint("plaster", (0.96, 0.82, 0.62))); thatch_round(m, 0.050 * k, 0.050 * k, 0.040 * k, 0.026 * k, paint=PALMTHATCH, sides=14, seed=357, thick=0.008, moss=0.05)
    stilts_store(m, 0.040, -0.018, 0.046, 0.030, 0.010, 0.026, wall=Paint("wattle", (1.10, 0.90, 0.48)), roof=PALMTHATCH, turn=-0.1, seed=358)
    if m.fine: mound(m, 0.014, 0.026, 0.012, 0.007, Paint("rubble", (1.0, 0.82, 0.40)), 359)
    person(m, -0.010, 0.032, (0.96, 0.92, 0.84), 0.5, "sit"); basket(m, 0.034, 0.030)


@work("NorthAmerica/barn@0")
def corn_cribs(m):
    ground_patch(m, 0.084, seed=361)
    with m.at(-0.034, -0.014): bark_house(m, 0.070, 0.042, 362, 0.040, 1)
    for s in (1, -1): m.bar((0.044 + s * 0.024, -0.01, -0.014), (0.044 + s * 0.024, 0.040, -0.014), 0.0020, OLDWOOD, sides=4)
    for y in (0.036, 0.024): m.bar((0.016, y, -0.014), (0.072, y, -0.014), 0.0014, OLDWOOD, sides=3)
    for i in range(11 if m.fine else 3):    # braids of maize
        x = 0.022 + i * (0.0044 if m.fine else 0.022)
        m.bar((x, 0.036, -0.012), (x, 0.014, -0.0115), 0.0018, Paint("plaster", ((0.98, 0.74, 0.30), (0.86, 0.44, 0.24), (0.98, 0.86, 0.58))[i % 3]), 0.0026, sides=4)
    person(m, 0.020, 0.028, (0.70, 0.50, 0.36), 0.4, "dig"); basket(m, 0.050, 0.022); basket(m, 0.062, 0.018)


@work("Oceania/barn@0")
def yam_store(m):
    ground_patch(m, 0.080, seed=366)
    with m.at(-0.030, -0.012):      # store on posts with a roof to its floor
        for a in (1, -1):
            for b in (1, -1): m.bar((a * 0.016, FOOT, b * 0.012), (a * 0.016, 0.022, b * 0.012), 0.0028, LOG, sides=6)
        m.box(0.048, 0.003, 0.036, WOOD, 0, 0.021, 0, bottom=True); gable_wall(m, 0.046, 0.032, 0.024, 0.038, tinted(WATTLE, 1.1, 0.9, 0.7), 0.021); gable_wall(m, 0.046, 0.032, 0.024, 0.038, tinted(WATTLE, 1.1, 0.9, 0.7), -0.021)
        thatch_gable(m, 0.058, 0.050, 0.024, 0.044, paint=PANDANUS, seed=367, moss=0.05, thick=0.007)
    with m.at(0.036, -0.016): fale(m, 0.054, 0.040, 368, 0.022, 0.034, 0.005)
    if m.fine: mound(m, 0.008, 0.028, 0.013, 0.010, Paint("rubble", (0.66, 0.46, 0.34)), 369)
    person(m, 0.032, 0.030, (0.84, 0.36, 0.22), -0.6, "carry")


@work("Steppe/barn@0")
def waggon_store(m):
    ground_patch(m, 0.080, seed=371)
    cart(m, -0.036, -0.014, 0.5, covered=True); cart(m, 0.008, -0.024, 0.1); haystack(m, 0.056, -0.010, 0.020, 0.040, 372); haystack(m, 0.030, 0.020, 0.014, 0.026, 373, pole=False)
    rack(m, -0.010, 0.030, 0.1, 0.034, 0.026, MEAT); person(m, 0.056, 0.028, (0.50, 0.40, 0.56), 0.2)


@work("America/barn@0")
def settlers_barn(m):
    ground_patch(m, 0.088, seed=376)
    with m.at(-0.022, -0.016): log_house(m, 0.084, 0.056, 377, h=0.036, rise=0.038, roof="planks")
    haystack(m, 0.056, -0.006, 0.020, 0.044, 378); cart(m, 0.020, 0.032, 0.4); woodpile(m, -0.062, 0.026, 0.3, 0.032); person(m, -0.016, 0.034, (0.50, 0.44, 0.36), 0.3)


@work("haystack@0")
def stack(m): haystack(m, 0, 0, 0.026, 0.056, 381)


@work("well@0")
def draw_well(m):
    """Ring of stones, a forked post and a pole with a stone at its end"""
    r = 0.019
    for i in range(11 if m.fine else 6):
        a = i * 2 * math.pi / (11 if m.fine else 6)
        boulder(m, math.sin(a) * r, math.cos(a) * r, 0.0072, STONE, 382 + i, 0.005, 1.3)
    m.disc(r * 0.84, 0.010, Paint("plaster", (0.10, 0.13, 0.15)), 10)
    m.bar((-0.034, -0.01, 0), (-0.034, 0.046, 0), 0.0026, LOG, 0.0020, sides=5)
    if m.fine: m.bar((-0.034, 0.042, 0), (-0.038, 0.053, 0), 0.0016, LOG, sides=4)
    m.bar((-0.076, 0.022, 0), (0.004, 0.066, 0), 0.0021, OLDWOOD, 0.0013, sides=4); m.bar((0.004, 0.066, 0), (0.004, 0.020, 0), 0.0006, ROPE, sides=3)
    boulder(m, -0.074, 0, 0.0075, STONE, 399, 0.020); m.lathe([(0.0032, 0.014), (0.0046, 0.021)], 7, WOOD, 0.004, 0, 0)


@work("threshing@0")
def threshing_floor(m):
    """Beaten earth, corn spread on it, flails, and grain in a heap after winnowing"""
    ground_patch(m, 0.066, Paint("plaster", (0.90, 0.76, 0.56)), seed=401, squash=1.0)
    if m.fine:
        ground_patch(m, 0.043, STRAW, seed=402, squash=1.0, y=0.0046)
        mound(m, 0.040, 0.030, 0.013, 0.011, Paint("plaster", (0.96, 0.74, 0.36)), 403)
    sheaves(m, -0.046, -0.026, 8, 404, 0.5)
    for x, z, t, c in ((-0.016, 0.006, 1.2, (0.86, 0.74, 0.56)), (0.018, -0.010, -1.6, (0.64, 0.46, 0.34))): person(m, x, z, c, t, "dig", y=0.003)
    basket(m, 0.024, 0.042)


@work("stooks@0")
def stooks(m):
    """Sheaves leaning together to dry"""
    for i in range(5):
        x = (i - 2) * 0.040
        for k in range(4 if m.fine else 1):
            a = k * 1.571 + i * 0.5
            dx, dz = (math.sin(a) * 0.0062, math.cos(a) * 0.0062) if m.fine else (0, 0)
            m.bar((x + dx * 1.5, -0.003, dz * 1.5), (x + dx * 0.25, 0.017, dz * 0.25), 0.0046 if m.fine else 0.009, tinted(STRAW, *(3 * [0.92 + 0.05 * k])), 0.0030, sides=5); m.bar((x + dx * 0.25, 0.017, dz * 0.25), (x - dx * 0.5, 0.027, -dz * 0.5), 0.0030, tinted(STRAW, 1.14, 1.04, 0.80), 0.0058, sides=5)


# --- pastures ---

def yard_of_beasts(m, seed, soil=EARTH):
    ground_patch(m, 0.084, soil, seed=seed)
    if m.fine: mound(m, -0.030, -0.030, 0.020, 0.012, HAY, seed + 1, 0.8)
    trough_log(m, 0.030, -0.022, 0.4)


def gate_bars(m, x0, x1, z, h=0.020):
    for x in (x0, x1): m.bar((x, -0.01, z), (x, h * 1.3, z), 0.0028, LOG, sides=5)
    if m.fine:
        for y in (0.35, 0.65, 0.95): m.bar((x0, h * y, z), (x1, h * y * 0.96, z + 0.002), 0.0014, OLDWOOD, sides=3)


def trough_log(m, x, z, turn=0.0, l=0.046):
    """Hollowed trunk with water in it"""
    with m.at(x, z, 0, turn):
        m.bar((-l / 2, 0.0036, 0), (l / 2, 0.0036, 0), 0.0066, LOG, sides=8 if m.fine else 4)
        m.box(l * 0.84, 0.0008, 0.0078, Paint("pool", (0.72, 0.80, 0.78)), 0, 0.0092, 0)
        if m.fine:
            for s in (1, -1): m.box(l * 0.90, 0.0028, 0.0016, tinted(LOG, 1.25, 1.2, 1.15), 0, 0.0082, s * 0.0046); m.box(0.0028, 0.0028, 0.0100, tinted(LOG, 1.25, 1.2, 1.15), s * l * 0.44, 0.0082, 0)


@work("fold@0", "NorthEurope/fold@0", "EastAsia/fold@0", "SouthAsia/fold@0")
def wattle_pen(m):
    yard_of_beasts(m, 411)
    hurdle(m, ring_points(0.084, n=13, seed=412), 0.024); gate_bars(m, -0.023, 0.023, 0.070)


@work("EastEurope/fold@0", "America/fold@0", "NorthAmerica/fold@0", "Steppe/fold@0")
def rail_pen(m):
    yard_of_beasts(m, 414)
    rail_fence(m, ring_points(0.086, n=9, seed=415), 0.028); gate_bars(m, -0.024, 0.024, 0.071)


@work("Mediterranean/fold@0", "Andes/fold@0")
def stone_pen(m):
    yard_of_beasts(m, 417)
    stone_wall(m, ring_points(0.084, n=11, seed=418), 0.018, Paint("rubble", (0.88, 0.84, 0.77)), 0.0085); gate_bars(m, -0.023, 0.023, 0.070)


@work("Egypt/fold@0", "NearEast/fold@0")
def mud_pen(m):
    yard_of_beasts(m, 420, SOIL)
    mud_wall(m, ring_points(0.084, n=11, seed=421), 0.019, EARTHEN, 0.009); gate_bars(m, -0.023, 0.023, 0.070)


@work("SubSaharan/fold@0", "Oceania/fold@0", "Mesoamerica/fold@0")
def kraal(m):
    yard_of_beasts(m, 423, Paint("plaster", (0.72, 0.50, 0.33)))
    thorn_hedge(m, ring_points(0.082, n=9, seed=424), 0.018, 425); gate_bars(m, -0.023, 0.023, 0.069)


def _byre(culture, seed, **how):
    def make(m):
        ground_patch(m, 0.082, seed=seed)
        pole_shed(m, 0.104, 0.046, seed=seed, **how)
        haystack(m, 0.068, 0.022, 0.016, 0.036, seed + 1); trough_log(m, -0.024, 0.040, 0.1); person(m, 0.022, 0.042, turn=0.5)
        if m.fine: mound(m, -0.062, 0.034, 0.012, 0.006, EARTH, seed + 2)
    MODELS[f"works/{culture}byre@0"] = make


_byre("", 431); _byre("NorthEurope/", 434, rise=0.030); _byre("Mediterranean/", 437, wall=Paint("rubble", (0.88, 0.84, 0.77))); _byre("EastEurope/", 440, wall="log", rise=0.026); _byre("America/", 443, wall="log")
_byre("Egypt/", 446, wall=EARTHEN, roof=PALMTHATCH, rise=0.010); _byre("NearEast/", 449, wall=BRICKY, roof=PALMTHATCH, rise=0.010); _byre("EastAsia/", 452, wall=Paint("plaster", (0.95, 0.80, 0.60)), rise=0.026); _byre("SouthAsia/", 455, wall=OCHRE)
_byre("SubSaharan/", 458, wall=REDMUD, rise=0.026); _byre("Andes/", 461, wall=Paint("rubble", (0.84, 0.79, 0.72)), roof=ICHU, rise=0.034); _byre("Mesoamerica/", 464, roof=PALMTHATCH, rise=0.028); _byre("Oceania/", 467, roof=PANDANUS, rise=0.030); _byre("NorthAmerica/", 470, roof=tinted(BARK, 1.1, 1.05, 1.0))


@work("trough@0")
def trough(m): trough_log(m, 0, 0, 0, 0.056)


# --- mines: pits in rings of their own spoil, as at Grime's Graves; an adit where fire has cracked the rock ---

def rock_face(m, seed, r=0.160, wide=1.24, tall=0.080, paint=CLIFF, turf=TURF, rough=1.0):
    """Cut into the slope behind: a ragged face in an arc, rubble at its foot, turf rolling over the edge"""
    n = 30 if m.fine else 9
    wob, fine = Wobble(seed, 0.045), Wobble(seed + 7, 0.014)
    def at(i, out, h, k=1.0):
        a = math.pi * (0.04 + 0.92 * i / n)
        e = 0.20 * wob((i * 0.012, h * 1.2, 0)) * 0.10 + 0.007 * fine((i * 0.010, h * 1.6, 1)) * k * rough
        d = r + out + e
        return math.cos(a) * d * wide, h, 0.010 - math.sin(a) * d
    peak = [tall * (math.sin(math.pi * (0.04 + 0.92 * i / n)) ** 0.5) * (1 + 0.20 * wob((i * 0.010, 3, 0)) + 0.08 * fine((i * 0.02, 5, 0))) for i in range(n + 1)]
    order = list(range(n, -1, -1))
    levels = ((-0.020, -0.07), (-0.010, 0.07), (0.000, 0.26), (-0.003, 0.42), (0.004, 0.60), (0.001, 0.78), (0.006, 1.0)) if m.fine else ((-0.010, -0.07), (0.003, 1.0))
    def colour(q, c, p):
        band = 1 + 0.16 * math.sin(p[1] * 150 + 3 * wob(p))
        f = band * (1 + 0.30 * fine(p * 1.4)) * (0.80 if q < 2 else 1.0)
        return f, f * (1 - 0.02 * (q < 2)), f * (1 - 0.04 * (q < 2))
    grid(m, [[at(i, o, peak[i] * t if t >= 0 else t) for i in order] for o, t in levels], paint, [(n - i) / n * 0.9 for i in order], [0.02 + 0.94 * max(0, t) for _, t in levels], colour)
    back = ((0.004, 1.0), (0.012, 1.04), (0.028, 0.72), (0.066, -0.14 / tall)) if m.fine else ((0.003, 1.0), (0.066, -0.14 / tall))
    grid(m, [[at(i, o, peak[i] * t if t > 0 else -0.14, 0.4) for i in order] for o, t in back], turf, [(n - i) / n * 1.4 for i in order], [0.05, 0.3, 0.6, 0.95][:len(back)], lambda q, c, p: (0.86 + 0.4 * fine(p),) * 3)
    if not m.fine: return
    rng = np.random.default_rng(seed)
    for k in range(13):
        a = math.pi * rng.uniform(0.08, 0.92); d = r - rng.uniform(0.004, 0.026)
        s = rng.uniform(0.004, 0.012)
        boulder(m, math.cos(a) * d * wide, 0.010 - math.sin(a) * d, s, tinted(paint, 1.1, 1.08, 1.05), seed + 30 + k)


def pit_ladder(m, x, z, turn=0.0, h=0.040):
    with m.at(x, z, 0, turn): ladder(m, (0, 0.002, 0), (0, h, 0.014), 0.009, 7)


def adit(m):
    rock_face(m, 501)
    # Mouth of the adit, a block of rock around it
    for s in (1, -1): boulder(m, s * 0.030, -0.124, 0.024, tinted(CLIFF, 0.94, 0.94, 0.94), 502 + s, 0.012, 1.2)
    boulder(m, 0.0, -0.132, 0.034, tinted(CLIFF, 0.9, 0.9, 0.9), 505, 0.040, 0.9)
    m.sheet((-0.017, -0.01, -0.1005), (0.017, -0.01, -0.1005), (0.014, 0.036, -0.1020), (-0.014, 0.036, -0.1020), HOLE)
    for s in (1, -1): m.bar((s * 0.018, -0.01, -0.098), (s * 0.014, 0.038, -0.099), 0.0036, LOG, 0.0030, sides=6)
    m.bar((-0.022, 0.039, -0.098), (0.022, 0.0405, -0.098), 0.0036, LOG, sides=6)
    if m.fine:
        for i in range(5): m.box(0.022, 0.0020, 0.0060, OLDWOOD, 0, 0.0005, -0.088 + i * 0.011)     # planks of the way out


@work("mine@0")
def first_mine(m, face=True):
    """An adit under props, a fire against the rock to crack it, ore broken on stones and carried away in baskets"""
    if face: adit(m)
    # Fire-setting
    with m.at(0.094, -0.088): woodpile(m, 0, 0.004, 0.4, 0.026, 2); hearth(m, 0.010, 0.024, 0.011)
    mound(m, -0.082, -0.016, 0.040, 0.027, ORE, 511, 0.8, 0.30)
    mound(m, -0.040, 0.014, 0.018, 0.010, ORE, 512, 0.9, 0.30)
    for k, (x, z) in enumerate(((-0.030, 0.040), (-0.016, 0.034), (-0.054, 0.036))): basket(m, x, z, 0.0075, full=(0.52, 0.40, 0.34))
    boulder(m, 0.010, -0.010, 0.011, STONE, 513, 0, 0.6)       # anvil stone
    person(m, 0.018, -0.022, (0.72, 0.50, 0.36), -0.6, "dig"); person(m, 0.004, -0.060, (0.84, 0.70, 0.52), 0.2, "carry"); person(m, -0.026, 0.020, (0.60, 0.44, 0.32), -2.2, "sit"); person(m, 0.078, -0.074, (0.80, 0.58, 0.38), 2.2, "dig")
    with m.at(0.128, -0.006, 0, -0.7): pole_shed_plain(m)


@work("diggings@0")
def diggings(m):
    """The same where no slope rises behind it: a heap of rock instead of the face"""
    first_mine(m, False)
    for x, z, r, k in ((-0.040, -0.096, 0.034, 541), (0.012, -0.106, 0.040, 542), (0.054, -0.100, 0.030, 543), (-0.076, -0.082, 0.022, 544)): boulder(m, x, z, r, CLIFF, k, 0.004, 0.9)


def pole_shed_plain(m):
    """Lean-to for tools; its straw keeps its own colour"""
    for s in (1, -1): m.bar((s * 0.028, FOOT, 0.016), (s * 0.028, 0.034, 0.016), 0.0021, LOG, sides=5)
    hurdle(m, [(0.030, -0.018), (-0.030, -0.018)], 0.016, post=False)
    thatch_gable(m, 0.070, 0.060, 0.022, 0.014, paint=STRAW, seed=515, thick=0.007, moss=0.3)
    jar(m, 0.010, 0.004, 0.014); basket(m, -0.012, 0.004)


@work("shaft@0")
def flint_shaft(m):
    """Mouth of a shaft in the ring of what came out of it, a ladder down, a rope over a beam"""
    chalk = Paint("rock", (0.98, 0.88, 0.76))
    n = 20 if m.fine else 8
    wob, fine = Wobble(521, 0.022), Wobble(522, 0.008)
    prof = ((0.062, -0.014), (0.054, 0.006), (0.043, 0.0185), (0.036, 0.0235), (0.030, 0.0215), (0.025, 0.0130), (0.0225, 0.0040)) if m.fine else ((0.060, -0.01), (0.038, 0.022), (0.024, 0.004))
    def ring(k, r, y):
        out = []
        for i in range(n + 1):
            a = 2 * math.pi * (i % n) / n
            e = 1 + 0.15 * wob((math.sin(a) * r, 0, math.cos(a) * r)) * (r > 0.026)
            low = 1 - 0.45 * max(0, math.cos(a)) ** 4 if 0.028 < r < 0.050 else 1      # worn where they go in and out
            out.append((math.sin(a) * r * e, y * low + (0.0016 * fine((math.sin(a) * r, y, math.cos(a) * r)) if y > 0.005 else 0), math.cos(a) * r * e))
        return out
    def colour(q, c, p):
        f = (1 + 0.36 * fine(p) + 0.12 * wob(p)) * (1.0 if q < 4 or not m.fine else (0.72, 0.46, 0.22)[q - 4])
        return f, f, f
    grid(m, [ring(k, r, y) for k, (r, y) in enumerate(prof)], chalk, [i / n * 0.5 for i in range(n + 1)], [0.02, 0.3, 0.55, 0.7, 0.8, 0.9, 0.97][:len(prof)] if m.fine else [0.02, .6, .95], colour, wrap=True)
    m.disc(0.0245, 0.0045, Paint("planks", (0.045, 0.035, 0.030)), 10)
    if not m.fine: return
    with m.at(0.0, 0.006): ladder(m, (0, 0.004, 0.010), (0, 0.044, 0.026), 0.010, 7)
    for s in (1, -1):
        for q in (1, -1): m.bar((s * 0.038, 0.014, -0.010 + q * 0.010), (s * 0.036, 0.056, -0.010), 0.0020, LOG, sides=4)
    m.bar((-0.042, 0.055, -0.010), (0.042, 0.055, -0.010), 0.0024, LOG, sides=5); m.bar((-0.004, 0.055, -0.010), (-0.004, 0.022, -0.010), 0.0007, ROPE, sides=3); basket(m, -0.004, -0.010, 0.0066, 0.018, full=(0.94, 0.88, 0.78))
    person(m, 0.036, 0.016, (0.72, 0.52, 0.38), -1.8, "pull", y=0.016); basket(m, 0.046, 0.032, 0.0060); boulder(m, -0.044, 0.026, 0.006, chalk, 523)


# --- camps of hunters ---

def hide_tent(m, x, z, r, h, seed=1, turn=0.0, poles=9):
    """Cone of poles under sewn hides that sag between them, stones on the hem, a flap open at the front, soot around the smoke hole"""
    with m.at(x, z, 0, turn):
        n = poles * 2 if m.fine else 7
        wob = Wobble(seed, r * 0.5)
        ts = (0.0, 0.05, 0.28, 0.52, 0.76, 0.93) if m.fine else (0.0, 0.93)
        hides = np.random.default_rng(seed).uniform(0.78, 1.14, (8, poles + 1))
        half = 0.17
        def point(i, t):
            a = half + (2 * math.pi - 2 * half) * i / n
            sag = 1 - (0.055 * (1 - t) * (i % 2) if m.fine else 0)
            k = r * ((1 - t) * 0.94 + 0.055) * sag
            return math.sin(a) * k, h * t - (0.012 if t == 0 else 0), math.cos(a) * k
        def colour(q, c, p):
            f = hides[min(7, int(q * 1.1)), min(poles, (c + q) // 2)] * (1 + 0.14 * wob(p)) * (0.50 if ts[q] > 0.9 else 0.80 if ts[q] > 0.7 else 0.82 if q == 0 else 1)
            return f, f * 0.99, f * 0.97
        if m.fine: grid(m, [[point(i, t) for i in range(n + 1)] for t in ts], RAWHIDE[seed % 3], [i / n * 0.5 for i in range(n + 1)], [0.05 + 0.9 * t for t in ts], colour)
        else: m.lathe([(r, -0.01), (r * 0.08, h * 0.94)], 7, RAWHIDE[seed % 3])
        if m.fine:
            a0, a1 = point(0, 0.05), point(0, 0.62)
            b0, b1 = point(n, 0.05), point(n, 0.62)
            m.face([(b0[0], 0, b0[2] * 0.96), (a0[0], 0, a0[2] * 0.96), (a1[0], a1[1], a1[2] * 0.96), (b1[0], b1[1], b1[2] * 0.96)], [(0, 0), (.02, 0), (.02, .5), (0, .5)], HOLE)
            m.face([b1, a1, point(0, 0.93), point(n, 0.93)], [(0, .5), (.02, .5), (.02, .9), (0, .9)], tinted(RAWHIDE[seed % 3], 0.9, 0.9, 0.88))
            m.face([(a0[0], 0.002, a0[2]), (a0[0] + r * 0.34, 0.003, a0[2] * 0.97 + r * 0.14), (a1[0] + r * 0.05, a1[1] * 0.94, a1[2] + r * 0.02), a1], [(0, 0), (.05, 0), (.05, .6), (0, .6)], tinted(RAWHIDE[(seed + 1) % 3], 0.9, 0.9, 0.88))
            m.face([a1, (a1[0] + r * 0.05, a1[1] * 0.94, a1[2] + r * 0.02), (a0[0] + r * 0.34, 0.003, a0[2] * 0.97 + r * 0.14), (a0[0], 0.002, a0[2])], [(0, .6), (.05, .6), (.05, 0), (0, 0)], tinted(RAWHIDE[(seed + 1) % 3], 0.6, 0.6, 0.58))
            for i in range(10):
                a = 0.45 + (2 * math.pi - 0.9) * i / 9
                boulder(m, math.sin(a) * r * 1.05, math.cos(a) * r * 1.05, m.rng.uniform(0.003, 0.0046), STONE, seed + i)
        for i in range(poles if m.fine else 3):
            a = 2 * math.pi * i / (poles if m.fine else 3) + 0.2
            m.bar((math.sin(a) * r * 0.10, h * 0.90, math.cos(a) * r * 0.10), (-math.sin(a) * r * 0.20, h * m.rng.uniform(1.12, 1.24), -math.cos(a) * r * 0.20), 0.0014, OLDWOOD, 0.0010, sides=3)


def smoke_rack(m, x, z, turn=0.0, w=0.060):
    """Strips of meat over a low fire"""
    with m.at(x, z, 0, turn):
        for e in (-1, 1):
            for s in (-1, 1): m.bar((e * w / 2, -0.01, s * 0.013), (e * w / 2, 0.041, -s * 0.002), 0.0016, LOG, sides=4)
        m.bar((-w / 2 - 0.005, 0.038, 0), (w / 2 + 0.005, 0.038, 0), 0.0015, LOG, sides=4)
        if m.far: return m.sheet((-w / 2, 0.018, 0), (w / 2, 0.018, 0), (w / 2, 0.037, 0), (-w / 2, 0.037, 0), MEAT)
        for i in range(13):
            px = (i / 12 - 0.5) * w * 0.90
            l = m.rng.uniform(0.014, 0.021); f = m.rng.uniform(0.74, 1.15)
            m.bar((px, 0.038, 0.0005), (px + 0.0006, 0.038 - l, 0.0008), 0.0013, tinted(MEAT, f, f, f), 0.0019, sides=3)
        for i in range(4): m.bar((-0.014 + i * 0.009, 0.002, -0.006), (-0.010 + i * 0.008, 0.004, 0.007), 0.0012, tinted(LOG, .5, .45, .42), sides=3)


def antlers(m, x, z, h=0.052):
    m.bar((x, FOOT, z), (x, h, z), 0.0021, LOG, sides=5)
    if m.far: return
    m.lathe([(0.0, h - 0.008), (0.0036, h - 0.003), (0.0030, h + 0.003), (0, h + 0.006)], 6, BONE, x, 0, z + 0.002)
    for s in (1, -1):
        p = [(x + s * 0.002, h + 0.002, z), (x + s * 0.012, h + 0.008, z - 0.002), (x + s * 0.016, h + 0.020, z), (x + s * 0.013, h + 0.028, z + 0.002)]
        for a, b in zip(p, p[1:]): m.bar(a, b, 0.0012, BONE, 0.0009, sides=4)
        for k, d in ((1, (0.004, 0.009)), (2, (0.007, 0.006))): m.bar(p[k], (p[k][0] + s * d[0], p[k][1] + d[1], p[k][2] + 0.003), 0.0009, BONE, 0.0004, sides=3)


def camp_life(m, seed=1):
    """What lies about in all of them"""
    hearth(m, 0.016, 0.052, 0.0125)
    smoke_rack(m, -0.048, 0.030, 0.25)
    for x, z, t, c in ((0.074, 0.018, -0.35, 0), (0.112, 0.036, 0.25, 1)): rack(m, x, z, t, 0.036, 0.034, RAWHIDE[c])
    antlers(m, -0.104, 0.030); woodpile(m, 0.048, 0.066, 0.5, 0.026, 2); basket(m, -0.012, 0.064)
    for x, z, t, p, c in ((-0.006, 0.050, 1.3, "sit", (0.62, 0.42, 0.30)), (0.038, 0.050, -1.4, "sit", (0.80, 0.62, 0.42)), (-0.046, 0.052, 3.0, "dig", (0.70, 0.52, 0.36)), (0.092, 0.050, 2.8, "stand", (0.54, 0.38, 0.28))): person(m, x, z, c, t, p)
    if m.fine:
        for s in (0.0, 1.9): m.bar((0.016 + math.sin(s) * 0.022, 0.0028, 0.052 - 0.020 * math.cos(s)), (0.016 + math.sin(s + .8) * 0.022, 0.0028, 0.052 - 0.020 * math.cos(s + .8)), 0.0028, LOG, sides=6)


@work("lodge@0", "America/lodge@0")
def hunters(m):
    ground_patch(m, 0.130, SOIL, seed=531, squash=0.66, z=0.012)
    hide_tent(m, -0.096, -0.040, 0.046, 0.090, 531, 0.35); hide_tent(m, 0.000, -0.066, 0.056, 0.112, 532); hide_tent(m, 0.096, -0.042, 0.044, 0.086, 533, -0.35); camp_life(m)


@work("Steppe/lodge@0")
def steppe_hunters(m):
    ground_patch(m, 0.130, SOIL, seed=534, squash=0.66, z=0.012)
    for x, z, r, s in ((-0.090, -0.040, 0.042, 535), (0.014, -0.060, 0.050, 536)):
        with m.at(x, z, turn=-x * 3): felt_tent(m, r, s, 0.028)
    cart(m, 0.100, -0.040, -0.4, covered=True); camp_life(m)


@work("NorthAmerica/lodge@0")
def wigwams(m):
    ground_patch(m, 0.130, SOIL, seed=537, squash=0.66, z=0.012)
    for x, z, k, s, t in ((-0.090, -0.040, 0.9, 538, 0.4), (0.008, -0.064, 1.1, 539, 0.0), (0.100, -0.040, 0.85, 540, -0.4)):
        with m.at(x, z, 0, t, k): bark_house(m, 0.078, 0.064, s, 0.052, 1)
    camp_life(m)


@work("SubSaharan/lodge@0", "Oceania/lodge@0", "SouthAsia/lodge@0", "Mesoamerica/lodge@0")
def leaf_huts(m):
    """Domes of bent rods under leaves and grass"""
    ground_patch(m, 0.130, SOIL, seed=541, squash=0.66, z=0.012)
    for x, z, k, s, t in ((-0.092, -0.040, 0.9, 542, 0.4), (0.004, -0.062, 1.1, 543, 0.0), (0.098, -0.040, 0.85, 544, -0.4)):
        with m.at(x, z, 0, t, k):
            dome(m, 0.044, 0.056, s)
    camp_life(m)


def dome(m, r, h, seed):
    n = 18 if m.fine else 8
    half = 0.24 if m.fine else 0.0
    wob, fine = Wobble(seed, 0.02), Wobble(seed + 2, 0.007)
    ts = (0.0, 0.18, 0.36, 0.38, 0.56, 0.58, 0.78, 0.92, 1.0) if m.fine else (0.0, 0.5, 1.0)
    def point(i, t):
        a = half + (2 * math.pi - 2 * half) * i / n
        b = t * math.pi / 2
        k = r * math.cos(b) ** 0.72 * (1 + 0.06 * wob((math.sin(a) * r, t * h, math.cos(a) * r))) * (1.05 if t in (0.36, 0.56) else 1)
        return math.sin(a) * k, h * math.sin(b) ** 0.9 - (0.01 if t == 0 else 0), math.cos(a) * k
    grid(m, [[point(i, t) for i in range(n + 1)] for t in ts], PALMTHATCH, [i / n * 0.8 for i in range(n + 1)], [abs(((t * 2.9) % 2) - 1) * 0.9 + 0.05 for t in ts], lambda q, c, p: (1 + 0.24 * fine(p) + 0.10 * wob(p),) * 3)
    if m.fine:      # mouth under an arch of rods
        top = 0.50
        m.face([(-r * 0.25, 0, r * 0.90), (r * 0.25, 0, r * 0.90), (r * 0.20, h * 0.60, r * 0.72), (-r * 0.20, h * 0.60, r * 0.72)], [(0, 0), (.02, 0), (.02, .6), (0, .6)], HOLE)
        up = [[point(i, t) for i in (n, 0)] for t in ts if t >= 0.38]
        for a, b in zip(up, up[1:]): m.face([a[0], a[1], b[1], b[0]], [(0, .5), (.03, .5), (.03, .9), (0, .9)], PALMTHATCH)
        arch = [(-r * 0.27, 0, r * 0.97), (-r * 0.25, h * 0.40, r * 0.93), (0, h * 0.66, r * 0.86), (r * 0.25, h * 0.40, r * 0.93), (r * 0.27, 0, r * 0.97)]
        for a, b in zip(arch, arch[1:]): m.bar(a, b, 0.0020, LOG, sides=4)


@work("racks@0")
def skins(m):
    for x, z, t, c in ((-0.046, -0.010, 0.35, 1), (0.014, -0.022, -0.1, 0)): rack(m, x, z, t, 0.044, 0.038, RAWHIDE[c])
    if m.far: m.sheet((-0.064, 0.006, -0.010), (0.034, 0.006, -0.022), (0.034, 0.038, -0.022), (-0.064, 0.038, -0.010), RAWHIDE[1])
    hearth(m, 0.046, 0.020, 0.011); person(m, -0.020, 0.012, (0.62, 0.42, 0.30), 2.8, "dig"); basket(m, 0.016, 0.022)


@work("logs@0")
def felled(m):
    """Trunks with their bark, pale where they were cut, kept from rolling by pegs"""
    r = 0.0085
    for row, count in ((0, 4), (1, 3), (2, 1)):
        for i in range(count):
            z = (i - (count - 1) / 2) * r * 2.05 + (0.004 if row == 2 else 0)
            y = r * 0.9 + row * r * 1.72
            l, o, k = m.rng.uniform(0.088, 0.108), m.rng.uniform(-0.007, 0.007), m.rng.uniform(0.86, 1.06)
            m.bar((o - l / 2, y, z), (o + l / 2, y, z), r * k, tinted(BARK, *(3 * [m.rng.uniform(0.84, 1.2)])), r * k * 0.88, sides=8 if m.fine else 5)
            if m.fine:
                for s, q in ((1, 0.88), (-1, 1.0)):
                    e = o + s * (l / 2 + 0.0004)
                    pts = [(e, y + math.cos(a) * r * k * q * 0.96, z + math.sin(a) * r * k * q * 0.96 * s) for a in [j * math.pi / 4 for j in range(8)]]
                    m.face(pts, [(0.1 + 0.012 * math.cos(j), 0.5 + 0.3 * math.sin(j)) for j in range(8)], FRESH)
    for s in (1, -1):
        for x in (-0.032, 0.032): m.bar((x, -0.01, s * 0.038), (x, 0.020, s * 0.0375), 0.0016, OLDWOOD, sides=4)


# --- quarries: steps where block after block has been taken, as at Gebel el-Silsila ---

CUT = Paint("plaster", (1.02, 1.0, 0.96), WALL)
CRUST = Paint("rock", (0.96, 0.94, 0.90), WALL)


@work("quarry@0")
def steps_of_stone(m):
    """The face steps back where blocks were cut out between trenches; one is being levered loose, another goes off on a sledge"""
    rng = np.random.default_rng(551)
    nx, nz, c = (14, 7, 0.0215) if m.fine else (7, 4, 0.043)
    step = 0.017 if m.fine else 0.026
    w, d = nx * c, nz * c
    high = 5 if m.fine else 3
    level = np.zeros((nz + 2, nx + 2), int)
    for k in range(nz):             # 0 is the back
        for i in range(nx):
            side = abs((i + 0.5) / nx - 0.5) * 2
            want = high * (1.16 - (k + 0.5) / nz * 1.25) + 1.5 * max(0, side - 0.55) + rng.uniform(-0.8, 0.5)
            level[k + 1, i + 1] = int(np.clip(round(want), 0, high))
    level[1, 1:-1] = np.maximum(level[1, 1:-1], high - 1)
    wob = Wobble(552, 0.03)
    def top(l, x, z): return l * step + (0.006 * wob((x, 0, z)) + 0.004 if l == high else 0)
    def px(i): return (i / nx - 0.5) * w
    def pz(k): return k * c - d + 0.040
    for k in range(1, nz + 1):
        for i in range(1, nx + 1):
            l = level[k, i]
            x0, x1, z0, z1 = px(i - 1), px(i), pz(k - 1), pz(k)
            f = rng.uniform(0.88, 1.08)
            if l:
                crust = l == high
                p = tinted(CRUST, f, f, f) if crust else tinted(CUT, f * 1.04, f * 1.03, f)
                pts = [(x0, top(l, x0, z1), z1), (x1, top(l, x1, z1), z1), (x1, top(l, x1, z0), z0), (x0, top(l, x0, z0), z0)]
                m.face(pts, [(x * 1.25 + .5, 0.1 + 0.8 * ((z * 9) % 1) * .5) for x, _, z in pts], p)
            for (dk, di), (a, b) in (((1, 0), ((x0, z1), (x1, z1))), ((0, 1), ((x1, z1), (x1, z0))), ((0, -1), ((x0, z0), (x0, z1))), ((-1, 0), ((x1, z0), (x0, z0)))):
                other = level[k + dk, i + di]
                if other >= l: continue
                outside = not (1 <= k + dk <= nz and 1 <= i + di <= nx)
                for q in range(other, l):
                    f2 = rng.uniform(0.80, 1.04) * (0.94 if q % 2 else 1.02)
                    base = CRUST if outside else CUT
                    y0 = q * step if q or not outside else -0.03
                    hi = [(b[0], top(q + 1, b[0], b[1]) if q + 1 == l else (q + 1) * step, b[1]), (a[0], top(q + 1, a[0], a[1]) if q + 1 == l else (q + 1) * step, a[1])]
                    m.face([(a[0], y0, a[1]), (b[0], y0, b[1]), *hi], [(a[0] + a[1], .08), (a[0] + a[1] + c * 1.25, .08), (a[0] + a[1] + c * 1.25, .8), (a[0] + a[1], .8)], tinted(base, f2, f2 * 0.99, f2 * 0.97))
                    if m.fine and not outside:      # a trace of the chisel along the bed
                        nx_, nz_ = di * 0.0004, dk * 0.0004
                        m.face([(a[0] + nx_, y0 + 0.0002, a[1] + nz_), (b[0] + nx_, y0 + 0.0002, b[1] + nz_), (b[0] + nx_, y0 + 0.0022, b[1] + nz_), (a[0] + nx_, y0 + 0.0022, a[1] + nz_)], [(0, .1), (.02, .1), (.02, .2), (0, .2)], tinted(CUT, 0.60, 0.56, 0.52))
    # Natural rock around and turf behind
    for s in (1, -1):
        for j in range(4 if m.fine else 1): boulder(m, s * (w / 2 + 0.010 + 0.005 * (j % 2)), pz(0) + 0.016 + j * 0.034, 0.030 - 0.004 * j, CRUST, 560 + j + 10 * (s > 0), 0.010, 1.5 - 0.28 * j)
    grid(m, [[(x, y + (0.006 * wob((x, 1, z)) if y > 0 else 0), z) for x in np.linspace(w / 2 + 0.03, -w / 2 - 0.03, 9 if m.fine else 3)][::1] for y, z in ((-0.05, pz(0) - 0.11), (high * step * 0.60, pz(0) - 0.050), (high * step * 1.04, pz(0) - 0.004), (high * step * 1.06, pz(0) + 0.010))], TURF, np.linspace(0, 0.5, 9 if m.fine else 3), [0.05, 0.4, 0.7, 0.95])
    # A block between its trenches, levers, the sledge
    def block(x, z, t, y=0.0, k=1.0):
        with m.at(x, z, y, t): m.box(0.034 * k, 0.018 * k, 0.022 * k, tinted(CUT, 1.05, 1.03, 1.0), foot=0)
    block(-0.088, 0.066, 0.3); block(-0.050, 0.074, -0.1); block(-0.072, 0.070, 0.12, 0.018, 0.94); block(0.118, 0.056, -0.35)
    with m.at(0.046, 0.088, 0, -0.06):
        for s in (1, -1): m.bar((-0.034, 0.0030, s * 0.010), (0.034, 0.0030, s * 0.010), 0.0026, WOOD, sides=5); m.bar((0.034, 0.0030, s * 0.010), (0.044, 0.0080, s * 0.009), 0.0024, WOOD, 0.0018, sides=5)
        if m.fine:
            for x in (-0.024, 0.0, 0.024): m.bar((x, 0.0050, -0.014), (x, 0.0050, 0.014), 0.0016, WOOD, sides=4)
            for x in range(-4, 11): m.bar((x * 0.012, 0.0004, -0.017), (x * 0.012, 0.0004, 0.017), 0.0017, OLDWOOD, sides=4)
            for s in (1, -1): m.bar((0.044, 0.0080, s * 0.006), (0.122, 0.016, s * 0.007), 0.0006, ROPE, sides=3)
        m.box(0.044, 0.022, 0.024, tinted(CUT, 1.06, 1.04, 1.0), -0.004, 0.0066, 0)
        for i in range(3):
            for s in (1, -1): person(m, 0.072 + i * 0.020, s * 0.0095, ((0.94, 0.90, 0.80), (0.80, 0.66, 0.50))[(i + (s > 0)) % 2], math.pi / 2, "pull")
        person(m, -0.034, 0.0, (0.72, 0.52, 0.38), math.pi / 2, "pull")
    if m.fine:
        for k in range(12): boulder(m, rng.uniform(-0.13, 0.13), rng.uniform(0.036, 0.062), rng.uniform(0.0026, 0.0060), tinted(CUT, 0.95, 0.93, 0.9), 580 + k)
        mound(m, 0.090, 0.050, 0.020, 0.008, tinted(CUT, 0.96, 0.94, 0.9), 581, 0.6)
    for x, k, t in ((-0.060, 3, 2.9), (-0.012, 4, -2.6), (0.066, 3, 3.0)):
        i = int((x / w + 0.5) * nx)
        kk = min(max(k, 1), nz)
        person(m, px(i) + c / 2, pz(kk) - c / 2, (0.72, 0.52, 0.38), t, "dig", y=level[kk, i + 1] * step)
    for s in (0, 1): m.bar((-0.102 + s * 0.010, 0.004, 0.056), (-0.118 + s * 0.008, 0.030, 0.046), 0.0012, OLDWOOD, sides=3)


# --- on the water ---

def logboat(m, l, half, paint, sheer=0.5):
    """Hollowed trunk: round below, its rim thick, both ends drawn in"""
    n = 12 if m.fine else 4
    sec = [(-1.0, 0.0128), (-0.90, 0.0125), (-0.66, 0.0066), (0.0, 0.0044), (0.66, 0.0066), (0.90, 0.0125), (1.0, 0.0128)]
    out = [(1.0, 0.0128), (1.02, 0.0060), (0.66, -0.0060), (0.0, -0.0090), (-0.66, -0.0060), (-1.02, 0.0060), (-1.0, 0.0128)]
    def width(t): return half * max(0.10, 1 - abs(2 * t - 1) ** 3.2)
    def lift(t): return sheer * 0.010 * abs(2 * t - 1) ** 3
    for prof, f in ((out, 1.0), (sec, 0.72)):
        rows = [[((i / n - 0.5) * l, y + lift(i / n) * (1 if y > 0 else 0.6) + (0.004 * abs(2 * i / n - 1) ** 4 if y < 0.006 else 0), s * width(i / n)) for i in range(n + 1)] for s, y in prof]
        grid(m, rows[::-1] if prof is out else rows[::-1], tinted(paint, f, f, f), [i / n * l * 1.25 for i in range(n + 1)], [0.05 + 0.14 * k for k in range(7)], lambda q, c, p: (1 + 0.14 * math.sin(c * 2.3 + q),) * 3)


@work("fisher@0")
def fishers(m):
    """Logboat with two people, one at the net, one with a paddle; baskets for the catch"""
    logboat(m, 0.116, 0.0125, Paint("planks", (0.66, 0.50, 0.37)))
    person(m, -0.030, 0, (0.72, 0.52, 0.38), math.pi / 2, "sit", 0.032, 0.005); person(m, 0.022, 0, (0.86, 0.74, 0.56), 0.5, "pull", 0.032, 0.005)
    if m.fine:
        m.bar((-0.020, 0.030, 0.006), (-0.016, -0.004, 0.022), 0.0010, WOOD, sides=4); m.box(0.005, 0.010, 0.0012, WOOD, -0.0158, -0.010, 0.023, bottom=True)
        basket(m, 0.002, 0.001, 0.0060, 0.005, full=(0.72, 0.76, 0.80)); basket(m, -0.012, -0.001, 0.0052, 0.005, full=(0.72, 0.76, 0.80))
        m.sheet((0.024, 0.014, 0.011), (0.040, 0.014, 0.011), (0.052, -0.002, 0.026), (0.018, -0.002, 0.026), Paint("wattle", (0.80, 0.74, 0.60))); m.sheet((0.018, -0.002, 0.026), (0.052, -0.002, 0.026), (0.040, 0.014, 0.011), (0.024, 0.014, 0.011), Paint("wattle", (0.60, 0.55, 0.45)))


@work("catch@0")
def weir(m):
    """Two long fences of wattle that lead the fish into a pound, with baskets to lift them out"""
    def fence(pts, h=0.026):
        hurdle(m, pts, h, tinted(WATTLE, 0.86, 0.82, 0.76))
    fence([(-0.110, 0.066), (-0.074, 0.046), (-0.040, 0.026), (-0.010, 0.006)]); fence([(0.110, 0.066), (0.074, 0.046), (0.040, 0.026), (0.010, 0.006)])
    fence([(-0.010, 0.006), (-0.030, -0.012), (-0.028, -0.036), (0.000, -0.050), (0.028, -0.036), (0.030, -0.012), (0.010, 0.006)])
    m.bar((-0.052, 0.018, -0.030), (0.052, 0.018, -0.030), 0.0020, LOG, sides=4)
    for s in (1, -1): m.bar((s * 0.046, FOOT, -0.030), (s * 0.046, 0.030, -0.030), 0.0022, LOG, sides=5)
    person(m, -0.034, -0.030, (0.72, 0.52, 0.38), 1.5, "pull", y=0.019)
    if m.fine:
        for x, z, t in ((0.040, -0.006, 0.4), (-0.052, 0.014, -0.5)):       # traps of wicker, mouth to the stream
            with m.at(x, z, 0.004, t): m.bar((-0.012, 0, 0), (0.010, 0, 0), 0.0052, REED, 0.0026, sides=8)


# --- strongholds, goods, building sites ---

def garrison_hut(m, r, seed):
    """A round house of few triangles, as there are several of them"""
    m.lathe([(r * 0.98, FOOT), (r * 0.96, 0.018)], 12 if m.fine else 6, DAUB)
    thatch_round(m, r * 2.5, r * 2.5, 0.014, r * 1.05, sides=14, seed=seed, thick=0.007, moss=0.5, steps=4, sooty=False)
    door(m, 0, r * 0.97, 0, 0.012, 0.015, sill=False)


@work("fort@0")
def large_ring_fort(m):
    with m.at(scale=1.34): ring_fort(m)


def ring_fort(m):
    """Bank with a palisade on it, a tower by the gate, the round houses of the garrison"""
    n = 11
    r = 0.094
    a0, a1 = 0.20, 2 * math.pi - 0.20
    pts = [(math.sin(a) * r, math.cos(a) * r) for a in [a0 + (a1 - a0) * i / n for i in range(n + 1)]]
    k = 12
    if m.fine:
        ring = [[(math.sin(t) * q, y, math.cos(t) * q) for t in [0.26 + (2 * math.pi - 0.52) * i / k for i in range(k + 1)]] for q, y in ((0.122, -0.012), (0.110, 0.008), (0.098, 0.014), (0.090, 0.013), (0.078, -0.002))]
        wob = Wobble(601, 0.03)
        grid(m, ring, GRASSY, [i / k * 1.0 for i in range(k + 1)], [0.02, 0.4, 0.8, 0.9, 0.2], lambda q, c, p: (1 + 0.2 * wob(p),) * 3)
    from strong import stakes
    for i, ((x0, z0), (x1, z1)) in enumerate(zip(pts, pts[1:])):
        with m.at((x0 + x1) / 2, (z0 + z1) / 2, 0, math.atan2(-(z1 - z0), x1 - x0) + math.pi): stakes(m, math.hypot(x1 - x0, z1 - z0), 0.046, 0, 0, 0.0056, seed=602 + i, tall=0.07, sides=4)
    ground_patch(m, 0.078, SOIL, seed=620, squash=1.0)
    for x, z, rr, s in ((-0.036, -0.024, 0.028, 621), (0.032, -0.036, 0.026, 622)):
        with m.at(x, z, 0, math.atan2(-x, -z + 0.02) * 0.6): garrison_hut(m, rr, s)
    with m.at(0.046, 0.050, 0, 0, 0.72): watch(m, 0.100, seed=624, mound=0.004, grass=SOIL)
    for s in (1, -1): m.bar((s * 0.020, FOOT, 0.094), (s * 0.019, 0.062, 0.094), 0.0040, LOG, sides=6)
    m.bar((-0.026, 0.058, 0.094), (0.026, 0.058, 0.094), 0.0034, LOG, sides=6); cloth_strip(m, 0, 0.057, 0.0980, 0.016, 0.022)
    hearth(m, -0.030, 0.030, 0.010); person(m, -0.010, 0.072, (0.62, 0.44, 0.32), 0); person(m, -0.014, 0.036, (0.72, 0.52, 0.38), 2.5)


@work("wagon@0")
def ox_cart(m):
    if m.far: m.box(0.040, 0.016, 0.022, STRAW, 0, 0.008, 0)
    else: cart(m, 0, 0, 0)


@work("material@0")
def supplies(m):
    """Trunks with their bark off, boulders, a basket of clay, bundles of reed: what a house or a wall needs"""
    for i in range(7):
        row, k = (0, i) if i < 4 else (1, i - 4 + 0.5)
        o = m.rng.uniform(-0.006, 0.006)
        m.bar((-0.094 + o, 0.0044 + row * 0.0076, -0.018 + k * 0.0094), (-0.002 + o, 0.0044 + row * 0.0076, -0.018 + k * 0.0094), 0.0046, tinted(FRESH, *(3 * [m.rng.uniform(0.84, 1.04)])), 0.0038, sides=6 if m.fine else 4)
    for i, (x, z, r) in enumerate(((0.024, -0.026, 0.011), (0.044, -0.030, 0.012), (0.034, -0.012, 0.009), (0.060, -0.018, 0.009), (0.040, -0.024, 0.009))): boulder(m, x, z, r, STONE, 631 + i, 0.010 if i == 4 else 0)
    mound(m, 0.052, 0.022, 0.024, 0.016, Paint("dirt", (0.84, 0.62, 0.44)), 636)
    for i in range(3): m.bar((0.008, 0.005 + 0.007 * (i // 2), 0.016 + i % 2 * 0.011), (0.008 + 0.002 * i, 0.005 + 0.007 * (i // 2), 0.050 + i % 2 * 0.006), 0.0056, STRAW, 0.0048, sides=6)
    basket(m, 0.030, 0.008); person(m, 0.040, 0.042, (0.74, 0.55, 0.40), 2.9, "dig")
