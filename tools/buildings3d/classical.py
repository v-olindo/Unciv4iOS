"""Towns of the Classical era, "Culture/what@=1": used in era 1 only. Each culture has a Kit that says how it builds; plans, walls and public buildings are made from it,
palaces are composed one by one. Tents of the steppe, longhouses, and the houses of Oceania stay as they are in the first era. Sources: docs/ios-port/Buildings.md."""
import copy
import functools
import math
import numpy as np
from mesh import Paint, FOOT, WALL, ROOF, PLAIN, NATION1, NATION2
from forms import *
import first
import strong
import town
from first import CHALK, EARTHEN, REDMUD, PALMTHATCH, ICHU, awning, bark_house, bent_roof, cart, felt_tent, granary, mud_wall, roundhouse, round_hut, stone_chimney, steps_up
from strong import CLOTH, CLOTH2, PAINTED, blocks, cloth_strip, guard, leaves, shield, skirt, stakes, standard, mud_rampart
from town import LACQUER
# Written as vertices, not modelled in Blender, and so not shipped: see docs/ios-port/Buildings.md. Its plans and measures are what the Blender models are to follow.
# A culture's second era changes its look in the game as soon as there is a "Culture/palace@=1".
SHIPPED = False

from country import BONE, EARTH, FRESH, SOIL, STONE, TURF, boulder, draw_well, ground_patch, mound, person

MODELS = {}
GOLD = Paint("metal", (0.96, 0.74, 0.32))
WATER = Paint("pool", (0.80, 1.0, 1.02))
MARBLE = Paint("marble", (1.04, 1.01, 0.95))
LEAF = Paint("foliage", (0.60, 0.80, 0.42))


def model(*names):
    def register(make):
        for name in names: MODELS[name] = make
        return make
    return register


class Kit:
    """How a culture builds"""
    def __init__(self, culture, wall, roof, kind, rise=0.5, over=0.009, base=None, upper=None, trim=WOOD, storey=0.037, bands=(), beams=0, win=(0.010, 0.012), lip=0.007, thick=0.005, court=None, shutters=False, yard="pool", tree="round", frame=False, salient=False, chimney=False):
        self.culture, self.wall, self.roof, self.kind, self.rise, self.over, self.base, self.upper, self.trim = culture, wall, roof, kind, rise, over, base, upper or wall, trim
        self.storey, self.bands, self.beams, self.win, self.lip, self.thick, self.court, self.shutters = storey, bands, beams, win, lip, thick, court or SOIL, shutters
        self.yard, self.tree, self.frame, self.salient, self.chimney = yard, tree, frame, salient, chimney


def flat_top(m, k, w, d, y):
    """Parapet, and the roof a little below its rim"""
    m.walls(m.ring(w, d), y, y + k.lip, k.upper)
    o, i = m.ring(w, d), m.ring(w - 0.008, d - 0.008)
    for a in range(4): b = (a + 1) % 4; m.sheet((o[a][0], y + k.lip, o[a][1]), (o[b][0], y + k.lip, o[b][1]), (i[b][0], y + k.lip, i[b][1]), (i[a][0], y + k.lip, i[a][1]), tinted(k.upper, 1.06, 1.05, 1.03))
    if m.fine:
        for a in range(4): b = (a + 1) % 4; m.sheet((i[b][0], y + 0.001, i[b][1]), (i[a][0], y + 0.001, i[a][1]), (i[a][0], y + k.lip, i[a][1]), (i[b][0], y + k.lip, i[b][1]), tinted(k.upper, 0.9, 0.88, 0.86))
    clay = Paint("plaster", (0.94, 0.84, 0.68))
    if m.far: return m.cover(i, y + k.lip * 0.9, clay)
    inner = m.ring(w - 0.026, d - 0.026)
    for a in range(4): b = (a + 1) % 4; m.sheet((i[a][0], y + 0.001, i[a][1]), (i[b][0], y + 0.001, i[b][1]), (inner[b][0], y + 0.001, inner[b][1]), (inner[a][0], y + 0.001, inner[a][1]), clay)
    m.cover(inner, y + 0.001, clay); roof_life(m, k, w - 0.018, d - 0.018, y + 0.001)


def roof_life(m, k, w, d, y):
    """What lies about on a flat roof: the head of the stairs, mats, fruit spread to dry, jars"""
    if w < 0.036 or d < 0.022 or k.yard is None: return
    rng = np.random.default_rng(int(w * 7919 + d * 104729 + y * 1299709))
    s = 1 if rng.random() < 0.5 else -1
    m.box(0.013, 0.012, 0.012, k.upper, s * (w / 2 - 0.008), y, -d / 2 + 0.008); m.box(0.008, 0.009, 0.0008, HOLE, s * (w / 2 - 0.008), y, -d / 2 + 0.0145)
    spread = [Paint("cloth", c) for c in ((0.78, 0.30, 0.20), (0.94, 0.70, 0.30), (0.62, 0.34, 0.22), (0.96, 0.90, 0.74), (0.36, 0.48, 0.60))]
    for i in range(1 + int(w > 0.06) + int(d > 0.05)):
        mw, md = rng.uniform(0.012, 0.019), rng.uniform(0.009, 0.014)
        m.box(mw, 0.0009, md, spread[rng.integers(5)], rng.uniform(-1, 1) * max(0, w / 2 - mw * 0.7) * 0.8 - s * 0.004, y, rng.uniform(-0.1, 1) * max(0, d / 2 - md * 0.7), turn=rng.uniform(-0.25, 0.25))
    jar(m, -s * (w / 2 - 0.004), -d / 2 + 0.006, 0.010, y)


def roof(m, k, w, d, y, seed=1, rise=None):
    """Over a block whose ridge runs along x"""
    up = (rise or k.rise) * min(w, d) / 2
    if k.kind == "flat": return flat_top(m, k, w, d, y)
    if d > w and k.kind in ("gable", "thatch", "swept"):
        with m.at(turn=math.pi / 2): return roof(m, k, d, w, y, seed, rise)
    if k.kind == "gable": m.gable(w, d, y, up, k.roof, k.upper, k.over, end=k.over * 0.8, thick=k.thick)
    elif k.kind == "hip": m.hip(w, d, y, up, k.roof, k.over, thick=k.thick)
    elif k.kind == "thatch":
        for s in (1, -1): gable_wall(m, w, d, y, up * 0.90, k.upper, s * w / 2)
        thatch_gable(m, w + 0.014, d * 1.26, y - 0.004, up + 0.008, paint=k.roof, seed=seed, parts=6, thick=0.010, moss=0.35, flare=0.002)
        ridge_sticks(m, w, y + up + 0.002, 8, 0.011)
    elif k.kind == "barrel": bent_roof(m, w, d, y - 0.002, up, seed)
    elif k.kind == "swept":     # straight slopes of grey tiles with heavy ridges that turn up a little at their ends
        m.gable(w, d, y, up, k.roof, k.upper, k.over, end=0.007, thick=0.006, ridge=False)
        if m.fine:
            m.box(w + 0.014, 0.0052, 0.0052, tinted(k.roof, 0.72, 0.72, 0.74), 0, y + up - 0.001, 0)
            for s in (1, -1): m.box(0.006, 0.0085, 0.0056, tinted(k.roof, 0.66, 0.66, 0.68), s * (w / 2 + 0.006), y + up - 0.001, 0)
            for s in (1, -1):
                for q in (1, -1): m.bar((s * (w / 2 + 0.004), y + up, 0), (s * (w / 2 + 0.004), y - up * 0.16, q * (d / 2 + k.over * 0.9)), 0.0022, tinted(k.roof, 0.74, 0.74, 0.76), sides=4)
    return y + up


def openings(m, k, w, d, y, bays, doors=(), seed=1, back=True):
    """Windows in each bay, doors in some, front and back"""
    if m.far:
        for b in doors: x = ((b + 0.5) / bays - 0.5) * w; m.box(0.012, 0.024, 0.0015, HOLE, x, y, d / 2)
        return
    for side in (1, -1) if back else (1,):
        with m.at(turn=0 if side > 0 else math.pi):
            for b in range(bays):
                x = ((b + 0.5) / bays - 0.5) * w
                if side > 0 and b in doors: door(m, x, d / 2 + 0.0006, 0, 0.015, k.storey * 0.70, y=y, frame=k.trim, leaf=WOOD, sill=y == 0)
                else:
                    window(m, x, d / 2 + 0.0006, y + k.storey * 0.42, 0, k.win[0], k.win[1], k.trim)
                    if k.shutters: [m.box(0.0045, k.win[1], 0.0012, PAINTED, x + s * (k.win[0] / 2 + 0.0034), y + k.storey * 0.42, d / 2 + 0.0008) for s in (1, -1)]


def unit(m, k, w, d, floors=1, x=0.0, z=0.0, turn=0.0, bays=None, doors=(0,), portico=False, balcony=False, seed=1, rise=None, top=True, y=0.0):
    """One block: footing, walls by storey, openings, string courses, perhaps a portico or a balcony, roof. Returns its height to the eaves"""
    with m.at(x, z, y, turn):
        h = floors * k.storey
        bays = bays or max(1, int(round(w / 0.036)))
        for f in range(floors): m.walls(m.ring(w, d), f * k.storey, (f + 1) * k.storey, k.wall if f == 0 else k.upper, below=-FOOT if f == 0 and y == 0 else 0)
        if k.base and (m.fine or k.culture == "Mesoamerica"): m.box(w + 0.005, k.storey * 0.22, d + 0.005, k.base, foot=FOOT if y == 0 else 0)
        for f in range(floors): openings(m, k, w, d, f * k.storey, bays, doors if f == 0 else ((bays // 2,) if balcony and f == 1 else ()), seed)
        if m.fine:
            for at, thick, paint in k.bands: m.box(w + 0.0028, thick, d + 0.0028, paint, 0, at * k.storey, 0)
            if floors > 1 and k.kind != "flat": m.box(w + 0.004, 0.0024, d + 0.004, k.trim, 0, k.storey - 0.0012, 0)
            if k.beams:
                n = max(2, int(w / 0.016))
                for s in (1, -1):
                    for i in range(n): m.box(0.0030, 0.0030, 0.0110, k.trim, ((i + 0.5) / n - 0.5) * w, h - 0.0060, s * d / 2, bottom=True)
        if k.frame and m.fine: timber_frame(m, k, w, d, h, bays, floors)
        if k.salient and m.fine:
            for a in (1, -1):
                for b in (1, -1): m.box(w * 0.22, h, 0.0055, k.wall, a * (w * 0.39 + 0.002), 0, b * d / 2, foot=FOOT if y == 0 else 0); m.box(0.0055, h, d * 0.22, k.wall, a * w / 2, 0, b * (d * 0.39 + 0.002), foot=FOOT if y == 0 else 0)
        if k.chimney and w > 0.045 and top and m.fine: stone_chimney(m, w / 2 - 0.004, 0, h + (rise or k.rise) * min(w, d) / 2 + 0.016, math.pi / 2)
        if portico:
            z1, hp = d / 2 + 0.026, k.storey * 0.86
            n = max(2, int(w / 0.026)) if m.fine else 2
            for i in range(n): m.column(((i / (n - 1)) - 0.5) * (w - 0.008), z1, 0, hp, 0.0030, k.trim if k.trim is not WOOD else LOG, sides=7)
            m.box(w + 0.002, 0.004, 0.006, k.trim, 0, hp, z1, bottom=True)
            paint = k.roof if k.kind not in ("flat",) else Paint("wattle", (0.96, 0.84, 0.58))
            m.slope((-w / 2 - 0.004, hp + 0.004, z1 + 0.007), (w / 2 + 0.004, hp + 0.004, z1 + 0.007), (w / 2 + 0.004, hp + 0.014, d / 2), (-w / 2 - 0.004, hp + 0.014, d / 2), paint, 0.004)
        if balcony and m.fine and floors > 1:
            yb = k.storey + 0.001
            m.box(w * 0.66, 0.0028, 0.016, k.trim, 0, yb, d / 2 + 0.008, bottom=True)
            n = 7
            for i in range(n): m.bar((((i / (n - 1)) - 0.5) * w * 0.64, yb, d / 2 + 0.0150), (((i / (n - 1)) - 0.5) * w * 0.64, yb + 0.011, d / 2 + 0.0150), 0.0009, k.trim, sides=3)
            m.bar((-w * 0.33, yb + 0.011, d / 2 + 0.015), (w * 0.33, yb + 0.011, d / 2 + 0.015), 0.0012, k.trim, sides=4); cloth_strip(m, w * 0.12, yb + 0.010, d / 2 + 0.0164, 0.014, 0.012)
        if top: roof(m, k, w, d, h, seed, rise)
    return y + h


def timber_frame(m, k, w, d, h, bays, floors):
    """Posts, rails and braces in front of the plaster"""
    for s in (1, -1):
        for i in range(bays + 1): m.box(0.0040, h, 0.0030, k.trim, (i / bays - 0.5) * (w - 0.004), 0, s * d / 2)
        m.box(w + 0.002, 0.0036, 0.0034, k.trim, 0, h - 0.004, s * d / 2)
        for i in (0, bays - 1):
            a, b = (i / bays - 0.5) * (w - 0.004), ((i + 1) / bays - 0.5) * (w - 0.004)
            if i: a, b = b, a
            m.bar((a, h - 0.006, s * (d / 2 + 0.0008)), (a + (b - a) * 0.42, h - 0.022, s * (d / 2 + 0.0008)), 0.0014, k.trim, sides=4)
        for q in (-0.5, 0.0, 0.5): m.box(0.0030, h, 0.0040, k.trim, s * w / 2, 0, q * (d - 0.004))


def planting(m, k, x, z, h=0.036, y=0.0):
    if k.tree: m.tree(x, z, h * (1.5 if k.tree == "palm" else 1.0), y, k.tree)


def yard_middle(m, k):
    if k.yard == "pool": m.box(0.034, 0.0035, 0.018, STONE, 0, 0.003, 0.012, top=WATER)
    elif k.yard == "hearth": hearth(m, 0, 0.012, 0.010)
    elif k.yard == "altar": m.box(0.026, 0.005, 0.022, STUCCO, 0, 0.003, 0.014); m.box(0.016, 0.006, 0.014, k.trim, 0, 0.008, 0.014)
    elif k.yard == "well":
        with m.at(0, 0.016): draw_well(m)
    elif k.yard == "tree": m.tree(0, 0.014, 0.046, 0.003)


def shops(m, k, w, z, n, skip=()):
    """Wide openings to the street with counters, below an awning each"""
    for i in range(n):
        x = ((i + 0.5) / n - 0.5) * w; b = w / n * 0.68
        m.box(b, k.storey * 0.66, 0.0016, HOLE, x, 0, z)
        if m.far or i in skip: continue
        m.box(b + 0.005, 0.004, 0.004, k.trim, x, k.storey * 0.66, z, bottom=True); m.box(b * 0.62, 0.009, 0.007, (STONE, WOOD)[i % 2], x - b * 0.14, 0, z + 0.004)
        q = (-b / 2 - 0.002, b / 2 + 0.002); y = k.storey * 0.70
        m.slope((x + q[0], y - 0.007, z + 0.020), (x + q[1], y - 0.007, z + 0.020), (x + q[1], y + 0.002, z), (x + q[0], y + 0.002, z), (CLOTH, Paint("cloth", (0.94, 0.84, 0.62)), CLOTH2, Paint("cloth", (0.70, 0.30, 0.22)))[i % 4], 0.0012)
        basket(m, x + b * 0.3, z + 0.010, 0.0036, 0, full=((0.94, 0.72, 0.34), (0.80, 0.34, 0.22), (0.62, 0.72, 0.36))[i % 3])


def inward(m, w, d, iw, id_, y_out, y_in, paint, thick=0.0045):
    """Roofs around an opening that slope towards it"""
    for t, (ow, od, hw, hd) in enumerate(((w, d, iw, id_), (d, w, id_, iw)) * 2):
        with m.at(turn=t * math.pi / 2): m.slope((hw / 2, y_in, hd / 2), (-hw / 2, y_in, hd / 2), (-ow / 2, y_out, od / 2), (ow / 2, y_out, od / 2), paint, thick)


def plans(k, seeds, tall=3):
    """The six houses of a town. [tall]: storeys of the largest"""
    c = k.culture
    wall_h = 0.024

    @model(f"{c}/cottage@=1")
    def cottage(m):
        unit(m, k, 0.080, 0.056, 1, bays=2, seed=seeds); jar(m, 0.046, 0.030, 0.013); woodpile(m, -0.028, 0.034, 0, 0.022, 2)

    @model(f"{c}/house@=1")
    def house(m):
        unit(m, k, 0.078, 0.066, 2, -0.018, bays=2, doors=(1,), seed=seeds + 1, balcony=True); unit(m, k, 0.040, 0.054, 1, 0.042, 0.002, bays=1, doors=(), seed=seeds + 2); jar(m, 0.066, 0.024, 0.014)

    @model(f"{c}/villa@=1")
    def villa(m):
        unit(m, k, 0.120, 0.052, 1, 0, -0.020, bays=4, doors=(1, 2), portico=True, seed=seeds + 3); unit(m, k, 0.044, 0.044, 2, -0.040, -0.032, bays=1, doors=(), seed=seeds + 4)
        for x in (-0.066, 0.064): planting(m, k, x, 0.040)

    @model(f"{c}/row@=1")
    def row(m):
        x = -0.082
        for i, (w, f) in enumerate(((0.046, 2), (0.058, min(3, tall)), (0.050, 2))):
            unit(m, k, w, 0.064 + 0.006 * (i % 2), f, x + w / 2, 0, bays=2, doors=(i % 2,), balcony=i == 1, seed=seeds + 5 + i); x += w + 0.001
        if m.fine: awning(m, -0.058, 0.043, 0.0, 0.034, 0.020, 0.022, CLOTH); m.box(0.024, 0.008, 0.008, WOOD, -0.058, 0, 0.042)

    @model(f"{c}/courtyard@=1")
    def courtyard(m):
        m.box(0.160, 0.003, 0.130, k.court, foot=FOOT)
        unit(m, k, 0.156, 0.040, 1, 0, -0.046, bays=4, doors=(1, 2), portico=True, seed=seeds + 8)
        for s in (1, -1): unit(m, k, 0.092, 0.034, 1, s * 0.061, 0.020, -s * math.pi / 2, bays=3, doors=(1,), seed=seeds + 9)
        for s in (1, -1): mud_wall(m, [(s * 0.044, 0.063), (s * 0.011, 0.063)], wall_h, k.wall, 0.006)
        for s in (1, -1): m.box(0.007, 0.034, 0.009, k.trim, s * 0.0125, 0, 0.063, foot=FOOT)
        m.box(0.034, 0.005, 0.013, k.roof if k.kind != "flat" else k.trim, 0, 0.033, 0.063, bottom=True)
        yard_middle(m, k)
        if m.fine: jar(m, 0.026, 0.034, 0.013); planting(m, k, -0.026, 0.034, 0.030, 0.003)

    @model(f"{c}/tenement@=1")
    def tenement(m):
        unit(m, k, 0.112, 0.082, tall, bays=3, doors=(0, 2), balcony=True, seed=seeds + 10)
        if k.kind == "flat": unit(m, k, 0.050, 0.044, 1, -0.024, -0.014, bays=1, doors=(), seed=seeds + 11, y=tall * k.storey); awning(m, 0.030, 0.006, tall * k.storey + 0.002, 0.036, 0.034, 0.020, CLOTH)
        else: awning(m, 0.0, 0.053, 0.0, 0.050, 0.022, 0.023, CLOTH)

    @model(f"{c}/market@=1")
    def market(m):
        """Hall for the goods that must stay dry, stalls under cloth before it"""
        m.box(0.190, 0.004, 0.150, k.court, foot=FOOT)
        unit(m, k, 0.176, 0.044, 1, 0, -0.050, bays=5, doors=(0, 1, 2, 3, 4), portico=True, seed=seeds + 12)
        goods = ((0.94, 0.72, 0.34), (0.80, 0.34, 0.22), (0.62, 0.72, 0.36), (0.60, 0.40, 0.26))
        for i, (x, z) in enumerate(((-0.064, 0.016), (-0.022, 0.020), (0.022, 0.016), (0.064, 0.020), (-0.044, 0.052), (0.002, 0.056), (0.046, 0.052))):
            awning(m, x, z, 0.004, 0.030, 0.022, 0.024, (CLOTH, CLOTH2, Paint("cloth", (0.96, 0.90, 0.76)))[i % 3])
            if m.fine: m.box(0.024, 0.008, 0.010, WOOD, x, 0.004, z); [basket(m, x - 0.007 + 0.007 * j, z, 0.0034, 0.012, full=goods[(i + j) % 4]) for j in range(3)]
            if i % 2: person(m, x + 0.006, z + 0.016, ((0.80, 0.36, 0.26), (0.90, 0.84, 0.68), (0.44, 0.48, 0.62))[i % 3], 3.0, y=0.004)

    @model(f"{c}/library@=1")
    def library(m):
        m.box(0.132, 0.008, 0.108, k.base or STONE, foot=FOOT); m.stairs(0.034, 0, 0, 0.008, 0.068, 0.052, STONE, 3)
        unit(m, k, 0.116, 0.062, 2, 0, -0.016, bays=4, doors=(1, 2), portico=True, seed=seeds + 13, y=0.008)
        for s in (1, -1): standard(m, s * 0.054 - 0.006, 0.050, 0.060, 0.012)

    @model(f"{c}/granary@=1")
    def store(m):
        for x in (-0.040, 0.040): unit(m, k, 0.066, 0.104, 1, x, 0, bays=2, doors=(0, 1), seed=seeds + 14, y=0.0)
        if m.fine: cart(m, 0.0, 0.068, 0.3); mound(m, 0.040, 0.070, 0.013, 0.010, Paint("plaster", (0.94, 0.72, 0.34)), 905)


WALK = Paint("rubble", (0.90, 0.84, 0.74))


FORTS = {}


def fortress(k, culture, face, h=0.088, tower_h=0.124, merlon=None, cap=None, round_=False, passage=None):
    """Wall, tower and gate. [face](m, a, b, h): one side of a wall from a to b. [cap](m, w, y): what a tower wears"""
    merlon = merlon or k.wall
    FORTS[culture] = (face, passage or merlon, cap)

    def crown(m, w, y, count=3):
        if m.far: return m.box(w + 0.006, 0.010, w + 0.006, merlon, 0, y, 0)
        m.box(w + 0.008, 0.005, w + 0.008, merlon, 0, y, 0, bottom=True, top=WALK)
        for t in range(4):
            with m.at(turn=t * math.pi / 2): [m.box(w / count * 0.62, 0.010, 0.007, merlon, (i - (count - 1) / 2) * w / count * 1.08, y + 0.005, w / 2) for i in range(count)]

    @model(f"{culture}/wall@=1")
    def wall(m):
        face(m, (-0.1, 0.019), (0.1, 0.019), h); face(m, (0.1, -0.017), (-0.1, -0.017), h)
        m.sheet((-0.1, h, 0.019), (0.1, h, 0.019), (0.1, h, -0.017), (-0.1, h, -0.017), Paint("rubble", (0.90, 0.84, 0.74)))
        m.box(0.2, 0.007, 0.007, merlon, 0, h, 0.0165)
        if m.fine: [m.box(0.0185, 0.009, 0.007, merlon, ((i + 0.5) / 6 - 0.5) * 0.2, h + 0.007, 0.0165) for i in range(6)]

    def turret(m, hh, w=0.070):
        q, lean = w / 2, getattr(face, 'batter', 0) * hh
        c = [(-q, q), (q, q), (q, -q), (-q, -q)]
        if round_: m.lathe([(q * 1.14, FOOT), (q * 1.08, 0.004), (q * 1.02, hh * 0.5), (q, hh)], 16 if m.fine else 8, k.wall); m.disc(q, hh, Paint("rubble", (0.9, 0.84, 0.74)), 12)
        else:
            for i in range(4): face(m, c[i], c[(i + 1) % 4], hh, True)
            m.cover(m.ring(w, w), hh, Paint("rubble", (0.90, 0.84, 0.74)))
        for t in range(4):
            with m.at(turn=t * math.pi / 2): window(m, 0, q + 0.0016 + lean * 0.32, hh * 0.68, 0, 0.007, 0.012, k.trim)
        if cap: cap(m, w, hh)
        else: crown(m, w, hh)

    @model(f"{culture}/tower@=1")
    def tower(m): turret(m, tower_h)

    @model(f"{culture}/gate@=1")
    def gateway(m):
        for s in (1, -1):
            with m.at(s * 0.068, 0): turret(m, tower_h * 0.98, 0.064)
            cloth_strip(m, s * 0.068, tower_h * 0.80, 0.0365 + getattr(face, 'batter', 0) * tower_h * 0.56 + getattr(face, 'proud', 0), 0.022, 0.044)
        m.arch(0.074, h * 1.04, 0.048, 0.040, 0.056, passage or merlon, foot=FOOT)
        if m.fine:
            m.box(0.076, 0.006, 0.052, merlon, 0, h * 1.04, 0); [m.box(0.011, 0.008, 0.007, merlon, (i - 2) * 0.0155, h * 1.04 + 0.006, 0.022) for i in range(5)]
            [window(m, x, 0.0246, h * 0.80, 0, 0.007, 0.010, k.trim) for x in (-0.018, 0.0, 0.018)]
        leaves(m, 0.040, 0.048, 1.15, Paint("planks", (0.50, 0.32, 0.22)))


def ashlar_face(paint, rows, size=0.030, batter=0.02, seed=1, bond=0.05):
    def face(m, a, b, h, corner=False): blocks(m, a, b, 0.0, h, rows, paint, seed, batter, size, skew=bond, corners=corner)
    face.batter = batter
    return face


def smooth_face(paint, bands=0, piers_=0, other=None, batter=0.06, studs=0, frieze=None):
    def face(m, a, b, h, corner=False):
        l = math.hypot(b[0] - a[0], b[1] - a[1]); ux, uz = (b[0] - a[0]) / l, (b[1] - a[1]) / l; nx, nz = -uz, ux; k = h * batter
        rows = max(1, bands) if m.fine else 3 if other else 1
        for i in range(rows):
            t0, t1 = i / rows, (i + 1) / rows
            f = 1.0 if rows == 1 else 1.05 if i % 2 else 0.92
            def o(p, t):
                e, g = k * (1 - t), (k * (1 - t) if corner else 0) * (-1 if p is a else 1)
                return p[0] + nx * e + ux * g, FOOT if t == 0 else h * t, p[1] + nz * e + uz * g
            m.sheet(o(a, t0), o(b, t0), o(b, t1), o(a, t1), tinted(other if other and i % 3 == 1 else paint, f, f, f))
        if m.fine:
            n = max(1, round(l / 0.2 * piers_)) if piers_ else 0
            for i in range(n):
                t = (i + 0.5) / n
                x, z = a[0] + (b[0] - a[0]) * t + nx * k * 0.6, a[1] + (b[1] - a[1]) * t + nz * k * 0.6
                m.box(0.015, h, 0.010, paint, x, 0, z, turn=math.atan2(nx, nz), foot=FOOT)
            for t0, n, size, tint in ([(0.38, round(l / 0.025), 0.0042, LOG), (0.70, round(l / 0.025), 0.0042, LOG)][:studs]) + ([(0.56, round(l / 0.0167), 0.0095, frieze)] if frieze else []):
                for i in range(n):
                    t = (i + 0.5) / n; e = k * (1 - t0) + (0.002 if tint is LOG else 0)
                    m.box(size, size, 0.0060 if tint is LOG else 0.0024, tint, a[0] + (b[0] - a[0]) * t + nx * e, h * t0 + (0.006 if tint is not LOG and i % 2 else 0), a[1] + (b[1] - a[1]) * t + nz * e, turn=math.atan2(nx, nz), bottom=True)
    face.batter, face.proud = batter, 0.0085 if piers_ else 0
    return face


# --- how each of them builds ---

TILE = Paint("tiles", (0.88, 0.48, 0.34)); GREYTILE = Paint("tiles", (0.63, 0.67, 0.73))
TRAVERTINE = Paint("ashlar", (0.98, 0.92, 0.80)); BRICK = Paint("brick", (0.94, 0.62, 0.48))
POMPEII = Paint("plaster", (0.68, 0.24, 0.17)); OCHREBAND = Paint("plaster", (0.86, 0.60, 0.30)); BLUE = Paint("plaster", (0.20, 0.40, 0.62)); TURQUOISE = Paint("plaster", (0.24, 0.58, 0.60))
PLASTER = Paint("plaster", (1.02, 0.97, 0.89), WALL); CLAYWALL = Paint("plaster", (1.08, 1.00, 0.86), WALL); ADOBE = Paint("plaster", (0.98, 0.82, 0.60), WALL); STUCCO = Paint("plaster", (1.06, 1.02, 0.95))
GREYROCK = Paint("rubble", (0.84, 0.81, 0.76)); AKSUM = Paint("rubble", (1.10, 0.97, 0.80)); CLAPBOARD = Paint("planks", (1.50, 1.46, 1.38))

KITS = {
    "Mediterranean": Kit("Mediterranean", PLASTER, TILE, "gable", 0.46, 0.009, TRAVERTINE, trim=Paint("plaster", (0.98, 0.94, 0.86)), bands=((0.22, 0.007, POMPEII),), court=Paint("paving", (0.96, 0.90, 0.80)), tree="cypress"),
    "NorthEurope": Kit("NorthEurope", Paint("plaster", (1.04, 1.00, 0.92), WALL), THATCH, "thatch", 0.98, 0.012, GREYROCK, trim=Paint("planks", (0.44, 0.30, 0.20)), court=SOIL, yard="hearth", frame=True),
    "EastEurope": Kit("EastEurope", Paint("plaster", (1.10, 1.07, 1.00)), THATCH, "thatch", 0.92, 0.012, Paint("plaster", (0.46, 0.50, 0.58)), trim=Paint("planks", (0.34, 0.44, 0.56)), court=SOIL, yard="well"),
    "Egypt": Kit("Egypt", CLAYWALL, None, "flat", base=None, trim=Paint("planks", (0.62, 0.42, 0.26)), storey=0.038, beams=1, win=(0.008, 0.009), bands=((0.88, 0.004, CHALK),), tree="palm"),
    "NearEast": Kit("NearEast", ADOBE, None, "flat", base=Paint("brick", (0.90, 0.66, 0.48)), trim=Paint("planks", (0.52, 0.34, 0.22)), storey=0.038, beams=1, win=(0.007, 0.012), lip=0.009, bands=((0.80, 0.005, TURQUOISE),), tree="palm"),
    "EastAsia": Kit("EastAsia", Paint("plaster", (1.06, 1.02, 0.94), WALL), GREYTILE, "swept", 0.66, 0.014, STONE, trim=LACQUER, thick=0.006, win=(0.014, 0.012), court=Paint("plaster", (0.94, 0.82, 0.60)), yard="tree"),
    "SouthAsia": Kit("SouthAsia", Paint("plaster", (1.00, 0.80, 0.58), WALL), THATCH, "barrel", 1.10, 0.010, Paint("brick", (0.98, 0.58, 0.42)), upper=Paint("planks", (1.00, 0.66, 0.44)), trim=Paint("planks", (0.62, 0.36, 0.22)), win=(0.012, 0.011), yard="tree", tree="palm"),
    "SubSaharan": Kit("SubSaharan", AKSUM, None, "flat", base=STONE, trim=Paint("planks", (0.46, 0.30, 0.20)), storey=0.037, beams=1, lip=0.006, bands=((0.34, 0.0036, LOG), (0.68, 0.0036, LOG)), yard="tree", salient=True),
    "America": Kit("America", CLAPBOARD, Paint("shingles", (0.92, 0.52, 0.38)), "gable", 0.86, 0.008, Paint("brick", (0.92, 0.54, 0.42)), trim=Paint("planks", (1.5, 1.48, 1.42)), shutters=True, court=Paint("garden", (0.84, 0.92, 0.66)), yard="tree", chimney=True),
    "Mesoamerica": Kit("Mesoamerica", STUCCO, None, "flat", base=Paint("plaster", (0.72, 0.27, 0.19)), trim=Paint("plaster", (0.72, 0.27, 0.19)), storey=0.036, lip=0.007, bands=((0.86, 0.006, Paint("plaster", (0.72, 0.27, 0.19))),), court=Paint("plaster", (1.04, 0.98, 0.88)), yard="altar", tree=None),
    "Andes": Kit("Andes", Paint("plaster", (1.02, 0.84, 0.58), WALL), ICHU, "thatch", 0.62, 0.010, GREYROCK, trim=Paint("planks", (0.58, 0.40, 0.26)), bands=((0.70, 0.006, Paint("plaster", (0.74, 0.30, 0.20))),), court=Paint("plaster", (0.92, 0.80, 0.60)), yard="hearth", tree=None),
}
for _i, _k in enumerate(KITS.values()): plans(_k, 900 + _i * 20, {"Mediterranean": 4, "Egypt": 4, "NorthEurope": 2, "EastEurope": 2, "America": 2, "Mesoamerica": 2, "Andes": 2}.get(_k.culture, 3))


# --- plans of their own ---

@model("Mediterranean/courtyard@=1")
def domus(m):
    """House around an atrium whose roofs bring the rain to a pool, behind it a garden in a colonnade; shops on the street"""
    k = K["Mediterranean"]; h = 0.040
    m.walls(m.ring(0.168, 0.150), 0, h, PLASTER, below=-FOOT)
    if m.fine: m.box(0.1705, 0.016, 0.1525, POMPEII, foot=FOOT)
    with m.at(0, 0.034):
        inward(m, 0.176, 0.086, 0.034, 0.024, h + 0.016, h - 0.004, TILE); m.walls(m.ring(0.168, 0.080), h, h + 0.010, PLASTER)
        m.cover(m.ring(0.036, 0.026), h - 0.012, Paint("paving", (0.96, 0.90, 0.80))); m.box(0.018, 0.002, 0.012, MARBLE, 0, h - 0.012, 0, top=WATER)
    with m.at(0, -0.042):
        inward(m, 0.176, 0.072, 0.108, 0.036, h + 0.012, h - 0.006, TILE)
        m.cover(m.ring(0.110, 0.038), 0.014, Paint("garden", (0.80, 0.92, 0.62))); m.box(0.040, 0.002, 0.010, MARBLE, 0, 0.014, 0, top=WATER)
        if m.fine:
            for s in (1, -1): m.colonnade(-0.052, s * 0.017, 0.052, s * 0.017, 7, 0.014, h - 0.020, 0.0020, MARBLE, sides=6)
        for x in (-0.036, 0.036): m.tree(x, 0, 0.040, 0.014, "cypress")
    shops(m, k, 0.160, 0.0756, 5, skip=(2,)); door(m, 0, 0.0765, 0, 0.018, 0.030, frame=MARBLE, leaf=WOOD); shield(m, 0, 0.036, 0.077, 0.004)


@model("Mediterranean/tenement@=1")
def insula(m):
    """Shops below, flats on three floors above, balconies on the first"""
    k = K["Mediterranean"]; brick = Kit("Mediterranean", Paint("brick", (1.04, 0.72, 0.56)), TILE, "gable", 0.42, 0.009, None, trim=k.trim, storey=0.036, win=(0.010, 0.014), thick=0.005)
    unit(m, brick, 0.112, 0.070, 4, bays=4, doors=(), balcony=False, seed=1101); shops(m, brick, 0.108, 0.0356, 3)
    if m.fine:
        for x in (-0.028, 0.028):
            m.box(0.040, 0.0026, 0.013, WOOD, x, brick.storey * 1.02, 0.0415, bottom=True)
            for i in range(6): m.bar((x - 0.019 + i * 0.0076, brick.storey * 1.04, 0.0472), (x - 0.019 + i * 0.0076, brick.storey * 1.04 + 0.010, 0.0472), 0.0008, WOOD, sides=3)
            m.bar((x - 0.020, brick.storey * 1.04 + 0.010, 0.0472), (x + 0.020, brick.storey * 1.04 + 0.010, 0.0472), 0.0011, WOOD, sides=4)
    cloth_strip(m, 0.030, brick.storey * 1.30, 0.0486, 0.014, 0.014); cloth_strip(m, -0.022, brick.storey * 1.30, 0.0486, 0.010, 0.012, Paint("cloth", (0.96, 0.92, 0.84)))


@model("NorthEurope/tenement@=1")
def long_house(m):
    """Hall of posts for people at one end and cattle at the other"""
    k = K["NorthEurope"]; unit(m, k, 0.178, 0.070, 1, bays=6, doors=(1, 4), seed=1103, rise=1.25); woodpile(m, 0.040, 0.044, 0, 0.030, 3); cart(m, -0.030, 0.056, 0.2)


@model("NorthEurope/row@=1")
def north_group(m):
    k = K["NorthEurope"]
    with m.at(-0.056, -0.006): roundhouse(m, 0.036, 1104)
    unit(m, k, 0.078, 0.052, 1, 0.024, -0.010, 0.12, bays=2, doors=(0,), seed=1105); stilts_store(m, 0.082, 0.020, 0.030, 0.026, turn=-0.3, seed=1106); hurdle(m, [(-0.020, 0.036), (0.020, 0.044), (0.056, 0.040)])


@model("NorthEurope/courtyard@=1")
def north_farm(m):
    """Two long houses and a round one about a yard behind a fence of wattle"""
    k = K["NorthEurope"]; m.cover(outline(0.158, 0.126, 18, 3.5)[:-1], 0.0025, Paint("plaster", (0.84, 0.70, 0.50)))
    unit(m, k, 0.124, 0.046, 1, -0.006, -0.038, 0.03, bays=4, doors=(1,), seed=1108); unit(m, k, 0.066, 0.040, 1, -0.052, 0.030, math.pi / 2 + 0.1, bays=2, doors=(0,), seed=1109)
    with m.at(0.054, 0.018): roundhouse(m, 0.023, 1110, h=0.022, porch=False)
    hurdle(m, [(-0.030, 0.062), (-0.010, 0.064)]); hurdle(m, [(0.016, 0.064), (0.060, 0.056), (0.078, 0.030)]); hearth(m, 0.004, 0.016, 0.008); rack(m, 0.014, 0.040, 0.3)


WHITE_LOG = Kit("EastEurope", Paint("planks", (0.96, 0.74, 0.52)), town.SHAKES, "gable", 0.98, 0.012, None, upper=Paint("plaster", (1.10, 1.07, 1.00)), trim=Paint("planks", (0.34, 0.46, 0.60)), storey=0.036, thick=0.006, chimney=False, shutters=True)


@model("EastEurope/tenement@=1")
def log_big(m): unit(m, WHITE_LOG, 0.112, 0.070, 2, bays=3, doors=(1,), balcony=True, seed=1111, rise=1.1); unit(m, WHITE_LOG, 0.040, 0.050, 1, 0.074, -0.004, bays=1, doors=(), seed=1112)


@model("EastEurope/row@=1")
def east_group(m):
    unit(m, K["EastEurope"], 0.066, 0.056, 1, -0.052, -0.004, -0.08, bays=2, doors=(1,), seed=1113); unit(m, WHITE_LOG, 0.062, 0.052, 1, 0.022, -0.008, math.pi / 2, bays=2, doors=(0,), seed=1114)
    with m.at(0.078, 0.000, 0, 0.1): first.dugout(m, 0.046, 0.046, 1115)
    rail_fence(m, [(-0.016, 0.036), (0.016, 0.040), (0.056, 0.038)]); woodpile(m, -0.030, 0.034, 0, 0.026, 3)


@model("EastEurope/courtyard@=1")
def east_farm(m):
    m.cover(outline(0.160, 0.128, 18, 4.0)[:-1], 0.0025, Paint("plaster", (0.84, 0.70, 0.50)))
    unit(m, K["EastEurope"], 0.104, 0.048, 1, -0.018, -0.036, bays=3, doors=(1,), seed=1116); unit(m, WHITE_LOG, 0.064, 0.042, 1, 0.058, 0.004, -math.pi / 2, bays=2, doors=(0,), seed=1117); stilts_store(m, -0.056, 0.022, 0.032, 0.028, turn=0.1, seed=1118, wall=Paint("planks", (0.96, 0.74, 0.52)), roof=THATCH)
    with m.at(0.000, 0.026): draw_well(m)
    rail_fence(m, [(-0.076, 0.056), (-0.040, 0.060), (-0.012, 0.060)]); rail_fence(m, [(0.014, 0.060), (0.060, 0.058), (0.078, 0.044)])


def iwan(m, w, d, h, span, rise_, face=ADOBE, y=0.0):
    """Hall under a vault, open to the front, in a tall front of its own"""
    with m.at(y=y):
        m.arch(w, h, d, span, rise_, face, foot=FOOT if y == 0 else 0, parts=8)
        m.box(span + 0.002, rise_, 0.003, Paint("plaster", (0.44, 0.34, 0.28)), 0, 0, -d / 2 + 0.004)
        if m.fine:
            n = 8
            for i in range(n):      # glazed band around the arch
                a, b = math.pi * i / n, math.pi * (i + 1) / n; q = span / 2 + 0.003; yy = rise_ - span / 2
                m.bar((math.cos(a) * q, yy + math.sin(a) * q, d / 2 + 0.0008), (math.cos(b) * q, yy + math.sin(b) * q, d / 2 + 0.0008), 0.0020, TURQUOISE, sides=4)
            m.box(w + 0.003, 0.005, d + 0.003, TURQUOISE, 0, h - 0.008, 0); [m.box(0.006, 0.006, 0.005, face, ((i + 0.5) / 5 - 0.5) * w, h, d / 2 - 0.003) for i in range(5)]


@model("NearEast/courtyard@=1")
def iwan_court(m):
    k = K["NearEast"]
    m.box(0.164, 0.003, 0.140, Paint("paving", (1.00, 0.86, 0.68)), foot=FOOT)
    with m.at(0, -0.044): iwan(m, 0.066, 0.046, 0.064, 0.036, 0.050)
    for s in (1, -1): unit(m, k, 0.046, 0.044, 1, s * 0.057, -0.045, bays=1, doors=(0,), seed=1120); unit(m, k, 0.088, 0.034, 1, s * 0.064, 0.023, -s * math.pi / 2, bays=3, doors=(1,), seed=1121)
    for s in (1, -1): mud_wall(m, [(s * 0.047, 0.066), (s * 0.012, 0.066)], 0.026, ADOBE, 0.006)
    m.box(0.032, 0.0035, 0.022, STONE, 0, 0.003, 0.012, top=WATER); m.tree(-0.030, 0.036, 0.050, 0.003, "palm"); jar(m, 0.030, 0.040, 0.013)


@model("NearEast/villa@=1")
def vaulted(m):
    """Main room under a barrel vault of brick"""
    k = K["NearEast"]; brick = Paint("brick", (1.04, 0.80, 0.58))
    with m.at(-0.030, -0.004): m.walls(m.ring(0.058, 0.080), 0, 0.030, ADOBE, below=-FOOT); m.vault(0.080, 0.058, 0.030, 0.026, brick, ADOBE, turn=math.pi / 2, over=0.001); door(m, 0, 0.0406, 0, 0.018, 0.032, frame=TURQUOISE, leaf=WOOD)
    unit(m, k, 0.064, 0.064, 1, 0.032, -0.012, bays=2, doors=(0,), seed=1122); m.tree(0.046, 0.040, 0.046, 0, "palm"); awning(m, 0.022, 0.032, 0, 0.034, 0.020, 0.024, CLOTH)


@model("EastAsia/tenement@=1")
def watchtower(m):
    """Tower of a great house in four storeys, each under eaves of its own, galleries between"""
    k = K["EastAsia"]; y = 0.0
    m.box(0.090, 0.008, 0.084, STONE, foot=FOOT); y = 0.008
    for i, (w, h) in enumerate(((0.068, 0.042), (0.060, 0.034), (0.052, 0.032), (0.044, 0.028))):
        m.walls(m.ring(w, w), y, y + h, k.wall)
        for t in range(4):
            with m.at(turn=t * math.pi / 2):
                if i == 0 and t == 0: door(m, 0, w / 2, 0, 0.018, 0.030, y=y, frame=LACQUER, leaf=WOOD)
                else: window(m, 0, w / 2 + 0.0006, y + h * 0.36, 0, 0.020, 0.011, LACQUER)
                if m.fine:
                    for s in (1, -1): m.box(0.0036, h, 0.0036, LACQUER, s * (w / 2 - 0.001), y, w / 2 - 0.001)
                    if i: m.box(w + 0.014, 0.0022, 0.0022, LACQUER, 0, y + 0.010, w / 2 + 0.006, bottom=True); [m.box(0.0016, 0.010, 0.0016, LACQUER, q * (w / 2 + 0.005), y, w / 2 + 0.006) for q in (-1, -0.33, 0.33, 1)]
        if i: m.box(w + 0.016, 0.003, w + 0.016, LACQUER, 0, y, 0, bottom=True)
        y += h
        if i < 3: skirt_roof(m, w, y - 0.006, 0.016, 0.009, GREYTILE)
    m.hip(0.044, 0.044, y, 0.024, GREYTILE, 0.016, thick=0.006); m.lathe([(0.0030, y + 0.022), (0.0048, y + 0.028), (0, y + 0.036)], 7, GREYTILE)
    cloth_strip(m, 0, y - 0.004, 0.0240, 0.016, 0.022)


def skirt_roof(m, w, y, out, rise, paint):
    """Eaves on all four sides of a tower"""
    for t in range(4):
        with m.at(turn=t * math.pi / 2): q = w / 2; m.slope((-q - out, y, q + out), (q + out, y, q + out), (q, y + rise, q), (-q, y + rise, q), paint, 0.0045)


def chaitya(m, w, d, floors, x, z, seed, wood):
    """Town house with its horseshoe gable to the street, galleries on posts on each floor"""
    k = K["SouthAsia"]
    with m.at(x, z):
        unit(m, k, w, d, floors, bays=2, doors=(0,), seed=seed, top=False)
        for f in range(1, floors):
            y = f * k.storey; m.box(w + 0.006, 0.003, 0.018, wood, 0, y, d / 2 + 0.008, bottom=True)
            for s in (1, -1): m.bar((s * w * 0.46, y - k.storey if f == 1 else y, d / 2 + 0.0155), (s * w * 0.46, y + 0.013, d / 2 + 0.0155), 0.0019, wood, sides=5)
            if m.fine: [m.bar((-w / 2, y + q, d / 2 + 0.0158), (w / 2, y + q, d / 2 + 0.0158), 0.0011, wood, sides=4) for q in (0.006, 0.012)]; [m.bar((i * w / 6, y, d / 2 + 0.0155), (i * w / 6, y + 0.012, d / 2 + 0.0155), 0.0008, wood, sides=3) for i in (-2, -1, 0, 1, 2)]
        strong.horseshoe_vault(m, w * 0.98, d + 0.022, floors * k.storey - 0.002, w * 0.44, seed, wood)


@model("SouthAsia/row@=1")
def bazaar(m):
    for i, (w, f) in enumerate(((0.050, 2), (0.056, 3), (0.048, 2))): chaitya(m, w, 0.058, f, (-0.055, 0.0, 0.054)[i], 0, 1130 + i, Paint("planks", (0.80, 0.48, 0.30)))
    awning(m, -0.055, 0.050, 0.0, 0.034, 0.018, 0.024, CLOTH); awning(m, 0.054, 0.050, 0.0, 0.034, 0.018, 0.024, CLOTH2)


@model("SouthAsia/tenement@=1")
def storeyed(m): chaitya(m, 0.078, 0.066, 3, -0.012, 0, 1134, Paint("planks", (0.84, 0.50, 0.32))); unit(m, K["SouthAsia"], 0.040, 0.052, 1, 0.050, 0, bays=1, doors=(0,), seed=1135)


AKSUM_POOR = Kit("SubSaharan", Paint("rubble", (0.86, 0.76, 0.62)), THATCH, "thatch", 0.95, 0.010, None, trim=Paint("planks", (0.46, 0.30, 0.20)))


@model("SubSaharan/row@=1")
def slope_houses(m):
    unit(m, AKSUM_POOR, 0.062, 0.050, 1, -0.054, 0.000, 0.08, bays=2, doors=(0,), seed=1137); unit(m, K["SubSaharan"], 0.050, 0.056, 2, 0.008, -0.004, bays=1, doors=(0,), seed=1138)
    with m.at(0.066, 0.004): round_hut(m, 0.026, 1139)
    granary(m, 0.040, 0.042, 0.010, 0.026, 1140)


@model("SubSaharan/villa@=1")
def podium_house(m):
    """House of a great family on its stepped foot"""
    k = K["SubSaharan"]
    for i in range(3): m.box(0.118 - 0.010 * i, 0.007, 0.096 - 0.010 * i, tinted(STONE, 1.04, 0.96, 0.86), 0, 0.007 * i, 0, foot=FOOT if i == 0 else 0)
    for s in (1, -1): m.stairs(0.018, s * 0.030, 0, 0.021, 0.062, 0.038, STONE, 4)
    unit(m, k, 0.088, 0.066, 2, 0, -0.004, bays=3, doors=(1,), seed=1141, y=0.021); cloth_strip(m, 0, 0.082, 0.0345, 0.014, 0.022)


@model("Mesoamerica/courtyard@=1")
def compound(m):
    """Flats for several families around patios, one outer wall"""
    k = K["Mesoamerica"]; m.box(0.170, 0.004, 0.146, k.court, foot=FOOT)
    unit(m, k, 0.166, 0.034, 1, 0, -0.054, bays=5, doors=(1, 3), seed=1143); unit(m, k, 0.060, 0.034, 2, 0.0, -0.053, bays=2, doors=(0,), seed=1144)
    for s in (1, -1): unit(m, k, 0.072, 0.034, 1, s * 0.066, -0.001, -s * math.pi / 2, bays=2, doors=(0, 1), seed=1145); unit(m, k, 0.060, 0.032, 1, s * 0.052, 0.054, bays=2, doors=(0,), seed=1146)
    m.box(0.046, 0.005, 0.004, k.trim, 0, 0.030, 0.062, bottom=True); yard_middle(m, k); m.lathe([(0.0044, 0.014), (0.0062, 0.021), (0.0030, 0.022)], 8, CLAY, 0, 0, 0.014)
    if m.fine: person(m, -0.026, 0.018, (0.86, 0.42, 0.26), 0.6, y=0.004); person(m, 0.028, 0.030, (0.96, 0.88, 0.70), 2.0, y=0.004)


@model("Mesoamerica/row@=1")
def terraces(m):
    k = K["Mesoamerica"]
    for x, z, w, d, f, s in ((-0.052, -0.014, 0.056, 0.056, 1, 0), (0.006, -0.008, 0.056, 0.072, 2, 1), (0.062, -0.018, 0.050, 0.050, 1, 2)): unit(m, k, w, d, f, x, z, bays=2, doors=(s % 2,), seed=1147 + s)
    unit(m, k, 0.040, 0.032, 1, -0.056, 0.032, bays=1, doors=(0,), seed=1150); awning(m, 0.060, 0.022, 0, 0.040, 0.022, 0.024, CLOTH); jar(m, -0.024, 0.040, 0.012)


@model("Andes/courtyard@=1")
def kancha(m):
    """Houses of one room around a yard, behind a wall with a frieze"""
    k = K["Andes"]; clay = Paint("plaster", (1.02, 0.84, 0.58)); m.box(0.166, 0.003, 0.140, k.court, foot=FOOT)
    for x in (-0.040, 0.040): unit(m, k, 0.066, 0.038, 1, x, -0.044, bays=2, doors=(0,), seed=1152)
    for s in (1, -1): unit(m, k, 0.060, 0.034, 1, s * 0.060, 0.022, -s * math.pi / 2, bays=2, doors=(1,), seed=1153); mud_wall(m, [(s * 0.080, 0.064), (s * 0.012, 0.064)], 0.022, clay, 0.007)
    if m.fine: [m.box(0.006, 0.006, 0.0014, Paint("plaster", (0.76, 0.32, 0.20)), s * (0.020 + 0.011 * i), 0.008 + 0.004 * (i % 2), 0.0682) for i in range(6) for s in (1, -1)]
    hearth(m, 0, 0.010, 0.009); rack(m, 0.016, 0.040, 0.4); jar(m, -0.022, 0.034, 0.013)


@model("Andes/tenement@=1")
def terrace_house(m):
    """House of a lord on two steps of adobe"""
    clay = Paint("plaster", (1.02, 0.84, 0.58)); red = Paint("plaster", (0.76, 0.32, 0.20))
    for i, (w, d) in enumerate(((0.128, 0.100), (0.106, 0.074))):
        m.box(w, 0.020, d, clay, 0, 0.020 * i, -0.010 * i, foot=FOOT if i == 0 else 0)
        if m.fine: m.box(w + 0.002, 0.007, d + 0.002, (red, Paint("plaster", (0.94, 0.72, 0.32)))[i], 0, 0.020 * i + 0.008, -0.010 * i)
    m.stairs(0.022, 0, 0, 0.040, 0.064, 0.020, clay, 6); unit(m, K["Andes"], 0.084, 0.046, 1, 0, -0.016, bays=3, doors=(1,), seed=1155, y=0.040); cloth_strip(m, 0.026, 0.066, 0.0085, 0.012, 0.018)


@model("NorthEurope/cottage@=1")
def round_cottage(m): roundhouse(m, 0.040, 21); woodpile(m, 0.052, 0.040, -0.6, 0.026)


@model("SubSaharan/cottage@=1")
def tukul(m):
    with m.at(-0.012, 0): round_hut(m, 0.036, 915)
    with m.at(0.046, 0.004): round_hut(m, 0.022, 916)


@model("SouthAsia/cottage@=1")
def bent_hut(m): first.ganga_house(m, 0.076, 0.052, 917)


def tiled_cap(paint, wall, rise=0.030, h=0.024, trim=WOOD):
    def cap(m, w, y):
        m.walls(m.ring(w * 0.86, w * 0.86), y, y + h, wall)
        for t in range(4):
            with m.at(turn=t * math.pi / 2): window(m, 0, w * 0.431, y + h * 0.28, 0, 0.014, h * 0.46, trim)
        m.hip(w * 0.86, w * 0.86, y + h, rise, paint, 0.012, thick=0.006)
    return cap


def thatch_cap(m, w, y): guard(m, y, w * 0.92, 0.028, 0.034, THATCH, Paint("planks", (0.62, 0.46, 0.32)), seed=921)


def board_cap(m, w, y): town.plank_guard(m, y, w * 0.96, 0.028, 0.050)


K = KITS
fortress(K["Mediterranean"], "Mediterranean", ashlar_face(TRAVERTINE, 6, 0.032, seed=931), merlon=TRAVERTINE)


def gallic_face(m, a, b, h, corner=False):
    """Murus gallicus: stones with the ends of a grid of beams showing between them"""
    blocks(m, a, b, 0.0, h, 5, GREYROCK, 932, 0.03, 0.024, skew=0.2, corners=corner)
    if not m.fine: return
    l = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(2, int(l / 0.030))
    nx, nz = -(b[1] - a[1]) / l, (b[0] - a[0]) / l
    for row in (0.28, 0.66):
        for i in range(n): t = (i + 0.5) / n; x, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t; m.box(0.0062, 0.0062, 0.0140, tinted(LOG, 1.5, 1.35, 1.2), x + nx * 0.003, h * row, z + nz * 0.003, turn=math.atan2(nx, nz), bottom=True)


gallic_face.batter = 0.03
fortress(K["NorthEurope"], "NorthEurope", gallic_face, 0.076, 0.100, merlon=Paint("planks", (0.66, 0.50, 0.35)), cap=thatch_cap)
fortress(K["EastEurope"], "EastEurope", lambda m, a, b, h, corner=False: log_wall(m, a, b, h, 9, paint=first.PINE, ends=0.004) if m.fine else m.sheet((a[0], FOOT, a[1]), (b[0], FOOT, b[1]), (b[0], h, b[1]), (a[0], h, a[1]), first.PINE), 0.080, 0.112, merlon=Paint("planks", (0.78, 0.62, 0.44)), cap=board_cap)
fortress(K["Egypt"], "Egypt", smooth_face(tinted(EARTHEN, 1.08, 1.05, 1.0), 9, batter=0.12, studs=1), 0.094, 0.122, merlon=tinted(EARTHEN, 1.08, 1.06, 1.02))
fortress(K["NearEast"], "NearEast", smooth_face(Paint("brick", (1.02, 0.78, 0.56)), 6, 3, batter=0.02), 0.096, 0.134, merlon=TURQUOISE, passage=Paint("brick", (1.06, 0.82, 0.60)))
fortress(K["EastAsia"], "EastAsia", smooth_face(Paint("plaster", (0.96, 0.82, 0.58)), 8, batter=0.14, studs=2), 0.090, 0.110, merlon=Paint("brick", (0.66, 0.66, 0.66)), cap=tiled_cap(GREYTILE, Paint("plaster", (1.06, 1.02, 0.94)), 0.030, 0.030, LACQUER))
fortress(K["SouthAsia"], "SouthAsia", smooth_face(Paint("brick", (1.02, 0.60, 0.44)), 6, 3, batter=0.05), 0.088, 0.116, merlon=Paint("brick", (1.06, 0.66, 0.50)), cap=lambda m, w, y: (porch_posts(m, [(a * w * 0.40, b * w * 0.40) for a in (1, -1) for b in (1, -1)], y + 0.028, 0.0026), bent_roof(m, w, w * 0.90, y + 0.026, 0.034, 935)))
fortress(K["SubSaharan"], "SubSaharan", ashlar_face(AKSUM, 5, 0.026, 0.05, 936, 0.15), 0.082, 0.112, merlon=AKSUM)
fortress(K["America"], "America", ashlar_face(GREYROCK, 5, 0.026, 0.04, 937, 0.3), 0.070, 0.096, merlon=GREYROCK, cap=tiled_cap(Paint("shingles", (0.92, 0.52, 0.38)), CLAPBOARD, 0.032, 0.026))
fortress(K["Mesoamerica"], "Mesoamerica", smooth_face(STUCCO, 3, other=Paint("plaster", (0.72, 0.27, 0.19)), batter=0.16, frieze=STUCCO), 0.078, 0.100, merlon=STUCCO)
fortress(K["Andes"], "Andes", smooth_face(Paint("plaster", (1.02, 0.84, 0.58)), 5, other=Paint("plaster", (0.78, 0.36, 0.24)), batter=0.10, frieze=Paint("plaster", (0.96, 0.78, 0.36))), 0.084, 0.108, merlon=Paint("plaster", (1.02, 0.86, 0.62)))
fortress(Kit("Steppe", ADOBE, THATCH, "thatch"), "Steppe", smooth_face(Paint("plaster", (0.96, 0.82, 0.60)), 7, batter=0.15, studs=1), 0.074, 0.096, merlon=Paint("plaster", (0.98, 0.84, 0.62)), cap=board_cap)


@model("NorthAmerica/wall@=1")
def daubed_palisade(m):
    """Stakes under a coat of clay up to the height of a man, as around the towns of the Mississippi"""
    strong.palisade(m, 0.092, 0.014, STAKE2, 942, r=0.0056); m.box(0.2, 0.046, 0.018, Paint("plaster", (0.98, 0.84, 0.62)), 0, 0.010, 0.003, foot=FOOT)


STAKE2 = Paint("planks", (0.74, 0.58, 0.42))
MODELS["NorthAmerica/tower@=1"] = functools.partial(strong.watch, paint=STAKE2, grass=SOIL, h=0.118)
MODELS["NorthAmerica/gate@=1"] = functools.partial(strong.stake_gate, paint=STAKE2, grass=SOIL)
MODELS["Oceania/wall@=1"] = lambda m: (strong.palisade(m, 0.090, 0.006, Paint("planks", (0.70, 0.52, 0.38)), 943, tall=0.18, r=0.0050), m.box(0.2, 0.026, 0.036, Paint("rubble", (0.52, 0.50, 0.50)), 0, 0, 0.004, foot=FOOT))
MODELS["Oceania/tower@=1"] = functools.partial(strong.watch, paint=Paint("planks", (0.70, 0.52, 0.38)), roof=first.PANDANUS, grass=SOIL, h=0.116)
MODELS["Oceania/gate@=1"] = functools.partial(strong.stake_gate, paint=Paint("planks", (0.70, 0.52, 0.38)), roof=first.PANDANUS, grass=SOIL)


# --- seats of power: about 0.42 by 0.36, front to +z, each on its own stage ---

def court_people(m, y, spots):
    if m.fine:
        for i, (x, z) in enumerate(spots): person(m, x, z, ((0.80, 0.36, 0.26), (0.92, 0.86, 0.70), (0.42, 0.48, 0.64), (0.90, 0.68, 0.32), (0.56, 0.62, 0.40))[i % 5], i * 1.7, y=y)


def banners(m, x=0.070, z=0.176, h=0.150):
    for s in (1, -1): standard(m, s * x - 0.013, z, h, 0.026)


def stage(m, w, d, h, face, top, z=-0.005, steps=None, wide=0.120, out=0.044):
    c = [(-w / 2, z + d / 2), (w / 2, z + d / 2), (w / 2, z - d / 2), (-w / 2, z - d / 2)]
    for i in range(4): face(m, c[i], c[(i + 1) % 4], h)
    m.cover(m.ring(w, d, 0, z), h, top)
    if steps: m.stairs(wide, 0, 0, h, z + d / 2 + out, z + d / 2 - 0.004, steps, max(3, int(h / 0.007)))


@model("Mediterranean/palace@=1")
def palatine(m):
    """A front like a temple's between two wings of two storeys with arcades, a garden with a long pool before it, as on the Palatine"""
    court_people(m, 0.030, ((-0.110, 0.120), (-0.096, 0.126), (0.104, 0.112), (0.030, 0.118), (-0.020, 0.132)))
    stage(m, 0.420, 0.330, 0.030, ashlar_face(TRAVERTINE, 2, 0.040, 0.02, 951), Paint("paving", (0.98, 0.93, 0.84)), steps=MARBLE, wide=0.130)
    k = K["Mediterranean"]
    with m.at(y=0.030):
        w, d, h = 0.150, 0.120, 0.082
        with m.at(0, -0.100):
            m.walls(m.ring(w, d), 0, h, PLASTER)
            if m.fine: m.box(w + 0.003, 0.018, d + 0.003, POMPEII, 0, 0.004, 0)
            m.colonnade(-w / 2 + 0.008, d / 2 + 0.034, w / 2 - 0.008, d / 2 + 0.034, 6, 0, h - 0.008, 0.0062, MARBLE)
            m.box(w + 0.012, 0.012, d + 0.082, MARBLE, 0, h - 0.004, 0.0, bottom=True)
            with m.at(turn=-math.pi / 2): m.gable(d + 0.080, w + 0.010, h + 0.008, 0.044, TILE, MARBLE, 0.010, end=0.006, thick=0.006)
            if m.fine:
                f = d / 2 + 0.043
                for s in (1, -1): m.bar((s * (w / 2 + 0.014), h + 0.006, f), (0, h + 0.054, f), 0.0036, PAINTED, sides=4); m.lathe([(0.003, h + 0.006), (0.0045, h + 0.016), (0, h + 0.024)], 7, GOLD, s * (w / 2 + 0.010), 0, f - 0.002)
                shield(m, 0, h + 0.028, d / 2 + 0.0405, 0.0120); m.lathe([(0.004, h + 0.050), (0.0062, h + 0.062), (0.003, h + 0.072), (0, h + 0.076)], 8, GOLD, 0, 0, f - 0.002)
            for x in (-0.042, 0.0, 0.042): door(m, x, d / 2, 0, 0.022, 0.050, frame=MARBLE, leaf=WOOD)
            for x in (-0.060, -0.021, 0.021, 0.060): cloth_strip(m, x, h - 0.010, d / 2 + 0.0345, 0.014, 0.040, CLOTH)
        for s in (1, -1):
            unit(m, k, 0.190, 0.052, 2, s * 0.166, -0.052, -s * math.pi / 2, bays=6, doors=(1, 4), portico=True, seed=952)
            unit(m, k, 0.060, 0.060, 3, s * 0.168, -0.136, bays=2, doors=(), seed=953)
        m.box(0.050, 0.005, 0.080, MARBLE, 0, 0, 0.058, top=WATER)
        for x in (-0.056, 0.056):
            for z in (0.030, 0.062, 0.094): m.lathe([(0.0070, 0), (0.0080, 0.010), (0.0050, 0.030), (0, 0.040)], 7, LEAF, x, 0, z)
        for s in (1, -1): m.box(0.010, 0.012, 0.010, MARBLE, s * 0.082, 0, 0.128); m.lathe([(0.0042, 0.012), (0.0052, 0.022), (0.0030, 0.030), (0.0036, 0.034), (0, 0.038)], 7, GOLD, s * 0.082, 0, 0.128)
    banners(m, 0.094, 0.182, 0.160)


@model("NorthEurope/palace@=1")
def oppidum_hall(m):
    """Great hall of two storeys on a stage walled like the town, a gallery on painted posts, long houses and a round one beside it"""
    court_people(m, 0.032, ((-0.110, 0.120), (-0.096, 0.126), (0.104, 0.112), (0.030, 0.118), (-0.020, 0.132)))
    stage(m, 0.420, 0.340, 0.032, gallic_face, Paint("plaster", (0.90, 0.80, 0.62)), steps=GREYROCK)
    k = K["NorthEurope"]
    with m.at(y=0.032):
        unit(m, k, 0.220, 0.096, 2, 0, -0.092, bays=6, doors=(2, 3), portico=True, seed=955, rise=1.15)
        if m.fine:
            for s in (1, -1):
                for q in (1, -1): m.bar((s * 0.120, 0.070, -0.092 + q * 0.064), (s * 0.123, 0.152, -0.092 - q * 0.012), 0.0036, PAINTED, 0.0024, sides=4)
            for i in range(7): shield(m, -0.090 + i * 0.030, 0.050, -0.0435, 0.0110, k=i)
        for s in (1, -1): unit(m, k, 0.120, 0.050, 1, s * 0.164, 0.034, -s * math.pi / 2, bays=3, doors=(1,), seed=956 + s)
        for s in (1, -1):
            with m.at(s * 0.060, 0.112, 0, s * 0.3): roundhouse(m, 0.030, 958 + s, h=0.024, porch=False)
        hearth(m, 0, 0.040, 0.014)
        for x in (-0.036, 0.036): m.lathe([(0.0055, 0), (0.0050, 0.024), (0.0074, 0.034), (0.0056, 0.044), (0.0078, 0.056), (0, 0.066)], 9, Paint("planks", (0.80, 0.54, 0.34)), x, 0, 0.040)
    banners(m, 0.086, 0.184)


@model("EastEurope/palace@=1")
def prince_hall(m):
    """Hall of logs with a white upper floor under boards, gallery and outer stair, a tower with a tall tent roof"""
    court_people(m, 0.036, ((-0.110, 0.120), (-0.096, 0.126), (0.104, 0.112), (0.030, 0.118), (-0.020, 0.132)))
    stage(m, 0.420, 0.330, 0.036, lambda m, a, b, h: town.log_face(h, 5)(m, a, b), Paint("planks", (0.90, 0.74, 0.55)), steps=WOOD)
    k = Kit("EastEurope", Paint("planks", (0.94, 0.72, 0.50)), town.SHAKES, "gable", 0.96, 0.014, None, upper=Paint("plaster", (1.10, 1.07, 1.00)), trim=Paint("planks", (0.34, 0.44, 0.56)), thick=0.006)
    with m.at(y=0.036):
        unit(m, k, 0.190, 0.092, 2, -0.034, -0.082, bays=5, doors=(2,), balcony=True, portico=True, seed=961)
        unit(m, k, 0.074, 0.074, 3, 0.116, -0.082, bays=2, doors=(0,), seed=962, top=False)
        m.hip(0.074, 0.074, 3 * k.storey, 0.086, town.SHAKES, 0.014, 0.116, -0.082, thick=0.006); m.lathe([(0.0045, 0.194), (0.0075, 0.202), (0.0030, 0.212), (0, 0.222)], 8, GOLD, 0.116, 0, -0.082)
        unit(m, k, 0.090, 0.050, 1, -0.156, 0.050, math.pi / 2, bays=2, doors=(0,), seed=963); unit(m, k, 0.090, 0.050, 1, 0.156, 0.050, -math.pi / 2, bays=2, doors=(1,), seed=964)
        with m.at(0.052, 0.060): draw_well(m)
        for x in (-0.088, -0.070, -0.052): m.lathe([(0.0050, 0), (0.0046, 0.030), (0.0062, 0.038), (0.0044, 0.046), (0.0060, 0.056), (0, 0.066)], 7, Paint("planks", (0.84, 0.60, 0.40)), x, 0, 0.096)
        for s in (1, -1):
            with m.at(s * 0.136, 0.146): stakes(m, 0.140, 0.028, 0, 0, 0.0034, gap=1.1, seed=965, sides=4, paint=Paint("planks", (0.78, 0.60, 0.42)))
    banners(m, 0.086, 0.180)


@model("Egypt/palace@=1")
def ptolemaic(m):
    """Pylon with masts, a court of columns behind it, the hall at its back; painted in red, blue and yellow"""
    court_people(m, 0.024, ((-0.110, 0.120), (-0.096, 0.126), (0.104, 0.112), (0.030, 0.118), (-0.020, 0.132)))
    stage(m, 0.420, 0.350, 0.024, smooth_face(CHALK, 1, batter=0.10), Paint("paving", (1.00, 0.92, 0.76)), steps=CHALK, wide=0.090)
    sand = Paint("ashlar", (1.06, 0.94, 0.74))
    with m.at(y=0.024):
        for s in (1, -1):
            with m.at(s * 0.100, 0.096):
                o0, o1 = m.ring(0.132, 0.056), m.ring(0.112, 0.036)
                for i in range(4): a, b, c, e = o0[i], o0[(i + 1) % 4], o1[(i + 1) % 4], o1[i]; m.sheet((a[0], 0, a[1]), (b[0], 0, b[1]), (c[0], 0.120, c[1]), (e[0], 0.120, e[1]), sand)
                m.cover(o1, 0.120, sand); m.box(0.122, 0.007, 0.046, sand, 0, 0.120, 0, bottom=True)
                if m.fine:
                    for i, c in enumerate(((0.30, 0.46, 0.60), (0.76, 0.32, 0.20), (0.90, 0.70, 0.32))): m.box(0.1275 - 0.010 * i, 0.005, 0.0515 - 0.010 * i, Paint("plaster", c), 0, 0.022 + 0.034 * i, 0)
                    for j, x in enumerate((-0.040, -0.014, 0.012, 0.038)):     # painted figures on the front
                        c = ((0.72, 0.30, 0.20), (0.26, 0.46, 0.62), (0.92, 0.70, 0.30), (0.34, 0.54, 0.40))[j]; m.box(0.0085, 0.034, 0.002, Paint("plaster", c), x, 0.060, 0.0238); m.box(0.0060, 0.008, 0.002, Paint("plaster", (0.62, 0.34, 0.22)), x, 0.094, 0.0212); m.box(0.0140, 0.003, 0.002, Paint("plaster", (0.94, 0.78, 0.36)), x, 0.085, 0.0226)
            for x in (0.062, 0.138): m.bar((s * x, -0.02, 0.130), (s * x, 0.158, 0.126), 0.0026, LOG, 0.0018, sides=5); cloth_strip(m, s * x + 0.010, 0.156, 0.1262, 0.018, 0.030, CLOTH if x < 0.1 else CLOTH2)
        m.box(0.072, 0.014, 0.044, sand, 0, 0.066, 0.096, bottom=True); m.box(0.078, 0.005, 0.050, sand, 0, 0.080, 0.096, bottom=True); shield(m, 0, 0.073, 0.1185, 0.0070)
        for s in (1, -1):       # court
            m.box(0.006, 0.050, 0.190, sand, s * 0.196, 0, -0.030); m.colonnade(s * 0.160, 0.046, s * 0.160, -0.060, 6, 0, 0.046, 0.0050, CHALK); m.box(0.044, 0.007, 0.126, sand, s * 0.178, 0.046, -0.006, bottom=True)
        m.walls(m.ring(0.260, 0.090, 0, -0.126), 0, 0.072, sand); m.box(0.272, 0.008, 0.102, sand, 0, 0.072, -0.126, bottom=True, top=Paint("plaster", (0.94, 0.82, 0.62)))
        m.colonnade(-0.110, -0.070, 0.110, -0.070, 8, 0, 0.066, 0.0066, Paint("plaster", (0.98, 0.76, 0.50))); m.box(0.240, 0.010, 0.020, sand, 0, 0.066, -0.070, bottom=True)
        unit(m, K["Egypt"], 0.120, 0.060, 1, 0, -0.130, bays=3, doors=(1,), seed=971, y=0.080); awning(m, 0.090, -0.126, 0.080, 0.050, 0.060, 0.026, CLOTH); awning(m, -0.090, -0.126, 0.080, 0.050, 0.060, 0.026, CLOTH)
        for x in (-0.026, 0.026): door(m, x, -0.0805, 0, 0.020, 0.044, frame=CHALK, leaf=WOOD)
        m.box(0.070, 0.004, 0.046, CHALK, 0, 0, 0.006, top=WATER)
        for s in (1, -1): m.bar((s * 0.040, 0, 0.140), (s * 0.040, 0.076, 0.140), 0.0078, Paint("rock", (1.04, 0.76, 0.64)), 0.0056, sides=4); m.bar((s * 0.040, 0.076, 0.140), (s * 0.040, 0.086, 0.140), 0.0058, GOLD, 0.0003, sides=4)


@model("NearEast/palace@=1")
def apadana(m):
    """Square hall on a high terrace with a double stair, porches of slender columns on three sides, towers at the corners; glazed bands and stepped battlements"""
    court_people(m, 0.044, ((-0.110, 0.120), (-0.096, 0.126), (0.104, 0.112), (0.030, 0.118), (-0.020, 0.132)))
    ground = Paint("ashlar", (0.96, 0.88, 0.76))
    H = 0.044
    stage(m, 0.420, 0.340, H, ashlar_face(ground, 2, 0.050, 0.02, 975), Paint("paving", (1.00, 0.90, 0.74)))
    for s in (1, -1):       # two flights along the face that meet in the middle
        n = 8 if m.fine else 3
        for i in range(n): m.box(0.060 / n + 0.0005, H * (i + 1) / n, 0.028, ground, s * (0.090 - 0.060 * (i + 0.5) / n), 0, 0.179, foot=FOOT)
    m.box(0.062, H, 0.028, ground, 0, 0, 0.179, foot=FOOT)
    brick = Paint("brick", (1.06, 0.82, 0.60))
    with m.at(0, -0.030, H):
        w, h = 0.170, 0.096
        m.walls(m.ring(w, w), 0, h, brick)
        if m.fine: m.box(w + 0.003, 0.008, w + 0.003, BLUE, 0, h * 0.80, 0); m.box(w + 0.003, 0.004, w + 0.003, OCHREBAND, 0, h * 0.90, 0)
        for t in (0, math.pi / 2, -math.pi / 2):
            with m.at(turn=t):
                for z in (w / 2 + 0.012, w / 2 + 0.034): m.colonnade(-w / 2 + 0.010, z, w / 2 - 0.010, z, 6, 0, h - 0.010, 0.0040, Paint("marble", (0.94, 0.88, 0.78)))
                m.box(w + 0.006, 0.010, 0.046, Paint("planks", (0.66, 0.42, 0.28)), 0, h - 0.010, w / 2 + 0.023, bottom=True, top=Paint("plaster", (0.94, 0.82, 0.62)))
                door(m, 0, w / 2, 0, 0.028, 0.056, frame=BLUE, leaf=None); [cloth_strip(m, x, h - 0.011, w / 2 + 0.0385, 0.016, 0.036, CLOTH if x else CLOTH2) for x in (-0.045, 0.0, 0.045)]
        flat_top(m, Kit("NearEast", brick, None, "flat", lip=0.008), w, w, h)
        awning(m, 0.040, 0.040, h + 0.001, 0.060, 0.050, 0.024, CLOTH); [m.tree(x, z, 0.036, h + 0.001) for x, z in ((-0.060, -0.050), (-0.060, 0.0), (-0.058, 0.052), (0.0, -0.060))]; m.box(0.030, 0.004, 0.018, STONE, -0.020, h + 0.001, 0.0, top=WATER)
        for a in (1, -1):
            for b in (1, -1):
                q = w / 2 + 0.026
                with m.at(a * q, b * q):
                    m.box(0.050, h * 1.12, 0.050, brick)
                    if m.fine: m.box(0.053, 0.008, 0.053, BLUE, 0, h * 0.84, 0)
                    for t in range(4):
                        with m.at(turn=t * math.pi / 2): [(m.box(0.0125, 0.006, 0.006, TURQUOISE, i * 0.0165, h * 1.12, 0.022), m.box(0.0070, 0.006, 0.006, TURQUOISE, i * 0.0165, h * 1.12 + 0.006, 0.022)) for i in (-1, 0, 1)] if m.fine else m.box(0.050, 0.010, 0.006, TURQUOISE, 0, h * 1.12, 0.022)
    with m.at(y=H):
        for s in (1, -1): unit(m, K["NearEast"], 0.110, 0.044, 1, s * 0.180, 0.060, -s * math.pi / 2, bays=3, doors=(1,), seed=976)
        for x in (-0.070, 0.070): m.lathe([(0.010, 0), (0.011, 0.005), (0.009, 0.006)], 9, ground, x, 0, 0.126); m.lathe([(0.0062, 0.006), (0.0080, 0.020), (0.0040, 0.038), (0, 0.044)], 7, LEAF, x, 0, 0.126)
    for s in (1, -1): standard(m, s * 0.116 - 0.013, 0.186, 0.160, 0.026)


@model("EastAsia/palace@=1")
def weiyang(m):
    """Three terraces of beaten earth, a hall of two storeys under grey tiles and a high belvedere, two gate towers standing free in front of the court"""
    court_people(m, 0.016, ((-0.110, 0.120), (-0.096, 0.126), (0.104, 0.112), (0.030, 0.118), (-0.020, 0.132)))
    earth = Paint("plaster", (0.98, 0.84, 0.60)); pale = tinted(STONE, 1.08, 1.05, 1.0)
    k = K["EastAsia"]
    y = 0.0
    for i, (w, d, h, z) in enumerate(((0.430, 0.350, 0.016, 0.0), (0.340, 0.200, 0.018, -0.070), (0.290, 0.150, 0.018, -0.084))):
        with m.at(y=y): stage(m, w, d, h, smooth_face(earth, 2, batter=0.15), Paint("plaster", (0.96, 0.86, 0.68)) if i else Paint("paving", (0.94, 0.88, 0.76)), z)
        if m.fine and i: m.box(w, 0.0035, 0.003, pale, 0, y + h, z + d / 2)
        y += h
    m.stairs(0.080, 0, 0, 0.016, 0.206, 0.172, pale, 3)
    for x in (-0.066, 0.0, 0.066): m.stairs(0.030, x, 0.016, y, 0.066, -0.010, pale, 7)
    with m.at(0, -0.092, y):
        unit(m, k, 0.220, 0.092, 2, bays=7, doors=(2, 3, 4), portico=False, seed=981, rise=0.9)
        n = 9 if m.fine else 4
        for i in range(n): m.bar(((i / (n - 1) - 0.5) * 0.240, 0, 0.066), ((i / (n - 1) - 0.5) * 0.240, k.storey, 0.066), 0.0040, LACQUER, sides=7 if m.fine else 4)
        m.slope((-0.132, k.storey * 0.96, 0.082), (0.132, k.storey * 0.96, 0.082), (0.126, k.storey * 1.30, 0.046), (-0.126, k.storey * 1.30, 0.046), GREYTILE, 0.006)
        m.box(0.244, 0.005, 0.005, PAINTED, 0, k.storey * 0.90, 0.066, bottom=True)
        top = 2 * k.storey + 0.030
        m.walls(m.ring(0.084, 0.056), top - 0.020, top + 0.034, Paint("plaster", (1.06, 1.02, 0.94))); openings(m, k, 0.084, 0.056, top, 3)
        m.box(0.112, 0.003, 0.084, LACQUER, 0, top + 0.002, 0, bottom=True)
        m.hip(0.084, 0.056, top + 0.034, 0.034, GREYTILE, 0.016, thick=0.006); m.box(0.040, 0.007, 0.006, PAINTED, 0, top + 0.066, 0)
        for x in (-0.090, -0.030, 0.030, 0.090): cloth_strip(m, x, k.storey * 0.90, 0.0705, 0.015, 0.030, CLOTH)
    with m.at(y=0.016):
        for s in (1, -1):
            unit(m, k, 0.150, 0.036, 1, s * 0.192, 0.070, -s * math.pi / 2, bays=5, doors=(1, 3), seed=982)
            with m.at(s * 0.096, 0.146):        # que
                m.box(0.034, 0.066, 0.026, earth); m.box(0.040, 0.004, 0.032, LACQUER, 0, 0.066, 0, bottom=True); m.box(0.032, 0.014, 0.024, Paint("plaster", (1.06, 1.02, 0.94)), 0, 0.070, 0); m.hip(0.032, 0.024, 0.084, 0.016, GREYTILE, 0.010, thick=0.005)
    banners(m, 0.058, 0.186, 0.140)


@model("SouthAsia/palace@=1")
def pillared_palace(m):
    """Brick stage, hall on many pillars, upper floors of carved wood under barrel roofs with horseshoe gables, a gate with three curved beams"""
    court_people(m, 0.032, ((-0.110, 0.120), (-0.096, 0.126), (0.104, 0.112), (0.030, 0.118), (-0.020, 0.132)))
    brick = Paint("brick", (1.02, 0.60, 0.44)); wood = Paint("planks", (0.90, 0.56, 0.34))
    stage(m, 0.420, 0.330, 0.032, smooth_face(brick, 3, batter=0.05), Paint("paving", (1.00, 0.82, 0.62)), steps=CHALK)
    with m.at(0, -0.078, 0.032):
        for i, (w, d, y) in enumerate(((0.250, 0.110, 0.0), (0.170, 0.084, 0.050), (0.090, 0.062, 0.094))):
            m.walls(m.ring(w * 0.84, d * 0.74), y, y + 0.044, (Paint("plaster", (1.04, 0.84, 0.62)), wood, wood)[i])
            n = (10, 7, 4)[i] if m.fine else 3
            for s in (1, -1):
                for j in range(n): m.column(((j / (n - 1)) - 0.5) * w * 0.96, s * d * 0.47, y, 0.040, 0.0034, CHALK if i == 0 else wood, sides=7)
            m.box(w, 0.005, d, wood, 0, y + 0.040, 0, bottom=True)
            if m.fine: [window(m, x * w, d * 0.371, y + 0.016, 0, 0.012, 0.015, wood) for x in (-0.30, -0.15, 0.15, 0.30)]
            if i < 2:
                for s in (1, -1):
                    with m.at(s * w * 0.36, 0, y + 0.044): strong.horseshoe_vault(m, w * 0.24, d * 0.98, 0.0, 0.024, 985 + i, wood)
        with m.at(0, 0, 0.138): strong.horseshoe_vault(m, 0.080, 0.074, 0.0, 0.036, 987, wood)
        m.lathe([(0.0035, 0.184), (0.0060, 0.192), (0.0024, 0.202), (0, 0.212)], 8, GOLD)
        for x in (-0.084, -0.028, 0.028, 0.084): cloth_strip(m, x, 0.040, 0.0560, 0.016, 0.030, CLOTH if abs(x) > 0.05 else CLOTH2)
    with m.at(y=0.032):
        for s in (1, -1): unit(m, K["SouthAsia"], 0.110, 0.046, 1, s * 0.166, 0.050, -s * math.pi / 2, bays=3, doors=(1,), seed=988); m.box(0.056, 0.004, 0.040, CHALK, s * 0.070, 0, 0.054, top=WATER)
        for s in (1, -1): m.box(0.011, 0.084, 0.011, CHALK, s * 0.036, 0, 0.144)
        for i, y in enumerate((0.060, 0.073, 0.086)): m.bar((-0.058, y, 0.144), (0.0, y + 0.004, 0.144), 0.0036, CHALK, sides=6); m.bar((0.0, y + 0.004, 0.144), (0.058, y, 0.144), 0.0036, CHALK, sides=6)
    banners(m, 0.090, 0.180)


@model("Steppe/palace@=1")
def chanyu(m):
    """Hall of beaten earth under Chinese tiles, as found near Abakan, between the great tents of the court"""
    court_people(m, 0.028, ((-0.110, 0.120), (-0.096, 0.126), (0.104, 0.112), (0.030, 0.118), (-0.020, 0.132)))
    stage(m, 0.430, 0.340, 0.028, smooth_face(Paint("plaster", (0.96, 0.82, 0.60)), 3, batter=0.2), Paint("felt", (0.94, 0.86, 0.72)), steps=WOOD)
    k = Kit("Steppe", Paint("plaster", (0.98, 0.84, 0.62)), GREYTILE, "hip", 0.72, 0.014, None, trim=LACQUER, thick=0.006)
    with m.at(y=0.028):
        unit(m, k, 0.170, 0.104, 1, 0, -0.096, bays=5, doors=(2,), portico=True, seed=991); unit(m, k, 0.092, 0.060, 1, 0, -0.100, bays=3, doors=(), seed=992, y=0.062)
        for s in (1, -1):
            with m.at(s * 0.146, -0.064, turn=-s * 0.5): felt_tent(m, 0.060, 993 + s, 0.034); first.round_band(m, 0.126, 0.126, 0.030, 0.038, CLOTH)
            with m.at(s * 0.152, 0.066, turn=-s * 0.9): felt_tent(m, 0.040, 995 + s, 0.028)
        for s in (1, -1): m.box(0.430 - 0.02, 0.0010, 0.010, CLOTH, 0, 0.0002, s * 0.158 - 0.005)
        hearth(m, 0, 0.050, 0.014); cart(m, 0.070, 0.096, 0.5)
        for x, h in ((-0.070, 0.096), (-0.056, 0.110), (-0.042, 0.096)):
            m.bar((x, 0, 0.100), (x, h, 0.100), 0.0017, ROPE_, sides=4); m.lathe([(0.002, h - 0.020), (0.0068, h - 0.015), (0.0050, h - 0.004), (0, h + 0.006)], 8, Paint("thatch", (0.28, 0.20, 0.16)), x, 0, 0.100)
    banners(m, 0.086, 0.180)


ROPE_ = Paint("planks", (0.50, 0.38, 0.26))


@model("SubSaharan/palace@=1")
def dungur(m):
    """Square keep of two storeys on a high stepped foot with a double stair, its faces set back in the middle, ends of beams in rows; a ring of rooms with towers around two courts, a stele in front"""
    court_people(m, 0.022, ((-0.110, 0.120), (-0.096, 0.126), (0.104, 0.112), (0.030, 0.118), (-0.020, 0.132)))
    k = K["SubSaharan"]
    stage(m, 0.420, 0.340, 0.022, ashlar_face(AKSUM, 2, 0.030, 0.05, 997, 0.1), Paint("paving", (0.96, 0.84, 0.68)), steps=STONE)
    with m.at(0, -0.052, 0.022):
        for i in range(4): m.box(0.174 - 0.014 * i, 0.010, 0.174 - 0.014 * i, tinted(STONE, 1.02, 0.94, 0.84), 0, 0.010 * i, 0)
        for s in (1, -1): m.stairs(0.026, s * 0.030, 0, 0.040, 0.122, 0.060, STONE, 7)
        with m.at(y=0.040):
            unit(m, k, 0.112, 0.112, 2, bays=3, doors=(1,), seed=998)
            for a in (1, -1):
                for b in (1, -1): unit(m, k, 0.046, 0.046, 2, a * 0.046, b * 0.046, bays=1, doors=(), seed=999, top=False); m.box(0.050, 0.016, 0.050, AKSUM, a * 0.046, 2 * k.storey, b * 0.046, bottom=True); m.box(0.036, 0.008, 0.036, AKSUM, a * 0.046, 2 * k.storey + 0.016, b * 0.046)
            for x in (-0.046, 0.046): cloth_strip(m, x, 0.068, 0.0735, 0.018, 0.046)
    with m.at(y=0.022):
        for s in (1, -1):
            unit(m, k, 0.290, 0.040, 1, s * 0.184, -0.020, -s * math.pi / 2, bays=8, doors=(2, 5), seed=1001); unit(m, k, 0.052, 0.052, 2, s * 0.178, 0.126, bays=1, doors=(), seed=1002)
            m.box(0.090, 0.028, 0.010, AKSUM, s * 0.100, 0, 0.140)
        m.box(0.020, 0.007, 0.016, STONE, 0.066, 0, 0.096); m.box(0.013, 0.100, 0.008, tinted(STONE, 0.84, 0.86, 0.88), 0.066, 0.007, 0.096); m.lathe([(0.0065, 0.107), (0, 0.114)], 8, tinted(STONE, 0.84, 0.86, 0.88), 0.066, 0, 0.096)
    banners(m, 0.086, 0.176)


@model("America/palace@=1")
def governor(m):
    """House of the governor: two storeys of white boards on brick, chimneys at both ends, a cupola, wings and a lawn"""
    court_people(m, 0.020, ((-0.110, 0.120), (-0.096, 0.126), (0.104, 0.112), (0.030, 0.118), (-0.020, 0.132)))
    k = K["America"]
    stage(m, 0.420, 0.330, 0.020, smooth_face(Paint("brick", (0.92, 0.54, 0.42)), 1, batter=0.0), Paint("garden", (0.86, 0.94, 0.68)), steps=STONE)
    with m.at(y=0.020):
        unit(m, k, 0.190, 0.092, 2, 0, -0.084, bays=5, doors=(2,), seed=1005, top=False); m.hip(0.190, 0.092, 2 * k.storey, 0.046, k.roof, 0.010, 0, -0.084, thick=0.006)
        for s in (1, -1): stone_chimney(m, s * 0.088, -0.084, 0.142, math.pi / 2); unit(m, k, 0.090, 0.056, 1, s * 0.140, -0.060, bays=3, doors=(1,), seed=1006)
        with m.at(0, -0.084, 2 * k.storey + 0.036):
            m.box(0.040, 0.012, 0.040, CLAPBOARD); [m.column(a * 0.014, b * 0.014, 0.012, 0.022, 0.0022, CLAPBOARD) for a in (1, -1) for b in (1, -1)]; m.hip(0.032, 0.032, 0.034, 0.024, PAINTED, 0.006); m.lathe([(0.002, 0.056), (0.0036, 0.062), (0, 0.072)], 6, GOLD)
        m.colonnade(-0.036, -0.018, 0.036, -0.018, 4, 0, 0.066, 0.0040, CLAPBOARD); m.box(0.084, 0.006, 0.034, CLAPBOARD, 0, 0.066, -0.026, bottom=True)
        with m.at(0, -0.026, 0.072, -math.pi / 2): m.gable(0.034, 0.084, 0, 0.022, k.roof, CLAPBOARD, 0.005, thick=0.004)
        m.box(0.030, 0.0010, 0.150, Paint("paving", (0.98, 0.92, 0.82)), 0, 0, 0.072)
        for x in (-0.100, 0.100):
            for z in (0.030, 0.080): m.lathe([(0.0080, 0), (0.0160, 0.016), (0.0110, 0.032), (0, 0.036)], 8, LEAF, x, 0, z)
        for s in (1, -1): rail_fence(m, [(s * 0.030, 0.150), (s * 0.120, 0.150), (s * 0.200, 0.150)], 0.018)
    banners(m, 0.080, 0.178)


@model("NorthAmerica/palace@=1")
def mound_house(m):
    """House of the chief on a mound of two terraces with a stair of logs, posts around the plaza at its foot"""
    y = 0.0
    earth = Paint("garden", (0.74, 0.84, 0.54))
    for w, d, h, z in ((0.400, 0.280, 0.036, -0.030), (0.290, 0.180, 0.036, -0.070)):
        n = 24 if m.fine else 8
        o = outline(w, d, n, 7.0)
        grid(m, [[(x * q, y + t, zz * q + z) for x, zz in o] for t, q in ((-0.02 if y == 0 else 0, 1.10), (h * 0.5, 1.03), (h, 0.96))], earth, around(o), [0.02, 0.5, 0.95], lambda r, c, p: (0.92 + 0.10 * math.sin(p[0] * 60),) * 3, wrap=True)
        y += h; m.cover([(x * 0.96, zz * 0.96 + z) for x, zz in o[:-1]], y, Paint("plaster", (0.94, 0.82, 0.60)))
    m.stairs(0.060, 0, 0, 0.036, 0.156, 0.098, WOOD, 6); m.stairs(0.052, 0, 0.036, 0.072, 0.056, 0.006, WOOD, 6)
    with m.at(0, -0.078, y): bark_house(m, 0.210, 0.090, 1011, 0.086, 3)
    with m.at(0, -0.030, y): door(m, 0, 0.0, 0, 0.026, 0.036, frame=PAINTED); shield(m, 0, 0.056, 0.004, 0.0130); [cloth_strip(m, s * 0.040, 0.058, 0.003, 0.018, 0.040, CLOTH if s > 0 else CLOTH2) for s in (1, -1)]
    with m.at(y=0.036):
        for s in (1, -1):
            with m.at(s * 0.150, 0.034, turn=-s * 0.3): bark_house(m, 0.062, 0.044, 1012 + s, 0.044, 1)
    for s in (1, -1):
        for i in range(3): x = s * (0.060 + i * 0.050); m.lathe([(0.0058, FOOT), (0.0052, 0.030), (0.0078, 0.040), (0.0056, 0.052), (0.0080, 0.064), (0, 0.076)], 8, Paint("planks", ((0.86, 0.50, 0.32), (0.84, 0.70, 0.46), (0.52, 0.56, 0.56))[i]), x, 0, 0.150)
    hearth(m, 0, 0.176, 0.012); banners(m, 0.046, 0.136, 0.120)


@model("Mesoamerica/palace@=1")
def talud_palace(m):
    """Platforms in slope and panel, one on the other, in red and cream; a flat-roofed palace around a patio on top, its roof edged with almenas"""
    court_people(m, 0.010, ((-0.110, 0.120), (-0.096, 0.126), (0.104, 0.112), (0.030, 0.118), (-0.020, 0.132)))
    white, red = STUCCO, Paint("plaster", (0.74, 0.28, 0.19))
    m.box(0.420, 0.010, 0.350, white, 0, 0, 0, foot=FOOT, top=Paint("plaster", (1.02, 0.95, 0.84)))
    y = 0.010
    for w, d, z in ((0.330, 0.220, -0.050), (0.270, 0.166, -0.064)):
        o0, o1 = m.ring(w, d, 0, z), m.ring(w - 0.022, d - 0.022, 0, z)
        for i in range(4): a, b, c, e = o0[i], o0[(i + 1) % 4], o1[(i + 1) % 4], o1[i]; m.sheet((a[0], y, a[1]), (b[0], y, b[1]), (c[0], y + 0.016, c[1]), (e[0], y + 0.016, e[1]), red)
        m.box(w - 0.006, 0.018, d - 0.006, white, 0, y + 0.016, z, bottom=True, top=Paint("plaster", (1.02, 0.95, 0.84)))
        if m.fine: m.box(w - 0.0035, 0.009, d - 0.0035, red, 0, y + 0.0205, z)
        y += 0.034
    m.stairs(0.064, 0, 0.010, y, 0.108, 0.016, white, 11)
    for s in (1, -1):
        n = 5 if m.fine else 1
        for i in range(n): m.box(0.010, (y - 0.010) * (i + 1) / n + 0.003, 0.092 / n, red, s * 0.037, 0.010, 0.107 - 0.092 * (i + 0.5) / n)
    k = K["Mesoamerica"]
    with m.at(0, -0.066, y):
        unit(m, k, 0.220, 0.060, 1, 0, -0.040, bays=7, doors=(1, 3, 5), portico=False, seed=1021); unit(m, k, 0.110, 0.050, 1, 0, -0.040, bays=3, doors=(1,), seed=1022, y=k.storey + 0.004)
        for s in (1, -1): unit(m, k, 0.070, 0.040, 1, s * 0.100, 0.024, -s * math.pi / 2, bays=2, doors=(1,), seed=1023)
        m.colonnade(-0.060, -0.002, 0.060, -0.002, 5, 0, 0.030, 0.0042, red, capital=False); m.box(0.134, 0.006, 0.014, white, 0, 0.030, -0.003, bottom=True)
        if m.fine: [m.box(0.008, 0.012, 0.004, red, (i - 4) * 0.0115, 2 * k.storey + 0.011, -0.017) for i in range(9)]
        for x in (-0.030, 0.030): cloth_strip(m, x, 0.030, 0.0048, 0.018, 0.026)
    with m.at(y=0.010):
        for s in (1, -1): unit(m, k, 0.100, 0.044, 1, s * 0.172, 0.100, -s * math.pi / 2, bays=3, doors=(1,), seed=1024); m.lathe([(0.0062, 0), (0.0076, 0.012), (0.0054, 0.014), (0.0084, 0.024)], 9, CLAY, s * 0.062, 0, 0.124); m.disc(0.0070, 0.0235, ASH, 8, s * 0.062, 0.124)
    banners(m, 0.086, 0.170)


@model("Andes/palace@=1")
def huaca(m):
    """Platform of adobe in steps with friezes in red, yellow and white, a ramp to a throne under a gabled roof, walled courts in front"""
    court_people(m, 0.012, ((-0.110, 0.120), (-0.096, 0.126), (0.104, 0.112), (0.030, 0.118), (-0.020, 0.132)))
    clay = Paint("plaster", (1.02, 0.84, 0.58)); colours = [Paint("plaster", c) for c in ((0.78, 0.32, 0.20), (0.94, 0.72, 0.32), (1.00, 0.94, 0.82), (0.34, 0.50, 0.58))]
    m.box(0.420, 0.012, 0.350, clay, 0, 0, 0, foot=FOOT)
    y = 0.012
    for i, (w, d, z) in enumerate(((0.320, 0.200, -0.064), (0.270, 0.160, -0.076), (0.220, 0.120, -0.088))):
        m.box(w, 0.024, d, clay, 0, y, z)
        if m.fine: m.box(w + 0.002, 0.010, d + 0.002, colours[i], 0, y + 0.008, z); [m.box(0.009, 0.007, 0.0014, colours[(i + 2) % 4], ((j + 0.5) / 12 - 0.5) * w, y + 0.0095, z + d / 2 + 0.0012) for j in range(12)]
        y += 0.024
    q = [(-0.022, 0.012, 0.120), (0.022, 0.012, 0.120), (0.022, y, -0.030), (-0.022, y, -0.030)]
    m.sheet(*q, tinted(clay, 0.94, 0.94, 0.92))
    for s in (1, -1): m.face([(s * 0.022, 0.012, 0.120), (s * 0.022, 0.012, -0.030), (s * 0.022, y, -0.030)] if s > 0 else [(s * 0.022, 0.012, -0.030), (s * 0.022, 0.012, 0.120), (s * 0.022, y, -0.030)], [(0, 0), (.18, 0), (.18, .9)], clay)
    k = K["Andes"]
    with m.at(0, -0.094, y):
        unit(m, k, 0.150, 0.060, 1, 0, -0.012, bays=4, doors=(1, 2), portico=True, seed=1031, rise=0.9)
        for x in (-0.054, 0.0, 0.054): cloth_strip(m, x, 0.030, 0.0470, 0.016, 0.026, CLOTH if x else CLOTH2)
    with m.at(y=0.012):
        for s in (1, -1): unit(m, k, 0.096, 0.046, 1, s * 0.164, 0.094, -s * math.pi / 2, bays=3, doors=(1,), seed=1032); mud_wall(m, [(s * 0.030, 0.158), (s * 0.196, 0.158)], 0.026, clay, 0.008)
        if m.fine: [m.box(0.008, 0.008, 0.0016, colours[j % 2], s * (0.046 + j * 0.018), 0.010, 0.1628) for j in range(8) for s in (1, -1)]
    banners(m, 0.064, 0.176)


@model("Oceania/palace@=1")
def high_chief(m):
    """The chief's house of before behind a row of stone figures on their platform"""
    with m.at(0, -0.010): strong.chiefs_house(m)
    m.box(0.300, 0.014, 0.034, Paint("rubble", (0.60, 0.58, 0.57)), 0, 0, 0.172, foot=FOOT)
    for i in range(6):
        x = (i - 2.5) * 0.046 + (0.010 if i > 2 else -0.010)
        grey = Paint("rock", (0.66, 0.64, 0.62))
        m.lathe([(0.0090, 0.014), (0.0098, 0.026), (0.0074, 0.040), (0.0086, 0.046), (0.0082, 0.064), (0.0050, 0.068), (0, 0.069)], 8 if m.fine else 5, grey, x, 0, 0.172)
        if m.fine: m.box(0.0050, 0.013, 0.005, grey, x, 0.046, 0.1795); m.lathe([(0.0070, 0.068), (0.0070, 0.076), (0, 0.077)], 8, Paint("rock", (0.74, 0.34, 0.26)), x, 0, 0.172)


# --- sanctuaries: about 0.18 square ---

@model("NorthEurope/temple@=1")
def fanum(m):
    """Square tower of a shrine with a walk around it under a lean-to on posts, as in Gaul and Britain"""
    k = K["NorthEurope"]; red = Paint("plaster", (0.74, 0.30, 0.22))
    m.box(0.150, 0.008, 0.150, GREYROCK, foot=FOOT); m.stairs(0.030, 0, 0, 0.008, 0.088, 0.072, STONE, 2)
    with m.at(y=0.008):
        m.walls(m.ring(0.068, 0.068), 0, 0.086, k.wall)
        if m.fine: m.box(0.070, 0.016, 0.070, red); [window(m, x, 0.0345, 0.062, 0, 0.010, 0.010, k.trim) for x in (-0.018, 0.018)]
        door(m, 0, 0.034, 0, 0.020, 0.036, frame=k.trim, leaf=WOOD); m.hip(0.068, 0.068, 0.086, 0.044, TILE, 0.010, thick=0.006); m.lathe([(0.0035, 0.126), (0.0055, 0.134), (0, 0.144)], 7, GOLD)
        skirt_roof(m, 0.066, 0.036, 0.040, 0.020, TILE)
        n = 5 if m.fine else 2
        for t in range(4):
            with m.at(turn=t * math.pi / 2): [m.column((i / (n - 1) - 0.5) * 0.130 if i < n - 1 else 0.065, 0.065, 0, 0.036, 0.0036, tinted(red, 1.1, 1.1, 1.1) if i % 2 else Paint("plaster", (1.02, 0.97, 0.88)), sides=7) for i in range(n - 1)]; m.box(0.134, 0.004, 0.005, k.trim, 0, 0.034, 0.065, bottom=True)
    for s in (1, -1): standard(m, s * 0.040 - 0.006, 0.080, 0.062, 0.013)


@model("EastEurope/temple@=1")
def idols(m):
    """Carved post in a round ditch, fires burning in its bays"""
    n = 20 if m.fine else 10
    m.disc(0.084, 0.003, Paint("plaster", (0.96, 0.84, 0.62)), n)
    m.lathe([(0.108, FOOT), (0.102, 0.008), (0.096, 0.008), (0.088, 0.0012), (0.080, 0.0010)], n, SOIL)
    def idol(x, z, h, r):
        m.lathe([(r * 1.1, FOOT), (r, h * 0.45), (r * 1.25, h * 0.55), (r * 0.9, h * 0.62), (r * 1.15, h * 0.72), (r * 1.05, h * 0.90), (r * 1.5, h * 0.91), (r * 1.1, h), (0, h * 1.02)], 9 if m.fine else 5, Paint("planks", (0.92, 0.62, 0.40)), x, 0, z)
        if m.fine: m.box(r * 0.5, h * 0.10, r * 0.5, GOLD, x, h * 0.70, z + r * 1.05); m.box(r * 2.5, h * 0.05, r * 2.5, CLOTH, x, h * 0.48, z)
    idol(0, 0, 0.112, 0.0100)
    for i in range(6):
        a = i * math.pi / 3 + math.pi / 6; idol(math.sin(a) * 0.050, math.cos(a) * 0.050, 0.046, 0.0056)
    for i in range(6): a = i * math.pi / 3; hearth(m, math.sin(a) * 0.072, math.cos(a) * 0.072, 0.008)
    if m.fine: person(m, 0.018, 0.030, (0.96, 0.92, 0.82), 3.4, y=0.003); person(m, -0.020, 0.032, (0.70, 0.34, 0.26), 2.8, y=0.003)


@model("NearEast/temple@=1")
def fire_house(m):
    """Fire under four arches and a dome, on a terrace with a wall about its court"""
    brick = Paint("brick", (1.06, 0.82, 0.60)); m.box(0.168, 0.012, 0.168, Paint("ashlar", (0.98, 0.90, 0.78)), foot=FOOT); m.stairs(0.040, 0, 0, 0.012, 0.100, 0.080, STONE, 3)
    with m.at(0, -0.020, 0.012):
        m.cover(m.ring(0.080, 0.080), 0.0012, Paint("plaster", (0.52, 0.42, 0.34))); m.lathe([(0.0090, 0.001), (0.0070, 0.014), (0, 0.030)], 7, Paint("flat", (1.6, 0.72, 0.22)))
        for t in range(4):
            with m.at(turn=t * math.pi / 2): m.arch(0.092, 0.066, 0.014, 0.046, 0.050, brick, z=0.039, parts=7)
        m.cover(m.ring(0.092, 0.092), 0.0662, brick)
        if m.fine: m.box(0.096, 0.006, 0.096, TURQUOISE, 0, 0.056, 0)
        m.lathe([(0.044, 0.066), (0.044, 0.074)], 18 if m.fine else 10, brick); m.dome(0.043, 0.046, 0.074, tinted(brick, 1.04, 1.02, 0.98), 18, rings=6)
        for s in (1, -1): mud_wall(m, [(s * 0.078, 0.092), (s * 0.078, -0.056), (s * 0.046, -0.056)], 0.022, ADOBE, 0.006)
    with m.at(0, 0.052, 0.012): [m.box(w, 0.005, w, STONE, 0, y, 0) for w, y in ((0.028, 0), (0.020, 0.005))]; m.box(0.011, 0.010, 0.011, STONE, 0, 0.010, 0); m.box(0.018, 0.004, 0.018, STONE, 0, 0.020, 0, bottom=True); m.lathe([(0.0060, 0.024), (0.0050, 0.030), (0, 0.040)], 6, Paint("flat", (1.6, 0.72, 0.22)))


@model("EastAsia/temple@=1")
def bright_hall(m):
    """Round upper room over a square hall on a terrace, for the rites of heaven"""
    k = K["EastAsia"]; m.box(0.176, 0.016, 0.176, Paint("plaster", (0.98, 0.86, 0.64)), foot=FOOT); m.box(0.178, 0.003, 0.178, STONE, 0, 0.014, 0)
    for t in range(4):
        with m.at(turn=t * math.pi / 2): m.stairs(0.034, 0, 0, 0.016, 0.106, 0.086, STONE, 3)
    with m.at(y=0.017):
        m.walls(m.ring(0.096, 0.096), 0, 0.038, k.wall)
        for t in range(4):
            with m.at(turn=t * math.pi / 2):
                door(m, 0, 0.048, 0, 0.020, 0.030, frame=LACQUER, leaf=None); n = 6 if m.fine else 2
                for i in range(n - 1): m.bar(((i / (n - 1) - 0.5) * 0.120, 0, 0.060), ((i / (n - 1) - 0.5) * 0.120, 0.034, 0.060), 0.0032, LACQUER, sides=6)
        skirt_roof(m, 0.088, 0.034, 0.030, 0.024, GREYTILE); n = 16 if m.fine else 9
        m.lathe([(0.034, 0.050), (0.034, 0.088)], n, Paint("plaster", (1.06, 1.02, 0.94))); m.lathe([(0.036, 0.060), (0.036, 0.064)], n, LACQUER) if m.fine else None
        m.lathe([(0.032, 0.083), (0.050, 0.082), (0.050, 0.086), (0.028, 0.106), (0.006, 0.122), (0, 0.124)], n, GREYTILE); m.lathe([(0.005, 0.121), (0.008, 0.128), (0.003, 0.136), (0, 0.142)], 8, GOLD)
    for s in (1, -1): cloth_strip(m, s * 0.030, 0.050, 0.0790, 0.013, 0.026)


@model("SouthAsia/temple@=1")
def stupa(m):
    """Dome of brick and plaster with a terrace to walk around, railing, gates of three beams, and three parasols in a small fence on top"""
    white = Paint("plaster", (1.06, 1.00, 0.88)); rail = Paint("marble", (0.98, 0.84, 0.66)); n = 26 if m.fine else 12
    m.lathe([(0.098, FOOT), (0.098, 0.003), (0, 0.003)], n, Paint("paving", (0.98, 0.84, 0.68)))
    m.lathe([(0.068, 0.003), (0.067, 0.022), (0.058, 0.022)], n, white)
    prof = [(0.058 * math.cos(a), 0.022 + 0.054 * math.sin(a)) for a in [i * 1.30 / 7 for i in range(8)]]
    m.lathe(prof + [(0, prof[-1][1] + 0.001)], n, white)
    y = prof[-1][1]; m.box(0.022, 0.011, 0.022, rail, 0, y, 0); m.bar((0, y, 0), (0, y + 0.040, 0), 0.0016, rail, sides=5)
    for i, r in enumerate((0.014, 0.011, 0.008)): m.lathe([(r, y + 0.018 + i * 0.009), (r * 0.5, y + 0.023 + i * 0.009), (0, y + 0.024 + i * 0.009)], 10, rail); m.disc(r, y + 0.0179 + i * 0.009, rail, 10)
    for t in range(4):
        with m.at(turn=t * math.pi / 2 + 0.0):
            for s in (1, -1): m.box(0.0056, 0.040, 0.0056, rail, s * 0.014, 0, 0.096)
            for j in range(3): m.bar((-0.023, 0.028 + j * 0.007, 0.096), (0.023, 0.028 + j * 0.007, 0.096), 0.0020, rail, sides=5)
            if m.fine:
                for i in range(1, 7):
                    a = i * math.pi / 2 / 7 + 0.0; x, z = math.sin(a) * 0.094, math.cos(a) * 0.094; m.box(0.0036, 0.016, 0.0036, rail, x, 0.003, z, turn=a)
                for q in (0.007, 0.013, 0.018): pts = [(math.sin(a) * 0.094, 0.003 + q, math.cos(a) * 0.094) for a in [0.17 + i * 1.23 / 5 for i in range(6)]]; [m.bar(pts[i], pts[i + 1], 0.0011, rail, sides=3) for i in range(5)]
    standard(m, 0.040, 0.108, 0.060, 0.013)


@model("SubSaharan/temple@=1")
def yeha(m):
    """Tall hall of dressed stone with six square pillars before it"""
    stone = Paint("ashlar", (1.08, 0.94, 0.74))
    for i in range(3): m.box(0.140 - 0.010 * i, 0.008, 0.180 - 0.010 * i, stone, 0, 0.008 * i, 0, foot=FOOT if i == 0 else 0)
    m.stairs(0.060, 0, 0, 0.024, 0.118, 0.080, stone, 5)
    with m.at(0, -0.018, 0.024):
        m.walls(m.ring(0.104, 0.110), 0, 0.086, stone); flat_top(m, Kit("SubSaharan", stone, None, "flat", lip=0.007, yard=None), 0.104, 0.110, 0.086)
        for i in range(6): m.box(0.0090, 0.066, 0.0090, stone, (i - 2.5) * 0.0185, 0, 0.083)
        m.box(0.108, 0.010, 0.040, stone, 0, 0.066, 0.074, bottom=True); door(m, 0, 0.055, 0, 0.022, 0.050, frame=STONE, leaf=WOOD)
        for s in (1, -1): cloth_strip(m, s * 0.037, 0.066, 0.0885, 0.012, 0.030)
        if m.fine: [m.box(0.004, 0.006, 0.006, stone, (i - 4.5) * 0.0105, 0.060, 0.0565) for i in range(10)]


@model("America/temple@=1")
def meeting_house(m):
    k = Kit("America", CLAPBOARD, K["America"].roof, "gable", 0.86, 0.008, K["America"].base, trim=K["America"].trim); unit(m, k, 0.120, 0.078, 1, 0, -0.010, math.pi / 2, bays=4, doors=(), seed=1201, rise=1.0); door(m, 0, 0.0506, 0, 0.018, 0.030, frame=CLAPBOARD, leaf=WOOD)
    with m.at(0, 0.034, 0.064): m.box(0.022, 0.032, 0.022, CLAPBOARD); [m.box(0.010, 0.012, 0.0235, HOLE, 0, 0.014, 0), m.box(0.0235, 0.012, 0.010, HOLE, 0, 0.014, 0)] if m.fine else None; m.hip(0.022, 0.022, 0.032, 0.034, k.roof, 0.004, thick=0.003); m.lathe([(0.002, 0.062), (0.0032, 0.068), (0, 0.078)], 6, GOLD)
    for s in (1, -1): m.tree(s * 0.056, 0.036, 0.050); rail_fence(m, [(s * 0.016, 0.076), (s * 0.072, 0.076), (s * 0.074, 0.010)], 0.016)


@model("Egypt/temple@=1")
def chapel(m):
    """Small pylon, court and sanctuary"""
    sand = Paint("ashlar", (1.06, 0.94, 0.74)); m.box(0.150, 0.008, 0.180, sand, foot=FOOT); m.stairs(0.030, 0, 0, 0.008, 0.104, 0.086, sand, 2)
    with m.at(y=0.008):
        for s in (1, -1):
            with m.at(s * 0.043, 0.066):
                o0, o1 = m.ring(0.058, 0.026), m.ring(0.048, 0.016)
                for i in range(4): a, b, c, e = o0[i], o0[(i + 1) % 4], o1[(i + 1) % 4], o1[i]; m.sheet((a[0], 0, a[1]), (b[0], 0, b[1]), (c[0], 0.072, c[1]), (e[0], 0.072, e[1]), sand)
                m.box(0.054, 0.005, 0.022, sand, 0, 0.072, 0, bottom=True)
                if m.fine: [m.box(0.0056, 0.024, 0.002, Paint("plaster", c), x, 0.030, 0.0092) for x, c in ((-0.014, (0.74, 0.30, 0.20)), (0.0, (0.26, 0.46, 0.62)), (0.014, (0.92, 0.70, 0.30)))]
            m.bar((s * 0.020, 0, 0.082), (s * 0.020, 0.094, 0.081), 0.0018, LOG, sides=4); cloth_strip(m, s * 0.020 + 0.006, 0.093, 0.081, 0.011, 0.018, CLOTH); m.colonnade(s * 0.056, 0.040, s * 0.056, -0.020, 4, 0, 0.036, 0.0042, Paint("plaster", (0.98, 0.76, 0.50))); m.box(0.022, 0.006, 0.074, sand, s * 0.063, 0.036, 0.008, bottom=True)
        m.box(0.030, 0.010, 0.022, sand, 0, 0.040, 0.066, bottom=True)
        m.walls(m.ring(0.124, 0.052, 0, -0.056), 0, 0.050, sand); m.box(0.132, 0.007, 0.060, sand, 0, 0.050, -0.056, bottom=True); door(m, 0, -0.030, 0, 0.020, 0.036, frame=CHALK, leaf=WOOD)


@model("Mesoamerica/temple@=1")
def pyramid(m):
    """Three bodies of slope and panel, stairs between broad ramps, a red temple with a comb on top"""
    red = Paint("plaster", (0.74, 0.28, 0.19)); y = 0.0
    for i, w in enumerate((0.180, 0.142, 0.106)):
        o0, o1 = m.ring(w, w), m.ring(w - 0.014, w - 0.014)
        for j in range(4): a, b, c, e = o0[j], o0[(j + 1) % 4], o1[(j + 1) % 4], o1[j]; m.sheet((a[0], FOOT if i == 0 else y, a[1]), (b[0], FOOT if i == 0 else y, b[1]), (c[0], y + 0.010, c[1]), (e[0], y + 0.010, e[1]), red)
        m.box(w - 0.004, 0.013, w - 0.004, STUCCO, 0, y + 0.010, 0, bottom=True)
        if m.fine: m.box(w - 0.002, 0.006, w - 0.002, red, 0, y + 0.0135, 0)
        y += 0.023
    m.stairs(0.040, 0, 0, y, 0.116, 0.044, STUCCO, 11)
    for s in (1, -1): q = [(0.118, 0.0), (0.042, 0.0), (0.042, y + 0.003), (0.048, y + 0.003)]; f = lambda x, p: (x, p[1], p[0]); a, b = s * 0.021, s * 0.027; lo, hi = min(a, b), max(a, b); m.face([f(hi, p) for p in (q[0], q[1], q[2], q[3])], [(0, 0), (.1, 0), (.1, .8), (.09, .8)], red); m.face([f(lo, p) for p in (q[3], q[2], q[1], q[0])], [(.09, .8), (.1, .8), (.1, 0), (0, 0)], red); m.sheet(f(lo, q[0]), f(hi, q[0]), f(hi, q[3]), f(lo, q[3]), red)
    with m.at(0, -0.006, y):
        m.box(0.066, 0.034, 0.044, STUCCO); m.box(0.070, 0.010, 0.048, red, 0, 0.026, 0, bottom=True); [m.box(0.012, 0.022, 0.002, HOLE, x, 0, 0.0222) for x in (-0.018, 0.0, 0.018)]; m.box(0.040, 0.020, 0.008, STUCCO, 0, 0.036, -0.006); [m.box(0.006, 0.010, 0.009, red, x, 0.040, -0.006) for x in (-0.012, 0.0, 0.012)]
    for s in (1, -1): hearth(m, s * 0.038, 0.104, 0.007); cloth_strip(m, s * 0.026, y + 0.026, 0.0190, 0.008, 0.020)


@model("Andes/temple@=1")
def painted_huaca(m):
    clay = Paint("plaster", (1.02, 0.84, 0.58)); c = [Paint("plaster", q) for q in ((0.78, 0.32, 0.20), (0.94, 0.72, 0.32), (1.0, 0.94, 0.82), (0.34, 0.50, 0.58))]; y = 0
    for i, w in enumerate((0.176, 0.140, 0.104)):
        z = -0.012 * i; m.box(w, 0.022, w * 0.90, clay, 0, y, z, foot=FOOT if i == 0 else 0); m.box(w + 0.002, 0.010, w * 0.90 + 0.002, c[i], 0, y + 0.007, z)
        if m.fine: [m.box(0.008, 0.007, 0.0016, c[(i + 2) % 4], ((j + 0.5) / 8 - 0.5) * w, y + 0.0085, z + w * 0.45 + 0.0012) for j in range(8)]
        y += 0.022
    m.stairs(0.026, 0, 0, y, 0.118, 0.022, clay, 9)
    with m.at(0, -0.026, y): unit(m, K["Andes"], 0.070, 0.044, 1, bays=2, doors=(0,), seed=1211, rise=1.0); cloth_strip(m, 0.018, 0.030, 0.0240, 0.012, 0.022)


@model("Oceania/temple@=1")
def heiau(m):
    """Court of stone in two steps, tower of poles under white cloth, images of wood, a small house and an altar"""
    lava = Paint("rubble", (0.62, 0.60, 0.59)); m.box(0.186, 0.014, 0.150, lava, foot=FOOT, top=Paint("rubble", (0.90, 0.86, 0.80))); m.box(0.120, 0.012, 0.076, lava, 0, 0.014, -0.030, top=Paint("rubble", (0.94, 0.90, 0.84))); m.stairs(0.030, 0, 0, 0.014, 0.090, 0.074, lava, 3)
    with m.at(-0.036, -0.036, 0.026):
        for h0, h1, w0, w1 in ((0.0, 0.040, 0.030, 0.026), (0.040, 0.078, 0.026, 0.020)):
            o0, o1 = m.ring(w0, w0), m.ring(w1, w1)
            for j in range(4): a, b, c, e = o0[j], o0[(j + 1) % 4], o1[(j + 1) % 4], o1[j]; m.sheet((a[0], h0, a[1]), (b[0], h0, b[1]), (c[0], h1, c[1]), (e[0], h1, e[1]), Paint("cloth", (1.00, 0.95, 0.84)))
        m.cover(m.ring(0.020, 0.020), 0.078, Paint("cloth", (0.96, 0.9, 0.8)))
        if m.fine: [m.bar((a * 0.0152, 0, b * 0.0152), (a * 0.0098, 0.094, b * 0.0098), 0.0012, LOG, sides=4) for a in (1, -1) for b in (1, -1)]; [m.box(0.0285 - 0.008 * y / 0.08, 0.0018, 0.0285 - 0.008 * y / 0.08, LOG, 0, y, 0) for y in (0.020, 0.040, 0.060)]
    with m.at(0.030, -0.036, 0.026): thatch_gable(m, 0.050, 0.046, 0.008, 0.036, paint=first.PANDANUS, seed=1213, thick=0.007)
    for i in range(7):
        x = (i - 3) * 0.024; h = 0.040 + 0.012 * (i % 2)
        m.lathe([(0.0044, 0.014), (0.0052, h * 0.5), (0.0036, h * 0.62), (0.0062, h * 0.72), (0.0056, h * 0.95), (0.0080, h), (0, h * 1.16)], 7 if m.fine else 4, Paint("planks", (0.72, 0.44, 0.28)), x if abs(x) > 0.01 else 0.018, 0, 0.040)
    m.box(0.024, 0.012, 0.016, lava, -0.060, 0.014, 0.056); basket(m, -0.060, 0.056, 0.005, 0.026)


@model("NorthAmerica/temple@=1")
def mound_shrine(m):
    """Small house on a mound of earth, tall posts around"""
    o = outline(0.170, 0.160, 20 if m.fine else 9, 4.0); h = 0.034
    grid(m, [[(x * q, t, z * q) for x, z in o] for t, q in ((-0.03, 1.10), (h * 0.5, 0.94), (h, 0.78))], Paint("garden", (0.74, 0.84, 0.54)), around(o), [0.02, 0.5, 0.95], lambda r, c, p: (1, 1, 1), wrap=True); m.cover([(x * 0.78, z * 0.78) for x, z in o[:-1]], h, Paint("plaster", (0.94, 0.82, 0.60)))
    m.stairs(0.026, 0, 0, h, 0.092, 0.058, WOOD, 5)
    with m.at(0, -0.012, h): bark_house(m, 0.084, 0.056, 1215, 0.050, 1)
    for i, (x, z) in enumerate(((-0.052, 0.046), (0.052, 0.046), (-0.030, 0.056), (0.030, 0.056))): m.lathe([(0.0044, h - 0.01), (0.0040, h + 0.020), (0.0062, h + 0.028), (0.0044, h + 0.040), (0, h + 0.050)], 7, Paint("planks", ((0.86, 0.50, 0.32), (0.84, 0.70, 0.46), (0.52, 0.56, 0.56), (0.80, 0.34, 0.24))[i]), x, 0, z)


@model("Steppe/temple@=1")
def sky_cairn(m):
    """Cairn with a pole and streamers, standing stones and a white tent"""
    m.disc(0.088, 0.002, Paint("plaster", (0.90, 0.80, 0.60)), 16); rng = np.random.default_rng(1217)
    for i in range(26 if m.fine else 7): a, r = rng.uniform(0, 6.28), rng.uniform(0, 0.026); boulder(m, math.sin(a) * r, math.cos(a) * r - 0.006, 0.0095, y=(0.026 - r) * 0.75, seed=1220 + i) if m.fine else m.lathe([(0.030, 0), (0.016, 0.018), (0, 0.028)], 8, STONE, 0, 0, -0.006)
    m.bar((0, 0.01, -0.006), (0, 0.086, -0.006), 0.0018, LOG, sides=5)
    for i in range(8): a = i * math.pi / 4 + 0.2; x, z = math.sin(a) * 0.056, math.cos(a) * 0.056 - 0.006; m.bar((0, 0.078, -0.006), (x, 0.004, z), 0.0008, ROPE_, sides=3); [cloth_strip(m, x * t, 0.078 + (0.004 - 0.078) * t, z * t - 0.006 * (1 - t), 0.0075, 0.012, (CLOTH, CLOTH2, Paint("cloth", (0.96, 0.92, 0.84)))[(i + j) % 3], turn=a) for j, t in enumerate((0.3, 0.55, 0.8))] if m.fine else None
    for x, z, h in ((-0.070, 0.036, 0.040), (-0.052, 0.054, 0.032), (0.064, 0.046, 0.036)): m.box(0.010, h, 0.0060, tinted(STONE, 0.92, 0.88, 0.84), x, 0, z, turn=0.3, foot=FOOT)
    with m.at(0.056, -0.040): felt_tent(m, 0.030, 1219, 0.020)


def stalls(m, ground, house):
    """Market of peoples without halls of their own kind for it: [house] at the back, stalls before it"""
    m.cover(outline(0.190, 0.150, 18, 4.0)[:-1], 0.0025, ground)
    house(m)
    for i, (x, z) in enumerate(((-0.062, 0.012), (-0.020, 0.018), (0.022, 0.012), (0.062, 0.018), (-0.042, 0.050), (0.002, 0.054), (0.046, 0.050))):
        awning(m, x, z, 0.002, 0.030, 0.022, 0.024, (CLOTH, CLOTH2, Paint("cloth", (0.96, 0.90, 0.76)))[i % 3])
        if m.fine: [basket(m, x - 0.007 + 0.007 * j, z, 0.0036, 0.002, full=((0.94, 0.72, 0.34), (0.80, 0.34, 0.22), (0.62, 0.72, 0.36), (0.60, 0.40, 0.26))[(i + j) % 4]) for j in range(3)]
        if i % 2: person(m, x + 0.006, z + 0.016, ((0.80, 0.36, 0.26), (0.90, 0.84, 0.68), (0.44, 0.48, 0.62))[i % 3], 3.0, y=0.002)


def _tents(m):
    for x in (-0.052, 0.012):
        with m.at(x, -0.044): felt_tent(m, 0.030, 1230, 0.022)
    cart(m, 0.064, -0.040, 0.5)


def _bark(m):
    with m.at(0, -0.044): bark_house(m, 0.130, 0.050, 1231, 0.048, 2)


def _reed(m):
    for x in (-0.044, 0.044):
        with m.at(x, -0.044): porch_posts(m, [(a * 0.030, b * 0.018) for a in (1, -1) for b in (1, -1)], 0.024); thatch_gable(m, 0.078, 0.060, 0.022, 0.028, paint=first.PANDANUS, seed=1232, thick=0.008)


MODELS["Steppe/market@=1"] = lambda m: stalls(m, Paint("plaster", (0.94, 0.82, 0.60)), _tents)
MODELS["NorthAmerica/market@=1"] = lambda m: stalls(m, Paint("plaster", (0.94, 0.82, 0.60)), _bark)
MODELS["Oceania/market@=1"] = lambda m: stalls(m, Paint("plaster", (1.00, 0.90, 0.70)), _reed)


# --- the land: "works/Culture/what@=1", joined to the others by build_works.py ---

WORKS = {}


def farmstead(k, seed):
    """Store with wide doors, a shed beside it, the crop in front"""
    def make(m):
        unit(m, k, 0.110, 0.062, 1, 0, -0.014, bays=3, doors=(1,), seed=seed, rise=k.rise * 1.1); unit(m, k, 0.050, 0.046, 1, 0.080, -0.010, bays=1, doors=(), seed=seed + 1)
        m.box(0.030, k.storey * 0.78, 0.0018, HOLE, 0, 0, 0.0176)
        if not m.fine: return
        [m.box(0.014, k.storey * 0.74, 0.0022, WOOD, s * 0.0225, 0, 0.0184) for s in (1, -1)]
        for i, x in enumerate((-0.046, -0.034, -0.040)): jar(m, x, 0.026 + 0.008 * (i == 2), 0.013)
        mound(m, 0.040, 0.034, 0.014, 0.011, Paint("plaster", (0.94, 0.72, 0.34)), seed + 2); cart(m, 0.000, 0.046, 0.25); planting(m, k, -0.070, 0.016, 0.040)
    return make


def stable(k, seed):
    def make(m):
        unit(m, k, 0.130, 0.048, 1, 0, -0.016, bays=4, doors=(0, 1, 2, 3), portico=True, seed=seed)
        if m.fine: woodpile(m, 0.050, 0.036, 0, 0.026, 2); mound(m, -0.046, 0.040, 0.014, 0.009, Paint("thatch", (0.96, 0.86, 0.60)), seed + 1); basket(m, 0.0, 0.036, 0.006)
    return make


def small_fort(k, face, merlon, cap, seed):
    """Square fort: four towers, a gate, quarters for the garrison about a yard"""
    def make(m):
        q, h, t, w = 0.100, 0.046, 0.070, 0.042
        m.box(2 * q, 0.003, 2 * q, Paint("plaster", (0.92, 0.80, 0.58)), foot=FOOT)
        for s in (1, -1): face(m, (s * 0.022 if s > 0 else -q, q), (q if s > 0 else -0.022, q), h); m.box(0.078, h, 0.012, merlon, s * 0.061, 0, q - 0.007)
        for a in (1, 2, 3):
            with m.at(turn=a * math.pi / 2): m.box(2 * q, h, 0.014, merlon if a == 2 else k.wall if k.wall.slot == PLAIN else merlon, 0, 0, q - 0.007, foot=FOOT)
        if m.fine:
            for a in range(4):
                with m.at(turn=a * math.pi / 2): [m.box(0.010, 0.007, 0.006, merlon, (i - 3) * 0.022, h, q - 0.003) for i in range(7)]
        for a in (1, -1):
            for b in (1, -1):
                with m.at(a * q, b * q):
                    m.box(w, t, w, merlon, foot=FOOT, top=WALK)
                    if cap: cap(m, w, t)
                    elif m.fine:
                        for e in range(4):
                            with m.at(turn=e * math.pi / 2): [m.box(0.009, 0.008, 0.006, merlon, (i - 1) * 0.0165, t, w / 2 - 0.003) for i in range(3)]
        m.arch(0.048, 0.064, 0.034, 0.024, 0.036, merlon, z=q - 0.004, foot=FOOT, parts=5); cloth_strip(m, 0, 0.060, q + 0.0140, 0.016, 0.022)
        unit(m, k, 0.110, 0.040, 1, 0, -0.062, bays=3, doors=(1,), seed=seed)
        for s in (1, -1): unit(m, k, 0.066, 0.030, 1, s * 0.064, 0.014, -s * math.pi / 2, bays=2, doors=(0,), seed=seed + 1)
        standard(m, 0.012, 0.012, 0.104, 0.030)
        if m.fine: person(m, -0.014, 0.046, (0.72, 0.30, 0.24), 0.0, y=0.003); person(m, 0.016, 0.060, (0.50, 0.42, 0.34), 0.3, y=0.003); hearth(m, -0.016, 0.000, 0.008)
    return make


def larger(make):
    def made(m):
        with m.at(scale=1.34): make(m)
    return made


for _i, (_c, _k) in enumerate(KITS.items()):
    WORKS[f"works/{_c}/barn@=1"] = farmstead(_k, 1300 + _i * 10)
    WORKS[f"works/{_c}/byre@=1"] = stable(_k, 1304 + _i * 10)
    _plain = copy.copy(_k); _plain.frame = _plain.salient = _plain.chimney = False      # many small houses: plainer
    _face, _merlon, _cap = FORTS[_c]
    if _c == "NorthEurope": _cap = lambda m, w, y: (m.box(w * 0.9, 0.018, w * 0.9, Paint("planks", (0.66, 0.50, 0.35)), 0, y, 0), m.hip(w * 0.9, w * 0.9, y + 0.018, 0.032, THATCH, 0.012, thick=0.008))
    WORKS[f"works/{_c}/fort@=1"] = larger(small_fort(_plain, _face, _merlon, _cap, 1306 + _i * 10))
WORKS["works/Steppe/fort@=1"] = larger(small_fort(Kit("Steppe", Paint("plaster", (0.98, 0.84, 0.62)), THATCH, "thatch", 0.6), *FORTS["Steppe"], 1450))
for _c in (*KITS, "Steppe", "NorthAmerica", "Oceania"): WORKS[f"works/{_c}/post@=1"] = MODELS[f"{_c}/market@=1"]
