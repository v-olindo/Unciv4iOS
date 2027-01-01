"""The realistic style, continued: planked hulls, sails that fill, and crews with the bodies of real.py on a smaller budget of triangles."""
from math import cos, pi, sin
import numpy as np
import geometry
import kit
import real
import sculpt
import ships
from figure import NATION1, NATION2, PLAIN, Person
from geometry import Leather, add, ball, flat, moved, multiply, plate, ring_points, rotation, scale, skin, smooth, translation, tube
from real import _facing, sheet
from sculpt import _dense


def hull(f, stations, color=kit.WOOD, band=kit.WHITE, band_team=NATION1, below=ships.PITCH, deck=(0.70, 0.54, 0.34), deck_drop=0.04, band_height=0.07):
    """Smooth lines through the stations, laid with planks; pitch below the water, a painted rail with a cap, a planked deck"""
    lines = _dense(stations)
    wood = Leather(color)
    middle = lambda z, y=0.0: (0, y, z)
    levels = 7
    def side(s, z, w, keel, rail, t):
        """From the keel (0) to the rail (1), rounded at the bilge"""
        a = t ** 0.82 * pi / 2
        return (s * w * (0.10 + 0.90 * sin(a) ** 0.72), keel + (rail - keel) * (1 - cos(a)) ** 0.92, z)
    for s in (-1, 1):
        rows = [[side(s, *line, k / levels) for line in lines] for k in range(levels + 1)]
        for k in range(levels):
            strip = skin([rows[k], [add(p, (s * 0.0035, 0, 0)) for p in rows[k + 1]]], None, False)
            wet = np.mean([p[1] for p in rows[k + 1]]) < 0.05
            f.put('hull', smooth(_facing(strip, (0, 0.10, 0))), Leather(below) if wet else scale(wood, 0.88 + 0.14 * ((k * 3) % 4) / 3))
        # Painted rail with a cap
        low = [(p[0] * 1.012 + s * 0.004, p[1] - band_height, p[2]) for p in rows[-1]]
        high = [(p[0] * 1.012 + s * 0.006, p[1] + 0.004, p[2]) for p in rows[-1]]
        f.put('hull', _facing(skin([low, high], None, False), (0, 0.1, 0)), scale(band, 0.92) if band is kit.WHITE else band, band_team)
        for a, b in zip(high, high[1:]): f.put('hull', tube(a, b, 0.011, 0.011, 4, caps=False), scale(wood, 0.72))
        inner = [(p[0] * 0.94, p[1], p[2]) for p in rows[-1]]
        f.put('hull', _facing([flat(*(q for q, _ in reversed(t))) for t in skin([inner, [(x, y - deck_drop - 0.01, z) for x, y, z in inner]], None, False)], (s * 9, 0.2, 0)), scale(wood, 0.80))
    # The ends close
    for z, w, keel, rail in (lines[0], lines[-1]):
        out = -1 if z == lines[0][0] else 1
        rows = [[side(-1, z, w, keel, rail, k / levels), side(1, z, w, keel, rail, k / levels)] for k in range(levels + 1)]
        f.put('hull', _facing(skin(rows, None, False), (0, 0.1, z - out)), wood)
    # Deck in planks
    planks = 7
    for i in range(planks):
        a, b = i / planks * 2 - 1, (i + 1) / planks * 2 - 1
        rows = [[(w * 0.95 * k, rail - deck_drop, z) for z, w, _, rail in lines] for k in (a, b)]
        f.put('hull', _facing(skin(rows, None, False), (0, -5, 0)), Leather(scale(deck, (0.90, 1.0, 0.95)[i % 3])))


def prow(f, foot, points, radius=0.035, color=kit.DARK_WOOD, tip=None, tip_team=PLAIN):
    path = _dense([(y, z, radius * (1 - 0.5 * i / len(points))) for i, (y, z) in enumerate([foot] + points)])
    last = len(path) - max(2, len(path) // 4)
    for i, ((y0, z0, r0), (y1, z1, r1)) in enumerate(zip(path, path[1:])):
        end = tip and i >= last
        f.put('hull', tube((0, y0, z0), (0, y1, z1), r0, r1, 8, caps=i == len(path) - 2), tip if end else color, tip_team if end else PLAIN)
    y, z, r = path[-1]
    f.put('hull', ball((0, y, z), r * 1.5, r * 1.5, r * 1.5, 8, 5), tip or color, tip_team if tip else PLAIN)


def oars(f, stations, rowlock, length=0.46, reach=0.9, color=(0.82, 0.68, 0.44)):
    x, y = rowlock
    wood = Leather(color)
    for bone, s in (('oarsR', -1), ('oarsL', 1)):
        for z in stations:
            end = (s * (x + length * reach), -0.03, z)
            start = (s * x * 0.9, y + 0.01, z)
            f.put(bone, tube(start, end, 0.0075, 0.0060, 5, caps=False), wood)
            a, b = geometry.lerp(start, end, 0.80), geometry.lerp(start, end, 1.06)
            blade = [(a, 0.006), (geometry.lerp(a, b, 0.35), 0.020), (b, 0.022)]
            f.put(bone, _facing(skin([[(p[0], p[1], p[2] - w) for p, w in blade], [(p[0], p[1], p[2] + w) for p, w in blade]], None, False), (0, -9, z)), scale(wood, 0.92))


def square_sail(f, z, low, high, width, color=ships.CANVAS, team=PLAIN, stripes=0, stripe=kit.WHITE, stripe_team=NATION1, belly=0.14, narrow=1.0, bone='sail'):
    """Panels of cloth sewn together, bellied by the wind, pulled in at the corners"""
    panels = 2 * stripes + 1 if stripes else 5
    per, rows = 3, 9
    def at(u, v):
        half = width / 2 * (narrow + (1 - narrow) * v) * (1 - 0.05 * sin(pi * v))
        swell = belly * (1 - abs(u) ** 2.4 * 0.75) * sin(pi * (0.10 + 0.80 * v)) ** 0.8
        return (u * half, low + (high - low) * v + 0.035 * (1 - v) ** 2 * (1 - u * u), z + swell + 0.006 * sin(u * 22) * (1 - v))
    for i in range(panels):
        us = [(i + k / per) / panels * 2 - 1 for k in range(per + 1)]
        striped = stripes and i % 2 == 1
        cloth = smooth(_facing(skin([[at(u, j / rows) for u in us] for j in range(rows + 1)], None, False), (0, (low + high) / 2, z - 3)))
        tone = scale(stripe if striped else color, 1.0 if stripes else (0.95, 1.0)[i % 2])
        f.put(bone, cloth, tone, stripe_team if striped else team)
        if i: # seams
            for j in range(rows): f.put(bone, tube(at(us[0], j / rows), at(us[0], (j + 1) / rows), 0.003, 0.003, 3, caps=False), scale(color, 0.72))
    f.put(bone, tube((-width / 2 - 0.05, high + 0.008, z), (0, high + 0.012, z), 0.010, 0.017, 7), kit.WOOD)
    f.put(bone, tube((width / 2 + 0.05, high + 0.008, z), (0, high + 0.012, z), 0.010, 0.017, 7), kit.WOOD)
    for i in range(9):
        x = width * (i / 8 - 0.5) * 0.96
        f.put(bone, tube((x, high - 0.012, z), (x, high + 0.026, z), 0.020, 0.020, 6, caps=False), ships.ROPE)


def lateen_sail(f, z, low, high, length, color=ships.CANVAS, team=PLAIN, bone='sail', yard_y=None):
    front, back, clew = (0.03, low, z + length * 0.55), (0.03, high, z - length * 0.45), (0.16, low - 0.02, z - length * 0.50)
    rows, count = [], 9
    for j in range(count + 1):
        v = j / count
        a, b = geometry.lerp(back, front, v), geometry.lerp(clew, front, v)
        rows.append([add(geometry.lerp(a, b, k / 7), (0.13 * sin(pi * k / 7) * sin(pi * min(1, 0.15 + v * 0.8)) * length, 0, 0)) for k in range(8)])
    cloth = [tuple((p, geometry.unit(add(n if n[0] > 0 else scale(n, -1), (0.2, 0.9, 0.5)))) for p, n in t) for t in smooth(_facing(skin(rows, None, False), (-9, 0.5, z)))]
    f.put(bone, cloth, color, team)
    ahead, behind = add(front, scale(add(front, scale(back, -1)), 0.06)), add(back, scale(add(back, scale(front, -1)), 0.06))
    half = geometry.lerp(ahead, behind, 0.5)
    for end in (ahead, behind): f.put(bone, tube(half, end, 0.019, 0.009, 7), kit.WOOD)


def rigging(f, z, top, ends):
    for x, y, end in ends:
        a, b = (0, top, z), (x, y, end)
        middle = add(geometry.lerp(a, b, 0.5), (0, -0.018, 0))
        for p, q in ((a, middle), (middle, b)): f.put('hull', tube(p, q, 0.0038, 0.0038, 4, caps=False), ships.ROPE)


def mast(f, z, foot, top, radius=0.026):
    f.put('hull', tube((0, foot, z), (0, top, z), radius, radius * 0.6, 10), kit.WOOD)
    f.put('hull', ball((0, top, z), radius * 0.9, radius * 0.7, radius * 0.9, 8, 5), kit.DARK_WOOD)
    for k in (0.03, 0.30, 0.62): f.put('hull', tube((0, foot + (top - foot) * k, z), (0, foot + (top - foot) * k + 0.022, z), radius * 1.10, radius * 1.10, 9, caps=False), ships.ROPE)


def shields(f, stations, x, y, radius=0.075):
    for s in (-1, 1):
        for i, z in enumerate(stations):
            at = multiply(translation((s * x, y, z)), rotation(0, 90 * s, 0))
            f.put('hull', moved(plate(ring_points(radius, radius, 16), 0.008, 0.012), at), kit.LEATHER)
            f.put('hull', moved(plate(ring_points(radius * 0.88, radius * 0.88, 16), 0.008, 0.014), multiply(at, translation((0, 0, 0.004)))), scale(kit.WHITE, 0.92), NATION1 if i % 2 == 0 else NATION2)
            f.put('hull', moved(ball((0, 0, 0.018), radius * 0.26, radius * 0.26, 0.014, 9, 5), at), kit.BRONZE)


def eyes(f, x, y, z, turn=12, size=0.065):
    """Apotropaic eyes of painted marble"""
    for s in (-1, 1):
        at = multiply(translation((s * x, y, z)), rotation(0, s * (90 - turn), 0))
        almond = [(size * 1.5 * cos(a), size * 0.75 * sin(a) * abs(sin(a)) ** 0.35) for a in (2 * pi * i / 18 for i in range(18))]
        f.put('hull', moved(plate(almond, 0.008), at), (0.94, 0.92, 0.86))
        for k, c in ((0.58, (0.20, 0.32, 0.46)), (0.30, (0.04, 0.04, 0.06))): f.put('hull', moved(plate(ring_points(size * k, size * k, 12), 0.006), multiply(at, translation((0, 0, 0.007 if k > 0.4 else 0.011)))), c)
        f.put('hull', moved(sheet([[(a * 1.12, b * 1.30 + 0.012, 0.004) for a, b in almond[1:9]], [(a * 1.12, b * 1.30 + 0.026, 0.004) for a, b in almond[1:9]]], 0.004, (0, 0, -1)), at), (0.10, 0.08, 0.08))


def sailor(p, skin=(0.72, 0.52, 0.38), cloth=kit.WHITE, team=NATION1, hair=(0.14, 0.10, 0.08), legs=True, helmet=None):
    before, sculpt.KEEP = sculpt.KEEP, 0.36
    try:
        real.body(p, skin, cloth, team, covered=not legs)
        kit.tunic(p, cloth, 0.34, team)
        kit.belt(p, kit.LEATHER)
        if helmet: kit.crested_helmet(p, helmet if getattr(helmet, 'material', 0) else geometry.Metal(helmet), kit.WHITE, NATION2)
        else: real.short_hair(p, hair)
        p.finish_now()
    finally: sculpt.KEEP = before


NAMES = ('hull', 'prow', 'oars', 'square_sail', 'lateen_sail', 'rigging', 'mast', 'shields', 'eyes', 'sailor')
