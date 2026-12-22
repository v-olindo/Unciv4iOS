"""How each culture builds: houses, the landmark in the middle, temples, walls and gates.

A name ending in @N is used from era N on (0 ancient, 1 classical, 2 medieval, 3 renaissance, 4 industrial, 5 modern, 6 atomic, 7 information,
8 future) instead of the one without, or with a lower number.
"""
import functools
import math
from mesh import Model, Paint, STOREY, FOOT, WALL, ROOF, NATION1, NATION2
import houses
from houses import Style, block, roof, swept, DARK, TIMBER
import roman
from roman import MARBLE, FLUTED, GOLD, BRONZE, PAVING, figure

MODELS = {}


def model(*names, **options):
    def register(make):
        for name in names: MODELS[name] = functools.partial(make, **options) if options else make
        return make
    return register


GREY = Paint("ashlar", (0.86, 0.85, 0.83))
FIELD = Paint("rubble", (0.88, 0.87, 0.83))
SAND = Paint("ashlar", (1.0, 0.89, 0.68))
MUD = Paint("mudbrick", (0.98, 0.80, 0.58))
MUD_PLASTER = Paint("plaster", (0.95, 0.76, 0.54))
WHITE = Paint("plaster", (1.06, 1.04, 1.0))
SLATE = Paint("slates", (0.56, 0.60, 0.68))
SHINGLE = Paint("shingles", (0.66, 0.54, 0.43))
LEAD = Paint("sheet", (0.70, 0.76, 0.78))
COPPER = Paint("sheet", (0.46, 0.68, 0.60))
THATCH = Paint("thatch", (0.92, 0.78, 0.54))
BRICK = Paint("brick", (0.90, 0.52, 0.41))
VERMILION = Paint("plaster", (0.76, 0.24, 0.17))
JADE = Paint("glazed", (0.36, 0.60, 0.50))
IMPERIAL = Paint("glazed", (0.98, 0.72, 0.28))
GREYTILE = Paint("glazed", (0.52, 0.55, 0.60))
TERRACOTTA = roman.TERRACOTTA
BLUE = Paint("glazed", (0.22, 0.42, 0.78))
TURQUOISE = Paint("glazed", (0.24, 0.66, 0.70))
LAWN = Paint("garden", (1.0, 1.0, 1.0))

CHIMNEY = Paint("brick", (0.82, 0.50, 0.40))

STYLES = {
    "NearEast": Style("mud_ground", "mud_upper", "flat", 0.3, 0.0, "flat", tree="palm"),
    "Egypt": Style("mud_ground", "mud_upper", "flat", 0.3, 0.0, "flat", tree="palm"),
    "NorthEurope": Style("timbered_ground", "timbered_upper", "tiles", 1.15, 0.008, "gable", chimney=CHIMNEY),
    "EastEurope": Style("logs", "logs", "shingles", 1.10, 0.012, "gable", plain="planks", chimney=CHIMNEY),
    "EastAsia": Style("asian_ground", "asian_upper", "glazed", 0.72, 0.017, "swept", tree="pine", trim=Paint("planks", (0.62, 0.24, 0.17))),
    "SouthAsia": Style("stucco_ground", "mud_upper", "tiles", 0.62, 0.014, "hip", tree="palm"),
    "America": Style("logs", "logs", "shingles", 0.80, 0.009, "gable", plain="planks", chimney=CHIMNEY),
    "Mesoamerica": Style("mud_ground", "mud_upper", "thatch", 1.05, 0.010, "gable", tree="palm"),
    "Andes": Style("timbered_ground", "timbered_ground", "thatch", 1.20, 0.012, "gable", plain="rubble"),
}

for _culture, _style in STYLES.items():
    for _plan, _make in houses.PLANS.items(): MODELS[f"{_culture}/{_plan}"] = functools.partial(_make, s=_style)

# The oldest houses: one storey, thatch or logs
for _culture, _roof, _wall, _pitch in (("Mediterranean", "thatch", "mud_ground", 0.75), ("NorthEurope", "thatch", "timbered_ground", 1.2), ("EastAsia", "thatch", "wattle", 0.95), ("SouthAsia", "thatch", "mud_ground", 0.9)):
    MODELS[_culture + "/cottage@0"] = functools.partial(houses.cottage, s=Style(_wall, _wall, _roof, _pitch, 0.012, "gable", plain="wattle" if _wall == "wattle" else "plaster"))
    MODELS[_culture + "/house@0"] = functools.partial(houses.house, s=Style(_wall, "mud_upper" if _wall == "mud_ground" else _wall, _roof, _pitch, 0.012, "gable", plain="plaster"))

# From the age of industry: brick or stucco under the roofs people are used to
for _culture, _roof, _pitch, _over, _kind, _walls in (
        ("Mediterranean", "tiles", 0.46, 0.008, "gable", "stucco"), ("NorthEurope", "slates", 1.0, 0.006, "gable", "brick"), ("EastEurope", "sheet", 0.8, 0.007, "gable", "stucco"),
        ("EastAsia", "glazed", 0.68, 0.014, "swept", "brick"), ("SouthAsia", "tiles", 0.55, 0.010, "hip", "stucco"), ("America", "slates", 0.7, 0.006, "gable", "brick"),
        ("NearEast", "flat", 0.3, 0, "flat", "stucco"), ("Egypt", "flat", 0.3, 0, "flat", "stucco"), ("SubSaharan", "corrugated", 0.5, 0.008, "gable", "stucco"),
        ("Mesoamerica", "tiles", 0.5, 0.008, "gable", "stucco"), ("Andes", "tiles", 0.55, 0.008, "gable", "stucco"), ("Oceania", "corrugated", 0.6, 0.010, "gable", "stucco"),
        ("Steppe", "corrugated", 0.7, 0.006, "gable", "brick"), ("NorthAmerica", "shingles", 0.8, 0.008, "gable", "brick")):
    _s = Style(_walls + "_ground", _walls + "_upper", _roof, _pitch, _over, _kind, plain="brick" if _walls == "brick" else "plaster", chimney=CHIMNEY if _kind == "gable" else None)
    for _plan in ("cottage", "house", "row", "tenement", "courtyard", "villa"): MODELS[f"{_culture}/{_plan}@4"] = functools.partial(houses.PLANS[_plan], s=_s)
for _culture in ("America",):      # brick and white trim since colonial days
    _s = Style("brick_ground", "brick_upper", "shingles", 0.75, 0.007, "gable", plain="brick", chimney=CHIMNEY)
    for _plan in ("house", "row", "tenement", "villa", "courtyard"): MODELS[f"{_culture}/{_plan}@2"] = functools.partial(houses.PLANS[_plan], s=_s)


# --- round houses ---

def hut(m, r=0.040, h=0.036, wall=Paint("mudbrick", (1, 1, 1), WALL), cap=Paint("thatch", (1, 1, 1), ROOF), rise=0.052, x=0.0, z=0.0, over=1.32):
    m.lathe([(r * 1.04, FOOT), (r, h)], 12, wall, x, 0, z)
    m.lathe([(r * over, h - 0.010), (r * 0.72, h + rise * 0.42), (r * 0.10, h + rise * 0.94), (0, h + rise)], 12, cap, x, 0, z, fit=True)
    m.sheet((x - 0.009, 0, z + r * 1.03), (x + 0.009, 0, z + r * 1.03), (x + 0.009, 0.026, z + r * 0.99), (x - 0.009, 0.026, z + r * 0.99), DARK, fit=True)


def compound(m, huts, wall=0.0):
    for x, z, k in huts: hut(m, 0.040 * k, 0.036 * k, x=x, z=z, rise=0.052 * k)
    if wall and m.fine:
        clay = Paint("mudbrick", (0.95, 0.95, 0.95), WALL)
        for i in range(9):
            a, b = math.pi * (0.62 + i * 0.195), math.pi * (0.62 + (i + 1) * 0.195)
            m.sheet((math.cos(a) * wall, FOOT, -math.sin(a) * wall * 0.8), (math.cos(b) * wall, FOOT, -math.sin(b) * wall * 0.8), (math.cos(b) * wall, 0.018, -math.sin(b) * wall * 0.8), (math.cos(a) * wall, 0.018, -math.sin(a) * wall * 0.8), clay)
            m.sheet((math.cos(b) * wall, FOOT, -math.sin(b) * wall * 0.8), (math.cos(a) * wall, FOOT, -math.sin(a) * wall * 0.8), (math.cos(a) * wall, 0.018, -math.sin(a) * wall * 0.8), (math.cos(b) * wall, 0.018, -math.sin(b) * wall * 0.8), clay.shade(0.9))


SAHEL = Style("mud_ground", "mud_upper", "flat", 0.3, 0.0, "flat")
MODELS["SubSaharan/cottage"] = lambda m: compound(m, [(0, 0, 1.0)])
MODELS["SubSaharan/house"] = lambda m: compound(m, [(-0.036, -0.010, 1.0), (0.044, 0.018, 0.78)])
MODELS["SubSaharan/courtyard"] = lambda m: compound(m, [(-0.050, -0.026, 1.0), (0.046, -0.034, 0.9), (0.052, 0.040, 0.72)], 0.100)
for _plan in ("row", "tenement", "villa"): MODELS[f"SubSaharan/{_plan}"] = functools.partial(houses.PLANS[_plan], s=SAHEL)


def ger(m, r=0.046, h=0.030, x=0.0, z=0.0, paint=Paint("felt", (1, 1, 1), WALL), trim=None):
    m.lathe([(r, FOOT), (r, h)], 14, paint, x, 0, z, repeat=1)
    m.lathe([(r * 1.05, h - 0.002), (r * 0.55, h + r * 0.38), (r * 0.16, h + r * 0.52), (r * 0.14, h + r * 0.60), (0, h + r * 0.60)], 14, Paint("felt", (1, 1, 1), ROOF), x, 0, z, repeat=1)
    if trim and m.fine: m.lathe([(r * 1.012, h - 0.012), (r * 1.012, h - 0.004)], 14, trim, x, 0, z)
    m.sheet((x - 0.009, 0, z + r * 1.01), (x + 0.009, 0, z + r * 1.01), (x + 0.009, 0.024, z + r * 1.01), (x - 0.009, 0.024, z + r * 1.01), Paint("planks", (0.82, 0.36, 0.22)), fit=True)


def wagon(m, x, z, turn):
    with m.at(x, z, 0, turn):
        m.box(0.040, 0.010, 0.022, TIMBER.shade(1.3), y=0.012)
        m.vault(0.038, 0.024, 0.022, 0.020, Paint("cloth", (0.92, 0.86, 0.72)), Paint("cloth", (0.6, 0.5, 0.4)))
        if m.fine:
            for wx in (-0.012, 0.012):
                for s in (1, -1):
                    with m.at(wx, s * 0.013, 0.011, 0 if s > 0 else math.pi): m.face([(math.sin(-a * math.pi / 4) * 0.011, math.cos(a * math.pi / 4) * 0.011, 0) for a in range(8)], [(0.01, 0.5)] * 8, TIMBER.shade(0.9))


def camp(m, gers, wagons=()):
    for x, z, k in gers: ger(m, 0.046 * k, 0.030 * k, x, z)
    for x, z, t in wagons: wagon(m, x, z, t)


MODELS["Steppe/cottage"] = lambda m: camp(m, [(0, 0, 1.0)])
MODELS["Steppe/house"] = lambda m: camp(m, [(-0.024, -0.008, 1.0)], [(0.050, 0.020, 1.2)])
MODELS["Steppe/courtyard"] = lambda m: camp(m, [(-0.048, -0.030, 1.0), (0.050, -0.026, 0.92), (0.010, 0.040, 0.80)], [(-0.060, 0.045, 0.4)])
MODELS["Steppe/villa"] = lambda m: camp(m, [(0, 0, 1.35)], [(0.080, 0.02, 1.4)])
MODELS["Steppe/row"] = lambda m: camp(m, [(-0.055, 0, 0.95), (0.045, 0.004, 1.05)])
MODELS["Steppe/tenement"] = lambda m: ger(m, 0.066, 0.040, trim=Paint("cloth", (1, 1, 1), NATION1))


def longhouse(m, w=0.17, d=0.058, h=0.030, rise=0.036, doors=True):
    """Bark over bent poles, smoke holes along the ridge"""
    bark = Paint("shingles", (1, 1, 1), ROOF)
    wall = Paint("shingles", (0.92, 0.90, 0.88), WALL)
    m.box(w, h, d, wall, foot=FOOT)
    m.vault(w, d, h, rise, bark, wall, over=0.003)
    if m.fine:
        n = int(w / 0.022)
        for i in range(n + 1):
            x = (i / n - 0.5) * w
            for s in (1, -1):
                m.bar((x, 0, s * (d / 2 + 0.002)), (x, h, s * (d / 2 + 0.002)), 0.0014, TIMBER, sides=3)
                m.bar((x, h, s * (d / 2 + 0.002)), (x, h + rise * 0.75, s * d * 0.33), 0.0014, TIMBER, sides=3)
        for i in range(max(1, int(w / 0.05))): m.box(0.012, 0.004, 0.012, DARK, (i + 0.5) / max(1, int(w / 0.05)) * w - w / 2, h + rise - 0.001, 0)
    for s in (1, -1):
        with m.at(0, 0, 0, s * math.pi / 2): m.sheet((-0.008, 0, w / 2 + 0.001), (0.008, 0, w / 2 + 0.001), (0.008, 0.027, w / 2 + 0.001), (-0.008, 0.027, w / 2 + 0.001), DARK, fit=True)


MODELS["NorthAmerica/cottage"] = lambda m: longhouse(m, 0.085, 0.058)
MODELS["NorthAmerica/house"] = lambda m: longhouse(m, 0.120, 0.060)
MODELS["NorthAmerica/courtyard"] = lambda m: longhouse(m, 0.165, 0.066)
MODELS["NorthAmerica/villa"] = lambda m: longhouse(m, 0.150, 0.066, 0.034, 0.040)
MODELS["NorthAmerica/row"] = lambda m: longhouse(m, 0.180, 0.066)
MODELS["NorthAmerica/tenement"] = lambda m: longhouse(m, 0.210, 0.072, 0.036, 0.042)


def fale(m, w=0.10, d=0.064, h=0.030, rise=0.058, open_=True, x=0.0, z=0.0, paint=Paint("thatch", (1, 1, 1), ROOF)):
    """Tall thatched roof with rounded ends on posts, mats between them"""
    with m.at(x, z):
        m.box(w * 1.06, 0.010, d * 1.10, Paint("rubble", (0.72, 0.70, 0.66)), foot=FOOT)
        if open_:
            n = 5 if m.fine else 2
            for i in range(n):
                for s in (1, -1): m.bar(((i / (n - 1) - 0.5) * w * 0.86, 0.01, s * d * 0.40), ((i / (n - 1) - 0.5) * w * 0.86, h, s * d * 0.40), 0.003, TIMBER.shade(1.2), sides=4)
            m.box(w * 0.80, h - 0.012, d * 0.62, Paint("wattle", (1, 1, 1), WALL), y=0.010)
        else: m.box(w * 0.9, h - 0.010, d * 0.82, Paint("wattle", (1, 1, 1), WALL), y=0.010)
        m.hip(w, d, h, rise, paint, 0.012)
        if m.fine: m.box(w - d + 0.016, 0.005, 0.009, paint.shade(0.75), y=h + rise - 0.002)


MODELS["Oceania/cottage"] = lambda m: fale(m, 0.085, 0.060)
MODELS["Oceania/house"] = lambda m: fale(m, 0.110, 0.070, open_=False)
MODELS["Oceania/villa"] = lambda m: fale(m, 0.130, 0.078, 0.034, 0.068)
MODELS["Oceania/row"] = lambda m: (fale(m, 0.080, 0.060, x=-0.050), fale(m, 0.074, 0.056, x=0.046, z=0.004, open_=False))
MODELS["Oceania/courtyard"] = lambda m: (fale(m, 0.100, 0.062, x=-0.034, z=-0.034), fale(m, 0.066, 0.050, x=0.052, z=0.030), m.tree(-0.046, 0.040, 0.12, kind="palm"))
MODELS["Oceania/tenement"] = lambda m: fale(m, 0.155, 0.082, 0.036, 0.080, open_=False)


# --- landmarks ---

@model("NearEast/centre")
def ziggurat(m):
    base = Paint("mudbrick", (0.98, 0.78, 0.55))
    y, w, d = 0.0, 0.40, 0.34
    for i, h in enumerate((0.066, 0.050, 0.040, 0.034)):
        batter = 0.010
        o, t = m.ring(w, d), m.ring(w - 2 * batter, d - 2 * batter)
        low = FOOT if i == 0 else y
        for k in range(4):
            (x0, z0), (x1, z1), (x2, z2), (x3, z3) = o[k], o[(k + 1) % 4], t[(k + 1) % 4], t[k]
            m.sheet((x0, low, z0), (x1, low, z1), (x2, y + h, z2), (x3, y + h, z3), base.shade(1.0 - 0.03 * i))
            if m.fine:   # shallow buttresses
                n = int(math.hypot(x1 - x0, z1 - z0) / 0.030)
                for b in range(n):
                    f = (b + 0.5) / n
                    ax, az = x0 + (x1 - x0) * f, z0 + (z1 - z0) * f
                    with m.at(ax * 0.985, az * 0.985, y, [0, math.pi / 2, math.pi, -math.pi / 2][k]): m.box(0.012, h, 0.012, base.shade(1.06 - 0.03 * i))
        m.cover(t, y + h, Paint("flat", (0.98, 0.84, 0.64)))
        y += h
        w, d = w - 0.095, d - 0.085
    m.box(0.080, 0.046, 0.058, BLUE.on("glazed"), y=y)
    m.box(0.086, 0.006, 0.064, GOLD, y=y + 0.046)
    m.sheet((-0.010, y, 0.0296), (0.010, y, 0.0296), (0.010, y + 0.032, 0.0296), (-0.010, y + 0.032, 0.0296), GOLD.shade(0.5), fit=True)
    m.stairs(0.050, 0, 0, 0.066 + 0.050, 0.17 + 0.075, 0.105, SAND.shade(1.05), 14)
    for s in (-1, 1): m.box(0.012, 0.070, 0.10, base.shade(1.08), s * 0.033, 0, 0.19, foot=FOOT)
    m.flag(0.17, 0.066, 0.13, 0.11, 0.08)
    for s in (-1, 1):
        for i in range(2): m.tree(s * (0.17 - 0.05 * i), 0.215, 0.10, kind="palm")


def minaret(m, x, z, h, r=0.013, stone=SAND, cap=TURQUOISE):
    m.box(r * 2.6, h * 0.28, r * 2.6, stone, x, 0, z, foot=FOOT)
    m.lathe([(r, h * 0.28), (r * 0.80, h * 0.78)], 8, stone.shade(1.05), x, 0, z)
    m.lathe([(r * 0.8, h * 0.74), (r * 1.5, h * 0.78), (r * 1.5, h * 0.80), (r * 0.62, h * 0.80)], 8, stone.shade(1.1), x, 0, z, smooth=False)
    m.lathe([(r * 0.60, h * 0.80), (r * 0.55, h * 0.90)], 8, stone, x, 0, z)
    m.lathe([(r * 0.78, h * 0.90), (r * 0.62, h * 0.94), (0, h)], 8, cap, x, 0, z, fit=True)


@model("NearEast/centre@2", "SouthAsia/unused", stone=SAND, dome=TURQUOISE)
@model("Egypt/centre@4", stone=SAND.shade(1.03), dome=Paint("ashlar", (0.98, 0.90, 0.74)))
def mosque(m, stone, dome):
    w, d = 0.40, 0.38
    m.box(w, 0.012, d, PAVING, foot=FOOT)
    # Arcaded court in front, prayer hall behind
    t = 0.036
    wall = Paint("stucco_ground", stone.color)
    for x, z, a, turn in ((-w / 2 + t / 2, 0.075, 0.19, math.pi / 2), (w / 2 - t / 2, 0.075, 0.19, -math.pi / 2), (0, w / 2 - t / 2 - 0.022, w - 2 * t, math.pi)):
        with m.at(x, z, 0.012, turn):
            m.walls(m.ring(a, t), 0, 0.046, wall)
            m.terrace(a, t, 0.046, Paint("flat", (1, 0.95, 0.85)), stone, 0.007)
            if m.fine:
                for i in range(int(a / 0.045)): m.dome(0.014, 0.012, 0.047, dome, 8, (i + 0.5) * 0.045 - a / 2 + 0.01, 0, 2)
    m.box(0.090, 0.012 + 0.066, 0.046, stone.shade(1.05), 0, 0, 0.160, foot=FOOT)
    m.sheet((-0.022, 0.012, 0.1836), (0.022, 0.012, 0.1836), (0.022, 0.060, 0.1836), (-0.022, 0.060, 0.1836), BLUE.shade(0.8), fit=True)
    m.box(0.030, 0.006, 0.030, MARBLE, 0, 0.012, 0.060, top=Paint("pool", (1, 1, 1)))
    hall = -0.095
    m.walls(m.ring(w - 0.02, 0.17, 0, hall), 0.012, 0.080, wall, below=0.08)
    m.terrace(w - 0.02, 0.17, 0.080, Paint("flat", (1, 0.95, 0.85)), stone, 0.009, 0, hall)
    m.box(0.082, 0.118, 0.020, stone.shade(1.06), 0, 0, hall + 0.086, foot=FOOT)
    m.sheet((-0.030, 0.012, hall + 0.0966), (0.030, 0.012, hall + 0.0966), (0.030, 0.100, hall + 0.0966), (-0.030, 0.100, hall + 0.0966), BLUE, fit=True)
    m.sheet((-0.016, 0.012, hall + 0.0972), (0.016, 0.012, hall + 0.0972), (0.016, 0.070, hall + 0.0972), (-0.016, 0.070, hall + 0.0972), DARK, fit=True)
    m.lathe([(0.066, 0.080), (0.066, 0.112)], 16, Paint("stucco_ground", stone.color), 0, 0, hall, repeat=12)
    m.lathe([(0.069, 0.112), (0.073, 0.128), (0.066, 0.152), (0.044, 0.180), (0.016, 0.198), (0, 0.204)], 18, dome, 0, 0, hall, fit=True, repeat=0.6)
    m.lathe([(0.003, 0.200), (0.005, 0.210), (0.0015, 0.216), (0, 0.228)], 5, GOLD, 0, 0, hall)
    for s in (-1, 1): m.dome(0.034, 0.034, 0.088, dome, 12, s * 0.115, hall, 4, 0.012)
    for x, z, h in ((-0.185, 0.165, 0.24), (0.185, 0.165, 0.24), (-0.180, -0.165, 0.21), (0.180, -0.165, 0.21)): minaret(m, x, z, h, stone=stone, cap=dome)
    m.flag(0.105, 0.012, 0.178, 0.09, 0.06)


@model("Egypt/centre")
def egyptian_temple(m):
    stone = SAND
    w = 0.36
    m.box(w + 0.05, 0.010, 0.44, PAVING.shade(0.95), foot=FOOT)
    def tapered(x, z, a, b, h, k, paint, y=0.010):
        o, t = m.ring(a, b, x, z), m.ring(a - 2 * k, b - 2 * k, x, z)
        for i in range(4):
            (x0, z0), (x1, z1), (x2, z2), (x3, z3) = o[i], o[(i + 1) % 4], t[(i + 1) % 4], t[i]
            m.sheet((x0, y, z0), (x1, y, z1), (x2, y + h, z2), (x3, y + h, z3), paint)
        m.cover(t, y + h, paint.shade(1.08))
        if m.fine: m.box(a - 2 * k + 0.012, 0.006, b - 2 * k + 0.012, paint.shade(1.12), x, y + h, z)
    front = 0.120
    for s in (-1, 1):
        tapered(s * 0.108, front, 0.150, 0.046, 0.125, 0.011, stone)
        if m.fine:
            for i in (0, 1):
                m.bar((s * (0.080 + i * 0.05), 0.01, front + 0.026), (s * (0.080 + i * 0.05), 0.175, front + 0.021), 0.0024, TIMBER, 0.0016, 4)
                m.face([(s * (0.080 + i * 0.05) + a, b, front + 0.021) for a, b in ((0, 0.158), (0.024, 0.162), (0.024, 0.172), (0, 0.174))], [(0, 0), (.1, 0), (.1, 1), (0, 1)], Paint("cloth", (1, 1, 1), NATION1))
            # Pharaohs seated before it, painted reliefs
            m.box(0.018, 0.026, 0.020, stone.shade(0.9), s * 0.052, 0.010, front + 0.040)
            m.box(0.016, 0.030, 0.012, stone.shade(0.92), s * 0.052, 0.036, front + 0.034)
            m.lathe([(0.008, 0.066), (0.007, 0.076), (0, 0.082)], 6, stone, s * 0.052, 0, front + 0.036)
            for i in range(3): m.sheet((s * 0.108 - 0.050 + i * 0.036, 0.050, front + 0.0207), (s * 0.108 - 0.026 + i * 0.036, 0.050, front + 0.0207), (s * 0.108 - 0.026 + i * 0.036, 0.090, front + 0.0168), (s * 0.108 - 0.050 + i * 0.036, 0.090, front + 0.0168), Paint("plaster", [(0.80, 0.50, 0.34), (0.52, 0.62, 0.62), (0.86, 0.68, 0.40)][i]), fit=True)
        # Obelisk
        ob = Paint("marble", (1.0, 0.76, 0.62))
        o, t = m.ring(0.015, 0.015, s * 0.082, 0.190), m.ring(0.010, 0.010, s * 0.082, 0.190)
        for i in range(4): m.sheet((o[i][0], 0.01, o[i][1]), (o[(i + 1) % 4][0], 0.01, o[(i + 1) % 4][1]), (t[(i + 1) % 4][0], 0.150, t[(i + 1) % 4][1]), (t[i][0], 0.150, t[i][1]), ob, fit=True)
        m.hip(0.010, 0.010, 0.150, 0.012, GOLD, 0, s * 0.082, 0.190, thick=0, ridge=False)
    m.box(0.060, 0.090, 0.040, stone.shade(0.96), 0, 0.010, front)
    m.sheet((-0.017, 0.010, front + 0.0206), (0.017, 0.010, front + 0.0206), (0.017, 0.074, front + 0.0206), (-0.017, 0.074, front + 0.0206), DARK, fit=True)
    # Court with columns, then the roofed hall and the shrine
    h = 0.064
    for s in (-1, 1):
        m.box(0.014, h + 0.012, 0.150, stone, s * (w / 2 - 0.007), 0.010, 0.022)
        m.colonnade(s * (w / 2 - 0.036), 0.090, s * (w / 2 - 0.036), -0.040, 5, 0.010, h - 0.006, 0.0085, Paint("flutes", (1.0, 0.86, 0.66)), 7)
        m.box(0.036, 0.008, 0.150, stone.shade(1.05), s * (w / 2 - 0.028), h + 0.004, 0.022, bottom=True)
    m.box(w, 0.088, 0.120, stone, 0, 0.010, -0.112)
    m.box(w * 0.46, 0.020, 0.120, stone.shade(1.05), 0, 0.098, -0.112)
    if m.fine:
        for i in range(7): m.column(-0.135 + i * 0.045, -0.046, 0.010, 0.086, 0.0095, Paint("flutes", (0.98, 0.80, 0.60)), 8)
        for i in range(6): m.sheet((-0.070 + i * 0.024, 0.102, -0.0515), (-0.058 + i * 0.024, 0.102, -0.0515), (-0.058 + i * 0.024, 0.115, -0.0515), (-0.070 + i * 0.024, 0.115, -0.0515), DARK, fit=True)
    m.box(w * 0.62, 0.066, 0.070, stone.shade(0.97), 0, 0.010, -0.190)
    for s in (-1, 1):
        for i in range(3): m.tree(s * 0.185, 0.205 - i * 0.03, 0.085 + 0.01 * i, kind="palm")


@model("NorthEurope/centre", "EastEurope/centre")
@model("America/centre@0")
def great_hall(m):
    """Long hall of a chieftain with carved gables, on a mound inside a yard"""
    m.box(0.36, 0.016, 0.26, Paint("rubble", (0.76, 0.74, 0.68)), foot=FOOT, top=Paint("dirt", (1.0, 0.98, 0.92)))
    wall = Paint("planks", (0.66, 0.48, 0.33))
    cap = Paint("shingles", (0.74, 0.60, 0.46))
    w, d, h = 0.27, 0.105, 0.046
    with m.at(0, -0.020, 0.016):
        m.box(w, h, d, wall)
        m.gable(w, d, h, 0.088, cap, wall, 0.018, thick=0.006, end=0.012)
        # Lower roofs along both sides
        for s in (1, -1):
            with m.at(0, 0, 0, 0 if s > 0 else math.pi):
                m.slope((-w * 0.44, 0.024, d / 2 + 0.034), (w * 0.44, 0.024, d / 2 + 0.034), (w * 0.44, 0.046, d / 2 + 0.002), (-w * 0.44, 0.046, d / 2 + 0.002), cap.shade(0.92), 0.005)
                m.sheet((-w * 0.42, 0, d / 2 + 0.028), (w * 0.42, 0, d / 2 + 0.028), (w * 0.42, 0.027, d / 2 + 0.028), (-w * 0.42, 0.027, d / 2 + 0.028), wall.shade(0.9))
        for s in (-1, 1):
            x = s * (w / 2 + 0.013)
            for t in (-1, 1): m.bar((x, h + 0.070, t * 0.018), (x + s * 0.004, h + 0.112, -t * 0.013), 0.0028, TIMBER, 0.0018, 4)
        # Porch
        m.box(0.052, 0.040, 0.050, wall, 0.0, 0, d / 2 + 0.030)
        m.gable(0.056, 0.052, 0.040, 0.036, cap, wall, 0.008, 0, d / 2 + 0.030, math.pi / 2, thick=0.005)
        m.sheet((-0.012, 0, d / 2 + 0.0556), (0.012, 0, d / 2 + 0.0556), (0.012, 0.032, d / 2 + 0.0556), (-0.012, 0.032, d / 2 + 0.0556), DARK, fit=True)
        if m.fine:
            for i in range(5):
                a = -0.10 + i * 0.05
                m.face([(a + math.sin(-k * math.pi / 4) * 0.010, 0.030 + math.cos(k * math.pi / 4) * 0.010, d / 2 + 0.0335) for k in range(8)], [(0.02, 0.5)] * 8, Paint("cloth", (1, 1, 1), NATION1 if i % 2 else NATION2))
    m.flag(0.145, 0.016, 0.095, 0.15, 0.085)
    if m.fine:
        for i in range(3): m.lathe([(0.011, 0.016), (0.011, 0.030), (0, 0.032)], 7, TIMBER.shade(1.4), -0.145 + 0.024 * i, 0, 0.09)


def spire(m, x, z, w, y, h, paint, sides=4):
    m.lathe([(w * 0.76, y), (w * 0.25, y + h * 0.62), (0, y + h)], sides, paint, x, 0, z, math.pi / 4 if sides == 4 else 0, fit=True, smooth=False if sides == 4 else True)
    m.lathe([(0.002, y + h - 0.004), (0.0035, y + h + 0.004), (0, y + h + 0.012)], 4, GOLD, x, 0, z)


def rose(m, x, y, z, r):
    n = 12
    m.face([(x + math.sin(-k * 2 * math.pi / n) * r * 1.18, y + math.cos(k * 2 * math.pi / n) * r * 1.18, z) for k in range(n)], [(0.01, 0.6)] * n, MARBLE)
    m.face([(x + math.sin(-k * 2 * math.pi / n) * r, y + math.cos(k * 2 * math.pi / n) * r, z + 0.0008) for k in range(n)], [(0.01, 0.6)] * n, Paint("pool", (0.42, 0.40, 0.70)))
    for k in range(6):
        a = k * math.pi / 6
        dx, dy = math.cos(a), math.sin(a)
        q = [(x - dx * r + dy * 0.0008, y - dy * r - dx * 0.0008), (x + dx * r + dy * 0.0008, y + dy * r - dx * 0.0008), (x + dx * r - dy * 0.0008, y + dy * r + dx * 0.0008), (x - dx * r - dy * 0.0008, y - dy * r + dx * 0.0008)]
        m.face([(a_, b_, z + 0.0014) for a_, b_ in q], [(0, .5)] * 4, MARBLE)


@model("NorthEurope/centre@2")
def cathedral(m, stone=GREY):
    m.box(0.40, 0.010, 0.44, Paint("cobbles", (0.98, 0.97, 0.94)), foot=FOOT)
    lancets = Paint("gothic", (1.0, 0.99, 0.96))
    y0 = 0.010
    front, back = 0.120, -0.165
    nw, nh, rise = 0.066, 0.104, 0.056
    length = front - back
    mid = (front + back) / 2
    m.walls(m.ring(nw, length, 0, mid), y0, y0 + nh, stone)
    for s in (1, -1): m.storey(s * nw / 2, (front if s > 0 else back), s * nw / 2, (back if s > 0 else front), y0 + 0.046, y0 + nh, lancets, 0.62)
    m.gable(length, nw, y0 + nh, rise, SLATE, stone, 0.004, 0, mid, math.pi / 2, end=0.002)
    # Aisles with chapels
    aw, ah = 0.034, 0.048
    for s in (1, -1):
        x = s * (nw / 2 + aw / 2)
        m.storey(s * (nw / 2 + aw), (front - 0.02 if s > 0 else back + 0.02), s * (nw / 2 + aw), (back + 0.02 if s > 0 else front - 0.02), y0, y0 + ah, lancets, 0.70, below=0.08)
        with m.at(x, mid, 0, s * math.pi / 2):
            m.slope((-length / 2 + 0.02, y0 + ah - 0.001, aw / 2 + 0.004), (length / 2 - 0.02, y0 + ah - 0.001, aw / 2 + 0.004), (length / 2 - 0.02, y0 + ah + 0.018, -aw / 2), (-length / 2 + 0.02, y0 + ah + 0.018, -aw / 2), LEAD, 0.003)
        if m.fine:   # buttresses and flyers
            for i in range(6):
                z = front - 0.040 - i * 0.040
                if abs(z + 0.045) < 0.034: continue
                bx = s * (nw / 2 + aw + 0.006)
                m.box(0.014, ah + 0.022, 0.006, stone.shade(0.96), bx, y0, z, foot=FOOT)
                m.hip(0.010, 0.006, y0 + ah + 0.022, 0.014, stone, 0, bx, z, thick=0, ridge=False)
                m.bar((bx, y0 + ah + 0.014, z), (s * nw / 2, y0 + nh - 0.016, z), 0.0026, stone, sides=4)
    # Transept
    tz, tw, td = -0.045, 0.170, 0.056
    m.walls(m.ring(tw, td, 0, tz), y0, y0 + nh, stone, below=0.08)
    for s in (1, -1):
        with m.at(0, tz, 0, s * math.pi / 2): m.storey(-td / 2, tw / 2 + 0.0006, td / 2, tw / 2 + 0.0006, y0 + 0.020, y0 + nh, lancets, 0.33)
    m.gable(tw, td, y0 + nh, 0.048, SLATE, stone, 0.004, 0, tz, end=0.002)
    # Choir
    m.lathe([(nw / 2 + 0.020, FOOT), (nw / 2 + 0.020, y0 + 0.056)], 12, stone, 0, 0, back)
    m.lathe([(nw / 2 + 0.024, y0 + 0.055), (nw / 2, y0 + 0.074)], 12, LEAD, 0, 0, back)
    m.lathe([(nw / 2, y0 + 0.05), (nw / 2, y0 + nh)], 12, lancets, 0, 0, back, repeat=6)
    m.lathe([(nw / 2 + 0.004, y0 + nh), (0, y0 + nh + rise)], 12, SLATE, 0, 0, back, fit=True)
    spire(m, 0, tz, 0.014, y0 + nh + 0.040, 0.085, LEAD, 6)
    # West front: two towers, three portals, the rose
    t = 0.048
    for s in (-1, 1):
        x, z = s * 0.047, front + 0.006
        m.box(t, 0.070, t, stone, x, 0, z, foot=FOOT)
        m.walls(m.ring(t, t, x, z), 0.070, 0.120, lancets, 0.95)
        m.walls(m.ring(t * 0.94, t * 0.94, x, z), 0.120, 0.172, lancets, 0.46)
        m.box(t * 1.08, 0.004, t * 1.08, stone.shade(1.08), x, 0.120, z, bottom=True)
        m.box(t * 1.04, 0.005, t * 1.04, stone.shade(1.08), x, 0.172, z, bottom=True)
        if m.fine:
            for a in (-1, 1):
                for b in (-1, 1): m.lathe([(0.004, 0.177), (0.003, 0.187), (0, 0.202)], 4, stone, x + a * t * 0.42, 0, z + b * t * 0.42)
        spire(m, x, z, t * 0.62, 0.177, 0.100, SLATE.shade(0.95), 8)
    m.box(0.048, 0.132, 0.030, stone, 0, 0, front + 0.004, foot=FOOT)
    m.gable(0.030, 0.048, 0.132, 0.026, SLATE, stone, 0.002, 0, front + 0.004, math.pi / 2, end=0.002)
    if m.fine:
        rose(m, 0, 0.094, front + 0.0195, 0.017)
        for x, k in ((0, 1.2), (-0.047, 1.0), (0.047, 1.0)):
            z = front + (0.0196 if x == 0 else 0.0304)
            r = 0.012 * k
            for q, paint, o in ((1.4, stone.shade(1.1), 0), (1.0, DARK, 0.0008)):
                m.face([(x - r * q, 0.010, z + o), (x + r * q, 0.010, z + o), (x + r * q, 0.032 * k, z + o), (x + r * q * 0.55, 0.045 * k * (1 + 0.1 * (q - 1)), z + o), (x, 0.052 * k * (1 + 0.15 * (q - 1)), z + o), (x - r * q * 0.55, 0.045 * k * (1 + 0.1 * (q - 1)), z + o), (x - r * q, 0.032 * k, z + o)], [(0.01, .5)] * 7, paint)
    m.flag(0.150, 0.010, 0.170, 0.12, 0.08)
    # Houses of the chapter, a well
    s = STYLES["NorthEurope"]
    with m.at(-0.158, -0.080, 0.008, math.pi / 2):
        roof(m, s, 0.12, 0.052, block(m, s, 0.12, 0.052, 1))
    if m.fine: m.lathe([(0.010, 0.010), (0.010, 0.020), (0.007, 0.020), (0.007, 0.012)], 8, stone, 0.135, 0, 0.12, smooth=False)


def onion(m, x, z, y, r, paint, drum=WHITE, h=0.03):
    m.lathe([(r, y), (r, y + h)], 10, drum.on("stucco_ground") if m.fine else drum, x, 0, z, repeat=6 if m.fine else 1)
    y += h
    m.lathe([(r * 0.95, y), (r * 1.42, y + r * 0.95), (r * 1.30, y + r * 1.7), (r * 0.62, y + r * 2.6), (r * 0.16, y + r * 3.3), (0, y + r * 3.7)], 12, paint, x, 0, z, fit=True, repeat=0.6)
    m.bar((x, y + r * 3.4, z), (x, y + r * 4.7, z), 0.0014, GOLD, sides=3)
    if m.fine: m.box(0.009, 0.0016, 0.0016, GOLD, x, y + r * 4.3, z)


@model("EastEurope/centre@2")
def onion_cathedral(m):
    m.box(0.36, 0.010, 0.36, Paint("cobbles", (1, 0.98, 0.95)), foot=FOOT)
    body = Paint("stucco_upper", (1.04, 1.02, 0.98))
    w, d, h = 0.170, 0.150, 0.100
    z = -0.040
    m.walls(m.ring(w, d, 0, z), 0.010, 0.060, Paint("stucco_ground", (1.04, 1.02, 0.98)), below=0.08)
    m.walls(m.ring(w, d, 0, z), 0.060, 0.010 + h, body)
    # Rounded gables along the top
    for k in range(4):
        side = w if k % 2 == 0 else d
        with m.at(0, z, 0, k * math.pi / 2):
            for i in range(3):
                x, r = (i - 1) * side / 3, side / 6
                m.face([(x + math.cos(a * math.pi / 6) * r, 0.110 + math.sin(a * math.pi / 6) * r * 0.9, (d if k % 2 == 0 else w) / 2) for a in range(7)], [(0.02 * a, 0.3 + 0.1 * (a % 2)) for a in range(7)], WHITE)
    m.hip(w * 0.98, d * 0.98, 0.110, 0.030, COPPER, 0, 0, z, ridge=False)
    onion(m, 0, z, 0.128, 0.024, GOLD, h=0.040)
    green, blue = Paint("glazed", (0.30, 0.60, 0.44)), Paint("glazed", (0.26, 0.44, 0.76))
    for x, dz, paint in ((-0.055, 0.046, blue), (0.055, 0.046, green), (-0.055, -0.046, green), (0.055, -0.046, blue)): onion(m, x, z + dz, 0.116, 0.015, paint, h=0.028)
    # Apses and porch
    m.box(0.050, 0.044, 0.044, WHITE, 0, 0.010, z + d / 2 + 0.020)
    m.gable(0.046, 0.050, 0.054, 0.024, green, WHITE, 0.005, 0, z + d / 2 + 0.020, math.pi / 2)
    m.sheet((-0.012, 0.010, z + d / 2 + 0.0426), (0.012, 0.010, z + d / 2 + 0.0426), (0.012, 0.044, z + d / 2 + 0.0426), (-0.012, 0.044, z + d / 2 + 0.0426), DARK, fit=True)
    # Bell tower, set apart
    bx, bz = 0.138, 0.085
    m.box(0.048, 0.080, 0.048, WHITE, bx, 0, bz, foot=FOOT)
    m.walls(m.ring(0.042, 0.042, bx, bz), 0.080, 0.122, Paint("stucco_ground", (1.04, 1.02, 0.98)), 0.5)
    m.lathe([(0.030, 0.122), (0.010, 0.165), (0.009, 0.172)], 8, green, bx, 0, bz, fit=True)
    onion(m, bx, bz, 0.170, 0.009, GOLD, h=0.010)
    m.flag(-0.135, 0.010, 0.140, 0.14, 0.085)


def hall(m, w, d, h, rise, tiles=IMPERIAL, x=0.0, z=0.0, y=0.0, bays=7, double=False, wall=VERMILION, over=0.020):
    """East Asian hall: red columns before a lattice wall under a swept roof"""
    with m.at(x, z, y):
        m.walls(m.ring(w * 0.90, d * 0.74), 0, h, Paint("asian_upper", (0.98, 0.72, 0.62)), 0.75)
        if m.fine:
            for s in (1, -1): m.colonnade(-w / 2 + 0.006, s * (d / 2 - 0.004), w / 2 - 0.006, s * (d / 2 - 0.004), bays + 1, 0, h, 0.0036, wall.on("plaster"), 6 if w > 0.09 else 4, capital=False, )
        m.box(w, 0.006, d, Paint("plaster", (0.30, 0.46, 0.56)), y=h - 0.004, bottom=True)
        if double:
            top = h + 0.018
            swept(m, houses.Style("plaster", "plaster", "glazed", 1, 0), w, d, h, rise * 0.55, over, gablets=False, roof_paint=tiles, ends=wall) if m.far else skirt(m, w, d, h, rise * 0.34, over, tiles)
            m.walls(m.ring(w * 0.78, d * 0.62), h + rise * 0.18, h + rise * 0.34 + 0.022, Paint("asian_upper", (0.98, 0.72, 0.62)), 1.2)
            swept(m, None, w * 0.80, d * 0.66, h + rise * 0.34 + 0.020, rise * 0.95, over * 0.95, roof_paint=tiles, ends=wall)
        else: swept(m, None, w, d, h, rise, over, roof_paint=tiles, ends=wall)


def skirt(m, w, d, y, rise, over, tiles):
    """Lower of two roofs: only its rim"""
    hw, hd = w / 2 + over, d / 2 + over
    iw, id_ = w * 0.39, d * 0.31
    lift = over * 0.45
    o = [(-hw, hd), (hw, hd), (hw, -hd), (-hw, -hd)]
    n = [(-iw, id_), (iw, id_), (iw, -id_), (-iw, -id_)]
    for i in range(4):
        a, b, c, e = o[i], o[(i + 1) % 4], n[(i + 1) % 4], n[i]
        ah, ch = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), ((c[0] + e[0]) / 2, (c[1] + e[1]) / 2)
        m.slope((a[0], y - 0.004 + lift, a[1]), (ah[0], y - 0.004, ah[1]), (ch[0], y + rise, ch[1]), (e[0], y + rise, e[1]), tiles, 0.004)
        m.slope((ah[0], y - 0.004, ah[1]), (b[0], y - 0.004 + lift, b[1]), (c[0], y + rise, c[1]), (ch[0], y + rise, ch[1]), tiles, 0.004)
        m.ridge((a[0], y - 0.004 + lift, a[1]), (e[0], y + rise, e[1]), tiles, 0.0035)


def balustrade(m, w, d, y, paint=MARBLE):
    if m.far: return
    for s in (1, -1):
        m.box(w, 0.008, 0.003, paint, 0, y, s * (d / 2 - 0.002))
        m.box(0.003, 0.008, d, paint, s * (w / 2 - 0.002), y, 0)


@model("EastAsia/centre", tiles=GREYTILE, double=False)
@model("EastAsia/centre@2", tiles=IMPERIAL, double=True)
def palace(m, tiles, double):
    w, d = 0.42, 0.42
    m.box(w, 0.010, d, Paint("paving", (0.94, 0.92, 0.88)), foot=FOOT)
    # Main hall on a marble terrace
    y = 0.010
    for i, (a, b) in enumerate(((0.270, 0.190), (0.244, 0.160)) if double else ((0.240, 0.160),)):
        m.box(a, 0.017, b, MARBLE.shade(0.96 + 0.03 * i), 0, y, -0.055, top=PAVING)
        y += 0.017
        with m.at(0, -0.055): balustrade(m, a, b, y)
    m.stairs(0.048, 0, 0.010, y, -0.055 + 0.115, -0.055 + 0.076, MARBLE, 6)
    hall(m, 0.200, 0.108, 0.050, 0.050, tiles, 0, -0.060, y, double=double)
    # Side halls, wall, gate
    for s in (-1, 1):
        with m.at(s * (w / 2 - 0.032), -0.010, 0.010, -s * math.pi / 2): hall(m, 0.150, 0.046, 0.034, 0.026, tiles.shade(0.92), bays=5, over=0.012)
        with m.at(s * 0.118, d / 2 - 0.016, 0.010):
            m.box(0.170, 0.030, 0.010, VERMILION)
            m.gable(0.170, 0.012, 0.030, 0.008, tiles, VERMILION, 0.004, ridge=False)
    hall(m, 0.084, 0.044, 0.046, 0.030, tiles, 0, d / 2 - 0.018, 0.010, bays=3, over=0.014)
    m.sheet((-0.014, 0.010, d / 2 - 0.0005), (0.014, 0.010, d / 2 - 0.0005), (0.014, 0.046, d / 2 - 0.0005), (-0.014, 0.046, d / 2 - 0.0005), DARK, fit=True)
    if m.fine:
        for s in (-1, 1):
            m.lathe([(0.006, 0.010), (0.005, 0.020), (0.008, 0.028), (0.004, 0.032), (0, 0.036)], 7, BRONZE, s * 0.045, 0, 0.105)
            m.tree(s * 0.100, 0.130, 0.095, kind="pine")
    m.flag(0.062, 0.010, 0.140, 0.13, 0.08)


@model("EastAsia/temple")
def pagoda(m, tiers=5, tiles=GREYTILE):
    m.box(0.110, 0.014, 0.110, MARBLE.shade(0.95), foot=FOOT, top=PAVING)
    y, w = 0.014, 0.066
    for i in range(tiers):
        h = 0.030 - i * 0.0015
        m.walls(m.ring(w * 0.84, w * 0.84), y, y + h, Paint("asian_upper", (0.98, 0.70, 0.60)), 0.9)
        if i < tiers - 1: skirt(m, w, w, y + h, 0.013, 0.016, tiles)
        else:
            m.hip(w, w, y + h, 0.026, tiles, 0.016)
            m.lathe([(0.003, y + h + 0.020), (0.005, y + h + 0.030), (0.002, y + h + 0.036), (0.004, y + h + 0.042), (0, y + h + 0.070)], 6, GOLD)
        y += h + 0.010
        w *= 0.90


def shikhara(m, x, z, r, h, y=0.0, stone=Paint("ashlar", (0.98, 0.76, 0.54)), sides=16):
    """Curved ribbed tower with a stone cushion on top"""
    if m.far: sides = 8
    profile = [(1.0, 0), (0.99, 0.16), (0.95, 0.34), (0.86, 0.52), (0.72, 0.70), (0.52, 0.86), (0.34, 0.94)]
    if m.far: profile = [profile[0], profile[3], profile[6]]
    rings = []
    for k, (a, b) in enumerate(profile):
        row = []
        for i in range(sides + 1):
            t = 2 * math.pi * i / sides
            # Square with ribs
            q = 1 / max(abs(math.sin(t)), abs(math.cos(t))) if i % 2 == 0 else 0.90 / max(abs(math.sin(t)), abs(math.cos(t)))
            q = min(q, 1.18)
            n = (math.sin(t), 0.30 + 0.5 * b, math.cos(t))
            le = math.sqrt(sum(c * c for c in n))
            row.append(m.vertex((x + math.sin(t) * r * a * q, y + h * b, z + math.cos(t) * r * a * q), tuple(c / le for c in n), i / sides * 0.6, (b * 3) % 1 if m.fine else b, stone if i % 2 == 0 else stone.shade(0.82)))
        rings.append(row)
    for a, b in zip(rings, rings[1:]):
        for i in range(sides): m.tri += [(a[i], a[i + 1], b[i + 1]), (a[i], b[i + 1], b[i])]
    m.lathe([(r * 0.30, y + h * 0.93), (r * 0.52, y + h * 0.955), (r * 0.52, y + h * 0.975), (r * 0.20, y + h)], 12, stone.shade(1.08), x, 0, z)
    m.lathe([(r * 0.12, y + h * 0.99), (r * 0.16, y + h * 1.03), (0, y + h * 1.09)], 6, GOLD, x, 0, z)


@model("SouthAsia/centre")
def hindu_temple(m):
    stone = Paint("ashlar", (0.98, 0.76, 0.54))
    m.box(0.36, 0.012, 0.42, Paint("paving", (0.98, 0.86, 0.70)), foot=FOOT)
    m.steps(0.200, 0.300, 3, 0.011, 0.007, stone.shade(0.96), 0, -0.020, 0.012)
    y = 0.045
    m.stairs(0.052, 0, 0.012, y, 0.180, 0.120, stone.shade(1.05), 6)
    z = -0.085
    m.box(0.104, 0.040, 0.104, stone.shade(0.94), 0, y, z)
    shikhara(m, 0, z, 0.050, 0.175, y + 0.038, stone)
    for dx, dz in ((-1, 0), (1, 0), (0, 1), (0, -1)): shikhara(m, dx * 0.042, z + dz * 0.042, 0.026, 0.098, y + 0.036, stone.shade(0.97), 12)
    # Halls stepping up towards the tower
    for i, (zz, w, h) in enumerate(((0.005, 0.090, 0.062), (0.068, 0.070, 0.044))):
        m.walls(m.ring(w, 0.066, 0, zz), y, y + 0.030, Paint("stucco_ground", (0.98, 0.76, 0.54)), 0.9)
        for k in range(3): m.box(w * (1.10 - k * 0.28), (h - 0.030) / 3 + 0.001, 0.070 * (1.06 - k * 0.24), stone.shade(1.05 - 0.07 * (k % 2)), 0, y + 0.030 + k * (h - 0.030) / 3, zz)
        m.lathe([(0.007, y + h), (0.010, y + h + 0.006), (0, y + h + 0.018)], 6, GOLD, 0, 0, zz)
    for sx in (-1, 1):
        for sz in (-0.165, 0.150): shikhara(m, sx * 0.145, sz, 0.021, 0.085, 0.012, stone.shade(0.95), 12)
    m.box(0.064, 0.006, 0.064, stone, -0.140, 0.012, 0.0, top=Paint("pool", (1, 1, 1)))
    m.flag(0.040, 0.012, 0.185, 0.14, 0.08)
    m.tree(0.140, 0.040, 0.11, kind="palm")
    m.tree(0.150, -0.050, 0.12)


@model("Oceania/centre")
def marae(m):
    basalt = Paint("rubble", (0.62, 0.60, 0.58))
    m.box(0.40, 0.014, 0.36, basalt, foot=FOOT, top=Paint("paving", (0.80, 0.77, 0.70)))
    y = 0.014
    for i in range(4): m.box(0.190 - i * 0.030, 0.014, 0.080 - i * 0.014, basalt.shade(1.05 + 0.04 * i), -0.080, y + i * 0.014, -0.120)
    with m.at(0.095, -0.060, 0.012): fale(m, 0.170, 0.096, 0.040, 0.105, open_=True, paint=Paint("thatch", (0.94, 0.80, 0.56)))
    with m.at(-0.130, 0.060, 0.012, 0.5): fale(m, 0.090, 0.060, 0.030, 0.062, open_=False, paint=Paint("thatch", (0.86, 0.72, 0.50)))
    if m.fine:
        for i in range(5):   # ancestors in wood
            x = -0.165 + i * 0.042
            m.lathe([(0.006, y + 0.056), (0.005, y + 0.066), (0.008, y + 0.074), (0.006, y + 0.082), (0.008, y + 0.090), (0, y + 0.096)], 6, Paint("planks", (0.62, 0.40, 0.27)), x + 0.01, -0.056 if False else -0.0, -0.120 + 0.0)
            m.box(0.011, 0.050 + 0.01 * (i % 2), 0.008, Paint("planks", (0.62, 0.38, 0.25)), x, y, -0.050)
        for i in range(2):
            with m.at(0.020 + i * 0.030, 0.120, y, 0.3): m.vault(0.110, 0.013, 0.0, 0.010, Paint("planks", (0.72, 0.50, 0.32)), TIMBER)
    m.flag(0.015, y, 0.060, 0.14, 0.085)
    for x, z in ((-0.180, 0.150), (0.180, 0.130), (0.185, -0.150)): m.tree(x, z, 0.15, kind="palm")


@model("Steppe/centre")
def great_ger(m):
    m.lathe([(0.170, FOOT), (0.165, 0.016), (0, 0.016)], 18, Paint("planks", (0.74, 0.56, 0.40)), 0, 0, -0.030, smooth=False)
    felt, blue = Paint("felt", (1.04, 1.02, 0.96)), Paint("cloth", (1, 1, 1), NATION1)
    r, z = 0.112, -0.030
    m.lathe([(r, 0.016), (r, 0.074)], 20, felt, 0, 0, z, repeat=2)
    m.lathe([(r * 1.012, 0.052), (r * 1.012, 0.066)], 20, blue, 0, 0, z)
    m.lathe([(r * 1.06, 0.072), (r * 0.55, 0.112), (r * 0.17, 0.128), (r * 0.15, 0.140), (0, 0.142)], 20, Paint("felt", (0.98, 0.90, 0.76)), 0, 0, z, repeat=2)
    m.lathe([(r * 1.065, 0.070), (r * 0.94, 0.0815)], 20, blue, 0, 0, z)
    m.lathe([(0.005, 0.140), (0.008, 0.148), (0, 0.164)], 6, GOLD, 0, 0, z)
    m.box(0.052, 0.050, 0.018, Paint("planks", (0.80, 0.34, 0.20)), 0, 0.016, z + r)
    m.gable(0.018, 0.056, 0.066, 0.016, GOLD.on("glazed"), blue, 0.004, 0, z + r, math.pi / 2)
    m.stairs(0.044, 0, 0, 0.016, z + 0.195, z + 0.165, TIMBER.shade(1.6), 3)
    for x, zz, k in ((-0.170, 0.075, 1.0), (0.172, 0.070, 1.05), (-0.165, -0.130, 0.9), (0.165, -0.135, 0.95)): ger(m, 0.046 * k, 0.030 * k, x, zz, felt)
    for s in (-1, 1):   # horsetail standards
        m.bar((s * 0.060, 0, 0.150), (s * 0.060, 0.135, 0.150), 0.0024, TIMBER, 0.0016, 4)
        m.lathe([(0.002, 0.092), (0.009, 0.100), (0.010, 0.114), (0.003, 0.126)], 7, Paint("thatch", (0.24, 0.20, 0.17) if s > 0 else (0.95, 0.92, 0.85)), s * 0.060, 0, 0.150)
    m.flag(0.090, 0, 0.160, 0.14, 0.09)


@model("SubSaharan/centre")
def sahel_mosque(m):
    clay = Paint("plaster", (0.98, 0.74, 0.50))
    m.box(0.36, 0.016, 0.30, clay.shade(0.95), foot=FOOT, top=Paint("dirt", (1.1, 1.0, 0.86)))
    y = 0.016
    w, d, h = 0.270, 0.140, 0.082
    z = -0.030
    m.box(w, h, d, clay, 0, y, z, top=Paint("flat", (1.0, 0.86, 0.66)))
    def pinnacle(x, zz, r, top, sticks=0):
        m.lathe([(r * 1.25, y), (r, y + top * 0.55), (r * 0.62, y + top * 0.90), (0, y + top)], 8, clay.shade(1.04), x, 0, zz)
        if m.fine:
            for k in range(sticks):
                a = y + top * (0.30 + 0.17 * k)
                for t in (-0.6, 0, 0.6): m.bar((x + math.sin(t) * r * 0.7, a, zz + math.cos(t) * r * 0.7), (x + math.sin(t) * (r + 0.012), a + 0.001, zz + math.cos(t) * (r + 0.012)), 0.0016, TIMBER.shade(1.2), sides=3)
    front = z + d / 2
    for i in range(-5, 6):
        if i in (-3, 0, 3): continue
        pinnacle(i * w / 10.4, front, 0.0085, h + 0.018)
        pinnacle(i * w / 10.4, z - d / 2, 0.0085, h + 0.016)
    for s in (-1, 1):
        for k in range(5): pinnacle(s * w / 2, z + (k - 2) * d / 4.4, 0.0085, h + 0.018)
    for x, top in ((-3, 0.150), (0, 0.185), (3, 0.150)):
        a = x * w / 10.4
        m.box(0.044, top * 0.74, 0.032, clay.shade(1.02), a, y, front + 0.004)
        for s in (-1, 1): pinnacle(a + s * 0.016, front + 0.012, 0.0085, top * 0.84, 3)
        pinnacle(a, front + 0.004, 0.013, top, 4)
    for x in (-0.040, 0.040): m.sheet((x - 0.009, y, front + 0.0012), (x + 0.009, y, front + 0.0012), (x + 0.009, y + 0.034, front + 0.0012), (x - 0.009, y + 0.034, front + 0.0012), DARK, fit=True)
    if m.fine:
        for i in range(10): m.bar((-0.12 + i * 0.027, y + 0.060, front), (-0.12 + i * 0.027, y + 0.061, front + 0.016), 0.0018, TIMBER.shade(1.2), sides=3)
    m.flag(0.150, y, 0.110, 0.13, 0.085)
    m.tree(-0.150, 0.100, 0.13)


@model("America/centre@2")
def meeting_house(m):
    """White church with a steeple on a green"""
    m.box(0.34, 0.006, 0.32, Paint("garden", (1.05, 1.08, 1.0)), foot=FOOT)
    white = Paint("plaster", (1.10, 1.10, 1.08))
    s = Style("stucco_upper", "stucco_upper", "shingles", 0.9, 0.008, plain="plaster", wall_slot=0, roof_slot=0)
    s.roof = Paint("shingles", (0.60, 0.56, 0.52))
    with m.at(0, -0.045, 0.004):
        m.walls(m.ring(0.105, 0.160), 0, 0.074, Paint("stucco_upper", (1.10, 1.10, 1.08)), 0.7, below=0.08)
        m.gable(0.160, 0.105, 0.074, 0.050, s.roof, white, 0.007, turn=math.pi / 2)
        z = 0.080
        m.box(0.044, 0.120, 0.040, white, 0, 0, z, foot=FOOT)
        m.box(0.050, 0.005, 0.046, white, 0, 0.120, z, bottom=True)
        m.walls(m.ring(0.032, 0.032, 0, z), 0.125, 0.157, Paint("stucco_ground", (1.10, 1.10, 1.08)), 1)
        m.box(0.037, 0.004, 0.037, white, 0, 0.157, z, bottom=True)
        spire(m, 0, z, 0.021, 0.161, 0.085, s.roof, 8)
        m.colonnade(-0.044, z + 0.040, 0.044, z + 0.040, 4, 0, 0.056, 0.0042, white, 8)
        m.box(0.105, 0.006, 0.040, white, 0, 0.056, z + 0.024, bottom=True)
        with m.at(0, z + 0.024): m.gable(0.040, 0.105, 0.062, 0.024, s.roof, white, 0.004, turn=math.pi / 2)
        m.sheet((-0.010, 0, z + 0.0206), (0.010, 0, z + 0.0206), (0.010, 0.036, z + 0.0206), (-0.010, 0.036, z + 0.0206), DARK, fit=True)
    m.flag(0.110, 0.006, 0.110, 0.16, 0.09)
    for x, zz in ((-0.130, 0.09), (-0.125, -0.10), (0.135, -0.06), (0.13, 0.03)): m.tree(x, zz, 0.11)
    if m.fine:
        for i in range(12): m.box(0.003, 0.012, 0.003, white, -0.15 + i * 0.027, 0.004, 0.150)
        m.box(0.30, 0.002, 0.002, white, 0, 0.012, 0.150)


@model("America/centre@4")
def capitol(m, stone=Paint("marble", (1.04, 1.03, 1.0))):
    m.box(0.44, 0.010, 0.34, PAVING, foot=FOOT, top=Paint("garden", (1.05, 1.08, 1.0)))
    m.steps(0.40, 0.150, 2, 0.008, 0.008, stone.shade(0.95), 0, -0.050, 0.010)
    y = 0.026
    front = Paint("stucco_upper", (1.06, 1.05, 1.02))
    base = Paint("stucco_ground", (1.06, 1.05, 1.02))
    for x, w, d, f in ((-0.150, 0.092, 0.110, 0), (0.150, 0.092, 0.110, 0), (0, 0.230, 0.080, 0), (0, 0.110, 0.120, 0)):
        o = m.ring(w, d, x, -0.050)
        m.walls(o, y, y + 0.028, base, below=0.05)
        m.walls(o, y + 0.028, y + 0.066, front, 0.62)
        m.box(w + 0.006, 0.006, d + 0.006, stone, x, y + 0.066, -0.050, top=LEAD, bottom=True)
    for x, w, d in ((-0.150, 0.080, 0.062), (0.150, 0.080, 0.062), (0, 0.108, 0.076)):
        m.colonnade(x - w / 2 + 0.006, d - 0.050 + 0.012, x + w / 2 - 0.006, d - 0.050 + 0.012, 6 if x else 8, y + 0.012, 0.050, 0.0038, stone.on("flutes"), 6)
        m.box(w, 0.006, 0.026, stone, x, y + 0.062, d - 0.050 + 0.002, bottom=True)
        with m.at(x, d - 0.050 + 0.002): m.gable(0.026, w, y + 0.068, 0.018, LEAD, stone, 0.003, turn=math.pi / 2)
        m.stairs(w, x, 0.010, y + 0.012, d - 0.050 + 0.052, d - 0.050 + 0.018, stone.shade(0.98), 6)
    z = -0.050
    m.lathe([(0.052, y + 0.072), (0.052, y + 0.084)], 18, stone, 0, 0, z)
    m.lathe([(0.041, y + 0.084), (0.041, y + 0.116)], 18, Paint("stucco_ground", (1.06, 1.05, 1.02)), 0, 0, z, repeat=16)
    if m.fine:
        for i in range(16): m.column(math.sin(i * math.pi / 8) * 0.048, z + math.cos(i * math.pi / 8) * 0.048, y + 0.084, 0.030, 0.0026, stone, 4, capital=False, base=False)
    m.lathe([(0.051, y + 0.114), (0.051, y + 0.119), (0.042, y + 0.120), (0.041, y + 0.130)], 18, stone, 0, 0, z, smooth=False)
    m.lathe([(0.041, y + 0.130), (0.039, y + 0.150), (0.029, y + 0.172), (0.013, y + 0.184), (0.010, y + 0.186)], 18, stone.on("plaster"), 0, 0, z, fit=True, repeat=0.5)
    m.lathe([(0.009, y + 0.184), (0.009, y + 0.200), (0.005, y + 0.206), (0, y + 0.210)], 8, stone, 0, 0, z)
    figure(m, 0, z, y + 0.208, 0.018, BRONZE)
    m.flag(0.130, 0.010, 0.120, 0.15, 0.09)
    for x in (-0.19, -0.13, 0.19, 0.08, -0.08): m.tree(x, 0.120, 0.075)


@model("NorthAmerica/centre")
def council(m):
    m.box(0.40, 0.006, 0.34, Paint("dirt", (1, 1, 0.95)), foot=FOOT)
    bark = Paint("shingles", (0.74, 0.60, 0.46))
    with m.at(0, -0.090, 0.004): longhouse(m, 0.34, 0.088, 0.044, 0.052)
    with m.at(-0.130, 0.060, 0.004, 1.2): longhouse(m, 0.130, 0.056)
    if m.fine:
        # Fire with benches of logs, racks for drying
        m.lathe([(0.018, 0.006), (0.016, 0.014), (0.010, 0.012)], 9, Paint("rubble", (0.6, 0.6, 0.6)), 0.02, 0, 0.065)
        m.lathe([(0.010, 0.010), (0.007, 0.022), (0, 0.040)], 6, Paint("metal", (1.0, 0.55, 0.15)), 0.02, 0, 0.065)
        for i in range(6):
            a = i * math.pi / 3 + 0.3
            m.bar((0.02 + math.cos(a) * 0.045 - math.sin(a) * 0.014, 0.010, 0.065 + math.sin(a) * 0.045 + math.cos(a) * 0.014), (0.02 + math.cos(a) * 0.045 + math.sin(a) * 0.014, 0.010, 0.065 + math.sin(a) * 0.045 - math.cos(a) * 0.014), 0.005, TIMBER.shade(1.4), sides=5)
        for x in (0.10, 0.16): m.bar((x, 0, 0.09), (x, 0.045, 0.09), 0.002, TIMBER, sides=3)
        m.bar((0.095, 0.044, 0.09), (0.165, 0.044, 0.09), 0.002, TIMBER, sides=3)
        for i in range(5): m.sheet((0.105 + i * 0.011, 0.022, 0.0915), (0.112 + i * 0.011, 0.022, 0.0915), (0.112 + i * 0.011, 0.043, 0.0915), (0.105 + i * 0.011, 0.043, 0.0915), Paint("cloth", (0.70, 0.46, 0.32)), fit=True)
    # Carved post
    for i, c in enumerate(((0.72, 0.30, 0.22), (0.84, 0.72, 0.50), (0.26, 0.42, 0.44), (0.72, 0.30, 0.22))): m.lathe([(0.009, 0.005 + i * 0.024), (0.011, 0.016 + i * 0.024), (0.008, 0.028 + i * 0.024), (0, 0.030 + i * 0.024)], 7, Paint("planks", c), 0.150, 0, 0.010)
    m.flag(0.085, 0.006, 0.120, 0.14, 0.085)
    m.tree(-0.175, -0.010, 0.13)


@model("Mesoamerica/centre")
def step_pyramid(m):
    stone = Paint("ashlar", (0.94, 0.90, 0.80))
    m.box(0.42, 0.010, 0.44, Paint("paving", (1.0, 0.96, 0.86)), foot=FOOT)
    w, d, y = 0.300, 0.260, 0.010
    z = -0.060
    step = 0.026
    for i in range(6):
        o, t = m.ring(w, d, 0, z), m.ring(w - 0.012, d - 0.012, 0, z)
        for k in range(4):
            (x0, z0), (x1, z1), (x2, z2), (x3, z3) = o[k], o[(k + 1) % 4], t[(k + 1) % 4], t[k]
            m.sheet((x0, y, z0), (x1, y, z1), (x2, y + step, z2), (x3, y + step, z3), stone.shade(0.90 + 0.02 * i))
        if m.fine: m.box(w - 0.006, 0.005, d - 0.006, Paint("plaster", (0.86, 0.42, 0.30)) if i % 2 else stone.shade(1.08), 0, y + step - 0.005, z)
        m.cover(t, y + step, stone.on("paving").shade(1.05))
        y += step
        w, d = w - 0.036, d - 0.034
    m.stairs(0.084, 0, 0.010, y, 0.150, z + d / 2 + 0.016, stone.shade(1.06), 18)
    for s in (-1, 0, 1):
        x = s * 0.048
        a, b = (z + d / 2 + 0.014, y + 0.002), (0.156, 0.010)
        q = [(x - 0.005, b[1] + 0.012, b[0]), (x + 0.005, b[1] + 0.012, b[0]), (x + 0.005, a[1] + 0.010, a[0]), (x - 0.005, a[1] + 0.010, a[0])]
        m.face(q, [(0, 0), (.02, 0), (.02, .8), (0, .8)], stone.shade(1.1))
        for t in (1, -1): m.face([(x + t * 0.005, 0.010, b[0]), (x + t * 0.005, 0.010 if t > 0 else b[1] + 0.012, a[0] if t > 0 else b[0]), (x + t * 0.005, a[1] + 0.010, a[0]), (x + t * 0.005, b[1] + 0.012 if t > 0 else 0.010, b[0] if t > 0 else a[0])][::1], [(0, 0), (.1, 0), (.1, 1), (0, 1)], stone)
    # Two shrines, red and blue
    for s, colour in ((-1, (0.90, 0.32, 0.24)), (1, (0.32, 0.54, 0.76))):
        x = s * 0.028
        m.box(0.044, 0.030, 0.040, Paint("plaster", colour), x, y, z - 0.010)
        m.box(0.048, 0.022, 0.040, stone.shade(1.12), x, y + 0.030, z - 0.012)
        if m.fine:
            for i in range(4): m.box(0.006, 0.007, 0.004, Paint("plaster", colour), x - 0.017 + i * 0.0113, y + 0.052, z + 0.006)
        m.sheet((x - 0.009, y, z + 0.0106), (x + 0.009, y, z + 0.0106), (x + 0.009, y + 0.022, z + 0.0106), (x - 0.009, y + 0.022, z + 0.0106), DARK, fit=True)
        m.lathe([(0.006, y), (0.008, y + 0.010), (0.006, y + 0.010)], 6, stone, s * 0.060, 0, z + d / 2 + 0.004)
    # Platforms and skull rack on the square
    for s in (-1, 1):
        m.steps(0.070, 0.056, 2, 0.012, 0.007, stone, s * 0.150, 0.150, 0.010)
        m.box(0.034, 0.022, 0.026, Paint("plaster", (0.98, 0.92, 0.82)), s * 0.150, 0.034, 0.148)
        m.gable(0.036, 0.028, 0.056, 0.020, THATCH, WHITE, 0.006, s * 0.150, 0.148)
    m.flag(0.075, 0.010, 0.185, 0.13, 0.085)


@model("Andes/centre")
def sun_temple(m):
    stone = Paint("ashlar", (0.86, 0.80, 0.70))
    fitted = Paint("rubble", (0.90, 0.84, 0.74))
    # Terraces, front to back
    levels = ((0.40, 0.38, 0.022), (0.36, 0.30, 0.044), (0.30, 0.215, 0.066))
    low = 0.0
    for i, (w, d, top) in enumerate(levels):
        z = -(0.38 - d) / 2
        m.box(w, top - low, d, fitted.shade(0.95 + 0.03 * i), 0, low, z, foot=FOOT if i == 0 else 0, top=Paint("garden", (1.05, 1.05, 0.95)) if i < 2 else Paint("paving", (0.95, 0.90, 0.80)))
        m.stairs(0.040, 0, low, top, z + d / 2 + 0.022, z + d / 2, stone.shade(1.05), 4)
        low = top
    def building(x, z, w, d, h, turn=0.0, gold=False):
        with m.at(x, z, low, turn):
            m.box(w, h, d, stone)
            if gold: m.box(w + 0.003, 0.007, d + 0.003, GOLD, y=h - 0.012)
            m.gable(w, d, h, d * 0.62, THATCH, stone, 0.012, thick=0.007, end=0.006)
            n = max(1, int(w / 0.036))
            for i in range(n):   # tapering doors and niches
                a = (i + 0.5) / n * w - w / 2
                m.face([(a - 0.008, 0, d / 2 + 0.0008), (a + 0.008, 0, d / 2 + 0.0008), (a + 0.006, 0.028, d / 2 + 0.0008), (a - 0.006, 0.028, d / 2 + 0.0008)], [(0, 0), (.02, 0), (.02, .5), (0, .5)], DARK)
    building(0, -0.115, 0.170, 0.062, 0.050, gold=True)
    building(-0.108, -0.050, 0.095, 0.046, 0.038, math.pi / 2)
    building(0.108, -0.050, 0.095, 0.046, 0.038, -math.pi / 2)
    # Round wall of the inner shrine, golden disc
    m.lathe([(0.034, low), (0.031, low + 0.044)], 14, stone.shade(1.05), 0, 0, -0.040)
    m.lathe([(0.031, low + 0.044), (0.026, low + 0.044), (0.026, low + 0.030)], 14, stone.shade(1.1), 0, 0, -0.040, smooth=False)
    m.lathe([(0.017, low + 0.030), (0.017, low + 0.050), (0, low + 0.058)], 12, GOLD, 0, 0, -0.040)
    if m.fine:
        for s in (-1, 1):
            for i in range(4): m.crown(s * (0.06 + i * 0.032), 0.022, 0.150, 0.010, 0.016)
            for i in range(3): m.crown(s * (0.06 + i * 0.036), 0.044, 0.092, 0.010, 0.016, Paint("foliage", (0.9, 0.8, 0.4)))
    m.flag(0.055, 0.022, 0.150, 0.13, 0.085)


@model("Mediterranean/centre@3")
def basilica_church(m):
    """Domed church of the Renaissance with a colonnaded square"""
    white = Paint("stucco_upper", (1.02, 0.97, 0.88))
    stone = Paint("marble", (1.02, 0.97, 0.88))
    m.box(0.42, 0.010, 0.44, PAVING, foot=FOOT)
    y, z = 0.010, -0.090
    for w, d in ((0.100, 0.230), (0.200, 0.086)):
        o = m.ring(w, d, 0, z)
        m.walls(o, y, y + 0.044, white.on("stucco_ground"), below=0.06)
        m.walls(o, y + 0.044, y + 0.086, white, 0.85)
        m.box(w + 0.006, 0.005, d + 0.006, stone, 0, y + 0.086, z, bottom=True)
        m.gable(max(w, d), min(w, d), y + 0.091, 0.024, TERRACOTTA, stone, 0.003, 0, z, math.pi / 2 if d > w else 0)
    for s in (-1, 1): m.dome(0.022, 0.020, y + 0.100, LEAD, 10, s * 0.068, z, 3, 0.012)
    m.lathe([(0.052, y + 0.090), (0.052, y + 0.132)], 18, white.on("stucco_ground"), 0, 0, z, repeat=16)
    m.lathe([(0.056, y + 0.132), (0.056, y + 0.137), (0.050, y + 0.138)], 18, stone, 0, 0, z, smooth=False)
    m.lathe([(0.050, y + 0.138), (0.047, y + 0.162), (0.034, y + 0.188), (0.014, y + 0.203), (0.010, y + 0.204)], 18, TERRACOTTA, 0, 0, z, fit=True, repeat=0.8)
    m.lathe([(0.009, y + 0.202), (0.009, y + 0.220), (0.011, y + 0.221), (0, y + 0.236)], 8, stone, 0, 0, z)
    m.lathe([(0.003, y + 0.234), (0.004, y + 0.240), (0, y + 0.250)], 5, GOLD, 0, 0, z)
    front = z + 0.115
    m.box(0.130, 0.094, 0.018, stone, 0, y, front + 0.006)
    m.colonnade(-0.054, front + 0.020, 0.054, front + 0.020, 6, y, 0.070, 0.005, FLUTED, 8)
    m.box(0.124, 0.010, 0.016, stone, 0, y + 0.070, front + 0.016, bottom=True)
    with m.at(0, front + 0.016): m.gable(0.016, 0.064, y + 0.080, 0.018, TERRACOTTA, stone, 0.003, turn=math.pi / 2)
    m.stairs(0.130, 0, 0.002, y + 0.004, front + 0.046, front + 0.026, stone, 3)
    # Curved colonnades around the square
    for s in (-1, 1):
        points = [(s * 0.085, 0.060), (s * 0.150, 0.085), (s * 0.182, 0.125), (s * 0.165, 0.172), (s * 0.120, 0.198)]
        for (x0, z0), (x1, z1) in zip(points, points[1:]):
            le = math.hypot(x1 - x0, z1 - z0)
            m.colonnade(x0, z0, x1, z1, 4, y, 0.034, 0.0036, stone, 5, capital=False)
            with m.at((x0 + x1) / 2, (z0 + z1) / 2, y + 0.034, math.atan2(-(z1 - z0), x1 - x0)): m.box(le + 0.006, 0.007, 0.018, stone.shade(1.03), top=TERRACOTTA, bottom=True)
    m.bar((0, y, 0.130), (0, y + 0.070, 0.130), 0.0050, Paint("marble", (0.98, 0.80, 0.70)), 0.0034, 4)
    m.flag(0.100, y, 0.140, 0.14, 0.085)


# --- small temples, monuments ---

@model("NorthEurope/temple", "America/temple", stone=GREY, cap=SLATE)
@model("EastEurope/temple", stone=WHITE, cap=COPPER)
@model("Mediterranean/temple@3", "Mesoamerica/temple@4", "Andes/temple@4", stone=Paint("plaster", (1.02, 0.92, 0.76)), cap=TERRACOTTA)
def church(m, stone, cap):
    walls = Paint("gothic", stone.color) if stone is GREY else Paint("stucco_ground", stone.color)
    m.walls(m.ring(0.062, 0.125, 0, -0.010), 0, 0.054, walls, 0.75, below=0.07)
    m.gable(0.125, 0.062, 0.054, 0.046 if cap is not TERRACOTTA else 0.022, cap, stone, 0.005, 0, -0.010, math.pi / 2)
    m.lathe([(0.028, FOOT), (0.028, 0.044)], 10, stone, 0, 0, -0.072)
    m.lathe([(0.030, 0.044), (0, 0.066)], 10, cap, 0, 0, -0.072, fit=True)
    z = 0.066
    m.box(0.038, 0.092, 0.038, stone, 0, 0, z, foot=FOOT)
    m.walls(m.ring(0.036, 0.036, 0, z), 0.092, 0.118, Paint("stucco_ground", stone.color), 0.7)
    if stone is WHITE:
        m.lathe([(0.024, 0.118), (0.012, 0.130)], 8, cap, 0, 0, z)
        onion(m, 0, z, 0.128, 0.011, GOLD, h=0.010)
    else: spire(m, 0, z, 0.030, 0.118, 0.080 if cap is not TERRACOTTA else 0.034, cap, 4)
    m.sheet((-0.008, 0, z + 0.0196), (0.008, 0, z + 0.0196), (0.008, 0.028, z + 0.0196), (-0.008, 0.028, z + 0.0196), DARK, fit=True)


@model("NearEast/temple")
def small_mosque(m):
    m.walls(m.ring(0.090, 0.090, 0, -0.010), 0, 0.050, Paint("stucco_ground", SAND.color), below=0.07)
    m.terrace(0.090, 0.090, 0.050, Paint("flat", (1, 0.95, 0.85)), SAND, 0.007, 0, -0.010)
    m.lathe([(0.030, 0.050), (0.030, 0.064)], 12, SAND, 0, 0, -0.010)
    m.dome(0.032, 0.034, 0.064, TURQUOISE, 14, 0, -0.010, 5, 0.012)
    minaret(m, 0.056, 0.030, 0.150, 0.009)


@model("Egypt/temple")
def kiosk(m):
    m.box(0.090, 0.012, 0.120, SAND, foot=FOOT)
    m.box(0.074, 0.050, 0.055, SAND.shade(0.95), 0, 0.012, -0.028)
    for s in (-1, 1): m.colonnade(s * 0.034, 0.052, s * 0.034, 0.006, 3, 0.012, 0.048, 0.006, Paint("flutes", (1.0, 0.86, 0.66)), 7)
    m.box(0.084, 0.008, 0.112, SAND.shade(1.06), 0, 0.062, 0, bottom=True)


@model("SouthAsia/temple")
def small_shikhara(m):
    stone = Paint("ashlar", (0.98, 0.76, 0.54))
    m.box(0.095, 0.014, 0.130, stone.shade(0.95), foot=FOOT)
    shikhara(m, 0, -0.026, 0.032, 0.125, 0.014, stone)
    m.box(0.050, 0.030, 0.044, stone, 0, 0.014, 0.030)
    m.hip(0.050, 0.044, 0.044, 0.020, stone, 0.003, 0, 0.030)


@model("Mesoamerica/temple")
def small_pyramid(m):
    stone = Paint("ashlar", (0.94, 0.90, 0.80))
    y = m.steps(0.120, 0.120, 4, 0.016, 0.013, stone, 0, -0.008)
    m.stairs(0.030, 0, 0, y, 0.066, 0.008, stone.shade(1.08), 10)
    m.box(0.040, 0.024, 0.030, Paint("plaster", (0.88, 0.36, 0.27)), 0, y, -0.010)
    m.box(0.040, 0.016, 0.020, stone.shade(1.1), 0, y + 0.024, -0.014)


@model("Andes/temple")
def usnu(m):
    stone = Paint("ashlar", (0.86, 0.80, 0.70))
    y = m.steps(0.110, 0.100, 3, 0.015, 0.012, stone)
    m.box(0.056, 0.034, 0.040, stone.shade(1.05), 0, y, -0.004)
    m.gable(0.056, 0.040, y + 0.034, 0.028, THATCH, stone, 0.008, 0, -0.004, thick=0.006)


@model("Oceania/temple")
def heiau(m):
    m.box(0.110, 0.016, 0.100, Paint("rubble", (0.62, 0.60, 0.58)), foot=FOOT)
    with m.at(0, -0.010, 0.012): fale(m, 0.070, 0.048, 0.030, 0.070)


MODELS["Steppe/temple"] = lambda m: ger(m, 0.058, 0.038, trim=GOLD)
MODELS["NorthAmerica/temple"] = lambda m: longhouse(m, 0.110, 0.066, 0.036, 0.042)
MODELS["SubSaharan/temple"] = lambda m: compound(m, [(0, 0, 1.35)], 0.075)


@model("EastAsia/monument")
def paifang(m):
    """Gate of honour"""
    for x, h in ((-0.046, 0.050), (-0.018, 0.064), (0.018, 0.064), (0.046, 0.050)): m.box(0.007, h, 0.007, VERMILION, x, 0, 0, foot=FOOT)
    for x, w, y in ((0, 0.044, 0.062), (-0.034, 0.034, 0.048), (0.034, 0.034, 0.048)):
        m.box(w, 0.010, 0.006, BLUE.on("plaster"), x, y - 0.012, 0, bottom=True)
        m.hip(w, 0.008, y, 0.010, GREYTILE, 0.007, x, 0)


@model("Egypt/monument")
def obelisk(m):
    m.box(0.036, 0.014, 0.036, SAND, foot=FOOT)
    m.bar((0, 0.014, 0), (0, 0.130, 0), 0.0105, Paint("marble", (1.0, 0.76, 0.62)), 0.0070, 4)
    m.lathe([(0.0070, 0.130), (0, 0.142)], 4, GOLD)


@model("NearEast/monument", "SouthAsia/monument", "SubSaharan/monument", "Andes/monument", "Mesoamerica/monument", "NorthAmerica/monument", "Oceania/monument", "Steppe/monument")
def stele(m):
    m.steps(0.060, 0.050, 2, 0.008, 0.008, SAND)
    m.box(0.026, 0.060, 0.010, Paint("ashlar", (0.62, 0.58, 0.54)), y=0.016)
    m.lathe([(0.013, 0), (0, 0.010)], 8, Paint("ashlar", (0.62, 0.58, 0.54)), 0, 0.076, 0)


@model("NorthEurope/monument", "EastEurope/monument", "America/monument")
def statue(m):
    m.steps(0.052, 0.052, 2, 0.007, 0.007, GREY)
    m.box(0.024, 0.034, 0.024, GREY.shade(1.05), y=0.014)
    figure(m, 0, 0, 0.048, 0.046, Paint("metal", (0.42, 0.56, 0.48)))


# --- markets, libraries, stores in the culture's own style ---

def market(m, s):
    w, d = 0.150, 0.066
    with m.at(0, -0.045):
        roof(m, s, w, d, block(m, s, w, d, 2 if s.kind != "flat" else 1))
    for i in range(7): roman.stall(m, -0.095 + (i % 4) * 0.060 + 0.02 * (i // 4), 0.026 + (i // 4) * 0.040, 0.2 * (i % 3 - 1), i)


def library(m, s):
    w, d = 0.130, 0.080
    h = block(m, s, w, d, 2)
    roof(m, s, w, d, h)
    if s.kind == "flat": m.dome(0.022, 0.020, h + 0.002, TURQUOISE, 10, 0, 0, 3)
    else:   # lantern on the ridge
        top = h + d / 2 * s.pitch
        m.box(0.022, 0.022, 0.022, s.plain, 0, top - 0.008, 0)
        m.hip(0.022, 0.022, top + 0.014, 0.014, s.roof, 0.006)
    m.colonnade(-0.044, d / 2 + 0.018, 0.044, d / 2 + 0.018, 5, 0, 0.040, 0.0040, s.trim.sized(0.6), 5, capital=False)
    m.slope((-0.052, 0.040, d / 2 + 0.026), (0.052, 0.040, d / 2 + 0.026), (0.052, 0.050, d / 2), (-0.052, 0.050, d / 2), s.roof if s.kind != "flat" else s.trim, 0.004)


def granary(m, s):
    if s.kind == "flat":   # domed silos
        for x, z in ((-0.036, -0.018), (0.012, -0.018), (0.056, -0.016), (-0.014, 0.034), (0.034, 0.034)):
            m.lathe([(0.021, FOOT), (0.021, 0.030), (0.017, 0.046), (0.007, 0.056), (0, 0.058)], 10, Paint("mudbrick", (1, 1, 1), WALL), x, 0, z)
            if m.fine: m.sheet((x - 0.005, 0.030, z + 0.0214), (x + 0.005, 0.030, z + 0.0214), (x + 0.005, 0.040, z + 0.0200), (x - 0.005, 0.040, z + 0.0200), DARK, fit=True)
        return
    barn = Paint("planks", (0.78, 0.62, 0.46))
    for x in (-0.040, 0.040):   # raised on posts against mice
        for a in (-1, 1):
            for b in (-1, 1): m.lathe([(0.005, FOOT), (0.004, 0.012), (0.008, 0.014)], 5, GREY, x + a * 0.022, 0, b * 0.034)
        m.box(0.058, 0.040, 0.085, barn, x, 0.014, 0, bottom=True)
        m.gable(0.085, 0.058, 0.054, 0.029 * min(1.1, s.pitch + 0.2), s.roof, barn, 0.009, x, 0, math.pi / 2)
        m.sheet((x - 0.009, 0.014, 0.0432), (x + 0.009, 0.014, 0.0432), (x + 0.009, 0.040, 0.0432), (x - 0.009, 0.040, 0.0432), DARK, fit=True)


ROUND = {"SubSaharan": SAHEL, "Steppe": STYLES["EastEurope"], "NorthAmerica": STYLES["EastEurope"], "Oceania": Style("wattle", "wattle", "thatch", 1.2, 0.012, "hip", plain="wattle", tree="palm")}
for _culture in list(STYLES) + list(ROUND):
    _s = STYLES.get(_culture) or ROUND[_culture]
    MODELS[_culture + "/market"] = functools.partial(market, s=_s)
    MODELS[_culture + "/library"] = functools.partial(library, s=_s)
    MODELS[_culture + "/granary"] = functools.partial(granary, s=_s)


# --- walls ---

def round_tower(m, stone, cap, h=0.135, r=0.034, pitch=0.060, trim=None):
    m.lathe([(r * 1.15, FOOT * 1.6), (r * 1.02, 0.016), (r, h - 0.022)], 14, stone.sized(1.4))
    m.lathe([(r, h - 0.026), (r * 1.16, h - 0.016), (r * 1.16, h)], 14, stone.sized(1.4))
    if cap: m.lathe([(r * 1.30, h - 0.003), (r * 0.60, h + pitch * 0.55), (0, h + pitch)], 14, cap, fit=True)
    else:
        m.disc(r * 1.10, h - 0.004, Paint("paving", (0.85, 0.8, 0.7)))
        if m.fine:
            for i in range(8):
                with m.at(0, 0, h, i * math.pi / 4): m.box(0.013, 0.012, 0.006, stone, 0, 0, r * 1.09)
    if m.fine:
        for a in (-0.9, 0, 0.9):
            with m.at(0, 0, 0, a): m.sheet((-0.0025, h * 0.45, r * 1.012), (0.0025, h * 0.45, r * 1.012), (0.0025, h * 0.45 + 0.018, r * 1.012), (-0.0025, h * 0.45 + 0.018, r * 1.012), DARK, fit=True)


def gatehouse(m, stone, tower, top=None, passage=None):
    """Arch between two towers"""
    t = 0.040
    m.arch(0.066, 0.105, t, 0.034, 0.060, passage or stone, foot=FOOT)
    if top: top(m)
    else: roman.merlons(m, 0.066, t, 0.105, stone, 4)
    for s in (-1, 1):
        with m.at(s * 0.060, 0.010): tower(m)
        m.flag(s * 0.060, 0.150, 0.012, 0.055, 0.042)


def battlements(culture, stone, tower, gate, height=0.088):
    MODELS[culture + "/wall"] = functools.partial(roman.curtain_wall, stone=stone, h=height)
    MODELS[culture + "/tower"] = tower
    MODELS[culture + "/gate"] = gate


def square_tower(stone, cap=None, h=0.135, w=0.060, pitch=0.030):
    def make(m):
        m.box(w + 0.006, 0.022, w + 0.006, stone.shade(0.95).sized(1.4), foot=FOOT * 1.6)
        m.box(w, h, w, stone.sized(1.4), foot=FOOT)
        m.box(w + 0.007, 0.012, w + 0.007, stone.shade(1.05), y=h - 0.012, bottom=True)
        if cap == "swept":
            m.walls(m.ring(w * 0.82, w * 0.70), h, h + 0.034, Paint("asian_upper", (0.98, 0.72, 0.62)), 0.9)
            swept(m, None, w * 0.86, w * 0.74, h + 0.034, 0.030, 0.015, roof_paint=GREYTILE, ends=VERMILION)
        elif cap: m.lathe([(w * 0.78, h), (w * 0.30, h + pitch * 0.62), (0, h + pitch)], 4, cap, turn=math.pi / 4, fit=True, smooth=False)
        else: roman.merlons(m, w + 0.007, w + 0.007, h, stone, 4, 4)
        if m.fine:
            for k in range(4):
                with m.at(0, 0, 0, k * math.pi / 2): m.sheet((-0.003, h * 0.55, w / 2 + 0.0008), (0.003, h * 0.55, w / 2 + 0.0008), (0.003, h * 0.55 + 0.018, w / 2 + 0.0008), (-0.003, h * 0.55 + 0.018, w / 2 + 0.0008), DARK, fit=True)
    return make


battlements("NorthEurope", FIELD, lambda m: round_tower(m, FIELD, SLATE), lambda m: gatehouse(m, FIELD, lambda q: round_tower(q, FIELD, SLATE, 0.150, 0.030)))
battlements("America", FIELD, lambda m: round_tower(m, FIELD, None, 0.105, 0.036), lambda m: gatehouse(m, FIELD, lambda q: round_tower(q, FIELD, None, 0.125, 0.030)), 0.074)
_red = Paint("brick", (0.92, 0.54, 0.44))
battlements("EastEurope", _red, square_tower(_red, COPPER, 0.130, 0.056, 0.095), lambda m: gatehouse(m, _red, square_tower(_red, COPPER, 0.140, 0.048, 0.100)))
_sandy = Paint("mudbrick", (1.0, 0.82, 0.60))
battlements("NearEast", _sandy, square_tower(_sandy), lambda m: gatehouse(m, _sandy, square_tower(BLUE.on("glazed"), None, 0.140, 0.046), passage=BLUE.on("glazed")))
battlements("Egypt", Paint("mudbrick", (0.98, 0.86, 0.68)), square_tower(Paint("mudbrick", (0.98, 0.86, 0.68)), None, 0.125, 0.062), lambda m: gatehouse(m, SAND, square_tower(SAND, None, 0.140, 0.050)))
_greybrick = Paint("brick", (0.72, 0.74, 0.76))
battlements("EastAsia", _greybrick, square_tower(_greybrick, "swept", 0.095, 0.070), lambda m: east_gate(m), 0.082)
_redstone = Paint("ashlar", (0.98, 0.62, 0.48))
battlements("SouthAsia", _redstone, lambda m: chhatri_tower(m, _redstone), lambda m: gatehouse(m, _redstone, lambda q: chhatri_tower(q, _redstone, 0.145, 0.028)))
_clay = Paint("plaster", (0.96, 0.72, 0.48))
battlements("SubSaharan", _clay, lambda m: clay_tower(m, _clay), lambda m: gatehouse(m, _clay, lambda q: clay_tower(q, _clay, 0.145)), 0.076)
_lime = Paint("ashlar", (0.96, 0.92, 0.82))
battlements("Mesoamerica", _lime, square_tower(_lime, None, 0.105, 0.064), lambda m: gatehouse(m, _lime, square_tower(_lime, None, 0.120, 0.050)), 0.070)
_mega = Paint("rubble", (0.86, 0.80, 0.72), scale=1.8)
battlements("Andes", _mega, square_tower(_mega, None, 0.100, 0.066), lambda m: gatehouse(m, _mega, square_tower(_mega, None, 0.115, 0.050)), 0.076)


def chhatri_tower(m, stone, h=0.130, r=0.032):
    round_tower(m, stone, None, h, r)
    if m.fine:
        for i in range(6): m.bar((math.sin(i * 1.047) * r * 0.62, h, math.cos(i * 1.047) * r * 0.62), (math.sin(i * 1.047) * r * 0.62, h + 0.024, math.cos(i * 1.047) * r * 0.62), 0.0024, MARBLE, sides=4)
    m.lathe([(r * 0.92, h + 0.023), (r * 0.92, h + 0.026), (r * 0.68, h + 0.027)], 10, MARBLE, smooth=False)
    m.dome(r * 0.68, r * 0.62, h + 0.027, MARBLE.on("plaster"), 10, rings=4, tip=0.010)


def clay_tower(m, clay, h=0.120, r=0.030):
    m.lathe([(r * 1.35, FOOT * 1.6), (r * 1.2, 0.02), (r * 0.86, h * 0.72), (r * 0.60, h * 0.94), (0, h)], 10, clay)
    if m.fine:
        for k in range(3):
            for t in range(6):
                a, rr, y = t * math.pi / 3, r * (1.08 - 0.14 * k), h * (0.32 + 0.18 * k)
                m.bar((math.sin(a) * rr * 0.8, y, math.cos(a) * rr * 0.8), (math.sin(a) * (rr + 0.012), y, math.cos(a) * (rr + 0.012)), 0.0018, TIMBER.shade(1.2), sides=3)


def east_gate(m):
    m.arch(0.150, 0.078, 0.062, 0.036, 0.056, _greybrick, foot=FOOT)
    roman.merlons(m, 0.150, 0.062, 0.078, _greybrick, 9, 3, 0.009)
    hall(m, 0.112, 0.044, 0.034, 0.034, GREYTILE, y=0.078, bays=5, double=True, over=0.016)
    for s in (-1, 1): m.flag(s * 0.068, 0.078, 0.024, 0.075, 0.045)


def palisade(m, length=0.2, h=0.080):
    log = Paint("planks", (0.74, 0.55, 0.38))
    n = 18 if m.fine else 1
    if m.far:
        for s in (1, -1): m.sheet((-length / 2 * s, FOOT, 0.006 * s), (length / 2 * s, FOOT, 0.006 * s), (length / 2 * s, h, 0.006 * s), (-length / 2 * s, h, 0.006 * s), log)
        return
    w = length / n
    for i in range(n):
        x, top = (i + 0.5) * w - length / 2, h + 0.008 * math.sin(i * 2.4)
        p = log.shade(0.88 + 0.12 * math.sin(i * 5.1))
        m.lathe([(w * 0.56, FOOT), (w * 0.52, top - 0.010), (0, top)], 5, p, x, 0, 0, turn=i)
    m.box(length, 0.004, 0.004, TIMBER, 0, h * 0.55, -0.008)


def watchtower(m):
    log = Paint("planks", (0.74, 0.55, 0.38))
    for a in (-1, 1):
        for b in (-1, 1): m.bar((a * 0.024, FOOT, b * 0.024), (a * 0.018, 0.100, b * 0.018), 0.0044, log, 0.0036, 5)
    if m.fine:
        for k in range(4):
            with m.at(0, 0, 0, k * math.pi / 2): m.bar((-0.022, 0.015, 0.022), (0.019, 0.088, 0.019), 0.002, log.shade(0.8), sides=3)
    m.box(0.054, 0.005, 0.054, log, y=0.088, bottom=True)
    m.walls(m.ring(0.052, 0.052), 0.093, 0.107, log)
    m.walls(m.ring(-0.048, 0.048), 0.093, 0.107, log.shade(0.8))
    for a in (-1, 1):
        for b in (-1, 1): m.bar((a * 0.022, 0.107, b * 0.022), (a * 0.022, 0.126, b * 0.022), 0.002, log, sides=3)
    m.hip(0.052, 0.052, 0.126, 0.030, THATCH, 0.010)


def timber_gate(m):
    log = Paint("planks", (0.74, 0.55, 0.38))
    for s in (-1, 1):
        with m.at(s * 0.052, 0.0): watchtower(m)
    m.box(0.060, 0.012, 0.010, log.shade(1.1), 0, 0.066, 0, bottom=True)
    for s in (-1, 1): m.sheet((s * 0.028 if s < 0 else 0.006, 0, 0.004 if s < 0 else 0.0), (-0.006 if s < 0 else 0.028, 0, 0.0 if s < 0 else 0.004), (-0.006 if s < 0 else 0.028, 0.060, 0.0), (s * 0.028 if s < 0 else 0.006, 0.060, 0.0), log.shade(0.85))
    m.flag(0.052, 0.150, 0, 0.055, 0.045)


for _culture in ("Oceania", "Steppe", "NorthAmerica"):
    MODELS[_culture + "/wall"], MODELS[_culture + "/tower"], MODELS[_culture + "/gate"] = palisade, watchtower, timber_gate
# Before stone walls
for _culture in ("NorthEurope", "EastEurope", "America"): MODELS[_culture + "/wall@0"], MODELS[_culture + "/tower@0"], MODELS[_culture + "/gate@0"] = palisade, watchtower, timber_gate
