"""
From what was modelled to what a phone can draw: a low mesh for each part, one unwrapped atlas for the unit, and pictures baked onto it by Cycles:
colour, normals, hollows (ambient occlusion). The tall meshes stay in the .blend.
"""
import math
import bmesh
import bpy
import numpy as np
from mathutils.kdtree import KDTree
import craft


def count(thing): return sum(len(p.vertices) - 2 for p in thing.data.polygons)


def duplicate(things, name):
    """One mesh of all of them, without touching them"""
    b = bmesh.new()
    for t in things: b.from_mesh(t.data)
    return craft.from_bmesh(b, name)


def thin(thing, triangles, regions=None):
    """
    Fewer triangles by joining edges. [regions]: [(function of the place, share of the triangles)], the first that fits counts: faces and hands keep theirs.
    """
    if count(thing) <= triangles: return thing
    if not regions:
        craft.modify(thing, 'DECIMATE', ratio=triangles / count(thing), use_collapse_triangulate=True)
        return craft.settle(thing)
    bpy.ops.object.select_all(action='DESELECT')
    thing.select_set(True)
    bpy.context.view_layer.objects.active = thing
    total = sum(share for _, share in regions)
    for i, (_, share) in enumerate(regions):
        b = bmesh.new()
        b.from_mesh(thing.data)
        mine = 0
        for f in b.faces:
            c = f.calc_center_median()
            is_mine = next((j for j, (where, _) in enumerate(regions) if where(c)), -1) == i
            mine += (len(f.verts) - 2) * is_mine
            f.select_set(is_mine)
        for f in b.faces:  # selecting one may have selected corners of the next
            f.select = next((j for j, (where, _) in enumerate(regions) if where(f.calc_center_median())), -1) == i
        b.select_flush_mode()
        b.to_mesh(thing.data)
        b.free()
        ratio = triangles * share / total / max(1, mine)
        if ratio >= 1 or not mine: continue
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_mode(type='FACE')
        bpy.ops.mesh.decimate(ratio=ratio)
        bpy.ops.object.mode_set(mode='OBJECT')
    return thing


def shell(things, triangles, name, voxel=0.007, smooth=8):
    """A closed skin around hair, fur or small things"""
    out = duplicate(things, name)
    craft.modify(out, 'SOLIDIFY', thickness=voxel * 0.9, offset=0)
    craft.modify(out, 'REMESH', mode='VOXEL', voxel_size=voxel)
    craft.modify(out, 'SMOOTH', factor=0.5, iterations=smooth)
    craft.settle(out)
    # Crumbs are not worth their triangles
    b = bmesh.new()
    b.from_mesh(out.data)
    left, islands = set(b.verts), []
    while left:
        start, stack = [], [left.pop()]
        while stack:
            v = stack.pop()
            start.append(v)
            for e in v.link_edges:
                o = e.other_vert(v)
                if o in left:
                    left.discard(o)
                    stack.append(o)
        islands.append(start)
    most = max(len(i) for i in islands)
    bmesh.ops.delete(b, geom=[v for i in islands if len(i) < most * 0.04 for v in i], context='VERTS')
    b.to_mesh(out.data)
    b.free()
    return thin(out, triangles)


SWATCH = 0.24  # metres of hair on the picture that all hair of a kind shares


def tufts(things, locks, name, triangles, center, voxel=0.009, smooth=14):
    """
    Hair and fur: a smooth skin beneath, and [locks] that stand out of it and break the outline (coat() with few, broad strands).
    Both lie on a swatch of hair, in metres: the skin around [center], from the crown down.
    """
    under = shell(things, triangles - count(locks), name, voxel, smooth)
    layer = under.data.uv_layers.new(name='atlas').data
    spots = [v.co - center for v in under.data.vertices]
    size = sum(p.length for p in spots) / len(spots)
    for l in under.data.loops:
        p = spots[l.vertex_index]
        layer[l.index].uv = (math.atan2(p.x, -p.y) * size * max(0.35, math.hypot(p.x, p.y) / p.length), p.angle((0, 0, 1)) * size)
    return craft.join([under, locks], name)


def swatch(material, name, seed=1, thick=0.0030, at=(0, 0, -5)):
    """(low plane, tall strands): a dense coat combed one way, to be baked once"""
    half = SWATCH / 2
    def plane(size, name):
        b = bmesh.new()
        bmesh.ops.create_grid(b, x_segments=1, y_segments=1, size=size)
        return craft.move(craft.from_bmesh(b, name), at=at)
    ground = plane(half * 1.5, 'swatch ground')
    ground.data.materials.append(material)
    strands = craft.coat(ground, 2600, 0.085, name + ' strands', material, flow=(0, -1, 0.0), lift=0.30, curl=0.13, thick=thick, seed=seed, steps=5, clump=0.72)
    return plane(half, name), [ground, strands]


def onto_swatch(thing, corner, across, along):
    """From metres to the swatch's place on the atlas, given by a corner and two sides, as the packing may have turned it. Back and forth, so that there is no seam."""
    def fold(x): return 0.03 + 0.94 * (1 - abs((x / SWATCH) % 2 - 1))
    for l in thing.data.uv_layers['atlas'].data: l.uv = corner + across * fold(l.uv[0]) + along * fold(l.uv[1])


def unwrap(thing, seams=84, margin=0.002, ironed=False):
    """A UV layer of its own by Blender's unwrapping. [ironed]: of cloth without its folds"""
    if ironed:
        flat = duplicate([thing], 'ironed')
        craft.modify(flat, 'SMOOTH', factor=0.8, iterations=12)
        craft.settle(flat)
        unwrap(flat, seams, margin)
        a = np.empty(len(flat.data.loops) * 2, np.float32)
        flat.data.uv_layers['atlas'].data.foreach_get('uv', a)
        (thing.data.uv_layers.get('atlas') or thing.data.uv_layers.new(name='atlas')).data.foreach_set('uv', a)
        bpy.data.objects.remove(flat)
        return
    layer = thing.data.uv_layers.get('atlas') or thing.data.uv_layers.new(name='atlas')
    thing.data.uv_layers.active = layer
    _edit(thing, lambda: bpy.ops.uv.smart_project(angle_limit=math.radians(seams), island_margin=margin, area_weight=0.3))


def _edit(thing, do):
    bpy.ops.object.select_all(action='DESELECT')
    thing.select_set(True)
    bpy.context.view_layer.objects.active = thing
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    try: do()
    finally: bpy.ops.object.mode_set(mode='OBJECT')


def pack(thing, larger=None, margin=0.0035):
    """All islands at the same scale, then tightly together. [larger]: (face → how much larger it is drawn), for faces and hands."""
    _edit(thing, lambda: bpy.ops.uv.average_islands_scale())
    if larger:
        layer = thing.data.uv_layers['atlas'].data
        for f in thing.data.polygons:
            k = larger(f)
            if k != 1:
                for i in f.loop_indices: layer[i].uv *= k
    _edit(thing, lambda: bpy.ops.uv.pack_islands(rotate=True, margin=margin, shape_method='AABB'))


PASSES = ('colour', 'normal', 'hollow')


def bake(low, tall, pictures, reach=0.022, samples=12):
    """[low]: one part of the low mesh, with the atlas. [tall]: what is baked onto it. [pictures]: {pass: image}, which are added to."""
    scene = bpy.context.scene
    scene.render.engine, scene.cycles.device, scene.cycles.use_denoising = 'CYCLES', 'CPU', False
    m = bpy.data.materials.get('baked') or bpy.data.materials.new('baked')
    m.use_nodes = True
    node = m.node_tree.nodes.get('target') or m.node_tree.nodes.new('ShaderNodeTexImage')
    node.name = 'target'
    m.node_tree.nodes.active = node
    # It lies on top of what is baked, and must not throw shade on it
    low.visible_diffuse = low.visible_glossy = low.visible_shadow = low.visible_transmission = low.visible_volume_scatter = False
    was = list(low.data.materials)
    slots = [p.material_index for p in low.data.polygons]
    low.data.materials.clear()
    low.data.materials.append(m)
    low.data.uv_layers.active = low.data.uv_layers['atlas']
    low.data.uv_layers['atlas'].active_render = True
    bpy.ops.object.select_all(action='DESELECT')
    for t in tall: t.select_set(True)
    low.select_set(True)
    bpy.context.view_layer.objects.active = low
    common = dict(use_selected_to_active=True, cage_extrusion=reach, max_ray_distance=reach * 2.2, margin=6, use_clear=False, target='IMAGE_TEXTURES')
    others = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render and o is not low and o not in tall]
    for name in PASSES:
        for o in others: o.hide_render = name != 'hollow'  # only shade needs them, and they take long to sort
        node.image = pictures[name]
        scene.cycles.samples = samples  # weave, rings and hair are finer than a dot of the picture: fewer would leave grain
        if name == 'colour': bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, **common)
        elif name == 'normal': bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT', **common)
        else: bpy.ops.object.bake(type='AO', **common)
    for o in others: o.hide_render = False
    low.data.materials.clear()
    for x in was: low.data.materials.append(x)
    low.data.polygons.foreach_set('material_index', slots)


def pictures(size, name):
    out = {}
    for p in PASSES:
        image = bpy.data.images.new(f'{name} {p}', size, size, alpha=False, float_buffer=False)
        image.colorspace_settings.name = 'sRGB' if p == 'colour' else 'Non-Color'
        image.generated_color = {'colour': (0.2, 0.15, 0.1, 1), 'normal': (0.5, 0.5, 1, 1), 'hollow': (1, 1, 1, 1)}[p]
        out[p] = image
    return out


def pixels(image):
    """(height, width, 3), the first row at the bottom, as stored"""
    a = np.empty(len(image.pixels), np.float32)
    image.pixels.foreach_get(a)
    return a.reshape(image.size[1], image.size[0], 4)[:, :, :3]


def given_weights(low, source, rows):
    """Weights of the low mesh from the nearest vertices of what was weighted"""
    kd = KDTree(len(source.data.vertices))
    for v in source.data.vertices: kd.insert(v.co, v.index)
    kd.balance()
    out = []
    for v in low.data.vertices:
        w = {}
        for _, i, d in kd.find_n(v.co, 4):
            k = 1 / (d + 0.002)
            for b, x in rows[i].items(): w[b] = w.get(b, 0) + x * k
        total = sum(w.values()) or 1
        out.append({b: x / total for b, x in w.items()})
    return out
