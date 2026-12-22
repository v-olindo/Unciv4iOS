"""What nobody owns: camps of barbarians, ruins of long ago, burnt cities; and the statues of Rapa Nui. Same rules as land.py."""
import math
import numpy as np
import works
from cultures import FIELD, MUD, THATCH, hut
from houses import DARK, TIMBER
from land import BAY, CLIFF, EARTH, OX, WATTLE, basket, beast, loft, man
from mesh import Paint, FOOT
from roman import FLUTED, goods
from wonders import STEEL, opening, tapered
from works import HAY, HIDE, OLD_WOOD, WOOD, crag, fire, heap, work
from trades import hull, jars, sail

BONE = Paint("plaster", (0.96, 0.90, 0.76))
OLD_STONE = Paint("ashlar", (0.80, 0.78, 0.68), scale=1.4)
MOSSY = Paint("rubble", (0.70, 0.74, 0.60))
IVY = Paint("foliage", (0.50, 0.64, 0.38))
TURF = Paint("garden", (0.80, 0.80, 0.64))
SOOT = Paint("rubble", (0.50, 0.46, 0.43))
CHAR = Paint("planks", (0.18, 0.15, 0.13))


# --- broken walls ---

def broken(m, a, b, heights, paint, thick=0.008):
    """Wall from a to b (x, z), as high as is left of it"""
    if m.far: heights = [heights[0], max(heights), heights[-1]] if len(heights) > 2 else heights
    n = len(heights) - 1
    dx, dz = b[0] - a[0], b[1] - a[1]
    le = math.hypot(dx, dz)
    ox, oz = -dz / le * thick / 2, dx / le * thick / 2
    def p(i, h, s): return (a[0] + dx * i / n + ox * s, h, a[1] + dz * i / n + oz * s)
    for i in range(n):
        h, k = heights[i], heights[i + 1]
        m.sheet(p(i, -0.05, 1), p(i + 1, -0.05, 1), p(i + 1, k, 1), p(i, h, 1), paint)
        m.sheet(p(i + 1, -0.05, -1), p(i, -0.05, -1), p(i, h, -1), p(i + 1, k, -1), paint.shade(0.88))
        if m.fine: m.sheet(p(i, h, 1), p(i + 1, k, 1), p(i + 1, k, -1), p(i, h, -1), paint.shade(1.15))


def shell(m, w, d, paint, seed, high=0.048, x=0.0, z=0.0, turn=0.0):
    """What is left of a house"""
    rng = np.random.default_rng(seed)
    with m.at(x, z, 0, turn):
        c = [(-w / 2, d / 2), (w / 2, d / 2), (w / 2, -d / 2), (-w / 2, -d / 2)]
        hs = rng.uniform(0.25, 1.0, 4) * high
        for i in range(4): broken(m, c[i], c[(i + 1) % 4], [hs[i], rng.uniform(0.1, 0.9) * high, hs[(i + 1) % 4]], paint)


# --- camps ---

@work("stockade")
def stockade(m):
    """0.2 long: trunks of different lengths, roughly sharpened, leaning"""
    rng = np.random.default_rng(6)
    n = 9 if m.fine else 1
    if m.far: return m.box(0.2, 0.052, 0.008, Paint("planks", (0.56, 0.44, 0.33)), foot=-0.03)
    for i in range(n):
        x = (i + 0.5) / n * 0.2 - 0.1
        h, r = rng.uniform(0.046, 0.068), rng.uniform(0.0095, 0.012)
        lx, lz = rng.uniform(-0.005, 0.005), rng.uniform(-0.006, 0.006)
        p = Paint("planks", (0.60, 0.46, 0.34)).shade(rng.uniform(0.80, 1.15))
        m.bar((x, -0.03, 0), (x + lx, h, lz), r, p, r * 0.9, 4)
        m.bar((x + lx, h, lz), (x + lx * 1.2, h + 0.014, lz), r * 0.9, p.shade(1.35), 0.001, 4)


@work("hovel")
def hide_tent(m):
    """Ridge tent of patched hides, spears by the door"""
    w, d, h = 0.086, 0.104, 0.070
    with m.at(0, 0, 0, math.pi / 2):
        for s in (1, -1): m.slope((-d / 2 * s, -0.01, w / 2 * s), (d / 2 * s, -0.01, w / 2 * s), (d / 2 * 0.86 * s, h, 0), (-d / 2 * 0.86 * s, h, 0), HIDE.shade(0.92 + 0.16 * (s > 0)), 0)
        m.face([(d / 2 * 0.96, 0, w / 2), (d / 2 * 0.96, 0, -w / 2), (d / 2 * 0.85, h, 0)], [(0, 0), (.1, 0), (.05, 1)], HIDE.shade(0.45))
        m.face([(-d / 2 * 0.96, 0, -w / 2), (-d / 2 * 0.96, 0, w / 2), (-d / 2 * 0.85, h, 0)], [(0, 0), (.1, 0), (.05, 1)], HIDE.shade(0.6))
    if m.fine:
        for s in (-1, 1):
            m.bar((s * 0.048, -0.01, -0.050), (-s * 0.006, h * 1.2, -0.044), 0.0022, TIMBER, sides=3)
            m.bar((s * 0.048, -0.01, 0.050), (-s * 0.006, h * 1.2, 0.044), 0.0022, TIMBER, sides=3)
        for i in range(3): m.bar((0.056 + i * 0.006, -0.01, 0.040), (0.050 + i * 0.006, 0.078, 0.032), 0.0012, WOOD, sides=3)


@work("hovel-desert")
def black_tent(m):
    """Goat hair stretched low over poles, open towards the fire"""
    cloth = Paint("felt", (0.30, 0.25, 0.22))
    for x0, x1, h0, h1 in ((-0.070, -0.024, 0.022, 0.050), (-0.024, 0.024, 0.050, 0.050), (0.024, 0.070, 0.050, 0.022)):
        m.sheet((x0, h0 * 0.62, 0.046), (x1, h1 * 0.62, 0.046), (x1, h1, 0.004), (x0, h0, 0.004), cloth.shade(1.15))
        m.sheet((x1, h1 * 0.25, -0.044), (x0, h0 * 0.25, -0.044), (x0, h0, 0.004), (x1, h1, 0.004), cloth)
        m.sheet((x1, 0, -0.045), (x0, 0, -0.045), (x0, h0 * 0.25, -0.044), (x1, h1 * 0.25, -0.044), Paint("cloth", (0.72, 0.44, 0.32)))
        m.sheet((x0, 0, 0.020), (x1, 0, 0.020), (x1, h1 * 0.8, 0.020), (x0, h0 * 0.8, 0.020), DARK)
    for x in (-0.024, 0.024): m.bar((x, -0.01, 0.046), (x, 0.032, 0.046), 0.0018, TIMBER, sides=3)
    if m.fine:
        for s in (-1, 1): m.bar((s * 0.070, 0.015, 0.046), (s * 0.098, -0.004, 0.060), 0.0008, DARK, sides=3)
        jars(m, 2, -0.010, 0.050)


@work("hovel-cold")
def turf_house(m):
    """Sods over a frame of driftwood, hides on the roof, antlers over the door"""
    m.lathe([(0.060, -0.03), (0.054, 0.022), (0.034, 0.044), (0.010, 0.054), (0, 0.054)], 10, TURF.shade(0.82))
    m.box(0.032, 0.032, 0.034, TURF.shade(0.75), 0, 0, 0.044, foot=FOOT, top=Paint("felt", (0.62, 0.52, 0.42)))
    opening(m, 0, -0.01, 0.026, 0.0618, 0.009, DARK, False)
    for s in (-1, 1): m.bar((s * 0.003, 0.034, 0.062), (s * 0.020, 0.052, 0.064), 0.0018, BONE, 0.0006, 3)
    if m.fine: m.lathe([(0.0062, 0.052), (0.0062, 0.057), (0, 0.055)], 6, DARK)


@work("hovel-jungle")
def leaf_shelter(m):
    """Raised on posts against the wet, palm leaves down to the floor"""
    for x in (-0.034, 0.034):
        for z in (-0.020, 0.020): m.bar((x, -0.03, z), (x, 0.022, z), 0.0026, TIMBER, sides=3)
    m.box(0.082, 0.004, 0.054, WATTLE, 0, 0.018, 0, bottom=True)
    m.hip(0.080, 0.050, 0.030, 0.050, Paint("thatch", (0.74, 0.72, 0.42)), 0.014)
    m.box(0.060, 0.012, 0.030, DARK, 0, 0.022, 0)
    if m.fine: m.bar((0.0, 0.0, 0.052), (0.0, 0.024, 0.030), 0.0022, WOOD, sides=3)


@work("warfire")
def war_fire(m):
    """Great fire with a beast on the spit, logs to sit on"""
    fire(m, 0, 0, 1.7)
    for s in (-1, 1): m.bar((s * 0.036, -0.01, 0), (s * 0.034, 0.042, 0), 0.0020, TIMBER, sides=3)
    m.bar((-0.042, 0.040, 0), (0.042, 0.040, 0), 0.0014, TIMBER, sides=3)
    loft(m, [(-0.014, 0.040, 0.005, 0.005, 0.8), (0.0, 0.040, 0.008, 0.008, 1.0), (0.016, 0.040, 0.004, 0.004, 0.8)], 5, Paint("felt", (0.60, 0.34, 0.22)))
    for i in range(4):
        a = i * math.pi / 2 + 0.6
        works.log(m, (math.cos(a) * 0.056 - math.sin(a) * 0.020, 0.004, math.sin(a) * 0.050 + math.cos(a) * 0.020), (math.cos(a) * 0.056 + math.sin(a) * 0.020, 0.004, math.sin(a) * 0.050 - math.cos(a) * 0.020), 0.0058)


@work("trophies")
def trophies(m):
    """Skulls and shields on stakes"""
    for i, (x, z) in enumerate(((-0.040, 0.0), (0.0, 0.008), (0.040, 0.0))):
        h = 0.074 + 0.012 * (i == 1)
        m.bar((x, -0.02, z), (x, h, z), 0.0024, TIMBER, sides=3)
        m.lathe([(0.004, h - 0.004), (0.0085, h + 0.005), (0.0070, h + 0.013), (0, h + 0.017)], 6, BONE, x, 0, z)
        for s in (-1, 1): m.bar((x + s * 0.005, h + 0.010, z), (x + s * 0.022, h + 0.023, z), 0.0022, BONE, 0.0005, 3)
        if i != 1:
            with m.at(x, z + 0.004, h * 0.55): m.face([(math.sin(-k * math.pi / 4) * 0.015, math.cos(k * math.pi / 4) * 0.015, 0) for k in range(8)], [(0.01 * k, 0.5) for k in range(8)], Paint("planks", (0.74, 0.30, 0.22) if i else (0.40, 0.44, 0.52)), (0, 0, 1))
    m.box(0.090, 0.010, 0.002, Paint("cloth", (0.66, 0.20, 0.16)), 0, 0.062, 0.002)


@work("loot")
def loot(m):
    """What they have taken: a cart with a broken wheel, chests, sacks, oxen tied to a post"""
    with m.at(-0.036, -0.006, 0.004, 0.5):
        m.box(0.052, 0.009, 0.026, WOOD, 0, 0.010, 0, bottom=True)
        for s in (-1, 1): m.box(0.052, 0.008, 0.002, OLD_WOOD, 0, 0.019, s * 0.013)
        works.wheel(m, -0.012, 0.013, 0.016, 0.012, paint=WOOD.shade(0.7))
        m.lathe([(0.012, 0.019), (0.008, 0.030), (0, 0.032)], 6, HAY)
    goods(m, 0.020, 0.020); goods(m, 0.034, 0.002)
    jars(m, 3, -0.010, 0.034)
    m.box(0.012, 0.008, 0.008, Paint("metal", (0.95, 0.72, 0.28)), 0.010, 0, 0.034, turn=0.4)
    m.bar((0.056, -0.02, -0.020), (0.056, 0.032, -0.020), 0.0022, TIMBER, sides=3)
    beast(m, 0.046, OX, "cow", 0.070, -0.004, 1.0, "graze"); beast(m, 0.044, OX.shade(1.3), "cow", 0.048, -0.044, -0.7)


@work("raider")
def raider(m):
    """Raiding boat drawn up on the shore, shields along its side, mast down"""
    with m.at(0, 0, 0.006):
        hull(m, 0.200, 0.042, 0.022, Paint("planks", (0.46, 0.34, 0.26)), sheer=0.75, stern=0.35, keel=-0.03)
        for i in range(7 if m.fine else 0):
            with m.at(-0.060 + i * 0.019, 0.021, 0.020): m.face([(math.sin(-k * math.pi / 3) * 0.0085, math.cos(k * math.pi / 3) * 0.0085, 0) for k in range(6)], [(0.01 * k, 0.5) for k in range(6)], Paint("planks", (0.80, 0.28, 0.20) if i % 2 else (0.90, 0.80, 0.52)), (0, 0, 1))
        m.bar((-0.070, 0.026, 0), (0.066, 0.034, 0), 0.0024, TIMBER, sides=4)
        m.bar((0.094, 0.036, 0), (0.106, 0.066, 0), 0.0036, Paint("planks", (0.46, 0.34, 0.26)), 0.0016, 4)
    for i in range(3): m.bar((-0.050 + 0.040 * i, -0.004, 0.034), (-0.050 + 0.040 * i, 0.003, -0.034), 0.0044, TIMBER, sides=4)


# --- ruins of long ago ---

@work("blocks")
def blocks(m):
    """Tumbled stones with grass between them"""
    rng = np.random.default_rng(31)
    for i in range(6 if m.fine else 3):
        a, r = i * 2.4, 0.016 + 0.009 * i
        s = rng.uniform(0.014, 0.026)
        m.box(s, s * 0.55, s * 0.7, OLD_STONE.shade(rng.uniform(0.85, 1.1)), math.cos(a) * r, -0.002, math.sin(a) * r, turn=rng.uniform(0, 3), foot=-0.02)
    m.crown(0.004, -0.006, 0.004, 0.012, 0.018, IVY, 5)


@work("foundation")
def foundation(m):
    """Low walls of a building nobody remembers, sunk and overgrown"""
    p = MOSSY
    shell(m, 0.170, 0.110, p, 5, 0.026)
    broken(m, (-0.010, 0.055), (0.004, -0.055), [0.018, 0.008, 0.014], p)
    broken(m, (0.004, 0.0), (0.085, -0.004), [0.010, 0.018], p)
    for x, z, r in ((-0.060, -0.030, 0.018), (0.050, 0.034, 0.014), (0.080, -0.056, 0.016)) if m.fine else (): m.crown(x, -0.004, z, r, r * 1.3, IVY, 6)


@work("ruin-temple")
def temple_ruin(m):
    """Peristyle fallen in: some columns still carry their beam, the rest lie in drums on the steps"""
    stone = OLD_STONE.on("marble").shade(1.0)
    for i in range(3 if m.fine else 1): m.box(0.330 - 0.020 * i, 0.009 if m.fine else 0.025, 0.210 - 0.020 * i, stone.shade(0.86 + 0.05 * i), 0, 0.009 * i, 0, foot=FOOT if i == 0 else 0, top=Paint("paving", (0.76, 0.78, 0.64)))
    y = 0.026
    full = 0.104
    tops = {(-1, 0): full, (-1, 1): full, (-1, 2): full, (-1, 3): 0.060, (-1, 4): 0.024, (-1, 5): 0.080, (-1, 6): full, (1, 0): full, (1, 1): 0.050, (1, 3): 0.018, (1, 5): 0.036, (1, 6): 0.070}
    for (s, i), h in tops.items():
        x, z = -0.132 + i * 0.044, s * 0.074
        if m.far and h < 0.05: continue
        m.lathe([(0.0092, y), (0.0080, y + h)] + ([(0.0125, y + h + 0.003), (0.0125, y + h + 0.008)] if h == full and m.fine else [(0, y + h)]), 8, FLUTED.shade(0.84), x, 0, z)
    m.box(0.104, 0.015, 0.020, stone, -0.088, y + full + 0.006, -0.074, bottom=True)
    broken(m, (-0.090, 0.040), (-0.090, -0.040), [0.020, 0.072, 0.056, 0.012], stone.on("ashlar"), 0.012)
    broken(m, (-0.090, -0.040), (0.060, -0.040), [0.060, 0.044, 0.050, 0.016], stone.on("ashlar"), 0.012)
    broken(m, (0.060, 0.040), (-0.030, 0.040), [0.008, 0.024, 0.010], stone.on("ashlar"), 0.012)
    for x, z, t in ((0.000, 0.090, 0.3), (0.050, 0.118, 0.5), (0.140, 0.084, 1.1)):
        for k in range(3 if m.fine else 1):
            c, s = math.cos(t), math.sin(t)
            a = (x + c * 0.022 * k, y if z < 0.1 else 0.006, z + s * 0.022 * k)
            m.bar(a, (a[0] + c * 0.018, a[1], a[2] + s * 0.018), 0.0090, FLUTED.shade(0.80), sides=7)
    rng = np.random.default_rng(4)
    for _ in range(9 if m.fine else 2): m.crown(rng.uniform(-0.16, 0.16), rng.choice([0.0, 0.024]), rng.uniform(-0.10, 0.11), rng.uniform(0.010, 0.022), rng.uniform(0.014, 0.030), IVY, 5)


@work("ruin-stones")
def fallen_circle(m):
    """Stone circle, some of it down, one lintel left, a burial chamber in the middle"""
    rng = np.random.default_rng(12)
    grey = Paint("rock", (0.74, 0.73, 0.70), scale=2.0)
    n = 12
    for i in range(n):
        a = i * 2 * math.pi / n
        x, z = math.cos(a) * 0.140, math.sin(a) * 0.112
        if i in (3, 8): continue
        if i in (1, 6, 10): m.box(0.070, 0.016, 0.024, grey.shade(0.92), x * 1.12, 0, z * 1.12, turn=-a + 0.3, foot=-0.02)
        else:
            with m.at(x, z, 0, -a): m.box(0.016, 0.070 if i in (4, 5) else rng.uniform(0.046, 0.074), 0.028, grey.shade(rng.uniform(0.86, 1.06)), foot=FOOT)
    a = 4.5 * 2 * math.pi / n
    m.box(0.022, 0.014, 0.092, grey, math.cos(a) * 0.140, 0.070, math.sin(a) * 0.112, turn=-a, bottom=True)
    for x in (-0.020, 0.020): m.box(0.012, 0.034, 0.044, grey.shade(0.9), x, 0, 0, foot=FOOT)
    m.box(0.074, 0.013, 0.064, grey.shade(1.05), 0, 0.034, 0, bottom=True)


@work("ruin-barrow")
def barrow(m):
    """Long mound over a chamber, its stone door open, kerb stones around it"""
    n = 14 if m.fine else 7
    def ring(k, h): return [(math.cos(i * 2 * math.pi / n) * 0.175 * k, h, -math.sin(i * 2 * math.pi / n) * 0.112 * k - 0.010) for i in range(n)]
    steps = [(1.0, -0.04), (0.84, 0.034), (0.55, 0.062), (0.0001, 0.070)] if m.fine else [(1.0, -0.04), (0.75, 0.048), (0.0001, 0.070)]
    for (k0, h0), (k1, h1) in zip(steps, steps[1:]):
        a, b = ring(k0, h0), ring(k1, h1)
        for i in range(n): m.sheet(a[i], a[(i + 1) % n], b[(i + 1) % n], b[i], TURF.shade(1.05), fit=True)
    grey = Paint("rock", (0.72, 0.70, 0.66), scale=2.0)
    for x in (-0.021, 0.021): m.box(0.014, 0.046, 0.030, grey, x, 0, 0.088, foot=FOOT)
    m.box(0.068, 0.014, 0.034, grey.shade(1.08), 0, 0.046, 0.088, bottom=True)
    opening(m, 0, -0.01, 0.046, 0.1000, 0.014, DARK.shade(0.6), False)
    m.box(0.026, 0.036, 0.008, grey.shade(0.9), 0.052, 0, 0.112, turn=0.5, foot=-0.02)
    for i in range(12 if m.fine else 0):
        a = -math.pi * (0.62 + 0.0) + i * math.pi * 2 / 12
        x, z = math.cos(a) * 0.178, -math.sin(a) * 0.114 - 0.010
        if z < 0.085: m.box(0.018, 0.018, 0.010, grey.shade(0.95), x, 0, z, turn=a + math.pi / 2, foot=-0.03)
    m.tree(-0.080, -0.030, 0.110, 0.040)


@work("ruin-colossus")
def colossus(m):
    """King of kings: face and hand out of the sand, stumps of columns, a leaning obelisk"""
    sandy = Paint("ashlar", (0.94, 0.80, 0.60), scale=1.6)
    smooth = Paint("plaster", (0.90, 0.76, 0.56))
    with m.at(-0.030, 0.020, -0.010, 0.35):
        # Head tilted back, with its cloth
        loft(m, [(-0.052, 0.020, 0.030, 0.044, 0.9), (-0.030, 0.034, 0.046, 0.052, 1.0), (0.0, 0.040, 0.044, 0.042, 1.02), (0.026, 0.038, 0.034, 0.032, 1.0), (0.040, 0.032, 0.022, 0.022, 0.95)], 8, smooth)
        for s in (-1, 1): m.box(0.050, 0.040, 0.010, Paint("plaster", (0.80, 0.62, 0.42)), -0.030, 0, s * 0.050, foot=FOOT)
        m.box(0.012, 0.014, 0.010, smooth.shade(1.08), 0.006, 0.076, 0, turn=0.0)
        for s in (-1, 1): m.box(0.007, 0.004, 0.011, DARK, -0.010, 0.0775, s * 0.017)
        m.box(0.005, 0.003, 0.020, smooth.shade(0.7), 0.024, 0.066, 0)
    with m.at(0.074, 0.076): 
        for i in range(4): m.bar((i * 0.008 - 0.012, -0.01, 0), (i * 0.008 - 0.012, 0.030 - 0.003 * abs(i - 1), -0.004), 0.0042, smooth, 0.0036, 4)
    for i, h in enumerate((0.100, 0.034, 0.078, 0.020)): m.lathe([(0.017, -0.04), (0.0155, h), (0, h)], 9, sandy, -0.110 + i * 0.066, 0, -0.092)
    m.box(0.092, 0.018, 0.030, sandy.shade(0.95), 0.060, 0.0, -0.040, turn=0.6, foot=-0.03)
    c = 0.030
    m.bar((0.140, -0.03, 0.010), (0.140 + c, 0.150, 0.004), 0.0150, Paint("ashlar", (0.90, 0.66, 0.50)), 0.0090, 4)
    m.bar((0.140 + c, 0.150, 0.004), (0.140 + c * 1.1, 0.164, 0.0035), 0.0090, Paint("ashlar", (0.98, 0.76, 0.58)), 0.0005, 4)
    m.lathe([(0.090, -0.03), (0.050, 0.014), (0, 0.022)], 10, Paint("dirt", (1.22, 1.08, 0.82)), -0.070, 0, 0.040)


@work("ruin-pyramid")
def lost_pyramid(m):
    """Stepped pyramid that the forest has taken back: roots, broken stair, roof comb"""
    p = Paint("ashlar", (0.74, 0.76, 0.64), scale=1.3)
    y, w = 0.0, 0.260
    for i in range(5):
        h = 0.026
        m.box(w, y + h, w * 0.78, p.shade(0.88 + 0.05 * (i % 3)), 0, 0, -0.020, foot=FOOT if i == 0 else 0, top=Paint("garden", (0.72, 0.78, 0.56)))
        y += h
        w -= 0.044
    if m.fine: m.stairs(0.044, 0, 0, y, 0.088, 0.022, p.shade(1.12))
    m.box(0.056, 0.030, 0.034, p.shade(1.05), 0, y, -0.024, top=MOSSY)
    opening(m, 0, y, y + 0.022, -0.0062, 0.007, DARK, False)
    m.box(0.050, 0.022, 0.008, p, 0, y + 0.030, -0.030)
    rng = np.random.default_rng(8)
    for _ in range(12 if m.fine else 4):
        k = rng.integers(0, 5)
        half = (0.260 - 0.044 * k) / 2
        s = rng.choice([-1, 1])
        m.crown(s * half * rng.uniform(0.5, 1.0), 0.026 * k + 0.012, -0.020 + half * 0.78 * rng.uniform(0.2, 1.0), rng.uniform(0.014, 0.026), rng.uniform(0.022, 0.038), IVY.shade(rng.uniform(0.8, 1.1)), 5)
    m.tree(0.052, -0.040, 0.100, 0.088); m.tree(-0.096, 0.030, 0.090, 0.026)


# --- burnt cities; Works.kt lays them out ---

@work("razed")
def razed(m):
    """House without a roof: charred beams across it, rubble inside"""
    shell(m, 0.110, 0.086, SOOT, 17, 0.056)
    rng = np.random.default_rng(3)
    for _ in range(3): m.bar((rng.uniform(-0.05, 0.05), 0.002, rng.uniform(-0.04, 0.04)), (rng.uniform(-0.05, 0.05), rng.uniform(0.026, 0.052), rng.uniform(-0.04, 0.04)), 0.0030, CHAR, sides=3)
    if m.fine: heap(m, 0.010, 0, 0.032, 0.012, Paint("rubble", (0.58, 0.54, 0.50)))


@work("razed-b")
def razed_long(m):
    shell(m, 0.150, 0.070, SOOT.shade(1.10), 23, 0.050)
    broken(m, (-0.010, 0.035), (-0.014, -0.035), [0.040, 0.012, 0.034], SOOT)
    m.bar((0.016, 0.002, -0.020), (0.060, 0.044, 0.024), 0.0032, CHAR, sides=3)
    m.box(0.012, 0.074, 0.012, Paint("brick", (0.66, 0.44, 0.36)), 0.058, 0, -0.024, foot=FOOT, top=DARK)


@work("razed-desert")
def razed_mud(m):
    """Mud brick melts away: rounded stumps"""
    shell(m, 0.112, 0.090, MUD.shade(0.86), 29, 0.042)
    broken(m, (0.0, 0.045), (0.004, -0.045), [0.030, 0.012, 0.026], MUD.shade(0.80), 0.010)
    heap(m, -0.026, 0.0, 0.030, 0.012, Paint("dirt", (0.96, 0.82, 0.62)))


@work("wallstump")
def wall_stump(m):
    """0.2 long: breached town wall"""
    broken(m, (-0.1, 0), (0.1, 0), [0.052, 0.066, 0.024, 0.040, 0.060], Paint("ashlar", (0.62, 0.59, 0.54)), 0.020)


@work("gatestump")
def broken_gate(m):
    """One tower of the gate still up, the arch gone"""
    p = Paint("ashlar", (0.64, 0.61, 0.56))
    m.box(0.044, 0.084, 0.044, p, -0.056, 0, 0, foot=FOOT, top=DARK)
    broken(m, (-0.034, 0.022), (-0.078, 0.022), [0.112, 0.092, 0.088], p, 0.010)
    broken(m, (-0.078, 0.022), (-0.078, -0.022), [0.088, 0.100, 0.086], p, 0.010)
    m.box(0.044, 0.030, 0.044, p.shade(0.9), 0.056, 0, 0, foot=FOOT, top=Paint("rubble", (0.60, 0.57, 0.52)))
    heap(m, 0.012, 0.018, 0.038, 0.020, Paint("rubble", (0.64, 0.61, 0.56)))
    m.bar((-0.020, 0.0, 0.040), (0.026, 0.018, 0.044), 0.0046, CHAR, sides=4)


@work("hallstump")
def broken_hall(m):
    """The great hall in the middle: end wall with its window, a row of pillars"""
    p = Paint("ashlar", (0.68, 0.65, 0.60))
    m.box(0.220, 0.010, 0.140, p.shade(0.9), foot=FOOT, top=Paint("paving", (0.62, 0.60, 0.55)))
    broken(m, (-0.100, 0.060), (-0.100, -0.060), [0.050, 0.128, 0.150, 0.110, 0.070], p, 0.014)
    broken(m, (-0.100, -0.060), (0.100, -0.060), [0.070, 0.050, 0.074, 0.030, 0.044, 0.016], p, 0.012)
    broken(m, (0.090, 0.060), (-0.100, 0.060), [0.012, 0.030, 0.016, 0.040, 0.050], p, 0.012)
    with m.at(-0.0925, 0.0, 0, math.pi / 2): opening(m, 0, 0.052, 0.104, 0.0008, 0.015, DARK)
    for i, h in enumerate((0.070, 0.026, 0.058, 0.018)): m.lathe([(0.0085, 0.01), (0.0078, 0.01 + h), (0, 0.01 + h)], 7, p.shade(1.08), -0.056 + i * 0.044, 0, 0.018)
    for a, b in (((-0.060, 0.012, -0.040), (0.010, 0.050, 0.010)), ((0.030, 0.012, 0.040), (0.074, 0.040, -0.030))): m.bar(a, b, 0.0036, CHAR, sides=3)


# --- Rapa Nui ---

TUFF = Paint("rock", (0.68, 0.62, 0.52), scale=2.4)
SCORIA = Paint("rock", (0.80, 0.40, 0.30), scale=2.0)


def statue(m, tall=1.0, hat=False, seed=0):
    """Head three fifths of the body, brow and nose heavy, long ears, hands meeting below the belly. 0.15 high"""
    n = 8 if m.fine else 4
    parts = [(0.000, 0.031, 0.019, 0.000), (0.030, 0.029, 0.019, 0.001), (0.056, 0.033, 0.018, 0.000), (0.064, 0.020, 0.015, 0.001), (0.072, 0.0215, 0.0195, 0.005), (0.096, 0.0195, 0.0160, 0.002), (0.114, 0.0220, 0.0205, 0.005), (0.120, 0.0205, 0.0170, 0.001), (0.146, 0.0185, 0.0150, -0.002)]
    if m.far: parts = [parts[0], parts[2], parts[4], parts[8]]
    rows = []
    for y, w, d, dz in parts:
        row = []
        for i in range(n + 1):
            a = 2 * math.pi * (i + 0.5) / n
            c, s = math.cos(a), math.sin(a)
            # Between an ellipse and a box
            x, z = math.copysign(abs(s) ** 0.6, s) * w, math.copysign(abs(c) ** 0.6, c) * d
            nn = np.array((s / w, 45.0 if 0.05 < y < 0.06 or y > 0.14 else 0.0, c / d))
            v = y / 0.075 % 2
            row.append(m.vertex((x, y * tall - (0.02 if y == 0 else 0), z + dz), nn / np.linalg.norm(nn), i / n * 0.2, min(v, 2 - v), TUFF.shade(0.86 + 0.8 * y)))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for i in range(n): m.tri += [(a[i], a[i + 1], b[i + 1]), (a[i], b[i + 1], b[i])]
    y, w, d, dz = parts[-1]
    m.box(w * 1.7, 0.003, d * 1.7, TUFF.shade(1.05), 0, y * tall - 0.001, dz)
    if m.fine:
        k = tall
        tapered(m, 0.011, 0.012, 0.006, 0.005, 0.082 * k, 0.113 * k, TUFF.shade(1.10), 0, 0.0220)
        m.box(0.020, 0.0035, 0.003, DARK.shade(1.5), 0, 0.0755 * k, 0.0228)
        for s in (-1, 1):
            m.box(0.0095, 0.007, 0.002, DARK, s * 0.0105, 0.103 * k, 0.0180)
            m.box(0.0045, 0.042 * k, 0.010, TUFF.shade(0.92), s * 0.0215, 0.076 * k, 0.000)
            m.bar((s * 0.0310, 0.050 * k, 0.006), (s * 0.0260, 0.014 * k, 0.019), 0.0046, TUFF.shade(1.02), 0.0036, 4)
            m.bar((s * 0.0260, 0.013 * k, 0.019), (s * 0.0030, 0.009 * k, 0.0205), 0.0030, TUFF.shade(1.06), sides=3)
    if hat: m.lathe([(0.0215, y * tall + 0.002), (0.0225, y * tall + 0.020), (0.0130, y * tall + 0.022), (0.0125, y * tall + 0.028), (0, y * tall + 0.028)], 9, SCORIA, 0, 0, dz)


@work("moai-a")
def moai_plain(m): statue(m, 1.0)


@work("moai-b")
def moai_hat(m): statue(m, 1.08, True)


@work("moai-c")
def moai_fallen(m):
    """Face down before the platform, broken at the neck, the hat rolled away"""
    with m.at(0, 0, 0.014):
        loft(m, [(-0.060, 0, 0.016, 0.030, 0.9), (-0.012, 0, 0.018, 0.031, 1.0), (0.000, 0, 0.014, 0.020, 0.95)], 7, TUFF.shade(0.9))
        loft(m, [(0.010, -0.002, 0.014, 0.021, 0.95), (0.050, 0, 0.019, 0.022, 1.0), (0.082, 0, 0.014, 0.018, 0.95)], 7, TUFF.shade(0.95))
    m.lathe([(0.022, -0.004), (0.022, 0.016), (0, 0.018)], 9, SCORIA.shade(0.92), 0.104, 0, 0.034)


@work("moai")
def ahu(m):
    """Platform of fitted basalt, higher behind; a ramp of beach stones in front, wings at both ends"""
    basalt = Paint("rubble", (0.50, 0.49, 0.48), scale=1.5)
    m.box(0.420, 0.030, 0.062, basalt, 0, 0, -0.012, foot=FOOT, top=basalt.shade(1.2))
    cobble = Paint("cobbles", (0.64, 0.62, 0.58))
    m.sheet((-0.225, -0.012, 0.128), (0.225, -0.012, 0.128), (0.210, 0.027, 0.019), (-0.210, 0.027, 0.019), cobble)
    for s in (-1, 1):
        q = [(s * 0.210, 0.026, 0.018), (s * 0.300, -0.012, 0.080), (s * 0.300, -0.012, -0.040), (s * 0.210, 0.026, -0.040)]
        m.face(q if s > 0 else q[::-1], [(0, 0), (.14, .2), (.14, .9), (0, 1)], cobble.shade(0.95))


@work("harepaenga")
def boat_house(m):
    """Boat-shaped house of the island: low thatch on a kerb of cut stones, paved crescent in front; a walled garden"""
    n = 12 if m.fine else 6
    def ring(k, h, squash=0.26): return [(math.cos(i * 2 * math.pi / n) * 0.080 * k, h, -math.sin(i * 2 * math.pi / n) * 0.080 * squash * k) for i in range(n)]
    for (k0, h0), (k1, h1), p in (((1.0, -0.02), (1.0, 0.005), Paint("ashlar", (0.56, 0.55, 0.53))), ((0.96, 0.005), (0.70, 0.026), THATCH.shade(0.78)), ((0.70, 0.026), (0.30, 0.031), THATCH.shade(0.86))):
        a, b = ring(k0, h0), ring(k1, h1)
        for i in range(n): m.sheet(a[i], a[(i + 1) % n], b[(i + 1) % n], b[i], p, fit=True)
    m.face(ring(0.30, 0.031), [(0.01 * i, 0.5) for i in range(n)], THATCH.shade(0.9), (0, 1, 0))
    opening(m, 0, -0.01, 0.012, 0.0222, 0.005, DARK, False)
    m.lathe([(0.026, -0.02), (0.026, 0.012)], 9, Paint("rubble", (0.52, 0.51, 0.50)), 0.110, 0, 0.020)
    m.lathe([(0.021, 0.012), (0.021, -0.02)], 9, Paint("rubble", (0.40, 0.39, 0.38)), 0.110, 0, 0.020)
    m.lathe([(0.026, 0.012), (0.021, 0.012)], 9, Paint("rubble", (0.62, 0.61, 0.59)), 0.110, 0, 0.020, smooth=False)
    m.crown(0.110, 0.0, 0.020, 0.018, 0.022, Paint("foliage", (0.52, 0.72, 0.40)), 6)
