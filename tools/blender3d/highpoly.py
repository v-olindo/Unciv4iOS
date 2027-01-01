"""Shade and wear for the corners of a game model, baked from its high-poly with Cycles, "selected to active". What [export.bake] does with `source=`, and the buildings of tools/buildings3d/studio.

Blender bakes from one surface to another only into what lies close to it, and a corner of a low-poly lies on an edge, where it would see both sides at once. So small triangles are put
around each corner, on its surface and a little in from the edge; those are baked, and corners at one point of one surface get the average.
Lengths are for models in metres; `unit` is what a metre is for others.
"""
import math

import bpy
import numpy as np


def spots(corners, count, near=0.45, unit=1.0):
    """Places around each corner on its own triangle, set in from the edge: at the corner itself Cycles sees both sides of it at once, and one single place may lie between two tiles"""
    place, normal = corners[:, None, :, :3], corners[:, None, :, 3:6]
    after, before = np.roll(place, -1, 2), np.roll(place, 1, 2)
    flat = np.cross(corners[:, 1, :3] - corners[:, 0, :3], corners[:, 2, :3] - corners[:, 0, :3]); flat /= np.maximum(np.linalg.norm(flat, axis=1), 1e-12)[:, None]
    rng = np.random.default_rng(5)
    u = 0.10 + 0.5 * rng.random((1, count, 3, 1)); v = 0.10 + (0.5 * rng.random((1, count, 3, 1)))
    a, b = after - place, before - place
    short = lambda way: np.minimum(1.0, near * unit / np.maximum(np.linalg.norm(way, axis=3), 1e-6))[..., None]         # not farther than [near]
    at = place + a * short(a) * u * 0.8 + b * short(b) * v * 0.8
    n = normal + flat[:, None, None]; n = np.broadcast_to(n / np.maximum(np.linalg.norm(n, axis=3), 1e-6)[..., None], at.shape)
    return at + n * 0.03 * unit, n


def probes(at, n, unit=1.0):
    """A small triangle at each place, for Cycles to bake into"""
    at, n = at.reshape(-1, 3), n.reshape(-1, 3)
    a = np.cross(n, np.where(np.abs(n[..., 2:]) < 0.9, (0.0, 0.0, 1.0), (1.0, 0.0, 0.0))); a /= np.linalg.norm(a, axis=1)[:, None]
    b = np.cross(n, a)
    verts = np.stack([at + 0.02 * unit * (math.cos(t) * a + math.sin(t) * b) for t in (0, 2.0944, 4.1888)], 1).reshape(-1, 3)
    mesh = bpy.data.meshes.new("probe")
    mesh.from_pydata(verts.tolist(), [], np.arange(len(verts)).reshape(-1, 3).tolist())
    probe = bpy.data.objects.new("probe", mesh); bpy.context.scene.collection.objects.link(probe)
    probe.data.materials.append(bpy.data.materials.get("probe") or bpy.data.materials.new("probe"))
    return probe


def take(probe, kind, source=None, samples=48, unit=1.0):
    """One bake into the probes, from the surface of [source] where that is given"""
    scene = bpy.context.scene
    scene.render.engine, scene.cycles.device, scene.cycles.samples, scene.cycles.seed = 'CYCLES', 'CPU', samples, 1
    layer = probe.data.color_attributes.new("value", 'FLOAT_COLOR', 'CORNER'); probe.data.color_attributes.active_color = layer
    for o in scene.objects: o.select_set(False)
    if source: source.select_set(True)
    probe.select_set(True); bpy.context.view_layer.objects.active = probe
    if source: bpy.ops.object.bake(type=kind, target='VERTEX_COLORS', use_selected_to_active=True, cage_extrusion=0.25 * unit, max_ray_distance=0.6 * unit)
    else: bpy.ops.object.bake(type=kind, target='VERTEX_COLORS')
    got = np.zeros(len(layer.data) * 4, np.float32); probe.data.color_attributes["value"].data.foreach_get("color", got)
    probe.data.color_attributes.remove(probe.data.color_attributes["value"])
    return got.reshape(-1, 3, 4)[:, :, 0].mean(1)


def edges_of(source):
    """The high-poly once more, giving off how sharply it is bent: Blender's Pointiness, a half where it is flat, more on edges, less in hollows"""
    m = bpy.data.materials.get("bent")
    if not m:
        m = bpy.data.materials.new("bent")
        nodes, links = m.node_tree.nodes, m.node_tree.links
        bent, glow = nodes.new("ShaderNodeNewGeometry"), nodes.new("ShaderNodeEmission")
        links.new(bent.outputs["Pointiness"], glow.inputs[0]); links.new(glow.outputs[0], next(n for n in nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"])
    copy = source.copy(); copy.data = source.data.copy(); bpy.context.scene.collection.objects.link(copy)
    for i in range(len(copy.data.materials)): copy.data.materials[i] = m
    return copy


def light(at, n, thing, source, reach, floor=0.0, unit=1.0):
    """For each place @return shade: how much of the sky it sees, and wear: how sharp the edge it lies on is. Both from the high-poly where its surface is met, else from the model itself"""
    scene = bpy.context.scene
    shape = at.shape[:-1]
    hidden = [(o, o.hide_render) for o in scene.objects]
    for o, _ in hidden: o.hide_render = True
    data = bpy.data.meshes.new("ground"); data.from_pydata([(x * 20 * reach, y * 20 * reach, floor or 0.0) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(0, 1, 2, 3)])
    ground = bpy.data.objects.new("ground", data); scene.collection.objects.link(ground)
    ground.hide_render = floor is None
    if not scene.world: scene.world = bpy.data.worlds.new("sky")
    scene.world.light_settings.distance = reach
    probe = probes(at, n, unit)
    thing.hide_render = False
    shade = take(probe, 'AO', unit=unit); wear = np.full(len(shade), 0.5)
    if source:
        thing.hide_render, source.hide_render = True, False
        bent = edges_of(source); source.hide_render = True
        found = take(probe, 'EMIT', bent, 8, unit)
        bpy.data.objects.remove(bent)
        source.hide_render = False
        fine = take(probe, 'AO', source, unit=unit)
        met = found > 0.05
        shade, wear = np.where(met, fine, shade), np.where(met, found, wear)
    for o in (probe, ground): bpy.data.objects.remove(o)
    for o, was in hidden: o.hide_render = was
    return shade.reshape(shape), wear.reshape(shape)


def evened(corners, *values, alike=0.85, unit=1.0):
    """Values of corners that lie at one point of one surface, averaged: each triangle has looked for itself, and between tiles or stones they would differ and show as facets"""
    place, normal = corners[:, :, :3].reshape(-1, 3), corners[:, :, 3:6].reshape(-1, 3)
    normal = normal / np.maximum(np.linalg.norm(normal, axis=1), 1e-9)[:, None]
    a, b = corners[:, 1, :3] - corners[:, 0, :3], corners[:, 2, :3] - corners[:, 0, :3]
    weight = np.repeat(np.sqrt(np.linalg.norm(np.cross(a, b), axis=1)) + 1e-4 * unit, 3)
    _, at = np.unique(np.round(place * 200 / unit).astype(np.int64), axis=0, return_inverse=True)
    order = np.argsort(at.reshape(-1), kind="stable"); ends = np.flatnonzero(np.diff(at.reshape(-1)[order])) + 1
    out = [v.reshape(-1).copy() for v in values]
    for group in np.split(order, ends):
        if len(group) < 2: continue
        near = (normal[group] @ normal[group].T > alike) * weight[group]
        near /= near.sum(1)[:, None]
        for o, v in zip(out, values): o[group] = near @ v.reshape(-1)[group]
    return [o.reshape(v.shape) for o, v in zip(out, values)]
