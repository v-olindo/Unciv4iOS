"""Bridges in pieces, modelled in Blender; `Bridges.kt` puts them together over whatever width of water there is.

The way runs along x, Blender's z is up, and z = 0 is the top of the deck. Everything below the deck is modelled for a deck WATER above the water; the game
stretches that part to the real height, so that arches spring from the water line and plinths stand in it. Nothing above the deck is stretched upwards.
Lengths are nominal: spans are stretched a little so that a whole number of them fits. A metre is some 0.012 here, and what would be thinner than a pixel is thicker.
"""
import math
import random

import bpy
import bmesh       # bpy first: it brings this one

from pieces import box, cut, disc, modifier, paint, rod, _keep

WATER = 0.14          # from the deck down to the water
DEEP = WATER + 0.05   # foundations go on below it
HALF = 0.092          # of a bridge for a road, parapets included
PIECES = {}
# Seen from afar: leave out what would be less than a pixel
state = {"far": False}


def piece(name):
    def keep(make):
        PIECES[name] = make
        return make
    return keep


def STONE(k=1.0): return paint("ashlar", (0.90 * k, 0.86 * k, 0.78 * k), 0.85)
def WET(k=1.0): return paint("rubble", (0.66 * k, 0.64 * k, 0.56 * k), 0.6)
def COPING(): return paint("plaster", (0.84, 0.80, 0.71), 0.8)
def MARBLE(k=1.0): return paint("plaster", (0.95 * k, 0.94 * k, 0.90 * k), 0.5)
def LOG(k=1.0): return paint("planks", (0.56 * k, 0.43 * k, 0.32 * k), 0.9)
def BOARD(k=1.0): return paint("planks^", (0.86 * k, 0.69 * k, 0.51 * k), 0.85)
def IRON(k=1.0): return paint("metal", (0.36 * k, 0.40 * k, 0.42 * k), 0.5, 1)
def GREEN(k=1.0): return paint("metal", (0.34 * k, 0.48 * k, 0.47 * k), 0.5, 1)
def STEEL(k=1.0): return paint("metal", (0.74 * k, 0.76 * k, 0.78 * k), 0.4, 1)
def CONCRETE(k=1.0): return paint("concrete", (0.86 * k, 0.85 * k, 0.81 * k), 0.8)
def ROCK(k=1.0): return paint("rock", (0.72 * k, 0.70 * k, 0.65 * k), 0.9)


# --- modelling ---

def solid(name, outline, half, material, bevel=0.0, axis="Y", at=0.0):
    """A profile in the x-z plane (or y-z with axis X), extruded to both sides"""
    mesh = bpy.data.meshes.new(name)
    b = bmesh.new()
    turn = (lambda u, w, v: (u, w, v)) if axis == "Y" else (lambda u, w, v: (w, u, v))
    face = b.faces.new([b.verts.new(turn(u, at - half, v)) for u, v in outline])
    made = bmesh.ops.extrude_face_region(b, geom=[face])
    shift = (0, 2 * half, 0) if axis == "Y" else (2 * half, 0, 0)
    bmesh.ops.translate(b, verts=[v for v in made["geom"] if isinstance(v, bmesh.types.BMVert)], vec=shift)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(mesh)
    b.free()
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(thing)
    mesh.materials.append(material)
    if bevel: modifier(thing, "BEVEL", width=bevel, segments=1, limit_method="ANGLE")
    return thing


def column(name, outline, low, high, material, bevel=0.0, top=None):
    """A plan in x and y, drawn up; [top] shrinks it by that there"""
    mesh = bpy.data.meshes.new(name)
    b = bmesh.new()
    rings = [[b.verts.new((x * k, y * k, z)) for x, y in outline] for z, k in ((low, 1.0), (high, 1.0 if top is None else top))]
    b.faces.new(rings[0]); b.faces.new(rings[1])
    for i in range(len(outline)):
        k = (i + 1) % len(outline)
        b.faces.new((rings[0][i], rings[0][k], rings[1][k], rings[1][i]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(mesh)
    b.free()
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(thing)
    mesh.materials.append(material)
    if bevel: modifier(thing, "BEVEL", width=bevel, segments=1, limit_method="ANGLE")
    return thing


def rocks(places, seed, k=1.0):
    """Broken stone tipped against the foot of something: subdivided, shaken, each of its own size"""
    chance = random.Random(seed)
    for n, (x, y, z, size) in enumerate(places):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.5, location=(x, y, z), rotation=(chance.random() * 3, chance.random() * 3, chance.random() * 3))
        made = _keep("rock", ROCK(k * (0.86 + 0.28 * chance.random())))
        made.scale = (size * (0.8 + 0.5 * chance.random()), size * (0.7 + 0.5 * chance.random()), size * (0.55 + 0.3 * chance.random()))
        texture = bpy.data.textures.new("rough", "CLOUDS")
        texture.noise_scale = 0.35
        modifier(made, "DISPLACE", texture=texture, strength=0.35, mid_level=0.5, texture_coords="LOCAL")


def both(make):
    for s in (-1, 1): make(s)


REACH = 0.36          # half the length of a bridge, Ways.BRIDGE
HUMP = 0.016          # Ways.HUMP


def strip_along(name, material, heights, rows, along=None):
    """A band along the way: [heights] are (x, z), [rows] are (y, z, v) across it"""
    mesh = bpy.data.meshes.new(name)
    b = bmesh.new()
    layer = b.loops.layers.uv.new("way")
    points = [[b.verts.new((x, y, z + more)) for y, more, _ in rows] for x, z in heights]
    gone, last = 0.0, None
    for n in range(len(heights) - 1):
        for c in range(len(rows) - 1):
            corners = ((n, c), (n + 1, c), (n + 1, c + 1), (n, c + 1))
            face = b.faces.new([points[a][d] for a, d in corners])
            for loop, (a, d) in zip(face.loops, corners): loop[layer].uv = (heights[a][0] * (along or 1) + 1, rows[d][2])
    b.to_mesh(mesh)
    b.free()
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(thing)
    mesh.materials.append(material)


def deck(strip, half, color=(1, 1, 1), hump=HUMP, reach=REACH, at=0.0012, low=0.16, high=0.84):
    """The surface of the way itself, as it is on both banks: the same part of the same strip, in one piece over the whole bridge. Its ends dip under the road that comes in, so there is no step."""
    parts = 4 if state["far"] else 10
    heights = [(reach * (2 * n / parts - 1), at + hump * (1 - (2 * n / parts - 1) ** 2)) for n in range(parts + 1)]
    heights = [(-reach - 0.055, at - 0.016)] + heights + [(reach + 0.055, at - 0.016)]
    along = 48 / 512 / (0.15 if strip == "rails" else 0.23)
    # From afar the lines of a road are not drawn: they would only flicker
    if state["far"] and strip == "asphalt": low, high = 0.28, 0.42
    strip_along("surface", paint(strip, color), heights, [(-half, 0, low), (half, 0, high)], along)
    return heights


# --- stone ---

SPAN = 0.16


def arch(material, rise, ring, flat=1.0, half=HALF, string=True):
    """Spandrels and vault in one: a block with the opening cut out by a boolean, a ring of cut stones around it that stands out a little"""
    spring, crown = -WATER + 0.012, -0.024 / flat
    wide = SPAN / 2 - 0.018
    body = box("spandrels", (SPAN, half * 2, DEEP - 0.002), (0, 0, -DEEP / 2 - 0.001), material)
    sides = 12 if state["far"] else 28
    bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=1, depth=1, location=(0, 0, spring), rotation=(math.pi / 2, 0, 0))
    tool = _keep("opening", material)
    tool.scale = (wide, half * 2.4, crown - spring)
    # Scaled before it was turned: its axes are x, the height and the way through
    tool.scale = (wide, crown - spring, half * 2.4)
    cut(body, tool)
    foot = box("below the spring", (wide * 2, half * 2.4, DEEP), (0, 0, spring - DEEP / 2 + 0.0003), material)
    cut(body, foot)
    if not state["far"]:
        count = 11
        for n in range(count):
            a, b = (math.pi * (n + 0.05) / count, math.pi * (n + 0.95) / count)
            def at(angle, more): return ((wide + more) * math.cos(angle), spring + (crown - spring + more) * math.sin(angle))
            stone = 0.013 if n != count // 2 else 0.018
            both(lambda s: solid("voussoir", [at(a, -0.0005), at(b, -0.0005), at(b, stone), at(a, stone)], 0.0028, ring, at=s * (half + 0.0008)))
    if string: both(lambda s: box("string course", (SPAN, 0.006, 0.0055), (0, s * (half + 0.0015), -0.0035), COPING(), 0.0 if state["far"] else 0.0012))


@piece("bridge-span@1")
def stone_span(): arch(STONE(), 0.1, COPING())


@piece("bridge-pier@1")
def stone_pier():
    """Cutwaters on both sides, pointed against the stream, with caps that throw off the rain, on a plinth in the water"""
    w, y = 0.0175, HALF + 0.001
    column("cutwater", [(-w, -y), (0, -y - 0.034), (w, -y), (w, y), (0, y + 0.034), (-w, y)], -DEEP, -0.060, STONE(0.94))
    for s in (-1, 1):
        mesh = bpy.data.meshes.new("cap")
        mesh.from_pydata([(-w * 1.15, s * y, -0.060), (w * 1.15, s * y, -0.060), (0, s * (y + 0.038), -0.060), (0, s * y, -0.030)], [], [(0, 1, 2), (1, 3, 2), (0, 2, 3)] if s > 0 else [(0, 2, 1), (1, 2, 3), (0, 3, 2)])
        cap = bpy.data.objects.new("cap", mesh)
        bpy.context.collection.objects.link(cap)
        mesh.materials.append(COPING())
    v = w + 0.007
    column("plinth", [(-v, -y), (0, -y - 0.046), (v, -y), (v, y), (0, y + 0.046), (-v, y)], -DEEP, -WATER + 0.010, WET(), 0 if state["far"] else 0.002)


@piece("bridge-parapet@1")
def stone_parapet():
    def wall(s):
        box("parapet", (SPAN, 0.0120, 0.0240), (0, s * (HALF - 0.006), 0.0110), STONE(1.02))
        box("coping", (SPAN, 0.0165, 0.0050), (0, s * (HALF - 0.006), 0.0245), COPING(), 0 if state["far"] else 0.0014)
    both(wall)


@piece("bridge-end@1")
def stone_end():
    """Pillars where the parapet ends, turned a little away from the road"""
    def pillar(s):
        box("pillar", (0.022, 0.022, 0.046), (0.006, s * (HALF - 0.001), 0.0150), STONE(0.98), 0 if state["far"] else 0.0015)
        column("cap", [(-0.0145, -0.0145), (0.0145, -0.0145), (0.0145, 0.0145), (-0.0145, 0.0145)], 0, 0.009, COPING(), top=0.25).location = (0.006, s * (HALF - 0.001), 0.038)
    both(pillar)


def approach(material, half=HALF, string=True):
    """What fills the way from the top of the bank to the water's edge: solid, its sides leaning in. From x = 0, the face at the water, to x = 0.1."""
    b = 0.010
    solid("fill", [(-half - b, -DEEP), (-half, -0.006), (half, -0.006), (half + b, -DEEP)], 0.05, material, axis="X", at=0.05)
    box("bed", (0.1, half * 2, 0.008), (0.05, 0, -0.0045), material)
    if string: both(lambda s: box("string course", (0.1, 0.006, 0.0055), (0.05, s * (half + 0.0015), -0.0035), COPING(), 0 if state["far"] else 0.0012))


@piece("bridge-approach@1")
def stone_approach(): approach(STONE(0.97))


def wings(material, coping, angle=0.70, long=0.16, half=HALF, high=0.016, seed=5, stones=9):
    """Walls that spread from the face at the water into the bank and get lower with it, and broken stone at their foot"""
    def wing(s):
        wall = solid("wing", [(0, -DEEP), (0, -high), (long, -WATER + 0.012), (long, -DEEP)], 0.007, material, 0)
        wall.location = (0.002, s * half, 0); wall.rotation_euler = (0, 0, s * angle)
        top = solid("coping", [(-0.002, -high - 0.001), (-0.002, -high + 0.0035), (long, -WATER + 0.0155), (long, -WATER + 0.011)], 0.0088, coping, 0 if state["far"] else 0.0012)
        top.location = (0.002, s * half, 0); top.rotation_euler = (0, 0, s * angle)
    both(wing)
    if state["far"]: return
    chance = random.Random(seed)
    for s in (-1, 1):
        places = []
        for n in range(stones):
            t = chance.random()
            places.append((0.002 + t * long * 0.95 * math.cos(angle) - 0.016 * chance.random() - 0.004, s * (half + t * long * 0.95 * math.sin(angle) + 0.014 + 0.012 * chance.random()), -WATER + 0.004 + 0.012 * t, 0.013 + 0.013 * chance.random()))
        rocks(places, seed + s)


@piece("bridge-abutment@1")
def stone_abutment(): wings(STONE(0.95), STONE(1.04))


def _surfaces():
    for name, color in (("stoneroad", (1, 1, 1)), ("road", (0.80, 0.86, 0.98)), ("asphalt", (1, 1, 1))): PIECES["deck-" + name] = lambda n=name, c=color: deck(n, 0.0782, c)


_surfaces()


@piece("deck-rails")
def ballast_deck(reach=REACH):
    """Track on stones, which reach out to the walls beside it"""
    heights = deck("rails", 0.058, hump=0, reach=reach)
    both(lambda s: strip_along("ballast", paint("spoil", (0.74, 0.71, 0.67)), heights, [(s * 0.058, 0, 0.9), (s * 0.074, -0.0030, 0.3)][::s], 0.625))


@piece("deck-rails-short")
def short_deck():
    """Up to a bridge that has sleepers of its own"""
    ballast_deck(0.05)


# --- East Asia: a flat arch of thin stones, white balustrades with posts ---

@piece("EastAsia/bridge-span@1")
def asian_span(): arch(STONE(1.02), 0.1, MARBLE(0.96), flat=1.2)


@piece("EastAsia/bridge-parapet@1")
def balustrade():
    def side(s):
        y = s * (HALF - 0.006)
        box("sill", (SPAN, 0.0120, 0.0050), (0, y, 0.0022), MARBLE(0.92))
        posts = 4
        for n in range(posts):
            x = (n + 0.5) * SPAN / posts - SPAN / 2
            post = box("post", (0.0062, 0.0062, 0.0310), (x, y, 0.0150), MARBLE())
            if not state["far"]:
                bpy.ops.mesh.primitive_uv_sphere_add(segments=7, ring_count=5, radius=0.0048, location=(x, y, 0.0335))
                _keep("lion", MARBLE(1.02))
        box("panel", (SPAN, 0.0036, 0.0120), (0, y, 0.0100), MARBLE(0.97))
        box("rail", (SPAN, 0.0056, 0.0042), (0, y, 0.0230), MARBLE(1.03), 0 if state["far"] else 0.0012)
    both(side)


@piece("EastAsia/bridge-end@1")
def drum_stones():
    def drum(s):
        y = s * (HALF - 0.006)
        box("post", (0.0080, 0.0080, 0.0360), (-0.001, y, 0.0160), MARBLE(), 0 if state["far"] else 0.001)
        disc("drum", (0.0110, y, 0.0110), 0.0115, 0.0062, MARBLE(0.97), "Y", 12)
        box("sill", (0.030, 0.0130, 0.0060), (0.010, y, 0.0015), MARBLE(0.9))
    both(drum)


# --- timber: for the first roads that do not wade, and for railways in a hurry ---

BAY = 0.09


def bent(half, piles, tiers, k=1.0):
    """A row of piles under the way, the outer ones raking, with cap and sway braces"""
    top = -0.017
    def rake(y, z): return y * (1 + 0.16 * (top - z) / WATER * abs(y) / half)
    for n in range(piles):
        y = (n / (piles - 1) * 2 - 1) * half * 0.86
        rod("pile", (0, rake(y, -DEEP), -DEEP), (0, y, top), 0.0060, LOG(k * (0.94 + 0.05 * (n % 3))), 5 if state["far"] else 8)
    box("cap", (0.0125, half * 2.16, 0.0110), (0, 0, top + 0.001), LOG(k * 1.06), 0 if state["far"] else 0.0014)
    low = -WATER + 0.016
    for t in range(tiers):
        a, b = top - 0.004 + (low - top) * t / tiers, top - 0.004 + (low - top) * (t + 1) / tiers
        for s in (-1, 1): rod("brace", (s * 0.0075, rake(-half * 0.9, a), a), (s * 0.0075, rake(half * 0.9, b), b) if s > 0 else (s * 0.0075, rake(half * 0.9, b), b), 0.0030, LOG(k * 1.10), 4) if s > 0 else \
            rod("brace", (s * 0.0075, rake(half * 0.9, a), a), (s * 0.0075, rake(-half * 0.9, b), b), 0.0030, LOG(k * 1.10), 4)
        if t: box("girt", (0.010, rake(half, a) * 2.0, 0.0065), (0, 0, a), LOG(k))


@piece("bridge-bent")
def timber_bent(): bent(0.084, 4, 1)


@piece("bridge-bay")
def timber_bay():
    """Beams from bent to bent, boards across them that are not all the same length, a rail on each side"""
    chance = random.Random(11)
    if state["far"]:
        # Whole, or there would be holes in it from high above, where only the largest faces are left
        box("boards", (BAY, 0.170, 0.0140), (0, 0, -0.0066), BOARD(0.90))
        both(lambda s: box("railing", (BAY, 0.0050, 0.0050), (0, s * 0.0800, 0.0290), LOG(1.22)))
        return
    for y in (-0.066, 0, 0.066): box("beam", (BAY, 0.0100, 0.0110), (0, y, -0.0105), LOG(0.95))
    count = 4 if state["far"] else 9
    for n in range(count):
        more = 0 if state["far"] else 0.004 * (chance.random() - 0.5)
        box("board", (BAY / count - (0 if state["far"] else 0.0011), 0.170 + more, 0.0052), ((n + 0.5) * BAY / count - BAY / 2, more, -0.0026 + 0.0006 * (n % 2)), BOARD(0.90 + 0.16 * chance.random()), 0 if state["far"] else 0.0007)
    def rail(s):
        y = s * 0.0800
        for x in (-BAY / 4, BAY / 4): box("post", (0.0058, 0.0058, 0.0350), (x, y, 0.0135), LOG(1.10))
        box("kerb", (BAY, 0.0075, 0.0060), (0, s * 0.0765, 0.0030), LOG(1.15))
        for z, r in ((0.0165, 0.0023), (0.0295, 0.0030)): rod("rail", (-BAY / 2, y, z), (BAY / 2, y, z), r, LOG(1.22), 5)
    both(rail)


@piece("bridge-sill")
def timber_sill():
    """Where the boards begin: a crib of logs filled with stone, the way worn into it"""
    for n in range(4):
        z = -0.014 - 0.014 * n
        rod("log", (0.000, -0.098, z), (0.000, 0.098, z), 0.0072, LOG(0.92 + 0.06 * (n % 2)), 7)
        both(lambda s: rod("tie", (-0.010, s * 0.086, z - 0.007), (0.070, s * 0.086, z - 0.007), 0.0066, LOG(0.96 + 0.05 * (n % 2)), 7))
    if not state["far"]: rocks([(0.030 * (n % 3), s * (0.104 + 0.010 * (n % 2)), -0.030 - 0.022 * (n % 3), 0.022) for n in range(5) for s in (-1, 1)], 3)


def sleepers(length, count, half, k=1.0):
    if state["far"]:
        box("sleepers", (length, half * 2, 0.0090), (0, 0, -0.0042), LOG(k * 0.9))
        both(lambda s: box("rail", (length, 0.0060, 0.0060), (0, s * 0.0291, 0.0030), STEEL(0.95)))
        return
    for n in range(count): box("sleeper", (length / count * 0.56, half * 2, 0.0075), ((n + 0.5) * length / count - length / 2, 0, -0.0035), LOG(k * (0.92 + 0.08 * (n % 3))), 0 if state["far"] else 0.0006)
    # Where the rails of the land lie, and as high
    both(lambda s: box("rail", (length, 0.0042, 0.0060), (0, s * 0.0291, 0.0030), STEEL(0.95), 0))
    both(lambda s: box("foot of the rail", (length, 0.0078, 0.0016), (0, s * 0.0291, 0.0009), IRON(0.9)))


@piece("trestle-bent")
def trestle_bent(): bent(0.060, 4, 2, 0.84)


@piece("trestle-bay")
def trestle_bay():
    for y in (-0.030, 0.030): box("stringer", (BAY, 0.0170, 0.0120), (0, y, -0.0130), LOG(0.80))
    sleepers(BAY, 3 if state["far"] else 6, 0.062, 0.92)
    both(lambda s: box("guard timber", (BAY, 0.0062, 0.0052), (0, s * 0.0530, 0.0020), LOG(1.05)))


# --- iron and steel ---

PANEL = 0.075


def truss(half, high, color, diagonal=True, post=True):
    """One panel of a pair of Pratt trusses: its posts at x = -PANEL / 2, its ties falling towards the middle of the bridge"""
    a, b = -PANEL / 2, PANEL / 2
    def side(s):
        y = s * half
        box("lower chord", (PANEL, 0.0078, 0.0088), (0, y, -0.0020), color(0.95))
        box("upper chord", (PANEL, 0.0085, 0.0078), (0, y, high), color())
        if post: box("post", (0.0052, 0.0062, high), (a, y, high / 2), color(0.95))
        if diagonal:
            length, lean = math.hypot(PANEL, high), math.atan2(high, PANEL)
            for off in (-0.0022, 0.0022) if not state["far"] else (0,): box("tie", (length, 0.0020, 0.0046), (0, y + off, high / 2), color(1.05), turn=(0, lean, 0))
        if not state["far"]:
            for x, z in ((a, high - 0.003), (a, 0.003)): box("gusset", (0.0150, 0.0098, 0.0130), (x, y, z), color(1.08), 0.0015)
    both(side)
    box("floor beam", (0.0075, half * 2, 0.0160), (a, 0, -0.0110), color(0.8))


def truss_end(half, high, color, portal):
    """From the bearing at x = PANEL / 2 up to the upper chord at x = -PANEL / 2: here the raking end posts"""
    length, lean = math.hypot(PANEL, high), math.atan2(high, PANEL)
    def side(s):
        y = s * half
        box("lower chord", (PANEL, 0.0078, 0.0088), (0, y, -0.0020), color(0.95))
        box("end post", (length, 0.0085, 0.0082), (0, y, high / 2), color(), turn=(0, lean, 0))
        box("post", (0.0052, 0.0062, high), (-PANEL / 2, y, high / 2), color(0.95))
        if not state["far"]: box("bearing", (0.016, 0.014, 0.006), (PANEL / 2 - 0.006, y, -0.009), color(0.7), 0.001)
    both(side)
    box("floor beam", (0.0075, half * 2, 0.0160), (-PANEL / 2, 0, -0.0110), color(0.8))
    if portal: box("portal", (0.0060, half * 2, 0.0110), (-PANEL / 2, 0, high + 0.002), color(1.05))


@piece("truss-panel@5")
def road_truss():
    truss(HALF + 0.004, 0.058, GREEN)
    box("slab", (PANEL, HALF * 2, 0.0070), (0, 0, -0.0040), CONCRETE(0.9))


@piece("truss-end@5")
def road_truss_end():
    truss_end(HALF + 0.004, 0.058, GREEN, False)
    box("slab", (PANEL, HALF * 2, 0.0070), (0, 0, -0.0040), CONCRETE(0.9))


@piece("railtruss-panel")
def rail_truss():
    truss(0.072, 0.088, IRON)
    for y in (-0.030, 0.030): box("stringer", (PANEL, 0.0060, 0.0140), (0, y, -0.0140), IRON(0.8))
    sleepers(PANEL, 2 if state["far"] else 5, 0.056)
    if not state["far"]:
        for s in (-1, 1): box("lateral", (math.hypot(PANEL, 0.144), 0.0030, 0.0030), (0, 0, 0.0890), IRON(1.1), turn=(0, 0, s * math.atan2(0.144, PANEL)))
    box("strut", (0.0052, 0.144, 0.0062), (-PANEL / 2, 0, 0.0880), IRON())


@piece("railtruss-end")
def rail_truss_end():
    truss_end(0.072, 0.088, IRON, True)
    for y in (-0.030, 0.030): box("stringer", (PANEL, 0.0060, 0.0140), (0, y, -0.0140), IRON(0.8))
    sleepers(PANEL, 2 if state["far"] else 5, 0.056)


# --- concrete ---

GIRDER = 0.20


@piece("bridge-span@6")
def girder_span():
    """A slab on four girders, edge beams, railings of steel"""
    box("slab", (GIRDER, 0.196, 0.0075), (0, 0, -0.0045), CONCRETE())
    for y in (-0.066, -0.022, 0.022, 0.066): box("girder", (GIRDER, 0.0110, 0.0190), (0, y, -0.0170), CONCRETE(0.84))
    both(lambda s: box("edge beam", (GIRDER, 0.0110, 0.0150), (0, s * 0.0945, -0.0010), CONCRETE(1.05), 0 if state["far"] else 0.0012))


@piece("bridge-parapet@6")
def railing():
    def side(s):
        y = s * 0.0945
        box("kerb", (SPAN, 0.0110, 0.0060), (0, y, 0.0045), CONCRETE(1.06))
        posts = 3 if state["far"] else 6
        for n in range(posts): box("post", (0.0036, 0.0044, 0.0240), ((n + 0.5) * SPAN / posts - SPAN / 2, y, 0.0180), STEEL(0.9))
        for z in (0.0165, 0.0300): box("rail", (SPAN, 0.0040, 0.0034), (0, y, z), STEEL(1.05))
    both(side)


@piece("bridge-end@6")
def railing_end(): both(lambda s: box("end block", (0.020, 0.0135, 0.0300), (0.004, s * 0.0945, 0.0100), CONCRETE(1.02), 0 if state["far"] else 0.0025))


@piece("bridge-pier@6")
def column_pier():
    """Three round columns under a crosshead, on a footing in the water"""
    box("crosshead", (0.0300, 0.184, 0.0160), (0, 0, -0.0330), CONCRETE(0.96), 0 if state["far"] else 0.003)
    for y in (-0.062, 0, 0.062): disc("column", (0, y, -0.040 - (DEEP - 0.04) / 2), 0.0105, DEEP - 0.04, CONCRETE(0.9), "Z", 7 if state["far"] else 14)
    column("footing", [(-0.020, -0.080), (0, -0.098), (0.020, -0.080), (0.020, 0.080), (0, 0.098), (-0.020, 0.080)], -DEEP, -WATER + 0.008, CONCRETE(0.74), 0 if state["far"] else 0.002)


@piece("bridge-approach@6")
def concrete_approach(): approach(CONCRETE(0.95), 0.0945, False)


@piece("bridge-abutment@6")
def concrete_abutment(): wings(CONCRETE(0.97), CONCRETE(1.02), angle=0.95, long=0.14, half=0.095, seed=9, stones=12)


@piece("railgirder-span@6")
def plate_girder():
    """Two deep plate girders with stiffeners, the ballast in a trough between them"""
    steel = lambda k=1.0: paint("metal", (0.33 * k, 0.45 * k, 0.49 * k), 0.5, 1)
    box("trough", (GIRDER, 0.132, 0.0090), (0, 0, -0.0060), CONCRETE(0.85))
    def side(s):
        y = s * 0.0680
        box("web", (GIRDER, 0.0030, 0.0420), (0, y, -0.0100), steel())
        for z in (-0.0310, 0.0115): box("flange", (GIRDER, 0.0120, 0.0034), (0, y, z), steel(1.10))
        count = 4 if state["far"] else 9
        for n in range(count): box("stiffener", (0.0030, 0.0096, 0.0390), ((n + 0.5) * GIRDER / count - GIRDER / 2, y, -0.0100), steel(0.88))
    both(side)


# --- before there were bridges ---

@piece("ford")
def ford():
    """Flat stones to step on beside the place where carts go through, boulders that hold the gravel, a pole on each bank to show the way. Here z = 0 is the water."""
    chance = random.Random(21)
    count = 7
    for n in range(count):
        x = (n + 0.5) * 0.24 / count - 0.12
        bpy.ops.mesh.primitive_cylinder_add(vertices=6 if state["far"] else 9, radius=0.0125 + 0.003 * chance.random(), depth=0.030, location=(x, -0.094 + 0.006 * chance.random(), -0.006), rotation=(0, 0, chance.random() * 3))
        stone = _keep("stepping stone", ROCK(1.0 + 0.16 * chance.random()))
        stone.scale = (1.0, 1.25, 1.0)
        if not state["far"]:
            modifier(stone, "BEVEL", width=0.003, segments=2, limit_method="ANGLE")
            texture = bpy.data.textures.new("worn", "CLOUDS")
            texture.noise_scale = 0.02
            modifier(stone, "DISPLACE", texture=texture, strength=0.004, mid_level=0.5, texture_coords="LOCAL")
    rocks([((n + chance.random()) * 0.030 - 0.12, 0.098 + 0.016 * chance.random(), -0.002, 0.016 + 0.014 * chance.random()) for n in range(4 if state["far"] else 8)], 8)
    for s in (-1, 1):
        rod("pole", (s * 0.150, 0.098, -0.04), (s * 0.152, 0.100, 0.105), 0.0042, LOG(1.2), 6, 0.0030)
        box("mark", (0.0094, 0.0094, 0.0110), (s * 0.1518, 0.0998, 0.088), paint("plaster", (0.95, 0.92, 0.84)))
