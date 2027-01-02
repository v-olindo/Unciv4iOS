"""Towns of the first era: six plans of dwellings for each of the fourteen cultures. What each is modelled after, with sources: docs/ios-port/Buildings.md.
Fronts face +z. The names are those the game asks for (cottage, house, courtyard, villa, row, tenement), whatever a people really built at that size."""
import functools
import math
from mesh import Paint, FOOT, WALL, ROOF, NATION1, NATION2
from forms import *

MODELS = {}


def model(*names, **options):
    def register(make):
        for name in names: MODELS[name] = functools.partial(make, **options) if options else make
        return make
    return register


# --- Mediterranean: huts of the Palatine and of hut urns; houses like the clay models of Argos and Perachora ---

def latial_hut(m, w, d, seed=1, h=0.030, rise=0.046, porch=True):
    """Oval, posts and daub on a few stones; thatch held down by crossed poles, smoke leaves under the gables"""
    round_wall(m, w, d, h, DAUB, 16, 2.6, seed=seed, foot=ROUGH)
    thatch_round(m, w * 1.24, d * 1.34, h - 0.003, rise, ridge=w * 0.46, sides=20, power=2.5, seed=seed, lift=[(0.0, 0.42, 0.010)], moss=0.3)
    ridge_sticks(m, w * 0.46, h + rise - 0.002, 7, 0.015, sag=0)
    door(m, 0, d / 2 * 1.02, 0, 0.021, min(0.027, h * 0.90), leaf=WOOD)
    if m.fine:
        if porch: porch_posts(m, [(-0.019, d / 2 + 0.012), (0.019, d / 2 + 0.012)], h + 0.006, 0.0019)
        for s in (1, -1):    # small smoke holes under the ends of the ridge
            m.face([(s * w * 0.27, h + rise * 0.74, s * 0.008), (s * w * 0.27, h + rise * 0.74, -s * 0.008), (s * w * 0.235, h + rise * 0.92, 0)], [(0, 0), (.02, 0), (.01, .3)], HOLE)


def megaron(m, w, d, seed=1, h=0.036, rise=0.050, front=0.026):
    """House with its narrow side to the front: a porch on two posts, steep thatch. [w] is the width of the front"""
    with m.at(turn=-math.pi / 2):        # its ridge runs from front to back
        for x0, x1 in ((-d / 2, d / 2 - front),):
            k = (x0 + x1) / 2
            with m.at(k, 0):
                l = x1 - x0
                o = [(-l / 2, w / 2), (l / 2, w / 2), (l / 2, -w / 2), (-l / 2, -w / 2)]
                m.walls(o, 0, h, DAUB, below=-FOOT)
                if m.fine: m.box(l + 0.006, 0.008, w + 0.006, ROUGH, foot=FOOT)
                gable_wall(m, l, w, h, rise * 0.94, DAUB, l / 2)
                gable_wall(m, l, w, h, rise * 0.94, DAUB, -l / 2)
        thatch_gable(m, d + 0.012, w * 1.32, h - 0.006, rise + 0.008, seed=seed, flare=0.004)
        if m.fine:
            ridge_sticks(m, d, h + rise + 0.001, 11, 0.014)
            for z in (w / 2 - 0.004, -w / 2 + 0.004):      # walls reach out beside the porch
                m.box(front * 0.5, h, 0.007, DAUB, d / 2 - front * 0.75, 0, z, foot=FOOT)
        porch_posts(m, [(d / 2 - 0.004, w * 0.24), (d / 2 - 0.004, -w * 0.24)], h + 0.008, 0.0026, Paint("planks", (0.62, 0.30, 0.20)))
        if m.fine: m.bar((d / 2 - 0.004, h + 0.002, -w / 2), (d / 2 - 0.004, h + 0.002, w / 2), 0.0026, LOG, sides=5)
    door(m, 0, d / 2 - front, 0, 0.022, 0.031, leaf=WOOD)
    if m.fine: window(m, 0, d / 2 - front, h + 0.010, 0, 0.012, 0.010)


@model("Mediterranean/cottage@0")
def med_cottage(m):
    latial_hut(m, 0.088, 0.062, 3)
    jar(m, 0.046, 0.030, 0.016); jar(m, 0.055, 0.022, 0.012); woodpile(m, -0.048, 0.018, 0.4)


@model("Mediterranean/house@0")
def med_house(m):
    with m.at(-0.022, -0.004): latial_hut(m, 0.100, 0.070, 5, rise=0.050)
    with m.at(0.054, 0.012, turn=-0.5): latial_hut(m, 0.050, 0.044, 6, h=0.022, rise=0.032, porch=False)
    hearth(m, 0.014, 0.056, 0.009)
    jar(m, -0.070, 0.036, 0.015); basket(m, 0.032, 0.050)
    hurdle(m, [(-0.082, 0.010), (-0.086, 0.044), (-0.060, 0.060)], 0.016)


@model("Mediterranean/villa@0")
def med_villa(m):
    with m.at(-0.030, -0.002): megaron(m, 0.070, 0.120, 8)
    with m.at(0.046, -0.022, turn=0.15): latial_hut(m, 0.060, 0.052, 9, h=0.023, rise=0.036, porch=False)
    hurdle(m, [(0.010, 0.052), (0.040, 0.056), (0.074, 0.046), (0.082, 0.014)], 0.016)
    jar(m, 0.022, 0.030, 0.018); jar(m, 0.034, 0.034, 0.014); rack(m, 0.054, 0.032, 0.3)


@model("Mediterranean/row@0")
def med_row(m):
    for x, w, d, s in ((-0.056, 0.050, 0.088, 11), (0.000, 0.054, 0.096, 12), (0.056, 0.048, 0.084, 13)):
        with m.at(x, 0.0 if s != 12 else 0.004): megaron(m, w, d, s, h=0.032 if s % 2 else 0.036, rise=0.036, front=0.018)
    jar(m, 0.028, 0.052, 0.015); woodpile(m, -0.028, 0.046, 0.0, 0.022, 2)


@model("Mediterranean/courtyard@0")
def med_courtyard(m):
    with m.at(0, -0.044): latial_hut(m, 0.112, 0.062, 15, rise=0.046)
    with m.at(-0.062, 0.016, turn=math.pi / 2): latial_hut(m, 0.064, 0.046, 16, h=0.023, rise=0.034, porch=False)
    stilts_store(m, 0.060, 0.012, turn=-math.pi / 2, wall=WATTLE)
    hurdle(m, [(-0.086, 0.052), (-0.050, 0.068), (-0.014, 0.071)], 0.017)
    hurdle(m, [(0.018, 0.071), (0.056, 0.066), (0.086, 0.046)], 0.017)
    hearth(m, 0.006, 0.022); jar(m, 0.022, -0.006, 0.014)


@model("Mediterranean/tenement@0")
def med_tenement(m):
    with m.at(0.004, 0.002): megaron(m, 0.084, 0.100, 18, h=0.044, rise=0.054, front=0.024)
    jar(m, 0.052, 0.040, 0.018); jar(m, 0.058, 0.028, 0.014); woodpile(m, -0.054, 0.020, math.pi / 2, 0.040)


# --- North-western Europe: roundhouses of Britain; longhouses of the continent and the north ---

def roundhouse(m, r, seed=1, h=0.030, steep=0.92, porch=True):
    """Ring of posts and daub, a cone of thatch that nearly touches the ground and lifts over the porch"""
    round_wall(m, 2 * r, 2 * r, h, DAUB, 18, 2.0, seed=seed)
    eave = r * 1.34
    top = eave * steep * 1.06
    thatch_round(m, 2 * eave, 2 * eave, h - (eave - r) * steep * 0.86, top, sides=22, seed=seed, bulge=0.035, thick=0.013, lift=[(0.0, 0.40, 0.017)], moss=0.75, steps=6)
    apex = h - (eave - r) * steep * 0.86 + top
    if m.fine: m.lathe([(0.0050, apex - 0.006), (0.0062, apex + 0.001), (0.0030, apex + 0.005), (0, apex + 0.008)], 7, tinted(THATCH, 0.72, 0.70, 0.66))
    door(m, 0, r * 1.04, 0, 0.022 if porch else 0.016, h * 0.92, leaf=WOOD if porch else None)
    if m.fine and porch:
        porch_posts(m, [(-0.017, eave * 0.96), (0.017, eave * 0.96)], h - 0.003, 0.0019)
        m.bar((-0.021, h - 0.003, eave * 0.96), (0.021, h - 0.003, eave * 0.96), 0.0017, LOG, sides=5)


def longhouse(m, w, d, seed=1, h=0.030, rise=0.056, wall=None, moss=1.0, open_end=True):
    """Low walls of split trunks, a great mossy roof whose gable juts out over the entrance at the right end"""
    wall = wall or Paint("planks", (0.56, 0.47, 0.37))
    m.walls(m.ring(w, d), 0, h, wall, below=-FOOT)
    thatch_gable(m, w + (0.030 if open_end else 0.016), d * 1.42, h - 0.010, rise + 0.012, seed=seed, moss=moss, flare=0.005, thick=0.013, parts=8, sag=0.005)
    for x in (w / 2, -w / 2): gable_wall(m, w, d, h, rise * 0.92, wall, x)
    if not m.fine: return
    ridge_sticks(m, w, h + rise + 0.001, 15, 0.014)
    if open_end:
        x = w / 2 + 0.010
        porch_posts(m, [(x, d * 0.42), (x, -d * 0.42), (x, 0.0)], h + 0.002, 0.0026)
        m.bar((x, h + 0.004, -d * 0.50), (x, h + 0.004, d * 0.50), 0.0024, LOG, sides=5)
        m.bar((x, h, 0), (x, h + rise * 0.9, 0), 0.0022, LOG, sides=5)
    door(m, w / 2, 0, math.pi / 2, 0.024, 0.030, leaf=WOOD)
    door(m, -w * 0.18, d / 2, 0, 0.020, 0.026)


@model("NorthEurope/cottage@0")
def north_cottage(m):
    roundhouse(m, 0.040, 21)
    woodpile(m, 0.052, 0.040, -0.6, 0.026); basket(m, -0.040, 0.052)


@model("NorthEurope/house@0")
def north_house(m):
    with m.at(-0.022, -0.002): roundhouse(m, 0.052, 22)
    with m.at(0.064, -0.014): roundhouse(m, 0.022, 23, h=0.022, porch=False)
    hurdle(m, [(0.040, 0.050), (0.066, 0.052), (0.088, 0.034), (0.094, 0.004)], 0.018)
    hearth(m, 0.046, 0.030, 0.008)


@model("NorthEurope/villa@0")
def north_villa(m):
    longhouse(m, 0.140, 0.060, 24)
    woodpile(m, 0.020, 0.050, 0, 0.036); jar(m, -0.056, 0.046, 0.014, paint=ASH)


@model("NorthEurope/row@0")
def north_row(m):
    with m.at(-0.040, -0.006): roundhouse(m, 0.036, 25)
    with m.at(0.044, 0.004): roundhouse(m, 0.034, 26, steep=0.86)
    rack(m, 0.002, 0.050, 0.1)


@model("NorthEurope/courtyard@0")
def north_courtyard(m):
    with m.at(-0.030, -0.034): roundhouse(m, 0.046, 27)
    stilts_store(m, 0.058, -0.030, wall=WATTLE, seed=28)
    hurdle(m, [(-0.090, 0.000), (-0.084, 0.044), (-0.046, 0.072), (-0.008, 0.076)], 0.020)
    hurdle(m, [(0.022, 0.076), (0.064, 0.064), (0.090, 0.026), (0.092, -0.010)], 0.020)
    hearth(m, 0.030, 0.026); woodpile(m, -0.056, 0.040, 0.7, 0.026)


@model("NorthEurope/tenement@0")
def north_tenement(m):
    with m.at(0, -0.008): longhouse(m, 0.118, 0.058, 29, rise=0.050, wall=DAUB, moss=0.6)
    with m.at(0.010, 0.040): woodpile(m, 0, 0, 0, 0.030, 2)
    rack(m, -0.040, 0.046, -0.2)


# --- Eastern Europe: log houses, some dug in under turf, as at Biskupin and Berezovo ---

PINE = Paint("planks", (0.80, 0.59, 0.40))            # peeled, still yellow
SILVERED = Paint("shingles", (0.92, 0.87, 0.79))     # split boards after some winters


def log_house(m, w, d, seed=1, h=0.036, rise=0.038, roof="thatch", porch=False, moss=0.9):
    n = 6
    for a, b in (((-w / 2, d / 2), (w / 2, d / 2)), ((w / 2, -d / 2), (-w / 2, -d / 2)), ((w / 2, d / 2), (w / 2, -d / 2)), ((-w / 2, -d / 2), (-w / 2, d / 2))): log_wall(m, a, b, h, n, paint=PINE, ends=0.005)
    for x in (w / 2, -w / 2): gable_wall(m, w, d, h, rise * 0.92, Paint("planks", (0.80, 0.62, 0.43)), x)
    if roof == "planks":
        paint = SILVERED
        m.gable(w, d, h, rise, paint, OLDWOOD, 0.013, end=0.012, thick=0.006)
        if m.fine:
            for s in (1, -1): m.bar((-w / 2 - 0.012, h + 0.002, s * (d / 2 + 0.010)), (w / 2 + 0.012, h + 0.002, s * (d / 2 + 0.010)), 0.0022, OLDWOOD, sides=5)
            m.bar((-w / 2 - 0.016, h + rise + 0.002, 0), (w / 2 + 0.018, h + rise + 0.004, 0), 0.0030, OLDWOOD, 0.0024, sides=5)
    else:
        paint = THATCH if roof == "thatch" else Paint("garden", (0.62, 0.70, 0.48))
        thatch_gable(m, w + 0.022, d * 1.34, h - 0.003, rise + 0.008, paint=paint, seed=seed, moss=moss if roof == "thatch" else 0.3, thick=0.012 if roof == "thatch" else 0.009)
        if roof == "thatch": ridge_sticks(m, w, h + rise + 0.001, 9, 0.013)
    door(m, w * 0.12, d / 2 + 0.003, 0, 0.021, h * 0.78, leaf=WOOD)
    if m.fine: window(m, -w * 0.25, d / 2 + 0.003, h * 0.45, 0, 0.012, 0.008)
    if porch:
        porch_posts(m, [(w * 0.12 - 0.018, d / 2 + 0.020), (w * 0.12 + 0.018, d / 2 + 0.020)], h * 0.94, 0.0020)
        m.slope((w * 0.12 - 0.024, h * 0.90, d / 2 + 0.024), (w * 0.12 + 0.024, h * 0.90, d / 2 + 0.024), (w * 0.12 + 0.024, h * 1.12, d / 2), (w * 0.12 - 0.024, h * 1.12, d / 2), Paint("shingles", (0.84, 0.79, 0.71)), 0.004)


def dugout(m, w, d, seed=1):
    """Half under the ground, its turf roof rising from the grass"""
    thatch_round(m, w, d, 0.004, 0.036, ridge=w * 0.52, paint=Paint("garden", (0.58, 0.66, 0.46)), sides=18, power=4, bulge=0.22, thick=0.006, seed=seed, moss=0.2, lift=[(0.0, 0.5, 0.010)], sooty=False)
    with m.at(0, d / 2 - 0.010):
        for s in (1, -1): log_wall(m, (s * 0.016, -0.004), (s * 0.016, 0.018), 0.022, 4, ends=0.002)
        door(m, 0, 0.0, 0, 0.022, 0.024)
        m.slope((-0.021, 0.022, 0.021), (0.021, 0.022, 0.021), (0.021, 0.032, -0.012), (-0.021, 0.032, -0.012), OLDWOOD, 0.004)
    if m.fine: m.lathe([(0.006, 0.030), (0.0045, 0.046), (0.003, 0.046)], 6, CLAY, w * 0.16, 0, 0)


@model("EastEurope/cottage@0")
def east_cottage(m):
    log_house(m, 0.082, 0.058, 31)
    woodpile(m, -0.052, 0.006, math.pi / 2, 0.036); basket(m, 0.042, 0.038)


@model("EastEurope/house@0")
def east_house(m):
    with m.at(-0.024, 0): log_house(m, 0.096, 0.064, 32, porch=True, roof="planks")
    with m.at(0.056, 0.004): dugout(m, 0.058, 0.066, 33)
    woodpile(m, 0.014, 0.050, 0, 0.022, 2)


@model("EastEurope/villa@0")
def east_villa(m):
    with m.at(-0.014, -0.008): log_house(m, 0.124, 0.070, 34, h=0.040, rise=0.048, porch=True)
    stilts_store(m, 0.078, 0.010, 0.032, 0.030, wall=LOG, roof=THATCH, seed=35, turn=-0.3)
    hurdle(m, [(-0.088, 0.000), (-0.090, 0.040), (-0.060, 0.056), (-0.030, 0.056)], 0.018)


@model("EastEurope/row@0")
def east_row(m):
    for x, s, r in ((-0.050, 36, "thatch"), (0.046, 37, "planks")):
        with m.at(x, 0): log_house(m, 0.078, 0.062, s, roof=r)
    woodpile(m, 0.000, 0.044, 0, 0.020)


@model("EastEurope/courtyard@0")
def east_courtyard(m):
    with m.at(-0.010, -0.044): log_house(m, 0.110, 0.056, 38)
    with m.at(-0.062, 0.022, turn=math.pi / 2): dugout(m, 0.060, 0.052, 39)
    stilts_store(m, 0.064, 0.008, wall=LOG, seed=40, turn=-math.pi / 2)
    rail_fence(m, [(-0.088, 0.060), (-0.020, 0.072)], 0.018); rail_fence(m, [(0.016, 0.072), (0.086, 0.060), (0.092, -0.012)], 0.018)
    hearth(m, 0.004, 0.018)


@model("EastEurope/tenement@0")
def east_tenement(m):
    log_house(m, 0.116, 0.076, 41, h=0.044, rise=0.048, roof="planks", porch=True)
    woodpile(m, -0.036, 0.050, 0, 0.040)


# --- Egypt: mud brick under plaster, after Kahun, the workmen's village of Amarna and clay "soul houses" ---

LIME = Paint("plaster", (1.02, 0.97, 0.88), WALL)
EARTHEN = Paint("plaster", (0.92, 0.80, 0.63), WALL)
PALM = Paint("planks", (0.66, 0.52, 0.36))


def awning(m, x, z, y, w, d, h=0.022, cloth=None):
    """Mats on poles against the sun"""
    if m.far: return
    for sx in (1, -1):
        for sz in (1, -1): m.bar((x + sx * w / 2, y - 0.002, z + sz * d / 2), (x + sx * w / 2, y + h, z + sz * d / 2), 0.0013, PALM, 0.0011, sides=4)
    q = [(x - w * 0.56, y + h, z + d * 0.58), (x + w * 0.56, y + h + 0.001, z + d * 0.56), (x + w * 0.55, y + h + 0.002, z - d * 0.57), (x - w * 0.57, y + h, z - d * 0.56)]
    paint = cloth or REED
    m.face(q, [(0, 0), (w * 1.25, 0), (w * 1.25, .9), (0, .9)], paint)
    m.face([(a, b - 0.0015, c) for a, b, c in q[::-1]], [(0, 0), (w * 1.25, 0), (w * 1.25, .9), (0, .9)], tinted(paint, 0.6, 0.6, 0.6))


def steps_up(m, x, z, w, d, h, turn=0.0, paint=EARTHEN, count=6):
    """Solid outer stair rising to the right along a wall"""
    with m.at(x, z, 0, turn):
        if m.far: count = 1
        for i in range(count):
            t = h * (i + 1) / count
            l = w * (1 - i / count)
            m.box(l, t, d, paint, w / 2 - l / 2, 0, 0, foot=FOOT)


def nile_house(m, w, d, h=0.034, seed=1, upper=None, doors=(0.0,), paint=LIME, beams=5):
    top = mud_block(m, w, d, h, paint, seed=seed, beams=beams)
    for k in doors: door(m, k * w, d / 2 + 0.0005, 0, 0.019, 0.027, frame=Paint("planks", (0.62, 0.34, 0.22)), narrow=0.94)
    if m.fine:
        for k in (-0.34, 0.34):
            if all(abs(k - q) > 0.2 for q in doors): window(m, k * w, d / 2 + 0.0005, h * 0.62, 0, 0.009, 0.007)
    if upper:
        uw, ud, ux, uz = upper
        mud_block(m, uw, ud, 0.026, paint, ux, uz, top, seed=seed + 50, lip=0.004, sunk=0.005, beams=3)
        door(m, ux, uz + ud / 2 + 0.0005, 0, 0.014, 0.019, y=top, sill=False)
    return top


@model("Egypt/cottage@0")
def nile_cottage(m):
    top = nile_house(m, 0.080, 0.062, 0.032, 51, paint=EARTHEN)
    steps_up(m, 0.046, -0.008, 0.044, 0.013, top, math.pi / 2)
    jar(m, -0.030, 0.040, 0.016); jar(m, -0.020, 0.042, 0.013); basket(m, 0.014, -0.010, 0.007, top)


@model("Egypt/house@0")
def nile_big(m):
    top = nile_house(m, 0.104, 0.074, 0.036, 52, upper=(0.046, 0.040, -0.024, -0.012))
    awning(m, 0.028, -0.004, top, 0.036, 0.042)
    steps_up(m, 0.058, -0.006, 0.052, 0.013, top, math.pi / 2, LIME)
    jar(m, 0.030, 0.046, 0.016); jar(m, 0.020, 0.048, 0.012); jar(m, 0.030, 0.006, 0.010, top)


@model("Egypt/villa@0")
def nile_villa(m):
    """Portico in front of the rooms, as in the clay models"""
    with m.at(0, -0.022): top = nile_house(m, 0.128, 0.062, 0.040, 53, upper=(0.060, 0.038, 0.024, -0.006), doors=(-0.26, 0.10))
    m.box(0.128, 0.006, 0.040, LIME, 0, 0.032, 0.026, bottom=True)
    for x in (-0.056, -0.019, 0.019, 0.056):
        m.lathe([(0.0038, FOOT), (0.0032, 0.004), (0.0030, 0.026), (0.0046, 0.031), (0.0046, 0.033)], 8, Paint("plaster", (0.98, 0.94, 0.84)), x, 0, 0.040)
    mud_wall(m, [(-0.064, 0.044), (-0.064, 0.068), (-0.014, 0.068)], 0.020, LIME); mud_wall(m, [(0.014, 0.068), (0.064, 0.068), (0.064, 0.044)], 0.020, LIME)
    awning(m, -0.036, -0.020, top, 0.036, 0.034)
    jar(m, -0.050, 0.054, 0.015)


@model("Egypt/row@0")
def nile_row(m):
    """Three houses wall to wall, as in the workmen's villages"""
    for x, w, h, s in ((-0.056, 0.056, 0.032, 54), (0.0, 0.054, 0.037, 55), (0.055, 0.054, 0.033, 56)):
        with m.at(x, 0): top = nile_house(m, w, 0.092, h, s, paint=EARTHEN if s % 2 else LIME, beams=3, upper=(0.030, 0.030, 0.0, -0.024) if s == 55 else None)
        if s != 55: awning(m, x, -0.020, top, 0.028, 0.026)
    jar(m, 0.028, 0.054, 0.014)


@model("Egypt/courtyard@0")
def nile_courtyard(m):
    with m.at(0, -0.044): top = nile_house(m, 0.166, 0.056, 0.036, 57, upper=(0.050, 0.036, -0.044, -0.004), doors=(-0.20, 0.18))
    with m.at(-0.064, 0.022, turn=math.pi / 2): nile_house(m, 0.072, 0.038, 0.028, 58, paint=EARTHEN)
    mud_wall(m, [(-0.083, 0.060), (-0.083, 0.072), (-0.014, 0.072)], 0.022, EARTHEN); mud_wall(m, [(0.016, 0.072), (0.083, 0.072), (0.083, -0.016)], 0.022, EARTHEN)
    awning(m, 0.030, -0.046, top, 0.050, 0.030)
    for x, z in ((0.052, -0.004), (0.066, 0.004)):       # beehive bins for grain
        m.lathe([(0.011, FOOT), (0.0115, 0.008), (0.009, 0.020), (0.004, 0.027), (0, 0.028)], 10, EARTHEN, x, 0, z)
    hearth(m, 0.000, 0.030, 0.008)


@model("Egypt/tenement@0")
def nile_tenement(m):
    top = nile_house(m, 0.112, 0.088, 0.040, 59, doors=(-0.22,))
    two = mud_block(m, 0.084, 0.060, 0.034, LIME, 0.008, -0.010, top, seed=60, beams=4)
    door(m, -0.006, 0.0205, 0, 0.016, 0.023, y=top, sill=False)
    awning(m, 0.014, -0.010, two, 0.044, 0.034)
    steps_up(m, 0.062, 0.000, 0.060, 0.013, top, math.pi / 2, LIME)
    jar(m, 0.034, 0.052, 0.017); jar(m, 0.022, 0.053, 0.013)


def mud_wall(m, points, h=0.020, paint=MUD, thick=0.008, coping=None):
    """Wall around a yard, rounded on top"""
    for i, ((x0, z0), (x1, z1)) in enumerate(zip(points, points[1:])):
        length = math.hypot(x1 - x0, z1 - z0)
        turn = math.atan2(-(z1 - z0), x1 - x0)
        with m.at((x0 + x1) / 2, (z0 + z1) / 2, 0, turn):
            n = max(1, int(length / 0.022)) if m.fine else 1
            l = length / 2 + thick * 0.45
            wob = Wobble(int((x0 * 977 + z1 * 613) * 100) % 1000, 0.03)
            prof = [(thick / 2 * 1.15, FOOT), (thick / 2, h * 0.5), (thick / 2 * 0.86, h * 0.93), (0, h), (-thick / 2 * 0.86, h * 0.93), (-thick / 2, h * 0.5), (-thick / 2 * 1.15, FOOT)] if m.fine else [(thick / 2, FOOT), (thick / 2, h), (-thick / 2, h), (-thick / 2, FOOT)]
            rows = [[((k / n * 2 - 1) * l, y + (wob((k, y, z)) * 0.0016 if y > 0 else 0), z) for k in range(n + 1)] for z, y in prof]
            grid(m, rows, paint, [k / n * length * 1.25 for k in range(n + 1)], [0, 0.3, 0.6, 0.7, 0.6, 0.3, 0][:len(prof)] if m.fine else [0, .6, .7, 0], None)
            if m.fine:
                for s in (1, -1):
                    q = [(s * l, y, z) for z, y in prof]
                    m.face(q if s > 0 else q[::-1], [(0.1 + z, max(0, y) * 20) for z, y in (prof if s > 0 else prof[::-1])], paint)


# --- Near East: mud brick around a court, blind walls with piers, mats and ladders ---

BRICKY = Paint("plaster", (0.90, 0.74, 0.54), WALL)


def piers(m, w, z, h, count, paint=BRICKY, x=0.0):
    """Shallow buttresses along a front"""
    if m.far: return
    for i in range(count): m.box(0.009, h * 0.96, 0.004, paint, x + ((i + 0.5) / count - 0.5) * w, 0, z, foot=FOOT)


def brick_house(m, w, d, h=0.036, seed=1, court=None, count=4, ladder_at=None, paint=BRICKY):
    top = mud_block(m, w, d, h, paint, seed=seed, beams=5, sunk=0.007)
    piers(m, w * 0.94, d / 2 + 0.001, h, count, paint)
    return top


@model("NearEast/cottage@0")
def tigris_cottage(m):
    top = brick_house(m, 0.084, 0.064, 0.034, 61)
    door(m, 0.0, 0.0345, 0, 0.018, 0.026, narrow=0.95)
    ladder(m, (0.052, 0, 0.012), (0.043, top + 0.012, 0.004), 0.009, 7)
    for i in range(3): m.box(0.020, 0.002, 0.012, STRAWY if i % 2 else REED, -0.020 + i * 0.018, top, -0.010)
    jar(m, -0.028, 0.044, 0.017)


@model("NearEast/house@0")
def tigris_house(m):
    """Rooms of different height around a small court that is open to the sky"""
    for x, z, w, d, h, s in ((0, -0.030, 0.112, 0.034, 0.042, 62), (-0.041, 0.014, 0.034, 0.060, 0.034, 63), (0.043, 0.014, 0.030, 0.060, 0.036, 64), (0.002, 0.034, 0.060, 0.020, 0.030, 65)):
        mud_block(m, w, d, h, BRICKY, x, z, seed=s, beams=3 if z < 0 else 0, sides=16)
    piers(m, 0.056, 0.0445, 0.030, 3, x=0.002)
    door(m, 0.002, 0.0447, 0, 0.016, 0.024)
    m.cover(m.ring(0.056, 0.042, 0.002, 0.006), 0.002, Paint("dirt", (1.0, 0.92, 0.80)))
    ladder(m, (0.018, 0.0, 0.002), (0.018, 0.044, -0.012), 0.009, 7)
    awning(m, -0.020, -0.030, 0.034, 0.034, 0.022, 0.018)
    jar(m, 0.046, 0.052, 0.017); jar(m, 0.056, 0.048, 0.013)


@model("NearEast/villa@0")
def tigris_villa(m):
    for x, z, w, d, h, s in ((0, -0.036, 0.150, 0.040, 0.050, 66), (-0.056, 0.016, 0.038, 0.066, 0.040, 67), (0.056, 0.016, 0.038, 0.066, 0.040, 68), (0.0, 0.040, 0.076, 0.022, 0.034, 69)):
        mud_block(m, w, d, h, BRICKY, x, z, seed=s, beams=4 if z < 0 else 0)
    piers(m, 0.070, 0.0515, 0.034, 4); piers(m, 0.034, 0.0495, 0.040, 2, x=-0.056); piers(m, 0.034, 0.0495, 0.040, 2, x=0.056)
    m.box(0.030, 0.044, 0.008, BRICKY, 0, 0, 0.050, foot=FOOT); door(m, 0, 0.0545, 0, 0.016, 0.027)
    m.cover(m.ring(0.076, 0.046, 0, 0.006), 0.002, Paint("dirt", (1.0, 0.92, 0.80)))
    awning(m, 0.036, -0.036, 0.042, 0.044, 0.026)
    jar(m, 0.030, 0.062, 0.017)


@model("NearEast/row@0")
def tigris_row(m):
    for x, w, h, d, s in ((-0.058, 0.052, 0.034, 0.084, 70), (-0.004, 0.058, 0.042, 0.090, 71), (0.054, 0.060, 0.036, 0.082, 72)):
        mud_block(m, w, d, h, BRICKY, x, 0, seed=s, beams=3)
        door(m, x - 0.006, d / 2 + 0.0004, 0, 0.016, 0.025)
        if s == 71: awning(m, x, -0.016, h - 0.008, 0.034, 0.032)
    ladder(m, (0.030, 0, 0.056), (0.030, 0.040, 0.042), 0.009, 7); jar(m, -0.030, 0.054, 0.016)


@model("NearEast/courtyard@0")
def tigris_courtyard(m):
    for x, z, w, d, h, s in ((0, -0.052, 0.172, 0.040, 0.042, 73), (-0.066, 0.010, 0.040, 0.084, 0.034, 74), (0.066, 0.000, 0.040, 0.064, 0.036, 75)):
        mud_block(m, w, d, h, BRICKY, x, z, seed=s, beams=5 if z < 0 else 0)
    mud_wall(m, [(-0.046, 0.060), (-0.012, 0.064)], 0.026, BRICKY); mud_wall(m, [(0.014, 0.064), (0.084, 0.060), (0.084, 0.032)], 0.026, BRICKY)
    door(m, 0.016, -0.0318, 0, 0.018, 0.027); door(m, -0.0458, 0.004, math.pi / 2, 0.016, 0.024)
    awning(m, -0.030, -0.052, 0.034, 0.050, 0.026); ladder(m, (0.040, 0, -0.018), (0.040, 0.044, -0.034), 0.009, 7)
    m.lathe([(0.012, FOOT), (0.0125, 0.008), (0.0095, 0.019), (0.004, 0.0245), (0, 0.025)], 10, BRICKY, 0.036, 0, 0.030)      # oven
    hearth(m, 0.006, 0.030, 0.008)


@model("NearEast/tenement@0")
def tigris_tenement(m):
    top = brick_house(m, 0.122, 0.090, 0.040, 76, count=6)
    door(m, -0.010, 0.0482, 0, 0.018, 0.028)
    up = mud_block(m, 0.070, 0.058, 0.032, BRICKY, -0.018, -0.010, top, seed=77, beams=3)
    door(m, 0.0175, -0.006, math.pi / 2, 0.014, 0.022, y=top, sill=False)
    awning(m, 0.040, -0.004, top, 0.030, 0.046); ladder(m, (0.018 + 0.016, top, 0.018), (0.016, up + 0.010, 0.012), 0.008, 5)
    jar(m, 0.040, 0.056, 0.018)


# --- East Asia: Banpo's houses dug into the ground, Longshan houses on beaten earth, stores on stilts ---

LOESS = Paint("plaster", (0.95, 0.80, 0.60), WALL)


def pit_house(m, r, seed=1, square=False, top=0.060):
    """Thatch straight from a low rim of earth, a covered way down into it"""
    p = 4.5 if square else 2.0
    round_wall(m, r * 2.14, r * 2.14, 0.008, LOESS, 16, p, seed=seed)
    thatch_round(m, r * 2.24, r * 2.24, 0.007, top, ridge=r * (0.5 if square else 0.0), sides=20, power=p, seed=seed, bulge=0.06 if square else 0.12, thick=0.007, moss=0.3, lift=[(0.0, 0.34, 0.006)], steps=6)
    if not square and m.fine:       # smoke hole under a cap of its own
        m.lathe([(0.011, top * 0.92), (0.0125, top * 0.90), (0.0, top * 1.22)], 10, tinted(THATCH, 0.84, 0.82, 0.78))
    with m.at(0, r * 0.92):
        thatch_gable_small(m, 0.030, 0.042, 0.016, 0.020, seed)
        door(m, 0, 0.016, 0, 0.018, 0.022)
        for s in (1, -1): m.sheet(*( [(s * 0.011, FOOT, 0.016), (s * 0.011, FOOT, -0.016), (s * 0.011, 0.020, -0.016), (s * 0.011, 0.020, 0.016)] if s > 0 else [(s * 0.011, FOOT, -0.016), (s * 0.011, FOOT, 0.016), (s * 0.011, 0.020, 0.016), (s * 0.011, 0.020, -0.016)]), WATTLE)


def thatch_gable_small(m, w, d, eave, rise, seed=1, paint=THATCH):
    """Little roof over an entrance, its ridge running out to the front"""
    with m.at(turn=-math.pi / 2): thatch_gable(m, d, w, eave, rise, paint=paint, parts=2, thick=0.006, seed=seed, sag=0.0, moss=0.2)
    if m.fine: m.face([(-w * 0.36, eave, d / 2 - 0.004), (w * 0.36, eave, d / 2 - 0.004), (0, eave + rise * 0.84, d / 2 - 0.004)], [(0, 0), (.03, 0), (.015, .4)], WATTLE)


def platform_house(m, w, d, seed=1, h=0.035, rise=0.046, lift=0.010, posts=5, wall=LOESS, ground=True):
    """On a bed of beaten earth, posts set into the walls, hipped thatch with a short ridge"""
    m.box(w + 0.030, lift, d + 0.034, Paint("dirt", (1.12, 0.98, 0.78)), foot=FOOT if ground else 0)
    with m.at(y=lift):
        m.walls(m.ring(w, d), 0, h, wall, below=0.004)
        thatch_round(m, w * 1.26, d * 1.46, h - 0.006, rise + 0.006, ridge=w * 0.52, sides=20, power=6, seed=seed, bulge=-0.03, moss=0.35, thick=0.011, sooty=False)
        if m.fine:
            for i in range(posts):
                x = (i / (posts - 1) - 0.5) * w
                m.bar((x, -0.004, d / 2 + 0.001), (x, h, d / 2 + 0.001), 0.0022, Paint("planks", (0.52, 0.28, 0.20)), sides=5)
            m.bar((-w * 0.28, h + rise + 0.002, 0), (w * 0.28, h + rise + 0.002, 0), 0.0036, tinted(THATCH, 0.7, 0.68, 0.64), sides=6)
            for s in (1, -1):
                window(m, s * w * 0.31, d / 2 + 0.0005, h * 0.42, 0, 0.012, 0.011)
        door(m, 0, d / 2 + 0.0005, 0, 0.021, 0.027, leaf=WOOD)
    if m.fine and ground: m.box(0.026, lift * 0.5, 0.012, ROUGH, 0, 0, d / 2 + 0.021, foot=FOOT)


@model("EastAsia/cottage@0")
def yellow_cottage(m):
    pit_house(m, 0.040, 81)
    jar(m, 0.038, 0.044, 0.015, paint=Paint("plaster", (0.80, 0.42, 0.26))); jar(m, 0.046, 0.034, 0.012, paint=Paint("plaster", (0.80, 0.42, 0.26)))


@model("EastAsia/house@0")
def yellow_house(m):
    with m.at(-0.014, -0.004): platform_house(m, 0.094, 0.056, 82)
    with m.at(0.064, 0.008): pit_house(m, 0.022, 83, top=0.040)
    jar(m, -0.064, 0.040, 0.015); basket(m, 0.028, 0.048)


@model("EastAsia/villa@0")
def yellow_villa(m):
    with m.at(0, -0.008): platform_house(m, 0.124, 0.062, 84, h=0.036, rise=0.056, lift=0.016, posts=7)
    jar(m, 0.056, 0.048, 0.018); jar(m, -0.056, 0.048, 0.018)


@model("EastAsia/row@0")
def yellow_row(m):
    with m.at(-0.042, 0.0): pit_house(m, 0.036, 85, square=True, top=0.052)
    with m.at(0.042, -0.002): pit_house(m, 0.034, 86, top=0.056)
    rack(m, 0.0, 0.046, 0.0, 0.026)


@model("EastAsia/courtyard@0")
def yellow_courtyard(m):
    with m.at(0, -0.040): platform_house(m, 0.110, 0.050, 87, rise=0.042)
    with m.at(-0.056, 0.030): pit_house(m, 0.028, 88, top=0.046)
    stilts_store(m, 0.058, 0.018, 0.044, 0.036, 0.022, 0.022, wall=Paint("planks", (0.62, 0.50, 0.36)), seed=89, turn=-math.pi / 2)
    hearth(m, 0.006, 0.026)
    hurdle(m, [(-0.030, 0.072), (0.024, 0.074), (0.070, 0.062)], 0.016)


@model("EastAsia/tenement@0")
def yellow_tenement(m): platform_house(m, 0.108, 0.072, 90, h=0.042, rise=0.056, lift=0.012, posts=6)


# --- South Asia: round and long huts of Vedic villages, bent bamboo under thatch, mud plinths with a veranda ---

OCHRE = Paint("plaster", (0.98, 0.72, 0.48), WALL)
CHALK = Paint("plaster", (1.02, 0.98, 0.92))


def bent_roof(m, w, d, eave, rise, seed=1):
    """Thatch on bent bamboo: ridge and eaves curve down towards the ends"""
    if m.far: return thatch_gable(m, w, d, eave, rise, seed=seed)
    parts = 8
    wob = Wobble(seed, 0.035)
    ts = [0.0, 0.35, 0.68, 0.92, 1.0]
    def point(i, side, t, drop=0.0):
        k = i / parts * 2 - 1
        bow = -0.016 * k * k
        x = k * w / 2 * (1 - 0.06 * (1 - t))
        y = eave + bow + rise * (t + 0.16 * math.sin(math.pi * t)) - drop
        return x, y + wob((x, y, side * t)) * 0.0018, side * d / 2 * (1 - t) ** 0.92
    def colour(r, c, p):
        f = (1 + 0.15 * wob(p * 0.8)) * (0.55 if r < 2 else 0.86 if r == 2 else 1)
        return f, f, f * 0.97
    for side in (1, -1):
        order = range(parts + 1) if side > 0 else range(parts, -1, -1)
        rows = [[(x, y, z * 0.84) for x, y, z in (point(i, side, 0, 0.009) for i in order)], [point(i, side, 0, 0.011) for i in order], [(x, y, z * 1.02) for x, y, z in (point(i, side, 0, 0.004) for i in order)]] + [[point(i, side, t) for i in order] for t in ts]
        grid(m, rows, THATCH, [i / parts * w * 1.25 for i in range(parts + 1)], [0, .02, .06] + [0.1 + 0.88 * t for t in ts], colour)
    for end in (0, parts):
        outer = [point(end, 1, t) for t in ts] + [point(end, -1, t) for t in reversed(ts[:-1])]
        inner = [(x, y - 0.010, z) for x, y, z in outer]
        grid(m, [inner, outer] if end else [inner[::-1], outer[::-1]], tinted(THATCH, 0.8, 0.78, 0.74), [i * 0.02 for i in range(len(outer))], [0, .12])


def ganga_house(m, w, d, seed=1, h=0.030, rise=0.040, veranda=True):
    """Mud walls with a pale band on a plinth; the eaves reach out over a veranda on bamboo posts"""
    front = 0.018 if veranda else 0.004
    m.box(w + 0.014, 0.008, d + 0.012 + front, Paint("plaster", (0.84, 0.62, 0.42)), 0, 0, front / 2, foot=FOOT)
    with m.at(y=0.008):
        round_wall(m, w, d, h, OCHRE, 20, 8, seed=seed, batter=0.02)
        for x in (w / 2 * 0.99, -w / 2 * 0.99): gable_wall(m, w, d * 0.97, h, rise * 0.95, tinted(OCHRE, 0.94, 0.94, 0.94), x)
        if m.fine: round_band(m, w * 1.012, d * 1.012, 0.007, 0.0115, CHALK, 8)
        with m.at(z=front * 0.35): bent_roof(m, w + 0.026, d + 0.026 + front, h - 0.004, rise + 0.006, seed)
        door(m, 0, d / 2 + 0.001, 0, 0.020, 0.026, leaf=Paint("planks", (0.44, 0.50, 0.52)))
        if veranda: porch_posts(m, [(x * w, d / 2 + front - 0.002) for x in ((-0.44, -0.16, 0.16, 0.44) if m.fine else (-0.44, 0.44))], h - 0.006, 0.0014, Paint("planks", (0.74, 0.62, 0.38)))


def round_band(m, w, d, y0, y1, paint, power=2.0):
    o = outline(w, d, 20, power)
    grid(m, [[(x, y0, z) for x, z in o], [(x, y1, z) for x, z in o]], paint, around(o), [0, 0.1], None, wrap=True)


def ganga_hut(m, r, seed=1, h=0.029):
    m.lathe([(r * 1.26, FOOT), (r * 1.24, 0.005), (r, 0.006)], 16, Paint("plaster", (0.84, 0.62, 0.42)))
    round_wall(m, 2 * r, 2 * r, h, OCHRE, 16, 2, seed=seed)
    if m.fine: round_band(m, 2.03 * r, 2.03 * r, 0.011, 0.0155, CHALK)
    thatch_round(m, 2.7 * r, 2.7 * r, h - 0.006, r * 1.42, sides=18, seed=seed, bulge=0.13, moss=0.1, thick=0.009)
    door(m, 0, r * 1.03, 0, 0.018, h * 0.86)
    if m.fine: m.lathe([(0.004, h + r * 1.36), (0.0052, h + r * 1.42), (0.002, h + r * 1.52), (0, h + r * 1.58)], 7, CLAY)


@model("SouthAsia/cottage@0")
def ganga_cottage(m):
    ganga_hut(m, 0.036, 91)
    jar(m, 0.034, 0.036, 0.013); jar(m, 0.041, 0.027, 0.011); basket(m, -0.036, 0.034)


@model("SouthAsia/house@0")
def ganga_big(m):
    with m.at(-0.020, -0.004): ganga_house(m, 0.086, 0.050, 92)
    with m.at(0.062, 0.000): ganga_hut(m, 0.024, 93, 0.022)
    jar(m, 0.030, 0.046, 0.014); hearth(m, 0.040, 0.044, 0.006)


@model("SouthAsia/villa@0")
def ganga_villa(m):
    ganga_house(m, 0.126, 0.058, 94, h=0.036, rise=0.050)
    jar(m, -0.066, 0.046, 0.016); jar(m, 0.068, 0.044, 0.016)


@model("SouthAsia/row@0")
def ganga_row(m):
    for x, s, w in ((-0.046, 95, 0.074), (0.046, 96, 0.070)):
        with m.at(x, 0): ganga_house(m, w, 0.050, s, h=0.028, rise=0.036)
    jar(m, 0.0, 0.042, 0.014)


@model("SouthAsia/courtyard@0")
def ganga_courtyard(m):
    with m.at(0, -0.042): ganga_house(m, 0.108, 0.044, 97, veranda=True)
    with m.at(-0.060, 0.024): ganga_hut(m, 0.026, 98, 0.022)
    with m.at(0.062, 0.016): m.lathe([(0.016, FOOT), (0.0165, 0.010), (0.016, 0.024)], 12, WATTLE); thatch_round(m, 0.046, 0.046, 0.022, 0.024, sides=14, thick=0.006, seed=99, moss=0.1)
    hurdle(m, [(-0.086, 0.060), (-0.044, 0.072), (-0.012, 0.074)], 0.017); hurdle(m, [(0.018, 0.074), (0.064, 0.066), (0.088, 0.040)], 0.017)
    jar(m, 0.018, 0.004, 0.014); hearth(m, 0.002, 0.034)


@model("SouthAsia/tenement@0")
def ganga_tenement(m):
    ganga_house(m, 0.108, 0.070, 100, h=0.042, rise=0.052)
    jar(m, 0.058, 0.050, 0.016)


# --- Steppe: felt tents, carts, hitching lines ---

FELT = Paint("felt", (1.0, 0.97, 0.90), WALL)
ROPE = Paint("planks", (0.50, 0.38, 0.26))


def felt_tent(m, r, seed=1, h=0.028, colour=None, chimney=True):
    """Lattice wall and a low dome of poles under felt, bound with ropes of hair; a wooden door with a painted frame; the crown open to one side"""
    wob = Wobble(seed, 0.03)
    sides = 20 if m.fine else 8
    o = outline(2 * r, 2 * r, sides)
    us = around(o)
    rise = r * 0.62
    rows, vs = [], []
    for y, k, v in [(FOOT, 1.03, 0), (0.0, 1.03, 0.0), (h * 0.5, 1.02, 0.4), (h, 1.0, 0.8)] + ([(h + 0.0006, 1.045, 0.82)] if m.fine else []) + [(h + rise * (0.34 if m.fine else 1), 0.74 if m.fine else 0.2, 0.5)] + ([(h + rise * 0.72, 0.42, 0.75), (h + rise * 0.94, 0.22, 0.95)] if m.fine else []):
        rows.append([(x * k + wob((x, y, z)) * 0.0011, y + wob((x * 2, y, z * 2)) * 0.0008 * (y > 0), z * k) for x, z in o]); vs.append(v)
    def shade(rr, c, p):
        f = 1 + 0.09 * wob(p * 0.9) - 0.20 * max(0, 1 - max(p[1], 0) / 0.010)
        return f, f * 0.985, f * 0.96
    grid(m, rows, FELT if colour is None else tinted(FELT, *colour), us, vs, shade, wrap=True)
    top = h + rise * (0.94 if m.fine else 1)
    if not m.fine: return
    for y, k in ((h * 0.34, 1.036), (h * 0.78, 1.024)): round_band(m, 2 * r * k, 2 * r * k, y, y + 0.0022, ROPE)
    for i in range(10):     # ropes over the roof
        a = i * 2 * math.pi / 10 + 0.3
        s, c = math.sin(a), math.cos(a)
        m.bar((s * r * 1.05, h * 0.9, c * r * 1.05), (s * r * 0.75, h + rise * 0.355, c * r * 0.75), 0.0008, ROPE, sides=3); m.bar((s * r * 0.75, h + rise * 0.355, c * r * 0.75), (s * r * 0.23, top + 0.001, c * r * 0.23), 0.0008, ROPE, sides=3)
    m.lathe([(r * 0.225, top - 0.001), (r * 0.225, top + 0.0035), (r * 0.17, top + 0.0042)], 12, Paint("planks", (0.66, 0.30, 0.18)))
    m.disc(r * 0.17, top + 0.002, HOLE, 10)
    flap = [(-r * 0.24, top + 0.004, -r * 0.26), (-r * 0.24, top + 0.006, r * 0.20), (r * 0.02, top + 0.008, r * 0.22), (r * 0.02, top + 0.008, -r * 0.27)]
    m.face(flap, [(0, 0), (.03, 0), (.03, .4), (0, .4)], tinted(FELT, 0.9, 0.88, 0.84)); m.face(flap[::-1], [(0, 0), (.03, 0), (.03, .4), (0, .4)], tinted(FELT, 0.6, 0.6, 0.6))
    painted = Paint("planks", (0.78, 0.34, 0.16))
    with m.at(0, r * 1.015):
        m.box(0.026, h * 0.98, 0.006, painted, foot=-0.01)
        m.face([(-0.0095, 0.002, 0.0034), (0.0095, 0.002, 0.0034), (0.0095, h * 0.88, 0.0034), (-0.0095, h * 0.88, 0.0034)], [(0, 0), (.03, 0), (.03, .8), (0, .8)], Paint("planks", (0.30, 0.44, 0.50)))
        m.box(0.019, 0.0016, 0.0016, Paint("planks", (0.95, 0.78, 0.34)), 0, h * 0.44, 0.0036)


def cart(m, x, z, turn=0.0, covered=False):
    """High two-wheeled cart, its shafts on the ground"""
    if m.far: return
    with m.at(x, z, 0, turn):
        for s in (1, -1):
            with m.at(0, s * 0.013, 0.011, 0):
                m.lathe_wheel(0.011) if hasattr(m, "lathe_wheel") else wheel(m, 0.011, s)
        m.box(0.034, 0.003, 0.020, WOOD, 0.0, 0.012, 0, bottom=True)
        for s in (1, -1):
            m.sheet(*([(-0.017, 0.015, s * 0.010), (0.017, 0.015, s * 0.010), (0.017, 0.022, s * 0.0105), (-0.017, 0.022, s * 0.0105)] if s > 0 else [(0.017, 0.015, s * 0.010), (-0.017, 0.015, s * 0.010), (-0.017, 0.022, s * 0.0105), (0.017, 0.022, s * 0.0105)]), WOOD)
            m.bar((0.014, 0.0135, s * 0.007), (0.048, 0.001, s * 0.006), 0.0011, WOOD, sides=4)
        if covered: vault_small(m, 0.032, 0.021, 0.016, 0.015)
        else: m.box(0.028, 0.006, 0.016, STRAWY, 0, 0.015, 0)


def vault_small(m, w, d, h, y):
    pts = [(math.cos(math.pi * k / 5) * d / 2, y + math.sin(math.pi * k / 5) * h) for k in range(6)]
    grid(m, [[(-w / 2, yy, z), (w / 2, yy, z)] for z, yy in pts], FELT, [0, w * 1.25], [k / 5 for k in range(6)])
    for s in (1, -1):
        q = [(s * w / 2, yy, z) for z, yy in pts]
        m.face(q if s > 0 else q[::-1], [(z * 1.25 + .3, (yy - y) * 20) for z, yy in (pts if s > 0 else pts[::-1])], tinted(FELT, 0.5, 0.48, 0.46))


def wheel(m, r, s=1, paint=WOOD, spokes=6):
    for i in range(10):
        a, b = 2 * math.pi * i / 10, 2 * math.pi * (i + 1) / 10
        m.bar((math.cos(a) * r, math.sin(a) * r, 0), (math.cos(b) * r, math.sin(b) * r, 0), 0.0012, paint, sides=3)
    for i in range(spokes // 2):
        a = math.pi * i / (spokes // 2)
        m.bar((math.cos(a) * r, math.sin(a) * r, 0), (-math.cos(a) * r, -math.sin(a) * r, 0), 0.0008, paint, sides=3)


@model("Steppe/cottage")
def ger_cottage(m):
    felt_tent(m, 0.040, 101)
    cart(m, 0.056, 0.014, 1.2); woodpile(m, -0.046, 0.026, 0.9, 0.018, 2)


@model("Steppe/house")
def ger_house(m):
    with m.at(-0.026, -0.002): felt_tent(m, 0.046, 102)
    with m.at(0.054, -0.012): felt_tent(m, 0.027, 103, 0.024, (0.86, 0.80, 0.72))
    cart(m, 0.040, 0.042, 0.4, covered=True); rack(m, 0.004, 0.056, 0.2, 0.026)


@model("Steppe/villa")
def ger_villa(m):
    felt_tent(m, 0.058, 104, 0.032)
    if m.fine: round_band(m, 0.121, 0.121, 0.0305, 0.0345, Paint("cloth", (1, 1, 1), NATION1))
    cart(m, -0.070, 0.036, 0.5); m.bar((0.072, -0.01, 0.040), (0.072, 0.060, 0.040), 0.0013, ROPE, 0.0008, sides=4) if m.fine else None
    if m.fine: m.crown(0.072, 0.050, 0.040, 0.005, 0.012, Paint("thatch", (0.25, 0.20, 0.18)), 6)


@model("Steppe/row")
def ger_row(m):
    for x, r, s, c in ((-0.050, 0.033, 105, None), (0.022, 0.035, 106, (0.90, 0.84, 0.76)), ):
        with m.at(x, 0.004 if s % 2 else -0.006): felt_tent(m, r, s, 0.026, c)
    cart(m, 0.074, 0.020, 1.4)


@model("Steppe/courtyard")
def ger_courtyard(m):
    with m.at(-0.036, -0.030): felt_tent(m, 0.042, 107)
    with m.at(0.048, -0.030): felt_tent(m, 0.034, 108, 0.026, (0.90, 0.85, 0.78))
    with m.at(0.066, 0.036, turn=-0.9): felt_tent(m, 0.022, 109, 0.021, (0.80, 0.74, 0.66))
    if m.fine:      # line for horses between two posts
        for x in (-0.078, -0.016): m.bar((x, -0.01, 0.048), (x, 0.032, 0.048), 0.0017, ROPE, 0.0013, sides=4)
        m.bar((-0.078, 0.030, 0.048), (-0.016, 0.030, 0.048), 0.0008, ROPE, sides=3)
    hearth(m, 0.012, 0.030); cart(m, -0.060, 0.034, 0.1, True)


@model("Steppe/tenement")
def ger_tenement(m):
    with m.at(-0.012, -0.004): felt_tent(m, 0.050, 110, 0.030)
    cart(m, 0.060, -0.010, 1.3, True); cart(m, 0.058, 0.032, 1.1)


# --- Africa south of the Sahara: round mud houses with their granaries, joined by walls; roofs woven in rings ---

REDMUD = Paint("plaster", (0.95, 0.66, 0.44), WALL)


def round_hut(m, r, seed=1, h=0.033, steep=1.15, band=True):
    round_wall(m, 2 * r, 2 * r, h, REDMUD, 18, 2, seed=seed)
    if m.fine and band:
        round_band(m, 2.03 * r, 2.03 * r, 0.004, 0.0085, Paint("plaster", (0.42, 0.26, 0.20))); round_band(m, 2.025 * r, 2.025 * r, h * 0.52, h * 0.60, Paint("plaster", (0.96, 0.90, 0.80)))
    thatch_round(m, 2.56 * r, 2.56 * r, h - 0.005, r * steep * 1.28, sides=20, seed=seed, bulge=0.05, moss=0.05, thick=0.010, steps=6)
    top = h - 0.005 + r * steep * 1.28
    if m.fine:
        for t in (0.34, 0.62): round_band_at(m, 1.28 * r * (1 - t) * 2 * 1.012, h - 0.005 + r * steep * 1.28 * (t + 0.05 * math.sin(math.pi * t)), 0.0024, tinted(THATCH, 0.62, 0.58, 0.52))
        m.lathe([(0.0042, top - 0.005), (0.0034, top + 0.002), (0.0050, top + 0.005), (0.0016, top + 0.012), (0, top + 0.014)], 7, tinted(THATCH, 0.7, 0.66, 0.6))
    door(m, 0, r * 1.03, 0, 0.017, h * 0.84, narrow=0.9)


def round_band_at(m, w, y, t, paint):
    o = outline(w, w, 20)
    k = 1 - t * 1.4 / w * 2
    grid(m, [[(x, y, z) for x, z in o], [(x * k, y + t, z * k) for x, z in o]], paint, around(o), [0.3, 0.4], None, wrap=True)


def granary(m, x, z, r=0.014, h=0.036, seed=1):
    """Clay store on stones, narrow at the foot, with a hat of thatch"""
    with m.at(x, z):
        if m.fine:
            for i in range(4): m.lathe([(0.004, FOOT), (0.0036, 0.006), (0, 0.007)], 5, ROUGH, math.sin(i * 1.571 + .7) * r * 0.62, 0, math.cos(i * 1.571 + .7) * r * 0.62)
        m.lathe([(r * 0.66, 0.005), (r * 0.98, 0.005 + h * 0.34), (r, 0.005 + h * 0.66), (r * 0.78, 0.005 + h)], 12, REDMUD)
        thatch_round(m, r * 2.9, r * 2.9, 0.003 + h * 0.96, r * 1.3, sides=14, thick=0.006, seed=seed, moss=0.05, steps=4)


@model("SubSaharan/cottage")
def savanna_cottage(m):
    round_hut(m, 0.038, 111)
    granary(m, 0.056, -0.004, seed=112); jar(m, -0.036, 0.038, 0.014); basket(m, 0.034, 0.038)


@model("SubSaharan/house")
def savanna_house(m):
    with m.at(-0.036, -0.006): round_hut(m, 0.040, 113)
    with m.at(0.048, -0.010): round_hut(m, 0.030, 114, 0.027)
    mud_wall(m, [(0.000, -0.010), (0.022, -0.014)], 0.022, REDMUD)
    mud_wall(m, [(-0.074, 0.010), (-0.078, 0.040), (-0.046, 0.058)], 0.020, REDMUD); mud_wall(m, [(-0.010, 0.060), (0.044, 0.056), (0.076, 0.030), (0.076, 0.000)], 0.020, REDMUD)
    hearth(m, 0.006, 0.030, 0.008); jar(m, 0.040, 0.034, 0.014)


@model("SubSaharan/villa")
def savanna_villa(m):
    """House of an elder in mud brick: rounded corners, pinnacles over the door, ends of beams to climb on"""
    top = mud_block(m, 0.116, 0.070, 0.044, REDMUD, 0.006, -0.010, seed=115, power=5, beams=0, batter=0.10)
    with m.at(0.006, -0.010):
        for x in (-0.055, -0.020, 0.020, 0.055):
            m.lathe([(0.0068, FOOT), (0.0058, 0.030), (0.0046, 0.046), (0.0016, 0.056), (0, 0.057)], 8, REDMUD, x, 0, 0.033)
        if m.fine:
            for x in (-0.038, 0.0, 0.038):
                for y in (0.022, 0.034) if x else (0.036,): m.bar((x, y, 0.030), (x, y, 0.044), 0.0013, LOG, sides=4)
        door(m, 0, 0.0365, 0, 0.020, 0.028, narrow=0.9)
    with m.at(-0.066, 0.026): granary(m, 0, 0, 0.014, 0.034, 116)
    jar(m, 0.056, 0.042, 0.016); awning(m, 0.024, -0.012, top, 0.040, 0.030, 0.020)


@model("SubSaharan/row")
def savanna_row(m):
    with m.at(-0.046, 0): round_hut(m, 0.034, 117)
    with m.at(0.040, 0.002): round_hut(m, 0.034, 118, 0.028, 1.0)
    granary(m, -0.003, -0.024, 0.012, 0.032, 119); mud_wall(m, [(-0.016, 0.018), (0.010, 0.018)], 0.018, REDMUD)


@model("SubSaharan/courtyard")
def savanna_courtyard(m):
    for x, z, r, s, t in ((-0.046, -0.036, 0.034, 120, 0.3), (0.040, -0.040, 0.032, 121, -0.3), (-0.066, 0.034, 0.024, 122, 1.2)):
        with m.at(x, z, turn=t): round_hut(m, r, s, 0.028 if r > 0.03 else 0.024)
    granary(m, 0.068, 0.012, 0.014, 0.034, 123); granary(m, 0.046, 0.024, 0.011, 0.028, 124)
    mud_wall(m, [(-0.014, -0.040), (0.010, -0.044)], 0.020, REDMUD); mud_wall(m, [(-0.044, 0.060), (-0.012, 0.072)], 0.020, REDMUD); mud_wall(m, [(0.016, 0.072), (0.066, 0.060), (0.086, 0.020), (0.072, -0.026)], 0.020, REDMUD)
    hearth(m, 0.002, 0.020)


@model("SubSaharan/tenement")
def savanna_tenement(m):
    top = mud_block(m, 0.100, 0.082, 0.038, REDMUD, seed=125, power=5, beams=5, batter=0.08)
    mud_block(m, 0.058, 0.050, 0.030, REDMUD, -0.014, -0.010, top, seed=126, power=5, beams=3, lip=0.004, sunk=0.005)
    door(m, 0.010, 0.0425, 0, 0.018, 0.027, narrow=0.9); door(m, -0.014, 0.0155, 0, 0.014, 0.020, y=top, sill=False)
    ladder(m, (0.058, 0, 0.026), (0.049, top + 0.010, 0.018), 0.009, 7); jar(m, -0.036, 0.050, 0.016)


# --- America of the settlers: log cabins with a stone chimney ---

def stone_chimney(m, x, z, h, turn=0.0):
    with m.at(x, z, 0, turn):
        m.box(0.030, h * 0.42, 0.016, ROUGH, foot=FOOT); m.box(0.018, h * 0.62, 0.012, ROUGH, 0, h * 0.40, 0)
        if m.fine: m.box(0.021, 0.004, 0.015, tinted(ROUGH, 0.85, 0.85, 0.85), 0, h * 1.0, 0); m.cover(m.ring(0.010, 0.006), h * 1.04 + 0.001, HOLE)


def cabin(m, w, d, seed=1, h=0.034, rise=0.034, porch=True, roof="planks"):
    log_house(m, w, d, seed, h, rise, roof)
    stone_chimney(m, -w / 2 - 0.010, 0, (h + rise) * 1.06, math.pi / 2)
    if porch:
        porch_posts(m, [(k * w, d / 2 + 0.026) for k in (-0.44, 0.0, 0.44)], h * 0.80, 0.0019)
        m.slope((-w / 2 - 0.006, h * 0.78, d / 2 + 0.031), (w / 2 + 0.006, h * 0.78, d / 2 + 0.031), (w / 2 + 0.006, h * 1.08, d / 2 + 0.002), (-w / 2 - 0.006, h * 1.08, d / 2 + 0.002), Paint("shingles", (0.58, 0.51, 0.44)), 0.004)
        m.box(w, 0.004, 0.030, WOOD, 0, 0, d / 2 + 0.014, foot=FOOT)


@model("America/cottage@0")
def frontier_cottage(m):
    cabin(m, 0.078, 0.056, 131, porch=False)
    woodpile(m, 0.050, 0.010, math.pi / 2, 0.036); rail_fence(m, [(-0.050, 0.050), (0.010, 0.054)], 0.016)


@model("America/house@0")
def frontier_house(m):
    with m.at(-0.012, -0.008): cabin(m, 0.096, 0.060, 132)
    with m.at(0.064, -0.008): log_house(m, 0.038, 0.042, 133, h=0.026, rise=0.024)
    woodpile(m, 0.060, 0.032, 0.1, 0.030)


@model("America/villa@0")
def frontier_villa(m):
    """Two rooms under one roof with an open passage between them"""
    for s in (1, -1):
        with m.at(s * 0.044, -0.010):
            for a, b in (((-0.030, 0.028), (0.030, 0.028)), ((0.030, -0.028), (-0.030, -0.028)), ((0.030, 0.028), (0.030, -0.028)), ((-0.030, -0.028), (-0.030, 0.028))): log_wall(m, a, b, 0.036, 6, ends=0.005)
            window(m, 0, 0.031, 0.016, 0, 0.012, 0.011)
        door(m, s * 0.0135, -0.006, -s * math.pi / 2, 0.018, 0.028)
        stone_chimney(m, s * 0.084, -0.010, 0.078, s * math.pi / 2)
    with m.at(0, -0.010):
        m.gable(0.150, 0.062, 0.036, 0.038, Paint("shingles", (0.84, 0.79, 0.71)), OLDWOOD, 0.012, end=0.010, thick=0.005)
        porch_posts(m, [(x, 0.056) for x in (-0.070, -0.024, 0.024, 0.070)], 0.030, 0.0019)
        m.slope((-0.078, 0.029, 0.061), (0.078, 0.029, 0.061), (0.078, 0.040, 0.030), (-0.078, 0.040, 0.030), Paint("shingles", (0.58, 0.51, 0.44)), 0.004)
        m.box(0.150, 0.004, 0.088, WOOD, 0, 0, 0.014, foot=FOOT)


@model("America/row@0")
def frontier_row(m):
    for x, s in ((-0.046, 134), (0.050, 135)):
        with m.at(x, 0): cabin(m, 0.070, 0.058, s, porch=s == 135)
    woodpile(m, 0.002, 0.040, 0, 0.018)


@model("America/courtyard@0")
def frontier_courtyard(m):
    with m.at(-0.020, -0.038): cabin(m, 0.092, 0.050, 136, porch=True)
    with m.at(0.064, -0.014, turn=-math.pi / 2): log_house(m, 0.060, 0.042, 137, h=0.030, rise=0.030)
    rail_fence(m, [(-0.088, 0.000), (-0.086, 0.066), (-0.014, 0.072)], 0.017); rail_fence(m, [(0.016, 0.072), (0.086, 0.066), (0.088, 0.028)], 0.017)
    woodpile(m, -0.060, 0.034, 0.3, 0.030)


@model("America/tenement@0")
def frontier_tenement(m):
    cabin(m, 0.108, 0.072, 138, h=0.046, rise=0.040)
    woodpile(m, 0.066, 0.000, math.pi / 2, 0.040)


# --- North America: bark longhouses of the Haudenosaunee ---

def bark_house(m, w, d, seed=1, h=0.052, fires=2):
    """Bent poles under sheets of elm bark, held by a second set of poles outside; a smoke hole over each fire"""
    vault(m, w, d, h, tinted(BARK, 1.15, 1.10, 1.05), parts=max(4, int(w / 0.018)), arch=9, seed=seed, ribs=int(w / 0.022), power=2.9)
    door(m, w / 2, 0, math.pi / 2, 0.018, 0.027, frame=OLDWOOD)
    if not m.fine: return
    for z in (0.62, 0.86):
        y = h * (1 - z ** 2.9) ** (1 / 2.9) * 1.02
        for s in (1, -1): m.bar((-w / 2, y, s * z * d / 2 * 1.03), (w / 2, y, s * z * d / 2 * 1.03), 0.0011, OLDWOOD, sides=3)
    for i in range(fires):
        x = ((i + 0.5) / fires - 0.5) * w * 0.9
        m.box(0.014, 0.0016, 0.012, HOLE, x, h - 0.0004, 0)
        m.box(0.018, 0.0016, 0.011, BARK, x + 0.006, h + 0.003, 0.004, turn=0.4)


@model("NorthAmerica/cottage")
def bark_cottage(m):
    bark_house(m, 0.086, 0.050, 141, fires=1)
    woodpile(m, -0.010, 0.040, 0, 0.030, 2); rack(m, 0.050, 0.030, 0.9, 0.024)


@model("NorthAmerica/house")
def bark_big(m):
    with m.at(0, -0.012): bark_house(m, 0.140, 0.052, 142, 0.054, 3)
    rack(m, -0.040, 0.038, 0.1, 0.030); rack(m, -0.004, 0.040, -0.1, 0.030); basket(m, 0.040, 0.030); hearth(m, 0.030, 0.046, 0.007)


@model("NorthAmerica/villa")
def bark_long(m): bark_house(m, 0.168, 0.058, 143, 0.060, 4)


@model("NorthAmerica/row")
def bark_row(m):
    for z, w, s in ((-0.028, 0.150, 144), (0.030, 0.126, 145)):
        with m.at(0.0 if s % 2 == 0 else -0.010, z): bark_house(m, w, 0.046, s, 0.048, 3)


@model("NorthAmerica/courtyard")
def bark_yard(m):
    with m.at(0, -0.042): bark_house(m, 0.160, 0.050, 146, 0.052, 3)
    with m.at(-0.050, 0.030): bark_house(m, 0.066, 0.042, 147, 0.042, 1)
    rack(m, 0.030, 0.016, 0.1, 0.034); hearth(m, 0.020, 0.044)
    for i in range(5):       # maize, beans and squash on one mound
        x, z = 0.062 + 0.018 * (i % 2), -0.002 + i * 0.014
        m.crown(x, 0, z, 0.006, 0.018, Paint("foliage", (0.62, 0.70, 0.36)), 6, upright=True)


@model("NorthAmerica/tenement")
def bark_tenement(m):
    with m.at(0, -0.006): bark_house(m, 0.118, 0.066, 148, 0.064, 2)
    woodpile(m, 0.010, 0.044, 0, 0.036)


# --- Mesoamerica: Maya houses with round ends on platforms of stone; adobe with flat roofs on the high plateau ---

PALMTHATCH = Paint("thatch", (0.88, 0.80, 0.62), ROOF)


def maya_house(m, w, d, seed=1, h=0.033, rise=0.054, lift=0.012):
    o = [(x, z) for x, z in outline(w * 1.22, d * 1.46, 24, 4.0)][:-1]
    m.walls(o, 0, lift, Paint("rubble", (1.02, 0.98, 0.90)), below=-FOOT); m.cover(o, lift, Paint("dirt", (1.20, 1.12, 0.98)))
    with m.at(y=lift):
        round_wall(m, w, d, h, tinted(DAUB, 1.05, 1.06, 1.08), 20, 2.7, seed=seed, batter=0.0)
        if m.fine: round_band(m, w * 1.015, d * 1.015, 0.0, 0.007, Paint("plaster", (0.66, 0.24, 0.18)), 2.7)
        thatch_round(m, w * 1.28, d * 1.44, h - 0.007, rise, ridge=w * 0.50, paint=PALMTHATCH, sides=22, power=2.7, seed=seed, bulge=0.03, thick=0.012, rag=0.0034, moss=0.05, steps=6)
        if m.fine:
            m.bar((-w * 0.27, h + rise - 0.006, 0), (w * 0.27, h + rise - 0.006, 0), 0.0042, tinted(PALMTHATCH, 0.76, 0.72, 0.66), sides=6)
        door(m, 0, d / 2 + 0.0008, 0, 0.020, h * 0.84)
    if m.fine: m.box(0.030, lift * 0.55, 0.012, Paint("rubble", (1.0, 0.96, 0.88)), 0, 0, d * 0.73 + 0.004, foot=FOOT)


def calli(m, w, d, h=0.036, seed=1, x=0.0, z=0.0):
    """Adobe house of the plateau, whitewashed, with a red band and a flat roof"""
    top = mud_block(m, w, d, h, Paint("plaster", (1.02, 0.97, 0.90), WALL), x, z, seed=seed, beams=5, power=9)
    if m.fine:
        with m.at(x, z): round_band(m, w * 1.055, d * 1.055, 0.0, 0.007, Paint("plaster", (0.66, 0.24, 0.18)), 9)
    door(m, x, z + d / 2 + 0.001, 0, 0.018, 0.027)
    return top


@model("Mesoamerica/cottage@0")
def milpa_cottage(m):
    maya_house(m, 0.082, 0.050, 151)
    jar(m, 0.052, 0.034, 0.014); basket(m, -0.052, 0.034, full=(0.92, 0.74, 0.28))


@model("Mesoamerica/house@0")
def milpa_house(m):
    with m.at(-0.022, 0): maya_house(m, 0.092, 0.054, 152)
    with m.at(0.064, 0.004): maya_house(m, 0.040, 0.040, 153, 0.026, 0.040, 0.006)
    hearth(m, 0.032, 0.046, 0.007)


@model("Mesoamerica/villa@0")
def milpa_villa(m):
    maya_house(m, 0.124, 0.062, 154, 0.034, 0.064, 0.022)
    if m.fine: m.box(0.040, 0.008, 0.030, Paint("rubble", (1.0, 0.96, 0.88)), 0, 0, 0.056, foot=FOOT); m.box(0.040, 0.015, 0.018, Paint("rubble", (1.0, 0.96, 0.88)), 0, 0, 0.050, foot=FOOT)


@model("Mesoamerica/row@0")
def milpa_row(m):
    for x, w, h, s in ((-0.050, 0.064, 0.034, 155), (0.018, 0.066, 0.040, 156)): calli(m, w, 0.076, h, s, x)
    with m.at(0.072, 0.010): m.lathe([(0.010, FOOT), (0.015, 0.012), (0.014, 0.030), (0.008, 0.040)], 12, DAUB); thatch_round(m, 0.038, 0.038, 0.036, 0.018, sides=12, thick=0.005, seed=157, paint=PALMTHATCH)


@model("Mesoamerica/courtyard@0")
def milpa_courtyard(m):
    m.box(0.172, 0.008, 0.146, Paint("rubble", (1.02, 0.98, 0.90)), foot=FOOT, top=Paint("dirt", (1.20, 1.12, 0.98)))
    with m.at(0, -0.044, 0.006): maya_house(m, 0.100, 0.044, 158, lift=0.006)
    with m.at(-0.058, 0.022, 0.006, math.pi / 2): maya_house(m, 0.058, 0.038, 159, 0.028, 0.040, 0.004)
    with m.at(0.058, 0.022, 0.006, -math.pi / 2): maya_house(m, 0.056, 0.038, 160, 0.028, 0.040, 0.004)
    with m.at(y=0.007): hearth(m, 0, 0.030); jar(m, 0.020, 0.052, 0.014)


@model("Mesoamerica/tenement@0")
def milpa_tenement(m):
    top = calli(m, 0.116, 0.084, 0.038, 161)
    calli_up = mud_block(m, 0.060, 0.050, 0.030, Paint("plaster", (1.02, 0.97, 0.90), WALL), 0.018, -0.012, top, seed=162, beams=3, lip=0.004, sunk=0.005)
    door(m, 0.018, 0.0135, 0, 0.014, 0.020, y=top, sill=False); ladder(m, (-0.066, 0, 0.016), (-0.056, top + 0.010, 0.010), 0.009, 7); awning(m, -0.030, -0.006, top, 0.030, 0.040)


# --- Andes: fieldstone and steep ichu grass, rooms around a walled yard (kancha), round stores ---

FIELD = Paint("rubble", (0.88, 0.84, 0.77), WALL)
ICHU = Paint("thatch", (0.84, 0.76, 0.56), ROOF)


def wasi(m, w, d, seed=1, h=0.034, rise=0.056, doors=(0.0,)):
    """Walls that lean inwards, openings narrower at the top, a roof of 60 degrees tied to stone pegs in the gables"""
    k = 0.94
    for y0, y1, k0, k1 in ((-0.0, h * 0.5, 1.0, (1 + k) / 2), (h * 0.5, h, (1 + k) / 2, k)) if m.fine else ((0, h, 1.0, k),):
        o0, o1 = m.ring(w * k0, d * k0), m.ring(w * k1, d * k1)
        for i in range(4):
            a, b, c, e = o0[i], o0[(i + 1) % 4], o1[(i + 1) % 4], o1[i]
            low = FOOT if y0 == 0 else y0
            m.sheet((a[0], low, a[1]), (b[0], low, b[1]), (c[0], y1, c[1]), (e[0], y1, e[1]), FIELD)
    for x in (w / 2 * k, -w / 2 * k): gable_wall(m, w, d * k, h, rise * 0.93, FIELD, x)
    thatch_gable(m, w * k - 0.006, d * 1.34, h - 0.010, rise + 0.014, paint=ICHU, seed=seed, moss=0.15, thick=0.012, flare=0.003, rag=0.003)
    if m.fine:
        for s in (1, -1):
            for t in (0.25, 0.5, 0.75):
                for q in (1, -1): m.bar((s * (w / 2 * k - 0.003), h + rise * t, q * d / 2 * k * (1 - t) * 0.86), (s * (w / 2 * k + 0.006), h + rise * t, q * d / 2 * k * (1 - t) * 0.86), 0.0016, ROUGH, sides=5)
            window(m, s * w / 2 * k, 0, h + 0.006, s * math.pi / 2, 0.010, 0.012, ROUGH)
        m.bar((-w * 0.43, h + rise + 0.003, 0), (w * 0.43, h + rise + 0.003, 0), 0.0038, tinted(ICHU, 0.78, 0.74, 0.68), sides=6)
    for q in doors: door(m, q * w, d / 2 * 0.975, 0, 0.022, h * 0.80, frame=ROUGH, narrow=0.74)
    for q in (-0.36, 0.36):
        if m.fine and all(abs(q - r) > 0.15 for r in doors): window(m, q * w, d / 2 * 0.962, h * 0.42, 0, 0.010, 0.010, ROUGH)


def stone_wall(m, points, h=0.020, paint=None, thick=0.009): mud_wall(m, points, h, paint or FIELD, thick)


@model("Andes/cottage@0")
def andes_cottage(m):
    wasi(m, 0.082, 0.052, 171)
    jar(m, 0.050, 0.030, 0.016); woodpile(m, -0.052, 0.016, 0.8, 0.022, 2)


@model("Andes/house@0")
def andes_house(m):
    with m.at(-0.014, -0.004): wasi(m, 0.108, 0.056, 172, doors=(-0.20, 0.20))
    with m.at(0.068, 0.006): round_wall(m, 0.040, 0.040, 0.028, FIELD, 14, seed=173); thatch_round(m, 0.056, 0.056, 0.024, 0.036, paint=ICHU, sides=14, thick=0.008, seed=173, moss=0.1)
    jar(m, 0.036, 0.042, 0.015)


@model("Andes/villa@0")
def andes_villa(m):
    with m.at(0, -0.006): wasi(m, 0.140, 0.064, 174, h=0.040, rise=0.064, doors=(-0.28, 0.0, 0.28))
    stone_wall(m, [(-0.082, 0.014), (-0.082, 0.056), (-0.014, 0.056)], 0.018); stone_wall(m, [(0.014, 0.056), (0.082, 0.056), (0.082, 0.014)], 0.018)


@model("Andes/row@0")
def andes_row(m):
    for x, s in ((-0.044, 175), (0.044, 176)):
        with m.at(x, 0): wasi(m, 0.078, 0.056, s, rise=0.050)
    jar(m, 0.0, 0.036, 0.015)


@model("Andes/courtyard@0")
def andes_courtyard(m):
    with m.at(0, -0.048): wasi(m, 0.116, 0.044, 177, rise=0.046, doors=(-0.2, 0.2))
    with m.at(-0.064, 0.012, turn=math.pi / 2): wasi(m, 0.064, 0.036, 178, 0.030, 0.038)
    with m.at(0.064, 0.012, turn=-math.pi / 2): wasi(m, 0.064, 0.036, 179, 0.030, 0.038)
    stone_wall(m, [(-0.088, -0.070), (-0.088, 0.072), (-0.013, 0.072)], 0.024); stone_wall(m, [(0.013, 0.072), (0.088, 0.072), (0.088, -0.070)], 0.024)
    hearth(m, 0.0, 0.022, 0.008)


@model("Andes/tenement@0")
def andes_tenement(m): wasi(m, 0.112, 0.074, 180, h=0.046, rise=0.066, doors=(-0.22, 0.22))


# --- Oceania: open houses on stone platforms, thatch bent like a turned boat ---

PANDANUS = Paint("thatch", (0.90, 0.78, 0.56), ROOF)


def fale(m, w, d, seed=1, h=0.030, rise=0.052, lift=0.010, closed=False, ridge=0.42):
    """Ring of posts carrying a high roof with round ends; blinds of plaited leaves between some of them"""
    o = outline(w * 1.24, d * 1.30, 22, 2.4)
    rows = [[(x * k, y, z * k) for x, z in o] for y, k in ((FOOT, 1.03), (lift * 0.9, 1.0), (lift, 0.97))]
    grid(m, rows, Paint("rubble", (0.70, 0.67, 0.64)), around(o), [0, 0.5, 0.6], None, wrap=True)
    m.cover([(x * 0.97, z * 0.97) for x, z in o[:-1]], lift, Paint("cobbles", (0.98, 0.94, 0.86)))
    with m.at(y=lift):
        ring = outline(w, d, 14, 2.4)[:-1]
        if closed or m.far: round_wall(m, w * 0.95, d * 0.95, h, tinted(REED, 0.82, 0.74, 0.62), 16, 2.4, seed=seed, batter=0)
        else:
            for i, (x, z) in enumerate(ring):
                if i in (4, 5, 6, 7, 8, 9):
                    (x1, z1) = ring[(i + 1) % 14]
                    q = [(x, 0.0, z), (x1, 0.0, z1), (x1, h, z1), (x, h, z)]
                    f = 0.8 + 0.25 * (i % 2)
                    m.face(q, [(0, 0), (.06, 0), (.06, .9), (0, .9)], tinted(REED, 0.8 * f, 0.72 * f, 0.6 * f)); m.face(q[::-1], [(0, 0), (.06, 0), (.06, .9), (0, .9)], tinted(REED, 0.5, 0.45, 0.4))
            m.cover([(x * 0.9, z * 0.9) for x, z in ring], 0.0012, tinted(REED, 1.0, 0.92, 0.78))
            round_wall(m, w * 0.66, d * 0.60, h + 0.006, tinted(HOLE, 1.5, 1.4, 1.3), 10, 2.4, batter=0)     # dusk under the roof
        if m.fine:
            for x, z in ring: m.bar((x, -0.002, z), (x, h, z), 0.0016, Paint("planks", (0.56, 0.40, 0.27)), sides=5)
        thatch_round(m, w * 1.30, d * 1.42, h - 0.007, rise, ridge=w * ridge, paint=PANDANUS, sides=22, power=2.3, seed=seed, bulge=0.17, thick=0.010, moss=0.08, steps=6, rag=0.0028, sooty=False)
        if m.fine:
            m.bar((-w * ridge / 2 - 0.004, h + rise - 0.007, 0), (w * ridge / 2 + 0.004, h + rise - 0.007, 0), 0.0036, tinted(PANDANUS, 0.66, 0.58, 0.48), sides=6)
            for s in (1, -1): m.bar((s * (w * ridge / 2), h + rise - 0.008, 0), (s * (w * ridge / 2 + 0.012), h + rise + 0.003, 0), 0.0018, WOOD, 0.0009, sides=4)
    if closed: door(m, 0, d / 2 * 0.975, 0, 0.018, h * 0.80, y=lift, frame=WOOD)
    if m.fine: m.box(0.024, lift * 0.5, 0.010, Paint("rubble", (0.74, 0.71, 0.68)), 0, 0, d * 0.66, foot=FOOT)


@model("Oceania/cottage")
def lagoon_cottage(m):
    fale(m, 0.074, 0.056, 181, closed=True)
    basket(m, 0.046, 0.030)


@model("Oceania/house")
def lagoon_house(m):
    with m.at(-0.022, -0.002): fale(m, 0.092, 0.062, 182, rise=0.056)
    with m.at(0.062, -0.004): fale(m, 0.040, 0.036, 183, 0.022, 0.034, 0.006, closed=True)
    hearth(m, 0.044, 0.042, 0.007)


@model("Oceania/villa")
def lagoon_villa(m): fale(m, 0.128, 0.072, 184, 0.030, 0.066, 0.016)


@model("Oceania/row")
def lagoon_row(m):
    with m.at(-0.044, 0): fale(m, 0.070, 0.054, 185, closed=True)
    with m.at(0.044, 0.002): fale(m, 0.066, 0.052, 186)


@model("Oceania/courtyard")
def lagoon_courtyard(m):
    with m.at(-0.012, -0.040): fale(m, 0.112, 0.054, 187, rise=0.050)
    with m.at(-0.056, 0.034): fale(m, 0.046, 0.038, 188, 0.022, 0.036, 0.006, closed=True)
    hearth(m, 0.004, 0.030)
    if m.fine:      # outrigger drawn up
        hull = [[(x, y, z * (1 - abs(x / 0.034) ** 2.2)) for x in (-0.034, -0.022, -0.008, 0.008, 0.022, 0.034)] for y, z in ((0.000, 0.003), (0.005, 0.0052), (0.0095, 0.0056))]
        with m.at(0.040, 0.014, turn=0.5):
            for s in (1, -1): grid(m, [[(x, y, s * z) for x, y, z in (row if s > 0 else row[::-1])] for row in hull], WOOD, [0, .03, .06, .09, .12, .15], [0, .4, .8])
            m.bar((-0.024, 0.002, 0.016), (0.024, 0.002, 0.016), 0.0016, WOOD, sides=4)
            for x in (-0.010, 0.010): m.bar((x, 0.010, -0.004), (x, 0.004, 0.016), 0.0009, WOOD, sides=3)


@model("Oceania/tenement")
def lagoon_tenement(m): fale(m, 0.108, 0.078, 189, 0.032, 0.068, 0.014, closed=True)
