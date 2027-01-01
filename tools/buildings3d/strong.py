"""City walls and seats of power of the first era. What each is modelled after, with sources: docs/ios-port/Buildings.md.
Walls are 0.2 long with their outside at +z and are stretched to measure. Palaces face +z and stand on the ground without the steps later ones have;
the nation shows in cloth, paint and shields, not in the colour of whole roofs."""
import functools
import math
from mesh import Paint, FOOT, WALL, ROOF, NATION1, NATION2
from forms import *
from first import (LIME, EARTHEN, BRICKY, LOESS, OCHRE, REDMUD, FIELD, ICHU, PANDANUS, PALMTHATCH, PALM, FELT, ROPE, CHALK, awning, bent_roof, bark_house, cart, fale, felt_tent, ganga_hut, granary, latial_hut,
                   log_house, maya_house, mud_wall, piers, pit_house, platform_house, round_band, round_hut, roundhouse, steps_up, stone_chimney, wasi, thatch_gable_small)

MODELS = {}


def model(*names, **options):
    def register(make):
        for name in names: MODELS[name] = functools.partial(make, **options) if options else make
        return make
    return register


CLOTH = Paint("cloth", (1, 1, 1), NATION1)
CLOTH2 = Paint("cloth", (1, 1, 1), NATION2)
PAINTED = Paint("plaster", (0.92, 0.92, 0.92), NATION1)
GRASSY = Paint("garden", (0.64, 0.72, 0.50))
SOIL = Paint("dirt", (0.92, 0.82, 0.68))
STAKE = Paint("planks", (0.60, 0.47, 0.35))


# --- parts of walls ---

def blocks(m, a, b, y0, y1, rows, paint, seed=1, batter=0.06, size=0.024, out=0.0025, skew=0.35, corners=False):
    """Face of large stones of uneven size from a to b (x, z), outside on the right hand going there. Joints wander, so hardly any is upright.
    [corners]: widens with the batter, to meet the next face"""
    (x0, z0), (x1, z1) = a, b
    length = math.hypot(x1 - x0, z1 - z0)
    ax, az = (x1 - x0) / length, (z1 - z0) / length
    nx, nz = az, -ax
    nx, nz = -nx, -nz           # to the outside
    h = y1 - y0
    if m.far:
        k = batter * h
        e = k if corners else 0
        x0, z0, x1, z1 = x0 - ax * e, z0 - az * e, x1 + ax * e, z1 + az * e
        m.sheet((x0 + nx * k, min(y0, FOOT) if y0 <= 0 else y0, z0 + nz * k), (x1 + nx * k, min(y0, FOOT) if y0 <= 0 else y0, z1 + nz * k), (x1, y1, z1), (x0, y1, z0), paint)
        return
    rng = np.random.default_rng(seed)
    levels = [0.0] + sorted(((i + rng.uniform(-0.22, 0.22)) / rows) for i in range(1, rows)) + [1.0]
    wob = Wobble(seed, 0.05)
    def level(i, s): return y0 + h * levels[i] + (wob((s * 1.4, i * 0.1, 0)) * h / rows * 0.20 if 0 < i < rows else 0)
    def at(s, y, o):
        if corners: s += (s / length * 2 - 1) * (batter * (y1 - y) + (o if s in (0, length) else 0))
        return (x0 + ax * s + nx * (batter * (y1 - y) + o), y, z0 + az * s + nz * (batter * (y1 - y) + o))
    # Dark ground behind, seen in the joints
    low = FOOT if y0 <= 0 else y0
    m.sheet(at(0, low, 0), at(length, low, 0), at(length, y1, 0), at(0, y1, 0), tinted(paint, 0.42, 0.40, 0.38))
    for i in range(rows):
        s, k = 0.0, 0
        last = 0.0
        while s < length - 1e-6:
            w = size * rng.uniform(0.65, 1.5)
            if length - s - w < size * 0.5: w = length - s
            lean = rng.uniform(-skew, skew) * size * 0.35 if s + w < length - 1e-6 else 0.0
            g = 0.0009
            q = [(s + last + g, level(i, s) + g), (s + w + lean + g * -1, level(i, s + w) + g), (s + w - lean - g, level(i + 1, s + w) - g), (s - last + g, level(i + 1, s) - g)]
            f = rng.uniform(0.80, 1.16)
            p = tinted(paint, f * rng.uniform(0.98, 1.03), f, f * rng.uniform(0.95, 1.02))
            bulge = out * rng.uniform(0.7, 1.4)
            cx, cy = sum(v[0] for v in q) / 4, sum(v[1] for v in q) / 4
            inner = [(cx + (u - cx) * 0.80, cy + (v - cy) * 0.76) for u, v in q]
            base = [at(u, max(v, low), 0.0002) for u, v in q]
            top = [at(u, v, bulge) for u, v in inner]
            U = lambda u, v: (u * 1.25, min(1, max(0, (v - y0) * 640 / 48 % 0.98)))
            m.face(top, [(u * 1.25 + k * .13, 0.15 + 0.5 * (v - q[0][1]) * 13) for u, v in inner], p)
            for e in range(4): m.face([base[e], base[(e + 1) % 4], top[(e + 1) % 4], top[e]], [(0.1, 0.1), (0.14, 0.1), (0.14, 0.2), (0.1, 0.2)], tinted(p, 0.9, 0.9, 0.9))
            last = lean
            s += w
            k += 1


def stakes(m, length, h, z=0.0, y=0.0, r=0.0052, lean=0.0, gap=1.0, seed=1, paint=STAKE, tall=0.10, sides=6):
    """Pointed trunks side by side, none quite like the next"""
    if m.far:
        low, top = FOOT if y <= 0 else y, y + h * 0.90
        teeth = max(2, int(round(length / 0.018)))
        for s in (1, -1):
            m.sheet((-length / 2 * s, low, z + r * s), (length / 2 * s, low, z + r * s), (length / 2 * s, top, z + r * s), (-length / 2 * s, top, z + r * s), paint)
            for i in range(teeth):      # from afar every other point is enough to be seen as a palisade
                a, b = (i / teeth - 0.5) * length * s, ((i + 1) / teeth - 0.5) * length * s
                m.face([(a, top, z + r * s), (b, top, z + r * s), ((a + b) / 2, y + h * 1.06, z + r * s)], [(0, 0.4), (0.02, 0.4), (0.01, 0.9)], paint)
        return
    rng = np.random.default_rng(seed)
    n = int(round(length / (2 * r * gap)))
    for i in range(n):
        x = ((i + 0.5) / n - 0.5) * length
        top = h * (1 + rng.uniform(-tall, tall))
        q = r * rng.uniform(0.86, 1.10)
        f = rng.uniform(0.74, 1.16)
        dx, dz = rng.uniform(-0.002, 0.002), lean + rng.uniform(-0.0015, 0.0015)
        p = tinted(paint, f, f * 0.99, f * 0.97)
        rows = []
        for yy, k in ((FOOT if y <= 0 else y - 0.01, 1.04), (y + top - 0.012, 0.92), (y + top, 0.10)):
            t = (yy - y) / h
            rows.append([(x + dx * t + math.sin(2 * math.pi * c / sides) * q * k, yy, z + dz * t + math.cos(2 * math.pi * c / sides) * q * k) for c in range(sides + 1)])
        grid(m, rows, p, [c / sides * 0.05 for c in range(sides + 1)], [0.0, 0.92, 1.0], lambda rr, c, pt: (1.25, 1.18, 1.02) if rr == 2 else (1, 1, 1), wrap=True)


def bank(m, length, h, out=0.040, inside=0.028, top=0.014, paint=GRASSY, seed=4, crest=0.0):
    """Heaped earth along a wall, steeper outside"""
    n = 7 if m.fine else 1
    wob = Wobble(seed, 0.045)
    prof = [(top / 2 + out, -0.012), (top / 2 + out * 0.52, h * 0.52), (top / 2, h), (-top / 2, h), (-top / 2 - inside * 0.6, h * 0.45), (-top / 2 - inside, -0.012)] if m.fine else [(top / 2 + out, -0.012), (top / 2, h), (-top / 2, h), (-top / 2 - inside, -0.012)]
    rows = []
    for z, y in prof:
        row = []
        for i in range(n + 1):
            x = (i / n - 0.5) * length
            e = math.sin(math.pi * i / n)       # ends meet the next piece
            row.append((x, y + (wob((x, y, z)) * 0.003 * e if y > 0 else 0), z + wob((z, x, y)) * 0.004 * e))
        rows.append(row)
    def colour(r, c, p):
        f = 1 + 0.18 * wob(p * 0.7)
        return f, f, f
    grid(m, rows, paint, [i / n * length * 1.25 for i in range(n + 1)], [0.02, 0.5, 0.95, 0.9, 0.45, 0.05][:len(prof)] if m.fine else [0, .9, .8, 0], colour)


def walkway(m, length, y, z=-0.014, w=0.016):
    """Boards behind the breastwork, on posts"""
    if m.far: return
    m.box(length, 0.003, w, WOOD, 0, y, z, bottom=True)
    for i in range(3): m.bar(((i / 2 - 0.5) * length * 0.9, FOOT, z - w * 0.3), ((i / 2 - 0.5) * length * 0.9, y, z - w * 0.3), 0.0022, LOG, sides=5)


def thatched_guard(m, y, w=0.050, h=0.022, rise=0.026, paint=THATCH, rail=True, seed=3, posts=LOG):
    """Roof on posts for whoever keeps watch"""
    for a in (1, -1):
        for b in (1, -1): m.bar((a * w * 0.42, y - 0.004, b * w * 0.42), (a * w * 0.42, y + h, b * w * 0.42), 0.0021, posts, sides=5 if m.fine else 3)
    if rail and m.fine:
        q = w * 0.44
        for s in (1, -1):
            for t in (0, math.pi / 2):
                with m.at(turn=t): m.sheet(*([(-q * s, y, q * s), (q * s, y, q * s), (q * s, y + h * 0.48, q * s), (-q * s, y + h * 0.48, q * s)])); 
    thatch_round(m, w * 1.34, w * 1.34, y + h - 0.004, rise, sides=16, power=3.4, seed=seed, paint=paint, thick=0.008, bulge=0.02, moss=0.2)


def rail_box(m, y, w, h, paint=WATTLE):
    q = w / 2
    for t in range(4):
        with m.at(turn=t * math.pi / 2):
            m.sheet((-q, y, q), (q, y, q), (q, y + h, q), (-q, y + h, q), paint)
            if m.fine: m.sheet((q, y, q - 0.002), (-q, y, q - 0.002), (-q, y + h, q - 0.002), (q, y + h, q - 0.002), tinted(paint, 0.7, 0.7, 0.7))


def guard(m, y, w=0.050, h=0.024, rise=0.026, paint=THATCH, wall=WATTLE, seed=3):
    m.box(w * 0.98, 0.003, w * 0.98, WOOD, y=y, bottom=True)
    rail_box(m, y + 0.002, w * 0.92, h * 0.50, wall)
    for a in (1, -1):
        for b in (1, -1): m.bar((a * w * 0.44, y, b * w * 0.44), (a * w * 0.44, y + h, b * w * 0.44), 0.0020, LOG, sides=5 if m.fine else 3)
    thatch_round(m, w * 1.36, w * 1.36, y + h - 0.004, rise, sides=16, power=3.4, seed=seed, paint=paint, thick=0.008, bulge=0.02, moss=0.2, sooty=False)


def leaves(m, w, h, turn=1.0, paint=None, z=0.0):
    """Two doors of planks standing open inwards"""
    paint = paint or Paint("planks", (0.54, 0.42, 0.32))
    for s in (1, -1):
        c, d = math.cos(turn), math.sin(turn)
        q = [(s * w / 2, 0.0, z), (s * (w / 2 - w / 2 * c), 0.0, z - w / 2 * d), (s * (w / 2 - w / 2 * c), h, z - w / 2 * d), (s * w / 2, h, z)]
        uv = [(0, 0), (.05, 0), (.05, 1), (0, 1)]
        m.face(q, uv, paint); m.face(q[::-1], uv, paint)


# --- wood and earth: north and east of Europe, the steppe, both Americas, Polynesia, India ---

def palisade(m, h=0.082, mound=0.018, paint=STAKE, seed=1, rails=True, gap=1.0, r=0.0052, tall=0.07, grass=GRASSY, walk=True):
    bank(m, 0.2, mound, paint=grass, seed=seed)
    stakes(m, 0.2, h - mound * 0.3, 0.003, mound * 0.3, r, seed=seed, paint=paint, gap=gap, tall=tall)
    if not m.fine: return
    if rails:
        for y in (h * 0.44, h * 0.76): m.bar((-0.1, y, -0.0035), (0.1, y, -0.0035), 0.0019, LOG, sides=5)
    if walk: walkway(m, 0.2, h * 0.52)


def watch(m, h=0.106, paint=STAKE, roof=THATCH, seed=2, mound=0.016, grass=GRASSY):
    """Four trunks leaning together, cross braces, a platform with a breastwork of hurdles under thatch"""
    if m.fine: m.lathe([(0.062, -0.012), (0.046, mound * 0.6), (0.030, mound), (0, mound * 1.02)], 12, grass)
    lo, hi = 0.029, 0.021
    for a in (1, -1):
        for b in (1, -1): m.bar((a * lo, FOOT, b * lo), (a * hi, h, b * hi), 0.0042, paint, 0.0036, sides=6 if m.fine else 4)
    if m.fine:
        for t in range(4):
            with m.at(turn=t * math.pi / 2):
                m.bar((-lo * 0.96, 0.022, lo * 0.96), (hi, h * 0.86, hi + 0.001), 0.0019, LOG, sides=4)
                m.bar((-lo * 0.90, h * 0.42, lo * 0.88), (lo * 0.90, h * 0.42, lo * 0.88), 0.0019, LOG, sides=4)
        ladder(m, (0.0, 0.0, -0.046), (0.0, h + 0.006, -0.026), 0.011, 9)
    guard(m, h - 0.006, 0.056, 0.028, 0.032, roof, seed=seed)


def stake_gate(m, paint=STAKE, roof=THATCH, seed=5, bridge=True, skulls=False, grass=GRASSY):
    """Passage between two bastions of trunks, a guarded bridge over it"""
    for s in (1, -1):
        with m.at(s * 0.060, 0.0):
            for t in range(4):
                with m.at(turn=t * math.pi / 2):
                    with m.at(0, 0.024): stakes(m, 0.050, 0.098, 0, 0, 0.0058, seed=seed + t + (4 if s > 0 else 0), paint=paint, tall=0.03)
            m.box(0.046, 0.003, 0.046, WOOD, 0, 0.088, 0)
            with m.at(y=0.0): guard(m, 0.094, 0.052, 0.024, 0.030, roof, seed=seed + (3 if s > 0 else 0))
            if m.fine: m.lathe([(0.052, -0.012), (0.040, 0.008), (0.030, 0.013)], 12, grass)
    if bridge:
        m.box(0.074, 0.004, 0.030, WOOD, 0, 0.074, 0, bottom=True)
        with m.at(0, 0.014): stakes(m, 0.074, 0.022, 0, 0.076, 0.0042, seed=seed + 20, paint=paint, tall=0.05)
        if m.fine: m.bar((-0.036, 0.070, 0.016), (0.036, 0.070, 0.016), 0.0030, LOG, sides=6)
    leaves(m, 0.058, 0.062, 1.1, z=0.004)
    cloth_strip(m, 0.0, 0.072, 0.0195, 0.020, 0.030)


def cloth_strip(m, x, y, z, w, h, paint=CLOTH, turn=0.0):
    """Hanging with a border of the second colour; [y] is its upper edge"""
    with m.at(x, z, y, turn):
        m.face([(-w / 2, -h, 0.0025), (w / 2, -h, 0.0015), (w / 2, 0, 0), (-w / 2, 0, 0)], [(0, 0), (.04, 0), (.04, 1), (0, 1)], paint)
        m.face([(w / 2, -h, 0.0010), (-w / 2, -h, 0.0020), (-w / 2, 0, -0.0005), (w / 2, 0, -0.0005)], [(0, 0), (.04, 0), (.04, 1), (0, 1)], paint)
        if m.fine: m.face([(-w / 2, -h, 0.0030), (w / 2, -h, 0.0020), (w / 2, -h * 0.84, 0.0018), (-w / 2, -h * 0.84, 0.0026)], [(0, 0), (.04, 0), (.04, .2), (0, .2)], CLOTH2)


def shield(m, x, y, z, r=0.009, turn=0.0, k=0):
    if m.far: return
    with m.at(x, z, y, turn):
        sides = 12
        rim = [(math.sin(2 * math.pi * i / sides) * r, math.cos(2 * math.pi * i / sides) * r) for i in range(sides)]
        c = m.vertex((0, 0, 0.0035), (0, 0, 1), 0.05, 0.5, CLOTH if k % 2 == 0 else CLOTH2)
        ids = [m.vertex((px, py, 0.0012), (px / r * 0.5, py / r * 0.5, 0.7), 0.05 + px * 2, 0.5 + py * 20, CLOTH if k % 2 == 0 else CLOTH2) for px, py in rim]
        for i in range(sides): m.tri.append((c, ids[(i + 1) % sides], ids[i]))


for _c, _o in (("NorthEurope", {}), ("America", dict(paint=tinted(STAKE, 1.08, 1.02, 0.95))), ("Steppe", dict(h=0.066, seed=7, gap=1.0, grass=SOIL)), ("Oceania", dict(h=0.078, seed=9, tall=0.16, r=0.0046, grass=SOIL, paint=tinted(STAKE, 0.94, 0.90, 0.86)))):
    _n = "@0"
    _g = _o.get("grass", GRASSY)
    _p = _o.get("paint", STAKE)
    MODELS[f"{_c}/wall{_n}"] = functools.partial(palisade, **_o)
    MODELS[f"{_c}/tower{_n}"] = functools.partial(watch, paint=_p, grass=_g, roof=PANDANUS if _c == "Oceania" else THATCH)
    MODELS[f"{_c}/gate{_n}"] = functools.partial(stake_gate, paint=_p, grass=_g, roof=PANDANUS if _c == "Oceania" else THATCH)


@model("NorthAmerica/wall@0")
def crossed_palisade(m):
    """Two rows leaning against each other and a third between them, as the Haudenosaunee and Wendat built"""
    bank(m, 0.2, 0.012, out=0.030, inside=0.026, paint=SOIL, seed=12)
    bark = tinted(STAKE, 0.86, 0.80, 0.74)
    stakes(m, 0.2, 0.086, 0.016, 0, 0.0040, lean=-0.022, gap=1.25, seed=13, paint=bark)
    if m.fine:
        stakes(m, 0.2, 0.086, -0.016, 0, 0.0040, lean=0.022, gap=1.9, seed=14, paint=bark); stakes(m, 0.2, 0.070, 0, 0, 0.0036, gap=2.2, seed=15, paint=bark)
        for y, z in ((0.050, 0.006), (0.050, -0.006)): m.bar((-0.1, y, z), (0.1, y, z), 0.0017, LOG, sides=4)
        m.box(0.2, 0.0025, 0.014, BARK, 0, 0.060, -0.010, bottom=True)


MODELS["NorthAmerica/tower@0"] = functools.partial(watch, paint=tinted(STAKE, 0.86, 0.80, 0.74), roof=tinted(BARK, 1.1, 1.05, 1.0), grass=SOIL)
MODELS["NorthAmerica/gate@0"] = functools.partial(stake_gate, paint=tinted(STAKE, 0.86, 0.80, 0.74), roof=tinted(BARK, 1.1, 1.05, 1.0), grass=SOIL)


@model("EastEurope/wall@0")
def log_rampart(m, length=0.2, h=0.062):
    """Boxes of logs filled with earth, as at Biskupin: ends of the cross logs in the face, a breastwork of split trunks on top"""
    bank(m, length, 0.012, out=0.034, inside=0.030, top=0.044, paint=GRASSY, seed=16)
    for s in (1, -1):
        with m.at(0, s * 0.021, turn=0 if s > 0 else math.pi):
            if m.far: m.sheet((-length / 2, FOOT, 0), (length / 2, FOOT, 0), (length / 2, h, 0), (-length / 2, h, 0), LOG)
            else:
                n = 7
                r = h / n / 2
                for i in range(n):
                    f = m.rng.uniform(0.78, 1.18)
                    m.bar((-length / 2, r + 2 * r * i, 0), (length / 2, r + 2 * r * i, 0), r * 1.08, tinted(LOG, f, f, f), sides=6)
                    if i % 2 and s > 0:
                        for x in (-0.075, -0.025, 0.025, 0.075): m.bar((x, r + 2 * r * i, -0.004), (x, r + 2 * r * i, r + 0.008), r * 0.9, tinted(LOG, 1.5, 1.35, 1.2), sides=6)
    m.box(length, 0.003, 0.044, Paint("planks", (0.62, 0.52, 0.42)), 0, h - 0.002, 0)
    stakes(m, length, 0.026, 0.018, h, 0.0046, seed=17, tall=0.05)


@model("EastEurope/tower@0")
def log_tower(m, h=0.100):
    w = 0.060
    for a, b in (((-w / 2, w / 2), (w / 2, w / 2)), ((w / 2, -w / 2), (-w / 2, -w / 2)), ((w / 2, w / 2), (w / 2, -w / 2)), ((-w / 2, -w / 2), (-w / 2, w / 2))): log_wall(m, a, b, h, 11, ends=0.006)
    if m.fine:
        for t in range(4):
            with m.at(turn=t * math.pi / 2): window(m, 0, w / 2 + 0.004, h * 0.66, 0, 0.005, 0.012, LOG)
    guard(m, h, 0.070, 0.026, 0.034, THATCH, Paint("planks", (0.56, 0.46, 0.36)), seed=18)


@model("EastEurope/gate@0")
def log_gate(m):
    for s in (1, -1):
        with m.at(s * 0.062, 0): log_tower(m, 0.084)
    m.box(0.072, 0.005, 0.046, WOOD, 0, 0.072, 0, bottom=True)
    for s in (1, -1):
        with m.at(0, s * 0.021, turn=0 if s > 0 else math.pi): m.sheet((-0.034, 0.076, 0), (0.034, 0.076, 0), (0.034, 0.098, 0), (-0.034, 0.098, 0), Paint("planks", (0.56, 0.46, 0.36)))
    with m.at(0, 0): thatch_gable(m, 0.080, 0.064, 0.098, 0.030, seed=19, parts=4, thick=0.008)
    leaves(m, 0.062, 0.066, 1.1, z=0.006); cloth_strip(m, 0, 0.096, 0.0225, 0.020, 0.026)


@model("SouthAsia/wall@0")
def ganga_wall(m):
    """Rampart of beaten mud with a timber wall on it, three rails through its posts"""
    bank(m, 0.2, 0.030, out=0.036, inside=0.034, top=0.022, paint=Paint("dirt", (1.10, 0.84, 0.62)), seed=21)
    paint = Paint("planks", (0.66, 0.46, 0.32))
    stakes(m, 0.2, 0.060, 0.004, 0.026, 0.0050, seed=22, paint=paint, tall=0.02)
    if m.fine:
        for y in (0.042, 0.058, 0.074): m.bar((-0.1, y, 0.0095), (0.1, y, 0.0095), 0.0024, tinted(paint, 0.82, 0.78, 0.74), sides=6)
        for x in (-0.075, -0.025, 0.025, 0.075): m.box(0.008, 0.066, 0.008, tinted(paint, 0.9, 0.84, 0.8), x, 0.024, 0.008); m.lathe([(0.0050, 0.090), (0.0058, 0.093), (0, 0.098)], 7, tinted(paint, 1.1, 1.0, 0.9), x, 0, 0.008)


@model("SouthAsia/tower@0")
def ganga_tower(m):
    m.lathe([(0.052, FOOT), (0.048, 0.0), (0.042, 0.030), (0.034, 0.031)], 14, Paint("dirt", (1.10, 0.84, 0.62)))
    with m.at(y=0.022): watch(m, 0.088, Paint("planks", (0.66, 0.46, 0.32)), THATCH, 23, mound=0.0, grass=SOIL)


@model("SouthAsia/gate@0")
def torana(m):
    """Gate of two posts under three curved beams, as carved later in stone at Sanchi"""
    wood = Paint("planks", (0.72, 0.44, 0.28))
    for s in (1, -1):
        with m.at(s * 0.064, 0): ganga_tower(m)
        m.box(0.011, 0.120, 0.011, wood, s * 0.027, 0, 0.018, foot=FOOT)
        if m.fine: m.lathe([(0.0085, 0.066), (0.0100, 0.071), (0.0065, 0.078)], 8, tinted(wood, 1.15, 1.1, 1), s * 0.027, 0, 0.018)
    for k, y in enumerate((0.084, 0.099, 0.114)):
        w = 0.046 - k * 0.003
        pts = [(x / 6 * w, y + 0.0045 * math.cos(x / 6 * math.pi / 2) ** 1.0) for x in range(-6, 7, 2 if m.fine else 6)]
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]): m.bar((xa, ya, 0.018), (xb, yb, 0.018), 0.0036, wood, sides=6 if m.fine else 4)
        if m.fine:
            for s in (1, -1): m.lathe([(0.0052, -0.0030), (0.0052, 0.0030)], 8, tinted(wood, 1.2, 1.1, 1.0), s * (w + 0.001), y, 0.018)
    leaves(m, 0.046, 0.066, 1.15, wood, 0.0); cloth_strip(m, 0, 0.082, 0.0225, 0.018, 0.020)


# --- stone: the Mediterranean and the Andes, and plaster over stone in Mesoamerica ---

GREYSTONE = Paint("ashlar", (0.86, 0.80, 0.70))


def stone_wall_piece(m, paint, h=0.070, rows=4, size=0.030, t=0.036, parapet=None, seed=31, batter=0.05, skew=0.35):
    L = 0.1
    blocks(m, (-L, t / 2), (L, t / 2), 0.0, h, rows, paint, seed, batter, size, skew=skew)
    if m.fine: blocks(m, (L, -t / 2), (-L, -t / 2), 0.0, h, 3, paint, seed + 1, batter * 0.5, size * 1.2, skew=skew)
    else: m.sheet((L, FOOT, -t / 2), (-L, FOOT, -t / 2), (-L, h, -t / 2), (L, h, -t / 2), paint)
    m.sheet((-L, h, t / 2), (L, h, t / 2), (L, h, -t / 2), (-L, h, -t / 2), Paint("rubble", (0.90, 0.84, 0.74)))
    if parapet:
        p, ph, tooth = parapet
        with m.at(0, t / 2 - 0.005, h - 0.001):
            n = 1 if m.far else 10
            if tooth and m.fine:
                m.box(2 * L, ph * 0.55, 0.009, p, 0, 0, 0)
                for i in range(7): m.box(0.017, ph * 0.45, 0.009, tinted(p, *(3 * [1 + 0.05 * (-1) ** i])), ((i + 0.5) / 7 - 0.5) * 2 * L, ph * 0.55, 0)
            else: m.box(2 * L, ph, 0.009, p)


def stone_tower(m, paint, w=0.066, h=0.100, rows=6, size=0.030, seed=33, batter=0.05, top=None, skew=0.35):
    q = w / 2
    c = [(-q, q), (q, q), (q, -q), (-q, -q)]
    for i in range(4): blocks(m, c[i], c[(i + 1) % 4], 0.0, h, rows, paint, seed + i, batter, size, skew=skew, corners=True)
    m.cover(m.ring(w, w), h, Paint("rubble", (0.90, 0.84, 0.74)))


@model("Mediterranean/wall@0")
def cyclopean_wall(m): stone_wall_piece(m, GREYSTONE, 0.066, 4, 0.034, 0.040, (Paint("plaster", (0.92, 0.78, 0.60)), 0.020, True), 31)


@model("Mediterranean/tower@0")
def cyclopean_tower(m):
    stone_tower(m, GREYSTONE, 0.070, 0.082, 5, 0.034, 35)
    guard(m, 0.082, 0.064, 0.030, 0.030, THATCH, Paint("plaster", (0.92, 0.78, 0.60)), seed=36)


@model("Mediterranean/gate@0")
def lion_gate(m):
    """Posts and lintel of single stones between two bastions, a carved slab over the lintel"""
    for s in (1, -1):
        with m.at(s * 0.062, 0.006): stone_tower(m, GREYSTONE, 0.060, 0.098, 5, 0.034, 37 + s, batter=0.04)
        with m.at(s * 0.062, 0.006): m.box(0.060, 0.010, 0.060, Paint("plaster", (0.92, 0.78, 0.60)), 0, 0.097, 0) ; merlon_ring(m, 0, 0, 0.107, 0.060, Paint("plaster", (0.92, 0.78, 0.60)))
        m.box(0.010, 0.052, 0.026, tinted(GREYSTONE, 1.08, 1.06, 1.02), s * 0.024, 0, 0.000, foot=FOOT)
    m.box(0.066, 0.011, 0.030, tinted(GREYSTONE, 1.10, 1.08, 1.04), 0, 0.052, 0, bottom=True)
    m.box(0.064, 0.030, 0.022, GREYSTONE, 0, 0.063, -0.003)
    m.face([(-0.020, 0.0635, 0.0095), (0.020, 0.0635, 0.0095), (0.004, 0.090, 0.0095), (-0.004, 0.090, 0.0095)], [(0, 0), (.06, 0), (.035, .6), (.025, .6)], Paint("plaster", (0.96, 0.88, 0.74)))
    if m.fine:
        m.lathe([(0.0030, 0.066), (0.0024, 0.080), (0.0036, 0.083)], 8, GREYSTONE, 0, 0, 0.011)
        for s in (1, -1):       # two beasts, paws on the foot of the column
            m.bar((s * 0.013, 0.067, 0.0115), (s * 0.006, 0.079, 0.0115), 0.0024, Paint("plaster", (0.84, 0.72, 0.56)), 0.0020, sides=6); m.lathe([(0.0, 0.0775), (0.0024, 0.0800), (0.0, 0.0825)], 7, Paint("plaster", (0.84, 0.72, 0.56)), s * 0.0062, 0, 0.0125)
    leaves(m, 0.040, 0.050, 1.1, z=-0.006)


def merlon_ring(m, x, z, y, w, paint, h=0.010):
    if m.far: return
    with m.at(x, z, y):
        for t in range(4):
            with m.at(turn=t * math.pi / 2):
                for i in (-1, 0, 1): m.box(0.012, h, 0.007, paint, i * w * 0.34, 0, w / 2 - 0.0035)


POLYGON = Paint("ashlar", (0.74, 0.72, 0.69))


@model("Andes/wall@0")
def polygonal_wall(m): stone_wall_piece(m, POLYGON, 0.072, 3, 0.040, 0.034, None, 41, batter=0.11, skew=0.8)


@model("Andes/tower@0")
def polygonal_tower(m):
    stone_tower(m, POLYGON, 0.072, 0.082, 4, 0.038, 43, batter=0.10, skew=0.8)
    with m.at(y=0.082): wasi(m, 0.056, 0.046, 44, 0.024, 0.032)


@model("Andes/gate@0")
def trapezoid_gate(m):
    """Doorway narrower at the top with a double frame"""
    for s in (1, -1):
        with m.at(s * 0.060, 0): stone_tower(m, POLYGON, 0.062, 0.088, 4, 0.038, 46 + s, batter=0.10, skew=0.8)
    for s in (1, -1):
        q = [(s * 0.031, FOOT, 0.016), (s * 0.016, 0.056, 0.016), (s * 0.031, 0.056, 0.016)]
        m.face(q if s > 0 else q[::-1], [(0, 0), (.03, 1), (.0, 1)], POLYGON)
    m.box(0.066, 0.016, 0.040, tinted(POLYGON, 1.12, 1.10, 1.08), 0, 0.056, 0, bottom=True)
    with m.at(y=0.072): wasi(m, 0.090, 0.040, 48, 0.022, 0.034, doors=(-0.25, 0.25))
    cloth_strip(m, 0, 0.056, 0.021, 0.020, 0.018)


STUCCOED = Paint("plaster", (1.02, 0.96, 0.86))


@model("Mesoamerica/wall@0")
def stucco_wall(m):
    """Sloping foot of stone under lime plaster, a palisade on it"""
    L = 0.1
    for z0, z1, s in ((0.036, 0.018, 1), (-0.030, -0.014, -1)):
        q = [(-L * s, FOOT, z0 * 1.05), (L * s, FOOT, z0 * 1.05), (L * s, 0.040, z1), (-L * s, 0.040, z1)]
        m.sheet(*q, STUCCOED)
    m.sheet((-L, 0.040, 0.018), (L, 0.040, 0.018), (L, 0.040, -0.014), (-L, 0.040, -0.014), Paint("dirt", (1.2, 1.1, 0.95)))
    if m.fine:
        m.sheet((-L, 0.026, 0.0258), (L, 0.026, 0.0258), (L, 0.033, 0.0225), (-L, 0.033, 0.0225), Paint("plaster", (0.66, 0.24, 0.18))); m.box(0.2, 0.004, 0.006, tinted(STUCCOED, 1.02, 1, 1), 0, 0.038, 0.017)
    stakes(m, 0.2, 0.040, 0.008, 0.038, 0.0044, seed=51, paint=tinted(STAKE, 1.1, 1.0, 0.9), tall=0.06)
    if m.fine: m.bar((-L, 0.062, 0.0135), (L, 0.062, 0.0135), 0.0018, LOG, sides=4)


@model("Mesoamerica/tower@0")
def stucco_tower(m, h=0.072):
    for i, (w, y0, y1) in enumerate(((0.078, 0.0, h * 0.5), (0.062, h * 0.5, h))):
        o0, o1 = m.ring(w, w), m.ring(w * 0.90, w * 0.90)
        for k in range(4):
            a, b, c, d = o0[k], o0[(k + 1) % 4], o1[(k + 1) % 4], o1[k]
            m.sheet((a[0], FOOT if i == 0 else y0, a[1]), (b[0], FOOT if i == 0 else y0, b[1]), (c[0], y1, c[1]), (d[0], y1, d[1]), STUCCOED)
        m.cover(o1, y1, Paint("dirt", (1.2, 1.1, 0.95)))
        if m.fine: m.box(w * 0.915, 0.004, w * 0.915, Paint("plaster", (0.66, 0.24, 0.18)), 0, y1 - 0.006, 0)
    guard(m, h, 0.046, 0.026, 0.032, PALMTHATCH, seed=53)


@model("Mesoamerica/gate@0")
def stucco_gate(m):
    for s in (1, -1):
        with m.at(s * 0.064, 0): stucco_tower(m, 0.080)
    m.box(0.074, 0.012, 0.034, STUCCOED, 0, 0.056, 0, bottom=True); m.box(0.076, 0.004, 0.036, Paint("plaster", (0.66, 0.24, 0.18)), 0, 0.066, 0)
    leaves(m, 0.050, 0.054, 1.1, z=0.0); cloth_strip(m, 0, 0.058, 0.0185, 0.022, 0.020)


# --- mud: Egypt, the Near East, the Sahel; beaten earth in China ---

def mud_rampart(m, paint, h=0.078, t=0.040, batter=0.22, top="round", piers_at=0, seed=61, bands=0, length=0.2, wave=0.0015):
    """Thick wall whose foot spreads, softened by rain. [top]: round merlons, steps, or a plain breastwork"""
    n = 10 if m.fine else 1
    wob = Wobble(seed, 0.05)
    k = batter * h
    prof = [(t / 2 + k * 1.15, FOOT), (t / 2 + k, 0.0), (t / 2 + k * 0.55, h * 0.32), (t / 2 + k * 0.18, h * 0.72), (t / 2, h)] if m.fine else [(t / 2 + k, FOOT), (t / 2, h)]
    def colour(r, c, p):
        low = max(0, 1 - max(p[1], 0) / (h * 0.3))
        f = (1 + 0.10 * wob(p * 0.6)) * (1 - 0.18 * low)
        if bands and m.fine: f *= 1 + 0.07 * math.sin(p[1] * 2 * math.pi / (h / bands))
        return f, f * (1 - 0.02 * low), f * (1 - 0.05 * low)
    for s in (1, -1):
        rows = [[((i / n - 0.5) * length * s, y, s * (z + (wob(((i / n - 0.5) * s, y * 2, s)) * wave * math.sin(math.pi * i / n) if y > FOOT else 0))) for i in range(n + 1)] for z, y in (prof if s > 0 else [(z * 0.94, y if y < h * 0.9 else h - 0.010) for z, y in prof])]
        if bands and m.fine and s > 0:
            rows, ys = [], []
            for b in range(bands * 2 + 1):
                y = h * b / (bands * 2)
                z = t / 2 + k * (1 - y / h) + (0.0012 if b % 2 else 0)
                rows.append([((i / n - 0.5) * length, y if b else FOOT, z) for i in range(n + 1)])
        grid(m, rows, paint, [i / n * length * 1.25 for i in range(n + 1)], [min(1, max(0, r[0][1]) * 20 / 2.5) for r in rows], colour)
    m.sheet((-length / 2, h - 0.010, t / 2 - 0.008), (length / 2, h - 0.010, t / 2 - 0.008), (length / 2, h - 0.010, -t / 2), (-length / 2, h - 0.010, -t / 2), Paint("dirt", (1.12, 1.0, 0.84)))
    m.box(length, 0.012, 0.008, paint, 0, h - 0.010, t / 2 - 0.004)
    if m.fine:
        if top == "round":
            for i in range(8): half_round(m, ((i + 0.5) / 8 - 0.5) * length, h + 0.002, t / 2 - 0.004, 0.0098, 0.013, 0.007, paint)
        elif top == "steps":
            for i in range(6):
                x = ((i + 0.5) / 6 - 0.5) * length
                m.box(0.022, 0.006, 0.007, paint, x, h + 0.002, t / 2 - 0.004); m.box(0.012, 0.006, 0.007, paint, x, h + 0.008, t / 2 - 0.004)
        for i in range(piers_at):
            x = ((i + 0.5) / piers_at - 0.5) * length
            m.box(0.017, h * 0.97, 0.014, paint, x, 0, t / 2 + 0.004, foot=FOOT)


def half_round(m, x, y, z, r, h, t, paint):
    """Merlon with a round top"""
    pts = [(-r, 0)] + [(-r * math.cos(a), h - r + r * math.sin(a)) for a in (0, 0.79, 1.57, 2.36, 3.14)] + [(r, 0)]
    for s in (1, -1):
        q = [(x + px * s, y + py, z + s * t / 2) for px, py in pts]
        m.face(q[::-1], [(.3 + px * 1.2, py * 20) for px, py in pts][::-1], paint)
    for a, b in zip(pts, pts[1:]): m.face([(x + a[0], y + a[1], z - t / 2), (x + a[0], y + a[1], z + t / 2), (x + b[0], y + b[1], z + t / 2), (x + b[0], y + b[1], z - t / 2)][::1], [(0, 0), (.01, 0), (.01, .1), (0, .1)], tinted(paint, 1.05, 1.05, 1.05))


def mud_tower(m, paint, w=0.070, h=0.104, round_=False, top="round", seed=65, hat=None):
    with m.at(): level = mud_block(m, w, w, h, paint, power=2.0 if round_ else 9.0, seed=seed, batter=0.20, lip=0.007, sunk=0.012, beams=3 if not round_ else 0, sides=20)
    if not m.fine: return level
    if top == "round" and not round_:
        for t in range(4):
            with m.at(turn=t * math.pi / 2):
                for i in (-1, 0, 1): half_round(m, i * w * 0.30, h, w / 2 - 0.006, 0.0085, 0.012, 0.007, paint)
    for t in range(4):
        with m.at(turn=t * math.pi / 2): window(m, 0, w / 2 * (1.02 if round_ else 1.03), h * 0.66, 0, 0.007, 0.011, PALM)
    return level


@model("Egypt/wall@0")
def nile_wall(m): mud_rampart(m, tinted(EARTHEN, 1.06, 1.06, 1.06), 0.084, 0.044, 0.20, "round", 0, 61)


@model("Egypt/tower@0")
def nile_tower(m): mud_tower(m, tinted(EARTHEN, 1.06, 1.06, 1.06), 0.072, 0.108, seed=62)


@model("Egypt/gate@0")
def nile_gate(m):
    """Two blocks with sloping sides, a white door frame between them under a cavetto"""
    for s in (1, -1):
        with m.at(s * 0.062, 0): mud_tower(m, tinted(EARTHEN, 1.06, 1.06, 1.06), 0.064, 0.116, seed=63 + s)
        m.box(0.010, 0.066, 0.036, LIME, s * 0.026, 0, 0.004, foot=FOOT); cloth_strip(m, s * 0.062, 0.100, 0.0375, 0.016, 0.040)
    m.box(0.066, 0.012, 0.038, LIME, 0, 0.066, 0.004, bottom=True)
    if m.fine: m.box(0.070, 0.005, 0.044, tinted(LIME, 1.04, 1.03, 1.0), 0, 0.078, 0.005, bottom=True); m.box(0.064, 0.003, 0.039, Paint("plaster", (0.70, 0.30, 0.20)), 0, 0.0755, 0.004)
    leaves(m, 0.042, 0.064, 1.15, Paint("planks", (0.62, 0.42, 0.26)))


@model("NearEast/wall@0")
def tigris_wall(m): mud_rampart(m, BRICKY, 0.086, 0.040, 0.10, "steps", 3, 66)


@model("NearEast/tower@0")
def tigris_tower(m):
    level = mud_block(m, 0.074, 0.074, 0.112, BRICKY, power=12, seed=67, batter=0.07, lip=0.008, sunk=0.012, beams=0, sides=20)
    if not m.fine: return
    for t in range(4):
        with m.at(turn=t * math.pi / 2):
            piers(m, 0.072, 0.0375, 0.106, 3, BRICKY)
            for i in (-1, 0, 1): m.box(0.016, 0.006, 0.007, BRICKY, i * 0.024, 0.112, 0.033); m.box(0.009, 0.006, 0.007, BRICKY, i * 0.024, 0.118, 0.033)


@model("NearEast/gate@0")
def tigris_gate(m):
    for s in (1, -1):
        with m.at(s * 0.064, 0): tigris_tower(m)
        cloth_strip(m, s * 0.064, 0.092, 0.0415, 0.016, 0.036)
    m.arch(0.060, 0.092, 0.050, 0.038, 0.062, BRICKY, foot=FOOT)
    if m.fine:
        for i in range(4): m.box(0.010, 0.007, 0.007, BRICKY, (i - 1.5) * 0.015, 0.092, 0.021)
    leaves(m, 0.038, 0.050, 1.15)


@model("SubSaharan/wall@0")
def sahel_wall(m):
    mud_rampart(m, REDMUD, 0.074, 0.032, 0.26, "round", 0, 71)
    if m.fine:
        for i in range(5): m.bar((((i + 0.5) / 5 - 0.5) * 0.2, 0.050, 0.014), (((i + 0.5) / 5 - 0.5) * 0.2, 0.051, 0.030), 0.0014, LOG, sides=4)


@model("SubSaharan/tower@0")
def sahel_tower(m):
    """Cone of mud with rows of stakes, by which it is plastered anew after the rains"""
    wob = Wobble(72, 0.04)
    m.lathe([(0.046, FOOT), (0.043, 0.0), (0.037, 0.040), (0.030, 0.080), (0.021, 0.106), (0.008, 0.120), (0, 0.122)] if m.fine else [(0.043, FOOT), (0.030, 0.08), (0, 0.122)], 14, REDMUD)
    if m.fine:
        for k, y in enumerate((0.034, 0.058, 0.082)):
            r = (0.038, 0.0340, 0.0295)[k]
            for i in range(7):
                a = (i + 0.5 * (k % 2)) * 2 * math.pi / 7
                m.bar((math.sin(a) * r * 0.9, y, math.cos(a) * r * 0.9), (math.sin(a) * (r + 0.010), y + 0.001, math.cos(a) * (r + 0.010)), 0.0013, LOG, sides=4)
        m.lathe([(0.0035, 0.120), (0.0042, 0.125), (0, 0.130)], 7, CHALK)


@model("SubSaharan/gate@0")
def sahel_gate(m):
    for s in (1, -1):
        with m.at(s * 0.058, 0): sahel_tower(m)
    m.box(0.070, 0.018, 0.034, REDMUD, 0, 0.060, 0, bottom=True)
    if m.fine:
        for i in range(4): half_round(m, (i - 1.5) * 0.017, 0.078, 0.010, 0.0080, 0.014, 0.008, REDMUD)
        for i in range(5): m.bar(((i - 2) * 0.012, 0.059, -0.016), ((i - 2) * 0.012, 0.059, 0.022), 0.0016, LOG, sides=5)
    leaves(m, 0.044, 0.056, 1.1); cloth_strip(m, 0, 0.076, 0.0185, 0.022, 0.016)


HANGTU = Paint("plaster", (0.96, 0.80, 0.58))


@model("EastAsia/wall@0")
def hangtu_wall(m):
    """Earth beaten in layers between boards, broad at the foot"""
    mud_rampart(m, HANGTU, 0.074, 0.040, 0.34, "plain", 0, 75, bands=8)
    if m.fine:
        with m.at(0, 0.012): stakes(m, 0.2, 0.018, 0, 0.074, 0.0036, seed=76, tall=0.04, paint=tinted(STAKE, 1.0, 0.84, 0.72))


@model("EastAsia/tower@0")
def hangtu_tower(m):
    for w, y0, y1 in ((0.084, 0.0, 0.082),):
        o0, o1 = m.ring(w * 1.18, w * 1.18), m.ring(w * 0.86, w * 0.86)
        n = 8 if m.fine else 1
        for k in range(4):
            a, b, c, d = o0[k], o0[(k + 1) % 4], o1[(k + 1) % 4], o1[k]
            for i in range(n):
                t0, t1 = i / n, (i + 1) / n
                f = 1.05 if i % 2 else 0.93
                p = [(u[0] + (v[0] - u[0]) * t, y0 + (y1 - y0) * t, u[1] + (v[1] - u[1]) * t) for u, v, t in ((a, d, t0), (b, c, t0), (b, c, t1), (a, d, t1))]
                if i == 0: p[0] = (p[0][0], FOOT, p[0][2]); p[1] = (p[1][0], FOOT, p[1][2])
                m.sheet(*p, tinted(HANGTU, f, f, f))
        m.cover(o1, y1, Paint("dirt", (1.12, 1.0, 0.82)))
    guard(m, 0.082, 0.066, 0.032, 0.036, THATCH, Paint("planks", (0.62, 0.34, 0.24)), seed=77)


@model("EastAsia/gate@0")
def hangtu_gate(m):
    for s in (1, -1):
        with m.at(s * 0.062, 0):
            m.sheet(*[(x, FOOT if y == 0 else y, z) for x, y, z in ((-0.036, 0, 0.040), (0.036, 0, 0.040), (0.030, 0.076, 0.026), (-0.030, 0.076, 0.026))], HANGTU); m.sheet(*[(x, FOOT if y == 0 else y, z) for x, y, z in ((0.036, 0, -0.040), (-0.036, 0, -0.040), (-0.030, 0.076, -0.026), (0.030, 0.076, -0.026))], HANGTU)
            for q in (1, -1): m.sheet(*([(q * 0.036, FOOT, q * 0.040), (q * 0.036, FOOT, -q * 0.040), (q * 0.030, 0.076, -q * 0.026), (q * 0.030, 0.076, q * 0.026)]), HANGTU)
            m.cover(m.ring(0.060, 0.052), 0.076, Paint("dirt", (1.12, 1.0, 0.82)))
    m.box(0.070, 0.006, 0.052, WOOD, 0, 0.068, 0, bottom=True)
    with m.at(y=0.074): platform_house(m, 0.130, 0.042, 78, h=0.030, rise=0.040, lift=0.003, posts=6, wall=Paint("plaster", (0.98, 0.84, 0.64)), ground=False)
    leaves(m, 0.050, 0.064, 1.1, Paint("planks", (0.60, 0.26, 0.18))); cloth_strip(m, 0, 0.072, 0.0275, 0.020, 0.024)


# --- seats of power ---

def standard(m, x, z, h=0.090, w=0.018, kind="cloth"):
    """Pole with a long hanging of the nation's cloth"""
    m.bar((x, FOOT if m.fine else 0, z), (x, h, z), 0.0019, LOG, 0.0014, sides=5 if m.fine else 3)
    if m.fine: m.bar((x - 0.002, h * 0.955, z + 0.001), (x + w + 0.002, h * 0.955, z + 0.001), 0.0010, LOG, sides=3); m.lathe([(0, h - 0.001), (0.0030, h + 0.002), (0, h + 0.007)], 6, Paint("metal", (0.80, 0.62, 0.30)), x, 0, z)
    cloth_strip(m, x + w / 2 + 0.001, h * 0.95, z + 0.0015, w, h * 0.48)


def red_column(m, x, z, y, h, r=0.0050, paint=Paint("plaster", (0.66, 0.22, 0.16))):
    """Minoan and Mycenaean: thicker above than below, a black cushion on top"""
    m.lathe([(r * 1.3, y), (r * 1.3, y + 0.002), (r * 0.78, y + 0.0025), (r, y + h * 0.86), (r * 1.45, y + h * 0.90), (r * 1.45, y + h * 0.95)], 9 if m.fine else 5, paint, x, 0, z)
    m.box(r * 3.0, h * 0.05, r * 3.0, Paint("plaster", (0.20, 0.20, 0.24)), x, y + h * 0.95, z)


@model("Mediterranean/palace@0")
def megaron_palace(m):
    """Hall with a porch of two columns at the back of a court, lower wings with flat roofs at its sides, on a terrace of great stones"""
    for a, b in (((-0.200, 0.150), (0.200, 0.150)), ((0.200, 0.150), (0.200, -0.160)), ((-0.200, -0.160), (-0.200, 0.150))): blocks(m, a, b, 0.0, 0.020, 1, GREYSTONE, 81, 0.05, 0.036)
    if m.fine: blocks(m, (0.200, -0.160), (-0.200, -0.160), 0.0, 0.020, 1, GREYSTONE, 82, 0.05, 0.040)
    m.cover(m.ring(0.400, 0.310, 0, -0.005), 0.020, Paint("paving", (0.84, 0.74, 0.60)))
    m.stairs(0.090, 0, 0, 0.020, 0.178, 0.150, Paint("ashlar", (1.0, 0.94, 0.84)), 3)
    with m.at(y=0.020):
        white, band = Paint("plaster", (0.98, 0.86, 0.70)), Paint("plaster", (0.70, 0.30, 0.20))
        with m.at(0, -0.052):
            w, d, h, rise = 0.130, 0.170, 0.064, 0.058
            front = 0.036
            with m.at(0, -front / 2): m.walls(m.ring(w, d - front), 0, h, white)
            for s in (1, -1): m.box(0.010, h, front, white, s * (w / 2 - 0.005), 0, d / 2 - front / 2)
            if m.fine: m.box(w + 0.003, 0.016, d - front + 0.003, band, 0, 0, -front / 2); m.box(w * 0.99, 0.005, 0.003, Paint("plaster", (0.28, 0.40, 0.52)), 0, h * 0.60, d / 2 - front + 0.001)
            for s in (1, -1): red_column(m, s * 0.022, d / 2 - 0.005, 0, h, 0.0058)
            m.box(w + 0.006, 0.008, 0.012, Paint("planks", (0.62, 0.30, 0.20)), 0, h, d / 2 - 0.005, bottom=True)
            with m.at(turn=-math.pi / 2):
                thatch_gable(m, d + 0.022, w * 1.26, h + 0.002, rise + 0.006, seed=83, parts=8, thick=0.012, moss=0.15, flare=0.003)
                for x in (d / 2 - 0.004, -d / 2 + 0.002): gable_wall(m, d, w, h + 0.006, rise * 0.90, white, x)
                ridge_sticks(m, d, h + rise + 0.006, 13, 0.016)
            if m.fine:      # boards along the gable in the nation's colour
                for s in (1, -1): m.bar((s * w * 0.635, h + 0.000, d / 2 + 0.013), (0, h + rise + 0.008, d / 2 + 0.013), 0.0026, PAINTED, sides=4)
                for k in (-1, 1): shield(m, k * 0.022, h + 0.018, d / 2 + 0.002, 0.0075, k=(k + 1) // 2)
                shield(m, 0, h + 0.030, d / 2 + 0.002, 0.0085)
            door(m, 0, d / 2 - front, 0, 0.030, 0.042, frame=Paint("planks", (0.62, 0.30, 0.20)), leaf=WOOD)
        for s, x in ((1, 0.128), (-1, -0.128)):
            top = mud_block(m, 0.100, 0.120, 0.044, white, x, -0.078, seed=84 + s, power=14, beams=6, sunk=0.006, lip=0.006)
            for z in (-0.052, -0.026): door(m, x - s * 0.0515, z, -s * math.pi / 2, 0.016, 0.028)
            mud_block(m, 0.044, 0.050, 0.030, white, x + s * 0.016, -0.104, top, seed=86 + s, power=12, lip=0.004, sunk=0.005)
            # covered walk along the court
            for z in (0.006, 0.040, 0.074, 0.108): red_column(m, x - s * 0.018, z, 0, 0.032, 0.0036)
            m.box(0.036, 0.005, 0.124, white, x + s * 0.002, 0.032, 0.060, bottom=True, top=Paint("dirt", (1.1, 1.0, 0.86)))
            m.box(0.006, 0.032, 0.124, white, x + s * 0.018, 0, 0.060)
        # altar of the court, jars
        m.lathe([(0.017, 0), (0.017, 0.006), (0.014, 0.008), (0.014, 0.011)], 12, GREYSTONE, 0, 0, 0.082)
        if m.fine: m.disc(0.011, 0.0115, ASH, 9, 0, 0.082)
        for x, z, h in ((0.060, 0.046, 0.022), (0.072, 0.050, 0.018), (-0.062, 0.046, 0.022)): jar(m, x, z, h)
    for s in (1, -1): standard(m, s * 0.060, 0.166, 0.100)


@model("NorthEurope/palace@0")
def mead_hall(m):
    """Long hall with bowed sides, its gables boarded and painted, shields along the eaves, and the round houses of the household"""
    with m.at(0, -0.040):
        w, d, h, rise = 0.300, 0.104, 0.044, 0.086
        oak = Paint("planks", (0.60, 0.48, 0.36))
        n = 9 if m.fine else 2
        bow = lambda x: d / 2 * (1 - 0.16 * (x / (w / 2)) ** 2)
        for s in (1, -1):
            pts = [((i / n - 0.5) * w * s) for i in range(n + 1)]
            grid(m, [[(x, y, s * bow(x)) for x in pts] for y in (FOOT, h)], oak, [i / n * w * 1.25 for i in range(n + 1)], [0, 1])
            if m.fine:
                for i in range(10):     # raking posts that carry the thrust of the roof
                    x = ((i + 0.5) / 10 - 0.5) * w
                    m.bar((x, FOOT, s * (bow(x) + 0.020)), (x, h * 0.96, s * (bow(x) + 0.002)), 0.0024, LOG, sides=5)
        for s in (1, -1):
            e = bow(w / 2)
            m.face([(s * w / 2, FOOT, s * e), (s * w / 2, FOOT, -s * e), (s * w / 2, h, -s * e), (s * w / 2, h + rise * 0.93, 0), (s * w / 2, h, s * e)], [(0, 0), (.14, 0), (.14, .5), (.07, 1), (0, .5)], oak)
            door(m, s * w / 2, 0, s * math.pi / 2, 0.026, 0.036, leaf=WOOD)
        bowed_thatch(m, w + 0.028, d * 1.30, h - 0.006, rise + 0.012, 87)
        ridge_sticks(m, w, h + rise + 0.008, 21, 0.017)
        if m.fine:
            for s in (1, -1):
                for q in (1, -1): m.bar((s * (w / 2 + 0.017), h - 0.002, q * d * 0.55), (s * (w / 2 + 0.020), h + rise + 0.026, -q * 0.012), 0.0030, PAINTED, 0.0022, sides=4)
        # porch in the middle of the long side
        with m.at(0, d / 2 + 0.020):
            for q in (1, -1): m.sheet(*([(q * 0.022, FOOT, 0.018), (q * 0.022, FOOT, -0.02), (q * 0.022, 0.036, -0.02), (q * 0.022, 0.036, 0.018)] if q > 0 else [(q * 0.022, FOOT, -0.02), (q * 0.022, FOOT, 0.018), (q * 0.022, 0.036, 0.018), (q * 0.022, 0.036, -0.02)]), oak)
            m.sheet((-0.022, FOOT, 0.018), (0.022, FOOT, 0.018), (0.022, 0.036, 0.018), (-0.022, 0.036, 0.018), oak)
            door(m, 0, 0.018, 0, 0.026, 0.033, leaf=WOOD)
            thatch_gable_small(m, 0.066, 0.062, 0.034, 0.040, 88)
            if m.fine:
                for q in (1, -1): m.bar((q * 0.034, 0.032, 0.033), (-q * 0.005, 0.084, 0.034), 0.0022, PAINTED, 0.0017, sides=4)
        for i in range(10):
            x = ((i + 0.5) / 10 - 0.5) * w * 0.94
            if abs(x) > 0.030: shield(m, x, h * 0.62, bow(x) + 0.022, 0.0100, k=i)
    for x, z, r, s in ((-0.140, 0.086, 0.040, 89), (0.146, 0.080, 0.034, 90)):
        with m.at(x, z): roundhouse(m, r, s)
    hearth(m, -0.052, 0.096, 0.013); woodpile(m, 0.064, 0.060, 0.1, 0.044)
    for s in (1, -1): standard(m, s * 0.050 - 0.009, 0.150, 0.100)


def bowed_thatch(m, w, d, eave, rise, seed):
    """Like a boat turned over: highest and broadest in the middle"""
    if m.far: return thatch_gable(m, w, d * 0.94, eave, rise, seed=seed)
    parts, ts = 12, [0.0, 0.3, 0.62, 0.9, 1.0]
    wob, fine = Wobble(seed, 0.035), Wobble(seed + 9, 0.01)
    def point(i, side, t, drop=0.0):
        k = i / parts * 2 - 1
        y = eave + rise * (1 - 0.10 * k * k) * (t + 0.06 * math.sin(math.pi * t)) - drop
        x, z = k * w / 2, side * d / 2 * (1 - 0.16 * k * k) * (1 - t)
        return x, y + wob((x, y, z)) * 0.0024 + (fine((x, 0, z)) * 0.002 if t < .01 else 0), z
    def colour(r, c, p):
        f = (1 + 0.16 * wob(p * 0.8) + 0.08 * fine(p)) * (0.55 if r < 2 else 0.88 if r == 2 else 1)
        g = 0.7 * max(0.0, wob(p * 0.5 + 3) + 0.25)
        return f * (1 - 0.3 * g), f, f * (1 - 0.34 * g)
    for side in (1, -1):
        order = range(parts + 1) if side > 0 else range(parts, -1, -1)
        rows = [[(x, y, z * 0.86) for x, y, z in (point(i, side, 0, 0.011) for i in order)], [point(i, side, 0, 0.013) for i in order], [(x, y, z * 1.015) for x, y, z in (point(i, side, 0, 0.005) for i in order)]] + [[point(i, side, t) for i in order] for t in ts]
        grid(m, rows, THATCH, [i / parts * w * 2.5 for i in range(parts + 1)], [0, .02, .06] + [.1 + .88 * t for t in ts], colour)
    for end in (0, parts):
        outer = [point(end, 1, t) for t in ts] + [point(end, -1, t) for t in reversed(ts[:-1])]
        inner = [(x, y - 0.013, z) for x, y, z in outer]
        grid(m, [inner, outer] if end else [inner[::-1], outer[::-1]], tinted(THATCH, 0.8, 0.78, 0.74), [i * 0.02 for i in range(len(outer))], [0, .12])


@model("EastEurope/palace@0")
def log_palace(m):
    """Hall of logs on a cellar, joined to a tower; carved posts and boards, stores and a well within a fence"""
    with m.at(-0.030, -0.052):
        log_house(m, 0.190, 0.096, 91, h=0.062, rise=0.064, roof="planks")
        if m.fine:
            for x in (-0.066, -0.040, 0.066): window(m, x, 0.0525, 0.034, 0, 0.013, 0.012, PAINTED)
        # stairs under a roof up to the door
        m.stairs(0.030, 0.0228, 0, 0.018, 0.086, 0.052, WOOD, 4)
        porch_posts(m, [(0.004, 0.084), (0.042, 0.084)], 0.050, 0.0028, PAINTED)
        with m.at(0.0228, 0.068): thatch_gable_small(m, 0.056, 0.044, 0.050, 0.030, 92, Paint("shingles", (0.84, 0.79, 0.71)))
        if m.fine:
            for s in (1, -1):
                for q in (1, -1): m.bar((s * 0.108, 0.058, q * 0.062), (s * 0.110, 0.136, -q * 0.010), 0.0028, PAINTED, 0.0020, sides=4)
    with m.at(0.116, -0.052):
        w = 0.070
        for a, b in (((-w / 2, w / 2), (w / 2, w / 2)), ((w / 2, -w / 2), (-w / 2, -w / 2)), ((w / 2, w / 2), (w / 2, -w / 2)), ((-w / 2, -w / 2), (-w / 2, w / 2))): log_wall(m, a, b, 0.110, 12)
        for t in range(4):
            with m.at(turn=t * math.pi / 2): window(m, 0, w / 2 + 0.004, 0.078, 0, 0.012, 0.014, PAINTED)
        m.hip(w, w, 0.110, 0.062, Paint("shingles", (0.84, 0.79, 0.71)), 0.014)
        if m.fine: m.lathe([(0.0030, 0.170), (0.0042, 0.178), (0.0016, 0.186), (0, 0.192)], 7, PAINTED)
    stilts_store(m, -0.150, 0.062, 0.050, 0.040, wall=LOG, seed=93, turn=0.5)
    with m.at(0.120, 0.062): log_house(m, 0.070, 0.052, 94, roof="thatch")
    for x, h in ((-0.070, 0.050), (-0.056, 0.060), (-0.042, 0.048)):     # carved idols in a row
        if m.fine: m.lathe([(0.0046, FOOT), (0.0042, h * 0.62), (0.0056, h * 0.70), (0.0040, h * 0.80), (0.0054, h * 0.88), (0.0058, h * 0.96), (0, h)], 7, tinted(LOG, 1.25, 1.15, 1.0), x, 0, 0.096)
    hearth(m, 0.024, 0.090, 0.011); woodpile(m, 0.064, 0.022, 0, 0.040)
    rail_fence(m, [(-0.200, 0.020), (-0.196, 0.120), (-0.110, 0.150), (-0.040, 0.156)], 0.026); rail_fence(m, [(0.040, 0.156), (0.130, 0.146), (0.190, 0.100)], 0.026)
    for s in (1, -1): standard(m, s * 0.040 - 0.009, 0.158, 0.100)


def lotus(m, x, z, h, r=0.0046, y=0.0):
    white = Paint("plaster", (1.02, 0.96, 0.84))
    m.lathe([(r * 1.5, y), (r * 1.5, y + 0.002), (r * 0.94, y + 0.0025), (r, y + h * 0.12), (r * 0.82, y + h * 0.74)], 9 if m.fine else 5, white, x, 0, z)
    m.lathe([(r * 0.86, y + h * 0.74), (r * 1.75, y + h * 0.90), (r * 1.55, y + h * 0.95)], 9 if m.fine else 5, Paint("plaster", (0.34, 0.50, 0.42)), x, 0, z)
    m.box(r * 2.0, h * 0.05, r * 2.0, white, x, y + h * 0.95, z)


@model("Egypt/palace@0")
def great_house(m):
    """White walls with niches from the ground to the top, a porch of plant columns with the window of appearance over it, a court with a pool"""
    def niched(w, d, h, x, z, seed, count):
        top = mud_block(m, w, d, h, LIME, x, z, seed=seed, power=16, batter=0.05, sunk=0.008, lip=0.007)
        if m.fine:
            with m.at(x, z):
                piers(m, w * 0.95, d / 2 + 0.0015, h * 1.02, count, LIME)
                for i in range(count - 1):
                    px = ((i + 1) / count - 0.5) * w * 0.95
                    m.sheet((px - 0.0022, 0.004, d / 2 + 0.0016), (px + 0.0022, 0.004, d / 2 + 0.0016), (px + 0.0022, h * 0.80, d / 2 + 0.0012), (px - 0.0022, h * 0.80, d / 2 + 0.0012), Paint("plaster", (0.70, 0.34, 0.22)) if i % 2 else Paint("plaster", (0.34, 0.50, 0.52)))
                round_band(m, w * 1.012, d * 1.016, h - 0.003, h + 0.003, tinted(LIME, 1.03, 1.02, 1.0), 16)
        return top
    main = niched(0.220, 0.096, 0.072, 0, -0.086, 101, 12)
    upper = mud_block(m, 0.110, 0.066, 0.046, LIME, 0, -0.092, main, seed=102, power=14, beams=5, lip=0.006, sunk=0.007)
    if m.fine: awning(m, 0.0, -0.092, upper, 0.064, 0.040, 0.024, CLOTH); awning(m, -0.082, -0.086, main, 0.040, 0.050, 0.022); awning(m, 0.082, -0.086, main, 0.040, 0.050, 0.022)
    door(m, 0, -0.0585, 0, 0.022, 0.030, y=main, frame=Paint("planks", (0.70, 0.34, 0.20)), sill=False)
    # porch
    for x in (-0.062, -0.037, -0.013, 0.013, 0.037, 0.062): lotus(m, x, -0.008, 0.050, 0.0046)
    m.box(0.142, 0.008, 0.042, LIME, 0, 0.050, -0.022, bottom=True, top=Paint("dirt", (1.16, 1.06, 0.90)))
    if m.fine: m.box(0.146, 0.005, 0.046, tinted(LIME, 1.04, 1.03, 1.0), 0, 0.058, -0.022, bottom=True); m.box(0.1425, 0.0025, 0.0425, Paint("plaster", (0.70, 0.34, 0.22)), 0, 0.0545, -0.022)
    door(m, 0, -0.0365, 0, 0.026, 0.040, frame=Paint("planks", (0.70, 0.34, 0.20)), leaf=WOOD)
    for s in (1, -1):
        mud_block(m, 0.050, 0.136, 0.042, LIME, s * 0.172, -0.064, seed=103 + s, power=14, beams=0); mud_block(m, 0.050, 0.060, 0.032, EARTHEN, s * 0.172, 0.040, seed=105 + s, power=12, beams=0)
        for z in (-0.110, -0.064, -0.018): door(m, s * 0.1465, z, -s * math.pi / 2, 0.015, 0.027)
        mud_wall(m, [(s * 0.196, 0.066), (s * 0.196, 0.150), (s * 0.036, 0.150)], 0.030, LIME, 0.010)
        mud_block(m, 0.026, 0.026, 0.056, LIME, s * 0.032, 0.150, seed=107 + s, power=12, batter=0.14, lip=0.004, sunk=0.004)
        m.bar((s * 0.052, FOOT, 0.160), (s * 0.052, 0.120, 0.160), 0.0022, PALM, 0.0016, sides=5); cloth_strip(m, s * 0.052 + 0.010, 0.118, 0.1605, 0.018, 0.026)      # masts with pennants
    m.box(0.040, 0.008, 0.028, LIME, 0, 0.050, 0.150, bottom=True)
    m.box(0.064, 0.005, 0.038, Paint("ashlar", (1.06, 1.0, 0.88)), -0.094, 0, 0.096, foot=FOOT, top=Paint("pool", (0.94, 1.0, 1.0)))
    for x, z in ((0.084, 0.070), (0.096, 0.076), (0.090, 0.084)): jar(m, x, z, 0.018)
    for i in range(3):
        for k in range(2): m.lathe([(0.0115, FOOT), (0.012, 0.009), (0.009, 0.022), (0.004, 0.030), (0, 0.031)], 10, EARTHEN, 0.092 + i * 0.026, 0, 0.112 + k * 0.022) if m.fine else None


@model("NearEast/palace@0")
def terrace_palace(m):
    """On a terrace of mud brick with sloping sides, walls in piers and niches, a front of half columns set with coloured cones, as at Uruk"""
    clay = Paint("plaster", (0.98, 0.82, 0.60))
    w, d, t = 0.400, 0.300, 0.040
    o0, o1 = m.ring(w * 1.05, d * 1.06), m.ring(w * 0.985, d * 0.985)
    for k in range(4):
        a, b, c, e = o0[k], o0[(k + 1) % 4], o1[(k + 1) % 4], o1[k]
        m.sheet((a[0], FOOT, a[1]), (b[0], FOOT, b[1]), (c[0], t, c[1]), (e[0], t, e[1]), BRICKY)
    m.cover(o1, t, Paint("dirt", (1.14, 1.0, 0.82)))
    if m.fine:
        for k in range(15):
            x = ((k + 0.5) / 15 - 0.5) * w
            if abs(x) > 0.048: m.box(0.012, t * 0.98, 0.010, BRICKY, x, 0, d / 2 + 0.001, foot=FOOT)
    m.stairs(0.074, 0, 0, t, d / 2 + 0.046, d / 2 - 0.006, clay, 7)
    for s in (1, -1): m.sheet(*([(0.037, FOOT, d / 2 + 0.046), (0.037, FOOT, d / 2 - 0.01), (0.037, t, d / 2 - 0.006), (0.037, 0.005, d / 2 + 0.046)] if s > 0 else [(-0.037, FOOT, d / 2 - 0.01), (-0.037, FOOT, d / 2 + 0.046), (-0.037, 0.005, d / 2 + 0.046), (-0.037, t, d / 2 - 0.006)]), BRICKY)
    with m.at(y=t):
        def block(bw, bd, h, x, z, seed, n, paint=clay, y=0.0):
            top = mud_block(m, bw, bd, h, paint, x, z, y, seed=seed, power=18, batter=0.02, lip=0.007, sunk=0.008)
            if m.fine:
                with m.at(x, z, y):
                    piers(m, bw * 0.96, bd / 2 + 0.001, h * 1.04, n, paint)
                    for k in range(n): m.box(0.010, 0.006, 0.006, paint, ((k + 0.5) / n - 0.5) * bw * 0.96, h, bd / 2 - 0.004)
            return top
        hall = block(0.190, 0.100, 0.074, 0, -0.076, 111, 10)
        block(0.100, 0.064, 0.038, 0, -0.084, 112, 6, clay, hall)
        for s in (1, -1):
            block(0.072, 0.150, 0.050, s * 0.146, -0.052, 113 + s, 4)
            cloth_strip(m, s * 0.058, 0.064, -0.0215, 0.018, 0.042)
        # half columns with a net of red, white and black clay cones
        if m.fine:
            for k in range(8):
                x = (k - 3.5) * 0.0135
                if abs(x) < 0.013: continue
                for q in range(6): m.lathe([(0.0058, q * 0.0072), (0.0058, (q + 1) * 0.0072)], 7, Paint("plaster", ((0.68, 0.28, 0.20), (0.98, 0.92, 0.82), (0.24, 0.22, 0.24))[(q + k) % 3]), x, 0, -0.0245)
        door(m, 0, -0.0250, 0, 0.022, 0.042, frame=CLAY, leaf=WOOD)
        awning(m, 0.146, -0.052, 0.042, 0.040, 0.060, 0.024, CLOTH); awning(m, -0.146, -0.052, 0.042, 0.040, 0.060, 0.024)
        m.box(0.034, 0.014, 0.022, clay, 0, 0, 0.052); m.box(0.028, 0.004, 0.016, ASH, 0, 0.0135, 0.052)
        for x in (-0.060, -0.050, 0.056): jar(m, x, 0.030, 0.020)
        if m.fine:
            for s in (1, -1): mud_wall(m, [(s * 0.040, 0.140), (s * 0.190, 0.140)], 0.014, clay, 0.008)
    for s in (1, -1): standard(m, s * 0.056 - 0.009, 0.196, 0.104)


@model("EastAsia/palace@0")
def erlitou_palace(m):
    """Great hall at the back of a court of beaten earth, galleries all around it and a gate in the middle of the south, as at Erlitou"""
    earth = Paint("dirt", (1.14, 0.98, 0.76))
    m.box(0.400, 0.016, 0.330, earth, 0, 0, 0.0, foot=FOOT)
    red = Paint("planks", (0.58, 0.24, 0.17))
    with m.at(0, -0.086, 0.014):
        w, d, lift, h = 0.220, 0.092, 0.016, 0.050
        m.box(w + 0.044, lift, d + 0.040, tinted(earth, 1.04, 1.03, 1.0))
        with m.at(y=lift):
            m.walls(m.ring(w * 0.84, d * 0.66), 0, h + 0.030, Paint("plaster", (1.0, 0.90, 0.74)))
            n = 9 if m.fine else 4
            for s in (1, -1):
                for i in range(n): m.bar(((i / (n - 1) - 0.5) * w, 0, s * d / 2), ((i / (n - 1) - 0.5) * w, h, s * d / 2), 0.0032, red, sides=7 if m.fine else 4)
            if m.fine:
                for s in (1, -1): m.bar((s * w / 2, 0, 0), (s * w / 2, h, 0), 0.0032, red, sides=7); m.bar((-w / 2 - 0.006, h - 0.001, s * d / 2), (w / 2 + 0.006, h - 0.001, s * d / 2), 0.0028, PAINTED, sides=5)
            # two roofs, one over the other
            skirt(m, w + 0.048, d + 0.050, w * 0.86, d * 0.68, h - 0.003, 0.022, 121)
            thatch_round(m, w * 1.02, d * 1.16, h + 0.030, 0.066, ridge=w * 0.60, sides=26, power=7, seed=122, bulge=-0.05, thick=0.012, moss=0.1, steps=6, sooty=False)
            m.bar((-w * 0.33, h + 0.096, 0), (w * 0.33, h + 0.096, 0), 0.0050, tinted(THATCH, 0.66, 0.62, 0.56), sides=7)
            if m.fine:
                for s in (1, -1):
                    for q in (1, -1): m.bar((s * w * 0.31, h + 0.090, q * 0.006), (s * w * 0.36, h + 0.120, -q * 0.008), 0.0022, PAINTED, 0.0016, sides=4)
            for x in (-0.050, 0.0, 0.050): door(m, x, d * 0.33 + 0.0005, 0, 0.022, 0.040, frame=red, leaf=None)
        m.stairs(0.030, -0.050, 0.0, lift, d / 2 + 0.040, d / 2 + 0.018, Paint("rubble", (0.96, 0.90, 0.80)), 3); m.stairs(0.030, 0.050, 0.0, lift, d / 2 + 0.040, d / 2 + 0.018, Paint("rubble", (0.96, 0.90, 0.80)), 3)
    with m.at(y=0.014):
        for s in (1, -1):
            gallery(m, s * 0.178, 0.030, 0.240, math.pi / 2, -s, red, 123 + s)
            gallery(m, s * 0.112, 0.144, 0.128, 0.0, -1, red, 125 + s)
        with m.at(0, 0.146): 
            for s in (1, -1):
                m.box(0.020, 0.040, 0.030, Paint("plaster", (1.0, 0.90, 0.74)), s * 0.034, 0, 0)
            thatch_round(m, 0.116, 0.060, 0.038, 0.034, ridge=0.060, sides=18, power=6, seed=127, bulge=-0.03, thick=0.009, moss=0.1, sooty=False); leaves(m, 0.046, 0.036, 1.0, red)
        for s in (1, -1):       # bronze tripods in the court
            if m.fine: m.lathe([(0.0065, 0.010), (0.0090, 0.013), (0.0090, 0.022), (0.0100, 0.023)], 9, Paint("metal", (0.42, 0.52, 0.42)), s * 0.070, 0, 0.040); [m.bar((s * 0.070 + math.sin(a) * 0.006, 0, 0.040 + math.cos(a) * 0.006), (s * 0.070 + math.sin(a) * 0.006, 0.012, 0.040 + math.cos(a) * 0.006), 0.0014, Paint("metal", (0.42, 0.52, 0.42)), sides=4) for a in (0, 2.1, 4.2)]
    for s in (1, -1): standard(m, s * 0.072 - 0.009, 0.180, 0.104)


def skirt(m, w0, d0, w1, d1, y, rise, seed):
    """Lower roof around a hall"""
    o0, o1 = outline(w0, d0, 24 if m.fine else 8, 9), outline(w1, d1, 24 if m.fine else 8, 9)
    wob = Wobble(seed, 0.03)
    rows = [[(a[0] * k0 + (b[0] - a[0] * 1.0) * t, yy + wob((a[0], t, a[1])) * 0.0015, a[1] * k0 + (b[1] - a[1]) * t) for a, b in zip(o0, o1)] for t, yy, k0 in ((0.12, y - 0.006, 1.0), (0.0, y - 0.009, 1.0), (0.0, y, 1.0), (0.5, y + rise * 0.46, 1.0), (1.0, y + rise, 1.0))]
    grid(m, rows, THATCH, [u * 2 for u in around(o0)], [0, 0.03, 0.1, 0.5, 0.9], lambda r, c, p: (0.55,) * 3 if r < 2 else (1 + 0.12 * wob(p),) * 3, wrap=True)


def gallery(m, x, z, length, turn, side, post, seed):
    """Lean-to along a wall, open to the court"""
    with m.at(x, z, 0, turn):
        s = side
        m.box(length, 0.032, 0.005, Paint("plaster", (1.0, 0.90, 0.74)), 0, 0, -s * 0.014)
        n = max(2, int(length / (0.028 if m.fine else 0.08)))
        for i in range(n): m.bar((((i + 0.5) / n - 0.5) * length, 0, s * 0.012), (((i + 0.5) / n - 0.5) * length, 0.026, s * 0.012), 0.0020, post, sides=5 if m.fine else 3)
        thatch_gable(m, length + 0.008, 0.052, 0.026, 0.020, seed=seed, parts=max(2, int(length / 0.04)), thick=0.007, moss=0.1)


@model("SouthAsia/palace@0")
def sabha(m):
    """Assembly hall of timber under a vault of bent bamboo and thatch, its front an arch like a horseshoe; verandas, a railing and round huts"""
    wood = Paint("planks", (0.70, 0.44, 0.28))
    m.box(0.300, 0.020, 0.250, Paint("plaster", (0.90, 0.64, 0.42)), 0, 0, -0.030, foot=FOOT, top=Paint("dirt", (1.14, 0.94, 0.72)))
    m.stairs(0.056, 0, 0, 0.020, 0.122, 0.095, CHALK, 3)
    with m.at(0, -0.036, 0.020):
        w, d, h, r = 0.116, 0.176, 0.046, 0.066
        with m.at(0, -0.008): round_wall(m, w, d * 0.94, h, OCHRE, 24, 12, seed=131, batter=0.0)
        if m.fine: round_band(m, w * 1.012, d * 0.95, 0.0, 0.010, CHALK, 12)
        horseshoe_vault(m, w * 1.20, d + 0.018, h - 0.002, r, 132, wood)
        door(m, 0, d / 2 - 0.0125, 0, 0.026, 0.036, frame=wood, leaf=Paint("planks", (0.44, 0.50, 0.52)))
        for s in (1, -1):       # side aisles on posts
            n = 7 if m.fine else 3
            for i in range(n): m.bar((s * 0.100, 0, ((i + 0.5) / n - 0.5) * d), (s * 0.100, 0.030, ((i + 0.5) / n - 0.5) * d), 0.0024, wood, sides=6 if m.fine else 3)
            q = [(s * 0.110, 0.026, d / 2 + 0.006), (s * 0.110, 0.026, -d / 2 - 0.006), (s * 0.052, 0.046, -d / 2 - 0.006), (s * 0.052, 0.046, d / 2 + 0.006)]
            m.slope(*(q if s > 0 else [q[1], q[0], q[3], q[2]]), THATCH, 0.007)
        for s in (1, -1): lotus_post(m, s * 0.034, d / 2 + 0.022, h + 0.006, wood)
        m.bar((-0.050, h + 0.007, d / 2 + 0.022), (0.050, h + 0.007, d / 2 + 0.022), 0.0032, PAINTED, sides=6)
    for x, z, r, s in ((-0.166, 0.060, 0.034, 133), (0.168, 0.052, 0.034, 134), (-0.176, -0.060, 0.028, 135)):
        with m.at(x, z): ganga_hut(m, r, s)
    # railing of posts and three bars, a gate in it
    for s in (1, -1):
        pts = [(s * 0.034, 0.150), (s * 0.110, 0.152), (s * 0.186, 0.128)]
        for (xa, za), (xb, zb) in zip(pts, pts[1:]):
            l = math.hypot(xb - xa, zb - za); n = max(1, int(l / 0.019)) if m.fine else 1
            for i in range(n + 1): m.box(0.005, 0.026, 0.005, wood, xa + (xb - xa) * i / n, 0, za + (zb - za) * i / n, foot=FOOT)
            for y in (0.007, 0.014, 0.021) if m.fine else (0.016,): m.bar((xa, y, za), (xb, y, zb), 0.0017, wood, sides=4)
        m.box(0.008, 0.068, 0.008, wood, s * 0.026, 0, 0.152, foot=FOOT)
    for y, k in ((0.050, 0.044), (0.064, 0.040)): m.bar((-k, y, 0.152), (k, y, 0.152), 0.0030, wood if y < 0.06 else PAINTED, sides=6)
    jar(m, 0.064, 0.106, 0.018); jar(m, -0.064, 0.106, 0.018)
    for s in (1, -1): standard(m, s * 0.062 - 0.009, 0.168, 0.100)


def lotus_post(m, x, z, h, paint): m.lathe([(0.0052, 0), (0.0052, 0.004), (0.0034, 0.005), (0.0034, h * 0.72), (0.0060, h * 0.80), (0.0036, h * 0.88), (0.0060, h)], 9 if m.fine else 5, paint, x, 0, z)


def horseshoe_vault(m, w, d, y, r, seed, wood):
    """Vault along z whose section closes in again at its foot, with a pointed crown, ribs showing at the front"""
    k = 13 if m.fine else 5
    n = 7 if m.fine else 1
    wob = Wobble(seed, 0.035)
    sect = []
    for i in range(k + 1):
        a = -0.34 + (math.pi + 0.68) * i / k
        x, yy = math.cos(a) * w / 2, math.sin(a) * r * 0.92 + r * 0.30
        if i == k // 2 + (0 if k % 2 == 0 else 0) or i == (k + 1) // 2: yy += 0.006
        sect.append((x, y + yy))
    def p(i, j, out=1.0):
        x, yy = sect[i]
        z = (j / n - 0.5) * d
        return x * out, yy + wob((x, yy, z)) * 0.002, z
    rows = [[p(i, n - j) for j in range(n + 1)] for i in range(k + 1)]
    grid(m, rows, THATCH, [j / n * d * 2.5 for j in range(n + 1)], [abs(((i / 3) % 2) - 1) * 0.94 + 0.03 for i in range(k + 1)], lambda rr, c, q: (1 + 0.14 * wob(q * 0.8),) * 3)
    for s, z in ((1, d / 2), (-1, -d / 2)):
        rim = [(x, yy, z) for x, yy in sect]; inner = [(x * 0.86, y + (yy - y) * 0.88, z) for x, yy in sect]
        grid(m, [inner, rim] if s < 0 else [inner[::-1], rim[::-1]], tinted(THATCH, 0.82, 0.78, 0.72), [i * 0.02 for i in range(k + 1)], [0, .14])
        back = [(x * 0.86, y + (yy - y) * 0.88, z - s * 0.014) for x, yy in sect]
        m.face(back if s > 0 else back[::-1], [(x * 1.25 + .5, min(1, max(0, (yy - y) * 9))) for x, yy, _ in (back if s > 0 else back[::-1])], tinted(wood, 0.7, 0.66, 0.62))
        if m.fine and s > 0:
            for q in (-0.66, -0.33, 0.0, 0.33, 0.66): m.bar((q * w * 0.40, y, z - 0.011), (q * w * 0.40, y + r * (1.18 * math.sqrt(1 - q * q * 0.9)), z - 0.011), 0.0016, wood, sides=4)
            m.bar((-w * 0.43, y + r * 0.34, z - 0.010), (w * 0.43, y + r * 0.34, z - 0.010), 0.0022, PAINTED, sides=4)
    if m.fine:
        for j in range(5): m.lathe([(0.0024, y + r * 1.24), (0.0036, y + r * 1.29), (0.0012, y + r * 1.36), (0, y + r * 1.40)], 6, CLAY, 0, 0, ((j + 0.5) / 5 - 0.5) * d * 0.9)


@model("Steppe/palace@0")
def khan_camp(m):
    """The great tent with a front of cloth on poles, those of wives and guards around it, waggons as a fence, horsetail standards"""
    with m.at(0, -0.040):
        felt_tent(m, 0.100, 141, 0.046)
        if m.fine:
            for y0, y1, c in ((0.0445, 0.0500, CLOTH), (0.0020, 0.0085, CLOTH), (0.0095, 0.0115, CLOTH2)): round_band(m, 0.209, 0.209, y0, y1, c)
            for i in range(12):
                a = i * math.pi / 6 + 0.26
                if math.cos(a) > 0.9: continue
                with m.at(math.sin(a) * 0.1035, math.cos(a) * 0.1035, 0, a): cloth_strip(m, 0, 0.044, 0.001, 0.016, 0.014, CLOTH2 if i % 2 else CLOTH)
        for s in (1, -1):
            m.bar((s * 0.040, FOOT, 0.158), (s * 0.040, 0.052, 0.158), 0.0021, PAINTED, sides=5)
            m.bar((s * 0.036, FOOT, 0.126), (s * 0.036, 0.056, 0.126), 0.0021, PAINTED, sides=5)
            if m.fine: m.bar((s * 0.040, 0.050, 0.158), (s * 0.062, 0.0, 0.184), 0.0007, ROPE, sides=3)
        q = [(-0.044, 0.051, 0.160), (0.044, 0.051, 0.160), (0.036, 0.058, 0.096), (-0.036, 0.058, 0.096)]
        m.face(q, [(0, 0), (.1, 0), (.1, 1), (0, 1)], CLOTH); m.face([(x, y - 0.001, z) for x, y, z in q[::-1]], [(0, 0), (.1, 0), (.1, 1), (0, 1)], tinted(CLOTH, 0.6, 0.6, 0.6))
    for x, z, r, s, c in ((-0.158, -0.070, 0.042, 142, None), (0.160, -0.066, 0.042, 143, None), (-0.166, 0.040, 0.034, 144, (0.88, 0.82, 0.74)), (0.166, 0.046, 0.034, 145, (0.88, 0.82, 0.74)), (-0.098, 0.108, 0.026, 146, (0.80, 0.74, 0.66))):
        with m.at(x, z, turn=-x * 3): felt_tent(m, r, s, 0.022 + r * 0.16, c)
    for x, z, t in ((0.090, 0.112, 0.4), (0.126, 0.124, 0.9), (-0.140, 0.126, -0.5)): cart(m, x, z, t, covered=x > 0.1)
    for x, h in ((-0.056, 0.092), (-0.044, 0.104), (-0.032, 0.092)):
        m.bar((x, FOOT, 0.150), (x, h, 0.150), 0.0016, ROPE, 0.0012, sides=4)
        if m.fine: m.lathe([(0.0020, h - 0.018), (0.0062, h - 0.014), (0.0048, h - 0.004), (0.0014, h)], 8, tinted(STRAWY, 0.30, 0.26, 0.28), x, 0, 0.150); m.lathe([(0.0010, h), (0.0026, h + 0.004), (0, h + 0.009)], 6, Paint("metal", (0.86, 0.66, 0.30)), x, 0, 0.150)
    hearth(m, 0.040, 0.136, 0.012); standard(m, 0.060, 0.150, 0.104)


@model("SubSaharan/palace@0")
def elders_court(m):
    """House of the ruler in mud brick with pinnacles and rows of stakes, the great round hut of council, granaries, all within one wall"""
    with m.at(-0.034, -0.072):
        top = mud_block(m, 0.200, 0.096, 0.064, REDMUD, seed=151, power=6, batter=0.10, sunk=0.009, lip=0.008)
        for x in (-0.096, -0.058, -0.020, 0.020, 0.058, 0.096): m.lathe([(0.0092, FOOT), (0.0080, 0.040), (0.0064, 0.066), (0.0024, 0.082), (0, 0.084)], 8 if m.fine else 5, REDMUD, x, 0, 0.0465)
        for x in (-0.077, -0.039, 0.039, 0.077):
            for y in (0.026, 0.040, 0.054) if m.fine else (): m.bar((x, y, 0.042), (x, y, 0.060), 0.0015, LOG, sides=4)
        door(m, 0, 0.0515, 0, 0.024, 0.036, narrow=0.88)
        for s in (1, -1): cloth_strip(m, s * 0.039, 0.024, 0.0520, 0.013, 0.018)
        mud_block(m, 0.070, 0.056, 0.040, REDMUD, -0.050, -0.010, top, seed=152, power=6, batter=0.08, lip=0.005, sunk=0.006)
        awning(m, 0.046, -0.004, top, 0.064, 0.050, 0.026, CLOTH)
        for x in (-0.085, -0.015): m.lathe([(0.0050, top), (0.0040, top + 0.040), (0.0016, top + 0.052), (0, top + 0.053)], 7, REDMUD, x, 0, 0.018)
    with m.at(0.136, -0.040, turn=-0.5): round_hut(m, 0.056, 153, 0.040, 1.05)
    with m.at(0.150, 0.066, turn=-0.9): round_hut(m, 0.036, 154)
    with m.at(-0.156, 0.060, turn=0.8): round_hut(m, 0.036, 155)
    for x, z in ((0.050, 0.000), (0.072, 0.012), (-0.164, -0.016)): granary(m, x, z, 0.016, 0.040, 156)
    wall_h = 0.030
    mud_wall(m, [(-0.196, 0.000), (-0.200, 0.090), (-0.150, 0.140), (-0.034, 0.154)], wall_h, REDMUD, 0.010); mud_wall(m, [(0.034, 0.154), (0.140, 0.140), (0.196, 0.088), (0.198, -0.020)], wall_h, REDMUD, 0.010)
    for s in (1, -1): m.lathe([(0.0115, FOOT), (0.0100, 0.030), (0.0060, 0.050), (0, 0.058)], 9, REDMUD, s * 0.032, 0, 0.154)
    hearth(m, 0.000, 0.076, 0.012); jar(m, -0.060, 0.030, 0.019); jar(m, -0.072, 0.034, 0.015)
    for s in (1, -1): standard(m, s * 0.056 - 0.009, 0.164, 0.100)


@model("America/palace@0")
def blockhouse(m):
    """Governor's house of a young settlement: squared logs, the upper floor jutting out over the lower, barracks and a chapel's bell beside it"""
    with m.at(0, -0.060):
        w, d = 0.130, 0.100
        for a, b in (((-w / 2, d / 2), (w / 2, d / 2)), ((w / 2, -d / 2), (-w / 2, -d / 2)), ((w / 2, d / 2), (w / 2, -d / 2)), ((-w / 2, -d / 2), (-w / 2, d / 2))): log_wall(m, a, b, 0.050, 7)
        W, D = w + 0.024, d + 0.024
        m.box(W, 0.004, D, WOOD, 0, 0.050, 0, bottom=True)
        for a, b in (((-W / 2, D / 2), (W / 2, D / 2)), ((W / 2, -D / 2), (-W / 2, -D / 2)), ((W / 2, D / 2), (W / 2, -D / 2)), ((-W / 2, -D / 2), (-W / 2, D / 2))):
            m.sheet((a[0], 0.054, a[1]), (b[0], 0.054, b[1]), (b[0], 0.098, b[1]), (a[0], 0.098, a[1]), LOG) if m.far else None
        if m.fine:
            with m.at(y=0.054):
                for a, b in (((-W / 2, D / 2), (W / 2, D / 2)), ((W / 2, -D / 2), (-W / 2, -D / 2)), ((W / 2, D / 2), (W / 2, -D / 2)), ((-W / 2, -D / 2), (-W / 2, D / 2))): log_wall_up(m, a, b, 0.044, 6)
        m.hip(W, D, 0.098, 0.060, Paint("shingles", (0.84, 0.79, 0.71)), 0.016)
        for x in (-0.046, 0.0, 0.046): window(m, x, D / 2 + 0.004, 0.068, 0, 0.014, 0.016, PAINTED)
        for x in (-0.042, 0.042): window(m, x, d / 2 + 0.004, 0.018, 0, 0.013, 0.015, PAINTED)
        door(m, 0, d / 2 + 0.004, 0, 0.024, 0.036, frame=PAINTED, leaf=WOOD)
        stone_chimney(m, -W / 2 - 0.008, 0, 0.150, math.pi / 2); stone_chimney(m, W / 2 + 0.008, 0, 0.150, -math.pi / 2)
        m.box(0.044, 0.007, 0.016, ROUGH, 0, 0, d / 2 + 0.012, foot=FOOT)
    with m.at(-0.144, 0.004, turn=math.pi / 2): log_house(m, 0.150, 0.056, 161, roof="planks", porch=True)
    with m.at(0.144, 0.004, turn=-math.pi / 2): log_house(m, 0.150, 0.056, 162, roof="planks", porch=True)
    if m.fine:      # bell on a frame
        for s in (1, -1): m.bar((0.070 + s * 0.010, FOOT, 0.066), (0.070 + s * 0.007, 0.040, 0.066), 0.0018, LOG, sides=5)
        m.bar((0.060, 0.040, 0.066), (0.080, 0.040, 0.066), 0.0018, LOG, sides=5); m.lathe([(0.0058, 0.026), (0.0042, 0.031), (0.0030, 0.036), (0, 0.038)], 9, Paint("metal", (0.72, 0.58, 0.32)), 0.070, 0, 0.066)
    rail_fence(m, [(-0.176, 0.100), (-0.160, 0.146), (-0.036, 0.150)], 0.024); rail_fence(m, [(0.036, 0.150), (0.160, 0.146), (0.176, 0.100)], 0.024)
    woodpile(m, -0.076, 0.050, 0.2, 0.040); cart(m, -0.030, 0.070, 0.5)
    for s in (1, -1): standard(m, s * 0.040 - 0.009, 0.156, 0.104)


def log_wall_up(m, a, b, h, count):
    """Log wall that stands on a floor"""
    r = h / count / 2
    a, b = np.array(a, float), np.array(b, float)
    along = (b - a) / np.linalg.norm(b - a)
    for i in range(count):
        f = m.rng.uniform(0.80, 1.14)
        p, q = a - along * 0.005, b + along * 0.005
        m.bar((p[0], r + 2 * r * i, p[1]), (q[0], r + 2 * r * i, q[1]), r * 1.06, tinted(LOG, f, f, f), sides=6)


@model("NorthAmerica/palace@0")
def council_house(m):
    """Longhouse of the council with its clan signs over the door, others beside it, the fire before it"""
    with m.at(0, -0.060): bark_house(m, 0.340, 0.092, 171, 0.084, 5)
    with m.at(0.172, -0.060):
        if m.fine:
            shield(m, 0.0005, 0.056, 0, 0.0125, math.pi / 2); cloth_strip(m, 0.002, 0.050, 0.022, 0.014, 0.030, turn=math.pi / 2); cloth_strip(m, 0.002, 0.050, -0.022, 0.014, 0.030, CLOTH2, turn=math.pi / 2)
    # entrance in the long side under a porch of bark
    with m.at(0, -0.008):
        vault_porch = tinted(BARK, 1.1, 1.05, 1.0)
        with m.at(turn=math.pi / 2): vault(m, 0.040, 0.050, 0.046, vault_porch, 2, 7, seed=172)
        door(m, 0, 0.0205, 0, 0.026, 0.034, frame=PAINTED)
        if m.fine: shield(m, 0, 0.0405, 0.0210, 0.0055)
    with m.at(-0.130, 0.060): bark_house(m, 0.110, 0.050, 173, 0.050, 2)
    with m.at(0.134, 0.062): bark_house(m, 0.100, 0.048, 174, 0.048, 2)
    hearth(m, 0.0, 0.094, 0.016)
    if m.fine:
        for i in range(7):      # logs to sit on around it
            a = 0.5 + i * (2 * math.pi - 1.0) / 6 + math.pi
            with m.at(math.sin(a) * 0.034, 0.094 - math.cos(a) * 0.034 * -1, 0, a): m.bar((-0.009, 0.003, 0), (0.009, 0.003, 0), 0.0030, LOG, sides=6)
    for x, t in ((-0.060, 0.2), (0.060, -0.2)): rack(m, x, 0.050, t, 0.034)
    for x in (-0.072, 0.074):
        if m.fine: m.lathe([(0.0046, FOOT), (0.0044, 0.040), (0.0060, 0.048), (0.0042, 0.056), (0.0062, 0.064), (0, 0.072)], 8, tinted(LOG, 1.3, 1.1, 0.95), x, 0, 0.120)
    for s in (1, -1): standard(m, s * 0.050 - 0.009, 0.150, 0.100)


@model("Mesoamerica/palace@0")
def platform_palace(m):
    """Three terraces with sloping walls under red and white plaster, a broad stair, the ruler's house under palm thatch on top, two more at the court"""
    white, red = STUCCOED, Paint("plaster", (0.70, 0.26, 0.19))
    m.box(0.400, 0.010, 0.330, Paint("rubble", (1.02, 0.97, 0.88)), 0, 0, 0, foot=FOOT, top=Paint("dirt", (1.24, 1.14, 0.98)))
    with m.at(0, -0.074, 0.010):
        y = 0.0
        for i, (w, d, h) in enumerate(((0.240, 0.160, 0.026), (0.200, 0.128, 0.024), (0.160, 0.098, 0.022))):
            o0, o1 = m.ring(w, d), m.ring(w - 0.014, d - 0.014)
            for k in range(4):
                a, b, c, e = o0[k], o0[(k + 1) % 4], o1[(k + 1) % 4], o1[k]
                m.sheet((a[0], y, a[1]), (b[0], y, b[1]), (c[0], y + h * 0.72, c[1]), (e[0], y + h * 0.72, e[1]), red if i % 2 == 0 else white)
            m.box(w - 0.008, h * 0.28, d - 0.008, white if i % 2 == 0 else red, 0, y + h * 0.72, 0, top=Paint("dirt", (1.24, 1.14, 0.98)))
            y += h
        m.stairs(0.056, 0, 0.0, y, 0.106, 0.044, white, 10)
        for s in (1, -1):
            q = [(s * 0.033, 0, 0.108), (s * 0.033, 0, 0.040), (s * 0.033, y + 0.003, 0.040), (s * 0.033, 0.006, 0.108)]
            steps = 5 if m.fine else 1
            for k in range(steps): m.box(0.008, y * (k + 1) / steps + 0.002, 0.064 / steps, red, s * 0.032, 0, 0.106 - 0.064 * (k + 0.5) / steps)
        with m.at(0, -0.010, y):
            round_wall(m, 0.116, 0.060, 0.042, white, 24, 10, seed=181, batter=0.02)
            if m.fine: round_band(m, 0.119, 0.062, 0.0, 0.009, red, 10); round_band(m, 0.118, 0.0615, 0.032, 0.037, PAINTED, 10)
            thatch_round(m, 0.150, 0.096, 0.036, 0.082, ridge=0.062, paint=PALMTHATCH, sides=24, power=4, seed=182, bulge=0.0, thick=0.013, rag=0.004, moss=0.05, steps=7)
            m.bar((-0.034, 0.114, 0), (0.034, 0.114, 0), 0.0052, tinted(PALMTHATCH, 0.74, 0.70, 0.64), sides=7)
            for x in (-0.034, 0.0, 0.034): door(m, x, 0.0310, 0, 0.017, 0.030, frame=red)
            for s in (1, -1): cloth_strip(m, s * 0.017, 0.031, 0.0325, 0.011, 0.024)
    with m.at(y=0.010):
        for s in (1, -1):
            with m.at(s * 0.150, 0.030, turn=-s * math.pi / 2): maya_house(m, 0.110, 0.052, 183 + s, 0.032, 0.050, 0.010)
        if m.fine:      # round altar and an upright stone
            m.lathe([(0.017, 0), (0.0175, 0.006), (0.016, 0.007)], 12, white, 0, 0, 0.078); m.box(0.016, 0.040, 0.007, Paint("plaster", (0.90, 0.80, 0.66)), 0, 0, 0.054)
            for s in (1, -1): m.lathe([(0.0052, 0), (0.0064, 0.010), (0.0046, 0.012), (0.0070, 0.020)], 9, CLAY, s * 0.046, 0, 0.052); m.disc(0.006, 0.0195, ASH, 8, s * 0.046, 0.052)
    for s in (1, -1): standard(m, s * 0.050 - 0.009, 0.156, 0.106)


@model("Andes/palace@0")
def kallanka(m):
    """Great hall with a row of doors on terraces of fitted stone with niches, smaller houses around the court"""
    terrace = Paint("dirt", (1.0, 0.92, 0.80))
    for (w, d, y0, y1, z) in ((0.400, 0.330, 0.0, 0.016, 0.0), (0.310, 0.150, 0.016, 0.040, -0.082)):
        c = [(-w / 2, z + d / 2), (w / 2, z + d / 2), (w / 2, z - d / 2), (-w / 2, z - d / 2)]
        for k in range(4): blocks(m, c[k], c[(k + 1) % 4], y0, y1, 1 if y1 < 0.02 else 2, POLYGON, 191 + k, 0.08, 0.030 if y1 < 0.02 else 0.034, skew=0.8, corners=True)
        m.cover([(x, zz) for x, zz in c], y1, terrace)
    if m.fine:
        for i in range(9):
            x = (i - 4) * 0.033
            if abs(x) > 0.030: window(m, x, -0.0045, 0.020, 0, 0.010, 0.012, tinted(POLYGON, 1.1, 1.1, 1.1))
    m.stairs(0.044, 0, 0.016, 0.040, 0.020, -0.008, tinted(POLYGON, 1.1, 1.08, 1.05), 4); m.stairs(0.060, 0, 0, 0.016, 0.186, 0.164, tinted(POLYGON, 1.1, 1.08, 1.05), 3)
    with m.at(0, -0.086, 0.040):
        wasi(m, 0.256, 0.090, 195, 0.052, 0.080, doors=(-0.36, -0.18, 0.0, 0.18, 0.36))
        if m.fine:
            m.box(0.244, 0.006, 0.003, Paint("metal", (0.92, 0.72, 0.30)), 0, 0.045, 0.0430)     # band of gold, as on the Coricancha
            for x in (-0.27, -0.09, 0.09, 0.27): cloth_strip(m, x * 0.256, 0.043, 0.0445, 0.012, 0.028, CLOTH if abs(x) < 0.2 else CLOTH2)
    with m.at(y=0.016):
        for s in (1, -1):
            with m.at(s * 0.152, 0.062, turn=-s * math.pi / 2): wasi(m, 0.110, 0.054, 196 + s, 0.036, 0.052, doors=(-0.22, 0.22))
        for a, b in (((-0.030, 0.100), (0.030, 0.100)), ((0.030, 0.100), (0.030, 0.052)), ((0.030, 0.052), (-0.030, 0.052)), ((-0.030, 0.052), (-0.030, 0.100))): blocks(m, a, b, 0.0, 0.016, 1, POLYGON, 198, 0.1, 0.022)
        m.cover(m.ring(0.060, 0.048, 0, 0.076), 0.016, terrace)
        m.box(0.018, 0.012, 0.010, tinted(POLYGON, 1.12, 1.1, 1.08), 0, 0.016, 0.070); jar(m, 0.064, 0.050, 0.020); jar(m, -0.064, 0.050, 0.020)
    for s in (1, -1): standard(m, s * 0.052 - 0.009, 0.176, 0.104)


@model("Oceania/palace@0")
def chiefs_house(m):
    """The chief's house on a stepped platform of black stone, carved posts before it, boat house and cook house, a fence of stakes"""
    for w, d, y0, y1, z, p in ((0.300, 0.210, 0.0, 0.018, -0.050, 2.8), (0.240, 0.160, 0.018, 0.036, -0.056, 2.8)):
        o = outline(w, d, 28 if m.fine else 10, p)
        grid(m, [[(x * k, y, zz * k + z) for x, zz in o] for y, k in ((FOOT if y0 == 0 else y0, 1.03), (y1 * 0.96 + y0 * 0.04, 1.0), (y1, 0.985))], Paint("rubble", (0.62, 0.60, 0.59)), around(o), [0, 0.62, 0.7], None, wrap=True)
        m.cover([(x * 0.985, zz * 0.985 + z) for x, zz in o[:-1]], y1, Paint("cobbles", (1.0, 0.95, 0.86)))
    m.stairs(0.050, 0, 0, 0.036, 0.076, 0.016, Paint("rubble", (0.74, 0.71, 0.68)), 5)
    with m.at(0, -0.060, 0.030):
        fale(m, 0.168, 0.096, 201, 0.040, 0.104, 0.008, ridge=0.50)
        if m.fine:
            for s in (1, -1): m.bar((s * 0.042, 0.140, 0), (s * 0.062, 0.166, 0), 0.0030, PAINTED, 0.0014, sides=5)
            for x in (-0.056, -0.028, 0.028, 0.056): cloth_strip(m, x, 0.044, 0.0485 - abs(x) * 0.16, 0.013, 0.018, CLOTH if abs(x) < 0.04 else CLOTH2)
    with m.at(-0.156, 0.066, turn=0.5): fale(m, 0.078, 0.052, 202, 0.026, 0.046, 0.006, closed=True)
    with m.at(0.158, 0.060, turn=-0.5): fale(m, 0.090, 0.050, 203, 0.026, 0.044, 0.004)
    for x, h in ((-0.046, 0.054), (0.046, 0.054), (-0.090, 0.046), (0.090, 0.046)):     # carved figures
        m.lathe([(0.0060, FOOT), (0.0052, h * 0.30), (0.0072, h * 0.40), (0.0058, h * 0.56), (0.0078, h * 0.66), (0.0082, h * 0.86), (0.0060, h * 0.97), (0, h)] if m.fine else [(0.006, FOOT), (0.007, h * 0.8), (0, h)], 9, Paint("planks", (0.50, 0.32, 0.22)), x, 0, 0.090 - abs(x) * 0.25)
        if m.fine:
            for s in (1, -1): m.lathe([(0, h * 0.740), (0.0016, h * 0.770), (0, h * 0.800)], 5, CHALK, x + s * 0.0032, 0, 0.0972 - abs(x) * 0.25)
    hearth(m, 0.110, 0.126, 0.012); basket(m, 0.060, 0.112, 0.008)
    for s in (1, -1):
        for (xa, za), (xb, zb) in zip([(s * 0.034, 0.152), (s * 0.120, 0.150)], [(s * 0.120, 0.150), (s * 0.194, 0.110)]):
            l = math.hypot(xb - xa, zb - za)
            with m.at((xa + xb) / 2, (za + zb) / 2, 0, math.atan2(-(zb - za), xb - xa)): stakes(m, l, 0.026, 0, 0, 0.0026, gap=1.5, seed=204, tall=0.15)
    for s in (1, -1): standard(m, s * 0.040 - 0.009, 0.160, 0.104)
