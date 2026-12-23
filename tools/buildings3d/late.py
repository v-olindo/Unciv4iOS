"""What the land looks like from the Atomic era on: the works that had stopped changing. Same rules as land.py."""
import math
import numpy as np
from cultures import BRICK, FIELD, GREY, SLATE, WHITE
from houses import DARK, TIMBER
from land import ORE, IRON, RED, beast, man, truck, tyre
from mesh import Paint, FOOT
from modern import ASPHALT, CONCRETE, FLAT, RUST, SHEET
from roman import PAVING
from trades import CARS, GLASSY, POOL, STONE, SMOOTH, car, pump_beam, pump_jack
from wonders import STEEL
from works import OLD_WOOD, WOOD, heap, log, wheel, work

GLASS = Paint("curtain", (0.84, 0.96, 1.06))
BANDS = Paint("ribbon", (0.98, 0.98, 0.98))
SOLAR = Paint("curtain", (0.26, 0.34, 0.62))
YELLOW = Paint("metal", (0.95, 0.70, 0.16))
LAWN = Paint("garden", (1.0, 1.05, 0.95))
LARCH = Paint("planks", (0.92, 0.68, 0.44))
PALE = Paint("sheet", (0.90, 0.92, 0.94))
FLAME = Paint("metal", (1.25, 0.72, 0.20))


def panels(m, x, z, y, columns, rows, w=0.017, d=0.012):
    """Solar cells on a flat roof, leaning to the front"""
    for i in range(columns):
        for k in range(rows):
            a, b = x + (i - (columns - 1) / 2) * w * 1.12, z + (k - (rows - 1) / 2) * d * 1.5
            m.sheet((a - w / 2, y + 0.002, b + d / 2), (a + w / 2, y + 0.002, b + d / 2), (a + w / 2, y + 0.008, b - d / 2), (a - w / 2, y + 0.008, b - d / 2), SOLAR, fit=True)


def crane(m, x, z0, z1, h, paint, reach=0.0):
    """Gantry astride something, moving along x"""
    for z in (z0, z1):
        for s in (-1, 1): m.bar((x + s * 0.014, 0, z), (x + s * 0.006, h, z), 0.0030, paint, sides=4)
    m.box(0.012, 0.010, abs(z1 - z0) + 0.020 + reach, paint, x, h, (z0 + z1) / 2 + reach / 2, bottom=True)
    m.box(0.016, 0.009, 0.014, WHITE, x, h - 0.009, (z0 + z1) / 2, bottom=True)


def dish(m, x, y, z, r, turn, rise, paint):
    """Radio telescope, looking [turn] around and [rise] up"""
    n, rings = (18, 4) if m.fine else (10, 2)
    ax = np.array((math.cos(turn) * math.cos(rise), math.sin(rise), math.sin(turn) * math.cos(rise)))
    side = np.array((-math.sin(turn), 0, math.cos(turn)))
    up = np.cross(side, ax)
    if up[1] < 0: up = -up
    c = np.array((x, y, z))
    def p(k, i):
        q, a = r * k / rings, i * 2 * math.pi / n
        return tuple(c + ax * (0.42 * q * q / r) + (side * math.cos(a) + up * math.sin(a)) * q)
    for k in range(rings):
        for i in range(n):
            q = [p(k, i), p(k, i + 1), p(k + 1, i + 1), p(k + 1, i)]
            uv = [(i / n, 0.1), ((i + 1) / n, 0.1), ((i + 1) / n, 0.8), (i / n, 0.8)]
            if k == 0: q, uv = [p(0, 0), p(1, i + 1), p(1, i)], uv[:3]
            m.face(q, uv, paint, tuple(ax)); m.face(q[::-1], uv, paint.shade(0.62), tuple(-ax))
    tip = tuple(c + ax * r * 0.62)
    for i in range(3): m.bar(p(rings, int(i * n / 3)), tip, r * 0.014, STEEL, sides=3)


def trees(m, places, h=0.055):
    for x, z in places: m.tree(x, z, h)


# --- oil ---

@work("part-jack-blue")
def jack_blue(m):
    with m.at(0, 0, 0, 0, 1.65): pump_beam(m, Paint("metal", (0.16, 0.36, 0.66)))


@work("part-jack-red")
def jack_red(m):
    with m.at(0, 0, 0, 0, 1.65): pump_beam(m, Paint("metal", (0.82, 0.24, 0.16)))


@work("oil@6")
def oil_field(m):
    """Three large pump jacks on pads of their own, tanks with stairs behind a bund, a treater, a flare, a tanker taking on its load"""
    for (x, z), c in zip(((-0.120, 0.060), (0.010, 0.088), (0.130, 0.044)), ((0.16, 0.36, 0.66), (0.82, 0.24, 0.16), (0.16, 0.36, 0.66))):
        with m.at(x, z, 0, 0, 1.65): pump_jack(m, 0, 0, 0, Paint("metal", c))
        m.box(0.150, 0.003, 0.054, CONCRETE.shade(1.1), x, 0, z, foot=-0.03)
        m.bar((x + 0.062, 0.004, z), (x + 0.062, 0.004, -0.030), 0.0026, IRON, sides=3)
    m.box(0.200, 0.010, 0.094, CONCRETE, -0.070, 0, -0.086, foot=FOOT)
    for i, x in enumerate((-0.138, -0.070, -0.002)):
        m.lathe([(0.031, 0.010), (0.031, 0.066), (0, 0.074)], 14, Paint("steel", (0.98, 0.98, 0.96) if i != 1 else (0.80, 0.84, 0.88)), x, 0, -0.086)
        m.bar((x + 0.012, 0.010, -0.050), (x + 0.032, 0.068, -0.068), 0.0020, YELLOW, sides=3)
    for z in (-0.106, -0.074):
        m.bar((0.056, 0.024, z), (0.132, 0.024, z), 0.0130, Paint("steel", (0.82, 0.88, 0.92)), sides=8)
        for x in (0.070, 0.118): m.box(0.006, 0.016, 0.020, IRON, x, 0, z)
    m.bar((0.170, 0, -0.100), (0.170, 0.200, -0.100), 0.0030, STEEL, sides=5)
    m.lathe([(0.0050, 0.200), (0.0090, 0.216), (0, 0.250)], 7, FLAME, 0.170, 0, -0.100)
    with m.at(-0.060, 0.004, 0, 0.05):
        m.box(0.014, 0.018, 0.017, RED, 0.040, 0.004, 0)
        m.bar((-0.036, 0.018, 0), (0.028, 0.018, 0), 0.0095, Paint("steel", (0.92, 0.94, 0.96)), sides=8)
        for x in (-0.028, -0.014, 0.038):
            for s in (-1, 1): tyre(m, x, s * 0.009, 0.0060, 0.004)


@work("rig@7")
def twin_platform(m):
    """Two decks on concrete shafts, joined by a bridge: drilling and gas on one, people and helicopters on the other"""
    deck = Paint("steel", (0.92, 0.70, 0.20))
    for cx in (-0.105, 0.085):
        for x in (-0.050, 0.050):
            for z in (-0.044, 0.044): m.lathe([(0.026, -0.06), (0.016, 0.050), (0.021, 0.092)], 10, CONCRETE, cx + x, 0, z)
    m.box(0.190, 0.022, 0.150, deck, 0.085, 0.092, 0, bottom=True)
    m.box(0.140, 0.018, 0.130, deck, -0.105, 0.092, 0, bottom=True)
    m.box(0.060, 0.008, 0.016, YELLOW, -0.020, 0.100, 0.020, bottom=True)
    m.box(0.094, 0.066, 0.070, BANDS, -0.110, 0.110, -0.020, top=FLAT)
    m.lathe([(0.044, 0.180), (0.044, 0.184), (0, 0.184)], 12, Paint("concrete", (0.32, 0.50, 0.40)), -0.124, 0, -0.010)
    m.lathe([(0.030, 0.1845), (0.026, 0.1845)], 12, WHITE, -0.124, 0, -0.010)
    for a in (-1, 1):
        for b in (-1, 1): m.bar((0.080 + a * 0.026, 0.114, b * 0.026), (0.080 + a * 0.008, 0.320, b * 0.008), 0.0028, RED, sides=4)
    n = 6 if m.fine else 2
    for k in range(n):
        y0, y1 = 0.120 + 0.190 * k / n, 0.120 + 0.190 * (k + 1) / n
        w0, w1 = 0.026 - 0.018 * (y0 - 0.114) / 0.206, 0.026 - 0.018 * (y1 - 0.114) / 0.206
        for s in (-1, 1): m.bar((0.080 - w0, y0, s * w0), (0.080 + w1, y1, s * w1), 0.0014, RED, sides=3); m.bar((0.080 + s * w0, y0, w0), (0.080 + s * w1, y1, -w1), 0.0014, RED, sides=3)
    m.box(0.048, 0.044, 0.120, Paint("corrugated", (0.78, 0.84, 0.88)), 0.146, 0.114, 0, top=FLAT)
    for z in (-0.050, -0.022): m.bar((0.010, 0.130, z), (0.046, 0.130, z), 0.0120, Paint("steel", (0.86, 0.92, 0.96)), sides=8)
    m.bar((0.170, 0.116, 0.060), (0.270, 0.214, 0.090), 0.0032, STEEL, sides=4)
    m.lathe([(0.0050, 0.214), (0.0090, 0.230), (0, 0.264)], 7, FLAME, 0.270, 0, 0.090)
    m.bar((0.020, 0.114, 0.056), (0.020, 0.170, 0.056), 0.0050, WHITE, sides=6); m.bar((0.020, 0.168, 0.056), (-0.060, 0.226, 0.074), 0.0030, YELLOW, sides=4)


# --- stone ---

@work("quarry@6")
def deep_quarry(m):
    """Walls cut smooth by wire on two sides, green water where it went deep, an excavator, a belt that heaps up gravel, blocks under a gantry"""
    white = SMOOTH.shade(1.12)
    rng = np.random.default_rng(4)
    for level, (w, d) in enumerate(((0.400, 0.070), (0.372, 0.050), (0.330, 0.030))):
        for i in range(5):
            k = w / 5
            m.box(k * 0.985, 0.058, d + rng.uniform(-0.006, 0.006), white.shade(rng.uniform(0.90, 1.06)), -w / 2 + k * (i + 0.5), 0.058 * level, -0.150 + d / 2, foot=FOOT if level == 0 else 0)
    for level, (w, d) in enumerate(((0.070, 0.150), (0.044, 0.110))):
        for i in range(3):
            k = d / 3
            m.box(w + rng.uniform(-0.006, 0.006), 0.058, k * 0.985, white.shade(rng.uniform(0.88, 1.02)), -0.200 + w / 2, 0.058 * level, -0.080 + k * (i + 0.5), foot=FOOT if level == 0 else 0)
    m.lathe([(0.066, 0.004), (0, 0.004)], 16, Paint("pool", (0.72, 1.05, 0.92)), -0.052, 0, -0.018)
    m.lathe([(0.078, -0.01), (0.076, 0.006), (0.064, 0.005)], 16, white.shade(0.9), -0.052, 0, -0.018)
    # Excavator on tracks
    with m.at(0.072, -0.030, 0, 2.5):
        for s in (-1, 1): m.box(0.044, 0.012, 0.010, DARK, 0, 0, s * 0.013)
        m.box(0.036, 0.018, 0.028, YELLOW, -0.004, 0.013, 0); m.box(0.014, 0.016, 0.012, GLASSY, 0.010, 0.020, 0.010, top=YELLOW)
        m.bar((0.012, 0.026, -0.004), (0.044, 0.062, -0.004), 0.0034, YELLOW, sides=4); m.bar((0.044, 0.062, -0.004), (0.066, 0.024, -0.004), 0.0028, YELLOW, sides=4)
        m.box(0.014, 0.012, 0.016, IRON, 0.066, 0.012, -0.004, bottom=True)
    m.bar((0.070, 0.006, 0.060), (0.164, 0.078, 0.020), 0.0048, Paint("metal", (0.24, 0.44, 0.70)), sides=4)
    m.bar((0.130, 0, 0.034), (0.130, 0.052, 0.034), 0.0024, STEEL, sides=3)
    heap(m, 0.176, 0.016, 0.050, 0.052, white.shade(0.94))
    for i in range(6): m.box(0.034, 0.020, 0.022, white.shade(1.02 - 0.05 * (i % 2)), -0.150 + (i % 3) * 0.040, 0.020 * (i // 3), 0.110, foot=0)
    for x in (-0.176, -0.044): crane(m, x, 0.082, 0.138, 0.070, Paint("steel", (0.30, 0.50, 0.80)))
    m.box(0.132, 0.007, 0.010, Paint("steel", (0.30, 0.50, 0.80)), -0.110, 0.080, 0.110, bottom=True)
    truck(m, 0.040, 0.116, 0.1)


# --- mines: the open pit in land.py is for ore; in a country full of mines most hills keep their shape ---

@work("colliery@6")
def tower_mine(m):
    """Tall winding tower of concrete with a coloured head, a hall at its foot, a covered belt to a silo, a tip that has turned green"""
    head = Paint("metal", (0.24, 0.48, 0.66))
    m.lathe([(0.100, -0.05), (0.060, 0.040), (0.026, 0.062), (0, 0.064)], 12, Paint("spoil", (0.66, 0.66, 0.58)), -0.140, 0, -0.080)
    m.box(0.044, 0.200, 0.040, CONCRETE.shade(1.12), 0.010, 0, -0.050, foot=FOOT)
    m.box(0.062, 0.044, 0.056, head, 0.010, 0.200, -0.050, top=FLAT, bottom=True)
    m.box(0.064, 0.010, 0.058, GLASS, 0.010, 0.214, -0.050)
    for k in range(3): m.box(0.012, 0.030, 0.003, GLASS, 0.010, 0.050 + k * 0.050, -0.0295)
    m.box(0.120, 0.046, 0.062, Paint("corrugated", (0.86, 0.90, 0.94)), 0.022, 0, 0.004, foot=FOOT, top=FLAT)
    m.box(0.122, 0.008, 0.064, head, 0.022, 0.036, 0.004)
    m.lathe([(0.034, FOOT), (0.034, 0.090), (0.012, 0.112), (0, 0.112)], 14, CONCRETE.shade(1.2), 0.156, 0, -0.020)
    m.bar((0.040, 0.150, -0.046), (0.150, 0.118, -0.022), 0.0080, Paint("corrugated", (0.80, 0.84, 0.86)), sides=4)
    m.bar((0.098, -0.02, -0.034), (0.098, 0.128, -0.034), 0.0030, STEEL, sides=4)
    m.box(0.080, 0.030, 0.044, Paint("brick_ground", (0.94, 0.70, 0.58)), -0.086, 0, 0.066, foot=FOOT, top=FLAT)
    m.box(0.060, 0.010, 0.003, GLASS, -0.086, 0.012, 0.0885)
    m.box(0.150, 0.003, 0.046, ASPHALT, 0.044, 0, 0.066, foot=-0.03)
    for i in range(4): car(m, -0.006 + i * 0.024, 0.056, math.pi / 2, CARS[i])
    truck(m, 0.128, 0.070, 0.1, 0.003)
    trees(m, ((-0.172, 0.040), (-0.148, 0.084), (0.196, 0.030), (-0.060, -0.110)), 0.052)


@work("headframe@6")
def old_shaft(m):
    """An older mine kept going, close together for a steep hill: red lattice frame over the shaft, brick winding house with its stack, a small tip, a lorry"""
    red = Paint("steel", (1.10, 0.34, 0.24))
    m.lathe([(0.062, -0.06), (0.038, 0.030), (0.010, 0.060), (0, 0.062)], 10, Paint("dirt", (0.60, 0.55, 0.50)), -0.082, 0, -0.044)
    for a in (-1, 1):
        for b in (-1, 1): m.bar((-0.010 + a * 0.020, 0, -0.012 + b * 0.018), (-0.010 + a * 0.012, 0.176, -0.012 + b * 0.011), 0.0048, red, 0.0040, 4)
        m.bar((0.066, 0, -0.012 + a * 0.020), (0.002, 0.170, -0.012 + a * 0.011), 0.0052, red, 0.0040, 4)
    for k in range(4 if m.fine else 1):
        y0, y1 = 0.018 + k * 0.038, 0.056 + k * 0.038
        for b in (-1, 1): m.bar((-0.029, y0, -0.012 + b * 0.017), (0.008, y1, -0.012 + b * 0.014), 0.0014, red, sides=3); m.bar((0.009, y0, -0.012 + b * 0.017), (-0.028, y1, -0.012 + b * 0.014), 0.0014, red, sides=3)
    m.box(0.036, 0.004, 0.030, red, -0.010, 0.174, -0.012, bottom=True)
    for z in (-0.019, -0.005): wheel(m, -0.010, 0.192, z, 0.018, 10 if m.fine else 6, STEEL)
    m.box(0.046, 0.026, 0.044, BRICK, -0.010, 0, -0.012, top=FLAT)
    m.box(0.060, 0.042, 0.052, BRICK, 0.082, 0, -0.012, foot=FOOT); m.gable(0.064, 0.054, 0.042, 0.018, SLATE, BRICK, 0.003, 0.082, -0.012)
    for x in (0.066, 0.082, 0.098): m.box(0.008, 0.016, 0.003, GLASS, x, 0.014, 0.0145)
    m.lathe([(0.0090, FOOT), (0.0064, 0.128), (0.0076, 0.132), (0.0050, 0.132)], 9, BRICK, 0.104, 0, -0.052)
    heap(m, -0.052, 0.040, 0.026, 0.020, ORE); truck(m, 0.012, 0.042, 0.2, 0.006)
    trees(m, ((-0.112, 0.022), (0.124, 0.036)), 0.050)


@work("drift@6")
def drift_mine(m):
    """A road into the hill through a wall of concrete, sheds stepping down the slope for sorting by water, two round tanks, ore under a dome"""
    # Way in
    m.box(0.112, 0.062, 0.020, CONCRETE, -0.100, 0, -0.050, foot=FOOT)
    for s in (-1, 1): m.box(0.014, 0.046, 0.070, CONCRETE.shade(0.92), -0.100 + s * 0.050, 0, -0.012, foot=FOOT)
    m.box(0.050, 0.040, 0.003, DARK, -0.100, 0, -0.039); m.box(0.054, 0.006, 0.005, YELLOW, -0.100, 0.041, -0.038)
    truck(m, -0.096, 0.012, -1.4, 0.0)
    # Sorting: three roofs one above the other
    for i, (x, h) in enumerate(((0.010, 0.100), (0.058, 0.072), (0.106, 0.046))):
        m.box(0.052, h, 0.084, Paint("corrugated", (0.50, 0.66, 0.58) if i != 1 else (0.86, 0.90, 0.88)), x, 0, -0.060, foot=FOOT)
        m.gable(0.052, 0.084, h, 0.012, SHEET, Paint("corrugated", (0.50, 0.66, 0.58)), 0.003, x, -0.060)
        m.box(0.036, 0.010, 0.003, GLASS, x, h - 0.020, -0.0175)
    m.bar((-0.076, 0.030, -0.030), (-0.010, 0.094, -0.050), 0.0060, YELLOW, sides=4)
    # Settling tanks
    for x, z in ((0.050, 0.032), (0.116, 0.044)):
        m.lathe([(0.032, FOOT), (0.032, 0.012), (0.028, 0.012), (0.028, 0.008)], 14, CONCRETE.shade(1.1), x, 0, z)
        m.lathe([(0.028, 0.008), (0, 0.008)], 14, Paint("pool", (0.60, 0.80, 0.78)), x, 0, z)
        m.box(0.056, 0.004, 0.005, STEEL, x, 0.013, z, bottom=True)
    # Ore under a dome
    m.lathe([(0.052, FOOT), (0.052, 0.008), (0.044, 0.030), (0.026, 0.046), (0, 0.052)], 14, Paint("sheet", (0.92, 0.94, 0.94)), -0.030, 0, 0.074)
    m.bar((0.010, 0.056, -0.018), (-0.030, 0.056, 0.074), 0.0044, YELLOW, sides=4)
    heap(m, 0.184, -0.040, 0.034, 0.030, ORE)
    trees(m, ((-0.176, 0.030), (-0.164, -0.040), (0.180, 0.066), (-0.110, 0.090)), 0.052)


# --- trade ---

@work("market@6")
def market_hall(m):
    """Market under a wavy roof on slender posts, stalls in rows, a small square with trees and a fountain, vans behind"""
    m.box(0.340, 0.004, 0.220, PAVING, 0, 0, 0.010, foot=FOOT)
    hues = ((0.74, 0.40, 0.28), (0.88, 0.80, 0.64), (0.50, 0.62, 0.52))
    for i, c in enumerate(hues): m.vault(0.076, 0.110, 0.062, 0.026, Paint("sheet", c), LARCH, -0.088 + i * 0.078, -0.044, parts=6)
    for i in range(4):
        for z in (-0.096, 0.008): m.bar((-0.126 + i * 0.078, 0, z), (-0.126 + i * 0.078, 0.064, z), 0.0030, LARCH, sides=4)
    m.box(0.228, 0.040, 0.026, LARCH, -0.010, 0, -0.084, foot=0)
    for i in range(6): m.box(0.022, 0.014, 0.018, Paint("planks", (0.8, 0.6, 0.44)), -0.112 + i * 0.040, 0, -0.030, top=Paint("garden", ((1.2, 0.7, 0.5), (0.9, 1.1, 0.6), (1.3, 1.1, 0.5))[i % 3]))
    for i in range(6 if m.fine else 4):
        x, z = -0.126 + i * (0.034 if m.fine else 0.052), 0.056 + 0.022 * (i % 2)
        m.box(0.020, 0.010, 0.014, LARCH, x, 0, z); m.gable(0.026, 0.020, 0.024, 0.008, Paint("metal", hues[i % 3]), WHITE, 0.0, x, z)
    m.lathe([(0.026, 0.004), (0.026, 0.012), (0.021, 0.012), (0.021, 0.008), (0, 0.008)], 12, STONE, 0.118, 0, 0.068)
    m.lathe([(0.020, 0.0095), (0, 0.0095)], 12, Paint("pool", (0.8, 1, 1)), 0.118, 0, 0.068)
    m.box(0.046, 0.062, 0.070, WHITE, 0.140, 0, -0.056, foot=FOOT, top=FLAT); m.box(0.047, 0.010, 0.060, GLASS, 0.140, 0.020, -0.056); m.box(0.047, 0.010, 0.060, GLASS, 0.140, 0.042, -0.056)
    trees(m, ((0.080, 0.100), (0.156, 0.098), (0.158, 0.022), (-0.158, 0.106), (-0.156, 0.030)), 0.048)
    for i in range(3): car(m, -0.060 + i * 0.030, -0.116, math.pi / 2, CARS[(i * 2 + 1) % 6])



@work("post@6", "retail@6")
def retail_park(m):
    """Supermarket with coloured fronts, a filling station with its canopy, a tall sign, a car park with trees"""
    m.box(0.360, 0.004, 0.230, ASPHALT, 0, 0, 0.010, foot=FOOT)
    for x, w, h, c in ((-0.112, 0.116, 0.050, (0.20, 0.46, 0.76)), (0.000, 0.098, 0.044, (0.90, 0.42, 0.16)), (0.092, 0.078, 0.056, (0.30, 0.62, 0.34))):
        m.box(w, h, 0.070, PALE, x, 0, -0.068, foot=FOOT, top=FLAT)
        m.box(w * 0.62, h + 0.010, 0.012, Paint("metal", c), x, 0, -0.030, foot=FOOT)
        m.box(w * 0.40, 0.022, 0.004, GLASS, x, 0.004, -0.023)
        m.box(w * 0.34, 0.009, 0.003, WHITE, x, h - 0.006, -0.0235)
        if m.fine:
            for i in range(2): m.box(0.014, 0.008, 0.012, SHEET, x - 0.022 + i * 0.040, h, -0.080)
    panels(m, -0.112, -0.074, 0.050, 5, 2)
    m.box(0.076, 0.006, 0.046, Paint("metal", (0.92, 0.24, 0.18)), 0.130, 0.042, 0.066, bottom=True)
    for x in (0.106, 0.154):
        m.bar((x, 0, 0.066), (x, 0.043, 0.066), 0.0026, STEEL, sides=4)
        m.box(0.008, 0.016, 0.006, WHITE, x + 0.009, 0.004, 0.066)
    m.bar((0.072, 0, 0.112), (0.072, 0.130, 0.112), 0.0040, STEEL, sides=5)
    for i, c in enumerate(((0.92, 0.24, 0.18), (0.96, 0.80, 0.22), (0.20, 0.46, 0.76))): m.box(0.038, 0.017, 0.006, Paint("metal", c), 0.072, 0.074 + i * 0.019, 0.112, bottom=True)
    rng = np.random.default_rng(3)
    for row in range(3):
        for i in range(8 if m.fine else 4):
            if rng.random() < 0.66: car(m, -0.158 + i * (0.026 if m.fine else 0.056), 0.012 + row * 0.044, math.pi / 2, CARS[rng.integers(0, 6)])
    trees(m, ((-0.172, 0.112), (-0.060, 0.112), (0.034, 0.108)), 0.044)


@work("post@7")
def logistics(m):
    """Goods come by themselves: a white hall as long as a street with cells on its roof, lorries backed up to it, a pad for flying couriers"""
    m.box(0.380, 0.004, 0.230, ASPHALT.shade(1.15), 0, 0, 0.010, foot=FOOT)
    m.box(0.270, 0.062, 0.110, PALE, -0.046, 0, -0.046, foot=FOOT, top=FLAT)
    m.box(0.272, 0.010, 0.112, Paint("metal", (0.14, 0.56, 0.62)), -0.046, 0.044, -0.046)
    panels(m, -0.046, -0.050, 0.062, 12 if m.fine else 5, 4 if m.fine else 2, 0.018 if m.fine else 0.044, 0.014 if m.fine else 0.030)
    for i in range(7): m.box(0.022, 0.024, 0.004, DARK.shade(2.4), -0.160 + i * 0.038, 0.006, 0.011)
    for i, c in ((0, 0), (2, 1), (3, 4), (5, 2), (6, 5)):
        with m.at(-0.160 + i * 0.038, 0.046, 0.004, math.pi / 2):
            m.box(0.054, 0.024, 0.018, Paint("corrugated", CARS[c]), 0.004, 0.006, 0); m.box(0.013, 0.018, 0.017, WHITE, -0.034, 0.003, 0)
    m.box(0.070, 0.096, 0.076, GLASS, 0.140, 0, -0.054, foot=FOOT, top=FLAT)
    m.box(0.072, 0.010, 0.078, WHITE, 0.140, 0.092, -0.054)
    m.lathe([(0.040, 0), (0.040, 0.010), (0, 0.010)], 14, CONCRETE.shade(1.2), 0.142, 0, 0.066)
    m.lathe([(0.028, 0.0105), (0.024, 0.0105)], 14, YELLOW, 0.142, 0, 0.066)
    for x, y, z in ((0.142, 0.012, 0.066), (0.110, 0.120, 0.020), (0.166, 0.150, 0.050)):
        m.box(0.012, 0.005, 0.012, DARK, x, y, z, bottom=True)
        for a in (-1, 1):
            for b in (-1, 1): m.box(0.010, 0.0015, 0.010, STEEL, x + a * 0.011, y + 0.005, z + b * 0.011, bottom=True)
    trees(m, ((-0.176, 0.112), (-0.080, 0.114), (0.060, 0.112)), 0.044)


# --- woods ---

@work("lodge@6")
def nature_lodge(m):
    """Large timber house with a glass front on a deck, two cabins, a high watch tower, a jeep: people come to look now"""
    roof = Paint("sheet", (0.30, 0.40, 0.36))
    def tent(w, d, h, paint, x, z, turn=0.0):
        """Roof down to the ground, glass in front"""
        with m.at(x, z, 0, turn):
            for s in (-1, 1): m.slope((s * w / 2, 0.0, d / 2 * s), (s * w / 2, 0.0, -d / 2 * s), (0, h, -d / 2 * s), (0, h, d / 2 * s), paint, 0.004)
            m.face([(-w / 2 + 0.006, 0, d / 2 - 0.006), (w / 2 - 0.006, 0, d / 2 - 0.006), (0, h - 0.008, d / 2 - 0.006)], [(0, 0), (0.12, 0), (0.06, 1)], GLASS, (0, 0, 1))
            m.face([(w / 2 - 0.006, 0, -d / 2 + 0.006), (-w / 2 + 0.006, 0, -d / 2 + 0.006), (0, h - 0.008, -d / 2 + 0.006)], [(0, 0), (0.12, 0), (0.06, 1)], LARCH, (0, 0, -1))
            for s in (-1, 1): m.bar((s * (w / 2 - 0.004), 0, d / 2 - 0.004), (0, h - 0.004, d / 2 - 0.004), 0.0026, LARCH, sides=3)
    m.box(0.150, 0.010, 0.140, LARCH.shade(0.8), 0, 0, 0.010, foot=FOOT)
    with m.at(0, -0.006, 0.010): tent(0.110, 0.086, 0.104, roof, 0, 0)
    for x in (-0.050, 0.030): m.box(0.020, 0.008, 0.010, TIMBER, x, 0.010, 0.060)
    tent(0.054, 0.050, 0.056, roof, 0.126, 0.030, -0.5); tent(0.054, 0.050, 0.056, roof, -0.128, 0.040, 0.6)
    for a in (-1, 1):
        for b in (-1, 1): m.bar((0.110 + a * 0.020, -0.03, -0.070 + b * 0.020), (0.110 + a * 0.012, 0.150, -0.070 + b * 0.012), 0.0028, TIMBER, sides=4)
    m.box(0.038, 0.022, 0.038, LARCH, 0.110, 0.150, -0.070, bottom=True)
    m.gable(0.040, 0.040, 0.176, 0.014, roof, LARCH, 0.007, 0.110, -0.070)
    with m.at(0.040, 0.104, 0, 0.3, 1.2):
        m.box(0.036, 0.011, 0.016, Paint("metal", (0.42, 0.48, 0.34)), 0, 0.005, 0); m.box(0.022, 0.010, 0.015, GLASSY, -0.004, 0.016, 0, top=WHITE)
        for x in (-0.011, 0.012):
            for s in (-1, 1): tyre(m, x, s * 0.008, 0.0060, 0.004)


@work("sawmill@6")
def timber_works(m):
    """Hall under a curved roof of glued beams, a yard of logs under a gantry, a belt to the chip heap, packs of boards"""
    m.box(0.210, 0.040, 0.084, LARCH, -0.010, 0, -0.050, foot=FOOT)
    m.vault(0.214, 0.092, 0.040, 0.032, Paint("sheet", (0.36, 0.52, 0.46)), LARCH.shade(0.9), -0.010, -0.050)
    m.box(0.150, 0.018, 0.004, GLASS, -0.016, 0.018, -0.007)
    for x in (-0.100, -0.052, -0.004, 0.044, 0.088): m.box(0.006, 0.040, 0.006, LARCH.shade(1.15), x, 0, -0.006)
    n = 5 if m.fine else 3
    for row in range(3):
        for i in range(n - row): log(m, (-0.180, 0.009 + row * 0.014, 0.034 + (i + row / 2) * 0.017), (-0.080, 0.009 + row * 0.014, 0.034 + (i + row / 2) * 0.017), 0.0085)
    crane(m, -0.130, 0.018, 0.118, 0.086, YELLOW)
    m.bar((0.098, 0.030, -0.050), (0.168, 0.080, -0.030), 0.0046, RUST, sides=4)
    heap(m, 0.172, -0.020, 0.040, 0.040, Paint("dirt", (1.24, 1.06, 0.76)))
    for i in range(12 if m.fine else 6): m.box(0.034, 0.013, 0.018, Paint("planks", (1.10, 0.92, 0.66)) if i % 3 else WHITE, -0.040 + (i % 3) * 0.042, 0.013 * (i // 6), 0.050 + (i // 3 % 2) * 0.026, foot=0)
    with m.at(0.124, 0.070, 0, 1.3):
        m.box(0.016, 0.022, 0.018, Paint("metal", (0.20, 0.44, 0.70)), 0.040, 0.005, 0); m.box(0.064, 0.004, 0.018, IRON, -0.004, 0.008, 0)
        for i in range(3): log(m, (-0.036, 0.018 + 0.010 * (i == 2), (i % 2) * 0.012 - 0.006 if i < 2 else 0), (0.026, 0.018 + 0.010 * (i == 2), (i % 2) * 0.012 - 0.006 if i < 2 else 0), 0.0062)
        for x in (-0.026, -0.010, 0.038):
            for s in (-1, 1): tyre(m, x, s * 0.009, 0.0060, 0.004)


# --- great people's works ---

@work("academy@6")
def observatory(m):
    """A radio telescope as high as its institute: glass laboratories with a lecture hall, a white dome, lawns"""
    m.box(0.130, 0.084, 0.054, GLASS, -0.110, 0, -0.070, foot=FOOT, top=FLAT); m.box(0.134, 0.008, 0.058, WHITE, -0.110, 0.084, -0.070)
    m.box(0.054, 0.050, 0.096, BANDS, -0.160, 0, 0.006, foot=FOOT, top=FLAT)
    m.lathe([(0.040, FOOT), (0.044, 0.030), (0.030, 0.036), (0, 0.038)], 16, PALE, -0.070, 0, 0.014)
    panels(m, -0.110, -0.070, 0.092, 5, 2)
    # The telescope on its turning mount
    m.lathe([(0.052, FOOT), (0.052, 0.010), (0, 0.010)], 16, CONCRETE.shade(1.15), 0.096, 0, -0.020)
    for s in (-1, 1):
        m.bar((0.096 + s * 0.034, 0.008, -0.052), (0.096 + s * 0.022, 0.096, -0.026), 0.0050, WHITE, sides=4)
        m.bar((0.096 + s * 0.034, 0.008, 0.012), (0.096 + s * 0.022, 0.096, -0.026), 0.0050, WHITE, sides=4)
    m.bar((0.066, 0.096, -0.026), (0.126, 0.096, -0.026), 0.0070, IRON, sides=6)
    dish(m, 0.096, 0.104, -0.018, 0.092, 1.9, 0.75, Paint("plaster", (1.05, 1.05, 1.06)))
    m.lathe([(0.026, FOOT), (0.026, 0.030)], 12, WHITE, 0.030, 0, 0.074); m.dome(0.027, 0.024, 0.030, PALE, 12, 0.030, 0.074, 4)
    for x, z, w, d in ((0.0, 0.034, 0.008, 0.150), (-0.080, 0.080, 0.170, 0.008)): m.box(w, 0.0055, d, PAVING, x, 0, z)
    trees(m, ((-0.180, 0.092), (-0.120, 0.098), (-0.020, 0.092), (0.120, 0.090), (0.176, 0.060), (0.180, -0.070)), 0.056)


@work("landmark@6")
def memorial(m):
    """Two fins of steel that lean towards each other over a long basin, terraces, flags, rows of trees"""
    m.box(0.340, 0.006, 0.250, Paint("paving", (0.98, 0.97, 0.94)), 0, 0, 0.010, foot=FOOT)
    m.box(0.200, 0.014, 0.090, PAVING, 0, 0, -0.056, foot=FOOT); m.box(0.170, 0.024, 0.066, WHITE, 0, 0, -0.056, foot=FOOT, top=PAVING)
    steel = Paint("steel", (1.02, 1.05, 1.10))
    n = 9 if m.fine else 4
    for s in (-1, 1):
        def at(t, out): return (s * (0.066 - 0.054 * t ** 0.7 + out * 0.024 * (1 - t) ** 0.8), 0.024 + 0.250 * t, -0.056)
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            w0, w1 = 0.017 * (1 - t0) + 0.003, 0.017 * (1 - t1) + 0.003
            a, b, c, d = at(t0, 1), at(t0, 0), at(t1, 0), at(t1, 1)
            for (p, q, wp, wq) in ((a, d, w0, w1), (c, b, w1, w0)):
                e = 1 if p is a else -1
                quad = [(p[0], p[1], wp + p[2]), (p[0], p[1], -wp + p[2]), (q[0], q[1], -wq + q[2]), (q[0], q[1], wq + q[2])]
                m.face(quad if s * e > 0 or True else quad[::-1], [(0, 0), (.05, 0), (.05, .5), (0, .5)], steel, (s * e, 0.2, 0)); m.face(quad[::-1], [(0, 0), (.05, 0), (.05, .5), (0, .5)], steel, (s * e, 0.2, 0))
            for f in (-1, 1):
                quad = [(b[0], b[1], b[2] + f * w0), (a[0], a[1], a[2] + f * w0), (d[0], d[1], d[2] + f * w1), (c[0], c[1], c[2] + f * w1)]
                m.face(quad, [(0, 0), (.05, 0), (.05, .5), (0, .5)], steel.shade(0.9), (0, 0, f)); m.face(quad[::-1], [(0, 0), (.05, 0), (.05, .5), (0, .5)], steel.shade(0.9), (0, 0, f))
    m.lathe([(0.012, 0.150), (0.016, 0.166), (0.012, 0.182), (0, 0.186)], 10, Paint("metal", (1.0, 0.78, 0.30)), 0, 0, -0.056)
    m.box(0.070, 0.0085, 0.130, WHITE, 0, 0, 0.062, foot=FOOT); m.box(0.058, 0.0095, 0.118, POOL, 0, 0, 0.062)
    for s in (-1, 1):
        for z in (0.012, 0.054, 0.096): m.tree(s * 0.066, z, 0.052)
        for z in (-0.080, -0.030): m.flag(s * 0.136, 0.006, z, 0.110, 0.036)
        for z in (0.030, 0.090): m.box(0.040, 0.012, 0.030, LAWN, s * 0.126, 0, z, foot=0)


@work("chapel@3")
def parish_church(m):
    """Nave with aisles and buttresses, a west tower with a spire, a walled churchyard"""
    stone = Paint("ashlar", (0.92, 0.88, 0.80))
    m.box(0.084, 0.060, 0.170, stone, 0, 0, -0.030, foot=FOOT)
    m.gable(0.170, 0.056, 0.088, 0.044, SLATE, stone, 0.005, 0, -0.030, math.pi / 2)
    m.box(0.056, 0.090, 0.168, stone.shade(1.03), 0, 0, -0.030, foot=FOOT)
    for s in (-1, 1):
        m.slope((s * 0.050, 0.056, 0.054 * s - 0.030 - (0 if s > 0 else 0)), (s * 0.050, 0.056, -0.054 * s - 0.030), (s * 0.028, 0.078, -0.054 * s - 0.030), (s * 0.028, 0.078, 0.054 * s - 0.030), SLATE, 0.003)
        for i in range(5): m.box(0.012, 0.050, 0.008, stone.shade(0.92), s * 0.046, 0, -0.100 + i * 0.036, foot=FOOT)
        for i in range(4): m.box(0.002, 0.026, 0.010, DARK, s * 0.0425, 0.018, -0.082 + i * 0.036)
    m.box(0.056, 0.150, 0.050, stone, 0, 0, 0.074, foot=FOOT)
    for s in (-1, 1): m.box(0.010, 0.026, 0.051, DARK, s * 0.010, 0.112, 0.074); m.box(0.057, 0.026, 0.008, DARK, 0, 0.112, 0.074 + s * 0.010)
    m.box(0.062, 0.006, 0.056, stone.shade(1.08), 0, 0.148, 0.074, bottom=True)
    m.lathe([(0.034, 0.154), (0.012, 0.214), (0, 0.290)], 8, SLATE, 0, 0, 0.074, start=0.0625)
    m.bar((0, 0.288, 0.074), (0, 0.312, 0.074), 0.0016, IRON, sides=3); m.bar((-0.008, 0.303, 0.074), (0.008, 0.303, 0.074), 0.0014, IRON, sides=3)
    m.box(0.020, 0.036, 0.004, DARK, 0, 0, 0.100); m.lathe([(0.011, 0.074), (0, 0.075)], 8, WHITE, 0, 0, 0)
    for a, b, c, d in ((-0.120, 0.0, 0.005, 0.240), (0.120, 0.0, 0.005, 0.240), (0.0, -0.140, 0.240, 0.005), (-0.076, 0.120, 0.090, 0.005), (0.076, 0.120, 0.090, 0.005)): m.box(c, 0.013, d, FIELD, a, 0, b, foot=FOOT)
    for i in range(10 if m.fine else 4): m.box(0.007, 0.011, 0.002, GREY, (-1) ** i * (0.080 + 0.012 * (i % 3)), 0, -0.090 + i * 0.020)


@work("chapel@6")
def modern_church(m):
    """A roof like folded hands with glass between, a bell tower of two slabs, a square with a cross"""
    white = Paint("plaster", (1.06, 1.05, 1.02))
    m.box(0.240, 0.006, 0.220, Paint("paving", (0.96, 0.94, 0.90)), 0, 0, 0.010, foot=FOOT)
    copper = Paint("sheet", (0.46, 0.66, 0.58))
    n = 4
    for i in range(n):
        z0, z1 = 0.050 - i * 0.042, 0.050 - (i + 1) * 0.042 + 0.006
        h, w = 0.160 - i * 0.014, 0.066 + i * 0.004
        for s in (-1, 1): m.slope((s * w, 0.004, z0 if s > 0 else z1), (s * w, 0.004, z1 if s > 0 else z0), (0, h, z1 if s > 0 else z0), (0, h, z0 if s > 0 else z1), copper, 0.005)
        m.face([(-w + 0.006, 0.004, z0 - 0.003), (w - 0.006, 0.004, z0 - 0.003), (0, h - 0.010, z0 - 0.003)], [(0, 0), (0.12, 0), (0.06, 1)], GLASS, (0, 0, 1))
        for s in (-1, 1): m.bar((s * (w - 0.002), 0.004, z0), (0, h, z0), 0.0034, white, sides=4)
    for s in (-1, 1): m.box(0.007, 0.220, 0.030, white, 0.108 + s * 0.011, 0, 0.040, foot=FOOT)
    for i in range(3): m.lathe([(0.008, 0.150 + i * 0.022), (0.006, 0.160 + i * 0.022), (0, 0.163 + i * 0.022)], 7, Paint("metal", (0.80, 0.62, 0.28)), 0.108, 0, 0.040)
    m.bar((0.108, 0.216, 0.040), (0.108, 0.262, 0.040), 0.0024, IRON, sides=4); m.bar((0.094, 0.246, 0.040), (0.122, 0.246, 0.040), 0.0020, IRON, sides=4)
    m.bar((-0.090, 0, 0.080), (-0.090, 0.060, 0.080), 0.0030, WOOD, sides=4); m.bar((-0.106, 0.044, 0.080), (-0.074, 0.044, 0.080), 0.0026, WOOD, sides=4)
    for x, z in ((-0.030, 0.092), (0.020, 0.098), (0.046, 0.084)): man(m, x, z, CARS[abs(int(x * 100)) % 6], 0.028)


@work("customs@6")
def terminal(m):
    """Trade of the whole world: boxes by the hundred under two tall cranes, a glass hall like a ship's bow, lanes with gates"""
    m.box(0.420, 0.004, 0.260, ASPHALT, 0, 0, 0.010, foot=FOOT)
    rng = np.random.default_rng(12)
    colours = ((0.76, 0.24, 0.18), (0.18, 0.36, 0.64), (0.28, 0.54, 0.36), (0.92, 0.62, 0.18), (0.84, 0.84, 0.82), (0.30, 0.62, 0.72))
    for row in range(5 if m.fine else 3):
        for i in range(6):
            for level in range(int(rng.integers(2, 5))): m.box(0.036, 0.0155, 0.0145, Paint("corrugated", colours[rng.integers(0, 6)]), -0.180 + i * 0.039, 0.004 + level * 0.016, -0.098 + row * (0.017 if m.fine else 0.030))
    blue = Paint("steel", (0.24, 0.46, 0.80))
    for x in (-0.130, -0.030): crane(m, x, -0.114, -0.008, 0.120, blue, 0.030)
    # The hall
    q = [(0.070, -0.104), (0.190, -0.104), (0.190, -0.024), (0.104, 0.004)]
    m.walls([(x, z) for x, z in q[::-1]], 0.004, 0.092, GLASS, below=0.05); m.cover([(x, z) for x, z in q[::-1]], 0.092, WHITE)
    m.box(0.130, 0.008, 0.092, WHITE, 0.132, 0.094, -0.058)
    m.box(0.160, 0.007, 0.040, WHITE, 0.110, 0.040, 0.064, bottom=True)
    for i in range(4):
        x = 0.044 + i * 0.044
        m.box(0.007, 0.040, 0.012, STEEL, x, 0, 0.064)
        if i < 3:
            with m.at(x + 0.022, 0.078 + 0.012 * i, 0.004, math.pi / 2): m.box(0.044, 0.018, 0.015, Paint("corrugated", colours[i * 2 % 6]), 0, 0.005, 0); m.box(0.011, 0.015, 0.014, WHITE, 0.030, 0.004, 0)
    for i in range(4):
        with m.at(-0.170 + i * 0.054, 0.086, 0.004, 0): m.box(0.040, 0.017, 0.014, Paint("corrugated", colours[(i * 3 + 1) % 6]), 0, 0.005, 0); m.box(0.011, 0.014, 0.013, WHITE, 0.028, 0.004, 0)
    for i in range(3): m.flag(0.196, 0.004, 0.006 + i * 0.026, 0.120, 0.034)


@work("home")
def bungalow(m):
    """How people live beside it: white walls, a low roof, a garage, a lawn with a hedge"""
    m.box(0.070, 0.030, 0.044, Paint("plaster", (1.04, 1.02, 0.98)), -0.018, 0, -0.016, foot=FOOT)
    m.lean(0.078, 0.052, 0.030, 0.044, Paint("sheet", (0.40, 0.44, 0.50)), WHITE, -0.018, -0.016)
    m.box(0.036, 0.018, 0.004, GLASS, -0.026, 0.006, 0.0065)
    m.box(0.030, 0.024, 0.036, BRICK, 0.036, 0, -0.018, foot=FOOT, top=FLAT); m.box(0.020, 0.018, 0.003, WHITE, 0.036, 0, 0.001)
    m.box(0.020, 0.005, 0.050, PAVING, 0.036, 0, 0.026)
    car(m, 0.036, 0.026, math.pi / 2, CARS[1])
    for x, z, w, d in ((-0.062, 0.004, 0.006, 0.096), (0.0, -0.044, 0.126, 0.006)): m.box(w, 0.012, d, Paint("foliage", (0.40, 0.54, 0.28)), x, 0, z)
    m.tree(-0.044, 0.036, 0.050)
