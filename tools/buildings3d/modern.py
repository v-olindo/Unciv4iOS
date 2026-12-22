"""Buildings of the industrial age and later, alike all over the world"""
import functools
import math
from mesh import Model, Paint, STOREY, FOOT, WALL, ROOF, NATION1, NATION2
import houses
from houses import Style, block, roof, DARK, TIMBER
from roman import MARBLE, FLUTED, GOLD, BRONZE, PAVING, figure
from cultures import SLATE, LEAD, COPPER, GREY, WHITE, BRICK, spire

MODELS = {}


def model(*names, **options):
    def register(make):
        for name in names: MODELS[name] = functools.partial(make, **options) if options else make
        return make
    return register


NATION1_BAND = Paint("plaster", (1, 1, 1), NATION1)
CONCRETE = Paint("concrete", (1.0, 1.0, 0.98))
STEEL = Paint("steel", (0.80, 0.83, 0.86))
GLASS = Paint("curtain", (1.0, 1.0, 1.0), WALL)
RIBBON = Paint("ribbon", (1, 1, 1), WALL)
ASPHALT = Paint("concrete", (0.44, 0.45, 0.47))
SHEET = Paint("corrugated", (0.92, 0.94, 0.96))
FLAT = Paint("concrete", (0.72, 0.72, 0.70))
RUST = Paint("corrugated", (0.80, 0.56, 0.44))
LAWN = Paint("garden", (1.0, 1.05, 0.98))


def chimney(m, x, z, h, r=0.009, paint=BRICK):
    m.box(r * 3, 0.020, r * 3, paint, x, 0, z, foot=FOOT)
    m.lathe([(r * 1.25, 0.02), (r * 0.80, h * 0.96), (r, h * 0.965), (r, h), (r * 0.6, h)], 10, paint, x, 0, z)


# --- built by cities ---

@model("common/factory")
def factory(m):
    """Mill of four storeys, sheds with saw-tooth roofs, stacks"""
    s = Style("brick_ground", "brick_upper", "slates", 0.5, 0.004, plain="brick", wall_slot=0, roof_slot=0)
    s.ground = s.ground.shade(0.78)
    red = Paint("brick_upper", (0.88, 0.56, 0.46))
    with m.at(-0.062, -0.020):
        o = m.ring(0.070, 0.130)
        for i in range(3): m.walls(o, i * 0.040, (i + 1) * 0.040, red, 0.8, below=0.07 if i == 0 else 0)
        m.gable(0.130, 0.070, 0.120, 0.018, SLATE, BRICK, 0.004, turn=math.pi / 2)
        m.box(0.026, 0.150, 0.026, BRICK, 0.036, 0, 0.055, foot=FOOT)
        m.hip(0.026, 0.026, 0.150, 0.016, SLATE, 0.004, 0.036, 0.055)
    w, n = 0.120, 4
    with m.at(0.040, -0.020):
        m.box(w, 0.038, 0.130, BRICK, foot=FOOT, top=FLAT)
        for i in range(n):
            z = 0.065 - (i + 0.5) * 0.130 / n
            d = 0.130 / n
            m.slope((-w / 2, 0.038, z + d / 2), (w / 2, 0.038, z + d / 2), (w / 2, 0.062, z - d / 2 + 0.004), (-w / 2, 0.062, z - d / 2 + 0.004), SLATE, 0)
            m.sheet((w / 2, 0.038, z - d / 2), (-w / 2, 0.038, z - d / 2), (-w / 2, 0.062, z - d / 2 + 0.004), (w / 2, 0.062, z - d / 2 + 0.004), Paint("curtain", (0.9, 0.95, 1)), fit=True)
            for q in (1, -1): m.face([(q * w / 2, 0.038, z + q * d / 2), (q * w / 2, 0.038, z - q * d / 2), (q * w / 2, 0.062, z - d / 2 + 0.004)], [(0, 0), (.05, 0), (.02, .7)], BRICK)
        for i in range(3): m.sheet((-0.045 + i * 0.036, 0, 0.0656), (-0.025 + i * 0.036, 0, 0.0656), (-0.025 + i * 0.036, 0.026, 0.0656), (-0.045 + i * 0.036, 0.026, 0.0656), Paint("planks", (0.40, 0.46, 0.44)), fit=True)
    chimney(m, 0.020, -0.105, 0.230)
    chimney(m, 0.062, -0.108, 0.195)
    if m.fine:
        for i in range(3): m.lathe([(0.010, FOOT), (0.010, 0.022), (0, 0.027)], 8, STEEL.on("corrugated"), 0.085 - i * 0.024, 0, 0.066)


@model("common/university")
def university(m):
    """Quadrangle with a clock tower"""
    walls = Paint("gothic", (1.0, 0.92, 0.80))
    w, d, t = 0.200, 0.160, 0.044
    stone = Paint("ashlar", (0.96, 0.88, 0.76))
    for x, z, a, b, turn in ((0, d / 2 - t / 2, w, t, 0), (0, -d / 2 + t / 2, w, t, 0), (-w / 2 + t / 2, 0, t, d - 2 * t, 1), (w / 2 - t / 2, 0, t, d - 2 * t, 1)):
        m.walls(m.ring(a, b, x, z), 0, 0.050, walls, 0.72, below=0.07)
        m.gable(max(a, b), min(a, b), 0.050, 0.022, SLATE, stone, 0.004, x, z, math.pi / 2 if turn else 0)
    m.cover(m.ring(w - 2 * t, d - 2 * t), 0.012, LAWN)
    m.box(0.036, 0.100, 0.040, stone, 0, 0, d / 2 - 0.014, foot=FOOT)
    m.walls(m.ring(0.034, 0.034, 0, d / 2 - 0.014), 0.100, 0.122, Paint("stucco_ground", (1, 0.92, 0.80)), 1.4)
    m.dome(0.021, 0.024, 0.122, COPPER, 10, 0, d / 2 - 0.014, 4, 0.012)
    m.sheet((-0.009, 0, d / 2 + 0.0066), (0.009, 0, d / 2 + 0.0066), (0.009, 0.030, d / 2 + 0.0066), (-0.009, 0.030, d / 2 + 0.0066), DARK, fit=True)
    if m.fine: m.face([(math.sin(-k * math.pi / 5) * 0.009, 0.080 + math.cos(k * math.pi / 5) * 0.009, d / 2 + 0.0067) for k in range(10)], [(0.01, .5)] * 10, WHITE)
    m.tree(-0.026, 0.0, 0.07)
    m.tree(0.030, 0.006, 0.06)


@model("common/bank")
def bank(m):
    stone = Paint("marble", (0.98, 0.95, 0.90))
    m.steps(0.128, 0.110, 3, 0.006, 0.006, stone)
    y = 0.018
    m.walls(m.ring(0.100, 0.076, 0, -0.008), y, y + 0.064, Paint("stucco_upper", (1, 0.97, 0.92)), 1.3)
    m.colonnade(-0.044, 0.040, 0.044, 0.040, 6, y, 0.058, 0.0052, FLUTED, 8)
    m.box(0.106, 0.012, 0.100, stone, 0, y + 0.058, 0.0, bottom=True)
    with m.at(0, 0): m.gable(0.100, 0.106, y + 0.070, 0.022, LEAD, stone, 0.004, turn=math.pi / 2)


@model("common/theatre")
def theatre(m):
    """Opera house"""
    base, front = Paint("stucco_ground", (1.02, 0.93, 0.78)), Paint("stucco_upper", (1.02, 0.93, 0.78))
    for w, d, z, h in ((0.120, 0.060, 0.035, 0.072), (0.150, 0.090, -0.030, 0.082)):
        m.walls(m.ring(w, d, 0, z), 0, 0.034, base, below=0.07)
        m.walls(m.ring(w, d, 0, z), 0.034, h, front, 0.75)
        m.box(w + 0.005, 0.006, d + 0.005, MARBLE, 0, h, z, top=COPPER, bottom=True)
    m.box(0.070, 0.040, 0.050, front.on("plaster"), 0, 0.088, -0.045)
    m.gable(0.070, 0.050, 0.128, 0.018, COPPER, MARBLE, 0.004, 0, -0.045)
    m.dome(0.040, 0.022, 0.088, COPPER, 14, 0, 0.004, 4, 0.010)
    for s in (-1, 1): figure(m, s * 0.050, 0.058, 0.078, 0.020, GOLD)


@model("common/stadium")
def stadium(m):
    sides = 26 if m.fine else 12
    def ring(k, y, a=0.150, b=0.120): return [(math.sin(2 * math.pi * i / sides) * a * k, y, math.cos(2 * math.pi * i / sides) * b * k) for i in range(sides + 1)]
    def band(low, high, paint, v0=0, v1=1, bays=1):
        for i in range(sides): m.face([low[i], low[i + 1], high[i + 1], high[i]], [(i * bays / 16, v0), ((i + 1) * bays / 16, v0), ((i + 1) * bays / 16, v1), (i * bays / 16, v1)], paint)
    band(ring(0.92, FOOT), ring(1.0, 0.060), Paint("ribbon", (0.96, 0.98, 1.0)))
    band(ring(1.0, 0.060), ring(0.76, 0.078), Paint("cloth", (0.98, 0.99, 1.0)))
    band(ring(0.76, 0.077), ring(1.0, 0.059), Paint("cloth", (0.6, 0.62, 0.66)))
    seats = Paint("steel", (1, 1, 1), NATION1)
    steps = 5 if m.fine else 2
    for i in range(steps):
        k0, k1 = 0.92 - 0.34 * i / steps, 0.92 - 0.34 * (i + 1) / steps
        y0, y1 = 0.052 - 0.032 * i / steps, 0.052 - 0.032 * (i + 1) / steps
        band(ring(k0, y0), ring(k1, y1), seats if i % 2 == 0 else CONCRETE)
    m.cover([(p[0], p[2]) for p in ring(0.58, 0)[:-1]], 0.020, Paint("garden", (0.95, 1.25, 0.90)))
    for s in (-1, 1):
        for t in (-1, 1):
            m.bar((s * 0.125, 0, t * 0.095), (s * 0.125, 0.120, t * 0.095), 0.003, STEEL, 0.002, 4)
            m.box(0.022, 0.012, 0.003, WHITE, s * 0.125, 0.114, t * 0.095, turn=math.atan2(-s, -t), bottom=True)


@model("common/hospital")
def hospital(m):
    front = Paint("ribbon", (1.08, 1.08, 1.06))
    for x, z, w, d, f in ((-0.030, 0, 0.130, 0.050, 4), (0.055, 0.010, 0.050, 0.100, 3)):
        for i in range(f): m.walls(m.ring(w, d, x, z), i * 0.030, (i + 1) * 0.030, front, 1.2, below=0.07 if i == 0 else 0)
        m.terrace(w, d, f * 0.030, FLAT, CONCRETE, 0.006, x, z)
    m.box(0.022, 0.022, 0.003, WHITE, -0.030, 0.092, 0.0255)
    for a, b in ((0.016, 0.005), (0.005, 0.016)): m.box(a, b, 0.001, Paint("plaster", (0.95, 0.15, 0.12)), -0.030, 0.103 - b / 2, 0.0275)


@model("common/power")
def cooling_towers(m):
    for x, z in ((-0.050, -0.020), (0.038, -0.034)):
        m.lathe([(0.042, FOOT), (0.041, 0), (0.030, 0.060), (0.0265, 0.088), (0.030, 0.120), (0.027, 0.120), (0.024, 0.090)], 18, CONCRETE, x, 0, z)
    m.box(0.110, 0.036, 0.040, SHEET, 0.0, 0, 0.050, foot=FOOT, top=FLAT)
    m.lathe([(0.018, 0), (0.018, 0.040), (0.013, 0.052), (0, 0.057)], 12, CONCRETE, 0.078, 0, 0.036)
    chimney(m, -0.074, 0.052, 0.150, 0.0055, CONCRETE)


@model("common/solar")
def solar(m):
    panel = Paint("curtain", (0.24, 0.34, 0.58))
    for r in range(4):
        for c in range(3):
            x, z = (c - 1) * 0.056, (r - 1.5) * 0.038
            m.sheet((x - 0.024, 0.006, z + 0.012), (x + 0.024, 0.006, z + 0.012), (x + 0.024, 0.022, z - 0.010), (x - 0.024, 0.022, z - 0.010), panel, fit=True)
            m.sheet((x + 0.024, -0.02, z - 0.011), (x - 0.024, -0.02, z - 0.011), (x - 0.024, 0.022, z - 0.011), (x + 0.024, 0.022, z - 0.011), STEEL.shade(0.6), fit=True)


@model("common/mast")
def broadcast(m):
    m.walls(m.ring(0.070, 0.050), 0, 0.034, Paint("ribbon", (1, 1, 1)), below=0.07)
    m.terrace(0.070, 0.050, 0.034, FLAT, CONCRETE, 0.005)
    red, white = Paint("plaster", (0.86, 0.20, 0.16)), WHITE
    n = 6 if m.fine else 2
    for k in range(n):
        y0, y1 = 0.034 + 0.19 * k / n, 0.034 + 0.19 * (k + 1) / n
        a, b = 0.014 * (1 - k / n) + 0.002, 0.014 * (1 - (k + 1) / n) + 0.002
        for sx in (-1, 1):
            for sz in (-1, 1): m.bar((sx * a, y0, sz * a), (sx * b, y1, sz * b), 0.0016, red if k % 2 == 0 else white, sides=3)
        m.box(2 * b + 0.003, 0.002, 2 * b + 0.003, red if k % 2 == 0 else white, 0, y1 - 0.001, 0, bottom=True)


@model("common/lab")
def laboratory(m):
    for i in range(3): m.walls(m.ring(0.120, 0.070), i * 0.028, (i + 1) * 0.028, Paint("ribbon", (0.98, 1.02, 1.05)), below=0.07 if i == 0 else 0)
    m.terrace(0.120, 0.070, 0.084, FLAT, CONCRETE, 0.006)
    m.dome(0.022, 0.026, 0.088, WHITE.on("metal"), 12, -0.030, 0, 4)
    with m.at(0.030, 0, 0.088):
        m.bar((0, 0, 0), (0, 0.012, 0), 0.003, STEEL)
        m.lathe([(0.002, 0.014), (0.012, 0.018), (0.020, 0.026), (0.018, 0.026), (0.004, 0.016)], 12, WHITE, 0, 0, 0)


@model("common/airport")
def airport(m):
    m.box(0.200, 0.006, 0.150, ASPHALT, foot=FOOT)
    m.vault(0.070, 0.056, 0.006, 0.030, SHEET, SHEET.shade(0.8), -0.056, -0.040, math.pi / 2)
    m.sheet((-0.078, 0.006, -0.0045), (-0.034, 0.006, -0.0045), (-0.034, 0.028, -0.0045), (-0.078, 0.028, -0.0045), DARK, fit=True)
    m.walls(m.ring(0.110, 0.034, 0.040, -0.050), 0.006, 0.036, Paint("curtain", (0.95, 1, 1.05)), 1)
    m.box(0.116, 0.004, 0.044, WHITE, 0.040, 0.036, -0.048, bottom=True)
    m.lathe([(0.008, 0.006), (0.006, 0.070), (0.013, 0.076), (0.015, 0.088), (0.010, 0.092), (0, 0.093)], 10, CONCRETE, 0.084, 0, -0.016)
    for i in range(7 if m.fine else 0): m.box(0.012, 0.0008, 0.003, WHITE, -0.080 + i * 0.026, 0.006, 0.050)
    if m.fine:
        with m.at(0.020, 0.010, 0.012, 0.5):    # airliner
            m.vault(0.060, 0.008, -0.004, 0.009, WHITE, WHITE)
            m.box(0.012, 0.0016, 0.064, STEEL, 0.002, 0.0005, 0, bottom=True)
            m.box(0.008, 0.014, 0.0016, Paint("cloth", (1, 1, 1), NATION1), -0.027, 0.003, 0)


@model("common/station")
def station(m):
    red = Paint("brick_ground", (0.92, 0.62, 0.50))
    m.walls(m.ring(0.150, 0.040, 0, 0.040), 0, 0.044, red, below=0.07)
    m.gable(0.150, 0.040, 0.044, 0.018, SLATE, BRICK, 0.005, 0, 0.040)
    m.box(0.030, 0.092, 0.030, BRICK, 0.050, 0, 0.046, foot=FOOT)
    m.hip(0.030, 0.030, 0.092, 0.030, SLATE, 0.004, 0.050, 0.046)
    m.vault(0.150, 0.070, 0.014, 0.046, Paint("curtain", (0.92, 0.98, 1.0)), Paint("curtain", (0.9, 0.95, 1.0)), 0, -0.022)
    m.walls(m.ring(0.150, 0.070, 0, -0.022), 0, 0.014, BRICK, below=0.07)


@model("common/keep")
def castle(m):
    """Keep inside a yard with corner towers"""
    stone = Paint("rubble", (0.92, 0.90, 0.86))
    m.box(0.150, 0.024, 0.140, stone.shade(0.9), foot=FOOT, top=Paint("dirt", (1, 1, 1)))
    from cultures import round_tower
    for x in (-0.066, 0.066):
        for z in (-0.060, 0.060):
            with m.at(x, z, 0.0): round_tower(m, stone, SLATE, 0.105, 0.017, 0.046)
    for s in (1, -1):
        m.box(0.116, 0.044, 0.010, stone, 0, 0.024, s * 0.060)
        m.box(0.010, 0.044, 0.104, stone, s * 0.066, 0.024, 0)
    m.box(0.060, 0.110, 0.052, stone, 0, 0.024, -0.010)
    if m.fine:
        from roman import merlons
        merlons(m, 0.060, 0.052, 0.134, stone, 4, 3, 0.008, 0.009)
        for i in range(3):
            for k in range(2): m.sheet((-0.020 + i * 0.017, 0.060 + k * 0.034, 0.0165), (-0.014 + i * 0.017, 0.060 + k * 0.034, 0.0165), (-0.014 + i * 0.017, 0.074 + k * 0.034, 0.0165), (-0.020 + i * 0.017, 0.074 + k * 0.034, 0.0165), DARK, fit=True)
    m.hip(0.044, 0.036, 0.134, 0.024, SLATE, 0, 0, -0.010)
    m.sheet((-0.010, 0.0, 0.0708), (0.010, 0.0, 0.0708), (0.010, 0.042, 0.0708), (-0.010, 0.042, 0.0708), DARK, fit=True)
    m.flag(0, 0.150, -0.010, 0.060, 0.050)


# --- houses since the middle of the twentieth century; sizes as in houses.PLANS ---

def tower(m, w, d, h, paint, x=0.0, z=0.0, y=0.0, top=True, bay=1.0):
    step = 0.090 if paint.strip == "curtain" else 0.030
    n = max(1, int(round(h / step)))
    for i in range(n): m.walls(m.ring(w, d, x, z), y + h * i / n, y + h * (i + 1) / n, paint, bay * (0.34 if paint.strip == "curtain" else 1.2), below=0.07 if i == 0 and y == 0 else 0)
    if not top: return
    m.terrace(w, d, y + h, FLAT, CONCRETE if paint.strip != "curtain" else STEEL.on("concrete"), 0.007, x, z)
    if m.fine:
        m.box(w * 0.34, 0.013, d * 0.30, CONCRETE.shade(0.9), x - w * 0.12, y + h, z)
        m.box(w * 0.16, 0.007, d * 0.20, STEEL.shade(0.8), x + w * 0.22, y + h, z + d * 0.16)


@model("common/cottage@6")
def bungalow(m):
    m.walls(m.ring(0.100, 0.060), 0, 0.034, Paint("stucco_upper", (1, 1, 1), WALL), below=0.07)
    m.hip(0.100, 0.060, 0.034, 0.020, Paint("shingles", (1, 1, 1), ROOF), 0.010)
    m.box(0.036, 0.026, 0.046, Paint("plaster", (1, 1, 1), WALL), 0.040, 0, 0.026, foot=FOOT, top=FLAT)
    m.sheet((0.026, 0, 0.0496), (0.054, 0, 0.0496), (0.054, 0.020, 0.0496), (0.026, 0.020, 0.0496), Paint("corrugated", (0.8, 0.82, 0.84)), fit=True)


@model("common/house@6")
def walkup(m): tower(m, 0.105, 0.080, 0.090, RIBBON)


@model("common/row@6")
def slab(m):
    tower(m, 0.165, 0.062, 0.150, RIBBON)
    if m.fine:
        for i in range(5):
            for k in range(4): m.box(0.022, 0.006, 0.008, CONCRETE, -0.066 + k * 0.044, 0.030 * i + 0.004, 0.034, bottom=True)


@model("common/courtyard@6")
def perimeter(m):
    w, d, t = 0.170, 0.140, 0.040
    paint = Paint("stucco_upper", (1, 1, 1), WALL)
    for x, z, a, b in ((0, d / 2 - t / 2, w, t), (0, -d / 2 + t / 2, w, t), (-w / 2 + t / 2, 0, t, d - 2 * t), (w / 2 - t / 2, 0, t, d - 2 * t)): tower(m, a, b, 0.090, paint, x, z)
    m.cover(m.ring(w - 2 * t, d - 2 * t), 0.008, LAWN)
    m.tree(0.0, 0.0, 0.06)


@model("common/villa@6")
def stepped_tower(m):
    m.box(0.130, 0.024, 0.100, CONCRETE, foot=FOOT, top=PAVING)
    tower(m, 0.082, 0.074, 0.200, GLASS, y=0.024, top=False)
    tower(m, 0.058, 0.052, 0.090, GLASS, y=0.224)
    m.cover(m.ring(0.082, 0.074), 0.224, FLAT)


@model("common/tenement@6")
def skyscraper(m):
    m.box(0.125, 0.026, 0.100, Paint("ribbon", (0.8, 0.84, 0.88)), foot=FOOT, top=PAVING)
    tower(m, 0.078, 0.070, 0.360, GLASS, y=0.026)
    m.bar((0.012, 0.386, 0), (0.012, 0.450, 0), 0.0022, STEEL, 0.0008, 4)
    if m.fine:
        for s in (-1, 1):
            for t in (-1, 1): m.box(0.006, 0.372, 0.006, STEEL.on("concrete"), s * 0.0425, 0.026, t * 0.0385)      # clear of the glass, or its corners would be baked black


@model("common/centre@7")
def business_district(m):
    """Glass towers around a square, one of them landmark"""
    m.box(0.42, 0.008, 0.40, PAVING, foot=FOOT)
    y = 0.008
    blue, green, bronze = Paint("curtain", (0.82, 0.94, 1.10)), Paint("curtain", (0.84, 1.04, 1.0)), Paint("curtain", (1.05, 0.90, 0.76))
    # The tallest: twisted and tapering
    n = 9 if m.fine else 4
    w0 = 0.100
    rings = []
    for i in range(n + 1):
        t = i / n
        a, r = t * 0.9, w0 / math.sqrt(2) * (1 - 0.42 * t)
        rings.append([(-0.015 + math.sin(a + math.pi / 4 + k * math.pi / 2) * r, y + 0.540 * t, -0.065 + math.cos(a + math.pi / 4 + k * math.pi / 2) * r) for k in range(4)])
    for i in range(n):
        for k in range(4): m.face([rings[i][k], rings[i][(k + 1) % 4], rings[i + 1][(k + 1) % 4], rings[i + 1][k]], [(0, 0), (.19, 0), (.19, 1), (0, 1)], blue)
    m.face([rings[n][k] for k in range(4)], [(0, 0), (.1, 0), (.1, 1), (0, 1)], STEEL)
    m.bar((-0.015, y + 0.540, -0.065), (-0.015, y + 0.640, -0.065), 0.003, STEEL, 0.0008, 5)
    tower(m, 0.080, 0.076, 0.360, green, -0.135, -0.085, y)
    tower(m, 0.076, 0.080, 0.290, bronze, 0.110, -0.100, y)
    tower(m, 0.070, 0.070, 0.220, blue, 0.150, 0.010, y)
    # Round one
    m.lathe([(0.040, y), (0.040, y + 0.090)], 16, green, -0.150, 0, 0.040, repeat=4)
    m.lathe([(0.040, y + 0.090), (0.040, y + 0.180)], 16, green, -0.150, 0, 0.040, repeat=4)
    m.lathe([(0.040, y + 0.180), (0.043, y + 0.186), (0.020, y + 0.196), (0, y + 0.196)], 16, STEEL, -0.150, 0, 0.040, smooth=False)
    m.dome(0.044, 0.030, y, Paint("curtain", (0.9, 1, 1.05)), 12, 0.030, 0.080, 4)
    for x, z in ((-0.070, 0.130), (-0.020, 0.150), (0.090, 0.140), (0.150, 0.110), (-0.150, 0.140)): m.tree(x, z, 0.065)
    m.box(0.070, 0.004, 0.030, MARBLE, 0.030, y, 0.160, top=Paint("pool", (1, 1, 1)))
    m.flag(-0.055, y, 0.080, 0.16, 0.09)


@model("common/tenement@8")
def arcology(m):
    white, glass = Paint("metal", (0.98, 1.0, 1.02)), Paint("curtain", (0.80, 1.02, 1.12))
    m.lathe([(0.060, FOOT), (0.058, 0.020), (0.036, 0.080), (0.030, 0.180), (0.034, 0.300), (0.022, 0.400), (0, 0.440)], 14, glass, repeat=3)
    for k, y in enumerate((0.060, 0.150, 0.240, 0.330)):
        r = (0.052, 0.044, 0.044, 0.040)[k]
        m.lathe([(r - 0.012, y - 0.006), (r, y), (r, y + 0.005), (r - 0.012, y + 0.009)], 14, white)
        if m.fine: m.lathe([(r - 0.004, y + 0.006), (r - 0.002, y + 0.013), (r - 0.012, y + 0.012)], 10, Paint("foliage", (0.8, 1.0, 0.7)))


@model("common/villa@8")
def terraces(m):
    white, glass = Paint("metal", (0.98, 1.0, 1.02)), Paint("curtain", (0.80, 1.02, 1.12))
    for i in range(6):
        with m.at(0, 0, i * 0.040, i * 0.24):
            w = 0.105 - i * 0.010
            m.walls(m.ring(w * 0.86, w * 0.70), 0, 0.034, glass, 0.6, below=0.07 if i == 0 else 0)
            m.box(w, 0.006, w * 0.84, white, y=0.034, top=Paint("garden", (0.95, 1.1, 0.95)), bottom=True)


@model("common/factory@6")
def plant(m):
    m.box(0.150, 0.050, 0.090, SHEET, 0, 0, -0.030, foot=FOOT, top=FLAT)
    m.box(0.150, 0.008, 0.0912, Paint("plaster", (1, 1, 1), NATION1), 0, 0.034, -0.030)
    for i in range(4): m.box(0.012, 0.010, 0.030, STEEL, -0.054 + i * 0.036, 0.050, -0.030)
    for x, z, r, h in ((-0.056, 0.052, 0.018, 0.050), (-0.014, 0.052, 0.018, 0.050), (0.030, 0.050, 0.014, 0.066)): m.lathe([(r, FOOT), (r, h), (r * 0.5, h + 0.008), (0, h + 0.009)], 12, STEEL.on("corrugated"), x, 0, z)
    chimney(m, 0.062, 0.046, 0.200, 0.006, CONCRETE)
    if m.fine:
        for y in (0.030, 0.040): m.bar((-0.056, y, 0.034), (0.062, y, 0.034), 0.002, RUST, sides=4)


# --- harbour of later days ---

@model("common/merchantman@4")
def steamer(m):
    hull(m, 0.230, 0.030, Paint("plaster", (0.22, 0.22, 0.25)), Paint("plaster", (0.62, 0.20, 0.16)))
    m.box(0.030, 0.022, 0.070, Paint("ribbon", (1.05, 1.03, 1.0)), 0, 0.028, -0.010)
    m.box(0.026, 0.016, 0.022, Paint("ribbon", (1.05, 1.03, 1.0)), 0, 0.050, 0.012)
    for z in (-0.030, -0.006): m.lathe([(0.0068, 0.050), (0.0064, 0.088), (0.004, 0.088)], 10, Paint("plaster", (1, 1, 1), NATION1), 0, 0, z)
    for z in (0.066, -0.072): m.bar((0, 0.026, z), (0, 0.090, z), 0.0018, TIMBER, sides=4)


def hull(m, L, half, side, water):
    n, rows = 8, []
    for i in range(n + 1):
        t = i / n
        b = half * (1 - max(0, t - 0.62) ** 2 * 6.8) * (1 - max(0, 0.16 - t) * 2.4)
        z = (t - 0.5) * L
        rows.append([(b * 0.8, -0.016, z), (b * 0.96, 0.006, z), (max(b, 0.001), 0.028 + 0.012 * max(0, t - 0.7) * 3, z)])
    for s in (1, -1):
        for i in range(n):
            for k in range(2):
                q = [(s * p[0], p[1], p[2]) for p in ((rows[i + 1][k], rows[i][k], rows[i][k + 1], rows[i + 1][k + 1]) if s > 0 else (rows[i][k], rows[i + 1][k], rows[i + 1][k + 1], rows[i][k + 1]))]
                m.face(q, [(0, 0), (.1, 0), (.1, .8), (0, .8)], water if k == 0 else side)
    for i in range(n):
        a, b = rows[i][2], rows[i + 1][2]
        m.face([(-a[0], a[1] - 0.004, a[2]), (a[0], a[1] - 0.004, a[2]), (b[0], b[1] - 0.004, b[2]), (-b[0], b[1] - 0.004, b[2])], [(0, 0), (.05, 0), (.05, 1), (0, 1)], Paint("planks", (0.80, 0.70, 0.56)))
    a = rows[0]
    m.face([(-a[1][0], a[1][1], a[1][2]), (-a[2][0], a[2][1], a[2][2]), (a[2][0], a[2][1], a[2][2]), (a[1][0], a[1][1], a[1][2])], [(0, 0), (0, 1), (.1, 1), (.1, 0)], side)


@model("common/merchantman@6")
def container_ship(m):
    hull(m, 0.270, 0.030, Paint("plaster", (0.24, 0.32, 0.44)), Paint("plaster", (0.62, 0.20, 0.16)))
    m.box(0.050, 0.050, 0.020, Paint("ribbon", (1.08, 1.08, 1.08)), 0, 0.028, -0.100)
    colours = [(0.78, 0.30, 0.22), (0.26, 0.44, 0.62), (0.86, 0.66, 0.26), (0.36, 0.54, 0.40), (0.78, 0.78, 0.76)]
    for i in range(6):
        for k in range(3 if m.fine else 1):
            w = 0.0155 if m.fine else 0.047
            m.box(w, 0.011 * (2 + (i * 2 + k) % 3), 0.024, Paint("corrugated", colours[(i * 3 + k * 2) % 5]), (k - 1) * 0.016 if m.fine else 0, 0.026, -0.070 + i * 0.026)


@model("common/quay@5")
def container_quay(m):
    length = 0.40
    m.box(length, 0.020, 0.080, CONCRETE, 0, 0, -0.01, foot=-0.12, top=ASPHALT)
    colours = [(0.78, 0.30, 0.22), (0.26, 0.44, 0.62), (0.86, 0.66, 0.26), (0.36, 0.54, 0.40)]
    for i in range(7): m.box(0.034, 0.012 * (1 + i % 3), 0.014, Paint("corrugated", colours[i % 4]), -0.16 + i * 0.042, 0.020, -0.034)
    for x in (-0.10, 0.09):   # cranes
        c = Paint("steel", (0.92, 0.56, 0.20))
        for a in (-1, 1):
            for z in (-0.012, 0.022): m.bar((x + a * 0.014, 0.020, z), (x + a * 0.010, 0.092, z), 0.0026, c, sides=4)
        m.box(0.024, 0.005, 0.110, c, x, 0.092, 0.030, bottom=True)
        m.bar((x, 0.118, 0.0), (x, 0.096, 0.078), 0.0016, c, sides=3)
        m.bar((x, 0.094, 0.0), (x, 0.120, 0.0), 0.0024, c, sides=4)


# --- workplaces of earlier times ---

@model("common/lighthouse")
def lighthouse(m):
    stone = Paint("plaster", (1.04, 1.02, 0.97))
    m.lathe([(0.052, FOOT), (0.050, 0.010), (0.044, 0.016), (0, 0.016)], 10, Paint("rubble", (0.82, 0.78, 0.70)), smooth=False)
    m.lathe([(0.026, 0.014), (0.021, 0.075), (0.017, 0.135)], 12, stone)
    m.lathe([(0.0225, 0.060), (0.0205, 0.086)], 12, NATION1_BAND)
    m.lathe([(0.017, 0.133), (0.025, 0.138), (0.025, 0.143), (0, 0.143)], 12, stone.shade(0.92), smooth=False)
    m.lathe([(0.011, 0.143), (0.011, 0.160)], 8, Paint("metal", (1.15, 0.86, 0.36)))
    m.lathe([(0.016, 0.159), (0.010, 0.170), (0.002, 0.178), (0, 0.184)], 10, COPPER)
    if m.fine:
        for i in range(8): m.bar((math.sin(i * math.pi / 4) * 0.023, 0.143, math.cos(i * math.pi / 4) * 0.023), (math.sin(i * math.pi / 4) * 0.023, 0.152, math.cos(i * math.pi / 4) * 0.023), 0.0010, DARK, sides=3)
    # The keeper's house
    m.box(0.034, 0.022, 0.026, stone, 0.034, 0.010, 0.012, foot=FOOT)
    m.gable(0.038, 0.030, 0.032, 0.012, Paint("tiles", (0.9, 0.56, 0.42)), stone, 0.003, 0.034, 0.012)


@model("common/workshop")
def workshop(m):
    """Forge and joinery around a yard: open shed, chimney, timber and carts"""
    m.box(0.200, 0.004, 0.150, Paint("dirt", (0.84, 0.76, 0.66)), foot=FOOT)
    wall, tiles = Paint("rubble", (0.96, 0.88, 0.76)), Paint("tiles", (0.78, 0.52, 0.42))
    m.box(0.110, 0.044, 0.060, wall, -0.036, 0.004, -0.038, foot=FOOT)
    m.gable(0.118, 0.068, 0.048, 0.030, tiles, wall, 0.004, -0.036, -0.038)
    chimney(m, -0.070, -0.050, 0.120, 0.010, BRICK)
    # Shed on posts
    for x in (0.034, 0.066, 0.098):
        for z in (-0.060, -0.004): m.box(0.005, 0.034, 0.005, TIMBER, x - 0.002, 0.004, z, foot=FOOT)
    m.gable(0.078, 0.070, 0.038, 0.020, Paint("shingles", (0.62, 0.50, 0.40)), TIMBER, 0.004, 0.064, -0.032)
    m.lathe([(0.012, 0.004), (0.010, 0.018), (0, 0.018)], 7, BRICK, 0.052, 0, -0.030)
    m.lathe([(0.007, 0.018), (0, 0.024)], 6, Paint("metal", (1.2, 0.52, 0.16)), 0.052, 0, -0.030)
    # Timber and boards
    for i in range(5): m.bar((-0.080 + i * 0.009, 0.009 + 0.007 * (i % 2), 0.010), (-0.080 + i * 0.009, 0.009 + 0.007 * (i % 2), 0.066), 0.0046, TIMBER.shade(1.2), sides=6)
    m.box(0.034, 0.010, 0.022, Paint("planks", (0.90, 0.72, 0.50)), 0.000, 0.004, 0.044)
    m.box(0.030, 0.012, 0.018, Paint("planks", (0.72, 0.54, 0.38)), 0.062, 0.010, 0.036)


# --- stand-ins for ordinary houses seen from afar, stretched to the size of what they replace ---

def _plain_walls(m, w, d, h, wall):
    o = m.ring(w, d)
    for i in range(4):
        a, b = o[i], o[(i + 1) % 4]
        m.sheet((a[0], FOOT, a[1]), (b[0], FOOT, b[1]), (b[0], h, b[1]), (a[0], h, a[1]), wall, fit=True)


@model("common/far-gabled")
def far_gabled(m):
    wall, tiles = Paint("plaster", (0.94, 0.92, 0.90), WALL), Paint("tiles", (1, 1, 1), ROOF)
    _plain_walls(m, 0.150, 0.110, 0.075, wall)
    for s in (1, -1):
        m.sheet((-0.080 * s, 0.068, 0.062 * s), (0.080 * s, 0.068, 0.062 * s), (0.080 * s, 0.128, 0), (-0.080 * s, 0.128, 0), tiles, fit=True)
        m.face([(0.075 * s, 0.075, 0.055 * s), (0.075 * s, 0.075, -0.055 * s), (0.075 * s, 0.127, 0)], [(0, 0), (.1, 0), (.05, 1)], wall)


@model("common/far-flat")
def far_flat(m):
    wall = Paint("plaster", (0.96, 0.95, 0.94), WALL)
    _plain_walls(m, 0.150, 0.120, 0.120, wall)
    m.sheet((-0.075, 0.120, 0.060), (0.075, 0.120, 0.060), (0.075, 0.120, -0.060), (-0.075, 0.120, -0.060), wall, fit=True)
