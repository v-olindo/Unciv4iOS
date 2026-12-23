"""Seats of government for capitals, after real ones. What marks them all: a wide front on a court of its own, guards of the nation's colours, gold.
Cultures whose great building in the middle is a seat of power already (East Asia, Steppe, North America) have that one.

Their roofs are painted when they are placed, in a colour no house of the city has: see `crown`."""
import functools
import math
import cultures
import roman
import numpy as np
from mesh import Paint, STOREY, FOOT, WALL, ROOF, NATION1, NATION2, ROYAL
from cultures import BRICK, COPPER, GOLD, GREY, LAWN, LEAD, SAND, SLATE, THATCH, WHITE, onion, round_tower
from houses import DARK, TIMBER
from roman import BRONZE, FLUTED, MARBLE, PAVING, TERRACOTTA, figure, merlons, pediment
from wonders import opening, tapered

MODELS = {}
ROOFING = {"tiles", "glazed", "slates", "shingles", "thatch", "sheet", "felt", "flat"}
# Of domes and terraces, where there is hardly anything of the others
MASONRY = {"plaster", "ashlar", "rubble", "paving"}


def crown(a):
    """Gives all roofs of a finished model the royal colour, in which light and dark parts stay apart"""
    pos, nor, tri = a["pos"], a["nor"], a["tri"]
    strip = np.array(a["strip"])
    top = pos[:, 1].max()
    area = np.zeros(len(pos))
    sizes = np.linalg.norm(np.cross(pos[tri[:, 1]] - pos[tri[:, 0]], pos[tri[:, 2]] - pos[tri[:, 0]]), axis=1) / 6
    for k in range(3): np.add.at(area, tri[:, k], sizes)
    roof = np.isin(strip, list(ROOFING)) & (nor[:, 1] > 0.15) & (pos[:, 1] > 0.035)
    if (area * nor[:, 1])[roof].sum() < 0.022: roof |= np.isin(strip, list(MASONRY)) & (nor[:, 1] > 0.30) & (pos[:, 1] > min(top * 0.40, 0.085))
    light = a["col"][roof].max(axis=1)
    a["col"][roof] = np.clip(light / np.average(light, weights=area[roof] + 1e-9), 0.75, 1.2)[:, None]
    a["slot"][roof] = ROYAL
CLAY = Paint("mudbrick", (0.98, 0.74, 0.50))
GRAVEL = Paint("dirt", (1.16, 1.08, 0.94))


def palace(name, **options):
    def register(make):
        MODELS[name] = functools.partial(make, **options) if options else make
        return make
    return register


def court(m, w=0.43, d=0.38, paint=PAVING): m.box(w, 0.010, d, paint, foot=FOOT)


def standards(m, x, z, h=0.150, size=0.085):
    """Two tall banners before the front"""
    for s in (-1, 1):
        if s < 0 and m.far: continue
        m.flag(s * x, 0.010, z, h, size)
        m.lathe([(0.0045, 0.010 + h), (0.0045, 0.018 + h), (0, 0.022 + h)], 5, GOLD, s * x, 0, z)


def block(m, x, z, w, d, y, floors, ground, upper, h=0.030, bay=0.8, top=None):
    """Storeys with windows; returns the height of the top"""
    o = m.ring(w, d, x, z)
    m.walls(o, y, y + h, ground, bay, below=y)
    for i in range(1, floors): m.walls(o, y + h * i, y + h * (i + 1), upper, bay)
    if top: m.cover(o, y + h * floors, top)
    return y + h * floors


def cornice(m, x, z, w, d, y, paint, top=None): m.box(w + 0.008, 0.006, d + 0.008, paint, x, y, z, bottom=True, top=top)


def tent(m, x, z, w, y, h, paint, sides=8):
    """Steep roof of a Russian tower, with a golden top"""
    m.lathe([(w * 0.66, y), (w * 0.16, y + h * 0.80), (0, y + h)], sides, paint, x, 0, z, math.pi / sides, fit=True, smooth=False)
    m.lathe([(0.0030, y + h - 0.004), (0.0052, y + h + 0.005), (0, y + h + 0.018)], 5, GOLD, x, 0, z)


# --- Mediterranean ---

@palace("Mediterranean/palace")
def domitian(m):
    """House of the emperors on the Palatine: a wide columned front, the throne hall high behind it, halls to both sides, a pool with an island"""
    court(m)
    wall = Paint("ashlar", (1.0, 0.90, 0.76))
    m.box(0.400, 0.014, 0.190, MARBLE.shade(0.94), 0, 0.010, -0.080, top=PAVING)
    y = 0.024
    for x, w, d, h in ((0, 0.130, 0.140, 0.098), (-0.128, 0.104, 0.120, 0.062), (0.128, 0.104, 0.120, 0.062)):
        m.box(w, h, d, wall, x, y, -0.092)
        with m.at(x): pediment(m, w, d, y + h, w * 0.22, -0.092)
        if m.fine:
            for i in (-1, 1): opening(m, x + i * w * 0.27, y + h * 0.60, y + h * 0.88, -0.0914 + d / 2, 0.008)
    m.colonnade(-0.186, 0.004, 0.186, 0.004, 14, y, 0.048, 0.0056, FLUTED, 7)
    m.box(0.392, 0.009, 0.036, MARBLE, 0, y + 0.048, -0.004, bottom=True)
    m.slope((-0.200, y + 0.056, 0.020), (0.200, y + 0.056, 0.020), (0.200, y + 0.070, -0.024), (-0.200, y + 0.070, -0.024), TERRACOTTA, 0.004)
    opening(m, 0, y, y + 0.040, -0.0212, 0.012, BRONZE.shade(0.6))
    m.stairs(0.110, 0, 0.010, y, 0.046, 0.016, MARBLE, 3)
    m.lathe([(0.046, 0.010), (0.046, 0.017), (0.042, 0.017), (0.042, 0.013)], 8, MARBLE, 0, 0, 0.110, smooth=False)
    m.disc(0.042, 0.0135, Paint("pool", (1, 1, 1)), 8, 0, 0.110)
    m.lathe([(0.016, 0.012), (0.016, 0.019), (0.004, 0.020), (0.003, 0.034), (0, 0.036)], 8, MARBLE, 0, 0, 0.110, smooth=False)
    for s in (-1, 1):
        for z in (0.060, 0.100, 0.140): m.tree(s * 0.190, z, 0.070, 0.010, kind="cypress")
    standards(m, 0.110, 0.080)


@palace("Mediterranean/palace@3")
def palazzo(m):
    """Palazzo Vecchio: a rough stone cube, a gallery with battlements, a slender tower off its middle"""
    court(m)
    stone = Paint("rubble", (0.98, 0.82, 0.60))
    w, d, h = 0.230, 0.180, 0.128
    z = -0.070
    m.box(w, h, d, stone.sized(1.3), 0, 0.010, z, foot=FOOT)
    for k in range(4):
        side, depth = (w, d) if k % 2 == 0 else (d, w)
        with m.at(0, z, 0, k * math.pi / 2):
            n = 7 if m.fine else 4
            for row, (y0, y1) in enumerate(((0.052, 0.076), (0.090, 0.116))):
                for i in range(n if k != 2 else 0): opening(m, (i - (n - 1) / 2) * side / n, y0, y1, depth / 2 + 0.0006, 0.0056)
    y = 0.010 + h
    tapered(m, w, d, w + 0.020, d + 0.020, y - 0.010, y + 0.002, stone.shade(0.92), 0, z, cover=False)
    m.box(w + 0.020, 0.026, d + 0.020, stone.shade(1.06), 0, y + 0.002, z, top=PAVING)
    with m.at(0, z): merlons(m, w + 0.020, d + 0.020, y + 0.028, stone.shade(1.06), 12, 9, 0.010, 0.012)
    if m.fine:
        for i in range(9):      # arms between the brackets
            x = (i - 4) * 0.026
            m.face([(x - 0.007, y + 0.007, z + d / 2 + 0.0106), (x + 0.007, y + 0.007, z + d / 2 + 0.0106), (x + 0.007, y + 0.022, z + d / 2 + 0.0106), (x - 0.007, y + 0.022, z + d / 2 + 0.0106)], [(0, 0.2), (.02, 0.2), (.02, .8), (0, .8)],
                   Paint("cloth", (1, 1, 1), NATION1 if i % 2 else NATION2))
    tx, tz = 0.036, z + d / 2 - 0.012
    m.box(0.036, 0.120, 0.036, stone, tx, y + 0.016, tz)
    ty = y + 0.136
    tapered(m, 0.036, 0.036, 0.050, 0.050, ty - 0.010, ty, stone.shade(0.92), tx, tz, cover=False)
    m.box(0.050, 0.018, 0.050, stone.shade(1.06), tx, ty, tz)
    with m.at(tx, tz): merlons(m, 0.050, 0.050, ty + 0.018, stone.shade(1.06), 4, 3, 0.008, 0.010)
    for a in range(4): m.bar((tx + (a % 2 - 0.5) * 0.024, ty + 0.018, tz + (a // 2 - 0.5) * 0.024), (tx + (a % 2 - 0.5) * 0.024, ty + 0.050, tz + (a // 2 - 0.5) * 0.024), 0.0042, stone, sides=5)
    m.box(0.034, 0.007, 0.034, stone, tx, ty + 0.050, tz, bottom=True)
    tent(m, tx, tz, 0.044, ty + 0.057, 0.034, COPPER, 4)
    opening(m, -0.012, 0.010, 0.044, z + d / 2 + 0.0008, 0.011)
    # Loggia at the side of the square, statues before the door
    for i in range(3): m.arch(0.034, 0.056, 0.060, 0.024, 0.044, stone.shade(1.05), 0.150 + (i - 1) * 0.034, 0.010, -0.010, parts=4)
    m.box(0.108, 0.008, 0.066, stone.shade(1.1), 0.150, 0.066, -0.010, bottom=True, top=PAVING)
    for x in (-0.050, 0.026):
        m.box(0.012, 0.014, 0.012, MARBLE, x, 0.010, z + d / 2 + 0.030)
        figure(m, x, z + d / 2 + 0.030, 0.024, 0.034, MARBLE)
    standards(m, 0.095, 0.085)


# --- Near East and Egypt ---

@palace("NearEast/palace")
def apadana(m):
    """Audience hall of Persepolis: slender columns under a flat cedar roof, corner towers, on a terrace with stairs to both sides"""
    sand = Paint("ashlar", (0.98, 0.88, 0.70))
    cedar = Paint("planks", (0.62, 0.38, 0.24))
    m.box(0.430, 0.040, 0.330, sand.sized(1.3), 0, 0, -0.024, foot=FOOT, top=PAVING)
    y = 0.040
    if m.fine: merlons(m, 0.430, 0.330, y, sand.shade(1.06), 0, 0)
    for s in (-1, 1):       # stairs up along the front
        n = 7 if m.fine else 3
        for i in range(n): m.box(0.060 - i * 0.060 / n, y / n, 0.022, sand.shade(1.05), s * (0.052 + (0.060 - i * 0.060 / n) / 2), i * y / n, 0.152, foot=FOOT if i == 0 else 0)
    m.box(0.100, y, 0.022, sand.shade(1.02), 0, 0, 0.152, foot=FOOT, top=PAVING)
    if m.fine:
        for i in range(12): m.box(0.004, 0.018, 0.002, Paint("plaster", [(0.86, 0.60, 0.26), (0.30, 0.46, 0.66)][i % 2]), -0.044 + i * 0.008, 0.008, 0.1635)     # the bearers of gifts
    h = 0.096
    m.box(0.200, h, 0.170, Paint("mudbrick", (0.98, 0.82, 0.62)), 0, y, -0.080)
    n = 7 if m.fine else 5
    for z in (0.020, 0.044): m.colonnade(-0.112, z, 0.112, z, n, y, h, 0.0052, MARBLE.shade(0.96), 7)
    for s in (-1, 1):
        for x in (0.122, 0.146): m.colonnade(s * x, -0.002, s * x, -0.150, 5 if m.fine else 3, y, h, 0.0052, MARBLE.shade(0.96), 7)
        for z in (0.034, -0.166):
            m.box(0.052, h + 0.030, 0.044, sand, s * 0.140, y, z + (0.0 if z > 0 else 0.004))
            with m.at(s * 0.140, z + (0.0 if z > 0 else 0.004)): merlons(m, 0.052, 0.044, y + h + 0.030, Paint("glazed", (0.26, 0.48, 0.74)), 4, 3, 0.008, 0.011)
    m.box(0.300, 0.010, 0.232, cedar, 0, y + h, -0.060, bottom=True)
    m.box(0.316, 0.009, 0.248, Paint("glazed", (0.26, 0.48, 0.74)), 0, y + h + 0.010, -0.060, bottom=True, top=Paint("flat", (1.0, 0.90, 0.72)))
    m.box(0.070, 0.006, 0.005, GOLD, 0, y + h + 0.011, 0.0645)
    opening(m, 0, y, y + 0.060, 0.0056, 0.014, DARK, False)
    for s in (-1, 1): m.tree(s * 0.185, 0.158, 0.110, 0, kind="palm")
    with m.at(0, 0, 0.030): standards(m, 0.066, 0.128, 0.130)


@palace("NearEast/palace@2")
def ali_qapu(m):
    """Gate palace of Isfahan, 48 m high: a tall block, a porch of thin wooden columns high above the square, tiles and arcades"""
    court(m)
    brick, tile = Paint("brick", (1.06, 0.84, 0.60)), Paint("glazed", (0.22, 0.58, 0.72))
    # Wings with two rows of niches along the square
    m.box(0.420, 0.058, 0.070, brick, 0, 0.010, -0.040, foot=FOOT, top=Paint("flat", (1, 0.90, 0.72)))
    n = 14 if m.fine else 6
    for row in (0, 1):
        for i in range(n):
            x = (i - (n - 1) / 2) * 0.420 / n
            if abs(x) > 0.076: opening(m, x, 0.014 + row * 0.028, 0.036 + row * 0.028, -0.0044, 0.0088, Paint("plaster", (0.52, 0.66, 0.72)) if row else DARK)
    m.box(0.420, 0.005, 0.004, tile, 0, 0.064, -0.0035)
    # The gate block and its porch
    m.box(0.150, 0.070, 0.090, brick.shade(1.04), 0, 0.010, 0.010, foot=FOOT, top=PAVING)
    opening(m, 0, 0.010, 0.066, 0.0556, 0.022, DARK)
    for s in (-1, 1):
        for y0 in (0.014, 0.044): opening(m, s * 0.050, y0, y0 + 0.024, 0.0556, 0.011, tile.shade(0.8))
    y = 0.080
    m.box(0.150, 0.007, 0.004, tile, 0, y - 0.007, 0.0555)
    cedar = Paint("planks", (0.78, 0.50, 0.30))
    for z in (0.050, 0.022, -0.006): m.colonnade(-0.066, z, 0.066, z, 6 if m.fine else 4, y, 0.062, 0.0030, cedar, 5, capital=False)
    m.box(0.164, 0.010, 0.082, cedar.shade(0.9), 0, y + 0.062, 0.018, bottom=True, top=Paint("flat", (0.96, 0.84, 0.66)))
    if m.fine: m.box(0.166, 0.004, 0.084, tile, 0, y + 0.0655, 0.018, bottom=True)
    # The tall house behind it
    m.box(0.140, 0.186, 0.100, brick, 0, 0.010, -0.076, foot=FOOT, top=Paint("flat", (1, 0.90, 0.72)))
    for k in (0, 1, 3):
        with m.at(0, -0.076, 0, k * math.pi / 2):
            side, depth = (0.140, 0.100) if k == 0 else (0.100, 0.140)
            for row in range(2 if k == 0 else 4):
                yy = (0.146 if k == 0 else 0.066) + row * 0.026
                for i in (-1, 0, 1): opening(m, i * side * 0.29, yy, yy + 0.019, depth / 2 + 0.0006, 0.0095, tile.shade(0.72) if (i + row) % 2 else DARK)
    m.box(0.148, 0.006, 0.108, tile, 0, 0.192, -0.076, bottom=True, top=Paint("flat", (1, 0.90, 0.72)))
    m.box(0.050, 0.020, 0.040, brick, 0, 0.196, -0.090)
    # Pool and planes
    m.box(0.130, 0.005, 0.044, MARBLE, 0, 0.010, 0.120, top=Paint("pool", (1, 1, 1)))
    for x in (-0.150, 0.150): m.tree(x, 0.080, 0.085, 0.010), m.tree(x * 0.9, 0.150, 0.075, 0.010)
    standards(m, 0.090, 0.090)


@palace("Egypt/palace")
def per_aa(m):
    """Royal house: white and painted mudbrick with towers at the gate, a window from which the king appears, columns like papyrus, a lake garden"""
    court(m, paint=Paint("paving", (1.06, 0.96, 0.78)))
    white = Paint("plaster", (1.10, 1.02, 0.86))
    bands = [Paint("plaster", c) for c in ((0.20, 0.40, 0.70), (0.80, 0.30, 0.20), (0.90, 0.68, 0.24))]
    def striped(x, z, w, d, y0, y1, inset):
        tapered(m, w, d, w - inset, d - inset, y0, y1, white, x, z)
        m.box(w - inset + 0.008, 0.007, d - inset + 0.008, white.shade(1.04), x, y1, z, bottom=True)
        if m.fine:
            for i, p in enumerate(bands): m.box(w - inset + 0.003, 0.0045, d - inset + 0.003, p, x, y1 - 0.007 - i * 0.006, z)
    striped(0, -0.090, 0.330, 0.130, FOOT, 0.076, 0.012)
    striped(0, -0.100, 0.160, 0.090, 0.076, 0.122, 0.010)
    for s in (-1, 1): striped(s * 0.066, 0.004, 0.072, 0.044, FOOT, 0.128, 0.014)
    striped(0, 0.000, 0.062, 0.034, FOOT, 0.086, 0.004)
    opening(m, 0, 0.010, 0.040, 0.0176, 0.011, DARK, False)
    m.box(0.036, 0.004, 0.012, GOLD, 0, 0.050, 0.020, bottom=True)      # the window of appearance
    opening(m, 0, 0.054, 0.076, 0.0172, 0.014, Paint("plaster", (0.30, 0.16, 0.12)), False)
    m.box(0.040, 0.005, 0.005, GOLD, 0, 0.077, 0.018, bottom=True)
    papyrus = Paint("plaster", (0.36, 0.62, 0.52))
    for s in (-1, 1):
        for i in range(3 if m.fine else 2):
            x = s * (0.116 + i * 0.024)
            m.lathe([(0.0056, 0.010), (0.0050, 0.052), (0.0092, 0.064), (0.0070, 0.068)], 7, papyrus, x, 0, 0.000)
        m.box(0.076, 0.007, 0.030, white, s * 0.142, 0.068, -0.012, bottom=True)
        m.bar((s * 0.082, 0.010, 0.032), (s * 0.082, 0.160, 0.032), 0.0022, TIMBER, 0.0016, 4)
        q = [(0, 0.128), (0.030, 0.132), (0.030, 0.152), (0, 0.156)]
        for t in (1, -1): m.face([(s * 0.082 + a, b, 0.032) for a, b in (q if t > 0 else q[::-1])], [(0, 0), (.05, 0), (.05, 1), (0, 1)], Paint("cloth", (1, 1, 1), NATION1))
        m.box(0.018, 0.010, 0.040, SAND, s * 0.034, 0.010, 0.070)       # sphinxes
        m.lathe([(0.007, 0.018), (0.008, 0.028), (0, 0.034)], 6, SAND.shade(1.05), s * 0.034, 0, 0.084)
    m.box(0.110, 0.005, 0.044, SAND, -0.135, 0.010, 0.115, top=Paint("pool", (1, 1, 1)))
    for x, z in ((-0.195, 0.090), (-0.195, 0.145), (-0.070, 0.150), (0.120, 0.120), (0.180, 0.090), (0.175, 0.150)): m.tree(x, z, 0.105, 0.010, kind="palm")
    standards(m, 0.056, 0.140, 0.140)


# --- Europe ---

@palace("NorthEurope/palace@2")
def tudor(m):
    """Hampton Court: red brick with pale corners, a gatehouse with turrets of eight sides, twisted chimneys, a clock court"""
    court(m, paint=GRAVEL)
    ground, upper = Paint("brick_ground", (0.96, 0.52, 0.42)), Paint("brick_upper", (0.96, 0.52, 0.42))
    brick, pale = Paint("brick", (0.90, 0.48, 0.38)), Paint("ashlar", (1.04, 0.98, 0.84))
    roof = Paint("slates", (0.62, 0.60, 0.62))
    for x, z, w, d in ((0, -0.150, 0.380, 0.056), (-0.162, -0.050, 0.056, 0.150), (0.162, -0.050, 0.056, 0.150), (0, 0.020, 0.380, 0.052)):
        y = block(m, x, z, w, d, 0.010, 2, ground, upper, 0.029)
        m.box(w + 0.004, 0.004, d + 0.004, pale, x, y - 0.002, z, bottom=True)
        m.gable(max(w, d), min(w, d) - 0.010, y + 0.002, 0.022, roof, brick, 0.002, x, z, 0 if w > d else math.pi / 2, ridge=False)
        with m.at(x, z): merlons(m, w, d, y + 0.002, pale, max(2, int(w / 0.022)), 0 if w > d else 7, 0.008, 0.008)
    # The great hall over the court
    m.box(0.150, 0.096, 0.052, brick, -0.040, 0.010, -0.090, foot=FOOT)
    m.gable(0.150, 0.052, 0.106, 0.034, roof, brick, 0.003, -0.040, -0.090)
    for i in range(5 if m.fine else 3): opening(m, -0.040 + (i - (2 if m.fine else 1)) * 0.028, 0.070, 0.098, -0.0634, 0.007, Paint("gothic", (0.8, 0.9, 1.0)))
    m.lathe([(0.008, 0.134), (0.008, 0.150), (0.010, 0.151), (0, 0.172)], 6, LEAD, -0.040, 0, -0.090)
    # Gatehouse
    m.box(0.082, 0.104, 0.060, brick, 0, 0.010, 0.030, foot=FOOT, top=LEAD)
    with m.at(0, 0.030): merlons(m, 0.082, 0.060, 0.114, pale, 5, 4, 0.009, 0.009)
    opening(m, 0, 0.010, 0.046, 0.0606, 0.013)
    m.box(0.036, 0.034, 0.010, pale, 0, 0.056, 0.062, bottom=True)
    if m.fine:
        for i in (-1, 0, 1): opening(m, i * 0.011, 0.062, 0.084, 0.0675, 0.0036, Paint("gothic", (0.6, 0.75, 0.9)), False)
    for sx in (-1, 1):
        for z in (0.060, 0.000):
            m.lathe([(0.0160, FOOT), (0.0160, 0.118), (0.0185, 0.122), (0.0185, 0.132), (0.0150, 0.132)], 8, brick, sx * 0.043, 0, z, smooth=False)
            m.dome(0.0150, 0.022, 0.130, COPPER if z else LEAD, 8, sx * 0.043, z, 3, tip=0.010)
    for x, z in ((-0.110, -0.150), (0.060, -0.150), (0.120, -0.150), (0.162, -0.060), (-0.162, -0.040), (-0.110, 0.012), (0.110, 0.012))[:7 if m.fine else 3]:
        for k in (-1, 1): m.lathe([(0.0044, 0.070), (0.0044, 0.112), (0.0060, 0.116), (0.0060, 0.120), (0, 0.120)], 6, brick.shade(1.1), x + k * 0.0055, 0, z)
    for s in (-1, 1):
        m.box(0.120, 0.003, 0.070, LAWN, s * 0.115, 0.010, 0.115)
        for x in (0.070, 0.115, 0.160): m.tree(s * x, 0.150, 0.045, 0.012, kind="cypress")
    standards(m, 0.036, 0.120)


@palace("NorthEurope/palace@4", stone=Paint("stucco_upper", (1.06, 1.03, 0.94)), roof=LEAD, middle="attic")
@palace("EastEurope/palace@4", stone=Paint("stucco_upper", (1.10, 0.86, 0.46)), roof=COPPER, middle="dome")
@palace("Egypt/palace@4", stone=Paint("stucco_upper", (1.10, 0.96, 0.76)), roof=Paint("flat", (0.96, 0.88, 0.74)), middle="pediment")
def royal(m, stone, roof, middle):
    """Buckingham Palace (108 by 24 m), the Grand Kremlin Palace, Abdeen: three storeys, columns in the middle and at the ends, railings before the court"""
    court(m, 0.440, 0.390, GRAVEL)
    trim = Paint("plaster", (1.10, 1.09, 1.05))
    ground = stone.on("stucco_ground")
    z, h = -0.095, 0.031
    for i, (x, w, d, dz) in enumerate(((0, 0.390, 0.100, 0), (-0.166, 0.066, 0.118, 0.006), (0.166, 0.066, 0.118, 0.006), (0, 0.104, 0.118, 0.006))):
        y = block(m, x, z + dz, w, d, 0.010, 3, ground, stone, h, 0.66)
        cornice(m, x, z + dz, w, d, y + (0.0025 if i else 0), trim, roof)      # not level with each other, or they would flicker
        if m.fine: m.box(w + 0.004, 0.0035, d + 0.004, trim, x, 0.010 + h - 0.002, z + dz, bottom=True)
    front = z + 0.006 + 0.059
    y = 0.010 + 3 * h + 0.0085
    for x, w, n in ((-0.166, 0.054, 4), (0.166, 0.054, 4), (0, 0.090, 6)):
        m.colonnade(x - w / 2, front + 0.006, x + w / 2, front + 0.006, n if m.fine else n // 2 + 1, 0.010 + h, 2 * h - 0.004, 0.0040, trim, 6)
        m.box(w + 0.012, h, 0.012, trim.on("ashlar"), x, 0.010, front + 0.004)
        m.box(w + 0.012, 0.008, 0.014, trim, x, y - 0.008, front + 0.005, bottom=True)
        if x or middle != "dome":
            with m.at(x, front - 0.004, y - 0.001): m.gable(0.026, w + 0.010, 0, 0.015, roof, trim, 0.002, turn=math.pi / 2, ridge=False)
    if middle == "attic":
        m.box(0.090, 0.016, 0.060, trim, 0, y, z)
        for s in (-1, 1): figure(m, s * 0.036, z + 0.020, y + 0.016, 0.020, trim)
        m.box(0.040, 0.004, 0.012, trim, 0, 0.010 + h, front + 0.016, bottom=True)     # the balcony
        m.box(0.040, 0.005, 0.003, Paint("cloth", (0.9, 0.2, 0.2)), 0, 0.014 + h, front + 0.0215)
    elif middle == "dome":
        m.box(0.090, 0.018, 0.070, trim, 0, y, z + 0.010)
        m.lathe([(0.044, y + 0.018), (0.040, y + 0.034), (0.020, y + 0.048), (0, y + 0.050)], 4, COPPER, 0, 0, z + 0.010, math.pi / 4, fit=True, smooth=False)
        m.box(0.020, 0.012, 0.020, GOLD, 0, y + 0.046, z + 0.010)
    if m.fine:
        for s in (-1, 1):
            for i in range(5): m.box(0.004, 0.009, 0.004, trim, s * (0.062 + i * 0.018), y, z + 0.050)
    m.flag(0, y + (0.016 if middle != "dome" else 0.058), z, 0.075, 0.050)
    # Railings with gilded gates, a fountain with a statue on a column
    iron = Paint("metal", (0.20, 0.21, 0.24))
    for s in (-1, 1):
        m.box(0.150, 0.016, 0.0022, iron, s * 0.122, 0.010, 0.060)
        if m.fine: m.box(0.150, 0.0022, 0.0030, GOLD, s * 0.122, 0.026, 0.060)
        for x in (0.047, 0.197): m.box(0.009, 0.026, 0.009, trim, s * x, 0.010, 0.060), m.lathe([(0.004, 0.036), (0.005, 0.041), (0, 0.046)], 5, GOLD, s * x, 0, 0.060)
        m.box(0.120, 0.003, 0.060, LAWN, s * 0.140, 0.010, 0.125)
        m.tree(s * 0.095, 0.130, 0.060, 0.012), m.tree(s * 0.180, 0.130, 0.060, 0.012)
    m.lathe([(0.036, 0.010), (0.036, 0.017), (0.032, 0.017), (0.032, 0.014)], 14, MARBLE, 0, 0, 0.128, smooth=False)
    m.disc(0.032, 0.0145, Paint("pool", (1, 1, 1)), 14, 0, 0.128)
    m.lathe([(0.013, 0.014), (0.011, 0.030), (0.006, 0.034), (0.005, 0.062), (0.007, 0.064)], 8, MARBLE, 0, 0, 0.128)
    figure(m, 0, 0.128, 0.064, 0.022, GOLD)


@palace("EastEurope/palace@2")
def kolomenskoye(m):
    """The tsar's wooden palace: log houses of all heights, tents, barrels and an onion, in painted shingles"""
    court(m, paint=Paint("planks", (0.92, 0.78, 0.58)))
    logs = Paint("logs", (0.94, 0.72, 0.48))
    red, green, gold = Paint("shingles", (0.86, 0.36, 0.26)), Paint("shingles", (0.38, 0.66, 0.46)), Paint("shingles", (1.04, 0.80, 0.34))
    white = Paint("plaster", (1.08, 1.02, 0.90))
    parts = ((-0.150, -0.080, 0.090, 0.100, 2, green, "tent"), (-0.050, -0.100, 0.096, 0.100, 3, red, "barrel"), (0.052, -0.090, 0.084, 0.092, 4, green, "tent"), (0.146, -0.080, 0.092, 0.110, 2, red, "barrel"),
             (-0.105, 0.010, 0.056, 0.060, 2, gold, "tent"), (0.110, 0.016, 0.060, 0.060, 2, gold, "onion"))
    for x, z, w, d, floors, paint, kind in parts:
        y = block(m, x, z, w, d, 0.010, floors, logs, logs, 0.030)
        m.box(w + 0.008, 0.005, d + 0.008, white, x, y, z, bottom=True)
        y += 0.004
        if kind == "tent": tent(m, x, z, min(w, d) * 1.08, y, 0.092 if floors > 2 else 0.074, paint, 8 if w > 0.06 else 4)
        elif kind == "onion": onion(m, x, z, y, 0.021, paint, Paint("plaster", (1.08, 1.02, 0.90)), 0.012)
        else:       # barrel: swelling, with a keel on top
            k = 9 if m.fine else 5
            pts = []
            for i in range(k + 1):
                t = i / k * 2 - 1
                pts.append((t * d * 0.54 * (1 + 0.10 * math.cos(t * math.pi / 2)), (1 - abs(t) ** 2.4) ** 0.8 * d * 0.42 + (0.012 if abs(t) < 0.12 else 0)))
            for (z0, y0), (z1, y1) in zip(pts, pts[1:]): m.sheet((x - w / 2 - 0.006, y + y1, z + z1), (x + w / 2 + 0.006, y + y1, z + z1), (x + w / 2 + 0.006, y + y0, z + z0), (x - w / 2 - 0.006, y + y0, z + z0), paint)
            for s in (-1, 1):
                ring = [(x + s * w / 2, y + b, z + a) for a, b in pts]
                m.face(ring[::-1] if s > 0 else ring, [(0.01 * i, 0.2 + 0.1 * (i % 2)) for i in range(len(ring))], gold)
            if m.fine: m.box(w + 0.014, 0.004, 0.004, GOLD, x, y + d * 0.42 + 0.011, z)
    # The covered stair of honour
    for i in range(4 if m.fine else 2):
        n = 4 if m.fine else 2
        m.box(0.040, 0.036 * (n - i) / n, 0.090 / n, logs.on("planks"), 0.002, 0.010, -0.040 + (i + 0.5) * 0.090 / n)
    m.gable(0.046, 0.042, 0.078, 0.022, red, white, 0.004, 0.002, -0.022, math.pi / 2)
    for s in (-1, 1): m.bar((0.002 + s * 0.018, 0.012, 0.000), (0.002 + s * 0.018, 0.078, 0.000), 0.0040, white, sides=6)
    tent(m, 0.002, 0.034, 0.044, 0.056, 0.044, green, 4)
    for sx in (-1, 1):
        for zz in (0.020, 0.048): m.bar((0.002 + sx * 0.017, 0.010, zz), (0.002 + sx * 0.017, 0.058, zz), 0.0032, white, sides=5)
    # Fence with a gate
    for s in (-1, 1): m.box(0.160, 0.022, 0.005, logs.on("planks"), s * 0.125, 0.010, 0.140)
    for s in (-1, 1): m.box(0.012, 0.044, 0.012, white, s * 0.034, 0.010, 0.140), tent(m, s * 0.034, 0.140, 0.018, 0.054, 0.020, green, 4)
    for x in (-0.170, 0.175): m.tree(x, 0.080, 0.080, 0.010)
    standards(m, 0.062, 0.105)


# --- South Asia, Africa ---

@palace("SouthAsia/palace")
def rajput(m):
    """City Palace of Udaipur: a high pale wall, towers with eight sides, balconies and pavilions with domes along the top"""
    court(m, paint=Paint("paving", (1.02, 0.92, 0.76)))
    wall = Paint("ashlar", (1.10, 0.98, 0.78))
    trim = Paint("plaster", (1.12, 1.06, 0.94))
    def chhatri(x, z, y, r):
        for a in range(4): m.bar((x + (a % 2 - 0.5) * r * 1.3, y, z + (a // 2 - 0.5) * r * 1.3), (x + (a % 2 - 0.5) * r * 1.3, y + r * 1.3, z + (a // 2 - 0.5) * r * 1.3), r * 0.13, trim, sides=4)
        m.lathe([(r * 1.30, y + r * 1.25), (r * 1.30, y + r * 1.36), (r * 0.92, y + r * 1.42)], 8, trim, x, 0, z, smooth=False)
        m.dome(r * 0.92, r * 0.95, y + r * 1.40, trim, 9, x, z, 4 if m.fine else 2, tip=r * 0.3)
        m.lathe([(r * 0.12, y + r * 2.4), (r * 0.16, y + r * 2.6), (0, y + r * 3.0)], 4, GOLD, x, 0, z)
    z = -0.080
    tapered(m, 0.360, 0.120, 0.352, 0.112, FOOT, 0.104, wall.sized(1.3), 0, z, PAVING)
    m.box(0.150, 0.044, 0.090, trim.on("stucco_upper"), 0, 0.104, z - 0.006, top=PAVING)
    if m.fine: m.box(0.362, 0.005, 0.122, trim, 0, 0.099, z, bottom=True, top=PAVING)
    n = 11 if m.fine else 5
    for row, (y0, p) in enumerate(((0.072, Paint("plaster", (0.36, 0.52, 0.62))), (0.040, DARK))):
        for i in range(n):
            x = (i - (n - 1) / 2) * 0.300 / n
            if row == 0 or i % 2: opening(m, x, y0, y0 + 0.022, z + 0.0592, 0.0085, p)
    for s in (-1, 1):
        for x in (0.180, 0.066):
            r = 0.026 if x > 0.1 else 0.019
            m.lathe([(r * 1.10, FOOT), (r, 0.060), (r, 0.122)], 8, wall, s * x, 0, z + 0.056, math.pi / 8, smooth=False)
            m.lathe([(r * 1.22, 0.119), (r * 1.22, 0.125), (0, 0.125)], 8, trim, s * x, 0, z + 0.056, math.pi / 8, smooth=False)
            chhatri(s * x, z + 0.056, 0.125, r * 0.80)
        chhatri(s * 0.120, z - 0.030, 0.104, 0.020)
        # Balcony with a curved roof
        m.box(0.030, 0.026, 0.012, trim, s * 0.122, 0.066, z + 0.064, bottom=True)
        m.vault(0.036, 0.018, 0.092, 0.009, trim, trim, s * 0.122, z + 0.063, 0, 0.002, 4)
    for x, zz in ((-0.052, z + 0.024), (0.052, z + 0.024)): chhatri(x, zz, 0.148, 0.015)
    chhatri(0, z - 0.004, 0.148, 0.027)
    # Gate of three arches in front, elephants would wait here
    for i in (-1, 0, 1): m.arch(0.040, 0.052 if i else 0.062, 0.022, 0.026, 0.038, trim, i * 0.040, 0.010, 0.070, parts=5)
    if m.fine: chhatri(0, 0.070, 0.072, 0.011)
    for s in (-1, 1):
        m.box(0.130, 0.028, 0.008, wall, s * 0.128, 0.010, 0.070)
        m.box(0.090, 0.003, 0.050, LAWN, s * 0.125, 0.010, 0.130)
        m.tree(s * 0.150, 0.125, 0.090, 0.012, kind="palm"), m.tree(s * 0.095, 0.140, 0.055, 0.012)
    m.box(0.036, 0.004, 0.050, MARBLE, 0, 0.010, 0.130, top=Paint("pool", (1, 1, 1)))
    standards(m, 0.070, 0.095, 0.130)


@palace("SubSaharan/palace")
def gidan_rumfa(m):
    """The emir's palace in Kano: clay cubes with horns at the corners, white patterns, a great painted gate in a high wall"""
    court(m, paint=Paint("dirt", (1.12, 0.92, 0.70)))
    clay, white = CLAY, Paint("plaster", (1.08, 1.02, 0.90))
    def horns(x, z, w, d, y, h=0.018):
        for sx in (-1, 1):
            for sz in (-1, 1): m.lathe([(0.0080, y - 0.006), (0.0060, y + h * 0.5), (0, y + h)], 5, clay.shade(1.08), x + sx * (w / 2 - 0.006), 0, z + sz * (d / 2 - 0.006))
    def cube(x, z, w, d, h):
        tapered(m, w * 1.05, d * 1.05, w, d, FOOT, 0.010 + h, clay, x, z, Paint("flat", (0.98, 0.78, 0.56)))
        horns(x, z, w, d, 0.010 + h)
        if m.fine:
            for sx in (-1, 0, 1): m.lathe([(0.0055, 0.004 + h), (0, 0.024 + h)], 4, clay.shade(1.08), x + sx * w * 0.25, 0, z + d / 2 - 0.006)
    def pattern(x, y, z, k):
        """Knots and arches in relief"""
        for a, b in (((-1, 0), (0, 1)), ((0, 1), (1, 0)), ((1, 0), (0, -1)), ((0, -1), (-1, 0)), ((-0.5, 0), (0, 0.5)), ((0, 0.5), (0.5, 0)), ((0.5, 0), (0, -0.5)), ((0, -0.5), (-0.5, 0)))[:8 if m.fine else 0]:
            m.bar((x + a[0] * k, y + a[1] * k, z), (x + b[0] * k, y + b[1] * k, z), 0.0016, white, sides=3)
    for x, z, w, d, h in ((0, -0.100, 0.130, 0.110, 0.108), (-0.110, -0.110, 0.080, 0.086, 0.070), (0.112, -0.104, 0.084, 0.096, 0.076), (-0.150, -0.020, 0.060, 0.056, 0.050), (0.152, -0.016, 0.058, 0.058, 0.054)): cube(x, z, w, d, h)
    m.lathe([(0.034, 0.110), (0.030, 0.128), (0.016, 0.142), (0, 0.146)], 12, white, 0, 0, -0.104)        # the dome over the throne
    m.lathe([(0.004, 0.142), (0.006, 0.150), (0, 0.162)], 5, GOLD, 0, 0, -0.104)
    for x in (-0.034, 0.034): pattern(x, 0.080, -0.0440, 0.018)
    opening(m, 0, 0.010, 0.050, -0.0428, 0.013)
    for i in (-1, 1): opening(m, i * 0.034, 0.020, 0.042, -0.0424, 0.006)
    # Wall with the gate
    for s in (-1, 1):
        m.box(0.160, 0.036, 0.012, clay, s * 0.128, 0.010, 0.080, foot=FOOT)
        n = 8 if m.fine else 0
        for i in range(n): m.lathe([(0.0055, 0.044), (0, 0.058)], 4, clay.shade(1.08), s * (0.056 + i * 0.020), 0, 0.080)
        m.box(0.012, 0.036, 0.230, clay, s * 0.206, 0.010, -0.030, foot=FOOT)
    m.arch(0.090, 0.080, 0.044, 0.030, 0.050, clay.shade(1.04), 0, 0.010, 0.080, parts=5)
    horns(0, 0.080, 0.090, 0.044, 0.090, 0.022)
    for s in (-1, 1): pattern(s * 0.031, 0.058, 0.1034, 0.012)
    if m.fine: m.box(0.090, 0.004, 0.046, white, 0, 0.074, 0.080, bottom=True)
    for x, z in ((-0.080, 0.020), (0.086, 0.030)): m.tree(x, z, 0.080, 0.010)
    for x in (-0.140, 0.140): m.tree(x, 0.140, 0.090, 0.010, kind="palm")
    standards(m, 0.060, 0.125)


# --- Americas, Oceania ---

@palace("America/palace@0")
def governor(m):
    """Governor's Palace of Williamsburg: tall brick house, steep hipped roof with dormers, balustrade and lantern, walled forecourt"""
    court(m, paint=GRAVEL)
    ground, upper = Paint("brick_ground", (0.98, 0.58, 0.46)), Paint("brick_upper", (0.98, 0.58, 0.46))
    brick, white = Paint("brick", (0.92, 0.52, 0.42)), Paint("plaster", (1.10, 1.09, 1.05))
    roof = Paint("slates", (0.60, 0.58, 0.60))
    z = -0.090
    y = block(m, 0, z, 0.170, 0.120, 0.010, 2, ground, upper, 0.038, 0.9)
    cornice(m, 0, z, 0.170, 0.120, y, white)
    m.hip(0.170, 0.120, y + 0.006, 0.056, roof, 0.006, 0, z, top=0.050)
    m.box(0.070, 0.004, 0.030, white, 0, y + 0.050, z)
    if m.fine:
        for s in (1, -1): m.box(0.074, 0.010, 0.0025, white, 0, y + 0.054, z + s * 0.016)
        for x in (-0.046, 0, 0.046):
            m.box(0.016, 0.018, 0.020, white, x, y + 0.016, z + 0.044)
            m.sheet((x - 0.005, y + 0.019, z + 0.0546), (x + 0.005, y + 0.019, z + 0.0546), (x + 0.005, y + 0.031, z + 0.0546), (x - 0.005, y + 0.031, z + 0.0546), DARK, fit=True)
            m.gable(0.020, 0.018, y + 0.034, 0.007, roof, white, 0.002, x, z + 0.044, math.pi / 2, ridge=False)
    m.lathe([(0.014, y + 0.052), (0.014, y + 0.080), (0.017, y + 0.082), (0.013, y + 0.084)], 8, white.on("stucco_ground") if m.fine else white, 0, 0, z, repeat=8, smooth=False)
    m.lathe([(0.013, y + 0.083), (0.010, y + 0.096), (0.004, y + 0.102), (0.003, y + 0.116), (0, y + 0.124)], 8, LEAD, 0, 0, z)
    for s in (-1, 1): m.box(0.018, 0.060, 0.028, brick, s * 0.066, y + 0.006, z - 0.010)
    m.box(0.030, 0.046, 0.006, white, 0, 0.010, z + 0.062)
    m.sheet((-0.008, 0.012, z + 0.0656), (0.008, 0.012, z + 0.0656), (0.008, 0.042, z + 0.0656), (-0.008, 0.042, z + 0.0656), DARK, fit=True)
    m.box(0.044, 0.003, 0.018, white, 0, 0.050, z + 0.066, bottom=True)
    # Two houses at the forecourt
    for s in (-1, 1):
        yy = block(m, s * 0.148, 0.010, 0.056, 0.086, 0.010, 1, ground, upper, 0.036)
        m.gable(0.086, 0.056, yy, 0.036, roof, brick, 0.003, s * 0.148, 0.010, math.pi / 2)
        m.box(0.012, 0.050, 0.012, brick, s * 0.148, yy + 0.010, -0.026)
        m.box(0.110, 0.020, 0.006, brick, s * 0.078, 0.010, 0.078)
        for x in (0.022, 0.134): m.box(0.010, 0.030, 0.010, brick, s * x, 0.010, 0.078), m.lathe([(0.004, 0.040), (0.006, 0.046), (0, 0.052)], 6, white, s * x, 0, 0.078)
        m.box(0.066, 0.003, 0.060, LAWN, s * 0.066, 0.010, 0.030)
        m.tree(s * 0.080, 0.140, 0.080, 0.010), m.tree(s * 0.170, 0.120, 0.070, 0.010), m.tree(s * 0.130, -0.120, 0.085, 0.010)
    standards(m, 0.036, 0.100)


MODELS["America/palace@4"] = cultures.capitol


@palace("Mesoamerica/palace")
def palenque(m):
    """The palace of Palenque: galleries with slanting roofs around courts on a broad platform, and its tower of four storeys"""
    court(m, paint=Paint("paving", (1.02, 0.98, 0.88)))
    stone, red = Paint("ashlar", (1.06, 1.0, 0.86)), Paint("plaster", (0.86, 0.36, 0.26))
    white = Paint("plaster", (1.10, 1.06, 0.94))
    tapered(m, 0.410, 0.310, 0.394, 0.292, FOOT, 0.026, stone, 0, -0.034, PAVING)
    tapered(m, 0.374, 0.272, 0.360, 0.258, 0.026, 0.046, stone.shade(1.03), 0, -0.036, PAVING)
    m.stairs(0.150, 0, 0.010, 0.046, 0.166, 0.092, stone.shade(1.08), 8)
    y = 0.046
    def gallery(x, z, w, d, front=True):
        """Doors between piers, a leaning roof with a comb"""
        m.box(w, 0.034, d, white, x, y, z)
        n = max(2, int(w / 0.030))
        if front:
            for i in range(n if m.fine else 3): opening(m, x + (i - ((n if m.fine else 3) - 1) / 2) * w / (n if m.fine else 3), y, y + 0.026, z + d / 2 + 0.0006, w / (n if m.fine else 3) * 0.30, DARK, False)
        m.box(w + 0.006, 0.004, d + 0.006, red, x, y + 0.034, z, bottom=True)
        tapered(m, w + 0.004, d + 0.004, w - 0.016, d * 0.42, y + 0.038, y + 0.058, red.shade(1.06), x, z, white)
        if m.fine: m.box(w * 0.8, 0.012, 0.004, white, x, y + 0.058, z)
    gallery(0, 0.060, 0.330, 0.036); gallery(0, -0.140, 0.330, 0.036)
    for x in (-0.150, 0.150):
        with m.at(x, -0.040, 0, math.pi / 2 if x > 0 else -math.pi / 2): gallery(0, 0, 0.150, 0.036)
    gallery(-0.014, -0.040, 0.030, 0.150, False)
    # Tower
    tx, tz = 0.064, -0.050
    for i in range(4):
        w = 0.058 - i * 0.004
        yy = y + i * 0.036
        m.box(w, 0.032, w, white, tx, yy, tz)
        for k in range(4):
            with m.at(tx, tz, 0, k * math.pi / 2): opening(m, 0, yy + 0.006, yy + 0.028, w / 2 + 0.0006, 0.010, DARK, False)
        m.box(w + 0.008, 0.004, w + 0.008, red, tx, yy + 0.032, tz, bottom=True)
    tapered(m, 0.050, 0.050, 0.018, 0.018, y + 0.144, y + 0.166, red, tx, tz, white)
    m.lathe([(0.004, y + 0.166), (0.006, y + 0.172), (0, y + 0.182)], 5, GOLD, tx, 0, tz)
    if m.fine:
        for s in (-1, 1): m.lathe([(0.008, 0.046), (0.010, 0.056), (0.007, 0.057)], 6, stone, s * 0.086, 0, 0.088), m.lathe([(0.006, 0.056), (0.004, 0.066), (0, 0.074)], 5, Paint("cloth", (1.2, 0.6, 0.2)), s * 0.086, 0, 0.088)
    for x, z in ((-0.190, 0.140), (0.185, 0.145)): m.tree(x, z, 0.110, 0.010, kind="palm")
    standards(m, 0.095, 0.130)


@palace("Andes/palace")
def kancha(m):
    """Court of an Inca ruler: walls of fitted stone with leaning doorways, high thatched halls around a square, terraces with gold"""
    court(m, paint=Paint("paving", (0.98, 0.94, 0.84)))
    stone = Paint("ashlar", (0.86, 0.82, 0.76))
    thatch = Paint("thatch", (1.02, 0.84, 0.52))
    def trapeze(x, y0, y1, z, half, paint=DARK): m.face([(x - half, y0, z), (x + half, y0, z), (x + half * 0.72, y1, z), (x - half * 0.72, y1, z)], [(0, 0), (.02, 0), (.02, 1), (0, 1)], paint, (0, 0, 1))
    m.box(0.400, 0.024, 0.250, stone.sized(1.3), 0, 0.010, -0.060, foot=FOOT, top=PAVING)
    y = 0.034
    def hall(x, z, w, d, h, rise, turn=0.0, doors=3):
        with m.at(x, z, 0, turn):
            tapered(m, w * 1.02, d * 1.04, w, d, y, y + h, stone)
            m.gable(w - 0.004, d - 0.004, y + h, rise, thatch, stone, 0.012, thick=0.009)
            m.box(w * 0.98, 0.006, d + 0.003, GOLD, 0, y + h - 0.012, 0)
            for i in range(doors): trapeze((i - (doors - 1) / 2) * w / doors, y, y + h * 0.72, d / 2 + 0.0024, 0.009)
            if m.fine:
                for i in range(doors - 1): trapeze((i - (doors - 2) / 2) * w / doors, y + h * 0.38, y + h * 0.68, d / 2 + 0.0022, 0.0045, stone.shade(0.55))
    hall(0, -0.130, 0.250, 0.068, 0.056, 0.060, doors=5)
    hall(-0.150, -0.036, 0.120, 0.058, 0.044, 0.046, math.pi / 2)
    hall(0.150, -0.036, 0.120, 0.058, 0.044, 0.046, -math.pi / 2)
    # Outer wall with the gate, one step lower than the halls
    for s in (-1, 1):
        m.box(0.150, 0.030, 0.012, stone, s * 0.112, y, 0.056)
        for i in range(4 if m.fine else 0): trapeze(s * (0.060 + i * 0.034), y + 0.008, y + 0.022, 0.0626, 0.005, stone.shade(0.55))
    for s in (-1, 1): m.box(0.022, 0.054, 0.022, stone.shade(1.05), s * 0.028, y, 0.056)
    m.box(0.086, 0.010, 0.026, stone.shade(1.08), 0, y + 0.054, 0.056, bottom=True)
    m.box(0.040, 0.004, 0.028, GOLD, 0, y + 0.057, 0.056)
    m.stairs(0.050, 0, 0.010, y, 0.096, 0.068, stone.shade(1.05), 4)
    m.lathe([(0.018, y), (0.018, y + 0.008), (0.014, y + 0.008), (0.014, y + 0.005)], 8, stone, 0, 0, -0.030, smooth=False)
    m.lathe([(0.0135, y + 0.0055), (0, y + 0.0056)], 8, Paint("pool", (1, 1, 1)), 0, 0, -0.030)
    # Terraces of maize, some of it of gold
    for s in (-1, 1):
        m.box(0.150, 0.010, 0.040, stone, s * 0.122, 0.010, 0.106, top=Paint("crops", (1.0, 1.05, 0.9)))
        if m.fine:
            for i in range(7): m.lathe([(0.0022, 0.020), (0.0034, 0.030), (0, 0.040)], 4, GOLD, s * (0.056 + i * 0.022), 0, 0.106)
    standards(m, 0.056, 0.150)


@palace("Oceania/palace")
def chief(m):
    """House of a high chief: a great thatched hall on a tiered platform of basalt, carved posts, a fence, drums"""
    court(m, paint=Paint("dirt", (1.18, 1.08, 0.88)))
    rock, wood = Paint("rubble", (0.62, 0.60, 0.60)), Paint("planks", (0.66, 0.40, 0.24))
    tapered(m, 0.330, 0.230, 0.316, 0.216, FOOT, 0.030, rock, 0, -0.056, Paint("paving", (0.90, 0.88, 0.84)))
    tapered(m, 0.270, 0.166, 0.260, 0.156, 0.030, 0.056, rock.shade(1.08), 0, -0.066, Paint("paving", (0.94, 0.90, 0.84)))
    m.stairs(0.060, 0, 0.010, 0.056, 0.100, 0.012, rock.shade(1.2), 6)
    with m.at(0, -0.068, 0.056): cultures.fale(m, 0.215, 0.115, 0.038, 0.112, open_=True, paint=Paint("thatch", (1.02, 0.86, 0.58)))
    for s in (-1, 1):
        for x in (0.052, 0.112):        # carved figures guard the stairs
            m.lathe([(0.0070, 0.030), (0.0080, 0.050), (0.0050, 0.054), (0.0085, 0.066), (0.0060, 0.078), (0, 0.080)], 6, wood, s * x, 0, 0.034)
            if m.fine: m.box(0.010, 0.003, 0.003, Paint("plaster", (1.1, 1.05, 0.9)), s * x, 0.066, 0.042)
        n = 9 if m.fine else 4
        for i in range(n): m.bar((s * (0.052 + i * 0.150 / n), 0.0, 0.140), (s * (0.052 + i * 0.150 / n), 0.040, 0.140), 0.0032, wood, 0.0012, 4)
        m.bar((s * 0.050, 0.026, 0.140), (s * 0.200, 0.026, 0.140), 0.0022, wood, sides=3)
        m.lathe([(0.009, 0.056), (0.011, 0.076), (0.011, 0.080), (0, 0.080)], 8, wood.shade(0.8), s * 0.090, 0, 0.000)
        m.tree(s * 0.190, 0.060, 0.140, 0.010, kind="palm"), m.tree(s * 0.185, -0.140, 0.150, 0.010, kind="palm")
    standards(m, 0.036, 0.110)


@palace("Oceania/palace@4")
def iolani(m):
    """ʻIolani Palace, 43 by 30 m: verandas on two floors all around, four corner towers and two in the middle"""
    court(m, paint=Paint("garden", (1.05, 1.10, 1.0)))
    cream, trim = Paint("stucco_upper", (1.06, 0.98, 0.84)), Paint("plaster", (1.10, 1.08, 1.02))
    roof = Paint("slates", (0.54, 0.58, 0.64))
    z, w, d = -0.070, 0.250, 0.160
    m.box(w + 0.030, 0.018, d + 0.030, trim.on("ashlar"), 0, 0.010, z, foot=FOOT)
    y = block(m, 0, z, w - 0.030, d - 0.030, 0.028, 2, cream.on("stucco_ground"), cream, 0.038, 0.8)
    for level in (0, 1):
        yy = 0.028 + level * 0.038
        for s in (-1, 1):
            m.colonnade(-w / 2 + 0.022, z + s * d / 2, w / 2 - 0.022, z + s * d / 2, 10 if m.fine else 5, yy, 0.034, 0.0030, trim, 5, capital=False)
            m.colonnade(s * w / 2, z - d / 2 + 0.022, s * w / 2, z + d / 2 - 0.022, 6 if m.fine else 3, yy, 0.034, 0.0030, trim, 5, capital=False)
        m.box(w + 0.012, 0.005, d + 0.012, trim, 0, yy + 0.034, z, bottom=True)
    m.box(w + 0.004, 0.010, d + 0.004, trim, 0, y - 0.001, z, top=LEAD)
    y += 0.008
    m.hip(w * 0.60, d * 0.56, y, 0.026, roof, 0.0, 0, z, top=0.040)
    def tower(x, zz, ww, top):
        m.box(ww, top - 0.010, ww, cream.on("stucco_upper"), x, 0.010, zz)
        m.box(ww + 0.006, 0.005, ww + 0.006, trim, x, top, zz, bottom=True)
        m.lathe([(ww * 0.70, top + 0.005), (ww * 0.60, top + 0.016), (ww * 0.40, top + 0.030), (ww * 0.38, top + 0.032)], 4, roof, x, 0, zz, math.pi / 4, fit=True, smooth=False)
        m.box(ww * 0.54, 0.0035, ww * 0.54, trim, x, top + 0.031, zz)
        m.bar((x, top + 0.034, zz), (x, top + 0.052, zz), 0.0014, GOLD, sides=3)
    for sx in (-1, 1):
        for sz in (-1, 1): tower(sx * w / 2, z + sz * d / 2, 0.034, 0.124)
    tower(0, z + d / 2, 0.044, 0.146); tower(0, z - d / 2, 0.044, 0.146)
    opening(m, 0, 0.028, 0.058, z + d / 2 + 0.0228, 0.010)
    m.stairs(0.056, 0, 0.010, 0.028, z + d / 2 + 0.062, z + d / 2 + 0.022, trim, 5)
    m.lathe([(0.030, 0.010), (0.030, 0.012), (0, 0.012)], 12, PAVING, 0, 0, 0.140, smooth=False)
    m.box(0.036, 0.0025, 0.110, GRAVEL, 0, 0.010, 0.118)
    for s in (-1, 1): m.tree(s * 0.180, 0.110, 0.150, 0.010, kind="palm"), m.tree(s * 0.105, 0.150, 0.140, 0.010, kind="palm"), m.tree(s * 0.185, -0.130, 0.090, 0.010)
    m.flag(0, 0.180, z, 0.090, 0.060)
    standards(m, 0.052, 0.085, 0.120)


@palace("common/podium")
def podium(m):
    """What a palace stands on in its city: two broad steps of stone, 0.5 by 0.44, stretched to measure"""
    stone = Paint("ashlar", (1.06, 1.0, 0.90))
    m.box(0.500, 0.022, 0.440, stone.shade(0.94), foot=-0.12, top=PAVING)
    m.box(0.468, 0.022, 0.408, stone, 0, 0.022, 0, top=PAVING)
    m.stairs(0.150, 0, 0, 0.044, 0.262, 0.204, stone.shade(1.06), 5)
    if m.fine:
        for s in (-1, 1): m.box(0.014, 0.034, 0.066, stone.shade(1.08), s * 0.082, 0, 0.232)


# The first halls of the north are seats of power until there is a real palace
for _culture in ("EastAsia", "Steppe", "NorthAmerica", "NorthEurope", "EastEurope"): MODELS[_culture + "/palace"] = cultures.MODELS[_culture + "/centre"]
