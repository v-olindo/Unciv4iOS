"""What makes a town of the first era one of its own people, and lively: houses by culture where first.py had them too much alike, seats of power on a base of their own,
and the yards between the houses where the work is done. Registered after first.py and strong.py, whose models it replaces. Sources: docs/ios-port/Buildings.md."""
import functools
import math
import numpy as np
from mesh import Paint, FOOT, WALL, ROOF, NATION1, NATION2
from forms import *
import first
from first import (LIME, EARTHEN, BRICKY, LOESS, OCHRE, REDMUD, CHALK, PALM, ROPE, FELT, awning, cart, dugout, granary, latial_hut, log_house, mud_wall, pit_house, platform_house, roundhouse, steps_up)
import strong
from strong import CLOTH, CLOTH2, PAINTED, GREYSTONE, blocks, cloth_strip, gallery, guard, leaves, red_column, shield, skirt, stakes, standard
from country import BONE, EARTH, FRESH, HAY, MEAT, RAWHIDE, SOIL, STONE, STRAW, TURF, boulder, draw_well, ground_patch, haystack, mound, person, sheaves, smoke_rack
from land import beast

MODELS = {}
TUFF = Paint("ashlar", (0.80, 0.66, 0.48))                  # brown-yellow volcanic stone of Latium
TILE = Paint("tiles", (0.76, 0.42, 0.30))                   # its own colour: ROOF means straw in this era
CREAM, RED = Paint("plaster", (0.98, 0.88, 0.70)), Paint("plaster", (0.64, 0.24, 0.16))
LACQUER = Paint("planks", (0.62, 0.18, 0.12))
WHITEWALL = Paint("plaster", (1.00, 0.92, 0.78))
RAMMED = Paint("plaster", (0.96, 0.80, 0.55))
SHAKES = Paint("shingles", (0.84, 0.79, 0.71))
PIG, GOAT = Paint("felt", (0.56, 0.38, 0.32)), Paint("felt", (0.84, 0.76, 0.64))


def model(*names, **options):
    def register(make):
        for name in names: MODELS[name] = functools.partial(make, **options) if options else make
        return make
    return register


# --- Italy of the kings: huts beside the first houses with tiles, as at Acquarossa: footings of tuff, mud brick, a portico on posts ---

def tiled_roof(m, w, d, y, rise, over=0.010, trim=True):
    m.gable(w, d, y, rise, TILE, CREAM, over, end=0.008, thick=0.005)
    if m.fine and trim:     # painted terracotta along the eaves, figures at the ends of the ridge
        for s in (1, -1): m.box(w + 0.014, 0.0045, 0.0026, RED, 0, y - 0.0085, s * (d / 2 + over + 0.0010), bottom=True)
        for s in (1, -1): m.lathe([(0.0030, y + rise), (0.0042, y + rise + 0.006), (0, y + rise + 0.011)], 6, TILE, s * (w / 2 + 0.006), 0, 0)


def archaic_house(m, w, d, h=0.036, rise=0.020, portico=True, rooms=2, seed=1):
    wall = CREAM
    m.box(w + 0.006, 0.009, d + 0.006, TUFF, foot=FOOT)
    m.walls(m.ring(w, d), 0.0, h, wall)
    if m.fine: m.box(w + 0.002, 0.008, d + 0.002, RED, 0, 0.009, 0)
    tiled_roof(m, w, d, h, rise)
    for i in range(rooms):
        x = ((i + 0.5) / rooms - 0.5) * w
        door(m, x, d / 2 + 0.0005, 0, 0.017, 0.026, frame=LACQUER, leaf=WOOD)
        if m.fine and w / rooms > 0.045: window(m, x + 0.019, d / 2 + 0.0005, 0.020, 0, 0.009, 0.008, LACQUER)
    if portico:
        z = d / 2 + 0.030
        n = max(3, int(w / 0.028)) if m.fine else 3
        for i in range(n): m.bar(((i / (n - 1) - 0.5) * (w - 0.008), FOOT, z), ((i / (n - 1) - 0.5) * (w - 0.008), h * 0.70, z), 0.0026, LACQUER, sides=6 if m.fine else 3)
        m.slope((-w / 2 - 0.006, h * 0.68, z + 0.007), (w / 2 + 0.006, h * 0.68, z + 0.007), (w / 2 + 0.006, h * 0.96, d / 2), (-w / 2 - 0.006, h * 0.96, d / 2), TILE, 0.004)


@model("Mediterranean/house@0")
def latin_house(m):
    with m.at(-0.030, 0): latial_hut(m, 0.074, 0.060, 12)
    with m.at(0.050, 0.002): latial_hut(m, 0.056, 0.046, 13, porch=False)
    jar(m, 0.012, 0.040, 0.016); jar(m, 0.020, 0.036, 0.013)


@model("Mediterranean/row@0")
def latin_row(m): archaic_house(m, 0.164, 0.044, rooms=4, seed=14)


@model("Mediterranean/villa@0")
def latin_villa(m):
    archaic_house(m, 0.112, 0.048, 0.040, 0.024, rooms=3, seed=15); jar(m, 0.062, 0.032, 0.018)


@model("Mediterranean/courtyard@0")
def latin_court(m):
    with m.at(0, -0.046): archaic_house(m, 0.150, 0.042, 0.038, 0.020, rooms=3, seed=16)
    for s in (1, -1):
        with m.at(s * 0.056, 0.026, turn=-s * math.pi / 2): archaic_house(m, 0.084, 0.034, 0.032, 0.016, portico=False, rooms=2, seed=17)
    mud_wall(m, [(-0.038, 0.066), (-0.012, 0.066)], 0.022, CREAM); mud_wall(m, [(0.012, 0.066), (0.038, 0.066)], 0.022, CREAM); jar(m, 0.026, 0.006, 0.018)


@model("Mediterranean/tenement@0")
def latin_tall(m):
    archaic_house(m, 0.096, 0.070, 0.044, 0.030, rooms=2, seed=18); woodpile(m, -0.060, 0.010, math.pi / 2, 0.034)


@model("Mediterranean/palace@0")
def royal_hall(m):
    """House of the king on a stage of tuff, in the manner of the first temples: deep porch of four columns, low wide roof of tiles with painted edges, wings around the court"""
    stage = 0.034
    for a, b in (((-0.200, 0.110), (0.200, 0.110)), ((0.200, 0.110), (0.200, -0.165)), ((0.200, -0.165), (-0.200, -0.165)), ((-0.200, -0.165), (-0.200, 0.110))): blocks(m, a, b, 0.0, stage, 2, TUFF, 801, 0.03, 0.036, corners=True)
    m.cover(m.ring(0.400, 0.275, 0, -0.0275), stage, Paint("paving", (0.84, 0.72, 0.56)))
    m.stairs(0.120, 0, 0, stage, 0.160, 0.108, TUFF, 5)
    for s in (1, -1): m.box(0.012, stage + 0.004, 0.054, TUFF, s * 0.066, 0, 0.134, foot=FOOT)
    with m.at(0, -0.052, stage):
        w, d, h, rise, front = 0.172, 0.190, 0.070, 0.050, 0.060
        with m.at(0, -front / 2):
            m.walls(m.ring(w, d - front), 0, h, CREAM)
            if m.fine: m.box(w + 0.003, 0.016, d - front + 0.003, RED, 0, 0, 0); m.box(w + 0.002, 0.005, d - front + 0.002, Paint("plaster", (0.26, 0.38, 0.46)), 0, h * 0.72, 0)
        for s in (1, -1):
            for z in (d / 2 - 0.008, d / 2 - 0.036): red_column(m, s * 0.030, z, 0, h, 0.0068); red_column(m, s * 0.078, z, 0, h, 0.0068)
        m.box(w + 0.008, 0.010, 0.014, LACQUER, 0, h, d / 2 - 0.008, bottom=True)
        for x in (-0.048, 0.0, 0.048): door(m, x, d / 2 - front, 0, 0.026, 0.046, frame=LACQUER, leaf=WOOD)
        with m.at(turn=-math.pi / 2):
            m.gable(d + 0.006, w + 0.010, h + 0.010, rise, TILE, CREAM, 0.016, end=0.010, thick=0.007)
        if m.fine:
            f = d / 2 + 0.0135
            for s in (1, -1):
                m.bar((s * (w / 2 + 0.020), h + 0.004, f), (0, h + rise + 0.014, f), 0.0042, PAINTED, sides=4); m.box(0.0034, 0.008, d + 0.014, PAINTED, s * (w / 2 + 0.0215), h - 0.002, 0, bottom=True)
            for k, x in enumerate((-0.040, 0.0, 0.040)): shield(m, x, h + (0.032 if x == 0 else 0.022), d / 2 + 0.0035, 0.0105, k=k)
            m.lathe([(0.0042, h + rise + 0.008), (0.0065, h + rise + 0.018), (0.0030, h + rise + 0.026), (0, h + rise + 0.030)], 8, Paint("metal", (0.90, 0.68, 0.30)), 0, 0, d / 2 + 0.006)
        for s in (1, -1): cloth_strip(m, s * 0.054, h - 0.002, d / 2 + 0.0005, 0.020, 0.046)
    with m.at(y=stage):
        for s in (1, -1):
            with m.at(s * 0.150, -0.060, turn=-s * math.pi / 2): archaic_house(m, 0.190, 0.040, 0.040, 0.018, rooms=4, seed=802)
        m.lathe([(0.016, 0), (0.016, 0.006), (0.013, 0.008), (0.013, 0.013)], 12, TUFF, 0, 0, 0.082); m.disc(0.010, 0.0135, ASH, 9, 0, 0.082)
    for s in (1, -1): standard(m, s * 0.100 - 0.012, 0.156, 0.150, 0.026)


@model("Mediterranean/wall@0")
def tuff_wall(m): strong.stone_wall_piece(m, TUFF, 0.070, 4, 0.036, 0.040, (TUFF, 0.018, True), 31, batter=0.03, skew=0.05)


@model("Mediterranean/tower@0")
def tuff_tower(m, h=0.096):
    strong.stone_tower(m, TUFF, 0.070, h, 6, 0.034, 35, batter=0.03, skew=0.05)
    m.walls(m.ring(0.060, 0.060), h, h + 0.022, CREAM)
    for t in range(4):
        with m.at(turn=t * math.pi / 2): window(m, 0, 0.0305, h + 0.006, 0, 0.012, 0.010, LACQUER)
    m.hip(0.060, 0.060, h + 0.022, 0.020, TILE, 0.010)


@model("Mediterranean/gate@0")
def tuff_gate(m):
    for s in (1, -1):
        with m.at(s * 0.064, 0): tuff_tower(m, 0.090)
        cloth_strip(m, s * 0.064, 0.082, 0.0385, 0.020, 0.042)
    m.arch(0.066, 0.078, 0.044, 0.040, 0.056, TUFF, foot=FOOT)
    if m.fine: [m.box(0.012, 0.008, 0.008, TUFF, (i - 1.5) * 0.016, 0.078, 0.017) for i in range(4)]
    leaves(m, 0.040, 0.046, 1.15, z=-0.004)


# --- Britain before Rome: nothing but round houses, in rows, with pits and stores between them, as at Danebury ---

@model("NorthEurope/house@0")
def celtic_house(m):
    with m.at(-0.012, 0): roundhouse(m, 0.052, 22)
    woodpile(m, 0.066, 0.016, 1.3, 0.026); basket(m, 0.058, 0.042)


@model("NorthEurope/villa@0")
def celtic_great(m):
    roundhouse(m, 0.060, 24, h=0.036); hurdle(m, [(0.084, -0.020), (0.090, 0.030), (0.066, 0.064), (0.030, 0.074)], 0.018); jar(m, -0.044, 0.062, 0.014, paint=ASH)


@model("NorthEurope/row@0")
def celtic_row(m):
    for x, z, r, s in ((-0.052, -0.004, 0.034, 25), (0.030, 0.004, 0.036, 26)):
        with m.at(x, z): roundhouse(m, r, s)
    stilts_store(m, 0.090, -0.006, 0.030, 0.028, seed=27)


@model("NorthEurope/tenement@0")
def celtic_pair(m):
    with m.at(-0.008, -0.006): roundhouse(m, 0.050, 29, steep=1.0)
    hearth(m, 0.050, 0.046); rack(m, -0.050, 0.048, -0.3)


# --- China of the Shang: long halls in order on beds of beaten earth, white walls between red posts, dark roofs ---

def shang_hall(m, w, d, seed, h=0.038, rise=0.046, lift=0.014, bays=5):
    platform_house(m, w, d, seed, h, rise, lift, posts=bays, wall=WHITEWALL)
    if m.fine:
        for i in range(bays): m.bar(((i / (bays - 1) - 0.5) * (w + 0.016), 0.0, d / 2 + 0.013), ((i / (bays - 1) - 0.5) * (w + 0.016), lift + h * 0.92, d / 2 + 0.013), 0.0024, LACQUER, sides=6)
        m.bar((-w / 2 - 0.010, lift + h * 0.90, d / 2 + 0.013), (w / 2 + 0.010, lift + h * 0.90, d / 2 + 0.013), 0.0022, LACQUER, sides=5)


@model("EastAsia/house@0")
def shang_house(m): shang_hall(m, 0.112, 0.050, 82)


@model("EastAsia/villa@0")
def shang_villa(m): shang_hall(m, 0.130, 0.058, 84, 0.042, 0.054, 0.020, 6)


@model("EastAsia/row@0")
def shang_row(m): shang_hall(m, 0.156, 0.044, 85, 0.034, 0.038, 0.010, 7)


@model("EastAsia/tenement@0")
def shang_tall(m): shang_hall(m, 0.104, 0.064, 90, 0.046, 0.056, 0.018, 5)


@model("EastAsia/courtyard@0")
def shang_court(m):
    """Three halls around a yard behind a wall of beaten earth, the oldest form of the siheyuan"""
    with m.at(0, -0.048): shang_hall(m, 0.116, 0.044, 86, 0.040, 0.046, 0.016, 5)
    for s in (1, -1):
        with m.at(s * 0.070, 0.024, turn=-s * math.pi / 2): platform_house(m, 0.072, 0.030, 87 + s, h=0.030, rise=0.030, lift=0.006, posts=4, wall=WHITEWALL)
    for s in (1, -1): mud_wall(m, [(s * 0.090, 0.072), (s * 0.014, 0.072)], 0.026, RAMMED, 0.008)
    with m.at(0, 0.072, 0.024): first.thatch_gable_small(m, 0.040, 0.030, 0.0, 0.014, 88)
    jar(m, 0.020, 0.026, 0.016, paint=Paint("metal", (0.40, 0.50, 0.42)))


@model("EastAsia/palace@0")
def shang_palace(m):
    """Great hall under two roofs on a high terrace of beaten earth in two steps, courts with galleries, a gatehouse; bronze vessels and standards before it"""
    for w, d, y0, y1, z in ((0.420, 0.345, 0.0, 0.020, 0.0), (0.300, 0.170, 0.020, 0.048, -0.082)):
        o0, o1 = m.ring(w * 1.02, d * 1.03, 0, z), m.ring(w * 0.985, d * 0.975, 0, z)
        n = 4 if m.fine else 1
        for k in range(4):
            a, b, c, e = o0[k], o0[(k + 1) % 4], o1[(k + 1) % 4], o1[k]
            for i in range(n):
                t0, t1 = i / n, (i + 1) / n
                f = 1.05 if i % 2 else 0.90
                p = [(u[0] + (v[0] - u[0]) * t, (FOOT if t == 0 and y0 == 0 else y0 + (y1 - y0) * t), u[1] + (v[1] - u[1]) * t) for u, v, t in ((a, e, t0), (b, c, t0), (b, c, t1), (a, e, t1))]
                m.sheet(*p, tinted(RAMMED, f, f, f))
        m.cover(o1, y1, Paint("plaster", (0.92, 0.78, 0.56)))
    for x in (-0.062, 0.062): m.stairs(0.040, x, 0.020, 0.048, 0.042, 0.002, tinted(STONE, 1.05, 1.02, 0.98), 4)
    m.stairs(0.070, 0, 0, 0.020, 0.200, 0.172, tinted(STONE, 1.05, 1.02, 0.98), 3)
    with m.at(0, -0.090, 0.048):
        w, d, h = 0.230, 0.100, 0.054
        m.walls(m.ring(w * 0.84, d * 0.66), 0, h + 0.034, WHITEWALL)
        n = 9 if m.fine else 4
        for s in (1, -1):
            for i in range(n): m.bar(((i / (n - 1) - 0.5) * w, 0, s * d / 2), ((i / (n - 1) - 0.5) * w, h, s * d / 2), 0.0038, LACQUER, sides=7 if m.fine else 4)
            if m.fine: m.bar((-w / 2 - 0.006, h - 0.001, s * d / 2), (w / 2 + 0.006, h - 0.001, s * d / 2), 0.0032, PAINTED, sides=5); m.box(w * 0.845, 0.006, 0.002, LACQUER, 0, h + 0.022, s * d * 0.331)
        skirt(m, w + 0.052, d + 0.054, w * 0.86, d * 0.68, h - 0.003, 0.024, 121)
        thatch_round(m, w * 1.04, d * 1.18, h + 0.034, 0.074, ridge=w * 0.62, sides=26, power=7, seed=122, bulge=-0.06, thick=0.012, moss=0.1, steps=6, sooty=False)
        m.bar((-w * 0.34, h + 0.108, 0), (w * 0.34, h + 0.108, 0), 0.0062, PAINTED, sides=7)
        for s in (1, -1): m.bar((s * w * 0.33, h + 0.106, 0), (s * w * 0.385, h + 0.130, 0), 0.0042, PAINTED, 0.0020, sides=5)
        for x in (-0.054, 0.0, 0.054): door(m, x, d * 0.33 + 0.0005, 0, 0.024, 0.044, frame=LACQUER, leaf=None)
        for x in (-0.084, -0.027, 0.027, 0.084): cloth_strip(m, x, h - 0.004, d / 2 + 0.0035, 0.014, 0.034, CLOTH if abs(x) > 0.05 else CLOTH2)
    with m.at(y=0.020):
        for s in (1, -1): gallery(m, s * 0.188, 0.030, 0.250, math.pi / 2, -s, LACQUER, 123 + s); gallery(m, s * 0.122, 0.152, 0.126, 0.0, -1, LACQUER, 125 + s)
        with m.at(0, 0.152):
            for s in (1, -1): m.box(0.020, 0.044, 0.030, WHITEWALL, s * 0.038, 0, 0); m.bar((s * 0.027, 0, 0.018), (s * 0.027, 0.042, 0.018), 0.0030, LACQUER, sides=6)
            thatch_round(m, 0.128, 0.066, 0.042, 0.038, ridge=0.068, sides=18, power=6, seed=127, bulge=-0.03, thick=0.009, moss=0.1, sooty=False); leaves(m, 0.050, 0.040, 1.0, LACQUER)
        bronze = Paint("metal", (0.44, 0.54, 0.44))
        for s in (1, -1):
            m.lathe([(0.0080, 0.012), (0.0110, 0.016), (0.0110, 0.027), (0.0122, 0.028)], 9, bronze, s * 0.030, 0, 0.052)
            if m.fine: [m.bar((s * 0.030 + math.sin(a) * 0.007, 0, 0.052 + math.cos(a) * 0.007), (s * 0.030 + math.sin(a) * 0.007, 0.014, 0.052 + math.cos(a) * 0.007), 0.0016, bronze, sides=4) for a in (0, 2.1, 4.2)]
    for s in (1, -1): standard(m, s * 0.064 - 0.012, 0.200, 0.140, 0.024)


@model("EastAsia/tower@0")
def shang_tower(m):
    for k in range(4 if m.fine else 1):
        n = 4 if m.fine else 1
        y0, y1 = 0.084 * k / n, 0.084 * (k + 1) / n
        o0, o1 = m.ring(0.099 - 0.026 * k / n, 0.099 - 0.026 * k / n), m.ring(0.099 - 0.026 * (k + 1) / n, 0.099 - 0.026 * (k + 1) / n)
        f = 1.05 if k % 2 else 0.92
        for i in range(4): a, b, c, e = o0[i], o0[(i + 1) % 4], o1[(i + 1) % 4], o1[i]; m.sheet((a[0], FOOT if k == 0 else y0, a[1]), (b[0], FOOT if k == 0 else y0, b[1]), (c[0], y1, c[1]), (e[0], y1, e[1]), tinted(RAMMED, f, f, f))
    m.cover(m.ring(0.073, 0.073), 0.084, RAMMED)
    m.walls(m.ring(0.050, 0.050), 0.084, 0.116, WHITEWALL)
    for a in (1, -1):
        for b in (1, -1): m.bar((a * 0.031, 0.084, b * 0.031), (a * 0.031, 0.114, b * 0.031), 0.0028, LACQUER, sides=6 if m.fine else 3)
    for t in range(4):
        with m.at(turn=t * math.pi / 2): window(m, 0, 0.0255, 0.094, 0, 0.014, 0.012, LACQUER)
    thatch_round(m, 0.094, 0.094, 0.111, 0.034, ridge=0.026, sides=18, power=7, seed=93, bulge=-0.05, thick=0.009, moss=0.1, sooty=False)


# --- the gord: everything of logs under roofs of split boards, along streets of logs, in a ring of timber boxes ---

@model("EastEurope/cottage@0")
def gord_cottage(m): log_house(m, 0.078, 0.056, 31, h=0.034, rise=0.040, roof="planks"); woodpile(m, -0.050, 0.006, math.pi / 2, 0.034)


@model("EastEurope/villa@0")
def gord_villa(m):
    """House on a cellar with an outer stair, a gallery under the eaves, carved boards at the gables"""
    with m.at(-0.010, -0.008):
        log_house(m, 0.118, 0.068, 34, h=0.052, rise=0.050, roof="planks")
        if m.fine:
            m.stairs(0.018, 0.040, 0, 0.018, 0.062, 0.038, WOOD, 4)
            for s in (1, -1):
                for q in (1, -1): m.bar((s * 0.072, 0.048, q * 0.046), (s * 0.073, 0.114, -q * 0.008), 0.0025, PAINTED, 0.0018, sides=4)
            for x in (-0.042, -0.018): window(m, x, 0.0375, 0.030, 0, 0.011, 0.010, PAINTED)
    stilts_store(m, 0.082, 0.010, 0.030, 0.028, wall=LOG, seed=35, turn=-0.3)


@model("EastEurope/row@0")
def gord_row(m):
    for x, s in ((-0.056, 36), (0.008, 37), (0.072, 38)):
        with m.at(x, 0, 0, math.pi / 2): log_house(m, 0.064, 0.050, s, h=0.034, rise=0.036, roof="planks")


@model("EastEurope/courtyard@0")
def gord_yard(m):
    """A farm within a fence of stakes, as along the streets of Novgorod"""
    with m.at(-0.012, -0.044): log_house(m, 0.106, 0.054, 38, h=0.040, rise=0.042, roof="planks")
    with m.at(-0.064, 0.022, turn=math.pi / 2): log_house(m, 0.054, 0.040, 39, h=0.028, rise=0.028, roof="planks")
    stilts_store(m, 0.066, -0.010, wall=LOG, seed=40, turn=-math.pi / 2)
    for x, l in ((-0.056, 0.066), (0.056, 0.066)):
        with m.at(x, 0.074): stakes(m, l, 0.024, 0, 0, 0.0030, gap=1.1, seed=41, sides=4)
    hearth(m, 0.010, 0.020); woodpile(m, 0.064, 0.044, 0.2, 0.028)


def plank_guard(m, y, w=0.064, h=0.026, rise=0.040):
    m.box(w, 0.003, w, WOOD, 0, y, 0, bottom=True); strong.rail_box(m, y + 0.002, w * 0.94, h * 0.52, Paint("planks", (0.52, 0.42, 0.33)))
    for a in (1, -1):
        for b in (1, -1): m.bar((a * w * 0.45, y, b * w * 0.45), (a * w * 0.45, y + h, b * w * 0.45), 0.0026, LOG, sides=5 if m.fine else 3)
    m.hip(w, w, y + h, rise, SHAKES, 0.012)
    if m.fine: m.lathe([(0.0024, y + h + rise - 0.002), (0.0034, y + h + rise + 0.005), (0, y + h + rise + 0.014)], 6, PAINTED)


@model("EastEurope/tower@0")
def gord_tower(m, h=0.104):
    w = 0.060
    for a, b in (((-w / 2, w / 2), (w / 2, w / 2)), ((w / 2, -w / 2), (-w / 2, -w / 2)), ((w / 2, w / 2), (w / 2, -w / 2)), ((-w / 2, -w / 2), (-w / 2, w / 2))): log_wall(m, a, b, h, 11, ends=0.006)
    if m.fine:
        for t in range(4):
            with m.at(turn=t * math.pi / 2): window(m, 0, w / 2 + 0.004, h * 0.66, 0, 0.005, 0.012, LOG)
    plank_guard(m, h)


@model("EastEurope/gate@0")
def gord_gate(m):
    for s in (1, -1):
        with m.at(s * 0.062, 0): gord_tower(m, 0.086)
        cloth_strip(m, s * 0.062, 0.078, 0.0365, 0.018, 0.040)
    m.box(0.072, 0.005, 0.046, WOOD, 0, 0.072, 0, bottom=True)
    for s in (1, -1):
        with m.at(0, s * 0.021, turn=0 if s > 0 else math.pi): m.sheet((-0.034, 0.076, 0), (0.034, 0.076, 0), (0.034, 0.096, 0), (-0.034, 0.096, 0), Paint("planks", (0.52, 0.42, 0.33)))
    m.gable(0.076, 0.050, 0.096, 0.026, SHAKES, OLDWOOD, 0.010, thick=0.005); leaves(m, 0.062, 0.066, 1.1, z=0.006)


# --- stages for the seats of power that have none of their own. About 0.44 by 0.36, stairs to the front; the palace stands on top. ---

def podium(m, h, face, top, steps, w=0.440, d=0.370, z=-0.004):
    """[face](m, a, b): one side from a to b"""
    c = [(-w / 2, z + d / 2), (w / 2, z + d / 2), (w / 2, z - d / 2), (-w / 2, z - d / 2)]
    for k in range(4): face(m, c[k], c[(k + 1) % 4])
    m.cover(m.ring(w, d, 0, z), h, top)
    m.stairs(0.100, 0, 0, h, z + d / 2 + 0.046, z + d / 2 - 0.006, steps, 5)


def log_face(h, rows=5):
    return lambda m, a, b: log_wall(m, a, b, h, rows, ends=0.006) if m.fine else m.sheet((a[0], FOOT, a[1]), (b[0], FOOT, b[1]), (b[0], h, b[1]), (a[0], h, a[1]), LOG)


def plain_face(h, paint, out=0.10):
    def face(m, a, b):
        l = math.hypot(b[0] - a[0], b[1] - a[1]); ux, uz = (b[0] - a[0]) / l, (b[1] - a[1]) / l; k = h * out
        m.sheet((a[0] - uz * k - ux * k, FOOT, a[1] + ux * k - uz * k), (b[0] - uz * k + ux * k, FOOT, b[1] + ux * k + uz * k), (b[0], h, b[1]), (a[0], h, a[1]), paint)
    return face


@model("EastEurope/podium@0", "America/podium@0")
def log_stage(m): podium(m, 0.034, log_face(0.034), Paint("planks", (0.90, 0.74, 0.55)), WOOD)


@model("Egypt/podium@0")
def white_stage(m): podium(m, 0.032, plain_face(0.032, LIME, 0.16), Paint("plaster", (0.90, 0.78, 0.58)), LIME)


@model("SubSaharan/podium@0")
def red_stage(m): podium(m, 0.032, plain_face(0.032, REDMUD, 0.24), Paint("plaster", (0.86, 0.60, 0.40)), tinted(REDMUD, 1.1, 1.06, 1.0))


@model("Steppe/podium@0")
def carpet_stage(m):
    """Boards on trestles under felt, with borders in the nation's colours"""
    podium(m, 0.022, plain_face(0.022, Paint("planks", (0.56, 0.36, 0.26)), 0.0), Paint("felt", (0.90, 0.82, 0.70)), WOOD)
    for k, (i, w) in enumerate(((0.010, 0.012), (0.030, 0.006))):
        for s in (1, -1): m.box(0.440 - 2 * i, 0.0010, w, CLOTH if k == 0 else CLOTH2, 0, 0.0222, -0.004 + s * (0.185 - i)); m.box(w, 0.0010, 0.370 - 2 * i, CLOTH if k == 0 else CLOTH2, s * (0.220 - i), 0.0222, -0.004)


@model("NorthEurope/podium@0", "NorthAmerica/podium@0")
def turf_stage(m):
    """Mound held by a ring of timber and turf"""
    w, d = 0.470, 0.400
    n = 28 if m.fine else 10
    o = outline(w, d, n, 3.2)
    h = 0.032
    wob = Wobble(811, 0.05)
    grid(m, [[(x * k, y, z * k - 0.004) for x, z in o] for y, k in ((-0.02, 1.10), (h * 0.55, 1.04), (h, 0.985))], TURF, around(o), [0.02, 0.5, 0.9], lambda q, c, p: (1 + 0.2 * wob(p),) * 3, wrap=True)
    m.cover([(x * 0.985, z * 0.985 - 0.004) for x, z in o[:-1]], h, Paint("plaster", (0.74, 0.62, 0.45)))
    m.stairs(0.084, 0, 0, h, 0.232, 0.176, OLDWOOD, 5)


# --- yards: what is done between the houses ---

def figure_herd(m, kind, paint, places, size):
    for x, z, t in places:
        if m.fine: beast(m, size, paint, kind, x, z, t)


@model("touch/yard-pits@0")
def pits(m):
    """Pits for grain with a narrow neck, sealed with clay, one of them open"""
    ground_patch(m, 0.056, SOIL, seed=821, squash=0.9)
    for i, (x, z) in enumerate(((-0.030, -0.018), (0.004, -0.026), (0.034, -0.012), (-0.014, 0.012))):
        m.lathe([(0.0125, 0.0015), (0.0105, 0.0060), (0.0070, 0.0068)], 11 if m.fine else 6, tinted(DAUB, 0.90, 0.84, 0.74), x, 0, z)
        m.disc(0.0072, 0.0070, HOLE if i == 3 else CLAY, 8, x, z)
    mound(m, 0.020, 0.018, 0.0125, 0.0095, Paint("plaster", (0.94, 0.72, 0.34)), 822); basket(m, 0.002, 0.030); person(m, -0.030, 0.024, (0.80, 0.66, 0.48), 2.3, "dig")


@model("touch/yard-kiln@0")
def kiln(m):
    """Dome of clay with a fire hole, pots drying in rows"""
    ground_patch(m, 0.058, SOIL, seed=824, squash=0.9)
    m.lathe([(0.021, FOOT), (0.0215, 0.010), (0.018, 0.022), (0.010, 0.030), (0.0055, 0.0315), (0.0050, 0.040)], 13 if m.fine else 7, tinted(CLAY, 1.05, 1.0, 0.95), -0.022, 0, -0.016); m.disc(0.0044, 0.0395, HOLE, 7, -0.022, -0.016)
    m.box(0.012, 0.010, 0.003, HOLE, -0.022, 0, 0.0050)
    for i in range(8 if m.fine else 3): jar(m, 0.014 + (i % 4) * 0.011, -0.014 + (i // 4) * 0.014, 0.0115 + 0.002 * (i % 2), paint=CLAY if i % 3 else tinted(CLAY, 0.7, 0.66, 0.66))
    woodpile(m, -0.044, 0.018, 0.4, 0.020, 2); person(m, 0.010, 0.026, (0.62, 0.44, 0.34), 2.6, "sit")


@model("touch/yard-loom@0")
def weavers(m):
    """Dyed cloth on lines in the colours of the nation, vats, a loom leaning under a roof"""
    ground_patch(m, 0.064, SOIL, seed=827, squash=0.8)
    for z, k in ((-0.020, 0), (0.004, 1)):
        for x in (-0.050, 0.0, 0.050): m.bar((x, -0.01, z), (x, 0.034, z), 0.0015, OLDWOOD, sides=4 if m.fine else 3)
        m.bar((-0.050, 0.033, z), (0.050, 0.033, z), 0.0008, ROPE, sides=3)
        for i in range(4): cloth_strip(m, -0.036 + i * 0.024, 0.0325, z + 0.001, 0.019, 0.022 + 0.004 * ((i + k) % 2), (CLOTH, CLOTH2, Paint("cloth", (0.94, 0.88, 0.74)))[(i + k) % 3])
    for i, c in enumerate(((0.30, 0.30, 0.56), (0.70, 0.24, 0.18), (0.86, 0.66, 0.24))): m.lathe([(0.0062, 0), (0.0072, 0.009), (0.0060, 0.009)], 9 if m.fine else 5, CLAY, 0.016 + i * 0.017, 0, 0.030); m.disc(0.0060, 0.0078, Paint("plaster", c), 8, 0.016 + i * 0.017, 0.030)
    person(m, 0.000, 0.036, (0.90, 0.82, 0.66), 1.4, "pull"); person(m, -0.030, 0.022, (0.70, 0.36, 0.28), 2.9, "dig")


@model("touch/yard-smith@0")
def smith(m):
    """Roof on posts over the furnace, ingots, a clay mould being filled"""
    ground_patch(m, 0.056, tinted(SOIL, 0.80, 0.76, 0.74), seed=831, squash=0.9)
    with m.at(-0.006, -0.012):
        porch_posts(m, [(-0.030, 0.018), (0.030, 0.018), (-0.030, -0.018), (0.030, -0.018)], 0.032, 0.0022)
        thatch_gable(m, 0.076, 0.058, 0.030, 0.020, seed=832, thick=0.008, parts=5)
        m.lathe([(0.0120, 0), (0.0110, 0.012), (0.0070, 0.020)], 9, CLAY, -0.008, 0, 0); m.disc(0.0064, 0.0195, Paint("plaster", (1.7, 0.72, 0.20)), 8, -0.008, 0)
    for i in range(4): m.box(0.010, 0.003, 0.005, Paint("metal", (0.86, 0.56, 0.32)), 0.034, 0.003 * (i // 2), 0.016 + 0.006 * (i % 2))
    boulder(m, 0.016, 0.022, 0.0070, STONE, 833); person(m, 0.004, 0.022, (0.56, 0.36, 0.26), 1.6, "dig"); woodpile(m, -0.040, 0.020, 0.3, 0.020, 2)


def pen(m, kind, paint, seed, fence):
    ground_patch(m, 0.052, EARTH, seed=seed, squash=0.9)
    pts = [(math.sin(a) * 0.052 * k, math.cos(a) * 0.046 * k) for a, k in ((0.3 + (2 * math.pi - 0.6) * i / 9, 1 + 0.05 * (-1) ** i) for i in range(10))]
    (hurdle if fence == "wattle" else rail_fence)(m, pts, 0.018 if fence == "wattle" else 0.022)
    figure_herd(m, kind, paint, ((-0.016, -0.012, 0.6), (0.014, -0.016, -0.9), (0.000, 0.014, 2.2), (-0.024, 0.012, 1.4)), 0.030 if kind == "pig" else 0.036)
    with m.at(0.026, -0.022): m.slope((-0.014, 0.014, 0.012), (0.014, 0.014, 0.012), (0.014, 0.024, -0.010), (-0.014, 0.024, -0.010), STRAW, 0.004)
    person(m, 0.026, 0.050, (0.66, 0.50, 0.36), 3.6)


@model("touch/yard-pigs@0")
def pig_pen(m): pen(m, "pig", PIG, 835, "wattle")


@model("touch/yard-goats@0")
def goat_pen(m): pen(m, "goat", GOAT, 836, "rail")


@model("touch/yard-hay@0")
def rick_yard(m):
    ground_patch(m, 0.052, SOIL, seed=838, squash=0.9)
    haystack(m, -0.022, -0.012, 0.019, 0.044, 839); stilts_store(m, 0.026, -0.012, 0.032, 0.030, seed=840); sheaves(m, 0.000, 0.026, 6, 841, 0.2); person(m, -0.026, 0.026, (0.84, 0.74, 0.54), 2.8, "dig")


@model("touch/yard-racks@0")
def drying_yard(m):
    """Fish and meat over smoke, hides in frames"""
    ground_patch(m, 0.056, SOIL, seed=843, squash=0.8)
    smoke_rack(m, -0.018, -0.014, 0.1, 0.054); rack(m, 0.034, -0.012, -0.3, 0.032, 0.030, RAWHIDE[0]); rack(m, 0.030, 0.014, -0.1, 0.030, 0.028, RAWHIDE[2]); basket(m, -0.006, 0.020); person(m, -0.024, 0.014, (0.60, 0.42, 0.32), 3.0, "dig")


@model("touch/yard-wood@0")
def carpenters(m):
    """A beam on trestles between two men, trunks, boards and chips"""
    ground_patch(m, 0.060, tinted(SOIL, 1.06, 1.0, 0.92), seed=845, squash=0.8)
    for x in (-0.026, 0.018):
        for s in (1, -1): m.bar((x, 0, s * 0.008 - 0.004), (x, 0.013, -0.004), 0.0014, WOOD, sides=4)
    m.box(0.070, 0.0080, 0.0080, FRESH, -0.004, 0.013, -0.004, bottom=True)
    for i in range(5): m.bar((-0.048, 0.0042 + 0.0070 * (i // 3), -0.030 + 0.0084 * (i % 3) + 0.004 * (i // 3)), (0.030, 0.0042 + 0.0070 * (i // 3), -0.030 + 0.0084 * (i % 3) + 0.004 * (i // 3)), 0.0042, LOG, sides=6 if m.fine else 4)
    for i in range(3): m.box(0.040, 0.0022, 0.008, tinted(FRESH, *(3 * [0.9 + 0.08 * i])), 0.034, 0.0022 * i, 0.022, turn=0.1 * i)
    person(m, -0.014, 0.012, (0.58, 0.44, 0.34), 3.1, "dig"); person(m, 0.014, 0.010, (0.76, 0.58, 0.42), 2.7, "dig")


@model("touch/yard-oven@0")
def bakers(m):
    ground_patch(m, 0.052, SOIL, seed=848, squash=0.9)
    for x, z, r in ((-0.026, -0.014, 0.0150), (0.008, -0.020, 0.0130)):
        m.lathe([(r, FOOT), (r * 0.98, r * 0.4), (r * 0.72, r * 0.9), (0, r * 1.14)], 12 if m.fine else 6, MUD, x, 0, z); door(m, x, z + r * 0.94, 0, 0.0085, 0.0085, sill=False)
    awning(m, 0.030, 0.004, 0.0, 0.034, 0.028, 0.026, CLOTH); m.box(0.020, 0.008, 0.010, WOOD, 0.030, 0, 0.004)
    for i in range(3): m.lathe([(0.0034, 0.008), (0.0030, 0.0100), (0, 0.0110)], 6, Paint("plaster", (0.86, 0.60, 0.32)), 0.024 + i * 0.007, 0, 0.004)
    jar(m, -0.004, 0.020, 0.014); person(m, -0.018, 0.012, (0.96, 0.92, 0.82), 3.0, "dig"); person(m, 0.012, 0.024, (0.72, 0.34, 0.24), 1.0)


@model("touch/yard-carts@0")
def carters(m):
    ground_patch(m, 0.056, SOIL, seed=851, squash=0.8)
    cart(m, -0.018, -0.008, 0.3); figure_herd(m, "cow", Paint("felt", (0.62, 0.40, 0.28)), ((0.034, -0.006, 1.9), (0.036, 0.018, 1.4)), 0.034)
    for i in range(4): m.lathe([(0.0062, 0), (0.0070, 0.005), (0.0040, 0.010), (0, 0.011)], 7, Paint("felt", (0.80, 0.70, 0.52)), -0.030 + i * 0.012, 0, 0.024)
    person(m, 0.014, 0.024, (0.66, 0.50, 0.38), 1.6, "carry")
