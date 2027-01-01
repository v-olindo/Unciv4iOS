"""Vectors, 4x4 matrices (row-major tuples) and low-poly solids. A solid is a list of triangles; a triangle is three (position, normal) pairs."""
import math
import zlib
from math import cos, pi, sin, sqrt


class Paint(tuple):
    """A colour that knows its material, so that light can play on it"""
    material = 0  # cloth and paint


class Skin(Paint): material = 1
class Leather(Paint): material = 2  # and wood
class Metal(Paint): material = 3
class Fur(Paint): material = 4


# What each of them is made of more exactly: see matter.py
class Linen(Paint): matter = 'linen'
class Quilt(Paint): matter = 'quilt'
class Hard(Paint): matter = 'stone'  # stone, clay, bone, painted wood
class Wood(Leather): matter = 'wood'
class Mail(Metal): matter = 'mail'
class Lames(Metal): matter = 'lames'
class Lacquer(Leather): matter = 'lacquer'  # plates of hardened leather, laced


# 0: seen from afar. 1, 2: finer and finer. Solids below add sides, round their edges and lay cloth in folds accordingly.
LEVEL = 0


WEAR = 0
"""Which of a few ways cloth falls. The same for all models of a family, so that they still have most in common (see share.py)."""


def set_wear(name):
    global WEAR
    WEAR = zlib.crc32(name.split('-')[0].encode()) % 7


def wear(k):
    """A number from 0 to 1 that depends on [WEAR]"""
    return (math.sin(WEAR * 12.9898 + k * 78.233) * 43758.5453) % 1.0


def set_level(level):
    global LEVEL
    LEVEL = level


FAR = False  # building a simple version to be seen from afar


def finer(count, least=5): return min(count, 8) if FAR else count if LEVEL == 0 or count < least else round(count * (1.5 if LEVEL == 1 else 2.0))


def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def scale(a, k):
    out = (a[0] * k, a[1] * k, a[2] * k)
    return type(a)(out) if isinstance(a, Paint) else out
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def lerp(a, b, t): return add(a, scale(sub(b, a), t))


def unit(a):
    length = sqrt(dot(a, a))
    return scale(a, 1 / length) if length > 1e-9 else (0.0, 1.0, 0.0)


IDENTITY = ((1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0))


def multiply(a, b):
    rows = []
    for r in range(3):
        rows.append(tuple(sum(a[r][k] * b[k][c] for k in range(3)) + (a[r][3] if c == 3 else 0) for c in range(4)))
    return tuple(rows)


def translation(v): return ((1, 0, 0, v[0]), (0, 1, 0, v[1]), (0, 0, 1, v[2]))


def rotation(x=0, y=0, z=0):
    """Degrees, applied in the order x, y, z"""
    q = quaternion(x, y, z)
    return from_quaternion(q)


def quaternion(x=0, y=0, z=0):
    def axis(angle, i):
        half = angle * pi / 360
        q = [0, 0, 0, cos(half)]
        q[i] = sin(half)
        return q

    def times(a, b):
        ax, ay, az, aw = a
        bx, by, bz, bw = b
        return [aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
                aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz]

    return times(axis(z, 2), times(axis(y, 1), axis(x, 0)))


def from_quaternion(q):
    x, y, z, w = q
    return ((1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 0),
            (2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 0),
            (2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y), 0))


def inverse(m):
    """Of a rotation plus translation"""
    t = (m[0][3], m[1][3], m[2][3])
    rows = [(m[0][r], m[1][r], m[2][r]) for r in range(3)]
    return tuple(row + (-dot(row, t),) for row in rows)


def point(m, p): return tuple(dot(m[r][:3], p) + m[r][3] for r in range(3))
def direction(m, d): return tuple(dot(m[r][:3], d) for r in range(3))
def moved(solid, m): return [tuple((point(m, p), direction(m, n)) for p, n in triangle) for triangle in solid]


def flat(*points):
    """One triangle with the normal of its own plane"""
    n = unit(cross(sub(points[1], points[0]), sub(points[2], points[0])))
    return tuple((p, n) for p in points)


def frame(axis):
    axis = unit(axis)
    side = unit(cross(axis, (0, 0, 1) if abs(axis[2]) < 0.9 else (1, 0, 0)))
    return side, cross(axis, side)


def tube(start, end, r0, r1, sides=6, squash=1.0, caps=True):
    """Tapering round limb. [squash] flattens it front to back. Up close, wide cloth hanging down falls in folds."""
    axis = sub(end, start)
    if LEVEL and not caps and sides >= 7 and axis[1] < -0.12 and r1 > r0 * 1.12 and abs(axis[1]) > 0.8 * sqrt(dot(axis, axis)): return _folds(start, end, r0, r1, sides, squash)
    if max(r0, r1) > 0.022: sides = finer(sides)
    u, v = frame(axis)
    if abs(axis[1]) > 0.7 * sqrt(dot(axis, axis)):
        u, v = (1, 0, 0), (0, 0, 1) if axis[1] < 0 else (0, 0, -1)
    ring = []
    for i in range(sides):
        a = 2 * pi * i / sides
        n = add(scale(u, cos(a)), scale(v, sin(a) * squash))
        ring.append((n, unit(add(scale(u, cos(a)), scale(v, sin(a) / squash)))))
    out = []
    for i in range(sides):
        (n0, d0), (n1, d1) = ring[i], ring[(i + 1) % sides]
        a, b = add(start, scale(n0, r0)), add(start, scale(n1, r0))
        c, d = add(end, scale(n1, r1)), add(end, scale(n0, r1))
        if r0 > 0: out.append(((a, d0), (b, d1), (c, d1)))
        if r1 > 0: out.append(((a, d0), (c, d1), (d, d0)))
        if caps:
            down, up = unit(scale(axis, -1)), unit(axis)
            if r0 > 0: out.append(((start, down), (b, down), (a, down)))
            if r1 > 0: out.append(((end, up), (d, up), (c, up)))
    return out


def _folds(start, end, r0, r1, sides, squash):
    """Skirt or cloak: pleats that deepen towards the hem"""
    count, steps, waves = sides * (4 if LEVEL == 1 else 6), 3 if LEVEL == 1 else 5, sides
    rows = []
    for j in range(steps + 1):
        t = j / steps
        x, y, z = lerp(start, end, t)
        r = r0 + (r1 - r0) * t
        row = []
        for i in range(count):
            a = 2 * pi * i / count
            depth = 0.075 * t * (1 + 0.35 * sin(a * 3 + 1.3))
            k = r * (1 - depth * 0.5 + depth * cos(a * waves + 0.5 * sin(2 * a)))
            row.append((x + cos(a) * k, y - 0.012 * t * cos(a * waves), z - sin(a) * k * squash))
        rows.append(row)
    solid = skin(rows, caps=False)
    # Outwards, whatever way round the rows came
    return smooth(solid if sum(dot(n, sub(p, start)) for tri in solid for p, n in tri[:1]) > 0 else [tuple((p, scale(n, -1)) for p, n in reversed(tri)) for tri in solid])


def ball(center, rx, ry, rz, sides=7, rings=4):
    if FAR: sides, rings = min(sides, 6), min(rings, 4)
    elif max(rx, ry, rz) > 0.045: sides, rings = finer(sides, 4), finer(rings, 3)  # nobody sees how round a button is
    elif LEVEL == 1: sides, rings = min(sides, 6), min(rings, 3)
    def at(i, j):
        a, b = 2 * pi * i / sides, pi * j / rings
        n = (sin(b) * cos(a), cos(b), sin(b) * sin(a))
        return (add(center, (n[0] * rx, n[1] * ry, n[2] * rz)), unit((n[0] / rx, n[1] / ry, n[2] / rz)))
    out = []
    for j in range(rings):
        for i in range(sides):
            a, b, c, d = at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)
            if j > 0: out.append((a, b, c))
            if j < rings - 1: out.append((a, c, d))
    return out


def _rounded_box(center, sx, sy, sz):
    """Box with bevelled edges that catch the light"""
    bevel = min(sx, sy, sz) * 0.22
    half = (sx / 2, sy / 2, sz / 2)
    def corner(signs, axis): return add(center, tuple(signs[i] * (half[i] - (0 if i == axis else bevel)) for i in range(3)))
    out = []
    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        for s in (-1, 1):
            n = [0, 0, 0]
            n[axis] = s
            ring = []
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                signs = [0, 0, 0]
                signs[axis], signs[u], signs[v] = s, a, b
                ring.append(corner(signs, axis))
            if s < 0: ring.reverse()
            for q in ((0, 1, 2), (0, 2, 3)): out.append(tuple((ring[i], tuple(n)) for i in q))
        for a in (-1, 1):
            for b in (-1, 1):
                ends = []
                for e in (-1, 1):
                    signs = [0, 0, 0]
                    signs[axis], signs[u], signs[v] = e, a, b
                    ends.append((corner(signs, u), corner(signs, v)))
                nu, nv = [0, 0, 0], [0, 0, 0]
                nu[u], nv[v] = a, b
                (p, q), (g, h) = ends
                quad = [(p, tuple(nu)), (q, tuple(nv)), (h, tuple(nv)), (g, tuple(nu))]
                if dot(cross(sub(q, p), sub(h, p)), add(nu, nv)) < 0: quad.reverse()
                out += [(quad[0], quad[1], quad[2]), (quad[0], quad[2], quad[3])]
    for a in (-1, 1):
        for b in (-1, 1):
            for c in (-1, 1):
                signs = (a, b, c)
                tri = [(corner(signs, k), tuple(signs[i] if i == k else 0 for i in range(3))) for k in range(3)]
                if dot(cross(sub(tri[1][0], tri[0][0]), sub(tri[2][0], tri[0][0])), signs) < 0: tri.reverse()
                out.append(tuple(tri))
    return out


def box(center, sx, sy, sz):
    if LEVEL and min(sx, sy, sz) > (0.03 if LEVEL == 1 else 0.012): return _rounded_box(center, sx, sy, sz)
    out = []
    for axis in range(3):
        for sign in (-1, 1):
            n = [0, 0, 0]
            n[axis] = sign
            u, v = [0, 0, 0], [0, 0, 0]
            u[(axis + 1) % 3], v[(axis + 2) % 3] = 1, sign
            size = (sx / 2, sy / 2, sz / 2)
            def corner(a, b): return add(center, tuple((n[i] + u[i] * a + v[i] * b) * size[i] for i in range(3)))
            p = [corner(-1, -1), corner(1, -1), corner(1, 1), corner(-1, 1)]
            out += [flat(p[0], p[1], p[2]), flat(p[0], p[2], p[3])]
    return out


def plate(outline, thickness, bulge=0.0):
    """Flat shape in the x-y plane facing +z, from a counter-clockwise outline. [bulge] pushes its middle forward."""
    cx = sum(p[0] for p in outline) / len(outline)
    cy = sum(p[1] for p in outline) / len(outline)
    half = thickness / 2
    out = []
    if LEVEL and (len(outline) >= 7 or LEVEL == 2):
        # Domed in rings, with a bevelled edge
        round_edge = len(outline) >= 9
        if round_edge:
            wide = []
            for i, a in enumerate(outline):
                b = outline[(i + 1) % len(outline)]
                before, after = outline[i - 1], outline[(i + 2) % len(outline)]
                wide += [a, tuple((9 * (a[k] + b[k]) - before[k] - after[k]) / 16 for k in range(2))]
            outline = wide
        steps = (1.0, 0.94, 0.66, 0.33) if round_edge and bulge else (1.0, 0.90)
        rings = []
        for k in steps:
            z = half - (thickness * 0.35 if k == 1.0 else 0) + bulge * (1 - k * k)
            rings.append([(cx + (x - cx) * k, cy + (y - cy) * k, z) for x, y in outline])
        front = skin([[(x, y, -half) for x, y in outline]] + rings, caps=False)
        for a, b in zip(rings[-1], rings[-1][1:] + rings[-1][:1]): front.append(flat(a, b, (cx, cy, half + bulge)))
        front = smooth(front) if bulge else front
        return front + [flat((b[0], b[1], -half), (a[0], a[1], -half), (cx, cy, -half)) for a, b in zip(outline, outline[1:] + outline[:1])]
    for i, a in enumerate(outline):
        b = outline[(i + 1) % len(outline)]
        front = [(a[0], a[1], half), (b[0], b[1], half), (cx, cy, half + bulge)]
        back = [(b[0], b[1], -half), (a[0], a[1], -half), (cx, cy, -half + bulge)]
        out += [flat(*front), flat(*back)]
        out += [flat(back[1], back[0], front[1]), flat(back[1], front[1], front[0])]
    return out


def ring_points(rx, ry, count, start=0.0, end=2 * pi, center=(0, 0)):
    closed = abs(end - start - 2 * pi) < 1e-6
    steps = count if closed else count - 1
    return [(center[0] + rx * cos(start + (end - start) * i / steps), center[1] + ry * sin(start + (end - start) * i / steps)) for i in range(count)]


def smooth(solid):
    """Averages the normals of triangles that share a corner"""
    sums = {}
    for triangle in solid:
        a, b, c = (p for p, _ in triangle)
        n = cross(sub(b, a), sub(c, a))
        for p in (a, b, c):
            key = tuple(round(x, 5) for x in p)
            sums[key] = add(sums.get(key, (0, 0, 0)), n)
    return [tuple((p, unit(sums[tuple(round(x, 5) for x in p)])) for p, _ in triangle) for triangle in solid]


def _curve(row):
    out = []
    for i in range(len(row) - 1):
        a, b, c, d = row[max(0, i - 1)], row[i], row[i + 1], row[min(len(row) - 1, i + 2)]
        out += [b, tuple((9 * (b[k] + c[k]) - a[k] - d[k]) / 16 for k in range(3))]
    return out + [row[-1]]


def skin(rings, close=True, caps=True):
    """Triangles between rows of points of equal length. The game draws both sides of a triangle, lit as its front, so thin cloth needs only one layer.
    [close]: each row is a ring, ordered counter-clockwise when looking against the direction of the rows."""
    if LEVEL and close is False and len(rings[0]) >= 5:
        # Cloth and planking curve instead of folding at each point
        out = skin([_curve(row) for row in rings], True if close else None, caps)
        return smooth(out)
    out = []
    close = bool(close)
    count = len(rings[0])
    for lower, upper in zip(rings, rings[1:]):
        for i in range(count if close else count - 1):
            j = (i + 1) % count
            for corners in ((lower[i], lower[j], upper[j]), (lower[i], upper[j], upper[i])):
                if all(dot(sub(corners[k], corners[k - 1]), sub(corners[k], corners[k - 1])) > 1e-10 for k in range(3)): out.append(flat(*corners))
    if caps:
        for ring, flip in ((rings[0], True), (rings[-1], False)):
            center = scale(tuple(sum(p[k] for p in ring) for k in range(3)), 1 / count)
            for i in range(count):
                a, b = ring[i], ring[(i + 1) % count]
                if flip: a, b = b, a
                out.append(flat(center, a, b))
    return out


def outward(solid, center):
    """Turns every triangle of a convex shape away from a point inside it"""
    out = []
    for t in solid:
        n, at = t[0][1], [sum(p[k] for p, _ in t) / 3 - center[k] for k in range(3)]
        out.append(t if dot(n, at) >= 0 else tuple((p, scale(m, -1)) for p, m in reversed(t)))
    return out


def loft(sections, sides=8, caps=True):
    """Rounded body along a path in the y-z plane. Sections: (height, z, half width, half height)."""
    rings = []
    sides = finer(sides)
    if LEVEL == 2 and len(sections) > 2:
        # A smooth curve through the sections
        dense = []
        for i in range(len(sections) - 1):
            p0, p1, p2, p3 = sections[max(0, i - 1)], sections[i], sections[i + 1], sections[min(len(sections) - 1, i + 2)]
            dense += [p1, tuple(max(0.003 if k > 1 else -9, (9 * (a + b) - c - d) / 16) for k, (c, a, b, d) in enumerate(zip(p0, p1, p2, p3)))]
        sections = dense + [sections[-1]]
    for i, (y, z, wide, high) in enumerate(sections):
        before, after = sections[max(0, i - 1)], sections[min(len(sections) - 1, i + 1)]
        dy, dz = after[0] - before[0], after[1] - before[1]
        length = sqrt(dy * dy + dz * dz)
        uy, uz = dz / length, -dy / length  # across the path, pointing up when the path runs forward
        rings.append([(wide * cos(2 * pi * k / sides), y + uy * high * sin(2 * pi * k / sides), z + uz * high * sin(2 * pi * k / sides)) for k in range(sides)])
    return smooth(skin(rings, caps=caps))


def spot(center, normal, radius):
    """Small mark on a surface, slightly raised"""
    return tube(center, add(center, scale(unit(normal), radius * 0.35)), radius, 0.0, 4, caps=False)


def wheel(center, radius, spokes=6, width=0.05, rim=0.045, sides=12):
    """Spoked wheel turning around the x axis. Returns rim with spokes."""
    x, y, z = center
    sides = finer(sides)
    def circle(r, dx): return [(x + dx, y + r * sin(2 * pi * i / sides), z + r * cos(2 * pi * i / sides)) for i in range(sides)]
    out = []
    outer0, outer1 = circle(radius, -width / 2), circle(radius, width / 2)
    inner0, inner1 = circle(radius - rim, -width / 2), circle(radius - rim, width / 2)
    out += skin([outer1, outer0, inner0, inner1, outer1], caps=False)
    for i in range(spokes):
        a = pi * 2 * i / spokes
        out += tube((x, y, z), (x, y + (radius - rim) * sin(a), z + (radius - rim) * cos(a)), 0.020, 0.016, 4, caps=False)
    out += tube((x - width, y, z), (x + width, y, z), 0.05, 0.05, 6)
    return out
