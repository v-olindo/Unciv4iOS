"""Public buildings, walls and harbour of the Mediterranean cities"""
import math
import numpy as np
from mesh import Model, Paint, STOREY, FOOT, WALL, ROOF, NATION1, NATION2
import houses

MARBLE = Paint("marble", (0.97, 0.94, 0.88))
FLUTED = Paint("flutes", (0.98, 0.95, 0.89))
TRAVERTINE = Paint("ashlar", (0.98, 0.91, 0.78))
TERRACOTTA = Paint("tiles", (0.92, 0.52, 0.35))
OCHRE = Paint("plaster", (0.90, 0.72, 0.50))
GOLD = Paint("metal", (0.95, 0.72, 0.28))
BRONZE = Paint("metal", (0.55, 0.40, 0.24))
PAVING = Paint("paving", (0.98, 0.94, 0.86))
RUBBLE = Paint("rubble", (0.90, 0.82, 0.68))


def pediment(m, w, d, y, rise, z, roof=TERRACOTTA, trim=MARBLE, back=True):
    """Low gable roof with its ridge running back, a triangle with figures at the front"""
    with m.at(0, z, 0, math.pi / 2):
        m.gable(d, w, y, rise, roof, trim, 0.006, thick=0.006, end=0.006)
    if m.fine:
        for x, h in ((0, rise), (-w / 2, 0.0), (w / 2, 0.0)): m.lathe([(0.004, y + h), (0.006, y + h + 0.008), (0, y + h + 0.018)], 5, GOLD, x, 0, z + d / 2)
        for i in range(-3, 4):   # figures in the triangle
            h = rise * 0.62 * (1 - abs(i) / 4.2)
            m.box(0.007, h, 0.004, trim.shade(1.03), i * w * 0.095, y + 0.003, z + d / 2 + 0.002)


def temple(m, w=0.215, d=0.300, columns=6, h=0.120):
    """On a high podium with steps only at the front, as the Romans built them"""
    podium = 0.042
    m.box(w + 0.018, 0.008, d + 0.012, MARBLE.shade(0.95), foot=FOOT)
    m.box(w, podium - 0.008, d, MARBLE.shade(0.92), y=0.008, top=PAVING)
    if m.fine: m.box(w + 0.008, 0.005, d + 0.008, MARBLE, y=podium - 0.004)
    m.stairs(w * 0.72, 0, 0, podium, d / 2 + 0.050, d / 2, MARBLE.shade(0.97), 6)
    for s in (-1, 1):
        m.box(w * 0.14, podium * 0.9, 0.052, MARBLE, s * w * 0.43, 0, d / 2 + 0.026, foot=FOOT)
        if m.fine: m.lathe([(0.006, podium * .9), (0.007, podium * .9 + 0.014), (0.003, podium * .9 + 0.03), (0, podium * .9 + 0.034)], 6, BRONZE, s * w * 0.43, 0, d / 2 + 0.030)
    top = podium + 0.001
    r = 0.0085
    zf = d / 2 - 0.016
    m.colonnade(-w / 2 + 0.014, zf, w / 2 - 0.014, zf, columns, top, h, r, FLUTED, 8)
    for s in (-1, 1): m.colonnade(s * (w / 2 - 0.014), zf, s * (w / 2 - 0.014), -d / 2 + 0.014, 8, top, h, r, FLUTED, 8, ends=False)
    # The hall, with its door
    depth = d * 0.62
    cz = -d / 2 + depth / 2 + 0.014
    m.box(w - 0.050, h, depth, MARBLE.shade(0.90), 0, top, cz)
    m.sheet((-0.020, top, cz + depth / 2 + 0.001), (0.020, top, cz + depth / 2 + 0.001), (0.020, top + h * 0.68, cz + depth / 2 + 0.001), (-0.020, top + h * 0.68, cz + depth / 2 + 0.001), BRONZE.shade(0.55))
    y = top + h
    m.box(w, 0.018, d, MARBLE, y=y, bottom=True)
    if m.fine:
        m.box(w + 0.010, 0.005, d + 0.010, MARBLE.shade(1.02), y=y + 0.018, bottom=True)
        for i in range(12): m.box(0.004, 0.009, 0.003, Paint("plaster", (0.45, 0.30, 0.24)), (i - 5.5) * w / 12, y + 0.005, d / 2)
    pediment(m, w, d, y + 0.023, w * 0.20, 0)


def sanctuary(m):
    """The landmark of a classical city: the temple in its colonnaded court"""
    w, d = 0.46, 0.44
    m.box(w, 0.012, d, PAVING, foot=FOOT)
    with m.at(0, -0.035, 0.012): temple(m)
    # Porticoes on three sides, open towards the temple
    red = Paint("plaster", (0.72, 0.36, 0.28))
    depth, h = 0.042, 0.052
    for x, z, length, turn in ((-w / 2 + depth / 2, 0, d, math.pi / 2), (w / 2 - depth / 2, 0, d, -math.pi / 2), (0, -d / 2 + depth / 2, w - 2 * depth, 0)):
        with m.at(x, z, 0.012, turn):
            m.sheet((length / 2, 0, -depth / 2), (-length / 2, 0, -depth / 2), (-length / 2, h + 0.018, -depth / 2), (length / 2, h + 0.018, -depth / 2), OCHRE)
            m.sheet((-length / 2, 0, -depth / 2 + 0.004), (length / 2, 0, -depth / 2 + 0.004), (length / 2, h, -depth / 2 + 0.004), (-length / 2, h, -depth / 2 + 0.004), red)
            m.colonnade(-length / 2 + 0.006, depth / 2 - 0.006, length / 2 - 0.006, depth / 2 - 0.006, max(3, int(length / 0.036)), 0, h - 0.006, 0.0042, FLUTED.shade(0.98), 5)
            m.box(length, 0.007, 0.010, MARBLE, 0, h - 0.007, depth / 2 - 0.006, bottom=True)
            m.slope((-length / 2, h - 0.001, depth / 2 + 0.005), (length / 2, h - 0.001, depth / 2 + 0.005), (length / 2, h + 0.022, -depth / 2 - 0.002), (-length / 2, h + 0.022, -depth / 2 - 0.002), TERRACOTTA, 0.004)
            if m.fine:
                for s in (1, -1): m.face([(s * length / 2, 0, s * depth / 2), (s * length / 2, 0, -s * depth / 2), (s * length / 2, h + (0.021 if s > 0 else 0), -s * depth / 2), (s * length / 2, h + (0 if s > 0 else 0.021), s * depth / 2)], [(0, 0), (.1, 0), (.1, 1), (0, 1)], OCHRE)
    # Altar, statue
    m.box(0.036, 0.018, 0.022, MARBLE, 0.0, 0.012, 0.180)
    for s in (-1, 1):
        m.box(0.018, 0.022, 0.018, MARBLE, s * 0.115, 0.012, 0.175)
        if m.fine: figure(m, s * 0.115, 0.175, 0.034, 0.030, BRONZE if s > 0 else MARBLE)
    m.flag(0.150, 0.012, 0.185, 0.150, 0.085)


def figure(m, x, z, y, h, paint):
    """Standing statue"""
    m.lathe([(h * 0.16, y), (h * 0.13, y + h * 0.42), (h * 0.19, y + h * 0.70), (h * 0.10, y + h * 0.80)], 6, paint, x, 0, z)
    m.lathe([(h * 0.07, y + h * 0.80), (h * 0.10, y + h * 0.90), (0, y + h)], 6, paint, x, 0, z)


def amphitheatre(m, a=0.175, b=0.140, floors=3):
    """Oval, arcades outside, seats and sand inside"""
    sides = 24 if m.fine else 14
    storey = 0.034
    wall = Paint("arcade", (1.0, 0.93, 0.80))
    def ring(k, y): return [(math.sin(2 * math.pi * i / sides) * a * k, y, math.cos(2 * math.pi * i / sides) * b * k) for i in range(sides + 1)]
    def band(low, high, paint, v0=0, v1=1, inward=False, bays=1):
        for i in range(sides):
            q = [low[i], low[i + 1], high[i + 1], high[i]]
            u0, u1 = i * bays / 16, (i + 1) * bays / 16
            uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            if inward: q, uv = [q[1], q[0], q[3], q[2]], [uv[1], uv[0], uv[3], uv[2]]
            m.face(q, uv, paint)
    for f in range(floors):
        # The back is higher, as if the front had partly fallen: shows the inside to the player
        band(ring(1, f * storey + (FOOT if f == 0 else 0)), ring(1, (f + 1) * storey), wall)
    top = floors * storey
    attic = top + 0.016
    band(ring(1.005, top), ring(1.005, attic), TRAVERTINE)
    band(ring(1.005, attic), ring(0.94, attic), TRAVERTINE.shade(1.05))
    band(ring(0.94, attic), ring(0.94, top * 0.90), TRAVERTINE.shade(0.8), inward=False)
    # Seats in tiers
    seats = Paint("marble", (0.93, 0.87, 0.76))
    steps = 7 if m.fine else 3
    for i in range(steps):
        k0, k1 = 0.94 - 0.44 * i / steps, 0.94 - 0.44 * (i + 1) / steps
        y0, y1 = top * 0.90 - (top * 0.90 - 0.028) * i / steps, top * 0.90 - (top * 0.90 - 0.028) * (i + 1) / steps
        band(ring(k0, y0), ring(k1, y0), seats.shade(1.05 if i % 3 else 0.86))
        band(ring(k1, y0), ring(k1, y1), seats.shade(0.70))
    m.cover([(p[0], p[2]) for p in ring(0.50, 0)[:-1]], 0.028, Paint("dirt", (1.25, 1.12, 0.92)))
    if m.fine:
        for i in range(0, sides, 2):
            p, q = ring(1.01, attic)[i], ring(1.03, attic)[i]
            m.bar((p[0], attic - 0.004, p[2]), (q[0], attic + 0.018, q[2]), 0.0014, houses.TIMBER, 0.001, 3)


def basilica(m):
    """Market and law court: a high nave with windows between low aisles, a square with stalls before it"""
    w, d = 0.23, 0.10
    m.box(w + 0.02, 0.008, d + 0.02, PAVING, z=-0.05, foot=FOOT)
    h = 0.046
    m.box(w, h, d, OCHRE, 0, 0.008, -0.05)
    if m.fine: m.colonnade(-w / 2 + 0.008, 0.006, w / 2 - 0.008, 0.006, 9, 0.008, h - 0.004, 0.0046, FLUTED, 6)
    m.box(w, 0.006, 0.016, MARBLE, 0, h + 0.003, 0.004, bottom=True)
    for s in (1, -1):
        with m.at(0, -0.05, 0, 0 if s > 0 else math.pi):
            m.slope((-w / 2 - 0.005, h + 0.008, d / 2 + 0.014 * (s > 0) + 0.004), (w / 2 + 0.005, h + 0.008, d / 2 + 0.014 * (s > 0) + 0.004), (w / 2 + 0.005, h + 0.026, 0.026), (-w / 2 - 0.005, h + 0.026, 0.026), TERRACOTTA, 0.004)
    nave = Paint("stucco_ground", (0.96, 0.90, 0.80))
    m.walls(m.ring(w * 0.94, 0.052, 0, -0.05), h + 0.010, h + 0.052, nave)
    m.gable(w * 0.94, 0.052, h + 0.052, 0.016, TERRACOTTA, OCHRE, 0.007, 0, -0.05)
    for i in range(5): stall(m, -0.095 + i * 0.048 + 0.01 * (i % 2), 0.052 + 0.028 * (i % 2), 0.2 * (i - 2), i)


def stall(m, x, z, turn, i=0):
    """Awning on poles over crates"""
    with m.at(x, z, 0, turn):
        colours = [(0.98, 0.95, 0.88), (0.92, 0.78, 0.50), (0.62, 0.72, 0.78)]
        paint = Paint("awning" if i % 2 == 0 else "cloth", colours[i % 3])
        for s in (1, -1): m.slope((-0.017 * s, 0.022, 0.014 * s), (0.017 * s, 0.022, 0.014 * s), (0.017 * s, 0.031, 0), (-0.017 * s, 0.031, 0), paint, 0)
        if m.fine:
            for px in (-0.015, 0.015):
                for pz in (-0.012, 0.012): m.bar((px, 0, pz), (px, 0.024, pz), 0.0012, houses.TIMBER, sides=3)
            m.box(0.024, 0.009, 0.010, Paint("planks", (0.80, 0.62, 0.42)), 0, 0, 0.003, top=Paint("foliage", (1.2, 0.8, 0.5) if i % 2 else (0.9, 1.0, 0.6)))


def library(m):
    """Two storeys of columns in front, statues between them"""
    w, d = 0.130, 0.075
    m.steps(w + 0.024, d + 0.030, 3, 0.005, 0.006, MARBLE.shade(0.95))
    y = 0.015
    for f in range(2):
        h = 0.050 if f == 0 else 0.042
        m.box(w, h, d, Paint("plaster", (0.86, 0.60, 0.44)), 0, y, -0.004)
        m.colonnade(-w / 2 + 0.006, d / 2 + 0.006, w / 2 - 0.006, d / 2 + 0.006, 6, y, h - 0.005, 0.0042, FLUTED, 6)
        m.box(w + 0.006, 0.006, d + 0.024, MARBLE, 0, y + h - 0.005, 0.002, bottom=True)
        if m.fine:
            for i in range(5): m.sheet(*[(px, py, d / 2 - 0.003) for px, py in ((-w / 2 + 0.012 + i * 0.0236, y), (-w / 2 + 0.023 + i * 0.0236, y), (-w / 2 + 0.023 + i * 0.0236, y + h * 0.6), (-w / 2 + 0.012 + i * 0.0236, y + h * 0.6))], houses.DARK)
        y += h
    m.gable(w + 0.006, d + 0.020, y + 0.001, 0.022, TERRACOTTA, MARBLE, 0.004, 0, 0.002)


def baths(m):
    """Domed hot room, vaulted halls, a pool"""
    wall = Paint("brick", (0.86, 0.62, 0.47))
    m.box(0.105, 0.055, 0.110, wall, -0.045, 0, 0, foot=FOOT, top=Paint("flat", (0.9, 0.85, 0.76)))
    m.vault(0.105, 0.105, 0.055, 0.026, Paint("sheet", (0.74, 0.76, 0.74)), wall, -0.045, 0, math.pi / 2)
    m.lathe([(0.050, FOOT), (0.050, 0.060)], 16, Paint("stucco_ground", (0.92, 0.80, 0.64)), 0.055, 0, -0.012, repeat=8)
    m.lathe([(0.053, 0.060), (0.053, 0.065), (0.044, 0.070)], 16, MARBLE, 0.055, 0, -0.012, smooth=False)
    m.dome(0.045, 0.034, 0.068, Paint("sheet", (0.76, 0.78, 0.76)), 14, 0.055, -0.012)
    m.box(0.075, 0.006, 0.040, MARBLE, 0.055, 0, 0.062, top=Paint("pool", (1, 1, 1)))


def granary(m):
    """Horreum: long buttressed sheds side by side"""
    wall = Paint("brick", (0.84, 0.60, 0.46))
    for x in (-0.034, 0.034):
        m.box(0.060, 0.046, 0.125, wall, x, 0, 0, foot=FOOT)
        m.gable(0.125, 0.060, 0.046, 0.017, TERRACOTTA, wall, 0.006, x, 0, math.pi / 2)
        m.sheet((x - 0.012, 0, 0.0632), (x + 0.012, 0, 0.0632), (x + 0.012, 0.028, 0.0632), (x - 0.012, 0.028, 0.0632), houses.DARK)
    if m.fine:
        for i in range(6):
            for s in (-1, 1): m.box(0.006, 0.040, 0.008, wall.shade(0.9), s * 0.066, 0, -0.052 + i * 0.021, foot=FOOT)
        for i in range(3): m.lathe([(0.004, 0), (0.007, 0.007), (0.003, 0.014), (0.004, 0.016), (0, 0.016)], 6, Paint("plaster", (0.80, 0.50, 0.34)), -0.012 + i * 0.012, 0, 0.074)


def monument(m):
    """Triumphal arch"""
    m.arch(0.100, 0.082, 0.040, 0.034, 0.056, MARBLE, foot=FOOT)
    m.box(0.106, 0.005, 0.046, MARBLE, y=0.060, bottom=True)
    m.box(0.106, 0.004, 0.046, MARBLE, y=0.082, bottom=True)
    if m.fine:
        for x in (-0.044, -0.024, 0.024, 0.044): m.column(x, 0.023, 0, 0.060, 0.0036, FLUTED, 6)
        for s in (-1, 1):
            m.box(0.013, 0.010, 0.005, GOLD, s * 0.010, 0.088, 0.0)
            figure(m, s * 0.036, 0, 0.086, 0.022, GOLD)
        figure(m, 0, -0.004, 0.090, 0.026, GOLD)


def aqueduct(m, length=0.30):
    """Two tiers of arches carrying water; pieces join end to end"""
    stone = Paint("arcade", (1.0, 0.92, 0.78))
    t = 0.016
    for y0, h, bays in ((0, 0.056, 8), (0.056, 0.034, 8)):
        for s in (1, -1): m.storey(-length / 2 * s, t / 2 * s, length / 2 * s, t / 2 * s, y0, y0 + h, stone, bay=length / bays / h, below=-FOOT if y0 == 0 else 0)
    m.box(length, 0.006, t + 0.004, TRAVERTINE, y=0.090, top=Paint("pool", (0.9, 0.95, 0.95)))
    for s in (1, -1): m.sheet((s * length / 2, FOOT, s * t / 2), (s * length / 2, FOOT, -s * t / 2), (s * length / 2, 0.09, -s * t / 2), (s * length / 2, 0.09, s * t / 2), TRAVERTINE)


# --- city walls: a length of 0.2, stretched to measure; towers and gates ---

def merlons(m, w, d, y, paint, count_w, count_d=0, size=0.010, h=0.011):
    if m.far: return
    for s in (1, -1):
        for i in range(count_w): m.box(size, h, 0.006, paint, (i + 0.5) / count_w * w - w / 2, y, s * (d / 2 - 0.003))
        for i in range(count_d): m.box(0.006, h, size, paint, s * (w / 2 - 0.003), y, (i + 0.5) / count_d * d - d / 2)


def curtain_wall(m, stone=RUBBLE, h=0.088, length=0.2, d=0.026):
    m.sheet((-length / 2, FOOT * 1.6, d / 2 + 0.005), (length / 2, FOOT * 1.6, d / 2 + 0.005), (length / 2, h, d / 2), (-length / 2, h, d / 2), stone.sized(1.4))
    m.sheet((length / 2, FOOT * 1.6, -d / 2), (-length / 2, FOOT * 1.6, -d / 2), (-length / 2, h - 0.012, -d / 2), (length / 2, h - 0.012, -d / 2), stone.sized(1.4))
    walk = Paint("paving", (0.92, 0.84, 0.72))
    m.sheet((-length / 2, h - 0.012, d / 2 - 0.006), (length / 2, h - 0.012, d / 2 - 0.006), (length / 2, h - 0.012, -d / 2), (-length / 2, h - 0.012, -d / 2), walk)
    m.sheet((length / 2, h - 0.012, d / 2 - 0.006), (-length / 2, h - 0.012, d / 2 - 0.006), (-length / 2, h, d / 2 - 0.006), (length / 2, h, d / 2 - 0.006), stone)
    m.sheet((-length / 2, h, d / 2), (length / 2, h, d / 2), (length / 2, h, d / 2 - 0.006), (-length / 2, h, d / 2 - 0.006), stone.shade(1.08))
    if m.fine:
        m.box(length, 0.004, 0.004, TRAVERTINE, 0, h - 0.016, d / 2 + 0.001)
        for i in range(9): m.box(0.012, 0.012, 0.006, stone.shade(1.02), (i + 0.5) / 9 * length - length / 2, h - 0.0005, d / 2 - 0.003)


def wall_tower(m, stone=RUBBLE, h=0.135, w=0.060, roofed=True):
    m.box(w + 0.006, 0.022, w + 0.006, stone.shade(0.95).sized(1.4), foot=FOOT * 1.6)
    m.box(w, h, w, stone.sized(1.4), foot=FOOT)
    m.box(w + 0.006, 0.005, w + 0.006, TRAVERTINE, y=h - 0.024, bottom=True)
    if m.fine:
        for turn in range(4):
            with m.at(0, 0, 0, turn * math.pi / 2):
                for x in (-0.013, 0.013): m.sheet((x - 0.0045, h - 0.050, w / 2 + 0.0006), (x + 0.0045, h - 0.050, w / 2 + 0.0006), (x + 0.0045, h - 0.032, w / 2 + 0.0006), (x - 0.0045, h - 0.032, w / 2 + 0.0006), houses.DARK, fit=True)
    if roofed: m.hip(w, w, h, 0.020, TERRACOTTA, 0.007)
    else: merlons(m, w, w, h, stone, 4, 4)


def gate(m, stone=RUBBLE):
    """Two arches between round towers"""
    t = 0.040
    m.arch(0.062, 0.110, t, 0.034, 0.062, TRAVERTINE, foot=FOOT)
    for i in range(3): m.sheet(*[(px, py, t / 2 + 0.0008) for px, py in ((-0.022 + i * 0.016, 0.076), (-0.012 + i * 0.016, 0.076), (-0.012 + i * 0.016, 0.092), (-0.022 + i * 0.016, 0.092))], houses.DARK, fit=True)
    merlons(m, 0.062, t, 0.110, stone, 4)
    for s in (-1, 1):
        m.lathe([(0.036, FOOT * 1.6), (0.033, 0.012), (0.032, 0.150)], 14, stone.sized(1.4), s * 0.058, 0, 0.012)
        m.lathe([(0.032, 0.120), (0.0345, 0.121), (0.0345, 0.126), (0.032, 0.127)], 14, TRAVERTINE, s * 0.058, 0, 0.012, smooth=False)
        m.lathe([(0.038, 0.148), (0, 0.176)], 14, TERRACOTTA, s * 0.058, 0, 0.012, fit=True)
        if m.fine:
            for a in (-0.9, 0, 0.9):
                with m.at(s * 0.058, 0.012, 0, a): m.sheet((-0.004, 0.132, 0.0328), (0.004, 0.132, 0.0328), (0.004, 0.145, 0.0328), (-0.004, 0.145, 0.0328), houses.DARK, fit=True)
        m.flag(s * 0.058, 0.170, 0.012, 0.050, 0.040)


# --- harbour ---

def quay(m, length=0.40):
    """Stone front at the water's edge with goods; +z is the sea"""
    m.box(length, 0.020, 0.080, Paint("ashlar", (0.86, 0.80, 0.70)), 0, 0, -0.01, foot=-0.12, top=PAVING)
    if not m.fine: return
    for i in range(5): m.lathe([(0.0035, 0.020), (0.0035, 0.027), (0.005, 0.029), (0, 0.031)], 5, Paint("metal", (0.25, 0.23, 0.22)), -length * 0.4 + i * length * 0.2, 0, 0.024)
    for i in range(7):
        x = -0.15 + i * 0.047
        if i % 3 == 0: goods(m, x, -0.018, 0.020)
        elif i % 3 == 1:
            for k in range(4): m.lathe([(0.003, 0.020), (0.0055, 0.026), (0.0025, 0.033), (0.0035, 0.035), (0, 0.035)], 6, Paint("plaster", (0.80, 0.48, 0.32)), x + (k % 2) * 0.012, 0, -0.024 + (k // 2) * 0.012)


def goods(m, x, z, y=0.0):
    crate = Paint("planks", (0.82, 0.66, 0.46))
    with m.at(x, z, y):
        m.box(0.014, 0.012, 0.014, crate, 0, 0, 0, turn=0.2)
        m.box(0.013, 0.011, 0.013, crate.shade(0.85), 0.017, 0, 0.003, turn=-0.3)
        m.box(0.012, 0.010, 0.012, crate.shade(1.1), 0.007, 0.012, 0.001, turn=0.5)


def jetty(m, length=0.24):
    """Planks on posts, out into the water along +z"""
    m.box(0.044, 0.005, length, Paint("planks", (0.80, 0.66, 0.50)), 0, 0.016, length / 2, bottom=True)
    if m.fine:
        for i in range(5):
            for s in (-1, 1): m.bar((s * 0.020, -0.08, 0.02 + i * 0.05), (s * 0.020, 0.028, 0.02 + i * 0.05), 0.0032, houses.TIMBER, 0.0028, 5)
        goods(m, 0.0, length * 0.75, 0.021)


def merchantman(m, sail=True):
    """Round-bellied trader at anchor, bow to +z"""
    hull = Paint("planks", (0.58, 0.40, 0.26))
    n = 8
    half, L = 0.032, 0.180
    rows = []
    for i in range(n + 1):
        t = i / n
        b = half * math.sin(math.pi * min(1, 0.12 + t * 0.80)) ** 0.6
        sheer = 0.024 + 0.030 * abs(2 * t - 0.95) ** 2.4
        z = (t - 0.5) * L
        rows.append([(b * 0.45, -0.014, z), (b, 0.010, z), (b * 1.02, sheer, z)])
    for s in (1, -1):
        for i in range(n):
            for k in range(2):
                a, b, c, d = rows[i][k], rows[i + 1][k], rows[i + 1][k + 1], rows[i][k + 1]
                q = [(s * p[0], p[1], p[2]) for p in ((b, a, d, c) if s > 0 else (a, b, c, d))]
                m.face(q, [(0, 0), (.1, 0), (.1, .8), (0, .8)], hull if k == 0 else hull.shade(1.25) if i % 8 else Paint("planks", (0.30, 0.42, 0.50)))
    deck = Paint("planks", (0.82, 0.68, 0.50))
    for i in range(n):
        a, b = rows[i][2], rows[i + 1][2]
        y0, y1 = a[1] - 0.006, b[1] - 0.006
        m.face([(-a[0], y0, a[2]), (-b[0], y1, b[2]), (b[0], y1, b[2]), (a[0], y0, a[2])], [(0, 0), (.1, 0), (.1, 1), (0, 1)], deck)
    if m.fine: m.box(0.030, 0.014, 0.026, Paint("planks", (0.74, 0.52, 0.36)), 0, 0.028, -L * 0.34, top=TERRACOTTA)
    m.bar((0, 0.01, 0.006), (0, 0.155, 0.006), 0.003, houses.TIMBER, 0.002, 5)
    m.bar((-0.056, 0.132, 0.009), (0.056, 0.132, 0.009), 0.002, houses.TIMBER, 0.002, 4)
    if sail:
        parts = 4 if m.fine else 2
        cloth = Paint("cloth", (0.96, 0.90, 0.78))
        for s in (1, -1):
            for i in range(parts):
                t0, t1 = i / parts, (i + 1) / parts
                def p(x, t): return (x * (1 - 0.12 * t), 0.131 - 0.085 * t, 0.010 + 0.022 * math.sin(math.pi * (0.15 + 0.7 * t)))
                q = [p(-0.052, t1), p(0.052, t1), p(0.052, t0), p(-0.052, t0)]
                if s < 0: q = [q[1], q[0], q[3], q[2]]
                m.face(q, [(0, 0), (.3, 0), (.3, 1), (0, 1)], cloth)
    if m.fine:
        for z in (-L * 0.45, L * 0.47): m.bar((0, 0.150, 0.006), (0, 0.045, z), 0.0008, houses.DARK, sides=3)


def warehouse(m):
    s = houses.ROMAN
    houses.roof(m, s, 0.15, 0.085, houses.block(m, s, 0.15, 0.085, 2))


MODELS = {
    "Mediterranean/centre": sanctuary, "Mediterranean/temple": lambda m: temple(m, 0.110, 0.160, 4, 0.072), "Mediterranean/arena": amphitheatre, "Mediterranean/market": basilica,
    "Mediterranean/library": library, "Mediterranean/baths": baths, "Mediterranean/granary": granary, "Mediterranean/monument": monument, "Mediterranean/aqueduct": aqueduct,
    "Mediterranean/wall": curtain_wall, "Mediterranean/tower": wall_tower, "Mediterranean/gate": gate,
    "common/quay": quay, "common/jetty": jetty, "common/merchantman": merchantman, "common/warehouse": warehouse,
}
