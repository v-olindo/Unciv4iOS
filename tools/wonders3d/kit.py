"""What the wonders are modelled with: thin names for Blender's own tools. Metres, z up, fronts face -y.

One model serves for both the fine and the simple version. Modifiers whose name begins with "fine" are only in the fine one (bevels, chisel marks, weathering),
those with "plain" only in the simple one (fewer triangles); `plain={...}` sets other values there, such as the steps of a lathe.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

TAU = 2 * math.pi


def start():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"


def link(o, parent=None):
    bpy.context.scene.collection.objects.link(o)
    if parent: o.parent = parent
    return o


def paint(o, mat):
    if mat:
        o.data.materials.clear()
        o.data.materials.append(mat)
    return o


def mesh(name, verts, faces, mat=None, smooth=False):
    m = bpy.data.meshes.new(name)
    m.from_pydata([tuple(v) for v in verts], [], faces)
    m.validate()
    for p in m.polygons: p.use_smooth = smooth
    return paint(link(bpy.data.objects.new(name, m)), mat)


def edit(o):
    """A bmesh of it: `with edit(o) as b:`"""
    class Editing:
        def __enter__(self):
            self.b = bmesh.new()
            self.b.from_mesh(o.data)
            return self.b
        def __exit__(self, *_):
            self.b.to_mesh(o.data)
            self.b.free()
            o.data.update()
    return Editing()


def plain(o, modifier, **values):
    """Other values for a modifier in the simple version"""
    for k, v in values.items(): o[f"plain:{modifier}:{k}"] = v
    return o


def bevel(o, width, segments=2, angle=35, name="fine bevel"):
    m = o.modifiers.new(name, "BEVEL")
    m.width, m.segments, m.limit_method, m.angle_limit = width, segments, "ANGLE", math.radians(angle)
    m.harden_normals = False
    return o


def worn(o, strength, scale, cuts=2, kind="CLOUDS", name="fine wear", simple=True, depth=2, seed=0):
    """Chipped, weathered, hewn: finer faces, moved by one of Blender's textures"""
    if cuts:
        s = o.modifiers.new(name + " cuts", "SUBSURF")
        s.subdivision_type = "SIMPLE" if simple else "CATMULL_CLARK"
        s.levels = s.render_levels = cuts
    key = f"{kind} {scale} {depth}"
    t = bpy.data.textures.get(key) or bpy.data.textures.new(key, kind)
    t.noise_scale = scale
    if kind in ("CLOUDS", "MUSGRAVE", "STUCCI"): t.noise_basis = "BLENDER_ORIGINAL"
    if kind == "CLOUDS": t.noise_depth = depth
    m = o.modifiers.new(name, "DISPLACE")
    m.texture, m.strength, m.mid_level, m.texture_coords = t, strength, 0.5, "GLOBAL"
    return o


def box(name, size, at=(0, 0, 0), mat=None, edge=0.0, turn=0.0, taper=1.0, segments=2):
    """Stands on `at`. `taper`: how wide the top is, as part of the foot, or a pair"""
    w, d, h = size
    tx, ty = taper if isinstance(taper, tuple) else (taper, taper)
    v = [(x * w / 2 * (tx if k else 1), y * d / 2 * (ty if k else 1), k * h) for k in (0, 1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    o = mesh(name, v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat)
    o.location, o.rotation_euler = at, (0, 0, turn)
    return bevel(o, edge, segments) if edge else o


def prism(name, outline, height, at=(0, 0, 0), mat=None, edge=0.0, axis="z", turn=0.0, segments=2):
    """An outline (counterclockwise) pulled up; axis "y": an elevation, x to the right and z up, pulled back from its front"""
    n = len(outline)
    if axis == "z": v = [(x, y, z) for z in (0, height) for x, y in outline]
    else: v = [(x, -y, z) for y in (0, height) for x, z in outline]   # drawn as seen from the front, pulled towards +y below
    if axis != "z": v = [(x, -y, z) for x, y, z in v]
    faces = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    o = mesh(name, v, faces, mat)
    with edit(o) as b: bmesh.ops.recalc_face_normals(b, faces=b.faces)
    o.location, o.rotation_euler = at, (0, 0, turn)
    return bevel(o, edge, segments) if edge else o


def lathe(name, profile, at=(0, 0, 0), mat=None, steps=64, few=16, smooth=True, sharp=40, angle=TAU, turn=0.0):
    """A profile of (radius, height) turned on a lathe"""
    # Blender's lathe looks inwards if it goes up on the outside
    if sum((a[0] + b[0]) * (b[1] - a[1]) for a, b in zip(profile, profile[1:])) > 0: profile = profile[::-1]
    o = mesh(name, [(r, 0, z) for r, z in profile], [], mat)
    with edit(o) as b:
        b.verts.ensure_lookup_table()
        for i in range(len(profile) - 1): b.edges.new((b.verts[i], b.verts[i + 1]))
    m = o.modifiers.new("lathe", "SCREW")
    m.angle, m.steps, m.render_steps, m.axis = angle, steps, steps, "Z"
    m.use_merge_vertices, m.merge_threshold, m.use_normal_calculate, m.use_smooth_shade = angle >= TAU - 1e-4, 1e-5, False, smooth
    plain(o, "lathe", steps=few, render_steps=few)
    if smooth: shade(o, sharp)
    o.location, o.rotation_euler = at, (0, 0, turn)
    return o


def shade(o, sharp=40):
    """Smooth, but for edges sharper than that"""
    o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    m = o.modifiers.new("sharp edges", "EDGE_SPLIT")
    m.split_angle = math.radians(sharp)
    return o


def pipe(name, points, radius, mat=None, sides=12, few=5, radii=None, closed=False, smooth=True):
    """A bar or rope along points"""
    c = bpy.data.curves.new(name, "CURVE")
    c.dimensions, c.bevel_depth, c.bevel_resolution, c.use_fill_caps = "3D", radius, max(0, sides // 4 - 1), True
    s = c.splines.new("POLY")
    s.points.add(len(points) - 1)
    for i, p in enumerate(points):
        s.points[i].co = (*p, 1)
        s.points[i].radius = radii[i] if radii else 1
    s.use_cyclic_u = closed
    o = bpy.data.objects.new(name, c)
    link(o)
    bpy.context.view_layer.update()
    m = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    for p in m.polygons: p.use_smooth = smooth
    o = paint(link(bpy.data.objects.new(name, m)), mat)
    d = o.modifiers.new("plain bar", "DECIMATE")
    d.ratio = min(1.0, few / sides)
    return o


def copies(o, places):
    """Further ones of the same mesh. Places: (x, y, z), or (x, y, z, turn), or (x, y, z, turn, scale)"""
    out = []
    for p in places:
        c = o.copy()
        c.location = p[:3]
        if len(p) > 3: c.rotation_euler = (o.rotation_euler.x, o.rotation_euler.y, p[3])
        if len(p) > 4: c.scale = (p[4],) * 3 if not isinstance(p[4], tuple) else p[4]
        out.append(link(c))
    return out


def around(o, n, centre=(0, 0), start_=0.0):
    """It and its copies all around a centre"""
    x, y = o.location.x - centre[0], o.location.y - centre[1]
    out = []
    for i in range(1, n):
        a = start_ + i * TAU / n
        out += copies(o, [(centre[0] + x * math.cos(a) - y * math.sin(a), centre[1] + x * math.sin(a) + y * math.cos(a), o.location.z, o.rotation_euler.z + a)])
    return [o] + out


def moved(objects, m):
    """All of them moved, turned or scaled together"""
    bpy.context.view_layer.update()     # until then Blender does not know where new ones stand
    for o in objects: o.matrix_world = m @ o.matrix_world
    return objects


def cut(o, tool, name="cut", exact=True):
    """Takes the tool away from it. The tool itself is not part of the model."""
    m = o.modifiers.new(name, "BOOLEAN")
    m.operation, m.object, m.solver = "DIFFERENCE", tool, "EXACT" if exact else "FLOAT"
    tool["tool"] = True
    tool.display_type = "WIRE"
    return o


def fused(name, parts, voxel, mat=None, smooth=6, few=0.02, keep=False, most=160000):
    """Sculpted from one block: parts melted together by a voxel remesh. `few`: how much of its faces the simple version keeps"""
    deps = bpy.context.evaluated_depsgraph_get()
    bpy.context.view_layer.update()
    b = bmesh.new()
    for p in parts:
        m = bpy.data.meshes.new_from_object(p.evaluated_get(deps))
        m.transform(p.matrix_world)
        b.from_mesh(m)
        bpy.data.meshes.remove(m)
    m = bpy.data.meshes.new(name)
    b.to_mesh(m)
    b.free()
    if not keep:
        for p in parts: bpy.data.objects.remove(p)
    o = paint(link(bpy.data.objects.new(name, m)), mat)
    r = o.modifiers.new("remesh", "REMESH")
    r.mode, r.voxel_size, r.use_smooth_shade = "VOXEL", voxel, True
    if smooth:
        s = o.modifiers.new("soften", "SMOOTH")
        s.factor, s.iterations = 0.5, smooth
    o = applied(o)
    count = len(o.data.polygons)
    if count > most:    # two triangles for each face of the remesh, and most of them lie flat
        d = o.modifiers.new("lighter", "DECIMATE")
        d.ratio = most / (2 * count)
        few *= 2 * count / most
        o = applied(o)
    d = o.modifiers.new("plain shape", "DECIMATE")
    d.ratio = min(1.0, few)
    return o


def applied(o):
    bpy.context.view_layer.update()
    m = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    mats = list(o.data.materials)
    o.modifiers.clear()
    o.data = m
    if mats and not len(m.materials):
        for k in mats: m.materials.append(k)
    return o


def thick(o, by, offset=-1.0):
    m = o.modifiers.new("thickness", "SOLIDIFY")
    m.thickness, m.offset = by, offset
    return o


def arch(width, height, spring, n=12):
    """Outline of an opening with a round head, from its lower right corner counterclockwise"""
    r = width / 2
    return [(r, 0), (r, spring)] + [(r * math.cos(a), spring + (height - spring) * math.sin(a)) for a in (math.pi * i / n for i in range(1, n))] + [(-r, spring), (-r, 0)]


def _between(b, outer, inner, z):
    """Faces between an outline and a hole in it"""
    from mathutils.geometry import tessellate_polygon
    loops = [[Vector((x, y, z)) for x, y in outer], [Vector((x, y, z)) for x, y in inner][::-1]]
    v = [b.verts.new(p) for loop in loops for p in loop]
    return v[:len(outer)], v[len(outer):][::-1], [b.faces.new([v[i] for i in t]) for t in tessellate_polygon(loops)]


def sheet(name, outer, inner, z, mat=None):
    """Level ground with a hole in it"""
    o = mesh(name, [], [], mat)
    with edit(o) as b:
        _between(b, outer, inner, z)
        for f in b.faces:
            f.normal_update()
            if f.normal.z < 0: f.normal_flip()
    return o


def frame(name, outer, inner, height, at=(0, 0, 0), mat=None, edge=0.0):
    """A wall or coping along an outline, hollow in the middle"""
    o = mesh(name, [], [], mat)
    with edit(o) as b:
        rings = [_between(b, outer, inner, z) for z in (0, height)]
        for k in (0, 1):
            low, high = rings[0][k], rings[1][k]
            for i in range(len(low)): b.faces.new((low[i], low[(i + 1) % len(low)], high[(i + 1) % len(low)], high[i]))
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
    o.location = at
    return bevel(o, edge) if edge else o


def stage(objects, first=1, last=5):
    """From when to when they are there: 1 to 4 while it is being built, 5 when it is done"""
    for o in objects if isinstance(objects, (list, tuple)) else [objects]: o["from"], o["to"] = first, last
    return objects


def scaffold(name, x0, x1, y0, y1, z, height, mat, bay=2.4, floor=2.2, deck=None, thick=0.13, sides="nesw", lean=0.0):
    """Poles, ledgers, braces and boards around a rectangle"""
    parts = []
    def run(ax, ay, bx, by):
        length = math.hypot(bx - ax, by - ay)
        n = max(1, round(length / bay))
        ux, uy = (bx - ax) / length, (by - ay) / length
        floors = max(1, round(height / floor))
        for i in range(n + 1):
            x, y = ax + ux * length * i / n, ay + uy * length * i / n
            parts.append(([(x, y, z - 0.3), (x, y, z + height + 0.9)], thick))
        for f in range(1, floors + 1):
            h = z + height * f / floors
            parts.append(([(ax - ux * 0.4, ay - uy * 0.4, h), (bx + ux * 0.4, by + uy * 0.4, h)], thick * 0.8))
            if deck:
                b = box(name + " boards", (length, 0.85, 0.10), ((ax + bx) / 2 - uy * 0.42 * -1, (ay + by) / 2 + ux * 0.42, h - 0.08), deck, turn=math.atan2(uy, ux))
                boards.append(b)
            i = f % n if n > 1 else 0
            a, c = (i, i + 1) if f % 2 else (i + 1, i)
            parts.append(([(ax + ux * length * a / n, ay + uy * length * a / n, h - height / floors), (ax + ux * length * c / n, ay + uy * length * c / n, h)], thick * 0.7))
    boards = []
    if "s" in sides: run(x0, y0, x1, y0)
    if "e" in sides: run(x1, y0, x1, y1)
    if "n" in sides: run(x1, y1, x0, y1)
    if "w" in sides: run(x0, y1, x0, y0)
    return [bar(name, a, b, t, mat) for (a, b), t in parts] + boards


def bar(name, a, b, thick, mat=None):
    """A square timber or beam from a to b"""
    a, b = Vector(a), Vector(b)
    o = box(name, (thick, thick, (b - a).length), (0, 0, 0), mat)
    o.matrix_world = Matrix.Translation(a) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4()
    return o


def crane(name, at, height, reach, mat, turn=0.0, wood=True):
    """A derrick: mast, jib, stays, a load on its rope"""
    x, y, z = at
    d = Vector((math.cos(turn), math.sin(turn), 0))
    side = Vector((-d.y, d.x, 0))
    p = Vector(at)
    t = height * 0.035
    top, tip = p + Vector((0, 0, height)), p + d * reach + Vector((0, 0, height * 1.12))
    out = [bar(name, p - Vector((0, 0, 0.5)), top, t, mat), bar(name, p + Vector((0, 0, height * 0.45)), tip, t * 0.8, mat)]
    for s in (-1, 1): out.append(bar(name, top, p - d * reach * 0.45 + side * s * reach * 0.35, t * 0.3, mat))
    out += [bar(name, top, tip, t * 0.3, mat), bar(name, tip, tip - Vector((0, 0, height * 0.55)), t * 0.25, mat)]
    return out


def heap(name, at, size, mat, n=8, seed=1):
    """Blocks waiting to be used"""
    import random
    rng = random.Random(seed)
    out = []
    for i in range(n):
        k = i % 3
        out.append(box(name, (size * rng.uniform(1.0, 1.5), size * rng.uniform(0.7, 0.9), size * 0.65), (at[0] + (k - 1) * size * 1.6 + rng.uniform(-0.2, 0.2) * size, at[1] + (i // 6) * size * 1.1, at[2] + (i % 6 // 3) * size * 0.66), mat, size * 0.06, rng.uniform(-0.12, 0.12)))
    return out


def apron(name, radius, mat, rough=0.35, z=0.10, rings=4, n=56, seed=3, inner=0.0):
    """Uneven ground around a foot, to run out with o["fade"]"""
    from mathutils import noise
    verts, faces = [], []
    for r in range(rings + 1):
        k = inner + (radius - inner) * r / rings
        for i in range(n):
            a = TAU * i / n
            w = k * (1 + 0.10 * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, seed))) * r / rings)
            verts.append((w * math.cos(a), w * math.sin(a), z + rough * 0.4 * noise.noise(Vector((w * math.cos(a) * 0.3, w * math.sin(a) * 0.3, seed + 5)))))
            if r: faces.append(((r - 1) * n + i, r * n + i, r * n + (i + 1) % n, (r - 1) * n + (i + 1) % n))
    o = mesh(name, verts, faces, mat, smooth=True)
    worn(o, rough * 0.5, 0.7, 2, name="fine ground", simple=False)
    return o


def crowns(name, lumps, mat, voxel=0.16, few=0.05, seed=2):
    """Foliage: lumps (place, radius, flatness) melted together. A few lumps of leaves, turned each time; a mesh of its own for each of hundreds fills the memory"""
    import random
    rng = random.Random(seed)
    kinds = []
    for k in range(7):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1, location=(5.0 * k, 3.0 * k, 0))
        o = bpy.context.object
        bpy.ops.object.transform_apply()
        worn(o, 0.5, 0.4, 1, name="leaves", simple=False, depth=1)
        bpy.context.view_layer.update()
        m = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        m.transform(Matrix.Translation((-5.0 * k, -3.0 * k, 0)))
        bpy.data.objects.remove(o)
        kinds.append(m)
    b = bmesh.new()
    for i, (p, r, flat) in enumerate(lumps):
        m = kinds[i % len(kinds)].copy()
        m.transform(Matrix.Translation(p) @ Matrix.Diagonal((r, r, r * flat, 1)) @ Matrix.Rotation(rng.uniform(0, TAU), 4, "Z") @ Matrix.Rotation(rng.uniform(0, TAU), 4, "X"))
        b.from_mesh(m)
        bpy.data.meshes.remove(m)
    for m in kinds: bpy.data.meshes.remove(m)
    whole = mesh(name, [], [])
    b.to_mesh(whole.data)
    b.free()
    return fused(name, [whole], voxel, mat, smooth=0, few=few)


def shrubs(name, places, mat, voxel=0.16, few=0.05, seed=2):
    """Bushes and low trees: (x, y, z, size)"""
    import random
    rng = random.Random(seed)
    lumps = [(Vector((x + rng.uniform(-0.4, 0.4) * r, y + rng.uniform(-0.4, 0.4) * r, z + r * rng.uniform(0.35, 0.8))), r * rng.uniform(0.55, 0.8), 1.0) for x, y, z, r in places for _ in range(3)]
    return crowns(name, lumps, mat, voxel, few, seed)


def outwards(o):
    """Turns each face to its open side, for surveys whose faces look anywhere. What lies flat looks up"""
    from mathutils.bvhtree import BVHTree
    with edit(o) as b:
        b.normal_update()
        tree = BVHTree.FromBMesh(b)
        for f in b.faces:
            n = f.normal
            if abs(n.z) > 0.4: wrong = n.z < 0
            else:
                c = f.calc_center_median()
                def open_(d):
                    free = 0
                    for lift in (0.15, 0.6, 1.5):
                        ray = (d + Vector((0, 0, lift))).normalized()
                        hit = tree.ray_cast(c + d * 0.02, ray, 60)
                        free += 60 if hit[0] is None else hit[3]
                    return free
                wrong = open_(-n) > open_(n) * 1.05
            if wrong: f.normal_flip()
    return o
