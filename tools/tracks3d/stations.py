"""Railway stations, modelled in Blender. Drawn at 1.35 by the game. x runs along the track; the platform is at y > 0, its edge at 0.081, the middle of the track at 0.111;
the entrance looks to y < 0. Each has to fit into 0.30 x 0.19 around the origin."""
import math

import bmesh
import bpy

from pieces import BLACK, IRON, RED, WHITE, _keep, box, cut, disc, modifier, paint, piece, rod
from track import made

DECK = 0.012


def GLASS(): return paint("metal", (0.30, 0.40, 0.48), 0.15)
def LIT(): return paint("plaster", (1.0, 0.90, 0.62), 0.5)
def SLATE(): return paint("slates", (0.62, 0.66, 0.72))
def TILE(): return paint("tiles", (1.0, 0.72, 0.56))
def GREYTILE(): return paint("tiles", (0.52, 0.56, 0.62))
def BRICK(s=1.0): return paint("brick", (0.92 * s, 0.66 * s, 0.56 * s))
def STUCCO(): return paint("plaster", (0.98, 0.86, 0.66))
def SAND(s=1.0): return paint("ashlar", (1.0 * s, 0.88 * s, 0.70 * s))
def STONE(s=1.0): return paint("ashlar", (0.92 * s, 0.90 * s, 0.86 * s))
def GREEN(): return paint("metal", (0.24, 0.42, 0.36))


def platform(length=0.250, surface=(0.86, 0.82, 0.76), line=(1.0, 0.99, 0.96), edge=0.081):
    """A wall, slabs that overhang it, and a line that keeps people from the edge"""
    box("platform", (length, 0.060, 0.016), (0, edge - 0.031, DECK - 0.008), paint("brick", (0.72, 0.60, 0.54)))
    box("coping", (length + 0.002, 0.012, 0.0022), (0, edge - 0.006, DECK), paint("paving", surface), 0.0005)
    box("slabs", (length, 0.050, 0.0012), (0, edge - 0.036, DECK + 0.0001), paint("paving", tuple(c * 0.93 for c in surface)))
    box("line", (length, 0.0020, 0.0005), (0, edge - 0.0135, DECK + 0.0009), paint("plaster", line))
    # Ramps at both ends, as luggage is pushed down them
    for s in (-1, 1):
        ramp = box("ramp", (0.024, 0.060, 0.013), (s * (length / 2 + 0.011), edge - 0.031, DECK - 0.0066), paint("paving", surface))
        for v in ramp.data.vertices:
            if v.co.x * s > 0 and v.co.z > 0: v.co.z -= 0.0118


def gable(name, size, at, height, material, wall, turned=False, over=0.005):
    """A pitched roof with a thickness, and the wall under its ends"""
    w, d = size if not turned else size[::-1]
    form = bmesh.new()
    a = [form.verts.new((-w / 2, y, z)) for y, z in ((-d / 2, 0), (d / 2, 0), (0, height))]
    front = form.faces.new(a)
    new = bmesh.ops.extrude_face_region(form, geom=[front])["geom"]
    bmesh.ops.translate(form, verts=[v for v in new if isinstance(v, bmesh.types.BMVert)], vec=(w, 0, 0))
    bmesh.ops.recalc_face_normals(form, faces=form.faces[:])
    mesh = bpy.data.meshes.new(name + " wall"); form.to_mesh(mesh); form.free()
    under = made(name + " wall", mesh, wall)
    form = bmesh.new()
    slope = height / (d / 2)
    line = [(-d / 2 - over, -over * slope), (0, height), (d / 2 + over, -over * slope)]
    rows = [[form.verts.new((x, y, z + 0.0008)) for y, z in line] for x in (-w / 2 - over, w / 2 + over)]
    for k in range(2): form.faces.new((rows[0][k], rows[1][k], rows[1][k + 1], rows[0][k + 1]))
    bmesh.ops.recalc_face_normals(form, faces=form.faces[:])
    mesh = bpy.data.meshes.new(name); form.to_mesh(mesh); form.free()
    roof = made(name, mesh, material)
    modifier(roof, "SOLIDIFY", thickness=0.0026, offset=1)
    for thing in (under, roof):
        thing.location = at
        if turned: thing.rotation_euler = (0, 0, math.pi / 2)
    return roof


def hipped(name, size, at, height, material, over=0.010, curl=0.0):
    """A hipped roof; curl lifts its corners, as in the east"""
    w, d = size[0] / 2 + over, size[1] / 2 + over
    form = bmesh.new()
    low = [form.verts.new((sx * w, sy * d, curl)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    mid = [form.verts.new((0, sy * d, 0)) for sy in (-1, 1)]
    ridge = [form.verts.new((sx * (w - d * 0.8), 0, height)) for sx in (-1, 1)]
    for loop in ((low[0], mid[0], ridge[0]), (mid[0], low[1], ridge[1]), (mid[0], ridge[1], ridge[0]), (low[1], low[2], ridge[1]), (low[2], mid[1], ridge[1]), (mid[1], low[3], ridge[0]), (mid[1], ridge[0], ridge[1]), (low[3], low[0], ridge[0])): form.faces.new(loop)
    bmesh.ops.recalc_face_normals(form, faces=form.faces[:])
    mesh = bpy.data.meshes.new(name); form.to_mesh(mesh); form.free()
    roof = made(name, mesh, material)
    roof.location = at
    modifier(roof, "SOLIDIFY", thickness=0.0026, offset=1)
    rod(name + " ridge", (at[0] - w + d * 0.8, at[1], at[2] + height + 0.002), (at[0] + w - d * 0.8, at[1], at[2] + height + 0.002), 0.0020, material, 6)
    return roof


def window(x, y, z, side, size=(0.0085, 0.0150), frame=None, arched=False):
    """Set into the wall: a reveal, glass, a sill and a cross of glazing bars. side: -1 to the street, 1 to the track"""
    w, h = size
    frame = frame or WHITE()
    box("frame", (w + 0.0024, 0.0016, h + 0.0024), (x, y, z), frame)
    box("glass", (w, 0.0018, h), (x, y + side * 0.0003, z), GLASS())
    box("bar", (0.0007, 0.0020, h), (x, y + side * 0.0004, z), frame)
    box("bar", (w, 0.0020, 0.0007), (x, y + side * 0.0004, z + h * 0.12), frame)
    box("sill", (w + 0.0036, 0.0030, 0.0013), (x, y + side * 0.0006, z - h / 2 - 0.0015), frame)
    if arched:
        disc("head", (x, y, z + h / 2 + 0.0008), w / 2 + 0.0012, 0.0016, frame, "Y", 12)
        disc("fanlight", (x, y + side * 0.0003, z + h / 2 + 0.0008), w / 2, 0.0018, GLASS(), "Y", 12)


def door(x, y, side, material, z=0.0, size=(0.0100, 0.0200)):
    w, h = size
    box("door's frame", (w + 0.0026, 0.0018, h + 0.0013), (x, y, z + h / 2), WHITE())
    box("door", (w, 0.0022, h), (x, y + side * 0.0003, z + h / 2), material)
    box("gap", (0.0006, 0.0024, h), (x, y + side * 0.0004, z + h / 2), BLACK())


def canopy(length, near, far, height, material, posts, valance=WHITE):
    """Over the platform: a sheet on iron columns with brackets, and a fretted valance along its edge"""
    roof = box("canopy", (length, far - near, 0.0016), (0, (near + far) / 2, height + 0.003), material, 0, (-0.10, 0, 0))
    count = int(length / 0.0058)
    first = box("valance", (0.0036, 0.0008, 0.0052), (-length / 2 + 0.003, far - 0.0004, height - 0.0038), valance())
    modifier(first, "ARRAY", count=count, use_relative_offset=False, use_constant_offset=True, constant_offset_displace=(length / count, 0, 0))
    box("beam", (length, 0.0014, 0.0022), (0, far - 0.0006, height - 0.0002), valance())
    for x in posts:
        rod("column", (x, far - 0.006, DECK), (x, far - 0.006, height), 0.0015, GREEN(), 8, 0.0012)
        disc("base", (x, far - 0.006, DECK + 0.0012), 0.0024, 0.0024, GREEN(), "Z", 8)
        for s in (-1, 1): rod("bracket", (x, far - 0.006, height - 0.0095), (x + s * 0.0085, far - 0.006, height - 0.0004), 0.0007, GREEN(), 4)
    return roof


def furnish(xs=(-0.098, 0.098), seats=(-0.048, 0.048), y=0.040):
    for x in xs:
        rod("lamp post", (x, y + 0.008, DECK), (x, y + 0.008, DECK + 0.036), 0.0010, IRON(), 6)
        disc("lamp", (x, y + 0.008, DECK + 0.0385), 0.0026, 0.0046, LIT(), "Z", 8, 0.0008)
    for x in seats:
        box("seat", (0.0160, 0.0044, 0.0010), (x, y - 0.012, DECK + 0.0058), paint("planks", (0.62, 0.40, 0.26)))
        box("back", (0.0160, 0.0008, 0.0050), (x, y - 0.0144, DECK + 0.0092), paint("planks", (0.62, 0.40, 0.26)), 0, (0.15, 0, 0))
        for s in (-1, 1): box("leg", (0.0010, 0.0044, 0.0055), (x + s * 0.0065, y - 0.012, DECK + 0.0028), IRON())
    for x, size, tone in ((0.080, 0.0078, (0.66, 0.42, 0.26)), (0.0895, 0.0060, (0.44, 0.30, 0.22))): box("trunk", (size * 1.3, size, size * 0.8), (x, y + 0.004, DECK + size * 0.4), paint("planks", tone), 0.0005)


def clock(x, y, z, side, radius=0.0062):
    disc("clock's rim", (x, y, z), radius + 0.0011, 0.0022, BLACK(), "Y", 20)
    disc("clock", (x, y + side * 0.0003, z), radius, 0.0024, WHITE(), "Y", 20)
    box("hand", (0.0007, 0.0028, radius * 0.75), (x, y + side * 0.0004, z + radius * 0.3), BLACK())
    box("hand", (radius * 0.55, 0.0028, 0.0007), (x + radius * 0.24, y + side * 0.0004, z), BLACK())


def chimney(x, y, z, material):
    box("chimney", (0.0072, 0.0072, 0.022), (x, y, z), material, 0.0005)
    box("chimney's head", (0.0090, 0.0090, 0.0024), (x, y, z + 0.0100), material)
    for s in (-1, 1): disc("pot", (x + s * 0.0018, y, z + 0.0130), 0.0013, 0.0040, paint("plaster", (0.84, 0.50, 0.34)), "Z", 7)


@piece("halt")
def steam():
    """Brick with bands of stone: two wings, a gabled booking hall with a clock, chimneys, an awning on iron columns"""
    platform()
    for s in (-1, 1):
        box("wing", (0.050, 0.040, 0.040), (s * 0.045, 0, 0.020), BRICK())
        box("plinth", (0.0515, 0.0415, 0.005), (s * 0.045, 0, 0.0020), STONE(0.9), 0.0004)
        box("band", (0.0508, 0.0410, 0.0016), (s * 0.045, 0, 0.0385), STONE())
        gable("roof", (0.050, 0.040), (s * 0.045, 0, 0.040), 0.019, SLATE(), BRICK())
        chimney(s * 0.056, 0.006, 0.062, BRICK(0.9))
        for x in (0.033, 0.046, 0.059):
            for side in (-1, 1): window(s * x, side * 0.0202, 0.0235 + (0.004 if side > 0 else 0), side)
    box("hall", (0.040, 0.050, 0.050), (0, 0, 0.025), BRICK(1.06))
    box("plinth", (0.0415, 0.0515, 0.005), (0, 0, 0.0020), STONE(0.9), 0.0004)
    for z in (0.027, 0.0490): box("band", (0.0408, 0.0508, 0.0016), (0, 0, z), STONE())
    for sx in (-1, 1):
        for sy in (-1, 1):
            first = box("quoin", (0.0036, 0.0036, 0.0034), (sx * 0.0190, sy * 0.0240, 0.0080), STONE(1.04))
            modifier(first, "ARRAY", count=7, use_relative_offset=False, use_constant_offset=True, constant_offset_displace=(0, 0, 0.0062))
    gable("hall's roof", (0.040, 0.050), (0, 0, 0.050), 0.0235, SLATE(), BRICK(1.06), turned=True)
    for side in (-1, 1):
        clock(0, side * 0.0258, 0.0570, side)
        for x in (-0.0095, 0.0095): window(x, side * 0.0252, 0.0375, side, (0.0066, 0.0110), arched=True)
        door(0, side * 0.0252, side, paint("planks", (0.28, 0.40, 0.34)), DECK if side > 0 else 0.0015, (0.0110, 0.0130 if side > 0 else 0.0190))
    box("step", (0.018, 0.008, 0.0024), (0, -0.0290, 0.0006), STONE(), 0.0004)
    rod("finial", (0, -0.0300, 0.0735), (0, -0.0300, 0.0830), 0.0009, IRON(), 5, 0.0002)
    canopy(0.170, 0.021, 0.072, 0.0395, paint("sheet", (0.56, 0.66, 0.62)), (-0.075, -0.025, 0.025, 0.075))
    furnish((-0.110, 0.110))


@piece("Mediterranean/halt")
def southern():
    """Stucco with an arcade towards the track, a low tiled roof, shutters, and a small tower for the clock"""
    platform(surface=(0.92, 0.84, 0.74))
    body = box("house", (0.120, 0.042, 0.040), (0, 0, 0.020), STUCCO())
    box("plinth", (0.1215, 0.0435, 0.006), (0, 0, 0.0025), SAND(0.9))
    box("cornice", (0.1230, 0.0450, 0.0022), (0, 0, 0.0400), WHITE(), 0.0006)
    hipped("roof", (0.120, 0.042), (0, 0, 0.0412), 0.0135, TILE(), 0.005)
    for x in (-0.048, -0.030, 0.030, 0.048):
        window(x, -0.0212, 0.0245, -1, (0.0072, 0.0160))
        for s in (-1, 1): box("shutter", (0.0040, 0.0010, 0.0170), (x + s * 0.0068, -0.0214, 0.0245), paint("planks", (0.30, 0.52, 0.44)))
    # The arcade: one wall, out of which arches are cut
    wall = box("arcade", (0.128, 0.0050, 0.0260), (0, 0.0500, DECK + 0.0130), STUCCO())
    for i in range(6):
        x = -0.0525 + i * 0.021
        cut(wall, box("opening", (0.0150, 0.02, 0.0150), (x, 0.0500, DECK + 0.0060), STUCCO()))
        cut(wall, disc("arch", (x, 0.0500, DECK + 0.0135), 0.0075, 0.02, STUCCO(), "Y", 16))
    lean = box("arcade's roof", (0.134, 0.0345, 0.0020), (0, 0.0365, 0.0408), TILE(), 0, (-0.14, 0, 0))
    for x in (-0.040, 0.0, 0.040): door(x, 0.0212, 1, paint("planks", (0.30, 0.52, 0.44)), DECK, (0.0095, 0.0170))
    tower = box("tower", (0.026, 0.028, 0.068), (0, -0.0080, 0.034), STUCCO())
    for z in (0.044, 0.0675): box("tower's cornice", (0.0285, 0.0305, 0.0020), (0, -0.0080, z), WHITE(), 0.0005)
    hipped("tower's roof", (0.026, 0.028), (0, -0.0080, 0.0685), 0.0100, TILE(), 0.003)
    for side, y in ((-1, -0.0222), (1, 0.0062)): clock(0, y, 0.0565, side, 0.0056)
    door(0, -0.0222, -1, paint("planks", (0.42, 0.28, 0.20)), 0.0015, (0.0125, 0.0215))
    furnish((-0.110, 0.110), (-0.085, 0.085), 0.050)


@piece("EastAsia/halt")
def eastern():
    """A timber hall on a stone base, red columns with brackets, paper windows, a curled roof of grey tiles and a lower one over the platform"""
    platform(surface=(0.82, 0.80, 0.76))
    red, paper = paint("planks", (0.72, 0.26, 0.18)), paint("plaster", (0.98, 0.94, 0.84))
    box("base", (0.126, 0.050, 0.0120), (0, 0, 0.0055), STONE(0.82), 0.0006)
    box("hall", (0.108, 0.036, 0.0270), (0, 0, DECK + 0.0135), paper)
    for side in (-1, 1):
        for i in range(8):
            x = -0.0525 + i * 0.015
            rod("column", (x, side * 0.0190, DECK), (x, side * 0.0190, DECK + 0.0270), 0.0015, red, 8)
            box("bracket", (0.0062, 0.0050, 0.0016), (x, side * 0.0200, DECK + 0.0262), red)
            if i < 7:
                box("lattice", (0.0118, 0.0008, 0.0008), (x + 0.0075, side * 0.0184, DECK + 0.0095), red)
                box("lattice", (0.0118, 0.0008, 0.0008), (x + 0.0075, side * 0.0184, DECK + 0.0180), red)
                for k in (-1, 0, 1): box("lattice", (0.0006, 0.0008, 0.0170), (x + 0.0075 + k * 0.0032, side * 0.0184, DECK + 0.0138), red)
        box("beam", (0.112, 0.0026, 0.0026), (0, side * 0.0190, DECK + 0.0240), red)
    door(0, -0.0190, -1, red, DECK, (0.0110, 0.0180))
    hipped("roof", (0.112, 0.040), (0, 0, DECK + 0.0285), 0.0170, GREYTILE(), 0.011, 0.0050)
    hipped("upper roof", (0.050, 0.018), (0, 0, DECK + 0.0420), 0.0120, GREYTILE(), 0.007, 0.0040)
    clock(0, -0.0165, DECK + 0.0400, -1, 0.0045)
    roof = box("platform's roof", (0.166, 0.0480, 0.0022), (0, 0.0490, DECK + 0.0262), GREYTILE(), 0, (-0.13, 0, 0))
    for x in (-0.075, -0.045, -0.015, 0.015, 0.045, 0.075): rod("column", (x, 0.0660, DECK), (x, 0.0660, DECK + 0.0235), 0.0014, red, 8)
    box("beam", (0.160, 0.0022, 0.0024), (0, 0.0660, DECK + 0.0226), red)
    for s in (-1, 1): box("step", (0.024, 0.0055, 0.0055 - s * 0.0020), (0, -0.0300 - (s + 1) * 0.0024, 0.0012), STONE(0.8))
    furnish((-0.110, 0.110))


@piece("NearEast/halt")
def oriental():
    """Courses of pale and darker stone, pointed arches, battlements, a dome over the hall between two slender towers"""
    platform(surface=(0.94, 0.86, 0.72))
    body = box("house", (0.124, 0.042, 0.036), (0, 0, 0.018), SAND())
    for z in (0.007, 0.0145, 0.0220, 0.0295): box("course", (0.1246, 0.0426, 0.0030), (0, 0, z), SAND(0.80))
    first = box("battlement", (0.0042, 0.0022, 0.0042), (-0.0595, -0.0200, 0.0380), SAND(1.03))
    modifier(first, "ARRAY", count=17, use_relative_offset=False, use_constant_offset=True, constant_offset_displace=(0.00744, 0, 0))
    first = box("battlement", (0.0042, 0.0022, 0.0042), (-0.0595, 0.0200, 0.0380), SAND(1.03))
    modifier(first, "ARRAY", count=17, use_relative_offset=False, use_constant_offset=True, constant_offset_displace=(0.00744, 0, 0))
    box("flat roof", (0.120, 0.038, 0.0016), (0, 0, 0.0362), paint("flat", (0.94, 0.88, 0.76)))
    hall = box("hall", (0.040, 0.050, 0.050), (0, 0, 0.025), SAND(1.05))
    box("hall's cornice", (0.0430, 0.0530, 0.0024), (0, 0, 0.0505), SAND(0.84), 0.0006)
    disc("drum", (0, 0, 0.0545), 0.0165, 0.0070, SAND(0.95), "Z", 20)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=0.0172, location=(0, 0, 0.0580))
    dome = _keep("dome", paint("glazed", (0.34, 0.66, 0.68)))
    for v in dome.data.vertices: v.co.z = v.co.z * (1.12 if v.co.z > 0 else 0.2)
    rod("finial", (0, 0, 0.0765), (0, 0, 0.0860), 0.0009, paint("metal", (0.92, 0.74, 0.30), 0.3, 1), 6, 0.0003)
    def pointed(x, y, z, size, side, material):
        w, h = size
        box("opening", (w, 0.0016, h), (x, y, z + h / 2), material)
        for s in (-1, 1): disc("arch", (x + s * w * 0.18, y, z + h), w * 0.32, 0.0016, material, "Y", 14)
        disc("point", (x, y, z + h + w * 0.20), w * 0.20, 0.0016, material, "Y", 4)
    for side in (-1, 1):
        for x in (-0.050, -0.034, 0.034, 0.050):
            pointed(x, side * 0.0214, DECK if side > 0 else 0.010, (0.0098, 0.0130), side, SAND(0.70))
            pointed(x, side * 0.0218, DECK if side > 0 else 0.0105, (0.0074, 0.0125), side, GLASS())
        pointed(0, side * 0.0252, DECK if side > 0 else 0.0015, (0.0190, 0.0185 if side > 0 else 0.0265), side, SAND(0.72))
        pointed(0, side * 0.0256, DECK if side > 0 else 0.0015, (0.0140, 0.0170 if side > 0 else 0.0250), side, paint("planks", (0.34, 0.50, 0.50)))
        disc("tower", (side * 0.0235, -0.0225, 0.0330), 0.0046, 0.0660, SAND(1.02), "Z", 12)
        disc("tower's ring", (side * 0.0235, -0.0225, 0.0600), 0.0058, 0.0020, SAND(0.84), "Z", 12)
        rod("tower's cap", (side * 0.0235, -0.0225, 0.0660), (side * 0.0235, -0.0225, 0.0770), 0.0048, paint("glazed", (0.34, 0.66, 0.68)), 12, 0.0006)
    clock(0, 0.0258, 0.0450, 1, 0.0040)
    clock(0, -0.0258, 0.0450, -1, 0.0040)
    canopy(0.150, 0.021, 0.070, 0.0380, paint("sheet", (0.72, 0.74, 0.66)), (-0.066, -0.022, 0.022, 0.066))
    furnish((-0.110, 0.110))


@piece("halt@6")
def modern():
    """A vault of steel and glass over the platform, a glazed hall, signs and a screen"""
    steel, concrete, white = paint("metal", (0.72, 0.75, 0.78), 0.35, 1), paint("concrete", (0.92, 0.92, 0.90)), paint("plaster", (0.98, 0.98, 0.98))
    platform(0.290, (0.84, 0.85, 0.86), (0.98, 0.80, 0.18))
    box("hall", (0.134, 0.030, 0.0300), (0, -0.0040, 0.0150), GLASS())
    first = box("mullion", (0.0011, 0.0318, 0.0300), (-0.0660, -0.0040, 0.0150), white)
    modifier(first, "ARRAY", count=13, use_relative_offset=False, use_constant_offset=True, constant_offset_displace=(0.0110, 0, 0))
    for z in (0.0010, 0.0155, 0.0300): box("transom", (0.1350, 0.0316, 0.0014), (0, -0.0040, z), white)
    box("lift", (0.0200, 0.0320, 0.0540), (0.0790, -0.0040, 0.0270), concrete, 0.0008)
    box("lift's glass", (0.0110, 0.0330, 0.0440), (0.0790, -0.0040, 0.0290), GLASS())
    box("door", (0.0180, 0.0324, 0.0200), (0, -0.0040, 0.0105), paint("metal", (0.46, 0.62, 0.72), 0.2))
    # The vault: an arc drawn along the platform, and ribs under it
    def arc(name, x0, x1, grow, material, thick):
        form = bmesh.new()
        rows = []
        for x in (x0, x1):
            row = []
            for i in range(13):
                a = math.pi * (0.10 + 0.72 * i / 12)
                row.append(form.verts.new((x, 0.0240 + math.cos(a) * (0.0540 + grow), 0.0160 + math.sin(a) * (0.0400 + grow))))
            rows.append(row)
        for k in range(12): form.faces.new((rows[0][k], rows[0][k + 1], rows[1][k + 1], rows[1][k]))
        bmesh.ops.recalc_face_normals(form, faces=form.faces[:])
        mesh = bpy.data.meshes.new(name); form.to_mesh(mesh); form.free()
        thing = made(name, mesh, material)
        modifier(thing, "SOLIDIFY", thickness=thick, offset=0)
        return thing
    panes = 8
    for i in range(panes): arc("pane", -0.118 + i * 0.0295 + 0.0016, -0.118 + (i + 1) * 0.0295 - 0.0016, 0.0, white if i % 2 else paint("metal", (0.62, 0.76, 0.82), 0.15), 0.0012)
    for i in range(panes + 1):
        x = -0.118 + i * 0.0295
        arc("rib", x - 0.0011, x + 0.0011, 0.0004, steel, 0.0030)
    for x in (-0.118, -0.059, 0.0, 0.059, 0.118): rod("column", (x, 0.0680, DECK), (x, 0.0730, 0.0300), 0.0015, steel, 8)
    for x in (-0.040, 0.050):
        box("sign", (0.0240, 0.0010, 0.0060), (x, 0.0580, 0.0360), paint("plaster", (0.10, 0.28, 0.62)))
        for s in (-1, 1): rod("sign's rod", (x + s * 0.0090, 0.0580, 0.0385), (x + s * 0.0090, 0.0580, 0.0490), 0.0004, steel, 4)
        box("letters", (0.0170, 0.0014, 0.0016), (x, 0.0580, 0.0360), white)
    for x in (-0.085, -0.020, 0.030, 0.092):
        box("seat", (0.0180, 0.0042, 0.0010), (x, 0.0330, DECK + 0.0056), steel)
        box("leg", (0.0016, 0.0030, 0.0052), (x, 0.0330, DECK + 0.0026), steel)
    for x in (-0.138, 0.138):
        rod("lamp post", (x, 0.0500, DECK), (x, 0.0500, 0.0520), 0.0011, steel, 6)
        box("lamp", (0.0030, 0.0110, 0.0010), (x, 0.0530, 0.0520), LIT())
