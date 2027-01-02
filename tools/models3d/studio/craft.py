"""The modelling itself: what a modeller does by hand in Blender, one function for each operation. Metres, z up, everybody looks along -y."""
import math
import os
import random
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


def add(mesh, name, material=None, smooth=True):
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(thing)
    if material: mesh.materials.append(material)
    if smooth and len(mesh.polygons): mesh.polygons.foreach_set('use_smooth', [True] * len(mesh.polygons))
    return thing


def from_bmesh(b, name, material=None):
    mesh = bpy.data.meshes.new(name)
    b.to_mesh(mesh)
    b.free()
    return add(mesh, name, material)


def settle(thing):
    """Applies all modifiers and shape keys"""
    data = bpy.data.meshes.new_from_object(thing.evaluated_get(bpy.context.evaluated_depsgraph_get()), preserve_all_data_layers=True, depsgraph=bpy.context.evaluated_depsgraph_get())
    thing.modifiers.clear()
    thing.data = data
    return thing


def modify(thing, kind, **settings):
    m = thing.modifiers.new(kind.lower(), kind)
    for key, value in settings.items(): setattr(m, key, value)
    return m


def tree_of(thing):
    return BVHTree.FromObject(thing, bpy.context.evaluated_depsgraph_get())


def skin_of(body, where, name, material=None, off=0.0):
    """A garment cut from the body's own surface: the faces whose middles are [where], lifted off by [off] (a number or a function of the place)"""
    b = bmesh.new()
    b.from_mesh(body.data)
    bmesh.ops.delete(b, geom=[f for f in b.faces if not where(f.calc_center_median())], context='FACES')
    b.normal_update()
    b.verts.ensure_lookup_table()
    for v, n in [(v, v.normal.copy()) for v in b.verts]: v.co += n * (off(v.co) if callable(off) else off)
    out = from_bmesh(b, name)
    out.data.materials.clear()
    if material: out.data.materials.append(material)
    return out


def rope(points, radius, name, material=None, closed=False, flat=1.0, sides=3):
    """A cord, strap or strand along points. [radius]: one, or one for each. [flat]: width against thickness."""
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions, curve.bevel_depth, curve.bevel_resolution, curve.resolution_u = '3D', 1.0, sides, 4
    line = curve.splines.new('NURBS')
    line.points.add(len(points) - 1)
    for i, p in enumerate(points):
        line.points[i].co = (*p, 1)
        line.points[i].radius = radius[i] if isinstance(radius, (list, tuple)) else radius
    line.use_cyclic_u, line.use_endpoint_u, line.order_u = closed, True, 3
    curve.use_fill_caps = True
    thing = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(thing)
    mesh = bpy.data.meshes.new_from_object(thing.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(thing)
    return add(mesh, name, material)


def strap(points, normals, wide, thick, name, material=None, closed=False, lie=None, off=0.002, over=0.0):
    """
    A flat band lying on a surface: a ribbon with [normals] up, made solid and bevelled. With [lie], a tree, all of its width is pressed to what lies there; [over]: how much higher
    its one edge is, as windings lie on each other.
    """
    b = bmesh.new()
    rows, n = [], len(points)
    for i in range(n):
        a, c = Vector(points[i - 1] if closed or i else points[i]), Vector(points[(i + 1) % n] if closed or i < n - 1 else points[i])
        side = (c - a).cross(normals[i]).normalized() * wide / 2
        row = []
        for k in (-1, -0.35, 0.35, 1):
            q = Vector(points[i]) + side * k
            if lie:
                out = Vector(normals[i]).normalized()
                hit = lie.ray_cast(q + out * 0.04, -out, 0.09)[0]
                if hit: q = hit + out * (off + over * (k + 1) / 2 + thick / 2)
            row.append(b.verts.new(q))
        rows.append(row)
    for i in range(n if closed else n - 1):
        for k in range(3): b.faces.new((rows[i][k], rows[(i + 1) % n][k], rows[(i + 1) % n][k + 1], rows[i][k + 1]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    out = from_bmesh(b, name, material)
    modify(out, 'SOLIDIFY', thickness=thick, offset=0.0)
    modify(out, 'BEVEL', width=thick * 0.3, segments=2)
    return settle(out)


def around(tree, center, axis, turns=1.0, rise=0.0, count=40, off=0.004, reach=0.5, start=0.0, wobble=0.0, seed=1):
    """Points and normals on a surface all around an axis, as a belt or a winding lies: rays from outside"""
    rnd = random.Random(seed)
    axis = Vector(axis).normalized()
    x = axis.orthogonal().normalized()
    y = axis.cross(x)
    points, normals = [], []
    for i in range(count):
        t = i / count
        a = 2 * math.pi * turns * t + start
        out = x * math.cos(a) + y * math.sin(a)
        c = Vector(center) + axis * (rise * t + rnd.uniform(-wobble, wobble))
        hit, normal, _, _ = tree.ray_cast(c + out * reach, -out)
        if hit is None: continue
        if normal.dot(out) < 0: normal = -normal
        points.append(hit + out * off)
        normals.append((out * 2 + normal).normalized())
    return points, normals


def lathe(profile, name, material=None, steps=48):
    """Turned around z. [profile]: (radius, height) from one end to the other."""
    b = bmesh.new()
    verts = [b.verts.new((r, 0, z)) for r, z in profile]
    edges = [b.edges.new(pair) for pair in zip(verts, verts[1:])]
    bmesh.ops.spin(b, geom=verts + edges, angle=2 * math.pi, steps=steps, axis=(0, 0, 1), cent=(0, 0, 0))
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    return from_bmesh(b, name, material)


def lumps(thing, far, size, seed=0, detail=3, direction='NORMAL'):
    """Uneven by hand: displacement along a cloud of that size"""
    cloud = bpy.data.textures.new('lumps', 'CLOUDS')
    cloud.noise_scale, cloud.noise_depth = size, detail
    spot = bpy.data.objects.new('spot', None)
    bpy.context.collection.objects.link(spot)
    spot.location = (seed * 3.7, seed * 1.3, 0)
    bpy.context.view_layer.update()
    modify(thing, 'DISPLACE', texture=cloud, strength=far, mid_level=0.5, texture_coords='OBJECT', texture_coords_object=spot, direction=direction)
    settle(thing)
    bpy.data.objects.remove(spot)
    return thing


def drape(cloth, *bodies, frames=35, pin=None, mass=0.4, stiff=18.0, gap=0.006, shrink=0.0, itself=0.0, bend=None, rest=None):
    """
    Lets cloth fall with Blender's cloth simulation. [pin]: name of a vertex group that is held. [itself]: how far its own folds keep from each other, 0 for not at all.
    [rest]: where its points are as it was cut, if it does not start that way.
    What came out is kept in the work folder: as long as cloth, body and numbers are the same, it is not simulated again.
    """
    import hashlib
    import numpy as np
    def places(thing):
        out = np.empty(len(thing.data.vertices) * 3, np.float32)
        thing.data.vertices.foreach_get('co', out)
        return out
    def all_of(thing):
        held = [round(next((g.weight for g in v.groups if g.group == thing.vertex_groups[pin].index), 0.0), 3) for v in thing.data.vertices] if pin and thing is cloth else []
        return np.round(places(thing), 5).tobytes() + repr((len(thing.data.polygons), held)).encode()
    key = hashlib.sha1(b''.join(all_of(x) for x in (cloth, *bodies)) + repr((frames, mass, stiff, gap, shrink, itself, bend, *([[tuple(round(c, 5) for c in q) for q in rest]] if rest else []))).encode()).hexdigest()[:20]
    folder = os.path.join(os.environ.get('STUDIO_WORK') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work'), 'cloth')
    kept = os.path.join(folder, key + '.npy')
    if os.path.exists(kept) and not cloth.modifiers:
        cloth.data.vertices.foreach_set('co', np.load(kept))
        cloth.data.update()
        return cloth
    for body in bodies:
        modify(body, 'COLLISION')
        body.collision.thickness_outer = gap
        body.collision.cloth_friction = 12
    m = modify(cloth, 'CLOTH')
    s = m.settings
    s.quality, s.mass, s.tension_stiffness, s.compression_stiffness, s.shear_stiffness, s.bending_stiffness = 5, mass, stiff, stiff, stiff / 2, stiff / 8
    s.shrink_min = shrink
    if rest:
        cloth.shape_key_add(name='as it starts')
        key_ = cloth.shape_key_add(name='as it is cut')
        for d, q in zip(key_.data, rest): d.co = q
        key_.value = 0
        s.rest_shape_key = key_
    m.collision_settings.distance_min, m.collision_settings.collision_quality = gap, 3
    m.collision_settings.use_self_collision = itself > 0  # folds that lie on each other
    if itself: m.collision_settings.self_distance_min, m.collision_settings.self_friction = itself, 4
    if bend is not None: s.bending_stiffness = bend
    if pin: s.vertex_group_mass = pin
    scene = bpy.context.scene
    m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
    for frame in range(1, frames + 1): scene.frame_set(frame)
    settle(cloth)
    for body in bodies: body.modifiers.remove(body.modifiers['collision'])
    scene.frame_set(1)
    os.makedirs(folder, exist_ok=True)
    np.save(kept, places(cloth))
    return cloth


def evenly(thing, edge=0.014, rounds=5):
    """New faces of one size all over, as cloth is woven: long edges are split, short ones taken together, and the points spread along the surface"""
    from mathutils import noise
    lie = tree_of(thing)
    b = bmesh.new()
    b.from_mesh(thing.data)
    bmesh.ops.triangulate(b, faces=b.faces)
    for turn in range(rounds):
        bmesh.ops.subdivide_edges(b, edges=[e for e in b.edges if e.calc_length() > edge * 1.35], cuts=1, use_grid_fill=False)
        bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 3])
        short, used = [], set()
        for e in sorted(b.edges, key=lambda e: e.calc_length()):
            if e.calc_length() > edge * 0.72: break
            x, y = e.verts
            if x in used or y in used or x.is_boundary != y.is_boundary or x.is_boundary and not e.is_boundary: continue
            short.append(e)
            for v in (x, y):
                used.add(v)
                used.update(o.other_vert(v) for o in v.link_edges)
        bmesh.ops.collapse(b, edges=short)
        bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=1e-4)
        bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 3])
        bmesh.ops.beautify_fill(b, faces=b.faces, edges=[e for e in b.edges if not e.is_boundary])
        b.normal_update()
        for _ in range(3):
            goal = {}
            for v in b.verts:
                if v.is_boundary: near = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
                else: near = [e.other_vert(v) for e in v.link_edges]
                if not near: continue
                shift = sum((o.co for o in near), Vector()) / len(near) - v.co
                goal[v] = v.co + (shift - v.normal * shift.dot(v.normal)) * 0.6
            for v, q in goal.items():
                v.co = q
                if not v.is_boundary:
                    on = lie.find_nearest(q, edge * 2)[0]
                    if on: v.co = on
    bmesh.ops.join_triangles(b, faces=b.faces, angle_face_threshold=0.6, angle_shape_threshold=0.9)
    b.to_mesh(thing.data)
    b.free()
    thing.data.polygons.foreach_set('use_smooth', [True] * len(thing.data.polygons))
    return thing


def coat(thing, count, length, name, material, flow=(0, 0, -1), lift=0.35, thick=0.0016, curl=0.15, seed=1, where=None, steps=5, hits=None, clump=0.0, flat=None, guides=None, push=None):
    """
    Hair or fur: strands that grow out of a surface, bend along [flow] (a direction or a function of place and normal) and stay outside of [hits].
    [length]: one, or a function of the place. [clump]: how far tips are drawn together into locks, 0 to 1.
    [guides]: strands that were simulated (see `fallen`), whose way the others take. [push]: (place) → where it has to be not to be inside of something.
    """
    rnd = random.Random(seed)
    mesh = thing.data
    mesh.calc_loop_triangles()
    faces = [(t, mesh.vertices[t.vertices[0]].co, mesh.vertices[t.vertices[1]].co, mesh.vertices[t.vertices[2]].co) for t in mesh.loop_triangles]
    if where: faces = [f for f in faces if where((f[1] + f[2] + f[3]) / 3)]
    areas = [f[0].area for f in faces]
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions, curve.bevel_depth, curve.bevel_resolution, curve.resolution_u = '3D', 1.0, 0, 2
    roots = []
    for f, a, b, c in rnd.choices(faces, areas, k=count):
        u, v = sorted((rnd.random(), rnd.random()))
        roots.append((a * u + b * (v - u) + c * (1 - v), f.normal.copy()))
    locks = []
    if guides:
        from mathutils.kdtree import KDTree
        near_guide = KDTree(len(guides))
        for i, (root, _, _) in enumerate(guides): near_guide.insert(root, i)
        near_guide.balance()
    for i, (p, n) in enumerate(roots):
        far = (length(p) if callable(length) else length) * rnd.uniform(0.7, 1.15)
        if far < 0.004: continue
        way = Vector(flow(p, n) if callable(flow) else flow).normalized()
        jitter = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))) * curl
        path, at = [p - n * 0.003], p.copy()
        if guides:
            close = [(guides[j], 1 / (d + 0.004)) for _, j, d in near_guide.find_n(p, 3)]
            total = sum(w for _, w in close)
            for k in range(1, steps + 1):
                t = k / steps
                shift = Vector()
                for (_, way_, long_), w in close:
                    x = min(t * far / max(long_, 0.004), 1.0) * (len(way_) - 1)
                    j = min(int(x), len(way_) - 2)
                    spot = way_[j].lerp(way_[j + 1], x - j)
                    if t * far > long_: spot = spot + (way_[-1] - way_[-2]).normalized() * (t * far - long_)
                    shift += spot * (w / total)
                at = p + shift + jitter * far * 0.22 * t
                path.append(push(at) if push else at)
        for k in range(1, steps + 1) if not guides else ():
            t = k / steps
            d = (n * lift * (1 - t) ** 1.2 + way * (0.25 + t) + jitter * t).normalized()
            at = at + d * far / steps
            if hits:
                near, normal, _, distance = hits.find_nearest(at)
                if near is not None and (at - near).dot(normal) < 0.003: at = near + normal * 0.004
            path.append(at.copy())
        locks.append(path)
    if clump and locks:
        from mathutils.kdtree import KDTree
        heads = rnd.sample(locks, max(1, len(locks) // 14))
        kd = KDTree(len(heads))
        for i, path in enumerate(heads): kd.insert(path[0], i)
        kd.balance()
        for path in locks:
            lead = heads[kd.find(path[0])[1]]
            shift = lead[0] - path[0]
            for k in range(1, len(path)):
                path[k] += (lead[k] - path[k]) * clump * (k / (len(path) - 1)) ** 1.5
                if push: path[k] = push(path[k])
    for path in locks:
        line = curve.splines.new('POLY')
        line.points.add(len(path) - 1)
        for k, at in enumerate(path):
            line.points[k].co = (*at, 1)
            line.points[k].radius = thick * (1.0 - 0.75 * k / (len(path) - 1))
    if flat:  # a few broad locks for the low mesh: three sides, a point at the end
        bpy.data.curves.remove(curve)
        b = bmesh.new()
        spots = {}  # where on the swatch of hair it lies, in metres: along the strands
        for path, (_, n) in zip(locks, roots):
            rings = []
            for k, at in enumerate(path[:-1]):
                way = (path[k + 1] - path[max(0, k - 1)]).normalized()
                side = way.cross(n).normalized()
                up = side.cross(way).normalized()
                r = thick * (1.0 - 0.45 * k / (len(path) - 1))
                rings.append([b.verts.new(at + side * r), b.verts.new(at + up * r * flat), b.verts.new(at - side * r)])
            tip = b.verts.new(path[-1])
            shift, long = (rnd.uniform(0, 0.24), rnd.uniform(0, 0.10)), (path[-1] - path[0]).length / (len(path) - 1)
            for k, ring in enumerate(rings):
                for i, v in enumerate(ring): spots[v] = (shift[0] + (i - 1) * thick, shift[1] + k * long)
            spots[tip] = (shift[0], shift[1] + (len(path) - 1) * long)
            for one, two in zip(rings, rings[1:]):
                for i in range(2): b.faces.new((one[i], one[i + 1], two[i + 1], two[i]))
            for i in range(2): b.faces.new((rings[-1][i], rings[-1][i + 1], tip))
        b.normal_update()
        layer = b.loops.layers.uv.new('atlas')
        for f in b.faces:
            for l in f.loops: l[layer].uv = spots[l.vert]
        out = from_bmesh(b, name, material)
        return out
    temp = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(temp)
    out = bpy.data.meshes.new_from_object(temp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(temp)
    return add(out, name, material)


def fallen(thing, count, length, flow, where, colliders, push, lift=0.3, seed=1, steps=9, hold=0.25, frames=26, wide=0.010):
    """
    A few strands as Blender's cloth simulation lets them fall: each a narrow ribbon, held at its root and, ever less, by how it was combed, pulled down by its weight and kept out of
    [colliders] by collision. [(root, places from the root on, length)] for `coat`, which grows the rest between them.
    """
    rnd = random.Random(seed)
    mesh = thing.data
    mesh.calc_loop_triangles()
    faces = [(t, mesh.vertices[t.vertices[0]].co, mesh.vertices[t.vertices[1]].co, mesh.vertices[t.vertices[2]].co) for t in mesh.loop_triangles]
    faces = [f for f in faces if where((f[1] + f[2] + f[3]) / 3)]
    b, rows, weights = bmesh.new(), [], []
    for f, a, c, d in rnd.choices(faces, [f[0].area for f in faces], k=count):
        u, v = sorted((rnd.random(), rnd.random()))
        p, n = a * u + c * (v - u) + d * (1 - v), f.normal.copy()
        far = length(p) if callable(length) else length
        if far < 0.006: continue
        way = Vector(flow(p, n) if callable(flow) else flow).normalized()
        side = way.cross(n).normalized() * wide / 2
        at, row = p.copy(), []
        for k in range(steps + 1):
            t = k / steps
            if k:
                at = at + (n * lift * (1 - t) ** 1.2 + way * (0.25 + t)).normalized() * far / steps
                at = push(at)
            row.append((b.verts.new(at - side), b.verts.new(at + side)))
            weights.append(1.0 if k < 2 else hold * (1 - t) ** 1.5)
        rows.append((p, far, row))
        for r, q in zip(row, row[1:]): b.faces.new((r[0], r[1], q[1], q[0]))
    b.verts.index_update()
    numbers = [(p, far, [(x.index, y.index) for x, y in row]) for p, far, row in rows]
    ribbons = from_bmesh(b, 'guides')
    held = ribbons.vertex_groups.new(name='held')
    for i, w in enumerate(weights): held.add((2 * i, 2 * i + 1), w, 'REPLACE')
    drape(ribbons, *colliders, frames=frames, pin='held', stiff=12, gap=0.005, mass=0.18)
    spots = [v.co.copy() for v in ribbons.data.vertices]
    bpy.data.objects.remove(ribbons)
    out = []
    for p, far, row in numbers:
        places = [push((spots[x] + spots[y]) / 2) - p for x, y in row]
        places[0] = Vector()
        out.append((p, places, far))
    return out


def move(thing, at=(0, 0, 0), turn=(0, 0, 0), size=1.0):
    """For good; [turn] in degrees around x, y, z"""
    m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn[2]), 4, 'Z') @ Matrix.Rotation(math.radians(turn[1]), 4, 'Y') @ Matrix.Rotation(math.radians(turn[0]), 4, 'X') @ Matrix.Scale(size, 4)
    thing.data.transform(m)
    return thing


def join(things, name):
    """One object with all materials"""
    with bpy.context.temp_override(active_object=things[0], selected_editable_objects=things, object=things[0]): bpy.ops.object.join()
    things[0].name = name
    return things[0]
