"""
Trireme: the Athenian ship of the fifth century as its reconstruction Olympias has it, shortened and with oars and people larger than true, so that they are seen on a phone: shell of edge-joined pine planks
with two wales, three rows of oars, the uppermost on an outrigger, a narrow deck over the rowers, a ram of three fins cast in bronze, an eye on each bow, the stern curled over in a fan, two masts with the
small sail forward. Lengths are those of the game. References: docs/ios-port/Unit-models.md.
"""
import math
import os
import random
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import bmesh
from mathutils import Matrix, Vector
import armour
import craft
import human
import machine
import maps
import materials as M
from machine import at
from wardrobe import Somebody

RIGID = {'hull': (None, (0, 0, 0)), 'oarsR': ('hull', (-0.27, 0.22, 0)), 'oarsL': ('hull', (0.27, 0.22, 0)), 'rowers': ('hull', (0, 0.22, 0)), 'sail': ('hull', (0, 0.4, 0)), 'steer': ('hull', (0, 0.22, -1.0))}
BROADSIDE, SCALE, FAR, SIDE, PICTURE, RELIEF = True, 0.96, 4300, 1280, 1024, 768
COUNT, MODEL, ALSO, SLOTS, LARGER = 1, 'Trireme', [], [(0, 0, 0)], {}
MAN = 0.36  # size of people aboard against their own


def sheer(z, mid=0.40, bow=0.50, stern=0.66): return mid + (bow - mid) * max(0.0, z / 1.25) ** 2.6 + (stern - mid) * max(0.0, -z / 1.25) ** 2.6


STATIONS = [(-1.30, 0.022, 0.34), (-1.20, 0.080, 0.16), (-1.10, 0.125, 0.06), (-0.95, 0.170, -0.01), (-0.80, 0.200, -0.06), (-0.40, 0.235, -0.10), (0.30, 0.235, -0.10), (0.55, 0.212, -0.09), (0.76, 0.175, -0.08), (0.95, 0.128, -0.06),
            (1.10, 0.085, -0.04), (1.22, 0.046, -0.01), (1.30, 0.022, 0.02)]


def line(z):
    """(half width, keel) at a place along the ship"""
    for (a, w0, k0), (b, w1, k1) in zip(STATIONS, STATIONS[1:]):
        if z <= b:
            t = max(0.0, (z - a) / (b - a))
            s = t * t * (3 - 2 * t) * 0.35 + t * 0.65
            return w0 + (w1 - w0) * s, k0 + (k1 - k0) * s
    return STATIONS[-1][1:]


def side(z, t):
    """A point of the shell's left side, [t]: 0 at the keel, 1 at the rail"""
    w, keel = line(z)
    top = sheer(z)
    return w * min(1.0, math.sin(min(1.0, t * 1.55) * math.pi / 2) ** 0.72 * (1.0 if t < 0.62 else 1.0 - 0.03 * (t - 0.62))), keel + (top - keel) * t ** 0.92


def shell(p, look, pitch):
    """Planks edge to edge, each a little round, with the heads of the pegs that hold them; black with pitch below the water"""
    import numpy as np
    planks, rows, columns = 15, 15 * 6, 150
    b = bmesh.new()
    low = b.verts.layers.float.new('low')
    halves = []
    for s in (1, -1):
        grid = []
        for i in range(columns + 1):
            z = -1.30 + 2.60 * i / columns
            line_ = []
            for j in range(rows + 1):
                t = j / rows
                x, y = side(z, t)
                u = (t * planks) % 1
                seam = 1 - min(1.0, min(u, 1 - u) / 0.10)
                x2, y2 = side(z, min(1, t + 0.01))
                n = Vector((y2 - y + 1e-6, -(x2 - x))).normalized()
                off = 0.0016 * math.sin(math.pi * u) - 0.0030 * seam
                v = b.verts.new(at(s * (x + n.x * off), y + n.y * off, z))
                v[low] = y
                line_.append(v)
            grid.append(line_)
        for i in range(columns):
            for j in range(rows):
                f = (grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1])
                b.faces.new(f if s > 0 else f[::-1])
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=0.0004)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    thing = craft.from_bmesh(b, 'hull', look)
    thing.data.materials.append(pitch)
    values = [d.value for d in thing.data.attributes['low'].data]
    for f in thing.data.polygons: f.material_index = int(sum(values[v] for v in f.vertices) / len(f.vertices) < 0.030 + 0.004 * math.sin(f.center.y * 40))
    b = bmesh.new()
    halves = []
    steps = [-1.30, -1.24, -1.16, -1.06, -0.92, -0.76, -0.55, -0.25, 0.05, 0.35, 0.58, 0.76, 0.92, 1.06, 1.17, 1.25, 1.30]
    ts = [0.0, 0.10, 0.22, 0.36, 0.52, 0.75, 1.0]
    for s in (1, -1):
        grid = [[b.verts.new(at(s * side(z, t)[0], side(z, t)[1], z)) for t in ts] for z in steps]
        for g, h in zip(grid, grid[1:]):
            for j in range(len(ts) - 1):
                f = (g[j], h[j], h[j + 1], g[j + 1])
                b.faces.new(f if s > 0 else f[::-1])
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=0.0004)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    low = craft.from_bmesh(b, 'low hull')
    low.hide_render = True
    p.put('hull', thing)
    p.simple([thing], 999, 'wood', 'hull', shape=[low], reach=0.012)


def rails(p, oak, dark, paint):
    """Wales, rail, outriggers on their brackets, the deck on its posts"""
    zs = [-1.27 + 2.54 * i / 40 for i in range(41)]
    wales, painted = [], []
    for s in (1, -1):
        for t, r in ((0.56, 0.0105), (0.74, 0.0095)):
            wales.append(craft.rope([at(s * (side(z, t)[0] + 0.005), side(z, t)[1], z) for z in zs], r, 'wale', dark, sides=3))
        painted.append(craft.rope([at(s * (side(z, 0.99)[0] + 0.004), sheer(z), z) for z in zs], 0.0135, 'rail', paint, sides=3))
        # Outrigger: a box beam with the upper tholes on it
        beam = craft.rope([at(s * x, y, z) for x, y, z in ((0.245, 0.372, 0.84), (0.318, 0.376, 0.74), (0.326, 0.376, 0.0), (0.318, 0.376, -0.80), (0.245, 0.372, -0.90))], 0.021, 'outrigger', paint, sides=2)
        painted.append(beam)
        wales.append(craft.rope([at(s * x, y, z) for x, y, z in ((0.240, 0.330, 0.82), (0.308, 0.330, 0.73), (0.314, 0.330, 0.0), (0.308, 0.330, -0.79), (0.240, 0.330, -0.88))], 0.011, 'wale', oak, sides=2))
        for i in range(13):
            z = -0.82 + 0.128 * i
            wales.append(craft.rope([at(s * (side(z, 0.56)[0] + 0.004), side(z, 0.56)[1] + 0.006, z), at(s * 0.300, 0.330, z)], 0.0068, 'bracket', oak, sides=2))
    p.put('rails', *wales, *painted)
    p.simple(wales, 1100, 'wood', 'hull', reach=0.010)
    p.simple(painted, 520, 'paint', 'hull', team=0.0, reach=0.012)
    # Deck of five planks a side, on posts
    deck, rnd = [], random.Random(4)
    for i in range(6):
        for a, c in ((-0.84, -0.30), (-0.30, 0.22), (0.22, 0.76)):
            b = bmesh.new()
            bmesh.ops.create_cube(b, size=1)
            cut = rnd.uniform(-0.05, 0.05)
            x = -0.110 + 0.044 * i
            for v in b.verts: v.co = at(x + v.co.x * 0.0415, 0.520 + v.co.z * 0.015 + rnd.uniform(-0.0006, 0.0006), (a + c) / 2 + v.co.y * (c - a - 0.004))
            plank = craft.from_bmesh(b, 'plank', oak)
            craft.modify(plank, 'BEVEL', width=0.0016, segments=2)
            deck.append(craft.settle(plank))
    edges = [craft.rope([at(s * 0.136, 0.522, z) for z in (-0.85, 0.0, 0.77)], 0.0115, 'deck edge', dark, sides=2) for s in (1, -1)]
    posts = [craft.rope([at(s * 0.122, 0.26, -0.80 + 0.1935 * i), at(s * 0.122, 0.515, -0.80 + 0.1935 * i)], 0.0072, 'post', dark, sides=2) for s in (1, -1) for i in range(9)]
    floor = []
    for y, a, c in ((0.30, -1.20, 1.18),):  # what is under the rowers: dark bottom boards, and fore and aft decks
        b = bmesh.new()
        rows = [[b.verts.new(at(x * (side(z, 0.60)[0] - 0.006), (0.16 if -0.86 < z < 0.80 else sheer(z) - 0.055), z)) for x in (-1, -0.33, 0.33, 1)] for z in [a + (c - a) * i / 40 for i in range(41)]]
        for r, q in zip(rows, rows[1:]):
            for i in range(3): b.faces.new((r[i], r[i + 1], q[i + 1], q[i]))
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        floor.append(craft.from_bmesh(b, 'boards', oak))
    p.put('deck', *deck, *edges, *posts, *floor)
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1)
    for v in b.verts: v.co = at(v.co.x * 0.264, 0.520 + v.co.z * 0.015, -0.04 + v.co.y * 1.60)
    low = craft.from_bmesh(b, 'low deck')
    low.hide_render = True
    p.simple(deck, 99, 'wood', 'hull', shape=[low], reach=0.010)
    p.simple([*edges, *posts], 330, 'wood', 'hull', reach=0.008)
    p.simple(floor, 150, 'wood', 'hull', reach=0.008)


def ends(p, dark, bronze, paint):
    """The ram, the stem with its post, the stern that curls forward into a fan, and the eyes"""
    # Cast in one piece around keel and wales: a throat that widens to three horizontal fins joined by an upright
    b = bmesh.new()
    rings = []
    for i in range(15):
        t = i / 14
        z = 1.12 + 0.46 * t
        wide, high, y = 0.072 - 0.036 * t, 0.085 - 0.030 * t, 0.045 - 0.012 * t
        rings.append([b.verts.new(at(wide * math.copysign(abs(math.cos(a)) ** 0.8, math.cos(a)), y + high * math.copysign(abs(math.sin(a)) ** 0.8, math.sin(a)), z)) for a in [2 * math.pi * k / 28 for k in range(28)]])
    for r, q in zip(rings, rings[1:]):
        for k in range(28): b.faces.new((r[k], r[(k + 1) % 28], q[(k + 1) % 28], q[k]))
    b.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    throat = craft.from_bmesh(b, 'ram', bronze)
    metal = [throat]
    def block(x, y, z, size, name='ram', look=bronze, bevel=0.004):
        b = bmesh.new()
        bmesh.ops.create_cube(b, size=1)
        for v in b.verts: v.co = at(x + v.co.x * size[0], y + v.co.z * size[1], z + v.co.y * size[2])
        out = craft.from_bmesh(b, name, look)
        craft.modify(out, 'BEVEL', width=bevel, segments=3)
        craft.modify(out, 'SUBSURF', levels=2, subdivision_type='SIMPLE')
        return craft.settle(out)
    for y in (0.085, 0.033, -0.019): metal.append(block(0, y, 1.555, (0.165, 0.017, 0.100)))
    metal.append(block(0, 0.033, 1.560, (0.026, 0.150, 0.088)))
    metal.append(craft.rope([at(0, 0.285, 1.22), at(0, 0.275, 1.34), at(0, 0.262, 1.43)], [0.040, 0.034, 0.022], 'upper ram', bronze, sides=4))
    metal.append(craft.move(craft.lathe([(0.0, 0.036), (0.018, 0.032), (0.032, 0.016), (0.036, 0.0), (0.030, -0.020), (0.0, -0.036)], 'ball', bronze, 24), at=at(0, 0.800, 1.285)))
    wood = [craft.rope([at(0, y, z) for y, z in ((0.05, 1.20), (0.30, 1.27), (0.50, 1.335), (0.66, 1.375), (0.77, 1.335), (0.79, 1.290))], [0.040, 0.046, 0.042, 0.034, 0.026, 0.018], 'stem', dark, sides=4)]
    wood.append(craft.rope([at(0, y, z) for y, z in ((0.10, -1.14), (0.36, -1.245), (0.62, -1.315), (0.82, -1.375), (1.00, -1.360), (1.12, -1.255))], [0.040, 0.052, 0.046, 0.038, 0.030, 0.020], 'stern post', dark, sides=4))
    fan = []
    for i in range(5):  # the aphlaston
        k = i / 4  # the outermost rises highest and reaches farthest over the deck
        path = [at(0, 0.90, -1.385 + 0.012 * i), at(0, 1.02 + 0.03 * k, -1.390 - 0.030 * k), at(0, 1.13 + 0.10 * k, -1.345 - 0.055 * k), at(0, 1.19 + 0.20 * k, -1.245 - 0.030 * k), at(0, 1.185 + 0.27 * k, -1.140 + 0.045 * k)]
        horn = craft.rope(path, [0.016, 0.021, 0.021, 0.016, 0.007], 'fan', paint, sides=3)
        for v in horn.data.vertices: v.co.x *= 2.1 * (1 - 0.5 * max(0.0, (v.co.z - 1.0) / 0.45))
        fan.append(horn)
        metal.append(craft.move(craft.lathe([(0.0, 0.016), (0.014, 0.008), (0.016, 0.0), (0.0, -0.016)], 'ball', bronze, 14), at=path[-1]))
    p.put('ends', *metal, *wood, *fan)
    p.simple(metal, 620, 'bronze', 'hull', reach=0.010)
    p.simple(wood, 340, 'wood', 'hull', reach=0.008)
    p.simple(fan, 220, 'paint', 'hull', team=0.5, reach=0.008)
    white, black, iris = M.plain('marble', (0.72, 0.68, 0.60), 0.5), M.plain('eye black', (0.02, 0.02, 0.022), 0.5), M.plain('eye red', (0.34, 0.06, 0.03), 0.5)
    eyes = []
    for s in (1, -1):
        z = 1.02
        x, y = side(z, 0.72)
        x2, _ = side(z + 0.05, 0.72)
        out = Vector((s * 0.05, -(x2 - x), 0))
        n = Vector((s, (x2 - x) / 0.05 * -1, 0.06)).normalized()
        m = Matrix.Translation(at(s * x, y, z)) @ n.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        for look, wide, high, off in ((black, 0.092, 0.050, 0.001), (white, 0.080, 0.040, 0.004), (iris, 0.034, 0.034, 0.007), (black, 0.018, 0.018, 0.009)):
            disc = craft.lathe([(0.0, off + 0.003), (0.8, off + 0.0025), (1.0, off), (1.0, off - 0.012)], 'eye', look, 36)
            for v in disc.data.vertices:
                r = math.hypot(v.co.x, v.co.y)
                almond = 1 - 0.45 * abs(v.co.x) ** 2.5 if wide != high else 1
                v.co.x, v.co.y = v.co.x * wide, v.co.y * high * almond
            disc.data.transform(m)
            eyes.append(disc)
    p.put('ends', *eyes)
    p.simple(eyes, 190, 'stone', 'hull', reach=0.012)


def sails(p, dark, rope, cloth, dyed):
    """Two masts, and sails that the wind has filled: Blender's cloth, held at yard and sheets, with wind from astern"""
    def sail(name, look, team, z, low, high, wide, belly, triangles, stripes=()):
        b = bmesh.new()
        columns, rows = 30, 26
        grid = [[b.verts.new(at((i / columns - 0.5) * wide * (1 - 0.05 * (1 - j / rows)), low + (high - low) * j / rows, z + 0.006 * math.sin(i * 0.9))) for i in range(columns + 1)] for j in range(rows + 1)]
        for j in range(rows):
            for i in range(columns): b.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
        thing = craft.from_bmesh(b, name, look)
        held = thing.vertex_groups.new(name='held')
        held.add([j * (columns + 1) + i for j in range(rows + 1) for i in range(columns + 1) if j == rows and i % 3 == 0 or j == 0 and i in (0, columns)], 1.0, 'REPLACE')
        # As a wind that stops: a belly is drawn in, and the cloth settles into what its ropes leave it
        for v in thing.data.vertices:
            u, w = v.co.x / wide * 2, (v.co.z - low) / (high - low)
            v.co.y -= belly * (1 - u * u) * math.sin(math.pi * min(1, 0.10 + 0.86 * w)) ** 0.8
        wind = bpy.data.objects.new('wind', None)
        bpy.context.collection.objects.link(wind)
        bpy.context.view_layer.objects.active = wind
        bpy.ops.object.select_all(action='DESELECT')
        wind.select_set(True)
        bpy.ops.object.forcefield_toggle()
        wind.field.type, wind.field.strength, wind.field.noise = 'WIND', 14.0, 1.0
        wind.rotation_euler = (math.radians(90), 0, 0)  # blows towards -y: ahead
        wind.location = (0, 1.5, (low + high) / 2)
        bpy.context.scene.gravity = (0, 0, -3.0)
        craft.drape(thing, frames=24, pin='held', stiff=30, mass=0.12, bend=0.4)
        bpy.context.scene.gravity = (0, 0, -9.81)
        bpy.data.objects.remove(wind)
        craft.modify(thing, 'SUBSURF', levels=1)
        craft.settle(thing)
        sheet = p.sheet(thing, 0.0)
        craft.modify(thing, 'SOLIDIFY', thickness=0.004, offset=0)
        craft.settle(thing)
        seams = [craft.rope([at((u - 0.5) * wide, low + 0.01 + (high - low - 0.02) * k / 12, 0) for k in range(13)], 0.0022, 'seam', rope, sides=1) for u in (0.2, 0.4, 0.6, 0.8)]
        lie = craft.tree_of(thing)
        for t in seams:
            for v in t.data.vertices:
                hit = lie.ray_cast(Vector((v.co.x, -3, v.co.z)), Vector((0, 1, 0)))[0]
                if hit: v.co.y = hit.y - 0.0006 + (v.co.y * 0.4)
        yard = craft.rope([at(x * wide * 0.54, high + 0.016 - 0.030 * abs(x) ** 2, z) for x in (-1, -0.5, 0, 0.5, 1)], [0.009, 0.015, 0.018, 0.015, 0.009], 'yard', dark, sides=3)
        ties = [craft.rope([at(x * wide * 0.5 + 0.014 * math.cos(a), high + 0.010 - 0.030 * abs(x) ** 2 + 0.026 * math.sin(a), z + 0.024 * math.cos(a)) for a in [2 * math.pi * k / 9 for k in range(9)]], 0.0032, 'tie', rope, closed=True, sides=1) for x in (-0.95, -0.72, -0.48, -0.24, 0, 0.24, 0.48, 0.72, 0.95)]
        p.put('sails', thing, *seams, yard, *ties)
        p.simple([thing, *seams], triangles, 'linen', 'sail', shape=[sheet], team=team, reach=0.010)
        p.simple([yard, *ties], 150, 'wood', 'sail', reach=0.007)
    sail('sail', cloth, 1.0, 0.115, 0.86, 1.42, 1.04, 0.19, 420)
    sail('boat sail', dyed, 0.5, 0.875, 0.80, 1.05, 0.46, 0.09, 160)
    masts = [craft.rope([at(0, y, z) for y, z in ((0.28, 0.06), (0.9, 0.06), (1.54, 0.06))], [0.027, 0.024, 0.014], 'mast', dark, sides=4), craft.rope([at(0, y, z) for y, z in ((0.36, 0.84), (0.75, 0.85), (1.12, 0.865))], [0.019, 0.017, 0.010], 'mast', dark, sides=4)]
    lines = []
    for a, b in (((0, 1.50, 0.06), (0, 0.66, 1.36)), ((0, 1.50, 0.06), (0, 0.92, -1.33)), ((0, 1.48, 0.06), (0.315, 0.40, -0.12)), ((0, 1.48, 0.06), (-0.315, 0.40, -0.12)), ((0, 1.10, 0.865), (0, 0.74, 1.37)),
                 ((0.495, 0.87, 0.12), (0.300, 0.41, -0.42)), ((-0.495, 0.87, 0.12), (-0.300, 0.41, -0.42))):
        lines.append(craft.rope([Vector(at(*a)).lerp(at(*b), t) - Vector((0, 0, 0.020 * math.sin(math.pi * t))) for t in (0, 0.25, 0.5, 0.75, 1)], 0.0042, 'rigging', rope, sides=1))
    p.put('sails', *masts, *lines)
    p.simple(masts, 190, 'wood', 'hull', reach=0.008)
    p.simple(lines, 190, 'linen', 'hull', reach=0.006)


def oars(p, pale):
    """One, and then a hundred: three rows, each lower one a little aft of and under the one above, their blades in one line"""
    b = bmesh.new()
    long = 0.66
    shaft = craft.rope([Vector((0, 0, 0.17)), Vector((0, 0, 0.0)), Vector((0, 0, -long * 0.80)), Vector((0, 0, -long * 0.86))], [0.0078, 0.0088, 0.0068, 0.0060], 'oar', pale, sides=3)
    bmesh.ops.create_cube(b, size=1)
    bmesh.ops.subdivide_edges(b, edges=b.edges, cuts=5, use_grid_fill=True)
    for v in b.verts:
        t = v.co.z + 0.5  # 1 at the shaft
        v.co = Vector((v.co.x * (0.052 - 0.030 * t ** 2), v.co.y * 0.0065, -long * (1.06 - 0.24 * t)))
    blade = craft.from_bmesh(b, 'blade', pale)
    craft.modify(blade, 'SUBSURF', levels=1)
    craft.settle(blade)
    b = bmesh.new()
    def prism(points):
        rows = [[b.verts.new(Vector((x * math.cos(a), y * math.sin(a), z))) for a in [2 * math.pi * k / 4 + math.pi / 4 for k in range(4)]] for x, y, z in points]
        for r, q in zip(rows, rows[1:]):
            for k in range(4): b.faces.new((r[k], r[(k + 1) % 4], q[(k + 1) % 4], q[k]))
        b.faces.new(rows[-1])
    prism([(0.0105, 0.0105, 0.17), (0.0105, 0.0105, -long * 0.80), (0.014, 0.0075, -long * 0.84), (0.037, 0.0055, -long * 0.96), (0.036, 0.0045, -long * 1.06)])
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    low = craft.from_bmesh(b, 'low oar')
    low.hide_render = True
    places, far = [], []
    for s, bone in ((-1, 'oarsR'), (1, 'oarsL')):
        for row, (x, y, out, shift, n) in enumerate(((0.326, 0.398, 0.86, 0.0, 12), (0.252, 0.262, 0.80, 0.045, 11), (0.222, 0.150, 0.735, 0.090, 11))):
            for i in range(n):
                z = -0.80 + 0.1275 * i + shift
                a, e = at(s * x, y, z), at(s * out, -0.055, z - 0.02)
                way = (e - a).normalized()
                m = Matrix.Translation(a) @ (-way).to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((1, 1, (e - a).length / (long * 1.06), 1))
                places.append((m, bone))
    p.put('oars', shaft, blade)
    def piece():
        from unit import Piece
        return Piece(low, [shaft, blade], 'wood', 'oarsR', reach=0.008, copies=places)
    p.low.append(piece)


def steering(p, pale, rope):
    things = []
    for s in (1, -1):
        things.append(craft.rope([at(s * 0.125, 0.83, -1.02), at(s * 0.215, 0.42, -1.10), at(s * 0.300, 0.02, -1.19)], [0.010, 0.013, 0.011], 'steering oar', pale, sides=3))
        b = bmesh.new()
        bmesh.ops.create_cube(b, size=1)
        bmesh.ops.subdivide_edges(b, edges=b.edges, cuts=4, use_grid_fill=True)
        for v in b.verts: v.co = Vector((v.co.x * 0.010, v.co.y * (0.088 - 0.03 * (v.co.z + 0.5)), v.co.z * 0.30))
        blade = craft.from_bmesh(b, 'steering blade', pale)
        craft.modify(blade, 'SUBSURF', levels=1)
        craft.settle(blade)
        a, e = at(s * 0.265, 0.18, -1.150), at(s * 0.322, -0.10, -1.215)
        blade.data.transform(Matrix.Translation((a + e) / 2) @ (a - e).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4())
        things.append(blade)
        things.append(craft.rope([at(s * (0.215 + 0.022 * math.cos(a)), 0.42 + 0.020 * math.sin(a), -1.10 + 0.020 * math.cos(a)) for a in [2 * math.pi * k / 10 for k in range(10)]], 0.005, 'tie', rope, closed=True))
    p.put('steering', *things)
    p.simple(things, 260, 'wood', 'steer', reach=0.008)


def _man(build, seed, scowl, **more):
    body, details = human.somebody(build, {'caucasian': 1.0}, seed, scowl)
    return dict(body=body, details=details, **more)


class Rower(Somebody):
    """On his bench, leaning into the stroke, both hands on the loom"""
    def seat(self):
        human.turn(self.rig, 'spine05', (1, 0, 0), -12)
        human.turn(self.rig, 'spine03', (1, 0, 0), -10)
        for side, s in (('L', 1), ('R', -1)):
            human.turn(self.rig, f'upperleg01.{side}', (1, 0, 0), -66)
            human.turn(self.rig, f'lowerleg01.{side}', (1, 0, 0), 62)
            human.turn(self.rig, f'upperarm01.{side}', (1, 0, 0), -46)
            human.turn(self.rig, f'upperarm01.{side}', (0, 0, 1), -s * 14)
            human.turn(self.rig, f'lowerarm01.{side}', (1, 0, 0), -8)

    def hidden(self, i, c): return super().hidden(i, c) or c.z < self.waist.z - 0.13  # what is under the gunwale


def crew(p):
    """Rowers bake once and sit in many places; marines and a helmsman stand on deck"""
    out = []
    dye, flax = M.woven('dyed wool', (0.80, 0.80, 0.80), threads=700, deep=0.88), M.woven('rower linen', (0.47, 0.39, 0.27), threads=700, deep=0.88)
    leather, bronze = M.hide('leather 0', (0.15, 0.075, 0.035), rough=0.6), armour.bronze()
    one = Rower(_man('lean', 95, 0.2, skin='young_caucasian_male', tint=(0.72, 0.55, 0.43), hair=(0.06, 0.04, 0.03), iris=(0.1, 0.06, 0.04)), 0)
    one.hair(long=0.030, lift=0.2, count=1700, few=20, triangles=240)
    import gear
    one.worn = []
    one.finish()
    cloth = craft.skin_of(one.body, lambda q: one.waist.z - 0.13 < q.z < one.waist.z + 0.03 and abs(q.x) < 0.30 and q.y > one.waist.y - 0.42, 'loincloth', flax, 0.010)
    craft.modify(cloth, 'SMOOTH', factor=0.7, iterations=6)
    craft.settle(cloth)
    one.put('cloth', cloth)
    one.simple([cloth], 260, 'linen', 'hull', reach=0.02)
    seat = min(v.co.z for v in one.body.data.vertices if abs(v.co.x) < 0.12 and abs(v.co.y - one.waist.y) < 0.14)
    places = []
    for s in (1, -1):  # they look aft; the upper row sits outboard under the edge of the deck
        for row, (x, y, n, shift) in enumerate(((0.186, 0.298, 12, 0.110),)):
            for i in range(n):
                z = -0.80 + 0.1275 * i + shift
                wide = 1 + 0.05 * math.sin(i * 2.7 + row)
                places.append(Matrix.Translation(at(s * x, y, z)) @ Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Diagonal((MAN * wide, MAN, MAN * 0.96, 1)) @ Matrix.Translation((0, -one.waist.y, -seat)))
    out.append(machine.aboard(p, one, places, 'rowers', 620))
    def standing(who, k, dress, places, triangles):
        q = Somebody(who, k)
        dress(q)
        q.finish()
        out.append(machine.aboard(p, q, places, 'hull', triangles))
    def hoplite(q):
        linen = M.woven('linen 0', (0.50, 0.42, 0.30), threads=700, deep=0.88)
        q.shirt(linen, sleeve=0.30, slack=0.04, belted=0.036)
        q.skirt(linen, long=0.34, flare=0.42, folds=10, trim=(0.15, dye), trim_team=0.5)
        armour.breastplate(q, bronze, leather)
        armour.samnite_belt(q, bronze)
        armour.greaves(q, bronze, 'RL')
        q.shoes(leather, high=0.012)
        armour.italic(q, bronze)
        q.beard(0.03)
        armour.round_shield(q, radius=0.42)
        armour.spear(q, long=2.10, grip_at=0.95, head=0.24)
    def helmsman(q):
        q.shirt(flax, sleeve=0.5, slack=0.05)
        q.skirt(flax, long=0.42, flare=0.42, folds=9, trim=(0.12, dye), trim_team=0.5)
        q.belt(leather)
        q.mantle(dye, reach=0.30, open_at=-30, team=1.0, clasp=bronze)
        q.shoes(leather, high=0.012)
        q.hair(long=0.05, lift=0.2)
        q.beard(0.05)
    def stand(x, y, z, turn): return Matrix.Translation(at(x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Scale(MAN, 4)
    standing(_man('soldier', 96, 0.3, skin='young_caucasian_male', tint=(0.84, 0.67, 0.55), hair=(0.07, 0.045, 0.03), iris=(0.1, 0.06, 0.04)), 1, hoplite, [stand(0.0, 0.528, 0.66, 6), stand(-0.045, 0.528, 0.33, -38), stand(0.045, 0.528, -0.30, 42), stand(-0.04, 0.528, -0.62, -24)], 2100)
    standing(_man('veteran', 97, 0.1, skin='middleage_caucasian_male', tint=(0.80, 0.62, 0.50), hair=(0.22, 0.20, 0.18), iris=(0.1, 0.06, 0.04)), 2, helmsman, [stand(0.0, sheer(-1.0) - 0.05, -0.99, 0)], 1700)
    return out


def build(k=0):
    global _p
    p = _p = machine.Thing()
    oak, dark, pale = (M.wood(n, c, stretch=(60, 5, 60)) for n, c in (('pine', (0.36, 0.215, 0.105)), ('oak dark', (0.17, 0.095, 0.050)), ('ash pale', (0.47, 0.34, 0.185))))
    pitch, rope = M.plain('pitch', (0.030, 0.026, 0.024), 0.55, bumps=120), M.plain('hemp', (0.42, 0.33, 0.20), 0.85, bumps=200)
    bronze, paint = M.plain('cast bronze', (0.44, 0.27, 0.11), 0.42, bumps=60), M.plain('ship paint', (0.74, 0.72, 0.66), 0.6, bumps=30)
    shell(p, oak, pitch)
    rails(p, oak, dark, paint)
    ends(p, dark, bronze, paint)
    sails(p, dark, rope, M.woven('sail cloth', (0.80, 0.78, 0.72), threads=900, deep=0.9), M.woven('dyed wool', (0.80, 0.80, 0.80), threads=700, deep=0.88))
    oars(p, pale)
    steering(p, pale, rope)
    p.people = crew(p)
    return p.parts['hull'][0], None, p.parts


def pieces(body, rig, parts, k): return _p.pieces() + [q for group in _p.people for q in group]


def actions(rig):
    """The ship on a swell, under oars, ramming, struck, and going down by the stern. Oars dip around the line of their tholes and slide back and forth."""
    from machine import action
    rest = {'oarsR': (0, 0, -6), 'oarsL': (0, 0, 6)}
    def m(**more): return {**rest, **more}
    calm = [(0.0, m(hull=(1, 0, 2))), (0.9, m(hull=(0, 0, 0, 0, 0.012), sail=(0, 3, 0), oarsR=(0, 0, 2), oarsL=(0, 0, 2))), (1.8, m(hull=(-1, 0, -2), steer=(0, 5, 0))), (2.7, m(hull=(0, 0, 0, 0, -0.012), sail=(0, -3, 0), oarsR=(0, 0, -2), oarsL=(0, 0, -2))), (3.6, m(hull=(1, 0, 2)))]
    row, reach = [], 0.16
    for i, (z, dip) in enumerate(((1, 4), (0, 9), (-1, 4), (0, -13), (1, 4))):
        row.append((i * 0.225, dict(oarsR=(0, 0, dip, 0, 0, z * reach), oarsL=(0, 0, -dip, 0, 0, z * reach), rowers=(0, 0, 0, 0, 0, z * reach * 0.35), steer=(0, 6 * z, 0), sail=(0, 3 * z, 0), hull=(1.2 * z, 0, 1.5 * (i % 2), 0, 0.012 * z))))
    attack = [(0.0, m(hull=(1, 0, 2))), (0.3, m(hull=(-3, 0, 0, 0, 0.02), oarsR=(0, 0, 10, 0, 0, -reach), oarsL=(0, 0, -10, 0, 0, -reach))), (0.55, m(hull=(3, 0, 0, 0, -0.01))), (0.9, m(hull=(1, 0, 2)))]
    hit = [(0.0, calm[0][1]), (0.12, m(hull=(-3, 0, -8, 0, -0.03))), (0.5, calm[0][1])]
    die = [(0.0, calm[0][1]), (0.4, m(hull=(-8, 0, 16, 0, -0.08))), (1.2, m(hull=(-34, 0, 30, 0, -1.15)))]
    return {'idle': action(rig, 'idle', calm), 'walk': action(rig, 'walk', row), 'attack': action(rig, 'attack', attack), 'hit': action(rig, 'hit', hit), 'die': action(rig, 'die', die, cyclic=False)}
