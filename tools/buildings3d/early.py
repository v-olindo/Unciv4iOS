"""Works of the first eras that were too small to be told apart, or stayed the same for too long. Same rules as land.py."""
import math
import numpy as np
from cultures import BRICK, FIELD, MUD, SLATE, THATCH
from houses import DARK, TIMBER
from land import OX, WATTLE, beast, man
from mesh import Paint, FOOT
from roman import PAVING, TERRACOTTA
from trades import JAR, STONE, jars
from wonders import opening
from works import HIDE, WOOD, crag, fire, heap, log, wheel, work

BARK = Paint("planks", (0.50, 0.36, 0.25))
FRESH = Paint("planks", (0.98, 0.76, 0.50))
GREYSTONE = Paint("ashlar", (0.86, 0.86, 0.84))
PALESTONE = Paint("ashlar", (1.02, 1.00, 0.95))
BRONZE = Paint("metal", (0.42, 0.62, 0.52))
SKINS = [Paint("felt", c) for c in ((0.86, 0.70, 0.52), (0.72, 0.54, 0.38), (0.92, 0.80, 0.64))]


def cone_tent(m, x, z, r, h, paint, turn=0.0):
    sides = 10 if m.fine else 6
    m.lathe([(r, -0.02), (r * 0.52, h * 0.50), (r * 0.12, h * 0.94)], sides, paint, x, 0, z, turn=turn)
    for i in range(4 if m.fine else 2):
        a = i * 1.7 + turn
        m.bar((x + math.cos(a) * r * 0.14, h * 0.90, z + math.sin(a) * r * 0.14), (x - math.cos(a) * r * 0.20, h * 1.14, z - math.sin(a) * r * 0.20), 0.0018, TIMBER, sides=3)
    m.sheet((x - r * 0.24, 0, z + r * 0.99), (x + r * 0.24, 0, z + r * 0.99), (x + 0.001, h * 0.50, z + r * 0.56), (x - 0.001, h * 0.50, z + r * 0.56), DARK)


@work("lodge")
def hunting_camp(m):
    """Three tents of hides, long racks with strips of meat over smoke, skins stretched in frames, antlers on a pole"""
    cone_tent(m, -0.100, -0.050, 0.052, 0.104, SKINS[0]); cone_tent(m, 0.000, -0.078, 0.060, 0.122, SKINS[2], 0.5); cone_tent(m, 0.104, -0.044, 0.050, 0.098, SKINS[1], 0.2)
    for x0, x1, z in ((-0.080, 0.020, 0.030),):
        for x in (x0, (x0 + x1) / 2, x1):
            for s in (-1, 1): m.bar((x, -0.02, z + s * 0.018), (x, 0.054, z), 0.0024, TIMBER, sides=3)
        for y in (0.050, 0.034): m.bar((x0 - 0.006, y, z), (x1 + 0.006, y, z), 0.0018, TIMBER, sides=3)
        for i in range(12 if m.fine else 4):
            t = i / (12 if m.fine else 4)
            m.sheet((x0 + (x1 - x0) * t, 0.020, z + 0.002), (x0 + (x1 - x0) * t + 0.005, 0.020, z + 0.002), (x0 + (x1 - x0) * t + 0.005, 0.049, z + 0.002), (x0 + (x1 - x0) * t, 0.049, z + 0.002), Paint("felt", (0.72, 0.30, 0.22)))
    for x, z, a, p in ((0.066, 0.036, -0.3, SKINS[2]), (0.122, 0.030, 0.35, SKINS[0])):
        with m.at(x, z, 0, a):
            for s in (-1, 1): m.bar((s * 0.024, -0.02, 0), (s * 0.024, 0.062, -0.012), 0.0022, TIMBER, sides=3)
            for y in (0.006, 0.058): m.bar((-0.028, y, -y * 0.2), (0.028, y, -y * 0.2), 0.0020, TIMBER, sides=3)
            m.sheet((-0.017, 0.010, 0.002), (0.017, 0.010, 0.002), (0.019, 0.054, -0.008), (-0.019, 0.054, -0.008), p)
    fire(m, 0.030, 0.076, 1.0)
    m.bar((-0.130, -0.02, 0.040), (-0.130, 0.090, 0.040), 0.0028, TIMBER, sides=4)
    for s in (-1, 1):
        m.bar((-0.130, 0.088, 0.040), (-0.130 + s * 0.020, 0.116, 0.040), 0.0022, Paint("plaster", (0.96, 0.90, 0.78)), 0.0010, 3)
        m.bar((-0.130 + s * 0.011, 0.101, 0.040), (-0.130 + s * 0.026, 0.104, 0.044), 0.0014, Paint("plaster", (0.96, 0.90, 0.78)), sides=3)
    for x, z, c in ((0.006, 0.064, (0.62, 0.42, 0.30)), (0.056, 0.090, (0.80, 0.62, 0.42)), (-0.040, 0.058, (0.54, 0.38, 0.28))): man(m, x, z, c)


@work("sawmill")
def pit_saw(m):
    """A trunk on high trestles, one sawyer above and one below, an open shed full of boards, a pile of logs, oxen drawing another"""
    for x in (-0.070, 0.050):
        for s in (-1, 1): m.bar((x + s * 0.016, -0.02, -0.004 + s * 0.022), (x, 0.066, -0.004), 0.0038, TIMBER, sides=4); m.bar((x - s * 0.016, -0.02, -0.004 + s * 0.022), (x, 0.066, -0.004), 0.0038, TIMBER, sides=4)
    log(m, (-0.106, 0.076, -0.004), (0.094, 0.074, -0.004), 0.0140)
    m.box(0.090, 0.0010, 0.012, FRESH, 0.030, 0.0880, -0.004)
    m.sheet((-0.016, 0.020, 0.012), (-0.012, 0.020, 0.012), (-0.012, 0.112, 0.012), (-0.016, 0.112, 0.012), Paint("steel", (0.9, 0.9, 0.9)))
    with m.at(-0.014, -0.004, 0.088): man(m, 0, 0, (0.84, 0.74, 0.58), 0.040)
    man(m, -0.014, 0.018, (0.60, 0.42, 0.30), 0.040)
    heap(m, -0.014, -0.004, 0.030, 0.012, FRESH)
    # Shed with boards standing in it
    for x in (0.110, 0.178):
        for z in (-0.080, -0.020): m.bar((x, -0.02, z), (x, 0.060, z), 0.0030, TIMBER, sides=4)
    m.gable(0.084, 0.076, 0.058, 0.030, THATCH, WATTLE, 0.008, 0.144, -0.050)
    for k in range(4): m.box(0.052, 0.0060, 0.013, FRESH.shade(1 - 0.05 * (k % 2)), 0.144, 0.0066 * k, -0.062); m.box(0.052, 0.0060, 0.013, FRESH.shade(0.94 + 0.05 * (k % 2)), 0.142, 0.0066 * k, -0.040)
    n = 0
    for row, count in enumerate((4, 3, 2)):
        for i in range(count):
            z = -0.092 + (i + row * 0.5) * 0.0215
            log(m, (-0.186, 0.010 + row * 0.0185, z), (-0.112, 0.010 + row * 0.0185, z + 0.003 * (i % 2)), 0.0105)
    log(m, (-0.150, 0.009, 0.082), (-0.070, 0.009, 0.074), 0.0098)
    beast(m, 0.050, OX, "cow", -0.026, 0.080, -0.06); beast(m, 0.050, OX.shade(0.85), "cow", -0.026, 0.060, -0.06)
    man(m, 0.022, 0.078, (0.74, 0.40, 0.28))


@work("post")
def barter_market(m):
    """Awnings on poles in a half circle, heaps of grain, jars and cloth on mats beneath, a caravan resting"""
    hues = ((0.86, 0.46, 0.32), (0.94, 0.80, 0.56), (0.48, 0.60, 0.62), (0.82, 0.62, 0.34), (0.70, 0.36, 0.34))
    for i in range(5):
        a = math.pi * (0.10 + 0.20 * i)
        x, z, turn = -math.cos(a) * 0.140, -math.sin(a) * 0.098 + 0.026, (i - 2) * -0.42
        with m.at(x, z, 0, turn):
            for sx in (-1, 1):
                m.bar((sx * 0.032, -0.02, 0.022), (sx * 0.032, 0.050, 0.022), 0.0022, TIMBER, sides=3); m.bar((sx * 0.032, -0.02, -0.022), (sx * 0.032, 0.066, -0.022), 0.0022, TIMBER, sides=3)
            cloth = Paint("cloth", hues[i])
            q = [(-0.037, 0.047, 0.028), (0.037, 0.047, 0.028), (0.037, 0.068, -0.027), (-0.037, 0.068, -0.027)]
            m.sheet(*q, cloth); m.sheet(*q[::-1], cloth.shade(0.7))
            m.box(0.060, 0.002, 0.034, Paint("wattle", (1.0, 0.86, 0.62)), 0, 0, 0.004, foot=-0.01)
            if i % 2: jars(m, 4, -0.024, 0.004, 0.015); jars(m, 3, -0.016, 0.014, 0.015)
            else:
                for k, c in enumerate(((0.96, 0.82, 0.44), (0.72, 0.36, 0.22), (0.90, 0.88, 0.80))): heap(m, -0.020 + k * 0.020, 0.008, 0.0095, 0.011, Paint("dirt", c))
            man(m, 0.006, -0.012, hues[(i + 2) % 5], 0.036)
    fire(m, 0.0, 0.052, 1.0)
    for x, z, t in ((-0.066, 0.078, 0.4), (0.074, 0.084, 2.7), (0.110, 0.062, 2.2)):
        beast(m, 0.048, Paint("felt", (0.52, 0.44, 0.38)), "horse", x, z, t)
        with m.at(x, z, 0.036, t): m.box(0.022, 0.012, 0.034, Paint("cloth", (0.86, 0.66, 0.42)), 0, 0, 0)
    for x, z, c in ((-0.024, 0.040, 0), (0.030, 0.034, 3), (0.020, 0.074, 1)): man(m, x, z, hues[c], 0.036)


@work("academy")
def school_of_elders(m):
    """A great tree, listeners on rings of stone around a teacher, a hall for scrolls on a terrace, a post with shadows to tell the hours"""
    m.box(0.150, 0.014, 0.076, FIELD, -0.060, 0, -0.080, foot=FOOT, top=PAVING)
    m.box(0.128, 0.050, 0.052, Paint("plaster", (0.98, 0.90, 0.74)), -0.060, 0.014, -0.084)
    m.gable(0.140, 0.072, 0.064, 0.040, THATCH, WATTLE, 0.009, -0.060, -0.080)
    for i in range(6 if m.fine else 3): m.bar((-0.118 + i * (0.0232 if m.fine else 0.058), 0.014, -0.049), (-0.118 + i * (0.0232 if m.fine else 0.058), 0.066, -0.049), 0.0034, TIMBER, sides=5)
    opening(m, -0.060, 0.014, 0.030, -0.0578, 0.010, DARK)
    m.tree(0.074, -0.060, 0.150)
    for ring, (r, n) in enumerate(((0.050, 7), (0.080, 10))):
        for i in range(n):
            a = math.pi * (0.06 + 0.88 * i / (n - 1))
            x, z = 0.050 + math.cos(a) * r, 0.016 + math.sin(a) * r * 0.86
            m.box(0.018, 0.008 + 0.005 * ring, 0.010, STONE.shade(1.1), x, 0, z, turn=-a + math.pi / 2, foot=-0.01)
            if (i * 3 + ring) % 4: 
                with m.at(x, z, 0.006 + 0.005 * ring): man(m, 0, 0, ((0.90, 0.86, 0.76), (0.62, 0.44, 0.34), (0.40, 0.50, 0.58))[i % 3], 0.028)
    m.box(0.026, 0.010, 0.020, STONE.shade(1.2), 0.050, 0, 0.004)
    with m.at(0.050, 0.004, 0.010): man(m, 0, 0, (0.98, 0.95, 0.88), 0.042)
    m.lathe([(0.030, -0.01), (0.030, 0.004), (0, 0.004)], 14, PAVING, -0.110, 0, 0.044)
    m.bar((-0.110, 0.0, 0.044), (-0.110, 0.070, 0.044), 0.0040, STONE.shade(1.2), 0.0016, 4)


@work("NorthEurope/academy@3", "Mediterranean/academy@3", "EastEurope/academy@3", "America/academy@3")
def college(m):
    with m.at(0, 0.010, 0, 0, 1.3): _college(m)


def _college(m):
    """College of the printing age: four ranges with rows of gables around a lawn, a gate tower, a chapel with buttresses"""
    wall, top = Paint("brick_ground", (0.96, 0.66, 0.54)), SLATE
    upper = Paint("brick_upper", (0.96, 0.66, 0.54))
    m.box(0.200, 0.003, 0.130, Paint("garden", (0.86, 1.0, 0.72)), -0.010, 0, 0.000, foot=-0.02)
    for z in (-0.080, 0.080):
        m.box(0.240, 0.026, 0.036, wall, -0.010, 0, z, foot=FOOT); m.box(0.240, 0.022, 0.036, upper, -0.010, 0.026, z)
        m.gable(0.244, 0.040, 0.048, 0.024, top, BRICK, 0.003, -0.010, z)
        for i in range(5 if m.fine else 3):
            x = -0.104 + i * (0.047 if m.fine else 0.094)
            m.box(0.018, 0.018, 0.014, upper, x, 0.048, z + 0.013); m.gable(0.018, 0.016, 0.066, 0.012, top, BRICK, 0.002, x, z + 0.012, turn=math.pi / 2)
            if m.fine: m.box(0.006, 0.030, 0.006, BRICK, x + 0.022, 0.062, z)
    m.box(0.036, 0.048, 0.130, wall, 0.100, 0, 0, foot=FOOT); m.gable(0.134, 0.040, 0.048, 0.024, top, BRICK, 0.003, 0.100, 0, turn=math.pi / 2)
    # Gate tower with four turrets, in front
    m.box(0.040, 0.092, 0.044, upper, -0.010, 0, 0.080, foot=FOOT, top=PALESTONE)
    opening(m, -0.010, 0, 0.034, 0.1022, 0.011, DARK)
    for a in (-1, 1):
        for b in (-1, 1): m.lathe([(0.0070, 0.0), (0.0070, 0.100), (0.0080, 0.104), (0, 0.124)], 8, PALESTONE, -0.010 + a * 0.020, 0, 0.080 + b * 0.022)
    # Chapel along the other side
    m.box(0.036, 0.072, 0.132, PALESTONE, -0.140, 0, -0.004, foot=FOOT); m.gable(0.136, 0.042, 0.072, 0.034, Paint("sheet", (0.62, 0.68, 0.72)), PALESTONE, 0.002, -0.140, -0.004, turn=math.pi / 2)
    for i in range(5 if m.fine else 3):
        z = -0.060 + i * (0.028 if m.fine else 0.056)
        for s in (-1, 1): m.box(0.010, 0.064, 0.006, PALESTONE.shade(0.92), -0.140 + s * 0.022, 0, z, foot=FOOT); m.lathe([(0.003, 0.064), (0, 0.084)], 4, PALESTONE, -0.140 + s * 0.022, 0, z)
    opening(m, -0.140, 0.014, 0.058, 0.0624, 0.010, Paint("curtain", (0.5, 0.62, 0.9)))
    m.bar((-0.010, 0.003, 0), (-0.010, 0.044, 0), 0.0050, PALESTONE, 0.0030, 6)
    for x, z in ((-0.080, 0.030), (0.050, -0.030), (-0.076, -0.034), (0.052, 0.034)): m.tree(x, z, 0.044)


@work("NorthEurope/landmark@2", "Mediterranean/landmark@2", "EastEurope/landmark@2", "America/landmark@2")
def cross_and_shrine(m):
    with m.at(0, 0.010, 0, 0, 1.35): _cross_and_shrine(m)


def _cross_and_shrine(m):
    """Tall market cross with niches under a pointed canopy, steps all round, stalls of the fair, banners"""
    for i, r in enumerate((0.104, 0.086, 0.068)): m.lathe([(r, -0.03 if i == 0 else 0), (r, 0.010 * (i + 1)), (0, 0.010 * (i + 1))], 8, PALESTONE.shade(1 - 0.04 * i), 0, 0, 0)
    for i in range(6):
        a = i * math.pi / 3
        x, z = math.cos(a) * 0.044, math.sin(a) * 0.044
        m.bar((x, 0.030, z), (x, 0.092, z), 0.0052, PALESTONE, 0.0046, 6)
        m.lathe([(0.0066, 0.092), (0.0030, 0.112), (0, 0.134)], 5, PALESTONE, x, 0, z)
        b = a + math.pi / 3
        m.bar((x, 0.092, z), (math.cos(b) * 0.044, 0.092, math.sin(b) * 0.044), 0.0050, PALESTONE, sides=4)
    m.lathe([(0.050, 0.092), (0.030, 0.112), (0.016, 0.142), (0.014, 0.176), (0.007, 0.206), (0, 0.232)], 6, GREYSTONE, 0, 0, 0)
    m.box(0.003, 0.028, 0.003, Paint("metal", (1.1, 0.86, 0.36)), 0, 0.228, 0); m.box(0.016, 0.003, 0.003, Paint("metal", (1.1, 0.86, 0.36)), 0, 0.244, 0)
    m.lathe([(0.012, 0.030), (0.010, 0.066), (0.006, 0.074), (0, 0.082)], 8, Paint("plaster", (0.50, 0.62, 0.84)), 0, 0, 0)
    for i, (x, z, t) in enumerate(((-0.140, 0.040, 0.5), (0.140, 0.044, -0.5), (-0.136, -0.056, 1.2), (0.138, -0.052, -1.2))):
        with m.at(x, z, 0, t):
            m.box(0.040, 0.016, 0.020, WOOD, 0, 0, 0)
            m.gable(0.048, 0.034, 0.040, 0.014, Paint("awning", ((0.9, 0.5, 0.4), (0.6, 0.7, 0.9), (0.95, 0.85, 0.5), (0.6, 0.8, 0.6))[i]), WATTLE, 0.003)
            for s in (-1, 1): m.bar((s * 0.021, 0, 0.014), (s * 0.021, 0.042, 0.014), 0.0016, TIMBER, sides=3)
    for x, z in ((-0.070, 0.096), (0.074, 0.098)):
        m.bar((x, -0.02, z), (x, 0.110, z), 0.0020, TIMBER, sides=3)
        for turned in (False, True):
            q = [(x, 0.076, z), (x + 0.034, 0.082, z + 0.002), (x + 0.034, 0.102, z + 0.002), (x, 0.108, z)]
            m.sheet(*(q[::-1] if turned else q), Paint("cloth", (0.86, 0.26, 0.22)))


@work("NorthEurope/landmark@4", "Mediterranean/landmark@4", "EastEurope/landmark@4", "America/landmark@4")
def monument_park(m):
    with m.at(0, 0.010, 0, 0, 1.4): _monument_park(m)


def _monument_park(m):
    """Triumphal arch at the end of an avenue, a rider in bronze on a high base, lamps, clipped trees"""
    m.box(0.340, 0.004, 0.090, PAVING, 0, 0, 0.040, foot=FOOT)
    # Arch
    for s in (-1, 1): m.box(0.044, 0.096, 0.050, PALESTONE, s * 0.044, 0, -0.050, foot=FOOT)
    m.box(0.050, 0.022, 0.048, PALESTONE.shade(0.97), 0, 0.074, -0.050, bottom=True)
    m.box(0.142, 0.006, 0.058, PALESTONE.shade(1.06), 0, 0.096, -0.050, bottom=True)
    m.box(0.128, 0.026, 0.050, PALESTONE, 0, 0.102, -0.050); m.box(0.136, 0.005, 0.056, PALESTONE.shade(1.06), 0, 0.128, -0.050, bottom=True)
    for x in (-0.060, -0.028, 0.028, 0.060): m.bar((x, 0, -0.022), (x, 0.096, -0.022), 0.0044, PALESTONE.shade(1.05), 0.0040, 7)
    m.box(0.070, 0.012, 0.002, Paint("metal", (0.80, 0.62, 0.30)), 0, 0.109, -0.0246)
    for k in (-0.018, -0.006, 0.006, 0.018): m.box(0.007, 0.014, 0.024, BRONZE, k, 0.133, -0.040)
    m.box(0.024, 0.014, 0.014, BRONZE, 0, 0.133, -0.060); m.bar((0, 0.146, -0.058), (0, 0.172, -0.058), 0.0042, BRONZE, 0.0022, 5)
    # Rider
    m.box(0.052, 0.034, 0.028, GREYSTONE, 0, 0.004, 0.050); m.box(0.060, 0.005, 0.036, GREYSTONE.shade(1.08), 0, 0.004, 0.050); m.box(0.056, 0.004, 0.032, GREYSTONE.shade(1.08), 0, 0.038, 0.050)
    with m.at(0, 0, 0.042): beast(m, 0.046, BRONZE, "horse", 0, 0.050, 0.0)
    m.bar((0.000, 0.070, 0.050), (0.000, 0.098, 0.050), 0.0056, BRONZE, 0.0036, 6); m.lathe([(0.0044, 0.098), (0, 0.108)], 6, BRONZE, 0, 0, 0.050); m.bar((0.002, 0.090, 0.050), (0.026, 0.104, 0.052), 0.0018, BRONZE, sides=3)
    for x in (-0.150, -0.100, 0.100, 0.150):
        for z in (0.006, 0.076): m.tree(x, z, 0.048)
    for x in (-0.070, 0.070):
        m.bar((x, 0, 0.078), (x, 0.044, 0.078), 0.0016, DARK, sides=3); m.lathe([(0.0036, 0.044), (0.0044, 0.050), (0, 0.056)], 6, Paint("plaster", (1.2, 1.1, 0.8)), x, 0, 0.078)


@work("manufactory")
def potters_and_smiths(m):
    """Two tall updraught kilns glowing at the mouth, a long open shop roofed with straw, rows of jars drying, a smelter with bellows, stacked wood"""
    clay = Paint("mudbrick", (0.90, 0.66, 0.50))
    for x, z, k in ((-0.120, -0.058, 1.5), (-0.036, -0.074, 1.75)):
        m.lathe([(0.036 * k, FOOT), (0.036 * k, 0.014 * k), (0.030 * k, 0.036 * k), (0.017 * k, 0.058 * k), (0.011 * k, 0.066 * k), (0.012 * k, 0.076 * k), (0.009 * k, 0.076 * k), (0, 0.070 * k)], 12, clay, x, 0, z)
        m.box(0.022 * k, 0.020 * k, 0.016 * k, clay.shade(0.86), x, 0, z + 0.036 * k)
        opening(m, x, 0, 0.015 * k, z + 0.0444 * k, 0.0065 * k, Paint("metal", (1.35, 0.60, 0.16)))
    for x in (0.044, 0.086, 0.128, 0.170):
        for z in (-0.094, -0.034): m.bar((x, -0.02, z), (x, 0.050, z), 0.0032, TIMBER, sides=4)
    m.gable(0.148, 0.084, 0.048, 0.042, THATCH, WATTLE, 0.010, 0.107, -0.064)
    for i in range(3):
        x = 0.062 + i * 0.044
        m.lathe([(0.010, 0), (0.010, 0.012), (0, 0.012)], 8, WOOD, x, 0, -0.036); m.lathe([(0.0060, 0.012), (0.0085, 0.022), (0.0045, 0.030), (0, 0.030)], 7, JAR, x, 0, -0.036)
        man(m, x + 0.004, -0.056, ((0.62, 0.42, 0.30), (0.86, 0.76, 0.58), (0.50, 0.40, 0.40))[i], 0.038)
    for row in range(3):
        m.box(0.108, 0.005, 0.012, WOOD, 0.090, 0.004, 0.012 + row * 0.022, bottom=True)
        for i in range(8 if m.fine else 4): m.lathe([(0.0046, 0.009), (0.0074, 0.018), (0.0036, 0.027), (0, 0.027)], 6, (JAR, TERRACOTTA, JAR.shade(1.15))[row], 0.043 + i * (0.0134 if m.fine else 0.030), 0, 0.012 + row * 0.022)
    m.lathe([(0.016, FOOT), (0.015, 0.030), (0.010, 0.044), (0.007, 0.044), (0, 0.040)], 9, clay.shade(0.7), -0.080, 0, 0.044)
    for s in (-1, 1): m.lathe([(0.009, 0), (0.007, 0.009), (0, 0.011)], 7, HIDE, -0.110, 0, 0.044 + s * 0.012); m.bar((-0.104, 0.005, 0.044 + s * 0.012), (-0.092, 0.006, 0.044), 0.0022, DARK, sides=3)
    man(m, -0.126, 0.044, (0.58, 0.40, 0.30), 0.038)
    for i in range(9): log(m, (-0.190 + 0.003 * (i % 2), 0.006 + 0.0105 * (i // 3), -0.010 + 0.0115 * (i % 3)), (-0.146, 0.006 + 0.0105 * (i // 3), -0.010 + 0.0115 * (i % 3)), 0.0056)


@work("customs")
def toll_gate(m):
    """Gate house of mud brick with a flat roof and crenels, a bar across the way, a yard with jars, bales and pack animals, scribes at a table"""
    roof = Paint("flat", (1.0, 0.90, 0.72))
    for s in (-1, 1):
        m.box(0.044, 0.080, 0.050, MUD, s * 0.044 - 0.040, 0, -0.040, foot=FOOT, top=roof)
        for a in (-1, 0, 1): m.box(0.010, 0.010, 0.050, MUD.shade(1.05), s * 0.044 - 0.040 + a * 0.017, 0.080, -0.040)
    m.box(0.046, 0.030, 0.044, MUD.shade(0.96), -0.040, 0.050, -0.040, top=roof, bottom=True)
    m.box(0.120, 0.044, 0.056, MUD, 0.080, 0, -0.056, foot=FOOT, top=roof)
    for x in (0.050, 0.110): opening(m, x, 0, 0.030, -0.0276, 0.009, DARK, False)
    m.bar((-0.066, 0.026, 0.006), (-0.004, 0.032, 0.006), 0.0032, Paint("planks", (0.92, 0.40, 0.28)), sides=4); m.bar((-0.070, -0.02, 0.006), (-0.070, 0.038, 0.006), 0.0036, TIMBER, sides=4)
    m.box(0.030, 0.014, 0.014, WOOD, 0.036, 0, 0.022); man(m, 0.030, 0.010, (0.96, 0.92, 0.84), 0.036); man(m, 0.044, 0.010, (0.86, 0.80, 0.70), 0.036)
    m.sheet((0.010, 0.050, 0.038), (0.064, 0.050, 0.038), (0.064, 0.060, 0.000), (0.010, 0.060, 0.000), Paint("cloth", (0.86, 0.48, 0.34)))
    for x in (0.012, 0.062): m.bar((x, -0.02, 0.036), (x, 0.050, 0.036), 0.0018, TIMBER, sides=3)
    for row in range(3): jars(m, 6, 0.092, 0.002 + row * 0.015, 0.0155)
    for i in range(5): m.box(0.020, 0.013, 0.015, Paint("cloth", ((0.90, 0.80, 0.60), (0.80, 0.56, 0.40), (0.66, 0.70, 0.62))[i % 3]), 0.100 + (i % 3) * 0.022, 0.0135 * (i // 3), 0.062)
    for x, z, t in ((-0.040, 0.060, 1.5), (-0.078, 0.084, 1.2), (-0.004, 0.090, 1.9)):
        beast(m, 0.048, Paint("felt", (0.54, 0.46, 0.38)), "horse", x, z, t)
        with m.at(x, z, 0.036, t): m.box(0.022, 0.012, 0.034, Paint("cloth", (0.90, 0.72, 0.46)), 0, 0, 0)
    man(m, -0.052, 0.034, (0.70, 0.36, 0.28), 0.038)
    m.bar((-0.084, 0.080, -0.040), (-0.084, 0.130, -0.040), 0.0018, TIMBER, sides=3)
    for turned in (False, True):
        q = [(-0.084, 0.104, -0.040), (-0.052, 0.108, -0.038), (-0.052, 0.126, -0.038), (-0.084, 0.129, -0.040)]
        m.sheet(*(q[::-1] if turned else q), Paint("cloth", (0.84, 0.30, 0.24)))


@work("grove")
def sacred_ring(m):
    """Two rings of standing stones, the great ones bearing lintels, an altar with fire, an avenue leading in, carved posts with ribbons"""
    stone = Paint("rock", (0.94, 0.93, 0.90), scale=2.0)
    rng = np.random.default_rng(6)
    n = 10
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n + math.pi / 2
        x, z = math.cos(a) * 0.112, math.sin(a) * 0.098
        h = rng.uniform(0.072, 0.080)
        m.box(0.022, h, 0.014, stone.shade(rng.uniform(0.92, 1.05)), x, 0, z, turn=-a + math.pi / 2 + rng.uniform(-0.08, 0.08), foot=-0.03)
        if i not in (3, 7, n - 1):
            b = 2 * math.pi * (i + 1.5) / n + math.pi / 2
            x1, z1 = math.cos(b) * 0.112, math.sin(b) * 0.098
            m.box(math.hypot(x1 - x, z1 - z) + 0.016, 0.013, 0.016, stone.shade(rng.uniform(0.94, 1.06)), (x + x1) / 2, 0.076, (z + z1) / 2, turn=math.atan2(-(z1 - z), x1 - x), bottom=True)
    for i in range(5):
        a = math.pi * (1.08 + 0.84 * i / 4)
        h = (0.050, 0.070, 0.092, 0.070, 0.050)[i]
        m.box(0.018, h, 0.013, stone.shade(0.96), math.cos(a) * 0.056, 0, math.sin(a) * 0.050, turn=-a + math.pi / 2, foot=-0.03)
    m.box(0.044, 0.014, 0.022, stone.shade(1.05), 0, 0, 0.006, foot=-0.02)
    with m.at(0, 0.006, 0.013): fire(m, 0, 0, 0.8)
    for i in range(3):
        for s in (-1, 1): m.box(0.012, 0.034 - i * 0.004, 0.010, stone.shade(0.95), s * 0.034, 0, 0.128 + i * 0.026, turn=0.3 * i, foot=-0.02)
    for s, c in ((-1, (0.86, 0.34, 0.26)), (1, (0.95, 0.80, 0.36))):
        m.bar((s * 0.150, -0.02, 0.070), (s * 0.150, 0.100, 0.070), 0.0048, BARK, 0.0036, 5)
        m.box(0.012, 0.018, 0.012, Paint("planks", (0.80, 0.42, 0.28)), s * 0.150, 0.086, 0.070)
        for turned in (False, True):
            q = [(s * 0.150, 0.066, 0.070), (s * 0.150 + 0.026, 0.050, 0.074), (s * 0.150 + 0.026, 0.056, 0.074), (s * 0.150, 0.078, 0.070)]
            m.sheet(*(q[::-1] if turned else q), Paint("cloth", c))
    for x, z in ((-0.020, 0.036), (0.022, 0.040), (0.0, 0.056)): man(m, x, z, (0.97, 0.95, 0.90), 0.036)


@work("quarry@2")
def cathedral_quarry(m):
    """Clean grey faces in high steps with ladders, two cranes with treadwheels, masons' lodge with dressed stones, carts"""
    rng = np.random.default_rng(8)
    face = Paint("ashlar", (0.90, 0.90, 0.88), scale=2.6)
    for s, z, k in ((-1, -0.120, 1.0), (1, -0.126, 1.1)): crag(m, s * 0.196, z, 0.072 * k, 0.112 * k, Paint("rock", (0.80, 0.79, 0.76)), 5 + s, 7)
    crag(m, 0.020, -0.176, 0.120, 0.150, Paint("rock", (0.74, 0.74, 0.70)), 9, 8)
    for level, (w, d, y) in enumerate(((0.380, 0.112, 0), (0.340, 0.080, 0.042), (0.286, 0.048, 0.084))):
        n = 7
        for i in range(n):
            k = w / n
            m.box(k * 0.985, 0.042, d + rng.uniform(-0.012, 0.012), face.shade(rng.uniform(0.86, 1.06)), -w / 2 + k * (i + 0.5), y, -0.150 + d / 2, foot=FOOT if level == 0 else 0)
    for x, y, z in ((-0.080, 0.0, -0.034), (0.060, 0.042, -0.066)):
        for s in (-1, 1): m.bar((x + s * 0.006, y, z + 0.016), (x + s * 0.006, y + 0.052, z), 0.0016, FRESH, sides=3)
        if m.fine:
            for k in range(5): m.bar((x - 0.006, y + 0.008 + k * 0.009, z + 0.013 - k * 0.0028), (x + 0.006, y + 0.008 + k * 0.009, z + 0.013 - k * 0.0028), 0.0010, FRESH, sides=3)
    for x, z in ((0.120, 0.050), (-0.140, 0.036)):
        for s in (-1, 1): m.bar((x + s * 0.018, -0.02, z), (x, 0.110, z), 0.0040, TIMBER, sides=4)
        m.bar((x + 0.026, 0.092, z), (x - 0.060, 0.140, z), 0.0040, TIMBER, 0.0028, 4)
        m.bar((x - 0.058, 0.139, z), (x - 0.058, 0.048, z), 0.0010, DARK, sides=3)
        m.box(0.022, 0.015, 0.016, GREYSTONE.shade(1.1), x - 0.058, 0.034, z, bottom=True)
        for s in (-1, 1): wheel(m, x + 0.008, 0.034, z + s * 0.010, 0.032, 10 if m.fine else 6, WOOD)
    # Lodge
    for x in (-0.026, 0.044):
        for z in (0.040, 0.088): m.bar((x, -0.02, z), (x, 0.040, z), 0.0030, TIMBER, sides=4)
    m.gable(0.086, 0.064, 0.038, 0.028, Paint("shingles", (0.86, 0.80, 0.72)), WATTLE, 0.006, 0.009, 0.064)
    for x, h in ((-0.010, 0.014), (0.010, 0.020), (0.030, 0.012)): m.box(0.014, h, 0.012, PALESTONE, x, 0, 0.082); man(m, x + 0.002, 0.066, ((0.70, 0.50, 0.36), (0.84, 0.78, 0.66), (0.44, 0.50, 0.58))[int(x * 50 + 1) % 3], 0.036)
    for i in range(6): m.box(0.018, 0.012, 0.012, PALESTONE.shade(1 - 0.05 * (i % 2)), 0.070 + (i % 3) * 0.021, 0.0125 * (i // 3), 0.100)
    m.bar((-0.090, 0.012, 0.100), (-0.044, 0.012, 0.100), 0.0095, PALESTONE, sides=8); m.bar((-0.094, 0.011, 0.076), (-0.050, 0.011, 0.076), 0.0090, PALESTONE.shade(0.95), sides=8)
    for x, z in ((-0.080, 0.006), (0.066, 0.012), (0.080, 0.070)): man(m, x, z, (0.76, 0.56, 0.40), 0.036)
