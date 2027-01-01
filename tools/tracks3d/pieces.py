"""What stands beside and across railways, modelled in Blender: switch stands, buffer stops, level crossings, signals.

Measures are those of the game's models for railways: the rails lie at y = +-0.01875 (Blender), the top of a rail is 0.004 above the ballast, and the game draws
all of it 1.6 times as large (Roads.GAUGE). A metre is some 0.0105 here; what would be thinner than a pixel is thicker than it is.
Blender's z is up; the track runs along x. build.py turns that into the game's axes.

Every piece is made the way one would model it by hand: primitives and curves with a profile, then bevel, array, mirror and boolean modifiers.
"""
import math
import bpy

RAIL = 0.01875
PIECES = {}


def piece(name):
    def keep(make):
        PIECES[name] = make
        return make
    return keep


# --- materials: a Principled BSDF each, whose name says which strip of the game's texture covers it ---

def paint(strip, color, roughness=0.8, metallic=0.0, lay=None, role=None):
    """lay: how the strip lies on it, if not as on buildings: repeats along x and share of its height across y for each unit, and where on it y = 0 is.
    role: what it is called in tools/materials3d, if that has a material for it"""
    name = f"{strip}|{color[0]:.3f},{color[1]:.3f},{color[2]:.3f}" + (("|%g,%g,%g" % lay if lay else "|") + "|" + (role or "") if lay or role else "")
    made = bpy.data.materials.get(name)
    if made: return made
    made = bpy.data.materials.new(name)
    made.use_nodes = True
    shader = made.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*[min(1, c) ** 2.2 for c in color], 1)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    return made


def IRON(): return paint("metal", (0.34, 0.33, 0.33), 0.5, 1)
def RUST(): return paint("metal", (0.50, 0.36, 0.28), 0.85)
def STEEL(): return paint("metal", (0.80, 0.82, 0.85), 0.35, 1)
def TIMBER(): return paint("planks", (0.62, 0.48, 0.36))
def DECK(): return paint("planks", (0.92, 0.76, 0.58))
def RED(): return paint("plaster", (0.84, 0.17, 0.13), 0.5)
def WHITE(): return paint("plaster", (1.0, 0.99, 0.96), 0.5)
def BLACK(): return paint("metal", (0.13, 0.13, 0.14), 0.6)
def YELLOW(): return paint("plaster", (0.98, 0.76, 0.18), 0.5)
def CONCRETE(): return paint("concrete", (0.92, 0.91, 0.88))
def STONES(): return paint("spoil", (0.93, 0.945, 0.98))
def AMBER(): return paint("plaster", (1.0, 0.55, 0.12), 0.3)
def GREEN(): return paint("plaster", (0.20, 0.86, 0.48), 0.3)


# --- modelling ---

def _keep(name, material):
    made = bpy.context.object
    made.name = name
    made.data.materials.clear()
    made.data.materials.append(material)
    return made


def modifier(thing, kind, **settings):
    made = thing.modifiers.new(kind.lower(), kind)
    for key, value in settings.items(): setattr(made, key, value)
    return made


def box(name, size, at, material, bevel=0.0, turn=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at, rotation=turn)
    made = _keep(name, material)
    made.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel: modifier(made, "BEVEL", width=bevel, segments=1, limit_method="ANGLE")
    return made


def rod(name, a, b, radius, material, sides=6, tip=None):
    """A bar from one place to another"""
    ax, ay, az = a
    dx, dy, dz = b[0] - ax, b[1] - ay, b[2] - az
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    bpy.ops.mesh.primitive_cone_add(vertices=sides, radius1=radius, radius2=radius if tip is None else tip, depth=length, location=((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2),
                                    rotation=(0, math.atan2(math.hypot(dx, dy), dz), math.atan2(dy, dx)))
    return _keep(name, material)


def disc(name, at, radius, thick, material, axis="X", sides=12, bevel=0.0):
    turn = {"X": (0, math.pi / 2, 0), "Y": (math.pi / 2, 0, 0), "Z": (0, 0, 0)}[axis]
    bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=radius, depth=thick, location=at, rotation=turn)
    made = _keep(name, material)
    if bevel: modifier(made, "BEVEL", width=bevel, segments=1, limit_method="ANGLE", angle_limit=math.radians(50))
    return made


def bent_rail(name, points, material, width=0.0028, height=0.0036):
    """A rail along a Bezier curve, by the profile of its section: foot, web and head"""
    profile = bpy.data.curves.new(name + " profile", "CURVE")
    profile.dimensions = "2D"
    line = profile.splines.new("POLY")
    w, h = width / 2, height
    section = [(-w, 0), (w, 0), (w, h * 0.18), (w * 0.35, h * 0.3), (w * 0.35, h * 0.62), (w * 0.8, h * 0.72), (w * 0.8, h), (-w * 0.8, h), (-w * 0.8, h * 0.72), (-w * 0.35, h * 0.62), (-w * 0.35, h * 0.3), (-w, h * 0.18)]
    line.points.add(len(section) - 1)
    for point, (x, y) in zip(line.points, section): point.co = (x, y, 0, 1)
    line.use_cyclic_u = True
    bevel = bpy.data.objects.new(name + " profile", profile)
    bpy.context.collection.objects.link(bevel)
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 3
    curve.bevel_mode = "OBJECT"
    curve.bevel_object = bevel
    curve.use_fill_caps = True
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for handle, place in zip(spline.bezier_points, points):
        handle.co = place
        handle.handle_left_type = handle.handle_right_type = "AUTO"
    made = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(made)
    curve.materials.append(material)
    bevel.hide_render = True
    bevel["is_helper"] = True
    return made


def cut(thing, tool):
    """A boolean: what the tool covers is taken away"""
    modifier(thing, "BOOLEAN", operation="DIFFERENCE", object=tool, solver="EXACT")
    tool["is_helper"] = True
    tool.hide_render = True
    return thing


def heap(name, size, at, material, seed=3):
    """Loose stone or sand: a subdivided dome, shaken"""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.5, location=at)
    made = _keep(name, material)
    made.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    texture = bpy.data.textures.new(name, "CLOUDS")
    texture.noise_scale = max(size) * 0.4
    modifier(made, "DISPLACE", texture=texture, strength=min(size) * 0.35, mid_level=0.5, texture_coords="GLOBAL")
    return made


# --- pieces ---

@piece("switch")
def switch_stand():
    """A throw lever with its counterweight, half red and half white, and a lantern that turns with the blades, on two long timbers.
    The track runs at y = 0 along x; the stand is beside it at y = -0.052."""
    for x in (-0.006, 0.006): box("headblock", (0.0062, 0.040, 0.0042), (x, -0.046, 0.0012), TIMBER(), 0.0006)
    box("base", (0.015, 0.0085, 0.003), (0, -0.054, 0.0046), IRON(), 0.0008)
    disc("bearing", (0, -0.054, 0.0066), 0.0035, 0.007, IRON(), "X", 8)
    # To the blades, under the rails
    rod("throw rod", (0, -0.050, 0.0042), (0, 0.016, 0.0030), 0.0011, RUST(), 5)
    # The lever lies over to one side
    rod("lever", (0, -0.054, 0.0066), (0.024, -0.054, 0.0125), 0.0012, IRON(), 6)
    half = disc("weight", (0.0165, -0.054, 0.0105), 0.0062, 0.0042, RED(), "Y", 14, 0.0006)
    other = disc("weight, white half", (0.0165, -0.054, 0.0105), 0.0063, 0.0046, WHITE(), "Y", 14, 0.0006)
    tool = box("half", (0.03, 0.02, 0.03), (0.0165, -0.054, 0.0105 + 0.015), WHITE())
    cut(other, tool)
    rod("post", (0, -0.054, 0.006), (0, -0.054, 0.034), 0.0011, IRON(), 6)
    lantern = box("lantern", (0.0115, 0.0085, 0.0105), (0, -0.054, 0.0385), BLACK(), 0.0011)
    box("lantern's roof", (0.0085, 0.0062, 0.0022), (0, -0.054, 0.0448), IRON(), 0.0008)
    for s in (-1, 1): box("signal", (0.0074, 0.0006, 0.0052), (0, -0.054 + s * 0.0044, 0.0386), WHITE(), turn=(0, s * 0.5, 0))
    return lantern


@piece("switch@6")
def switch_machine():
    """An electric point machine: a low steel case beside the track, its rods going to the blades"""
    for x in (-0.007, 0.007): box("sleeper", (0.0062, 0.040, 0.0042), (x, -0.044, 0.0012), CONCRETE(), 0.0006)
    box("case", (0.025, 0.0115, 0.0078), (0, -0.053, 0.0072), paint("metal", (0.62, 0.64, 0.66)), 0.0014)
    box("lid", (0.022, 0.0090, 0.0016), (0, -0.053, 0.0118), paint("metal", (0.74, 0.76, 0.78)), 0.0006)
    for x in (-0.004, 0.004): rod("rod", (x, -0.048, 0.0055), (x, 0.016, 0.0035), 0.0010, STEEL(), 5)
    box("cable box", (0.0062, 0.0062, 0.014), (0.022, -0.056, 0.0070), paint("metal", (0.60, 0.63, 0.62)), 0.0008)


@piece("buffer")
def buffer_stop():
    """The track comes from +x. Two old rails bent up out of it, tied back by struts, hold a timber beam with two round buffers; behind it a heap of ballast."""
    heap("ballast", (0.034, 0.050, 0.020), (-0.028, 0, 0.0015), STONES())
    for s in (-1, 1):
        bent_rail("rail bent up", [(0.022, s * RAIL, 0.0005), (0.006, s * RAIL, 0.0014), (-0.0030, s * RAIL, 0.0105), (-0.0045, s * RAIL, 0.0265)], RUST(), 0.0042, 0.0046)
        rod("strut", (-0.030, s * RAIL, 0.0005), (-0.0045, s * RAIL, 0.0195), 0.0019, RUST(), 6)
        disc("buffer's case", (0.0040, s * 0.0135, 0.0215), 0.0030, 0.0095, IRON(), "X", 10)
        disc("buffer's head", (0.0098, s * 0.0135, 0.0215), 0.0052, 0.0016, IRON(), "X", 14, 0.0004)
        box("end of the beam", (0.0066, 0.0070, 0.0108), (-0.0006, s * 0.0240, 0.0215), WHITE(), 0.0008)
    box("beam", (0.0060, 0.0410, 0.0100), (-0.0006, 0, 0.0215), RED(), 0.0008)
    rod("lamp's post", (-0.0006, 0, 0.0265), (-0.0006, 0, 0.0315), 0.0009, IRON(), 5)
    disc("lamp", (0.0002, 0, 0.0342), 0.0036, 0.0036, paint("plaster", (1.0, 0.26, 0.16), 0.3), "X", 10, 0.0006)


@piece("buffer@6")
def buffer_modern():
    """A friction stop: a frame of steel that gives way along the rails, with a striped panel"""
    for s in (-1, 1):
        box("shoe", (0.036, 0.0052, 0.0050), (-0.014, s * RAIL, 0.0058), paint("metal", (0.66, 0.68, 0.70)), 0.0008)
        rod("strut", (-0.030, s * RAIL, 0.0075), (-0.002, s * RAIL, 0.0250), 0.0021, paint("metal", (0.66, 0.68, 0.70)), 6)
        box("post", (0.0046, 0.0050, 0.0220), (0, s * RAIL, 0.0170), paint("metal", (0.66, 0.68, 0.70)), 0.0006)
        disc("buffer", (0.0070, s * 0.0135, 0.0215), 0.0046, 0.0085, BLACK(), "X", 12, 0.0008)
    for i in range(6): box("stripe", (0.0030, 0.0082, 0.0100), (0.0030, -0.0205 + i * 0.0082, 0.0215), RED() if i % 2 == 0 else WHITE(), 0.0)
    box("cross beam", (0.0050, 0.0440, 0.0050), (-0.018, 0, 0.0062), paint("metal", (0.66, 0.68, 0.70)), 0.0006)


def _boards(material, count, wide, gap):
    """Between and beside the rails, along the track, with the groove for the flanges"""
    for middle, width in ((0, 2 * RAIL - 0.0095), (-RAIL - 0.0115, 0.0165), (RAIL + 0.0115, 0.0165)):
        boards = max(1, round(width / wide))
        first = box("board", (0.118, width / boards - gap, 0.0042), (0, middle - width / 2 + width / boards / 2, 0.0022), material, 0.0007)
        if boards > 1: modifier(first, "ARRAY", count=boards, use_relative_offset=False, use_constant_offset=True, constant_offset_displace=(0, width / boards, 0))


@piece("crossing")
def level_crossing():
    """Oak boards flush with the rails, a hand-worked gate on each side, standing open for the road, and a keeper's lamp on each post. The road comes along y."""
    _boards(DECK(), 5, 0.0072, 0.0007)
    for s in (-1, 1):
        x, y = s * 0.070, s * 0.046
        box("gatepost", (0.0062, 0.0062, 0.034), (x, y, 0.0140), WHITE(), 0.0009)
        disc("cap", (x, y, 0.0320), 0.0042, 0.0018, RED(), "Z", 8)
        # A framed gate with a brace, turned back beside the road
        for z in (0.0085, 0.0165, 0.0245): box("rail of the gate", (0.0016, 0.040, 0.0024), (x, y + s * 0.0225, z), WHITE())
        rod("brace", (x, y + s * 0.004, 0.0075), (x, y + s * 0.041, 0.0250), 0.0010, WHITE(), 4)
        box("end of the gate", (0.0020, 0.0022, 0.022), (x, y + s * 0.0420, 0.0165), WHITE())
        disc("target", (x, y + s * 0.0225, 0.0165), 0.0066, 0.0026, RED(), "X", 12, 0.0004)


@piece("crossing@6")
def level_crossing_modern():
    """Concrete panels, barriers that stand open, crosses and red lights"""
    _boards(CONCRETE(), 2, 0.0160, 0.0010)
    for s in (-1, 1):
        x, y = s * 0.066, s * 0.046
        box("drive", (0.0085, 0.0070, 0.0145), (x, y, 0.0062), paint("metal", (0.70, 0.72, 0.72)), 0.0009)
        for i in range(6):
            a, b = i / 6, (i + 1) / 6
            rod("barrier", (x - s * 0.004 * a, y, 0.013 + 0.064 * a), (x - s * 0.004 * b, y, 0.013 + 0.064 * b), 0.0017, RED() if i % 2 else WHITE(), 5)
        px, py = x + s * 0.014, y + s * 0.004
        rod("mast", (px, py, -0.002), (px, py, 0.046), 0.0014, STEEL(), 6)
        for turn in (-0.5, 0.5): box("cross", (0.0230, 0.0012, 0.0034), (px, py + s * 0.0016, 0.0430), WHITE(), 0, (0, turn, 0))
        for way in (-1, 1): disc("light", (px + way * 0.0045, py + s * 0.0018, 0.0315), 0.0028, 0.0020, RED(), "Y", 8)
        box("lights' board", (0.0165, 0.0010, 0.0085), (px, py, 0.0315), BLACK(), 0.0010)


@piece("signal")
def semaphore():
    """A home signal of the age of steam: a lattice of timber would be lost, so a white post with a black foot, the arm at danger, a ladder and a finial"""
    box("foot", (0.0105, 0.0105, 0.0070), (0, 0, 0.0015), CONCRETE(), 0.0010)
    rod("post", (0, 0, 0), (0, 0, 0.022), 0.0027, BLACK(), 8, 0.0024)
    rod("post", (0, 0, 0.022), (0, 0, 0.104), 0.0024, WHITE(), 8, 0.0017)
    rod("finial", (0, 0, 0.104), (0, 0, 0.113), 0.0026, RED(), 8, 0.0003)
    arm = box("arm", (0.0300, 0.0016, 0.0066), (0.0155, -0.0030, 0.0935), RED(), 0.0005)
    box("stripe", (0.0038, 0.0020, 0.0068), (0.0238, -0.0030, 0.0935), WHITE())
    disc("spectacle", (-0.0048, -0.0030, 0.0935), 0.0042, 0.0016, BLACK(), "Y", 10)
    disc("glass", (-0.0048, -0.0032, 0.0935), 0.0026, 0.0024, paint("plaster", (1.0, 0.26, 0.16), 0.3), "Y", 8)
    box("lamp", (0.0046, 0.0046, 0.0062), (-0.0046, 0.0012, 0.0935), BLACK(), 0.0007)
    for s in (-1, 1): rod("ladder", (-0.0020 + s * 0.0022, 0.0125, 0.0), (-0.0020 + s * 0.0022, 0.0040, 0.0880), 0.0006, IRON(), 4)
    rung = box("rung", (0.0044, 0.0009, 0.0009), (-0.0020, 0.0120, 0.0060), IRON())
    modifier(rung, "ARRAY", count=11, use_relative_offset=False, use_constant_offset=True, constant_offset_displace=(0, -0.00072, 0.0075))
    rod("wire", (0.0032, 0.0, 0.004), (0.0040, -0.0010, 0.0900), 0.0005, IRON(), 3)
    return arm


@piece("signal@6")
def colour_light():
    """A mast with three lights under hoods, a ladder and a relay case"""
    box("foot", (0.0115, 0.0115, 0.0070), (0, 0, 0.0015), CONCRETE(), 0.0010)
    rod("mast", (0, 0, 0), (0, 0, 0.100), 0.0021, paint("metal", (0.66, 0.68, 0.70)), 8)
    box("backboard", (0.0140, 0.0016, 0.0300), (0, -0.0028, 0.0860), BLACK(), 0.0030)
    for z, glow in ((0.0945, GREEN()), (0.0860, AMBER()), (0.0775, RED())):
        disc("lens", (0, -0.0044, z), 0.0027, 0.0018, glow, "Y", 10)
        hood = disc("hood", (0, -0.0062, z), 0.0036, 0.0060, BLACK(), "Y", 10)
        cut(hood, disc("hollow", (0, -0.0066, z), 0.0030, 0.0080, BLACK(), "Y", 10))
        cut(hood, box("below", (0.02, 0.02, 0.006), (0, -0.0062, z - 0.0044), BLACK()))
    for s in (-1, 1): rod("ladder", (s * 0.0022, 0.0060, 0.0), (s * 0.0022, 0.0060, 0.0880), 0.0006, STEEL(), 4)
    box("relay case", (0.0150, 0.0080, 0.0200), (0.0190, 0.0030, 0.0090), paint("metal", (0.68, 0.71, 0.70)), 0.0010)


@piece("footway")
def footway():
    """Where people cross a line to the platform: boards, with a white rail at each side to stand behind"""
    for middle, width in ((0, 2 * RAIL - 0.0095), (-RAIL - 0.0115, 0.0165), (RAIL + 0.0115, 0.0165)):
        boards = max(1, round(width / 0.0072))
        first = box("board", (0.060, width / boards - 0.0007, 0.0042), (0, middle - width / 2 + width / boards / 2, 0.0022), DECK(), 0.0007)
        if boards > 1: modifier(first, "ARRAY", count=boards, use_relative_offset=False, use_constant_offset=True, constant_offset_displace=(0, width / boards, 0))
    for s in (-1, 1):
        for x in (-0.034, 0.034):
            for y in (0.040, 0.058): rod("post", (x, s * y, -0.002), (x, s * y, 0.0165), 0.0013, WHITE(), 5)
            for z in (0.0095, 0.0158): rod("bar", (x, s * 0.040, z), (x, s * 0.058, z), 0.0009, WHITE(), 4)


@piece("platform")
def platform():
    """A piece of a platform on a curve, drawn at 1.35: a retaining wall with a coping of slabs and a white line along its edge. The track is at y > 0 (the game's z < 0)."""
    box("wall", (0.0640, 0.0480, 0.0160), (0, 0, 0.0035), paint("brick", (0.72, 0.60, 0.54)))
    for i in range(4): box("coping", (0.0150, 0.0500, 0.0022), (-0.0234 + i * 0.0156, 0.0006, 0.0112), paint("paving", (0.86, 0.82, 0.76)), 0.0004)
    box("line", (0.0630, 0.0026, 0.0006), (0, 0.0215, 0.0124), WHITE())
