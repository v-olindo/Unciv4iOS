"""
The long hair of a horse, groomed strand by strand: mane, forelock, tail, whiskers and lashes. Guides, one for the middle of each lock, leave the skin, fall, and lie on the body; tens of thousands of strands
start where they grow, gather into small bunches and those into locks, wave, fray towards their ends, and some go their own way. Strands are hair curves, a tenth of a millimetre thick and thinner at the tip.
    groom = horse_hair.grown(h, hair=(r, g, b), mane='long', tail='long'); things = groom.curves(); mesh = groom.ribbons(...)
Places are those of the sculpt at rest (attribute 'at rest'), so the hair is right for every build.
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Vector
import craft
import horse_fur as fur
import horse_sculpt
from horse_coat import EYE, FLOOR, _ramp


class Lot:
    """Strands of one kind: points (strands, steps, 3), radius (strands, steps), tint (strands, steps, 3); and its guides, for what is made of them for the phone"""
    def __init__(self, kind, points, radius, tint, guides=None, outward=None):
        self.kind, self.points, self.radius, self.tint, self.guides, self.outward = kind, points, radius, tint, guides, outward

    def curves(self, every=1, wide=1.0):
        look = fur.hair_look('long hair', 0.30, 0.38, 0.0, 0.08, 1.20)
        return fur.strands(self.kind + ' strands', self.points[::every], self.radius[::every] * wide, np.clip(self.tint[::every], 0.002, 0.9), look)

    def bands(self, count, wide, seed=1, upto=1.0, turn=0.45):
        """[count] of the strands, as broad as small bunches, for the bake; [upto]: share of their length"""
        rnd = np.random.default_rng(seed)
        pick = rnd.choice(len(self.points), min(count, len(self.points)), replace=False)
        n = max(3, round(self.points.shape[1] * upto))
        p = self.points[pick][:, :n]
        side = np.cross(np.gradient(p, axis=1), self.outward[pick][:, :n])
        taper = np.linspace(1.0, 0.30, p.shape[1])[None] * rnd.uniform(0.6, 1.3, (len(p), 1))
        return fur.bands(p, fur._unit(side), wide * taper, self.tint[pick][:, :n], fur.band_look(), self.kind, turn, seed)


class Groom(dict):
    """{kind: Lot}"""
    def curves(self, every=1, wide=1.0): return [lot.curves(every, wide) for lot in self.values()]


def _fallen(tree, root, way, long, steps, weight, clear, drift=(0, 0, 0)):
    """One guide: leaves the skin along [way], bends down by [weight], and lies on the body at a distance of [clear]. (points, ways out of the body)"""
    p, d, out = Vector(root), Vector(way).normalized(), []
    n = tree.find_nearest(p)[1]
    ps, seg = [p.copy()], long / (steps - 1)
    out.append(n.copy())
    for i in range(1, steps):
        k = i / steps
        d = (d + Vector((0, 0, -1)) * weight * (0.5 + 1.2 * k) + Vector(drift) * k).normalized()
        q = p + d * seg
        loc, n, _, far = tree.find_nearest(q)
        keep = clear * min(1.0, 0.25 + i / 5)
        if (q - loc).dot(n) < keep and far < 0.25:
            q = loc + n * keep
            d = ((q - p).normalized() + d * 0.25).normalized()
        out.append(n.copy())
        ps.append(q.copy())
        p = q
    return ps, out


def _locks(roots, guides, outs, count, rnd, normals, bunch, strand, keep, wave, fly, short=0.10, fray=0.35, bound=1.0):
    """
    Strands from their [roots] along the [guides]. [bunch]: how far small bunches lie from the middle of their lock, [strand]: strands from the middle of their bunch, metres; [keep]: how near the body they may come;
    [wave]: metres; [fly]: share that goes its own way; [short]: share of broken and young hair; [fray]: how unevenly long; [bound]: how far a strand gives in to its lock, 1: wholly
    """
    g, o = np.array(guides, np.float32), np.array(outs, np.float32)
    m, steps, _ = g.shape
    d = np.linalg.norm(roots[:, None] - g[None, :, 0], axis=2)
    near = np.argsort(d + rnd.normal(0, 0.004, d.shape), 1)[:, :3]
    w = 1 / (np.take_along_axis(d, near, 1) + 0.004)
    w = (w / w.sum(1, keepdims=True))[:, :, None, None]
    lock = near[:, 0]
    # Unevenly long: young and broken hair, and ends that do not finish on one line
    long = 1 - fray * rnd.beta(1.3, 3.2, count)
    young = rnd.random(count) < short
    long[young] *= rnd.uniform(0.25, 0.75, young.sum())
    t = np.linspace(0, 1, steps)
    at = np.minimum(t[None] * long[:, None] * (steps - 1), steps - 1.001)
    i, f = at.astype(int), (at - at.astype(int))[:, :, None]
    rows = np.arange(count)[:, None]
    def along(which, source): return source[which[:, None], i] * (1 - f) + source[which[:, None], i + 1] * f
    own, out = along(lock, g), fur._unit(along(lock, o))
    loose = sum(along(near[:, k], g) * w[:, k] for k in range(3))
    from_root = roots - (g[near, 0] * w[:, :, 0]).sum(1)
    way = fur._unit(np.gradient(own, axis=1))
    side = fur._unit(np.cross(way, out))
    up = fur._unit(np.cross(side, way))
    bunches = rnd.integers(0, 9, count) + 9 * lock
    mid = rnd.normal(0, 1, (9 * m, 2))[bunches] * bunch
    single = rnd.normal(0, 1, (count, 2)) * strand
    s = t[None, :] * long[:, None]
    gather = _ramp(0.05, 0.60, s)[:, :, None] * (1 - (1 - bound) * rnd.beta(1.2, 1.2, count) * 2).clip(0, 1)[:, None, None]
    close = (1.0 - 0.55 * s)
    lone = rnd.random(count) < fly
    spread = np.where(lone[:, None], 0.6 + 3.2 * s, 1.0 - 0.70 * s)
    a = mid[:, :1] * close + single[:, :1] * spread
    b = mid[:, 1:] * close * 0.55 + single[:, 1:] * spread * 0.8
    phase = rnd.uniform(0, 6.28, 9 * m)[bunches][:, None]
    run = rnd.uniform(7, 14, 9 * m)[bunches][:, None]
    a = a + wave * np.sin(phase + run * s + 0.25 * single[:, :1] / max(strand, 1e-5)) * s ** 0.7
    b = b + wave * 0.6 * np.cos(phase * 1.7 + run * 0.8 * s) * s ** 0.7
    b = np.maximum(b, -np.clip(keep * np.minimum(1, 0.25 + s * 4) - 0.0025, 0, 9))
    p = (loose + from_root[:, None] * (1 - 0.5 * gather)) * (1 - gather) + (own + side * a[:, :, None] + up * b[:, :, None]) * gather
    p[:, 0] = roots - normals * 0.0008
    return p.astype(np.float32), out.astype(np.float32), s, lock, lone


def _tinted(base, s, lock, rnd, tip=(1.55, 1.32, 1.12), pale=0.006, apart=0.25):
    """No two strands are of one colour; the sun fades the ends, and single hairs are grey"""
    count = len(s)
    c = np.array(base, np.float32)[None, :] * rnd.normal(1, 0.22, count)[:, None].clip(0.4, 1.9)
    c = c * (1 + apart * rnd.normal(0, 1, lock.max() + 1)[lock])[:, None].clip(0.35, 2.0)
    grey = rnd.random(count) < pale
    c[grey] = c[grey] * 0.5 + 0.14
    k = (s ** 1.5)[:, :, None] * rnd.uniform(0.3, 1.0, count)[:, None, None]
    return (c[:, None] * (1 + (np.array(tip) - 1) * k)).astype(np.float32)


def together(kind, lots):
    """One lot of several"""
    steps = max(lot.points.shape[1] for lot in lots)
    def even(a):
        have = a.shape[1]
        if have == steps: return a
        at = np.linspace(0, have - 1, steps)
        i = np.minimum(at.astype(int), have - 2)
        f = (at - i).reshape((1, -1) + (1,) * (a.ndim - 2))
        return a[:, i] * (1 - f) + a[:, i + 1] * f
    return Lot(kind, *(np.concatenate([even(np.asarray(getattr(lot, k))) for lot in lots]) for k in ('points', 'radius', 'tint')), None, np.concatenate([even(lot.outward) for lot in lots]))


class _Skin:
    """Where hair may grow: triangles of the body as it stands now, asked by their places on the sculpt"""
    def __init__(self, body):
        m = body.data
        self.p, self.n, self.tri = fur._points(m), fur._points(m, 'normal'), fur._triangles(m)
        self.rest = fur._read(m, 'at rest', 3) if m.attributes.get('at rest') else self.p
        self.middle = self.rest[self.tri].mean(1)
        self.face = fur._unit(self.n[self.tri].mean(1))

    def now(self, place):
        """Where a place of the sculpt is now, and its normal"""
        i = int(np.argmin(np.linalg.norm(self.rest - np.array(place), axis=1)))
        return self.p[i].astype(float), self.n[i].astype(float)

    def roots(self, where, count, rnd):
        """[where]: mask or weights of triangles → (places now, normals, places on the sculpt)"""
        a, b, c = (self.p[self.tri[:, k]] for k in range(3))
        weight = np.linalg.norm(np.cross(b - a, c - a), axis=1) * where
        pick = rnd.choice(len(self.tri), count, p=weight / weight.sum())
        u, v = rnd.random(count), rnd.random(count)
        flip = u + v > 1
        u[flip], v[flip] = 1 - u[flip], 1 - v[flip]
        w = np.stack((1 - u - v, u, v), 1).astype(np.float32)[:, :, None]
        k = self.tri[pick]
        return (self.p[k] * w).sum(1), fur._unit((self.n[k] * w).sum(1)), (self.rest[k] * w).sum(1)


def _spread(places, count, rnd):
    """[count] of the places, well apart"""
    pick = [int(rnd.integers(len(places)))]
    d = np.linalg.norm(places - places[pick[0]], axis=1)
    while len(pick) < count:
        i = int(np.argmax(d * rnd.uniform(0.75, 1.0, len(d))))
        pick.append(i)
        d = np.minimum(d, np.linalg.norm(places - places[i], axis=1))
    return pick


def grown(body, hair, size=1.0, mane='long', tail='long', forelock='loose', side=-1, seed=1, count=(42000, 6000, 28000), tree=None, rough=0.4):
    """
    [mane]: 'full' (to the lower edge of the neck, as Iberian stallions wear it), 'long', 'short' (pulled, a hand's breadth and a half), 'hogged' (cut to a brush) or None; [tail]: 'long', 'short', 'plaited' to the hocks, 'knotted': bound up
    into a bun; [forelock]: 'loose', 'tuft' (bound upright), 'parted' (two tufts that curl outwards) or None; [side]: -1: falls to its right.
    [tree]: what the hair lies on, if more than the body
    """
    rnd = np.random.default_rng(seed + 40)
    skin, tree, out = _Skin(body), tree or craft.tree_of(body), Groom()
    x, y, z = skin.middle.T
    line = np.interp(y, [c[0] for c in horse_sculpt.CREST], [c[1] for c in horse_sculpt.CREST]) - FLOOR
    along = np.clip((y + 0.575) / -0.640, 0, 1)
    where = (np.abs(x) < 0.0135) & (y > -1.215) & (y < -0.575) & (z > line - 0.035)
    wave = lambda q, k: np.sin(q * k + seed) * 0.6 + np.sin(q * k * 2.3 + 2.1 * seed) * 0.4
    if mane == 'hogged':
        p, n, at = skin.roots(where, count[0], rnd)
        k = np.clip((at[:, 1] + 0.575) / -0.640, 0, 1)
        long = 0.080 * size * np.minimum(1, np.minimum(4 * k + 0.25, 7 * (1 - k) + 0.5)) * rnd.uniform(0.75, 1.02, count[0]) * (1 - 0.25 * (np.abs(at[:, 0]) / 0.0135) ** 2)
        way = fur._unit(np.stack((p[:, 0] * 9 + rnd.normal(0, 0.10, count[0]), -0.40 + 0.12 * wave(p[:, 1], 30) + rnd.normal(0, 0.08, count[0]), np.ones(count[0])), 1))
        t = np.linspace(0, 1, 5)
        pts = p[:, None] + way[:, None] * (long[:, None] * t)[:, :, None] + np.stack((np.zeros_like(p[:, 0]), -np.ones_like(p[:, 0]), np.zeros_like(p[:, 0])), 1)[:, None] * ((long * 0.10)[:, None] * t ** 2)[:, :, None]
        s = np.repeat(t[None], count[0], 0)
        tint = _tinted(hair, s, np.zeros(count[0], int), rnd)
        tint[np.abs(at[:, 0]) > 0.0105] *= 1.0  # the outer rows are as the mane; the dun's pale fringe is the coat's
        out['mane'] = Lot('mane', pts.astype(np.float32), np.broadcast_to(np.array((9, 9, 8, 6, 4.0)) * 1e-5, pts.shape[:2]), tint, None, np.repeat(n[:, None], 5, 1))
    elif mane:
        far = {'full': 0.52, 'long': 0.36, 'short': 0.20}[mane] * size
        p, n, at = skin.roots(where, count[0], rnd)
        spots = p[:, 1]
        order = np.argsort(spots)
        guides, outs = [], []
        number = 260 if mane == 'full' else 190
        for j in range(number):
            i = order[int((j + rnd.uniform(0.1, 0.9)) / number * count[0])]
            k = min(1, max(0, (at[i, 1] + 0.575) / -0.640))
            long = far * (1 + 0.14 * wave(at[i, 1], 21)) * rnd.uniform(0.66, 1.14) * min(1, 0.22 + 2.6 * k, 0.72 + 2.5 * (1 - k))
            s = side if rnd.random() > 0.05 + 0.25 * (k < 0.10) else -side
            g, o = _fallen(tree, p[i], (s * rnd.uniform(0.55, 0.95), rnd.normal(0.05, 0.10), 0.34), long, 18, 0.36, rnd.uniform(0.003, 0.017) * size, (0, rnd.normal(0.02, 0.055), 0))
            guides.append(g)
            outs.append(o)
        pts, outward, s, lock, lone = _locks(p, guides, outs, count[0], rnd, n, 0.0066 * size, 0.0026 * size, 0.012 * size, 0.0055 * size, 0.12 + 0.07 * rough, fray=0.66, bound=0.55)
        # On the crest hair stands up a little before it falls
        out['mane'] = Lot('mane', pts, np.linspace(1, 0.35, pts.shape[1])[None] * 1.05e-4 * rnd.uniform(0.7, 1.25, (count[0], 1)), _tinted(hair, s, lock, rnd), (np.array(guides), np.array(outs)), outward)
    if mane and forelock == 'loose' and mane != 'hogged':
        far = {'full': 0.52, 'long': 0.36, 'short': 0.20}[mane] * size
        locks = (np.abs(x) < 0.040) & (y > -1.300) & (y < -1.215) & (z > 1.79) & (skin.face[:, 2] > 0.3)
        p, n, at = skin.roots(locks, count[1], rnd)
        guides, outs = [], []
        for i in _spread(p, 13, rnd):
            g, o = _fallen(tree, p[i], (at[i, 0] * 4 + rnd.normal(0, 0.10), -0.95, 0.10), {'full': 0.33, 'long': 0.25, 'short': 0.16}[mane] * size * rnd.uniform(0.75, 1.1), 14, 0.26, rnd.uniform(0.004, 0.014) * size, (rnd.normal(0.01, 0.06), -0.03, 0))
            guides.append(g)
            outs.append(o)
        pts, outward, s, lock, lone = _locks(p, guides, outs, count[1], rnd, n, 0.0060 * size, 0.0019 * size, 0.008 * size, 0.0040 * size, 0.06)
        out['forelock'] = Lot('forelock', pts, np.linspace(1, 0.35, pts.shape[1])[None] * 1.0e-4 * rnd.uniform(0.7, 1.25, (count[1], 1)), _tinted(hair, s, lock, rnd), (np.array(guides), np.array(outs)), outward)
    if forelock in ('tuft', 'parted'):
        p, n = skin.now((0, -1.262, 1.858 - FLOOR))
        k = size
        if forelock == 'tuft':
            lots = [brush([p, p + np.array((0, -0.006, 0.030)) * k, p + np.array((0, -0.016, 0.062)) * k, p + np.array((0, -0.045, 0.098)) * k, p + np.array((0, -0.085, 0.108)) * k, p + np.array((0, -0.115, 0.085)) * k], [0.014 * k, 0.012 * k, 0.011 * k, 0.020 * k, 0.024 * k, 0.014 * k], hair, 5200, seed + 3, 0.0016)]
        else: lots = [brush([p + np.array((s * 0.010, 0, 0)) * k, p + np.array((s * 0.016, -0.030, 0.030)) * k, p + np.array((s * 0.034, -0.060, 0.030)) * k, p + np.array((s * 0.058, -0.082, 0.008)) * k, p + np.array((s * 0.074, -0.084, -0.022)) * k, p + np.array((s * 0.082, -0.074, -0.048)) * k], [0.013 * k, 0.015 * k, 0.016 * k, 0.014 * k, 0.010 * k, 0.004 * k], hair, 3600, seed + 3 + s, 0.0014, 0.003) for s in (1, -1)]
        out['forelock'] = together('forelock', lots)
    if tail in ('plaited', 'knotted'):
        # The dock lies under it, so it follows the dock; then it goes its own way
        a, na = skin.now((0, 0.545, 1.335))
        b, nb = skin.now((0, 0.600, 1.180))
        d = np.array((0, 0.10, -1.0)) / 1.005
        if tail == 'plaited':
            lots, steps, long = [], 46, 0.80 * size
            t = np.linspace(0, 1, steps)
            middle = np.where(t[:, None] < 0.28, a + (b - a) * (t[:, None] / 0.28), b + d * ((t[:, None] - 0.28) / 0.72 * long)) + np.array((0, 0.012 * size, 0))
            for i in range(3):
                turn = 2 * math.pi * (t * 8.5 + i / 3)
                w = size * 0.0125 * (1 - 0.45 * t)
                line = middle + np.stack((np.sin(turn) * w, np.sin(2 * turn) * w * 0.55, np.zeros(steps)), 1)
                lots.append(brush(line, 0.0125 * size * (1.05 - 0.50 * t), hair, 5200, seed + 11 + i, 0.0006, 0.0008, fray=0.02, steps=steps))
            end = middle[-1]
            lots.append(brush([end, end + d * 0.03, end + d * 0.07 + np.array((0.004, 0, 0)), end + d * 0.12 + np.array((0.010, 0.006, 0))], [0.006, 0.013, 0.015, 0.008], hair, 2600, seed + 15, 0.0016))
        else:
            c = b + d * 0.055 * size + np.array((0, 0.010, 0)) * size
            r = 0.046 * size
            loop = [c + np.array((math.sin(u) * r * (1.05 - 0.05 * u / 6.28), 0.030 * size * math.sin(u * 0.5 + 0.4), -0.045 * size + math.cos(u) * r)) for u in np.linspace(0.2, 4.2 * math.pi, 26)]
            lots = [brush([a + na * 0.004, (a + b) / 2 + np.array((0, 0.010, 0)), b + np.array((0, 0.012, 0)), c, *loop], [0.030 * size, 0.030 * size, 0.026 * size, 0.022 * size] + [0.021 * size] * 26, hair, 16000, seed + 11, 0.0016, 0.0016, fray=0.25, steps=60),
                    brush([c + d * 0.05, c + d * 0.13 + np.array((0.012, 0.004, 0)), c + d * 0.20 + np.array((0.016, 0.010, 0)), c + d * 0.27 + np.array((0.008, 0.012, 0))], [0.016, 0.022, 0.024, 0.012], hair, 5200, seed + 12, 0.0026, steps=60)]
        out['tail'] = together('tail', lots)
    if tail in ('long', 'short'):
        # All round the dock but for its bare underside
        where = _ramp(0.435, 0.520, y) * (z > 1.00) * (np.abs(x) < 0.050) * (skin.face[:, 1] > -0.35)
        p, n, at = skin.roots(where, count[2], rnd)
        guides, outs = [], []
        for i in _spread(p, 150, rnd):
            high = min(1, max(0, (at[i, 2] - 1.00) / 0.33))
            long = (0.52 if tail == 'short' else 0.86) * size * (0.66 + 0.34 * high) * rnd.uniform(0.60, 1.10)
            way = Vector(n[i]) * 0.25 + Vector((0, 0.22, -1.0))
            g, o = _fallen(tree, p[i], way, long, 22, 0.20, rnd.uniform(0.003, 0.016) * size, (rnd.normal(0, 0.012) - at[i, 0] * 2.6, 0.022, 0))
            # It hangs free of the quarters, in the cleft between them, and no wider than a hand
            g = [Vector((q.x * (1 - 0.52 * min(1, j / 6)), q.y + 0.030 * size * min(1, j / 5), q.z)) for j, q in enumerate(g)]
            guides.append(g)
            outs.append([Vector((q[0], q[1] - 0.545 * size, 0.0)).normalized() for q in g])
        pts, outward, s, lock, lone = _locks(p, guides, outs, count[2], rnd, n, 0.0062 * size, 0.0026 * size, 0.03, 0.0065 * size, 0.10 + 0.05 * rough, short=0.26, fray=0.66, bound=0.62)
        out['tail'] = Lot('tail', pts, np.linspace(1, 0.55, pts.shape[1])[None] * 2.1e-4 * rnd.uniform(0.6, 1.35, (count[2], 1)), _tinted(hair, s, lock, rnd, apart=0.42), (np.array(guides), np.array(outs)), outward)
    return out


def brush(path, spread, colour, count=14000, seed=1, strand=0.0022, wave=0.006, thick=1.1e-4, kind='plume', fray=0.30, steps=20):
    """Long hair bound at its root, as of crests, standards and tassels: along [path], [spread] metres wide at each of its points"""
    rnd = np.random.default_rng(seed)
    p, wide = np.array([tuple(q) for q in path], float), np.array(spread, float)
    fine = np.linspace(0, len(p) - 1, steps)
    p, wide = np.stack([np.interp(fine, range(len(p)), p[:, k]) for k in range(3)], 1), np.interp(fine, range(len(spread)), wide)
    for _ in range(3): p[1:-1] = 0.5 * p[1:-1] + 0.25 * (p[2:] + p[:-2])
    way = fur._unit(np.gradient(p, axis=0))
    x = fur._unit(np.cross(way, np.array((0.3, 0.9, 0.3))))
    y = np.cross(way, x)
    guides, outs = [], []
    for i in range(34):
        r, a = math.sqrt((i + 0.5) / 34), i * 2.4
        o = x * math.cos(a) + y * math.sin(a)
        drift = rnd.normal(0, 0.006, 3) * np.linspace(0, 1, steps)[:, None] ** 1.5
        guides.append(p + o * (wide * r)[:, None] + drift)
        outs.append(o)
    r, a = np.sqrt(rnd.random(count)), rnd.uniform(0, 2 * math.pi, count)
    roots = (p[0] + (x[0] * np.cos(a)[:, None] + y[0] * np.sin(a)[:, None]) * (wide[0] * r)[:, None]).astype(np.float32)
    pts, outward, s, lock, lone = _locks(roots, guides, outs, count, rnd, np.zeros_like(roots), wide.max() * 0.16, strand, 9.0, wave, 0.03, fray=fray)
    return Lot(kind, pts, np.linspace(1, 0.35, steps)[None] * thick * rnd.uniform(0.7, 1.25, (count, 1)), _tinted(colour, s, lock, rnd, (1.15, 1.10, 1.05), 0.0), (np.array(guides), np.array(outs)), outward)


def feelers(body, size=1.0, seed=1):
    """Whiskers on lips, chin and beneath the eyes, and the lashes, which slant down over the eye"""
    rnd = np.random.default_rng(seed + 90)
    skin = _Skin(body)
    x, y, z = skin.middle.T
    nose = (y < -1.50) & (z < 1.47) & (skin.face[:, 2] < 0.35)
    chin = (y < -1.42) & (z < 1.385)
    p, n, at = skin.roots(nose * 1.0 + chin * 1.5, 150, rnd)
    t = np.linspace(0, 1, 7)
    way = fur._unit(n + np.array((0, 0, -0.45)) + rnd.normal(0, 0.16, n.shape))
    long = size * rnd.uniform(0.015, 0.060, len(p))
    pts = p[:, None] + way[:, None] * (long[:, None] * t)[:, :, None] - np.array((0, 0, 1.0))[None, None] * ((long * 0.35)[:, None] * t ** 2)[:, :, None]
    whiskers = Lot('whiskers', pts, np.linspace(1, 0.25, 7)[None] * 1.1e-4 * np.ones((len(p), 1)), np.full((*pts.shape,), 0.03))
    eye = np.array(EYE)
    q = skin.middle * np.array((1, 1, 1))
    near = np.zeros(len(q))
    for s in (1, -1):
        d = q - eye * (s, 1, 1)
        r = np.linalg.norm(d, axis=1)
        near += (np.abs(r - 0.0235) < 0.0022) & (d[:, 2] > 0.008)
    if near.sum() < 4: return Groom(whiskers=whiskers)
    p, n, at = skin.roots(near, 560, rnd)
    s = np.sign(at[:, :1])
    way = fur._unit(np.concatenate((s * 1.0, -0.20 + rnd.normal(0, 0.16, (len(p), 1)), -0.05 + rnd.normal(0, 0.10, (len(p), 1))), 1))
    long = size * rnd.uniform(0.016, 0.030, len(p))
    pts = p[:, None] + way[:, None] * (long[:, None] * t)[:, :, None] - np.array((0, 0, 1.0))[None, None] * ((long * 0.55)[:, None] * t ** 1.6)[:, :, None]
    return Groom(whiskers=whiskers, lashes=Lot('lashes', pts, np.linspace(1, 0.2, 7)[None] * 2.0e-4 * np.ones((len(p), 1)), np.full((*pts.shape,), 0.010)))
