"""
Riders. Man and horse are one model with one skeleton of 24 bones, the most a model may have: sixteen of the horse, and trunk, head and arms of who sits on it. Hips and legs stay with the horse.
use() puts this skeleton in the place of the one for people on foot, before a unit is made.
The rider is seated first and dressed then: his clothes fall over thighs, saddle cloth and horse in the simulation.
"""
import math
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import craft
import horse
import human
import materials as M
import rig as R
from wardrobe import Somebody, smoothly

SEAT = -0.15  # behind the withers, which are at -0.42
_LEGS = [(leg, s) for s in 'RL' for leg in ('fore', 'hind')]
HORSE = {'body': None, 'neck': 'body', 'poll': 'neck', 'tail': 'body', **{f'{leg}{part}{s}': f'{leg}{above}{s}' if above else 'body' for leg, s in _LEGS for part, above in (('Leg', ''), ('Shin', 'Leg'), ('Foot', 'Shin'))}}
RIDER = {'torso': ('body', 'spine04'), 'head': ('torso', 'neck02'), **{f'{b}{s}': (p if p == 'torso' else p + s, f'{j}.{s}') for s in 'RL' for b, p, j in (('arm', 'torso', 'upperarm01'), ('fore', 'arm', 'lowerarm01'), ('hand', 'fore', 'wrist'))}}
# Bones that people on foot have
ALIAS = {**{b: 'body' for b in ('hips', 'skirtF', 'skirtB', 'skirtR', 'skirtL', 'legR', 'legL', 'shinR', 'shinL', 'footR', 'footL')}, 'hair': 'head'}


def use():
    R.BONES.clear()
    R.BONES.update({b: (parent, None) for b, parent in HORSE.items()})
    R.BONES.update(RIDER)
    assert len(R.BONES) == 24
    R.joints, R.build, R.Poser, R.ride, R._key_ride = joints, build, Poser, lambda turns: None, lambda *a: None
    R.ALIAS.update(ALIAS)
    R.merged = _on_foot  # who gets dressed has hips and legs


_known = set(R.BONES)


def _on_foot(name):
    for part, bone in R._MERGED:
        if name.startswith(part): return bone + name[-1] if bone + 'R' in _known else bone
    return 'head'


def _horse_ends():
    """{bone: (head, tail)}"""
    j = horse.JOINTS
    out = {'body': ((0, 0.05, 1.05), (0, -0.50, 1.10)), 'neck': ((0, -0.58, 1.26), j['poll']), 'poll': (j['poll'], j['muzzle']), 'tail': (j['dock'], (0, 1.00, 0.72))}
    for side, s in (('R', -1), ('L', 1)):
        for leg, (top, mid, low, end) in horse._LEGS.items():
            out[f'{leg}Leg{side}'] = (Vector((top[0] * s, top[1], top[2])), horse._v(mid, s))
            out[f'{leg}Shin{side}'] = (horse._v(mid, s), horse._v(low, s))
            out[f'{leg}Foot{side}'] = (horse._v(low, s), horse._v(end, s))
    return {b: (Vector(a), Vector(e)) for b, (a, e) in out.items()}


def joints(full):
    at = {b: a for b, (a, _) in _horse_ends().items()}
    at.update({b: human.at(full, j) for b, (_, j) in RIDER.items()})
    return at


def build(full, name='rig'):
    """The armature with its controls: hooves and hands reach for theirs. Those of the rider go with the horse."""
    at, ends = joints(full), {b: e for b, (_, e) in _horse_ends().items()}
    ends.update({'torso': at['head'], 'head': at['head'] + Vector((0, 0, 0.2))})
    for s in 'RL': ends.update({'arm' + s: at['fore' + s], 'fore' + s: at['hand' + s], 'hand' + s: human.at(full, f'finger3-1.{s}')})
    data = bpy.data.armatures.new(name)
    rig = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    def bone(n, head, tail, parent=None, deform=True):
        e = data.edit_bones.new(n)
        e.head, e.tail, e.use_deform = head, tail, deform
        if parent: e.parent = data.edit_bones[parent]
        return e
    for b, (parent, _) in R.BONES.items(): bone(b, at[b], ends[b], parent)
    for leg, s in _LEGS:
        foot, mid = data.edit_bones[f'{leg}Foot{s}'], at[f'{leg}Shin{s}']
        bone(f'{leg}.ik.{s}', foot.head, foot.tail, None, False).roll = foot.roll
        way = Vector((0, -0.8 if leg == 'fore' else 0.8, 0))  # knees look ahead, hocks behind
        bone(f'{leg}.pole.{s}', mid + way, mid + way + Vector((0, 0, 0.1)), None, False)
    for s in 'RL':
        hand = data.edit_bones['hand' + s]
        bone('hand.ik.' + s, hand.head, hand.tail, 'body', False).roll = hand.roll
        elbow = at['fore' + s] + Vector((0, 0.45, 0))
        bone('elbow.' + s, elbow, elbow + Vector((0, 0, 0.08)), 'body', False)
    bpy.ops.object.mode_set(mode='POSE')
    def reaches(upper, lower, end, control, pole):
        c = rig.pose.bones[lower].constraints.new('IK')
        c.target, c.subtarget, c.pole_target, c.pole_subtarget, c.chain_count = rig, control, rig, pole, 2
        c.pole_angle = R._pole_angle(rig, upper, lower, pole)
        c = rig.pose.bones[end].constraints.new('COPY_ROTATION')
        c.target, c.subtarget = rig, control
    for leg, s in _LEGS: reaches(f'{leg}Leg{s}', f'{leg}Shin{s}', f'{leg}Foot{s}', f'{leg}.ik.{s}', f'{leg}.pole.{s}')
    for s in 'RL': reaches('arm' + s, 'fore' + s, 'hand' + s, 'hand.ik.' + s, 'elbow.' + s)
    for b in rig.pose.bones: b.rotation_mode = 'QUATERNION'
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()
    return rig


_OnFoot = R.Poser


class Poser(_OnFoot):
    """
    Places of hands as if he stood on the ground with his hips where those of a man on foot are: the same numbers as everywhere, see [raised]. They go with the horse.
    """
    raised = (0.0, 0.0)  # how much higher and farther ahead his hips are than those of a man on foot
    CONTROLS = ('body', 'neck', 'poll', 'tail', 'torso', 'head', *(f'{leg}.{c}.{s}' for leg, s in _LEGS for c in ('ik', 'pole')), *(c + s for s in 'RL' for c in ('hand.ik.', 'elbow.')))

    def __init__(self, rig, grips):
        super().__init__(rig, grips)
        # A man on foot of that build has the lower end of his trunk at 1.03
        at = rig.data.bones['torso'].head_local
        self.raised = (at.z - 1.03, -at.y + 0.01)

    def _carried(self, bone): return self._whole('body').inverted() @ self._whole(bone)

    def body(self, trunk=(0, 0, 0), look=(0, 0, 0)):
        """Of the rider: x bows, y turns to the left, z leans to the left"""
        self._turned('torso', *trunk)
        self._turned('head', *look)

    def hand(self, side, at, shaft=None, knuckles=None, pole=None, wrist=None):
        up, ahead = self.raised
        super().hand(side, (at[0], at[1] + up, at[2] + ahead), shaft, knuckles, pole, wrist)

    def horse(self, up=0.0, ahead=0.0, pitch=0.0, roll=0.0, turn=0.0, neck=(0, 0, 0), head=(0, 0, 0), tail=(0, 0, 0), aside=0.0):
        """[pitch]: down in front, [roll]: onto its left side"""
        rest = self.rig.data.bones['body'].matrix_local.to_3x3()
        self._turned('body', pitch, turn, roll)
        self.p['body'].location = rest.inverted() @ Vector((aside, -ahead, up))
        self._turned('neck', *neck)
        self._turned('poll', *head)
        self._turned('tail', *tail)

    def hoof(self, leg, side, ahead=0.0, up=0.0, flex=0.0, out=0.0, roll=0.0):
        """In metres from where it stands. [flex]: how far the hoof is folded back, [roll]: with a horse that lies on its side"""
        b = self.p[f'{leg}.ik.{side}']
        rest = self.rig.data.bones[b.name].matrix_local
        s = 1 if side == 'L' else -1
        turn = Matrix.Rotation(math.radians(roll), 3, 'Y') @ Matrix.Rotation(math.radians(flex), 3, 'X')
        b.matrix_basis = rest.inverted() @ (Matrix.Translation(rest.translation + Vector((out * s, -ahead, up))) @ (turn @ rest.to_3x3()).to_4x4())
        pole = self.p[f'{leg}.pole.{side}']
        pole.location = self.rig.data.bones[pole.name].matrix_local.to_3x3().inverted() @ Vector((out * s, -ahead * 0.5, 0))


# --- The horse of somebody, and its harness

class Mount:
    """A horse under a rider. [look]: coat, hair, points and how heavy"""
    def __init__(self, p, coat, hair, points=True, heavy=0.0, dapples=0.0):
        self.p = p
        self.body, self.parts = horse.build(coat, hair, points, heavy, dapples)
        self.hair_look = self.parts['mane'][0].data.materials[0]
        armature = horse.rig_of(self.body)  # for its weights alone, by Blender's heat
        names = {g.index: g.name for g in self.body.vertex_groups}
        self.rows = [{names[g.group]: g.weight for g in v.groups if g.weight > 0.01} or {'body': 1.0} for v in self.body.data.vertices]
        self.body.modifiers.clear()
        self.body.parent = None
        bpy.data.objects.remove(armature)
        from mathutils.kdtree import KDTree
        self.kd = KDTree(len(self.rows))
        for v in self.body.data.vertices: self.kd.insert(v.co, v.index)
        self.kd.balance()
        self.tree = craft.tree_of(self.body)
        self.worn = [self.body]

    def with_skin(self, q, w=None):
        """Weights as the horse has them beneath"""
        out = {}
        for _, i, d in self.kd.find_n(q, 4):
            for b, x in self.rows[i].items(): out[b] = out.get(b, 0) + x / (d + 0.002)
        return out

    def strapped(self, q, w=None):
        """As [with_skin], but where the breast strap lies on the saddle cloth it goes with that"""
        share = min(1.0, max(0.0, (q.y + 0.82) / 0.24))
        skin = self.with_skin(q)
        whole = sum(skin.values())
        out = {b: x / whole * (1 - share) for b, x in skin.items()}
        out['body'] = out.get('body', 0) + share
        return out

    def dress(self, triangles=3500):
        """Its own low meshes: body, hooves, eyes, mane, tail"""
        import maps
        p = self.p
        regions = [(lambda q: q.y < -1.02, 800), (lambda q: q.z < 0.56, 760), (lambda q: True, triangles - 1560)]
        from unit import Piece
        p.put('horse', self.body)
        p.low.append(lambda: Piece(maps.thin(maps.duplicate([self.body], 'low horse'), triangles, regions), [self.body], 'leather', self.with_skin, reach=0.016, small=0.85))
        p.put('horse', *self.parts['hooves'], *self.parts['eyes'])
        p.simple(self.parts['hooves'], 170, 'horn', lambda q, w: {f"{'fore' if q.y < 0 else 'hind'}Foot{'L' if q.x > 0 else 'R'}": 1.0}, reach=0.008)
        p.simple(self.parts['eyes'], 60, 'skin', 'poll', far=False, reach=0.006)

    def hang_hair(self):
        """Mane and tail, after the harness: they fall over it"""
        p, crest, whole = self.p, lambda q: abs(q.x) < 0.030 and q.z > 1.40 + 0.72 * max(0.0, -0.46 - q.y) - 0.055 and -1.10 < q.y < -0.48, self._outside()
        for t in (*self.parts['mane'], *self.parts['tail']): bpy.data.objects.remove(t)
        strands, low = p.grow('horse', self.body, 2600, 60, lambda q: 0.20 + 0.03 * math.sin(q.y * 31), 'mane', self.hair_look, flow=lambda q, n: (0.85, 0.10, -0.9), lift=0.55, curl=0.12, thick=0.0032, seed=3, where=crest, steps=8, hits=whole, clump=0.75)
        front, low2 = p.grow('horse', self.body, 380, 10, 0.15, 'forelock', self.hair_look, flow=(0.10, -0.75, -0.75), lift=0.3, curl=0.12, thick=0.003, seed=4, steps=6, hits=whole, clump=0.7, where=lambda q: abs(q.x) < 0.035 and q.z > 1.76 and -1.13 < q.y < -1.05)
        p.fur([], strands, low, self.hair_look, 430, Vector((0, -0.75, 1.5)), self.with_skin)
        p.fur([], front, low2, self.hair_look, 120, Vector((0, -1.1, 1.75)), 'poll')
        strands, low = p.grow('horse', self.body, 1500, 34, 0.66, 'tail', self.hair_look, flow=lambda q, n: (q.x * 1.2, 0.16, -1), lift=0.30, curl=0.07, thick=0.0042, seed=5, where=lambda q: q.y > 0.745 and q.z > 1.17 and abs(q.x) < 0.05, steps=10, clump=0.6)
        p.fur([], strands, low, self.hair_look, 360, Vector((0, 0.9, 1.3)), lambda q, w: {'tail': 1.0} if q.y > 0.80 else {'body': 1.0})

    def _outside(self):
        b = bmesh.new()
        for t in self.worn: b.from_mesh(t.data)
        whole = craft.from_bmesh(b, 'whole')
        tree = craft.tree_of(whole)
        bpy.data.objects.remove(whole)
        return tree

    def cloth(self, look, front=-0.50, back=0.32, low=0.92, trim=None, team=0.5, triangles=480, made_of='wool'):
        """A saddle cloth: falls over its back by the simulation, cut square"""
        b = bmesh.new()
        down = b.verts.layers.float.new('down')
        grid, wide, rows, columns = [], 0.66, 44, 26
        for i in range(rows + 1):
            t = i / rows * 2 - 1
            line = []
            for j in range(columns + 1):
                y = front + (back - front) * j / columns
                # Laid over it as a roof, which comes down
                top = max(self.tree.ray_cast(Vector((x, y, 2.0)), Vector((0, 0, -1)))[0].z for x in (-0.04, 0.0, 0.04))
                x, z = wide * t * 0.86, top + 0.030 - wide * abs(t) * 0.42
                hit = self.tree.ray_cast(Vector((x, y, 2.0)), Vector((0, 0, -1)))[0]
                if hit and hit.z > 0.8: z = max(z, hit.z + 0.022)
                v = b.verts.new((x, y, z))
                v[down] = max(abs(t), abs(j / columns * 2 - 1))
                line.append(v)
            grid.append(line)
        for i in range(rows):
            for j in range(columns): b.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        thing = craft.from_bmesh(b, 'saddle cloth', look)
        if sum(f.normal.z for f in thing.data.polygons) < 0: thing.data.flip_normals()
        held = thing.vertex_groups.new(name='held')
        held.add([v.index for v in thing.data.vertices if abs(v.co.x) < 0.05], 0.6, 'REPLACE')
        import maps
        under = maps.thin(maps.duplicate([self.body], 'under'), 9000)
        craft.drape(thing, under, frames=46, pin='held', stiff=12, gap=0.007, mass=0.5, bend=1.2)
        bpy.data.objects.remove(under)
        craft.modify(thing, 'SUBSURF', levels=1)
        craft.settle(thing)
        border = self.p._by_attribute(thing, 'down', lambda x: x > 1 - trim[0], 'saddle cloth trim', trim[1]) if trim else None
        if border:
            for v, n in [(v, v.normal.copy()) for v in border.data.vertices]: v.co += n * 0.004
            upper = self.p._by_attribute(thing, 'down', lambda x: x < 1 - trim[0] + 0.02, 'saddle cloth', look)
            sheets = [self.p.sheet(t, 0.006) for t in (upper, border)]
            bpy.data.objects.remove(upper)
        else: sheets = [self.p.sheet(thing, 0.006)]
        for t in (thing, border):
            if not t: continue
            craft.modify(t, 'SOLIDIFY', thickness=0.007, offset=1)
            craft.settle(t)
            self.p.put('horse', t)
        self.worn.append(thing)
        self.p.simple([thing], triangles, made_of, 'body', team=team, shape=sheets[:1])
        if border: self.p.simple([border], triangles // 3, made_of, 'body', team=0.0, shape=sheets[1:], margin=0.007, reach=0.018)
        return thing

    def _around(self, points_normals, wide, look, name, closed=True, thick=0.006):
        points, normals = points_normals
        return craft.strap(points, normals, wide, thick, name, look, closed=closed)

    def harness(self, look, metal):
        """Girth and breast strap, and a bridle with a bit of two rings"""
        lie, things = self._outside(), []
        girth = craft.around(lie, (0, -0.30, 1.10), (0, 1, 0.06), count=72, off=0.004, reach=0.7)
        things.append(self._around(girth, 0.055, look, 'girth'))
        # Around the breast from one side of the girth to the other, held up by a strap over the withers
        points, normals = [], []
        for i in range(33):
            a = math.radians(-118 + 236 * i / 32)
            out = Vector((math.sin(a), -math.cos(a), 0))
            c = Vector((0, -0.42, 1.10 + 0.10 * (1 - math.cos(a)) / 2))
            hit = lie.ray_cast(c + out * 0.8, -out, 0.8)[0]
            if hit: points.append(hit + out * 0.004); normals.append(out)
        things.append(self._around((points, normals), 0.045, look, 'breast strap', closed=False))
        rings, head = [], self.tree
        poll, muzzle = Vector(horse.JOINTS['poll']), Vector(horse.JOINTS['muzzle'])
        along = (muzzle - poll).normalized()
        for share, tilt, wide in ((0.30, 0.0, 0.020), (0.74, 0.0, 0.022)):  # brow band, nose band
            c = poll + along * (muzzle - poll).length * share
            things.append(self._around(craft.around(head, c, (along + Vector((0, 0, tilt))).normalized(), count=40, off=0.003, reach=0.3), wide, look, 'bridle'))
        bits = []
        for s in (-1, 1):  # cheek pieces from behind the ears to the corners of the mouth, and the rings of the bit there
            line, out = [], Vector((s, 0, 0))
            for i in range(9):
                t = -0.02 + 0.84 * i / 8
                c = poll + along * (muzzle - poll).length * t + Vector((0, 0, -0.030 - 0.020 * math.sin(math.pi * t)))
                hit = head.ray_cast(c + out * 0.3, -out, 0.3)[0]
                if hit: line.append(hit + out * 0.004)
            things.append(self._around((line, [out] * len(line)), 0.020, look, 'bridle', closed=False))
            bits.append(line[-1] + out * 0.006)
            ring = [bits[-1] + Vector((0, 0.026 * math.cos(a), 0.026 * math.sin(a))) for a in [2 * math.pi * i / 20 for i in range(20)]]
            rings.append(craft.rope(ring, 0.0042, 'bit', metal, closed=True))
        for s in (-1, 1):
            disc = craft.lathe([(0.0, 0.010), (0.014, 0.008), (0.028, 0.004), (0.031, 0.0), (0.0, -0.003)], 'disc', metal, 24)
            i = min(range(len(points)), key=lambda i: abs(points[i].x - s * 0.17) + abs(points[i].y + 0.66))
            disc.data.transform(Matrix.Translation(points[i] + normals[i] * 0.005) @ normals[i].to_track_quat('Z', 'Y').to_matrix().to_4x4())
            rings.append(disc)
        self.p.put('horse', *things, *rings)
        self.worn += things
        self.p.simple(things[:1], 110, 'leather', 'body', reach=0.008, margin=0.010)  # the girth lies on the saddle cloth and goes with it
        self.p.simple(things[1:], 380, 'leather', self.strapped, reach=0.008, margin=0.010)
        self.p.simple(rings, 150, 'bronze', self.with_skin, reach=0.006, far=False)
        self.bits = bits

    def reins(self, look):
        """From the bit back to a knot on the withers, where they lie while he fights: shield and spear take both hands"""
        p, lie = self.p, self._outside()
        y = -0.63
        knot = lie.ray_cast(Vector((0, y, 2.2)), Vector((0, 0, -1)))[0] + Vector((0, 0, 0.014))
        for s, bit in zip((-1, 1), self.bits):
            line, count = [], 15
            for i in range(count + 1):
                t = i / count
                q = bit.lerp(knot, t) + Vector((s * 0.10 * math.sin(math.pi * t), 0, -0.13 * math.sin(math.pi * t ** 0.8)))
                if t < 0.97:
                    c = Vector((0, q.y, q.z))  # outside of cheek and neck
                    hit = lie.ray_cast(c + Vector((s * 0.5, 0, 0)), Vector((-s, 0, 0)), 0.5)[0]
                    if hit and q.x * s < hit.x * s + 0.009: q.x = hit.x + s * 0.009
                line.append(q)
            rope = craft.rope(line, 0.0052, 'rein', look)
            p.put('horse', rope)
            def on(q, w, start=line[0]):
                k = smoothly(0.10, 0.50, (q - start).length / (knot - start).length)
                return {'poll': 1 - k + 1e-4, 'neck': k + 1e-4}
            p.simple([rope], 60, 'leather', on, reach=0.006, far=False, alone=True)
        ball = craft.lathe([(0.0, 0.012), (0.010, 0.009), (0.014, 0.0), (0.009, -0.009), (0.0, -0.012)], 'rein knot', look, 16)
        p.put('horse', craft.move(ball, at=knot))
        p.simple([ball], 40, 'leather', 'neck', reach=0.006, far=False)


class Rider(Somebody):
    """Somebody who is seated on a horse before getting dressed"""
    def seat(self):
        for side, s in (('L', 1), ('R', -1)):
            human.turn(self.rig, f'upperleg01.{side}', (1, 0, 0), -50)
            human.turn(self.rig, f'upperleg01.{side}', (0, 1, 0), -s * 34)
            human.turn(self.rig, f'lowerleg01.{side}', (1, 0, 0), 64)
            human.turn(self.rig, f'lowerleg01.{side}', (0, 1, 0), s * 27)
            human.turn(self.rig, f'foot.{side}', (1, 0, 0), -13)
            human.turn(self.rig, f'foot.{side}', (0, 0, 1), s * 10)

    def mount(self, *look, **how):
        """Puts a horse under him"""
        hips = [v.co for v in self.body.data.vertices if abs(v.co.x) < 0.035]
        low = min(c.z for c in hips if abs(c.y - self.waist.y) < 0.10)
        self.horse = h = Mount(self, *look, **how)
        back = h.tree.ray_cast(Vector((0, SEAT, 3)), Vector((0, 0, -1)))[0].z + 0.008
        shift = Matrix.Translation((0, SEAT - self.waist.y, back - low))
        for t in (self.body, *self.balls): t.data.transform(shift)
        self.rig.data.transform(shift)
        self.measure()
        self.carried = [h.body]
        return h

    def tunic(self, look, long=0.30, flare=0.55, folds=9, trim=None, trim_team=0.5, team=1.0, made_of='wool', triangles=600, thick=0.006, name='skirt'):
        """The skirt of a seated man: cut as one for walking, it starts spread out above his thighs and falls onto them and the horse"""
        trunk = self._without_hands(arms=True)
        tree = craft.tree_of(trunk)
        w = self.waist + Vector((0, 0, -0.014))
        ring, _ = craft.around(tree, (0, w.y, w.z), (0, 0, 1), count=96, off=0.003)
        bpy.data.objects.remove(trunk)
        under = self.collider()
        solid = craft.tree_of(under)
        count, rows, k = len(ring), 20, self.seed
        b = bmesh.new()
        down = b.verts.layers.float.new('down')
        grid, cut = [], []
        for r in range(rows + 1):
            t = r / rows
            free = max(0.0, (t * long - 0.05) / (long - 0.05))
            line = []
            for i, q in enumerate(ring):
                out = Vector((q.x, q.y - w.y, 0))
                a = 2 * math.pi * i / count
                wide = 1 + flare * free + 0.10 * free * math.sin(a * folds + k)
                cut.append(Vector((out.x * wide, w.y + out.y * wide, q.z - long * t)))
                if free == 0: start = cut[-1] + out.normalized() * 0.004 * (t > 0)
                else:
                    far = out.length + 0.03 + (long * t - 0.05) * 0.93
                    start = Vector((0, w.y, 0)) + out.normalized() * far
                    start.z = q.z - 0.05 - (long * t - 0.05) * 0.25
                    hit = solid.ray_cast(Vector((start.x, start.y, 2.2)), Vector((0, 0, -1)), 2.0)[0]
                    if hit and abs(start.y) < 0.6: start.z = max(start.z, hit.z + 0.016) if hit.z < q.z + 0.05 else start.z
                v = b.verts.new(start)
                v[down] = t
                line.append(v)
            grid.append(line)
        for r in range(rows):
            for i in range(count): b.faces.new((grid[r][i], grid[r][(i + 1) % count], grid[r + 1][(i + 1) % count], grid[r + 1][i]))
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        cloth = craft.from_bmesh(b, name, look)
        if sum(f.normal.dot(f.center - w) for f in cloth.data.polygons) < 0: cloth.data.flip_normals()
        pins = cloth.vertex_groups.new(name='held')
        pins.add(range(count * (2 + int(0.035 / (long / rows)))), 1.0, 'REPLACE')
        craft.drape(cloth, under, frames=70, pin='held', stiff=12, gap=0.006, mass=0.35, rest=cut, bend=0.5)
        bpy.data.objects.remove(under)
        craft.modify(cloth, 'SMOOTH', factor=0.5, iterations=2)
        craft.modify(cloth, 'SUBSURF', levels=1)
        craft.settle(cloth)
        border = self._by_attribute(cloth, 'down', lambda x: x > 1 - trim[0], name + ' trim', trim[1]) if trim else None
        if border:
            for v, n in [(v, v.normal.copy()) for v in border.data.vertices]: v.co += n * 0.0045
            upper = self._by_attribute(cloth, 'down', lambda x: x < 1 - trim[0] + 0.012, name, look)
            sheets = [self.sheet(t, thick) for t in (upper, border)]
            bpy.data.objects.remove(upper)
        else: sheets = [self.sheet(cloth, thick)]
        for t in (cloth, border):
            if not t: continue
            craft.modify(t, 'SOLIDIFY', thickness=thick, offset=1)
            craft.settle(t)
            self.put('skirt', t)
        self.worn.append(cloth)
        self.simple([cloth], triangles, made_of, 'body', team=team, shape=sheets[:1])
        if border: self.simple([border], triangles // 3, made_of, 'body', team=trim_team, reach=0.018, shape=sheets[1:], margin=0.007)
        return cloth

    def trousers(self, look, made_of='wool', team=1.0, triangles=700, loose=0.016, thick=0.005):
        """Wide at the thigh, gathered at the ankle; cut from his legs as he sits, and then let fall"""
        b = bmesh.new()
        b.from_mesh(self.body.data)
        b.faces.ensure_lookup_table()
        bmesh.ops.delete(b, geom=[f for f in b.faces if not self.bone_of[f.index].startswith(('hips', 'leg', 'shin', 'foot'))], context='FACES')
        from wardrobe import cut
        cut(b, self.waist + Vector((0, 0, -0.010)), (0, 0, 1))
        for s in 'RL':
            c = self.at('foot.' + s)
            cut(b, c + Vector((0, 0, 0.030)), (0, 0, -1), lambda q, k=c.x: abs(q.x - k) < 0.15)
        bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context='VERTS')
        b.normal_update()
        ends = [self.at('foot.' + s).z + 0.03 for s in 'RL']
        for v, n in [(v, v.normal.copy()) for v in b.verts]:
            k = smoothly(0.0, 0.07, v.co.z - ends[0]) * (1 - 0.8 * smoothly(self.waist.z - 0.07, self.waist.z - 0.02, v.co.z))
            v.co += n * (0.009 + loose * k)
        thing = craft.from_bmesh(b, 'trousers')
        thing.data.materials.clear()
        thing.data.materials.append(look)
        craft.modify(thing, 'SMOOTH', factor=0.6, iterations=5)
        craft.settle(thing)
        craft.evenly(thing)
        pins = thing.vertex_groups.new(name='held')
        pins.add([v.index for v in thing.data.vertices if v.co.z > self.waist.z - 0.05 or v.co.z < ends[0] + 0.012], 1.0, 'REPLACE')
        under = self.collider()
        craft.drape(thing, under, frames=30, pin='held', stiff=6, gap=0.006, shrink=-0.06, mass=0.25, itself=0.004, bend=0.3)
        bpy.data.objects.remove(under)
        craft.modify(thing, 'SMOOTH', factor=0.5, iterations=2)
        craft.modify(thing, 'SUBSURF', levels=1)
        craft.settle(thing)
        sheet = self.sheet(thing, thick)
        craft.modify(thing, 'SOLIDIFY', thickness=thick, offset=1)
        craft.settle(thing)
        self.put('trousers', thing)
        self.worn.append(thing)
        self.dressed_legs = True
        self.simple([thing], triangles, made_of, 'body', team=team, shape=[sheet])
        return thing
