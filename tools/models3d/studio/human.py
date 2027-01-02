"""
The human of the Blender studio: the CC0 base body of MakeHuman with its shapes, skeleton and skin weights, as an ordinary Blender character.
Nothing of it ships; the finished units are exported by export.py. Where the data comes from and how to get it: README.md.
"""
import gzip
import math
import json
import os
import struct
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get('HUMAN_DATA') or os.path.join(HERE, 'data')
TENTH = 0.1  # the data is in decimetres


def read(name):
    """(meta, arrays by name) of a file of the base data"""
    with open(os.path.join(DATA, name), 'rb') as file: raw = gzip.decompress(file.read())
    assert raw[:4] == b'MHP1', name
    size = struct.unpack('<I', raw[4:8])[0]
    head, start = json.loads(raw[8:8 + size]), 8 + size
    kinds = {'Uint32Array': '<u4', 'Uint16Array': '<u2', 'Uint8Array': 'u1', 'Float32Array': '<f4'}
    return head['meta'], {a['name']: np.frombuffer(raw, kinds[a['type']], a['length'], start + a['offset']) for a in head['arrays']}


_targets = None


def target(name):
    """(points, how far each goes) of one shape, in decimetres"""
    global _targets
    if _targets is None: _targets = read('targets.pack')
    meta, a = _targets
    start, count, unit = meta['targets'][name]
    part = slice(start, start + count)
    # Everything is stored as the difference from the one before, in 16 bits that wrap around
    def whole(k): return (np.cumsum(a[k + 'lo'][part].astype(np.int64) | a[k + 'hi'][part].astype(np.int64) << 8) & 0xFFFF).astype(np.uint16).astype(np.int16)
    return np.cumsum(a['idx'][part].astype(int)), np.stack([whole(k) for k in 'xyz'], 1) * unit


def names(): return list((_targets or read('targets.pack'))[0]['targets'])


# --- In Blender

def _upright(p): return np.stack((p[:, 0], -p[:, 2], p[:, 1]), 1) * TENTH


def shapes(sex='male', age='young', people='caucasian', muscle=0.5, weight=0.5, tall=0.5, ideal=0.5):
    """
    What MakeHuman calls macro details, as {shape: how much}. [people]: a name or {name: share}; muscle, weight and the others run from 0 to 1, 0.5 is average.
    """
    out = {}
    def put(name, k):
        if k > 1e-4: out['macrodetails/' + name] = out.get('macrodetails/' + name, 0) + k
    def steps(value, kind):
        """Shares of the smallest, the average and the largest version"""
        low, high = max(0.0, 1 - 2 * value), max(0.0, 2 * value - 1)
        return (('min' + kind, low), ('average' + kind, 1 - low - high), ('max' + kind, high))
    for name, k in ({people: 1.0} if isinstance(people, str) else people).items(): put(f'{name}-{sex}-{age}', k)
    for m, a in steps(muscle, 'muscle'):
        for w, b in steps(weight, 'weight'):
            put(f'universal-{sex}-{age}-{m}-{w}', a * b)
            h = ('maxheight', 2 * tall - 1) if tall > 0.5 else ('minheight', 1 - 2 * tall)
            put(f'height/{sex}-{age}-{m}-{w}-{h[0]}', a * b * h[1])
            p = ('idealproportions', 2 * ideal - 1) if ideal > 0.5 else ('uncommonproportions', 1 - 2 * ideal)
            put(f'proportions/{sex}-{age}-{m}-{w}-{p[0]}', a * b * p[1])
    return out


def build(name='human', body=None, details=None):
    """
    The character as (mesh object, armature object), standing on the ground with arms out and palms down, looking along -y.
    [body]: arguments of [shapes]. [details]: further shapes of the face and limbs, kept as shape keys so that they can be changed in Blender.
    """
    import bpy
    meta, a = read('base.pack')
    points = a['positions'].reshape(-1, 3).astype(float)
    for shape, k in shapes(**(body or {})).items():
        where, far = target(shape)
        points[where] += far * k
    floor = points[:13380, 1].min()
    def placed(p):
        p = _upright(p)
        p[:, 2] -= floor * TENTH
        return p
    quads = a['faceVerts'].reshape(-1, 4)
    count = int(quads.max()) + 1
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(placed(points)[:count].tolist(), [], quads.tolist())
    layer = mesh.uv_layers.new(name='skin')
    layer.data.foreach_set('uv', a['uvs'].reshape(-1, 2)[a['faceUVs']].ravel().astype(np.float32))
    mesh.polygons.foreach_set('use_smooth', [True] * len(quads))
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(thing)

    thing.shape_key_add(name='Basis')
    for shape, k in (details or {}).items():
        where, far = target(shape)
        key = thing.shape_key_add(name=shape.split('/', 1)[1][:60], from_mix=False)
        mine = where < count
        moved_ = points.copy()
        moved_[where[mine]] += far[mine]
        key.data.foreach_set('co', placed(moved_)[:count].ravel().astype(np.float32))
        key.slider_min, key.slider_max, key.value = -1.5, 1.5, k
        points[where] += far * k  # the joints follow
    joints = {j: placed(points[v].mean(0, keepdims=True))[0] for j, v in meta['joints'].items()}

    frame = bpy.data.armatures.new(name + ' skeleton')
    rig = bpy.data.objects.new(name + ' skeleton', frame)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    for bone in meta['bones']:
        b = frame.edit_bones.new(bone['name'])
        b.head, b.tail = joints[bone['head']], joints[bone['tail']]
        if b.length < 1e-3: b.tail = b.head + type(b.head)((0, 0, 0.01))
    for bone in meta['bones']:
        if bone['parent']: frame.edit_bones[bone['name']].parent = frame.edit_bones[bone['parent']]
    bpy.ops.object.mode_set(mode='OBJECT')

    groups = [thing.vertex_groups.new(name=b['name']) for b in meta['bones']]
    for v in range(count):
        for k in range(a['wOff'][v], a['wOff'][v + 1]): groups[a['wBone'][k]].add((v,), float(a['wVal'][k]), 'REPLACE')
    thing.parent = rig
    thing.modifiers.new('skeleton', 'ARMATURE').object = rig
    return thing, rig


# --- People to draw on, so that no two units are made of the same man

BUILDS = {
    'soldier': dict(muscle=0.90, weight=0.48, tall=0.50, ideal=0.7),
    'lean': dict(muscle=0.72, weight=0.32, tall=0.55, ideal=0.6),
    'broad': dict(muscle=1.00, weight=0.62, tall=0.48, ideal=0.6),
    'stout': dict(muscle=0.75, weight=0.76, tall=0.45, ideal=0.5),
    'youth': dict(muscle=0.62, weight=0.38, tall=0.44, ideal=0.7),
    'veteran': dict(muscle=0.85, weight=0.55, tall=0.48, ideal=0.5),
    'woman': dict(sex='female', muscle=0.62, weight=0.42, tall=0.46, ideal=0.6),
}
# Shapes of a face that differ from man to man, in pairs of less and more
_FACE = ('head/head-square', 'nose/nose-hump', 'nose/nose-width1', 'chin/chin-width', 'chin/chin-prominent', 'mouth/mouth-scale-horiz', 'cheek/cheek-bones', 'cheek/cheek-volume')


def somebody(build, people, seed, scowl=0.3):
    """(body, details) for build(): a person of that build and descent, {'african': share, 'asian': share, 'caucasian': share}, with a face of their own"""
    import random
    rnd, known = random.Random(seed), set(names())
    details = {}
    for shape in _FACE:
        k = max(-0.34, min(0.34, rnd.gauss(0, 0.17)))  # further than that no face goes
        where, what = shape.split('/')
        for side in ('', 'l-', 'r-'):
            for end in (('-incr', '-decr') if k < 0 else ('-decr', '-incr'))[1:]:
                if f'{where}/{side}{what}{end}' in known: details[f'{where}/{side}{what}{end}'] = abs(k)
    kind = max(people, key=people.get)
    for side in ('left', 'right'): details[f'expression/units/{kind}/eyebrows-{side}-down'] = scowl
    return dict(BUILDS[build], people=people), details


# --- Posing the full skeleton: hands that grip, arms that hang. It is then made the new pose at rest.

def turn(rig, bone, axis, degrees):
    """Turns a bone, and what hangs on it, around its head. [axis] in the scene."""
    import bpy
    from math import radians
    from mathutils import Matrix, Vector
    p = rig.pose.bones[bone]
    at = p.matrix.translation.copy()
    p.matrix = Matrix.Translation(at) @ Matrix.Rotation(radians(degrees), 4, Vector(axis)) @ Matrix.Translation(-at) @ p.matrix
    bpy.context.view_layer.update()


def grip(rig, side, curl=(58, 74, 48), thumb=(62, 48, 60), spread=0.0):
    """Closes a hand around a shaft. [curl]: degrees at the three joints of each finger."""
    def head(b): return rig.pose.bones[f'{b}.{side}'].head.copy()
    across = (head('finger2-1') - head('finger5-1')).normalized()
    along = (head('finger3-1') - head('wrist')).normalized()
    palm = along.cross(across).normalized()
    inwards = -head('wrist')
    inwards.z = -0.3
    sign = 1
    if palm.dot(inwards) < 0: palm, sign = -palm, -1
    for finger in range(2, 6):
        for joint in range(3): turn(rig, f'finger{finger}-{joint + 1}.{side}', across, (curl[joint] + (finger - 2) * 3) * (1 if across.cross(along).dot(palm) > 0 else -1))
    # The thumb reaches around the shaft until it lies on the closed index and middle finger, joint by joint from its tip
    def middle(b): return (rig.pose.bones[f'{b}.{side}'].head + rig.pose.bones[f'{b}.{side}'].tail) / 2
    knuckles = (middle('finger2-2') + middle('finger3-2')) / 2
    hollow = (head('finger2-1') + head('finger3-1') + middle('finger2-3') + middle('finger3-3')) / 4
    target = knuckles + (knuckles - hollow).normalized() * 0.013 * rig.pose.bones['wrist.' + side].scale[0] + across * 0.004
    used = [0.0, 0.0, 0.0]
    for _ in range(14):
        for joint in (2, 1, 0):
            bone, tip = rig.pose.bones[f'finger1-{joint + 1}.{side}'], rig.pose.bones[f'finger1-3.{side}'].tail
            now, wanted = tip - bone.head, target - bone.head
            angle = min(math.degrees(now.angle(wanted)), 7.0, thumb[joint] - used[joint])
            if angle < 0.2: continue
            used[joint] += angle
            turn(rig, bone.name, now.cross(wanted).normalized(), angle)


def neutral(rig, arms=24, legs=4, head=1.0, hands=1.0):
    """Arms hang beside the body, feet under the hips. [head], [hands]: how much larger than life, for small screens."""
    for side, s in (('L', 1), ('R', -1)):
        turn(rig, f'clavicle.{side}', (0, 1, 0), s * arms * 0.18)
        turn(rig, f'upperarm01.{side}', (0, 1, 0), s * arms * 0.82)
        turn(rig, f'upperleg01.{side}', (0, 1, 0), s * legs)
        turn(rig, f'foot.{side}', (0, 1, 0), -s * legs)
        rig.pose.bones[f'wrist.{side}'].scale = (hands,) * 3
    rig.pose.bones['head'].scale = (head,) * 3


def freeze(body, rig):
    """Makes the present pose the one at rest, with all shapes applied"""
    import bpy
    import craft
    for m in body.modifiers:
        if m.type == 'ARMATURE': m.use_deform_preserve_volume = True
    craft.settle(body)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='POSE')
    bpy.ops.pose.armature_apply(selected=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    low = min(v.co.z for v in body.data.vertices)
    body.data.transform(__import__('mathutils').Matrix.Translation((0, 0, -low)))
    rig.data.transform(__import__('mathutils').Matrix.Translation((0, 0, -low)))


def complexion(body, rig, stubble=0.0, rough_life=1.0, seed=0, hairy=0.7):
    """
    Paints onto the frozen body where skin is red, tanned, hairy, unshaven and dirty, as numbers at its vertices that materials.skin reads: 'red', 'tan', 'beard', 'hairy', 'dirt'.
    """
    from mathutils import Vector
    from mathutils.noise import noise
    import rig as game
    best = [max(w, key=w.get) for w in game.weights(body)]
    eye, mouth, head = at(rig, 'eye.L'), (at(rig, 'oris05') + at(rig, 'oris01')) / 2, at(rig, 'head')
    size = rig.pose.bones['head'].scale[0]
    spots = [v.co for v in body.data.vertices]
    nose = min((c for c in spots if eye.z - 0.075 < c.z < eye.z - 0.005 and abs(c.x) < 0.02), key=lambda c: c.y).copy()
    wide = max(abs(c.x) for c, b in zip(spots, best) if b == 'head' and abs(c.z - eye.z) < 0.05)
    warm = [(nose, 0.019, 0.85)]  # (place, how far, how much)
    for s in (-1, 1): warm.append((Vector((s * 0.043, eye.y + 0.012, eye.z - 0.042)), 0.027, 0.75))
    for s in 'RL':
        warm.append((at(rig, 'lowerleg01.' + s) + Vector((0, -0.05, 0)), 0.050, 0.75))
        warm.append((at(rig, 'lowerarm01.' + s) + Vector((0, 0.03, 0)), 0.038, 0.70))
        for f in range(2, 6):
            for j in (1, 2, 3): warm.append((at(rig, f'finger{f}-{j}.{s}'), 0.013, 0.80))
    bare = {'head': 1.0, 'hair': 1.0, 'handR': 1.0, 'handL': 1.0, 'foreR': 0.90, 'foreL': 0.90, 'armR': 0.55, 'armL': 0.55, 'torso': 0.15, 'shinR': 0.75, 'shinL': 0.75, 'footR': 0.5, 'footL': 0.5}
    fur = {'foreR': 1.0, 'foreL': 1.0, 'shinR': 1.0, 'shinL': 1.0, 'legR': 0.5, 'legL': 0.5, 'torso': 0.0, 'armR': 0.25, 'armL': 0.25}
    grime = {'handR': 0.75, 'handL': 0.75, 'foreR': 0.45, 'foreL': 0.45, 'shinR': 0.85, 'shinL': 0.85, 'footR': 1.0, 'footL': 1.0, 'head': 0.20, 'armR': 0.25, 'armL': 0.25, 'legR': 0.35, 'legL': 0.35, 'torso': 0.20}
    neck, chest = at(rig, 'neck01'), at(rig, 'spine02')
    layers = {n: [] for n in ('red', 'tan', 'beard', 'hairy', 'dirt')}
    for v, b in zip(body.data.vertices, best):
        c, n = v.co, v.normal
        red = max(k * math.exp(-((c - p).length / r) ** 2) for p, r, k in warm)
        if b == 'head' and abs(c.x) > wide * 0.90 and c.y > eye.y + 0.055 and abs(c.z - eye.z + 0.012) < 0.045: red = 0.85  # ears
        tan = bare.get(b, 0.0)
        if b == 'torso': tan += 0.75 * max(0.0, 1 - (c - Vector((0, neck.y - 0.08, neck.z - 0.02))).length / 0.14) + 0.35 * max(0.0, n.z) * (c.z > chest.z)
        if b.startswith(('arm', 'head')): tan = min(1.0, tan + 0.30 * max(0.0, n.z))
        red = max(red, 0.45 * max(0.0, n.z) * (b.startswith('arm') or b == 'torso' and c.z > chest.z))  # the sun of yesterday
        beard = 0.0
        if b == 'head' and c.y < eye.y + 0.090:
            side = abs(c.x)
            top = mouth.z + 0.020 + max(0.0, side - 0.030) * 0.95
            lips = math.exp(-(side / 0.027) ** 4 - ((c.z - mouth.z) / 0.010) ** 2)
            beard = max(0.0, min(1.0, (top - c.z) / 0.012)) * max(0.0, min(1.0, (c.z - mouth.z + 0.105) / 0.03)) * (1 - lips)
            red = max(red, 0.55 * lips)
        chestly = b == 'torso' and n.y < 0 and abs(c.x) < 0.11 and chest.z - 0.16 < c.z < neck.z - 0.04
        layers['red'].append(red)
        layers['tan'].append(tan)
        layers['beard'].append(beard * stubble)
        layers['hairy'].append(hairy * (0.8 if chestly else fur.get(b, 0.0)))
        layers['dirt'].append(rough_life * grime.get(b, 0.1) * (0.75 + 0.5 * noise(c * 9 + Vector((seed, 0, 0)))))
    for name, values in layers.items():
        a = body.data.attributes.get(name) or body.data.attributes.new(name, 'FLOAT', 'POINT')
        a.data.foreach_set('value', values)


def at(rig, bone, tail=False):
    b = rig.data.bones[bone]
    return (b.tail_local if tail else b.head_local).copy()


def eyes(rig, iris=(0.16, 0.10, 0.05)):
    """Balls with iris and pupil, looking ahead"""
    import bpy
    import bmesh
    import craft
    out = []
    size = rig.pose.bones['head'].scale[0]
    for side in 'LR':
        b = bmesh.new()
        bmesh.ops.create_uvsphere(b, u_segments=24, v_segments=18, radius=0.0158)
        ball = craft.from_bmesh(b, 'eye ' + side)
        for name, color, rough in (('white of the eye', (0.62, 0.56, 0.50), 0.12), ('iris %.2f' % iris[0], iris, 0.10), ('pupil', (0.004, 0.004, 0.004), 0.05)):
            m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
            m.use_nodes = True
            shader = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            shader.inputs['Base Color'].default_value, shader.inputs['Roughness'].default_value = (*color, 1), rough
            ball.data.materials.append(m)
        for f in ball.data.polygons: f.material_index = 2 if f.center.z > 0.0147 else 1 if f.center.z > 0.0128 else 0
        craft.move(ball, turn=(90, 0, 0))
        craft.move(ball, at=at(rig, 'eye.' + side))
        out.append(ball)
    return out
