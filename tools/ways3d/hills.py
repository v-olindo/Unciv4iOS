"""Where ways go into mountains. The way comes out along +x at z = 0; the ground is cut away before the portal and heaped up behind it by Earthworks.kt."""
import math
import random

import bpy

from bridges import CONCRETE, COPING, ROCK, STONE, both, solid, state
from pieces import box, cut, modifier, paint, _keep

PIECES = {}


def piece(name):
    def keep(make):
        PIECES[name] = make
        return make
    return keep


def opening(width, spring, crown, k=1.0):
    """Outline of a tunnel, from below the ground up and around"""
    parts = 6 if state["far"] else 18
    points = [(-width, -0.06), (-width, spring)]
    points += [(-width * math.cos(math.pi * n / parts), spring + (crown - spring) * math.sin(math.pi * n / parts)) for n in range(1, parts)]
    return [(x * k, z) for x, z in points + [(width, spring), (width, -0.06)]]


def rocky_back(top, wide, deep, seed):
    """The mountain itself, where it closes over the vault: broken rock, highest behind the front and running out into the slope on all other sides"""
    chance = random.Random(seed)
    for n, (x, y, size, high) in enumerate(((-0.075, 0, 1.0, 1.0), (-0.060, -0.105, 0.74, 0.86), (-0.060, 0.105, 0.74, 0.84), (-0.150, 0.03, 0.85, 0.86), (-0.035, -0.165, 0.55, 0.62), (-0.035, 0.165, 0.55, 0.60))):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1 if state["far"] else 3, radius=0.5, location=(x, y, top * high * 0.42), rotation=(0, 0, chance.random() * 3))
        k = 0.90 + 0.14 * chance.random()
        made = _keep("rock", paint("rock", (0.66 * k, 0.655 * k, 0.64 * k), 0.9))
        made.scale = (deep * size, wide * size, top * high * 1.36)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        for scale, strength in ((0.07, 0.030), (0.025, 0.012)) if not state["far"] else ():
            texture = bpy.data.textures.new("strata", "VORONOI" if scale > 0.05 else "CLOUDS")
            texture.noise_scale = scale
            modifier(made, "DISPLACE", texture=texture, strength=strength, mid_level=0.5, texture_coords="GLOBAL")
        # Nothing of it before the front
        cut(made, box("before the front", (0.4, 0.8, 0.8), (0.2 - 0.012, 0, 0.2), ROCK()))
        if not state["far"]: modifier(made, "DECIMATE", ratio=0.34)


def bore(width, spring, crown, lining, long=0.10):
    """A lining that goes back into the dark"""
    outline = opening(width, spring, crown)
    mesh = bpy.data.meshes.new("lining")
    rings = 4 if not state["far"] else 2
    points, faces, count = [], [], len(outline)
    for r in range(rings):
        points += [(0.010 - long * r / (rings - 1), y, z) for y, z in outline]
    for r in range(rings - 1):
        for n in range(count - 1): faces.append((r * count + n, r * count + n + 1, (r + 1) * count + n + 1, (r + 1) * count + n))
    mesh.from_pydata(points, [], faces)
    for shade in (lining(0.62), lining(0.34), lining(0.14)): mesh.materials.append(shade)
    for n, face in enumerate(mesh.polygons): face.material_index = n // (count - 1) if not state["far"] else 1
    thing = bpy.data.objects.new("lining", mesh)
    bpy.context.collection.objects.link(thing)
    solid("darkness", outline, 0.001, paint("plaster", (0.02, 0.02, 0.025)), axis="X", at=0.010 - long)


@piece("portal")
def stone_portal():
    """Cut stone: a ring of wedge stones with its keystone, pilasters, a cornice and a parapet that keeps falling rock off the way, wing walls that step down with the slope"""
    width, spring, crown = 0.064, 0.070, 0.132
    face = solid("front", [(-0.150, -0.06), (-0.150, 0.118), (-0.104, 0.160), (0.104, 0.160), (0.150, 0.118), (0.150, -0.06)], 0.014, STONE(0.92), axis="X")
    cut(face, solid("way in", opening(width, spring, crown), 0.05, STONE(), axis="X"))
    bore(width, spring, crown, lambda k: paint("brick", (0.72 * k, 0.60 * k, 0.52 * k), 0.9))
    if not state["far"]:
        count = 13
        def at(angle, more): return (-(width + more) * math.cos(angle), spring + (crown - spring + more) * math.sin(angle))
        for n in range(count):
            a, b = math.pi * (n + 0.05) / count, math.pi * (n + 0.95) / count
            high = 0.016 if n != count // 2 else 0.024
            solid("voussoir", [at(a, -0.001), at(b, -0.001), at(b, high), at(a, high)], 0.0035, COPING(), axis="X", at=0.0152)
    both(lambda s: box("pilaster", (0.012, 0.020, 0.200), (0.016, s * 0.096, 0.058), STONE(1.0), 0 if state["far"] else 0.0015))
    box("cornice", (0.046, 0.226, 0.0085), (0.002, 0, 0.1610), COPING(), 0 if state["far"] else 0.002)
    box("parapet", (0.024, 0.208, 0.0180), (-0.001, 0, 0.1740), STONE(0.98))
    box("coping", (0.032, 0.218, 0.0060), (-0.001, 0, 0.1855), COPING(), 0 if state["far"] else 0.0015)
    both(lambda s: wing(s, STONE(0.90), STONE(1.05)))
    rocky_back(0.190, 0.205, 0.175, 4)


def wing(s, wall, top, angle=0.42, long=0.17, high=0.128, start=0.104):
    """Holds the side of the cut, lower with every step away from the front"""
    steps = 2 if state["far"] else 4
    for n in range(steps):
        a, b = long * n / steps, long * (n + 1) / steps
        z = high - (high - 0.022) * (n + 0.35) / steps
        for name, low, up, thick, kind, bevel in (("wing", -0.06, z, 0.018, wall, 0), ("coping", z, z + 0.0062, 0.024, top, 0.0014)):
            made = box(name, (b - a, thick, up - low), ((a + b) / 2, 0, (low + up) / 2), kind, 0 if state["far"] else bevel)
            x, z0 = (a + b) / 2, (low + up) / 2
            made.location = (0.012 + x * math.cos(angle), s * (start + x * math.sin(angle)), z0)
            made.rotation_euler = (0, 0, s * angle)


@piece("portal@6")
def concrete_portal():
    """A concrete tube cut off at a slant that sticks out of the slope, with a collar, and retaining walls"""
    width, spring, crown = 0.068, 0.066, 0.138
    outer = solid("tube", opening(width + 0.016, spring, crown + 0.016), 0.040, CONCRETE(1.0), axis="X", at=0.006)
    cut(outer, solid("way in", opening(width, spring, crown), 0.10, CONCRETE(), axis="X"))
    tool = box("slant", (0.2, 0.4, 0.3), (0.118, 0, 0.12), CONCRETE(), turn=(0, -0.42, 0))
    cut(outer, tool)
    bore(width, spring, crown, lambda k: CONCRETE(k))
    both(lambda s: wing(s, CONCRETE(0.90), CONCRETE(1.05), angle=0.30, high=0.100, start=0.092, long=0.15))
    both(lambda s: box("lamp", (0.006, 0.010, 0.005), (0.012, s * 0.030, 0.150), paint("plaster", (1.0, 0.86, 0.55), 0.3)))
    rocky_back(0.176, 0.200, 0.170, 9)


@piece("quarry-face")
def quarry_face(): living_rock(-1.0, 1.0)


@piece("quarry-side")
def quarry_side():
    """Where a track comes in over the other flank"""
    living_rock(-1.0, 0.12)


def living_rock(first, last):
    """The hill that a quarry was cut from: living rock round three sides of the pit (open towards -y), sheer and stepped in benches inside, running out into grass outside"""
    chance = random.Random(27)
    count = 7 if state["far"] else 11
    lumps = []
    for n in range(count):
        t = n / (count - 1) * 2 - 1
        if t < first - 0.01 or t > last:
            for _ in range(5): chance.random()
            continue
        angle = t * 1.95
        high = 0.145 * (1 - abs(t) ** 2.2) + 0.022
        x, y = 0.292 * math.sin(angle), 0.245 * math.cos(angle) - 0.005
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1 if state["far"] else 3, radius=0.5, location=(x, y, high * 0.10), rotation=(0, 0, chance.random() * 3))
        k = 0.92 + 0.12 * chance.random()
        made = _keep("rock", paint("rock", (0.70 * k, 0.685 * k, 0.65 * k), 0.9))
        made.scale = (0.150 + 0.05 * chance.random(), 0.135 + 0.04 * chance.random(), high * 1.85 * (0.85 + 0.25 * chance.random()))
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        for scale, strength in ((0.06, 0.030), (0.022, 0.011)) if not state["far"] else ():
            texture = bpy.data.textures.new("strata", "VORONOI" if scale > 0.05 else "CLOUDS")
            texture.noise_scale = scale
            modifier(made, "DISPLACE", texture=texture, strength=strength, mid_level=0.5, texture_coords="GLOBAL")
        lumps.append(made)
    # The cut itself: the floor, and a bench half way up that is a little wider
    for made in lumps:
        for low, more in ((-0.02, 0.0), (0.062, 0.030), (0.112, 0.052)):
            half, back = 0.246 + more, 0.168 + more
            outline = [(-half, -0.5), (-half, back * 0.45), (-half * 0.62, back), (half * 0.62, back), (half, back * 0.45), (half, -0.5)]
            if low > 0 or not state["far"]: cut(made, column_of(outline, low, 0.5))
        if not state["far"]: modifier(made, "DECIMATE", ratio=0.30)
    if state["far"]: return
    # What fell and was left lying at the foot
    from bridges import rocks
    rocks([(0.205 * math.sin(a), 0.150 * math.cos(a), 0.004, 0.016 + 0.014 * chance.random()) for a in (-1.5, -1.25, -0.8, -0.25, 0.3, 0.75, 1.2, 1.45) if a < last * 1.95], 5)


def column_of(outline, low, high):
    """A cutter that stands on [outline]"""
    import bmesh
    mesh = bpy.data.meshes.new("pit")
    form = bmesh.new()
    base = form.faces.new([form.verts.new((x, y, low)) for x, y in outline])
    top = bmesh.ops.extrude_face_region(form, geom=[base])
    bmesh.ops.translate(form, vec=(0, 0, high - low), verts=[v for v in top["geom"] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(form, faces=form.faces)
    form.to_mesh(mesh)
    form.free()
    thing = bpy.data.objects.new("pit", mesh)
    bpy.context.collection.objects.link(thing)
    mesh.materials.append(ROCK())
    return thing


# --- what holds a way on a slope: 0.1 long, along x. The open side is towards -y; z = 0 is as high as the way ---

def dry_stone(high, low, lean, seed):
    """Flat stones laid without mortar, each course drawn back a little from the one below"""
    from breakwaters import block
    chance = random.Random(seed)
    rows = 2 if state["far"] else 5
    for row in range(rows):
        t = (row + 0.5) / rows
        count = 2 if state["far"] else 3 + row % 2
        x = -0.05
        for n in range(count):
            long = 0.1 / count * (1 + (0.35 * (chance.random() - 0.5) if n < count - 1 else 0))
            if n == count - 1: long = 0.05 - x
            k = 0.82 + 0.34 * chance.random()
            block((long - 0.0012, 0.016, (high - low) / rows - 0.0010), (x + long / 2, 0.004 + lean * (t - 1) + 0.0016 * (chance.random() - 0.5), low + (high - low) * t),
                  paint("rock", (0.80 * k, 0.77 * k, 0.70 * k), 0.9), (0, 1), 0.0016, (0, 0.05 * (chance.random() - 0.5), 0))
            x += long


@piece("retaining@1")
def dry_stone_retaining():
    dry_stone(-0.002, -0.120, 0.022, 61)
    box("fill", (0.1, 0.014, 0.110), (0, 0.016, -0.066), paint("dirt", (0.66, 0.58, 0.44)))
    for n in range(2 if state["far"] else 4):
        w = 0.1 / (2 if state["far"] else 4)
        box("coping", (w - 0.0010, 0.0190, 0.0075), ((n + 0.5) * w - 0.05, 0.0060, 0.0012), COPING(), 0 if state["far"] else 0.0018)


@piece("retaining@5")
def concrete_retaining():
    """Panels between posts of steel, with a guard rail"""
    solid("wall", [(0.016, -0.120), (0.016, -0.002), (0.0, -0.002), (-0.012, -0.120)], 0.05, CONCRETE(0.90), axis="X")
    box("fill", (0.1, 0.010, 0.110), (0, 0.020, -0.066), paint("dirt", (0.66, 0.58, 0.44)))
    box("coping", (0.1, 0.0190, 0.0070), (0, 0.0060, 0.0014), CONCRETE(1.06), 0 if state["far"] else 0.0014)
    for x in (-0.025, 0.025):
        if not state["far"]: box("joint", (0.0014, 0.0030, 0.112), (x, -0.0070, -0.061), CONCRETE(0.45), 0, (0.10, 0, 0))
        box("post", (0.0036, 0.0036, 0.0190), (x, 0.0090, 0.0130), paint("metal", (0.66, 0.68, 0.70), 0.5, 1))
    box("guard rail", (0.1, 0.0022, 0.0070), (0, 0.0066, 0.0180), paint("metal", (0.80, 0.82, 0.84), 0.45, 1))


@piece("revetment@1")
def dry_stone_revetment():
    """At the foot of a cut: the slope is behind it, and a drain before it"""
    dry_stone(0.066, -0.020, -0.016, 62)
    box("fill", (0.1, 0.020, 0.078), (0, 0.022, 0.017), paint("dirt", (0.62, 0.54, 0.40)))
    for n in range(2 if state["far"] else 4):
        w = 0.1 / (2 if state["far"] else 4)
        box("coping", (w - 0.0010, 0.0190, 0.0070), ((n + 0.5) * w - 0.05, 0.0080, 0.0690), COPING(), 0 if state["far"] else 0.0018)


@piece("revetment@5")
def concrete_revetment():
    solid("wall", [(0.030, -0.020), (0.030, 0.066), (0.012, 0.066), (-0.002, -0.020)], 0.05, CONCRETE(0.88), axis="X")
    box("fill", (0.1, 0.010, 0.078), (0, 0.034, 0.017), paint("dirt", (0.62, 0.54, 0.40)))
    box("coping", (0.1, 0.0240, 0.0060), (0, 0.0200, 0.0680), CONCRETE(1.05), 0 if state["far"] else 0.0014)
    if not state["far"]:
        for x in (-0.025, 0.025): box("rib", (0.0060, 0.0080, 0.084), (x, 0.0020, 0.022), CONCRETE(0.96), 0.0010, (-0.16, 0, 0))
