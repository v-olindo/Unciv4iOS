"""Track and roads for close views, modelled in Blender: short straight pieces, which the game bends along its curves (TrackModel.kt).

Measures are those of the map: the rails' middles lie at y = +-GAUGE/2, and z = 0 is the height of the way. A metre would be some 0.042 by the gauge; rails and sleepers are
larger than life against that, as on the flat track they lie over. Blender's z is up, the track runs along x from 0 on.

What repeats along the track has no faces at its ends, and its ends are alike. Names with @6 are those of concrete and clips, as with all models.
"""
import math
import random


import bpy
import bmesh

from pieces import box, cut, modifier, paint, piece, rod, disc, _keep

GAUGE = 0.060
# Heights above the way: the bed between the sleepers, their tops, the top of the rails. Also in TrackModel.kt and Ways.kt
BED, SLEEPER, TOP = 0.0100, 0.0140, 0.0225
PITCH = 0.025

# One set of materials for all: what each is called in tools/materials3d, and the strip of the old texture that stands for it
ROLES = {
    "rail_ballast": ("spoil", (0.93, 0.945, 0.98), 0.95, 0), "rail_sleeper": ("planks", (0.66, 0.53, 0.43), 0.9, 0), "rail_sleeper@6": ("concrete", (0.86, 0.85, 0.82), 0.9, 0),
    "rail_steel": ("metal", (0.66, 0.68, 0.72), 0.3, 1), "rail_rust": ("metal", (0.60, 0.42, 0.33), 0.8, 0), "rail_iron": ("metal", (0.40, 0.33, 0.30), 0.75, 0),
    "road_paved": ("rock", (0.90, 0.85, 0.77), 0.9, 0), "road_kerb": ("rock", (0.80, 0.76, 0.70), 0.9, 0), "road_plain": ("dirt", (0.86, 0.80, 0.72), 1.0, 0), "road_pebble": ("rock", (0.92, 0.88, 0.80), 0.95, 0),
}
# Those with a material that serves all cultures. The stone of roads is another one in each: that stays the strip.
SHARED = ("rail_ballast", "rail_sleeper", "rail_sleeper@6", "rail_steel", "road_plain")
# A road of earth has the same picture as the flat one, lying the same way: it is 0.23 wide there
EARTH = (48 / 512 / 0.23, 1 / 0.23)


def role(name, shade=1.0):
    strip, color, roughness, metallic = ROLES[name]
    return paint(strip, tuple(c * shade for c in color), roughness, metallic, role=name.partition("@")[0] if name in SHARED else None)


def earth(y=0.0, shade=1.0):
    """y: where on the road the piece's own middle lies"""
    return paint("road", (shade, shade * 0.985, shade * 0.96), 1.0, 0, (*EARTH, 0.5 + y / 0.23))


def made(name, mesh, material):
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(thing)
    mesh.materials.append(material)
    return thing


# --- rails ---

# Right half of the section from the foot upwards, as wide and high as it is drawn: foot, web, head with its worn crown
HALF = [(0.0052, 0.0), (0.0052, 0.0009), (0.0012, 0.0024), (0.0012, 0.0052), (0.0032, 0.0062), (0.0032, 0.0078), (0.0022, 0.0085)]


def section(name, points, closed=False):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "2D"
    line = curve.splines.new("POLY")
    line.points.add(len(points) - 1)
    for p, (x, y) in zip(line.points, points): p.co = (x, y, 0, 1)
    line.use_cyclic_u = closed
    thing = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(thing)
    thing["is_helper"] = True
    thing.hide_render = True
    return thing


def swept(name, points, profile, material, taper=None, caps=False):
    """A profile drawn along a line, as Blender does it with a curve and its bevel"""
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions, curve.bevel_mode, curve.bevel_object, curve.use_fill_caps, curve.twist_mode = "3D", "OBJECT", profile, caps, "Z_UP"
    if taper: curve.taper_object, curve.taper_radius_mode = taper, "MULTIPLY"
    line = curve.splines.new("POLY")
    line.points.add(len(points) - 1)
    for p, at in zip(line.points, points): p.co = (*at, 1)
    thing = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(thing)
    curve.materials.append(material)
    return thing


def as_mesh(thing):
    """So that single faces can have another material"""
    graph = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(thing.evaluated_get(graph), depsgraph=graph)
    name, matrix = thing.name, thing.matrix_world.copy()
    bpy.data.objects.remove(thing)
    new = bpy.data.objects.new(name, mesh)
    new.matrix_world = matrix
    bpy.context.collection.objects.link(new)
    return new


def polished(thing, above):
    """The crown of a rail is bright, all else is rust"""
    thing = as_mesh(thing)
    mesh = thing.data
    mesh.materials.append(role("rail_steel"))
    for face in mesh.polygons:
        if face.normal.z > 0.5 and face.center.z > above: face.material_index = 1
    return thing


def rail_profile(width=1.0, lift=SLEEPER):
    right = [(x * width, y) for x, y in HALF]
    return section("rail's section", [(-x, lift + y) for x, y in right] + [(x, lift + y) for x, y in reversed(right)])


@piece("track/rail")
def rail():
    """Foot, web and head, 0.05 long"""
    polished(swept("rail", [(0, 0, 0), (0.05, 0, 0)], rail_profile(), role("rail_rust")), SLEEPER + 0.0075)


@piece("track/blade")
def blade():
    """The movable rail of a switch: planed down to a point at x = 0, and lower there, so that wheels climb onto it little by little. 0.15 long."""
    thing = swept("blade", [(0.15 * i / 10, 0, 0) for i in range(11)], rail_profile(0.92), role("rail_rust"))
    thing = polished(thing, SLEEPER + 0.0072)
    for v in thing.data.vertices:
        t = min(1, v.co.x / 0.11)
        v.co.y *= 0.22 + 0.78 * t
        v.co.z -= 0.0020 * (1 - t) * (v.co.z - SLEEPER) / 0.0085
    # Slide plates under it, and the heel where it turns
    for x in (0.012, 0.037, 0.062, 0.087): box("slide plate", (0.0085, 0.017, 0.0012), (x, 0, SLEEPER + 0.0006), role("rail_iron"))
    for s in (-1, 1): box("heel", (0.022, 0.0016, 0.0042), (0.135, s * 0.0024, SLEEPER + 0.0040), role("rail_iron"), 0.0003)


@piece("track/guard")
def guard():
    """A check rail: a bar that stands higher than the rail, bolted to it with blocks. 0.05 long, the running rail lies at y = 0.0130."""
    right = [(-0.0034, 0.0002), (-0.0034, 0.0016), (-0.0016, 0.0024), (-0.0016, 0.0090), (0.0016, 0.0090), (0.0016, 0.0002)]
    thing = as_mesh(swept("guard", [(0, 0, 0), (0.05, 0, 0)], section("guard's section", [(x, SLEEPER + y) for x, y in right]), role("rail_rust")))
    block = box("block", (0.0080, 0.0095, 0.0036), (0.025, 0.0058, SLEEPER + 0.0036), role("rail_iron"), 0.0004)
    rod("bolt", (0.025, -0.0030, SLEEPER + 0.0042), (0.025, -0.0012, SLEEPER + 0.0042), 0.0012, role("rail_iron"), 6)
    return thing, block


@piece("track/joint")
def joint():
    """Two fishplates with four bolts, around x = 0, and the gap between the rails"""
    for s in (-1, 1):
        box("fishplate", (0.0240, 0.0014, 0.0042), (0, s * 0.0020, SLEEPER + 0.0040), role("rail_iron"), 0.0003)
        for x in (-0.0085, -0.0032, 0.0032, 0.0085): rod("bolt", (x, s * 0.0024, SLEEPER + 0.0040), (x, s * 0.0038, SLEEPER + 0.0040), 0.0010, role("rail_iron"), 5)
    box("gap", (0.0009, 0.0062, 0.0006), (0, 0, TOP + 0.0001), paint("metal", (0.10, 0.09, 0.09)))


@piece("track/frog")
def frog():
    """Where two rails meet in a point: a casting with a base plate, blocks that fill the grooves, and bolts. Looks along x, the nose at x = 0."""
    iron, steel = role("rail_iron"), role("rail_steel")
    box("plate", (0.064, 0.030, 0.0012), (0.006, 0, SLEEPER + 0.0006), iron, 0.0003)
    # The nose itself
    mesh = bpy.data.meshes.new("nose")
    form = bmesh.new()
    low = [form.verts.new((x, y, SLEEPER)) for x, y in ((0, -0.0010), (0.040, -0.0062), (0.040, 0.0062), (0, 0.0010))]
    bottom = form.faces.new(low)
    top = bmesh.ops.extrude_face_region(form, geom=[bottom])["geom"]
    tops = [v for v in top if isinstance(v, bmesh.types.BMVert)]
    bmesh.ops.translate(form, verts=tops, vec=(0, 0, 0.0083))
    for v in tops: v.co.y *= 0.85
    for v in tops:
        if v.co.x < 0.001: v.co.z -= 0.0014
    bmesh.ops.recalc_face_normals(form, faces=form.faces[:])
    form.to_mesh(mesh); form.free()
    nose = made("nose", mesh, iron)
    mesh.materials.append(steel)
    for face in mesh.polygons:
        if face.normal.z > 0.7: face.material_index = 1
    for x in (-0.018, 0.004, 0.026):
        for s in (-1, 1): rod("bolt", (x, s * 0.0125, SLEEPER), (x, s * 0.0125, SLEEPER + 0.0026), 0.0014, iron, 6)
    return nose


# --- sleepers ---

def timber(name, seed):
    """Sawn oak, 0.116 long: an edge that is not quite straight, ends cut by hand, a split in one of them, the grain in furrows"""
    chance = random.Random(seed)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, SLEEPER - 0.0042))
    thing = _keep(name, role("rail_sleeper"))
    thing.scale = (0.0118, 0.116, 0.0084)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    form = bmesh.new()
    form.from_mesh(thing.data)
    along = [e for e in form.edges if abs(e.verts[0].co.y - e.verts[1].co.y) > 0.05]
    bmesh.ops.subdivide_edges(form, edges=along, cuts=3, use_grid_fill=True)
    for v in form.verts:
        v.co.x += chance.uniform(-0.0006, 0.0006)
        v.co.y += chance.uniform(-0.0022, 0.0022) if abs(v.co.y) > 0.05 else 0
        if v.co.z > 0: v.co.z += chance.uniform(-0.0005, 0.0002)
    # Underneath and on the lower half nothing is ever seen
    bmesh.ops.delete(form, geom=[f for f in form.faces if f.normal.z < -0.5], context="FACES")
    form.to_mesh(thing.data); form.free()
    modifier(thing, "BEVEL", width=0.0011, segments=1, limit_method="ANGLE", angle_limit=math.radians(50))
    end = chance.choice((-1, 1))
    split = box("split", (0.0011, 0.024, 0.004), (chance.uniform(-0.002, 0.002), end * 0.056, SLEEPER), role("rail_sleeper"), 0, (0, 0, chance.uniform(-0.08, 0.08)))
    cut(thing, split)
    return thing


for n in range(3): piece(f"track/sleeper{n}")(lambda n=n: timber("sleeper", 40 + n))


@piece("track/chair")
def chair():
    """A cast chair in which the rail stands: plate, two jaws, an oak key on one side, and the heads of two spikes. The rail runs along x."""
    iron = role("rail_iron")
    box("plate", (0.0092, 0.0215, 0.0014), (0, 0, SLEEPER + 0.0006), iron)
    for s in (-1, 1):
        box("jaw", (0.0052, 0.0026, 0.0052), (0, s * 0.0056, SLEEPER + 0.0032), iron)
        disc("spike", (s * 0.0022, s * 0.0091, SLEEPER + 0.0016), 0.0013, 0.0016, iron, "Z", 5)
    box("key", (0.0090, 0.0018, 0.0030), (0, 0.0036, SLEEPER + 0.0044), paint("planks", (0.88, 0.70, 0.50)))


@piece("track/sleeper0@6")
def concrete():
    """Cast concrete: wider and higher under the rails than between them, with sloping ends"""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, SLEEPER - 0.0042))
    thing = _keep("sleeper", role("rail_sleeper@6"))
    thing.scale = (0.0122, 0.108, 0.0084)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    form = bmesh.new()
    form.from_mesh(thing.data)
    bmesh.ops.subdivide_edges(form, edges=[e for e in form.edges if abs(e.verts[0].co.y - e.verts[1].co.y) > 0.05], cuts=5, use_grid_fill=True)
    for v in form.verts:
        y = abs(v.co.y)
        if v.co.z > 0:
            v.co.x *= 0.80 if y > 0.012 else 0.66
            if y < 0.012: v.co.z -= 0.0022
            if y > 0.05: v.co.y *= 0.95; v.co.z -= 0.0016
    bmesh.ops.delete(form, geom=[f for f in form.faces if f.normal.z < -0.5], context="FACES")
    form.to_mesh(thing.data); form.free()
    modifier(thing, "BEVEL", width=0.0007, segments=1, limit_method="ANGLE", angle_limit=math.radians(40))


@piece("track/chair@6")
def clip():
    """A rubber pad and two sprung clips"""
    box("pad", (0.0088, 0.0125, 0.0008), (0, 0, SLEEPER + 0.0003), paint("metal", (0.16, 0.16, 0.17)))
    for s in (-1, 1):
        rod("clip", (-0.0034, s * 0.0074, SLEEPER + 0.0014), (0.0034, s * 0.0074, SLEEPER + 0.0014), 0.0011, role("rail_iron"), 5)
        rod("clip", (0.0, s * 0.0074, SLEEPER + 0.0016), (0.0, s * 0.0038, SLEEPER + 0.0022), 0.0011, role("rail_iron"), 5)


# --- the bed ---

def stones(name, places, material, seed):
    """Broken stone: each the hull of a few points, and without the side it lies on"""
    chance = random.Random(seed)
    whole = bmesh.new()
    for x, y, z, size in places:
        corners = [whole.verts.new((x + math.cos(a) * size * chance.uniform(0.38, 0.62), y + math.sin(a) * size * chance.uniform(0.38, 0.62), z + size * low))
                   for low, turn in ((-0.25, 0.0), (chance.uniform(0.16, 0.34), 0.6)) for a in [turn + chance.uniform(-0.35, 0.35) + k * math.pi / 2 for k in range(4)]]
        hull = bmesh.ops.convex_hull(whole, input=corners)
        bmesh.ops.delete(whole, geom=[v for v in set(hull["geom_interior"] + hull["geom_unused"]) if isinstance(v, bmesh.types.BMVert)], context="VERTS")
    bmesh.ops.recalc_face_normals(whole, faces=whole.faces[:])
    bmesh.ops.delete(whole, geom=[f for f in whole.faces if f.normal.z < -0.45], context="FACES")
    mesh = bpy.data.meshes.new(name)
    whole.to_mesh(mesh); whole.free()
    return made(name, mesh, material)


def rubble(name, places, kind, seed):
    """Stones of three shades, as they come out of the quarry"""
    for n, shade in enumerate((0.78, 0.98, 1.16)): stones(f"{name} {n}", places[n::3], role(kind, shade), seed + n)


LENGTH = 4 * PITCH


def sheet(name, across, steps, height, material, roughness, seed):
    """A surface 0.1 long with this height across it, uneven by a texture, but not at its ends, where the next piece goes on"""
    form = bmesh.new()
    rows = [[form.verts.new((LENGTH * i / steps, y, height(y))) for y in across] for i in range(steps + 1)]
    for a, b in zip(rows, rows[1:]):
        for k in range(len(across) - 1): form.faces.new((a[k], b[k], b[k + 1], a[k + 1]))
    mesh = bpy.data.meshes.new(name)
    form.to_mesh(mesh); form.free()
    thing = made(name, mesh, material)
    inner = thing.vertex_groups.new(name="inner")
    inner.add([v.index for v in mesh.vertices if 0.001 < v.co.x < LENGTH - 0.001], 1.0, "REPLACE")
    texture = bpy.data.textures.new(f"{name} {seed}", "CLOUDS")
    texture.noise_scale = 0.016
    modifier(thing, "DISPLACE", texture=texture, strength=roughness, mid_level=0.5, texture_coords="GLOBAL", vertex_group="inner", direction="Z")
    return thing


def slope(y):
    """Of a bed: level, then a shoulder down into the ground"""
    y = abs(y)
    return BED if y <= 0.064 else BED - (y - 0.064) * 0.95


def bed(seed):
    chance = random.Random(seed)
    sheet("bed", [-0.094, -0.078, -0.065, -0.040, 0, 0.040, 0.065, 0.078, 0.094], 5, slope, role("rail_ballast", 0.80), 0.0032, seed)
    places = []
    for s in (-1, 1):
        # On the shoulder, and a few that have rolled into the grass
        for i in range(19): places.append((lambda y: (chance.uniform(0.005, LENGTH - 0.005), s * y, slope(y) + 0.0006, chance.uniform(0.0085, 0.0135)))(0.0610 + 0.030 * (i + 0.5) / 19 + chance.uniform(-0.003, 0.003)))
        for i in range(2): places.append((chance.uniform(0.005, LENGTH - 0.005), s * chance.uniform(0.094, 0.106), 0.0040, chance.uniform(0.0060, 0.0090)))
    # Between the sleepers, whose middles are at 0.4375 of each pitch
    for k in range(4):
        for i in range(5): places.append((PITCH * (k + 0.94) + chance.uniform(-0.003, 0.003), (i - 2) * 0.0225 + chance.uniform(-0.007, 0.007), BED, chance.uniform(0.0070, 0.0100)))
    chance.shuffle(places)
    rubble("ballast", [p for p in places if p[0] < LENGTH - 0.004], "rail_ballast", seed)


for n in range(2): piece(f"track/bed{n}")(lambda n=n: bed(70 + n))


@piece("track/stones")
def loose():
    """A handful, for where several tracks share a bed"""
    chance = random.Random(5)
    rubble("ballast", [(chance.uniform(-0.016, 0.016), chance.uniform(-0.016, 0.016), 0.0004, chance.uniform(0.0080, 0.0125)) for i in range(7)], "rail_ballast", 5)


@piece("track/rods")
def point_rods():
    """What moves the blades from a cabin far off: two rods side by side on rollers. 0.1 long."""
    for y in (0, 0.0042): swept("rod", [(0, y, 0), (LENGTH, y, 0)], section(f"rod {y}", [(-0.0008, 0.0050), (-0.0008, 0.0066), (0.0008, 0.0066), (0.0008, 0.0050)]), role("rail_rust"))
    box("stool", (0.0056, 0.0120, 0.0066), (0.05, 0.0021, 0.0016), role("rail_iron"), 0.0006)
    for y in (0, 0.0042): disc("roller", (0.05, y, 0.0048), 0.0021, 0.0024, role("rail_iron"), "Y", 8)


# --- roads ---

@piece("road/kerb")
def kerb():
    """Four kerbstones, set by hand: none quite in line, each with worn upper edges. The road lies at y < 0. 0.1 long."""
    chance = random.Random(11)
    for i in range(4):
        size = (PITCH - 0.0012, 0.0180 + chance.uniform(-0.0016, 0.0016), 0.014)
        box("kerbstone", size, (PITCH * (i + 0.5), 0.0100 + chance.uniform(-0.0009, 0.0009), 0.0028 + chance.uniform(-0.0006, 0.0006)), role("road_kerb"), 0.0014, (0, 0, chance.uniform(-0.03, 0.03)))
    stones("pebbles", [(chance.uniform(0.004, 0.096), chance.uniform(0.021, 0.029), 0.0024, chance.uniform(0.0035, 0.0060)) for i in range(5)], role("road_pebble"), 11)


def slab(seed):
    """One stone of a paved road, 1 x 1 to be stretched: its corners worn round and its face hollow where feet and wheels have gone"""
    chance = random.Random(seed)
    form = bmesh.new()
    low = [form.verts.new((sx * (0.5 - chance.uniform(0, 0.05)), sy * (0.5 - chance.uniform(0, 0.05)), 0.0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    face = form.faces.new(low)
    walls = bmesh.ops.extrude_face_region(form, geom=[face])["geom"]
    tops = [v for v in walls if isinstance(v, bmesh.types.BMVert)]
    for v in tops: v.co.z = 0.72; v.co.x *= 0.96; v.co.y *= 0.96
    upper = [f for f in form.faces if all(v in tops for v in f.verts)]
    bmesh.ops.inset_region(form, faces=upper, thickness=0.085, depth=0)
    for v in upper[0].verts: v.co.z = 1.0 + chance.uniform(-0.14, 0.04)
    bmesh.ops.delete(form, geom=[f for f in form.faces if f.calc_center_median().z < 0.01], context="FACES")
    bmesh.ops.recalc_face_normals(form, faces=form.faces[:])
    mesh = bpy.data.meshes.new("slab")
    form.to_mesh(mesh); form.free()
    thing = made("slab", mesh, role("road_paved"))
    # As large as the largest it is used for, or its texture would be drawn out
    thing.scale = (0.030, 0.030, 0.006)


for n in range(3): piece(f"road/slab{n}")(lambda n=n: slab(20 + n))


@piece("road/verge")
def verge():
    """What wheels have pushed aside along a road of earth: a low bank with pebbles on it. The road lies at y < 0, its middle 0.078 away. 0.1 long."""
    chance = random.Random(31)
    def height(y): return 0.0030 + 0.0042 * math.exp(-((y - 0.003) / 0.010) ** 2) - max(0.0, y - 0.012) * 0.8 - max(0.0, -0.010 - y) * 0.6
    sheet("bank", [-0.020, -0.010, -0.002, 0.005, 0.013, 0.026], 6, height, earth(0.078 - 0.016, 0.94), 0.0060, 31)
    stones("pebbles", [(lambda y: (chance.uniform(0.005, 0.095), y, height(y) + 0.0005, chance.uniform(0.0050, 0.0105)))(chance.uniform(-0.010, 0.021)) for i in range(12)], role("road_pebble"), 31)


@piece("road/earth")
def beaten_earth():
    """A road of earth without its banks: a crown between two ruts, in which the ground is darker. 0.1 long, 0.14 wide."""
    def height(y):
        y = abs(y)
        return 0.0050 - 0.0042 * math.exp(-((y - 0.043) / 0.0085) ** 2) + 0.0012 * math.exp(-((y - 0.0565) / 0.005) ** 2) - max(0.0, y - 0.060) * 0.30
    across = [0.0, 0.016, 0.029, 0.0365, 0.043, 0.0495, 0.0565, 0.064, 0.074]
    thing = sheet("road", [-y for y in reversed(across[1:])] + across, 7, height, earth(), 0.0036, 37)
    thing.data.materials.append(earth(0, 0.80))
    for face in thing.data.polygons:
        if 0.036 < abs(face.center.y) < 0.050: face.material_index = 1


@piece("road/edge@5")
def edge():
    """The side of an asphalt road: the broken edge of the layer, and gravel beside it. The road lies at y < 0. 0.1 long."""
    chance = random.Random(41)
    def height(y): return 0.0048 if y < 0.001 else 0.0030 - max(0.0, y - 0.006) * 0.35
    sheet("edge", [-0.010, 0.0, 0.0012, 0.008, 0.020], 5, height, paint("dirt", (0.82, 0.79, 0.76)), 0.0016, 41)
    stones("gravel", [(chance.uniform(0.004, 0.096), chance.uniform(0.003, 0.018), 0.0030, chance.uniform(0.0028, 0.0050)) for i in range(14)], role("road_pebble"), 41)


@piece("road/post")
def milestone():
    """A milestone with a rounded head"""
    thing = box("stone", (0.0125, 0.0080, 0.024), (0, 0, 0.0100), role("road_kerb"), 0.0022)
    box("foot", (0.0160, 0.0115, 0.0060), (0, 0, 0.0010), role("road_kerb"), 0.0012)
    return thing


@piece("road/post@5")
def delineator():
    """White posts with a black band and a reflector, one on each side of the road"""
    rod("post", (0, 0, 0), (0, 0, 0.0225), 0.0017, paint("plaster", (1.0, 1.0, 0.98)), 6)
    rod("band", (0, 0, 0.0160), (0, 0, 0.0192), 0.0019, paint("metal", (0.12, 0.12, 0.13)), 6)
    box("reflector", (0.0012, 0.0024, 0.0020), (0.0016, 0, 0.0176), paint("plaster", (1.0, 0.55, 0.12)))
