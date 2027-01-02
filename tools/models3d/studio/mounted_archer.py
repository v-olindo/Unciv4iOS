"""
Who shoots from the back of an animal: a composite bow that bends, its string and its arrow on two bones of their own (as in archer.py), a case for the bow and a quiver at the belt, reins that lie knotted on the neck
when both hands are needed, and the actions. For Horse Archer, Keshik, Camel Archer, Comanche Riders.
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import archer
import craft
import horse_gaits as gaits
import materials as M
import mounted
import rig as rigging
import saddlery
import tack
from wardrobe import grasp, held

HALF, BRACE = 0.58, 0.170                # from the grip to the end of a limb, and how far the string is from the grip
REST = Vector((-0.021, -0.010, 0.028))   # where the arrow lies on the bow, beside the knuckle
SHAPE = ((0.0, 0.10), (0.07, 0.07), (0.17, 0.09), (0.34, 0.30), (0.52, 0.66), (0.68, 0.97), (0.79, 1.08), (0.90, 1.03), (1.0, 0.84))   # of one limb: (along, towards the string by BRACE); grip set back, limbs bent, stiff ears that lean ahead
SELF = ((0.0, 0.0), (0.2, 0.05), (0.4, 0.18), (0.6, 0.38), (0.8, 0.66), (0.95, 0.90), (1.0, 0.94))                                     # one piece of wood


def _in_bow(full, p): return grasp(*held(full, 'L')) @ Vector(p)


BONES = {
    'string': ('handL', lambda f: (_in_bow(f, (0, BRACE, 0.012)), _in_bow(f, (0, BRACE, 0.10)))),
    'arrow': ('string', lambda f: (_in_bow(f, (REST.x * 0.3, BRACE, 0.016)), _in_bow(f, REST))),
}


def rigged(poser, done):
    archer.REST = REST
    archer.rigged(poser, done)


def _limb(shape, half, brace):
    def at(t):
        q = abs(t)
        i = next(k for k in range(1, len(shape)) if q <= shape[k][0] + 1e-6)
        p = [shape[max(0, min(len(shape) - 1, j))] for j in (i - 2, i - 1, i, i + 1)]
        u = (q - p[1][0]) / (p[2][0] - p[1][0])
        y = 0.5 * (2 * p[1][1] + (p[2][1] - p[0][1]) * u + (2 * p[0][1] - 5 * p[1][1] + 4 * p[2][1] - p[3][1]) * u * u + (3 * p[1][1] - p[0][1] - 3 * p[2][1] + p[3][1]) * u ** 3)
        return Vector((0, brace * y, math.copysign(half * q, t)))
    return at


def bow(r, wood, belly, wrap, half=HALF, brace=BRACE, shape=SHAPE, wide=0.021, head=None, long=0.74, seed=1, bands=()):
    """[wood]: sinew and bark of its back, [belly]: horn, [wrap]: grip and bindings. The string sits in a nock short of the end of each limb"""
    curve, steps = _limb(shape, half, brace), [i / 30 - 1 for i in range(61)]
    def size(t):
        q = abs(t)
        return (wide * (0.62 + 0.38 * math.sin(math.pi * min(1, q / 0.64)) if q < 0.64 else 0.62 - 0.30 * (q - 0.64) / 0.36), 0.0115 * (1.25 - 0.55 * q))  # limbs broad and flat, ears narrow and deep
    def slab(name, look, lift, keep):
        b, rings = bmesh.new(), []
        for t in [t for t in steps if keep(abs(t))]:
            x, y = size(t)
            if abs(t) > 0.72: y *= 1.35
            c, way = curve(t), (curve(min(1, t + 0.02)) - curve(max(-1, t - 0.02))).normalized()
            out = way.cross(Vector((1, 0, 0))).normalized()
            rings.append([b.verts.new(c + Vector((1, 0, 0)) * x * 0.5 * math.cos(a) * (1 if abs(t) < 0.985 else 0.5) + out * (y * 0.5 * math.sin(a) + lift)) for a in [2 * math.pi * k / 12 for k in range(12)]])
        for p, q in zip(rings, rings[1:]):
            for j in range(12): b.faces.new((p[j], p[(j + 1) % 12], q[(j + 1) % 12], q[j]))
        b.faces.new(rings[0][::-1]), b.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        return craft.from_bmesh(b, name, look)
    stave = slab('stave', wood, 0.0, lambda q: True)
    things = [stave]
    if belly: things.append(slab('belly', belly, 0.0042, lambda q: q < 0.70))
    tree = craft.tree_of(stave)
    points, _ = craft.around(tree, (0, curve(0).y, -0.050), (0, 0, 1), 15, 0.100, 170, 0.0016, 0.08)
    things.append(craft.rope(points, 0.0036, 'grip', wrap))
    for z in (-0.72, -0.30, 0.30, 0.72, *bands):
        points, _ = craft.around(tree, curve(z), curve(z + 0.02) - curve(z - 0.02), 6, 0.020, 54, 0.0010, 0.08)
        if len(points) > 4: things.append(craft.rope(points, 0.0020, 'binding', wrap))
    nock = 0.955
    ends = [curve(s * nock) + Vector((0, 0.004, 0)) for s in (-1, 1)]
    middle = Vector((0, brace, 0.012))
    rows = [ends[0].lerp(middle, i / 6) for i in range(7)] + [middle.lerp(ends[1], i / 6) for i in range(1, 7)]
    string = craft.rope(rows, 0.0032, 'string', M.plain('bowstring', (0.62, 0.54, 0.40), 0.7), sides=1)
    shot = archer.arrow(head=head or M.metal('iron', (0.30, 0.29, 0.285), 0.42), seed=seed, long=long)
    nocked = Vector((REST.x * 0.3, brace, 0.016))
    way = (REST - nocked).normalized()
    m = Matrix.Translation(nocked) @ (-way).to_track_quat('Z', 'X').to_matrix().to_4x4()
    for t in shot: t.data.transform(m)
    at = grasp(*held(r.rig, 'L'))
    for t in (*things, string, *shot): t.data.transform(at)
    r.put('bow', *things, string, *shot)
    back = at.inverted()
    def bends(q, w=None):
        give = 0.15 * min(1, abs((back @ q).z) / half) ** 2
        return {'handL': 1 - give, 'string': give}
    def follows(q, w=None):
        t = min(1.0, abs((back @ q).z - 0.012) / (half * nock))
        return {'handL': t * 0.87 + 1e-4, 'string': 1 - 0.87 * t}
    def rod(sides, count, grow=1.06):
        b, rings = bmesh.new(), []
        for i in range(count):
            t = 2 * i / (count - 1) - 1
            x, y = size(t)
            c, way = curve(t), (curve(min(1, t + 0.02)) - curve(max(-1, t - 0.02))).normalized()
            out = way.cross(Vector((1, 0, 0))).normalized()
            k = grow * (0.55 if i in (0, count - 1) else 1)
            rings.append([b.verts.new(c + Vector((1, 0, 0)) * x * 0.5 * k * math.cos(a) + out * max(y, 0.013) * 0.5 * k * math.sin(a) + out * 0.002) for a in [2 * math.pi * (j + 0.5) / sides for j in range(sides)]])
        for p, q in zip(rings, rings[1:]):
            for j in range(sides): b.faces.new((p[j], p[(j + 1) % sides], q[(j + 1) % sides], q[j]))
        b.faces.new(rings[0][::-1]), b.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        bmesh.ops.triangulate(b, faces=b.faces)
        out = craft.from_bmesh(b, 'low stave')
        out.data.transform(at)
        return out
    far = rod(3, 9, 1.7)
    far.data.attributes.new('team', 'FLOAT', 'FACE').data.foreach_set('value', [1.0] * len(far.data.polygons))
    far.hide_render = True
    r.piece(lambda: rod(6, 23), things, 'wood', bends, alone=True, reach=0.006, away=far)
    r.piece(lambda: craft.rope([at @ p for p in rows], 0.0040, 'low string', None, sides=0), [string], 'linen', follows, alone=True, reach=0.006)
    r.simple(shot, 190, 'wood', 'arrow', alone=True, reach=0.006, far=False)


def case(r, at, turn, long, mouth, foot, look, trim, flat=0.45, arrows=0, name='case', on='hips', triangles=260, team=1.0, decorated=(), heads_up=False):
    """A flat case at the belt: for the strung bow, or for [arrows], of leather sewn at its edge, bound at mouth and foot. [mouth], [foot]: how wide"""
    body = craft.lathe([(0.0, -long), (foot * 0.42, -long + 0.004), (foot * 0.5, -long + 0.03), ((foot + mouth) * 0.25, -long * 0.5), (mouth * 0.5, 0.0), (mouth * 0.46, 0.002), (mouth * 0.40, -long * 0.25), (0.0, -long * 0.3)], name, look, 36)
    for v in body.data.vertices: v.co.y *= flat
    things = [craft.lumps(body, 0.005, 0.07, 3)]
    for z, wide in ((-0.012, mouth * 0.5), (-0.060, mouth * 0.495), (-long + 0.045, foot * 0.5 + 0.004), *((-long * q, 0.5 * (mouth + (foot - mouth) * q)) for q in decorated)):
        ring = [Vector((wide * 1.02 * math.cos(a), wide * 1.02 * flat * math.sin(a), z)) for a in [2 * math.pi * i / 36 for i in range(36)]]
        things += saddlery.strap(ring, [Vector((p.x * flat, p.y / flat, 0)).normalized() for p in ring], 0.018, 0.0038, name + ' band', trim, closed=True, seed=2)
    shafts = []
    for i in range(arrows):
        a, q = i * 2.4, mouth * 0.34 * math.sqrt((i + 0.5) / arrows)
        one = archer.arrow(head=None, seed=i, long=0.34)
        for t in one: craft.move(t, turn=(5 * math.sin(a), 5 * math.cos(a), 30 * i)), craft.move(t, at=(q * math.cos(a), q * flat * math.sin(a), 0.14 + 0.03 * math.sin(i * 1.7)))
        shafts += one
    m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn[2]), 4, 'Z') @ Matrix.Rotation(math.radians(turn[1]), 4, 'Y') @ Matrix.Rotation(math.radians(turn[0]), 4, 'X')
    for t in things + shafts: t.data.transform(m)
    r.hung(things + shafts, (math.copysign(1, at[0]), 0.05, 0.10))
    r.put(name, *things, *shafts)
    r.simple(things, triangles, 'leather', on, team=team)
    if shafts:
        r.simple([t for t in shafts if t.name.startswith('shaft')], 10 * arrows, 'wood', on, reach=0.006, far=False)
        r.simple([t for t in shafts if not t.name.startswith('shaft')], 40 * arrows, 'linen', on, reach=0.006)
    return things


def loose_reins(h, tied, knot, look, wide=0.013):
    """Nobody holds them: from the bit along the neck to a knot before the saddle. Returns (things, weights) as tack.reins"""
    things = []
    hit, n, _, _ = h.tree.ray_cast(Vector((0, knot, 3.0)), Vector((0, 0, -1)))
    at = hit + Vector((0, 0, 0.018))
    for side, k in (('L', 1), ('R', -1)):
        line = tack.rein_line(h.tree, tied[side], at + Vector((0.004 * k, 0, 0)), k)
        things += saddlery.strap(line, [Vector((k, 0, 0.35)).normalized()] * len(line), wide, 0.0034, 'rein', look, seed=6 + k)
    things.append(craft.rope([at, at + Vector((0.012, 0.012, 0.010)), at + Vector((-0.008, 0.020, 0.012)), at + Vector((0.010, 0.030, 0.004))], [0.008, 0.009, 0.009, 0.006], 'rein knot', look))
    for s in (1, -1):
        end = [at + Vector((0, 0.02, 0))] + [h.tree.find_nearest(at + Vector((s * (0.05 + 0.035 * i), 0.02 + 0.012 * i, -0.01 - 0.035 * i)))[0] for i in range(4)]
        things.append(craft.rope([p + (p - Vector((0, p.y, p.z - 0.1))).normalized() * 0.010 for p in end], [0.006, 0.006, 0.0055, 0.005, 0.004], 'rein end', look))
    def weights(p, w=None):
        near = min((tied['L'] - p).length, (tied['R'] - p).length)
        return {'poll': 1.0} if near < 0.05 or not weights.coat else weights.coat(p)
    weights.coat = None
    return things, weights


# --- How they move. Places from the seat: (aside, up, ahead)

class How:
    """What differs between them: where the hands are, by how high the animal's neck stands before them"""
    low = (0.190, 0.190, 0.330)         # the bow while nothing happens: over the withers, aslant
    aim = (0.150, 0.500, 0.600)         # the bow at full draw
    jaw = (0.045, 0.545, 0.005)         # the hand that draws
    thigh = (-0.215, 0.105, 0.215)      # the hand that has nothing to do
    rest = None                         # what its wrist does there: (bent, aside, turned), or None: the back of the fingers looks up
    quiver = (-0.235, 0.085, -0.060)
    cant = 0.30                         # how far the bow leans to the right at full draw


def _low(p, how, up=0.0, ahead=0.0):
    """Bow held low across the withers"""
    x, y, z = how.low
    p.arm('L', (x, y + up, z + ahead), shaft=(0.35, 0.62, 0.70), pole=(0.35, -0.50, -0.35))


def _laid(how): return dict(wrist=how.rest) if how.rest else dict(knuckles=(-0.55, 0.80, 0.25))


def _rests(p, how, up=0.0):
    x, y, z = how.thigh
    p.arm('R', (x, y + up, z), pole=(-0.45, -0.20, -0.45), **_laid(how))


def _nocked(p, how, up=0.0, ahead=0.0):
    """Arrow on the string, the bow before the chest and ready to be raised"""
    p.arm('L', (0.140, 0.330 + up, 0.440 + ahead), shaft=(0.55, 0.80, 0.10), knuckles=(0.10, -0.12, 1), pole=(0.50, -0.45, -0.25))
    p.arm('R', (-0.050, 0.345 + up, 0.265 + ahead), shaft=(0.45, 0.88, 0.05), pole=(-0.60, -0.25, -0.20))
    p.pull('string', 1.0), p.pull('shot', 0.0)


def _rested(p, how, up=0.0, ahead=0.0):
    _low(p, how, up, ahead), _rests(p, how, up)
    p.pull('string', 0.0), p.pull('shot', 1.0)


def _full(p, how, more=0.0):
    x, y, z = how.aim
    p.arm('L', (x, y, z), shaft=(-how.cant, 1, 0.02), knuckles=(0.05, 0.02, 1), pole=(0.60, -0.45, -0.10))
    x, y, z = how.jaw
    p.arm('R', (x, y, z - 0.014 * more), shaft=(-0.28, 1, 0.0), pole=(-0.38, -0.36, -0.34))  # the elbow a little below the shoulder: higher, and no forearm turns far enough to keep the thumb up
    p.pull('string', 1.0), p.pull('shot', 0.0)


def _loosed(p, how, late=0.0):
    x, y, z = how.aim
    p.arm('L', (x + 0.01 * late, y - 0.05 * late, z), shaft=(-how.cant, 1, 0.04 + 0.1 * late), knuckles=(0.05, 0.02 - 0.05 * late, 1), pole=(0.60, -0.45, -0.10))
    x, y, z = how.jaw
    p.arm('R', (x - 0.060 - 0.05 * late, y - 0.02 * late, z - 0.110 - 0.05 * late), shaft=(-0.70, 0.70, 0.0), pole=(-0.30, -0.55, -0.20))
    p.pull('string', 0.0), p.pull('shot', 1.0)


def _reaching(p, how):
    _low(p, how, 0.10, 0.06)
    x, y, z = how.quiver
    p.arm('R', (x, y, z), knuckles=(-0.8, -0.3, 0.5), pole=(-0.55, 0.15, -0.40))
    p.pull('string', 0.0), p.pull('shot', 1.0)


def _over(p, how, up=0.0):
    """Between the string and the quiver: the hand goes around shoulder and ribs, not through them"""
    _low(p, how, 0.07, 0.07)
    p.arm('R', (how.quiver[0] - 0.150, 0.300 + up, 0.110), knuckles=(-0.9, 0.2, 0.3), pole=(-0.45, -0.25, -0.40))
    p.pull('string', 0.0), p.pull('shot', 1.0)


def shooting(how, seconds=1.1):
    """From the trot he drops the reins, draws with his back to the right, looses over the left of the neck and reaches for the next arrow. The animal keeps its head out of the way"""
    def body(twist, lean, look, toss=0.0):
        def set_(p):
            mounted.stand(p, nod=6 - 8 * toss, ears=-18 - 8 * toss, look=-7, swish=10 * toss)
            p.rider(lean=lean, twist=twist, look=look, trunk=(0, 0, -2), cloak=(6, 0, 0))
        return set_
    def key(where, hands):
        def pose(p): where(p), hands(p)
        return pose
    raised = lambda p: (p.arm('L', (how.aim[0], how.aim[1] - 0.05, how.aim[2] - 0.05), shaft=(-how.cant * 0.6, 1, 0.05), knuckles=(0.05, -0.05, 1), pole=(0.60, -0.45, -0.10)), p.arm('R', (how.jaw[0] - 0.010, how.jaw[1] - 0.06, 0.300), shaft=(0.25, 1, 0.05), pole=(-0.60, -0.10, -0.25)), p.pull('string', 1.0), p.pull('shot', 0.0))
    return seconds, [(0.0, key(body(-8, 3, (0, 10, 0)), lambda p: _nocked(p, how))), (0.18, key(body(-34, 3, (0, 36, 0)), raised)), (0.38, key(body(-52, 1, (0, 54, -6)), lambda p: _full(p, how))), (0.52, key(body(-54, 1, (0, 56, -7)), lambda p: _full(p, how, 1.0))),
                     (0.5667, key(body(-54, 1, (0, 56, -7)), lambda p: _full(p, how, 1.0))), (0.6, key(body(-58, 0, (0, 60, -6), 0.6), lambda p: _loosed(p, how))), (0.70, key(body(-58, 0, (0, 60, -5), 1.0), lambda p: _loosed(p, how, 1.0))),
                     (0.79, key(body(-34, 3, (8, 24, -3), 0.6), lambda p: _over(p, how, 0.10))), (0.90, key(body(-14, 5, (14, 0, 0), 0.3), lambda p: _reaching(p, how))), (1.0, key(body(-11, 4, (7, 5, 0), 0.1), lambda p: _over(p, how, 0.02))), (seconds, key(body(-8, 3, (0, 10, 0)), lambda p: _nocked(p, how)))]


def idles(how):
    def one(nod=0, look=0, ears=0, swish=0, rest='L', lean=0, twist=0, head=(0, 0, 0), breath=0, arms=_rested):
        def pose(p):
            mounted.stand(p, nod=nod, look=look, ears=ears, swish=swish, rest=rest)
            p.rider(lean=lean + breath, twist=twist, look=head, trunk=(-breath * 0.6, 0, 0), cloak=(-3, 0, swish * 0.05))
            arms(p, how)
        return pose
    first = [(0.0, one()), (1.2, one(nod=3, ears=-12, swish=14, breath=1.2)), (2.4, one(nod=9, look=7, swish=-16, head=(2, 24, 0), twist=6)), (3.8, one(nod=15, look=9, ears=8, head=(0, 28, 0), twist=7, breath=1)), (4.8, one(nod=-7, ears=-10, head=(0, 2, 0))), (6.0, one(rest=None, swish=18, breath=1.3, head=(0, -20, 0), twist=-5)),
             (7.2, one(rest=None, swish=-12, head=(3, -24, 0), twist=-6)), (8.6, one())]
    def ready(p, how): _nocked(p, how, -0.10, -0.04)
    second = [(0.0, one(rest=None)), (1.4, one(rest=None, look=-8, ears=8, swish=-16, breath=1.2, head=(0, -18, 0), twist=-5)), (2.05, one(rest=None, look=-3, arms=_over, lean=1, head=(8, -12, 0), twist=-3)), (2.6, one(rest=None, nod=8, swish=10, arms=_reaching, lean=2, head=(16, -6, 0))), (3.05, one(rest=None, nod=7, arms=_over, lean=1, head=(14, 0, 0))), (3.5, one(rest=None, nod=6, arms=ready, head=(12, 6, 0))), (5.0, one(rest='R', nod=3, look=5, arms=ready, head=(0, 30, 0), twist=-6, breath=1)),
              (6.4, one(rest='R', nod=5, look=7, arms=ready, head=(0, 38, 0), twist=-8, swish=16)), (6.9, one(rest='R', nod=4, arms=_over, head=(10, 14, 0), lean=1)), (7.4, one(rest='R', nod=4, arms=_reaching, head=(14, -4, 0), lean=2)), (8.4, one(rest='R', breath=1)), (9.4, one(rest=None))]
    return {'idle': (8.6, first), 'idle2': (9.4, second)}


def arms_of(how):
    def arms(p, t, jolt, gait):
        if gait in ('walk', 'trot'): _rested(p, how, 0.003 * jolt)
        else: _nocked(p, how, 0.004 * jolt - 0.02, 0.12 if gait == 'gallop' else 0.05)
    return arms


def flinch(how):
    def pose(k):
        def set_(p):
            mounted.stand(p, nod=-22 * k, ears=-30 * k, swish=14 * k)
            p.horse.shift(up=-0.03 * k, ahead=-0.05 * k)
            p.horse.turn('body', down=-4 * k)
            p.rider(lean=-15 * k, twist=14 * k, look=(10 * k, 6 * k, 0), cloak=(8 * k, 0, 0))
            _rested(p, how, 0.16 * k, 0.02 * k)
        return set_
    return 0.5, [(0.0, pose(0)), (0.12, pose(1)), (0.28, pose(0.45)), (0.5, pose(0))]


def fall(how, usual):
    """[usual]: the fall of somebody who rides the same animal, without hands: function of the arms"""
    return usual(lambda p, limp, nod: (_low(p, how, 0.05 * limp, 0.05), p.arm('R', (how.thigh[0] - 0.20 * limp, how.thigh[1] + 0.05 * limp, how.thigh[2] + 0.10 * limp), pole=(-0.45, -0.20, -0.45), **_laid(how)), p.pull('string', 0.0), p.pull('shot', 1.0)))
