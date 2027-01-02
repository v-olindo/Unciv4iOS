"""The modelling itself: what a modeller does by hand in Blender, one function for each operation. Metres, z up, everybody looks along -y."""
import math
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


def strap(points, normals, wide, thick, name, material=None, closed=False):
    """A flat band lying on a surface: a ribbon with [normals] up, made solid and bevelled"""
    b = bmesh.new()
    rows, n = [], len(points)
    for i in range(n):
        a, c = Vector(points[i - 1] if closed or i else points[i]), Vector(points[(i + 1) % n] if closed or i < n - 1 else points[i])
        side = (c - a).cross(normals[i]).normalized() * wide / 2
        rows.append([b.verts.new(Vector(points[i]) + side * k) for k in (-1, -0.35, 0.35, 1)])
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


def drape(cloth, *bodies, frames=35, pin=None, mass=0.4, stiff=18.0, gap=0.006, shrink=0.0):
    """Lets cloth fall with Blender's cloth simulation. [pin]: name of a vertex group that is held."""
    for body in bodies:
        modify(body, 'COLLISION')
        body.collision.thickness_outer = gap
        body.collision.cloth_friction = 12
    m = modify(cloth, 'CLOTH')
    s = m.settings
    s.quality, s.mass, s.tension_stiffness, s.compression_stiffness, s.shear_stiffness, s.bending_stiffness = 7, mass, stiff, stiff, stiff / 2, stiff / 8
    s.shrink_min = shrink
    m.collision_settings.distance_min, m.collision_settings.collision_quality = gap, 4
    m.collision_settings.use_self_collision = False
    if pin: s.vertex_group_mass = pin
    scene = bpy.context.scene
    m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
    for frame in range(1, frames + 1): scene.frame_set(frame)
    settle(cloth)
    for body in bodies: body.modifiers.remove(body.modifiers['collision'])
    scene.frame_set(1)
    return cloth


def coat(thing, count, length, name, material, flow=(0, 0, -1), lift=0.35, thick=0.0016, curl=0.15, seed=1, where=None, steps=5, hits=None, clump=0.0, flat=None):
    """
    Hair or fur: strands that grow out of a surface, bend along [flow] (a direction or a function of place and normal) and stay outside of [hits].
    [length]: one, or a function of the place. [clump]: how far tips are drawn together into locks, 0 to 1.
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
    for i, (p, n) in enumerate(roots):
        far = (length(p) if callable(length) else length) * rnd.uniform(0.7, 1.15)
        if far < 0.004: continue
        way = Vector(flow(p, n) if callable(flow) else flow).normalized()
        jitter = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))) * curl
        path, at = [p - n * 0.003], p.copy()
        for k in range(1, steps + 1):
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
            for k in range(1, len(path)): path[k] += (lead[k] - path[k]) * clump * (k / (len(path) - 1)) ** 1.5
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
