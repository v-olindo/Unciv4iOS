#!/usr/bin/env python3
"""Models trees leaf by leaf and photographs them as the 3D map shows them: from the south and above, in its sun. All of it is made here.

    pip install bpy numpy Pillow opencv-python-headless shapely mapbox_earcut
    python3 tools/terrain3d/make_trees.py [folder for a preview]      takes some minutes

With --only 28,31 other pictures than these stay as they are. With --outlines, only the outlines are made anew, from the picture that is there.

android/assets/Terrain3D/Trees.png, 8 x 4 pictures of 128 x 128, see CELLS (PropBuilder.kt counts on the order), and TreePictures.kt with their sizes:
    red    light on it, for a surface of middling brightness
    green  how much of the place is covered
    blue   0 wood, 0.2 fruit and flowers (only in the last two pictures), 0.4 to 1 leaves: the higher, the more they look up to the sky (snow lies there)
    alpha  stone, a pattern that repeats after half the width and the whole height, for rocks. Has nothing to do with the trees.
The map tints them, so each stands for trees of many kinds.
"""
import math
import os
import re
import sys
import tempfile
import cv2
import mapbox_earcut
import numpy as np
from PIL import Image
from shapely.geometry import MultiPolygon, Polygon
if "--outlines" not in sys.argv:
    import bpy
    from mathutils import Matrix, Vector
from make_textures import cells, fractal, shifted, spread
import make_textures

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "android", "assets", "Terrain3D")
CODE = os.path.join(os.path.dirname(__file__), "..", "..", "core", "src", "com", "unciv", "ui", "screens", "worldscreen", "worldmap", "map3d", "TreePictures.kt")
CELL = 128
MOST_CORNERS = 11
FINE = 3
PITCH = 53            # degrees the player looks down, usually
# As in ShadowCasters, in Blender's axes: x right, y away from the player, z up
SUN = (-0.735, 0.224, 0.640)
SIZE = 512
rng = np.random.default_rng(3)


def broken(size, count, warp):
    """Stone broken along flat faces: each piece leans its own way, so each has its own light. Returns light and how near the next crack is."""
    y, x = np.mgrid[0:size, 0:size] / size
    near, second, value = cells(size, count, 1.0)
    lean = np.cos(value * 40.0) * 0.5 + np.sin(value * 91.0) * 0.5
    return shifted(0.5 + 0.42 * lean, warp[0], warp[1]), shifted(np.clip((second - near) * 4.0, 0, 1), warp[0], warp[1])


def stone():
    warp = [(fractal(SIZE, 6, 4) - 0.5) * 34 for _ in range(2)]
    large, crackA = broken(SIZE, 9, warp)
    small, crackB = broken(SIZE, 23, warp)
    grain = fractal(SIZE, 32, 4, 0.7)
    value = 0.42 * large + 0.26 * small + 0.32 * grain
    return spread(value) * (0.45 + 0.55 * crackA ** 0.6) * (0.75 + 0.25 * crackB ** 0.6)


class Builder:
    """Collects faces with a colour each: r brightness of the material, g 1 for leaves, 2 for fruit and flowers"""
    def __init__(self):
        self.points, self.faces, self.colors = [], [], []

    def face(self, corners, shade, leaf):
        first = len(self.points)
        self.points.extend(corners)
        self.faces.append(tuple(range(first, first + len(corners))))
        self.colors.append((shade, leaf))

    def limb(self, a, b, ra, rb, sides=6, shade=0.55):
        a, b = Vector(a), Vector(b)
        axis = (b - a).normalized()
        u = axis.orthogonal().normalized()
        v = axis.cross(u)
        for i in range(sides):
            s, t = 2 * math.pi * i / sides, 2 * math.pi * (i + 1) / sides
            d, e = u * math.cos(s) + v * math.sin(s), u * math.cos(t) + v * math.sin(t)
            self.face([a + d * ra, a + e * ra, b + e * rb, b + d * rb], shade, 0)

    def leaf(self, at, out, up, long, wide, shade):
        """Folded along its middle, pointing [out]"""
        out, at = Vector(out).normalized(), Vector(at)
        side = out.cross(Vector(up))
        side = side.normalized() if side.length > 0.01 else out.orthogonal().normalized()
        over = side.cross(out)
        middle, tip = at + out * long * 0.5 + over * wide * 0.12, at + out * long - over * long * 0.12
        self.face([at, middle + side * wide / 2 - over * wide * 0.15, tip, middle], shade, 1)
        self.face([at, middle, tip, middle - side * wide / 2 - over * wide * 0.15], shade, 1)


def ball():
    v = rng.normal(size=3)
    return Vector(v / np.linalg.norm(v))


def bunch(tree, centre, radius, count, size, droop=0.1, flat=0.8):
    """Leaves all around a bough's end, thickest at its outside"""
    shade = rng.uniform(0.62, 0.86)
    for _ in range(count):
        d = ball()
        r = radius * rng.uniform(0.55, 1.08)
        at = Vector(centre) + Vector((d.x * r, d.y * r, d.z * r * flat))
        out = d + ball() * 0.65 + Vector((0, 0, -droop))
        tree.leaf(at, out, (d + ball() * 0.4), size * rng.uniform(0.75, 1.3), size * rng.uniform(0.5, 0.75), shade * rng.uniform(0.80, 1.18))


def boughs(tree, trunk, height, width, crown, bunches, leaves, size, profile, radius=0.17):
    """A tree whose boughs end in bunches of leaves on the outside of a crown. profile: width by height, 0 to 1"""
    fork = Vector((rng.uniform(-0.03, 0.03), 0, trunk))
    tree.limb((0, 0, 0), fork, 0.040 * height + 0.008, 0.028 * height + 0.004)
    for i in range(bunches):
        t = (i + 0.5) / bunches
        t = min(1.0, max(0.0, t + rng.uniform(-0.06, 0.06)))
        turn = i * 2.39996 + rng.uniform(-0.5, 0.5)
        r = profile(t) * width / 2 * rng.uniform(0.62, 1.05)
        end = Vector((math.cos(turn) * r, math.sin(turn) * r, crown + (height - crown) * t * 0.94))
        start = fork.lerp(Vector((0, 0, height * 0.8)), max(0, t - 0.25))
        elbow = start.lerp(end, 0.55) + Vector((0, 0, 0.03))
        tree.limb(start, elbow, 0.014, 0.009, 4)
        tree.limb(elbow, end, 0.009, 0.004, 4)
        bunch(tree, end, radius * rng.uniform(0.75, 1.25) * (1.1 - 0.35 * t), leaves, size)


def broadleaf(kind):
    tree = Builder()
    crowns = [
        (0.95, 0.86, lambda t: math.sin(math.pi * (0.16 + 0.76 * t)) ** 0.7, 21),   # round
        (0.80, 1.00, lambda t: math.sin(math.pi * (0.22 + 0.74 * t)) ** 0.6, 23),   # spreading
        (1.05, 0.74, lambda t: math.sin(math.pi * (0.12 + 0.80 * t)) ** 0.8, 20),   # tall
        (0.90, 0.90, lambda t: (0.95 - 0.35 * t) * (0.75 + 0.35 * math.sin(t * 17)), 18),  # loose, in storeys
        (0.86, 0.94, lambda t: math.sin(math.pi * (0.30 + 0.66 * t)) ** 0.8, 22),
        (0.98, 0.80, lambda t: math.sin(math.pi * (0.10 + 0.74 * t)) ** 0.7, 16),   # open, much of its wood is seen
    ]
    height, width, profile, count = crowns[kind % 6]
    boughs(tree, 0.20, height, width * 0.90, 0.28, count, 150, 0.047, profile, 0.165)
    return tree


def giant(kind):
    """Bare trunk, wide crown in several masses, high up"""
    tree = Builder()
    tree.limb((0, 0, 0), (0.02, 0, 0.62), 0.045, 0.030)
    for i in range(5 + kind):
        turn = i * 2 * math.pi / (5 + kind) + kind
        r = rng.uniform(0.20, 0.32)
        centre = Vector((math.cos(turn) * r, math.sin(turn) * r, rng.uniform(0.66, 0.84)))
        tree.limb((0.01, 0, 0.45), centre, 0.022, 0.010, 5)
        for _ in range(7):
            d = ball()
            bunch(tree, centre + Vector((d.x, d.y, abs(d.z) * 0.6)) * 0.13, 0.115, 95, 0.050)
    for _ in range(7):
        d = ball()
        bunch(tree, Vector((d.x * 0.15, d.y * 0.15, 0.90 + d.z * 0.05)), 0.12, 95, 0.050)
    return tree


def lone(kind):
    """Old, standing by itself: thick forked trunk, boughs down to the ground on all sides"""
    tree = Builder()
    tree.limb((0, 0, 0), (0, 0, 0.26), 0.060, 0.045, 8)
    for i in range(6):
        turn = i * 1.05 + kind
        r = rng.uniform(0.24, 0.34)
        centre = Vector((math.cos(turn) * r, math.sin(turn) * r, rng.uniform(0.40, 0.58)))
        tree.limb((0, 0, 0.22), centre, 0.030, 0.012, 5)
        for _ in range(6):
            d = ball()
            bunch(tree, centre + Vector((d.x, d.y, d.z * 0.7)) * 0.12, 0.12, 95, 0.050)
    for _ in range(11):
        d = ball()
        bunch(tree, Vector((d.x * 0.17, d.y * 0.17, 0.74 + d.z * 0.10)), 0.12, 95, 0.050)
    return tree


def poplar(kind):
    tree = Builder()
    boughs(tree, 0.12, 1.30, 0.40 + 0.06 * kind, 0.14, 30, 85, 0.048, lambda t: math.sin(math.pi * (0.16 + 0.80 * t)) ** 0.8, 0.095)
    return tree


def conifer(kind):
    """Whorls of branches, each a rib with twigs of needles hanging from both sides"""
    tree = Builder()
    height = (1.20, 1.12, 1.28, 1.05)[kind]
    width = (0.64, 0.78, 0.52, 0.66)[kind]
    tree.limb((0, 0, 0), (0, 0, height * 0.97), 0.030, 0.004)
    whorls = (13, 11, 15, 10)[kind]
    for w in range(whorls):
        t = w / (whorls - 1)
        z = height * (0.10 + 0.86 * t)
        reach = width / 2 * (1 - t) ** 0.85 * rng.uniform(0.88, 1.12) + 0.03
        ribs = max(5, int(10 - 5 * t))
        for i in range(ribs):
            turn = 2 * math.pi * i / ribs + w * 1.3 + rng.uniform(-0.15, 0.15)
            r = reach * rng.uniform(0.78, 1.10)
            out = Vector((math.cos(turn), math.sin(turn), 0))
            side = Vector((-out.y, out.x, 0))
            shade = rng.uniform(0.60, 0.84)
            steps = max(3, int(r / 0.022))
            for k in range(steps):
                s = (k + 0.6) / steps
                at = Vector((0, 0, z)) + out * r * s + Vector((0, 0, -0.24 * r * s + 0.10 * r * s * s))
                long = 0.078 * (1.15 - 0.6 * s)
                for sign in (-1, 1, 0):
                    d = out * (0.8 if sign else 0.4) + side * sign * 0.75 + Vector((0, 0, -0.42 + 0.2 * rng.random()))
                    tree.leaf(at, d + ball() * 0.18, (0, 0, 1), long * rng.uniform(0.8, 1.25), 0.026, shade * rng.uniform(0.82, 1.16) * (0.80 + 0.35 * s))
    return tree


def palm(kind):
    tree = Builder()
    bend = (0.10, -0.12, 0.05, -0.04)[kind]
    top = 0.86
    before = Vector((0, 0, 0))
    for k in range(1, 9):
        s = k / 8
        at = Vector((bend * s * s, 0, top * s))
        tree.limb(before, at, 0.030 - 0.012 * s + 0.004 * (k % 2), 0.028 - 0.012 * s, 7, 0.62)
        before = at
    fronds = (15, 13, 17, 12)[kind]
    for i in range(fronds):
        turn = i * 2.39996
        old = i / fronds       # the outer ones hang
        reach = rng.uniform(0.40, 0.50)
        rise = 0.80 - 0.90 * old
        out = Vector((math.cos(turn), math.sin(turn), 0))
        side = Vector((-out.y, out.x, 0))
        shade = rng.uniform(0.66, 0.92) * (1.05 - 0.25 * old)
        last = before
        steps = 17
        for k in range(1, steps + 1):
            s = k / steps
            at = before + out * reach * (s - 0.13 * s * s) + Vector((0, 0, reach * (rise * s - 0.78 * s * s)))
            tree.limb(last, at, 0.005, 0.004, 3, 0.7)
            along = (at - last).normalized()
            last = at
            long = 0.135 * math.sin(math.pi * (0.12 + 0.82 * s)) + 0.02
            for sign in (-1, 1):
                d = side * sign + along * 0.65 + Vector((0, 0, -0.42))
                tree.leaf(at, d, (0, 0, 1), long * rng.uniform(0.9, 1.1), 0.020, shade * rng.uniform(0.86, 1.14))
    return tree


def acacia(kind):
    """Flat layers on slanting boughs"""
    tree = Builder()
    tree.limb((0, 0, 0), (0.03, 0, 0.24), 0.040, 0.030)
    for i in range(7 + kind):
        turn = i * 2.4 + kind
        r = rng.uniform(0.16, 0.36)
        z = rng.uniform(0.50, 0.70)
        centre = Vector((math.cos(turn) * r, math.sin(turn) * r, z))
        tree.limb((0.03, 0, 0.22), centre, 0.020, 0.007, 5)
        for _ in range(8):
            a, q = rng.uniform(0, 6.28), rng.uniform(0, 0.17)
            bunch(tree, centre + Vector((math.cos(a) * q, math.sin(a) * q, rng.uniform(0, 0.03))), 0.070, 60, 0.036, flat=0.45)
    return tree


def umbrella(kind):
    tree = Builder()
    tree.limb((0, 0, 0), (0.04, 0, 0.60), 0.034, 0.022)
    for i in range(24):
        a, q = i * 2.4, 0.38 * math.sqrt((i + 0.5) / 24)
        centre = Vector((0.04 + math.cos(a) * q, math.sin(a) * q, 0.84 - 0.75 * q * q + rng.uniform(-0.02, 0.02)))
        tree.limb((0.04, 0, 0.56), centre, 0.012, 0.004, 4)
        bunch(tree, centre, 0.10, 95, 0.038, flat=0.6)
    return tree


def bush(kind):
    tree = Builder()
    for i in range((9, 7, 12)[kind]):
        d = ball()
        spread = (0.20, 0.17, 0.27)[kind]
        centre = Vector((d.x * spread * 1.2, d.y * spread, 0.16 + abs(d.z) * (0.20, 0.30, 0.13)[kind]))
        tree.limb((0, 0, 0), centre, 0.012, 0.005, 4)
        bunch(tree, centre, 0.15, 95, 0.075)
    return tree


def grass(kind):
    """A clump of blades, bending outwards; the second kind with ears"""
    tree = Builder()
    for i in range((150, 120)[kind]):
        turn, away = rng.uniform(0, 6.28), 0.30 * math.sqrt(rng.random())
        foot = Vector((math.cos(turn) * away, math.sin(turn) * away * 0.8, 0))
        tall = rng.uniform(0.34, 0.80) * (1.1 - away)
        lean = Vector((math.cos(turn), math.sin(turn), 0)) * rng.uniform(0.05, 0.35) + ball() * 0.10
        side = Vector((1, rng.uniform(-0.6, 0.6), 0)).normalized() * rng.uniform(0.012, 0.022)
        shade = rng.uniform(0.55, 0.92)
        last, half = foot, side
        for k in range(1, 5):
            t = k / 4
            at = foot + Vector((lean.x * t * t, lean.y * t * t, tall * t * (1 - 0.18 * t)))
            now = side * (1 - t) ** 0.6 if k < 4 else side * 0.05
            tree.face([last - half, last + half, at + now, at - now], shade * (0.55 + 0.5 * t), 1)
            last, half = at, now
        if kind == 1 and rng.random() < 0.45:
            for k in range(7):
                tree.leaf(last + Vector((0, 0, 0.016 * k - 0.03)), ball() * 0.6 + Vector((0, 0, 1)), (1, 0, 0), 0.045, 0.018, 1.1)
    return tree


def bead(tree, at, size, shade):
    """Round enough for what is two pixels wide"""
    at = Vector(at)
    ring = [Vector((math.cos(a) * size, math.sin(a) * size, 0)) for a in np.arange(6) * math.pi / 3]
    for i in range(6):
        a, b = at + ring[i], at + ring[(i + 1) % 6]
        tree.face([a, b, at + Vector((0, 0, size))], shade, 2)
        tree.face([b, a, at - Vector((0, 0, size))], shade * 0.8, 2)


def flowers(kind):
    """Low leaves with blossoms on stalks above them"""
    tree = Builder()
    for _ in range(9):
        a, q = rng.uniform(0, 6.28), 0.26 * math.sqrt(rng.random())
        bunch(tree, (math.cos(a) * q, math.sin(a) * q * 0.8, 0.10), 0.12, 45, 0.085, flat=0.6)
    for i in range(26):
        a, q = i * 2.4, 0.36 * math.sqrt((i + 0.5) / 26)
        at = Vector((math.cos(a) * q, math.sin(a) * q * 0.85, rng.uniform(0.24, 0.42)))
        tree.limb((at.x * 0.8, at.y * 0.8, 0.05), at, 0.006, 0.005, 3, 0.7)
        for k in range(6):
            d = Vector((math.cos(k * 1.047), math.sin(k * 1.047), 0.35))
            tree.leaf(at, d, (0, 0, 1), 0.062, 0.050, rng.uniform(0.80, 1.05))
            for n in (1, 2): tree.colors[-n] = (tree.colors[-n][0], 2)
    return tree


def fruiting(kind):
    """A bush full of small fruit in bunches, most of it where the player sees it"""
    tree = Builder()
    for i in range(12):
        d = ball()
        centre = Vector((d.x * 0.26, d.y * 0.22, 0.20 + abs(d.z) * 0.26))
        tree.limb((0, 0, 0), centre, 0.014, 0.005, 4)
        bunch(tree, centre, 0.135, 80, 0.064)
        for _ in range(3):
            e = Vector((rng.uniform(-0.8, 0.8), -1, rng.uniform(-0.1, 0.9))).normalized()
            at = centre + e * 0.185
            for k in range(13):
                q = ball()
                bead(tree, at + Vector((q.x * 0.030, q.y * 0.030, -abs(q.z) * 0.075)), 0.0215, rng.uniform(0.75, 1.1))
    return tree


# What is in each of the 32 pictures, row by row, and how wide a square of the world each shows
CELLS = [(broadleaf, k) for k in range(6)] + [(giant, 0), (giant, 1)] + \
        [(conifer, k) for k in range(4)] + [(poplar, 0), (poplar, 1), (lone, 0), (lone, 1)] + \
        [(palm, k) for k in range(4)] + [(acacia, 0), (acacia, 1), (umbrella, 0), (umbrella, 1)] + \
        [(bush, 0), (bush, 1), (bush, 2)] + [(broadleaf, 6)] + [(grass, 0), (grass, 1), (flowers, 0), (fruiting, 0)]


def material(name, graph):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    nodes.clear()
    graph(nodes, links, nodes.new("ShaderNodeOutputMaterial"))
    return m


def lit_graph(nodes, links, out):
    color = nodes.new("ShaderNodeAttribute"); color.attribute_name = "look"
    parts = nodes.new("ShaderNodeSeparateColor"); links.new(color.outputs["Color"], parts.inputs[0])
    diffuse, through, mix = nodes.new("ShaderNodeBsdfDiffuse"), nodes.new("ShaderNodeBsdfTranslucent"), nodes.new("ShaderNodeMixShader")
    grey = nodes.new("ShaderNodeCombineColor")
    for i in range(3): links.new(parts.outputs[0], grey.inputs[i])
    links.new(grey.outputs[0], diffuse.inputs["Color"]); links.new(grey.outputs[0], through.inputs["Color"])
    amount = nodes.new("ShaderNodeMath"); amount.operation = "MULTIPLY"; amount.inputs[1].default_value = 0.34
    links.new(parts.outputs[1], amount.inputs[0]); links.new(amount.outputs[0], mix.inputs[0])
    links.new(diffuse.outputs[0], mix.inputs[1]); links.new(through.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], out.inputs[0])


def mask_graph(nodes, links, out):
    """Wood black, leaves 0.4 to 1 by how much they look up"""
    color = nodes.new("ShaderNodeAttribute"); color.attribute_name = "look"
    parts = nodes.new("ShaderNodeSeparateColor"); links.new(color.outputs["Color"], parts.inputs[0])
    shape = nodes.new("ShaderNodeNewGeometry")
    axes = nodes.new("ShaderNodeSeparateXYZ"); links.new(shape.outputs["Normal"], axes.inputs[0])
    up = nodes.new("ShaderNodeMath"); up.operation = "ABSOLUTE"; links.new(axes.outputs[2], up.inputs[0])
    add = nodes.new("ShaderNodeMath"); add.operation = "MULTIPLY_ADD"; add.inputs[1].default_value = 0.6; add.inputs[2].default_value = 0.4
    links.new(up.outputs[0], add.inputs[0])
    both = nodes.new("ShaderNodeMath"); both.operation = "MULTIPLY"
    links.new(add.outputs[0], both.inputs[0]); links.new(parts.outputs[1], both.inputs[1])
    fruit = nodes.new("ShaderNodeMath"); fruit.operation = "MULTIPLY_ADD"; fruit.inputs[1].default_value = 0.2
    links.new(parts.outputs[2], fruit.inputs[0]); links.new(both.outputs[0], fruit.inputs[2])
    glow = nodes.new("ShaderNodeEmission"); links.new(fruit.outputs[0], glow.inputs["Color"])
    links.new(glow.outputs[0], out.inputs[0])


def studio():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 40
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 5
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = CELL * FINE
    scene.view_settings.view_transform = "Raw"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "16"
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    camera.data.type = "ORTHO"
    scene.collection.objects.link(camera)
    scene.camera = camera
    pitch = math.radians(PITCH)
    toEye = Vector((0, -math.cos(pitch), math.sin(pitch)))
    up = Vector((0, math.sin(pitch), math.cos(pitch)))
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.0
    sun.data.angle = math.radians(3)
    sun.matrix_world = Vector(SUN).to_track_quat("Z", "Y").to_matrix().to_4x4()
    scene.collection.objects.link(sun)
    world = bpy.data.worlds.new("sky")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.42
    return scene, camera, toEye, up


def frame(tree, camera, toEye, up):
    """As close as it goes. @return size of the picture, and where in it the foot of the trunk is, from its left and lower edge"""
    across = [Vector(p).x for p in tree.points]
    upwards = [Vector(p).dot(up) for p in tree.points]
    size = max(max(across) - min(across), max(upwards) - min(upwards)) * CELL / (CELL - 6)
    x, y = (max(across) + min(across)) / 2, (max(upwards) + min(upwards)) / 2
    camera.data.ortho_scale = size
    camera.matrix_world = Matrix.Translation(Vector((x, 0, 0)) + up * y + toEye * 5) @ Matrix((Vector((1, 0, 0)), up, toEye)).transposed().to_4x4()
    return size, 0.5 - x / size, 0.5 - y / size


def photograph(scene, tree, folder):
    mesh = bpy.data.meshes.new("tree")
    mesh.from_pydata([tuple(p) for p in tree.points], [], tree.faces)
    look = mesh.color_attributes.new("look", "FLOAT_COLOR", "CORNER")
    values = []
    for face, (shade, leaf) in zip(tree.faces, tree.colors):
        values.extend((shade, float(leaf == 1), float(leaf == 2), 1) * len(face))
    look.data.foreach_set("color", values)
    thing = bpy.data.objects.new("tree", mesh)
    scene.collection.objects.link(thing)
    pictures = []
    for name, m, samples in (("lit", LIT, 40), ("mask", MASK, 8)):
        mesh.materials.clear()
        mesh.materials.append(m)
        scene.cycles.samples = samples
        scene.render.filepath = os.path.join(folder, name + ".png")
        bpy.ops.render.render(write_still=True)
        pictures.append(np.asarray(Image.open(scene.render.filepath)).astype(np.float64) / (65535 if Image.open(scene.render.filepath).mode.startswith("I") else 255))
    bpy.data.objects.remove(thing)
    bpy.data.meshes.remove(mesh)
    return pictures


def outline(cover, most):
    """
    The tightest way found to cut a tree out of its picture with few corners: what lies outside of it no GPU has to look at.
    @return corners in pixels, and triangles
    """
    seen = (cover > 0.30).astype(np.uint8)
    # Gaps between leaves are not worth a corner
    joined = cv2.morphologyEx(np.pad(seen, 12), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
    big = cv2.resize(joined, None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST)
    shapes = [Polygon(c[:, 0, :] / 4.0 - 12) for c in cv2.findContours(big, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0] if len(c) > 20]
    whole = max(shapes, key=lambda it: it.area)
    y, x = np.mgrid[0:CELL, 0:CELL]
    total = cover[cover > 0.42].size
    best = None
    for grown in np.arange(0.0, 12.1, 0.5):
        for bend in np.arange(1.0, 20.1, 0.5):
            shape = whole.buffer(grown, join_style=2).simplify(bend)
            if isinstance(shape, MultiPolygon) or shape.is_empty:
                continue
            corners = np.clip(np.round(np.array(shape.exterior.coords)[:-1]), 0, CELL).astype(int)
            if not 4 <= len(corners) <= most or not Polygon(corners).is_valid:
                continue
            mask = np.zeros((CELL * 4, CELL * 4), np.uint8)
            cv2.fillPoly(mask, [corners * 4], 1)
            inside = mask.reshape(CELL, 4, CELL, 4).mean((1, 3)) > 0.5
            lost = ((cover > 0.42) & ~inside).sum() / total
            # A few leaves at the edge may go, and each corner has to be worth its while
            score = Polygon(corners).area * (1 + 0.006 * len(corners)) + lost * 40000
            if lost < 0.006 and (best is None or score < best[0]):
                best = (score, corners, lost)
    corners = best[1]
    triangles = mapbox_earcut.triangulate_float64(corners.astype(np.float64), np.array([len(corners)], np.uint32)).reshape(-1, 3)
    return corners, triangles, best[2]


def shrunk(values):
    size = values.shape[0] // FINE
    return values.reshape(size, FINE, size, FINE).mean((1, 3))


def filled(values, cover):
    """What is seen, carried on into the empty places around it, or dark edges would creep in when the picture is made smaller"""
    total, weight = values * cover, cover.copy()
    result = np.where(cover > 0.02, total / np.maximum(cover, 0.02), 0)
    known = cover > 0.02
    for _ in range(24):
        t = sum(np.roll(np.where(known, result, 0), s, a) for s in (1, -1) for a in (0, 1))
        n = sum(np.roll(known.astype(float), s, a) for s in (1, -1) for a in (0, 1))
        fresh = ~known & (n > 0)
        result = np.where(fresh, t / np.maximum(n, 1), result)
        known = known | fresh
    return np.where(known, result, values.mean())


def known_sizes():
    text = open(CODE).read()
    values = [float(v) for v in re.findall(r"(-?[0-9.]+)f\b", text[text.index("floatArrayOf("):])]
    return [tuple(values[k * 3:k * 3 + 3]) for k in range(len(CELLS))]


def write_code(sizes, cover):
    rows, corners, triangles = [], [], []
    inQuads = inOutlines = seen = 0
    for i, (build, kind) in enumerate(CELLS):
        part = cover[i // 8 * CELL:(i // 8 + 1) * CELL, i % 8 * CELL:(i % 8 + 1) * CELL]
        points, faces, lost = outline(part, MOST_CORNERS if build not in (grass, flowers) else 6)
        area = Polygon(points).area
        ys, xs = np.where(part > 0.42)
        inQuads += (xs.max() - xs.min() + 1) * (ys.max() - ys.min() + 1)
        inOutlines += area
        seen += len(xs)
        rows.append("        %.4ff, %.4ff, %.4ff, // %s" % (*sizes[i], build.__name__))
        corners.append("        intArrayOf(%s)," % ", ".join(str(v) for v in points.ravel()))
        triangles.append("        intArrayOf(%s)," % ", ".join(str(v) for v in faces.ravel()))
        print(i, build.__name__, kind, len(points), "corners,", round(len(xs) / area, 2), "of it covered,", round(lost * 100, 1), "% of the leaves cut off")
    print("covered: %.2f of the smallest rectangles, %.2f of the outlines" % (seen / inQuads, seen / inOutlines))
    with open(CODE, "w") as file:
        file.write("""package com.unciv.ui.screens.worldscreen.worldmap.map3d

/** Written by tools/terrain3d/make_trees.py together with Trees.png: what is where in it. Pictures are 128 pixels wide and high, 8 in a row. */
internal object TreePictures {
    const val CELL = 128
    const val COLUMNS = 8
    const val STRIDE = 3
    /** For each picture: how much of the world is as wide as it, and where the foot of the trunk is, from its left and lower edge */
    val SIZES = floatArrayOf(
""" + "\n".join(rows) + """
    )
    /** Around each tree, as close as a few corners allow: x from the left and y from the top, in pixels. A phone's GPU has to look at everything inside. */
    val CORNERS = arrayOf(
""" + "\n".join(corners) + """
    )
    /** Three corners each */
    val TRIANGLES = arrayOf(
""" + "\n".join(triangles) + """
    )
}
""")


if __name__ == "__main__":
    if "--outlines" in sys.argv:
        sizes = known_sizes()
        write_code(sizes, np.asarray(Image.open(os.path.join(OUT, "Trees.png")))[..., 1] / 255.0)
        sys.exit()
    make_textures.rng = np.random.default_rng(11)
    scene, camera, toEye, up = studio()
    sizes = []
    LIT, MASK = material("lit", lit_graph), material("mask", mask_graph)
    atlas = np.zeros((4 * CELL, 8 * CELL, 4))
    atlas[..., 3] = np.tile(stone(), (1, 2))
    only = None
    if "--only" in sys.argv:
        only = {int(it) for it in sys.argv.pop(sys.argv.index("--only") + 1).split(",")}
        sys.argv.remove("--only")
        atlas = np.asarray(Image.open(os.path.join(OUT, "Trees.png"))) / 255.0
        atlas[..., 0] *= 1.1
        known = known_sizes()
    with tempfile.TemporaryDirectory() as folder:
        for i, (build, kind) in enumerate(CELLS):
            if only is not None and i not in only:
                sizes.append(known[i])
                continue
            rng = np.random.default_rng(100 + i)
            tree = build(kind)
            size, footX, footY = frame(tree, camera, toEye, up)
            lit, mask = photograph(scene, tree, folder)
            cover = shrunk(lit[..., 3])
            light = filled(shrunk(lit[..., 0] * lit[..., 3]) / np.maximum(cover, 0.02), cover)
            leafy = filled(shrunk(mask[..., 0] * mask[..., 3]) / np.maximum(cover, 0.02), cover)
            row, column = i // 8 * CELL, i % 8 * CELL
            atlas[row:row + CELL, column:column + CELL, :3] = np.stack([light, cover, leafy], -1)
            sizes.append((size, footX, footY))
            print(i, build.__name__, kind, flush=True)
    light = atlas[..., 0]
    atlas[..., 0] = np.clip(light / 1.1, 0, 1)
    image = Image.fromarray((np.clip(atlas, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")
    path = os.path.join(OUT, "Trees.png")
    image.save(path, optimize=True)
    print(image.size, os.path.getsize(path) // 1024, "kB")
    write_code(sizes, np.asarray(image)[..., 1] / 255.0)
    if len(sys.argv) > 1:
        green = np.array([0.42, 0.56, 0.26]) * np.clip(atlas[..., :1] * 1.7, 0, 1.6)
        wood = np.array([0.45, 0.35, 0.25]) * atlas[..., :1] * 1.7
        share = np.clip(atlas[..., 2:3] / 0.35, 0, 1)
        shown = (wood * (1 - share) + green * share) * atlas[..., 1:2] + np.array([0.40, 0.47, 0.22]) * (1 - atlas[..., 1:2])
        Image.fromarray((np.clip(shown, 0, 1) * 255).astype(np.uint8)).resize((2048, 1024), Image.LANCZOS).save(os.path.join(sys.argv[1], "trees-preview.png"))
