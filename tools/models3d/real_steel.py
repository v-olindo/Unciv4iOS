"""The realistic style, continued: plated ships with their guns, funnels and masts. Tanks and aircraft are refined where they are described, in vehicles.py and planes.py. See real.py."""
from math import atan2, cos, pi, sin
import numpy as np
import geometry
import kit
import ships
from figure import NATION1, PLAIN
from geometry import Leather, Metal, add, ball, box, flat, lerp, moved, multiply, outward, ring_points, rotation, scale, skin, smooth, translation, tube
from real import _facing
from sculpt import _dense

DARK = Leather((0.10, 0.12, 0.14))


def _side(s, z, w, keel, rail, t):
    """From the keel (0) to the deck (1): a rounded bilge, then almost upright, flaring a little towards the bow"""
    a = t * pi / 2
    return s * w * (0.06 + 0.94 * sin(a) ** 0.55), keel + (rail - keel) * (1 - cos(a)) ** 0.85, z


def _on_side(lines, s, z, y, out=0.003):
    """The place on the ship's side at a height"""
    zs = [l[0] for l in lines]
    w, keel, rail = (float(np.interp(z, zs, [l[i] for l in lines])) for i in (1, 2, 3))
    t = min(1.0, max(0.0, (y - keel) / max(rail - keel, 1e-6)))
    a = np.arccos(1 - t ** (1 / 0.85))
    return s * (w * (0.06 + 0.94 * float(np.sin(a)) ** 0.55) + out), y, z


def steel_hull(f, st, color=ships.SEA_GREY, deck=ships.DECK, band=True):
    """Welded plates: red below the water, a black line above it, portholes, anchors, a railing round the deck"""
    lines, count = _dense(st), 11
    paint, low_red, line = Leather(color), Leather((0.36, 0.12, 0.10)), Leather((0.12, 0.12, 0.13))
    water = 0.055
    for s in (-1, 1):
        # Bands of colour with level edges: each from one height to the next, or nothing where the ship does not reach that deep
        def band_(low, high, steps, c):
            rows = []
            for k in range(steps + 1):
                row = []
                for z, w, keel, rail in lines:
                    a, b = (min(rail, max(keel, h)) if h is not None else e for h, e in ((low, keel), (high, rail)))
                    y = a + (b - a) * k / steps
                    t = np.arccos(1 - min(1.0, max(0.0, (y - keel) / max(rail - keel, 1e-6))) ** (1 / 0.85)) / (pi / 2)
                    row.append(_side(s, z, w, keel, rail, float(t)))
                rows.append(row)
            f.put('hull', smooth(_facing(skin(rows, None, False), (0, 0.12, 0))), c)
        band_(None, water - 0.012, 5, low_red)
        band_(water - 0.012, water + 0.010, 1, line)
        band_(water + 0.010, None, 7, paint)
        zs = [l[0] for l in lines]
        run = [zs[0] + (zs[-1] - zs[0]) * i / 46 for i in range(47)]
        def rail(z): return float(np.interp(z, zs, [l[3] for l in lines]))
        path = [_on_side(lines, s, z, rail(z) - 0.012, 0.004) for z in run]
        if band: f.put('hull', _facing(skin([[(x, y - 0.012, z) for x, y, z in path], [(x + s * 0.0015, y + 0.012, z) for x, y, z in path]], None, False), (0, 0.1, 0)), kit.WHITE, NATION1)
        # Seams of the plates, portholes
        for z in run[4:-3:5]:
            top = rail(z) - 0.030
            pts = [_on_side(lines, s, z, y, 0.0015) for y in np.linspace(water + 0.02, top, 4).tolist()]
            for a, b in zip(pts, pts[1:]): f.put('hull', tube(a, b, 0.0022, 0.0022, 3, caps=False), scale(paint, 0.80))
        for z in run[8:-10:2]:
            x, y, z = _on_side(lines, s, z, rail(z) - 0.060, 0.0)
            if y > water + 0.03: f.put('hull', tube((x - s * 0.004, y, z), (x + s * 0.003, y, z), 0.0075, 0.0075, 7), DARK)
        bow = zs[-1] - (zs[-1] - zs[0]) * 0.055
        x, y, z = _on_side(lines, s, bow, rail(bow) - 0.055, 0.004)
        f.put('hull', box((x, y, z), 0.010, 0.045, 0.012), DARK)
        f.put('hull', box((x, y - 0.018, z), 0.010, 0.012, 0.044), DARK)
        # Railing
        edge = [(p[0] * 0.965, rail(p[2]), p[2]) for p in path]
        for h in (0.018, 0.034):
            for a, b in zip(edge, edge[1:]): f.put('hull', tube(add(a, (0, h, 0)), add(b, (0, h, 0)), 0.0016, 0.0016, 3, caps=False), scale(paint, 0.92))
        for p in edge[::2]: f.put('hull', tube(p, add(p, (0, 0.035, 0)), 0.0020, 0.0020, 3, caps=False), scale(paint, 0.92))
    for l, out in ((lines[0], -1), (lines[-1], 1)):
        rows = [[_side(-1, *l, k / count), _side(1, *l, k / count)] for k in range(count + 1)]
        f.put('hull', _facing(skin(rows, None, False), (0, 0.1, l[0] - out)), paint)
    is_teak = deck[0] - deck[2] > 0.12
    planks = 13 if is_teak else 1
    for i in range(planks):
        rows = [[(l[1] * 0.99 * k, l[3] - 0.004, l[0]) for l in lines] for k in (i / planks * 2 - 1, (i + 1) / planks * 2 - 1)]
        f.put('hull', _facing(skin(rows, None, False), (0, -5, 0)), Leather(scale(deck, (0.88, 1.0, 0.94)[i % 3] if is_teak else 1.0)))
    for z, r in ((lines[-1][0] - 0.20, 0.020), (lines[-1][0] - 0.26, 0.014)):
        y = float(np.interp(z, [l[0] for l in lines], [l[3] for l in lines]))
        for s in (-1, 1): f.put('hull', tube((s * 0.022, y - 0.004, z), (s * 0.022, y + 0.022, z), r * 0.7, r * 0.6, 8), scale(paint, 0.7))


def gun_turret(f, z, y, facing=1, barrels=3, size=1.0, color=ships.SEA_GREY, flash=True, bone='hull'):
    """Gun house on its barbette: sloping face, rangefinder ears, hatches, stepped barrels in canvas-white blast bags"""
    import guns
    w, l, h = 0.155 * size, 0.25 * size, 0.100 * size
    paint = Leather(color)
    f.put(bone, tube((0, y - 0.075, z), (0, y + 0.004, z), w * 1.0, w * 1.0, 20), scale(paint, 0.88))
    plan = [(-w * 0.70, l * 0.62), (w * 0.70, l * 0.62), (w * 0.96, l * 0.30), (w, -l * 0.20), (w * 0.80, -l * 0.66), (-w * 0.80, -l * 0.66), (-w, -l * 0.20), (-w * 0.96, l * 0.30)]
    def ring(k, up, front): return [(x * k, y + up, z + facing * (dz * k - (front if dz > 0 else 0))) for x, dz in plan]
    rows = [ring(0.97, 0.004, 0), ring(1.0, 0.018, 0), ring(0.97, h * 0.90, l * 0.20), ring(0.90, h, l * 0.23)]
    f.put(bone, outward(skin(rows, caps=False), (0, y + h * 0.4, z)), paint)
    top = rows[-1]
    f.put(bone, [tuple((p, (0, 1, 0)) for p in ((0, y + h, z), a, b)) for a, b in zip(top, top[1:] + top[:1])], scale(paint, 1.08))
    for s in (-1, 1):
        if barrels > 1: f.put(bone, tube((s * w * 0.75, y + h * 0.70, z - facing * l * 0.42), (s * w * 1.16, y + h * 0.70, z - facing * l * 0.42), 0.014 * size, 0.017 * size, 9), scale(paint, 0.9))
        f.put(bone, box((s * w * 0.40, y + h + 0.004, z - facing * l * 0.18), 0.045 * size, 0.008, 0.055 * size), scale(paint, 0.82))
        f.put(bone, ball((s * w * 0.50, y + h + 0.006, z + facing * l * 0.12), 0.013 * size, 0.012 * size, 0.013 * size, 8, 4), scale(paint, 0.7))
    for i in range(barrels):
        x = (i - (barrels - 1) / 2) * 0.080 * size
        def at(t): return x, y + h * (0.46 + 0.42 * t), z + facing * (l * 0.42 + 0.44 * size * t)
        f.put(bone, ball(at(0.03), 0.030 * size, 0.030 * size, 0.030 * size, 9, 6), Leather((0.72, 0.70, 0.62)))
        for t0, t1, r0, r1 in ((0.0, 0.42, 0.0215, 0.0190), (0.42, 0.97, 0.0160, 0.0125), (0.96, 1.0, 0.0145, 0.0145)): f.put(bone, tube(at(t0), at(t1), r0 * size, r1 * size, 10), scale(paint, 0.80))
        f.put(bone, tube(at(0.999), at(1.003), 0.0085 * size, 0.0085 * size, 8), (0.02, 0.02, 0.02))
    if flash: guns.muzzle_flash(f, (0, y + h * 0.9, z + facing * (l * 0.5 + 0.36 * size)), 0.75 * size, toward=(0, 0.1, facing))


def funnel(f, z, y, h, r=0.075, rake=-0.04, color=ships.SEA_GREY, smoke=True):
    """Oval casing with a black cap, steam pipes, a grating on top"""
    count, paint = 22, Leather(color)
    def ring(t, k): return [(r * k * cos(2 * pi * i / count), y + h * t, z + rake * t + r * k * 1.35 * sin(2 * pi * i / count)) for i in range(count)]
    def wall(rows, c): f.put('hull', smooth(outward(skin(rows, caps=False), (0, y + h / 2, z + rake / 2))), c)
    wall([ring(0, 1.12), ring(0.08, 1.02), ring(0.80, 0.98)], paint)
    wall([ring(0.80, 1.0), ring(1.0, 0.99), ring(1.02, 0.94)], DARK)
    f.put('hull', [tuple((p, (0, 1, 0)) for p in ((0, y + h, z + rake), a, b)) for a, b in zip(ring(1.0, 0.94), ring(1.0, 0.94)[1:] + ring(1.0, 0.94)[:1])], (0.03, 0.03, 0.03))
    for t in (0.35, 0.60): wall([ring(t, 1.0), ring(t + 0.01, 1.03), ring(t + 0.03, 1.03), ring(t + 0.04, 1.0)], scale(paint, 0.86))
    for s in (-1, 1):
        for dz in (-0.4, 0.4): f.put('hull', tube((s * r * 0.98, y, z + dz * r), (s * r * 0.95, y + h * 1.03, z + rake + dz * r), 0.0075, 0.0075, 7), scale(paint, 0.9))
    if smoke:
        for i, (dy, dz, k) in enumerate(((0.07, -0.05, 0.8), (0.16, -0.16, 1.0), (0.25, -0.32, 1.25))): f.put('sail', ball((0.02 * i, y + h + dy, z + rake + dz), r * k, r * k * 0.8, r * k, 10, 7), (0.44, 0.43, 0.44))


def blocks(f, items, color=ships.SEA_GREY):
    """Decks of the superstructure: rounded fronts, a lip round each roof, portholes and doors"""
    paint = Leather(color)
    for z, y, w, h, l in items:
        round_ = min(w * 0.30, l * 0.30)
        plan = [(w / 2, -l / 2), (w / 2, l / 2 - round_)] + [(w / 2 - round_ + round_ * cos(a), l / 2 - round_ + round_ * sin(a)) for a in (pi / 6, pi / 3, pi / 2)]
        plan += [(-x, q) for x, q in reversed(plan)]
        def ring(k, up): return [(x + k * (1 if x > 0 else -1), y + up, z + q + k * (1 if q > 0 else -1)) for x, q in plan]
        f.put('hull', outward(skin([ring(0, 0), ring(0, h - 0.008)], caps=False), (0, y + h / 2, z)), paint)
        f.put('hull', outward(skin([ring(0.006, h - 0.008), ring(0.006, h)], caps=False), (0, y + h / 2, z)), scale(paint, 0.86))
        top = ring(0.006, h)
        f.put('hull', [tuple((p, (0, 1, 0)) for p in ((0, y + h, z), a, b)) for a, b in zip(top, top[1:] + top[:1])], scale(paint, 0.94))
        if h > 0.07 and l > 0.12:
            n = max(2, int(l / 0.062))
            for s in (-1, 1):
                for i in range(n):
                    q = z - l / 2 + (l - round_) * (i + 0.6) / n
                    if i % 4 == 2: f.put('hull', box((s * w / 2, y + h * 0.42, q), 0.006, h * 0.62, 0.026), scale(paint, 0.80))
                    else: f.put('hull', tube((s * (w / 2 - 0.003), y + h * 0.62, q), (s * (w / 2 + 0.002), y + h * 0.62, q), 0.0075, 0.0075, 7), DARK)


def lattice_mast(f, z, y, top, arms=0.16, radar=False, color=ships.SEA_GREY):
    """Tripod with crossbraces, yards with halyards, aerials, a crow's nest"""
    paint, high = Leather(color), top - y
    feet = [(0, y, z + 0.030), (-0.036, y, z - 0.030), (0.036, y, z - 0.030)]
    head = (0, y + high * 0.72, z - 0.015)
    for p in feet: f.put('hull', tube(p, head, 0.0085, 0.0065, 6), paint)
    for t in (0.25, 0.50, 0.75):
        ring = [lerp(p, head, t) for p in feet]
        for a, b in zip(ring, ring[1:] + ring[:1]): f.put('hull', tube(a, b, 0.0035, 0.0035, 4, caps=False), paint)
    f.put('hull', tube(head, (0, top, z - 0.03), 0.0070, 0.0025, 6), paint)
    f.put('hull', tube(add(head, (0, -0.012, 0)), add(head, (0, 0.010, 0)), 0.030, 0.034, 12), scale(paint, 0.9))
    for t, k in ((0.80, 1.0), (0.90, 0.6)):
        at = y + high * t
        f.put('hull', tube((-arms * k, at, z - 0.02), (arms * k, at, z - 0.02), 0.0042, 0.0042, 5), paint)
        for s in (-1, 1): f.put('hull', tube((s * arms * k * 0.9, at, z - 0.02), (s * 0.045, y, z - 0.10), 0.0011, 0.0011, 3, caps=False), DARK)
    if radar:
        for i in range(4): f.put('hull', tube((-0.10, top - 0.045 + 0.018 * i, z - 0.012), (0.10, top - 0.045 + 0.018 * i, z - 0.012), 0.0030, 0.0030, 4), scale(paint, 0.7))
        for i in range(7): f.put('hull', tube((-0.10 + 0.0333 * i, top - 0.045, z - 0.012), (-0.10 + 0.0333 * i, top + 0.009, z - 0.012), 0.0024, 0.0024, 4), scale(paint, 0.7))


def lifeboats(f, zs, x, y):
    """Clinker boats under davits"""
    for s in (-1, 1):
        for z in zs:
            f.put('hull', ball((s * x, y, z), 0.026, 0.024, 0.082, 10, 6), Leather((0.84, 0.82, 0.76)))
            f.put('hull', ball((s * x, y + 0.010, z), 0.022, 0.018, 0.074, 10, 6), Leather((0.52, 0.50, 0.42)))
            for dz in (-0.055, 0.055):
                path = [(s * (x - 0.030), y - 0.03, z + dz), (s * (x - 0.030), y + 0.035, z + dz), (s * (x - 0.005), y + 0.050, z + dz), (s * x, y + 0.030, z + dz)]
                for a, b in zip(path, path[1:]): f.put('hull', tube(a, b, 0.0035, 0.0035, 5, caps=False), scale(ships.SEA_GREY, 0.9))


def secondary(f, zs, x, y, color=ships.SEA_GREY):
    """Twin mounts along the sides, light guns between them"""
    paint = Leather(color)
    for s in (-1, 1):
        for i, z in enumerate(zs):
            f.put('hull', tube((s * x, y - 0.045, z), (s * x, y - 0.012, z), 0.034, 0.034, 12), scale(paint, 0.88))
            f.put('hull', outward(skin([[(s * x + a * 0.036 * k, y + up, z + b * 0.040 * k) for a, b in ((-1, -1), (1, -1), (1, 0.6), (0.6, 1), (-0.6, 1), (-1, 0.6))] for up, k in ((-0.012, 1.0), (0.020, 0.92), (0.030, 0.72))]), (s * x, y, z)), paint)
            for dz in (-0.013, 0.013): f.put('hull', tube((s * (x + 0.02), y + 0.008, z + dz), (s * (x + 0.125), y + 0.044, z + dz + 0.012), 0.0065, 0.0048, 7), scale(paint, 0.72))
            if i:
                q = (z + zs[i - 1]) / 2
                f.put('hull', tube((s * x, y - 0.050, q), (s * x, y + 0.004, q), 0.008, 0.006, 6), scale(paint, 0.8))
                for dx in (-0.006, 0.006): f.put('hull', tube((s * x + dx, y + 0.002, q), (s * (x + 0.050) + dx, y + 0.045, q), 0.0030, 0.0024, 5), DARK)


SHIPS = ('steel_hull', 'gun_turret', 'funnel', 'blocks', 'lattice_mast', 'lifeboats', 'secondary')
