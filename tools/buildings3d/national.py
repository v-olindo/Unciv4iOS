"""National wonders, each after a real counterpart. Smaller than world wonders: they stand among the public buildings of a city, 1.22 times as large as here."""
import functools
import math
import numpy as np
import roman
from mesh import Paint, STOREY, FOOT, WALL, ROOF, NATION1, NATION2
from cultures import BRICK, COPPER, GOLD, GREY, LEAD, SAND, SLATE, WHITE, spire
from houses import DARK, TIMBER
from palaces import block, cornice
from roman import BRONZE, FLUTED, MARBLE, PAVING, TERRACOTTA, figure, merlons, pediment
from wonders import LAWN, STEEL, opening, tapered, tube

MODELS = {}
CONCRETE = Paint("concrete", (1.0, 0.99, 0.95))
IRON = Paint("metal", (0.34, 0.33, 0.35))
GLOW = Paint("cloth", (1.25, 0.62, 0.18))


def national(name):
    def register(make):
        MODELS["common/" + name] = make
        return make
    return register


def ground(m, w, d, paint=PAVING, h=0.008): m.box(w, h, d, paint, foot=FOOT)


def ring_columns(m, x, z, r, y, h, n, size, paint):
    for i in range(n if m.fine else max(5, n // 2)):
        a = i * 2 * math.pi / (n if m.fine else max(5, n // 2))
        m.column(x + math.sin(a) * r, z + math.cos(a) * r, y, h, size, paint, 6 if m.fine else 4, capital=m.fine, base=False)


@national("circus")
def circus_maximus(m):
    """621 by 118 m, far too long for a city: shortened to half. Tiers around a track, the spine with obelisk and turning posts, chariots"""
    L, W = 0.330, 0.150
    stone, seat = Paint("ashlar", (1.02, 0.92, 0.74)), Paint("ashlar", (1.10, 1.03, 0.90))
    half, r = L / 2 - W / 2, W / 2
    k = 10 if m.fine else 5
    def outline(o, y):
        """Open at the left, round at the right"""
        pts = [(-L / 2 + 0.004, y, r - o)]
        for i in range(k + 1):
            a = math.pi / 2 - math.pi * i / k
            pts.append((half + math.cos(a) * (r - o), y, math.sin(a) * (r - o)))
        return pts + [(-L / 2 + 0.004, y, -r + o)]
    rows = 4 if m.fine else 2
    top, inner = 0.052, 0.034
    outer_low, outer_high = outline(0, FOOT), outline(0, top)
    arcade = Paint("arcade", (1.04, 0.94, 0.76))
    for i in range(len(outer_low) - 1):
        a, b, c, d = outer_low[i], outer_low[i + 1], outer_high[i + 1], outer_high[i]
        m.sheet((a[0], 0, a[2]), (b[0], 0, b[2]), c, d, arcade, fit=True)
    for q in range(rows):
        o0, o1 = q * inner / rows, (q + 1) * inner / rows
        y0, y1 = top - q * (top - 0.010) / rows, top - (q + 1) * (top - 0.010) / rows
        a, b, c = outline(o0, y0), outline(o1, y0), outline(o1, y1)
        for i in range(len(a) - 1):
            m.sheet(a[i], a[i + 1], b[i + 1], b[i], seat.shade(1 - 0.04 * (q % 2)), fit=True)
            m.sheet(b[i], b[i + 1], c[i + 1], c[i], stone.shade(0.86), fit=True)
    for s in (-1, 1):       # ends of the tiers
        z0, z1 = s * r, s * (r - inner)
        q = [(-L / 2 + 0.004, 0, z0), (-L / 2 + 0.004, 0, z1), (-L / 2 + 0.004, top, z0)]
        m.face(q if s < 0 else q[::-1], [(0, 0), (.05, 0), (0, 1)], stone)
    m.face([(p[0], 0.005, p[2]) for p in outline(inner - 0.001, 0)], [(p[0] * 2, 0.5 + p[2] * 3) for p in outline(inner - 0.001, 0)], Paint("dirt", (1.22, 1.06, 0.80)), (0, 1, 0))
    # Starting gates
    for i in range(6 if m.fine else 3):
        n = 6 if m.fine else 3
        z = (i - (n - 1) / 2) * 0.080 / n
        m.box(0.012, 0.024, 0.004, stone, -L / 2 + 0.004, 0, z + 0.040 / n)
        m.sheet((-L / 2 + 0.0106, 0.004, z + 0.036 / n), (-L / 2 + 0.0106, 0.004, z - 0.036 / n), (-L / 2 + 0.0106, 0.020, z - 0.036 / n), (-L / 2 + 0.0106, 0.020, z + 0.036 / n), DARK, fit=True)
    m.box(0.018, 0.008, 0.088, stone.shade(1.05), -L / 2 + 0.004, 0.022, 0, bottom=True)
    for s in (-1, 1): m.box(0.026, 0.050, 0.020, stone, -L / 2 + 0.006, 0, s * 0.050, foot=FOOT), m.flag(-L / 2 + 0.006, 0.050, s * 0.050, 0.046, 0.032)
    # The spine
    m.box(0.170, 0.009, 0.013, MARBLE, 0.010, 0.004, 0)
    m.box(0.012, 0.012, 0.010, SAND, 0.010, 0.012, 0)
    m.lathe([(0.0066, 0.022), (0.0044, 0.082), (0, 0.090)], 4, Paint("ashlar", (1.0, 0.74, 0.56)), 0.010, 0, 0, math.pi / 4, fit=True, smooth=False)
    for s in (-1, 1):
        for j in (-1, 0, 1): m.lathe([(0.0032, 0.010), (0.0020, 0.026), (0, 0.030)], 5, GOLD, 0.010 + s * 0.092, 0, j * 0.0065)
        m.box(0.018, 0.012, 0.010, MARBLE, 0.010 + s * 0.045, 0.012, 0)
        if m.fine: figure(m, 0.010 + s * 0.045, 0, 0.024, 0.016, GOLD)
    if m.fine:
        for i, (x, z) in enumerate(((-0.060, 0.022), (0.030, 0.027), (0.072, -0.022), (-0.030, -0.026))):
            f = 1 if z > 0 else -1
            for dz in (-0.003, 0.003): m.box(0.012, 0.007, 0.0034, TIMBER.shade(0.8 + 0.2 * (i % 3)), x + f * 0.010, 0.007, z + dz)
            m.box(0.006, 0.006, 0.008, Paint("cloth", [(0.9, 0.2, 0.2), (0.25, 0.45, 0.9), (0.3, 0.7, 0.35), (1.1, 1.1, 1.1)][i]), x, 0.006, z)


@national("college")
def national_college(m):
    """School of the ancients, after the Stoa of Attalos and the Academy: two-storeyed hall of columns, a round seat for discussion, olives"""
    ground(m, 0.270, 0.210)
    wall = Paint("ashlar", (1.04, 0.95, 0.80))
    m.box(0.250, 0.010, 0.074, MARBLE.shade(0.94), 0, 0.008, -0.062, top=PAVING)
    y = 0.018
    m.box(0.240, 0.078, 0.034, wall, 0, y, -0.078)
    for level in (0, 1):
        yy = y + level * 0.040
        m.colonnade(-0.114, -0.032, 0.114, -0.032, 11 if m.fine else 6, yy, 0.033, 0.0040, FLUTED, 6)
        m.box(0.246, 0.006, 0.066, MARBLE, 0, yy + 0.033, -0.060, bottom=True)
    m.gable(0.240, 0.062, y + 0.079, 0.024, TERRACOTTA, MARBLE, 0.006, 0, -0.062)
    for s in (-1, 1):       # end pavilions
        m.box(0.042, 0.050, 0.088, wall, s * 0.112, 0.008, 0.016, foot=FOOT)
        with m.at(s * 0.112, 0, 0): pediment(m, 0.046, 0.090, 0.058, 0.014, 0.016)
        opening(m, s * 0.112, 0.008, 0.042, 0.0606, 0.009, BRONZE.shade(0.55), False)
    # Round bench with the teacher in the middle
    m.lathe([(0.040, 0.008), (0.040, 0.020), (0.033, 0.020), (0.033, 0.014), (0.028, 0.014), (0.028, 0.009)], 14, MARBLE, 0, 0, 0.050, smooth=False, arc=0.62, closed=False, start=-0.31 * 2 * math.pi + math.pi)
    figure(m, 0, 0.054, 0.008, 0.022, MARBLE.shade(0.95))
    m.box(0.012, 0.018, 0.012, MARBLE, 0.052, 0.008, 0.086), figure(m, 0.052, 0.086, 0.026, 0.026, BRONZE)
    for x, z in ((-0.062, 0.086), (0.086, 0.088), (-0.100, 0.090)): m.tree(x, z, 0.056, 0.008)
    m.flag(-0.036, 0.008, 0.092, 0.085, 0.045)


@national("epic")
def national_epic(m):
    """Monument of Lysicrates in Athens, 335 BC, for the victory of a song: a square base, a round temple of six columns, a flower of stone with the prize"""
    ground(m, 0.160, 0.150)
    base = Paint("ashlar", (1.04, 0.94, 0.78))
    y = m.steps(0.100, 0.100, 3, 0.007, 0.007, MARBLE.shade(0.94), 0, -0.012, 0.008)
    with m.at(0, -0.012):
        m.box(0.066, 0.064, 0.066, base, 0, y, 0)
        if m.fine:
            for k in range(4):
                with m.at(0, 0, 0, k * math.pi / 2):       # verses carved into it
                    for i in range(5): m.box(0.038 - (i % 2) * 0.008, 0.0024, 0.0016, GOLD, 0, y + 0.018 + i * 0.008, 0.0334)
        m.box(0.074, 0.007, 0.074, MARBLE, 0, y + 0.064, 0, bottom=True)
        y += 0.071
        m.lathe([(0.032, y), (0.032, y + 0.005)], 16, MARBLE), m.disc(0.032, y + 0.005, MARBLE, 16)
        m.lathe([(0.0215, y + 0.005), (0.0215, y + 0.070)], 14, MARBLE.shade(1.02))
        ring_columns(m, 0, 0, 0.0262, y + 0.005, 0.064, 6, 0.0040, FLUTED)
        m.lathe([(0.030, y + 0.068), (0.030, y + 0.082), (0.034, y + 0.084), (0.034, y + 0.087), (0.010, y + 0.100), (0.007, y + 0.106)], 16, MARBLE, smooth=False)
        m.lathe([(0.006, y + 0.104), (0.008, y + 0.114), (0.018, y + 0.124), (0.020, y + 0.126), (0.004, y + 0.124)], 9, MARBLE.shade(1.04))
        # The tripod that was won
        for a in range(3): m.bar((math.sin(a * 2.09) * 0.011, y + 0.123, math.cos(a * 2.09) * 0.011), (math.sin(a * 2.09) * 0.008, y + 0.148, math.cos(a * 2.09) * 0.008), 0.0018, GOLD, sides=4)
        m.lathe([(0.004, y + 0.144), (0.012, y + 0.150), (0.013, y + 0.158), (0.010, y + 0.158)], 9, GOLD)
    # The poet with his lyre
    m.box(0.018, 0.012, 0.014, MARBLE, -0.052, 0.008, 0.050), figure(m, -0.052, 0.050, 0.020, 0.028, BRONZE)
    for s in (-1, 1): m.bar((-0.043 + s * 0.004, 0.032, 0.054), (-0.043 + s * 0.006, 0.048, 0.054), 0.0012, GOLD, sides=3)
    for x, z in ((0.058, 0.050), (0.062, -0.058), (-0.062, -0.058)): m.tree(x, z, 0.056, 0.008, kind="cypress")
    m.flag(0.030, 0.008, 0.060, 0.080, 0.042)


@national("heroic")
def heroic_epic(m):
    """Trophy of Trajan at Adamclisi, 40 m wide: a drum with carved panels on round steps, battlements, a roof of scales and a suit of armour on a trunk"""
    ground(m, 0.200, 0.190)
    stone = Paint("ashlar", (1.02, 0.92, 0.74))
    y = 0.008
    for i in range(3): m.lathe([(0.090 - i * 0.006, y + i * 0.005), (0.090 - i * 0.006, y + (i + 1) * 0.005), (0.080 - i * 0.006, y + (i + 1) * 0.005)], 22, MARBLE.shade(0.94), 0, 0, 0, smooth=False)
    y = 0.023
    m.lathe([(0.072, y), (0.072, y + 0.042)], 22, stone)
    n = 18 if m.fine else 0
    for i in range(n):
        with m.at(0, 0, 0, i * 2 * math.pi / n):
            m.box(0.016, 0.015, 0.002, MARBLE.shade(1.06), 0, y + 0.018, 0.0716)
            m.box(0.004, 0.011, 0.0022, stone.shade(0.66), -0.003, y + 0.019, 0.0728), m.box(0.004, 0.009, 0.0022, stone.shade(0.72), 0.004, y + 0.019, 0.0728)
            m.box(0.012, 0.012, 0.005, MARBLE, 0, y + 0.047, 0.0705)
    m.lathe([(0.0745, y + 0.040), (0.0745, y + 0.047), (0.066, y + 0.048)], 22, MARBLE, smooth=False)
    m.lathe([(0.068, y + 0.047), (0.020, y + 0.076)], 22, Paint("slates", (0.86, 0.76, 0.62)))
    m.lathe([(0.018, y + 0.074), (0.018, y + 0.092), (0.013, y + 0.094), (0.013, y + 0.108), (0, y + 0.108)], 6, MARBLE, smooth=False)
    t = y + 0.108
    m.bar((0, t, 0), (0, t + 0.050, 0), 0.0036, TIMBER, 0.0028, 6)
    m.bar((-0.022, t + 0.036, 0), (0.022, t + 0.036, 0), 0.0026, TIMBER, sides=4)
    m.lathe([(0.007, t + 0.014), (0.0115, t + 0.026), (0.012, t + 0.037), (0.004, t + 0.041)], 9, GOLD)
    m.lathe([(0.0058, t + 0.044), (0.0062, t + 0.052), (0, t + 0.060)], 8, GOLD), m.box(0.002, 0.008, 0.012, Paint("cloth", (1, 1, 1), NATION1), 0, t + 0.056, 0)
    for s in (-1, 1): tube(m, (s * 0.020, t + 0.028, 0.004), (s * 0.020, t + 0.028, 0.0065), 0.0105, Paint("metal", (0.95, 0.55, 0.24)), sides=10)
    for s in (-1, 1):
        figure(m, s * 0.012, 0.012, y + 0.092, 0.018, MARBLE)
        m.box(0.012, 0.016, 0.012, MARBLE, s * 0.074, 0.008, 0.078), m.lathe([(0.0075, 0.024), (0.0095, 0.031), (0, 0.033)], 8, BRONZE, s * 0.074, 0, 0.078), m.lathe([(0.006, 0.031), (0.0068, 0.039), (0, 0.050)], 6, GLOW, s * 0.074, 0, 0.078)
    m.flag(0.040, 0.008, 0.084, 0.090, 0.045)


@national("grandtemple")
def grand_temple(m):
    """The Pantheon, temple of all gods: eight granite columns before a drum 43 m wide inside, with a stepped dome that is open at the top"""
    ground(m, 0.230, 0.290)
    brick, lead = Paint("brick", (1.04, 0.80, 0.62)), Paint("sheet", (0.84, 0.82, 0.76))
    z, r = -0.036, 0.094
    m.lathe([(r, FOOT), (r, 0.038)], 26, brick, 0, 0, z), m.lathe([(r, 0.042), (r, 0.066)], 26, brick, 0, 0, z), m.lathe([(r, 0.070), (r, 0.088)], 26, brick, 0, 0, z)
    for y in (0.038, 0.066, 0.088): m.lathe([(r + 0.0035, y), (r + 0.0035, y + 0.004), (r - 0.006, y + 0.005)], 26, MARBLE, 0, 0, z, smooth=False)
    steps = 5 if m.fine else 2
    for i in range(steps):
        a, b = r - 0.004 - i * 0.026 / steps, r - 0.004 - (i + 1) * 0.026 / steps
        m.lathe([(a, 0.092 + i * 0.014 / steps), (a, 0.092 + (i + 1) * 0.014 / steps), (b, 0.092 + (i + 1) * 0.014 / steps)], 26, lead.shade(0.94), 0, 0, z, smooth=False)
    m.lathe([(0.065, 0.106), (0.054, 0.120), (0.036, 0.131), (0.016, 0.136)], 26, lead, 0, 0, z)
    m.lathe([(0.017, 0.134), (0.017, 0.139), (0.012, 0.139), (0.012, 0.132)], 14, BRONZE, 0, 0, z, smooth=False), m.disc(0.012, 0.1335, DARK, 12, 0, z)
    # Porch
    m.box(0.140, 0.080, 0.040, brick.on("ashlar"), 0, 0.008, z + r - 0.004, foot=FOOT)
    m.box(0.150, 0.008, 0.078, MARBLE.shade(0.94), 0, 0.006, 0.090, top=PAVING)
    granite = Paint("plaster", (0.80, 0.76, 0.74))
    y = 0.014
    m.colonnade(-0.066, 0.122, 0.066, 0.122, 8, y, 0.058, 0.0048, granite, 7)
    for zz in (0.098, 0.076) if m.fine else (): m.colonnade(-0.066, zz, 0.066, zz, 4, y, 0.058, 0.0046, granite, 6)
    m.box(0.146, 0.011, 0.082, MARBLE, 0, y + 0.058, 0.088, bottom=True)
    if m.fine:
        for i in range(15): m.box(0.0035, 0.0055, 0.0015, BRONZE, (i - 7) * 0.0082, y + 0.0605, 0.1294)
    pediment(m, 0.146, 0.090, y + 0.069, 0.036, 0.086, Paint("tiles", (0.96, 0.70, 0.54)))
    opening(m, 0, y, y + 0.050, z + r + 0.0166, 0.012, BRONZE.shade(0.6), False)
    for s in (-1, 1):
        m.box(0.012, 0.018, 0.012, MARBLE, s * 0.092, 0.008, 0.120), m.lathe([(0.0078, 0.026), (0.0098, 0.033), (0, 0.035)], 8, BRONZE, s * 0.092, 0, 0.120), m.lathe([(0.0060, 0.033), (0.0068, 0.041), (0, 0.052)], 6, GLOW, s * 0.092, 0, 0.120)
        m.tree(s * 0.096, 0.078, 0.066, 0.008, kind="cypress")
    m.flag(0.078, 0.008, 0.136, 0.095, 0.048)


@national("treasury")
def national_treasury(m):
    """Torre del Oro in Seville, where the gold was landed: twelve sides, battlements, a second tower with a golden dome; strong walls, chests, scales"""
    ground(m, 0.200, 0.180)
    stone = Paint("ashlar", (1.10, 0.96, 0.70))
    z = -0.022
    m.lathe([(0.046, FOOT), (0.046, 0.108), (0.048, 0.110), (0.048, 0.118), (0.040, 0.118), (0.040, 0.112), (0, 0.112)], 12, stone, 0, 0, z, smooth=False)
    m.lathe([(0.0466, 0.092), (0.0466, 0.098)], 12, Paint("glazed", (0.26, 0.60, 0.48)), 0, 0, z, smooth=False)
    m.lathe([(0.023, 0.112), (0.023, 0.150), (0.0245, 0.152), (0.0245, 0.157), (0.018, 0.157)], 12, stone.shade(1.05), 0, 0, z, smooth=False)
    m.lathe([(0.013, 0.150), (0.013, 0.172), (0.0150, 0.173)], 10, WHITE, 0, 0, z)
    m.lathe([(0.0150, 0.172), (0.0135, 0.182), (0.0060, 0.190), (0.0022, 0.194), (0.0018, 0.204), (0, 0.206)], 10, GOLD, 0, 0, z)
    for i in range(12 if m.fine else 0):
        with m.at(0, z, 0, i * math.pi / 6 + math.pi / 12):
            m.box(0.010, 0.010, 0.005, stone.shade(1.06), 0, 0.118, 0.0438)
            if i % 2 == 0: m.box(0.006, 0.008, 0.003, stone.shade(1.06), 0, 0.157, 0.0216)
            opening(m, 0, 0.066, 0.084, 0.0449, 0.0045), opening(m, 0, 0.126, 0.142, 0.0226, 0.0032)
    # Curtain walls and counting houses
    for s in (-1, 1):
        m.box(0.056, 0.046, 0.016, stone.shade(0.96), s * 0.070, 0.004, z, foot=FOOT)
        with m.at(s * 0.070, z): merlons(m, 0.056, 0.016, 0.050, stone, 4, 0, 0.008, 0.009)
        m.box(0.050, 0.036, 0.050, stone, s * 0.070, 0.004, -0.058, foot=FOOT), m.hip(0.050, 0.050, 0.040, 0.018, TERRACOTTA, 0.004, s * 0.070, -0.058, ridge=False)
    opening(m, 0, 0.008, 0.040, z + 0.0452, 0.010, BRONZE.shade(0.6))
    for i, (x, zz, t) in enumerate(((-0.048, 0.030, 0.3), (-0.030, 0.050, -0.2), (0.052, 0.034, 0.1), (0.034, 0.056, 0.5))):
        with m.at(x, zz, 0.008, t):
            m.box(0.020, 0.010, 0.013, TIMBER.shade(1.1)), m.vault(0.020, 0.013, 0.010, 0.005, TIMBER.shade(1.2), TIMBER, parts=4 if m.fine else 2)
            m.box(0.003, 0.016, 0.0145, GOLD)
    for i, (x, zz) in enumerate(((-0.062, 0.056), (0.066, 0.058), (0.010, 0.062))): m.lathe([(0.0090, 0.008), (0.0068, 0.012), (0.0026, 0.016), (0, 0.017)], 7, GOLD, x, 0, zz)
    m.flag(-0.082, 0.008, 0.072, 0.085, 0.045)


@national("oxford")
def oxford(m):
    """The Radcliffe Camera, a round library with a lead dome, in a square of colleges with pinnacles and a gate tower"""
    ground(m, 0.270, 0.240, Paint("cobbles", (1.04, 0.98, 0.88)))
    stone = Paint("ashlar", (1.10, 0.96, 0.72))
    up, low = Paint("stucco_upper", (1.10, 0.94, 0.68)), Paint("gothic", (1.08, 0.94, 0.70))
    m.box(0.262, 0.004, 0.196, LAWN, 0, 0.008, 0.016)
    for x, z, w, d in ((0, -0.098, 0.262, 0.036), (-0.113, 0.000, 0.036, 0.160), (0.113, 0.000, 0.036, 0.160)):
        y = block(m, x, z, w, d, 0.008, 2, low, up, 0.026)
        m.gable(max(w, d), min(w, d), y, 0.015, SLATE, stone, 0.001, x, z, 0 if w > d else math.pi / 2, ridge=False)
        with m.at(x, z):
            merlons(m, w, d, y, stone, 10 if w > d else 0, 0 if w > d else 7, 0.007, 0.006)
    for x, z in ((-0.129, 0.078), (-0.097, 0.078), (0.129, 0.078), (0.097, 0.078), (-0.128, -0.112), (0.128, -0.112))[:6 if m.fine else 2]: m.box(0.007, 0.064, 0.007, stone, x, 0.008, z), spire(m, x, z, 0.008, 0.072, 0.016, stone)
    m.box(0.034, 0.104, 0.034, stone, -0.060, 0.008, -0.098, foot=FOOT)      # tower
    with m.at(-0.060, -0.098): merlons(m, 0.034, 0.034, 0.112, stone, 3, 2, 0.006, 0.007)
    for sx in (-1, 1):
        for sz in (-1, 1): spire(m, -0.060 + sx * 0.0145, -0.098 + sz * 0.0145, 0.007, 0.112, 0.022, stone)
    for y0 in (0.066, 0.086): opening(m, -0.060, y0, y0 + 0.015, -0.0804, 0.0048)
    # The round library
    z = 0.020
    m.lathe([(0.052, FOOT), (0.052, 0.012), (0.049, 0.012), (0.049, 0.036), (0.051, 0.037), (0.051, 0.040), (0.044, 0.041)], 18, Paint("rubble", (1.10, 0.98, 0.76)), 0, 0, z, smooth=False)
    m.lathe([(0.041, 0.040), (0.041, 0.080)], 18, stone, 0, 0, z)
    n = 16 if m.fine else 0
    for i in range(n):
        with m.at(0, z, 0, (i + 0.5) * 2 * math.pi / n):
            if i % 2: opening(m, 0, 0.044, 0.068, 0.0414, 0.0045, parts=3)
            if i % 2 == 0: opening(m, 0, 0.012, 0.030, 0.0494, 0.006, parts=3)
    ring_columns(m, 0, z, 0.0445, 0.040, 0.039, 16, 0.0026, MARBLE)
    m.lathe([(0.0475, 0.078), (0.0475, 0.085), (0.043, 0.086), (0.043, 0.092), (0.035, 0.093)], 18, stone, 0, 0, z, smooth=False)
    m.lathe([(0.033, 0.092), (0.033, 0.106), (0.035, 0.107)], 16, stone.shade(1.03), 0, 0, z)
    m.lathe([(0.034, 0.106), (0.0325, 0.120), (0.025, 0.134), (0.012, 0.143), (0.008, 0.144)], 16, LEAD, 0, 0, z, fit=True)
    m.lathe([(0.0075, 0.142), (0.0075, 0.156), (0.0090, 0.157), (0.0050, 0.164), (0, 0.172)], 8, LEAD.shade(1.1), 0, 0, z)
    m.flag(0.070, 0.012, 0.090, 0.090, 0.045)
    for x in (-0.070, 0.045): m.tree(x, 0.090, 0.046, 0.012)


@national("ironworks")
def ironworks(m):
    """Blast furnaces of the kind kept at Voelklingen: two of them with sloping hoists, a row of stoves with round tops, a casting house that glows, stacks"""
    ground(m, 0.300, 0.220, Paint("concrete", (0.52, 0.48, 0.46)))
    rust, dark = Paint("metal", (0.66, 0.42, 0.30)), Paint("metal", (0.36, 0.33, 0.34))
    brick = Paint("brick", (0.86, 0.48, 0.38))
    for x in (-0.066, 0.034):
        z = -0.030
        for a in range(4): m.bar((x + (a % 2 - 0.5) * 0.044, 0.006, z + (a // 2 - 0.5) * 0.044), (x + (a % 2 - 0.5) * 0.034, 0.126, z + (a // 2 - 0.5) * 0.034), 0.0026, dark, sides=4)
        m.lathe([(0.018, 0.008), (0.018, 0.034), (0.024, 0.052), (0.016, 0.106), (0.017, 0.110), (0.012, 0.120), (0.006, 0.124), (0.006, 0.134)], 12, rust, x, 0, z)
        for y in (0.050, 0.090, 0.124): m.box(0.050, 0.0025, 0.050, dark.shade(1.2), x, y, z, bottom=True)
        m.lathe([(0.0190, 0.010), (0.0190, 0.018)], 10, GLOW, x, 0, z)
        # The hoist, and the pipe that takes the gas down
        m.bar((x, 0.008, z - 0.088), (x, 0.130, z - 0.010), 0.0052, dark, sides=4)
        m.bar((x, 0.132, z), (x + 0.036, 0.142, z), 0.0052, rust, sides=6), m.bar((x + 0.036, 0.142, z), (x + 0.044, 0.046, z), 0.0052, rust, sides=6)
        m.lathe([(0.004, 0.018), (0.012, 0.032), (0.012, 0.052), (0.005, 0.060)], 9, rust.shade(1.1), x + 0.044, 0, z)
    for i in range(4 if m.fine else 3):
        m.lathe([(0.0098, 0.006), (0.0098, 0.076), (0.0080, 0.084), (0, 0.088)], 10, rust.shade(1.22), 0.092 + (i % 2) * 0.024, 0, -0.076 + (i // 2) * 0.026)
    # Casting house
    m.box(0.150, 0.036, 0.056, brick, -0.016, 0.006, 0.036, foot=FOOT)
    m.gable(0.150, 0.056, 0.042, 0.022, Paint("corrugated", (0.62, 0.48, 0.42)), brick, 0.003, -0.016, 0.036, ridge=False)
    m.box(0.130, 0.010, 0.014, dark, -0.016, 0.058, 0.036), m.gable(0.130, 0.016, 0.068, 0.006, Paint("corrugated", (0.70, 0.56, 0.48)), dark, 0.002, -0.016, 0.036, ridge=False)
    for i in range(4 if m.fine else 2):
        n = 4 if m.fine else 2
        opening(m, -0.016 + (i - (n - 1) / 2) * 0.140 / n, 0.006, 0.032, 0.0646, 0.012, GLOW)
    for i in range(3): m.box(0.004, 0.0022, 0.040, GLOW, -0.050 + i * 0.034, 0.008, 0.084)       # iron running into the moulds
    for x, z, h in ((-0.126, -0.060, 0.170), (-0.126, -0.020, 0.150), (-0.126, 0.020, 0.160)): m.box(0.022, 0.020, 0.022, brick, x, 0, z, foot=FOOT), m.lathe([(0.0088, 0.018), (0.0060, h - 0.006), (0.0074, h - 0.004), (0.0074, h), (0.004, h)], 9, brick, x, 0, z)
    # Coal, ore, rails
    for x, z, p in ((0.090, 0.024, (0.24, 0.23, 0.25)), (0.122, 0.040, (0.70, 0.36, 0.24))): m.lathe([(0.024, 0.006), (0.012, 0.022), (0, 0.030)], 8, Paint("rubble", p), x, 0, z, fit=True)
    for i in range(3): m.box(0.022, 0.012, 0.012, [rust, dark, brick][i], 0.030 + i * 0.026, 0.010, 0.096)
    m.box(0.200, 0.003, 0.014, Paint("rails", (1, 1, 1)), 0.040, 0.006, 0.096)
    m.flag(-0.110, 0.008, 0.090, 0.090, 0.045)


@national("hermitage")
def hermitage(m):
    """The Winter Palace, 215 m long and 30 m high: green and white, golden capitals, statues along the roof; the arch in the middle, a column in the square"""
    ground(m, 0.310, 0.210)
    green, white = Paint("stucco_upper", (0.52, 0.96, 0.82)), Paint("plaster", (1.12, 1.11, 1.06))
    z, h = -0.060, 0.026
    for i, (x, w, d) in enumerate(((0, 0.296, 0.066), (-0.128, 0.042, 0.078), (0.128, 0.042, 0.078), (0, 0.072, 0.078))):
        y = block(m, x, z, w, d, 0.008, 3, green.on("stucco_ground"), green, h, 0.72)
        cornice(m, x, z, w, d, y + (0.002 if i else 0), white, Paint("sheet", (0.56, 0.72, 0.66)))
    front = z + 0.039
    n = 7 if m.fine else 4
    for row in (0, 1):
        y0, hh = 0.010 + row * (h + 0.004), h + (0 if row == 0 else h - 0.008)
        for s in (-1, 1): m.colonnade(s * 0.044, front - 0.004, s * 0.102, front - 0.004, n, y0, hh, 0.0026, white, 5, capital=False)
        m.colonnade(-0.032, front + 0.003, 0.032, front + 0.003, 6 if m.fine else 4, y0, hh, 0.0030, white, 5, capital=False)
        if m.fine and row == 0: m.box(0.300, 0.0030, 0.082, white, 0, 0.008 + h, z, bottom=True)
    top = 0.008 + 3 * h + 0.008
    if m.fine:
        for i in range(20): m.lathe([(0.0024, top), (0.0030, top + 0.006), (0.0016, top + 0.009), (0, top + 0.012)], 4, BRONZE.shade(1.3) if i % 2 else GOLD, (i - 9.5) * 0.0150, 0, z + 0.031)
    with m.at(0, z + 0.034, top - 0.001): m.gable(0.012, 0.070, 0, 0.012, white, Paint("plaster", (0.56, 0.98, 0.84)), 0.002, turn=math.pi / 2, ridge=False)
    for i in (-1, 0, 1): opening(m, i * 0.020, 0.008, 0.030, front + 0.0006, 0.0070)
    m.flag(0, top, z, 0.060, 0.040)
    # Column of Alexander with an angel
    m.box(0.024, 0.016, 0.024, Paint("ashlar", (0.96, 0.66, 0.54)), 0, 0.008, 0.046)
    m.lathe([(0.0062, 0.024), (0.0052, 0.090), (0.0080, 0.093), (0.0080, 0.097)], 9, Paint("marble", (0.96, 0.58, 0.48)), 0, 0, 0.046)
    figure(m, 0, 0.046, 0.097, 0.022, BRONZE)
    for s in (-1, 1): m.tree(s * 0.120, 0.060, 0.050, 0.008), m.tree(s * 0.088, 0.072, 0.046, 0.008)


@national("intelligence")
def intelligence_agency(m):
    """The Doughnut in Cheltenham, 180 m across and 21 m high: a ring of glass and steel around a garden; radomes and dishes, a double fence"""
    ground(m, 0.270, 0.250, LAWN)
    n = 26
    glass, roof = Paint("ribbon", (0.86, 0.94, 1.02)), Paint("sheet", (0.90, 0.93, 0.96))
    x, z = -0.026, -0.008
    m.lathe([(0.094, FOOT), (0.094, 0.018)], n, glass, x, 0, z, repeat=40)
    m.lathe([(0.094, 0.018), (0.092, 0.036)], n, glass, x, 0, z, repeat=40)
    m.lathe([(0.097, 0.034), (0.097, 0.038), (0.082, 0.048), (0.070, 0.048), (0.054, 0.038), (0.054, 0.034)], n, roof, x, 0, z)
    m.lathe([(0.0765, 0.0484), (0.0755, 0.0520), (0.0715, 0.0520), (0.0705, 0.0484)], n, Paint("curtain", (0.60, 0.84, 1.0)), x, 0, z)       # the glazed street
    m.lathe([(0.058, 0.036), (0.058, 0.004)], n, glass.shade(0.9), x, 0, z, repeat=26)
    m.lathe([(0.056, 0.0095), (0, 0.0096)], 16, Paint("garden", (1.1, 1.15, 1.05)), x, 0, z, smooth=False)
    m.lathe([(0.016, 0.0100), (0, 0.0101)], 10, Paint("pool", (1, 1, 1)), x, 0, z, smooth=False)
    for a in range(5): m.tree(x + math.sin(a * 1.257) * 0.034, z + math.cos(a * 1.257) * 0.034, 0.030, 0.008)
    # Radomes and a dish
    for dx, dz, r in ((0.104, -0.076, 0.024), (0.108, -0.024, 0.018), (0.076, -0.104, 0.013)):
        m.lathe([(r * 0.7, 0.006), (r * 0.7, 0.012)], 10, CONCRETE, dx, 0, dz)
        m.lathe([(r * 0.70, 0.012), (r * 0.98, 0.012 + r * 0.5), (r * 0.98, 0.012 + r * 0.95), (r * 0.62, 0.012 + r * 1.55), (0, 0.012 + r * 1.75)], 9, Paint("plaster", (1.14, 1.14, 1.16)), dx, 0, dz, smooth=False)
    axis = np.array((0.36, 0.72, 0.60))
    m.bar((0.106, 0.006, 0.040), (0.106, 0.030, 0.040), 0.0036, STEEL, sides=5)
    c = np.array((0.106, 0.032, 0.040))
    tube(m, c, c + axis * 0.012, 0.005, Paint("plaster", (0.94, 0.95, 0.97)), 0.024, 13, ends=Paint("plaster", (1.12, 1.12, 1.12)))
    m.bar(c + axis * 0.012, c + axis * 0.034, 0.0011, STEEL, sides=3)
    for k in (0, 1):
        f = 0.004 + k * 0.007
        for s in (-1, 1): m.box(0.262 - 2 * f, 0.009, 0.0012, IRON, 0, 0.008, s * (0.121 - f)), m.box(0.0012, 0.009, 0.242 - 2 * f, IRON, s * (0.131 - f), 0.008, 0)
    m.box(0.024, 0.018, 0.012, CONCRETE, 0.050, 0.008, 0.106)
    m.flag(0.076, 0.008, 0.096, 0.095, 0.048)


@national("manhattan")
def manhattan_project(m):
    """Test site of Trinity, July 1945: the steel tower, 30 m high, with the device on top; bunkers under earth, camera tower, the lead tank's hut"""
    ground(m, 0.250, 0.210, Paint("dirt", (1.16, 1.00, 0.76)))
    steel, wood = Paint("steel", (0.62, 0.64, 0.68)), Paint("planks", (0.90, 0.78, 0.60))
    h, x, z = 0.150, 0.0, -0.036
    levels = 5 if m.fine else 2
    def leg(s, t, y): 
        w = 0.025 * (1 - 0.36 * y / h)
        return (x + s * w, 0.008 + y, z + t * w)
    for s in (-1, 1):
        for t in (-1, 1): m.bar(leg(s, t, 0), leg(s, t, h), 0.0024, steel, 0.0018, 4), m.box(0.012, 0.008, 0.012, CONCRETE, x + s * 0.025, 0.006, z + t * 0.025)
    corners = ((-1, 1), (1, 1), (1, -1), (-1, -1))
    for i in range(levels):
        y0, y1 = h * i / levels, h * (i + 1) / levels
        for k in range(4):
            (a, b), (c, d) = corners[k], corners[(k + 1) % 4]
            m.bar(leg(a, b, y1), leg(c, d, y1), 0.0014, steel, sides=3)
            m.bar(leg(a, b, y0), leg(c, d, y1), 0.0010, steel, sides=3)
            if m.fine: m.bar(leg(c, d, y0), leg(a, b, y1), 0.0010, steel, sides=3)
    y = 0.008 + h
    m.box(0.050, 0.003, 0.050, wood, x, y, z, bottom=True)
    for s in (-1, 1):
        for t in (-1, 1): m.bar((x + s * 0.021, y, z + t * 0.021), (x + s * 0.021, y + 0.036, z + t * 0.021), 0.0014, steel, sides=3)
    for t in (-1, 1): m.bar((x - 0.024, y + 0.040, z + t * 0.021), (x + 0.024, y + 0.040, z + t * 0.021), 0.0020, steel, sides=4)     # without its roof, or nobody would see what hangs there
    m.bar((x, y + 0.040, z - 0.024), (x, y + 0.040, z + 0.024), 0.0024, steel, sides=4)
    # The device: a ball of plates with cables
    m.lathe([(0.006, y + 0.003), (0.0150, y + 0.009), (0.0185, y + 0.019), (0.0150, y + 0.030), (0.006, y + 0.036), (0, y + 0.0365)], 12, Paint("metal", (0.78, 0.80, 0.84)), x, 0, z)
    if m.fine:
        for a in range(8): m.box(0.004, 0.004, 0.004, GOLD, x + math.sin(a * 0.785 + 0.2) * 0.0175, y + 0.013 + 0.010 * (a % 2), z + math.cos(a * 0.785 + 0.2) * 0.0175)
    # Bunkers under earth
    for bx, bz in ((-0.082, 0.040), (0.084, 0.030)):
        m.lathe([(0.040, 0.004), (0.026, 0.020), (0.010, 0.025), (0, 0.0255)], 9, Paint("dirt", (0.98, 0.86, 0.66)), bx, 0, bz - 0.006, repeat=0.3)
        m.box(0.044, 0.018, 0.016, CONCRETE, bx, 0.006, bz + 0.020)
        m.box(0.050, 0.004, 0.020, CONCRETE.shade(0.9), bx, 0.024, bz + 0.021, bottom=True)
        m.box(0.026, 0.0045, 0.001, DARK, bx, 0.015, bz + 0.0284)
    # Laboratory huts with half-round roofs, a car, cables
    for i in range(2): 
        m.vault(0.044, 0.026, 0.006, 0.018, Paint("corrugated", (0.84, 0.88, 0.86)), Paint("corrugated", (0.76, 0.80, 0.78)), -0.092, -0.074 + i * 0.036, parts=6 if m.fine else 3)
        m.sheet((-0.0695, 0.008, -0.070 + i * 0.036), (-0.0695, 0.008, -0.078 + i * 0.036), (-0.0695, 0.020, -0.078 + i * 0.036), (-0.0695, 0.020, -0.070 + i * 0.036), DARK, fit=True)
    m.bar((0.090, 0.006, -0.066), (0.090, 0.066, -0.066), 0.0026, wood, sides=4), m.box(0.022, 0.014, 0.020, wood, 0.090, 0.066, -0.066, bottom=True), m.hip(0.022, 0.020, 0.080, 0.007, TIMBER, 0.003, 0.090, -0.066, ridge=False)
    for s in (-1, 1): m.bar((s * 0.030, 0.0085, -0.006), (s * 0.074, 0.0085, 0.050), 0.0012, IRON, sides=3)
    with m.at(0.012, 0.074, 0.008, 0.3): m.box(0.026, 0.007, 0.012, Paint("metal", (0.42, 0.46, 0.34)), 0, 0.002, 0), m.box(0.012, 0.006, 0.011, Paint("metal", (0.46, 0.50, 0.38)), -0.002, 0.009, 0)
    m.flag(0.046, 0.008, 0.076, 0.090, 0.045)


@national("apollo")
def apollo_program(m):
    """Moon rocket Saturn V, 111 m high and 10 m wide, on its platform with the red tower, before the hall it was put together in (160 by 218 by 158 m)"""
    ground(m, 0.280, 0.250, Paint("concrete", (0.84, 0.85, 0.86)))
    white, black, red = Paint("plaster", (1.12, 1.12, 1.12)), Paint("plaster", (0.15, 0.15, 0.17)), Paint("steel", (0.88, 0.30, 0.22))
    # The hall, at half the scale of the rocket
    bx, bz = -0.066, -0.050
    m.box(0.118, 0.110, 0.096, Paint("sheet", (0.96, 0.97, 0.99)), bx, 0.004, bz, foot=FOOT, top=Paint("concrete", (0.80, 0.80, 0.80)))
    m.box(0.118, 0.044, 0.040, Paint("sheet", (0.92, 0.93, 0.95)), bx, 0.004, bz + 0.066, foot=FOOT, top=Paint("concrete", (0.80, 0.80, 0.80)))
    for s in (-1, 1): m.box(0.020, 0.098, 0.002, Paint("sheet", (0.42, 0.45, 0.50)), bx + s * 0.028, 0.010, bz + 0.0482)
    m.box(0.022, 0.030, 0.0022, Paint("cloth", (1, 1, 1), NATION1), bx, 0.076, bz + 0.0484)
    m.box(0.022, 0.030, 0.0022, Paint("cloth", (1, 1, 1), NATION2), bx, 0.044, bz + 0.0484)
    for x in (-0.030, 0.030): m.box(0.014, 0.008, 0.014, STEEL, bx + x, 0.114, bz)
    # The way for the crawler
    m.box(0.030, 0.0012, 0.120, Paint("dirt", (1.08, 1.02, 0.92)), 0.070, 0.008, 0.060)
    rx, rz = 0.070, -0.020
    m.box(0.082, 0.010, 0.060, Paint("steel", (0.60, 0.62, 0.66)), rx - 0.008, 0.016, rz, bottom=True)
    for sx in (-1, 1):
        for sz in (-1, 1): m.box(0.016, 0.010, 0.012, IRON, rx - 0.008 + sx * 0.030, 0.007, rz + sz * 0.022)
    y = 0.030
    k = 0.00192         # one metre
    def part(r0, r1, a, b, paint, sides=12): m.lathe([(r0 * k, y + a * k), (r1 * k, y + b * k)], sides, paint, rx, 0, rz)
    r = 6.4             # somewhat stouter than the real one
    for i in range(4): m.lathe([(0.0042, y - 0.004), (0.0026, y + 0.006)], 7, IRON.shade(1.2), rx + (i % 2 - 0.5) * 0.013, 0, rz + (i // 2 - 0.5) * 0.013)
    part(r * 1.08, r, 2, 9, white); part(r, r, 9, 30, white); part(r * 1.01, r * 1.01, 30, 36, black); part(r, r, 36, 44, white); part(r * 1.01, r * 1.01, 44, 49, black)
    part(r, r, 49, 66, white); part(r, r * 0.68, 66, 73, white); part(r * 0.69, r * 0.69, 73, 76, black); part(r * 0.68, r * 0.68, 76, 90, white)
    part(r * 0.68, r * 0.40, 90, 98, white); part(r * 0.40, r * 0.40, 98, 102, STEEL); part(r * 0.40, 0.4, 102, 106, STEEL); part(0.5, 0.3, 106, 114, white, 5)
    for a in range(4):      # fins, black stripes
        with m.at(rx, rz, 0, a * math.pi / 2 + math.pi / 4):
            q = [(r * k * 0.98, y + 1 * k, 0), (r * k * 1.62, y + 1 * k, 0), (r * k * 1.55, y + 5 * k, 0), (r * k * 0.98, y + 11 * k, 0)]
            m.face(q, [(0, 0), (.01, 0), (.01, 1), (0, 1)], white), m.face(q[::-1], [(0, 0), (.01, 0), (.01, 1), (0, 1)], white)
            if m.fine: m.box(0.0050, 19 * k, 0.0012, black, 0, y + 10 * k, r * k * 0.985)
    tx = rx - 0.034         # tower with its arms and crane
    for s in (-1, 1):
        for t in (-1, 1): m.bar((tx + s * 0.0085, 0.026, rz + t * 0.0085), (tx + s * 0.0085, 0.246, rz + t * 0.0085), 0.0017, red, sides=4)
    levels = 10 if m.fine else 3
    for i in range(1, levels + 1):
        yy = 0.026 + 0.220 * i / levels
        m.box(0.020, 0.0020, 0.020, red, tx, yy - 0.002, rz, bottom=True)
        if m.fine: m.bar((tx - 0.0085 * (1 if i % 2 else -1), yy - 0.022, rz + 0.0085), (tx + 0.0085 * (1 if i % 2 else -1), yy, rz + 0.0085), 0.0010, red, sides=3)
    m.bar((tx - 0.012, 0.250, rz), (tx + 0.034, 0.250, rz), 0.0024, red, sides=4)
    for yy in (0.082, 0.128, 0.172, 0.206)[:4 if m.fine else 2]: m.bar((tx + 0.008, yy, rz), (rx - 0.010, yy, rz), 0.0019, red, sides=4)
    for x, z in ((0.120, 0.070), (0.118, -0.095), (-0.110, 0.090)): m.tree(x, z, 0.045, 0.006)
    m.flag(-0.020, 0.008, 0.095, 0.110, 0.055)
