"""Shapes that are not made of boxes: thatch that sweeps down and lifts over a door, mud walls with soft corners, log walls, bark vaults, and the things that
stand about at a house. Used by first.py and land of the first era. Sizes: 0.0185 is a metre (a storey of 2.7 m is 0.05)."""
import math
import numpy as np
from mesh import Model, Paint, FOOT, WALL, ROOF, PLAIN, NATION1, NATION2

METRE = 0.0185
THATCH = Paint("thatch", (1.0, 0.97, 0.92), ROOF)
DAUB = Paint("plaster", (0.98, 0.90, 0.78), WALL)
MUD = Paint("plaster", (0.96, 0.84, 0.68), WALL)
WATTLE = Paint("wattle", (0.80, 0.66, 0.50))
WOOD = Paint("planks", (0.60, 0.46, 0.33))
OLDWOOD = Paint("planks", (0.56, 0.52, 0.46))
LOG = Paint("planks", (0.50, 0.36, 0.25))
BARK = Paint("planks", (0.46, 0.35, 0.26))
HOLE = Paint("planks", (0.10, 0.075, 0.055))
ROUGH = Paint("rubble", (0.86, 0.82, 0.75))
CLAY = Paint("plaster", (0.74, 0.43, 0.28))
REED = Paint("wattle", (0.95, 0.82, 0.55))
STRAWY = Paint("thatch", (0.95, 0.80, 0.52))
ASH = Paint("plaster", (0.30, 0.28, 0.27))


def tinted(paint, r, g, b): return Paint(paint.strip, (paint.color[0] * r, paint.color[1] * g, paint.color[2] * b), paint.slot, paint.scale)


class Wobble:
    """Smooth noise in space, so that parts that meet are bent alike"""
    def __init__(self, seed, size=0.03):
        rng = np.random.default_rng(seed)
        self.k = rng.normal(0, 1 / size, (7, 3))
        self.p = rng.uniform(0, 6.28, 7)

    def __call__(self, p): return float(np.sin(self.k @ np.asarray(p, float) + self.p).mean()) * 1.6


def grid(m, points, paint, us, vs, colour=None, wrap=False, smooth_rows=True):
    """Skin over rows of points, bottom to top, each running to the right as seen from outside. [colour](row, column, point): what the paint is multiplied with"""
    p = np.array(points, float)
    rows, cols = p.shape[:2]
    def along(a, axis, closed):
        if closed:
            core = a[:, :-1]
            d = np.roll(core, -1, axis) - np.roll(core, 1, axis)
            return np.concatenate([d, d[:, :1]], 1)
        d = np.empty_like(a)
        s = [slice(None)] * 3
        def at(i): t = list(s); t[axis] = i; return tuple(t)
        d[at(slice(1, -1))] = a[at(slice(2, None))] - a[at(slice(None, -2))]
        d[at(0)], d[at(-1)] = a[at(1)] - a[at(0)], a[at(-1)] - a[at(-2)]
        return d
    right, up = along(p, 1, wrap), along(p, 0, False)
    n = np.cross(right, up)
    length = np.linalg.norm(n, axis=2)
    for r in range(rows):       # where a row is a single point
        bad = length[r] < 1e-9
        if bad.any(): n[r][bad] = n[r - 1 if r else 1][bad]
    n /= np.maximum(np.linalg.norm(n, axis=2), 1e-9)[..., None]
    ids = [[m.vertex(p[r, c], n[r, c], us[c], vs[r], paint if colour is None else tinted(paint, *colour(r, c, p[r, c]))) for c in range(cols)] for r in range(rows)]
    for r in range(rows - 1):
        for c in range(cols - 1):
            a, b, d, e = ids[r][c], ids[r][c + 1], ids[r + 1][c], ids[r + 1][c + 1]
            if np.linalg.norm(p[r, c] - p[r, c + 1]) > 1e-6: m.tri.append((a, b, e))
            if np.linalg.norm(p[r + 1, c] - p[r + 1, c + 1]) > 1e-6: m.tri.append((a, e, d))


def outline(w, d, sides=16, power=2.0, turn=0.0):
    """Closed, counterclockwise from above beginning at the front: an oval, with a higher [power] a rectangle with round corners. Last is first."""
    out = []
    if power >= 5:      # corners get the points, and sides as many as light needs
        r = min(w, d) * (0.9 / power)
        per = 1 if sides <= 8 else 3
        cut = 0 if sides <= 8 else max(1, sides // 9)
        corners = [(1, 1, 0.0), (1, -1, math.pi / 2), (-1, -1, math.pi), (-1, 1, math.pi * 1.5)]
        for k, (sx, sz, a0) in enumerate(corners):
            for i in range(per + 1):
                a = a0 + math.pi / 2 * (i / per)
                out.append((sx * (w / 2 - r) + r * math.sin(a), sz * (d / 2 - r) + r * math.cos(a)))
            n = corners[(k + 1) % 4]
            p, q = out[-1], (n[0] * (w / 2 - r) + r * math.sin(n[2]), n[1] * (d / 2 - r) + r * math.cos(n[2]))
            out += [(p[0] + (q[0] - p[0]) * i / (cut + 1), p[1] + (q[1] - p[1]) * i / (cut + 1)) for i in range(1, cut + 1)]
        return out + [out[0]]
    for i in range(sides + 1):
        a = 2 * math.pi * (i % sides) / sides + turn
        s, c = math.sin(a), math.cos(a)
        k = (abs(s) ** power + abs(c) ** power) ** (-1 / power)
        out.append((w / 2 * s * k, d / 2 * c * k))
    return out


def around(points):
    """Length along an outline up to each point, in repeats of the texture"""
    u = [0.0]
    for a, b in zip(points, points[1:]): u.append(u[-1] + math.hypot(b[0] - a[0], b[1] - a[1]) * 640 / 512)
    return u


# --- walls ---

def round_wall(m, w, d, h, paint, sides=16, power=2.0, batter=0.03, foot=None, seed=1, lean=0.0015):
    """Wall on an oval or soft rectangle, a little uneven. [foot]: paint of the lowest part, stones or damp"""
    if m.far: sides = max(6, sides // 2)
    o = outline(w, d, sides, power)
    wob = Wobble(seed)
    hs = [FOOT, 0.0, h * 0.22, h * 0.6, h] if m.fine else [FOOT, h]
    rows = []
    for y in hs:
        k = 1 + batter * (1 - max(y, 0) / h)
        rows.append([(x * k + wob((x, y, z)) * lean, y, z * k + wob((z, y, x)) * lean) for x, z in o])
    us = around(o)
    def colour(r, c, p):
        low = max(0.0, 1 - max(p[1], 0) / (h * 0.45))
        f = 1 + 0.10 * wob(p * 0.6) - 0.22 * low
        return f, f * (1 - 0.03 * low), f * (1 - 0.06 * low)
    grid(m, rows, paint, us, [min(1.0, max(y + 0.0, 0) * 640 / m.heights[paint.strip]) for y in hs], colour, wrap=True)
    if foot is not None and m.fine:
        hs2 = [FOOT, h * 0.16, h * 0.20]
        rows = [[(x * (1.05 if k < 2 else 1.0) + wob((x, y, z)) * 0.002, y + (wob((x * 2, 1, z * 2)) * 0.003 if k else 0), z * (1.05 if k < 2 else 1.0)) for x, z in o] for k, y in enumerate(hs2)]
        grid(m, rows, foot, us, [0, 0.35, 0.4], None, wrap=True)
    return h


def door(m, x, z, turn=0.0, w=0.022, h=0.030, y=0.0, frame=WOOD, leaf=None, narrow=1.0, sill=True):
    """Doorway in a wall whose outside is +z after [turn]: dark opening between posts under a lintel. [narrow]: width at the top. [leaf]: an open door"""
    with m.at(x, z, y, turn):
        t = w * narrow
        m.face([(-w / 2, -0.01, 0.0018), (w / 2, -0.01, 0.0018), (t / 2, h, 0.0018), (-t / 2, h, 0.0018)], [(0, 0), (.04, 0), (.04, .8), (0, .8)], HOLE)
        if m.far: return
        r = 0.0021
        for s in (1, -1): m.bar((s * (w / 2 + r * 0.6), -0.01, 0.002), (s * (t / 2 + r * 0.6), h + 0.001, 0.002), r, frame)
        m.bar((-t / 2 - 0.006, h + r * 0.8, 0.0025), (t / 2 + 0.006, h + r * 0.8, 0.0025), r * 1.25, frame)
        if sill: m.box(w * 1.5, 0.0035, 0.009, tinted(ROUGH, 0.9, 0.9, 0.9), 0, 0, 0.006, foot=-0.02)
        if leaf is not None:
            a = 1.15
            q = [(-w / 2, 0.001, 0.003), (-w / 2 - w * 0.86 * math.cos(a), 0.001, 0.003 + w * 0.86 * math.sin(a)), (-w / 2 - w * 0.86 * math.cos(a), h * 0.97, 0.003 + w * 0.86 * math.sin(a)), (-w / 2, h * 0.97, 0.003)]
            uv = [(0, 0), (.04, 0), (.04, .8), (0, .8)]
            m.face(q, uv, leaf)
            m.face([q[1], q[0], q[3], q[2]], uv, leaf)


def window(m, x, z, y, turn=0.0, w=0.011, h=0.010, frame=WOOD):
    with m.at(x, z, y, turn):
        m.face([(-w / 2, 0, 0.0016), (w / 2, 0, 0.0016), (w / 2, h, 0.0016), (-w / 2, h, 0.0016)], [(0, 0), (.02, 0), (.02, .3), (0, .3)], HOLE)
        if m.fine: m.bar((-w / 2 - 0.004, h + 0.001, 0.0018), (w / 2 + 0.004, h + 0.001, 0.0018), 0.0016, frame, sides=3)


def log_wall(m, a, b, h, count=6, r=None, paint=LOG, ends=0.008):
    """Logs laid on each other from a to b (x, z), crossing at the corners"""
    a, b = np.array(a, float), np.array(b, float)
    along = (b - a) / np.linalg.norm(b - a)
    r = r or h / count / 2
    if m.far:
        m.sheet((a[0], FOOT, a[1]), (b[0], FOOT, b[1]), (b[0], h, b[1]), (a[0], h, a[1]), paint.on("logs") if False else paint)
        return
    m.sheet((a[0], FOOT, a[1]), (b[0], FOOT, b[1]), (b[0], r, b[1]), (a[0], r, a[1]), tinted(ROUGH, 0.8, 0.8, 0.8))
    for i in range(count):
        e = ends * (0.75 + 0.5 * m.rng.random())
        p, q = a - along * e, b + along * e
        f = m.rng.uniform(0.80, 1.14)
        m.bar((p[0], r + 2 * r * i, p[1]), (q[0], r + 2 * r * i, q[1]), r * 1.06, tinted(paint, f, f, f), sides=6)


# --- roofs ---

def thatch_round(m, w, d, eave, rise, ridge=0.0, paint=THATCH, sides=18, power=2.0, bulge=0.10, thick=0.011, lift=None, rag=0.0022, seed=1, moss=0.4, steps=5, sooty=True, sag=0.0):
    """Roof over an oval or soft rectangle [w] by [d] at the eaves, drawn up to a point or a ridge [ridge] long along x. [bulge]: outwards, or hollow if negative.
    [lift]: list of (angle from the front, half width in radians, height), where the eaves rise over a door."""
    if m.far: sides, steps = max(7, sides // 2), 2
    o = outline(w, d, sides, power)
    wob, fine = Wobble(seed, 0.035), Wobble(seed + 9, 0.010)
    us = [u * 2 for u in around(o)]
    def raised(x, z):
        a = math.atan2(x, z)
        return sum(h * max(0.0, math.cos(min(math.pi / 2, abs((a - at + math.pi) % (2 * math.pi) - math.pi) / half * math.pi / 2))) ** 1.4 for at, half, h in (lift or ()))
    def point(x, z, t, drop=0.0, out=1.0):
        rx = max(-ridge / 2, min(ridge / 2, x * 0.98))
        up = raised(x, z)
        y = eave + up * (1 - t) ** 2 + (rise) * (t + bulge * math.sin(math.pi * t)) - sag * math.sin(math.pi * min(1, t)) - drop
        px, pz = x * out * (1 - t) + rx * t, z * out * (1 - t)
        if t < 0.98:
            k = wob((px, y, pz)) * 0.0022 + (fine((px * 1.3, 0, pz * 1.3)) * rag if t < 0.02 else 0)
            y += k
        return px, y, pz
    ts = [i / steps for i in range(1, steps)] + [0.94 if m.fine else 1.0, 1.0][:2 if m.fine else 1]
    rows, vs = [], []
    if m.fine:
        rows.append([point(x, z, 0.20, thick * 1.25) for x, z in o[:]]); vs.append(0.0)
        rows.append([point(x, z, 0.02, thick, 0.985) for x, z in o]); vs.append(0.02)
        rows.append([point(x, z, 0.0, thick * 0.45, 1.012) for x, z in o]); vs.append(0.05)
    rows.append([point(x, z, 0.03 if m.fine else 0.0) for x, z in o]); vs.append(0.10 if m.fine else 0.0)
    for t in ts:
        rows.append([point(x, z, t) for x, z in o]); vs.append(0.10 + 0.88 * t)
    top = eave + rise
    def colour(r, c, p):
        high = max(0.0, min(1.0, (p[1] - eave) / rise))
        f = 1.0 + 0.16 * wob(p * 0.8) + 0.10 * fine(p)
        if r < 2 and m.fine: f *= 0.55
        elif r == 2 and m.fine: f *= 0.86
        g = moss * max(0.0, wob(p * 0.5 + 3) + 0.25) * (1 - high) * (1.0 if p[2] < w else 1)
        k = 1 - (0.28 * max(0.0, high - 0.82) / 0.18 if sooty else 0)
        return f * k * (1 - 0.30 * g), f * k * (1 - 0.02 * g), f * k * (1 - 0.34 * g)
    grid(m, rows, paint, us, vs, colour, wrap=True)
    return top


def thatch_gable(m, w, d, eave, rise, paint=THATCH, parts=6, thick=0.011, bulge=0.05, sag=0.004, seed=1, moss=0.4, rag=0.002, over=0.0, flare=0.0, lean=0.0):
    """Pitched roof with a soft ridge along x, [w] by [d] at the eaves, thick at eaves and verges. [flare]: how much longer the ridge is than the eaves, at each end"""
    if m.far: parts = 1
    wob, fine = Wobble(seed, 0.035), Wobble(seed + 9, 0.010)
    ts = [0.0, 0.33, 0.68, 0.93, 1.0] if m.fine else [0.0, 1.0]
    def point(i, side, t, drop=0.0):
        x = (i / parts - 0.5) * (w + 2 * flare * t)
        z = side * d / 2 * (1 - t)
        y = eave + rise * (t + bulge * math.sin(math.pi * t)) - sag * math.sin(math.pi * i / parts) * (0.35 + 0.65 * t) - drop
        y += wob((x, y, z)) * 0.0020 + (fine((x * 1.4, 0, z)) * rag if t < 0.01 else 0)
        return x, y, z
    def colour(r, c, p):
        high = max(0.0, min(1.0, (p[1] - eave) / rise))
        f = 1.0 + 0.16 * wob(p * 0.8) + 0.10 * fine(p)
        g = moss * max(0.0, wob(p * 0.5 + 3) + 0.25) * (1 - 0.7 * high)
        return f * (1 - 0.30 * g), f * (1 - 0.02 * g), f * (1 - 0.34 * g)
    us = [i / parts * w * 2 * 640 / 512 for i in range(parts + 1)]
    for side in (1, -1):
        order = range(parts + 1) if side > 0 else range(parts, -1, -1)
        rows, vs = [], []
        if m.fine:
            rows.append([(x, y, z * 0.86) for x, y, z in (point(i, side, 0.0, thick * 0.9) for i in order)]); vs.append(0.0)
            rows.append([point(i, side, 0.0, thick) for i in order]); vs.append(0.02)
            rows.append([(x, y, z * 1.015) for x, y, z in (point(i, side, 0.0, thick * 0.4) for i in order)]); vs.append(0.06)
        for t in ts: rows.append([point(i, side, t) for i in order]); vs.append(0.10 + 0.88 * t)
        dark = lambda r, c, p: tuple(k * (0.55 if r < 2 else 0.88 if r == 2 else 1) for k in colour(r, c, p)) if m.fine else colour(r, c, p)
        grid(m, rows, paint, us, vs, dark)
    if m.far: return eave + rise
    for end in (0, parts):      # verges
        outer = [point(end, 1, t) for t in ts] + [point(end, -1, t) for t in reversed(ts[:-1])]
        inner = [(x, y - thick, z) for x, y, z in outer]
        rows = [inner, outer] if end else [inner[::-1], outer[::-1]]
        grid(m, rows, tinted(paint, 0.80, 0.78, 0.74), [i * 0.02 for i in range(len(outer))], [0.0, 0.12])
    return eave + rise


def gable_wall(m, w, d, h, rise, paint, x):
    """Triangle under a pitched roof at the end [x] of a block [d] deep, standing on a wall of height [h]"""
    s = 1 if x > 0 else -1
    k = m.heights[paint.strip]
    m.face([(x, h - 0.002, s * d / 2), (x, h - 0.002, -s * d / 2), (x, h + rise, 0)], [(0, 0), (d * 640 / 512, 0), (d * 320 / 512, min(1, rise * 640 / k))], paint)


def ridge_sticks(m, w, y, count=6, size=0.014, paint=OLDWOOD, sag=0.004, spread=0.5):
    """Crossed poles that hold down the ridge"""
    if m.far: return
    for i in range(count):
        x = ((i + 0.5) / count - 0.5) * w * 0.94
        low = y - sag * math.sin(math.pi * (i + 0.5) / count)
        for s in (1, -1): m.bar((x, low - size * 0.50, s * size * 0.62), (x + 0.0012 * s, low + size * 0.24, -s * size * 0.26), 0.00095, paint, 0.0007, sides=3)


def vault(m, w, d, h, paint, parts=6, arch=7, foot=0.0, seed=3, ribs=0, power=2.4):
    """Barrel of bent poles covered with bark or mats, along x, standing on the ground"""
    if m.far: parts, arch = 1, 4
    wob = Wobble(seed, 0.03)
    def point(i, k):
        a = math.pi * k / arch
        c, s = math.cos(a), math.sin(a)
        f = (abs(c) ** power + abs(s) ** power) ** (-1 / power)
        x, y, z = (i / parts - 0.5) * w, foot + h * s * f, c * f * d / 2
        return x, (y if 0 < k < arch else FOOT) + wob((x, y, z)) * 0.0015 * (0 < k < arch), z + wob((z, y, x)) * 0.0012
    rows = [[point(i, k) for i in range(parts + 1)] for k in range(arch + 1)]
    def colour(r, c, p):
        f = 1 + 0.16 * wob(p) + 0.12 * (1 if (c + r) % 2 else -1) * 0.5
        return f, f * 0.99, f * 0.97
    grid(m, rows, paint, [i / parts * w * 640 / 512 for i in range(parts + 1)], [(k % 2) * 0.96 + 0.02 for k in range(arch + 1)], colour)
    for s in (1, -1):
        rim = [point(parts if s > 0 else 0, k) for k in range(arch + 1)]
        x = rim[0][0]
        base = [(x, FOOT, q[2]) for q in rim]
        order = rim if s > 0 else rim[::-1]
        m.face([(x, FOOT, order[0][2])] + [q for q in order[1:-1]] + [(x, FOOT, order[-1][2])], [(q[2] * 1.25 + 0.5, max(0, min(1, q[1] * 640 / m.heights[paint.strip] * 0.6))) for q in order], tinted(paint, 0.86, 0.85, 0.84))
    if m.fine and ribs:
        for i in range(ribs):
            x = ((i + 0.5) / ribs - 0.5) * w
            pts = []
            for k in range(1, arch):
                a = math.pi * k / arch
                c, s = math.cos(a), math.sin(a)
                f = (abs(c) ** power + abs(s) ** power) ** (-1 / power) * 1.02
                pts.append((x, foot + h * s * f, c * f * d / 2))
            for p, q in zip(pts, pts[1:]): m.bar(p, q, 0.0012, OLDWOOD, sides=3)
    return h


def mud_block(m, w, d, h, paint=MUD, x=0.0, z=0.0, y=0.0, power=7.0, sides=20, lip=0.006, sunk=0.008, roof=None, batter=0.05, seed=2, beams=0, beam_side=1):
    """House of mud brick under plaster: soft corners, a flat roof behind a low lip, ends of the roof beams in the wall. Returns the height of the roof"""
    roof = roof or Paint("dirt", (1.10, 1.0, 0.86))
    if m.far: sides = 8
    wob = Wobble(seed, 0.04)
    with m.at(x, z, y):
        o = outline(w, d, sides, power, math.pi / sides if False else 0.0)
        us = around(o)
        low = FOOT if y == 0 else -0.002
        levels = [(low, 1 + batter), (0.0, 1 + batter), (h * 0.25, 1 + batter * 0.6), (h * 0.72, 1 + batter * 0.1), (h - 0.001, 1.0), (h + 0.0005, 1 - 0.012), (h - 0.0005, 1 - 2 * lip / min(w, d)), (h - sunk, 1 - 2.2 * lip / min(w, d))] if m.fine else [(low, 1.03), (h, 1.0)]
        rows = []
        for v, k in levels:
            rows.append([(px * k + wob((px, v, pz)) * 0.0014, v + (wob((px * 1.5, 0, pz * 1.5)) * 0.0016 if v > h * 0.9 else 0), pz * k + wob((pz, v, px)) * 0.0014) for px, pz in o])
        def colour(r, c, p):
            damp = max(0.0, 1 - max(p[1], 0) / (h * 0.35))
            f = (1 + 0.12 * wob(p * 0.7)) * (1 - 0.20 * damp) * (1.06 if p[1] > h * 0.95 else 1)
            return f, f * (1 - 0.02 * damp), f * (1 - 0.05 * damp)
        grid(m, rows, paint, us, [min(1.0, max(v, 0) * 640 / 32) for v, _ in levels], colour, wrap=True)
        inner = rows[-1][:-1]
        level = h - sunk if m.fine else h
        ids = [m.vertex((px, level, pz), (0, 1, 0), 0.3 + px * 1.25, min(0.98, max(0.02, 0.5 - pz * 640 / 48 * 0.5)), tinted(roof, *(3 * [1 + 0.15 * wob((px, 1, pz))]))) for px, _, pz in inner]
        centre = m.vertex((0, level, 0), (0, 1, 0), 0.3, 0.5, roof)
        for i in range(len(ids)): m.tri.append((centre, ids[i], ids[(i + 1) % len(ids)]))
        if beams and m.fine:
            for i in range(beams):
                bx = ((i + 0.5) / beams - 0.5) * w * 0.86
                for s in ((1, -1) if beam_side == 0 else (beam_side,)):
                    m.bar((bx, h - sunk - 0.004, s * (d / 2 - 0.004)), (bx, h - sunk - 0.004, s * (d / 2 + 0.006 + 0.002 * (i % 2))), 0.0016, LOG, sides=5)
    return y + level


# --- what stands about ---

def jar(m, x, z, h=0.014, y=0.0, paint=CLAY):
    if m.far: return
    m.lathe([(h * 0.20, y), (h * 0.40, y + h * 0.42), (h * 0.36, y + h * 0.70), (h * 0.17, y + h * 0.86), (h * 0.23, y + h)], 7, tinted(paint, *(3 * [m.rng.uniform(0.82, 1.15)])), x, 0, z)
    m.disc(h * 0.19, y + h * 0.95, HOLE, 6, x, z)


def basket(m, x, z, r=0.007, y=0.0, full=(0.85, 0.66, 0.30)):
    if m.far: return
    m.lathe([(r * 0.75, y), (r, y + r * 0.9)], 8, tinted(REED, 0.75, 0.68, 0.6), x, 0, z)
    m.lathe([(r * 0.92, y + r * 0.82), (r * 0.5, y + r * 1.25), (0, y + r * 1.4)], 7, Paint("garden", full) if False else Paint("plaster", full), x, 0, z)


def woodpile(m, x, z, turn=0.0, w=0.034, rows=3):
    """Logs stacked with their cut ends to the front"""
    if m.far: return
    r = 0.0030
    with m.at(x, z, 0, turn):
        for k in range(rows):
            n = int(w / (2 * r)) - k % 2
            for i in range(n):
                px = (i - (n - 1) / 2) * 2 * r
                f = m.rng.uniform(0.8, 1.2)
                y = r * 0.9 + k * r * 1.75
                m.bar((px, y, -0.009), (px, y, 0.009 + m.rng.uniform(-0.001, 0.0015)), r, tinted(LOG, f, f, f), sides=5)
                tip = len(m.pos) - 5
                for q in range(tip, len(m.pos)): m.col[q] = (0.86 * f, 0.68 * f, 0.46 * f)


def ladder(m, a, b, width=0.010, rungs=6):
    if m.far: return
    a, b = np.array(a, float), np.array(b, float)
    flat = np.array((b[0] - a[0], 0, b[2] - a[2]))
    side = np.array((-flat[2], 0, flat[0])) / max(np.linalg.norm(flat), 1e-9) * width / 2
    for s in (1, -1): m.bar(a + side * s, b + side * s, 0.0012, OLDWOOD, sides=4)
    for i in range(rungs):
        p = a + (b - a) * (i + 0.7) / (rungs + 0.2)
        m.bar(p - side * 1.15, p + side * 1.15, 0.0009, OLDWOOD, sides=3)


def hearth(m, x, z, r=0.010):
    """Ring of stones with ash and a few sticks, perhaps a pot"""
    if m.far: return
    m.disc(r, 0.0016, ASH, 9, x, z)
    for i in range(9):
        a = i * 2 * math.pi / 9 + 0.2
        s = m.rng.uniform(0.0020, 0.0032)
        m.lathe([(s * 1.1, -0.002), (s * 1.2, s * 0.6), (0, s * 1.5)], 5, tinted(ROUGH, *(3 * [m.rng.uniform(0.6, 0.95)])), x + math.sin(a) * r, 0, z + math.cos(a) * r, turn=a)
    for i in range(4):
        a = i * 1.7
        m.bar((x + math.cos(a) * r * 0.7, 0.002, z + math.sin(a) * r * 0.7), (x - math.cos(a) * r * 0.1, 0.0065, z - math.sin(a) * r * 0.1), 0.0011, tinted(LOG, 0.5, 0.45, 0.42), sides=3)


def hurdle(m, points, h=0.018, paint=None, post=True):
    """Fence of woven rods through (x, z) points"""
    paint = paint or tinted(WATTLE, 0.95, 0.9, 0.85)
    for (x0, z0), (x1, z1) in zip(points, points[1:]):
        length = math.hypot(x1 - x0, z1 - z0)
        top0, top1 = (h * m.rng.uniform(0.90, 1.06) for _ in range(2))
        for s in (1, -1):
            a, b = ((x0, z0), (x1, z1)) if s > 0 else ((x1, z1), (x0, z0))
            t, u = (top0, top1) if s > 0 else (top1, top0)
            m.face([(a[0], -0.02, a[1]), (b[0], -0.02, b[1]), (b[0], u, b[1]), (a[0], t, a[1])], [(0, 0), (length * 1.25, 0), (length * 1.25, .65), (0, .65)], paint)
        if m.far or not post: continue
        n = max(1, int(length / 0.014))
        for i in range(n + 1):
            k = i / n
            x, z = x0 + (x1 - x0) * k, z0 + (z1 - z0) * k
            m.bar((x, -0.01, z), (x, h * m.rng.uniform(1.06, 1.28), z), 0.0012, OLDWOOD, 0.0009, sides=3)


def rail_fence(m, points, h=0.020):
    """Posts with two crooked rails"""
    for (x0, z0), (x1, z1) in zip(points, points[1:]):
        length = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(round(length / 0.034))) if m.fine else 1
        last = None
        for i in range(n + 1):
            k = i / n
            p = (x0 + (x1 - x0) * k, h * m.rng.uniform(0.9, 1.15), z0 + (z1 - z0) * k)
            if m.fine: m.bar((p[0], -0.01, p[2]), p, 0.0016, OLDWOOD, 0.0012, sides=4)
            if last:
                for e in (0.42, 0.84) if m.fine else (0.7,): m.bar((last[0], h * e * m.rng.uniform(0.9, 1.1), last[2]), (p[0], h * e * m.rng.uniform(0.9, 1.1), p[2]), 0.0013, OLDWOOD, sides=3)
            last = p


def rack(m, x, z, turn=0.0, w=0.034, h=0.026, cloth=None):
    """Poles with a hide or cloth stretched on them to dry"""
    if m.far: return
    with m.at(x, z, 0, turn):
        for s in (1, -1): m.bar((s * w / 2, -0.01, 0), (s * w / 2, h * 1.08, 0), 0.0013, OLDWOOD, 0.001, sides=3)
        m.bar((-w / 2 - 0.004, h, 0), (w / 2 + 0.004, h, 0), 0.0011, OLDWOOD, sides=3)
        paint = cloth or Paint("felt", (0.74, 0.56, 0.40))
        q = [(-w * 0.40, h * 0.18, 0.001), (w * 0.38, h * 0.24, 0.002), (w * 0.42, h * 0.98, 0.001), (-w * 0.42, h * 0.98, 0.001)]
        m.face(q, [(0, 0), (.04, 0), (.04, .7), (0, .7)], paint)
        m.face([(a, b, -0.001) for a, b, _ in (q[1], q[0], q[3], q[2])], [(0, 0), (.04, 0), (.04, .7), (0, .7)], tinted(paint, 0.8, 0.8, 0.8))


def stilts_store(m, x, z, w=0.040, d=0.034, lift=0.020, h=0.024, wall=WATTLE, roof=THATCH, rise=0.030, turn=0.0, seed=5, power=6.0):
    """Store for grain on four posts, out of reach of damp and mice"""
    with m.at(x, z, 0, turn):
        for sx in (1, -1):
            for sz in (1, -1):
                m.bar((sx * w * 0.36, FOOT, sz * d * 0.34), (sx * w * 0.36, lift + 0.002, sz * d * 0.34), 0.0024, LOG, sides=5)
                if m.fine: m.lathe([(0.0056, lift - 0.0045), (0.0052, lift - 0.0030), (0, lift - 0.0020)], 7, ROUGH, sx * w * 0.36, 0, sz * d * 0.34)
        m.box(w * 1.06, 0.003, d * 1.06, WOOD, y=lift, bottom=True)
        with m.at(0, 0, lift + 0.003):
            o = m.ring(w, d)
            m.walls(o, 0, h, wall)
        door(m, 0, d / 2, 0, 0.012, 0.016, y=lift + 0.004, sill=False)
        thatch_round(m, w * 1.5, d * 1.6, lift + h, rise, ridge=w * 0.5, paint=roof, sides=14, power=4.0, thick=0.008, seed=seed, sooty=False)
        ladder(m, (0.0, 0.0, d / 2 + 0.014), (0.0, lift + 0.003, d / 2 + 0.003), 0.008, 3)


def porch_posts(m, points, h, r=0.0022, paint=LOG):
    for x, z in points: m.bar((x, FOOT if m.fine else 0, z), (x + 0.0006, h, z), r, paint, r * 0.85, sides=5 if m.fine else 3)
