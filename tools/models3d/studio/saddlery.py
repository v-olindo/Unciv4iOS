"""
Tack as a saddler makes it: straps cut from hide with thickness, dressed edges, a creased line and stitches; buckles with tongue, keeper and punched holes; rivets; cloth with a hem, a fringe and dirt where the
legs rub. tack.py says where things lie on an animal, this file what they are made like.
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
import craft
import materials as M


def _read(tree, name, fac=False):
    a = tree.nodes.new('ShaderNodeAttribute')
    a.attribute_name = name
    return a.outputs['Fac' if fac else 'Color']


def _as(tree, source, to):
    """Another range for a number between 0 and 1"""
    return M._ramp(tree, source, (0.0, (to[0],) * 3), (1.0, (to[1],) * 3))


def leather(name, color=(0.16, 0.070, 0.032), rough=0.46, oiled=0.5):
    """Oiled, handled strap leather: darker where sweat and hands got in, scuffed pale on the raised parts, edges burnished, fine grain and creases across where it bends"""
    m, tree, shader = M._new(name, rough)
    if not tree: return m
    place = M._place(tree)
    zones, patches = M._noise(tree, place, 2.3, 3), M._noise(tree, place, 21, 6, 0.7)
    base = M._ramp(tree, zones, (0.30, tuple(c * (0.66 - 0.25 * oiled) for c in color)), (0.70, tuple(c * 1.10 for c in color)))
    base = M._mixed(tree, base, M._ramp(tree, patches, (0.28, (0.60, 0.56, 0.52)), (0.55, (1, 1, 1)), (0.78, (1.25, 1.22, 1.16))))
    edge = _read(tree, 'edge', True)
    base = M._mixed(tree, base, M._ramp(tree, edge, (0.55, (1, 1, 1)), (0.86, (0.52, 0.48, 0.46)), (1.0, (0.85, 0.78, 0.70))))
    scuffs = M._ramp(tree, M._noise(tree, place, 95, 8, 0.78), (0.60, (0, 0, 0)), (0.72, (1, 1, 1)))
    base = M._blend(tree, base, tuple(min(1, c * 2.1 + 0.03) for c in color), M._ramp(tree, scuffs, (0.0, (0, 0, 0)), (1.0, (0.45,) * 3)))
    tree.links.new(base, shader.inputs['Base Color'])
    tree.links.new(M._ramp(tree, patches, (0.30, (rough * 0.72,) * 3), (0.72, (min(1, rough * 1.55),) * 3)), shader.inputs['Roughness'])
    cells = M._node(tree, 'ShaderNodeTexVoronoi', Scale=520.0, feature='DISTANCE_TO_EDGE')
    tree.links.new(place, cells.inputs['Vector'])
    M._bump(tree, shader, M._ramp(tree, cells.outputs[0], (0.0, (0, 0, 0)), (0.16, (1, 1, 1))), 0.00035, 0.6)
    M._bump(tree, shader, M._noise(tree, place, 60, 5, 0.65), 0.0011, 0.6)
    return m


def thread(name='waxed thread', color=(0.36, 0.28, 0.17)): return M.plain(name, color, 0.6, bumps=400, deep=0.0003)


def _even(points, normals, step, closed):
    """The same line in even, small steps, a little rounded"""
    p, n = np.array([tuple(q) for q in points], float), np.array([tuple(q) for q in normals], float)
    if closed: p, n = np.vstack((p, p[:1])), np.vstack((n, n[:1]))
    far = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))))
    count = max(4, int(far[-1] / step))
    at = np.linspace(0, far[-1], count, endpoint=not closed)
    p, n = (np.stack([np.interp(at, far, a[:, k]) for k in range(3)], 1) for a in (p, n))
    for _ in range(4):
        if closed: p = 0.5 * p + 0.25 * (np.roll(p, 1, 0) + np.roll(p, -1, 0))
        else: p[1:-1] = 0.5 * p[1:-1] + 0.25 * (p[2:] + p[:-2])
        q = 0.5 * n + 0.25 * (np.roll(n, 1, 0) + np.roll(n, -1, 0))
        n = q if closed else np.vstack((n[:1], q[1:-1], n[-1:]))
    return p, n / np.linalg.norm(n, axis=1, keepdims=True), at, far[-1]


def strap(points, normals, wide, thick, name, look, closed=False, stitches=None, seed=1, tip=False, step=0.005):
    """
    A band of hide on its way over a surface, [normals] up: never quite even in width, lying a little higher here and lower there, its edges rounded, a creased line beside them, and with [stitches] (a material)
    sewn along both. [tip]: its end is cut to a point. Returns the strap, and its stitches if there are any, as a list.
    """
    p, n, at, long = _even(points, normals, step, closed)
    count = len(p)
    way = (np.roll(p, -1, 0) - np.roll(p, 1, 0)) if closed else np.gradient(p, axis=0)
    side = np.cross(way, n)
    side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-9)
    up = np.cross(side, way)
    up /= np.maximum(np.linalg.norm(up, axis=1, keepdims=True), 1e-9)
    up *= np.sign((up * n).sum(1, keepdims=True))
    turns = 2 * math.pi * np.round(np.array((long / 0.11, long / 0.37, long / 0.053)).clip(1)) / long  # whole waves, so that closed ones meet
    w = wide * 0.5 * (1 + 0.035 * np.sin(at * turns[0] + seed) + 0.030 * np.sin(at * turns[1] + 2 * seed))
    lift = thick * (0.16 * np.sin(at * turns[1] + 3 * seed) + 0.10 * np.sin(at * turns[2] + seed))
    lean = 0.05 * np.sin(at * turns[1] + 5 * seed)  # one edge a little higher
    if tip: w = w * np.minimum(1, np.sqrt(np.clip((long - at) / (wide * 0.7), 0, 1)) + 0.05)
    # Across: under side, round edge, creased line, slightly domed middle
    profile = [(-0.90, 0.00), (-1.00, 0.30), (-0.98, 0.72), (-0.90, 0.96), (-0.78, 1.00), (-0.715, 0.80), (-0.65, 1.02), (-0.25, 1.10), (0.25, 1.10), (0.65, 1.02), (0.715, 0.80), (0.78, 1.00), (0.90, 0.96), (0.98, 0.72), (1.00, 0.30), (0.90, 0.00)]
    k = len(profile)
    ring = np.array(profile)
    rows = p[:, None] + side[:, None] * (w[:, None] * ring[None, :, 0])[:, :, None] + up[:, None] * (ring[None, :, 1] * thick + lift[:, None] + lean[:, None] * w[:, None] * ring[None, :, 0])[:, :, None]
    faces = []
    for i in range(count if closed else count - 1):
        a, b = i * k, (i + 1) % count * k
        faces += [(a + j, a + (j + 1) % k, b + (j + 1) % k, b + j) for j in range(k)]
    if not closed: faces += [tuple(range(k - 1, -1, -1)), tuple((count - 1) * k + j for j in range(k))]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(rows.reshape(-1, 3).tolist(), [], faces)
    mesh.attributes.new('edge', 'FLOAT', 'POINT').data.foreach_set('value', np.tile(np.abs(ring[:, 0]), count).astype(np.float32))
    b = bmesh.new()
    b.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(mesh)
    b.free()
    out = [craft.add(mesh, name, look)]
    if stitches: out.append(sewn(p, side, up, w * 0.715, thick * 0.98 + lift, at, long, stitches, name + ' stitches'))
    return out


def sewn(p, side, up, off, high, at, long, look, name, gap=0.0058):
    """Two rows of slanting stitches"""
    count = int(long / gap)
    spots = np.linspace(0.01, long - 0.01, count)
    near = np.searchsorted(at, spots).clip(1, len(at) - 1)
    verts, faces = [], []
    ring = [(0, 0.0004), (0.0003, 0), (0, -0.0002), (-0.0003, 0)]
    for s in (-1, 1):
        for i in near:
            way = p[i] - p[i - 1]
            way = way / max(1e-9, np.linalg.norm(way))
            c = p[i] + side[i] * off[i] * s + up[i] * high[i]
            d = way * 0.96 + side[i] * 0.28
            base = len(verts)
            for t, r, h in ((-0.0021, 0.35, -0.0003), (-0.0010, 1.0, 0.0001), (0.0010, 1.0, 0.0001), (0.0021, 0.35, -0.0003)):
                for a, b in ring: verts.append(tuple(c + d * t + side[i] * a * r + up[i] * (b * r + h)))
            for m in range(3): faces += [(base + m * 4 + j, base + m * 4 + (j + 1) % 4, base + m * 4 + 4 + (j + 1) % 4, base + m * 4 + 4 + j) for j in range(4)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    return craft.add(mesh, name, look)


def _frame(at, way, out): return Matrix.Translation(at) @ Matrix((way, out.cross(way).normalized(), out)).transposed().to_4x4()


def buckle(at, way, out, wide, look, hide, kind='d', holes=3):
    """
    Two ends of a strap joined: frame with its tongue, a keeper behind it, punched holes ahead. [at]: on the strap's surface, [way]: along it, towards its free end. [kind]: 'd' as on Roman harness, 'square', 'toggle' of bone
    """
    way, out = way.normalized(), (out - way * out.dot(way.normalized())).normalized()
    f = _frame(at, way, out)
    things, w = [], wide * 0.5
    def rope(points, r, name, material, **more): things.append(craft.rope([f @ Vector(q) for q in points], r, name, material, **more))
    if kind == 'toggle':
        rope([(0.0, -w * 1.5, 0.004), (0.0, -w * 0.7, 0.0055), (0, w * 0.7, 0.0055), (0.0, w * 1.5, 0.004)], [0.0030, 0.0046, 0.0046, 0.0030], 'toggle', look)
        rope([(-0.014, 0, 0.001), (-0.002, -w * 0.25, 0.0095), (0.002, w * 0.25, 0.0095), (0.014, 0, 0.001)], 0.0016, 'toggle loop', hide)
        return things
    if kind == 'd': line = [(0, -w * 1.32, 0.004), (0, w * 1.32, 0.004), (w * 0.8, w * 1.34, 0.0055), (w * 1.5, w * 0.72, 0.006), (w * 1.66, 0, 0.0062), (w * 1.5, -w * 0.72, 0.006), (w * 0.8, -w * 1.34, 0.0055)]
    else: line = [(0, -w * 1.3, 0.004), (0, 0, 0.004), (0, w * 1.3, 0.004), (w * 0.7, w * 1.38, 0.0055), (w * 1.4, w * 1.3, 0.006), (w * 1.45, 0, 0.0062), (w * 1.4, -w * 1.3, 0.006), (w * 0.7, -w * 1.38, 0.0055)]
    rope(line, max(0.0016, wide * 0.085), 'buckle', look, closed=True)
    rope([(-0.0005, 0, 0.0055), (w * 0.8, 0.0006, 0.0088), (w * 1.70, 0, 0.0086)], [0.0017, 0.0017, 0.0011], 'buckle tongue', look)
    for x in (-w * 1.9, w * 3.1):  # keepers hold what is left over
        rope([(x, -w * 1.10, 0.0), (x, -w * 1.06, 0.0048), (x, 0, 0.0062), (x, w * 1.06, 0.0048), (x, w * 1.10, 0.0)], 0.0016, 'keeper', hide, flat=2.2)
    for i in range(holes): things.append(craft.move(craft.lathe([(0, 0.0), (0.0016, 0.0), (0.0016, -0.001), (0, -0.001)], 'hole', M.plain('punched', (0.008, 0.006, 0.005), 0.95), 10), at=(0, 0, 0)))
    for i, t in enumerate(things[-holes:]): t.data.transform(f @ Matrix.Translation((w * (2.2 + 0.9 * (i + 1)), 0, 0.0052)))
    return things


def rivet(at, out, look, size=0.0042):
    d = craft.lathe([(0.0, size * 0.62), (size * 0.5, size * 0.52), (size * 0.88, size * 0.24), (size, 0.0)], 'rivet', look, 14)
    d.data.transform(Matrix.Translation(at) @ out.to_track_quat('Z', 'Y').to_matrix().to_4x4())
    return d


def blanket(name, color, dirt=0.5, hem=None, threads=430, stripes=None):
    """
    Wool from a hand loom for spread(), which brings `where` (share along, share down, metres to the hem): thick and thin threads, uneven dye, felted, dusted with hair and dirt towards the hem, [hem]: colour of its
    border, [stripes]: [(from, to metres from the hem, colour)]
    """
    m, tree, shader = M._new(name, 0.92)
    if not tree: return m
    place, do, (uv, u, v) = M._place(tree), _math(tree), _weave_place(tree)
    slub = M._noise(tree, uv, 130, 3, 0.7)
    a, b = (do('ABSOLUTE', do('SINE', do('MULTIPLY', do('ADD', x, do('MULTIPLY', slub, 0.0016)), threads * math.pi * k))) for x, k in ((u, 0.55), (v, 1.0)))
    weave = do('MAXIMUM', do('MULTIPLY', a, 0.55), b)  # the weft covers the warp
    tint = M._mixed(tree, color, M._ramp(tree, weave, (0.0, (0.62, 0.60, 0.58)), (0.9, (1.06, 1.05, 1.04))))
    tint.node.name = 'thread contrast'
    split = tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(_read(tree, 'where'), split.inputs[0])
    def band(a, b):
        def soft(x, up): return M._ramp(tree, split.outputs[2], (max(0, x - 0.0015), (0, 0, 0) if up else (1, 1, 1)), (min(1, x + 0.0015), (1, 1, 1) if up else (0, 0, 0)))
        return soft(b, False) if a <= 0 else M._mixed(tree, soft(a, True), soft(b, False))
    for a, b, c in ([(0, 0.030, hem)] if hem else []) + list(stripes or []): tint = M._blend(tree, tint, c, band(a, b))
    tint = M._mixed(tree, tint, M._ramp(tree, M._noise(tree, place, 4.5, 5), (0.30, (0.74, 0.71, 0.66)), (0.66, (1.05, 1.04, 1.02))))  # washed and bleached unevenly
    tint = M._mixed(tree, tint, M._ramp(tree, M._noise(tree, place, 48, 6, 0.75), (0.30, (0.80, 0.77, 0.73)), (0.60, (1, 1, 1))))
    low = M._ramp(tree, split.outputs[1], (0.45, (0, 0, 0)), (1.0, (dirt,) * 3))
    tint = M._blend(tree, tint, (0.215, 0.160, 0.105), M._mixed(tree, low, M._ramp(tree, M._noise(tree, place, 9, 7, 0.7), (0.38, (0.05,) * 3), (0.66, (1, 1, 1)))))
    tint = _of_nation(tree, tint, color)
    tree.links.new(tint, shader.inputs['Base Color'])
    shader.inputs['Sheen Weight'].default_value, shader.inputs['Sheen Roughness'].default_value = 0.35, 0.5
    M._bump(tree, shader, weave, 0.0009, 0.7)
    M._bump(tree, shader, M._noise(tree, place, 130, 4, 0.7), 0.0016, 0.5)
    return m


def painted(name, color=(0.80, 0.80, 0.80), under=(0.34, 0.22, 0.12), worn=0.5):
    """Limewash and pigment on hide or boards: brushed on unevenly, cracked, chipped to what is beneath, scored by blows, muddy at the rim"""
    m, tree, shader = M._new(name, 0.62)
    if not tree: return m
    place = M._place(tree)
    brushed = tree.nodes.new('ShaderNodeMapping')
    brushed.inputs['Scale'].default_value = (70, 9, 9)
    tree.links.new(place, brushed.inputs[0])
    tint = M._mixed(tree, color, M._ramp(tree, M._noise(tree, brushed.outputs[0], 1.0, 4, 0.7), (0.30, (0.86, 0.85, 0.83)), (0.66, (1.04, 1.04, 1.03))))
    tint = M._mixed(tree, tint, M._ramp(tree, M._noise(tree, place, 7, 7, 0.7), (0.34, (0.70, 0.66, 0.60)), (0.60, (1, 1, 1))))
    cells = M._node(tree, 'ShaderNodeTexVoronoi', Scale=46.0, feature='DISTANCE_TO_EDGE')
    tree.links.new(place, cells.inputs['Vector'])
    crack = M._ramp(tree, cells.outputs[0], (0.0, (0.55, 0.52, 0.48)), (0.035, (1, 1, 1)))
    tint = M._mixed(tree, tint, crack, k=0.7)
    chips = M._ramp(tree, M._noise(tree, place, 17, 10, 0.72), (0.60 + 0.06 * (1 - worn), (0, 0, 0)), (0.625 + 0.06 * (1 - worn), (1, 1, 1)))
    scores = M._node(tree, 'ShaderNodeTexWave', Scale=1.9, Distortion=9.0, Detail=1.0)
    scores.inputs['Detail Scale'].default_value = 0.7
    tree.links.new(place, scores.inputs['Vector'])
    cuts = M._mixed(tree, M._ramp(tree, scores.outputs[1], (0.9965, (0, 0, 0)), (0.999, (1, 1, 1))), M._ramp(tree, M._noise(tree, place, 4, 2), (0.50, (0, 0, 0)), (0.56, (1, 1, 1))))
    gone = M._mixed(tree, chips, cuts, 'LIGHTEN')
    tint = M._blend(tree, _of_nation(tree, tint, color), under, gone)
    tree.links.new(tint, shader.inputs['Base Color'])
    M._bump(tree, shader, M._mixed(tree, gone, (1, 1, 1), 'DIFFERENCE'), 0.0011, 0.9)
    M._bump(tree, shader, M._noise(tree, place, 30, 4), 0.0016, 0.4)
    return m


def coarser(things):
    """
    For the bake: patterns finer than two dots of the phone's picture would only sparkle there. Mail gets rings it can hold, and less contrast; threads are evened out.
    """
    was = bpy.data.materials.get('mail')
    if was:
        new = ringmail('mail for the phone', (0.20, 0.195, 0.19), rings=46, rust=0.25, deep=0.45)
        for t in things:
            for i, m in enumerate(t.data.materials):
                if m == was: t.data.materials[i] = new
    for m in bpy.data.materials:
        for n in m.node_tree.nodes if m.node_tree else ():
            if n.name.startswith('thread contrast'): n.inputs[0].default_value = 0.35


def boxed(thing, size=1.0):
    """
    Where a thread or a ring of this cloth is, as picture coordinates in metres: each face is looked at from whichever side it faces most, so weave and mail are nowhere stretched
    """
    mesh = thing.data
    if mesh.uv_layers.get('weave'): return thing
    layer = mesh.uv_layers.new(name='weave', do_init=False)
    n = np.empty(len(mesh.polygons) * 3, np.float32)
    mesh.polygons.foreach_get('normal', n)
    n = np.abs(n.reshape(-1, 3))
    total = np.empty(len(mesh.polygons), np.int32)
    mesh.polygons.foreach_get('loop_total', total)
    corner = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get('vertex_index', corner)
    p = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get('co', p)
    p = p.reshape(-1, 3)[corner]
    most = np.repeat(np.argmax(n * (1.0, 1.0, 0.8), 1), total)
    u = np.where(most == 0, p[:, 1], p[:, 0])
    v = np.where(most == 2, p[:, 1], p[:, 2])
    layer.data.foreach_set('uv', (np.stack((u, v), 1) * size).astype(np.float32).ravel())
    return thing


def _math(tree):
    def do(kind, *values):
        n = tree.nodes.new('ShaderNodeMath')
        n.operation = kind
        for i, v in enumerate(values):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: tree.links.new(v, n.inputs[i])
        return n.outputs[0]
    return do


def _weave_place(tree):
    at = tree.nodes.new('ShaderNodeUVMap')
    at.uv_map = 'weave'
    split = tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(at.outputs[0], split.inputs[0])
    return at.outputs[0], split.outputs[0], split.outputs[1]


def wool(name, color, threads=900, folds=1.0, dirt=0.25, soft=0.3, rough=0.9):
    """Cloth of garments, for things that are boxed(): [threads] to the metre, each a little thicker or paler than the next, small creases where it is pulled, sweat and dust"""
    m, tree, shader = M._new(name, rough)
    if not tree: return m
    do, (uv, u, v), place = _math(tree), _weave_place(tree), M._place(tree)
    slub = M._noise(tree, uv, 160, 3, 0.7)
    def thread(x): return do('ABSOLUTE', do('SINE', do('MULTIPLY', do('ADD', x, do('MULTIPLY', slub, 0.0009)), threads * math.pi)))
    a, b = thread(u), thread(v)
    over = do('GREATER_THAN', do('SINE', do('MULTIPLY', do('ADD', u, v), threads * math.pi)), 0.0)  # twill
    weave = do('MAXIMUM', do('MULTIPLY', a, do('ADD', 0.72, do('MULTIPLY', over, 0.28))), do('MULTIPLY', b, do('SUBTRACT', 1.0, do('MULTIPLY', over, 0.28))))
    tint = M._mixed(tree, color, M._ramp(tree, weave, (0.0, (0.60, 0.58, 0.56)), (0.9, (1.05, 1.04, 1.03))))
    tint.node.name = 'thread contrast'
    stretched = tree.nodes.new('ShaderNodeMapping')
    stretched.inputs['Scale'].default_value = (12, 900, 1)
    tree.links.new(uv, stretched.inputs[0])
    tint = M._mixed(tree, tint, M._ramp(tree, M._noise(tree, stretched.outputs[0], 1.0, 2), (0.30, (0.88, 0.87, 0.85)), (0.70, (1.06, 1.06, 1.05))))  # no two threads took the dye alike
    tint = M._mixed(tree, tint, M._ramp(tree, M._noise(tree, place, 5.5, 5), (0.30, (0.76, 0.73, 0.69)), (0.62, (1.03, 1.02, 1.0))))
    tint = M._mixed(tree, tint, M._ramp(tree, M._noise(tree, place, 38, 7, 0.75), (0.34, (1 - 0.6 * dirt, 1 - 0.7 * dirt, 1 - 0.8 * dirt)), (0.56, (1, 1, 1))))
    tint = _of_nation(tree, tint, color)
    tree.links.new(tint, shader.inputs['Base Color'])
    shader.inputs['Sheen Weight'].default_value, shader.inputs['Sheen Roughness'].default_value = soft, 0.45
    M._bump(tree, shader, weave, 0.0005, 0.7)
    creases = tree.nodes.new('ShaderNodeMapping')
    creases.inputs['Scale'].default_value = (1.0, 1.0, 0.42)
    tree.links.new(place, creases.inputs[0])
    M._bump(tree, shader, M._noise(tree, creases.outputs[0], 19, 3, 0.55), 0.010 * folds, 0.55)
    M._bump(tree, shader, M._noise(tree, place, 62, 3, 0.6), 0.0022 * folds, 0.5)
    return m


def ringmail(name, color=(0.36, 0.35, 0.34), rings=118, rust=0.35, deep=0.10):
    """Riveted rings, each through four others, for things that are boxed(): dark between, polished where they rub, a little rust where they do not"""
    m, tree, shader = M._new(name, 0.38)
    if not tree: return m
    do, (uv, u, v), place = _math(tree), _weave_place(tree), M._place(tree)
    def row(shift):
        y = do('ADD', do('MULTIPLY', v, rings * 0.5), shift)
        x = do('ADD', do('MULTIPLY', u, rings), shift)
        a, b = do('SUBTRACT', do('FRACT', x), 0.5), do('SUBTRACT', do('FRACT', y), 0.5)
        r = do('SQRT', do('ADD', do('MULTIPLY', a, a), do('MULTIPLY', do('MULTIPLY', b, b), 1.9)))
        wire = do('SUBTRACT', 1.0, do('MINIMUM', do('MULTIPLY', do('ABSOLUTE', do('SUBTRACT', r, 0.47)), 7.0), 1.0))
        return do('MULTIPLY', do('SQRT', do('MAXIMUM', wire, 0.0)), do('ADD', 0.70, do('MULTIPLY', a, 0.55 if shift else -0.55)))  # every ring leans: one side over its neighbour, one under
    high = do('MAXIMUM', row(0.0), row(0.5))
    tint = M._ramp(tree, high, (0.10, tuple(c * deep for c in color)), (0.50, color), (0.95, tuple(min(1, c * (1.1 + 4 * (0.2 - min(0.2, deep)))) for c in color)))
    tint = M._mixed(tree, tint, M._ramp(tree, M._noise(tree, place, 6, 6, 0.7), (0.32, (0.62, 0.60, 0.58)), (0.60, (1, 1, 1))))
    tint = M._blend(tree, tint, (0.13, 0.055, 0.022), M._ramp(tree, M._noise(tree, place, 15, 8, 0.75), (0.56, (0, 0, 0)), (0.74, (rust,) * 3)))
    tree.links.new(tint, shader.inputs['Base Color'])
    M._bump(tree, shader, high, 0.0022, 1.0)
    return m


def border(cloth):
    """Corners of a sheet's rim in order: [(place, normal)]"""
    b = bmesh.new()
    b.from_mesh(cloth.data)
    edges = {e for e in b.edges if e.is_boundary}
    at = {}
    for e in edges:
        for v in e.verts: at.setdefault(v, []).append(e)
    start = next(iter(edges)).verts[0]
    out, v, before = [], start, None
    while True:
        out.append((v.co.copy(), v.normal.copy()))
        e = next((e for e in at[v] if e is not before), None)
        if e is None: break
        before, v = e, e.other_vert(v)
        if v is start: break
    b.free()
    return out


def finished(cloth, look=None, thick=0.006, roll=0.0042, fringe=0.0, yarn=(0.5, 0.45, 0.38), seed=1, skip=lambda p: False, lift=0.001):
    """
    A cut sheet becomes a blanket: thick, its rim turned over and sewn ([roll]: of what radius), and with [fringe]: twisted ends of yarn that long, each hanging as it likes. Returns (the things added, its upper side, [lift] metres higher).
    """
    import horse_fur as fur
    rim = border(cloth)
    out = []
    if roll:
        line = rim[::3]
        out.append(craft.rope([p + n * thick * 0.5 for p, n in line], [roll * (1 + 0.10 * math.sin(i * 1.7 + seed)) for i in range(len(line))], 'hem', look or cloth.data.materials[0], closed=True, sides=3))
    if fringe:
        rnd = np.random.default_rng(seed)
        middle = sum((p for p, _ in rim), Vector()) / len(rim)
        rows, tints, side = [], [], []
        far = 0.0
        for (p, n), (q, _) in zip(rim, rim[1:] + rim[:1]):
            far += (q - p).length
            if skip(p): continue
            while far > 0.0062:
                far -= 0.0062
                away = (p - middle)
                away = (away - n * away.dot(n)).normalized()
                d = (away * 0.55 + Vector((0, 0, -1)) + Vector(rnd.normal(0, 0.13, 3))).normalized()
                start = p.lerp(q, rnd.random())
                long = fringe * rnd.uniform(0.75, 1.15)
                for s in range(7):  # fibres of one twisted end
                    a = s * 0.9 + rnd.uniform(0, 0.4)
                    x = n.cross(d).normalized()
                    t = np.linspace(0, 1, 9)
                    turn = a + t * 14
                    open_ = 0.0011 + 0.0016 * t ** 3
                    c = np.array(start)[None] + np.outer(t * long, np.array(d)) + np.outer(np.cos(turn) * open_, np.array(x)) + np.outer(np.sin(turn) * open_ + 0.002, np.array(n))
                    rows.append(c)
                    tints.append(np.array(yarn) * rnd.uniform(0.7, 1.15))
        out.append(fur.strands('fringe', np.array(rows), np.full((len(rows), 9), 0.00055), np.array(tints), fur.hair_look('yarn', 0.6, 0.6)))
    sheet = craft.from_bmesh(_copy(cloth, thick * 0.5 + lift), 'saddle sheet')  # what may not be sunk into, see Rider.above
    sheet.hide_render = True
    craft.modify(cloth, 'SOLIDIFY', thickness=thick, offset=0.0)
    craft.settle(cloth)
    return out, sheet


def _copy(thing, lift):
    b = bmesh.new()
    b.from_mesh(thing.data)
    b.normal_update()
    for v, n in [(v, v.normal.copy()) for v in b.verts]: v.co += n * lift
    return b


METALS = ('bronze', 'iron', 'steel', 'silver', 'gold', 'brass', 'copper', 'mail', 'tin', 'scale')


NATION = (0.80, 0.80, 0.80)  # what the game multiplies with the colours of a nation


def _of_nation(tree, tint, color):
    """Where a colour is the nation's, pictures can show one: see nation()"""
    if color != NATION: return tint
    n = tree.nodes.new('ShaderNodeMix')
    n.data_type, n.blend_type, n.name = 'RGBA', 'MULTIPLY', 'nation'
    n.inputs[0].default_value, n.inputs[7].default_value = 1.0, (1, 1, 1, 1)
    tree.links.new(tint, n.inputs[6])
    return n.outputs[2]


def nation(first=(0.50, 0.060, 0.045), second=(0.86, 0.66, 0.20), seconds=()):
    """For pictures: [seconds]: names of materials that are of the second colour"""
    for m in bpy.data.materials:
        node = m.node_tree and m.node_tree.nodes.get('nation')
        if node: node.inputs[7].default_value = (*(second if m.name.startswith(tuple(seconds) or ('-',)) else first), 1)


def gleam(on=True):
    """Metal is not metal while it is baked, or its colour would be black; for pictures it is"""
    for m in bpy.data.materials:
        if m.use_nodes and any(k in m.name.lower() for k in METALS):
            for n in m.node_tree.nodes:
                if n.type == 'BSDF_PRINCIPLED': n.inputs['Metallic'].default_value = 0.92 if on else 0.0
