"""
Horse and rider as one: the bones the game gets, one armature for both with inverse kinematics for eight limbs, and their actions. For every unit that rides a horse.
The rider's hands, knees and feet are held in the frame of the horse's trunk, so whatever it does carries them along; his trunk gives way the other way, as a rider's does.
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Quaternion, Vector
import craft
import horse_gaits as gaits
import horse_rig
import human
import materials as M
import rig as rigging
from rig import _against, _pole_angle, curves, spot

RIDER = {'hips': ('body', 'spine05'), 'torso': ('hips', 'spine04'), 'head': ('torso', 'neck02'),
         **{b + s: ((p if p in ('torso', 'hips') else p + s), f'{j}.{s}') for s in 'RL' for b, p, j in (
             ('arm', 'torso', 'upperarm01'), ('fore', 'arm', 'lowerarm01'), ('hand', 'fore', 'wrist'), ('leg', 'hips', 'upperleg01'), ('shin', 'leg', 'lowerleg01'))}}
EXTRA = {'cloak': 'torso'}


def install():
    """From now on the studio knows the bones of horse and rider, 30 and 14"""
    rigging.LOOSE.clear()
    rigging.BONES.clear()
    rigging.BONES.update({b: (parent, None) for b, (parent, _, _) in horse_rig.bones().items()})
    rigging.BONES.update(RIDER)
    rigging.BONES.update({b: (parent, None) for b, parent in EXTRA.items()})
    materials()
    rigging._MERGED = tuple((part, 'shin' if bone == 'foot' else bone) for part, bone in rigging._MERGED if bone != 'hair')


def materials():
    """What the game knows besides the kinds of matter.py: a horse's coat is glossier than leather and, unlike fur, not tinted with the hair of whoever wears it"""
    import export
    import matter
    matter.KINDS.setdefault('coat', (0.60, False, None))
    export.SORTS.update(coat=2, wet=2, boots=2, silk=0)


def backed(low, look, deep):
    """The same shape a little smaller, in the colour of the hair, for the bake to hit between strands"""
    import maps
    out = maps.duplicate([low], 'hair backing')
    for v, n in [(v, v.normal.copy()) for v in out.data.vertices]: v.co -= n * deep
    out.data.materials.clear()
    out.data.materials.append(look)
    return out


def folded(pieces):
    """Garments know of feet; those of riders are one with the shin"""
    def of(b): return b.replace('foot', 'shin')
    def fold(w):
        out = {}
        for b, x in w.items(): out[of(b)] = out.get(of(b), 0) + x
        return out
    for p in pieces:
        if isinstance(p.on, str): p.on = of(p.on)
        elif p.on: p.on = (lambda q, w, on=p.on: fold(on(q, w)))
    return pieces


def pieces(h, body=5300, mane=520, tail=420):
    """Low meshes of the horse itself, for unit.py"""
    from unit import Piece
    import maps
    on = coat_weights(h.body)
    poll, knee, hock = h.at('poll'), h.at('foreShinL').z, h.at('hindShinL').z
    low = maps.duplicate([h.body], 'low horse')
    craft.modify(low, 'DECIMATE', ratio=0.10)
    craft.settle(low)
    for a in [a.name for a in low.data.color_attributes]: low.data.color_attributes.remove(low.data.color_attributes[a])
    ear = h.at('ears').z - 0.01
    regions = [(lambda p: p.z > ear and p.y < poll.y + 0.06, 260), (lambda p: p.y < poll.y and p.z > poll.z - 0.42 * h.size, 1000), (lambda p: p.z < 0.55 * h.size, 1000), (lambda p: p.z < 0.80 * h.size, 320), (lambda p: True, body - 2580)]
    out = [Piece(maps.thin(low, body, regions), [h.body], 'coat', on, reach=0.016)]
    out.append(Piece(maps.thin(maps.duplicate(h.parts['eyes'], 'low horse eyes'), 110), list(h.parts['eyes']), 'wet', 'poll', far=False, reach=0.004))
    hair = h.to_bake()
    out[0].tall = hair.pop('coat')
    within = M.plain(f'between the hair {h.hair["hair"]}', tuple(0.6 * c for c in h.hair['hair']), 0.9)
    bend = h.at('tail2')
    def hangs(p, w=None):
        k = max(0.0, min(1.0, 0.5 + (bend.z + 0.05 - p.z) / 0.30))
        return {'tail': 1 - k, 'tail2': k}
    for kind, things in hair.items():
        lot = h.groom()[kind]
        n = {'mane': mane, 'tail': tail, 'forelock': mane // 3}[kind]
        loose = ends(lot, {'mane': 20, 'tail': 16, 'forelock': 5}[kind], {'mane': 0.030, 'tail': 0.040, 'forelock': 0.024}[kind] * h.size) if lot.guides else None
        low = _closed(lot, n - (maps.count(loose) if loose else 0), kind, h.size)
        backing = backed(low, within, 0.010)  # or what shows between the strands would be nothing
        if loose: low = craft.join([low, loose], 'low ' + kind)
        out.append(Piece(low, [*things, backing], 'coat', hangs if kind == 'tail' else on, reach=0.040))
    return out


def _closed(lot, triangles, kind, size, skin=None):
    """One closed form around the strands, without their thin ends. [skin]: what they grow on, lifted, where nothing of it may show between them"""
    import maps
    shape = lot.bands(1500, 0.020 * size, seed=4, upto=0.80 if lot.guides else 1.0)
    if skin: shape = craft.join([shape, skin], 'closed')
    craft.modify(shape, 'SOLIDIFY', thickness=0.010 * size, offset=0)
    craft.modify(shape, 'REMESH', mode='VOXEL', voxel_size=0.0095 * size)
    craft.modify(shape, 'SMOOTH', factor=0.5, iterations=10)
    craft.settle(shape)
    b = bmesh.new()
    b.from_mesh(shape.data)
    left, islands = set(b.verts), []
    while left:
        stack, island = [left.pop()], []
        while stack:
            v = stack.pop()
            island.append(v)
            for e in v.link_edges:
                o = e.other_vert(v)
                if o in left:
                    left.discard(o)
                    stack.append(o)
        islands.append(island)
    most = max(len(i) for i in islands)
    bmesh.ops.delete(b, geom=[v for i in islands if len(i) < most * 0.25 for v in i], context='VERTS')
    b.to_mesh(shape.data)
    b.free()
    shape.name = 'low ' + kind
    return maps.thin(shape, max(80, triangles))


def ends(lot, count, wide):
    """Some locks for themselves, tapered to a point: they stand out of the closed form beneath and make its outline that of hair"""
    guides, outs = lot.guides
    b = bmesh.new()
    for i in [round((k + 0.5) / count * len(guides) - 0.5) for k in range(count)]:
        g, o = guides[i], outs[i]
        steps = [round(q * (len(g) - 1)) for q in (0.22, 0.45, 0.66, 0.84, 1.0)]
        rows = []
        for j, q in enumerate(steps):
            way, up = Vector(g[min(q + 1, len(g) - 1)] - g[max(q - 1, 0)]).normalized(), Vector(o[q])
            x = way.cross(up).normalized() * wide * 0.5 * (0.75, 1.0, 0.85, 0.55, 0.0)[j]
            p = Vector(g[q]) + up * (0.010 + 0.006 * (i % 3))
            rows.append([b.verts.new(p)] if j == 4 else [b.verts.new(p - x), b.verts.new(p + x)])
        for r, t in zip(rows, rows[1:]):
            f = b.faces.new((r[0], r[1], t[1], t[0]) if len(t) == 2 else (r[0], r[1], t[0]))
            f.normal_update()
            if f.normal.dot(Vector(o[steps[1]])) < 0: f.normal_flip()
    return craft.from_bmesh(b, 'locks of ' + lot.kind)


def _horse(): return next(o for o in bpy.data.objects if o.type == 'ARMATURE' and o.name.startswith(('horse rig', 'rig')))


def joints(full):
    bones = _horse().data.bones
    at = {b: bones[b].head_local.copy() for b in horse_rig.bones()}
    at.update({b: human.at(full, j) for b, (_, j) in RIDER.items()})
    at['cloak'] = human.at(full, 'neck01') + Vector((0, 0.085, -0.10))
    at.update({b: Vector(places(full)[0]) for b, (_, places) in rigging.LOOSE.items()})  # a string and an arrow, see mounted_archer.py
    return at


def coat_weights(body, count=3):
    """Function (place, usual weights) → the weights of the horse's coat there"""
    from mathutils.kdtree import KDTree
    names = {g.index: g.name for g in body.vertex_groups}
    points = body.data.vertices
    step = max(1, len(points) // 120000)
    kd = KDTree(len(range(0, len(points), step)))
    for i in range(0, len(points), step): kd.insert(points[i].co, i)
    kd.balance()
    def on(p, w=None):
        out = {}
        for _, i, d in kd.find_n(p, count):
            for g in points[i].groups:
                if g.weight > 0.01: out[names[g.group]] = out.get(names[g.group], 0) + g.weight / (d + 0.003)
        total = sum(out.values())
        return {b: x / total for b, x in out.items()}
    return on


def armature(full):
    """The horse's armature with the rider on it"""
    rig, joint = _horse(), joints(full)
    for o in [o for o in bpy.data.objects if o.type == 'MESH']: bpy.data.objects.remove(o)  # or every pose would bend half a million points
    rig.name = 'rig'
    for b in rig.data.bones: b.inherit_scale = 'FULL'
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    ends = {'hips': joint['torso'], 'torso': joint['head'], 'head': joint['head'] + Vector((0, 0, 0.2)), 'cloak': joint['cloak'] + Vector((0, 0.10, -0.45))}
    for s in 'RL':
        ends.update({'arm' + s: joint['fore' + s], 'fore' + s: joint['hand' + s], 'hand' + s: human.at(full, f'finger3-1.{s}'), 'leg' + s: joint['shin' + s], 'shin' + s: human.at(full, 'foot.' + s)})
    bpy.ops.object.mode_set(mode='EDIT')
    bones = rig.data.edit_bones
    ends.update({b: Vector(places(full)[1]) for b, (_, places) in rigging.LOOSE.items()})
    for b in [*RIDER, *EXTRA, *rigging.LOOSE]:
        e = bones.new(b)
        e.head, e.tail = joint[b], ends[b]
        e.parent = bones[rigging.BONES[b][0]]
    for s in 'RL':
        e, like = bones.new('hand.ik.' + s), bones['hand' + s]
        e.head, e.tail, e.roll, e.use_deform, e.parent = like.head, like.tail, like.roll, False, bones['body']
        e = bones.new('heel.' + s)
        e.head, e.tail, e.use_deform, e.parent = ends['shin' + s], ends['shin' + s] + Vector((0, -0.10, 0)), False, bones['body']
        for name, joint_, far in (('elbow.', 'fore', Vector((0.10 if s == 'L' else -0.10, 0.45, -0.10))), ('rknee.', 'shin', Vector((0.25 if s == 'L' else -0.25, -0.5, 0.10)))):
            e = bones.new(name + s)
            e.head = joint[joint_ + s] + far
            e.tail, e.use_deform, e.parent = e.head + Vector((0, 0, 0.08)), False, bones['body']
    bpy.ops.object.mode_set(mode='POSE')
    for s in 'RL':
        for upper, lower, control, pole in (('arm', 'fore', 'hand.ik.', 'elbow.'), ('leg', 'shin', 'heel.', 'rknee.')):
            c = rig.pose.bones[lower + s].constraints.new('IK')
            c.target, c.subtarget, c.pole_target, c.pole_subtarget, c.chain_count = rig, control + s, rig, pole + s, 2
            c.pole_angle = _pole_angle(rig, upper + s, lower + s, pole + s)
        c = rig.pose.bones['hand' + s].constraints.new('COPY_ROTATION')
        c.target, c.subtarget = rig, 'hand.ik.' + s
    for b in rig.pose.bones: b.rotation_mode = 'QUATERNION'
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()
    return rig


class Poser(rigging.Poser):
    """Hands are placed as for people on foot, (aside, up, ahead) in metres, but in the frame of the horse's trunk as it is at rest; lengths count from the seat: see `hand`"""
    def __init__(self, rig, grips):
        super().__init__(rig, grips)
        self.horse = horse_rig.Poser(rig)
        self.seat = rig.data.bones['hips'].head_local.copy()
        self.size = rig.get('size', 1.0)
        self.rolled = {}  # how far each hand is turned around what it holds

    CONTROLS = ('hips', 'torso', 'head', 'cloak', *(c + s for s in 'RL' for c in ('hand.ik.', 'elbow.', 'heel.', 'rknee.')))

    def _whole(self, bone):
        turn = super()._whole(bone)
        return super()._whole('body').inverted() @ turn if bone != 'body' else turn

    def whole(self, bone): return super()._whole(bone)

    def rider(self, lean=0.0, twist=0.0, tilt=0.0, up=0.0, ahead=0.0, look=(0, 0, 0), trunk=(0, 0, 0), cloak=(0, 0, 0)):
        """[lean]: of the whole man ahead from the hips, [up]: out of the seat, [trunk]: bend of the back on top of that"""
        self._turned('hips', lean * 0.6, twist * 0.3, tilt)
        self._turned('torso', lean * 0.4 + trunk[0], twist * 0.7 + trunk[1], trunk[2])
        self._turned('head', *look)
        self._turned('cloak', *cloak)
        self.p['hips'].location = self.rig.data.bones['hips'].matrix_local.to_3x3().inverted() @ Vector((0, -ahead, up))
        for s, k in (('L', 1), ('R', -1)): self.p['heel.' + s].location = self.rig.data.bones['heel.' + s].matrix_local.to_3x3().inverted() @ Vector((k * self.opened, 0, 0))

    opened = 0.0  # metres the heels are away from the barrel, more than in the seat he was made in

    def arm(self, side, at, shaft=None, knuckles=None, pole=None, wrist=None):
        """
        [at]: aside, up and ahead of the seat. Of [shaft] and [knuckles] one can be left open: a spear may roll in the air, a shield may hang aslant, and a wrist takes what it can do best, as near as may be to what it did before
        """
        s = self.seat
        at, pole = (at[0], s.z + at[1], -s.y + at[2]), pole or ((0.35 if side == 'L' else -0.35), -0.25, -0.35)
        if wrist is None and (shaft is None or knuckles is None):
            self.hand(side, at, shaft or (0, 1, 0), knuckles or (1 if side == 'L' else -1, 0, 0), pole)
            fore, (s0, k0), first = self._whole('fore' + side).inverted(), self.grips[side], self.short.pop(side, 0)
            rest = Matrix((s0, k0, s0.cross(k0)))
            fixed = rigging.spot(*(shaft or knuckles)).normalized()
            near = Vector((0, 0, 1)) if shaft is None else Vector((1 if side == 'L' else -1, 0, 0))  # thumb up, back of the hand outwards
            near = (near - fixed * near.dot(fixed)).normalized()
            best = None
            before = self.rolled.get(side)
            for degrees in range(-100, 101, 4):
                other = Matrix.Rotation(math.radians(degrees), 3, fixed) @ near
                a, b = (fixed, other) if knuckles is None else (other, fixed)
                turn = Matrix((a, b, a.cross(b))).transposed() @ rest
                cost = self.wrists[side].possible(fore @ turn)[1] + 0.02 * abs(degrees) + (0.10 * abs(degrees - before) if before is not None else 0)
                if best is None or cost < best[0]: best = (cost, degrees, a, b)
            _, self.rolled[side], a, b = best
            shaft, knuckles = ((v.x, v.z, -v.y) for v in (a, b))
        self.hand(side, at, shaft, knuckles, pole, wrist)

    def key(self, frame, late={}):
        for c in self.CONTROLS:
            b = self.p[c]
            at = frame + late.get(c, 0)
            b.keyframe_insert('location', frame=at)
            b.keyframe_insert('rotation_quaternion', frame=at)
        self.horse.key(frame)
        for bone, constraint, _ in self.pulls.values(): self.p[bone].constraints[constraint].keyframe_insert('influence', frame=frame)


def action(rig, name, seconds, keys, fps=30, cyclic=True, late=None, sharp=()):
    """As rig.action, for both"""
    late = {'cloak': 3, **(late or {})}
    rig.animation_data_create()
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    rig.animation_data.action = act
    poser, last = rigging.action.poser, {}
    poser.rolled = {}
    for second, pose in keys:
        poser.reset()
        poser.short = {}
        pose(poser)
        for side, degrees in poser.short.items():
            if degrees > 14: print(f'{name} at {second:.2f}: the {side} wrist falls {degrees:.0f} degrees short')
        for b in rig.pose.bones:
            q = b.rotation_quaternion
            if b.name in last and last[b.name].dot(q) < 0: b.rotation_quaternion = -q
            last[b.name] = b.rotation_quaternion.copy()
        poser.key(second * fps, late if 0 < second < seconds else {})
    for curve in curves(act):
        for k in curve.keyframe_points:
            if curve.data_path.endswith('.influence'):
                k.interpolation = 'CONSTANT'
                continue
            k.interpolation, k.handle_left_type, k.handle_right_type = 'BEZIER', 'AUTO_CLAMPED', 'AUTO_CLAMPED'
            if any(a * fps - 0.1 <= k.co.x < b * fps - 0.1 for a, b in sharp): k.interpolation, k.easing = 'QUAD', 'EASE_IN'
        if cyclic: curve.modifiers.new('CYCLES')
        curve.update()
    act['seconds'] = seconds
    return act


AXES = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))  # of the game: x left, y up, z ahead


def sampled(rig, act, fps=30, step=2):
    """[(second, {bone: (turn against the parent in axes of the game, shift)})]. Gaits are taken at 24 even moments, see GaitSkeleton.kt."""
    scene, poser = bpy.context.scene, rigging.action.poser
    rig.animation_data.action = act
    if hasattr(rig.animation_data, 'action_slot') and act.slots: rig.animation_data.action_slot = act.slots[0]
    last = act['seconds'] * fps
    frames = [last * i / 24 for i in range(25)] if act.name.startswith('gait') else [*range(0, round(last), step), last]
    out = []
    moving = ('hips', *EXTRA, *rigging.LOOSE)
    for frame in frames:
        scene.frame_set(int(frame), subframe=frame % 1)
        bpy.context.view_layer.update()
        turns = {b: poser.whole(b) for b in rigging.BONES}
        rigging.unlock(rig, turns)
        for s, w in poser.wrists.items():
            turns['hand' + s] = turns['fore' + s] @ w.possible(turns['fore' + s].inverted() @ turns['hand' + s])[0]
            parts = w.apart(turns['fore' + s].inverted() @ turns['hand' + s])
            turns['fore' + s] = turns['fore' + s] @ Matrix.Rotation(math.radians(parts[2] * rigging.FOREARM), 3, w.along)
        row = {}
        for b, (parent, _) in rigging.BONES.items():
            local = turns[parent].inverted() @ turns[b] if parent else turns[b]
            q = (AXES @ local @ AXES.transposed()).to_quaternion()
            shift = None
            if b == 'body': shift = tuple(AXES @ (rig.pose.bones[b].matrix.translation - rig.data.bones[b].head_local))
            elif b in moving:
                _, moved = _against(rig, b, parent)
                shift = tuple(AXES @ moved)
            row[b] = ((q.x, q.y, q.z, q.w), shift)
        out.append((frame / fps, row))
    return out


# --- Going. The horse's part is that of horse_gaits.py; the rider's is his way to stay with it.

def _ride(p, gait, t, stirrups):
    b = gaits.pose(p.horse, gait, t)
    a, size = 2 * math.pi * t, p.size
    if gait == 'walk': return dict(lean=1.5 - 0.7 * b['pitch'] + 1.2 * math.sin(2 * a), tilt=-0.7 * b['roll'] + 1.2 * math.sin(a), twist=2.0 * math.sin(a), ahead=0.010 * math.sin(2 * a), up=0.002), 2.0 * math.sin(2 * a + 1)
    if gait == 'trot':
        if stirrups:  # rises with one diagonal, sits with the other
            rise = max(0.0, math.sin(a + 0.5))
            return dict(lean=9 + 9 * rise, up=0.095 * rise, ahead=0.060 * rise), 3 * math.cos(2 * a)
        bump = math.cos(2 * a - 3.4)
        return dict(lean=5 + 2.5 * bump, up=0.010 + 0.012 * bump, trunk=(-2.0 * math.cos(2 * a - 2.6), 0, 0)), 4 * math.cos(2 * a - 2.2)
    big = gait == 'gallop'
    swing = math.sin(a - 1.0)
    lean = (40 if stirrups else 33) if big else 16
    return dict(lean=lean - 0.75 * b['pitch'], up=(0.070 if stirrups and big else 0.010) + 0.010 * swing, ahead=0.030 * swing + (0.03 if big else 0), trunk=(-lean * 0.25 + 2 * swing, 0, 0)), (7 if big else 5) * math.sin(a + 0.4)


def going(rig, gait, arms, stirrups=False, keys=24, name=None, fps=30):
    """[arms]: function (poser, phase, jolt, gait) that sets both arms"""
    g = gaits.GAITS[gait]
    def key(i):
        def pose(p):
            how, jolt = _ride(p, gait, i / keys, stirrups)
            look = -how['lean'] * 0.80 - how.get('trunk', (0, 0, 0))[0] * 0.6
            flow = {'walk': 4, 'trot': 16, 'canter': 34, 'gallop': 58}[gait]
            p.rider(**how, look=(look, 0, 0), cloak=(flow - how['lean'] * 0.8 + 1.4 * jolt, 0, 4 * math.sin(2 * math.pi * i / keys)))
            arms(p, i / keys, jolt, gait)
        return pose
    return action(rig, name or 'gait ' + gait, g['seconds'], [(g['seconds'] * i / keys, key(i)) for i in range(keys + 1)], fps, late={})


# --- Standing

def stand(p, t=0.0, nod=0.0, look=0.0, ears=0.0, swish=0.0, rest=None, breath=0.0, shift=0.0):
    """A horse that stands. [nod]: head down, [rest]: 'L' or 'R' hind leg relieved, its hoof on the toe, [swish]: of the tail, [shift]: weight to one side"""
    h = p.horse
    h.shift(up=-0.004 - 0.016 * (rest is not None), aside=0.014 * shift)
    h.turn('body', lean=0.8 * shift)
    h.turn('croup', lean={None: 0, 'L': 3.0, 'R': -3.0}[rest], left={None: 0, 'L': -1.0, 'R': 1.0}[rest])
    h.turn('neck', down=2 + 0.55 * nod, left=0.5 * look)
    h.turn('neck2', down=1 + 0.35 * nod, left=0.4 * look)
    h.turn('poll', down=3 + 0.10 * nod, left=0.4 * look)
    h.turn('ears', down=ears)
    h.turn('tail', down=4, left=0.5 * swish)
    h.turn('tail2', down=2, left=swish)
    for leg in ('fore', 'hind'):
        for side in 'LR':
            if leg == 'hind' and side == rest: h.leg(leg, side, ahead=0.10, up=0.044, hoof=28, pastern=6, cannon=-4)
            else: h.leg(leg, side, ahead={'foreL': 0.03, 'foreR': -0.02, 'hindL': 0.04, 'hindR': -0.03}[leg + side])
