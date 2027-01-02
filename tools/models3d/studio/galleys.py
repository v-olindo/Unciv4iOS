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
from shipyard import Act, Piece, Ship, Swatch

PINE, OAK, FIR, PITCH = (0.33, 0.19, 0.09), (0.20, 0.115, 0.06), (0.60, 0.45, 0.27), (0.040, 0.033, 0.030)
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
    """Along x from its handle at 0 to the end of the blade: (tall, low, simple)"""
    wood = S.timber('oar', (0.58, 0.44, 0.27), 'X', change=0.2)
    shaft = S.spar((0, 0, 0), (long - blade, 0, 0), (0.030, 0.042, 0.045, 0.036), 'loom', wood, 12, 2)
    b = bmesh.new()
    rows = []
    for i in range(13):
        t = i / 12
        half, thick = 0.036 + (wide / 2 - 0.036) * math.sin(min(1, t * 1.7) * math.pi / 2) ** 1.2, 0.036 - 0.022 * t
        x = long - blade * (1 - t)
        rows.append([b.verts.new((x, y * half, z * thick)) for y, z in ((-1, 0), (-0.5, 0.7), (0, 1), (0.5, 0.7), (1, 0), (0.5, -0.7), (0, -1), (-0.5, -0.7))])
    for r, q in zip(rows, rows[1:]):
        for j in range(8): b.faces.new((r[j], q[j], q[(j + 1) % 8], r[(j + 1) % 8]))
    b.faces.new(rows[-1]); b.faces.new(rows[0][::-1])
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    tall = craft.join([shaft, craft.from_bmesh(b, 'blade', wood)], 'oar')
    def low_(name, sides, k):
        """Four rings: handle, neck, shoulder of the blade, its end. They are where the weights of two bones are exact, see oarlock()"""
        b = bmesh.new()
        layer = b.loops.layers.uv.new('atlas')
        rings = []
        for x, y, z in ((0.0, 0.045 * k, 0.045 * k), (long * 0.8, 0.048 * k, 0.045 * k), (long * 13 / 15, wide * 0.5 * (1 + (k - 1) * 0.4), 0.026 * k), (long, wide * 0.5 * (1 + (k - 1) * 0.4), 0.016 * k)):
            ring = ((-y, -z), (y, -z), (y, z), (-y, z)) if sides == 4 else ((-y, 0), (0, -z), (y, 0), (0, z))
            rings.append([b.verts.new((x, p, q)) for p, q in ring])
        for r, q in zip(rings, rings[1:]):
            for j in range(4):
                f = b.faces.new((r[j], q[j], q[(j + 1) % 4], r[(j + 1) % 4]))
                for l in f.loops: l[layer].uv = (l.vert.co.x, l.vert.co.y)
        for l in b.faces.new(rings[-1]).loops: l[layer].uv = (l.vert.co.x, l.vert.co.y)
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


def leaning(bone, low, high, rest='hull'):
    """Sways from the hips up"""
    def on(p):
        t = clamp((p.z - low) / (high - low))
        return {bone: t, rest: 1 - t}
    return on


def eye(at, normal, size=0.34):
    """Painted marble, set on the bow"""
    b = bmesh.new()
    n = Vector(normal).normalized()
    x = Vector((0, 1, 0))
    x = (x - n * x.dot(n)).normalized()
    y = n.cross(x)
    if y.z < 0: y = -y
    out = []
    for radius, lift, color, name in ((1.0, 0.03, (0.80, 0.77, 0.68), 'marble'), (0.52, 0.045, (0.06, 0.16, 0.34), 'iris of eyes'), (0.26, 0.055, (0.01, 0.01, 0.01), 'pupil of eyes'), ):
        ring = []
        for i in range(28):
            a = 2 * math.pi * i / 28
            almond = 1.0 if radius < 0.9 else 1.0
            ring.append(Vector(at) + n * lift + (x * math.cos(a) * 1.30 * almond + y * math.sin(a) * (0.80 if radius > 0.9 else 1.0)) * size * radius * (1.0 if radius > 0.9 else 0.9))
        b = bmesh.new()
        b.faces.new([b.verts.new(p) for p in ring])
        b.normal_update()
        for f in b.faces:
            if f.normal.dot(n) < 0: f.normal_flip()
        out.append(craft.from_bmesh(b, name, M.plain(name, color, 0.4, bumps=14, deep=0.002)))
        craft.modify(out[-1], 'SOLIDIFY', thickness=0.02, offset=-1)
        craft.settle(out[-1])
    return out


def ram(y, z, back=1.15, long=2.5, wide=0.66):
    """Cast bronze after the one found at Athlit: a sleeve over the ends of wale and keel, three fins across, one upright, a raised edge where it is nailed on. Tip at [y]."""
    metal = M.metal('bronze of rams', BRONZE, 0.36, dents=0.01, worn=0.35, patina=(0.20, 0.34, 0.26))
    def sleeve(sides, rows, k=1.0):
        b = bmesh.new()
        layer = b.loops.layers.uv.new('atlas')
        rings = []
        for i in range(rows + 1):
            t = i / rows
            h, w = (back * (1 - t) ** 1.25 + 0.36 * (1 - (1 - t) ** 1.25)) / 2 * k, (0.60 * (1 - t) + 0.15 * t) / 2 * k
            low = -0.10 * (1 - t)
            ring = []
            for j in range(sides):
                a = 2 * math.pi * (j + 0.5) / sides
                c, s = math.cos(a), math.sin(a)
                ring.append(b.verts.new((w * math.copysign(abs(c) ** 0.7, c), y + long * (1 - t) - 0.02, z + low + h * math.copysign(abs(s) ** 0.8, s))))
            rings.append(ring)
        for r, (p, q) in enumerate(zip(rings, rings[1:])):
            for j in range(sides): b.faces.new((p[j], p[(j + 1) % sides], q[(j + 1) % sides], q[j]))
        b.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        return craft.from_bmesh(b, 'ram', metal)
    def fins(tall):
        out = []
        for dz, w in ((0.17, 0.92), (0.0, 1.0), (-0.17, 0.92)):
            pts = [(0, y + 0.62, z + dz * 0.55), (0, y + 0.3, z + dz * 0.9), (0, y, z + dz)]
            f = S.beam(pts, 'fin', metal, wide=wide * w, deep=0.055 if tall else 0.065, tall=tall, ease=0.02)
            for v in f.data.vertices:  # broad in front, running out behind
                k = clamp((y + 0.66 - v.co.y) / 0.6)
                v.co.x *= 0.30 + 0.70 * k
            out.append(f)
        out.append(S.box((0, y + 0.20, z), (0.06, 0.42, 0.44), 'stem of the ram', metal, tall=tall))
        return out
    tall = [sleeve(28, 16), *fins(True)]
    # Raised edge and nails
    for t, name in ((0.02, 'lip'), (0.30, 'rib')):
        h, w = (back * (1 - t) ** 1.25 + 0.36 * (1 - (1 - t) ** 1.25)) / 2 + 0.01, (0.60 * (1 - t) + 0.15 * t) / 2 + 0.01
        ring = [(w * math.copysign(abs(math.cos(a)) ** 0.7, math.cos(a)), y + long * (1 - t), z - 0.10 * (1 - t) + h * math.copysign(abs(math.sin(a)) ** 0.8, math.sin(a))) for a in [2 * math.pi * k / 28 for k in range(28)]]
        tall.append(craft.rope(ring, 0.028, name, metal, closed=True))
    low = craft.join([sleeve(8, 4, 1.02), *fins(False)], 'ram low')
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
        act.key(at, rowers=(0, -y * gear * 1.05, 0))
    return act


def trireme():
    lines = S.Lines([
        (17.9, [(0.05, -0.60, 4.6), (0.06, -0.28, 3.1), (0.07, 0.25, 1.9), (0.08, 1.00, 0.95), (0.09, 1.95, 0.30), (0.10, 3.10, 0.0)]),
        (15.0, [(0.06, -0.52), (0.34, -0.26), (0.74, 0.18), (1.04, 0.84), (1.20, 1.66), (1.24, 2.62)]),
        (12.0, [(0.07, -0.88), (0.60, -0.68), (1.12, -0.22), (1.42, 0.36), (1.60, 1.02), (1.66, 1.84)]),
        (7.5, [(0.08, -1.08), (0.78, -0.92), (1.42, -0.42), (1.70, 0.16), (1.86, 0.78), (1.90, 1.40)]),
        (0.0, [(0.08, -1.18), (0.84, -1.02), (1.52, -0.50), (1.80, 0.12), (1.94, 0.76), (1.98, 1.36)]),
        (-6.0, [(0.08, -1.16), (0.80, -1.02), (1.42, -0.52), (1.70, 0.12), (1.84, 0.78), (1.90, 1.40)]),
        (-10.5, [(0.08, -1.10), (0.55, -0.98), (1.00, -0.55), (1.26, 0.13), (1.44, 0.90), (1.56, 1.76)]),
        (-13.6, [(0.07, -1.00), (0.26, -0.86), (0.50, -0.48), (0.70, 0.24), (0.90, 1.20), (1.06, 2.34)]),
        (-15.9, [(0.05, -0.72, 0.30), (0.06, -0.52, 0.50), (0.07, -0.10, 0.45), (0.08, 0.56, -0.05), (0.09, 1.45, -0.42), (0.10, 2.60, -0.50)]),
    ])
    wood = S.timber('planks of pine', PINE, sea=PITCH, wet=(0.25, 0.75), change=0.30, weathered=0.10)
    heavy = S.timber('wales of oak', OAK, 'Y', change=0.15, weathered=0.2)
    decking = S.timber('deck of fir', FIR, change=0.24, weathered=0.5)
    pale = S.timber('fir', (0.50, 0.35, 0.19), 'Y', change=0.22, weathered=0.25)
    rope = S.hemp('hemp', (0.30, 0.22, 0.13))
    timber_ = Swatch('oak', heavy, 'wood')
    light = Swatch('fir', pale, 'wood')
    hemp = Swatch('hemp', rope, 'rope', 2.0, 0.12, lambda x, y: [craft.rope([(dx, -x / 2 + x * i / 30, 0.0) for i in range(31)], 0.022, 'strand', rope) for dx in [-y / 2 + y * k / 5 for k in range(6)]])
    dark = Swatch('dark', M.plain('the hold', (0.035, 0.028, 0.022), 0.9), 'wood', 1, 1)
    paint = Swatch('paint', M.plain('painted band', (0.80, 0.80, 0.80), 0.6, bumps=8, deep=0.006), 'paint', 2.4, 0.5)
    pieces = []
    def add(*a, **k): pieces.append(Piece(*a, **k))

    # --- Hull
    add('hull', S.grid(lines, 'hull low', 40, 9, seams=(0.5,)), [S.planks(lines, 'hull', wood, strakes=13, long=7.5, thick=0.045)], mirror=True, far=[S.grid(lines, 'hull far', 15, 4)])
    for name, up, wide, deep, y0, y1 in (('main wale', 0.34, 0.11, 0.20, 16.2, -15.6), ('upper wale', 0.98, 0.09, 0.15, 16.9, -14.8)):
        def points(n, off, up=up, y0=y0, y1=y1):
            out, ns = [], []
            for i in range(n + 1):
                y = y0 + (y1 - y0) * i / n
                s_ = clamp(lines.s_of(y), 0.004, 0.996)
                # It rises towards both ends with the sheer, and runs into the ram in front
                h = up + between([(-16, -0.18 if up < 0.5 else 0.10), (-11, 0.0), (9, 0.0), (17, 0.75)], y)
                v = lines.v_of(s_, h)
                out.append(lines.at(s_, v, 1, off))
                ns.append(lines.normal(s_, v))
            return out, ns
        p, n = points(48, 0.05)
        q, m = points(20, 0.06)
        # [deep] goes along the normal, [wide] up the side
        add(name, S.beam(q, name + ' low', None, deep, wide, m, tall=False), [S.beam(p, name, heavy, deep, wide, n)], swatch=timber_, mirror=True, sharp=30)
        pieces[-1].tall = [S.beam(p, name, heavy, deep, wide, n)]
    rail = [lines.at(i / 30, 1.0, 1, 0.02) for i in range(1, 30)]
    add('rail', S.beam(rail[::2], 'rail low', None, 0.16, 0.10, tall=False), [S.beam(rail, 'rail', heavy, 0.16, 0.10)], swatch=timber_, mirror=True)

    # Keel, sternpost that sweeps up into the aphlaston, stempost with its horn
    stern = [(0, 12.6, -0.92), (0, 14.2, -0.66), (0, 15.5, -0.10), (0, 16.6, 0.75), (0, 17.4, 1.75), (0, 17.9, 2.75), (0, 18.05, 3.60), (0, 17.85, 4.40), (0, 17.25, 5.00), (0, 16.45, 5.25)]
    stem = [(0, -16.2, 0.10), (0, -15.95, 0.60), (0, -15.55, 1.25), (0, -15.40, 1.95), (0, -15.50, 2.65), (0, -15.95, 3.45), (0, -16.55, 3.95), (0, -17.0, 4.0)]
    def curve(points, n): return craft_curve(points, n)
    add('sternpost', S.beam(curve(stern, 12), 'sternpost low', None, 0.22, 0.30, (0, 1, 0.01), taper=0.35, tall=False), [S.beam(curve(stern, 40), 'sternpost', heavy, 0.20, 0.28, (0, 1, 0.01), taper=0.35)], swatch=timber_, far=1.0)
    add('stempost', S.beam(curve(stem, 7), 'stempost low', None, 0.22, 0.28, (0, 1, 0.01), taper=0.55, tall=False), [S.beam(curve(stem, 30), 'stempost', heavy, 0.20, 0.26, (0, 1, 0.01), taper=0.55)], swatch=timber_, far=1.0)
    keel = [(0, 13.0, -0.95), (0, 7.5, -1.16), (0, 0, -1.26), (0, -6, -1.24), (0, -11, -1.14), (0, -15.6, -0.72)]
    add('keel', S.beam(keel, 'keel low', None, 0.18, 0.22, tall=False), [S.beam(curve(keel, 30), 'keel', heavy, 0.18, 0.22)], swatch=timber_)
    fans_low, fans_far = [], []
    for k, (spread, far_) in enumerate(((-0.34, 0.0), (-0.15, 0.18), (0.15, 0.18), (0.34, 0.0))):
        pts = [(0.3 * spread, 17.55, 4.15), (0.75 * spread, 17.25 - far_, 4.95 + far_), (spread, 16.45 - far_, 5.35 + far_), (spread * 1.25, 15.55, 5.15 + far_), (spread * 1.35, 15.0, 4.75 + far_)]
        pieces.append(Piece(f'aphlaston {k}', S.beam(curve(pts, 6), 'aphlaston low', None, 0.13, 0.24, (0, 1, 0.3), taper=0.5, tall=False), [S.beam(curve(pts, 24), 'aphlaston', heavy, 0.12, 0.22, (0, 1, 0.3), taper=0.5)], swatch=timber_, far=0.5 if k in (0, 3) else None))
    tall, low = ram(-18.45, 0.14)
    add('ram', low, tall, 'bronze', far=0.45, larger=1.3, sharp=35, reach=0.12)
    e = lines.s_of(-13.55)
    at, normal = lines.at(e, 0.86), lines.normal(e, 0.86)
    eyes_ = eye(at, normal)
    disc = S.craft.from_bmesh(_disc(at + normal * 0.05, normal, 0.34, 10), 'eye low')
    add('eye', disc, eyes_, 'stone', mirror=True, far=[S.craft.from_bmesh(_disc(at + normal * 0.06, normal, 0.44, 6), 'eye far')], larger=2.2, reach=0.08)

    # --- The outrigger, on which the upper oars work, and its panel in the nation's colour
    def out(y): return between([(-11.6, 1.98), (-9.5, 2.42), (-5, 2.66), (4, 2.72), (9, 2.58), (12.6, 2.16)], y)
    def up(y): return between([(-11.6, 0.10), (-6, 0.0), (6, 0.0), (12.6, 0.24)], y)
    ys = [12.6 - 24.2 * i / 40 for i in range(41)]
    for name, h, size in (('lower rail', 1.20, (0.13, 0.13)), ('thole rail', 1.66, (0.16, 0.10))):
        p = [(out(y), y, h + up(y)) for y in ys]
        add(name, S.beam(p[::4], name + ' low', None, *size, tall=False), [S.beam(p, name, pale, *size)], swatch=light, mirror=True, far=[S.beam(p[::8], name + ' far', None, size[0] * 1.2, size[1] * 1.3, tall=False)])
    def panel(n, name, material=None, off=0.0):
        b = bmesh.new()
        layer = b.loops.layers.uv.new('atlas')
        rows = [[b.verts.new((out(y) + off, y, h + up(y))) for h in (1.26, 1.61)] for y in [12.6 - 24.2 * i / n for i in range(n + 1)]]
        for r, q in zip(rows, rows[1:]):
            f = b.faces.new((r[0], q[0], q[1], r[1]))
            for l in f.loops: l[layer].uv = (l.vert.co.y, l.vert.co.z)
        b.normal_update()
        for f in b.faces:
            if f.normal.x < 0: f.normal_flip()
        return craft.from_bmesh(b, name, material)
    add('panel', panel(12, 'panel low'), None, 'paint', team=0.5, swatch=paint, mirror=True, far=[panel(5, 'panel far')], both=True)
    # Its floor, over brackets that stand on the wale
    def shelf(n):
        b = bmesh.new()
        layer = b.loops.layers.uv.new('atlas')
        rows = []
        for y in [12.4 - 23.8 * i / n for i in range(n + 1)]:
            rows.append([b.verts.new((x, y, h + up(y))) for x, h in ((lines.half(y, 1.22), 1.14), (out(y), 1.18))])
        for r, q in zip(rows, rows[1:]):
            for l in b.faces.new((r[0], r[1], q[1], q[0])).loops: l[layer].uv = (l.vert.co.y, l.vert.co.x)
        b.normal_update()
        for f in b.faces:
            if f.normal.z > 0: f.normal_flip()
        return craft.from_bmesh(b, 'floor of the outrigger')
    add('shelf', shelf(10), None, swatch=light, mirror=True, both=True)
    bracket = S.beam([(0, 0, 0), (0.62, 0, 0.42)], 'bracket low', None, 0.09, 0.12, tall=False)
    brackets = []
    for i in range(-13, 15, 2):
        y = i * 0.888
        half = lines.half(y, 0.78)
        reach = out(y) - half
        brackets.append(Matrix.Translation((half, y, 0.78 + up(y))) @ Matrix.Diagonal((reach / 0.62, 1, 1, 1)))
    add('brackets', bracket, None, swatch=light, places=brackets, mirror=True)
    # Ears: beams across the bow that take the blow when ships graze each other
    add('epotides', S.box((0, -11.75, 1.50), (4.9, 0.36, 0.34), 'epotis low', tall=False), [S.box((0, -11.75, 1.50), (4.9, 0.36, 0.34), 'epotis', heavy, ease=0.04)], swatch=timber_, far=1.0)

    # --- Oars: thranites over the outrigger, zygites and thalamites through the hull
    tall_oar, low_oar, simple = oar()
    far_oar = simple('oar far', 3, 2.6)
    rows = (('thranite', 31, -13.6, lambda y: out(y) + 0.02, 1.62, 0.34), ('zygite', 27, -11.6, lambda y: lines.half(y, 0.98) + 0.02, 0.98, 0.25), ('thalamite', 27, -11.9, lambda y: lines.half(y, 0.46) + 0.02, 0.46, 0.15))
    places, far_places, leathers, seats = [], [], [], []
    for r, (name, count, first, x, z, down) in enumerate(rows):
        for i in range(count):
            y = (i - (count - 1) / 2) * 0.888 * (0.80 if name == 'thranite' else 0.88) - 0.2 + r * 0.26
            lift = up(y) * (1 if r == 0 else 0.6)
            at, on, (hx, hz), tip = oarlock(x(y), z + lift, 0, down, side=1)
            for side in (1, -1):
                at, on, _, _ = oarlock(x(y), z + lift, 0, down, side=side)
                places.append((Matrix.Translation((0, y, 0)) @ at, on))
                if r == 0 and i % 2 == 0: far_places.append(places[-1])
                if r > 0:
                    s_ = clamp(lines.s_of(y))
                    n = lines.normal(s_, lines.v_of(s_, z + lift), side)
                    leathers.append(Matrix.Translation((side * (x(y) - 0.02), y, z + lift)) @ Vector((n.x, n.y * 0.3, n.z - 0.35)).to_track_quat('Z', 'Y').to_matrix().to_4x4())
                elif i % 1 == 0: seats.append((Matrix.Translation((side * (hx + 0.02), y + 0.66, hz - 0.84)) @ Matrix.Rotation(math.pi, 4, 'Z'), leaning('rowers', hz - 0.35, hz + 0.45)))
    add('oars', low_oar, [tall_oar], places=places, larger=1.2, reach=0.05, sharp=0)
    pieces.append(Piece('oars from afar', far_oar, None, places=far_places, swatch=light, far=1.0, near=False, shade=(0.66, 0.53, 0.36), sharp=0))
    sleeve = craft.lathe([(0.115, -0.03), (0.105, 0.08), (0.060, 0.22), (0.05, 0.24)], 'askoma', M.hide('leather of oars', (0.13, 0.075, 0.04)), steps=20)
    short = craft.lathe([(0.13, -0.03), (0.055, 0.24)], 'askoma low', None, steps=5)
    add('askomata', short, [sleeve], 'leather', places=leathers, larger=0.8, reach=0.05)

    # --- Rowers of the upper row
    for k in range(3):
        tall, low = crew.figure('oarsman', 'rowing', build=('lean', 'soldier', 'broad')[k], seed=k + 1, triangles=230, dress=dict(bare=k != 1, color=(crew.CREAM, crew.OCHRE, crew.RUST)[k]), how=dict(pull=0.30), hair=((0.05, 0.035, 0.025), (0.09, 0.05, 0.03), (0.03, 0.025, 0.02))[k])
        low = above(low, 0.40)
        mine = [s for i, s in enumerate(seats) if (i * 7 // 3) % 3 == k]
        add(f'rowers {k}', low, [tall], 'skin', places=mine, larger=0.9, far=0.14, every=2)

    # --- The long deck over them, open along the middle for the mast, and what it stands on
    def half(y): return between([(-14.6, 0.42), (-13.2, 0.95), (-11.4, 1.62), (-9, 1.72), (8, 1.72), (12, 1.50), (14.6, 1.10), (16.6, 0.62)], y)
    def height(x, y): return 2.52 + between([(-15, 0.30), (-10, 0.05), (-5, 0.0), (6, 0.0), (11, 0.16), (17, 0.95)], y) - 0.02 * x * x
    slot = (-0.30, 0.30, -8.4, 9.2)
    add('deck', S.sheet(half, height, 'deck low', (16.4, -14.4), 22, 6, seams=(1.0,)), [S.floor(half, height, 'deck', decking, (16.4, -14.4), 0.24, 6.5, holes=[slot]), S.box((0, 0.4, 2.30), (0.7, 17.8, 0.05), 'below', M.plain('the hold', (0.035, 0.028, 0.022), 0.9))], far=[S.sheet(half, height, 'deck far', (16.4, -14.4), 8, 2)], larger=1.0)
    add('deck below', S.sheet(half, lambda x, y: height(x, y) - 0.07, 'deck below low', (16.4, -14.4), 10, 2, flip=True), None, swatch=timber_)
    edge = [(half(y), y, height(half(y), y) - 0.02) for y in [16.4 - 30.8 * i / 40 for i in range(41)]]
    add('edge of the deck', S.beam(edge[::3], 'edge low', None, 0.10, 0.16, tall=False), [S.beam(edge, 'edge', pale, 0.10, 0.16)], swatch=light, mirror=True)
    post = S.beam([(0.16, 0, 0), (0.13, 0, 0.42), (0.0, 0, 0.95)], 'stanchion low', None, 0.09, 0.09, (0, 1, 0), tall=False)
    posts = [Matrix.Translation((half(y) - 0.10, y, height(half(y), y) - 0.97)) for y in [(-12 + i) * 0.888 for i in range(0, 25, 2)]]
    add('stanchions', post, None, swatch=light, places=posts, mirror=True)
    # The dark of the hold
    add('hold', S.sheet(lambda y: lines.half(y, 1.30) + 0.02, lambda x, y: 1.28 + up(y), 'hold low', (12.6, -11.5), 8, 2), None, swatch=dark, far=[S.sheet(lambda y: out(y) - 0.1, lambda x, y: 1.55, 'hold far', (12.2, -11.0), 3, 1)], shade=(0.16, 0.12, 0.09))

    # --- Steering oars, one on each side, and their tillers
    def helm_(side):
        top, end = Vector((1.55 * side, 12.3, 3.45)), Vector((2.35 * side, 14.3, -0.75))
        way = (end - top)
        neck = top + way * 0.60
        s1 = S.spar(top, neck, (0.06, 0.07, 0.07), 'loom of the helm', pale, 12, 2)
        b1 = S.beam([neck, top + way * 0.72, end], 'blade of the helm', pale, 0.42, 0.07, (1, 0, 0), ease=0.03)
        t1 = S.spar(top + way * 0.10, (0.52 * side, 11.9, 3.42), (0.035, 0.03), 'tiller', pale, 10)
        s2 = S.spar(top, neck, (0.08, 0.08), 'loom low', None, 5)
        b2 = S.beam([neck, top + way * 0.72, end], 'blade low', None, 0.44, 0.08, (1, 0, 0), tall=False)
        t2 = S.spar(top + way * 0.10, (0.52 * side, 11.9, 3.42), (0.045, 0.04), 'tiller low', None, 4)
        return [s1, b1, t1], craft.join([s2, b2, t2], 'helm low')
    for side, bone in ((1, 'steerL'), (-1, 'steer')):
        tall, low = helm_(side)
        add('helm ' + bone, low, tall, on=bone, swatch=light, far=0.6)
    add('beam of the helms', S.box((0, 12.9, 2.02), (4.3, 0.24, 0.22), 'beam low', tall=False), None, swatch=timber_)

    # --- Masts, yards, sails, ropes
    foot, top = Vector((0, -1.6, -0.9)), Vector((0, -1.6, 10.6))
    add('mast', S.spar((0, -1.6, 2.4), top, (0.155, 0.14, 0.10), 'mast low', None, 8), None, swatch=light, far=[S.spar((0, -1.6, 2.4), top, (0.19, 0.14), 'mast far', None, 4)])
    add('foremast', S.spar((0, -9.6, 2.4), (0, -11.4, 7.9), (0.11, 0.07), 'foremast low', None, 6), None, swatch=light, far=[S.spar((0, -9.6, 2.4), (0, -11.4, 7.9), (0.15, 0.11), 'foremast far', None, 4)])
    cloth = S.canvas('canvas of triremes', (0.93, 0.88, 0.74), 0.95, 0.20)
    bones = {'hull': (None, (0, 0, 0))}
    def set_sail(name, bone, at, wide, deep, z, low, lean=0.0, full=0.12):
        y = at
        sail = S.Sail(name, ((wide / 2, y, z), (-wide / 2, y, z), (-wide / 2 * 0.94, y - lean - 0.35, z - deep), (wide / 2 * 0.94, y - lean - 0.35, z - deep)), (0, -1, 0.12), full, low=low, material=cloth)
        bones[bone] = ('hull', (0, y, z - deep / 2))
        def on(p):
            t = round(sail.give(p) * 15) / 15
            return {bone: t, 'hull': 1 - t}
        n = low[0]
        def painted(f):
            # A middle cloth in the nation's first colour between two stripes in its second
            x = abs(f.center.x) / (wide / 2)
            return 0.5 if x < 0.40 else 0.0 if x < 0.60 else 1.0
        far_ = sail._mesh((5, 3), name + ' far')
        add(name, sail.low, [sail.cut], 'canvas', on=on, team=painted, far=[far_], larger=0.9, both=True, sharp=0, reach=0.25)
        yard = [(x * wide / 2 * 1.08, y + 0.02, z + 0.10 + 0.20 * (1 - x * x)) for x in [-1 + 2 * i / 8 for i in range(9)]]
        r = 0.085 if wide > 7 else 0.06
        for a, b in ((0, 4), (8, 4)): pass
        add(name + "'s yard", craft.join([S.spar(yard[0], yard[4], (r * 0.55, r * 1.2), 'yard low', None, 5), S.spar(yard[4], yard[8], (r * 1.2, r * 0.55), 'yard low', None, 5)], 'yard low'), None, swatch=light, far=[S.spar(yard[0], yard[8], (r * 1.3, r * 1.3), 'yard far', None, 3)])
        return sail, yard
    sail, yard = set_sail('mainsail', 'belly', -1.95, 9.8, 5.5, 9.3, (10, 7))
    fore, yard2 = set_sail('foresail', 'belly2', -11.75, 4.6, 3.0, 7.4, (6, 4), 0.2)
    ropes, thin = [], []
    def lead(a, b, r=0.030, sag=0.02, n=5): ropes.append(S.line(S.sagging(a, b, sag, n), r * 1.9, 'rope'))  # as thick as a pixel where one is as close as one can be
    lead((0, -1.6, 10.4), (0, -14.3, 3.1), 0.036, 0.01)
    for x in (1, -1):
        lead((0, -1.6, 10.3), (x * 1.3, 4.6, 2.6), 0.032, 0.01)
        lead((0, -1.6, 10.3), (x * 1.55, 1.6, 2.6), 0.032, 0.01)
        lead(yard[0 if x < 0 else 8], (x * 1.3, 8.2, 2.7), 0.022, 0.05)
        lead(sail.place(1 if x < 0 else 0, 1), (x * 1.6, 5.2, 2.65), 0.024, 0.05)
        lead((0, -11.3, 7.7), (x * 1.2, -7.2, 2.6), 0.024, 0.01)
        lead(yard2[0 if x < 0 else 8], (x * 1.5, -5.6, 2.6), 0.020, 0.05)
        lead(fore.place(1 if x < 0 else 0, 1), (x * 1.5, -8.2, 2.6), 0.020, 0.04)
        for k in (2, 5): lead((0, -1.6, 10.35), yard[4 + x * k if 0 <= 4 + x * k <= 8 else 4 + x * 3], 0.020, 0.0, 1)
    lead((0, -11.35, 7.8), (0, -15.3, 2.8), 0.026, 0.01)
    add('rigging', craft.join(ropes, 'rigging low'), None, 'rope', swatch=hemp, sharp=0)

    # --- On deck
    marines = [(-12.6, 0.0, 10), (-9.4, 1.15, 40), (-9.1, -1.15, -38), (-5.2, 1.25, 62), (-4.6, -1.25, -70), (3.4, 1.25, 80), (4.0, -1.25, -84), (7.2, 1.2, 70), (7.9, -1.2, -66)]
    for k in range(2):
        tall, low = crew.figure('hoplite', 'on_guard', build=('soldier', 'broad')[k], seed=k + 11, triangles=300, dress=dict(linen=k == 0))
        mine = [(spun(y, x, height(x, y), turn), leaning('sway', height(x, y), height(x, y) + 1.9)) for i, (y, x, turn) in enumerate(marines) if i % 2 == k]
        add(f'marines {k}', low, [tall], 'linen', places=mine, larger=1.2, far=0.20, sharp=0)
    for kind, pose, y, x, turn, seed, how in (('officer', 'pointing', 13.9, -0.45, 12, 21, None), ('seaman', 'steering', 12.2, 0.0, 0, 22, None), ('seaman', 'pointing', -13.6, 0.1, -8, 23, None), ('seaman', 'hauling', 6.1, 0.7, 150, 24, None), ('seaman', 'sitting', 10.3, -0.9, -60, 25, None)):
        tall, low = crew.figure(kind, pose, seed=seed, build='lean', triangles=260, how=how)
        z = height(x, y)
        if pose == 'sitting': z -= 0.0
        add(f'{kind} {pose}', low, [tall], 'wool', places=[(spun(y, x, z, turn), leaning('sway', z, z + 1.9))], larger=1.1, far=0.26, sharp=0)
    # A bench for the trierarch, water jars, coils
    add('seat', S.box((0, 14.9, 3.45), (0.8, 0.5, 0.5), 'seat low', tall=False), None, swatch=timber_)

    bones.update(bladeR=('hull', (-5, 0, 0)), bladeL=('hull', (5, 0, 0)), loomR=('hull', (-1.8, 0, 1.9)), loomL=('hull', (1.8, 0, 1.9)), rowers=('hull', (0, 0, 2.2)),
                 steer=('hull', (-1.9, 13.0, 1.9)), steerL=('hull', (1.9, 13.0, 1.9)), sway=('hull', (0, 0, 3.6)))

    def give(k): return tuple(-sail.way * sail.most * (1 - k)), tuple(-fore.way * fore.most * (1 - k))
    def actions(rig):
        out_ = {}
        # Lying to: oars held level, just clear of the water, the sail half asleep
        a = Act(rig, 'idle', 4.8, True)
        still = {b + s: v for s in 'LR' for b, v in (('blade', (0, 0.1, 0.42)), ('loom', (0, -0.034, -0.143)))}
        for i in range(9):
            t = i / 8
            k = 0.45 + 0.18 * math.sin(2 * math.pi * t) + 0.10 * math.sin(4 * math.pi * t + 1)
            m, f = give(k)
            w = 0.05 * math.sin(2 * math.pi * t + 0.8)
            a.key(4.8 * t, hull=(0, 0, 0.04 * math.sin(2 * math.pi * t + 0.6), 0.55 * math.sin(2 * math.pi * t), 0, 1.5 * math.sin(2 * math.pi * t + 1.1)), belly=m, belly2=f, sway=(-0.05 * math.sin(2 * math.pi * t + 1.1), 0.02, 0),
                  steer=(0, 0, 0, 0, 3 * math.sin(2 * math.pi * t), 0), steerL=(0, 0, 0, 0, 3 * math.sin(2 * math.pi * t), 0),
                  **{b: (v[0], v[1], v[2] + w * (1 if b.startswith('blade') else -0.34)) for b, v in still.items()}, rowers=(0, 0.02 + 0.02 * math.sin(2 * math.pi * t), 0))
        out_['idle'] = a.done()
        # One stroke of all three rows together
        a = Act(rig, 'walk', 1.6, True)
        stroke(a, 1.6)
        for i in range(5):
            t = i / 4
            m, f = give(0.94 + 0.06 * math.sin(2 * math.pi * t))
            a.key(1.6 * t, hull=(0, 0, 0.03 * math.sin(2 * math.pi * t), 0.5 * math.sin(2 * math.pi * t - 0.5), 0, 0.5 * math.sin(2 * math.pi * t)), belly=m, belly2=f, sway=(0, 0.05 * math.sin(2 * math.pi * t), 0), steer=(0,) * 3, steerL=(0,) * 3)
        out_['walk'] = a.done()
        # Ramming: two hard strokes, the shock, backing water
        a = Act(rig, 'attack', 0.9)
        quick = [(t * 0.5, y, z) for t, y, z in STROKE]
        stroke(a, 0.55, sweep=1.5, rows=STROKE, begin=0.0)
        m, f = give(1.0)
        a.key(0, hull=(0, 0, 0), belly=give(0.8)[0], belly2=give(0.8)[1], sway=(0, 0, 0))
        a.key(0.22, hull=(0, -0.5, 0.05, 1.6, 0, 0), sway=(0, 0.16, 0), belly=m, belly2=f)
        a.key(0.50, hull=(0, -1.7, 0.02, -0.4, 0, 0), sway=(0, 0.06, 0))
        a.key(0.56, hull=(0, -1.35, 0.10, -2.4, 0.6, 1.5), sway=(0, -0.42, 0))
        a.key(0.72, hull=(0, -0.7, 0.03, 1.2, 0.2, -0.8), sway=(0, 0.10, 0))
        a.key(0.9, hull=(0, 0, 0), sway=(0, 0, 0), belly=give(0.8)[0], belly2=give(0.8)[1], **still, rowers=(0, 0.02, 0))
        out_['attack'] = a.done()
        # Struck: she is thrown over, oars of one side fly up
        a = Act(rig, 'hit', 0.5)
        a.key(0, **still, belly=give(0.5)[0], belly2=give(0.5)[1])
        a.key(0.10, hull=(0.25, 0, -0.06, 0.8, 1.2, 6.5), sway=(0.34, 0.05, 0), bladeR=(0, 0.6, 1.5), loomR=(0, -0.2, -0.5), belly=give(0.1)[0], belly2=give(0.1)[1])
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
    staff = S.spar((0.0, 15.6, 3.3), (0.0, 15.9, 7.4), (0.06, 0.045), 'stylis low', None, 4)
    add('stylis', staff, None, swatch=light, far=1.0)
    flags = [('hull', (0, 15.9, 7.35), (0, 2.1, 0), (0, 0, -1.34))]
    return Ship('Trireme', pieces, bones, actions, 2.95, flags, picture=640, hull_of=36.9)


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
