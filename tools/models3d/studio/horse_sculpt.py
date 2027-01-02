"""
From the sculpt of a real mare (Ping Pong by artylobster, CC BY 4.0, see fetch_animals.py) to the bare, symmetrical high body every horse of the game is made of.
The sculpt has its mane, forelock and tail in one piece with the skin. They are told by their colour, cut out, and crest, poll, dock and the cleft beneath it are modelled anew;
then one side, the one her mane does not hide, is mirrored. Looks along -y, stands at 0, metres: 1.50 m at the withers.
  blender/bin/python studio/horse_sculpt.py     makes it and keeps it in the work folder
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # before bmesh, which it brings along
import bmesh
import numpy as np
from mathutils import Matrix, Vector
import craft
import fetch_animals

UNIT = 0.016  # metres of one of the sculpt's units
HAIR = (0.215, 0.215, 0.220)  # its mane and tail, as painted


def raw():
    """The sculpt in one piece, turned so that it looks along -y with its middle at x = 0, and the colour of each of its points"""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=fetch_animals.fetch('horse'))
    bpy.context.view_layer.update()
    b = bmesh.new()
    for o in set(bpy.data.objects) - before:
        if o.type == 'MESH':
            o.data.transform(o.matrix_world)
            b.from_mesh(o.data)
        bpy.data.objects.remove(o)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-3)  # cut up for its file
    thing = craft.from_bmesh(b, 'sculpt')
    mesh = thing.data
    # The barrel tells where it looks: halfway between its sides is the middle
    def places():
        p = np.empty(len(mesh.vertices) * 3, np.float32)
        mesh.vertices.foreach_get('co', p)
        return p.reshape(-1, 3)
    p = places()
    tall = p[:, 2].max()
    barrel = p[(p[:, 2] > 0.5 * tall) & (p[:, 2] < 0.7 * tall)][:, :2]
    _, axes = np.linalg.eigh(np.cov((barrel - barrel.mean(0)).T))
    way = axes[:, 1] * np.sign((p[p[:, 2] > 0.85 * tall][:, :2].mean(0) - barrel.mean(0)) @ axes[:, 1])
    mesh.transform(Matrix.Rotation(-math.pi / 2 - math.atan2(way[1], way[0]), 4, 'Z') @ Matrix.Translation((-barrel[:, 0].mean(), -barrel[:, 1].mean(), 0)))
    p = places()
    rows = [(y, (s.min() + s.max()) / 2) for y in range(-50, 26, 3) for s in [p[(abs(p[:, 1] - y) < 1.2) & (p[:, 2] > 60) & (p[:, 2] < 85)][:, 0]]]
    slope, shift = np.polyfit(*np.array(rows).T, 1)
    mesh.transform(Matrix.Scale(UNIT, 4) @ Matrix.Rotation(math.atan(slope), 4, 'Z') @ Matrix.Translation((-shift, 0, 0)))
    image = next(i for i in bpy.data.images if i.size[0] > 0)
    a = np.empty(len(image.pixels), np.float32)
    image.pixels.foreach_get(a)
    a = a.reshape(image.size[1], image.size[0], 4)
    uv, of = np.empty(len(mesh.loops) * 2, np.float32), np.empty(len(mesh.loops), np.int32)
    mesh.uv_layers[0].data.foreach_get('uv', uv)
    mesh.loops.foreach_get('vertex_index', of)
    x, y = (np.clip((uv[k::2] * image.size[k]).astype(int), 0, image.size[k] - 1) for k in (0, 1))
    count = np.maximum(np.bincount(of, minlength=len(p)), 1)
    colors = np.stack([np.bincount(of, a[y, x, k], len(p)) / count for k in range(3)], 1)
    mesh.uv_layers.remove(mesh.uv_layers[0])
    mesh.materials.clear()
    return thing, colors


def _grown(mesh, chosen, rings):
    """Chosen vertices and their neighbours"""
    edges = np.empty(len(mesh.edges) * 2, np.int32)
    mesh.edges.foreach_get('vertices', edges)
    edges = edges.reshape(-1, 2)
    for _ in range(rings):
        near = chosen[edges].any(1)
        chosen = chosen.copy()
        chosen[edges[near].ravel()] = True
    return chosen


def smooth_where(thing, where, factor, rounds):
    """[where]: place → how much, 0 to 1"""
    g = thing.vertex_groups.new(name='smooth')
    for v in thing.data.vertices:
        k = where(v.co)
        if k > 0.01: g.add((v.index,), min(1.0, k), 'REPLACE')
    craft.modify(thing, 'SMOOTH', factor=factor, iterations=rounds, vertex_group='smooth')
    craft.settle(thing)
    thing.vertex_groups.remove(thing.vertex_groups['smooth'])


def ramp(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


# The line of crest and withers under the mane, (y, z), from the poll back
CREST = ((-1.19, 1.862), (-1.10, 1.826), (-1.02, 1.790), (-0.90, 1.724), (-0.82, 1.675), (-0.74, 1.620), (-0.66, 1.570), (-0.58, 1.532), (-0.50, 1.512))
# and of the forehead and poll, where the forelock grew and filled the gap between the ears
POLL = ((-1.46, 1.738), (-1.42, 1.780), (-1.38, 1.812), (-1.34, 1.835), (-1.30, 1.849), (-1.26, 1.857), (-1.22, 1.858), (-1.18, 1.851), (-1.14, 1.838), (-1.10, 1.820))


def crest(y): return float(np.interp(y, [c[0] for c in CREST], [c[1] for c in CREST]))


def bare():
    """The body without any hair, closed, symmetrical"""
    thing, colors = raw()
    mesh = thing.data
    p = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get('co', p)
    p = p.reshape(-1, 3)
    x, y, z = p.T
    grey = np.abs(colors - HAIR).max(1) < 0.022
    tail = grey & (y > 0.42) & (z > 0.3) & ((z > 0.80) | (y > 0.47))
    forelock = grey & (y < -1.14) & (z > 1.66) & (np.abs(x) < 0.085) & (z > 1.60 - (y + 1.42) * 0.55)
    line = np.interp(y, [c[0] for c in CREST], [c[1] for c in CREST])
    mane = (y > -1.24) & (y < -0.56) & (z > line - 0.030) & ((np.abs(x) < 0.030) | (grey & (np.abs(x) < 0.05) & (z > line - 0.012)))
    gone = _grown(mesh, tail, 3) | _grown(mesh, forelock, 3) | _grown(mesh, mane, 1)
    b = bmesh.new()
    b.from_mesh(mesh)
    b.verts.ensure_lookup_table()
    bmesh.ops.delete(b, geom=[b.verts[i] for i in np.flatnonzero(gone)], context='VERTS')
    bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 0, 0), plane_no=(1, 0, 0), clear_inner=True, dist=1e-6)
    # What is left of hair hangs loose now
    left, islands = set(b.verts), []
    while left:
        part, stack = [], [left.pop()]
        while stack:
            v = stack.pop()
            part.append(v)
            for e in v.link_edges:
                o = e.other_vert(v)
                if o in left:
                    left.discard(o)
                    stack.append(o)
        islands.append(part)
    most = max(islands, key=len)
    bmesh.ops.delete(b, geom=[v for i in islands if i is not most for v in i], context='VERTS')
    half = craft.from_bmesh(b, 'half')
    bpy.data.objects.remove(thing)
    craft.modify(half, 'MIRROR', use_clip=True, merge_threshold=0.0015)
    craft.settle(half)
    b = bmesh.new()
    b.from_mesh(half.data)
    bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0)
    bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4])
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    for _ in range(3):  # where loops touch, one after the other
        open_ = [e for e in b.edges if e.is_boundary]
        if not open_: break
        bmesh.ops.triangle_fill(b, edges=open_, use_beauty=True)
        bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    print('open edges after filling:', sum(1 for e in b.edges if e.is_boundary))
    b.to_mesh(half.data)
    b.free()
    return half


def over_skull():
    """What is to be taken away over the poll, with what the forelock left of the ears: a block whose underside is the dome of the skull"""
    b = bmesh.new()
    xs, rows = [0.152 * k / 12 for k in range(-12, 13)], []
    for y, z in POLL: rows.append([b.verts.new((x, y, z - 2.2 * x * x - 60 * x ** 4)) for x in xs])
    top = [[b.verts.new((v.co.x, v.co.y, 2.2)) for v in row] for row in rows]
    for under, grid in ((True, rows), (False, top)):
        for r in range(len(rows) - 1):
            for k in range(len(xs) - 1): b.faces.new((grid[r][k], grid[r][k + 1], grid[r + 1][k + 1], grid[r + 1][k]))
    for r in range(len(rows) - 1):
        for k in (0, -1): b.faces.new((rows[r][k], rows[r + 1][k], top[r + 1][k], top[r][k]))
    for k in range(len(xs) - 1):
        for r in (0, -1): b.faces.new((rows[r][k], rows[r][k + 1], top[r][k + 1], top[r][k]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    return craft.from_bmesh(b, 'over the skull')


def ear(s):
    """A leaf rolled into a funnel: almost closed at its root, open ahead and outwards, its tip curved inwards. [s]: 1 left, -1 right"""
    def at(t, *row): return float(np.interp(t, (0, 0.2, 0.45, 0.7, 0.88, 1), row))
    b, rings = bmesh.new(), []
    for i in range(15):
        t = i / 14
        r, arc = at(t, 0.024, 0.031, 0.033, 0.026, 0.0145, 0.003), math.radians(at(t, 340, 300, 245, 205, 180, 150))
        middle = Vector((s * (0.066 + 0.045 * t - 0.030 * t ** 3), -1.245 - 0.016 * t - 0.022 * t ** 3, 1.822 + 0.185 * t))
        look = math.radians(28)  # where it opens, from straight ahead to the side
        ring = []
        for k in range(15):
            a = math.pi + look + arc * (k / 14 - 0.5)
            ring.append(b.verts.new(middle + Vector((s * math.sin(a) * r, -math.cos(a) * r * 1.15, 0.010 * math.cos(a - look) * (1 - t)))))
        rings.append(ring)
    for one, two in zip(rings, rings[1:]):
        for k in range(14): b.faces.new((one[k], one[k + 1], two[k + 1], two[k]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    shell = craft.from_bmesh(b, 'ear')
    craft.modify(shell, 'SUBSURF', levels=1)
    craft.modify(shell, 'SOLIDIFY', thickness=0.0095, offset=0.0)
    craft.settle(shell)
    root = craft.rope([(s * 0.060, -1.243, 1.795), (s * 0.066, -1.245, 1.825), (s * 0.073, -1.248, 1.850)], [0.034, 0.030, 0.022], 'root of the ear', sides=6)
    return craft.join([shell, root], 'ear')


def body(voxel=0.0042):
    """The same with poll, crest, dock and cleft modelled in clay, fused with it and smoothed there; eyeballs are cut free, as they get balls of their own"""
    thing = bare()
    fine = thing.copy()
    fine.data = thing.data.copy()
    bpy.context.collection.objects.link(fine)
    clay = [
        craft.rope([(0, 0.430, 1.400), (0, 0.480, 1.320), (0, 0.490, 1.200), (0, 0.475, 1.080), (0, 0.430, 0.985), (0, 0.360, 0.940)], [0.040, 0.046, 0.046, 0.042, 0.038, 0.030], 'cleft', sides=6),
        craft.rope([(0, 0.400, 1.425), (0, 0.480, 1.415), (0, 0.545, 1.375), (0, 0.585, 1.290), (0, 0.600, 1.180), (0, 0.602, 1.080)], [0.030, 0.036, 0.034, 0.028, 0.021, 0.010], 'dock', sides=6),
    ]
    thing = craft.join([thing, *clay], 'horse')
    craft.modify(thing, 'REMESH', mode='VOXEL', voxel_size=voxel, adaptivity=0.0)
    craft.settle(thing)
    block = over_skull()
    craft.modify(thing, 'BOOLEAN', operation='DIFFERENCE', object=block, solver='EXACT')
    craft.settle(thing)
    bpy.data.objects.remove(block)
    thing = craft.join([thing, ear(1), ear(-1)], 'horse')
    craft.modify(thing, 'REMESH', mode='VOXEL', voxel_size=voxel, adaptivity=0.0)
    craft.settle(thing)
    def scars(p):
        x = abs(p.x)
        poll = ramp(0.115, 0.085, x) * ramp(-1.47, -1.40, p.y) * ramp(-1.02, -1.10, p.y) * ramp(1.68, 1.74, p.z) * ramp(1.90, 1.86, p.z)
        ridge = ramp(0.060, 0.030, x) * ramp(-1.22, -1.16, p.y) * ramp(-0.46, -0.54, p.y) * ramp(-0.07, -0.035, p.z - crest(p.y))
        behind = ramp(0.085, 0.045, x) * ramp(0.36, 0.42, p.y) * ramp(0.86, 0.95, p.z)
        return max(poll, ridge, behind)
    smooth_where(thing, scars, 0.6, 30)
    craft.modify(thing, 'SMOOTH', factor=0.35, iterations=2)
    craft.settle(thing)
    # Lids, lips and nostrils are finer than that clay: twice as many points there, laid back onto the sculpt
    def face(p):  # but not where the forelock was
        return ramp(-1.24, -1.30, p.y) * max(ramp(1.745, 1.705, p.z), ramp(0.088, 0.102, abs(p.x)) * ramp(1.80, 1.775, p.z))
    b = bmesh.new()
    b.from_mesh(thing.data)
    bmesh.ops.subdivide_edges(b, edges=[e for e in b.edges if all(face(v.co) > 0.02 for v in e.verts)], cuts=1, use_grid_fill=True)
    bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4])
    b.to_mesh(thing.data)
    b.free()
    g = thing.vertex_groups.new(name='face')
    for v in thing.data.vertices:
        k = face(v.co)
        if k > 0.01: g.add((v.index,), k, 'REPLACE')
    craft.modify(thing, 'SHRINKWRAP', target=fine, wrap_method='NEAREST_SURFACEPOINT', vertex_group='face')
    craft.settle(thing)
    thing.vertex_groups.clear()
    bpy.data.objects.remove(fine)
    thing.data.polygons.foreach_set('use_smooth', [True] * len(thing.data.polygons))
    return thing


def cage(high, faces=26000, voxel=0.0058):
    """The same form in even squares whose rings run round legs, neck and trunk, by Blender's QuadriFlow: what is weighted and bent"""
    thing = high.copy()
    thing.data = high.data.copy()
    bpy.context.collection.objects.link(thing)
    thing.name = 'cage'
    craft.modify(thing, 'REMESH', mode='VOXEL', voxel_size=voxel)
    craft.settle(thing)
    craft.modify(thing, 'DECIMATE', ratio=0.45)
    craft.settle(thing)
    b = bmesh.new()
    b.from_mesh(thing.data)
    bmesh.ops.triangulate(b, faces=b.faces)
    bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=2e-5)
    bmesh.ops.triangulate(b, faces=b.faces)
    bmesh.ops.scale(b, vec=(20, 20, 20), verts=b.verts)  # it refuses edges shorter than a tenth of a millimetre
    b.to_mesh(thing.data)
    b.free()
    dense = thing.data.copy()
    for seed in range(1, 9):  # not every attempt is free of stretched squares, and the same seed need not give the same
        thing.data = dense.copy()
        bpy.ops.object.select_all(action='DESELECT')
        thing.select_set(True)
        bpy.context.view_layer.objects.active = thing
        thing.data.use_mirror_x = True
        done = bpy.ops.object.quadriflow_remesh(use_mesh_symmetry=True, use_preserve_boundary=True, mode='FACES', target_faces=faces, seed=seed)
        assert done == {'FINISHED'}, 'QuadriFlow did not take it'
        b = bmesh.new()
        b.from_mesh(thing.data)
        bmesh.ops.scale(b, vec=(0.05, 0.05, 0.05), verts=b.verts)
        rim = [v for v in b.verts if v.is_boundary]  # the two halves meet in the middle
        for v in rim:
            if abs(v.co.x) < 0.006: v.co.x = 0
        bmesh.ops.remove_doubles(b, verts=rim, dist=0.002)
        areas = sorted(f.calc_area() for f in b.faces)
        flaws = sum(1 for e in b.edges if not e.is_manifold), areas[-1] / areas[len(areas) // 2]
        b.to_mesh(thing.data)
        b.free()
        print('cage, attempt', seed, 'open or double edges', flaws[0], 'largest square', round(flaws[1], 1), 'times the usual')
        if flaws[0] <= 8 and flaws[1] < 10: break  # a few double edges inside the ears do no harm to weights; the tips of the ears are some seven
    else: raise Exception('No sound cage')
    craft.modify(thing, 'SHRINKWRAP', target=high, wrap_method='NEAREST_SURFACEPOINT')
    craft.settle(thing)
    return thing


def kept():
    """[high, cage], from the work folder once they are made"""
    path = os.path.join(os.environ.get('STUDIO_WORK') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work'), 'horse-bare.blend')
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        was = list(bpy.data.objects)
        high = body()
        both = [high, cage(high)]
        bpy.data.libraries.write(path, set(both), compress=True)
        return both
    with bpy.data.libraries.load(path) as (there, here): here.objects = ['horse', 'cage']
    for o in here.objects: bpy.context.collection.objects.link(o)
    return list(here.objects)


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for o in kept(): print(o.name, len(o.data.vertices), 'points', [round(v, 3) for v in o.dimensions])
