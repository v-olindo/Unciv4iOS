"""
Landship: the British Mark IV, male, of late 1917. No turret and no wheels to see: two riveted walls with the tracks running all around them, a narrow cab between the horns, and on each side a box with a naval six-pounder
behind a curved shield. Rails over the roof carry the beam that helps it out of the mud. Sheet: docs/ios-port/units/refs/Landship.md; outline measured in the side view of a Mark V, which has the same one.
"""
import math
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import craft
import finish as F
from hard import *
from tank import *

MODEL, SCALE, MAN = 'Landship', 0.222, 0.270
XI, XO = 0.76, 1.28          # the walls of a track frame, inner and outer
BORE, TRUNNION = 1.39, Vector((1.70, -0.34, 1.39))
# The outer face of the plates, from the lowest point backwards and round over the top: (y, z), and which run of the track it belongs to
OUTLINE = [(-1.39, 0.06, 0), (-0.9, 0.0, 0), (-0.2, 0.0, 0), (0.74, 0.05, 0), (2.03, 0.14, 0), (3.20, 0.25, 0), (3.62, 0.31, 1),
           *[(3.55 + 0.47 * math.cos(math.radians(a)), 0.72 + 0.47 * math.sin(math.radians(a)), 2) for a in range(-72, 62, 12)],
           (3.50, 1.17, 6), (3.10, 1.46, 6), (2.71, 1.74, 6), (2.32, 1.98, 6),
           (1.77, 2.18, 3), (1.17, 2.27, 3), (0.0, 2.35, 3), (-1.22, 2.38, 3), (-2.25, 2.37, 3), (-3.10, 2.31, 3), (-3.42, 2.24, 3),
           *[(-3.44 + 0.56 * math.cos(math.radians(a)), 1.69 + 0.56 * math.sin(math.radians(a)), 4) for a in range(96, 232, 12)],
           (-3.61, 1.23, 5), (-3.10, 0.94, 5), (-2.42, 0.55, 5), (-1.91, 0.27, 5)]


class Around(Gear):
    """A track that runs around the whole side, over rollers nobody sees"""
    def __init__(self, x, outline, front, rear, pitch, thick, wide, count):
        self.x, self.front, self.rear, self.road, self.thick, self.wide, self.sag = x, front, rear, [], thick, wide, 0
        self.path, way = [], 0.0
        for i, (y, z, run) in enumerate(outline + outline[:1]):
            (y0, z0, _), (y1, z1, _) = outline[(i - 1) % len(outline)], outline[(i + 1) % len(outline)]
            d = Vector((y1 - y0, z1 - z0)).normalized()
            p = (y - d.y * thick * 0.5, z + d.x * thick * 0.5)  # inwards
            if self.path: way += math.hypot(p[0] - self.path[-1][1][0], p[1] - self.path[-1][1][1])
            self.path.append((way, p, run))
        self.long, self.count = way, count or round(way / pitch)
        self.pitch = self.long / self.count

    def bones(self):
        out = {}
        for s, x in (('L', self.x), ('R', -self.x)):
            for k in range(7): out[f'run{s}{k}'] = ('hull', (x, self.rear[0], self.rear[1]) if k == 2 else (x, self.front[0], self.front[1]) if k == 4 else (x, 0, 0.3))
            out[f'axle{s}0'] = ('hull', (x, self.rear[0], self.rear[1]))
        return out

    def advance(self, stage, way):
        for s in 'LR':
            for k in range(7):
                if k in (2, 4): stage.turn(f'run{s}{k}', x=math.degrees(way / ((self.rear if k == 2 else self.front)[2] - self.thick / 2)))
                else:
                    mine = [p for _, p, run in self.path[:-1] if run == k]
                    a, b = (mine[0], mine[-1]) if len(mine) > 1 else (mine[0], next(q for (_, p, _), (_, q, _) in zip(self.path, self.path[1:]) if p == mine[0]))
                    d = Vector((0, b[0] - a[0], b[1] - a[1])).normalized()
                    stage.shift(f'run{s}{k}', y=d.y * way, z=d.z * way)
            stage.turn(f'axle{s}0', x=math.degrees(way / self.rear[2]))


GEAR = Around((XI + XO) / 2, OUTLINE, (-3.44, 1.69, 0.56), (3.55, 0.72, 0.47), 0.1905, 0.050, 0.52, 90)
HATCH = Vector((0.0, -2.12, 2.66))   # in the roof of the cab
BONES = {'hull': (None, (0, 0, 0.9)), 'turret': ('hull', tuple(HATCH)), 'lid': ('turret', tuple(HATCH + Vector((0, 0.27, 0.0)))),
         'gun': ('hull', (-TRUNNION.x, TRUNNION.y, BORE)), 'recoil': ('gun', (-TRUNNION.x, TRUNNION.y - 0.4, BORE)), 'gunL': ('hull', tuple(TRUNNION)), 'recoilL': ('gunL', (TRUNNION.x, TRUNNION.y - 0.4, BORE)),
         'beam': ('hull', (0, 0.9, 2.86)), **GEAR.bones()}


def plate_link(steel):
    """A pressed plate, slightly arched, its front edge rolled up into a lip; rivets in two rows. Outer side at -z, its way along y."""
    p, wide = GEAR.pitch, GEAR.wide
    def shape(points, fine):
        b = bmesh.new()
        rows = [[b.verts.new((x, y, z)) for y, z in points] for x in (-wide / 2, wide / 2)]
        n = len(points)
        for i in range(n): b.faces.new((rows[0][i], rows[1][i], rows[1][(i + 1) % n], rows[0][(i + 1) % n]))
        b.faces.new(rows[0]); b.faces.new(list(reversed(rows[1])))
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        return b
    lip = [(-0.50 * p, -0.010), (-0.44 * p, -0.034), (-0.30 * p, -0.040), (-0.20 * p, -0.030), (-0.10 * p, -0.016), (0.20 * p, -0.019), (0.53 * p, -0.012), (0.53 * p, -0.002), (0.20 * p, -0.008), (-0.10 * p, -0.005), (-0.24 * p, -0.016), (-0.40 * p, -0.018), (-0.50 * p, 0.002)]
    high = mesh(shape(lip, True), 'plate high', steel, sharp=50)
    bevelled(high, 0.003, 2, 40)
    tall = [high] + heads([(x * wide, y * p, -0.018) for x in (-0.42, -0.25, -0.08, 0.08, 0.25, 0.42) for y in (0.04, 0.34)], (0, 0, -1), 0.030, steel, 'dome')
    low = mesh(shape([(-0.50 * p, -0.006), (-0.34 * p, -0.040), (-0.10 * p, -0.018), (0.54 * p, -0.014), (0.54 * p, 0.004), (-0.50 * p, 0.004)], False), 'link', sharp=20)
    return Bit(low, tall, 'tracks', None)


def build(w):
    brown = F.paint('dull brown', (0.118, 0.080, 0.049), chips=0.6, dust=0.34, mud=1.0, height=1.5, streaks=0.6, cast=0.0014)
    steel, black, soot = F.track('track plates', (0.100, 0.086, 0.074)), F.flat('black', (0.006, 0.006, 0.006)), F.iron('burnt iron', (0.075, 0.040, 0.026), rust=0.9)
    gunmetal, oak, iron = F.iron('gun steel', (0.060, 0.050, 0.040), rust=0.12), F.timber('beam oak', (0.215, 0.140, 0.075), grey=0.35, mud=0.6, height=3.2), F.iron('chain iron', (0.055, 0.046, 0.040), rust=0.5)
    white, red, yellow = F.decal('white stripe', (0.54, 0.51, 0.44)), F.decal('red stripe', (0.235, 0.010, 0.016)), F.decal('yellow number', (0.42, 0.30, 0.10))
    tarp, hemp, tin = F.canvas('tarpaulin', (0.120, 0.108, 0.068)), F.rope('hemp', (0.36, 0.27, 0.16)), F.paint('petrol tin', (0.155, 0.115, 0.060), chips=0.6, mud=0.3, height=3.5)

    # --- The two frames: the outline of the track drawn in, with rivets along every seam
    inner = []
    n = len(OUTLINE)
    for i, (y, z, _) in enumerate(OUTLINE):
        (y0, z0, _), (y1, z1, _) = OUTLINE[i - 1], OUTLINE[(i + 1) % n]
        d = Vector((y1 - y0, z1 - z0)).normalized()
        inner.append((y - d.y * 0.085, z + d.x * 0.085))
    def frame_at(y):
        """(bottom, top) of the wall there"""
        hits = []
        for (y0, z0), (y1, z1) in zip(inner, inner[1:] + inner[:1]):
            if (y0 - y) * (y1 - y) < 0: hits.append(z0 + (z1 - z0) * (y - y0) / (y1 - y0))
        return min(hits), max(hits)
    few = [p for i, p in enumerate(inner) if not 7 < i < 17 or i % 3 == 0]
    wall = slab([(y, z) for y, z in inner], XO - XI, brown, 'armour', bevel=0.006, rough=0.0015, name='frame', low=few)
    lay = Matrix((Vector((0, 0, 1)), Vector((1, 0, 0)), Vector((0, 1, 0)))).transposed().to_4x4()  # of the slab: across -> up, thick -> to the left, along -> to the rear
    out = lay.inverted() @ T((-(XI + XO) / 2, 0, 0))
    def on_wall(things): wall[0].tall += put_all(things, out)
    def rivets(places, size=0.030): on_wall(heads([(XO, y, z) for y, z in places], (1, 0, 0), size, brown, 'dome'))
    edge, step = [], 0.095
    walk, next_ = 0.0, 0.0
    for (y0, z0), (y1, z1) in zip(inner, inner[1:] + inner[:1]):
        long = math.hypot(y1 - y0, z1 - z0)
        while next_ < walk + long:
            u = (next_ - walk) / long
            way = Vector((y1 - y0, z1 - z0)) / long
            edge.append((y0 + (y1 - y0) * u - way.y * 0.045, z0 + (z1 - z0) * u + way.x * 0.045))
            next_ += step
        walk += long
    rivets(edge)
    for y in (-2.9, -2.3, -1.6, 1.40, 2.3, 3.0):
        bottom, top = frame_at(y)
        rivets([(y + q, bottom + 0.10 + k * 0.095) for q in (-0.045, 0.045) for k in range(int((top - bottom - 0.16) / 0.095))])
        on_wall(put_all(beam(0.004, 0.006, top - bottom - 0.08, black, 'black', rough=0, bevel=0)[0].tall, T((XO + 0.0005, y, bottom + 0.04))))
    # Guards of the rollers along the lower edge, covers of sprocket and gears, the adjuster in the horn
    for k in range(15):
        y = -1.45 + 0.27 * k
        b = frame_at(y)[0]
        on_wall(put_all(beam(0.16, 0.012, 0.075, black, 'black', rough=0, bevel=0.004)[0].tall, T((XO + 0.001, y, b + 0.075)) @ R(90, 'Z')))
        on_wall(put_all(rod([(XO + 0.005, y - 0.09, b + 0.06), (XO + 0.03, y - 0.07, b + 0.15), (XO + 0.03, y + 0.07, b + 0.15), (XO + 0.005, y + 0.09, b + 0.06)], 0.012, brown, far=False)[0].tall, Matrix.Identity(4)))
    w.mirrored('hull', wall, T(((XI + XO) / 2, 0, 0)) @ lay)
    side = Matrix((Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0)))).transposed().to_4x4()  # of round things on the wall: their axis outwards
    for y, z, r, hub in ((3.55, 0.72, 0.14, 0.075), (2.75, 1.12, 0.13, 0.06), (1.62, 1.36, 0.16, 0.0)):
        cover = turned([(r, 0.0), (r, 0.022), (r * 0.72, 0.034), (r * 0.68, 0.050), (0.0, 0.052)] if not hub else [(r, 0.0), (r, 0.022), (r * 0.70, 0.034), (hub, 0.040), (hub, 0.075), (0.0, 0.078)], brown, steps=12, far=False, name='cover', tolerance=0.008)
        cover[0].tall += heads([(math.cos(a) * r * 0.84, math.sin(a) * r * 0.84, 0.026) for a in (2 * math.pi * k / 9 for k in range(9))], (0, 0, 1), 0.030, brown, 'hex')
        w.mirrored('hull', cover, T((XO, y, z)) @ side)
    adjuster = beam(0.22, 0.045, 0.60, brown, 'armour', name='track adjuster', bevel=0.012, rough=0.002, far=None)
    adjuster[0].tall += put_all(turned([(0.030, 0.06), (0.030, 0.40)], steel, far=False, bevel=0.002)[0].tall, T((0, 0.040, 0))) + put_all(turned([(0.085, 0.0), (0.085, 0.055), (0.060, 0.075), (0.0, 0.078)], steel, far=False)[0].tall, T((0, 0.020, 0.43)) @ R(-90, 'X')) \
        + heads([(x, 0.0225, z) for x in (-0.085, 0.085) for z in (0.05, 0.20, 0.35, 0.55)], (0, 1, 0), 0.034, brown, 'hex')
    w.mirrored('hull', adjuster, along((XO + 0.020, -2.98, 1.42), (XO + 0.020, -3.46, 1.74), (1, 0, 0)))
    # White, red, white on the horns, so that one's own side knows it; the number at the tail
    for s in (1, -1):
        m = lambda y, z: T((s * XO, y, z)) @ flank(s)
        for look, y0, y1 in ((white, -3.72, -3.28), (red, -3.28, -2.86), (white, -2.86, -2.42)):
            rows = []
            for k in range(7):
                y = y0 + (y1 - y0) * k / 6
                b, t = frame_at(y)
                rows.append((y, b + 0.085, t - 0.085))
            shape = [(s * y, b) for y, b, _ in rows] + [(s * y, t) for y, _, t in reversed(rows)]
            o = decal([shape if s > 0 else list(reversed(shape))], look, lift=0.002)
            o.matrix_world = m(0, 0)
            _mark(w, wall, o, s)
        o = text('4093', 0.20, yellow, bold=0.004)
        o.matrix_world = m(2.66, 1.42) @ T((0, 0, 0.003))
        _mark(w, wall, o, s)

    # --- The hull between them, from the nose to the slope at the tail
    X = XI + 0.01
    profile = [(-3.45, 1.45), (-2.95, 1.95), (-2.95, 2.10), (-1.60, 2.15), (1.20, 2.10), (2.55, 1.75), (3.28, 0.62), (2.60, 0.45), (-1.90, 0.45)]
    pts = {(i, s): (s * X, y, z) for i, (y, z) in enumerate(profile) for s in (1, -1)}
    k = len(profile)
    body = box_of(pts, [((i, 1), (i, -1), ((i + 1) % k, -1), ((i + 1) % k, 1)) for i in range(k)], brown, bevel=0.006, name='body', rough=0.0015)
    def row(a, b, count, out_): return heads([tuple(Vector(a).lerp(Vector(b), (i + 0.5) / count)) for i in range(count)], out_, 0.030, brown, 'dome')
    for y, z, o in ((-3.40, 1.50, (0, -0.7, 0.7)), (-3.0, 1.90, (0, -0.7, 0.7)), (-3.30, 1.36, (0, -0.55, -0.83)), (2.50, 1.80, (0, 0.5, 0.9)), (2.62, 1.66, (0, 0.84, 0.54)), (3.20, 0.76, (0, 0.84, 0.54))): body[0].tall += row((-X + 0.04, y, z), (X - 0.04, y, z), 15, o)
    for x in (-0.36, 0.36): body[0].tall += row((x, -3.42, 1.48), (x, -2.98, 1.92), 6, (0, -0.7, 0.7)) + row((x, -1.5, 2.15), (x, 1.15, 2.10), 26, (0, 0, 1))
    w.add('hull', body)
    w.add('hull', hook(brown, 0.20), T((0, -3.38, 1.39)) @ R(118, 'X'), far=None)
    # At the rear: the door, and the tank for petrol under it
    tail = leaning((0, 3.28, 0.62), (0, 2.55, 1.75))
    door = sheet([(-0.26, 0.55), (0.26, 0.55), (0.26, 1.20), (-0.26, 1.20)], 0.022, brown, name='rear door', far=None, bevel=0.004)
    door[0].tall += put_all(hinge(0.30, brown), T((0.0, 1.18, 0.02))) + row((-0.22, 0.60, 0.022), (-0.22, 1.15, 0.022), 7, (0, 0, 1)) + row((0.22, 0.60, 0.022), (0.22, 1.15, 0.022), 7, (0, 0, 1))
    w.add('hull', door, tail @ R(180, 'Y') if (tail.to_3x3() @ Vector((0, 0, 1))).y < 0 else tail)
    fuel = beam(1.20, 0.36, 0.42, brown, 'armour', name='petrol tank', bevel=0.02, rough=0.003)
    fuel[0].tall += row((-0.54, -0.18, 0.05), (0.54, -0.18, 0.05), 12, (0, -1, 0)) + row((-0.54, 0.18, 0.37), (0.54, 0.18, 0.37), 12, (0, 1, 0)) + row((-0.54, 0.18, 0.05), (0.54, 0.18, 0.05), 12, (0, 1, 0))
    w.add('hull', fuel, T((0, 3.22, 0.66)))

    # --- The cab, with its two flaps, a ball for a machine gun between them, and a round port on each side
    C, cab = 0.68, {}
    for i, (y, z) in enumerate(((-2.95, 1.92), (-2.95, 2.66), (-1.60, 2.60), (-1.60, 2.10))):
        for s in (1, -1): cab[i, s] = (s * C, y, z)
    house = box_of(cab, [((0, 1), (0, -1), (1, -1), (1, 1)), ((1, 1), (1, -1), (2, -1), (2, 1)), ((2, 1), (2, -1), (3, -1), (3, 1)), ((0, 1), (1, 1), (2, 1), (3, 1)), ((0, -1), (3, -1), (2, -1), (1, -1))], brown, bevel=0.006, name='cab')
    for s in (1, -1):
        house[0].tall += row((s * C, -2.90, 2.00), (s * C, -2.90, 2.60), 7, (s, 0, 0)) + row((s * C, -1.66, 2.18), (s * C, -1.66, 2.54), 5, (s, 0, 0)) + row((s * C, -2.84, 2.615), (s * C, -1.74, 2.56), 12, (s, 0, 0)) + row((s * (C - 0.05), -2.95, 2.0), (s * (C - 0.05), -2.95, 2.60), 7, (0, -1, 0))
        house[0].tall += put_all(turned([(0.090, 0.0), (0.090, 0.018), (0.03, 0.026), (0.0, 0.026)], brown, far=False)[0].tall, T((s * C, -2.10, 2.36)) @ R(90 * s, 'Y'))
        house[0].tall += put_all(beam(0.20, 0.006, 0.020, black, 'black', rough=0, bevel=0)[0].tall, T((s * C, -2.55, 2.44)) @ R(90, 'Z'))
        house[0].tall += put_all(beam(0.34, 0.010, 0.24, black, 'black', rough=0, bevel=0)[0].tall, T((s * 0.38, -2.952, 2.22)))
        flap = sheet([(-0.185, -0.30), (0.185, -0.30), (0.185, 0.0), (-0.185, 0.0)], 0.018, brown, name='visor', far=None, bevel=0.003)
        flap[0].tall += put_all(hinge(0.26, brown), T((0, -0.01, 0.012))) + put_all(beam(0.20, 0.006, 0.020, black, 'black', rough=0, bevel=0)[0].tall, T((0, -0.17, 0.019)) @ R(90, 'X'))
        w.add('hull', flap, T((s * 0.38, -2.955, 2.50)) @ BOW @ R(-52, 'X'))
    ball = turned([(0.115, -0.02), (0.105, 0.03), (0.065, 0.075), (0.0, 0.09)], brown, steps=9, far=False, name='ball')
    w.add('hull', ball, T((0, -2.95, 2.30)) @ BOW)
    w.add('hull', rod([(0, -3.0, 2.30), (0, -3.34, 2.29)], 0.038, gunmetal, 'forged', 7, far=False, name='Lewis gun'))
    w.add('hull', house)
    # The opening in its roof, and the lid that stands up behind it
    hole = turned([(0.30, 0.0), (0.30, 0.030), (0.262, 0.032), (0.255, -0.12), (0.0, -0.125)], brown, steps=14, far=False, name='hatch ring', tolerance=0.004)
    hole[0].tall += put_all(turned([(0.258, -0.06), (0.0, -0.062)], black, far=False, bevel=0)[0].tall, Matrix.Identity(4))
    w.add('turret', hole, T(HATCH))
    lid = turned([(0.0, 0.0), (0.275, 0.0), (0.275, 0.022), (0.0, 0.026)], brown, steps=12, far_steps=6, name='lid', tolerance=0.004)
    w.add('lid', lid, T(HATCH + Vector((0, 0.27, 0.03))) @ R(96, 'X') @ T((0, 0.275, 0)))

    # --- The boxes at the sides, and in each a gun behind a curved shield that turns with it
    O, XB = 2.06, 1.62
    low = {'a': (XO, -0.86, 0.95), 'b': (O, -0.18, 0.95), 'c': (O, 1.34, 0.95), 'd': (XO, 1.34, 0.95), 'e': (XO, -0.72, 0.44), 'f': (XB, -0.46, 0.44), 'g': (XB, 0.95, 0.44), 'h': (XO, 1.20, 0.44)}
    lower = box_of(low, ['abfe', 'bcgf', 'cdhg', 'efgh', 'abcd'], brown, bevel=0.006, name='sponson', rough=0.0015)
    top = {'a': (XO, -0.88, 1.90), 'b': (O, -0.20, 1.88), 'c': (O, 1.34, 1.86), 'd': (XO, 1.34, 1.89), 'e': (XO, -0.88, 2.03), 'f': (O, -0.20, 2.00), 'g': (O, 1.34, 1.97), 'h': (XO, 1.34, 2.00)}
    upper = box_of(top, ['abfe', 'bcgf', 'cdhg', 'efgh', 'abcd'], brown, bevel=0.006, name='sponson roof', rough=0.0015)
    rear = {'a': (1.50, 0.40, 0.93), 'b': (O, 0.40, 0.93), 'c': (O, 1.34, 0.93), 'd': (XO, 1.34, 0.93), 'e': (1.50, 0.40, 1.90), 'f': (O, 0.40, 1.90), 'g': (O, 1.34, 1.88), 'h': (XO, 1.34, 1.90)}
    room = box_of(rear, ['abfe', 'bcgf', 'cdhg'], brown, bevel=0.006, name='sponson wall', far=None)
    front = Vector((O - XO, 0.68, 0)).normalized()
    normal = Vector((front.y, -front.x, 0))
    a_, b_ = Vector((XO, -0.87, 0)), Vector((O, -0.19, 0))
    def along_front(z, count, a=0.03, b=0.97): return heads([tuple(a_.lerp(b_, a + (b - a) * i / (count - 1)) + Vector((0, 0, z))) for i in range(count)], tuple(normal), 0.030, brown, 'dome')
    lower[0].tall += along_front(0.91, 10) + row((O, -0.12, 0.90), (O, 1.30, 0.90), 14, (1, 0, 0)) + row((XB + 0.03, -0.40, 0.49), (XB + 0.03, 0.92, 0.49), 12, (0.7, 0, -0.7))
    upper[0].tall += along_front(1.955, 10) + row((O, -0.14, 1.94), (O, 1.30, 1.92), 14, (1, 0, 0))
    room[0].tall += row((O, 0.45, 1.02), (O, 0.45, 1.84), 9, (1, 0, 0)) + row((O, 1.29, 1.02), (O, 1.29, 1.84), 9, (1, 0, 0)) + row((XO + 0.05, 1.34, 1.0), (XO + 0.05, 1.34, 1.84), 8, (0, 1, 0)) + row((O - 0.05, 1.34, 1.0), (O - 0.05, 1.34, 1.84), 8, (0, 1, 0))
    room[0].tall += put_all(beam(0.20, 0.006, 0.020, black, 'black', rough=0, bevel=0)[0].tall, T((O, 0.66, 1.62)) @ R(90, 'Z'))
    for part in (lower, upper, room): w.mirrored('hull', part)
    port = turned([(0.125, 0.0), (0.118, 0.028), (0.090, 0.050), (0.055, 0.075), (0.0, 0.085)], brown, steps=10, far=False, name='ball mount')
    w.mirrored('hull', port, T((O, 1.00, 1.53)) @ R(90, 'Y'))
    w.mirrored('hull', rod([(O + 0.05, 1.00, 1.53), (O + 0.36, 0.90, 1.52)], 0.036, gunmetal, 'forged', 7, far=False, name='side gun'))
    backdoor = sheet([(-0.27, 0.0), (0.27, 0.0), (0.27, 1.10), (-0.27, 1.10)], 0.018, brown, name='sponson door', far=None, bevel=0.003)
    backdoor[0].tall += put_all(hinge(0.16, brown), T((-0.20, 0.20, 0.016)) @ R(90, 'Z')) + put_all(hinge(0.16, brown), T((-0.20, 0.90, 0.016)) @ R(90, 'Z')) + put_all(rod([(0.16, 0.50, 0.01), (0.16, 0.50, 0.06), (0.16, 0.66, 0.06), (0.16, 0.66, 0.01)], 0.011, iron, far=False)[0].tall, Matrix.Identity(4))
    w.mirrored('hull', backdoor, T((1.68, 1.345, 0.80)) @ R(90, 'X') @ R(180, 'Y'))
    # Shield: a third of a drum around the trunnion, a slot for the barrel; the gun itself
    def drum(steps, thick):
        b = bmesh.new()
        rows = []
        for i in range(steps + 1):
            a = math.radians(-178 + 226 * i / steps)
            rows.append([b.verts.new((math.cos(a) * r, math.sin(a) * r, z)) for r, z in ((0.40, 0.955), (0.40, 1.875), (0.40 - thick, 1.875), (0.40 - thick, 0.955))])
        for p, q in zip(rows, rows[1:]):
            for k_ in range(4): b.faces.new((p[k_], q[k_], q[(k_ + 1) % 4], p[(k_ + 1) % 4]))
        b.faces.new(rows[0]); b.faces.new(list(reversed(rows[-1])))
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        return b
    high = mesh(drum(48, 0.020), 'shield high', brown)
    slot = mesh(_oval(0.115, 0.24), 'slot', black, sharp=180)
    slot.matrix_world = T((0, -0.403, BORE)) @ BOW
    sight = put_all(beam(0.020, 0.006, 0.30, black, 'black', rough=0, bevel=0)[0].tall, T((0.17, -0.366, BORE + 0.05)) @ R(25, 'Z'))
    shield = [Bit(mesh(drum(11, 0.05), "shield", sharp=40), [high, slot, *sight, *heads([(math.cos(a) * 0.402, math.sin(a) * 0.402, z) for a in (math.radians(-172 + 15 * k_) for k_ in range(15)) for z in (0.99, 1.84)], (0, 0, 1), 0.020, brown, 'dome')], 'armour', mesh(drum(4, 0.05), 'shield far', sharp=40))]
    tube = barrel([(0.10, 0.20), (0.096, 0.42), (0.066, 0.46), (0.060, 0.70), (0.052, 1.06), (0.062, 1.07), (0.064, 1.10), (0.056, 1.115), (0.030, 1.115), (0.029, 1.02)], brown, black, 10)
    first = T((TRUNNION.x, TRUNNION.y, 0))
    mirror = Matrix.Diagonal((-1, 1, 1, 1))
    w.add('gunL', shield, first, copies=[(mirror, 'gun')])
    w.add('recoilL', tube, along((TRUNNION.x, TRUNNION.y, BORE), (TRUNNION.x, TRUNNION.y - 1, BORE)), copies=[(mirror, 'recoil')])

    # --- Over the roof: two rails, and the beam with its chains; the silencer with its pipe; what the crew ties on
    for s in (1, -1):
        way = [(-3.18, 1.98), (-2.62, 2.74), (0.62, 2.74), (2.88, 1.56)]
        rail = strip([Vector((0, y, z)) for y, z in way], 0.055, brown, (1, 0, 0), 0.085, 'armour', name='rail')
        w.add('hull', rail, T((s * 0.90, 0, 0)))
        for y, z0, z1 in ((-1.15, 2.14, 2.72), (0.45, 2.12, 2.72)): w.add('hull', rod([(s * 0.74, y, z0), (s * 0.90, y, z1)], 0.022, brown, 'armour', 4, far=False, name='stay'))
    timber_ = beam(0.25, 0.20, 2.90, oak, name='unditching beam', bevel=0.014, rough=0.006)
    for z in (0.04, 0.62, 2.28, 2.84): timber_[0].tall.append(hoop(0.25, 0.20, z, 0.06, 0.008, iron))
    w.add('beam', timber_, along((-1.45, 0.90, 2.885), (1.45, 0.90, 2.885), (0, 0, 1)))
    from cover import chain
    for s in (1, -1):
        w.add('beam', chain(0.55, iron, 0.10, 0.011, far=False), T((s * 0.98, 0.76, 2.90)))
        loop = [(s * 0.98, 0.90 + math.cos(a) * 0.165, 2.885 + math.sin(a) * 0.145) for a in (2 * math.pi * k_ / 10 for k_ in range(10))]
        w.add('beam', rod(loop, 0.018, iron, 'forged', 4, far=False, name='chain around the beam', closed=True))
    silencer = turned([(0.0, -0.55), (0.10, -0.55), (0.105, -0.53), (0.105, 0.53), (0.10, 0.55), (0.0, 0.55)], soot, steps=10, far_steps=6, name='silencer')
    w.add('hull', silencer, T((0.0, -0.55, 2.28)) @ LYING @ R(90, 'X'))
    w.add('hull', rod([(0.0, 0.02, 2.28), (0.0, 0.60, 2.26), (0.0, 1.40, 2.20), (0.0, 1.95, 2.10)], 0.042, soot, 'forged', 7, far=False, name='exhaust pipe'))
    for x, y, turn in ((0.42, -1.18, 6), (0.24, -1.20, -4), (-0.44, -1.15, 12)):
        w.add('hull', _tin(tin), T((x, y, 2.145)) @ R(turn, 'Z'))
    roll = bedroll(tarp, hemp, 1.10, 0.13, 3)
    w.add('hull', roll, T((0.0, 1.10, 2.36)) @ R(90, 'Y'))
    coil = [(-0.48 + math.cos(a) * (0.15 + 0.004 * a), 0.15 + math.sin(a) * (0.15 + 0.004 * a), 2.16 + 0.010 * a) for a in (0.5 * k_ for k_ in range(38))]
    w.add('hull', cord(coil, 0.020, hemp, sides=3, far=False, low_step=0.16, name='coil of rope'))

    # --- Tracks, and the toothed wheels one sees through the gap at the tail
    tracks(w, GEAR, [plate_link(steel)])


def _mark(w, wall, o, s):
    """Paint on one side only: both walls are one mesh and its mirror, so what differs lies on a thin plate of its own"""
    low = o.copy()
    low.data = o.data.copy()
    low.data.materials.clear()
    bpy.context.collection.objects.link(low)
    b = bmesh.new()
    b.from_mesh(low.data)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(low.data)
    b.free()
    for v in low.data.vertices: v.co.z += 0.002
    m = low.matrix_world.copy()
    low.matrix_world = o.matrix_world = Matrix.Identity(4)
    low.name = 'mark'
    w.add('hull', [Bit(low, [o], 'armour', 'low')], m)


def _oval(wide, high, steps=20):
    b = bmesh.new()
    b.faces.new([b.verts.new((math.cos(a) * wide, math.sin(a) * high, 0)) for a in (2 * math.pi * k / steps for k in range(steps))])
    return b


def _tin(look):
    """Two gallons of petrol"""
    can = beam(0.245, 0.145, 0.27, look, 'armour', name='petrol tin', bevel=0.012, rough=0.002, far=None)
    for s in (-1, 1): can[0].tall += put_all(beam(0.17, 0.004, 0.17, look, rough=0, bevel=0.003)[0].tall, T((0, s * 0.073, 0.05)))
    can[0].tall += put_all(turned([(0.028, 0.27), (0.028, 0.300), (0.0, 0.302)], look, far=False)[0].tall, T((0.07, 0, 0))) + put_all(rod([(-0.08, 0, 0.27), (-0.07, 0, 0.31), (0.01, 0, 0.31), (0.02, 0, 0.27)], 0.007, look, far=False)[0].tall, Matrix.Identity(4))
    return can


# --- Its commander, who looks out of the cab, and what it does

TOUCH = {('turret', 'trunk'): 'he stands in the hatch', ('hull', 'trunk'): 'he stands in the cab, whose roof is closed on the picture'}
CREW, RIDE = 1, {0: ('turret', tuple(HATCH + Vector((0, 0.02, 0.05 - 1.17 * MAN / SCALE))))}
PICTURE = ((1024, 768), [(0, 0, 768), (768, 0, 256)])
SKIN, FAR_MAN = 1500, 330


def crew(k):
    from crews import landsman
    return landsman()


def clips(stage):
    from stage import Free, On, Pose, smooth
    def soft(a, b, t): return smooth(min(1, max(0, (t - a) / (b - a))))
    def on_rim(side, degrees=62.0, elbow=-0.25):
        s, a = -1 if side == 'R' else 1, math.radians(degrees)
        out = Vector((s * math.sin(a), -math.cos(a), 0))
        return On('turret', tuple(HATCH + out * 0.29 + Vector((0, 0, 0.052))), (math.cos(a), s * math.sin(a), 0), tuple(out * 0.55 + Vector((0, 0, 1))), (0.75 * s, elbow, -0.35))
    def rest(head=(0, 0, 0), turn=0, lean=(2, 0, 0), up=0.0, R=None, L=None): return Pose(at=(0, 0, turn), trunk=lean, look=head, sink=0.02 - up, R=R or on_rim('R'), L=L or on_rim('L'))
    points = Free((0.220, 1.420, 0.520), (0.6, -0.5, -0.1), (0, 4, 30))
    still = rest()
    stage.stand(still)
    def way(t, *keys):
        for (t0, a), (t1, b) in zip(keys, keys[1:]):
            if t <= t1: return a + (b - a) * smooth((t - t0) / (t1 - t0))
        return keys[-1][1]
    def guns(st, left, right, up=0.0):
        st.turn('gunL', z=left, x=-up); st.turn('gun', z=right, x=-up)
    def idle(st, t):
        guns(st, way(t, (0, 6), (2.6, 24), (5.0, 24), (8.2, 8), (12, 6)), way(t, (0, 0), (1.5, 0), (4.0, -22), (7.4, -22), (10.4, 0), (12, 0)))
    stage.clip('idle', 12.0, idle, [[(0, still), (1.6, rest((4, 34, 0), 10, (4, 4, 0))), (3.4, rest((2, 40, 0), 12, (4, 6, 0))), (5.0, rest((-2, 4, 0), 4, (6, 4, 0), L=points)), (6.2, rest((-2, 6, 0), 4, (6, 4, 0), L=points)), (7.6, rest((6, -34, 0), -8)), (9.4, rest((3, -46, 2), -8, (2, -3, 1))), (10.9, rest((10, 6, 0), 0, (6, 0, 0))), (12.0, still)]], fps=10)

    def kicked(t, at): return 0.0 if t < at else min(1, (t - at) / 0.05) * (1 - soft(0.06, 0.34, t - at))
    def planted(st):
        bpy.context.view_layer.update()
        m = st.rig.pose.bones['hull'].matrix @ st.rig.data.bones['hull'].matrix_local.inverted()
        back = m.inverted()
        for b in st.p:
            if b.name.startswith(('run', 'axle')):
                rest_ = st.rig.data.bones[b.name].matrix_local
                b.matrix_basis = rest_.inverted() @ back @ rest_
    def shot(st, t):
        """The gun on its right fires, and a moment later the one on its left. Nothing is sprung: twenty-eight tons only shiver"""
        guns(st, 6, 0)
        st.shift('recoil', y=0.14 * kicked(t, FIRES)); st.shift('recoilL', y=0.14 * kicked(t, FIRES + 0.27))
        for at, s in ((FIRES, -1), (FIRES + 0.27, 1)):
            u = t - at
            if u > 0: st.turn('hull', x=-0.7 * math.sin(u * 16) * math.exp(-u * 7), y=-0.8 * s * math.sin(u * 15) * math.exp(-u * 7))
    duck = rest((20, 0, 0), 0, (5, 0, 0), -0.06, R=on_rim('R', 66, 0.55), L=on_rim('L', 66, 0.55))
    stage.clip('attack', 0.9, shot, [[(0, still), (0.11, duck), (0.50, duck), (0.9, rest((-2, 0, 0), 0, (4, 0, 0)))]], fps=30, cyclic=False)

    def rolls(st, t):
        guns(st, 6, 0)
        GEAR.advance(st, GEAR.pitch * t / 0.4)
    stage.clip('walk', 0.4, rolls, [[(0, rest((-2, 0, 0), 0, (6, 0, 0))), (0.4, rest((-2, 0, 0), 0, (6, 0, 0)))]], fps=15, cyclic=False)

    def struck(st, t):
        u = math.exp(-t * 8)
        guns(st, 6 + 8 * u * math.sin(t * 15), -6 * u * math.sin(t * 17))
        st.turn('hull', x=-1.1 * math.sin(t * 27) * u, y=2.0 * math.sin(t * 21) * u)
        st.shift('beam', z=0.10 * abs(math.sin(t * 18)) * u)
        planted(st)
    stage.clip('hit', 0.5, struck, [[(0, still), (0.10, duck), (0.30, duck), (0.5, still)]], fps=30)

    def lost(st, t):
        """Its petrol burns: the lid flies open, the beam comes down over one side, the hull sags with its nose down and a gun droops"""
        u = max(0.0, t - 0.10)
        fall = soft(0.16, 0.62, t) ** 1.6
        st.turn('hull', x=4.2 * soft(0.10, 0.55, t) + 0.8 * math.sin(u * 30) * math.exp(-u * 6), y=-4.0 * soft(0.12, 0.50, t))
        st.shift('hull', z=-0.16 * soft(0.12, 0.50, t))
        guns(st, 6 + 30 * soft(0.1, 0.5, t), -24 * soft(0.1, 0.4, t))
        st.turn('gun', z=-24 * soft(0.1, 0.4, t), x=9 * soft(0.2, 0.6, t))
        st.turn('lid', x=-70 * soft(0.08, 0.16, t) + 40 * soft(0.2, 0.5, t))
        st.turn('beam', z=34 * fall, y=-28 * fall)
        st.shift('beam', x=-0.95 * fall, y=0.35 * fall, z=0.30 * math.sin(math.pi * min(1, fall * 1.1)) - 0.62 * fall)
        planted(st)
    limp = rest((30, 12, 14), 24, (48, 8, 14), -0.16, R=Free((-0.330, 0.820, 0.420), (-0.5, -0.1, -0.5), (30, 6, 10)), L=Free((0.300, 0.780, 0.450), (0.5, -0.1, -0.5), (30, 6, 10)))
    thrown = rest((-16, -6, -8), 10, (-18, 6, -10), 0.06, R=Free((-0.500, 1.420, 0.100), (-0.4, -0.5, -0.3), (10, 10, 0)), L=Free((0.480, 1.500, 0.080), (0.4, -0.5, -0.3), (10, 10, 0)))
    stage.clip('die', 1.2, lost, [[(0, still), (0.14, thrown), (0.44, thrown.but(sink=0.05)), (0.72, limp), (1.2, limp)]], fps=30, cyclic=False)
