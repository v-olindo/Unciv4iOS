"""
Coats of horses as data, and what grows or sits in the coat: eyes, mane, forelock, tail. Where points, white legs, blazes, dun stripes and dapples lie is painted onto the body as masks by the
places of its landmarks at rest; the colours are then mixed in the material. Linear colours, after measured and photographed hair.
"""
import math
import os
import random
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import bmesh
import numpy as np
from mathutils import Vector
import craft
import materials as M

# body: of the flank; top: of back, neck and croup; belly; points: legs, muzzle, rims of the ears (None: as the body); hair: mane and tail
COATS = {
    'bay': dict(body=(0.185, 0.062, 0.021), top=(0.105, 0.034, 0.013), belly=(0.270, 0.112, 0.043), points=(0.014, 0.011, 0.010), hair=(0.013, 0.010, 0.009)),
    'dark bay': dict(body=(0.080, 0.030, 0.014), top=(0.040, 0.018, 0.010), belly=(0.150, 0.062, 0.026), points=(0.012, 0.010, 0.009), hair=(0.011, 0.009, 0.008)),
    'chestnut': dict(body=(0.270, 0.088, 0.026), top=(0.190, 0.058, 0.018), belly=(0.350, 0.145, 0.052), points=None, hair=(0.250, 0.090, 0.030)),
    'black': dict(body=(0.0165, 0.0140, 0.0130), top=(0.013, 0.011, 0.010), belly=(0.030, 0.021, 0.016), points=(0.011, 0.010, 0.009), hair=(0.010, 0.009, 0.008)),
    'grey': dict(body=(0.400, 0.395, 0.385), top=(0.300, 0.298, 0.295), belly=(0.520, 0.505, 0.480), points=(0.085, 0.082, 0.082), hair=(0.300, 0.290, 0.275), dapples=(0.150, 0.150, 0.155)),
    'white': dict(body=(0.620, 0.595, 0.550), top=(0.590, 0.560, 0.510), belly=(0.640, 0.600, 0.540), points=(0.300, 0.270, 0.245), hair=(0.640, 0.600, 0.530), dapples=(0.470, 0.450, 0.425)),
    'dun': dict(body=(0.380, 0.235, 0.112), top=(0.300, 0.170, 0.075), belly=(0.520, 0.385, 0.230), points=(0.020, 0.015, 0.012), hair=(0.022, 0.016, 0.012), stripe=True),
    'palomino': dict(body=(0.450, 0.245, 0.075), top=(0.360, 0.180, 0.050), belly=(0.560, 0.370, 0.170), points=None, hair=(0.660, 0.580, 0.430)),
}
EYE, FLOOR = Vector((0.1060, -1.4078, 1.6918)), 0.024


def _ramp(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _wobble(p, size, seed):
    """Edges of markings are never straight"""
    k = 2 * math.pi / size
    a, b, c = (0.7 * seed, 1.9 * seed, 3.1 * seed)
    return (np.sin(k * p[:, 0] + 1.3 * np.sin(k * 0.7 * p[:, 2] + a) + a) + np.sin(k * 0.8 * p[:, 1] + 1.7 * np.sin(k * 0.6 * p[:, 0] + b) + b) + np.sin(k * 1.1 * p[:, 2] + 1.1 * np.sin(k * 0.9 * p[:, 1] + c) + c)) / 3


def paint(body, coat, white=(0, 0, 0, 0), blaze=0.0, seed=1):
    """
    Masks onto the body at rest. [white]: how high the white of each leg reaches, metres: fore left, fore right, hind left, hind right. [blaze]: 0 none, 0.3 a star, 1 from the forehead to the nose.
    """
    mesh = body.data
    p, n = np.empty(len(mesh.vertices) * 3, np.float32), np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get('co', p)
    mesh.vertices.foreach_get('normal', n)
    p, n = p.reshape(-1, 3), n.reshape(-1, 3)
    x, y, z = p.T
    fore, left = y < -0.1, x > 0
    rough = _wobble(p, 0.085, seed)
    leg = z < 0.80
    high = np.where(fore, 0.60, 0.585) + 0.05 * rough
    points = leg * _ramp(0.10, -0.10, z - high) * np.where(fore, 1.0, _ramp(0.16, -0.02, z - 0.47 - 0.9 * np.maximum(0, y - 0.38)) * 0.9 + 0.1 * (z < 0.5))
    nose = np.linalg.norm(p - (0, -1.585, 1.405), axis=1)
    points = np.maximum(points, 0.96 * _ramp(0.19, 0.085, nose + 0.012 * rough))
    eye = np.linalg.norm(np.abs(p) * (1, -1, 1) - np.array(EYE), axis=1)
    points = np.maximum(points, 0.85 * _ramp(0.052, 0.030, eye))
    ear = (z > 1.845) & (y > -1.33) & (y < -1.15)
    points = np.maximum(points, ear * _ramp(1.93, 1.965, z) * 0.9)
    # Horn begins at the coronet, which slopes back
    middle = np.where(fore, -0.710, 0.372)
    horn = _ramp(0.006, -0.002, z - (0.066 - 0.40 * (y - middle)) + 0.0015 * rough) * (z < 0.13)
    socks = np.zeros(len(p))
    for k, (f, l) in enumerate(((True, True), (True, False), (False, True), (False, False))):
        if white[k]: socks = np.maximum(socks, ((fore == f) & (left == l) & leg) * _ramp(0.022, -0.010, z - white[k] - 0.030 * rough))
    if blaze:
        down = (1.775 - z) / 0.33  # 0 on the forehead, 1 above the nostrils
        wide = 0.030 * _ramp(-0.10, 0.10, down) * (0.75 + 0.35 * rough)
        face = (y < -1.28) & (n[:, 1] < -0.10) & (down > -0.2) & (down < 0.18 + blaze)
        socks = np.maximum(socks, face * _ramp(0.010, -0.006, np.abs(x + 0.006 * np.sin(down * 5 + seed)) - wide))
    top = np.clip(0.15 + 0.85 * _ramp(0.15, 0.95, n[:, 2]) + 0.45 * _ramp(1.05, 1.45, z) * _ramp(-1.05, -0.75, y) + 0.35 * _ramp(-0.75, -1.05, y) * _ramp(-0.15, 0.05, z - np.interp(y, (-1.2, -0.6), (1.80, 1.48))), 0, 1)
    belly = np.clip(_ramp(0.10, -0.80, n[:, 2]) * _ramp(1.25, 0.95, z) * _ramp(0.62, 0.78, z) + 0.45 * _ramp(0.42, 0.10, np.linalg.norm(p[:, 1:] - (0.10, 0.98), axis=1))
                    + 0.35 * _ramp(0.10, 0.0, np.abs(nose - 0.25)) * (y < -1.35), 0, 1)
    marks = np.zeros(len(p))
    if coat.get('stripe'):  # the old dun of the steppe: a line along the back, bars on the legs, a shadow over the shoulder
        marks = np.maximum(_ramp(0.022, 0.010, np.abs(x) + 0.002 * rough) * (n[:, 2] > 0.2) * (y > -0.62) * (z > 1.2), marks)
        for h in (0.50, 0.555, 0.61, 0.665, 0.72): marks = np.maximum(marks, leg * 0.65 * _ramp(0.016, 0.006, np.abs(z - h + 0.012 * rough + 0.10 * (y - middle))) * (n[:, 1] * np.where(fore, 1, -1) < 0.5))
        marks = np.maximum(marks, 0.35 * _ramp(0.07, 0.02, np.abs(y + 0.62 + 0.10 * (1.45 - z))) * _ramp(1.22, 1.40, z))
    spots = _ramp(0.75, 0.95, z) * _ramp(-1.05, -0.80, y)
    for name, rows in (('masks', (points, horn, socks, marks)), ('shades', (top, belly, spots, np.ones(len(p))))):
        a = mesh.color_attributes.get(name) or mesh.color_attributes.new(name, 'FLOAT_COLOR', 'POINT')
        a.data.foreach_set('color', np.stack(rows, 1).astype(np.float32).ravel())
    at = mesh.attributes.get('at rest') or mesh.attributes.new('at rest', 'FLOAT_VECTOR', 'POINT')
    at.data.foreach_set('vector', p.ravel())


def material(name, coat):
    """The coat as Principled material: short glossy hair that lies along the body"""
    m, tree, shader = M._new('coat ' + name, 0.46)
    if not tree: return m
    def read(layer):
        a = tree.nodes.new('ShaderNodeAttribute')
        a.attribute_name = layer
        split = tree.nodes.new('ShaderNodeSeparateColor')
        tree.links.new(a.outputs['Color'], split.inputs[0])
        return (*split.outputs, a.outputs['Alpha'])
    place = tree.nodes.new('ShaderNodeAttribute')
    place.attribute_name = 'at rest'
    place = place.outputs['Vector']
    points, horn, white, marks = read('masks')
    top, belly, spots, _ = read('shades')
    def times(a, k):
        n = tree.nodes.new('ShaderNodeMath')
        n.operation = 'MULTIPLY'
        tree.links.new(a, n.inputs[0])
        if isinstance(k, (int, float)): n.inputs[1].default_value = k
        else: tree.links.new(k, n.inputs[1])
        return n.outputs[0]
    base = tree.nodes.new('ShaderNodeRGB')
    base.outputs[0].default_value = (*coat['body'], 1)
    color = M._blend(tree, base.outputs[0], coat['top'], times(top, 0.85))
    color = M._blend(tree, color, coat['belly'], times(belly, 0.85))
    if coat.get('dapples'):
        cells = M._node(tree, 'ShaderNodeTexVoronoi', Scale=13.0, feature='SMOOTH_F1', Randomness=0.85)
        tree.links.new(place, cells.inputs['Vector'])
        rings = M._ramp(tree, cells.outputs['Distance'], (0.30, (0, 0, 0)), (0.62, (1, 1, 1)))
        color = M._blend(tree, color, coat['dapples'], times(times(spots, 0.75), rings))
    clouds = M._ramp(tree, M._noise(tree, place, 3.2, 4), (0.30, (0.80, 0.78, 0.76)), (0.70, (1.16, 1.15, 1.14)))
    color = M._mixed(tree, color, clouds)
    grain = tree.nodes.new('ShaderNodeMapping')
    grain.inputs['Scale'].default_value = (300, 36, 110)
    tree.links.new(place, grain.inputs[0])
    color = M._mixed(tree, color, M._ramp(tree, M._noise(tree, grain.outputs[0], 2.2, 5, 0.7), (0.30, (0.74, 0.72, 0.70)), (0.70, (1.20, 1.20, 1.20))))  # single hairs, lying along the body
    dark = coat['points'] or tuple(c * 0.62 for c in coat['body'])
    color = M._blend(tree, color, dark, times(points, 1.0 if coat['points'] else 0.45))
    color = M._blend(tree, color, (0.030, 0.020, 0.015), marks)
    color = M._blend(tree, color, (0.66, 0.62, 0.56), white)
    place2 = tree.nodes.new('ShaderNodeMapping')
    place2.inputs['Scale'].default_value = (20, 20, 220)
    tree.links.new(place, place2.inputs[0])
    horns = M._ramp(tree, M._noise(tree, place2.outputs[0], 1.0, 3), (0.3, (0.030, 0.024, 0.019)), (0.7, (0.105, 0.082, 0.060)))
    n = tree.nodes.new('ShaderNodeMix')
    n.data_type = 'RGBA'
    for a, b in ((horn, n.inputs[0]), (color, n.inputs[6]), (horns, n.inputs[7])): tree.links.new(a, b)
    tree.links.new(n.outputs[2], shader.inputs['Base Color'])
    lie = tree.nodes.new('ShaderNodeMapping')
    lie.inputs['Scale'].default_value = (260, 42, 60)
    tree.links.new(place, lie.inputs[0])
    M._bump(tree, shader, M._noise(tree, lie.outputs[0], 3, 3), 0.0010, 0.30)
    shader.inputs['Sheen Weight'].default_value, shader.inputs['Sheen Roughness'].default_value = 0.12, 0.35
    return m


def eyes():
    """Large, dark and wet, with a pupil that lies across"""
    out = []
    for s in (1, -1):
        b = bmesh.new()
        bmesh.ops.create_uvsphere(b, u_segments=40, v_segments=28, radius=0.0207)
        ball = craft.from_bmesh(b, 'eye of a horse')
        for name, color, rough in (('iris of a horse', (0.045, 0.018, 0.007), 0.06), ('pupil of a horse', (0.004, 0.004, 0.006), 0.04), ('white of a horse', (0.20, 0.15, 0.12), 0.15)):
            m, tree, shader = M._new(name, rough)
            if tree:
                shader.inputs['Base Color'].default_value = (*color, 1)
                shader.inputs['Coat Weight'].default_value, shader.inputs['Coat Roughness'].default_value = 1.0, 0.02
            ball.data.materials.append(m)
        # It looks along z while it is made: [x] is along the lids then
        for f in ball.data.polygons:
            c = f.center
            f.material_index = 1 if c.z > 0 and (c.x / 0.0085) ** 2 + (c.y / 0.0042) ** 2 < 1 else 0 if c.z > 0.0085 else 2
        look = Vector((s * 1.0, -0.36, 0.08)).normalized()
        ball.data.transform(look.to_track_quat('Z', 'Y').to_matrix().to_4x4())
        out.append(craft.move(ball, at=(EYE.x * s, EYE.y, EYE.z)))
    return out


# --- Hair. Long hair grows from the crest, the poll and both sides of the dock.

def _crest(p):
    """How far a place is along the roots of the mane, 0 to 1 from the withers to the poll, or None"""
    import horse_sculpt
    if abs(p.x) > 0.020 or not -1.215 < p.y < -0.575: return None
    return _along(p) if p.z > horse_sculpt.crest(p.y) - FLOOR - 0.030 else None


def _along(p): return min(1, max(0, (p.y + 0.575) / -0.640))


def mane(body, color, style='long', side=-1, count=5200, seed=3, thick=0.0016):
    """[style]: 'long' falls to one [side] (-1: to its right, as on most), 'short' stands off and falls over half the neck, 'hogged' is cut to a brush"""
    look = M.strands('mane %.3f %.3f' % color[:2], color, 1.5, rough=0.45)
    tree = craft.tree_of(body)
    wave = lambda y: math.sin(y * 23 + seed) * 0.5 + math.sin(y * 51 + 2 * seed) * 0.3
    roots = lambda p: _crest(p) is not None
    if style == 'hogged':
        return [craft.coat(body, count, lambda p: 0.075 * min(1, 4 * _along(p) + 0.25, 7 * (1 - _along(p)) + 0.5), 'mane', look, flow=lambda p, n: (p.x * 2, -0.45, 1), lift=0.9, curl=0.05, thick=thick, seed=seed, where=roots, steps=4)]
    long = {'long': 0.34, 'short': 0.20}[style]
    def far(p):
        k = _along(p)
        return long * (1 + 0.16 * wave(p.y)) * min(1, 0.45 + 2.2 * k, 0.75 + 2.5 * (1 - k))
    hair = [craft.coat(body, count, far, 'mane', look, flow=lambda p, n: (side * 0.62, 0.16 + 0.10 * wave(p.y), -1.0), lift=0.40, curl=0.085, thick=thick, seed=seed, where=roots, steps=14, hits=tree, clump=0.62)]
    lock = lambda p: abs(p.x) < 0.045 and -1.285 < p.y < -1.205 and p.z > 1.80
    hair.append(craft.coat(body, count // 6, 0.23 if style == 'long' else 0.13, 'forelock', look, flow=lambda p, n: (p.x * 2.2 + 0.05, -0.80, -0.62), lift=0.35, curl=0.09, thick=thick, seed=seed + 1, where=lock, steps=9, hits=tree, clump=0.70))
    return hair


def tail(body, color, style='long', count=5200, seed=5, thick=0.0019):
    """[style]: 'long' to below the hocks, 'short' above them, 'knotted': bound up for war with a strap"""
    look = M.strands('mane %.3f %.3f' % color[:2], color, 1.5, rough=0.45)
    roots = lambda p: p.y > 0.500 and p.z > 1.02 and abs(p.x) < 0.045
    long = {'long': 0.86, 'short': 0.55, 'knotted': 0.30}[style]
    # Hair from high up lies on top and reaches as far down as the rest
    far = lambda p: long * (0.62 + 0.38 * min(1, max(0, (p.z - 1.02) / 0.35)))
    out = [craft.coat(body, count, far, 'tail', look, flow=lambda p, n: (p.x * 2.0, 0.16 * max(0, (p.z - 1.05) * 3), -1.0), lift=0.20, curl=0.060, thick=thick, seed=seed, where=roots, steps=13, clump=0.50)]
    return out


def dress(body, name='bay', white=(0, 0, 0, 0), blaze=0.0, mane_style='long', tail_style='long', seed=1, side=-1):
    """A whole coat: {kind: [things]}, to be bound to the body by horse_rig.follow"""
    coat = COATS[name]
    paint(body, coat, white, blaze, seed)
    body.data.materials.clear()
    body.data.materials.append(material(name, coat))
    return {'eyes': eyes(), 'mane': mane(body, coat['hair'], mane_style, side, seed=seed + 2), 'tail': tail(body, coat['hair'], tail_style, seed=seed + 4)}
