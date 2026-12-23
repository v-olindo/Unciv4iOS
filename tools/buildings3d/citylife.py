"""What moves in and around a city, and what comes and goes: people, carts, boats, banners, scaffolding, cranes, rubble, barricades. Placed by CityLife.kt and CityBuilder.kt.
Names with "part-" move, so no side of them is baked dark."""
import math
from mesh import Paint, FOOT, WALL, ROOF, NATION1, NATION2
from houses import DARK, TIMBER
from roman import GOLD

MODELS = {}
WOOD = Paint("planks", (0.78, 0.62, 0.42))
ROPE = Paint("cloth", (0.70, 0.60, 0.44))
IRON = Paint("steel", (0.52, 0.54, 0.58))
STONE = Paint("rubble", (0.98, 0.92, 0.84))
SOOT = Paint("planks", (0.20, 0.17, 0.15))
SKIN = Paint("plaster", (0.84, 0.62, 0.46))
HIDE = Paint("felt", (0.52, 0.36, 0.24))


def life(name):
    def register(make):
        MODELS["life/" + name] = make
        return make
    return register


# --- banners ---

@life("pole")
def pole(m):
    m.bar((0, FOOT, 0), (0, 0.200, 0), 0.0030, Paint("planks", (0.60, 0.46, 0.32)), 0.0020, 4)
    m.lathe([(0, 0.198), (0.005, 0.203), (0, 0.211)], 5, GOLD)


def cloth(m, length, height, end):
    """Hangs from the pole at x = 0, with the second colour next to it. Its corners are moved by CityLife.kt."""
    parts = 3 if m.far else 6
    for s in (1, -1):
        for i in range(parts):
            a, b = i / parts, (i + 1) / parts
            half = lambda t: height / 2 * (1 - (1 - end) * t)
            q = [(length * a, -half(a), 0), (length * b, -half(b), 0), (length * b, half(b), 0), (length * a, half(a), 0)]
            if s < 0: q = [q[1], q[0], q[3], q[2]]
            m.face(q, [(a * .1, 0), (b * .1, 0), (b * .1, 1), (a * .1, 1)], Paint("cloth", (1, 1, 1), NATION2 if i < parts / 3 else NATION1))


@life("part-banner")
def banner(m): cloth(m, 0.115, 0.062, 0.86)


@life("part-pennant")
def pennant(m): cloth(m, 0.100, 0.040, 0.10)


# --- building sites ---

@life("scaffold")
def scaffold(m):
    """One bay, 0.12 wide and 0.09 high, repeated along a wall and upwards. The wall is behind it."""
    m.bar((-0.060, -0.002, 0.026), (-0.060, 0.092, 0.026), 0.0026, WOOD, sides=3)
    m.box(0.124, 0.0030, 0.026, WOOD.shade(1.12), 0, 0.086, 0.014, bottom=True)
    if m.far: return
    m.bar((-0.060, 0.045, 0.027), (0.060, 0.045, 0.027), 0.0018, WOOD, sides=3)
    m.bar((-0.060, 0.004, 0.028), (0.060, 0.084, 0.028), 0.0018, WOOD.shade(0.9), sides=3)


@life("stack")
def stack(m):
    """Stone and timber waiting to be used"""
    for i, (x, y) in enumerate(((-0.018, 0), (0.004, 0), (-0.007, 0.011))): m.box(0.020, 0.011, 0.016, Paint("ashlar", (1.0, 0.94, 0.82)).shade(0.94 + 0.05 * i), x, y, 0.010, foot=FOOT if y == 0 else None)
    for i in range(3): m.bar((-0.028, 0.004, -0.012 - i * 0.008), (0.036, 0.004, -0.012 - i * 0.008), 0.0040, WOOD.shade(0.9 + 0.07 * i), sides=4)
    m.bar((-0.026, 0.011, -0.020), (0.034, 0.011, -0.020), 0.0040, WOOD, sides=4)


@life("mast@0")
def mast(m):
    """Crane with a treadwheel. The jib turns on top."""
    for x, z in ((-0.020, -0.014), (0.020, -0.014), (0, 0.022)): m.bar((x, FOOT, z), (0, 0.150, 0), 0.0050, TIMBER.shade(1.3), 0.0040, 4)
    m.bar((0, 0.02, 0), (0, 0.300, 0), 0.0074, WOOD, 0.0060, 5)
    for s in (-1, 1):
        n = 6 if m.far else 10
        for i in range(n):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            m.bar((s * 0.009, 0.045 + math.sin(a) * 0.034, 0.030 + math.cos(a) * 0.034), (s * 0.009, 0.045 + math.sin(b) * 0.034, 0.030 + math.cos(b) * 0.034), 0.0024, WOOD, sides=3)
    if m.fine:
        for i in range(4): m.bar((0, 0.045 - math.sin(i * math.pi / 4) * 0.033, 0.030 - math.cos(i * math.pi / 4) * 0.033), (0, 0.045 + math.sin(i * math.pi / 4) * 0.033, 0.030 + math.cos(i * math.pi / 4) * 0.033), 0.0018, WOOD.shade(0.8), sides=3)


@life("part-jib@0")
def jib(m):
    """Along +x from the mast, with its load"""
    m.bar((-0.050, -0.018, 0), (0.150, 0.050, 0), 0.0066, WOOD, 0.0048, 4)
    m.bar((-0.050, -0.018, 0), (0, 0.030, 0), 0.0016, ROPE, sides=3)
    m.bar((0, 0.030, 0), (0.150, 0.050, 0), 0.0018, ROPE, sides=3)
    m.bar((0.148, 0.050, 0), (0.148, -0.060, 0), 0.0018, ROPE, sides=3)
    m.box(0.030, 0.021, 0.022, Paint("ashlar", (1.0, 0.94, 0.82)), 0.148, -0.080, 0, bottom=True)


@life("mast@5")
def tower_mast(m):
    m.box(0.044, 0.010, 0.044, Paint("concrete", (0.86, 0.86, 0.84)), foot=FOOT)
    yellow = Paint("steel", (1.10, 0.78, 0.22))
    for x in (-1, 1):
        for z in (-1, 1): m.bar((x * 0.008, 0, z * 0.008), (x * 0.008, 0.420, z * 0.008), 0.0028, yellow, sides=3)
    for i in range(4 if m.far else 10):
        h = 0.420 / (4 if m.far else 10)
        s = 1 if i % 2 else -1
        for z in (-1, 1): m.bar((-s * 0.008, i * h, z * 0.008), (s * 0.008, (i + 1) * h, z * 0.008), 0.0012, yellow, sides=3)
        if m.fine:
            for x in (-1, 1): m.bar((x * 0.008, i * h, -s * 0.008), (x * 0.008, (i + 1) * h, s * 0.008), 0.0012, yellow, sides=3)


@life("part-jib@5")
def tower_jib(m):
    yellow = Paint("steel", (1.10, 0.78, 0.22))
    m.box(0.016, 0.018, 0.014, Paint("plaster", (0.92, 0.92, 0.92)), 0.004, -0.002, 0.012, bottom=True)
    m.bar((0, 0, 0), (0, 0.048, 0), 0.0030, yellow, 0.0016, 4)
    for z in (-1, 1): m.bar((-0.085, 0.004, z * 0.006), (0.240, 0.004, z * 0.006), 0.0030, yellow, sides=3)
    m.bar((-0.020, 0.016, 0), (0.235, 0.014, 0), 0.0016, yellow, sides=3)
    if m.fine:
        for i in range(8):
            for z in (-1, 1): m.bar((0.008 + i * 0.028, 0.004, z * 0.006), (0.022 + i * 0.028, 0.015, 0), 0.0010, yellow, sides=3)
    m.bar((0, 0.047, 0), (0.170, 0.014, 0), 0.0010, IRON, sides=3)
    m.bar((0, 0.047, 0), (-0.080, 0.006, 0), 0.0010, IRON, sides=3)
    m.box(0.024, 0.024, 0.014, Paint("concrete", (0.74, 0.74, 0.72)), -0.074, -0.018, 0, bottom=True)
    m.bar((0.180, 0.004, 0), (0.180, -0.150, 0), 0.0010, IRON, sides=3)
    m.box(0.036, 0.006, 0.010, Paint("steel", (0.72, 0.34, 0.24)), 0.180, -0.156, 0, bottom=True)


# --- war and unrest ---

@life("breach")
def breach(m):
    """Instead of a stretch of town wall, 0.16 wide: broken edges and what fell out of the middle"""
    for s in (-1, 1):
        for i, (w, h) in enumerate(((0.022, 0.066), (0.018, 0.040), (0.018, 0.018))): m.box(w, h, 0.030, STONE.shade(0.96 - 0.06 * i), s * (0.069 - i * 0.019), 0, 0, foot=FOOT)
    for i in range(6 if m.far else 13):
        a = i * 2.4
        r = 0.010 + 0.0042 * i
        k = 0.017 - 0.0006 * i
        m.box(k * 1.2, k * 0.8, k, STONE.shade(0.78 + 0.05 * (i % 4)), math.cos(a) * r, 0, 0.012 + abs(math.sin(a)) * r * 1.1, turn=a, foot=FOOT)


@life("ruin")
def ruin(m):
    """A burnt house, 0.13 by 0.10"""
    wall = Paint("plaster", (0.42, 0.38, 0.35), WALL)
    for x, z, w, d, h in ((-0.045, 0.046, 0.036, 0.007, 0.052), (0.034, 0.046, 0.050, 0.007, 0.026), (-0.061, 0, 0.007, 0.092, 0.060), (0.061, -0.018, 0.007, 0.056, 0.040), (-0.020, -0.046, 0.076, 0.007, 0.066), (0.040, -0.046, 0.040, 0.007, 0.034)):
        m.box(w, h, d, wall, x, 0, z, top=SOOT, foot=FOOT)
    m.cover(m.ring(0.118, 0.088), 0.006, Paint("dirt", (0.24, 0.21, 0.19)))
    for a, b in (((-0.055, 0.056, -0.020), (0.030, 0.008, 0.012)), ((-0.050, 0.050, 0.020), (0.050, 0.030, -0.010)), ((0.010, 0.006, -0.040), (0.044, 0.046, 0.020))): m.bar(a, b, 0.0036, SOOT, sides=4)
    if m.fine:
        for i in range(6): m.box(0.012, 0.008, 0.010, wall.shade(0.8), math.cos(i * 2.4) * 0.036, 0.005, math.sin(i * 2.4) * 0.028, turn=i)


@life("barricade")
def barricade(m):
    """Across a street, 0.15 wide: an overturned cart, barrels, beams"""
    m.box(0.050, 0.030, 0.020, WOOD.shade(0.8), -0.034, 0, 0, turn=0.25, foot=FOOT)
    for x in (-0.056, -0.018): m.lathe([(0.013, 0), (0.013, 0.003)], 8, TIMBER, x, 0.012, 0.014)
    for x, z in ((0.012, 0.004), (0.028, -0.006), (0.020, 0.014)): m.lathe([(0.0068, FOOT), (0.0085, 0.010), (0.0068, 0.021), (0, 0.021)], 7, WOOD.shade(0.9), x, 0, z)
    m.box(0.026, 0.020, 0.020, WOOD, 0.052, 0, 0.002, turn=-0.3, foot=FOOT)
    for i in range(4):
        x = -0.060 + i * 0.038
        m.bar((x, FOOT, -0.010), (x + 0.012, 0.046, 0.026), 0.0028, WOOD.shade(1.05), 0.0010, 4)
    m.bar((-0.070, 0.026, 0.008), (0.066, 0.030, 0.012), 0.0030, WOOD, sides=4)


# --- festival ---

@life("bunting")
def bunting(m):
    """Across a street, 0.20 wide, in the nation's colours"""
    for s in (-1, 1): m.bar((s * 0.100, FOOT, 0), (s * 0.100, 0.115, 0), 0.0026, WOOD, sides=3)
    n = 4 if m.far else 9
    y = lambda t: 0.112 - 0.030 * (1 - (2 * t - 1) ** 2)
    for i in range(n):
        a, b = i / n, (i + 1) / n
        x0, x1 = -0.100 + 0.200 * a, -0.100 + 0.200 * b
        if m.fine: m.bar((x0, y(a), 0), (x1, y(b), 0), 0.0010, ROPE, sides=3)
        middle = ((x0 + x1) / 2, (y(a) + y(b)) / 2 - 0.024, 0.002)
        for s in (1, -1):
            q = [(x0 + 0.002, y(a), 0), middle, (x1 - 0.002, y(b), 0)]
            if s < 0: q.reverse()
            m.face(q, [(0, 1), (0.05, 0), (0.1, 1)], Paint("cloth", (1.05, 1.05, 1.05), NATION1 if i % 2 else NATION2))


# --- in the streets. All look along +z. ---

@life("part-person")
def walker(m):
    """0.036 high, larger than life. The colour of the clothes is that of the wall."""
    m.lathe([(0.0072, 0), (0.0052, 0.013), (0.0066, 0.024), (0.0022, 0.0275)], 5, Paint("cloth", (1, 1, 1), WALL))
    m.lathe([(0, 0.0265), (0.0042, 0.0310), (0, 0.0362)], 5, SKIN)


def wheels(m, places, r, paint=TIMBER, wide=0.0035):
    for x, z in places:
        n = 5 if m.far else 8
        rim = [(math.cos(2 * math.pi * i / n) * r, math.sin(2 * math.pi * i / n) * r) for i in range(n)]
        for s in (1, -1): m.face([(x + s * wide / 2, r + b, z - s * a) for a, b in rim], [(0.05 + a * 2, 0.5 + b * 20) for a, b in rim], paint, (s, 0, 0))
        if m.fine:
            for i in range(n):
                (a, b), (c, d) = rim[i], rim[(i + 1) % n]
                m.face([(x - wide / 2, r + b, z + a), (x + wide / 2, r + b, z + a), (x + wide / 2, r + d, z + c), (x - wide / 2, r + d, z + c)], [(0, 0), (0.02, 0), (0.02, 0.2), (0, 0.2)], paint.shade(0.8), (0, (b + d), (a + c)))


def beast(m, z, k, paint):
    """Ox or horse, looking along +z"""
    with m.at(0, z, 0, 0, k):
        m.box(0.013, 0.014, 0.034, paint, 0, 0.013, 0, bottom=True)
        for x in (-0.0045, 0.0045):
            for q in (-0.013, 0.013): m.bar((x, 0, q), (x, 0.014, q), 0.0020, paint.shade(0.8), sides=3)
        m.bar((0, 0.024, 0.015), (0, 0.034, 0.024), 0.0045, paint, 0.0040, 4)
        m.box(0.007, 0.008, 0.012, paint.shade(0.9), 0, 0.030, 0.029, bottom=True)


@life("part-cart@0")
def oxcart(m):
    beast(m, 0.038, 1.0, HIDE)
    m.box(0.024, 0.009, 0.036, WOOD, 0, 0.011, -0.014, bottom=True)
    m.box(0.019, 0.009, 0.028, Paint("thatch", (1.0, 0.86, 0.52)), 0, 0.020, -0.014)
    wheels(m, ((-0.0150, -0.016), (0.0150, -0.016)), 0.0110)
    for x in (-0.008, 0.008): m.bar((x, 0.015, 0.002), (x, 0.019, 0.040), 0.0013, WOOD, sides=3)


@life("part-cart@3")
def coach(m):
    for x in (-0.007, 0.007):
        with m.at(x, 0): beast(m, 0.046, 0.92, HIDE.shade(0.8))
    body = Paint("plaster", (0.80, 0.72, 0.62), WALL)
    m.box(0.022, 0.020, 0.030, body, 0, 0.012, -0.008, top=DARK, bottom=True)
    m.box(0.0225, 0.007, 0.018, DARK, 0, 0.021, -0.008)
    m.box(0.018, 0.010, 0.008, DARK, 0, 0.012, 0.011)
    wheels(m, ((-0.0130, -0.017), (0.0130, -0.017)), 0.0095)
    wheels(m, ((-0.0130, 0.006), (0.0130, 0.006)), 0.0070)


def car(m, long, roof, height):
    paint, glass = Paint("metal", (1, 1, 1), WALL), Paint("steel", (0.24, 0.30, 0.36))
    m.box(0.019, 0.0085, long, paint, 0, 0.0035, 0, bottom=True)
    m.box(0.0165, height, long * roof, glass, 0, 0.012, -long * 0.06, top=paint)
    tyre = Paint("planks", (0.12, 0.12, 0.12))
    wheels(m, [(x, z) for x in (-0.0090, 0.0090) for z in (-long * 0.31, long * 0.31)], 0.0044, tyre, 0.003)


@life("part-cart@5")
def old_car(m): car(m, 0.038, 0.50, 0.0100)


@life("part-cart@6")
def new_car(m): car(m, 0.042, 0.58, 0.0075)


def hull(m, long, wide, high, paint, deck):
    n = 4 if m.far else 6
    rim = [(math.sin(math.pi * i / n) ** 0.7 * wide / 2, -long / 2 + long * i / n) for i in range(n + 1)]
    for s in (1, -1):
        for (x0, z0), (x1, z1) in zip(rim, rim[1:]):
            q = [(s * x0 * 0.6, -0.006, z0 * 0.9), (s * x1 * 0.6, -0.006, z1 * 0.9), (s * x1, high, z1), (s * x0, high, z0)]
            if s > 0: q = [q[1], q[0], q[3], q[2]]
            m.face(q, [(z0, 0), (z1, 0), (z1, 1), (z0, 1)], paint)
    outline = [(-x, z) for x, z in rim] + [(x, z) for x, z in reversed(rim[1:-1])]
    m.face([(x, high * 0.7, z) for x, z in outline], [(0.1 + z, 0.5 + x * 5) for x, z in outline], deck, (0, 1, 0))


@life("part-boat@0")
def fishing_boat(m):
    hull(m, 0.078, 0.024, 0.012, WOOD.shade(0.8), WOOD)
    m.bar((0, 0.004, 0.004), (0, 0.082, 0.004), 0.0018, WOOD, 0.0012, 4)
    for s in (1, -1):
        for i in range(3):
            a, b = i / 3, (i + 1) / 3
            p = lambda t, y: (s * 0.0006 + 0.010 * math.sin(math.pi * (y - 0.016) / 0.062) * (1 - (2 * t - 1) ** 2) + 0.004, y, 0.030 - 0.056 * t * (1 - 0.45 * (y - 0.016) / 0.062))
            q = [p(a, 0.018), p(b, 0.018), p(b, 0.076), p(a, 0.076)]
            if s > 0: q = [q[1], q[0], q[3], q[2]]
            m.face(q, [(a * .1, 0), (b * .1, 0), (b * .1, 1), (a * .1, 1)], Paint("cloth", (1.02, 0.96, 0.84)))


@life("part-boat@5")
def launch(m):
    hull(m, 0.086, 0.028, 0.014, Paint("metal", (1.0, 1.0, 1.0)), Paint("planks", (0.86, 0.70, 0.50)))
    m.box(0.016, 0.014, 0.026, Paint("plaster", (1.04, 1.04, 1.02)), 0, 0.009, 0.002)
    m.box(0.0164, 0.006, 0.0264, Paint("steel", (0.22, 0.28, 0.34)), 0, 0.014, 0.002)
    m.box(0.018, 0.002, 0.030, Paint("plaster", (0.90, 0.30, 0.22)), 0, 0.023, 0.002)
