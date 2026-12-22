"""Vectors, 4x4 matrices (row-major tuples) and low-poly solids. A solid is a list of triangles; a triangle is three (position, normal) pairs."""
from math import cos, pi, sin, sqrt


def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def scale(a, k): return (a[0] * k, a[1] * k, a[2] * k)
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
    """Tapering round limb. [squash] flattens it front to back."""
    axis = sub(end, start)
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


def ball(center, rx, ry, rz, sides=7, rings=4):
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


def box(center, sx, sy, sz):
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


def skin(rings, close=True, caps=True):
    """Triangles between rows of points of equal length. The game draws both sides of a triangle, lit as its front, so thin cloth needs only one layer.
    [close]: each row is a ring, ordered counter-clockwise when looking against the direction of the rows."""
    out = []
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


def loft(sections, sides=8, caps=True):
    """Rounded body along a path in the y-z plane. Sections: (height, z, half width, half height)."""
    rings = []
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
