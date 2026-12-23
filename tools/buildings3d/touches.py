"""Landmarks of particular cities, as types: what makes people recognise a place. Also small things any town may have. See CityTraits.json."""
import functools
import math
from mesh import Model, Paint, STOREY, FOOT, WALL, ROOF, NATION1, NATION2
import cultures
import houses
import roman
from cultures import (BLUE, BRICK, COPPER, GREY, GREYTILE, IMPERIAL, JADE, LEAD, SAND, SLATE, THATCH, TURQUOISE, VERMILION, WHITE, balustrade, cathedral, hall, minaret, onion, rose, round_tower, shikhara, spire)
from houses import DARK, TIMBER
from roman import BRONZE, FLUTED, GOLD, MARBLE, PAVING, TERRACOTTA, figure
from wonders import LAWN, POOL, LIMESTONE, STEEL, opening, person, tapered

MODELS = {}


def touch(name):
    def register(make):
        MODELS["touch/" + name] = make
        return make
    return register


def scaled(make, k, *args):
    def smaller(m):
        with m.at(0, 0, 0, 0, k): make(m, *args)
    return smaller


GRASS = LAWN
RED = Paint("brick", (0.96, 0.50, 0.40))
PINK = Paint("ashlar", (0.98, 0.60, 0.46))
STONE = Paint("ashlar", (1.0, 0.94, 0.82))

# --- types that exist already, smaller ---
MODELS["touch/pagoda"] = scaled(cultures.pagoda, 1.0)
MODELS["touch/ziggurat"] = scaled(cultures.ziggurat, 0.62)
MODELS["touch/clay-mosque"] = scaled(cultures.sahel_mosque, 0.62)
MODELS["touch/step-pyramid"] = scaled(cultures.step_pyramid, 0.60)
MODELS["touch/marae"] = scaled(cultures.heiau, 1.3)
MODELS["touch/church"] = scaled(cathedral, 0.62)
MODELS["touch/onion-church"] = scaled(cultures.onion_cathedral, 0.70)
MODELS["touch/obelisk"] = scaled(cultures.obelisk, 1.5)


@touch("campanile")
def campanile(m):
    brick = Paint("brick", (1.0, 0.62, 0.50))
    m.box(0.090, 0.006, 0.090, PAVING, foot=FOOT)
    m.box(0.042, 0.230, 0.042, brick, 0, 0.006, 0)
    for k in range(4 if m.fine else 0):
        with m.at(turn=k * math.pi / 2):
            for x in (-0.012, 0, 0.012): m.box(0.004, 0.215, 0.003, brick.shade(1.12), x, 0.010, 0.0215)
    m.box(0.050, 0.008, 0.050, MARBLE, 0, 0.234, 0, bottom=True)
    m.box(0.042, 0.040, 0.042, MARBLE.on("plaster"), 0, 0.242, 0)
    for k in range(4):
        with m.at(turn=k * math.pi / 2):
            for x in (-0.011, 0.0, 0.011): opening(m, x, 0.246, 0.274, 0.0215, 0.004)
    m.box(0.048, 0.022, 0.048, brick, 0, 0.282, 0)
    tapered(m, 0.046, 0.046, 0.002, 0.002, 0.304, 0.380, COPPER.on("sheet"))
    m.lathe([(0.004, 0.378), (0.005, 0.390), (0, 0.402)], 6, GOLD)


@touch("belfry")
def belfry(m):
    """Town hall with a tall tower, as in the towns around the North Sea"""
    stone, roof = Paint("gothic", (1.0, 0.86, 0.72)), SLATE.on("slates")
    m.box(0.200, 0.006, 0.120, PAVING, 0, 0, 0.010, foot=FOOT)
    for y in (0.006, 0.040): m.walls(m.ring(0.170, 0.064, 0, -0.010), y, y + 0.034, stone, 0.45)
    m.gable(0.170, 0.064, 0.074, 0.048, roof, STONE, 0.004, 0, -0.010)
    m.box(0.040, 0.170, 0.040, STONE, 0, 0.006, 0.012)
    for k in range(4):
        with m.at(0, 0.012, 0, k * math.pi / 2):
            for x in (-0.009, 0.009): opening(m, x, 0.128, 0.162, 0.0205, 0.005)
    m.box(0.046, 0.007, 0.046, STONE.shade(1.06), 0, 0.174, 0.012, bottom=True)
    for a in (-1, 1):
        for b in (-1, 1): m.lathe([(0.005, 0.176), (0.005, 0.192), (0, 0.212)], 6, STONE, a * 0.019, 0, 0.012 + b * 0.019)
    m.lathe([(0.017, 0.180), (0.015, 0.212), (0.018, 0.214)], 8, STONE, 0, 0, 0.012)
    m.lathe([(0.018, 0.213), (0.006, 0.256), (0, 0.292)], 8, roof, 0, 0, 0.012)
    m.lathe([(0.003, 0.288), (0.004, 0.298), (0, 0.306)], 5, GOLD, 0, 0, 0.012)


@touch("clock-tower")
def clock_tower(m):
    stone = Paint("brick", (1.0, 0.72, 0.56))
    m.box(0.080, 0.008, 0.080, PAVING, foot=FOOT)
    m.box(0.040, 0.170, 0.040, stone, 0, 0.008, 0)
    m.box(0.046, 0.044, 0.046, STONE, 0, 0.176, 0, bottom=True)
    for k in range(4):
        with m.at(turn=k * math.pi / 2):
            m.face([(math.sin(-i * math.pi / 6) * 0.017, 0.198 + math.cos(i * math.pi / 6) * 0.017, 0.0236) for i in range(12)], [(0.01, .5)] * 12, WHITE)
            m.box(0.0018, 0.012, 0.0006, DARK, 0, 0.198, 0.0240)
            m.box(0.008, 0.0018, 0.0006, DARK, 0.004, 0.198, 0.0240)
            opening(m, 0, 0.008, 0.036, 0.0206, 0.008)
    m.lathe([(0.022, 0.220), (0.016, 0.240), (0.016, 0.244)], 8, STONE)
    m.dome(0.017, 0.022, 0.244, COPPER, 10, rings=4, tip=0.016)


@touch("dome-church")
def dome_church(m):
    wall, lead = Paint("stucco_ground", (1.06, 1.0, 0.90)), Paint("tiles", (0.96, 0.56, 0.42))
    m.box(0.230, 0.008, 0.270, PAVING, foot=FOOT)
    m.walls(m.ring(0.090, 0.210), 0.008, 0.070, wall, 0.9)
    m.gable(0.210, 0.090, 0.070, 0.026, lead, wall, 0.004, turn=math.pi / 2)
    m.walls(m.ring(0.190, 0.070, 0, -0.045), 0.008, 0.070, wall, 0.9)
    m.gable(0.190, 0.070, 0.070, 0.024, lead, wall, 0.004, 0, -0.045)
    m.lathe([(0.052, 0.066), (0.052, 0.124), (0.056, 0.126)], 8, wall, 0, 0, -0.045, repeat=8, smooth=False, turn=math.pi / 8)
    m.lathe([(0.055, 0.126), (0.051, 0.152), (0.040, 0.178), (0.022, 0.197), (0.010, 0.202)], 8, lead, 0, 0, -0.045, smooth=False, turn=math.pi / 8)
    m.lathe([(0.010, 0.200), (0.010, 0.220), (0.013, 0.222), (0, 0.244)], 8, MARBLE, 0, 0, -0.045)
    m.box(0.096, 0.082, 0.008, MARBLE.on("plaster"), 0, 0.008, 0.106)
    opening(m, 0, 0.008, 0.044, 0.1106, 0.010)
    for s in (-1, 1): opening(m, s * 0.030, 0.008, 0.034, 0.1106, 0.007)
    m.box(0.030, 0.150, 0.030, wall, 0.078, 0.008, 0.075)
    tapered(m, 0.034, 0.034, 0.002, 0.002, 0.158, 0.186, lead, 0.078, 0.075)


@touch("arch")
def triumphal_arch(m):
    m.box(0.200, 0.004, 0.130, PAVING, foot=FOOT)
    m.arch(0.120, 0.086, 0.044, 0.040, 0.062, STONE, 0, 0.004, 0)
    m.box(0.128, 0.008, 0.052, STONE.shade(1.06), 0, 0.088, 0, bottom=True)
    m.box(0.112, 0.024, 0.040, STONE, 0, 0.096, 0)
    if m.fine:
        for s in (-1, 1):
            for t in (-1, 1): m.box(0.020, 0.030, 0.004, STONE.shade(0.86), s * 0.041, 0.030, t * 0.023)


@touch("circus")
def circus(m):
    """Race track with seats around it"""
    a, b, n = 0.180, 0.062, 7
    m.box(0.360, 0.003, 0.150, Paint("dirt", (1.2, 1.08, 0.88)), foot=FOOT)
    def around(k):
        points = []
        for s in (1, -1):
            for i in range(n + 1):
                t = -math.pi / 2 + math.pi * i / n
                points.append((s * (a - b + math.cos(t) * b * k), s * math.sin(t) * b * k))
        return points
    for k, (outer, inner, y) in enumerate(((1.0, 0.86, 0.034), (0.86, 0.72, 0.022))):
        o, i_ = around(outer), around(inner)
        count = len(o)
        for i in range(count):
            j = (i + 1) % count
            if k == 0: m.sheet((o[j][0], FOOT, o[j][1]), (o[i][0], FOOT, o[i][1]), (o[i][0], y, o[i][1]), (o[j][0], y, o[j][1]), Paint("arcade", (1.0, 0.90, 0.72)), length=None)
            m.sheet((o[j][0], y, o[j][1]), (o[i][0], y, o[i][1]), (i_[i][0], y - 0.012, i_[i][1]), (i_[j][0], y - 0.012, i_[j][1]), MARBLE.on("ashlar").shade(1.0 - 0.06 * k))
    m.box(0.200, 0.008, 0.010, MARBLE, 0, 0.003, 0)
    for x in (-0.050, 0.030): m.lathe([(0.0034, 0.010), (0.0022, 0.044), (0, 0.050)], 4, LIMESTONE, x, 0, 0)


@touch("rock-temple")
def rock_temple(m):
    """Temple on a walled height; the hill itself has to be there"""
    m.box(0.250, 0.050, 0.200, Paint("rubble", (1.0, 0.94, 0.82), scale=1.3), 0, 0, 0, foot=-0.12, top=Paint("dirt", (1.12, 1.06, 0.92)))
    with m.at(-0.030, -0.020, 0.050):
        m.steps(0.130, 0.090, 3, 0.004, 0.005, MARBLE)
        for s in (-1, 1):
            m.colonnade(-0.056, s * 0.036, 0.056, s * 0.036, 11, 0.012, 0.046, 0.0044, FLUTED, 6)
            m.colonnade(s * 0.056, 0.036, s * 0.056, -0.036, 6, 0.012, 0.046, 0.0044, FLUTED, 6, ends=False)
        m.box(0.086, 0.046, 0.046, MARBLE.shade(0.88), 0, 0.012, 0)
        m.box(0.124, 0.010, 0.084, MARBLE, 0, 0.058, 0, bottom=True)
        m.gable(0.126, 0.086, 0.068, 0.018, TERRACOTTA, MARBLE, 0.004, thick=0.004)
    m.box(0.040, 0.026, 0.026, MARBLE, 0.080, 0.050, -0.055)
    m.gable(0.044, 0.030, 0.076, 0.009, TERRACOTTA, MARBLE, 0.003, 0.080, -0.055)
    m.stairs(0.030, 0.075, 0.0, 0.050, 0.150, 0.098, STONE, 8)
    person(m, 0.060, 0.050, 0.020, 0.044, BRONZE)


@touch("castle")
def castle(m):
    """On top of a hill"""
    stone, cap = Paint("rubble", (0.96, 0.92, 0.86)), SLATE.on("slates")
    m.walls(m.ring(0.190, 0.150), 0, 0.050, stone, below=0.12)
    m.walls(m.ring(0.180, 0.140)[::-1], 0.020, 0.050, stone)
    m.cover(m.ring(0.190, 0.150), 0.022, Paint("dirt", (1, 0.96, 0.86)))
    if m.fine: roman.merlons(m, 0.190, 0.150, 0.050, stone, 12, 10, 0.008, 0.008)
    m.box(0.070, 0.090, 0.060, stone.shade(1.06), -0.030, 0.022, -0.030)
    m.gable(0.070, 0.060, 0.112, 0.036, cap, stone, 0.004, -0.030, -0.030)
    m.box(0.050, 0.060, 0.044, stone.shade(1.02), 0.048, 0.022, -0.034)
    m.gable(0.050, 0.044, 0.082, 0.028, cap, stone, 0.004, 0.048, -0.034)
    for x, z, h in ((-0.095, 0.075, 0.080), (0.095, 0.075, 0.080), (-0.095, -0.075, 0.092), (0.095, -0.075, 0.086), (0.012, -0.060, 0.150)):
        m.lathe([(0.017, -0.10), (0.016, h)], 9, stone, x, 0, z)
        m.lathe([(0.020, h), (0, h + 0.044)], 9, cap, x, 0, z)
    m.box(0.034, 0.066, 0.022, stone, 0, 0, 0.078, foot=-0.10)
    opening(m, 0, 0.002, 0.032, 0.0896, 0.009)


@touch("fort")
def fort(m):
    """On top of a hill, outside of slate-roofed Europe: battlements, round towers, flat roofs"""
    stone, floor = Paint("ashlar", (1.0, 0.84, 0.64)), Paint("stucco_ground", (1.02, 0.90, 0.72))
    m.walls(m.ring(0.200, 0.150), 0, 0.056, stone, below=0.12)
    m.walls(m.ring(0.188, 0.138)[::-1], 0.022, 0.056, stone)
    m.cover(m.ring(0.200, 0.150), 0.024, floor)
    if m.fine: roman.merlons(m, 0.200, 0.150, 0.056, stone, 12, 9, 0.008, 0.009)
    for x, z, h in ((-0.100, 0.075, 0.074), (0.100, 0.075, 0.074), (-0.100, -0.075, 0.084), (0.100, -0.075, 0.084)):
        m.lathe([(0.022, -0.10), (0.019, h), (0.022, h + 0.003), (0.022, h + 0.012), (0.018, h + 0.012), (0.018, h + 0.005), (0, h + 0.005)], 10, stone, x, 0, z, smooth=False)
    m.box(0.076, 0.082, 0.062, stone.shade(1.05), -0.022, 0.024, -0.030, top=floor)
    with m.at(-0.022, 0, -0.030): roman.merlons(m, 0.076, 0.062, 0.106, stone, 6, 5, 0.007, 0.009)
    m.box(0.036, 0.116, 0.036, stone.shade(1.02), 0.036, 0.024, -0.036, top=floor)
    with m.at(0.036, 0, -0.036): roman.merlons(m, 0.036, 0.036, 0.140, stone, 4, 4, 0.006, 0.009)
    m.box(0.050, 0.074, 0.024, stone, 0, 0, 0.078, top=floor, foot=-0.10)
    opening(m, 0, 0.002, 0.036, 0.0906, 0.010)


@touch("citadel")
def citadel(m):
    """Red walls around a palace"""
    m.walls(m.ring(0.250, 0.190), 0, 0.046, RED, below=0.07)
    m.walls(m.ring(0.240, 0.180)[::-1], 0, 0.046, RED)
    m.cover(m.ring(0.250, 0.190), 0.006, PAVING)
    roman.merlons(m, 0.250, 0.190, 0.046, RED, 16, 12, 0.008, 0.009)
    for x, z in ((-0.125, 0.095), (0.125, 0.095), (-0.125, -0.095), (0.125, -0.095)):
        m.lathe([(0.018, FOOT), (0.016, 0.070), (0.019, 0.072), (0.019, 0.078)], 8, RED, x, 0, z)
        m.dome(0.016, 0.018, 0.078, WHITE, 8, x, z, 4, 0.008)
    m.box(0.060, 0.066, 0.026, RED, 0, 0, 0.096, foot=FOOT)
    opening(m, 0, 0, 0.040, 0.1096, 0.012)
    for s in (-1, 1): m.dome(0.009, 0.012, 0.066, WHITE, 8, s * 0.024, 0.096, 3, 0.005)
    m.walls(m.ring(0.110, 0.060, 0, -0.030), 0.006, 0.046, Paint("stucco_ground", (1.08, 1.02, 0.94)), 0.8)
    m.cover(m.ring(0.116, 0.066, 0, -0.030), 0.047, MARBLE)
    for x, r in ((0, 0.021), (-0.036, 0.013), (0.036, 0.013)): m.dome(r, r * 1.1, 0.047, WHITE, 10, x, -0.030, 4, 0.006)


@touch("torii")
def torii(m):
    red = Paint("plaster", (0.96, 0.30, 0.20))
    m.box(0.060, 0.003, 0.260, Paint("paving", (1, 1, 0.96)), foot=FOOT)
    for z, k in ((0.110, 1.0), (0.060, 0.8), (0.020, 0.7)):
        for s in (-1, 1): m.bar((s * 0.030 * k, 0, z), (s * 0.026 * k, 0.076 * k, z), 0.0050 * k, red, 0.0042 * k, 6)
        m.box(0.092 * k, 0.008 * k, 0.011, red, 0, 0.074 * k, z, bottom=True)
        m.box(0.098 * k, 0.003, 0.014, DARK, 0, 0.082 * k, z)
        m.box(0.070 * k, 0.005 * k, 0.007, red, 0, 0.056 * k, z, bottom=True)
    hall(m, 0.090, 0.060, 0.030, 0.034, Paint("shingles", (0.62, 0.50, 0.42)), 0, -0.080, 0.003, bays=3, over=0.014)
    for x, z in ((-0.070, 0.050), (0.074, 0.030), (-0.074, -0.060), (0.076, -0.090)): m.tree(x, z, 0.085, kind="pine")


@touch("palace-court")
def palace_court(m):
    """Walled palace on an axis: gate, court, great hall"""
    m.box(0.240, 0.006, 0.300, PAVING, foot=FOOT)
    for s in (-1, 1):
        m.box(0.008, 0.026, 0.300, VERMILION, s * 0.116, 0.004, 0)
        m.gable(0.300, 0.012, 0.030, 0.006, GREYTILE, VERMILION, 0.002, s * 0.116, 0, math.pi / 2, ridge=False)
    m.box(0.240, 0.026, 0.008, VERMILION, 0, 0.004, -0.146)
    for s in (-1, 1): m.box(0.086, 0.026, 0.008, VERMILION, s * 0.077, 0.004, 0.146)
    hall(m, 0.070, 0.030, 0.026, 0.022, GREYTILE, 0, 0.144, 0.006, bays=3, double=True, over=0.009)
    m.box(0.150, 0.012, 0.090, MARBLE, 0, 0.006, -0.060, top=PAVING)
    hall(m, 0.120, 0.058, 0.030, 0.038, GREYTILE, 0, -0.064, 0.018, bays=7, double=True, over=0.013)
    m.stairs(0.030, 0, 0.006, 0.018, 0.004, -0.014, MARBLE, 4)
    for s in (-1, 1):
        with m.at(s * 0.088, 0.050, 0.006, -s * math.pi / 2): hall(m, 0.080, 0.024, 0.020, 0.016, GREYTILE, bays=4, over=0.006)


@touch("stupa")
def stupa(m):
    gold = Paint("metal", (1.06, 0.82, 0.36))
    m.box(0.170, 0.010, 0.170, WHITE.on("plaster"), foot=FOOT, top=PAVING)
    m.box(0.130, 0.012, 0.130, WHITE.on("plaster"), 0, 0.010, 0)
    m.lathe([(0.056, 0.022), (0.056, 0.030), (0.050, 0.032), (0.047, 0.056), (0.034, 0.078), (0.018, 0.088)], 16, WHITE.on("plaster"))
    m.box(0.026, 0.016, 0.026, gold, 0, 0.086, 0)
    m.lathe([(0.013, 0.102), (0.003, 0.156), (0.006, 0.158), (0, 0.176)], 8, gold)
    for a in (-1, 1):
        for b in (-1, 1): m.lathe([(0.012, 0.010), (0.012, 0.018), (0.008, 0.030), (0.002, 0.046), (0, 0.056)], 8, WHITE.on("plaster"), a * 0.070, 0, b * 0.070)


@touch("spired-stupa")
def spired_stupa(m):
    """Slender bell with a lotus-bud top, in rows of lesser ones"""
    brick = Paint("ashlar", (0.94, 0.78, 0.66))
    m.box(0.210, 0.010, 0.170, brick, foot=FOOT, top=PAVING)
    m.steps(0.110, 0.110, 4, 0.010, 0.010, brick, 0, 0, 0.010)
    m.lathe([(0.026, 0.050), (0.022, 0.080), (0.026, 0.094), (0.018, 0.118), (0.007, 0.130), (0.010, 0.142), (0.002, 0.190), (0, 0.206)], 10, WHITE.on("plaster").shade(0.96))
    for x in (-0.085, 0.085):
        for z in (-0.060, 0, 0.060): m.lathe([(0.013, 0.010), (0.011, 0.034), (0.013, 0.042), (0.004, 0.062), (0, 0.090)], 7, brick.on("plaster"), x, 0, z)


@touch("gate-tower")
def gopuram(m):
    """Tapering tower crowded with figures over a temple gate, and the temple behind"""
    m.box(0.190, 0.006, 0.250, PAVING, foot=FOOT)
    for s in (-1, 1): m.box(0.006, 0.030, 0.240, PINK, s * 0.090, 0.004, 0)
    m.box(0.186, 0.030, 0.006, PINK, 0, 0.004, -0.120)
    colours = [(1.0, 0.72, 0.42), (0.62, 0.80, 0.86), (0.98, 0.56, 0.48), (0.86, 0.86, 0.52), (0.98, 0.78, 0.60), (0.66, 0.78, 0.62)]
    y, w, d = 0.006, 0.096, 0.056
    m.box(w, 0.032, d, STONE, 0, y, 0.100)
    opening(m, 0, y, y + 0.026, 0.1286, 0.009, DARK, False)
    y += 0.032
    for i in range(6):
        a, b = w * (0.94 - i * 0.090), d * (0.92 - i * 0.085)
        m.box(a, 0.022, b, Paint("stucco_ground", colours[i]), 0, y, 0.100)
        m.box(a + 0.006, 0.004, b + 0.006, STONE.shade(1.05), 0, y + 0.020, 0.100, bottom=True)
        y += 0.023
    m.vault(w * 0.46, d * 0.40, y, 0.018, GOLD.on("plaster"), STONE, 0, 0.100)
    shikhara(m, 0, -0.050, 0.030, 0.100, 0.034, PINK)
    m.box(0.074, 0.030, 0.090, PINK, 0, 0.006, -0.040)


@touch("ghats")
def ghats(m):
    """Broad steps down to the water with small shrines; the water is in front"""
    stone = Paint("ashlar", (1.0, 0.82, 0.62))
    for i in range(6): m.box(0.360, 0.011, 0.020, stone.shade(0.94 + 0.03 * (i % 2)), 0, 0.055 - i * 0.011 - 0.011, -0.060 + i * 0.020, foot=-0.12)
    m.box(0.360, 0.012, 0.070, stone, 0, 0.043, -0.100, foot=-0.12, top=PAVING)
    for x, h in ((-0.130, 0.085), (0.010, 0.120), (0.120, 0.070)): shikhara(m, x, -0.100, 0.018, h, 0.055, PINK)
    for i in range(5):
        x = -0.150 + i * 0.075
        m.bar((x, 0.020, 0.010), (x, 0.056, 0.010), 0.0012, TIMBER, sides=3)
        m.lathe([(0.018, 0.052), (0, 0.062)], 8, Paint("cloth", (1.0, 0.72 - 0.1 * (i % 3), 0.36)), x, 0, 0.010)


@touch("mosque")
def domed_mosque(m):
    """Cascade of domes between slender minarets"""
    stone, lead = Paint("stucco_ground", (1.02, 0.98, 0.90)), Paint("sheet", (0.72, 0.78, 0.82))
    m.box(0.230, 0.008, 0.270, PAVING, foot=FOOT)
    m.walls(m.ring(0.130, 0.120, 0, -0.050), 0.008, 0.062, stone, 0.8)
    m.cover(m.ring(0.130, 0.120, 0, -0.050), 0.062, lead)
    for s in (-1, 1):
        m.dome(0.036, 0.024, 0.062, lead, 12, s * 0.030, -0.050, 4)
        m.dome(0.036, 0.024, 0.062, lead, 12, 0, -0.050 + s * 0.026, 4)
        for t in (-1, 1): m.dome(0.015, 0.014, 0.062, lead, 8, s * 0.050, -0.050 + t * 0.046, 3)
    m.lathe([(0.041, 0.060), (0.041, 0.092)], 16, stone, 0, 0, -0.050, repeat=12)
    m.dome(0.042, 0.032, 0.092, lead, 16, 0, -0.050, 5, 0.014)
    o = m.ring(0.130, 0.110, 0, 0.066)
    m.walls(o, 0.008, 0.034, Paint("arcade", (1.04, 1.0, 0.92)), 0.6)
    for x in (-0.052, -0.026, 0, 0.026, 0.052):
        for z in (0.020, 0.112): m.dome(0.012, 0.010, 0.034, lead, 8, x, z, 3)
    for x in (-0.076, 0.076):
        for z in (-0.112, 0.012): 
            m.lathe([(0.0075, 0.0), (0.0062, 0.128), (0.0100, 0.132), (0.0100, 0.136), (0.0050, 0.136), (0.0048, 0.166)], 8, STONE.on("plaster"), x, 0, z)
            m.lathe([(0.0065, 0.165), (0, 0.200)], 8, lead, x, 0, z)


@touch("arcaded-court")
def arcaded_court(m):
    stone = Paint("arcade", (1.06, 1.0, 0.88))
    w, d, t = 0.260, 0.240, 0.034
    m.box(w, 0.006, d, Paint("paving", (1.08, 1.06, 1.0)), foot=FOOT)
    for x, z, a, b in ((0, d / 2 - t / 2, w, t), (0, -d / 2 + t / 2, w, t), (-w / 2 + t / 2, 0, t, d - 2 * t), (w / 2 - t / 2, 0, t, d - 2 * t)):
        m.walls(m.ring(a, b, x, z), 0.006, 0.040, stone, 0.6)
        m.cover(m.ring(a, b, x, z), 0.040, SAND.on("plaster").shade(1.1))
        n = 6 if a > b else 4
        for i in range(n if m.fine else 2):
            k = ((i + 0.5) / (n if m.fine else 2) - 0.5) * (max(a, b) - 0.02)
            m.dome(0.012, 0.010, 0.040, WHITE, 8, x + (k if a > b else 0), z + (0 if a > b else k), 3)
    for x, z in ((-w / 2 + 0.014, d / 2 - 0.014), (w / 2 - 0.014, d / 2 - 0.014), (-w / 2 + 0.014, -d / 2 + 0.014), (w / 2 - 0.014, -d / 2 + 0.014)): minaret(m, x, z, 0.170, 0.009, WHITE.on("plaster"), COPPER)
    m.lathe([(0.020, 0.006), (0.020, 0.020), (0.023, 0.022), (0.016, 0.034), (0, 0.040)], 8, MARBLE, 0.030, 0, 0.030)


@touch("obelisks")
def obelisks(m):
    """Pylon with a pair of obelisks and an avenue of sphinxes"""
    sand = LIMESTONE
    m.box(0.200, 0.004, 0.280, Paint("dirt", (1.22, 1.12, 0.92)), foot=FOOT)
    for s in (-1, 1):
        tapered(m, 0.074, 0.030, 0.062, 0.020, 0.0, 0.092, sand, s * 0.052, -0.040)
        m.box(0.066, 0.006, 0.026, sand.shade(1.08), s * 0.052, 0.090, -0.040, bottom=True)
        m.lathe([(0.0075, 0.0), (0.0052, 0.110), (0, 0.120)], 4, PINK, s * 0.034, 0, 0.004, turn=math.pi / 4)
        m.lathe([(0.0056, 0.109), (0, 0.121)], 4, GOLD, s * 0.034, 0, 0.004, turn=math.pi / 4)
        for i in range(4):
            z = 0.040 + i * 0.026
            m.box(0.012, 0.010, 0.018, sand, s * 0.030, 0.004, z)
            m.box(0.006, 0.010, 0.006, sand.shade(1.1), s * 0.030 - s * 0.004, 0.012, z)
    m.box(0.036, 0.056, 0.022, sand, 0, 0, -0.040, foot=FOOT)
    opening(m, 0, 0, 0.044, -0.0286, 0.011, DARK, False)
    m.box(0.150, 0.044, 0.070, sand.shade(0.96), 0, 0.0, -0.100, foot=FOOT)


@touch("palms")
def palms(m):
    m.lathe([(0.120, FOOT), (0.112, 0.004), (0, 0.004)], 11, Paint("garden", (0.95, 1.0, 0.90)), smooth=False)
    m.lathe([(0.038, 0.004), (0.036, 0.0055), (0, 0.0055)], 10, POOL, 0.010, 0, 0.020, smooth=False)
    for x, z, h in ((-0.070, -0.040, 0.13), (-0.030, -0.070, 0.15), (0.040, -0.060, 0.12), (0.080, -0.010, 0.14), (-0.080, 0.030, 0.11), (0.060, 0.060, 0.12), (-0.030, 0.076, 0.10)): m.tree(x, z, h, kind="palm")


@touch("terraces")
def terraces(m):
    """Walled steps of field, for slopes"""
    for i in range(5): m.box(0.300, 0.030, 0.052, Paint("rubble", (0.98, 0.94, 0.86)), 0, i * 0.030 - 0.03, 0.104 - i * 0.050, foot=-0.12 if i == 0 else None, top=Paint("crops" if i % 2 else "garden", (1, 1, 1)))
    m.stairs(0.018, 0.060, 0.0, 0.120, 0.150, -0.080, STONE, 14)


@touch("bridge")
def bridge(m):
    """Stone arches, 0.4 long, across the x axis"""
    stone, n = Paint("ashlar", (0.98, 0.92, 0.82)), 4
    L, w = 0.40, 0.058
    for i in range(n):
        x = (i + 0.5) * L / n - L / 2
        m.arch(L / n, 0.046, w, L / n * 0.66, 0.030, stone, x, 0.0, 0, foot=-0.10)
    m.box(L, 0.005, w - 0.008, PAVING, 0, 0.044, 0)
    for s in (-1, 1): m.box(L, 0.013, 0.005, stone.shade(1.06), 0, 0.044, s * (w / 2 - 0.002))
    for i in range(1, n):
        for s in (-1, 1): m.box(0.012, 0.034, 0.014, stone.shade(0.94), i * L / n - L / 2, 0, s * (w / 2 + 0.005), foot=-0.10)


@touch("mole")
def mole(m):
    """Harbour wall out into the water with a tower at its head and a chain; the shore is at z = 0, the sea in front"""
    stone = Paint("rubble", (0.96, 0.92, 0.84), scale=1.3)
    last = None
    n = 7
    for i in range(n):
        a, b = math.pi * 0.62 * i / n, math.pi * 0.62 * (i + 1) / n
        p, q = (0.20 - math.sin(a) * 0.17 - 0.0, 0.34 * (1 - math.cos(a)) * 0.72), (0.20 - math.sin(b) * 0.17, 0.34 * (1 - math.cos(b)) * 0.72)
        le = math.hypot(q[0] - p[0], q[1] - p[1])
        with m.at((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 0, math.atan2(-(q[1] - p[1]), q[0] - p[0])):
            m.box(le + 0.012, 0.036, 0.030, stone, 0, 0, 0, foot=-0.14, top=PAVING)
            m.box(le + 0.012, 0.012, 0.006, stone.shade(1.06), 0, 0.036, -0.012)
        last = q
    with m.at(last[0], last[1]): round_tower(m, stone, None, 0.095, 0.022)


@touch("column")
def statue_column(m):
    m.box(0.130, 0.004, 0.130, PAVING, foot=FOOT)
    m.steps(0.060, 0.060, 3, 0.005, 0.006, STONE, 0, 0, 0.004)
    m.box(0.026, 0.024, 0.026, STONE, 0, 0.019, 0)
    m.lathe([(0.0090, 0.043), (0.0075, 0.150), (0.0120, 0.154), (0.0120, 0.160), (0, 0.160)], 10, FLUTED)
    person(m, 0, 0.160, 0, 0.040, BRONZE.shade(1.2))


@touch("park")
def park(m):
    m.box(0.260, 0.004, 0.180, GRASS, foot=FOOT)
    m.lathe([(0.044, 0.004), (0.042, 0.0055), (0, 0.0055)], 12, POOL, 0.050, 0, 0.010, smooth=False)
    for a, b, w, d in ((0, 0, 0.260, 0.010), (-0.040, 0, 0.010, 0.180)): m.box(w, 0.0052, d, PAVING.shade(1.05), a, 0, b)
    for i, (x, z) in enumerate(((-0.110, -0.060), (-0.075, -0.045), (-0.105, 0.040), (-0.070, 0.070), (0.010, -0.065), (0.060, -0.070), (0.105, -0.050), (0.110, 0.060), (0.010, 0.068), (0.070, 0.072), (-0.012, 0.035))): m.tree(x, z, 0.075 + 0.012 * (i % 3))


@touch("tv-tower")
def tv_tower(m):
    white = Paint("concrete", (1.04, 1.03, 1.0))
    m.lathe([(0.048, FOOT), (0.046, 0.014), (0, 0.016)], 14, Paint("ribbon", (0.9, 1, 1.05)), smooth=False)
    m.lathe([(0.016, 0.010), (0.008, 0.120), (0.006, 0.330)], 10, white)
    m.lathe([(0.006, 0.300), (0.022, 0.314), (0.027, 0.330), (0.022, 0.346), (0.006, 0.358)], 14, Paint("curtain", (0.80, 0.92, 1.0)))
    m.lathe([(0.0055, 0.356), (0.0035, 0.420)], 6, white)
    m.bar((0, 0.420, 0), (0, 0.490, 0), 0.0026, Paint("plaster", (0.95, 0.30, 0.24)), 0.0010, 5)


@touch("twin-towers")
def twin_towers(m):
    glass = Paint("curtain", (0.92, 1.02, 1.08))
    m.box(0.190, 0.020, 0.110, Paint("ribbon", (1, 1, 1)), foot=FOOT, top=PAVING)
    for s in (-1, 1):
        x = s * 0.050
        for r, y0, y1 in ((0.030, 0.020, 0.200), (0.026, 0.200, 0.290), (0.020, 0.290, 0.340), (0.012, 0.340, 0.366)):
            m.lathe([(r, y0), (r, y1)], 10, glass, x, 0, 0, repeat=2.4)
            m.lathe([(r * 1.05, y1 - 0.003), (r * 1.05, y1 + 0.002), (r * 0.7, y1 + 0.003)], 10, STEEL, x, 0, 0, smooth=False)
        m.lathe([(0.006, 0.366), (0.001, 0.430)], 6, STEEL, x, 0, 0)
    m.box(0.050, 0.010, 0.014, STEEL, 0, 0.190, 0, bottom=True)


@touch("stepped-skyscraper")
def stepped_skyscraper(m):
    """Set back as it rises, with a crown and needle"""
    stone = Paint("ribbon", (1.02, 0.92, 0.80))
    y = 0.0
    for w, d, h in ((0.120, 0.100, 0.070), (0.090, 0.076, 0.110), (0.064, 0.056, 0.130), (0.044, 0.040, 0.050)):
        n = max(1, round(h / 0.035))
        for i in range(n): m.walls(m.ring(w, d), y + h * i / n, y + h * (i + 1) / n, stone, 1.0, below=0.07 if y == 0 and i == 0 else 0)
        m.cover(m.ring(w, d), y + h, STONE)
        y += h
    m.lathe([(0.018, y), (0.013, y + 0.026), (0.006, y + 0.044), (0.0015, y + 0.110)], 8, STEEL)


@touch("mound")
def mound(m):
    """Great platform of earth with a hall on top and a palisade of posts"""
    for w, d, y in ((0.250, 0.200, 0.040), (0.170, 0.130, 0.076)): tapered(m, w, d, w - 0.050, d - 0.046, y - 0.040, y, GRASS, 0, -0.020)
    m.stairs(0.026, 0, 0.0, 0.076, 0.118, 0.022, Paint("planks", (0.86, 0.70, 0.50)), 11)
    with m.at(0, -0.022, 0.076):
        m.walls(m.ring(0.064, 0.040), 0, 0.022, Paint("wattle", (0.98, 0.84, 0.62)))
        m.gable(0.064, 0.040, 0.022, 0.034, Paint("thatch", (0.98, 0.84, 0.56)), Paint("wattle", (0.98, 0.84, 0.62)), 0.008)


@touch("stelae")
def stelae(m):
    stone = Paint("ashlar", (0.80, 0.78, 0.74))
    m.box(0.190, 0.004, 0.120, Paint("dirt", (1.1, 1.0, 0.84)), foot=FOOT)
    for x, z, h, w in ((-0.050, 0.000, 0.190, 0.018), (0.010, -0.020, 0.240, 0.021), (0.062, 0.010, 0.130, 0.015), (-0.084, 0.030, 0.070, 0.011), (0.036, 0.040, 0.056, 0.010)):
        tapered(m, w, w * 0.62, w * 0.70, w * 0.44, -0.02, h, stone, x, z)
        with m.at(x, z): m.lathe([(w * 0.35, h), (w * 0.26, h + w * 0.3), (0, h + w * 0.42)], 6, stone)
        if m.fine and h > 0.12:
            for i in range(int(h / 0.022)): m.box(w * 0.5, 0.003, 0.001, stone.shade(0.72), x, 0.012 + i * 0.022, z + w * 0.31 - w * 0.09 * (i * 0.022 / h))


@touch("rock-church")
def rock_church(m):
    """Church in the shape of a cross, cut down into the rock"""
    rock = Paint("rock", (1.06, 0.72, 0.56), scale=1.5)
    for x, z, w, d in ((0, 0.094, 0.220, 0.034), (0, -0.094, 0.220, 0.034), (-0.094, 0, 0.034, 0.156), (0.094, 0, 0.034, 0.156)): m.box(w, 0.050, d, rock, x, 0, z, foot=FOOT, top=Paint("dirt", (1.12, 0.86, 0.68)))
    m.cover(m.ring(0.156, 0.156), 0.004, rock.on("dirt"))
    for w, d in ((0.100, 0.034), (0.034, 0.100)): m.box(w, 0.056, d, rock.on("ashlar").shade(1.1), 0, 0.004, 0)
    for k, s in enumerate((0.78, 0.54, 0.30)):
        for w, d in ((0.100, 0.034), (0.034, 0.100)): m.box(w * s, 0.0025, d * s, rock.on("plaster").shade(0.86 + 0.14 * (k % 2)), 0, 0.060 + 0.0024 * k, 0)


@touch("bazaar")
def bazaar(m):
    brick, lead = Paint("arcade", (1.0, 0.84, 0.66)), Paint("sheet", (0.74, 0.78, 0.82))
    m.walls(m.ring(0.220, 0.130), 0, 0.034, brick, 0.6, below=0.07)
    m.cover(m.ring(0.220, 0.130), 0.034, SAND.on("plaster"))
    for i in range(6):
        for k in range(3): m.dome(0.0150, 0.012, 0.034, lead, 8, (i - 2.5) * 0.036, (k - 1) * 0.040, 3)
    for x in (-0.060, 0.0, 0.060): roman.stall(m, x, 0.088, 0, int(x * 50))


@touch("drum-tower")
def drum_tower(m):
    stone = Paint("ashlar", (0.86, 0.84, 0.80))
    tapered(m, 0.130, 0.090, 0.116, 0.078, -0.05, 0.050, stone, top=PAVING)
    opening(m, 0, 0.0, 0.034, 0.0440, 0.013)
    if m.fine: roman.merlons(m, 0.114, 0.076, 0.050, stone, 9, 6, 0.007, 0.007)
    hall(m, 0.090, 0.050, 0.030, 0.034, GREYTILE, 0, 0, 0.050, bays=5, double=True, over=0.014)


@touch("star-fort")
def star_fort(m):
    points = []
    for i in range(5):
        a = i * 2 * math.pi / 5
        for da, r in ((-0.30, 0.092), (-0.17, 0.118), (0, 0.145), (0.17, 0.118), (0.30, 0.092)): points.append((math.sin(a + da) * r, math.cos(a + da) * r))
    m.walls(points, 0, 0.034, Paint("brick", (0.96, 0.66, 0.54)), below=0.10)
    m.star_cover(points, 0.034, GRASS)
    for x, z, t in ((-0.026, -0.016, 0.2), (0.030, -0.010, -0.5), (0.0, 0.034, 1.4)):
        with m.at(x, z, 0.034, t):
            m.box(0.044, 0.018, 0.020, STONE)
            m.gable(0.044, 0.020, 0.018, 0.012, SLATE.on("slates"), STONE, 0.003)
    m.flag(0, 0.034, 0.002, 0.090, 0.050)


@touch("chimneys")
def chimneys(m):
    """Works of the coal age"""
    from modern import chimney
    m.box(0.200, 0.004, 0.140, Paint("dirt", (0.62, 0.58, 0.54)), foot=FOOT)
    for z in (-0.040, 0.004, 0.048):
        m.box(0.110, 0.034, 0.040, BRICK, 0.030, 0.004, z)
        m.gable(0.110, 0.040, 0.038, 0.016, Paint("corrugated", (0.62, 0.62, 0.64)), BRICK, 0.002, 0.030, z)
    for x, z, h in ((-0.060, -0.040, 0.190), (-0.060, 0.0, 0.210), (-0.060, 0.040, 0.180)): chimney(m, x, z, h, 0.010)


@touch("colonnade")
def colonnade_street(m):
    """Street between columns, along z"""
    m.box(0.070, 0.003, 0.340, PAVING, foot=FOOT)
    for s in (-1, 1):
        m.colonnade(s * 0.036, 0.165, s * 0.036, -0.165, 12, 0.003, 0.052, 0.0046, FLUTED, 6)
        m.box(0.011, 0.008, 0.340, MARBLE, s * 0.036, 0.055, 0, bottom=True)


@touch("gabled-row")
def gabled_row(m):
    """Narrow merchants' houses with stepped and bell-shaped fronts, shoulder to shoulder"""
    colours = [(0.86, 0.46, 0.38), (0.98, 0.86, 0.66), (0.60, 0.34, 0.30), (0.94, 0.94, 0.90), (0.76, 0.52, 0.40), (0.52, 0.42, 0.40)]
    w, d = 0.044, 0.080
    for i, c in enumerate(colours):
        x = (i - 2.5) * w
        h = 0.092 + 0.012 * ((i * 5) % 3)
        front = Paint("brick_upper", c)
        n = 3
        for k in range(n): m.walls(m.ring(w - 0.001, d, x, 0), h * k / n, h * (k + 1) / n, front, 0.8, below=0.07 if k == 0 else 0)
        m.gable(d, w, h, 0.036, Paint("tiles", (0.72, 0.44, 0.36)), Paint("brick", c), 0.0, x, 0, math.pi / 2)
        z = d / 2 + 0.002
        for k in range(4): m.box(w * (0.92 - k * 0.24), 0.011, 0.005, Paint("brick", c).shade(1.04), x, h + k * 0.011, z)
        m.box(w * 0.22, 0.008, 0.006, WHITE, x, h + 0.044, z)


# --- what any town may have ---

@touch("shrine")
def shrine(m):
    m.box(0.080, 0.005, 0.080, PAVING, foot=FOOT)
    for a in (-1, 1):
        for b in (-1, 1): m.bar((a * 0.020, 0.005, b * 0.020), (a * 0.020, 0.042, b * 0.020), 0.0034, STONE.on("plaster"), sides=5)
    m.box(0.022, 0.018, 0.022, STONE, 0, 0.005, 0)
    m.lathe([(0.036, 0.041), (0.004, 0.066), (0, 0.072)], 4, Paint("tiles", (1, 1, 1), ROOF), turn=math.pi / 4, smooth=False)


@touch("graveyard")
def graveyard(m):
    m.box(0.160, 0.004, 0.120, GRASS.shade(0.86), foot=FOOT)
    for s in (-1, 1): m.box(0.160, 0.012, 0.005, Paint("rubble", (0.9, 0.88, 0.82)), 0, 0, s * 0.058)
    for s in (-1, 1): m.box(0.005, 0.012, 0.116, Paint("rubble", (0.9, 0.88, 0.82)), s * 0.078, 0, 0)
    for i in range(5):
        for k in range(3):
            if (i * 3 + k) % 7 == 3: continue
            m.box(0.008, 0.015, 0.003, Paint("ashlar", (0.78, 0.78, 0.76)), -0.055 + i * 0.025, 0.004, -0.036 + k * 0.030)
    m.tree(0.062, 0.040, 0.095, kind="cypress")
    m.tree(0.064, -0.036, 0.085, kind="cypress")


@touch("watchtower")
def watch(m):
    m.box(0.036, 0.120, 0.036, Paint("rubble", (0.96, 0.90, 0.80)), foot=FOOT)
    m.box(0.044, 0.018, 0.044, Paint("planks", (0.72, 0.54, 0.38)), 0, 0.120, 0, bottom=True)
    m.lathe([(0.036, 0.136), (0, 0.176)], 4, Paint("tiles", (1, 1, 1), ROOF), turn=math.pi / 4, smooth=False)
    opening(m, 0, 0.0, 0.024, 0.0186, 0.006, DARK, False)


@touch("pond")
def pond(m):
    m.lathe([(0.095, FOOT), (0.090, 0.004), (0.070, 0.004), (0.066, 0.0015), (0, 0.0015)], 12, Paint("garden", (0.9, 1, 0.86)), smooth=False)
    m.lathe([(0.068, 0.0025), (0, 0.0026)], 12, POOL.shade(0.86), smooth=False)
    for a, h in ((0.4, 0.085), (2.1, 0.070), (3.3, 0.095), (5.0, 0.075)): m.tree(math.sin(a) * 0.080, math.cos(a) * 0.080, h)


@touch("fountain")
def fountain(m):
    m.box(0.150, 0.004, 0.130, PAVING, foot=FOOT)
    m.lathe([(0.034, 0.004), (0.034, 0.013), (0.030, 0.013), (0.030, 0.010), (0, 0.010)], 12, STONE, smooth=False)
    m.lathe([(0.0295, 0.0105), (0, 0.0106)], 12, POOL, smooth=False)
    m.lathe([(0.006, 0.008), (0.004, 0.026), (0.015, 0.031), (0.004, 0.032), (0.003, 0.046), (0, 0.052)], 9, STONE.on("marble"))
    for s in (-1, 1):
        for t in (-1, 1): m.tree(s * 0.060, t * 0.050, 0.055)


@touch("garden")
def garden(m):
    m.box(0.170, 0.005, 0.120, GRASS, foot=FOOT)
    for a, b, w, d in ((0, 0, 0.170, 0.012), (0, 0, 0.012, 0.120)): m.box(w, 0.0062, d, PAVING.shade(1.05), a, 0, b)
    hedge = Paint("foliage", (0.52, 0.70, 0.40))
    for s in (-1, 1):
        for t in (-1, 1):
            m.box(0.060, 0.011, 0.034, hedge, s * 0.044, 0.004, t * 0.032)
            m.box(0.042, 0.013, 0.018, Paint("foliage", ((1.3, 0.70, 0.66) if s == t else (1.25, 1.15, 0.60))), s * 0.044, 0.004, t * 0.032)
            m.tree(s * 0.078, t * 0.053, 0.060, kind="cypress")


@touch("stage")
def open_theatre(m):
    """Half circle of seats"""
    for i in range(4):
        r = 0.050 + i * 0.016
        m.lathe([(r + 0.016, FOOT if i == 3 else 0.0), (r + 0.016, 0.012 + i * 0.009), (r, 0.012 + i * 0.009), (r, 0.003 + i * 0.009)], 14, STONE.shade(0.95 + 0.04 * (i % 2)), 0, 0, 0.030, arc=0.5, start=math.pi / 2, smooth=False, closed=False)
    m.box(0.130, 0.030, 0.014, STONE.on("arcade"), 0, 0, 0.048, foot=FOOT, top=STONE)


@touch("twin-church")
def twin_church(m):
    """Two towers with tall spires before a steep nave"""
    stone, slate = Paint("gothic", (0.96, 0.90, 0.80)), SLATE.on("slates")
    m.box(0.150, 0.006, 0.250, PAVING, foot=FOOT)
    m.walls(m.ring(0.062, 0.180, 0, -0.020), 0.006, 0.078, stone, 0.5)
    m.gable(0.180, 0.062, 0.078, 0.042, slate, STONE, 0.003, 0, -0.020, math.pi / 2)
    for s in (-1, 1):
        m.walls(m.ring(0.024, 0.160, s * 0.042, -0.020), 0.006, 0.042, stone, 0.5)
        m.lean(0.160, 0.024, 0.042, 0.054, slate, STONE, s * 0.042, -0.020, s * math.pi / 2, 0.002)
        m.box(0.034, 0.140, 0.034, STONE, s * 0.026, 0.006, 0.086)
        for y in (0.050, 0.104): opening(m, s * 0.026, y, y + 0.034, 0.1036, 0.006)
        m.lathe([(0.019, 0.146), (0.005, 0.224), (0, 0.250)], 8, slate, s * 0.026, 0, 0.086)
        m.lathe([(0.002, 0.248), (0.003, 0.256), (0, 0.262)], 4, GOLD, s * 0.026, 0, 0.086)
    m.box(0.022, 0.050, 0.008, STONE, 0, 0.006, 0.100)
    opening(m, 0, 0.006, 0.036, 0.1046, 0.007)


@touch("church-round")
def round_church(m):
    """Round church under a cone of thatch, as in the Ethiopian highlands"""
    m.lathe([(0.082, FOOT), (0.080, 0.010), (0, 0.010)], 14, Paint("rubble", (0.92, 0.84, 0.74)), smooth=False)
    m.lathe([(0.052, 0.010), (0.052, 0.046)], 14, WHITE.on("plaster"))
    for i in range(10): m.bar((math.sin(i * 0.628) * 0.068, 0.010, math.cos(i * 0.628) * 0.068), (math.sin(i * 0.628) * 0.068, 0.044, math.cos(i * 0.628) * 0.068), 0.0030, TIMBER, sides=4)
    m.lathe([(0.084, 0.040), (0.034, 0.080), (0.006, 0.100), (0, 0.102)], 14, Paint("thatch", (0.90, 0.78, 0.56)))
    m.lathe([(0.003, 0.100), (0.009, 0.108), (0.002, 0.116), (0, 0.126)], 6, GOLD)


@touch("dome-shrine")
def dome_shrine(m):
    """Eight-sided hall with a golden dome on a broad platform"""
    m.box(0.220, 0.014, 0.200, STONE, foot=FOOT, top=PAVING)
    m.walls([(math.sin(i * math.pi / 4 + math.pi / 8) * 0.066, math.cos(i * math.pi / 4 + math.pi / 8) * 0.066) for i in range(8)], 0.014, 0.034, MARBLE.on("plaster"))
    m.walls([(math.sin(i * math.pi / 4 + math.pi / 8) * 0.066, math.cos(i * math.pi / 4 + math.pi / 8) * 0.066) for i in range(8)], 0.034, 0.058, BLUE.on("arcade").shade(1.5))
    m.cover([(math.sin(i * math.pi / 4 + math.pi / 8) * 0.066, math.cos(i * math.pi / 4 + math.pi / 8) * 0.066) for i in range(8)], 0.058, LEAD.on("sheet"))
    m.lathe([(0.032, 0.056), (0.032, 0.080)], 14, BLUE.on("arcade").shade(1.5), repeat=10)
    m.dome(0.034, 0.040, 0.080, Paint("metal", (1.12, 0.86, 0.36)), 16, rings=5, tip=0.014)
    for s in (-1, 1): m.stairs(0.030, s * 0.070, 0.0, 0.014, 0.112, 0.098, STONE, 3)


@touch("minaret-tower")
def minaret_tower(m):
    """One mighty tapering tower of patterned brick beside a low prayer hall"""
    clay = Paint("mudbrick", (1.0, 0.82, 0.60))
    m.box(0.170, 0.036, 0.110, clay, -0.020, 0, -0.020, foot=FOOT, top=SAND.on("plaster"))
    for i in range(4): m.dome(0.014, 0.012, 0.036, clay.on("plaster"), 8, -0.076 + i * 0.036, -0.020, 3)
    m.lathe([(0.034, FOOT), (0.032, 0.020), (0.017, 0.200), (0.020, 0.204), (0.020, 0.212), (0.012, 0.214)], 14, clay, 0.070, 0, 0.040)
    for y, r in ((0.050, 0.0302), (0.095, 0.0265), (0.140, 0.0228)): m.lathe([(r, y), (r - 0.0008, y + 0.014)], 14, clay.on("arcade").shade(1.16), 0.070, 0, 0.040, repeat=12)
    m.dome(0.012, 0.016, 0.213, clay.on("plaster"), 10, 0.070, 0.040, 3, 0.006)
