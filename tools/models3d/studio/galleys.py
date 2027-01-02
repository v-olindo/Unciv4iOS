"""
Oared warships of the Mediterranean. Metres of the real ship, the sea at 0, bow towards -y, port is +x.

Trireme: Athenian, 5th century BC, after the reconstruction Olympias (Morrison, Coates, Rankov): 36.9 m over all, 5.5 m over the outriggers, 1.2 m deep, 170 oars of 4.2 m in
three rows, 0.888 m apart. Sources and what was taken from each: docs/ios-port/units/naval/Trireme.md.
"""
import math
import random
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import crew
import craft
import maps
import materials as M
import shipwright as S
from fittings import between, clamp, above, leaning, spun, patch, on_yard, hanging
from shipyard import Act, Piece, Ship, Swatch

PINE, OAK, FIR, PITCH = (0.34, 0.118, 0.041), (0.18, 0.070, 0.028), (0.29, 0.200, 0.125), (0.040, 0.033, 0.030)
BRONZE = (0.58, 0.40, 0.17)


def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))


def spun(y, x=0.0, z=0.0, turn=0.0, size=1.0):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Scale(size, 4)


def between(points, y):
    """Straight from one (y, value) to the next"""
    points = sorted(points)
    if y <= points[0][0]: return points[0][1]
    for (a, p), (b, q) in zip(points, points[1:]):
        if y <= b: return p + (q - p) * (y - a) / (b - a)
    return points[-1][1]


def oar(long=4.2, inboard=1.05, blade=0.84, wide=0.20):
    """Along x from its handle at 0 to the end of the blade: (tall, low, simple). The blade stands upright, as it is its flat side that pushes the water astern."""
    wood = S.timber('oar', (0.58, 0.44, 0.27), 'X', change=0.2)
    shaft = S.spar((0, 0, 0), (long - blade, 0, 0), (0.030, 0.042, 0.045, 0.036), 'loom', wood, 12, 2)
    b = bmesh.new()
    rows = []
    for i in range(13):
        t = i / 12
        half, thick = 0.036 + (wide / 2 - 0.036) * math.sin(min(1, t * 1.7) * math.pi / 2) ** 1.2, 0.036 - 0.022 * t
        x = long - blade * (1 - t)
        rows.append([b.verts.new((x, z * thick, y * half)) for y, z in ((-1, 0), (-0.5, 0.7), (0, 1), (0.5, 0.7), (1, 0), (0.5, -0.7), (0, -1), (-0.5, -0.7))])
    for r, q in zip(rows, rows[1:]):
        for j in range(8): b.faces.new((r[j], q[j], q[(j + 1) % 8], r[(j + 1) % 8]))
    b.faces.new(rows[-1]); b.faces.new(rows[0][::-1])
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    tall = craft.join([shaft, craft.from_bmesh(b, 'blade', wood)], 'oar')
    def low_(name, sides, k):
        """Rings: handle, neck, shoulder of the blade, its end. They are where the weights of two bones are exact, see oarlock()"""
        b = bmesh.new()
        layer = b.loops.layers.uv.new('atlas')
        rings = []
        along = [(0.0, 0.045 * (k if sides == 4 else 1.1), 0.045 * (k if sides == 4 else 1.1)), (long * 0.8, 0.048 * k, 0.045 * k), (long * 13 / 15, 0.026 * k, wide * 0.5 * (1 + (k - 1) * 0.4)), (long, 0.016 * k, wide * 0.5 * (1 + (k - 1) * 0.4))]
        if sides < 4: along[2:] = [(x, z, y) for x, y, z in along[2:]]  # one can only see it from above there
        if sides == 3: along.pop(1)  # from afar: as thin as it is in the hand, twice as thick over the sea, where it would be lost otherwise
        for x, y, z in along:
            ring = ((-y, -z), (y, -z), (y, z), (-y, z)) if sides == 4 else ((-y, -z), (y, -z), (0, z))
            rings.append([b.verts.new((x, p, q)) for p, q in ring])
        if sides == 2:  # a strip with an upper and a lower side
            rings = [[b.verts.new((x, k_ * y, 0)) for k_ in (-1, 1)] for x, y, _ in (along[0], along[2], along[3])]
            under = [[b.verts.new(v.co) for v in r] for r in rings]
            for some, back in ((rings, False), (under, True)):
                for r, q in zip(some, some[1:]):
                    for l in b.faces.new((r[1], r[0], q[0], q[1]) if back else (r[0], r[1], q[1], q[0])).loops: l[layer].uv = (l.vert.co.x, l.vert.co.y)
            return craft.from_bmesh(b, name)
        for r, q in zip(rings, rings[1:]):
            for j in range(sides):
                f = b.faces.new((r[j], q[j], q[(j + 1) % sides], r[(j + 1) % sides]))
                for l in f.loops: l[layer].uv = (l.vert.co.x, l.vert.co.y + l.vert.co.z)
        for l in b.faces.new(rings[-1]).loops: l[layer].uv = (l.vert.co.x, l.vert.co.y + l.vert.co.z)
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        return craft.from_bmesh(b, name)
    return tall, low_('oar low', 4, 1.15), low_


def oarlock(x, z, out, down, long=4.2, inboard=1.05, side=1):
    """
    An oar through a thole at (x, z) whose blade ends [down] below the sea: (matrix without its place along the ship, weights). All oars of a side hang on two bones, one that moves the
    handle and one that moves the end of the blade; in between both count as far as they are near, which is exactly how a stiff pole moves around its thole.
    """
    angle = math.asin(clamp((z + down) / (long - inboard)))
    hx, hz = x - inboard * math.cos(angle), z + inboard * math.sin(angle)
    tip = x + (long - inboard) * math.cos(angle)
    turn = Matrix.Rotation(angle, 4, 'Y')
    at = Matrix.Translation((hx, 0, hz)) @ turn
    if side < 0: at = Matrix.Scale(-1, 4, (1, 0, 0)) @ at
    s = 'L' if side > 0 else 'R'
    def on(p):
        t = clamp((abs(p.x) - hx) / (tip - hx))
        return {'blade' + s: round(t * 15) / 15, 'loom' + s: 1 - round(t * 15) / 15}
    return at, on, (hx, hz), tip


def rower(x, y, z, side, tip, how):
    """(place, weights) of somebody who faces astern and has both hands around the handle of an oar, whose middle between them is at (x, y, z); [tip]: how far out its blade ends. His hands go wherever that handle goes."""
    import crew
    hands = crew.grips('rowing', how)
    middle = (hands['L'] + hands['R']) / 2
    place = Matrix.Translation((abs(x), y + middle.y, z - middle.z)) @ Matrix.Rotation(math.pi, 4, 'Z')
    # Those to starboard are mirror images, as their handles rise the other way
    if side < 0: place = Matrix.Scale(-1, 4, (1, 0, 0)) @ place
    loom = 'loom' + ('L' if side > 0 else 'R')
    blade = 'blade' + loom[-1]
    lean = leaning(loom, z - 0.75, z + 0.08)  # from the seat on: they slid on cushions
    def body(p):
        w = 0.90 * lean(p)[loom]
        return {loom: w, 'hull': 1 - w}
    # The further out a hand is, the less of the handle's way it goes, as the handle turns about the thole
    def share(s): return round(clamp((abs((place @ crew.grips('rowing', how)[s]).x) - abs(x) + 0.20) / (tip - abs(x) + 0.20)) * 15) / 15
    return place, crew.holding(place, 'rowing', how, body, {s: {loom: 1 - share(s), blade: share(s)} for s in 'LR'})

def leaning(bone, low, high, rest='hull'):
    """Sways from the hips up"""
    def on(p):
        t = clamp((p.z - low) / (high - low))
        return {bone: t, rest: 1 - t}
    return on


def eye(at, normal, size, lines, planks):
    """
    A painted almond that runs out into a point upwards and astern, as on vases and on Olympias: black rim, white, iris and pupil. All of it lies on the curve of the planks.
    Returns what it is baked from, the planks around it included, and what it is baked onto: (tall, low, far)
    """
    from mathutils.bvhtree import BVHTree
    n = Vector(normal).normalized()
    x = Vector((0, 1, 0))  # astern
    x = (x - n * x.dot(n)).normalized()
    y = n.cross(x)
    if y.z < 0: y = -y
    shell = S.grid(lines, 'shell', 160, 44)
    shell.data.calc_loop_triangles()
    tree = BVHTree.FromPolygons([v.co.copy() for v in shell.data.vertices], [tuple(f.vertices) for f in shell.data.polygons])
    bpy.data.objects.remove(shell)
    def laid(p, q, lift):
        spot, way, _, _ = tree.find_nearest(Vector(at) + (x * p + y * q) * size)
        if way.dot(n) < 0: way = -way
        return spot + way * lift
    def painted(shape, lift, name, material=None, rings=3, lay=False):
        b = bmesh.new()
        layer = b.loops.layers.uv.new('atlas')
        middle = (sum(p for p, _ in shape) / len(shape), sum(q for _, q in shape) / len(shape))
        put = lambda p, q: (b.verts.new(laid(p, q, lift)), p * size, q * size)
        rows = [[put(middle[0] + (p - middle[0]) * k / rings, middle[1] + (q - middle[1]) * k / rings) for p, q in shape] for k in range(1, rings + 1)]
        heart, count = put(*middle), len(shape)
        faces = [(heart, rows[0][i], rows[0][(i + 1) % count]) for i in range(count)] + [(r[i], o[i], o[(i + 1) % count], r[(i + 1) % count]) for r, o in zip(rows, rows[1:]) for i in range(count)]
        for c in faces:
            f = b.faces.new([v[0] for v in c])
            for l, v in zip(f.loops, c): l[layer].uv = v[1:]
        b.normal_update()
        for f in b.faces:
            if f.normal.dot(n) < 0: f.normal_flip()
        return craft.from_bmesh(b, name, material)
    def almond(k, count=32):
        out = []
        for i in range(count):
            a = 2 * math.pi * i / count
            c, s_ = math.cos(a), math.sin(a)
            long = 1.45 if c > 0 else 0.95
            lift = 0.62 * max(0, c) ** 2
            out.append((c * long * k, (s_ * 0.74 * (1 - 0.72 * max(0, c) ** 1.5) + lift) * k))
        return out
    def ring(k): return [(k * math.cos(2 * math.pi * i / 28) - 0.10, k * math.sin(2 * math.pi * i / 28) + 0.02) for i in range(28)]
    out = []
    for shape, lift, color, name in ((almond(1.14), 0.026, (0.015, 0.014, 0.013), 'rim of eyes'), (almond(1.0), 0.030, (0.80, 0.77, 0.68), 'white of ships\' eyes'), (ring(0.50), 0.034, (0.05, 0.16, 0.34), 'iris of ships\' eyes'), (ring(0.27), 0.038, (0.01, 0.01, 0.01), 'pupil of ships\' eyes')):
        out.append(painted(shape, lift, name, M.plain(name, color, 0.4, bumps=14, deep=0.002)))
    return [*planks, *out], painted(almond(1.28, 12), 0.045, 'eye low', rings=1), painted(almond(1.24, 7), 0.06, 'eye far', rings=1)


def ram(y, z):
    """
    Cast bronze after the one found at Athlit and that of Olympias: a cowl that comes down the stem, pockets over the ends of the two wales, and in front three fins to a side on one upright plate.
    Its tip at [y], the middle fin at the height [z].
    """
    metal = M.metal('bronze of rams', (0.50, 0.335, 0.115), 0.34, dents=0.0016, corroded=0.55, patina=(0.15, 0.17, 0.085))
    # Behind the tip, how high above and below the middle fin, half breadth
    cowl = [(2.42, 0.92, -0.50, 0.330), (1.95, 0.62, -0.46, 0.300), (1.45, 0.42, -0.40, 0.250), (0.90, 0.33, -0.33, 0.185), (0.40, 0.30, -0.29, 0.120), (0.0, 0.29, -0.28, 0.085)]
    def loft(rows, sides, name, k=0.0):
        b = bmesh.new()
        b.loops.layers.uv.new('atlas')
        rings = []
        for back, up, down, half in rows:
            ring = []
            for j in range(sides):
                a = 2 * math.pi * (j + 0.5) / sides
                c, t = math.cos(a), math.sin(a)
                x, h = math.copysign(abs(c) ** 0.55, c), math.copysign(abs(t) ** 0.75, t)
                ring.append(b.verts.new(((half + k) * x, y + back, z + (up + down) / 2 + ((up - down) / 2 + k) * h)))
            rings.append(ring)
        for p, q in zip(rings, rings[1:]):
            for j in range(sides): b.faces.new((p[j], p[(j + 1) % sides], q[(j + 1) % sides], q[j]))
        b.faces.new(rings[0]); b.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        return craft.from_bmesh(b, name, metal)
    def finer(rows, n):
        """Smooth curves through the sections"""
        out = []
        for i in range(n + 1):
            t = i / n * (len(rows) - 1)
            k = min(int(t), len(rows) - 2)
            a, b_, c, d = (Vector((*rows[max(0, min(len(rows) - 1, k + o))], )) for o in (-1, 0, 1, 2))
            out.append(tuple(S._between(a, b_, c, d, t - k)))
        return out
    def fin(dz, tall):
        """Seen from above a trident's tine: as broad as the cowl behind, broad in front, hollow on its sides"""
        b = bmesh.new()
        b.loops.layers.uv.new('atlas')
        plan = [(1.75, 0.290), (1.30, 0.262), (0.85, 0.235), (0.42, 0.255), (0.10, 0.330), (-0.02, 0.345)] if tall else [(1.75, 0.29), (0.60, 0.235), (-0.02, 0.345)]
        rows = []
        for back, half in plan:
            thick = 0.042 + 0.016 * clamp(1 - back)
            rows.append([b.verts.new((half * x, y + back, z + dz * (1 - 0.12 * back) + thick * h)) for x, h in ((-1, -0.55), (1, -0.55), (1, 0.55), (-1, 0.55))])
        for r, q in zip(rows, rows[1:]):
            for j in range(4): b.faces.new((r[j], r[(j + 1) % 4], q[(j + 1) % 4], q[j]))
        b.faces.new(rows[0]); b.faces.new(rows[-1])
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        out = craft.from_bmesh(b, 'fin', metal)
        if tall:
            craft.modify(out, 'BEVEL', width=0.010, segments=2, limit_method='ANGLE', angle_limit=math.radians(40))
            craft.settle(out)
        return out
    def pockets(tall):
        """Over the main wale on each side, which runs into it"""
        out = []
        for x in (1, -1):
            way = [(0.44 * x, y + 2.75, z + 0.24), (0.335 * x, y + 2.15, z + 0.19), (0.215 * x, y + 1.45, z + 0.10), (0.125 * x, y + 0.85, z + 0.02)]
            out.append(S.beam(craft_curve(way, 14) if tall else way[::1], 'pocket', metal, 0.13, 0.36, (0, 0, 1), taper=0.55, tall=tall, ease=0.022))
        return out
    plates = [S.box((0, y + 0.16, z), (0.10, 0.42, 0.64), 'upright', metal, tall=True, ease=0.014)]
    tall = [loft(finer(cowl, 22), 36, 'cowl'), *(fin(dz, True) for dz in (0.215, 0.0, -0.215)), *plates]
    # Raised edges where it ends on the wood, and the heads of its nails
    for back, r in ((2.41, 0.030), (2.20, 0.012)):
        _, up, down, half = min(finer(cowl, 60), key=lambda q: abs(q[0] - back))
        ring = []
        for k in range(36):
            a = 2 * math.pi * k / 36
            c, t = math.cos(a), math.sin(a)
            ring.append(((half + 0.006) * math.copysign(abs(c) ** 0.55, c), y + back, z + (up + down) / 2 + ((up - down) / 2 + 0.006) * math.copysign(abs(t) ** 0.75, t)))
        tall.append(craft.rope(ring, r, 'edge', metal, closed=True))
    for x in (1, -1):
        for back, dz in [(2.31, -0.30), (2.31, -0.10), (2.31, 0.10), (2.31, 0.30), (2.31, 0.50)]:
            half = 0.322
            nail = craft.lathe([(0.0, 0.014), (0.016, 0.010), (0.024, 0.0)], 'nail', metal, steps=10)
            nail.data.transform(Matrix.Translation((half * x, y + back, z + dz - 0.03)) @ Vector((x, 0, 0)).to_track_quat('Z', 'Y').to_matrix().to_4x4())
            tall.append(nail)
    low = craft.join([loft([cowl[0], cowl[1], cowl[2], cowl[3], cowl[5]], 8, 'ram low', 0.004), *(fin(dz, False) for dz in (0.215, 0.0, -0.215)), S.box((0, y + 0.16, z), (0.105, 0.42, 0.65), 'upright low', None, tall=False)], 'ram low')
    for name in [l.name for l in low.data.uv_layers]: low.data.uv_layers.remove(low.data.uv_layers[name])  # some parts have none, so all of it is laid out anew
    return tall, low


def swell(act, seconds, pitch=1.1, roll=1.8, lift=0.05, **more):
    """One long wave under her, and back to where it began"""
    for i in range(5):
        a = 2 * math.pi * i / 4
        act.key(seconds * i / 4, hull=(0, 0, lift * math.sin(a + 0.6), pitch * math.sin(a), 0, roll * math.sin(a + 1.1)), **{b: f(a) for b, f in more.items()})
    return act


STROKE = (  # share of a stroke, blade ahead (-1) to astern (1), blade up: 0 in the water, 1 clear of it. After the trials of Olympias: two fifths of the time in the water
    (0.00, -1.00, 0.55), (0.06, -0.97, 0.05), (0.14, -0.62, -0.12), (0.26, 0.10, -0.16), (0.36, 0.78, -0.06), (0.42, 1.00, 0.20), (0.48, 0.98, 0.80), (0.62, 0.42, 1.00), (0.78, -0.35, 0.98), (0.92, -0.92, 0.80), (1.00, -1.00, 0.55))


def stroke(act, seconds, sweep=1.45, high=0.62, gear=0.34, begin=0.0, rows=STROKE, sides='LR', strength=1.0):
    """Oars of both sides and those who pull them: the handle goes the other way, [gear] as far"""
    for t, along, up in rows:
        y, z = along * sweep * strength, up * high
        at = begin + t * seconds
        act.key(at, **{b + s: v for s in sides for b, v in (('blade', (0, y, z)), ('loom', (0, -y * gear, -z * gear)))})
    return act


def trireme():
    # The shell runs up with the sternpost as far as the ornament, and hollow into the ram in front, as on Olympias
    def neck(at, back, front, half):
        """A station of the stern, where the shell sweeps up into a narrow neck: a round U from its back (y, z) to its rails (y, z)"""
        row = []
        for wide, along in ((0.05, 0.0), (0.56, 0.055), (0.84, 0.19), (0.97, 0.38), (1.0, 0.58), (0.96, 0.80), (0.88, 1.0)):
            y, z = (b + (f - b) * along for b, f in zip(back, front))
            row.append((half * wide, z, at - y))
        return at, row
    lines = S.Lines([
        neck(21.6, (16.86, 4.86), (16.72, 4.60), 0.10),
        neck(20.5, (17.60, 4.50), (17.24, 4.12), 0.16),
        neck(19.4, (18.12, 3.72), (17.44, 3.40), 0.25),
        neck(18.2, (18.18, 2.70), (17.16, 2.52), 0.38),
        neck(17.0, (17.80, 1.48), (16.50, 1.84), 0.57),
        neck(15.6, (16.90, 0.38), (15.66, 1.50), 0.88),
        neck(14.0, (14.95, -0.40), (14.00, 1.42), 1.26),
        (12.0, [(0.07, -0.86), (0.60, -0.68), (1.12, -0.24), (1.40, 0.26), (1.54, 0.70), (1.61, 1.06), (1.64, 1.42)]),
        (7.5, [(0.08, -1.08), (0.78, -0.92), (1.42, -0.42), (1.70, 0.16), (1.84, 0.66), (1.89, 1.05), (1.90, 1.40)]),
        (0.0, [(0.08, -1.18), (0.84, -1.02), (1.52, -0.50), (1.80, 0.12), (1.92, 0.64), (1.97, 1.02), (1.98, 1.36)]),
        (-6.0, [(0.08, -1.16), (0.80, -1.02), (1.42, -0.52), (1.70, 0.12), (1.82, 0.66), (1.88, 1.05), (1.90, 1.40)]),
        (-10.5, [(0.08, -1.10), (0.55, -0.98), (1.00, -0.55), (1.26, 0.06), (1.42, 0.60), (1.51, 1.00), (1.56, 1.36)]),
        (-13.4, [(0.07, -1.00), (0.27, -0.86), (0.52, -0.52), (0.72, 0.00), (0.87, 0.50), (0.97, 0.90), (1.03, 1.28)]),
        (-15.0, [(0.06, -0.90, 0.25), (0.14, -0.72, 0.34), (0.27, -0.38, 0.30), (0.37, 0.08, 0.20), (0.45, 0.54, 0.08), (0.51, 0.94, -0.02), (0.56, 1.32, -0.08)]),
        (-15.9, [(0.05, -0.66, 0.90), (0.06, -0.44, 1.12), (0.07, 0.00, 1.10), (0.08, 0.34, 0.80), (0.09, 0.70, 0.46), (0.10, 1.04, 0.18), (0.10, 1.38, -0.02)]),
    ])
    wood = S.timber('planks of pine', PINE, rough=0.36, sea=PITCH, wet=(0.20, 0.62), change=0.55, weathered=0.03, carved=0.25, pegs=0.42, salt=0.45, seams=0.30)
    # The red field behind the stem that comes to a point astern
    S.field(wood, (0.36, 0.085, 0.045), lambda calc, y, z: calc('MULTIPLY', calc('LESS_THAN', z, calc('MULTIPLY_ADD', calc('POWER', calc('MAXIMUM', calc('SUBTRACT', -11.6, y), 0.0), 1.9), 0.082, 0.36)), calc('GREATER_THAN', z, 0.34)))
    boards = S.timber('boards of pine', tuple(c * 1.15 for c in PINE), rough=0.42, change=0.30, weathered=0.04, carved=0.25, pegs=0.70, seams=0.25)
    heavy = S.timber('wales of oak', OAK, 'long', rough=0.44, change=0.15, weathered=0.06, carved=0.3)
    decking = S.timber('deck of fir', FIR, change=0.24, weathered=0.5)
    pale = S.timber('fir', (0.36, 0.175, 0.065), 'long', change=0.22, weathered=0.12)
    rope = S.hemp('hemp', (0.30, 0.22, 0.13))
    timber_ = Swatch('oak', heavy, 'wood')
    light = Swatch('fir', pale, 'wood')
    wood_dry = S.timber('knees of pine', tuple(c * 1.1 for c in PINE), 'long', rough=0.42, change=0.25, weathered=0.04, carved=0.3)
    honey = Swatch('honey', wood_dry, 'wood')
    hemp = Swatch('hemp', rope, 'rope', 2.0, 0.12, lambda x, y: [craft.rope([(dx, -x / 2 + x * i / 30, 0.0) for i in range(31)], 0.022, 'strand', rope) for dx in [-y / 2 + y * k / 5 for k in range(6)]])
    dark = Swatch('dark', M.plain('the hold', (0.035, 0.028, 0.022), 0.9), 'wood', 1, 1)
    paint = Swatch('paint', M.plain('painted band', (0.80, 0.80, 0.80), 0.6, bumps=8, deep=0.006), 'paint', 2.4, 0.5)
    pieces = []
    def add(*a, **k): pieces.append(Piece(*a, **k))

    # --- Hull
    def run_out(k, s):
        """Every other strake ends before the neck, and some before the ram"""
        return clamp(between([(13.6 + k * 0.10, 1.0), (16.0 + k * 0.10, 0.0)], lines.ys[0] + (lines.ys[-1] - lines.ys[0]) * s)) if k % 2 else 1.0
    add('hull', S.grid(lines, 'hull low', 44, 9, seams=(0.5,)), [S.planks(lines, 'hull', wood, strakes=22, long=7.5, thick=0.040, gap=0.017, ease=0.004, fine=110, drop=run_out)], mirror=True, far=[S.grid(lines, 'hull far', 15, 4)], larger=1.25)
    # On pictures seams are as narrow as they were: what is baked has them as wide as a phone can show
    pieces[0].show = [S.planks(lines, 'hull as built', wood, strakes=22, long=7.5, thick=0.040, gap=0.004, ease=0.0025, fine=110, drop=run_out)]
    def port(y, z):
        """The rim of a hole for an oar, and the dark in it"""
        s_ = clamp(lines.s_of(y))
        v = lines.v_of(s_, z)
        m = Matrix.Translation(lines.at(s_, v)) @ lines.normal(s_, v).to_track_quat('Z', 'Y').to_matrix().to_4x4()
        rim = craft.lathe([(0.105, 0.020), (0.120, 0.044), (0.160, 0.044), (0.175, 0.022)], 'rim of a port', pale, steps=24)
        hole = craft.lathe([(0.0, 0.028), (0.112, 0.028)], 'port', M.plain('the hold', (0.035, 0.028, 0.022), 0.9), steps=24)
        for t in (rim, hole): t.data.transform(m)
        return [rim, hole]
    ports = [t for i in range(27) for t in port((i - 13) * 0.80 + 0.80 + 2 * 0.80 / 3, 0.46)]
    pieces[0].tall += ports
    pieces[0].show += ports
    for name, up, wide, deep, y0, y1 in (('main wale', 0.34, 0.11, 0.20, 17.4, -15.6), ('upper wale', 0.98, 0.09, 0.15, 15.9, -12.9)):
        def points(n, off, up=up, y0=y0, y1=y1):
            out, ns = [], []
            ends = sorted(clamp(lines.s_of(y), 0.004, 0.996) for y in (y0, y1))
            steps = S.paces(lines, n, tuple(ends))
            for s_ in steps if lines.s_of(y0) < lines.s_of(y1) else reversed(steps):
                y = lines.ys[0] + (lines.ys[-1] - lines.ys[0]) * s_
                # It runs into the ram in front, and up the neck with the planks behind
                v = lines.v_of(s_, up + between([(-16, -0.18 if up < 0.5 else 0.0), (-11, 0.0)], y)) if y < 12 else lines.v_of(lines.s_of(12.0), up)
                v += between([(12, 0.0), (17.5, -0.10)], y)
                out.append(lines.at(s_, v, 1, off))
                ns.append(lines.normal(s_, v))
            return out, ns
        p, n = points(96, 0.05)
        q, m = points(26, 0.06)
        thin = [0.30, 0.62, 0.90] + [1.0] * 24  # aft it runs out between two planks
        # [deep] goes along the normal, [wide] up the side
        add(name, S.beam(q, name + ' low', None, deep, wide, m, taper=thin, tall=False), [S.beam(p, name, heavy, deep, wide, n, taper=thin)], swatch=timber_, mirror=True, sharp=30)
    rail, low_rail = ([lines.at(s_, 1.0, 1, 0.0) for s_ in S.paces(lines, n)][1:-1] for n in (120, 22))
    add('rail', S.beam(low_rail, 'rail low', None, 0.16, 0.10, tall=False), [S.beam(rail, 'rail', heavy, 0.16, 0.10)], swatch=timber_, mirror=True)

    # Keel, sternpost that sweeps up into the aphlaston, stempost with its horn
    stern = [(0, *lines.at(s_, 0.0)[1:]) for s_ in S.paces(lines, 14, (0.0, lines.s_of(12.0)))]
    # After Olympias: the stem rises like a blade, straight up and a little back at its end
    stem = [(0, -17.05, 0.16), (0, -16.62, 0.46), (0, -16.12, 1.00), (0, -15.72, 1.70), (0, -15.56, 2.45), (0, -15.54, 3.20), (0, -15.52, 4.00), (0, -15.56, 4.75), (0, -15.72, 5.45)]
    def curve(points, n): return craft_curve(points, n)
    SABRE = [0.70, 0.72, 0.80, 0.92, 1.0, 1.0, 0.86, 0.60, 0.16]  # broadest just over the screens
    stern.reverse()
    add('sternpost', S.beam(stern, 'sternpost low', None, 0.15, 0.13, (1, 0, 0), taper=0.7, tall=False), [S.beam(curve(stern, 50), 'sternpost', heavy, 0.15, 0.13, (1, 0, 0), taper=0.7)], swatch=timber_, far=1.0)
    add('stempost', S.beam(curve(stem, 10), 'stempost low', None, 0.24, 0.62, (0, 1, 0.01), taper=SABRE, tall=False), [S.beam(curve(stem, 36), 'stempost', heavy, 0.24, 0.62, (0, 1, 0.01), taper=SABRE)], swatch=timber_, far=1.0)
    keel = [(0, 13.0, -0.95), (0, 7.5, -1.16), (0, 0, -1.26), (0, -6, -1.24), (0, -11, -1.14), (0, -15.0, -0.92), (0, -16.8, -0.62)]
    add('keel', S.beam(keel, 'keel low', None, 0.18, 0.22, tall=False), [S.beam(curve(keel, 30), 'keel', heavy, 0.18, 0.22)], swatch=timber_)
    # The neck is closed in front, and splits into laths that run on over the deck, tied by a cross piece; a disc on each side where they part
    inside = [[lines.at(s_, 0.94, -1), Vector((0, lines.at(s_, 0.9).y, lines.at(s_, 0.9).z)) , lines.at(s_, 0.94, 1)] for s_ in S.paces(lines, 10, (0.0, lines.s_of(15.6)))]
    add('front of the neck', patch(inside, 'front of the neck', towards=(0, -1, 0.3)), None, swatch=timber_, far=0.5)
    for k in range(4):
        t = k / 3
        x = (0.09, -0.06, 0.06, -0.09)[k]
        end = (15.05, 14.80, 15.20, 15.55)[k]
        pts = [(x * 0.4, 17.20 - 0.14 * t, 4.66 - 0.26 * t), (x * 0.7, 16.60 - 0.02 * t, 4.94 - 0.34 * t), (x, 15.95, 5.04 - 0.42 * t), (x * 1.2, end, 4.98 - 0.52 * t)]
        pieces.append(Piece(f'aphlaston {k}', S.beam(curve(pts, 5), 'aphlaston low', None, 0.08, 0.09, (1, 0, 0), taper=0.55, tall=False), [S.beam(curve(pts, 24), 'aphlaston', heavy, 0.075, 0.085, (1, 0, 0), taper=0.5)], swatch=timber_, far=1.0 if k in (0, 2, 3) else None))
    add('tie of the aphlaston', S.beam([(0, 15.80, 5.10), (0, 15.86, 4.56)], 'tie low', None, 0.24, 0.045, (1, 0, 0), tall=False), None, swatch=timber_)
    def disc(steps, material=None): return craft.move(craft.lathe([(0.0, 0.035), (0.09, 0.035), (0.105, 0.02), (0.165, 0.025), (0.195, 0.02), (0.20, 0.0)] if steps > 12 else [(0.0, 0.035), (0.20, 0.0)], 'disc', material, steps=steps), turn=(0, 90, 0), at=(0.170, 17.16, 4.42))
    add('discs', disc(9), [disc(40, M.metal('bronze of ships', BRONZE, 0.34, patina=(0.16, 0.20, 0.13)))], 'bronze', mirror=True, larger=1.0, reach=0.05)
    tall, low = ram(-18.70, 0.17)
    add('ram', low, tall, 'bronze', far=0.45, larger=1.3, sharp=35, reach=0.12)
    e = lines.s_of(-15.42)
    at, normal = lines.at(e, lines.v_of(e, 1.02)), lines.normal(e, lines.v_of(e, 1.02))
    eyes_, low, far_ = eye(at, normal, 0.26, lines, next(p for p in pieces if p.name == 'hull').tall)
    add('eye', low, eyes_, 'stone', mirror=True, far=[far_], larger=2.2, reach=0.06)
    pieces[-1].show = [t for t in eyes_ if t not in pieces[0].tall]

    # --- The outrigger, on which the upper oars work, and its panel in the nation's colour
    AFT, FORE, APART = 13.2, -12.7, 0.80  # the outrigger, and from oar to oar. Olympias has 0.888, and 27 m of it
    def out(y): return between([(FORE, 2.22), (-10.5, 2.46), (-5.5, 2.66), (4, 2.72), (9.5, 2.58), (AFT, 2.12)], y)
    def up(y): return between([(FORE, 0.06), (-9, 0.0), (9, 0.0), (AFT, 0.10)], y)
    ys = [AFT + (FORE - AFT) * i / 40 for i in range(41)]
    for name, h, size in (('lower rail', 1.20, (0.13, 0.13)), ('thole rail', 1.66, (0.16, 0.10))):
        p = [(out(y), y, h + up(y)) for y in ys]
        add(name, S.beam(p[::4], name + ' low', None, *size, tall=False), [S.beam(p, name, pale, *size)], swatch=light, mirror=True, far=[S.beam(p[::5], name + ' far', None, size[0] * 1.2, size[1] * 1.3, tall=False)])
    # Posts between them, and on the upper one the pins that oars are tied to
    posts_ = [AFT - 0.15 + (FORE - AFT + 0.3) * i / 32 for i in range(33)]
    def baluster(sides, r): return S.spar((0, 0, 1.24), (0, 0, 1.64), (r, r * 0.8), 'baluster', pale if sides > 5 else None, sides)
    add('balusters', baluster(3, 0.055), None, swatch=light, places=[Matrix.Translation((out(y), y, up(y))) for y in posts_], mirror=True)
    pieces[-1].show = [baluster(12, 0.036)]
    # Its floor, over brackets that stand on the wale
    def shelf(n):
        b = bmesh.new()
        layer = b.loops.layers.uv.new('atlas')
        rows = []
        for y in [AFT - 0.2 + (FORE - AFT + 0.4) * i / n for i in range(n + 1)]:
            rows.append([b.verts.new((x, y, h + up(y))) for x, h in ((lines.half(y, 1.22), 1.14), (out(y), 1.18))])
        for r, q in zip(rows, rows[1:]):
            for l in b.faces.new((r[0], r[1], q[1], q[0])).loops: l[layer].uv = (l.vert.co.y, l.vert.co.x)
        b.normal_update()
        for f in b.faces:
            if f.normal.z > 0: f.normal_flip()
        return craft.from_bmesh(b, 'floor of the outrigger')
    add('shelf', shelf(10), None, swatch=light, mirror=True, both=True)
    way = [(0, 0, -0.46), (0.07, 0, -0.18), (0.24, 0, 0.12), (0.62, 0, 0.38)]  # from the lower wale, hollow, out under the rail
    knee = S.beam(way, 'knee low', None, 0.10, 0.13, (0, 1, 0.01), tall=False)
    brackets = []
    for i in range(-14, 15):
        y = i * APART * 1.02
        half = lines.half(y, 0.50)
        reach = out(y) - half
        brackets.append(Matrix.Translation((half, y, 0.78 + up(y))) @ Matrix.Diagonal((reach / 0.62, 1, 1, 1)))
    add('knees', knee, None, swatch=honey, places=brackets, mirror=True)
    pieces[-1].show = [S.beam(curve(way, 14), 'knee', wood_dry, 0.085, 0.13, (0, 1, 0.01))]
    # Screens of planks from the stem back to the outrigger, at whose head is a closed box with a slanting front that takes the blow when ships graze each other
    def crown(y): return between([(-15.45, 3.20), (-14.9, 3.02), (-14.2, 2.84), (-13.4, 2.70), (-12.5, 2.62)], y)
    def side(y, off=0.0):
        p = lines.at(clamp(lines.s_of(y if y > -12.5 else -12.5 + (y + 12.5) * 3.40 / 3.12)), 1.0)  # closed in front, where they meet on the stem
        return max(0.10, p.x) + off * clamp((y + 16.2) / 1.2), p.z
    def foot(y): return 1.76
    def screen(n, name, k=0.0):
        rows = [[(side(y, 0.01)[0], y, foot(y)), (side(y, 0.06)[0], y, crown(y))] for y in [-15.62 + 3.12 * i / n for i in range(n + 1)]]
        return patch(rows, name, towards=(1, 0, 0))
    def screen_rows(n): return [[Vector((side(y, 0.01)[0], y, foot(y))), Vector((side(y, 0.06)[0], y, crown(y)))] for y in [-15.62 + 3.12 * i / n for i in range(n + 1)]]
    add('bow screen', screen(12, 'screen low'), [S.boarded(screen_rows(12), 'bow screen', boards, thick=0.034, gap=0.014, level=0.19)], mirror=True, both=True, far=[screen(2, 'screen far')], larger=0.9, reach=0.06)
    pieces[-1].show = [S.boarded(screen_rows(12), 'bow screen as built', boards, thick=0.034, gap=0.005, level=0.19)]
    top = [(side(y, 0.06)[0], y, crown(y) + 0.03) for y in (-15.62, -14.9, -14.2, -13.4, -12.5)]
    add('cap of the screen', S.beam(top, 'cap low', None, 0.16, 0.08, tall=False), None, swatch=timber_, mirror=True)
    # Two heavy rails run around the bow under it, with a slot between that and the screen
    for z_, size, shade_ in ((0.15, (0.15, 0.12), honey), (0.32, (0.12, 0.10), timber_)):
        add('rail of the bow', S.beam([(side(y, 0.05)[0], y, side(y)[1] + z_) for y in (-15.85, -15.2, -14.6, -13.8, -12.9)], 'rail low', None, *size, tall=False), None, swatch=shade_, mirror=True)
    corners_ = [Vector(p) for p in ((0.95, -13.72, 1.18), (2.26, -13.46, 1.16), (2.24, -12.00, 1.34), (0.95, -12.00, 1.20), (0.95, -13.72, 2.44), (2.26, -13.46, 2.42), (2.24, -12.00, 1.84), (0.95, -12.00, 2.20))]
    def ear(name):
        b = bmesh.new()
        v = [b.verts.new(p) for p in corners_]
        for q in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)): b.faces.new([v[i] for i in q])
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        return craft.from_bmesh(b, name)
    def ear_sides(gap):
        c, out = corners_, []
        for i, j, k, l, n in ((0, 1, 5, 4, 7), (1, 2, 6, 5, 6), (4, 5, 6, 7, 6)):  # ahead, outboard, its lid
            if (i, j) == (4, 5): rows = [[c[4].lerp(c[7], t), c[5].lerp(c[6], t)] for t in (0, 0.5, 1)]
            else: rows = [[c[i].lerp(c[j], t), c[l].lerp(c[k], t)] for t in (0, 0.5, 1)]
            out.append(S.boarded(rows, 'epotis', boards, n, thick=0.03, gap=gap, seed=i + 3))
        for a, b_ in ((0, 4), (1, 5), (2, 6), (4, 5), (5, 6), (1, 2)): out.append(S.beam([c[a], c[b_]], 'corner', heavy, 0.06, 0.06, (0, 1, 0) if a % 4 == b_ % 4 else (0, 0, 1), ease=0.010))
        middle, way = (c[0] + c[1] + c[5] + c[4]) / 4, (c[1] - c[0]).cross(c[4] - c[0]).normalized()
        if way.y > 0: way = -way
        ring = craft.lathe([(0.095, -0.02), (0.11, 0.05), (0.175, 0.055), (0.19, 0.0), (0.19, -0.02)], 'collar', pale, steps=32)
        hole = craft.lathe([(0.0, 0.012), (0.105, 0.012), (0.105, -0.02)], 'hole', M.plain('the hold', (0.035, 0.028, 0.022), 0.9), steps=24)
        for t in (ring, hole): t.data.transform(Matrix.Translation(middle + way * 0.02) @ way.to_track_quat('Z', 'Y').to_matrix().to_4x4())
        return out + [ring, hole]
    add('epotis', ear('epotis low'), ear_sides(0.014), mirror=True, far=1.0, larger=0.9, reach=0.10)
    pieces[-1].show = ear_sides(0.005)
    # The anchor hangs from it
    iron = Swatch('iron', M.metal('iron', (0.075, 0.075, 0.08), 0.6, patina=(0.10, 0.045, 0.02)), 'black iron', 2.0, 0.4)
    def hook(fine):
        arms = [Vector((0, 0.52 * math.sin(a), -0.98 - 0.36 * math.cos(a) + 0.10)) for a in [math.radians(-95 + 190 * i / (10 if fine else 4)) for i in range((10 if fine else 4) + 1)]]
        k = None if not fine else iron.material
        return [S.beam([(0, 0, 0.06), (0, 0, -1.28)], 'shank', k, 0.075 if fine else 0.09, 0.075 if fine else 0.09, (0, 1, 0), tall=fine), S.beam(arms, 'arms', k, 0.065 if fine else 0.085, 0.085 if fine else 0.095, (1, 0, 0), taper=[0.5, 1, 1.25, 1, 0.5], tall=fine),
                S.beam([(-0.42, 0, -0.16), (0.42, 0, -0.16)], 'stock', k, 0.09, 0.11, (0, 0, 1), tall=fine)]
    anchor = craft.join(hook(False), 'anchor')
    add('anchor', anchor, None, 'black iron', swatch=iron, places=[Matrix.Translation((1.95, -13.66, 2.30)) @ Matrix.Rotation(math.radians(78), 4, 'Z')], mirror=True)
    pieces[-1].show = [craft.join(hook(True), 'anchor')]
    cable = S.sagging((1.62, -13.66, 1.80), (1.93, -13.72, 2.26), 0.10, 6)
    add('cable', S.line(cable, 0.034, 'cable low'), None, 'rope', swatch=hemp, mirror=True, sharp=0)
    pieces[-1].show = [S.line(S.sagging((1.62, -13.66, 1.80), (1.93, -13.72, 2.26), 0.10, 14), 0.026, 'cable', rope, sides=10)]

    # --- Oars: thranites over the outrigger, zygites and thalamites through the hull
    tall_oar, low_oar, simple = oar()
    far_oar = simple('oar far', 2, 2.6)
    rows = (('thranite', 31, -13.6, lambda y: out(y) + 0.02, 1.62, 0.34), ('zygite', 27, -11.6, lambda y: lines.half(y, 0.98) + 0.02, 0.98, 0.25), ('thalamite', 27, -11.9, lambda y: lines.half(y, 0.46) + 0.02, 0.46, 0.15))
    places, far_places, leathers, seats = [], [], [], []
    ROWING = dict(pull=0.54, legs=0.46, slope=0.76)
    for r, (name, count, first, x, z, down) in enumerate(rows):
        for i in range(count):
            y = (i - (count - 1) / 2) * APART + 0.80 + r * APART / 3
            lift = up(y) * (1 if r == 0 else 0.6)
            at, on, (hx, hz), tip = oarlock(x(y), z + lift, 0, down, side=1)
            for side in (1, -1):
                at, on, _, _ = oarlock(x(y), z + lift, 0, down, side=side)
                places.append((Matrix.Translation((0, y, 0)) @ at, on))
                if r == 0: far_places.append(places[-1])
                if r > 0:
                    s_ = clamp(lines.s_of(y))
                    n = lines.normal(s_, lines.v_of(s_, z + lift), side)
                    leathers.append(Matrix.Translation((side * (x(y) - 0.02), y, z + lift)) @ Vector((n.x, n.y * 0.3, n.z - 0.35)).to_track_quat('Z', 'Y').to_matrix().to_4x4())
                else: seats.append(rower(side * (hx + 0.20), y, hz - 0.20 * math.tan(math.asin(clamp((z + lift + down) / 3.15))), side, tip, ROWING))
    add('oars', low_oar, [tall_oar], places=places, larger=1.2, reach=0.05, sharp=0)
    pieces.append(Piece('oars from afar', far_oar, None, places=far_places, swatch=light, far=1.0, near=False, shade=(0.66, 0.53, 0.36), sharp=0))
    sleeve = craft.lathe([(0.115, -0.03), (0.105, 0.08), (0.060, 0.22), (0.05, 0.24)], 'askoma', M.hide('leather of oars', (0.13, 0.075, 0.04)), steps=20)
    short = craft.lathe([(0.13, -0.03), (0.055, 0.24)], 'askoma low', None, steps=5)
    add('askomata', short, [sleeve], 'leather', places=leathers, larger=0.8, reach=0.05)

    # --- Rowers of the upper row
    who = [('south', 'lean', (0.05, 0.035, 0.025), (0, 0, 0), True, crew.CREAM), ('orient', 'broad', (0.03, 0.025, 0.02), (4, 14, 3), False, crew.OCHRE), ('south', 'soldier', (0.13, 0.075, 0.04), (-3, -12, -2), True, crew.RUST),
           ('north', 'lean', (0.24, 0.14, 0.06), (6, -5, 2), False, crew.CREAM), ('south', 'broad', (0.20, 0.19, 0.18), (-2, 8, -3), True, crew.BROWN)]
    for k, (people, build, hair, look, bare, color) in enumerate(who):
        tall, low = crew.figure('oarsman', 'rowing', people=people, build=build, seed=k + 1, triangles=230, dress=dict(bare=bare, color=color), how=dict(ROWING, look=look), hair=hair)
        low = above(low, 0.40)
        mine = [s for i, s in enumerate(seats) if (i * 13 // 2) % 5 == k]
        add(f'rowers {k}', low, [tall], 'skin', places=mine, larger=0.9, far=0.155, every=2)
        pieces[-1].pose = ('rowing', dict(ROWING, look=look), 1.0)  # for shipcheck.py
    # What each sits on: a cushion on a board between the beams
    board, hide = S.box((0, 0, -0.045), (0.36, 0.30, 0.05), 'seat', light.material), M.hide('leather of cushions', (0.20, 0.115, 0.06))
    cushion = S.box((0, 0, 0.005), (0.32, 0.25, 0.055), 'cushion', hide, ease=0.02)
    add('seats', S.box((0, 0, -0.02), (0.36, 0.30, 0.10), 'seat low', tall=False), [board, cushion], 'leather', places=[Matrix.Translation(at @ Vector((0, 0.05, 0.375))) for at, _ in seats], larger=0.6, reach=0.04)

    # --- The long deck over them, open along the middle for the mast, and what it stands on
    def half(y): return between([(-14.6, 0.42), (-13.2, 0.80), (-12.0, 1.12), (-10.2, 1.62), (-7, 1.90), (8, 1.90), (12, 1.52), (13.4, 1.36), (16.0, 1.20)], y)
    def height(x, y): return 2.34 + between([(-15, 0.05), (-10, 0.0), (-5, 0.0), (9, 0.0), (16, 0.16)], y) - 0.02 * x * x
    slot = (-0.48, 0.48, -8.6, 9.6)
    add('deck', S.sheet(half, height, 'deck low', (16.0, -14.4), 22, 6, seams=(1.0,)), [S.floor(half, height, 'deck', decking, (16.0, -14.4), 0.24, 6.5, holes=[slot]), S.box((0, 0.5, 2.05), (1.1, 18.4, 0.05), 'below', M.plain('the hold', (0.035, 0.028, 0.022), 0.9))], far=[S.sheet(half, height, 'deck far', (16.0, -14.4), 8, 2)], larger=0.85)
    add('deck below', S.sheet(half, lambda x, y: height(x, y) - 0.07, 'deck below low', (16.0, -14.4), 10, 2, flip=True), None, swatch=timber_)
    edge = [(half(y), y, height(half(y), y) - 0.02) for y in [16.0 - 30.4 * i / 40 for i in range(41)]]
    add('edge of the deck', S.beam(edge[::3], 'edge low', None, 0.10, 0.16, tall=False), [S.beam(edge, 'edge', pale, 0.10, 0.16)], swatch=light, mirror=True)
    add('end of the deck', S.beam([(-1.22, 16.0, height(1.2, 16) - 0.05), (1.22, 16.0, height(1.2, 16) - 0.05)], 'end low', None, 0.16, 0.24, tall=False), None, swatch=timber_, far=1.0)
    # Rails that run from it up into the neck
    sweep = [(1.24, 14.6, height(1.2, 14.6) + 0.02), (1.18, 15.5, height(1.2, 15.5) + 0.06), (0.86, 16.5, 2.72), (0.50, 17.15, 3.10), (0.24, 17.38, 3.56)]
    add('rails of the stern', S.beam(curve(sweep, 6), 'rail low', None, 0.10, 0.12, tall=False), [S.beam(curve(sweep, 24), 'rail', heavy, 0.10, 0.12)], swatch=timber_, mirror=True, far=0.6)
    # Those of Olympias stand on the outrigger and carry a deck that hides her rowers. Here the deck ends before them, and its posts stand under its edge.
    post = S.beam([(0.0, 0, 0), (0.07, 0, 0.5), (0.0, 0, 1.0)], 'stanchion low', None, 0.10, 0.10, (0, 1, 0), tall=False)
    posts = [Matrix.Translation((half(y) - 0.33, y + 0.10, 1.30 + up(y))) @ Matrix.Diagonal((1, 1, height(half(y), y) - 1.36 - up(y), 1)) for y in [0.80 + (-14 + 2 * i) * APART for i in range(15)]]
    add('stanchions', post, None, swatch=light, places=posts, mirror=True)
    # The dark of the hold
    add('hold', S.sheet(lambda y: lines.half(y, 1.30) + 0.02, lambda x, y: 1.28 + up(y), 'hold low', (13.0, -12.5), 8, 2), None, swatch=dark, far=[S.sheet(lambda y: out(y) - 0.1, lambda x, y: 1.55, 'hold far', (12.2, -11.0), 3, 1)], shade=(0.16, 0.12, 0.09))

    # --- Steering oars, one on each side, and their tillers
    helms = S.timber('helms of ash', (0.34, 0.165, 0.065), 'long', change=0.1, weathered=0.1, carved=0.5)
    ash = Swatch('ash', helms, 'wood')
    def helm_(side):
        top, end = Vector((1.56 * side, 12.55, 3.20)), Vector((2.30 * side, 16.80, -0.50))
        way, long = (end - top).normalized(), (end - top).length
        aft = Vector((0, 1, 0)) - way * way.y  # the blade stands along the ship, all of it behind the loom
        aft.normalize()
        out_ = way.cross(aft).normalized()
        def spot(u, v, w=0.0): return top + way * (u * long) + aft * v + out_ * w
        # As on Olympias: notched where it begins, broad at its end, bound with iron
        rim = [(0.53, -0.080), (0.80, -0.080), (1.0, -0.080), (1.0, 0.20), (1.0, 0.47), (0.80, 0.47), (0.655, 0.47), (0.615, 0.41), (0.625, 0.30), (0.600, 0.18), (0.56, 0.080)]
        def board(shape, thick, name, material):
            b = bmesh.new()
            layer = b.loops.layers.uv.new('atlas')
            rows = [[b.verts.new(spot(u, v, w)) for u, v in shape] for w in (-thick / 2, thick / 2)]
            n = len(shape)
            b.faces.new(rows[0]); b.faces.new(rows[1])
            for i in range(n): b.faces.new((rows[0][i], rows[0][(i + 1) % n], rows[1][(i + 1) % n], rows[1][i]))
            bmesh.ops.recalc_face_normals(b, faces=b.faces)
            for f in b.faces:
                for l in f.loops:
                    d = l.vert.co - top
                    l[layer].uv = (d.dot(way), d.dot(aft) + d.dot(out_))
            S.grained(b)
            return craft.from_bmesh(b, name, material)
        smooth = [S._between(*(Vector((*rim[(i + o) % len(rim)], 0)) for o in (-1, 0, 1, 2)), t_ / 4)[:2] if 6 <= i <= 9 else Vector((*rim[i], 0)).lerp(Vector((*rim[(i + 1) % len(rim)], 0)), t_ / 4)[:2] for i in range(len(rim)) for t_ in range(4)]
        b1 = board(smooth, 0.062, 'blade of the helm', helms)
        craft.modify(b1, 'BEVEL', width=0.014, segments=2, limit_method='ANGLE', angle_limit=math.radians(50))
        S._flat(b1)
        craft.settle(b1)
        tip = spot(0.74, 0.0)
        s1 = S.spar(top, tip, (0.055, 0.075, 0.085, 0.080, 0.045), 'loom of the helm', helms, 14, 2)
        t1 = S.spar(top + way * 0.16, (0.34 * side, 12.74, height(0, 13.1) + 1.0), (0.035, 0.03), 'tiller', helms, 10)
        s2 = S.spar(top, tip, (0.085, 0.085), 'loom low', None, 5)
        b2 = board([rim[i] for i in (0, 2, 4, 6, 7, 9)], 0.07, 'blade low', None)
        t2 = S.spar(top + way * 0.16, (0.34 * side, 12.74, height(0, 13.1) + 1.0), (0.045, 0.04), 'tiller low', None, 4)
        # Lead around its end
        band = board([(0.90, -0.088), (1.004, -0.088), (1.004, 0.20), (1.004, 0.478), (0.90, 0.478)], 0.078, 'shoe of the helm', M.metal('lead of helms', (0.30, 0.31, 0.32), 0.55))
        return [s1, b1, t1, band], craft.join([s2, b2, t2], 'helm low')
    for side, bone in ((1, 'steerL'), (-1, 'steer')):
        tall, low = helm_(side)
        add('helm ' + bone, low, tall, on=bone, swatch=ash, far=0.6)
    add('beam of the helms', S.box((0, 13.34, 2.20), (3.8, 0.22, 0.20), 'beam low', tall=False), None, swatch=timber_)
    # The loom leans on a stout post that ends the outrigger
    add('posts of the helms', S.spar((1.90, 13.28, 1.15), (1.90, 13.28, 2.80), (0.10, 0.09), 'post low', None, 6), None, swatch=timber_, mirror=True)

    # --- Masts, yards, sails, ropes
    foot, top = Vector((0, -1.6, -0.9)), Vector((0, -1.6, 12.2))
    add('mast', S.spar((0, -1.6, 2.4), top, (0.155, 0.14, 0.10), 'mast low', None, 8), None, swatch=light, far=[S.spar((0, -1.6, 2.4), top, (0.19, 0.14), 'mast far', None, 4)])
    add('foremast', S.spar((0, -10.2, 2.3), (0, -11.4, 7.9), (0.11, 0.07), 'foremast low', None, 6), None, swatch=light, far=[S.spar((0, -10.2, 2.3), (0, -11.4, 7.9), (0.15, 0.11), 'foremast far', None, 4)])
    cloth = S.canvas('canvas of triremes', (0.90, 0.84, 0.69), 0.95, 0.26, brails=1.15, sewn=0.010)
    bones = {'hull': (None, (0, 0, 0))}
    def set_sail(name, bone, at, wide, deep, z, low, lean=0.0, full=0.095):
        y = at
        sail = S.Sail(name, ((wide / 2, y, z), (-wide / 2, y, z), (-wide / 2 * 0.94, y - lean - 0.35, z - deep), (wide / 2 * 0.94, y - lean - 0.35, z - deep)), (0, -1, 0.12), full, low=low, material=cloth)
        bones[bone] = ('hull', (0, y, z - deep / 2))
        drawn_up = bone.replace('belly', 'yard')  # see Build._hang
        bones[drawn_up] = ('hull', tuple(on_yard(sail, Vector((0, y, z - deep / 2)))))
        def on(p):
            t = round(sail.give(p) * 15) / 15
            return {bone: t, drawn_up: 1 - t}
        n = low[0]
        def painted(f):
            # A middle cloth in the nation's first colour between two stripes in its second
            across = 5 if len(f.id_data.polygons) == 15 else n
            x = abs((f.index % across + 0.5) / across * 2 - 1)
            return 0.5 if x < 0.40 else 0.0 if x < 0.60 else 1.0
        far_ = sail._mesh((5, 3), name + ' far')
        add(name, sail.low, [sail.cut], 'canvas', on=on, team=painted, far=[far_], larger=0.78, both=True, sharp=0, reach=0.15 + 0.06 * wide)
        pieces[-1].show = [sail.tall]  # what it is baked from goes on over its edges
        yard = [(x * wide / 2 * 1.08, y + 0.02, z + 0.10 + 0.20 * (1 - x * x)) for x in [-1 + 2 * i / 8 for i in range(9)]]
        r = 0.085 if wide > 7 else 0.06
        for a, b in ((0, 4), (8, 4)): pass
        add(name + "'s yard", craft.join([S.spar(yard[0], yard[4], (r * 0.55, r * 1.2), 'yard low', None, 5), S.spar(yard[4], yard[8], (r * 1.2, r * 0.55), 'yard low', None, 5)], 'yard low'), None, swatch=light, far=[S.spar(yard[0], yard[8], (r * 1.3, r * 1.3), 'yard far', None, 3)])
        return sail, yard
    sail, yard = set_sail('mainsail', 'belly', -1.95, 12.0, 7.3, 11.0, (10, 8))
    fore, yard2 = set_sail('foresail', 'belly2', -11.75, 6.3, 3.7, 7.5, (6, 5), 0.2)
    ropes, thin, sheets, fast = [], [], [], []
    def down(x, y):
        """Where a rope is made fast on deck"""
        fast.append(Vector((x, y, height(x, y))))
        return fast[-1] + Vector((0, 0, 0.05))
    def lead(a, b, r=0.030, sag=0.02, n=5):
        ropes.append(S.line(S.sagging(a, b, sag, n), r * 1.9, 'rope'))  # as thick as a pixel where one is as close as one can be
        thin.append(S.line(S.sagging(a, b, sag, 12), r * 0.8, 'rope', rope, sides=8))
    lead((0, -1.6, 12.0), (0, -10.85, 5.5), 0.036, 0.010)  # to the boat mast, over the belly of the sail
    for x in (1, -1):
        lead((0, -1.6, 11.9), down(x * 1.3, 4.6), 0.032, 0.01)
        lead((0, -1.6, 11.9), down(x * 1.55, 1.6), 0.032, 0.01)
        for y in (-0.6, 0.5, 2.7): lead((0, -1.6, 11.8), down(x * 1.62, y), 0.026, 0.0, 1)
        lead(yard[0 if x < 0 else 8], down(x * 1.3, 8.2), 0.022, 0.05)
        sheets.append((sail.place(1 if x < 0 else 0, 1), down(x * 0.55, 5.2), 'yard'))
        lead((0, -11.3, 7.7), down(x * 1.2, -7.2), 0.024, 0.01)
        lead(yard2[0 if x < 0 else 8], down(x * 1.5, -5.6), 0.020, 0.05)
        sheets.append((fore.place(1 if x < 0 else 0, 1), down(x * 0.45, -8.9), 'yard2'))
        for k in (2, 5): lead((0, -1.6, 11.95), yard[4 + x * k if 0 <= 4 + x * k <= 8 else 4 + x * 3], 0.020, 0.0, 1)
        for k, far_ in ((1, 3.8), (2, 4.4), (3, 5.0)): lead(yard[4 + x * k], down(x * (0.50 + 0.07 * k), far_), 0.017, 0.03, 3)  # with which the sail is drawn up
    lead((0, -11.38, 7.85), (0, -15.60, 5.15), 0.026, 0.005)
    add('rigging', craft.join(ropes, 'rigging low'), None, 'rope', swatch=hemp, sharp=0)
    pieces[-1].show = [craft.join(thin, 'rigging')]  # as thick as they were
    # Each is turned around a cleat and hitched there
    turns = [(0.075 * math.cos(a) * (1 + 0.5 * math.sin(a * 0.5)), 0.045 * math.sin(a), 0.035 + 0.012 * a / math.pi) for a in [math.pi * i / 8 for i in range(57)]]
    horns = S.beam([(-0.14, 0, 0.055), (0, 0, 0.035), (0.14, 0, 0.055)], 'cleat', heavy, 0.035, 0.035)
    add('cleats', craft.lathe([(0.11, 0.0), (0.05, 0.13), (0.0, 0.14)], 'cleat low', None, steps=4), [S.line(turns, 0.012, 'turns of rope', rope, sides=6), horns], 'rope', places=[Matrix.Translation(p) for p in fast], swatch=None, larger=0.5, reach=0.05, sharp=0)
    for a, b, bone in sheets:
        add('sheet of ' + bone, S.line([a, b], 0.043, 'sheet low'), None, 'rope', on=hanging(a, b, bone), swatch=hemp, sharp=0)
        pieces[-1].show = [S.line([a, b], 0.018, 'sheet', rope, sides=8)]

    # --- On deck
    marines = [(-6.2, 0.55, 60), (-6.9, -0.5, -30), (11.1, 0.7, 60), (8.0, 0.10, 30), (12.0, -0.85, -70), (6.6, 1.0, 70), (6.9, -1.0, -70), (9.4, 0.8, 60), (9.0, -0.8, -60)]
    for k, look in enumerate(((0, -12, 0), (3, 20, 0), (-2, -30, 2))):
        tall, low = crew.figure('hoplite', 'on_guard', build=('soldier', 'broad', 'lean')[k], seed=k + 11, triangles=300, dress=dict(linen=k != 1), how=dict(look=look))
        mine = [(spun(y, x, height(x, y), turn), leaning('sway', height(x, y), height(x, y) + 1.9)) for i, (y, x, turn) in enumerate(marines) if i % 3 == k]
        add(f'marines {k}', low, [tall], 'linen', places=mine, larger=1.2, far=0.15, sharp=0)
        pieces[-1].pose = ('on_guard', dict(look=look), 1.0)
    for kind, pose, y, x, turn, seed, how, dress, people in (('officer', 'pointing', 14.5, -0.25, 12, 21, None, None, 'south'), ('seaman', 'steering', 13.1, 0.0, 0, 22, dict(out=0.40, up=1.0), dict(color=crew.RUST), 'orient'),
                                                             ('seaman', 'pointing', -14.05, 0.40, -8, 23, None, dict(color=crew.INDIGO), 'orient'), ('seaman', 'sitting', 10.6, -0.9, -60, 25, None, dict(color=crew.GREY), 'south')):
        tall, low = crew.figure(kind, pose, seed=seed, build='lean', triangles=260, how=how, dress=dress, people=people)
        z = height(x, y)
        if pose == 'sitting': z -= 0.0
        add(f'{kind} {pose}', low, [tall], 'wool', places=[(at, crew.holding(at, pose, how, leaning('sway', z, z + 1.9), {'L': 'steerL', 'R': 'steer'}) if pose == 'steering' else leaning('sway', z, z + 1.9)) for at in [spun(y, x, z, turn)]], larger=1.1, far=0.26, sharp=0)
        pieces[-1].pose = (pose, how or {}, 1.0)
    # The trierarch's chair: round boards at its back and sides
    def chair(n):
        floor_ = height(0, 15.3)
        def board(rim, at, thick, turned):
            b = bmesh.new()
            layer = b.loops.layers.uv.new('atlas')
            rows = [[b.verts.new((at + w, 15.3 + p, floor_ + q) if turned else (p, 15.3 + at + w, floor_ + q)) for p, q in rim] for w in (-thick / 2, thick / 2)]
            b.faces.new(rows[0]); b.faces.new(rows[1])
            for i in range(len(rim)): b.faces.new((rows[0][i], rows[0][(i + 1) % len(rim)], rows[1][(i + 1) % len(rim)], rows[1][i]))
            bmesh.ops.recalc_face_normals(b, faces=b.faces)
            for f in b.faces:
                for l in f.loops: l[layer].uv = (l.vert.co.z, l.vert.co.y + l.vert.co.x)
            S.grained(b)
            return craft.from_bmesh(b, 'board')
        back = [(-0.40, 0.0), (0.40, 0.0), (0.40, 0.80)] + [(0.40 * math.cos(a), 0.80 + 0.36 * math.sin(a)) for a in [math.pi * i / n for i in range(1, n)]] + [(-0.40, 0.80)]
        arm = [(0.30, 0.0), (0.30, 0.74)] + [(0.30 - 0.75 * math.sin(a), 0.36 + 0.38 * math.cos(a)) for a in [math.pi / 2 * i / n for i in range(1, n + 1)]] + [(-0.45, 0.0)]
        return [board(back, 0.32, 0.05, False), board(arm, -0.40, 0.05, True), board(arm, 0.40, 0.05, True), S.box((0, 15.3, floor_ + 0.42), (0.78, 0.60, 0.05), 'seat', tall=False)]
    add('chair', craft.join(chair(4), 'chair low'), None, swatch=timber_, sharp=30)
    pieces[-1].show = [craft.join(chair(14), 'chair')]
    pieces[-1].show[0].data.materials.append(heavy)

    bones.update(bladeR=('hull', (-5, 0, 0)), bladeL=('hull', (5, 0, 0)), loomR=('hull', (-1.8, 0, 1.9)), loomL=('hull', (1.8, 0, 1.9)),
                 steer=('hull', (-1.80, 13.90, 1.96)), steerL=('hull', (1.80, 13.90, 1.96)), sway=('hull', (0, 0, 3.6)))

    def give(k): return tuple(-sail.way * sail.most * (1 - k)), tuple(-fore.way * fore.most * (1 - k))
    def actions(rig):
        out_ = {}
        # Lying to: oars held level, just clear of the water, the sail half asleep
        a = Act(rig, 'idle', 4.8, True)
        still = {b + s: v for s in 'LR' for b, v in (('blade', (0, 0.1, 0.37)), ('loom', (0, -0.034, -0.126)))}
        for i in range(9):
            t = i / 8
            k = 0.45 + 0.18 * math.sin(2 * math.pi * t) + 0.10 * math.sin(4 * math.pi * t + 1)
            m, f = give(k)
            w = 0.05 * math.sin(2 * math.pi * t + 0.8)
            a.key(4.8 * t, hull=(0, 0, 0.04 * math.sin(2 * math.pi * t + 0.6), 0.55 * math.sin(2 * math.pi * t), 0, 1.5 * math.sin(2 * math.pi * t + 1.1)), belly=m, belly2=f, sway=(-0.05 * math.sin(2 * math.pi * t + 1.1), 0.02, 0),
                  steer=(0, 0, 0, 0, 3 * math.sin(2 * math.pi * t), 0), steerL=(0, 0, 0, 0, 3 * math.sin(2 * math.pi * t), 0),
                  **{b: (v[0], v[1], v[2] + w * (1 if b.startswith('blade') else -0.34)) for b, v in still.items()})
        out_['idle'] = a.done()
        # One stroke of all three rows together
        a = Act(rig, 'walk', 1.6, True)
        stroke(a, 1.6, sweep=0.80, high=0.44)
        for i in range(5):
            t = i / 4
            m, f = give(0.94 + 0.06 * math.sin(2 * math.pi * t))
            a.key(1.6 * t, hull=(0, 0, 0.03 * math.sin(2 * math.pi * t), 0.5 * math.sin(2 * math.pi * t - 0.5), 0, 0.5 * math.sin(2 * math.pi * t)), belly=m, belly2=f, sway=(0, 0.05 * math.sin(2 * math.pi * t), 0), steer=(0,) * 3, steerL=(0,) * 3)
        out_['walk'] = a.done()
        # Ramming: two hard strokes, the shock, backing water
        a = Act(rig, 'attack', 0.9)
        quick = [(t * 0.5, y, z) for t, y, z in STROKE]
        stroke(a, 0.55, sweep=0.80, high=0.44, rows=STROKE, begin=0.0)
        m, f = give(1.0)
        a.key(0, hull=(0, 0, 0), belly=give(0.8)[0], belly2=give(0.8)[1], sway=(0, 0, 0))
        a.key(0.22, hull=(0, -0.5, 0.05, 1.6, 0, 0), sway=(0, 0.16, 0), belly=m, belly2=f)
        a.key(0.50, hull=(0, -1.7, 0.02, -0.4, 0, 0), sway=(0, 0.06, 0))
        a.key(0.56, hull=(0, -1.35, 0.10, -2.4, 0.6, 1.5), sway=(0, -0.42, 0))
        a.key(0.72, hull=(0, -0.7, 0.03, 1.2, 0.2, -0.8), sway=(0, 0.10, 0))
        a.key(0.9, hull=(0, 0, 0), sway=(0, 0, 0), belly=give(0.8)[0], belly2=give(0.8)[1], **still)
        out_['attack'] = a.done()
        # Struck: she is thrown over, oars of one side fly up
        a = Act(rig, 'hit', 0.5)
        a.key(0, **still, belly=give(0.5)[0], belly2=give(0.5)[1])
        a.key(0.10, hull=(0.25, 0, -0.06, 0.8, 1.2, 6.5), sway=(0.34, 0.05, 0), bladeR=(0, 0.25, 0.8), loomR=(0, -0.085, -0.27), belly=give(0.1)[0], belly2=give(0.1)[1])
        a.key(0.28, hull=(0.1, 0, 0.03, -0.4, 0.3, -3.0), sway=(-0.16, 0, 0), bladeR=(0, 0.2, 0.7), loomR=(0, -0.07, -0.24))
        a.key(0.5, hull=(0, 0, 0), sway=(0, 0, 0), **still, belly=give(0.5)[0], belly2=give(0.5)[1])
        out_['hit'] = a.done()
        a = Act(rig, 'die', 1.2)
        a.key(0, **still)
        a.key(0.4, hull=(0, 0, -0.9, 7, 0, 14), sway=(0.5, 0.2, 0), bladeR=(0, 0.9, 1.6), loomR=(0, -0.3, -0.5), bladeL=(0, -0.7, 0.9), loomL=(0, 0.24, -0.3), belly=give(0)[0], belly2=give(0)[1])
        a.key(1.2, hull=(0, 0.5, -11.0, 30, 0, 28), sway=(0.9, 0.5, 0))
        out_['die'] = a.done()
        # The sails without wind, for ShipGait.kt
        a = Act(rig, 'slack', 0.1)
        a.key(0, belly=give(0)[0], belly2=give(0)[1])
        out_['slack'] = a.done()
        return out_
    # The stylis: a staff at the stern with the flag
    staff = S.spar((0.34, 16.45, 2.4), (0.34, 15.35, 7.2), (0.06, 0.045), 'stylis low', None, 4)
    add('stylis', staff, None, swatch=light, far=1.0)
    flags = [('hull', (0.34, 15.36, 7.15), (0, 2.1, 0), (0, 0, -1.34))]
    return Ship('Trireme', pieces, bones, actions, 2.95, flags, picture=768, hull_of=36.9)


def craft_curve(points, n):
    """Evenly along a smooth curve through the points"""
    points = [Vector(p) for p in points]
    dense = []
    for i in range(len(points) - 1):
        a, b, c, d = points[max(0, i - 1)], points[i], points[i + 1], points[min(len(points) - 1, i + 2)]
        dense += [S._between(a, b, c, d, k / 12) for k in range(12)]
    dense.append(points[-1])
    far = [0.0]
    for p, q in zip(dense, dense[1:]): far.append(far[-1] + (q - p).length)
    out, k = [], 0
    for i in range(n + 1):
        want = far[-1] * i / n
        while k < len(far) - 2 and far[k + 1] < want: k += 1
        out.append(dense[k].lerp(dense[k + 1], (want - far[k]) / max(1e-9, far[k + 1] - far[k])))
    return out


def _disc(at, normal, size, n):
    b = bmesh.new()
    nrm = Vector(normal).normalized()
    x = Vector((0, 1, 0))
    x = (x - nrm * x.dot(nrm)).normalized()
    y = nrm.cross(x)
    b.faces.new([b.verts.new(Vector(at) + (x * math.cos(2 * math.pi * i / n) * 1.3 + y * math.sin(2 * math.pi * i / n) * 0.8) * size) for i in range(n)])
    b.normal_update()
    for f in b.faces:
        if f.normal.dot(nrm) < 0: f.normal_flip()
    return b


def above(thing, z):
    """Without what the ship hides of somebody who sits in it"""
    b = bmesh.new()
    b.from_mesh(thing.data)
    bmesh.ops.delete(b, geom=[f for f in b.faces if all(v.co.z < z for v in f.verts)], context='FACES')
    b.to_mesh(thing.data)
    b.free()
    return thing


def galley():
    """
    Pirates of the ancient Mediterranean: a hemiolia, 'one and a half', light, open and fast: a full row of oars and half a row above it that is cleared away to make room for the mast and
    for boarding. No deck, low sides, tarred, a patched sail. 23 m long, 3.6 m wide.
    """
    from fittings import Build, patch as patch_, spun as spun_
    b = Build(oak=(0.10, 0.062, 0.038), pale=(0.36, 0.23, 0.12), rope=(0.28, 0.20, 0.12))
    lines = S.Lines([
        (11.0, [(0.05, -0.45, 3.0), (0.06, -0.20, 2.0), (0.07, 0.25, 1.15), (0.08, 0.85, 0.50), (0.09, 1.50, 0.15), (0.10, 2.35, 0.0)]),
        (8.6, [(0.06, -0.42), (0.34, -0.25), (0.66, 0.05), (0.92, 0.42), (1.08, 0.86), (1.16, 1.48)]),
        (5.0, [(0.07, -0.66), (0.62, -0.54), (1.10, -0.20), (1.38, 0.18), (1.54, 0.60), (1.62, 1.08)]),
        (0.0, [(0.08, -0.74), (0.78, -0.64), (1.36, -0.28), (1.62, 0.12), (1.76, 0.54), (1.82, 0.98)]),
        (-4.5, [(0.07, -0.70), (0.62, -0.58), (1.14, -0.22), (1.42, 0.16), (1.58, 0.58), (1.66, 1.06)]),
        (-7.8, [(0.06, -0.60), (0.30, -0.46), (0.60, -0.12), (0.82, 0.28), (0.98, 0.78), (1.08, 1.40)]),
        (-9.9, [(0.05, -0.36, 0.55), (0.06, -0.22, 0.50), (0.07, 0.02, 0.35), (0.08, 0.40, 0.10), (0.09, 0.95, -0.12), (0.10, 1.90, -0.15)])])
    wood = S.timber('planks of galleys', (0.17, 0.10, 0.058), sea=(0.032, 0.027, 0.025), wet=(0.10, 0.50), change=0.42, weathered=0.15, pegs=0.5, salt=0.45)
    b.add('hull', S.grid(lines, 'hull low', 30, 8, seams=(0.5,)), [S.planks(lines, 'hull', wood, strakes=11, long=5.0, thick=0.045, fine=60, gap=0.014)], mirror=True, far=[S.grid(lines, 'hull far', 12, 4)], larger=1.25)
    inside = lambda off: (lambda s: max(0.0, off))
    lining = S.grid(lines, 'lining', 22, 5, v=(0.30, 1.0), off=-0.07)
    lining.data.flip_normals()
    b.add('inside', lining, None, swatch=b.pine, mirror=True, far=[_flipped(S.grid(lines, 'lining far', 8, 2, v=(0.30, 1.0), off=-0.07))])
    half_in = lambda y: max(0.03, lines.half(y, low_(0, y)) - 0.03)
    low_ = lambda x, y: 0.20 + between([(-8.9, 0.30), (-5, 0.0), (5, 0.0), (9.6, 0.50)], y)
    b.add('bottom boards', S.sheet(half_in, low_, 'boards low', (9.6, -8.9), 9, 2), None, swatch=b.pine, far=[S.sheet(half_in, low_, 'boards far', (9.6, -8.9), 3, 1)])
    rail = [lines.at(i / 22, 1.0, 1, 0.0) for i in range(23)]
    b.add('rail', S.beam(rail, 'rail low', None, 0.17, 0.12, tall=False), None, swatch=b.oak, mirror=True, far=[S.beam(rail[::3], 'rail far', None, 0.20, 0.16, tall=False)])
    for name, h in (('wale', 0.56),):
        p, n = [], []
        for i in range(17):
            y = 9.9 - 19.4 * i / 16
            s_ = clamp(lines.s_of(y), 0.004, 0.996)
            v = lines.v_of(s_, h + 0.0045 * y * y)
            p.append(lines.at(s_, v, 1, 0.05)); n.append(lines.normal(s_, v))
        b.add(name, S.beam(p, 'wale low', None, 0.10, 0.16, n, tall=False), None, swatch=b.oak, mirror=True, far=[S.beam(p[::4], 'wale far', None, 0.13, 0.2, n[::4], tall=False)], sharp=30)
    # The stem is a plain horn that leans ahead; the ram below it a boar's head with a blunt snout that turns up, as on the cup in the British Museum (B436) and the ships of Samos
    b.timber('stem', [(0, -9.6, -0.35), (0, -10.0, 0.30), (0, -9.92, 1.10), (0, -9.88, 1.90), (0, -10.05, 2.55), (0, -10.50, 3.00)], 0.20, 0.36, (0, 1, 0.01), low=8, far=3, taper=0.45)
    metal = b.swatch('bronze of galleys', (0.42, 0.28, 0.12), 'bronze', 0.45, True)
    def boar(n, rows):
        bm = bmesh.new()
        rings = [[bm.verts.new((w * math.cos(2 * math.pi * i / n), y, z + h * math.sin(2 * math.pi * i / n))) for i in range(n)] for y, z, w, h in rows]
        for r, q in zip(rings, rings[1:]):
            for i in range(n): bm.faces.new((r[i], r[(i + 1) % n], q[(i + 1) % n], q[i]))
        bm.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return craft.from_bmesh(bm, 'boar')
    shape = [(-8.9, 0.02, 0.20, 0.30), (-9.7, 0.05, 0.31, 0.42), (-10.5, 0.10, 0.33, 0.40), (-11.0, 0.13, 0.26, 0.30), (-11.45, 0.21, 0.18, 0.20), (-11.72, 0.28, 0.165, 0.17), (-11.80, 0.30, 0.20, 0.20), (-11.90, 0.31, 0.19, 0.19)]
    parts = [boar(10, shape)]
    for x in (-1, 1):
        parts.append(S.beam([(0.18 * x, -10.45, 0.42), (0.30 * x, -10.25, 0.68)], 'ear', None, 0.16, 0.06, (0, 1, 0), taper=0.3, tall=False))
        parts.append(S.beam([(0.17 * x, -11.35, 0.12), (0.27 * x, -11.50, 0.26), (0.27 * x, -11.46, 0.44)], 'tusk', None, 0.07, 0.07, (0, 1, 0.1), taper=0.3, tall=False))
    for t in parts:
        for l in [l.name for l in t.data.uv_layers]: t.data.uv_layers.remove(t.data.uv_layers[l])
    b.add('boar of the ram', craft.join(parts, 'boar'), None, 'bronze', swatch=metal, far=[boar(5, shape[::2] + shape[-1:])], sharp=35)
    e = lines.s_of(-8.95)
    at, normal = lines.at(e, lines.v_of(e, 1.19)), lines.normal(e, lines.v_of(e, 1.19))
    eyes_, low, far_ = eye(at, normal, 0.33, lines, next(p for p in b.pieces if p.name == 'hull').tall)
    b.add('eye', low, eyes_, 'stone', mirror=True, far=[far_], larger=2.2, reach=0.06)
    # Round the bow a railing with hides, behind which boarders wait
    def bow_rail(h): return [lines.at(clamp(lines.s_of(y)), 1.0, 1, 0.0) + Vector((0.02, 0, h)) for y in (-7.4, -8.2, -9.0, -9.75)]
    for h in (0.30, 0.56): b.timber('railing of the bow', bow_rail(h), 0.07, 0.07, low=3, mirror=True)
    for p_, q_ in zip(bow_rail(0.0), bow_rail(0.60)): b.timber('post of the bow', [p_, q_], 0.08, 0.08, (0, 1, 0), low=1, mirror=True)
    hides = b.swatch('hides', (0.15, 0.085, 0.045), 'leather', 0.8)
    b.add('hides of the bow', patch([bow_rail(0.08), bow_rail(0.52)], 'hides', towards=(1, 0, 0)), None, 'leather', swatch=hides, mirror=True, both=True, far=1.0)
    b.timber('sternpost', [(0, 8.2, -0.45), (0, 9.8, 0.15), (0, 10.75, 1.20), (0, 11.15, 2.30), (0, 11.08, 3.15), (0, 10.68, 3.82), (0, 10.05, 4.06), (0, 9.50, 3.88), (0, 9.22, 3.42)], 0.20, 0.27, (0, 1, 0.01), low=11, far=5, taper=0.62)
    knob = craft.lathe([(0.0, -0.20), (0.10, -0.15), (0.155, -0.02), (0.13, 0.11), (0.07, 0.17), (0.0, 0.18)], 'knob', b.heavy, steps=24)
    b.add('knob of the stern', craft.move(craft.lathe([(0.0, -0.20), (0.15, -0.03), (0.0, 0.18)], 'knob low', None, steps=6), at=(0, 9.20, 3.30)), None, swatch=b.oak).show = [craft.move(knob, at=(0, 9.20, 3.30))]

    # --- Oars: sixteen a side, and seven above them ahead of the mast
    tall_oar, low_oar, simple = oar(long=4.0, inboard=1.05, blade=0.80, wide=0.19)
    far_oar = simple('oar far', 2, 2.6)
    places, far_places, seats, thwarts = [], [], [], []
    ROWING = dict(pull=0.54, legs=0.32, slope=0.55)
    for name, count, mid, z0, x_out, down in (('lower', 16, 0.35, 1.0, 0.03, 0.24), ('upper', 7, -3.9, 1.30, 0.52, 0.28)):
        for i in range(count):
            y = mid + (i - (count - 1) / 2) * 0.96 + (0.48 if name == 'upper' else 0)
            z = (lines.sheer(y) + 0.06) if name == 'lower' else lines.sheer(y) + 0.34
            x = lines.at(lines.s_of(y), 1).x + x_out
            for side in (1, -1):
                at, on, (hx, hz), tip_ = oarlock(x, z, 0, down, long=4.0, side=side)
                places.append((Matrix.Translation((0, y, 0)) @ at, on))
                far_places.append(places[-1])
                seats.append(rower(side * (hx + 0.20), y, hz - 0.20 * math.tan(math.asin(clamp((z + down) / 2.95))), side, tip_, ROWING))
            if name == 'lower': thwarts.append((y - 0.47, lines.half(y - 0.47, hz - 0.45) - 0.03, hz - 0.42))
    b.add('oars', low_oar, [tall_oar], places=places, larger=1.2, reach=0.05, sharp=0)
    b.add('oars from afar', far_oar, None, places=far_places, swatch=b.pine, far=1.0, near=False, shade=(0.50, 0.37, 0.23), sharp=0)
    for i, (y, w, z) in enumerate(thwarts): b.add(f'thwart {i}', S.box((0, y, z), (2 * w, 0.24, 0.06), 'thwart', tall=False), None, swatch=b.pine)
    gangway = S.box((0, 0.4, 0.62), (0.55, 15.5, 0.07), 'gangway low', tall=False)
    # Those of the upper half row sit on a plank along the side, over the shoulders of the others
    b.timber('upper bench', [(x, y, lines.sheer(y) + 0.44) for x, y in ((1.42, -0.6), (1.44, -3.0), (1.30, -5.4), (1.06, -7.2))], 0.30, 0.06, low=4, mirror=True)
    b.add('gangway', gangway, None, swatch=b.pine, far=1.0)
    outer = [(lines.at(lines.s_of(y), 1).x + 0.30, y, lines.sheer(y) + 0.28) for y in (-0.2, -2.0, -4.0, -6.0, -7.6)]
    b.timber('upper rail', outer, 0.12, 0.10, low=4, mirror=True, far=4)
    for k in range(3):
        from crew import figure
        tall, low = figure('oarsman', 'rowing', build=('broad', 'lean', 'soldier')[k], seed=k + 31, triangles=230, people=('south', 'north', 'orient')[k], dress=dict(bare=k == 0, color=((0.24, 0.14, 0.08), (0.34, 0.33, 0.31), (0.36, 0.10, 0.07))[k]), how=ROWING, hair=((0.03, 0.025, 0.02), (0.20, 0.10, 0.04), (0.05, 0.03, 0.02))[k])
        low = above(low, 0.32)
        b.add(f'rowers {k}', low, [tall], 'skin', places=[s for i, s in enumerate(seats) if (i * 7 // 3) % 3 == k], larger=1.0, far=0.18, every=1).pose = ('rowing', ROWING, 1.0)

    # --- Mast, a sail of many cloths in the colours of whoever they are
    patched = S.canvas('patched canvas', (0.66, 0.50, 0.31), 0.72, 0.55)
    b.spar('mast', (0, -0.4, 0.0), (0, -0.4, 8.6), (0.14, 0.13, 0.09), sides=8)
    def rags(f):
        """Patched and dirty, with bands in the colours of whoever they are along the yard"""
        across = 10 if len(f.id_data.polygons) == 60 else 5
        k, row = f.index % across, f.index // across
        if across == 10: return 0.5 if row < 2 else 0.0 if row == 2 else 0.5 if (k, row) in ((7, 4), (2, 5)) else 1.0
        return 0.5 if row == 0 else 1.0
    sail, ends = b.square('mainsail', 'belly', -0.4, 7.9, 6.8, 7.2, 5.0, patched, brace=8, ahead=0.28, r=0.085, low=(10, 6), far=(5, 2), full=0.14, team=rags, larger=0.85)
    top = (0, -0.4, 8.45)
    b.rope(top, (0, -10.3, 2.85), 0.05, 0.01, 2, far=False)
    b.rope(top, (0, 11.05, 3.0), 0.05, 0.01, 2)
    for s_ in (1, -1):
        b.rope(top, (1.7 * s_, 1.6, 1.15), 0.05, 0.0)
        b.rope(top, (1.7 * s_, 2.6, 1.15), 0.05, 0.0)
        e = ends[0] if s_ > 0 else ends[1]
        b.rope(e, (1.1 * s_, 7.6, 1.5), 0.04, 0.05)
        b.rope(top, e, 0.04, 0.0)
        b.rope(sail.place(0 if s_ > 0 else 1, 1), (1.6 * s_, 4.4, 1.1), 0.045, 0.05, hangs='yard')

    # --- Shields of hide along the rail aft, where they can be reached; what has been taken
    shield = craft.lathe([(0.0, 0.11), (0.10, 0.09), (0.12, 0.05), (0.30, 0.035), (0.37, 0.0)], 'shield', None, steps=10)
    spots = []
    for i in range(7):
        y = 2.2 + 0.80 * i
        p = lines.at(lines.s_of(y), 0.97, 1, 0.10)
        spots.append(Matrix.Translation(p) @ Vector((1, 0, 0.12)).to_track_quat('Z', 'Y').to_matrix().to_4x4())
    b.add('shields', shield, None, 'paint', swatch=b.paint, places=spots, mirror=True, far=(craft.lathe([(0.0, 0.11), (0.37, 0.0)], 'shield far', None, steps=6),), team=lambda f: 0.5 if f.center.xy.length > 0.13 else 0.0)
    jar = craft.lathe([(0.0, 0.0), (0.05, 0.0), (0.15, 0.25), (0.19, 0.48), (0.15, 0.68), (0.07, 0.78), (0.09, 0.90), (0.0, 0.90)], 'amphora', None, steps=7)
    clay = b.swatch('clay', (0.52, 0.27, 0.14), 'stone', 0.8)
    b.add('jars', jar, None, 'stone', swatch=clay, places=[spun_(7.3, 0.35, 0.55), spun_(7.6, 0.02, 0.58), spun_(7.35, -0.32, 0.55)], far=0.6)
    b.add('chest', S.box((0.1, -6.3, 0.75), (0.75, 0.5, 0.46), 'chest', tall=False), None, swatch=b.oak)

    # --- Steering oars
    for side, bone in ((1, 'steerL'), (-1, 'steer')):
        t, e = Vector((0.95 * side, 8.4, 2.25)), Vector((1.75 * side, 10.3, -0.65))
        way = e - t
        low = craft.join([S.spar(t + way * 0.06, (0.50 * side, 7.76, 1.05 + 1.15), (0.05, 0.04), 'tiller', None, 4), S.spar(t, t + way * 0.62, (0.07, 0.07), 'loom', None, 5), S.beam([t + way * 0.60, t + way * 0.75, e], 'blade', None, 0.38, 0.07, (1, 0, 0), tall=False)], 'helm')
        b.add('helm ' + bone, low, None, on=bone, swatch=b.pine, far=0.6)
        b.bones[bone] = ('hull', (1.3 * side, 9.2, 1.2))

    # --- Boarders: at the bow, by the mast, and one at the helm
    b.people('pirate', 'standing', [(0.9, 0.0, 0.66, 40)], seed=61, dress=dict(color=(0.30, 0.10, 0.07)), triangles=340)
    b.people('pirate', 'on_guard', [(-1.9, 0.0, 0.66, 10), (8.9, 0.3, 1.30, 30)], seed=62, build='broad', people='north', dress=dict(color=(0.16, 0.15, 0.15), helmet=True, shield=True), hair=(0.24, 0.12, 0.05), triangles=340, far=0.3)
    b.people('pirate', 'pointing', [(-7.95, -0.02, 0.78, 0)], seed=63, people='orient', dress=dict(color=(0.10, 0.12, 0.14)), triangles=340)
    b.people('seaman', 'steering', [(8.1, 0.0, 1.05, 0)], seed=64, dress=dict(color=(0.24, 0.14, 0.08), felt=False), how=dict(up=1.15, out=0.5), holds={'L': 'steerL', 'R': 'steer'})
    b.rigging()
    b.bones.update(bladeR=('hull', (-4, 0, 0)), bladeL=('hull', (4, 0, 0)), loomR=('hull', (-0.9, 0, 1.5)), loomL=('hull', (0.9, 0, 1.5)))
    b.add('staff', S.spar((0, 9.9, 3.9), (0, 10.1, 6.2), (0.055, 0.045), 'staff', None, 4), None, swatch=b.pine, far=1.0)
    flags = [('hull', (0, 10.1, 6.15), (0, 1.9, 0), (0, 0, -1.2))]

    def actions(rig):
        still = {n + s_: v for s_ in 'LR' for n, v in (('blade', (0, 0.1, 0.45)), ('loom', (0, -0.035, -0.158)))}
        out = {}
        a = Act(rig, 'idle', 4.4, True)
        for i in range(9):
            t = 2 * math.pi * i / 8
            w = 0.06 * math.sin(t + 0.8)
            a.key(4.4 * i / 8, hull=(0, 0, 0.05 * math.sin(t + 0.6), 0.9 * math.sin(t), 0, 2.4 * math.sin(t + 1.1)), **b.slack(0.45 + 0.2 * math.sin(t) + 0.1 * math.sin(2 * t + 1)), sway=(-0.05 * math.sin(t + 1.1), 0.02, 0),
                  steer=(0, 0, 0, 0, 3 * math.sin(t), 0), steerL=(0, 0, 0, 0, 3 * math.sin(t), 0), **{n: (v[0], v[1], v[2] + w * (1 if n.startswith('blade') else -0.35)) for n, v in still.items()})
        out['idle'] = a.done()
        a = Act(rig, 'walk', 1.5, True)
        stroke(a, 1.5, sweep=0.84, high=0.60, gear=0.355)
        for i in range(5):
            t = 2 * math.pi * i / 4
            a.key(1.5 * i / 4, hull=(0, 0, 0.04 * math.sin(t), 0.8 * math.sin(t - 0.5), 0, 0.6 * math.sin(t)), **b.slack(0.95 + 0.05 * math.sin(t)), sway=(0, 0.05 * math.sin(t), 0))
        out['walk'] = a.done()
        a = Act(rig, 'attack', 0.9)
        stroke(a, 0.55, sweep=0.84, high=0.60, gear=0.355)
        a.key(0, hull=(0, 0, 0), sway=(0, 0, 0), **b.slack(0.8))
        a.key(0.22, hull=(0, -0.4, 0.05, 2.0, 0, 0), sway=(0, 0.18, 0), **b.slack(1.0))
        a.key(0.50, hull=(0, -1.3, 0.02, -0.6, 0, 0), sway=(0, 0.06, 0))
        a.key(0.56, hull=(0, -1.0, 0.10, -3.0, 0.8, 2.5), sway=(0, -0.20, 0))
        a.key(0.72, hull=(0, -0.5, 0.03, 1.4, 0.3, -1.2), sway=(0, 0.12, 0))
        a.key(0.9, hull=(0, 0, 0), sway=(0, 0, 0), **b.slack(0.8), **still)
        out['attack'] = a.done()
        a = Act(rig, 'hit', 0.5)
        a.key(0, **still, **b.slack(0.5))
        a.key(0.10, hull=(0.25, 0, -0.06, 0.9, 1.4, 8.0), sway=(0.36, 0.05, 0), bladeR=(0, 0.25, 0.8), loomR=(0, -0.09, -0.28), **b.slack(0.1))
        a.key(0.28, hull=(0.1, 0, 0.03, -0.5, 0.4, -3.6), sway=(-0.18, 0, 0), bladeR=(0, 0.2, 0.7), loomR=(0, -0.07, -0.24))
        a.key(0.5, hull=(0, 0, 0), sway=(0, 0, 0), **still, **b.slack(0.5))
        out['hit'] = a.done()
        a = Act(rig, 'die', 1.2)
        a.key(0, **still)
        a.key(0.4, hull=(0, 0, -0.6, 7, 0, 16), sway=(0.5, 0.2, 0), bladeR=(0, 0.9, 1.6), loomR=(0, -0.3, -0.5), **b.slack(0))
        a.key(1.2, hull=(0, 0.5, -9.5, 30, 0, 30), sway=(0.9, 0.5, 0))
        out['die'] = a.done()
        a = Act(rig, 'slack', 0.1)
        a.key(0, **b.slack(0))
        out['slack'] = a.done()
        return out
    return Ship('Galley', b.pieces, b.bones, actions, 2.35, flags, picture=768, hull_of=23.2)


def _flipped(thing):
    thing.data.flip_normals()
    return thing
