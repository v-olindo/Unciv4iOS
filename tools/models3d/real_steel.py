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
    if smoke and not geometry.LEVEL:  # round clouds would hang still in the air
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


# --- The machine of the last era

def _plate(f, bone, center, w, h, d, color, team=PLAIN, taper=(1.0, 1.0), bevel=0.22, lean=(0, 0, 0), lines=True):
    """Armour block with bevelled corners, narrowing to [taper] at the top, with a seam and bolts"""
    cx, cy, cz = center
    b = bevel * min(w, d)
    plan = [(w / 2 - b, -d / 2), (w / 2, -d / 2 + b), (w / 2, d / 2 - b), (w / 2 - b, d / 2), (-w / 2 + b, d / 2), (-w / 2, d / 2 - b), (-w / 2, -d / 2 + b), (-w / 2 + b, -d / 2)]
    e = min(0.018, h * 0.2)
    rows = []
    for t, k in ((0, 0.90), (e / h, 1.0), (1 - e / h, 1.0), (1, 0.90)):
        tx, tz = 1 + (taper[0] - 1) * t, 1 + (taper[1] - 1) * t
        rows.append([(x * k * tx, (t - 0.5) * h, z * k * tz) for x, z in plan])
    at = multiply(translation(center), rotation(*lean))
    f.put(bone, moved(outward(skin(rows), (0, 0, 0)), at), color, team)
    if lines and h > 0.08:
        dark = scale(color, 0.40)
        for s in (-1, 1):
            f.put(bone, moved(box((0, s * h * 0.30, d / 2 * (1 + (taper[1] - 1) * (0.5 + s * 0.3)) + 0.0008), w * 0.62, 0.0045, 0.003), at), dark, team)
            for x in (-0.34, 0.34): f.put(bone, moved(ball((x * w, s * h * 0.38, d / 2 * (1 + (taper[1] - 1) * (0.5 + s * 0.38)) * 0.985), 0.0075, 0.0075, 0.005, 6, 3), at), scale(color, 0.62), team)


def _piston(f, bone, a, b, r=0.014):
    middle = lerp(a, b, 0.55)
    f.put(bone, tube(a, middle, r, r, 10), Metal((0.24, 0.24, 0.26)))
    f.put(bone, tube(middle, b, r * 0.55, r * 0.55, 8), Metal((0.80, 0.80, 0.82)))


def giant_death_robot():
    import guns
    from figure import NATION2, WHOLE, Figure
    from rigs import ROBOT
    f = Figure(ROBOT, 1.75)
    f.painted = True
    steel, light, joint, glow = Leather((0.50, 0.53, 0.58)), Leather((0.66, 0.69, 0.73)), Metal((0.26, 0.27, 0.30)), (1.0, 0.30, 0.16)
    cloth = scale(kit.WHITE, 0.92)
    def red(bone, center, w, h, d, **k): _plate(f, bone, center, w, h, d, cloth, NATION1, **k)
    # Pelvis and waist
    f.put('hips', ball((0, 0.955, 0), 0.115, 0.075, 0.095, 14, 8), joint)
    _plate(f, 'hips', (0, 0.955, -0.010), 0.27, 0.105, 0.20, steel)
    red('hips', (0, 0.875, 0.112), 0.115, 0.17, 0.034, taper=(1.35, 1.0))
    for s in (-1, 1): _plate(f, 'hips', (s * 0.165, 0.905, 0.0), 0.040, 0.17, 0.17, light, taper=(1.0, 1.15), lean=(0, 0, s * 8))
    for y in (1.015, 1.045, 1.075): f.put('torso', tube((0, y - 0.011, 0), (0, y + 0.011, 0), 0.098, 0.098, 18, 0.80), joint)
    for s in (-1, 1): _piston(f, 'torso', (s * 0.110, 1.00, 0.045), (s * 0.125, 1.14, 0.075))
    # Chest: a wedge of plates round the reactor
    _plate(f, 'torso', (0, 1.205, -0.005), 0.30, 0.17, 0.25, steel, taper=(1.25, 1.08))
    _plate(f, 'torso', (0, 1.375, -0.010), 0.40, 0.19, 0.27, steel, taper=(0.78, 0.80))
    for s in (-1, 1):
        red('torso', (s * 0.100, 1.355, 0.128), 0.155, 0.150, 0.050, taper=(0.86, 0.75), lean=(-10, s * 14, 0))
        for i in range(4): f.put('torso', box((s * 0.105, 1.165 + 0.022 * i, 0.128), 0.085, 0.008, 0.012), scale(steel, 0.45))
    f.put('torso', tube((0, 1.265, 0.120), (0, 1.265, 0.158), 0.052, 0.046, 20), joint)
    f.put('torso', tube((0, 1.265, 0.150), (0, 1.265, 0.161), 0.036, 0.036, 18), (0.55, 0.92, 1.0))
    # Engine on the back
    _plate(f, 'torso', (0, 1.310, -0.185), 0.25, 0.27, 0.12, light, taper=(0.90, 1.0))
    for s in (-1, 1):
        f.put('torso', tube((s * 0.075, 1.36, -0.245), (s * 0.085, 1.56, -0.275), 0.034, 0.040, 14), joint)
        f.put('torso', tube((s * 0.085, 1.556, -0.2745), (s * 0.0852, 1.563, -0.2755), 0.029, 0.029, 12), (0.03, 0.03, 0.03))
    # Rocket pods
    for s in (-1, 1):
        f.put('torso', tube((s * 0.150, 1.440, -0.02), (s * 0.215, 1.520, -0.02), 0.032, 0.032, 10), joint)
        _plate(f, 'torso', (s * 0.225, 1.570, -0.01), 0.155, 0.125, 0.23, steel, bevel=0.12, lines=False)
        f.put('torso', box((s * 0.225, 1.6345, -0.01), 0.125, 0.006, 0.15), cloth, NATION1)
        for i in range(3):
            for j in range(2):
                x, y = s * (0.180 + 0.045 * i), 1.545 + 0.050 * j
                f.put('torso', tube((x, y, 0.100), (x, y, 0.112), 0.0195, 0.0195, 12), (0.04, 0.04, 0.04))
                f.put('torso', tube((x, y, 0.106), (x, y, 0.138), 0.0135, 0.002, 9), (0.78, 0.24, 0.15))
    # Head
    f.put('head', tube((0, 1.45, -0.01), (0, 1.55, -0.005), 0.046, 0.040, 12), joint)
    _plate(f, 'head', (0, 1.595, 0.0), 0.145, 0.115, 0.165, steel, taper=(0.80, 0.80), lines=False)
    _plate(f, 'head', (0, 1.555, 0.062), 0.105, 0.045, 0.065, light, lines=False)
    f.put('head', box((0, 1.603, 0.0785), 0.112, 0.024, 0.012), (0.03, 0.03, 0.04))
    f.put('head', box((0, 1.603, 0.0845), 0.098, 0.010, 0.006), glow)
    f.put('head', outward(skin([[(-0.012, 1.650, 0.066), (0.012, 1.650, 0.066), (0.012, 1.650, -0.075), (-0.012, 1.650, -0.075)], [(-0.004, 1.690, 0.020), (0.004, 1.690, 0.020), (0.004, 1.690, -0.075), (-0.004, 1.690, -0.075)]]), (0, 1.66, 0)), cloth, NATION2)
    for s, top in ((-1, 1.73), (1, 1.80)): f.put('head', tube((s * 0.068, 1.60, -0.045), (s * 0.075, top, -0.060), 0.0050, 0.0020, 5), joint)
    for side, s in (('R', -1), ('L', 1)):
        # Arms: ball joint, shoulder shell in three lames, pistons
        f.put('arm' + side, ball((s * 0.222, 1.405, 0), 0.070, 0.070, 0.070, 14, 9), joint)
        for i in range(3): red('arm' + side, (s * (0.262 + 0.012 * i), 1.455 - 0.050 * i, 0), 0.10 - 0.010 * i, 0.058, 0.205 - 0.020 * i, lean=(0, 0, s * -16), lines=i == 0) if i < 2 else _plate(f, 'arm' + side, (s * 0.284, 1.355, 0), 0.075, 0.055, 0.160, light, lean=(0, 0, s * -16), lines=False)
        f.put('arm' + side, tube((s * 0.226, 1.37, 0), (s * 0.240, 1.17, 0), 0.044, 0.040, 14), joint)
        _piston(f, 'arm' + side, (s * 0.226, 1.34, 0.055), (s * 0.240, 1.19, 0.050), 0.012)
        f.put('arm' + side, tube((s * 0.180, 1.145, 0), (s * 0.300, 1.145, 0), 0.046, 0.046, 16), joint)
        _plate(f, 'fore' + side, (s * 0.246, 1.030, 0.004), 0.145, 0.19, 0.150, steel, taper=(0.86, 0.90))
        _plate(f, 'fore' + side, (s * 0.318, 1.040, 0.004), 0.022, 0.15, 0.110, light, lines=False)
        if side == 'L':
            # A grabbing hand
            f.put('foreL', box((0.250, 0.900, 0.015), 0.085, 0.060, 0.080), joint)
            for k, (x, z) in enumerate(((0.222, 0.045), (0.250, 0.050), (0.278, 0.045), (0.250, -0.030))):
                a, b, c = (x, 0.875, z), (x, 0.830, z + (0.018 if z > 0 else -0.018)), (x, 0.795, z)
                f.put('foreL', tube(a, b, 0.0135, 0.0120, 8), Metal((0.36, 0.37, 0.40)))
                f.put('foreL', tube(b, c, 0.0125, 0.0060, 8), Metal((0.46, 0.47, 0.50)))
        # Legs
        f.put('leg' + side, ball((s * 0.100, 0.900, 0), 0.075, 0.070, 0.078, 14, 8), joint)
        f.put('leg' + side, tube((s * 0.100, 0.90, 0), (s * 0.109, 0.54, 0), 0.052, 0.046, 14), joint)
        _plate(f, 'leg' + side, (s * 0.106, 0.725, 0.010), 0.155, 0.27, 0.165, steel, taper=(1.12, 1.10))
        _plate(f, 'leg' + side, (s * 0.106, 0.735, 0.100), 0.105, 0.19, 0.030, light)
        for dx in (-0.045, 0.045): _piston(f, 'leg' + side, (s * 0.106 + dx, 0.80, -0.088), (s * 0.109 + dx, 0.53, -0.062), 0.013)
        f.put('shin' + side, tube((s * 0.110 - 0.075, 0.505, 0.002), (s * 0.110 + 0.075, 0.505, 0.002), 0.056, 0.056, 18), joint)
        red('shin' + side, (s * 0.110, 0.515, 0.072), 0.105, 0.105, 0.040, taper=(0.8, 0.9), lines=False)
        f.put('shin' + side, tube((s * 0.110, 0.50, 0), (s * 0.110, 0.11, -0.006), 0.045, 0.042, 14), joint)
        _plate(f, 'shin' + side, (s * 0.110, 0.300, -0.004), 0.185, 0.30, 0.190, steel, taper=(0.80, 0.80))
        red('shin' + side, (s * 0.110, 0.305, 0.096), 0.110, 0.23, 0.030, taper=(0.85, 0.7), lean=(-6, 0, 0))
        f.put('shin' + side, ball((s * 0.110, 0.115, -0.004), 0.062, 0.055, 0.062, 14, 8), joint)
        # Feet with toes and a heel spur
        _plate(f, 'shin' + side, (s * 0.110, 0.058, 0.015), 0.165, 0.080, 0.20, steel, taper=(0.78, 0.80), lines=False)
        for dx in (-0.052, 0.0, 0.052): _plate(f, 'shin' + side, (s * 0.110 + dx, 0.030, 0.155), 0.046, 0.056, 0.115, light, taper=(0.9, 0.6), lines=False)
        _plate(f, 'shin' + side, (s * 0.110, 0.034, -0.120), 0.075, 0.062, 0.080, light, taper=(0.9, 0.7), lines=False)
    # Rotary gun in place of the right hand
    at = guns._level(4)
    f.hold('foreR', tube((0, 0, -0.12), (0, 0, 0.02), 0.070, 0.074, 18), steel, at=at)
    f.hold('foreR', tube((0, 0, 0.02), (0, 0, 0.10), 0.062, 0.054, 18), joint, at=at)
    for i in range(6):
        a = 2 * pi * i / 6
        f.hold('foreR', tube((0.031 * cos(a), 0.031 * sin(a), 0.08), (0.031 * cos(a), 0.031 * sin(a), 0.46), 0.0112, 0.0112, 10), guns.GUNMETAL, at=at)
        f.hold('foreR', tube((0.031 * cos(a), 0.031 * sin(a), 0.459), (0.031 * cos(a), 0.031 * sin(a), 0.462), 0.0070, 0.0070, 8), (0.02, 0.02, 0.02), at=at)
    for z in (0.20, 0.32, 0.42): f.hold('foreR', tube((0, 0, z), (0, 0, z + 0.020), 0.047, 0.047, 18), light, at=at)
    guns._flash(f, at, 0.46, 1.3, False)
    return f, WHOLE
