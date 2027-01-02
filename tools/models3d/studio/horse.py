"""
The horse of all riders, pack trains and chariots: no free anatomical base exists for it as MakeHuman does for people, so it is built up from its muscles and bones as a sculptor blocks out
clay, fused by Blender's voxel remesher and smoothed, then given hooves, eyes, mane and tail. Measures of a small ancient horse, 1.46 m at the withers, written from
general knowledge of equine proportions: a head's length goes two and a half times into its height and its length.
Looks along -y, stands at 0, metres.
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import craft
import materials as M

# Places of joints: (ahead is -y, up). Those of legs are for one side, at |x|
JOINTS = {
    'withers': (0, -0.42, 1.43), 'back': (0, 0.10, 1.34), 'croup': (0, 0.50, 1.43), 'dock': (0, 0.80, 1.30), 'chest': (0, -0.66, 1.02), 'neck': (0, -0.60, 1.20), 'middle': (0, -0.86, 1.48),
    'poll': (0, -1.10, 1.76), 'muzzle': (0, -1.50, 1.36),
    'scapula': (0.13, -0.44, 1.30), 'shoulder': (0.17, -0.68, 1.00), 'elbow': (0.155, -0.50, 0.84), 'knee': (0.140, -0.545, 0.455), 'fetlockF': (0.135, -0.540, 0.170), 'hoofF': (0.135, -0.600, 0.045),
    'hip': (0.155, 0.56, 1.14), 'stifle': (0.190, 0.36, 0.86), 'hock': (0.140, 0.71, 0.545), 'fetlockH': (0.135, 0.665, 0.175), 'hoofH': (0.135, 0.605, 0.045),
}


def _v(name, s=1):
    x, y, z = JOINTS[name]
    return Vector((x * s, y, z))


def _ball(parts, at, size, turn=(0, 0, 0)):
    """A muscle: an ellipsoid, [size] half as wide, long and high, [turn] in degrees"""
    b = bmesh.new()
    bmesh.ops.create_uvsphere(b, u_segments=28, v_segments=18, radius=1)
    bmesh.ops.scale(b, vec=size, verts=b.verts)
    parts.append(craft.move(craft.from_bmesh(b, 'muscle'), at=at, turn=turn))


def _limb(parts, points, radii, wide=1.0):
    """A tapering part along points; [wide]: across against deep"""
    t = craft.rope([Vector((p[0] / wide, p[1], p[2])) for p in points], list(radii), 'limb', sides=6)
    t.data.transform(Matrix.Diagonal((wide, 1, 1, 1)))
    parts.append(t)


def sculpt(heavy=0.0):
    """The body as one closed high mesh. [heavy]: 0 a light riding horse, 1 a heavy one"""
    parts = []
    w = 1 + 0.14 * heavy
    # Trunk: ribs, belly tucked up behind, loins, croup
    _limb(parts, [(0, -0.62, 1.10), (0, -0.40, 1.09), (0, -0.10, 1.04), (0, 0.18, 1.05), (0, 0.42, 1.12), (0, 0.66, 1.17)], [0.20, 0.285, 0.30, 0.275, 0.245, 0.18], 0.86 * w)
    _limb(parts, [(0, -0.44, 1.32), (0, -0.15, 1.27), (0, 0.15, 1.25), (0, 0.45, 1.30), (0, 0.70, 1.25)], [0.105, 0.085, 0.095, 0.125, 0.09], 1.25)
    _limb(parts, [(0, -0.52, 1.345), (0, -0.40, 1.375), (0, -0.24, 1.335)], [0.045, 0.055, 0.04], 0.8)   # withers
    _limb(parts, [(0, -0.66, 1.00), (0, -0.54, 0.88), (0, -0.30, 0.85)], [0.100, 0.100, 0.09], 1.3)  # breastbone
    # Neck: crest above, throat below, widest at the shoulders
    _limb(parts, [(0, -0.50, 1.20), (0, -0.70, 1.35), (0, -0.88, 1.52), (0, -1.03, 1.66)], [0.200, 0.158, 0.122, 0.098], 0.60 * w)
    _limb(parts, [(0, -0.46, 1.36), (0, -0.66, 1.50), (0, -0.86, 1.67), (0, -1.04, 1.775)], [0.055, 0.056, 0.050, 0.042], 0.62)
    _limb(parts, [(0, -0.64, 1.10), (0, -0.82, 1.30), (0, -0.99, 1.50), (0, -1.08, 1.60)], [0.075, 0.060, 0.050, 0.050], 0.9)
    # Head: cranium, forehead, long nose, deep jaw with a round cheek, muzzle with lips and chin
    _limb(parts, [(0, -1.07, 1.72), (0, -1.17, 1.665), (0, -1.29, 1.545), (0, -1.40, 1.425), (0, -1.475, 1.345)], [0.082, 0.098, 0.077, 0.061, 0.058], 0.80)
    _limb(parts, [(0, -1.10, 1.56), (0, -1.20, 1.49), (0, -1.33, 1.385), (0, -1.425, 1.312)], [0.076, 0.064, 0.046, 0.040], 0.76)
    _limb(parts, [(0, -1.13, 1.745), (0, -1.28, 1.605), (0, -1.42, 1.455)], [0.030, 0.027, 0.024], 1.1)  # bone of the nose
    for s in (-1, 1):
        _ball(parts, (0.045 * s, -1.12, 1.575), (0.032, 0.085, 0.085), (40, 0, 0))                 # cheek
        _ball(parts, (0.055 * s, -1.205, 1.665), (0.022, 0.042, 0.026), (40, 0, 0))               # above the eye
        _limb(parts, [(0.050 * s, -1.21, 1.615), (0.044 * s, -1.32, 1.505)], [0.013, 0.008])      # cheek bone
        _ball(parts, (0.030 * s, -1.470, 1.360), (0.024, 0.036, 0.030), (35, 0, 0))               # nostril
        # Ears
        _limb(parts, [(0.036 * s, -1.075, 1.775), (0.050 * s, -1.085, 1.835), (0.048 * s, -1.105, 1.895), (0.040 * s, -1.118, 1.925)], [0.024, 0.027, 0.016, 0.005], 0.9)
        # Forehand: shoulder blade, its muscles, upper arm, forearm with its swelling
        _ball(parts, (0.112 * s * w, -0.50, 1.18), (0.068, 0.120, 0.215), (-32, 0, 0))
        _ball(parts, (0.140 * s * w, -0.60, 1.03), (0.070, 0.100, 0.135))
        _ball(parts, (0.140 * s * w, -0.46, 0.96), (0.068, 0.130, 0.130), (20, 0, 0))             # triceps
        _ball(parts, (0.068 * s * w, -0.665, 1.00), (0.078, 0.070, 0.150))                         # breast
        _limb(parts, [(0.148 * s, -0.545, 0.90), (0.146 * s, -0.545, 0.76), (0.141 * s, -0.548, 0.60), (0.139 * s, -0.550, 0.50)], [0.083, 0.071, 0.050, 0.040], 0.84)
        _ball(parts, (0.139 * s, -0.552, 0.455), (0.036, 0.043, 0.050))                           # knee
        _limb(parts, [(0.138 * s, -0.548, 0.42), (0.137 * s, -0.545, 0.30), (0.135 * s, -0.542, 0.20)], [0.030, 0.024, 0.027], 0.86)
        _limb(parts, [(0.137 * s, -0.522, 0.41), (0.136 * s, -0.514, 0.30), (0.135 * s, -0.516, 0.20)], [0.013, 0.012, 0.014])  # sinews behind
        _ball(parts, (0.135 * s, -0.535, 0.172), (0.031, 0.037, 0.034))
        _limb(parts, [(0.135 * s, -0.545, 0.165), (0.135 * s, -0.580, 0.100), (0.135 * s, -0.600, 0.065)], [0.027, 0.026, 0.034])
        # Hindquarters: croup, thigh, buttock, second thigh, hock with its point
        _ball(parts, (0.095 * s * w, 0.49, 1.215), (0.125, 0.255, 0.165), (-8, 0, 0))
        _ball(parts, (0.140 * s * w, 0.47, 1.00), (0.092, 0.175, 0.225), (18, 0, 0))
        _ball(parts, (0.105 * s * w, 0.655, 1.05), (0.092, 0.110, 0.225), (-8, 0, 0))
        _ball(parts, (0.160 * s, 0.385, 0.890), (0.058, 0.078, 0.095))                            # stifle
        _limb(parts, [(0.165 * s, 0.47, 0.93), (0.155 * s, 0.545, 0.77), (0.145 * s, 0.630, 0.65), (0.141 * s, 0.680, 0.57)], [0.108, 0.078, 0.050, 0.042], 0.78)
        _limb(parts, [(0.140 * s, 0.640, 0.86), (0.141 * s, 0.690, 0.73), (0.139 * s, 0.738, 0.600)], [0.062, 0.030, 0.020])    # the great sinew and the point of the hock
        _ball(parts, (0.140 * s, 0.700, 0.540), (0.035, 0.048, 0.062), (-10, 0, 0))
        _limb(parts, [(0.139 * s, 0.700, 0.50), (0.137 * s, 0.682, 0.35), (0.135 * s, 0.668, 0.21)], [0.033, 0.026, 0.029], 0.86)
        _limb(parts, [(0.139 * s, 0.732, 0.49), (0.137 * s, 0.712, 0.35), (0.135 * s, 0.695, 0.21)], [0.014, 0.012, 0.015])
        _ball(parts, (0.135 * s, 0.672, 0.178), (0.032, 0.039, 0.036))
        _limb(parts, [(0.135 * s, 0.662, 0.170), (0.135 * s, 0.628, 0.105), (0.135 * s, 0.605, 0.065)], [0.028, 0.027, 0.034])
    _limb(parts, [(0, 0.72, 1.28), (0, 0.80, 1.285), (0, 0.85, 1.22)], [0.045, 0.036, 0.028])                                      # root of the tail
    body = craft.join(parts, 'horse')
    craft.modify(body, 'REMESH', mode='VOXEL', voxel_size=0.0085)
    craft.modify(body, 'SMOOTH', factor=0.5, iterations=6)
    craft.settle(body)
    # The trunk is blended much further than legs and head, as skin and fat cover it
    g = body.vertex_groups.new(name='trunk')
    for v in body.data.vertices:
        p = v.co
        k = min(1.0, max(0.0, (p.z - 0.80) / 0.16)) * min(1.0, max(0.0, (p.y + 0.98) / 0.20))
        if k > 0: g.add((v.index,), k, 'REPLACE')
    craft.modify(body, 'SMOOTH', factor=0.9, iterations=46, vertex_group='trunk')
    craft.settle(body)
    craft.modify(body, 'REMESH', mode='VOXEL', voxel_size=0.0085)
    craft.modify(body, 'SMOOTH', factor=0.5, iterations=4)
    craft.settle(body)
    # Furrows that stay under any coat: behind the shoulder, along the ribs' edge, between buttock and thigh; and the nostrils
    def dent(at, along, far, deep, wide):
        at, along = Vector(at), Vector(along).normalized()
        for v in body.data.vertices:
            q = Vector((abs(v.co.x), v.co.y, v.co.z)) - at
            t = max(-far, min(far, q.dot(along)))
            d = (q - along * t).length
            if d < wide * 2.2: v.co -= v.normal * deep * math.exp(-(d / wide) ** 2 * 2) * (1 - abs(t) / far * 0.6)
    dent((0.20, -0.33, 1.02), (0, 0.25, 1), 0.16, 0.006, 0.050)
    dent((0.17, 0.30, 1.05), (0, 0.30, 1), 0.16, 0.016, 0.050)
    dent((0.16, 0.60, 0.98), (0, 0.18, 1), 0.20, 0.011, 0.026)
    dent((0.10, -0.74, 1.22), (0, -0.75, 1), 0.24, 0.011, 0.022)
    dent((0.056, -1.475, 1.372), (0, -0.6, 1), 0.012, 0.010, 0.010)
    dent((0.050, -1.470, 1.318), (0, 1, 0.25), 0.045, 0.006, 0.007)
    body.data.polygons.foreach_set('use_smooth', [True] * len(body.data.polygons))
    return body


def hooves():
    out = []
    for s in (-1, 1):
        for name in ('hoofF', 'hoofH'):
            x, y, _ = _v(name, s)
            hoof = craft.lathe([(0.0, 0.0), (0.060, 0.0), (0.061, 0.006), (0.044, 0.070), (0.038, 0.078), (0.0, 0.080)], 'hoof', M.plain('horn of hooves', (0.055, 0.045, 0.036), 0.45, bumps=60, deep=0.001), 28)
            for v in hoof.data.vertices:  # longer at the toe, open at the heel, and leaning as the pastern does
                v.co.y = v.co.y * (1.18 if v.co.y < 0 else 0.86) + v.co.z * 0.42
            out.append(craft.move(hoof, at=(x, y - 0.018, 0)))
    return out


def eyes():
    out = []
    for s in (-1, 1):
        b = bmesh.new()
        bmesh.ops.create_uvsphere(b, u_segments=20, v_segments=14, radius=0.021)
        out.append(craft.move(craft.from_bmesh(b, 'eye', M.plain('eye of a horse', (0.016, 0.008, 0.004), 0.06, deep=0)), at=(0.0605 * s, -1.222, 1.640)))
    return out


def build(coat=(0.20, 0.085, 0.032), hair=(0.020, 0.014, 0.010), points=True, heavy=0.0, dapples=0.0):
    """(body, parts by kind). [points]: dark legs and muzzle, as bays have"""
    body = sculpt(heavy)
    look = M.coat_of('coat %.2f' % coat[0], coat, hair if points else None, dapples=dapples)
    body.data.materials.clear()
    body.data.materials.append(look)
    tree = craft.tree_of(body)
    strand = M.strands('mane %.2f' % hair[0], hair, 1.4)
    parts = {'body': [body], 'hooves': hooves(), 'eyes': eyes()}
    crest = lambda p: abs(p.x) < 0.030 and p.z > 1.40 + 0.72 * max(0.0, -0.46 - p.y) - 0.055 and -1.10 < p.y < -0.48
    parts['mane'] = [craft.coat(body, 2600, lambda p: 0.20 + 0.03 * math.sin(p.y * 31), 'mane', strand, flow=lambda p, n: (0.85, 0.10, -0.9), lift=0.55, curl=0.12, thick=0.0032, seed=3, where=crest, steps=8, hits=tree, clump=0.75)]
    parts['mane'].append(craft.coat(body, 380, 0.15, 'forelock', strand, flow=(0.10, -0.75, -0.75), lift=0.3, curl=0.12, thick=0.003, seed=4, steps=6, hits=tree, clump=0.7,
                                    where=lambda p: abs(p.x) < 0.035 and p.z > 1.76 and -1.13 < p.y < -1.05))
    parts['tail'] = [craft.coat(body, 1500, lambda p: 0.66, 'tail', strand, flow=lambda p, n: (p.x * 1.2, 0.16, -1), lift=0.30, curl=0.07, thick=0.0042, seed=5, where=lambda p: p.y > 0.745 and p.z > 1.17 and abs(p.x) < 0.05, steps=10, clump=0.6)]
    return body, parts


# --- Skeleton: names as Gaits.kt knows animals, and pasterns and a head of its own. With a rider's trunk, head and arms it comes to the 24 bones a model may have.

_LEGS = {'fore': ((0.145, -0.545, 1.02), 'knee', 'fetlockF', 'hoofF'), 'hind': ((0.150, 0.50, 1.10), 'hock', 'fetlockH', 'hoofH')}


def rig_of(body, name='horse rig'):
    """The armature with inverse kinematics for the four feet; the body bound to it by Blender's heat weights"""
    data = bpy.data.armatures.new(name)
    rig = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    def bone(n, head, tail, parent=None, deform=True):
        e = data.edit_bones.new(n)
        e.head, e.tail, e.use_deform = Vector(head), Vector(tail), deform
        if parent: e.parent = data.edit_bones[parent]
        return e
    bone('body', (0, 0.55, 1.20), (0, -0.50, 1.20))
    bone('neck', (0, -0.58, 1.26), JOINTS['poll'], 'body')
    bone('poll', JOINTS['poll'], JOINTS['muzzle'], 'neck')
    bone('tail', JOINTS['dock'], (0, 1.00, 0.72), 'body')
    for side, s in (('R', -1), ('L', 1)):
        for leg, (top, mid, low, end) in _LEGS.items():
            top = Vector((top[0] * s, top[1], top[2]))
            bone(f'{leg}Leg{side}', top, _v(mid, s), 'body')
            bone(f'{leg}Shin{side}', _v(mid, s), _v(low, s), f'{leg}Leg{side}')
            bone(f'{leg}Foot{side}', _v(low, s), _v(end, s), f'{leg}Shin{side}')
            bone(f'{leg}.ik.{side}', _v(low, s), _v(end, s), None, False)
            way = -0.8 if leg == 'fore' else 0.8  # knees look ahead, hocks behind
            bone(f'{leg}.pole.{side}', _v(mid, s) + Vector((0, way, 0)), _v(mid, s) + Vector((0, way, 0.1)), None, False)
    bpy.ops.object.mode_set(mode='POSE')
    from rig import _pole_angle
    for side in 'RL':
        for leg in _LEGS:
            c = rig.pose.bones[f'{leg}Shin{side}'].constraints.new('IK')
            c.target, c.subtarget, c.pole_target, c.pole_subtarget, c.chain_count = rig, f'{leg}.ik.{side}', rig, f'{leg}.pole.{side}', 2
            c.pole_angle = _pole_angle(rig, f'{leg}Leg{side}', f'{leg}Shin{side}', f'{leg}.pole.{side}')
            c = rig.pose.bones[f'{leg}Foot{side}'].constraints.new('COPY_ROTATION')
            c.target, c.subtarget = rig, f'{leg}.ik.{side}'
    for b in rig.pose.bones: b.rotation_mode = 'XYZ'
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT')
    body.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    return rig


def follow(things, body, rig):
    """Hooves, eyes, hair and tack take the weights of the body beneath them; the tail is the tail's"""
    import maps
    names = {g.index: g.name for g in body.vertex_groups if g.name in rig.data.bones}
    rows = [{names[g.group]: g.weight for g in v.groups if g.group in names} for v in body.data.vertices]
    for t in things:
        kind = t.name.split('.')[0]
        whole = {'tail': 'tail', 'eye': 'poll', 'forelock': 'poll'}.get(kind)
        if kind == 'hoof':
            c = sum((v.co for v in t.data.vertices), Vector()) / len(t.data.vertices)
            whole = f"{'fore' if c.y < 0 else 'hind'}Foot{'L' if c.x > 0 else 'R'}"
        weights = [{whole: 1.0}] * len(t.data.vertices) if whole else maps.given_weights(t, body, rows)
        groups = {}
        for i, w in enumerate(weights):
            for b, x in w.items():
                if b not in groups: groups[b] = t.vertex_groups.new(name=b)
                groups[b].add((i,), x, 'REPLACE')
        t.modifiers.new('rig', 'ARMATURE').object = rig


class Poser:
    """One moment of a horse: the feet in metres from where they stand (ahead, up), the rest in degrees"""
    def __init__(self, rig): self.rig, self.p = rig, rig.pose.bones

    def _turn(self, bone, x=0.0, y=0.0, z=0.0):
        rest = self.rig.data.bones[bone].matrix_local.to_3x3()
        m = Matrix.Rotation(math.radians(y), 3, 'Z') @ Matrix.Rotation(math.radians(x), 3, 'X') @ Matrix.Rotation(math.radians(z), 3, 'Y')
        self.p[bone].rotation_euler = (rest.inverted() @ m @ rest).to_euler('XYZ')

    def body(self, up=0.0, ahead=0.0, pitch=0.0, roll=0.0, neck=(0, 0, 0), head=(0, 0, 0), tail=(0, 0, 0)):
        """[pitch]: down in front"""
        rest = self.rig.data.bones['body'].matrix_local.to_3x3()
        self.p['body'].location = rest.inverted() @ Vector((0, -ahead, up))
        self._turn('body', pitch, 0, roll)
        self._turn('neck', *neck)
        self._turn('poll', *head)
        self._turn('tail', *tail)

    def foot(self, leg, side, ahead=0.0, up=0.0, flex=0.0):
        """[flex]: how far the hoof is folded back"""
        b = self.p[f'{leg}.ik.{side}']
        rest = self.rig.data.bones[b.name].matrix_local
        turn = Matrix.Rotation(math.radians(flex), 3, 'X')
        m = Matrix.Translation(rest.translation + Vector((0, -ahead, up))) @ (turn @ rest.to_3x3()).to_4x4()
        b.matrix_basis = rest.inverted() @ m
        b.rotation_euler = b.matrix_basis.to_euler('XYZ')
        pole = self.p[f'{leg}.pole.{side}']
        pole.location = self.rig.data.bones[pole.name].matrix_local.to_3x3().inverted() @ Vector((0, -ahead * 0.5, 0))

    def key(self, frame):
        for b in self.p:
            if b.name.endswith(('.ik.R', '.ik.L', '.pole.R', '.pole.L')) or b.name in ('body', 'neck', 'poll', 'tail'):
                b.keyframe_insert('location', frame=frame)
                b.keyframe_insert('rotation_euler', frame=frame)


# When each foot comes down, as a share of the cycle: hind left first. How long it stays down, and how far it reaches
GAITS = {
    'walk': dict(seconds=1.10, beats={'hindL': 0.0, 'foreL': 0.25, 'hindR': 0.50, 'foreR': 0.75}, down=0.62, step=0.62, lift=0.11),
    'trot': dict(seconds=0.70, beats={'hindL': 0.0, 'foreR': 0.0, 'hindR': 0.50, 'foreL': 0.50}, down=0.42, step=0.80, lift=0.19),
    'canter': dict(seconds=0.58, beats={'hindR': 0.0, 'hindL': 0.16, 'foreR': 0.20, 'foreL': 0.42}, down=0.33, step=1.05, lift=0.24),
}


def gait(rig, name, fps=30, keys=16):
    import rig as rigging
    g, poser = GAITS[name], Poser(rig)
    rig.animation_data_create()
    act = bpy.data.actions.new(name)
    act.use_fake_user, rig.animation_data.action = True, act
    swing = {'walk': 0.0, 'trot': 0.3, 'canter': 1.0}[name]
    for i in range(keys + 1):
        t = i / keys
        a = 2 * math.pi * t
        for b in rig.pose.bones: b.matrix_basis = Matrix.Identity(4)
        rock = -4.5 * math.cos(a - 1.3) * swing
        bounce = {'walk': 0.010 * math.cos(2 * a), 'trot': 0.028 * math.cos(2 * a - 2.6), 'canter': 0.045 * math.sin(a + 2.6)}[name]
        nod = {'walk': 5 * math.sin(2 * a + 0.5), 'trot': 1.5 * math.sin(2 * a), 'canter': 8 * math.cos(a + 0.9)}[name]
        poser.body(up=-0.025 + bounce, pitch=rock, roll=1.4 * math.sin(a) * (1 - swing), neck=(nod - rock + (0, 4, 10)[int(swing * 2 + 0.5)], 0, 0), head=(-nod * 0.5 - 4 * swing, 0, 0), tail=(6 + 36 * swing + 6 * math.sin(a + 1), 8 * math.sin(a), 0))
        for foot, beat in g['beats'].items():
            leg, side = foot[:4], foot[4]
            p = (t - beat) % 1
            if p < g['down']:
                k = p / g['down']
                poser.foot(leg, side, g['step'] * (0.5 - k), 0.012 * max(0.0, k - 0.75) * 4, 26 * max(0.0, k - 0.72) / 0.28)
            else:
                k = (p - g['down']) / (1 - g['down'])
                up = math.sin(math.pi * k ** 0.85)
                poser.foot(leg, side, g['step'] * (-0.5 + (1 - math.cos(math.pi * k)) / 2), 0.012 * (1 - k) + g['lift'] * up * (1.15 if leg == 'fore' else 0.85), 26 * (1 - k) ** 2 + 66 * up * (1 - k * 0.55) * (1 if leg == 'fore' else 0.8))
        poser.key(t * g['seconds'] * fps)
    for c in rigging.curves(act):
        for k in c.keyframe_points: k.handle_left_type = k.handle_right_type = 'AUTO'
        c.modifiers.new('CYCLES')
        c.update()
    act['seconds'] = g['seconds']
    return act


if __name__ == '__main__':
    import look
    bpy.ops.wm.read_factory_settings(use_empty=True)
    body, parts = build()
    out = sys.argv[1]
    for i, (yaw, at, tall) in enumerate(((78, (0, -0.25, 0.95), 2.2), (25, (0, -0.15, 0.95), 2.1), (150, (0, -0.1, 0.95), 2.1), (60, (0, -1.1, 1.55), 0.95))): look.shoot(f'{out}/h{i}.jpg', yaw=yaw, at=at, tall=tall, size=(680, 560), samples=16)
    armature = rig_of(body)
    follow([t for kind, things in parts.items() if kind != 'body' for t in things], body, armature)
    for name in GAITS: gait(armature, name)
    for name in GAITS:
        act = bpy.data.actions[name]
        armature.animation_data.action, armature.animation_data.action_slot = act, act.slots[0]
        for i in range(8):
            bpy.context.scene.frame_set(0, subframe=0)
            f = act['seconds'] * 30 * i / 8
            bpy.context.scene.frame_set(int(f), subframe=f % 1)
            look.shoot(f'{out}/g-{name}-{i}.jpg', yaw=82, at=(0, -0.2, 0.95), tall=2.3, size=(330, 250), samples=5)
