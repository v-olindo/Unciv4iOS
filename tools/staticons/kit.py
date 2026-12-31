"""
What the stat icons are modelled with: shapes, materials, one light for all of them, and the camera.

The picture spans -1..1 to the right (x) and upwards (z). The viewer looks along +y, so what has a smaller y is in front.
"""
import re
from contextlib import contextmanager
from math import cos, pi, radians, sin

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

_stack = [Matrix()]
_materials = {}
# For a relief of one metal: what [mat] gives whatever it is asked for
everything_of = None


def reset(size=512, samples=32, threads=0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _materials.clear()
    _stack[:] = [Matrix()]
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.seed = 7
    scene.cycles.max_bounces = 6
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    if threads:
        scene.render.threads_mode = "FIXED"
        scene.render.threads = threads
    camera = bpy.data.cameras.new("camera")
    camera.type = "ORTHO"
    camera.ortho_scale = 2.8
    eye = bpy.data.objects.new("camera", camera)
    eye.location, eye.rotation_euler = (0, -8, 0), (pi / 2, 0, 0)
    scene.collection.objects.link(eye)
    scene.camera = eye
    _light(scene)


def _light(scene):
    """Warm from the upper left, as on the map's pictograms, cool from the lower right, and a hard rim from behind"""
    def area(at, size, power, color):
        data = bpy.data.lights.new("light", "AREA")
        data.size, data.energy, data.color = size, power, color
        lamp = bpy.data.objects.new("light", data)
        lamp.location = at
        lamp.rotation_euler = (-Vector(at)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lamp)
    area((-3.2, -4.2, 4.2), 2.2, 420, (1.0, 0.95, 0.86))
    area((3.6, -3.2, -1.6), 3.0, 70, (0.62, 0.82, 1.0))
    area((2.6, 3.2, 3.4), 1.6, 420, (1.0, 0.97, 0.92))
    area((-3.4, 2.4, -0.4), 1.6, 120, (0.75, 0.9, 1.0))
    # What metal mirrors: a dark floor, a horizon and a bright sky
    world = scene.world = bpy.data.worlds.new("world")
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    where = nodes.new("ShaderNodeTexCoord")
    apart = nodes.new("ShaderNodeSeparateXYZ")
    ramp = nodes.new("ShaderNodeValToRGB")
    scale = nodes.new("ShaderNodeMapRange")
    scale.inputs["From Min"].default_value = -1
    links.new(where.outputs["Generated"], apart.inputs[0])
    links.new(apart.outputs["Z"], scale.inputs["Value"])
    links.new(scale.outputs["Result"], ramp.inputs[0])
    stops = [(0.0, (0.10, 0.08, 0.07)), (0.42, (0.20, 0.17, 0.15)), (0.50, (0.55, 0.52, 0.48)), (0.60, (0.42, 0.46, 0.50)), (0.80, (1.0, 0.98, 0.94)), (1.0, (0.7, 0.8, 0.9))]
    elements = ramp.color_ramp.elements
    while len(elements) < len(stops):
        elements.new(0.5)
    for element, (at, color) in zip(elements, stops):
        element.position, element.color = at, (*color, 1)
    background = next(it for it in nodes if it.type == "BACKGROUND")
    links.new(ramp.outputs[0], background.inputs[0])
    background.inputs[1].default_value = 0.75


# Materials

def rgb(text):
    """Of a colour as written in a style sheet, in the linear light the renderer counts in"""
    parts = [int(text[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts)


def mat(color, metal=0.0, rough=0.4, coat=0.0, glow=0.0, soft=0.0, alpha=1.0, dark=None):
    """@param dark a second colour the lower part fades into"""
    if everything_of:
        color, metal, rough, coat, glow, soft, alpha, dark = everything_of
    key = (color, metal, rough, coat, glow, soft, alpha, dark)
    if key in _materials:
        return _materials[key]
    m = bpy.data.materials.new(str(len(_materials)))
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    b = nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb(color), 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.08
    b.inputs["Alpha"].default_value = alpha
    b.inputs["Emission Color"].default_value = (*rgb(color), 1)
    b.inputs["Emission Strength"].default_value = glow
    if soft:
        b.inputs["Subsurface Weight"].default_value = soft
        b.inputs["Subsurface Radius"].default_value = (0.3, 0.2, 0.15)
        b.inputs["Subsurface Scale"].default_value = 0.3
    if dark:
        where, apart, ramp = nodes.new("ShaderNodeNewGeometry"), nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeValToRGB")
        scale = nodes.new("ShaderNodeMapRange")
        scale.inputs["From Min"].default_value, scale.inputs["From Max"].default_value = -0.9, 0.9
        links.new(where.outputs["Position"], apart.inputs[0])
        links.new(apart.outputs["Z"], scale.inputs["Value"])
        links.new(scale.outputs["Result"], ramp.inputs[0])
        ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*rgb(dark), 1), (*rgb(color), 1)
        links.new(ramp.outputs[0], b.inputs["Base Color"])
        links.new(ramp.outputs[0], b.inputs["Emission Color"])
    _materials[key] = m
    return m


def glass(tint="#cfe9ff", strength=0.10):
    """Clear in the middle, bright towards the edge. Real refraction would show the light rig instead of the game behind it."""
    if everything_of:
        return mat("")
    key = ("glass", tint, strength)
    if key not in _materials:
        m = bpy.data.materials.new("glass")
        m.use_nodes = True
        nodes, links = m.node_tree.nodes, m.node_tree.links
        nodes.clear()
        out, mix = nodes.new("ShaderNodeOutputMaterial"), nodes.new("ShaderNodeMixShader")
        clear, shine = nodes.new("ShaderNodeBsdfTransparent"), nodes.new("ShaderNodeBsdfPrincipled")
        shine.inputs["Base Color"].default_value = (*rgb(tint), 1)
        shine.inputs["Roughness"].default_value = 0.06
        shine.inputs["Emission Color"].default_value = (*rgb(tint), 1)
        shine.inputs["Emission Strength"].default_value = 0.35
        facing, ramp = nodes.new("ShaderNodeLayerWeight"), nodes.new("ShaderNodeMapRange")
        ramp.inputs["From Min"].default_value = 0.35
        facing.inputs[0].default_value = 0.35
        ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = strength, 0.95
        links.new(facing.outputs["Facing"], ramp.inputs["Value"])
        links.new(ramp.outputs["Result"], mix.inputs[0])
        links.new(clear.outputs[0], mix.inputs[1])
        links.new(shine.outputs[0], mix.inputs[2])
        links.new(mix.outputs[0], out.inputs[0])
        _materials[key] = m
    return _materials[key]


gold = lambda: mat("#ffc23c", 1.0, 0.24)
brass = lambda: mat("#dba648", 1.0, 0.26)
steel = lambda: mat("#cfd6dc", 1.0, 0.24)
iron = lambda: mat("#6f7a84", 1.0, 0.34)
wood = lambda: mat("#a8642f", 0, 0.45, 0.4)
ivory = lambda: mat("#fff3da", 0, 0.38, 0.5, soft=0.15)
ink = lambda: mat("#140f10", 0, 0.8)


# Placing

@contextmanager
def at(x=0.0, y=0.0, z=0.0, rx=0.0, ry=0.0, rz=0.0, scale=1.0):
    """What is made inside sits at x, y, z, turned by degrees: rx tips it towards the viewer, ry turns it like the hand of a clock, rz around its height"""
    _stack.append(_stack[-1] @ Matrix.Translation((x, y, z)) @ Euler((radians(rx), radians(ry), radians(rz))).to_matrix().to_4x4() @ Matrix.Scale(scale, 4))
    try:
        yield
    finally:
        _stack.pop()


def _add(data, material, local=None):
    o = bpy.data.objects.new("part", data)
    bpy.context.scene.collection.objects.link(o)
    o.matrix_world = _stack[-1] @ (local or Matrix())
    data.materials.append(material)
    return o


def _mesh(vertices, faces, material, smooth=True, sharp=None, local=None):
    data = bpy.data.meshes.new("part")
    data.from_pydata([tuple(map(float, v)) for v in vertices], [], [tuple(map(int, f)) for f in faces])
    data.validate()
    if smooth:
        data.shade_smooth()
        if sharp:
            data.set_sharp_from_angle(angle=radians(sharp))
    return _add(data, material, local)


# Shapes

def lathe(profile, material, segments=96, wave=None, sharp=35):
    """@param profile (radius, height) from the bottom up. @param wave (count, depth, radius from which on) for a milled edge"""
    vertices, faces, n = [], [], len(profile)
    for i in range(segments):
        a = 2 * pi * i / segments
        for r, z in profile:
            if wave and r >= wave[2]:
                r -= wave[1] * (0.5 + 0.5 * cos(a * wave[0]))
            vertices.append((r * cos(a), r * sin(a), z))
    for i in range(segments):
        j = (i + 1) % segments
        for k in range(n - 1):
            faces.append((i * n + k, j * n + k, j * n + k + 1, i * n + k + 1))
    faces.append([i * n for i in reversed(range(segments))])
    faces.append([i * n + n - 1 for i in range(segments)])
    return _mesh(vertices, faces, material, sharp=sharp)


def rounded(profile, steps=5):
    """The same profile without corners"""
    p = [profile[0]] + list(profile) + [profile[-1]]
    points = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(steps):
            t = i / steps
            points.append(tuple(0.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in (0, 1)))
    return [(max(r, 0.0), z) for r, z in points + [profile[-1]]]


def ball(material, r=1.0, x=0.0, y=0.0, z=0.0, sx=1.0, sy=1.0, sz=1.0):
    n, m = 48, 24
    vertices = [(sx * r * sin(pi * j / m) * cos(2 * pi * i / n) + x, sy * r * sin(pi * j / m) * sin(2 * pi * i / n) + y, sz * r * cos(pi * j / m) + z) for j in range(m + 1) for i in range(n)]
    faces = [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for j in range(m) for i in range(n)]
    return _mesh(vertices, faces, material)


def box(material, w, d, h, x=0.0, y=0.0, z=0.0, bevel=0.03, top=1.0):
    """@param top width and depth of the upper side in those of the lower"""
    v = [(x + sx * w / 2 * k, y + sy * d / 2 * k, z + sz * h / 2) for sz, k in ((-1, 1), (1, top)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    o = _mesh(v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], material, smooth=False)
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL")
        b.width, b.segments = bevel, 4
        o.data.shade_smooth()
        o.data.set_sharp_from_angle(angle=radians(180))
        o.modifiers.new("normals", "WEIGHTED_NORMAL")
    return o


def tube(points, r, material, closed=False, smooth=True):
    """@param points (x, y, z) or (x, y, z, thickness)"""
    curve = bpy.data.curves.new("part", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth, curve.bevel_resolution, curve.resolution_u, curve.use_fill_caps = r, 6, 16, True
    spline = curve.splines.new("BEZIER" if smooth else "POLY")
    target = spline.bezier_points if smooth else spline.points
    target.add(len(points) - 1)
    for p, q in zip(target, points):
        p.co = q[:3] if smooth else (*q[:3], 1)
        p.radius = q[3] if len(q) > 3 else 1
        if smooth:
            p.handle_left_type = p.handle_right_type = "AUTO"
    spline.use_cyclic_u = closed
    return _add(curve, material)


def ring(material, r, thick, x=0.0, y=0.0, z=0.0):
    """Facing the viewer"""
    return tube([(x + r * cos(2 * pi * i / 24), y, z + r * sin(2 * pi * i / 24)) for i in range(24)], thick, material, closed=True)


def outline(d, steps=14):
    """Points of a path as in SVG (M L C Q Z, absolute), but with the y axis upwards. One list per closed part"""
    parts, points = [], []
    tokens = re.findall(r"[MLCQZ]|-?[\d.]+", d)
    i, last = 0, "M"
    def number():
        nonlocal i
        i += 1
        return float(tokens[i - 1])
    while i < len(tokens):
        if tokens[i].isalpha():
            last = tokens[i]
            i += 1
        if last == "Z":
            parts.append(points)
            points = []
        elif last in "ML":
            points.append((number(), number()))
        else:
            p = [points[-1]] + [(number(), number()) for _ in range(3 if last == "C" else 2)]
            for s in range(1, steps + 1):
                t = s / steps
                weights = ((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3) if last == "C" else ((1 - t) ** 2, 2 * t * (1 - t), t * t)
                points.append(tuple(sum(w * q[k] for w, q in zip(weights, p)) for k in (0, 1)))
    if points:
        parts.append(points)
    return [[p for k, p in enumerate(part) if abs(p[0] - part[k - 1][0]) + abs(p[1] - part[k - 1][1]) > 1e-4] for part in parts]


def shape(d, material, depth=0.12, bevel=0.03, y=0.0):
    """Cut from a plate, with round edges. @param d an outline as text or lists of points, parts inside others are holes"""
    curve = bpy.data.curves.new("part", "CURVE")
    curve.dimensions, curve.fill_mode = "2D", "BOTH"
    curve.extrude, curve.bevel_depth, curve.bevel_resolution, curve.offset = max(depth / 2 - bevel, 0), bevel, 4, -bevel
    for part in outline(d) if isinstance(d, str) else d:
        spline = curve.splines.new("POLY")
        spline.points.add(len(part) - 1)
        for p, (px, pz) in zip(spline.points, part):
            p.co = (px, pz, 0, 1)
        spline.use_cyclic_u = True
    return _add(curve, material, Matrix.Translation((0, y, 0)) @ Matrix.Rotation(pi / 2, 4, "X"))


def puff(d, material, height=0.25, round_=0.3, y=0.0, relief=None, grid=0.028, back=0.05, power=2.0):
    """Like a cushion or a face: swells towards the viewer from its outline.
    @param round_ how far from the edge it has its full height. @param relief height to add at arrays x, z"""
    parts = outline(d) if isinstance(d, str) else d
    dense = []
    for part in parts:
        points = []
        for a, b in zip(part, part[1:] + part[:1]):
            n = max(1, int(np.hypot(b[0] - a[0], b[1] - a[1]) / grid))
            points += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]
        dense.append(points)
    segments = np.array([(*a, *b) for part in dense for a, b in zip(part, part[1:] + part[:1])])
    everything = np.array([p for part in dense for p in part])
    low, high = everything.min(0), everything.max(0)
    gx, gz = np.meshgrid(np.arange(low[0], high[0], grid), np.arange(low[1], high[1], grid))
    gx = gx + (np.arange(gx.shape[0]) % 2)[:, None] * grid / 2
    inside = np.stack([gx.ravel(), gz.ravel()], 1)

    def distance(p):
        a, b = segments[:, :2], segments[:, 2:]
        ab = b - a
        t = np.clip(((p[:, None] - a) * ab).sum(2) / np.maximum((ab ** 2).sum(1), 1e-12), 0, 1)
        return np.sqrt((((a + t[..., None] * ab) - p[:, None]) ** 2).sum(2)).min(1)
    inside = inside[distance(inside) > grid * 0.45]
    vertices = [Vector(p) for part in dense for p in part] + [Vector(p) for p in inside]
    edges, first = [], 0
    for part in dense:
        edges += [(first + k, first + (k + 1) % len(part)) for k in range(len(part))]
        first += len(part)
    flat, _, faces, *_ = delaunay_2d_cdt(vertices, edges, [], 0, 1e-5)
    flat = np.array([tuple(p) for p in flat])
    # Only what lies within an odd number of outlines
    middle = np.array([flat[list(f)].mean(0) for f in faces])
    a, b = segments[:, :2], segments[:, 2:]
    crosses = (a[:, 1] > middle[:, None, 1]) != (b[:, 1] > middle[:, None, 1])
    with np.errstate(divide="ignore", invalid="ignore"):
        crosses &= middle[:, None, 0] < (b[:, 0] - a[:, 0]) * (middle[:, None, 1] - a[:, 1]) / (b[:, 1] - a[:, 1]) + a[:, 0]
    faces = [f for f, n in zip(faces, crosses.sum(1)) if n % 2]
    near = np.clip(distance(flat) / round_, 0, 1)
    up = height * (1 - (1 - near) ** power) ** (1 / power)
    # Round off the ridges along the middle, where two edges are equally far
    ends = np.array([e for f in faces for e in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0]))])
    count = np.bincount(ends.ravel(), minlength=len(flat))
    for _ in range(int(round_ / grid * 1.5)):
        around = np.bincount(ends[:, 0], up[ends[:, 1]], len(flat)) + np.bincount(ends[:, 1], up[ends[:, 0]], len(flat))
        up = np.where(near > 0.02, 0.5 * up + 0.5 * around / np.maximum(count, 1), 0)
    if relief:
        up = up + relief(flat[:, 0], flat[:, 1]) * np.clip(near * 3, 0, 1)
    points = [(px, y - h, pz) for (px, pz), h in zip(flat, up)]
    o = _mesh(points, faces, material)
    # Facing the viewer
    if o.data.polygons and sum(p.normal.y * p.area for p in o.data.polygons) > 0:
        o.data.flip_normals()
    s = o.modifiers.new("thick", "SOLIDIFY")
    s.thickness, s.offset = back, -1
    return o


def bump(x0, z0, sx, sz, height, turn=0.0):
    """A soft hill, for the relief of a [puff]"""
    c, s = cos(radians(turn)), sin(radians(turn))
    return lambda x, z: height * np.exp(-(((x - x0) * c + (z - z0) * s) / sx) ** 2 - ((-(x - x0) * s + (z - z0) * c) / sz) ** 2)


def total(*hills):
    return lambda x, z: sum(h(x, z) for h in hills)


def leaf(material, x, z, angle, length=0.3, width=0.12, y=0.0, vein=0.02):
    """From its stem at x, z outwards. 0 points up, 90 to the right"""
    l, w = length, width / 2
    with at(x, y, z, ry=angle):
        puff(f"M0 0 C{w*1.5} {l*.25} {w*1.3} {l*.7} 0 {l} C{-w*1.3} {l*.7} {-w*1.5} {l*.25} 0 0Z", material, 0.05, w * 0.9,
             relief=lambda px, pz: -vein * np.exp(-(px / (w * 0.22)) ** 2), grid=min(0.028, w / 4), back=0.015)


def star(n, outer, inner, turn=0.0):
    return [[(r * sin(pi * i / n + turn), r * cos(pi * i / n + turn)) for i in range(2 * n) for r in [outer if i % 2 == 0 else inner]]]


def circle(r, x=0.0, z=0.0, n=64):
    return [(x + r * cos(2 * pi * i / n), z + r * sin(2 * pi * i / n)) for i in range(n)]


def gear(teeth, outer, inner, hole, tooth=0.5):
    points, step = [], 2 * pi / teeth
    for i in range(teeth):
        a = i * step
        for r, k in ((inner, -0.5), (inner, -tooth * 0.62), (outer, -tooth * 0.42), (outer, tooth * 0.42), (inner, tooth * 0.62)):
            points.append((r * sin(a + k * step), r * cos(a + k * step)))
    return [points] + ([list(reversed(circle(hole)))] if hole else [])


def render(path):
    scene = bpy.context.scene
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
