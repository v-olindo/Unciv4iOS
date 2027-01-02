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
from fittings import between, clamp, above, leaning, spun, patch
from shipyard import Act, Piece, Ship, Swatch

PINE, OAK, FIR, PITCH = (0.46, 0.235, 0.085), (0.24, 0.115, 0.05), (0.62, 0.45, 0.26), (0.040, 0.033, 0.030)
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
        """Rings: handle, neck, shoulder of the blade, its end. They are where the weights of two bones are exact, see oarlock()"""
        b = bmesh.new()
        layer = b.loops.layers.uv.new('atlas')
        rings = []
        along = [(0.0, 0.045 * (k if sides == 4 else 1.1), 0.045 * (k if sides == 4 else 1.1)), (long * 0.8, 0.048 * k, 0.045 * k), (long * 13 / 15, wide * 0.5 * (1 + (k - 1) * 0.4), 0.026 * k), (long, wide * 0.5 * (1 + (k - 1) * 0.4), 0.016 * k)]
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


def eye(at, normal, size=0.42, ground=(0.40, 0.20, 0.075)):
    """A painted almond that runs out into a point upwards and astern, as on vases and on Olympias: black rim, white, iris and pupil"""
    n = Vector(normal).normalized()
    x = Vector((0, 1, 0))  # astern
    x = (x - n * x.dot(n)).normalized()
    y = n.cross(x)
    if y.z < 0: y = -y
    def almond(k):
        out = []
        for i in range(32):
            a = 2 * math.pi * i / 32
            c, s_ = math.cos(a), math.sin(a)
            long = 1.55 if c > 0 else 1.0
            lift = 0.42 * max(0, c) ** 2
            out.append((c * long * k, (s_ * 0.62 * (1 - 0.72 * max(0, c) ** 1.5) + lift) * k))
        return out
    def ring(k): return [(k * math.cos(2 * math.pi * i / 28) - 0.10, k * math.sin(2 * math.pi * i / 28) + 0.02) for i in range(28)]
    # The planks around it, for the corners of what it is baked onto
    out = [_disc(Vector(at) + n * 0.012 + Vector((0, 0.1, 0.05)), n, size * 2.0, 24)]
    out[0] = craft.from_bmesh(out[0], 'ground of eyes', M.plain('ground of eyes ' + str(ground[0]), ground, 0.7, bumps=14, deep=0.003))
    for shape, lift, color, name in ((almond(1.14), 0.03, (0.015, 0.014, 0.013), 'rim of eyes'), (almond(1.0), 0.045, (0.84, 0.81, 0.73), 'white of ships\' eyes'), (ring(0.50), 0.055, (0.05, 0.16, 0.34), 'iris of ships\' eyes'), (ring(0.27), 0.065, (0.01, 0.01, 0.01), 'pupil of ships\' eyes')):
        b = bmesh.new()
        b.faces.new([b.verts.new(Vector(at) + n * lift + (x * p + y * q) * size) for p, q in shape])
        b.normal_update()
        for f in b.faces:
            if f.normal.dot(n) < 0: f.normal_flip()
        out.append(craft.from_bmesh(b, name, M.plain(name, color, 0.4, bumps=14, deep=0.002)))
        craft.modify(out[-1], 'SOLIDIFY', thickness=0.02, offset=-1)
        craft.settle(out[-1])
    return out


def ram(y, z, back=1.15, long=2.5, wide=0.66):
    """Cast bronze after the one found at Athlit: a sleeve over the ends of wale and keel, three fins across, one upright, a raised edge where it is nailed on. Tip at [y]."""
    metal = M.metal('bronze of rams', (0.66, 0.47, 0.17), 0.30, dents=0.006, corroded=0.3)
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
    pale = S.timber('fir', (0.52, 0.31, 0.14), 'Y', change=0.22, weathered=0.25)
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
    for name, up, wide, deep, y0, y1 in (('main wale', 0.34, 0.11, 0.20, 16.2, -15.6), ('upper wale', 0.98, 0.09, 0.15, 16.9, -12.9)):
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
    # After Olympias: the stem rises like a blade, straight up and a little back at its end
    stem = [(0, -16.35, 0.30), (0, -16.0, 0.85), (0, -15.62, 1.55), (0, -15.42, 2.35), (0, -15.42, 3.20), (0, -15.58, 4.05), (0, -15.66, 4.80), (0, -15.52, 5.45)]
    def curve(points, n): return craft_curve(points, n)
    add('sternpost', S.beam(curve(stern, 12), 'sternpost low', None, 0.22, 0.30, (0, 1, 0.01), taper=0.35, tall=False), [S.beam(curve(stern, 40), 'sternpost', heavy, 0.20, 0.28, (0, 1, 0.01), taper=0.35)], swatch=timber_, far=1.0)
    add('stempost', S.beam(curve(stem, 7), 'stempost low', None, 0.20, 0.46, (0, 1, 0.01), taper=0.75, tall=False), [S.beam(curve(stem, 30), 'stempost', heavy, 0.20, 0.44, (0, 1, 0.01), taper=0.75)], swatch=timber_, far=1.0)
    keel = [(0, 13.0, -0.95), (0, 7.5, -1.16), (0, 0, -1.26), (0, -6, -1.24), (0, -11, -1.14), (0, -15.6, -0.72)]
    add('keel', S.beam(keel, 'keel low', None, 0.18, 0.22, tall=False), [S.beam(curve(keel, 30), 'keel', heavy, 0.18, 0.22)], swatch=timber_)
    fans_low, fans_far = [], []
    for k, (spread, far_) in enumerate(((-0.34, 0.0), (-0.15, 0.18), (0.15, 0.18), (0.34, 0.0))):
        pts = [(0.3 * spread, 17.55, 4.15), (0.75 * spread, 17.25 - far_, 4.95 + far_), (spread, 16.45 - far_, 5.35 + far_), (spread * 1.25, 15.55, 5.15 + far_), (spread * 1.35, 15.0, 4.75 + far_)]
        pieces.append(Piece(f'aphlaston {k}', S.beam(curve(pts, 6), 'aphlaston low', None, 0.13, 0.24, (0, 1, 0.3), taper=0.5, tall=False), [S.beam(curve(pts, 24), 'aphlaston', heavy, 0.12, 0.22, (0, 1, 0.3), taper=0.5)], swatch=timber_, far=0.5 if k in (0, 3) else None))
    tall, low = ram(-18.45, 0.14)
    add('ram', low, tall, 'bronze', far=0.45, larger=1.3, sharp=35, reach=0.12)
    e = lines.s_of(-14.75)
    at, normal = lines.at(e, lines.v_of(e, 1.12)), lines.normal(e, lines.v_of(e, 1.12))
    eyes_ = eye(at, normal)
    disc = S.craft.from_bmesh(_disc(at + normal * 0.06 + Vector((0, 0.12, 0.06)), normal, 0.56, 10), 'eye low')
    add('eye', disc, eyes_, 'stone', mirror=True, far=[S.craft.from_bmesh(_disc(at + normal * 0.07 + Vector((0, 0.1, 0.05)), normal, 0.52, 6), 'eye far')], larger=2.2, reach=0.08)

    # --- The outrigger, on which the upper oars work, and its panel in the nation's colour
    AFT, FORE, APART = 13.2, -12.7, 0.80  # the outrigger, and from oar to oar. Olympias has 0.888, and 27 m of it
    def out(y): return between([(FORE, 1.90), (-10.5, 2.36), (-5.5, 2.66), (4, 2.72), (9.5, 2.58), (AFT, 2.12)], y)
    def up(y): return between([(FORE, 0.88), (-10, 0.24), (-6, 0.0), (6, 0.0), (10, 0.24), (AFT, 0.84)], y)
    ys = [AFT + (FORE - AFT) * i / 40 for i in range(41)]
    for name, h, size in (('lower rail', 1.20, (0.13, 0.13)), ('thole rail', 1.66, (0.16, 0.10))):
        p = [(out(y), y, h + up(y)) for y in ys]
        add(name, S.beam(p[::4], name + ' low', None, *size, tall=False), [S.beam(p, name, pale, *size)], swatch=light, mirror=True, far=[S.beam(p[::5], name + ' far', None, size[0] * 1.2, size[1] * 1.3, tall=False)])
    def panel(n, name, material=None, off=0.0):
        b = bmesh.new()
        layer = b.loops.layers.uv.new('atlas')
        rows = [[b.verts.new((out(y) + off, y, h + up(y))) for h in (1.26, 1.61)] for y in [AFT + (FORE - AFT) * i / n for i in range(n + 1)]]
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
        for y in [AFT - 0.2 + (FORE - AFT + 0.4) * i / n for i in range(n + 1)]:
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
        y = i * APART * 1.04
        half = lines.half(y, 0.78)
        reach = out(y) - half
        brackets.append(Matrix.Translation((half, y, 0.78 + up(y))) @ Matrix.Diagonal((reach / 0.62, 1, 1, 1)))
    add('brackets', bracket, None, swatch=light, places=brackets, mirror=True)
    # Screens of planks from the stem back to the outrigger, at whose head is a closed box with a slanting front that takes the blow when ships graze each other
    def screen(n, name, k=0.0):
        rows = []
        for i in range(n + 1):
            y = -15.3 + 2.8 * i / n
            s_ = clamp(lines.s_of(y), 0, 1)
            p = lines.at(s_, 1.0)
            rows.append([(max(0.10, p.x) + 0.02 + k, y, p.z + 0.02), (max(0.10, p.x) + 0.10 + k, y, between([(-15.3, 3.62), (-14.0, 3.42), (-12.5, 3.18)], y))])
        return patch(rows, name, towards=(1, 0, 0))
    add('bow screen', screen(6, 'screen low'), None, swatch=light, mirror=True, both=True, far=[screen(2, 'screen far')])
    top = [(r[1]) for r in [[None, (max(0.10, lines.at(clamp(lines.s_of(y), 0, 1), 1).x) + 0.10, y, between([(-15.3, 3.62), (-14.0, 3.42), (-12.5, 3.18)], y) + 0.03)] for y in (-15.3, -14.4, -13.4, -12.5)]]
    add('cap of the screen', S.beam(top, 'cap low', None, 0.16, 0.09, tall=False), None, swatch=timber_, mirror=True)
    def ear(name, ease=None):
        x0, x1, y0, y1, z0, z1 = 1.10, 2.20, -13.65, -12.4, 1.08, 2.30
        b = bmesh.new()
        layer = b.loops.layers.uv.new('atlas')
        v = [b.verts.new(p) for p in ((x0, y0, z0), (x1, y1 - 0.45, z0), (x1 + 0.06, y1, z0), (x0, y1, z0), (x0, y0 + 0.05, z1), (x1, y1 - 0.45, z1 - 0.28), (x1 + 0.06, y1, z1 - 0.34), (x0, y1, z1))]
        for q in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): b.faces.new([v[i] for i in q])
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        for f in b.faces:
            for l in f.loops: l[layer].uv = (l.vert.co.y + l.vert.co.x, l.vert.co.z)
        return craft.from_bmesh(b, name)
    add('epotis', ear('epotis low'), None, swatch=light, mirror=True, far=1.0)
    for z_ in (1.10, 2.02): add('frame of the epotis', S.beam([(1.05, -13.72, z_), (2.24, -12.88, z_), (2.30, -12.35, z_)], 'frame', None, 0.10, 0.10, tall=False), None, swatch=timber_, mirror=True)
    # The anchor hangs from it
    iron = Swatch('iron', M.metal('iron', (0.075, 0.075, 0.08), 0.6, patina=(0.10, 0.045, 0.02)), 'black iron', 2.0, 0.4)
    anchor = craft.join([S.beam([(0, 0, 0), (0, 0, -1.35)], 'shank', None, 0.09, 0.09, (0, 1, 0), tall=False), S.beam([Vector((0, 0.45 * math.sin(a), -0.95 - 0.42 * math.cos(a))) for a in (-1.2, 0, 1.2)], 'arms', None, 0.09, 0.09, (1, 0, 0), tall=False)], 'anchor')
    add('anchor', anchor, None, 'black iron', swatch=iron, places=[Matrix.Translation((1.92, -13.30, 2.15)) @ Matrix.Rotation(math.radians(50), 4, 'Z')], mirror=True)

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
    for k in range(3):
        tall, low = crew.figure('oarsman', 'rowing', build=('lean', 'soldier', 'broad')[k], seed=k + 1, triangles=230, dress=dict(bare=k != 1, color=(crew.CREAM, crew.OCHRE, crew.RUST)[k]), how=ROWING, hair=((0.05, 0.035, 0.025), (0.09, 0.05, 0.03), (0.03, 0.025, 0.02))[k])
        low = above(low, 0.40)
        mine = [s for i, s in enumerate(seats) if (i * 7 // 3) % 3 == k]
        add(f'rowers {k}', low, [tall], 'skin', places=mine, larger=0.9, far=0.155, every=2)
        pieces[-1].pose = ('rowing', ROWING, 1.0)  # for shipcheck.py

    # --- The long deck over them, open along the middle for the mast, and what it stands on
    def half(y): return between([(-14.6, 0.42), (-13.2, 0.80), (-12.0, 1.12), (-10.2, 1.62), (-7, 1.90), (8, 1.90), (12, 1.50), (14.6, 1.10), (16.6, 0.62)], y)
    def height(x, y): return 2.34 + between([(-15, 0.42), (-10, 0.14), (-5, 0.0), (6, 0.0), (11, 0.24), (17, 1.12)], y) - 0.02 * x * x
    slot = (-0.48, 0.48, -8.6, 9.6)
    add('deck', S.sheet(half, height, 'deck low', (16.4, -14.4), 22, 6, seams=(1.0,)), [S.floor(half, height, 'deck', decking, (16.4, -14.4), 0.24, 6.5, holes=[slot]), S.box((0, 0.5, 2.05), (1.1, 18.4, 0.05), 'below', M.plain('the hold', (0.035, 0.028, 0.022), 0.9))], far=[S.sheet(half, height, 'deck far', (16.4, -14.4), 8, 2)], larger=1.0)
    add('deck below', S.sheet(half, lambda x, y: height(x, y) - 0.07, 'deck below low', (16.4, -14.4), 10, 2, flip=True), None, swatch=timber_)
    edge = [(half(y), y, height(half(y), y) - 0.02) for y in [16.4 - 30.8 * i / 40 for i in range(41)]]
    add('edge of the deck', S.beam(edge[::3], 'edge low', None, 0.10, 0.16, tall=False), [S.beam(edge, 'edge', pale, 0.10, 0.16)], swatch=light, mirror=True)
    # Those of Olympias stand on the outrigger and carry a deck that hides her rowers. Here the deck ends before them, and its posts stand under its edge.
    post = S.beam([(0.0, 0, 0), (0.10, 0, 0.5), (0.0, 0, 1.0)], 'stanchion low', None, 0.10, 0.10, (0, 1, 0), tall=False)
    posts = [Matrix.Translation((half(y) - 0.32, y, 1.30 + up(y))) @ Matrix.Diagonal((1, 1, height(half(y), y) - 1.36 - up(y), 1)) for y in [0.80 + (-14 + 2 * i) * APART for i in range(15)]]
    add('stanchions', post, None, swatch=light, places=posts, mirror=True)
    # The dark of the hold
    add('hold', S.sheet(lambda y: lines.half(y, 1.30) + 0.02, lambda x, y: 1.28 + up(y), 'hold low', (13.0, -12.5), 8, 2), None, swatch=dark, far=[S.sheet(lambda y: out(y) - 0.1, lambda x, y: 1.55, 'hold far', (12.2, -11.0), 3, 1)], shade=(0.16, 0.12, 0.09))

    # --- Steering oars, one on each side, and their tillers
    def helm_(side):
        top, end = Vector((1.45 * side, 13.2, 3.50)), Vector((2.10 * side, 15.1, -0.75))
        way = (end - top)
        neck = top + way * 0.60
        s1 = S.spar(top, neck, (0.06, 0.07, 0.07), 'loom of the helm', pale, 12, 2)
        b1 = S.beam([neck, top + way * 0.72, end], 'blade of the helm', pale, 0.42, 0.07, (1, 0, 0), ease=0.03)
        t1 = S.spar(top + way * 0.10, (0.34 * side, 12.74, height(0, 13.1) + 1.0), (0.035, 0.03), 'tiller', pale, 10)
        s2 = S.spar(top, neck, (0.08, 0.08), 'loom low', None, 5)
        b2 = S.beam([neck, top + way * 0.72, end], 'blade low', None, 0.44, 0.08, (1, 0, 0), tall=False)
        t2 = S.spar(top + way * 0.10, (0.34 * side, 12.74, height(0, 13.1) + 1.0), (0.045, 0.04), 'tiller low', None, 4)
        return [s1, b1, t1], craft.join([s2, b2, t2], 'helm low')
    for side, bone in ((1, 'steerL'), (-1, 'steer')):
        tall, low = helm_(side)
        add('helm ' + bone, low, tall, on=bone, swatch=light, far=0.6)
    add('beam of the helms', S.box((0, 13.85, 2.28), (3.9, 0.24, 0.22), 'beam low', tall=False), None, swatch=timber_)

    # --- Masts, yards, sails, ropes
    foot, top = Vector((0, -1.6, -0.9)), Vector((0, -1.6, 12.2))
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
            across = 5 if len(f.id_data.polygons) == 15 else n
            x = abs((f.index % across + 0.5) / across * 2 - 1)
            return 0.5 if x < 0.40 else 0.0 if x < 0.60 else 1.0
        far_ = sail._mesh((5, 3), name + ' far')
        add(name, sail.low, [sail.cut], 'canvas', on=on, team=painted, far=[far_], larger=0.9, both=True, sharp=0, reach=0.15 + 0.06 * wide)
        yard = [(x * wide / 2 * 1.08, y + 0.02, z + 0.10 + 0.20 * (1 - x * x)) for x in [-1 + 2 * i / 8 for i in range(9)]]
        r = 0.085 if wide > 7 else 0.06
        for a, b in ((0, 4), (8, 4)): pass
        add(name + "'s yard", craft.join([S.spar(yard[0], yard[4], (r * 0.55, r * 1.2), 'yard low', None, 5), S.spar(yard[4], yard[8], (r * 1.2, r * 0.55), 'yard low', None, 5)], 'yard low'), None, swatch=light, far=[S.spar(yard[0], yard[8], (r * 1.3, r * 1.3), 'yard far', None, 3)])
        return sail, yard
    sail, yard = set_sail('mainsail', 'belly', -1.95, 12.0, 7.3, 11.0, (10, 8))
    fore, yard2 = set_sail('foresail', 'belly2', -11.75, 6.3, 3.7, 7.5, (6, 5), 0.2)
    ropes, thin = [], []
    def lead(a, b, r=0.030, sag=0.02, n=5): ropes.append(S.line(S.sagging(a, b, sag, n), r * 1.9, 'rope'))  # as thick as a pixel where one is as close as one can be
    lead((0, -1.6, 12.0), (0, -15.25, 4.0), 0.036, 0.01)
    for x in (1, -1):
        lead((0, -1.6, 11.9), (x * 1.3, 4.6, 2.6), 0.032, 0.01)
        lead((0, -1.6, 11.9), (x * 1.55, 1.6, 2.6), 0.032, 0.01)
        lead(yard[0 if x < 0 else 8], (x * 1.3, 8.2, 2.7), 0.022, 0.05)
        lead(sail.place(1 if x < 0 else 0, 1), (x * 0.55, 5.2, 2.60), 0.024, 0.0)
        lead((0, -11.3, 7.7), (x * 1.2, -7.2, 2.6), 0.024, 0.01)
        lead(yard2[0 if x < 0 else 8], (x * 1.5, -5.6, 2.6), 0.020, 0.05)
        lead(fore.place(1 if x < 0 else 0, 1), (x * 0.45, -8.9, 2.65), 0.020, 0.0)
        for k in (2, 5): lead((0, -1.6, 11.95), yard[4 + x * k if 0 <= 4 + x * k <= 8 else 4 + x * 3], 0.020, 0.0, 1)
    lead((0, -11.35, 7.8), (0, -15.35, 4.4), 0.026, 0.01)
    add('rigging', craft.join(ropes, 'rigging low'), None, 'rope', swatch=hemp, sharp=0)

    # --- On deck
    marines = [(-6.2, 0.55, 60), (-6.9, -0.5, -30), (11.1, 0.7, 60), (0.1, 1.15, 80), (-0.3, -1.15, -84), (6.6, 1.0, 70), (6.9, -1.0, -70), (9.4, 0.8, 60), (9.0, -0.8, -60)]
    for k in range(2):
        tall, low = crew.figure('hoplite', 'on_guard', build=('soldier', 'broad')[k], seed=k + 11, triangles=300, dress=dict(linen=k == 0))
        mine = [(spun(y, x, height(x, y), turn), leaning('sway', height(x, y), height(x, y) + 1.9)) for i, (y, x, turn) in enumerate(marines) if i % 2 == k]
        add(f'marines {k}', low, [tall], 'linen', places=mine, larger=1.2, far=0.15, sharp=0)
        pieces[-1].pose = ('on_guard', {}, 1.0)
    for kind, pose, y, x, turn, seed, how in (('officer', 'pointing', 14.5, -0.25, 12, 21, None), ('seaman', 'steering', 13.1, 0.0, 0, 22, dict(out=0.40, up=1.0)), ('seaman', 'pointing', -14.05, 0.40, -8, 23, None), ('seaman', 'sitting', 10.6, -0.9, -60, 25, None)):
        tall, low = crew.figure(kind, pose, seed=seed, build='lean', triangles=260, how=how)
        z = height(x, y)
        if pose == 'sitting': z -= 0.0
        add(f'{kind} {pose}', low, [tall], 'wool', places=[(at, crew.holding(at, pose, how, leaning('sway', z, z + 1.9), {'L': 'steerL', 'R': 'steer'}) if pose == 'steering' else leaning('sway', z, z + 1.9)) for at in [spun(y, x, z, turn)]], larger=1.1, far=0.26, sharp=0)
        pieces[-1].pose = (pose, how or {}, 1.0)
    # A bench for the trierarch, water jars, coils
    add('seat', S.box((0, 15.4, 3.52), (0.7, 0.5, 0.5), 'seat low', tall=False), None, swatch=timber_)

    bones.update(bladeR=('hull', (-5, 0, 0)), bladeL=('hull', (5, 0, 0)), loomR=('hull', (-1.8, 0, 1.9)), loomL=('hull', (1.8, 0, 1.9)),
                 steer=('hull', (-1.75, 13.85, 1.9)), steerL=('hull', (1.75, 13.85, 1.9)), sway=('hull', (0, 0, 3.6)))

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
        stroke(a, 1.6, sweep=0.62, high=0.44)
        for i in range(5):
            t = i / 4
            m, f = give(0.94 + 0.06 * math.sin(2 * math.pi * t))
            a.key(1.6 * t, hull=(0, 0, 0.03 * math.sin(2 * math.pi * t), 0.5 * math.sin(2 * math.pi * t - 0.5), 0, 0.5 * math.sin(2 * math.pi * t)), belly=m, belly2=f, sway=(0, 0.05 * math.sin(2 * math.pi * t), 0), steer=(0,) * 3, steerL=(0,) * 3)
        out_['walk'] = a.done()
        # Ramming: two hard strokes, the shock, backing water
        a = Act(rig, 'attack', 0.9)
        quick = [(t * 0.5, y, z) for t, y, z in STROKE]
        stroke(a, 0.55, sweep=0.62, high=0.44, rows=STROKE, begin=0.0)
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
    wood = S.timber('planks of galleys', (0.17, 0.10, 0.058), sea=(0.032, 0.027, 0.025), wet=(0.10, 0.50), change=0.42, weathered=0.15)
    b.add('hull', S.grid(lines, 'hull low', 30, 8, seams=(0.5,)), [S.planks(lines, 'hull', wood, strakes=11, long=5.0, thick=0.045, fine=60, gap=0.014)], mirror=True, far=[S.grid(lines, 'hull far', 12, 4)])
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
    b.add('eye', craft.from_bmesh(_disc(at + normal * 0.06 + Vector((0, 0.10, 0.05)), normal, 0.44, 10), 'eye low'), eye(at, normal, 0.33, (0.15, 0.088, 0.05)), 'stone', mirror=True,
          far=[craft.from_bmesh(_disc(at + normal * 0.07 + Vector((0, 0.1, 0.05)), normal, 0.42, 6), 'eye far')], larger=2.2, reach=0.08)
    # Round the bow a railing with hides, behind which boarders wait
    def bow_rail(h): return [lines.at(clamp(lines.s_of(y)), 1.0, 1, 0.0) + Vector((0.02, 0, h)) for y in (-7.4, -8.2, -9.0, -9.75)]
    for h in (0.30, 0.56): b.timber('railing of the bow', bow_rail(h), 0.07, 0.07, low=3, mirror=True)
    for p_, q_ in zip(bow_rail(0.0), bow_rail(0.60)): b.timber('post of the bow', [p_, q_], 0.08, 0.08, (0, 1, 0), low=1, mirror=True)
    hides = b.swatch('hides', (0.15, 0.085, 0.045), 'leather', 0.8)
    b.add('hides of the bow', patch([bow_rail(0.08), bow_rail(0.52)], 'hides', towards=(1, 0, 0)), None, 'leather', swatch=hides, mirror=True, both=True, far=1.0)
    b.timber('sternpost', [(0, 8.2, -0.45), (0, 9.8, 0.15), (0, 10.75, 1.20), (0, 11.15, 2.35), (0, 11.0, 3.35), (0, 10.35, 3.95), (0, 9.5, 3.95)], 0.18, 0.26, (0, 1, 0.01), low=9, far=4, taper=0.5)
    b.timber('fan', [(0, 10.95, 3.3), (0, 10.75, 4.15), (0, 10.05, 4.55), (0, 9.3, 4.45)], 0.12, 0.16, (0, 1, 0.01), low=5, taper=0.5)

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
    sail, ends = b.square('mainsail', 'belly', -0.4, 7.9, 6.8, 7.2, 5.0, patched, brace=8, ahead=0.28, r=0.085, low=(10, 6), far=(5, 2), full=0.14, team=rags, larger=0.95)
    top = (0, -0.4, 8.45)
    b.rope(top, (0, -10.3, 2.85), 0.05, 0.01, 2, far=False)
    b.rope(top, (0, 10.0, 3.6), 0.05, 0.01, 2)
    for s_ in (1, -1):
        b.rope(top, (1.7 * s_, 1.6, 1.15), 0.05, 0.0)
        b.rope(top, (1.7 * s_, 2.6, 1.15), 0.05, 0.0)
        e = ends[0] if s_ > 0 else ends[1]
        b.rope(e, (1.1 * s_, 7.6, 1.5), 0.04, 0.05)
        b.rope(top, e, 0.04, 0.0)
        b.rope(sail.place(0 if s_ > 0 else 1, 1), (1.6 * s_, 4.4, 1.1), 0.045, 0.05)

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
    return Ship('Galley', b.pieces, b.bones, actions, 2.35, flags, picture=640, hull_of=23.2)


def _flipped(thing):
    thing.data.flip_normals()
    return thing
