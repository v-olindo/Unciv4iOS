"""
The skeleton of the horse as an armature to animate with. Every joint that is seen to bend has a bone: shoulder blade, shoulder, elbow, knee, fetlock and hoof in front,
hip, stifle, hock, fetlock and hoof behind, two for the neck, head, ears, loins and two for the tail.
For each leg there are two controls: `hoof.` stands where the hoof does and turns as it turns, `knee.` is where knee or hock is. What lies above follows by inverse kinematics.
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Matrix, Vector

# bone: (parent, head, tail); those of legs and the blade for the left side. Read off the sculpt from the side and from ahead, in the stance the sculptor gave her.
SPINE = {
    'body': (None, (0, -0.05, 1.27), (0, -0.66, 1.29)),
    'croup': ('body', (0, -0.02, 1.33), (0, 0.42, 1.37)),
    'neck': ('body', (0, -0.74, 1.27), (0, -0.97, 1.53)),
    'neck2': ('neck', (0, -0.97, 1.53), (0, -1.20, 1.755)),
    'poll': ('neck2', (0, -1.20, 1.755), (0, -1.58, 1.46)),
    'ears': ('poll', (0, -1.245, 1.845), (0, -1.26, 1.99)),
    'tail': ('croup', (0, 0.44, 1.42), (0, 0.585, 1.29)),
    'tail2': ('tail', (0, 0.585, 1.29), (0, 0.62, 0.90)),
}
LEGS = {
    'foreBlade': ('body', (0.075, -0.62, 1.43), (0.135, -0.90, 1.11)),
    'foreLeg': ('foreBlade', (0.135, -0.90, 1.11), (0.135, -0.695, 0.915)),
    'foreArm': ('foreLeg', (0.135, -0.695, 0.915), (0.118, -0.645, 0.505)),
    'foreShin': ('foreArm', (0.118, -0.645, 0.505), (0.100, -0.568, 0.200)),
    'foreFoot': ('foreShin', (0.100, -0.568, 0.200), (0.100, -0.605, 0.105)),
    'foreHoof': ('foreFoot', (0.100, -0.605, 0.105), (0.100, -0.690, 0.028)),
    'hindLeg': ('croup', (0.115, 0.345, 1.185), (0.165, 0.160, 0.925)),
    'hindGaskin': ('hindLeg', (0.165, 0.160, 0.925), (0.110, 0.375, 0.530)),
    'hindShin': ('hindGaskin', (0.110, 0.375, 0.530), (0.103, 0.322, 0.178)),
    'hindFoot': ('hindShin', (0.103, 0.322, 0.178), (0.105, 0.272, 0.095)),
    'hindHoof': ('hindFoot', (0.105, 0.272, 0.095), (0.105, 0.155, 0.022)),
}
FLOOR = 0.024  # where the sculpt's soles are
# The stance in which a horse is judged: cannons upright, the hoof under the shoulder blade, the hock under the point of the buttock. (ahead, up) each joint is moved by, from the ground to the knee.
SQUARE = {'fore': 0.105, 'hind': -0.100}


def _mirror(p, s): return Vector((p[0] * s, p[1], p[2]))


def bones():
    out = {b: (p, Vector(h), Vector(t)) for b, (p, h, t) in SPINE.items()}
    for side, s in (('L', 1), ('R', -1)):
        for b, (p, h, t) in LEGS.items(): out[b + side] = (p if p in SPINE else p + side, _mirror(h, s), _mirror(t, s))
    return out


def armature(name='horse rig', at=None):
    """[at]: bones as bones() gives them, moved by whoever builds a horse of other proportions"""
    at = at or bones()
    data = bpy.data.armatures.new(name)
    rig = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    for b, (parent, head, tail) in at.items():
        e = data.edit_bones.new(b)
        e.head, e.tail = head, tail
        e.align_roll(Vector((1, 0, 0)))  # so that bending is a turn around one axis of the bone
        if parent: e.parent = data.edit_bones[parent]
    def control(name, like, head, tail):
        e = data.edit_bones.new(name)
        e.head, e.tail, e.use_deform = head, tail, False
        e.align_roll(Vector((1, 0, 0)))
        return e
    for side in 'LR':
        for leg, upper in (('fore', 'foreArm'), ('hind', 'hindGaskin')):
            _, head, tail = at[f'{leg}Hoof{side}']
            control(f'hoof.{leg}{side}', None, head, tail)
            knee = at[f'{leg}Shin{side}'][1]
            control(f'knee.{leg}{side}', None, knee, knee + Vector((0, 0, 0.09)))
            pastern = at[f'{leg}Foot{side}']
            e = control(f'fetlock.{leg}{side}', None, pastern[1], pastern[2])
            way = Vector((0, 0.7 if leg == 'fore' else -0.7, 0))  # elbows look back, stifles ahead
            joint = at[upper + side][1]
            control(f'pole.{leg}{side}', None, joint + way, joint + way + Vector((0, 0, 0.09)))
    bpy.ops.object.mode_set(mode='POSE')
    from rig import _pole_angle
    for side in 'LR':
        for leg, (upper, lower) in {'fore': ('foreLeg', 'foreArm'), 'hind': ('hindLeg', 'hindGaskin')}.items():
            c = rig.pose.bones[lower + side].constraints.new('IK')
            c.target, c.subtarget, c.pole_target, c.pole_subtarget, c.chain_count = rig, f'knee.{leg}{side}', rig, f'pole.{leg}{side}', 2
            c.pole_angle = _pole_angle(rig, upper + side, lower + side, f'pole.{leg}{side}')
            for bone, target in ((f'{leg}Shin{side}', f'fetlock.{leg}{side}'), (f'{leg}Foot{side}', f'hoof.{leg}{side}')):
                c = rig.pose.bones[bone].constraints.new('DAMPED_TRACK')
                c.target, c.subtarget, c.track_axis = rig, target, 'TRACK_Y'
            c = rig.pose.bones[f'{leg}Hoof{side}'].constraints.new('COPY_ROTATION')
            c.target, c.subtarget = rig, f'hoof.{leg}{side}'
    for b in rig.pose.bones: b.rotation_mode = 'QUATERNION'
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()
    return rig


class Poser:
    """One moment of a horse. Lengths in metres, ahead is along the way it looks; angles in degrees."""
    CONTROLS = tuple(f'{c}.{leg}{side}' for c in ('hoof', 'knee', 'fetlock', 'pole') for leg in ('fore', 'hind') for side in 'LR')
    TURNED = ('body', 'croup', 'neck', 'neck2', 'poll', 'ears', 'tail', 'tail2', 'foreBladeL', 'foreBladeR')

    def __init__(self, rig):
        self.size = rig.get('size', 1.0)  # lengths are those of the sculpt, whatever the size of this horse
        self.rig, self.p, self.rest = rig, rig.pose.bones, {b.name: b.matrix_local.copy() for b in rig.data.bones}
        self.spot = {b.name: b.head_local.copy() for b in rig.data.bones}
        self.turned = [*self.TURNED, *(b for b in ('trunk', 'trunkTip', 'earL', 'earR') if b in rig.data.bones)]  # an elephant has more to move

    def reset(self):
        for b in self.p: b.matrix_basis = Matrix.Identity(4)

    def turn(self, bone, down=0.0, left=0.0, lean=0.0):
        """Around the axes of the scene, on top of what it hangs on: [down]: its front goes down, [left]: it looks to the left, [lean]: its top goes to the left"""
        rest = self.rest[bone].to_3x3()
        m = Matrix.Rotation(math.radians(left), 3, 'Z') @ Matrix.Rotation(math.radians(down), 3, 'X') @ Matrix.Rotation(math.radians(lean), 3, 'Y')
        self.p[bone].rotation_quaternion = (rest.inverted() @ m @ rest).to_quaternion()

    def shift(self, up=0.0, ahead=0.0, aside=0.0):
        self.p['body'].location = self.rest['body'].to_3x3().inverted() @ Vector((aside, -ahead, up)) * self.size

    def _put(self, control, at, down=0.0):
        rest = self.rest[control]
        m = Matrix.Translation(at) @ (Matrix.Rotation(math.radians(down), 3, 'X') @ rest.to_3x3()).to_4x4()
        basis = rest.inverted() @ m
        self.p[control].location, self.p[control].rotation_quaternion = basis.to_translation(), basis.to_quaternion()

    def leg(self, leg, side, ahead=0.0, up=0.0, hoof=0.0, pastern=0.0, cannon=0.0, aside=0.0):
        """
        [ahead], [up]: of the hoof from where it stands at rest. [hoof]: how far it is folded back. [pastern], [cannon]: against how they stand at rest; for both, more means the lower end goes back.
        """
        n = leg + side
        joint, fetlock, knee = (self.spot[b] for b in (f'{leg}Hoof{side}', f'{leg}Foot{side}', f'{leg}Shin{side}'))
        at = joint + Vector((aside * (1 if side == 'L' else -1), -ahead, up)) * self.size
        turned = lambda v, a: Matrix.Rotation(math.radians(a), 3, 'X') @ v
        ankle = at + turned(fetlock - joint, pastern)
        above = ankle + turned(knee - fetlock, cannon)
        self._put('hoof.' + n, at, hoof)
        self._put('fetlock.' + n, ankle, pastern)
        self._put('knee.' + n, above)
        self._put('pole.' + n, self.spot['pole.' + n] + Vector((0, (above - knee).y * 0.5, 0)))

    def key(self, frame):
        for c in (*self.CONTROLS, *self.turned):
            if c in self.CONTROLS or c == 'body': self.p[c].keyframe_insert('location', frame=frame)
            self.p[c].keyframe_insert('rotation_quaternion', frame=frame)


def _weight(cage, rig, legs=(0.66, 0.98), throat=(-1.05, -0.80)):
    """Blender's heat weights, of which each point keeps its two strongest, as the game has no more; the hooves are horn and do not bend"""
    bpy.ops.object.select_all(action='DESELECT')
    cage.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    _slid(cage, legs, throat)


def _slid(cage, legs, throat):
    """Skin slides over hip, shoulder and ribs: there each point moves with what lies a hand's breadth around it, or a thigh would turn under the coat like a disc. Below elbow and stifle joints stay crisp."""
    import numpy as np
    mesh, groups = cage.data, cage.vertex_groups
    w = np.zeros((len(mesh.vertices), len(groups)), np.float32)
    for v in mesh.vertices:
        for g in v.groups: w[v.index, g.group] = g.weight
    w /= np.maximum(w.sum(1, keepdims=True), 1e-6)
    e = np.empty(len(mesh.edges) * 2, np.int32)
    mesh.edges.foreach_get('vertices', e)
    e = e.reshape(-1, 2)
    p = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get('co', p)
    y, z = p.reshape(-1, 3)[:, 1:].T
    def ramp(a, b, x): return np.clip((x - a) / (b - a), 0, 1)
    soft = ramp(*legs, z) * ramp(*throat, y)  # not legs, head and throat
    count = np.maximum(np.bincount(e.ravel(), minlength=len(w)), 1)[:, None]
    k = (0.5 * soft)[:, None]
    for _ in range(110):
        total = np.stack([np.bincount(e[:, 0], w[e[:, 1], j], len(w)) + np.bincount(e[:, 1], w[e[:, 0], j], len(w)) for j in range(w.shape[1])], 1)
        w = w * (1 - k) + total / count * k
    for g in groups: g.remove(range(len(mesh.vertices)))
    for i, row in enumerate(w):
        for j in np.nonzero(row > 0.004)[0]: groups[int(j)].add((i,), float(row[j]), 'REPLACE')


def bind(high, cage, rig, mend=None, **how):
    """The cage gets its weights from the bones, the high body its weights from the cage; [mend]: what another animal changes in between"""
    _weight(cage, rig, **how)
    if mend: mend(cage)
    names = [g.name for g in cage.vertex_groups]
    m = high.modifiers.new('weights', 'DATA_TRANSFER')
    for n in names: high.vertex_groups.new(name=n)
    m.object, m.use_vert_data, m.data_types_verts, m.vert_mapping = cage, True, {'VGROUP_WEIGHTS'}, 'POLYINTERP_NEAREST'
    m.layers_vgroup_select_src, m.layers_vgroup_select_dst = 'ALL', 'NAME'
    with bpy.context.temp_override(object=high, active_object=high): bpy.ops.object.modifier_apply(modifier='weights')
    high.parent = rig
    high.modifiers.new('rig', 'ARMATURE').object = rig


WHOLE = {'eye of a horse': 'poll', 'forelock': 'poll'}


def follow(things, body, rig, on=None):
    """Hair, eyes and tack take the weights of the skin beneath them. [on]: a bone, or {kind: bone}, for what is stiff. The tail hangs on its own bones."""
    names = [g.name for g in body.vertex_groups]
    for t in things:
        kind = t.name.split('.')[0]
        whole = on if isinstance(on, str) else (on or {}).get(kind) or WHOLE.get(kind)
        if whole: t.vertex_groups.new(name=whole).add(range(len(t.data.vertices)), 1.0, 'REPLACE')
        elif kind == 'tail':
            first, second = (t.vertex_groups.new(name=n) for n in ('tail', 'tail2'))
            bend = rig.data.bones['tail2'].head_local
            for v in t.data.vertices:
                k = max(0.0, min(1.0, 0.5 + (bend.z + 0.05 - v.co.z) / 0.30))
                if k < 1: first.add((v.index,), 1 - k, 'REPLACE')
                if k > 0: second.add((v.index,), k, 'REPLACE')
        else:
            for n in names: t.vertex_groups.new(name=n)
            m = t.modifiers.new('weights', 'DATA_TRANSFER')
            m.object, m.use_vert_data, m.data_types_verts, m.vert_mapping = body, True, {'VGROUP_WEIGHTS'}, 'POLYINTERP_NEAREST'
            m.layers_vgroup_select_src, m.layers_vgroup_select_dst = 'ALL', 'NAME'
            with bpy.context.temp_override(object=t, active_object=t): bpy.ops.object.modifier_apply(modifier='weights')
        t.parent = rig
        t.modifiers.new('rig', 'ARMATURE').object = rig


def squared(high, cage):
    """Stands her square and makes that the form at rest: (armature for it, with everything bound to it)"""
    import craft
    rig = armature('stance')
    bind(high, cage, rig)
    poser = Poser(rig)
    poser.shift(up=0.002)
    for side in 'LR':
        # cannons upright: how far they lean now
        for leg, ahead in SQUARE.items():
            knee, fetlock = poser.spot[f'{leg}Shin{side}'], poser.spot[f'{leg}Foot{side}']
            poser.leg(leg, side, ahead=ahead, up=0.0, cannon=math.degrees(math.atan2((knee - fetlock).y, (knee - fetlock).z)))
    bpy.context.view_layer.update()
    at = {b: (parent, rig.pose.bones[b].head - Vector((0, 0, FLOOR)), rig.pose.bones[b].tail - Vector((0, 0, FLOOR))) for b, (parent, _, _) in bones().items()}
    for thing in (high, cage):
        craft.settle(thing)
        thing.data.transform(Matrix.Translation((0, 0, -FLOOR)))
        thing.parent = None
        thing.vertex_groups.clear()
    bpy.data.objects.remove(rig)
    rig = armature(at=at)
    bind(high, cage, rig)
    return rig


if __name__ == '__main__':
    import horse_sculpt
    bpy.ops.wm.read_factory_settings(use_empty=True)
    high, cage = horse_sculpt.kept()
    rig = squared(high, cage)
    for b in rig.data.bones:
        if b.use_deform and not b.name.endswith('R'): print(f'{b.name:12}', [round(v, 3) for v in b.head_local], [round(v, 3) for v in b.tail_local], round(b.length, 3))
    if len(sys.argv) > 1: bpy.ops.wm.save_as_mainfile(filepath=sys.argv[1])
