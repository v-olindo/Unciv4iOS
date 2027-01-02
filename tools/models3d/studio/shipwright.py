"""
Building ships in Blender: hulls lofted from their lines and laid with real planks, wales, decks, spars, rigging, sails that are blown full by Blender's cloth simulation.
Metres of the real ship, z up with the sea at 0, the bow towards -y, port is +x. Used by the files of each family of ships; shipyard.py makes the game's model of them.
"""
import hashlib
import json
import math
import os
import random
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import craft
import materials as M


WORK = os.environ.get('STUDIO_WORK') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work')
VERSION = 1  # of the simulation of sails


# --- Lines

def _between(a, b, c, d, t):
    """Catmull and Rom's curve from b to c"""
    return 0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)


class Lines:
    """
    A hull as a table of stations from stern to bow: (y, [(half breadth, height) or (half breadth, height, how far this point lies ahead of its station), ...]), each from the
    keel to the rail with the same number of points. The first and the last station are the stern and the stem seen from the side. Curves go through all points.
    """
    def __init__(self, stations):
        self.ys = [s[0] for s in stations]
        self.rows = [[Vector((p[0], s[0] - (p[2] if len(p) > 2 else 0.0), p[1])) for p in s[1]] for s in stations]
        self.count = len(self.rows[0])
        assert all(len(r) == self.count for r in self.rows), 'Stations differ in their number of points'
        self._sections = {}

    def _section(self, s):
        """60 points of the section at s (0 the stern, 1 the bow, evenly along the ship), and how far along its girth each is"""
        key = round(s, 5)
        if key in self._sections: return self._sections[key]
        y = self.ys[0] + (self.ys[-1] - self.ys[0]) * s
        i = max(0, min(len(self.ys) - 2, next((k for k in range(len(self.ys) - 1) if y >= self.ys[k + 1]), len(self.ys) - 2)))
        y0, y1 = self.ys[i], self.ys[i + 1]
        t = (y - y0) / (y1 - y0)
        knots = []
        for j in range(self.count):
            b, c = self.rows[i][j], self.rows[i + 1][j]
            # Slopes by the real distances of the stations, or uneven ones would make waves
            def slope(k):
                lo, hi = max(0, k - 1), min(len(self.ys) - 1, k + 1)
                return (self.rows[hi][j] - self.rows[lo][j]) / (self.ys[hi] - self.ys[lo]) * (y1 - y0)
            mb, mc = slope(i), slope(i + 1)
            h = t * t * (3 - 2 * t)
            knots.append(b * (1 - h) + c * h + mb * (t ** 3 - 2 * t * t + t) + mc * (t ** 3 - t * t))
        points = []
        for j in range(self.count - 1):
            a, b, c, d = knots[max(0, j - 1)], knots[j], knots[j + 1], knots[min(self.count - 1, j + 2)]
            for k in range(12): points.append(_between(a, b, c, d, k / 12))
        points.append(knots[-1])
        for p in points: p.x = max(0.0, p.x)
        far = [0.0]
        for p, q in zip(points, points[1:]): far.append(far[-1] + (q - p).length)
        self._sections[key] = points, far
        return points, far

    def at(self, s, v, side=1, off=0.0):
        """A place on the hull: [s] from stern to bow, [v] around the section from the keel to the rail, [off] metres outside of it"""
        points, far = self._section(s)
        want = max(0.0, min(1.0, v)) * far[-1]
        k = max(0, min(len(far) - 2, next((i for i in range(len(far) - 1) if far[i + 1] >= want), len(far) - 2)))
        t = (want - far[k]) / max(1e-9, far[k + 1] - far[k])
        p = points[k].lerp(points[k + 1], t)
        if off: p = p + self.normal(s, v) * off
        return Vector((p.x * side, p.y, p.z))

    def normal(self, s, v, side=1):
        e = 0.004
        a = self.at(min(1, s + e), v) - self.at(max(0, s - e), v)
        b = self.at(s, min(1, v + 0.02)) - self.at(s, max(0, v - 0.02))
        n = b.cross(a)
        if n.length < 1e-9: n = Vector((1, 0, 0))
        n.normalize()
        if n.x < 0: n = -n
        return Vector((n.x * side, n.y, n.z))

    def girth(self, s): return self._section(s)[1][-1]

    def s_of(self, y): return (y - self.ys[0]) / (self.ys[-1] - self.ys[0])

    def v_of(self, s, up):
        """Where around the section the hull is [up] high"""
        points, far = self._section(s)
        for i in range(len(points) - 1):
            a, b = points[i].z, points[i + 1].z
            if a <= up < b: return (far[i] + (far[i + 1] - far[i]) * (up - a) / max(1e-9, b - a)) / far[-1]
        return 1.0 if up >= points[-1].z else 0.0

    def half(self, y, up):
        """Half the breadth there"""
        s = max(0.0, min(1.0, self.s_of(y)))
        return self.at(s, self.v_of(s, up)).x

    def sheer(self, y): return self.at(max(0.0, min(1.0, self.s_of(y))), 1).z


def grid(lines, name, along=40, around=12, s=(0, 1), v=(0, 1), off=0.0, side=1, material=None, seams=None):
    """The shell as one smooth skin with 'atlas' in metres, or only the part of it between [s] and [v] (numbers or functions of s). [seams]: shares along at which its picture is cut into pieces."""
    b = bmesh.new()
    layer = b.loops.layers.uv.new('atlas')
    steps = [s[0] + (s[1] - s[0]) * i / along for i in range(along + 1)]
    low, high = (v[k] if callable(v[k]) else (lambda _, x=v[k]: x) for k in (0, 1))
    rows = []
    for t in steps:
        a, c = low(t), high(t)
        rows.append([b.verts.new(lines.at(t, a + (c - a) * j / around, side, off)) for j in range(around + 1)])
    u, where = [0.0], []
    middle = around // 2
    for i in range(along): u.append(u[-1] + (rows[i + 1][middle].co - rows[i][middle].co).length)
    for i in range(along):
        g = [0.0]
        for j in range(around): g.append(g[-1] + (rows[i][j + 1].co - rows[i][j].co).length)
        where.append(g)
    where.append(where[-1])
    for i in range(along):
        for j in range(around):
            corners = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            shift = 0 if not seams else sum(1 for k in seams if steps[i] >= k - 1e-6) * 1000.0
            if side < 0: corners = corners[::-1]
            places = [rows[x][y].co for x, y in corners]
            if (places[0] - places[2]).length < 1e-7: continue
            f = b.faces.new([rows[x][y] for x, y in corners])
            for l, (x, y) in zip(f.loops, corners): l[layer].uv = (u[x] + shift, where[x][y])
    bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=1e-5)
    b.normal_update()
    return craft.from_bmesh(b, name, material)


def planks(lines, name, material, strakes=14, long=7.0, thick=0.045, s=(0, 1), v=(0, 1), side=1, lap=0.0, seed=1, gap=0.010, fine=72):
    """
    The shell laid plank by plank, each a piece of timber of its own with its edges eased: butts never lie next to each other. [lap]: clinker, each strake over the one below by so much of its thickness.
    """
    rnd = random.Random(seed)
    b = bmesh.new()
    uv = b.loops.layers.uv.new('grain')
    length = abs(lines.ys[-1] - lines.ys[0]) * (s[1] - s[0])
    step = length / fine
    low, high = (v[k] if callable(v[k]) else (lambda _, x=v[k]: x) for k in (0, 1))
    for k in range(strakes):
        at, cuts = -rnd.uniform(0.2, 1.0) * long, []
        while at < length:
            at += long * rnd.uniform(0.8, 1.2)
            cuts.append(at)
        begin = 0.0
        for cut in cuts:
            end = min(length, cut)
            if end - begin < step: continue
            count = max(1, round((end - begin) / step))
            grain = rnd.uniform(0, 50), rnd.uniform(0, 50)
            rows = []
            for i in range(count + 1):
                x = begin + (end - begin) * i / count
                x = min(max(x, begin + gap / 2), end - gap / 2)
                t = s[0] + (s[1] - s[0]) * x / length
                a, c = low(t), high(t)
                wide = (c - a) * lines.girth(t) / strakes
                e = min(0.3, gap / 2 / max(0.02, wide))
                row = []
                for j in range(4):
                    f = e + (1 - 2 * e) * j / 3
                    p = lines.at(t, a + (c - a) * (k + f) / strakes, side, lap * thick * (1 - f))
                    row.append((b.verts.new(p), x, wide * (k + f)))
                rows.append(row)
            for r, q in zip(rows, rows[1:]):
                for j in range(3):
                    corners = [r[j], q[j], q[j + 1], r[j + 1]]
                    if side < 0: corners.reverse()
                    f = b.faces.new([c[0] for c in corners])
                    for l, c in zip(f.loops, corners): l[uv].uv = (c[1] + grain[0], c[2] + grain[1])
            begin = end
    bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=1e-5)
    b.normal_update()
    out = craft.from_bmesh(b, name, material)
    craft.modify(out, 'SOLIDIFY', thickness=thick, offset=0.0)
    craft.modify(out, 'BEVEL', width=min(0.012, thick * 0.3), segments=2, limit_method='ANGLE', angle_limit=math.radians(40))
    craft.settle(out)
    # What is seen in the seams: caulking, not the daylight behind
    behind = grid(lines, 'caulking', fine // 2, strakes, s, v, -thick * 0.3, side, material)
    behind.data.uv_layers['atlas'].name = 'grain'
    return craft.join([out, behind], name)


def floor(outline, up, name, material, y=(0, 1), wide=0.22, long=6.0, thick=0.05, gap=0.012, seed=1, holes=(), step=0.45):
    """A deck of planks that run along the ship. [outline](y): half its breadth there, [up](x, y): its height. [holes]: (x0, x1, y0, y1) of hatches."""
    rnd = random.Random(seed)
    b = bmesh.new()
    uv = b.loops.layers.uv.new('grain')
    y0, y1 = min(y), max(y)
    most = max(outline(y0 + (y1 - y0) * i / 60) for i in range(61))
    count = max(1, round(2 * most / wide))
    for i in range(count):
        x0, x1 = -most + 2 * most * i / count + gap / 2, -most + 2 * most * (i + 1) / count - gap / 2
        begin, shift = y0, rnd.uniform(0.2, 1)
        while begin < y1 - 1e-6:
            end = min(y1, begin + long * (shift if begin == y0 else rnd.uniform(0.85, 1.15)))
            grain = rnd.uniform(0, 50), rnd.uniform(0, 50)
            n = max(1, round((end - begin) / step))
            rows = []
            for k in range(n + 1):
                at = min(max(begin + (end - begin) * k / n, begin + gap / 2), end - gap / 2)
                half = outline(at)
                a, c = max(-half, min(half, x0)), max(-half, min(half, x1))
                rows.append((at, a, c) if c - a > 0.02 and not any(h[0] < (x0 + x1) / 2 < h[1] and h[2] < at < h[3] for h in holes) else None)
            verts = [r and [b.verts.new((x, r[0], up(x, r[0]))) for x in (r[1], (r[1] + r[2]) / 2, r[2])] for r in rows]
            for r, q, p, o in zip(verts, verts[1:], rows, rows[1:]):
                if not r or not q: continue
                for j in range(2):
                    f = b.faces.new((r[j], r[j + 1], q[j + 1], q[j]))
                    for l in f.loops: l[uv].uv = (l.vert.co.y + grain[0], l.vert.co.x + grain[1])
            begin = end
    b.normal_update()
    for f in b.faces:
        if f.normal.z < 0: f.normal_flip()
    out = craft.from_bmesh(b, name, material)
    craft.modify(out, 'SOLIDIFY', thickness=thick, offset=-1.0)
    craft.modify(out, 'BEVEL', width=min(0.010, thick * 0.25), segments=2, limit_method='ANGLE', angle_limit=math.radians(40))
    return craft.settle(out)


def sheet(outline, up, name, y=(0, 1), along=14, across=4, flip=False, seams=()):
    """The low mesh of a deck, or its underside. [seams]: where along the ship its picture is cut, as one long strip would waste the rest of it"""
    b = bmesh.new()
    layer = b.loops.layers.uv.new('atlas')
    rows = []
    for i in range(along + 1):
        at = y[0] + (y[1] - y[0]) * i / along
        half = outline(at)
        rows.append([b.verts.new((half * (2 * j / across - 1), at, up(half * (2 * j / across - 1), at))) for j in range(across + 1)])
    for r, q in zip(rows, rows[1:]):
        for j in range(across):
            if (r[j].co - r[j + 1].co).length + (q[j].co - q[j + 1].co).length < 1e-6: continue
            f = b.faces.new((r[j], r[j + 1], q[j + 1], q[j]))
            shift = 1000.0 * sum(1 for k in seams if f.calc_center_median().y > k)
            for l in f.loops: l[layer].uv = (l.vert.co.y + shift, l.vert.co.x)
    b.normal_update()
    for f in b.faces:
        if (f.normal.z < 0) != flip: f.normal_flip()
    return craft.from_bmesh(b, name)


# --- Timber

def beam(points, name, material=None, wide=0.16, deep=0.12, up=(0, 0, 1), taper=1.0, ease=0.02, closed=False, tall=True):
    """
    A squared timber along points. [wide]: across, [deep]: along [up] (one direction, or one for each point). [taper]: how large its far end is. The edges are eased by a bevel if it is [tall];
    the low one is four bare sides. Has 'atlas' in metres, for a swatch.
    """
    b = bmesh.new()
    layer = b.loops.layers.uv.new('atlas')
    n, rings = len(points), []
    points = [Vector(p) for p in points]
    many = isinstance(up, list)
    for i, p in enumerate(points):
        way = (points[(i + 1) % n] - points[i - 1]) if closed or 0 < i < n - 1 else (points[1] - points[0]) if i == 0 else (points[-1] - points[-2])
        way.normalize()
        u = Vector(up[i] if many else up)
        side = way.cross(u).normalized()
        u = side.cross(way).normalized()
        k = 1 + (taper - 1) * i / max(1, n - 1)
        rings.append([b.verts.new(p + side * (wide / 2 * k * sx) + u * (deep / 2 * k * sy)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    far, pairs = 0.0, list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else [])
    girth = [0, wide, wide + deep, 2 * wide + deep, 2 * (wide + deep)]
    for r, q in pairs:
        long = (q[0].co - r[0].co).length
        for j in range(4):
            f = b.faces.new((r[j], r[(j + 1) % 4], q[(j + 1) % 4], q[j]))
            for l, (x, y) in zip(f.loops, ((0, j), (0, j + 1), (1, j + 1), (1, j))): l[layer].uv = (far + long * x, girth[y])
        far += long
    if not closed:
        for r, flip in ((rings[0], True), (rings[-1], False)):
            f = b.faces.new(r[::-1] if flip else r)
            for l, (x, y) in zip(f.loops, ((0, 0), (wide, 0), (wide, deep), (0, deep))): l[layer].uv = (x, y)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    out = craft.from_bmesh(b, name, material)
    if tall:
        craft.modify(out, 'BEVEL', width=min(ease, wide * 0.3, deep * 0.3), segments=2, limit_method='ANGLE', angle_limit=math.radians(50))
        craft.settle(out)
    return out


def spar(a, b_, radii, name, material=None, sides=16, rings=1):
    """A round timber from a to b that swells and tapers: [radii] at even distances along it. 'atlas' in metres."""
    a, c = Vector(a), Vector(b_)
    way = (c - a).normalized()
    x = way.orthogonal().normalized()
    y = way.cross(x)
    b = bmesh.new()
    layer = b.loops.layers.uv.new('atlas')
    n = (len(radii) - 1) * rings
    long = (c - a).length
    rows = []
    for i in range(n + 1):
        t = i / n * (len(radii) - 1)
        k = min(int(t), len(radii) - 2)
        r = radii[k] + (radii[k + 1] - radii[k]) * (t - k)
        rows.append([b.verts.new(a + way * (long * i / n) + (x * math.cos(2 * math.pi * j / sides) + y * math.sin(2 * math.pi * j / sides)) * r) for j in range(sides)])
    mean = sum(radii) / len(radii)
    for i in range(n):
        for j in range(sides):
            f = b.faces.new((rows[i][j], rows[i][(j + 1) % sides], rows[i + 1][(j + 1) % sides], rows[i + 1][j]))
            for l, (p, q) in zip(f.loops, ((0, 0), (0, 1), (1, 1), (1, 0))): l[layer].uv = (long * (i + p) / n, 2 * math.pi * mean * (j + q) / sides)
    for r, flip in ((rows[0], True), (rows[-1], False)):
        f = b.faces.new(r[::-1] if flip else r)
        for l in f.loops: l[layer].uv = (0.05, 0.05)
    b.normal_update()
    return craft.from_bmesh(b, name, material)


def sagging(a, b, sag=0.03, count=8):
    """A rope between two places that hangs through by a share of its length"""
    a, b = Vector(a), Vector(b)
    return [a.lerp(b, i / count) - Vector((0, 0, 4 * sag * (b - a).length * (i / count) * (1 - i / count))) for i in range(count + 1)]


def line(points, radius, name, material=None, sides=3):
    """Rope for the low mesh: three sides, 'atlas' in metres. [radius] is what can be seen, not what it was."""
    b = bmesh.new()
    layer = b.loops.layers.uv.new('atlas')
    points = [Vector(p) for p in points]
    rings, n = [], len(points)
    x = None
    for i, p in enumerate(points):
        way = (points[min(n - 1, i + 1)] - points[max(0, i - 1)]).normalized()
        x = (x - way * x.dot(way)).normalized() if x else way.orthogonal().normalized()
        y = way.cross(x)
        rings.append([b.verts.new(p + (x * math.cos(2 * math.pi * j / sides) + y * math.sin(2 * math.pi * j / sides)) * radius) for j in range(sides)])
    far = 0.0
    for r, q in zip(rings, rings[1:]):
        long = (q[0].co - r[0].co).length
        for j in range(sides):
            f = b.faces.new((r[j], r[(j + 1) % sides], q[(j + 1) % sides], q[j]))
            for l, (u, v) in zip(f.loops, ((0, j), (0, j + 1), (1, j + 1), (1, j))): l[layer].uv = (far + long * u, v * radius * 2)
        far += long
    b.normal_update()
    return craft.from_bmesh(b, name, material)


def box(at, size, name, material=None, turn=(0, 0, 0), ease=0.015, tall=True, faces=None):
    """[faces]: only that side of it, as '+x'"""
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1.0)
    if faces:
        b.normal_update()
        way = (1 if faces[0] == '+' else -1) * Vector([c == faces[1] for c in 'xyz'])
        bmesh.ops.delete(b, geom=[f for f in b.faces if f.normal.dot(way) < 0.5], context='FACES')
    for v in b.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    layer = b.loops.layers.uv.new('atlas')
    b.normal_update()
    for f in b.faces:
        n = [abs(c) for c in f.normal]
        k = n.index(max(n))
        for l in f.loops:
            p = l.vert.co
            l[layer].uv = (p.y, p.z) if k == 0 else (p.x, p.z) if k == 1 else (p.y, p.x)
    out = craft.from_bmesh(b, name, material)
    if tall:
        craft.modify(out, 'BEVEL', width=min(ease, min(size) * 0.3), segments=2)
        craft.settle(out)
    return craft.move(out, at=at, turn=turn)


# --- Canvas

class Sail:
    """
    Cloth on its spar, blown full and hanging slack by Blender's simulation. [corners]: head left, head right, foot right, foot left (for a triangle the last two are the same), [full]: metres
    that the cloth is larger than its frame, [wind]: where to. [held]: which edges are bent to a spar: 'head', 'foot', 'luff'.
    [tall], [low] have the shape in the wind; [give] tells for a place of the low one how much it moves (0 to 1) when it goes slack by [way].
    """
    def __init__(self, name, corners, wind=(0, -1, 0), full=0.10, held=('head',), cells=(26, 26), low=(8, 8), material=None, force=9.0, frames=44, slack=0.16, calm=0):
        self.name = name
        a, b, c, d = (Vector(p) for p in corners)
        self.corners, self.wind = (a, b, c, d), Vector(wind).normalized()
        self.cells = cells
        def flat(u, v): return a.lerp(b, u).lerp(d.lerp(c, u), v)
        self.flat = flat
        filled = self._calmed(self._blown(flat, full, held, force, frames), calm, held)
        hanging = self._calmed(self._blown(flat, full, held, force * slack, frames), calm, held)
        self.filled, self.hanging = filled, hanging
        # The way most of it goes between the two
        total = Vector()
        for p, q in zip(filled, hanging): total += p - q
        self.way = total.normalized() if total.length > 1e-6 else self.wind.copy()
        self.most = max(1e-6, max((p - q).dot(self.way) for p, q in zip(filled, hanging)))
        self.tall = self._mesh(cells, name + ' tall', material)
        craft.modify(self.tall, 'SUBSURF', levels=1)
        craft.modify(self.tall, 'SOLIDIFY', thickness=0.02, offset=0)
        craft.settle(self.tall)
        self.low = self._mesh(low, name + ' low')
        # For the bake: a little over its edges, or the straight sides of the low one would find nothing there
        self.cut = self._mesh(cells, name + ' to bake', material, beyond=0.05)

    def _calmed(self, spots, times, held):
        """Irons out the pinched folds that large sails get near narrow corners. Edges stay edges, and what is bent to a spar stays there."""
        nu, nv = self.cells
        row = nu + 1
        for _ in range(times):
            old = [p.copy() for p in spots]
            for j in range(nv + 1):
                for i in range(nu + 1):
                    sides, ends = i in (0, nu), j in (0, nv)
                    if sides and ends or j == 0 and 'head' in held or j == nv and 'foot' in held or i == 0 and 'luff' in held or i == nu and 'leech' in held: continue
                    around = [(i, j - 1), (i, j + 1)] if sides else [(i - 1, j), (i + 1, j)] if ends else [(i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)]
                    spots[j * row + i] = old[j * row + i].lerp(sum((old[y * row + x] for x, y in around), Vector()) / len(around), 0.6)
        return spots

    def _blown(self, flat, full, held, force, frames):
        nu, nv = self.cells
        # The same cloth in the same wind falls the same way again
        told = repr([[round(c, 4) for c in p] for p in (*self.corners, self.wind)] + [full, sorted(held), force, frames, self.cells, VERSION])
        kept = os.path.join(WORK, 'sails', hashlib.sha1(told.encode()).hexdigest()[:16] + '.json')
        if os.path.exists(kept):
            with open(kept) as file: return [Vector(p) for p in json.load(file)]
        b = bmesh.new()
        verts = [[b.verts.new(flat(i / nu, j / nv)) for i in range(nu + 1)] for j in range(nv + 1)]
        for j in range(nv):
            for i in range(nu): b.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
        b.normal_update()
        cloth = craft.from_bmesh(b, 'cloth')
        pinned = cloth.vertex_groups.new(name='held')
        row = nu + 1
        ids = {0, nu, nv * row, nv * row + nu}  # the corners: earings, sheets and tacks
        if 'head' in held: ids |= set(range(row))
        if 'foot' in held: ids |= {nv * row + i for i in range(row)}
        if 'luff' in held: ids |= {j * row for j in range(nv + 1)}
        if 'leech' in held: ids |= {j * row + nu for j in range(nv + 1)}
        pinned.add(list(ids), 1.0, 'REPLACE')
        m = craft.modify(cloth, 'CLOTH')
        s = m.settings
        s.quality, s.mass, s.air_damping = 8, 0.5, 2.0
        s.tension_stiffness = s.compression_stiffness = 30
        s.shear_stiffness, s.bending_stiffness = 12, 0.6
        s.shrink_min = s.shrink_max = -full  # cut fuller than its frame
        s.vertex_group_mass = 'held'
        m.collision_settings.use_collision = False
        blow = bpy.data.objects.new('wind', None)
        bpy.context.scene.collection.objects.link(blow)
        blow.rotation_euler = self.wind.to_track_quat('Z', 'Y').to_euler()
        bpy.context.view_layer.objects.active = blow
        bpy.ops.object.select_all(action='DESELECT')
        blow.select_set(True)
        bpy.ops.object.forcefield_toggle()
        blow.field.type, blow.field.strength, blow.field.flow = 'WIND', force * 60, 0.4
        scene = bpy.context.scene
        m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
        for frame in range(1, frames + 1): scene.frame_set(frame)
        craft.settle(cloth)
        out = [v.co.copy() for v in cloth.data.vertices]
        bpy.data.objects.remove(cloth)
        bpy.data.objects.remove(blow)
        scene.frame_set(1)
        os.makedirs(os.path.dirname(kept), exist_ok=True)
        with open(kept, 'w') as file: json.dump([tuple(p) for p in out], file)
        return out

    def place(self, u, v, full=1.0):
        """On the cloth: [u] from left to right, [v] from head to foot, [full]: 1 blown, 0 slack"""
        nu, nv = self.cells
        x, y = min(u * nu, nu - 1e-6), min(v * nv, nv - 1e-6)
        i, j = int(x), int(y)
        def grid_(points):
            row = nu + 1
            a, b = points[j * row + i].lerp(points[j * row + i + 1], x - i), points[(j + 1) * row + i].lerp(points[(j + 1) * row + i + 1], x - i)
            return a.lerp(b, y - j)
        return grid_(self.hanging).lerp(grid_(self.filled), full)

    def _mesh(self, cells, name, material=None, beyond=0.0):
        nu, nv = cells
        def spot(x, y):
            if not beyond: return self.place(x, y)
            x, y = x * (1 + 2 * beyond) - beyond, y * (1 + 2 * beyond) - beyond
            a, b = min(1, max(0, x)), min(1, max(0, y))
            p, e = self.place(a, b), 0.04
            if x != a: p = p + (p - self.place(e if x < 0 else 1 - e, b)) * abs(x - a) / e
            if y != b: p = p + (p - self.place(a, e if y < 0 else 1 - e)) * abs(y - b) / e
            return p
        def over(t): return t * (1 + 2 * beyond) - beyond
        b = bmesh.new()
        layer, grain = b.loops.layers.uv.new('atlas'), b.loops.layers.uv.new('cloth')
        wide, deep = max((self.corners[1] - self.corners[0]).length, (self.corners[2] - self.corners[3]).length), max((self.corners[3] - self.corners[0]).length, (self.corners[2] - self.corners[1]).length)
        # Flat on a table: widths of cloth run up and down, as sails are sewn
        out = (self.corners[1] - self.corners[0]).cross(self.corners[2] - self.corners[0]).normalized()
        north = Vector((0, 0, 1)) - out * out.z
        north.normalize()
        east = out.cross(north)
        if east.dot(self.corners[1] - self.corners[0]) < 0: east = -east
        verts = [[b.verts.new(spot(i / nu, j / nv)) for i in range(nu + 1)] for j in range(nv + 1)]
        for j in range(nv):
            for i in range(nu):
                corners = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
                f = b.faces.new([verts[y][x] for x, y in corners])
                for l, (x, y) in zip(f.loops, corners):
                    u_, v_ = over(x / nu), over(y / nv)
                    p = self.flat(min(1, max(0, u_)), min(1, max(0, v_)))
                    l[layer].uv = (p - self.corners[0]).dot(east) + (u_ - min(1, max(0, u_))) * wide, (p - self.corners[0]).dot(north) + (min(1, max(0, v_)) - v_) * deep
                    l[grain].uv = l[layer].uv
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
        b.normal_update()
        # It looks to leeward; shipyard.py adds the other side
        if sum((f.normal.dot(self.wind) * f.calc_area() for f in b.faces)) < 0:
            for f in b.faces: f.normal_flip()
        return craft.from_bmesh(b, name, material)

    def give(self, co):
        """How much of [way] * [most] a place near the cloth moves, 0 to 1"""
        best, near = 0.0, 1e9
        for p, q in zip(self.filled, self.hanging):
            d = (p - co).length_squared
            if d < near: near, best = d, (p - q).dot(self.way) / self.most
        return max(0.0, min(1.0, best))


# --- Materials of ships. Every plank differs a little from the next: they are islands of their own.

def _each(tree): return tree.nodes.new('ShaderNodeNewGeometry').outputs['Random Per Island']


def _up(tree):
    at = tree.nodes.new('ShaderNodeTexCoord')
    split = tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(at.outputs['Object'], split.inputs[0])
    return split.outputs[2]


def _scaled(tree, value, low, high):
    """0 at [low], 1 at [high]"""
    n = tree.nodes.new('ShaderNodeMapRange')
    tree.links.new(value, n.inputs['Value'])
    n.inputs['From Min'].default_value, n.inputs['From Max'].default_value = low, high
    n.clamp = True
    return n.outputs[0]


def timber(name, color, along='grain', rough=0.72, change=0.28, sea=None, wet=(-0.1, 0.55), weathered=0.0, sheen=None):
    """
    Planks and beams: grain along the layer 'grain' (u runs along the plank) or along an axis of the object, 'X', 'Y' or 'Z'. [sea]: colour below the water, pitched or sheathed; above it
    the wood is darker where the waves wet it, between the heights [wet]. [weathered]: how grey it has become.
    """
    m, tree, shader = M._new(name, rough)
    if not tree: return m
    if along == 'grain':
        layer = tree.nodes.new('ShaderNodeUVMap')
        layer.uv_map = 'grain'
        source, scale = layer.outputs[0], (0.55, 11, 1)
    else:
        source, scale = tree.nodes.new('ShaderNodeTexCoord').outputs['Object'], tuple(0.55 if a == along else 11 for a in 'XYZ')
    place = tree.nodes.new('ShaderNodeMapping')
    place.inputs['Scale'].default_value = scale
    tree.links.new(source, place.inputs[0])
    grain = M._noise(tree, place.outputs[0], 2.2, 9, 0.66)
    c = color
    base = M._ramp(tree, grain, (0.30, tuple(x * 0.50 for x in c)), (0.50, c), (0.72, tuple(min(1, x * 1.42) for x in c)))
    tone = M._ramp(tree, _each(tree), (0.0, (1 - change, 1 - change * 1.05, 1 - change * 1.1)), (0.5, (1, 1, 1)), (1.0, (1 + change * 0.6, 1 + change * 0.55, 1 + change * 0.45)))
    base = M._mixed(tree, base, tone)
    broad = M._noise(tree, M._place(tree), 0.35, 5)
    if weathered:
        grey = sum(c) / 3
        base = M._blend(tree, base, (grey * 1.25, grey * 1.22, grey * 1.16), _scaled(tree, broad, 0.68 - 0.4 * weathered, 0.98 - 0.4 * weathered))
    base = M._mixed(tree, base, M._ramp(tree, broad, (0.30, (0.70, 0.68, 0.66)), (0.60, (1, 1, 1))), k=0.6)
    if sea:
        up = _up(tree)
        ragged = tree.nodes.new('ShaderNodeMath')
        ragged.operation = 'MULTIPLY_ADD'
        tree.links.new(M._noise(tree, M._place(tree, (1, 1, 0.3)), 1.1, 6), ragged.inputs[0])
        ragged.inputs[1].default_value = 0.5
        tree.links.new(up, ragged.inputs[2])
        damp = _scaled(tree, ragged.outputs[0], wet[1] + 0.25, wet[0] + 0.25)
        base = M._mixed(tree, base, M._ramp(tree, damp, (0.0, (1, 1, 1)), (1.0, (0.50, 0.48, 0.46))))
        base = M._blend(tree, base, sea, _scaled(tree, ragged.outputs[0], wet[0] + 0.30, wet[0] + 0.20))
    tree.links.new(base, shader.inputs['Base Color'])
    M._bump(tree, shader, grain, 0.006, 0.6)
    return m


def canvas(name, color=(0.74, 0.66, 0.50), cloth=0.62, stains=0.30, reefs=(), across=False):
    """Sailcloth: widths sewn together, each of another dye, seams that cast a little shadow, tablings and salt stains. [cloth]: metres of one width, [reefs]: heights below the head with a band."""
    m, tree, shader = M._new(name, 0.90)
    if not tree: return m
    layer = tree.nodes.new('ShaderNodeUVMap')
    layer.uv_map = 'cloth'
    split = tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(layer.outputs[0], split.inputs[0])
    u, v = (split.outputs[1], split.outputs[0]) if across else (split.outputs[0], split.outputs[1])
    def calc(kind, a, b=0.0, c=0.0):
        n = tree.nodes.new('ShaderNodeMath')
        n.operation = kind
        for i, x in enumerate((a, b, c)):
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: tree.links.new(x, n.inputs[i])
        return n.outputs[0]
    widths = calc('DIVIDE', u, cloth)
    number = tree.nodes.new('ShaderNodeTexWhiteNoise')
    number.noise_dimensions = '1D'
    tree.links.new(calc('FLOOR', widths), number.inputs['W'])
    each = M._ramp(tree, number.outputs[0], (0.0, tuple(c * 0.91 for c in color)), (1.0, tuple(min(1, c * 1.06) for c in color)))
    seam = calc('ABSOLUTE', calc('SUBTRACT', calc('FRACT', widths), 0.5))
    seam = _scaled(tree, seam, 0.40, 0.49)
    base = M._mixed(tree, each, M._ramp(tree, seam, (0.0, (1, 1, 1)), (1.0, (0.76, 0.73, 0.68))))
    for reef in reefs:
        band = calc('ABSOLUTE', calc('ADD', v, reef))
        base = M._mixed(tree, base, M._ramp(tree, _scaled(tree, band, 0.16, 0.12), (0.0, (1, 1, 1)), (1.0, (0.80, 0.77, 0.72))))
    place = M._place(tree)
    spots = M._noise(tree, place, 0.55, 7, 0.62)
    base = M._mixed(tree, base, M._ramp(tree, spots, (0.32, (0.66, 0.60, 0.50)), (0.60, (1, 1, 1))), k=stains * 2)
    tree.links.new(base, shader.inputs['Base Color'])
    M._bump(tree, shader, seam, 0.03, 0.7)
    M._bump(tree, shader, M._noise(tree, place, 1.2, 3), 0.03, 0.2)
    return m


def hemp(name, color=(0.36, 0.27, 0.16), tarred=False):
    """Rope: strands that wind around"""
    return M.plain(name, (0.055, 0.045, 0.035) if tarred else color, 0.85, bumps=22, deep=0.01)
