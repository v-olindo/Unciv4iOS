"""What stands between the houses of a town of the first era, and the scaffold around whatever is being built. Goes into Buildings.bin: see build.py."""
import math
import numpy as np
from mesh import Paint, FOOT, NATION1, NATION2
from forms import *
from first import CHALK, EARTHEN, OCHRE, REDMUD, PALM, ROPE, awning, granary, mud_wall, roundhouse
from strong import CLOTH, CLOTH2, GREYSTONE, cloth_strip, guard, shield, standard, watch
from country import BONE, EARTH, FRESH, HAY, MEAT, RAWHIDE, SOIL, STONE, STRAW, TURF, boulder, draw_well, ground_patch, haystack, mound, person, sheaves

MODELS = {}


def model(*names):
    def register(make):
        for name in names: MODELS[name] = make
        return make
    return register


def menhir(m, x, z, h, w, seed=1, turn=0.0, lean=0.04, paint=STONE, y=0.0):
    """Upright stone, rough all over"""
    with m.at(x, z, y, turn):
        n = 9 if m.fine else 5
        wob = Wobble(seed, w * 0.9)
        ts = (-0.12, 0.10, 0.45, 0.78, 0.94, 1.0) if m.fine else (-0.1, 0.9, 1.0)
        rows = []
        for t in ts:
            k = 1.0 - 0.24 * max(0, t) ** 2 if t < 0.9 else 0.62 if t < 1 else 0.12
            rows.append([(math.sin(a) * w * k * (1 + 0.16 * wob((math.sin(a) * w, t * h, math.cos(a) * w))) + lean * h * max(0, t), t * h, math.cos(a) * w * 0.56 * k * (1 + 0.16 * wob((math.sin(a) * w, t * h, math.cos(a) * w)))) for a in [2 * math.pi * (i % n) / n for i in range(n + 1)]])
        grid(m, rows, paint, [i / n * 0.24 for i in range(n + 1)], [0.05 + 0.9 * max(0, t) for t in ts], lambda q, c, p: (lambda f: (f, f, f * 0.98))((1 + 0.30 * wob(p * 1.3)) * (0.78 if q < 2 else 1)), wrap=True)


@model("common/monument@0", "touch/stage@0")
def ring_of_stones(m):
    """Stones set upright in a ring around the tallest, where people gather"""
    ground_patch(m, 0.066, SOIL, seed=701, squash=1.0)
    for i in range(8):
        a = i * math.pi / 4 + 0.39
        menhir(m, math.sin(a) * 0.050, math.cos(a) * 0.050, 0.030 + 0.007 * ((i * 5) % 3), 0.0088, 702 + i, a, 0.03 * (-1) ** i)
    menhir(m, 0, -0.004, 0.080, 0.0125, 712, 0.2, 0.02)
    m.box(0.022, 0.006, 0.013, STONE, 0, 0, 0.020)
    cloth_strip(m, 0, 0.060, 0.0085, 0.010, 0.018)
    person(m, 0.018, 0.034, (0.90, 0.84, 0.70), 3.4); person(m, -0.014, 0.038, (0.70, 0.50, 0.36), 3.0, "sit")


@model("Egypt/monument@0")
def benben(m):
    """Mound of the beginning under a pointed stone, with pennants on masts before it"""
    ground_patch(m, 0.056, SOIL, seed=716, squash=1.0)
    top = mud_block(m, 0.062, 0.062, 0.024, EARTHEN, seed=717, power=14, batter=0.18, lip=0.003, sunk=0.002)
    pink = Paint("rock", (1.04, 0.78, 0.66))
    m.bar((0, top - 0.002, 0), (0, top + 0.056, 0), 0.0112, pink, 0.0082, sides=4); m.bar((0, top + 0.056, 0), (0, top + 0.068, 0), 0.0084, Paint("metal", (1.0, 0.80, 0.36)), 0.0004, sides=4)
    for s in (1, -1): m.bar((s * 0.024, FOOT, 0.040), (s * 0.024, 0.092, 0.040), 0.0016, PALM, 0.0011, sides=5); cloth_strip(m, s * 0.024 + 0.008, 0.090, 0.0405, 0.014, 0.020)
    jar(m, 0.036, 0.018, 0.012); person(m, 0.006, 0.044, (0.98, 0.95, 0.88), 3.0)


@model("SubSaharan/monument@0", "Oceania/monument@0", "NorthAmerica/monument@0")
def carved_posts(m):
    """Ancestors carved from trunks, painted, in a half circle"""
    ground_patch(m, 0.060, SOIL, seed=721, squash=0.9)
    for i, (x, z, h) in enumerate(((-0.044, 0.004, 0.052), (-0.024, -0.016, 0.066), (0.0, -0.024, 0.084), (0.024, -0.016, 0.066), (0.044, 0.004, 0.052))):
        wood = tinted(LOG, *((1.5, 1.05, 0.80) if i % 2 else (1.25, 1.10, 0.95)))
        m.lathe([(0.0058, FOOT), (0.0052, h * 0.26), (0.0074, h * 0.32), (0.0056, h * 0.46), (0.0078, h * 0.54), (0.0080, h * 0.70), (0.0056, h * 0.75), (0.0076, h * 0.82), (0.0072, h * 0.95), (0, h)] if m.fine else [(0.006, FOOT), (0.007, h * 0.9), (0, h)], 9, wood, x, 0, z)
        if m.fine:
            for s in (1, -1): m.lathe([(0, h * 0.865), (0.0017, h * 0.885), (0, h * 0.905)], 5, BONE, x + s * 0.0030, 0, z + 0.0064); m.bar((x + s * 0.0076, h * 0.68, z), (x + s * 0.0050, h * 0.50, z + 0.0060), 0.0017, wood, sides=4)
            round_ = Paint("cloth", (1, 1, 1), NATION1 if i % 2 == 0 else NATION2)
            m.lathe([(0.0084, h * 0.72), (0.0080, h * 0.755)], 9, round_, x, 0, z)
    hearth(m, 0, 0.018, 0.009); person(m, 0.020, 0.022, (0.84, 0.44, 0.24), 3.6, "sit"); person(m, -0.020, 0.024, (0.90, 0.80, 0.60), 2.7, "sit")


@model("NearEast/monument@0", "SouthAsia/monument@0", "EastAsia/monument@0", "Andes/monument@0", "Mesoamerica/monument@0")
def painted_stele(m):
    """Slab with pictures in bands on a low terrace, offerings before it"""
    ground_patch(m, 0.056, SOIL, seed=726, squash=1.0)
    for i, (w, y) in enumerate(((0.072, 0.0), (0.056, 0.007))): m.box(w, 0.0075, w * 0.8, tinted(STONE, 0.96 + 0.06 * i, 0.95 + 0.06 * i, 0.94 + 0.06 * i), 0, y, 0, foot=FOOT if i == 0 else None)
    menhir(m, 0, -0.006, 0.064, 0.0165, 727, 0, 0.0, tinted(STONE, 0.92, 0.84, 0.76), 0.014)
    if m.fine:
        for k in range(4):
            y = 0.024 + k * 0.011
            m.sheet((-0.0110, y, 0.0056), (0.0110, y, 0.0056), (0.0108, y + 0.0070, 0.0052), (-0.0108, y + 0.0070, 0.0052), Paint("plaster", ((0.72, 0.30, 0.20), (0.94, 0.84, 0.64), (0.30, 0.46, 0.50), (0.94, 0.84, 0.64))[k]))
    for x, h in ((-0.016, 0.012), (0.016, 0.014), (0.024, 0.010)): jar(m, x, 0.018, h, 0.0145)
    for s in (1, -1): standard(m, s * 0.034 - 0.006, 0.026, 0.072, 0.012)
    person(m, 0.004, 0.040, (0.84, 0.34, 0.24), 3.1)


@model("America/monument@0")
def cairn(m):
    """Mast with the nation's colours on a heap of field stones"""
    ground_patch(m, 0.050, SOIL, seed=731, squash=1.0)
    rng = np.random.default_rng(732)
    for k, (r, y, n) in enumerate(((0.026, 0.002, 9), (0.016, 0.010, 6), (0.006, 0.018, 3))):
        for i in range(n): a = 2 * math.pi * i / n + k; boulder(m, math.sin(a) * r, math.cos(a) * r, rng.uniform(0.008, 0.0105), STONE, 733 + i + 10 * k, y)
    m.bar((0, FOOT, 0), (0, 0.120, 0), 0.0022, FRESH, 0.0014, sides=6); cloth_strip(m, 0.0155, 0.118, 0.001, 0.028, 0.019); person(m, 0.022, 0.034, (0.44, 0.44, 0.52), 3.4)


@model("common/granary@0")
def great_store(m):
    """The town's own store: a long house on posts, round ones beside it, carts unloading"""
    ground_patch(m, 0.104, SOIL, seed=741, squash=0.8)
    w, d, lift = 0.110, 0.050, 0.022
    with m.at(-0.014, -0.022):
        for i in range(4):
            for s in (1, -1):
                x, z = ((i / 3) - 0.5) * w * 0.88, s * d * 0.36
                m.bar((x, FOOT, z), (x, lift, z), 0.0030, LOG, sides=6)
                if m.fine: m.lathe([(0.0066, lift - 0.0046), (0.0062, lift - 0.0028), (0, lift - 0.0020)], 8, ROUGH, x, 0, z)
        m.box(w * 1.04, 0.0035, d * 1.10, WOOD, 0, lift, 0, bottom=True)
        with m.at(y=lift + 0.003):
            if m.fine:
                for a, b in (((-w / 2, d / 2), (w / 2, d / 2)), ((w / 2, -d / 2), (-w / 2, -d / 2)), ((w / 2, d / 2), (w / 2, -d / 2)), ((-w / 2, -d / 2), (-w / 2, d / 2))): m.sheet((a[0], 0, a[1]), (b[0], 0, b[1]), (b[0], 0.030, b[1]), (a[0], 0.030, a[1]), WATTLE)
                for i in range(6): m.bar(((i / 5 - 0.5) * w, 0, d / 2 + 0.001), ((i / 5 - 0.5) * w, 0.030, d / 2 + 0.001), 0.0020, LOG, sides=5)
            else: m.walls(m.ring(w, d), 0, 0.030, WATTLE)
            door(m, 0, d / 2 + 0.001, 0, 0.016, 0.022, leaf=WOOD)
            thatch_gable(m, w * 1.16, d * 1.62, 0.028, 0.046, seed=742, parts=8, thick=0.010, moss=0.3)
            ridge_sticks(m, w, 0.078, 9, 0.014)
        ladder(m, (0, 0, d / 2 + 0.018), (0, lift + 0.003, d / 2 + 0.003), 0.012, 4)
    for x, z, s in ((0.066, -0.026, 743), (0.082, 0.010, 744)):
        with m.at(x, z): m.lathe([(0.017, FOOT), (0.0175, 0.006), (0.0195, 0.022), (0.018, 0.034)], 14 if m.fine else 7, DAUB); thatch_round(m, 0.056, 0.056, 0.031, 0.030, sides=14, thick=0.008, seed=s, moss=0.1)
    if m.fine: mound(m, 0.030, 0.032, 0.015, 0.011, Paint("plaster", (0.94, 0.72, 0.34)), 745)
    sheaves(m, -0.050, 0.036, 8, 746, 0.2); jar(m, 0.052, 0.034, 0.016); jar(m, 0.061, 0.030, 0.013)
    for x, z, c, t, p in ((0.012, 0.030, (0.84, 0.72, 0.52), 2.6, "dig"), (-0.018, 0.034, (0.66, 0.46, 0.34), 3.0, "carry"), (-0.080, 0.030, (0.62, 0.44, 0.32), 1.0, "stand")): person(m, x, z, c, t, p)


@model("touch/watchtower@0")
def lookout(m): watch(m, 0.130, seed=751, mound=0.010, grass=SOIL)


@model("touch/well@0", "touch/fountain@0")
def town_well(m):
    ground_patch(m, 0.056, SOIL, seed=753, squash=1.0)
    with m.at(0.020, 0): draw_well(m)
    for x, z, h in ((0.050, 0.018, 0.014), (0.056, 0.006, 0.012)): jar(m, x, z, h)
    person(m, 0.026, 0.032, (0.78, 0.36, 0.24), 3.0); person(m, 0.060, 0.028, (0.92, 0.84, 0.66), -1.2, "carry")


@model("touch/stalls@0", "touch/bazaar@0")
def barter(m):
    """Skins and cloths held up by poles for shade, goods spread on mats"""
    ground_patch(m, 0.084, SOIL, seed=756, squash=0.72)
    goods = (Paint("plaster", (0.94, 0.72, 0.34)), Paint("rubble", (0.80, 0.34, 0.22)), Paint("rubble", (0.62, 0.72, 0.36)))
    for i, (x, z, t, c) in enumerate(((-0.050, -0.018, 0.25, RAWHIDE[0]), (0.000, -0.028, 0.0, CLOTH), (0.050, -0.018, -0.25, RAWHIDE[2]))):
        with m.at(x, z, 0, t):
            for a in (1, -1): m.bar((a * 0.018, -0.01, 0.011), (a * 0.018, 0.030, 0.011), 0.0013, OLDWOOD, sides=4); m.bar((a * 0.018, -0.01, -0.012), (a * 0.018, 0.024, -0.012), 0.0013, OLDWOOD, sides=4)
            q = [(-0.021, 0.0285, 0.016), (0.021, 0.0285, 0.016), (0.021, 0.0245, -0.015), (-0.021, 0.0245, -0.015)]
            m.face(q, [(0, 0), (.06, 0), (.06, 1), (0, 1)], c); m.face(q[::-1], [(0, 0), (.06, 0), (.06, 1), (0, 1)], tinted(c, .6, .6, .6))
            if m.fine: m.box(0.032, 0.0010, 0.018, REED, 0, 0.0016, 0.004); [basket(m, -0.010 + k * 0.010, 0.004, 0.0046, 0.0026, full=goods[(i + k) % 3].color) for k in range(3)]
            person(m, 0.006, -0.008, ((0.66, 0.46, 0.34), (0.86, 0.76, 0.58), (0.46, 0.46, 0.60))[i], 0.0, "sit")
    for x, z, c, t, p in ((-0.030, 0.022, (0.78, 0.36, 0.24), 2.8, "stand"), (0.014, 0.018, (0.90, 0.84, 0.70), 3.4, "stand"), (0.048, 0.026, (0.60, 0.42, 0.30), 2.2, "carry")): person(m, x, z, c, t, p)
    for x, z, h in ((-0.012, 0.030, 0.014), (-0.002, 0.034, 0.016), (0.008, 0.032, 0.012)): jar(m, x, z, h)


@model("touch/garden@0", "touch/park@0")
def beds(m):
    """Beds of beans and cabbages behind hurdles"""
    ground_patch(m, 0.074, EARTH, seed=761, squash=0.74)
    hurdle(m, [(-0.072, 0.046), (-0.074, -0.044), (0.072, -0.046), (0.074, 0.044), (0.020, 0.048)], 0.014)
    green = Paint("foliage", (0.72, 0.92, 0.46))
    rng = np.random.default_rng(762)
    for r in range(5):
        x = -0.054 + r * 0.027
        m.box(0.015, 0.0036, 0.074, tinted(EARTH, 0.82, 0.80, 0.78), x, 0.0016, -0.002)
        for k in range(7 if m.fine else 2):
            z = -0.034 + k * (0.0108 if m.fine else 0.05)
            f = rng.uniform(0.75, 1.25)
            if r % 2: m.lathe([(0.0046, 0.004), (0.0058, 0.0075), (0.0026, 0.0105), (0, 0.0108)], 6, tinted(green, f, f, f * 1.1), x, 0, z, turn=k)
            else: m.lathe([(0.0050, 0.004), (0.0042, 0.012), (0, 0.021)], 6, tinted(green, f * 0.86, f, f * 0.7), x, 0, z, turn=k)
    person(m, 0.013, 0.020, (0.84, 0.70, 0.50), 0.3, "dig"); basket(m, 0.014, 0.034)


@model("touch/shrine@0", "touch/graveyard@0")
def barrow(m):
    """Chamber of great stones under turf"""
    mound(m, 0, -0.016, 0.066, 0.034, TURF, 766, 0.84, 0.10)
    for s in (1, -1): menhir(m, s * 0.016, 0.036, 0.034, 0.0095, 767 + s, 0.1 * s, 0.0); menhir(m, s * 0.034, 0.030, 0.024, 0.0085, 770 + s, 0.4 * s, 0.05 * s)
    m.box(0.022, 0.034, 0.002, HOLE, 0, 0, 0.0285); boulder(m, 0, 0.032, 0.026, STONE, 772, 0.033, 0.42)
    for x, z, h in ((-0.060, 0.030, 0.026), (0.062, 0.034, 0.032)): menhir(m, x, z, h, 0.0080, int(774 + x * 100), x * 6)
    jar(m, 0.006, 0.050, 0.011); person(m, -0.022, 0.056, (0.92, 0.86, 0.74), 2.6)


# --- building sites, of every era until there is steel ---

@model("life/scaffold")
def scaffold(m):
    """One bay, 0.12 wide and 0.09 high, repeated along a wall and upwards; the wall is behind it. Of pale new wood, so that it is seen that something is being built."""
    pale = tinted(FRESH, 1.16, 1.10, 1.0)
    r = 0.0034
    m.bar((-0.060, -0.004, 0.030), (-0.060, 0.099, 0.030), r, pale, r * 0.86, sides=5 if m.fine else 3)
    m.box(0.126, 0.0042, 0.034, pale, 0, 0.083, 0.014, bottom=True)
    m.bar((-0.066, 0.096, 0.031), (0.066, 0.097, 0.031), 0.0021, pale, sides=4 if m.fine else 3)
    if m.far: return
    m.bar((0.0, -0.004, 0.031), (0.0, 0.097, 0.031), r * 0.9, tinted(pale, 0.9, 0.9, 0.88), sides=5)
    m.bar((-0.066, 0.044, 0.032), (0.066, 0.044, 0.032), 0.0022, pale, sides=4); m.bar((-0.058, 0.004, 0.034), (-0.002, 0.082, 0.034), 0.0021, tinted(pale, 0.86, 0.84, 0.80), sides=4)
    for x in (-0.060, 0.0):
        for y in (0.044, 0.081): m.box(0.0085, 0.0034, 0.0095, ROPE, x, y - 0.0017, 0.0305, bottom=True)
        m.bar((x, 0.0815, 0.033), (x, 0.0815, -0.004), 0.0020, pale, sides=4)
    ladder(m, (0.034, 0.000, 0.050), (0.030, 0.096, 0.032), 0.013, 9)
    person(m, -0.030, 0.014, (0.78, 0.40, 0.26), 2.8, "dig", 0.036, 0.0874)


@model("life/pile")
def supplies(m):
    """Bright new timber, squared stone, a heap of sand, people at work: laid out before anything stands"""
    pale = tinted(FRESH, 1.10, 1.06, 1.0)
    for i in range(7):
        row, k = (0, i) if i < 4 else (1, i - 4 + 0.5)
        m.box(0.084, 0.0078, 0.0078, tinted(pale, *(3 * [m.rng.uniform(0.84, 1.06)])), -0.052 + m.rng.uniform(-0.005, 0.005), 0.0082 * row, -0.014 + k * 0.0094)
    for i, (x, y, z) in enumerate(((0.012, 0, -0.016), (0.030, 0, -0.018), (0.048, 0, -0.014), (0.020, 0.011, -0.017), (0.040, 0.011, -0.016))): m.box(0.016, 0.0108, 0.013, tinted(STONE, *(3 * [1.06 + 0.07 * (i % 2)])), x, y, z, turn=0.08 * (-1) ** i)
    mound(m, 0.050, 0.020, 0.021, 0.015, Paint("plaster", (0.94, 0.74, 0.50)), 781)
    for s in (1, -1): m.bar((-0.020 + s * 0.016, 0, 0.018), (-0.020 + s * 0.009, 0.015, 0.018), 0.0014, WOOD, sides=4)
    m.bar((-0.044, 0.016, 0.018), (0.004, 0.016, 0.018), 0.0030, pale, sides=5)
    person(m, -0.014, 0.028, (0.86, 0.74, 0.54), 3.1, "dig"); person(m, 0.030, 0.026, (0.70, 0.46, 0.32), 1.6, "dig"); person(m, 0.004, 0.002, (0.50, 0.44, 0.52), 0.4, "carry")


@model("life/pegs")
def pegged_out(m):
    """Where something will stand: turned earth, pegs and a cord, the first trench. 0.10 by 0.10, stretched to measure"""
    m.sheet((-0.056, 0.0030, 0.056), (0.056, 0.0030, 0.056), (0.056, 0.0030, -0.056), (-0.056, 0.0030, -0.056), tinted(SOIL, 1.04, 0.98, 0.92))
    pale = tinted(FRESH, 1.16, 1.10, 1.0)
    c = [(-0.050, -0.050), (0.050, -0.050), (0.050, 0.050), (-0.050, 0.050)]
    for (x0, z0), (x1, z1) in zip(c, c[1:] + c[:1]):
        m.bar((x0, -0.02, z0), (x0, 0.030, z0), 0.0024, pale, 0.0018, sides=5 if m.fine else 3)
        m.bar((x0, 0.022, z0), (x1, 0.022, z1), 0.0009, BONE, sides=3)
        m.bar((x0 * 0.9, 0.0042, z0 * 0.9), (x1 * 0.9, 0.0042, z1 * 0.9), 0.0030, tinted(EARTH, 0.72, 0.68, 0.64), sides=4)
