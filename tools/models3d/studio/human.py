"""
The human of the Blender studio: the CC0 base body of MakeHuman with its shapes, skeleton and skin weights, as an ordinary Blender character.
Nothing of it ships; the finished units are exported by export.py. Where the data comes from and how to get it: README.md.
"""
import gzip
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
