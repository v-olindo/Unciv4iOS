"""Cloth for statues: laid around or over a body, then let fall by Blender's cloth simulation, and kept as it came to rest."""
import math

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def _mesh(name, rows, closed):
    """A sheet through rows of points, as quads with texture coordinates"""
    across, along = len(rows[0]), len(rows)
    mesh = bpy.data.meshes.new(name)
    faces = []
    for r in range(along - 1):
        for c in range(across if closed else across - 1):
            d = (c + 1) % across
            faces.append((r * across + c, r * across + d, (r + 1) * across + d, (r + 1) * across + c))
    mesh.from_pydata([tuple(p) for row in rows for p in row], [], faces)
    for p in mesh.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(o)
    return o


def outline(trees, z, centre, n, away, span=0.8):
    """How far the bodies reach around `centre` at height z, in n directions, plus `away`; hollows between legs are bridged, as cloth would"""
    at = []
    for i in range(n):
        a = 2 * math.pi * i / n
        d = Vector((math.cos(a), math.sin(a), 0))
        best = 0.02
        for tree in trees:
            hit = tree.ray_cast(Vector((centre[0], centre[1], z)) + d * span, -d, span)
            if hit[0] is not None: best = max(best, span - hit[3])
        at.append(Vector((centre[0] + d.x * best, centre[1] + d.y * best, z)))
    hull = _hull([(p.x, p.y) for p in at])
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        out.append(_ray_to_polygon(centre, (math.cos(a), math.sin(a)), hull) + away)
    return out


def _hull(points):
    points = sorted(set(points))
    def half(ps):
        out = []
        for p in ps:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0: out.pop()
            out.append(p)
        return out[:-1]
    return half(points) + half(points[::-1])


def _ray_to_polygon(c, d, polygon):
    best = 0
    for a, b in zip(polygon, polygon[1:] + polygon[:1]):
        ex, ey = b[0] - a[0], b[1] - a[1]
        det = ex * d[1] - ey * d[0]
        if abs(det) < 1e-12: continue
        ax, ay = a[0] - c[0], a[1] - c[1]
        t = (ex * ay - ey * ax) / det
        s = (d[0] * ay - d[1] * ax) / det
        if t > 0 and -1e-9 <= s <= 1 + 1e-9: best = max(best, t)
    return best


def tree_of(o):
    deps = bpy.context.evaluated_depsgraph_get()
    return BVHTree.FromObject(o, deps)


def solid(o, thickness=0.004, friction=12):
    """Something cloth falls on"""
    o.modifiers.new("solid", "COLLISION")
    o.collision.thickness_outer = thickness
    o.collision.cloth_friction = friction


def fall(o, pinned=None, frames=50, stiff=8, bending=0.4, mass=0.25, gap=0.004, itself=False, gravity=1.0, damping=6, keep=True):
    """Lets it fall. `pinned`: {vertex: weight} that stay where they are"""
    if pinned:
        group = o.vertex_groups.new(name="pinned")
        for i, w in pinned.items(): group.add([i], w, "REPLACE")
    m = o.modifiers.new("cloth", "CLOTH")
    s = m.settings
    s.quality = 6
    s.mass = mass
    s.tension_stiffness = s.compression_stiffness = stiff
    s.shear_stiffness = stiff * 0.4
    s.bending_stiffness = bending
    s.tension_damping = s.compression_damping = damping
    s.air_damping = 2
    s.effector_weights.gravity = gravity
    if pinned: s.vertex_group_mass = "pinned"
    m.collision_settings.distance_min = gap
    m.collision_settings.collision_quality = 3
    m.collision_settings.use_self_collision = itself
    m.collision_settings.self_distance_min = gap
    m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, frames
    for f in range(1, frames + 1): scene.frame_set(f)
    if keep:
        done = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        o.modifiers.clear()
        o.vertex_groups.clear()
        o.data = done
        scene.frame_set(1)
    return o


def wrap(name, around, top, hem, folds, centre=(0, 0), n=280, rows=170, away=0.012, span=0.5, lowest=0.02):
    """A garment all around a body, still to fall. `top`, `hem`: height by angle (0 is their left, -pi/2 the front). `folds`: (angle, height, share of the way down) -> how far out."""
    trees = [tree_of(o) for o in around]
    levels = np.linspace(lowest, 1.60, 90)
    reach = np.array([outline(trees, z, centre, n, away, span) for z in levels])
    sheet = []
    for r in range(rows):
        v = r / (rows - 1)
        row = []
        for i in range(n):
            a = 2 * math.pi * i / n
            if a > math.pi: a -= 2 * math.pi
            z = top(a) + (hem(a) - top(a)) * v
            k = np.interp(z, levels, np.arange(len(levels)))
            low = int(k)
            high = min(low + 1, len(levels) - 1)
            out = reach[low, i] + (reach[high, i] - reach[low, i]) * (k - low) + folds(a, z, v)
            row.append((centre[0] + math.cos(a) * out, centre[1] + math.sin(a) * out, z))
        sheet.append(row)
    return _mesh(name, sheet, True)


def sleeve(name, points, radii, folds, n=72, rows=40):
    """A tube along a limb. `folds`: (angle, share of the way along) -> how far out"""
    points = [Vector(p) for p in points]
    sheet = []
    for r in range(rows):
        t = r / (rows - 1) * (len(points) - 1)
        k = min(int(t), len(points) - 2)
        p = points[k].lerp(points[k + 1], t - k)
        along = (points[k + 1] - points[k]).normalized()
        side = along.cross(Vector((0, 1, 0.01))).normalized()
        other = along.cross(side)
        radius = radii[k] + (radii[k + 1] - radii[k]) * (t - k)
        sheet.append([tuple(p + (side * math.cos(a) + other * math.sin(a)) * (radius + folds(a, r / (rows - 1)))) for a in (2 * math.pi * i / n for i in range(n))])
    return _mesh(name, sheet, True)
