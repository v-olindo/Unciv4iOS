"""What a modeller does by hand in Blender, one function for each operation. Metres, z is up, a building's front looks along -y.

A piece is built at one of three levels: HIGH to look at and to bake from, NEAR for the closest zoom, FAR for the usual one. [L] says which."""
import math
import random
import bpy
import bmesh
from mathutils import Matrix, Vector, noise

HIGH, NEAR, FAR = 2, 1, 0


class Level:
    at = NEAR
    def __call__(self, high, near, far): return (far, near, high)[self.at]
    @property
    def high(self): return self.at == HIGH
    @property
    def fine(self): return self.at > FAR


L = Level()


class PLAINER:
    """While on, the game's model is made with fewer corners: no bevels, baskets and cloths in one piece. See storeys.Plain"""
    on = False


def reset():
    for group in (bpy.data.objects, bpy.data.meshes, bpy.data.curves, bpy.data.textures):
        for thing in list(group): group.remove(thing)


def add(mesh, name, material=None, smooth=False):
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(thing)
    if material: mesh.materials.append(material)
    mesh.polygons.foreach_set("use_smooth", [smooth] * len(mesh.polygons))
    return thing


def from_bmesh(b, name, material=None, smooth=False):
    mesh = bpy.data.meshes.new(name)
    b.to_mesh(mesh)
    b.free()
    return add(mesh, name, material, smooth)


def settle(thing):
    """Applies all modifiers"""
    graph = bpy.context.evaluated_depsgraph_get()
    data = bpy.data.meshes.new_from_object(thing.evaluated_get(graph), preserve_all_data_layers=True, depsgraph=graph)
    thing.modifiers.clear()
    thing.data = data
    return thing


def modify(thing, kind, **settings):
    m = thing.modifiers.new(kind.lower(), kind)
    for key, value in settings.items(): setattr(m, key, value)
    return m


# What stands by the dozen in every town of every age, and is a few points on the screen from afar
ROUND = {"crown": 0.62, "cypress": 0.40, "figure": 0.42, "idol": 0.42, "shaft": 0.40, "steps": 0.60, "rail": 0.5, "ring": 0.5, "basin": 0.6, "bowl": 0.5, "shore": 0.6, "bank": 0.5, "kerb": 0.6, "rim": 0.6, "seats": 0.6, "dome": 0.6, "urn": 0.6, "mound": 0.6, "tower": 0.62, "gallery": 0.5, "rock": 0.5, "cornice": 0.4, "paddle": 0.5, "funnel": 0.5, "barrel": 0.5, "lamp": 0.5}


def slim(make):
    """The same model, with round things of fewer corners from afar. Collapsed by Blender, so their outline stays as far as it can"""
    def made():
        parts = make()
        if L.fine: return parts
        for thing in parts:
            share = ROUND.get(thing.name.split(".")[0])
            if not share or sum(len(f.vertices) - 2 for f in thing.data.polygons) < 18: continue
            modify(thing, "DECIMATE", ratio=share, use_collapse_triangulate=True)
            settle(thing)
        return parts
    made.sculpted = True
    return made


def move(thing, at=(0, 0, 0), turn=0.0, size=1.0, tilt=(0, 0)):
    """For good. [turn] around z, [tilt] around x and y, in degrees"""
    scale = Matrix.Diagonal((*size, 1)) if isinstance(size, tuple) else Matrix.Scale(size, 4)
    spin = Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Rotation(math.radians(tilt[0]), 4, 'X') @ Matrix.Rotation(math.radians(tilt[1]), 4, 'Y')
    thing.data.transform(Matrix.Translation(at) @ spin @ scale)
    if "axis" in thing: thing["axis"] = tuple(spin.to_3x3() @ Vector(thing["axis"]))       # the grain of a trunk turns with it
    return thing


def within(parts, half):
    """For pieces that stand side by side: nothing sticks out past the joint, which would push all pieces apart"""
    for t in parts:
        settle(t)
        for v in t.data.vertices: v.co.x = max(-half, min(half, v.co.x))
    return parts


def place(things, at=(0, 0, 0), turn=0.0, size=1.0):
    for t in things: move(t, at, turn, size)
    return things


def box(size, at, material, bevel=0.0, turn=0.0, tilt=(0, 0), taper=1.0, name="box"):
    """[at]: middle of its foot. [taper]: how wide its top is against its foot"""
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1.0, matrix=Matrix.Translation((0, 0, 0.5)))
    for v in b.verts:
        k = taper if v.co.z > 0.5 else 1
        v.co = (v.co.x * size[0] * k, v.co.y * size[1] * k, v.co.z * size[2])
    thing = from_bmesh(b, name, material)
    if bevel and L.fine and not (PLAINER.on and not L.high):
        modify(thing, "BEVEL", width=bevel, segments=L(3, 1, 1), limit_method='ANGLE')
        settle(thing)
        if L.high: thing.data.shade_smooth()
    return move(thing, at, turn, tilt=tilt)


def pole(a, b, r, material, r1=None, sides=None, bend=0.0, cap=True, name="pole"):
    """Trunk, post or stake from a to b; [bend]: how crooked it has grown, in metres"""
    a, b = Vector(a), Vector(b)
    sides = sides or L(12, 6, 3)
    rows = L(8, 3, 1) if bend else 1
    m = bmesh.new()
    way = b - a
    turn = way.to_track_quat('Z', 'Y').to_matrix()
    rings = []
    seed = (a.x * 3.1 + b.y * 1.7, a.y * 2.3, b.z)
    for i in range(rows + 1):
        t = i / rows
        q = a + way * t + turn @ Vector((noise.noise((seed[0], t * 1.6, 1)) * bend, noise.noise((seed[1], t * 1.6, 5)) * bend, 0)) * math.sin(math.pi * t)
        rr = r + ((r1 if r1 is not None else r) - r) * t
        rings.append([m.verts.new(q + turn @ Vector((math.cos(2 * math.pi * k / sides) * rr, math.sin(2 * math.pi * k / sides) * rr, 0))) for k in range(sides)])
    for p, q in zip(rings, rings[1:]):
        for k in range(sides): m.faces.new((p[k], p[(k + 1) % sides], q[(k + 1) % sides], q[k])).smooth = True
    if cap and L.fine: m.faces.new(rings[-1])
    thing = from_bmesh(m, name, material, True)
    if cap and L.fine: thing.data.polygons[-1].use_smooth = False
    thing["unwrap"] = "along"
    thing["axis"] = tuple(way.normalized())
    return thing


def lathe(profile, material, steps=None, name="lathe", at=(0, 0, 0), smooth=True, oval=1.0):
    """Turned around z. [profile]: (radius, height) from its foot to its top"""
    steps = steps or L(64, 18, 9)
    b = bmesh.new()
    rings = [[b.verts.new((math.cos(2 * math.pi * k / steps) * r + at[0], math.sin(2 * math.pi * k / steps) * r * oval + at[1], z + at[2])) for k in range(steps)] if r > 1e-4 else [b.verts.new((at[0], at[1], z + at[2]))] for r, z in profile]
    for p, q in zip(rings, rings[1:]):
        for k in range(steps):
            n = (k + 1) % steps
            if len(p) == 1: b.faces.new((p[0], q[n], q[k]))
            elif len(q) == 1: b.faces.new((p[k], p[n], q[0]))
            else: b.faces.new((p[k], p[n], q[n], q[k]))
    thing = from_bmesh(b, name, material, smooth)
    thing["unwrap"] = "round"
    return thing


def grid(rows, material, name="sheet", closed=False, smooth=True, bands=None, across=None):
    """Surface through rows of points, every row as long as the others. [bands]: for each strip between two rows the heights in the material's picture, and if wanted how far that is moved along and how much denser it is laid, [across]: metres along it for each column"""
    b = bmesh.new()
    ids = [[b.verts.new(p) for p in row] for row in rows]
    n = len(ids[0])
    layer = b.loops.layers.uv.new("strip") if bands else None
    for i, (p, q) in enumerate(zip(ids, ids[1:])):
        for k in range(n if closed else n - 1):
            f = b.faces.new((p[k], p[(k + 1) % n], q[(k + 1) % n], q[k]))
            if layer:
                from slots import PIXELS, WIDTH
                left, right = across[k] * PIXELS / WIDTH, across[k + 1] * PIXELS / WIDTH
                if len(bands[i]) > 2: left, right = left * bands[i][3] + bands[i][2], right * bands[i][3] + bands[i][2]
                for loop, uv in zip(f.loops, ((left, bands[i][0]), (right, bands[i][0]), (right, bands[i][1]), (left, bands[i][1]))): loop[layer].uv = uv
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5)
    thing = from_bmesh(b, name, material, smooth)
    if bands: thing["uv"] = 1
    return thing


def face(points, material, name="face"):
    b = bmesh.new()
    b.faces.new([b.verts.new(p) for p in points])
    return from_bmesh(b, name, material)


def carve(thing, *cutters):
    """Takes cutters out of a solid, and leaves their material on what is cut"""
    for cutter in cutters:
        modify(thing, "BOOLEAN", object=cutter, operation='DIFFERENCE', solver='EXACT', material_mode='TRANSFER')
        settle(thing)
        bpy.data.objects.remove(cutter)
    return thing


def lumps(thing, strength, size, seed=0, direction='NORMAL', keep_foot=False):
    """Uneven by hand: a displacement along a cloud of that size"""
    off = Vector((seed * 3.7, seed * 1.3, seed * 0.9))
    b = bmesh.new()
    b.from_mesh(thing.data)
    b.normal_update()
    for v, n in [(v, v.normal.copy()) for v in b.verts]:
        k = noise.fractal((v.co + off) / size, 0.9, 2.0, 2) * strength
        if keep_foot and v.co.z < 0.01: k = 0
        v.co += (n if direction == 'NORMAL' else Vector((0, 0, 1)) if direction == 'Z' else Vector((n.x, n.y, 0))) * k
    b.to_mesh(thing.data)
    b.free()
    return thing


def array(make, points):
    """The same thing at many places: [points] of (x, y, z, turn)"""
    out = []
    for p in points:
        made = make()
        made = made if isinstance(made, list) else [made]
        out += place(made, p[:3], p[3] if len(p) > 3 else 0)
    return out


def paint(thing, shade):
    """Colour by hand on the corners: [shade](place, normal) gives a grey or three numbers, which the material is multiplied with"""
    mesh = thing.data
    layer = mesh.color_attributes.get("paint") or mesh.color_attributes.new("paint", 'FLOAT_COLOR', 'POINT')
    for v in mesh.vertices:
        c = shade(v.co, v.normal)
        layer.data[v.index].color = (*((c, c, c) if isinstance(c, (int, float)) else c), 1)
    return thing


def speckle(place_, size, seed=0): return noise.fractal((Vector(place_) + Vector((seed * 1.9, seed, 0))) / size, 0.8, 2.0, 3)


def strands(points, normals, flow, length, material, count, thick=0.02, seed=1, name="straw"):
    """Single stalks on a surface, for the high-poly only"""
    rnd = random.Random(seed)
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions, curve.bevel_depth, curve.bevel_resolution = '3D', 1.0, 0
    for _ in range(count):
        i = rnd.randrange(len(points))
        p, n, f = Vector(points[i]), Vector(normals[i]), Vector(flow[i])
        side = n.cross(f).normalized()
        p = p + side * rnd.uniform(-0.15, 0.15) + f * rnd.uniform(-0.2, 0.2)
        far = length * rnd.uniform(0.6, 1.2)
        line = curve.splines.new('POLY')
        line.points.add(2)
        for k in range(3):
            t = k / 2
            q = p + f * far * t + n * (0.02 + 0.035 * rnd.random() * (1 - t)) + side * rnd.gauss(0, 0.03) * t
            line.points[k].co = (*q, 1)
            line.points[k].radius = thick * (1 - 0.4 * t)
    temp = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(temp)
    graph = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(temp.evaluated_get(graph))
    bpy.data.objects.remove(temp)
    thing = add(mesh, name, material, True)
    thing["fuzz"] = 1               # to be seen, not to be baked from: between stalks it is dark, which the eye does not see as a dark roof
    return thing


def decimate(thing, ratio):
    modify(thing, "DECIMATE", ratio=ratio)
    return settle(thing)


def slight(things):
    """Too small to shade what it is fixed to"""
    for t in things: t["slight"] = 1
    return things
