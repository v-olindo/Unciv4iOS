#!/usr/bin/env python3
"""
What units are made of: patterns modelled in Blender, seen straight from above by Cycles, and packed as eight heights into two tiling pictures, Models3D/Surface.png and Surface2.png.
Run with Blender's python: surfaces.py [names of patterns]. Takes about a minute. Raw pictures are kept in build/surfaces3d.

Each pattern fills a tile of [TILE] metres of a figure. Real rings, threads and scales are smaller than a pixel at the closest zoom (a pixel is some 1.6 cm there), so they are laid larger than they
are: [ENLARGED] says by how much. What is stored is the height, darkened where little sky is seen: the game takes light and shade from its slopes and dirt from its depths.
"""
import os
import sys
from math import cos, pi, sin
from random import Random
import numpy as np

SIZE, TILE = 256, 1 / 2.6  # see figure.PATTERN
HERE = os.path.dirname(os.path.abspath(__file__))
KEPT = os.path.join(HERE, '..', '..', 'build', 'surfaces3d')
ASSETS = os.path.join(HERE, '..', '..', 'android', 'assets', 'Models3D')
# red, green, blue and alpha of the two pictures
PACKED = (('weave', 'leather', 'beaten', 'fur'), ('quilt', 'mail', 'lames', 'grain'))
ENLARGED = {'weave': 'threads of 2 mm drawn as 12', 'mail': 'rings of 10 mm drawn as 38', 'lames': 'plates of 25 x 60 mm drawn as 48 x 64', 'quilt': 'as it is: rows 64 mm apart', 'leather': 'grain about 8 times', 'beaten': 'as it is: dents of 20 to 50 mm', 'fur': 'strands about 4 times', 'grain': 'about 4 times'}


# --- The patterns, one tile from 0 to 1 on each side, heights in the same unit. What reaches over an edge is there again at the other one.

def _object(name, points, faces, smooth=True):
    import bpy
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(p) for p in points], [], [tuple(f) for f in faces])
    if smooth: mesh.shade_smooth()
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(thing)
    return thing


def _again(thing, reach=1):
    """The neighbouring tiles"""
    import bpy
    for dx in range(-reach, reach + 1):
        for dy in range(-reach, reach + 1):
            if dx or dy:
                other = bpy.data.objects.new(thing.name, thing.data)
                other.location = (dx, dy, 0)
                bpy.context.collection.objects.link(other)


def _tubes(name, paths, sides=8):
    """[paths]: lists of (point, half width, half height)"""
    points, faces = [], []
    for path in paths:
        for i, (p, wide, high) in enumerate(path):
            a, b = np.array(path[max(0, i - 1)][0]), np.array(path[min(len(path) - 1, i + 1)][0])
            along = (b - a) / max(np.linalg.norm(b - a), 1e-9)
            side = np.cross(along, (0, 0, 1.0))
            side /= max(np.linalg.norm(side), 1e-9)
            up = np.cross(side, along)
            start = len(points)
            for k in range(sides):
                t = 2 * pi * k / sides
                points.append(np.array(p) + side * wide * cos(t) + up * high * sin(t))
            if i: faces += [(start - sides + k, start - sides + (k + 1) % sides, start + (k + 1) % sides, start + k) for k in range(sides)]
    return _object(name, points, faces)


def _field(name, height, n=192):
    """A surface whose height is a function of x and y, both tiling"""
    g = np.arange(-n // 8, n + n // 8 + 1) / n
    x, y = np.meshgrid(g, g)
    z = height(x % 1.0, y % 1.0)
    m = len(g)
    at = np.arange(m * m).reshape(m, m)
    return _object(name, np.column_stack((x.ravel(), y.ravel(), z.ravel())), np.stack((at[:-1, :-1], at[:-1, 1:], at[1:, 1:], at[1:, :-1]), -1).reshape(-1, 4))


def _noise(seed, cells, stretch=(1, 1)):
    """Smooth tiling noise, -1 to 1"""
    grid = np.random.default_rng(seed).uniform(-1, 1, (cells * stretch[1], cells * stretch[0]))
    def at(x, y):
        fx, fy = x * grid.shape[1], y * grid.shape[0]
        i, j = np.floor(fx).astype(int), np.floor(fy).astype(int)
        u, v = fx - i, fy - j
        u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        def g(a, b): return grid[b % grid.shape[0], a % grid.shape[1]]
        return (g(i, j) * (1 - u) + g(i + 1, j) * u) * (1 - v) + (g(i, j + 1) * (1 - u) + g(i + 1, j + 1) * u) * v
    return at


def _nearest(seed, count, least=0.0):
    """Distance to the nearest and the second of scattered points, and the number of the nearest. Tiling."""
    rng = np.random.default_rng(seed)
    places = []
    while len(places) < count:
        p = rng.uniform(0, 1, 2)
        if all(np.hypot(*(np.abs(p - q - np.round(p - q)))) > least for q in places): places.append(p)
    places = np.array(places)
    def at(x, y):
        first, second, which = np.full(x.shape, 9.0), np.full(x.shape, 9.0), np.zeros(x.shape, int)
        for k, (a, b) in enumerate(places):
            d = np.hypot(x - a - np.round(x - a), y - b - np.round(y - b))
            nearer = d < first
            second = np.where(nearer, first, np.minimum(second, d))
            which = np.where(nearer, k, which)
            first = np.minimum(first, d)
        return first, second, which
    return at


def weave(n=32):
    """Plain weave of spun wool: each thread over one and under the next, no two of quite the same strength"""
    random, paths = Random(3), []
    for way in (0, 1):
        for i in range(n):
            thick = 0.5 / n * random.uniform(0.80, 1.06)
            off = random.uniform(-0.10, 0.10) / n
            path = []
            for k in range(n * 4 + 1):
                t = k / (n * 4)
                z = 0.30 / n * cos(pi * (t * n - 0.5 + 0) + pi * (i + way))
                across = (i + 0.5) / n + off + 0.05 / n * sin(2 * pi * t * 3 + i)
                path.append((((t, across, z) if way == 0 else (across, t, z)), thick, thick * 0.62))
            paths.append(path)
    _again(_tubes('weave', paths))


def quilt():
    """Linen stuffed with wool and stitched through in lozenges: pillows, a seam in the groove between, a stitch every centimetre"""
    wrinkle, fine = _noise(5, 12), _noise(6, 40)
    def height(x, y):
        u, v = (x + y) * 6, (x - y) * 6
        du, dv = np.abs(u - np.round(u)), np.abs(v - np.round(v))
        edge = np.minimum(du, dv)
        pillow = np.clip(edge * 2, 0, 1)
        stitch = np.where(edge < 0.045, 0.010 * (np.sin((u + v) * 2 * pi * 4) > 0.1), 0)
        return 0.070 * (1 - (1 - pillow) ** 2.6) + stitch + 0.0035 * wrinkle(x, y) * (1 - pillow) + 0.0010 * fine(x, y)
    _field('quilt', height, 256)


def leather():
    """Grain of a hide: pebbles between creases, here and there a deeper fold"""
    cells, bend, folds = _nearest(7, 900, 0.018), _noise(8, 9), _noise(9, 4, (1, 2))
    def height(x, y):
        a, b, which = cells((x + 0.006 * bend(x, y)) % 1, (y + 0.006 * bend(y, x)) % 1)
        pebble = np.clip((b - a) / 0.020, 0, 1)
        crease = np.exp(-(folds(x, y) / 0.10) ** 2)
        return 0.0065 * (1 - (1 - pebble) ** 2) + 0.0018 * bend(x, y) - 0.0030 * crease + 0.0018 * ((which * 7 % 5) / 5)
    _field('leather', height, 256)


def beaten():
    """Sheet metal from under the hammer: shallow dents that cut into each other, a scratch here and there"""
    near, tilt, scratch = _nearest(11, 120, 0.05), np.random.default_rng(4).uniform(-1, 1, (120, 2)), _nearest(12, 26)
    places = None
    def height(x, y):
        a, b, which = near(x, y)
        dent = 0.9 * np.minimum(a, 0.052) ** 2 + 0.0006 * np.clip(1 - (b - a) / 0.016, 0, 1) + 0.0007 * tilt[which % 120, 1]
        lines = np.zeros(x.shape)
        rng = np.random.default_rng(13)
        for _ in range(22):
            p, angle, long = rng.uniform(0, 1, 2), rng.uniform(0, pi), rng.uniform(0.03, 0.12)
            dx, dy = x - p[0] - np.round(x - p[0]), y - p[1] - np.round(y - p[1])
            s, t = dx * cos(angle) + dy * sin(angle), -dx * sin(angle) + dy * cos(angle)
            lines = np.maximum(lines, (np.abs(s) < long) * np.exp(-(t / 0.0026) ** 2))
        return 2.6 * dent - 0.0022 * lines + 0.0006 * tilt[which % 120, 0]
    _field('beaten', height, 256)


def fur():
    """Locks of hair that lie over each other, all the same way down"""
    random, paths = Random(21), []
    for k in range(1100):
        x, y, long = random.random(), random.random(), random.uniform(0.12, 0.24)
        lean, curl, high = random.uniform(-0.05, 0.05), random.uniform(-0.02, 0.02), random.uniform(0.010, 0.045)
        wide = random.uniform(0.0035, 0.0080)
        path = []
        for i in range(8):
            t = i / 7
            path.append(((x + lean * t + curl * sin(pi * t), y - long * t, high * (0.35 + 1.0 * sin(pi * min(1, 0.15 + t * 0.85)) * 0.65)), wide * (1 - t) ** 0.6 + 0.0006, wide * 0.8 * (1 - t) ** 0.6 + 0.0006))
        paths.append(path)
    _again(_tubes('fur', paths, 6))


def mail(n=10):
    """Riveted rings, each through four others, rows leaning now one way, now the other"""
    points, faces = [], []
    major, minor, around, sides = 0.66 / n, 0.115 / n, 20, 8
    for row in range(n * 2):
        for column in range(n):
            cx, cy = (column + 0.5 * (row % 2) + 0.25) / n, (row + 0.5) / (n * 2)
            lean = 0.62 if row % 2 else 0.34
            start = len(points)
            for i in range(around):
                a = 2 * pi * i / around
                flat = 1.0 if i else 1.45  # the rivet
                for k in range(sides):
                    b = 2 * pi * k / sides
                    r = major * 0.86 + minor * flat * cos(b)
                    x, y, z = r * cos(a), r * sin(a), minor * flat * sin(b) * 1.1
                    points.append((cx + x, cy + y * cos(lean) - z * sin(lean), y * sin(lean) + z * cos(lean)))
            for i in range(around):
                for k in range(sides):
                    faces.append((start + i * sides + k, start + i * sides + (k + 1) % sides, start + (i + 1) % around * sides + (k + 1) % sides, start + (i + 1) % around * sides + k))
    _again(_object('mail', points, faces))


def lames(columns=8, rows=6):
    """Small plates, rounded below, each row over the one under it, laced with leather through paired holes"""
    points, faces, laces = [], [], []
    wide, high = 1 / columns, 1 / rows
    for row in range(-1, rows + 1):
        for column in range(-1, columns + 1):
            x0, y0 = column * wide, row * high
            lift = 0.0
            n, m = 10, 12
            start = len(points)
            for j in range(m + 1):
                v = j / m  # from the lower edge up, under the row above
                half = 0.53 * wide * (1 if v > 0.22 else (1 - ((0.22 - v) / 0.22) ** 2 * 0.55) ** 0.5)
                for i in range(n + 1):
                    u = i / n * 2 - 1
                    bulge = 0.016 * (1 - u * u) + 0.040 * (1 - v) + 0.010 * (u + 1) / 2
                    points.append((x0 + wide / 2 + half * u, y0 + v * high * 1.32 - 0.02, bulge))
            at = np.arange((n + 1) * (m + 1)).reshape(m + 1, n + 1) + start
            faces += np.stack((at[:-1, :-1], at[:-1, 1:], at[1:, 1:], at[1:, :-1]), -1).reshape(-1, 4).tolist()
            for s in (-0.16, 0.16):
                x = x0 + wide * (0.5 + s)
                laces.append([((x, y0 + high * k, z), 0.0085, 0.0070) for k, z in ((0.56, 0.030), (0.60, 0.046), (0.76, 0.048), (0.90, 0.046), (0.96, 0.028))])
    _object('lames', points, faces)
    _tubes('laces', laces)


def grain():
    """Split ash: rings as ridges along the wood, pores, a knot that they flow around"""
    sway, pores, rough = _noise(31, 3, (1, 1)), _noise(32, 32, (6, 1)), _noise(33, 16, (4, 1))
    def height(x, y):
        bend = 0.10 * np.sin(2 * pi * y) * 0.35 + 0.045 * sway(x, y)
        for a, b in ((0.30, 0.25), (0.78, 0.72)):
            dx, dy = x - a - np.round(x - a), y - b - np.round(y - b)
            bend = bend + 0.075 * np.sign(dx) * np.exp(-np.abs(dx) / 0.07 - (dy / 0.10) ** 2)
        rings = np.abs(((x + bend) * 15) % 1 * 2 - 1)
        return 0.011 * rings ** 1.6 + 0.0038 * np.minimum(pores(x, y), 0) + 0.0022 * rough(x, y)
    _field('grain', height, 256)


# --- Seen by Cycles

def _rendered(name):
    """Height and open sky of a pattern, as numbers from 0 to 1"""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    globals()[name]()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
    camera.data.type, camera.data.ortho_scale = 'ORTHO', 1.0
    camera.location = (0.5, 0.5, 3)
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.engine, scene.cycles.device = 'CYCLES', 'CPU'
    scene.render.resolution_x = scene.render.resolution_y = SIZE * 2
    scene.cycles.use_denoising, scene.cycles.pixel_filter_type = False, 'BOX'
    scene.cycles.filter_width = 1.0
    scene.view_settings.view_transform = 'Raw'
    scene.render.image_settings.file_format, scene.render.image_settings.color_mode, scene.render.image_settings.color_depth = 'PNG', 'BW', '16'
    world = bpy.data.worlds.new('sky')
    scene.world = world
    material = bpy.data.materials.new('seen')
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.clear()
    out, light = nodes.new('ShaderNodeOutputMaterial'), nodes.new('ShaderNodeEmission')
    links.new(light.outputs[0], out.inputs['Surface'])
    for thing in scene.objects:
        if thing.type == 'MESH' and not thing.data.materials: thing.data.materials.append(material)
    pictures = []
    place, apart, span = nodes.new('ShaderNodeNewGeometry'), nodes.new('ShaderNodeSeparateXYZ'), nodes.new('ShaderNodeMapRange')
    heights = [(thing.matrix_world @ v.co).z for thing in scene.objects if thing.type == 'MESH' for v in thing.data.vertices]
    span.inputs['From Min'].default_value, span.inputs['From Max'].default_value = min(heights), max(heights)
    links.new(place.outputs['Position'], apart.inputs[0])
    links.new(apart.outputs['Z'], span.inputs['Value'])
    occlusion = nodes.new('ShaderNodeAmbientOcclusion')
    occlusion.inputs['Distance'].default_value, occlusion.samples = 0.10, 16
    for what, socket, samples in (('height', span.outputs[0], 8), ('sky', occlusion.outputs['AO'], 24)):
        for link in list(light.inputs['Color'].links): links.remove(link)
        links.new(socket, light.inputs['Color'])
        scene.cycles.samples = samples
        scene.render.filepath = os.path.join(KEPT, f'{name}-{what}.png')
        bpy.ops.render.render(write_still=True)
        from PIL import Image
        picture = np.asarray(Image.open(scene.render.filepath)).astype(float)
        picture = picture if picture.ndim == 2 else picture[:, :, 0]
        pictures.append(picture / picture.max() if picture.max() > 0 else picture)
    return pictures


def baked(name):
    """256 x 256, middle 0.5"""
    height, sky = _rendered(name)
    def half(a): return (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4
    height, sky = half(height), half(sky)
    low, top = np.percentile(height, (1, 99))
    height = np.clip((height - low) / max(top - low, 1e-6), 0, 1)
    out = height * (0.45 + 0.55 * sky / max(sky.max(), 1e-6))
    out = (out - out.mean()) / max(out.std(), 1e-6)
    return np.clip(0.5 + 0.19 * out, 0, 1)


if __name__ == '__main__':
    from PIL import Image
    os.makedirs(KEPT, exist_ok=True)
    for name in sys.argv[1:] or [n for four in PACKED for n in four]: Image.fromarray((baked(name) * 255).round().astype(np.uint8)).save(os.path.join(KEPT, name + '.png'))
    for file, four in zip(('Surface.png', 'Surface2.png'), PACKED):
        channels = [np.asarray(Image.open(os.path.join(KEPT, n + '.png'))) for n in four]
        Image.fromarray(np.stack(channels, -1), 'RGBA').save(os.path.join(ASSETS, file), optimize=True)
        print(file, os.path.getsize(os.path.join(ASSETS, file)) // 1024, 'KB')
