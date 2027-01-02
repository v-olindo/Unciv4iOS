"""
From what was modelled to what a phone can draw: a low mesh for each part, one unwrapped atlas for the unit, and pictures baked onto it by Cycles:
colour, normals, hollows (ambient occlusion) and how rough each place is. The tall meshes stay in the .blend.
"""
import math
import bmesh
import bpy
import numpy as np
from mathutils import Vector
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
    for f in under.data.polygons:
        here = f.center - center
        way = math.atan2(here.x, -here.y)
        for l in f.loop_indices:
            p = spots[under.data.loops[l].vertex_index]
            # Around and down do not depend on each other, or locks would slant; and nobody is cut open at the back
            layer[l].uv = ((way + math.remainder(math.atan2(p.x, -p.y) - way, 2 * math.pi)) * size * 0.85, p.angle((0, 0, 1)) * size)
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
    """
    From metres to the swatch's place on the atlas, given by a corner and two sides, as the packing may have turned it. Back and forth, so that there is no seam;
    a face that would be folded itself, and its locks with it, moves to one side of the fold.
    """
    layer = thing.data.uv_layers['atlas'].data
    for f in thing.data.polygons:
        places = []
        for axis in (0, 1):
            x = [layer[l].uv[axis] / SWATCH for l in f.loop_indices]
            turn = math.floor((min(x) + max(x)) / 2)
            x = [a - turn for a in x]
            wide = max(x) - min(x)
            if wide > 1: x = [(a - min(x)) / wide for a in x]
            else: x = [a - min(0.0, min(x)) - max(0.0, max(x) - 1) for a in x]
            places.append([0.03 + 0.94 * (1 - a if turn % 2 else a) for a in x])
        for l, u, v in zip(f.loop_indices, *places): layer[l].uv = corner + across * u + along * v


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


WAYS = [Vector(w).normalized() for w in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]


def charts(thing, least=0.012, smooth=10):
    """
    A UV layer in few large pieces, for what is thinned out: there smart_project cuts at every bump, and thousands of crumbs, each with its margin, leave most of the picture empty. Faces go by the way that the
    surface around them looks, whatever is smaller than [least] of it all joins the neighbour it has most of its edge with, and Blender lays the pieces flat with little stretch.
    """
    mesh = thing.data
    for layer in [l.name for l in mesh.uv_layers]: mesh.uv_layers.remove(mesh.uv_layers[layer])
    b = bmesh.new()
    b.from_mesh(mesh)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6)
    b.faces.ensure_lookup_table()
    b.faces.index_update()
    normal = [f.normal * max(f.calc_area(), 1e-9) for f in b.faces]
    beside = [[(o.index, e.calc_length()) for e in f.edges for o in e.link_faces if o is not f] for f in b.faces]
    for _ in range(smooth): normal = [n * 0.5 + sum((normal[o] for o, _ in near), Vector()) * (0.5 / max(1, len(near))) for n, near in zip(normal, beside)]
    way = []
    for n in normal:
        n = n.normalized()
        way.append(max(range(6), key=lambda i: n.dot(WAYS[i])))
    area = [f.calc_area() for f in b.faces]
    for turn in range(40):
        part, parts = [-1] * len(way), []
        for i in range(len(way)):
            if part[i] >= 0: continue
            stack, mine = [i], []
            part[i] = len(parts)
            while stack:
                f = stack.pop()
                mine.append(f)
                for o, _ in beside[f]:
                    if part[o] < 0 and way[o] == way[i]:
                        part[o] = len(parts)
                        stack.append(o)
            parts.append(mine)
        sizes = [sum(area[f] for f in p) for p in parts]
        # Things that hang together only count against themselves
        small = sorted((k for k in range(len(parts)) if sizes[k] < least * sum(area) or len(parts[k]) < 6), key=lambda k: sizes[k])
        moved, touched = 0, set()
        for k in small:
            if k in touched: continue
            edge = {}
            for f in parts[k]:
                for o, long in beside[f]:
                    if part[o] != k: edge[part[o]] = edge.get(part[o], 0) + long
            if not edge: continue
            to = max(edge, key=edge.get)
            if to in touched: continue
            for f in parts[k]: way[f] = way[parts[to][0]]
            touched |= {k, to}
            moved += 1
        if not moved: break
    for e in b.edges: e.seam = len(e.link_faces) != 2 or part[e.link_faces[0].index] != part[e.link_faces[1].index]
    b.to_mesh(mesh)
    b.free()
    mesh.uv_layers.new(name='atlas')
    _edit(thing, lambda: bpy.ops.uv.unwrap(method='ANGLE_BASED', fill_holes=True, margin=0.001))
    print('charts:', thing.name, len(parts), 'of', len(mesh.polygons), 'faces')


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
    _shorten(thing)
    _edit(thing, lambda: bpy.ops.uv.pack_islands(rotate=True, margin_method='FRACTION', margin=0.0018, shape_method='CONCAVE'))


def _shorten(thing):
    """
    One long band would make everything else small, as all of them have to fit the picture: whatever is longer than half its side is cut across. Needles, which the scaling has blown up
    because they have hardly any area, get the length that they have on the thing.
    """
    mesh = thing.data
    layer = mesh.uv_layers['atlas'].data
    uv = np.empty(len(mesh.loops) * 2, np.float32)
    layer.foreach_get('uv', uv)
    uv = uv.reshape(-1, 2)
    parent = list(range(len(mesh.polygons)))
    def root(i):
        while parent[i] != i: parent[i] = i = parent[parent[i]]
        return i
    seen, area = {}, 0.0
    for f in mesh.polygons:
        p = uv[list(f.loop_indices)]
        area += abs(sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))) / 2
        for i in f.loop_indices:
            key = (mesh.loops[i].vertex_index, round(float(uv[i][0]), 5), round(float(uv[i][1]), 5))
            if key in seen: parent[root(f.index)] = root(seen[key])
            else: seen[key] = f.index
    islands = {}
    for f in mesh.polygons: islands.setdefault(root(f.index), []).append(f)
    def box(faces): return [i for f in faces for i in f.loop_indices]
    def real(faces):
        q = np.array([mesh.vertices[v].co[:] for f in faces for v in f.vertices])
        return float(np.linalg.norm(q.max(0) - q.min(0)))
    ratios = {k: float(np.linalg.norm(np.ptp(uv[box(faces)], axis=0))) / max(real(faces), 1e-6) for k, faces in islands.items()}
    usual = float(np.median([ratios[k] for k, faces in islands.items() if len(faces) > 12] or [1.0]))
    for k, faces in islands.items():
        if ratios[k] > usual * 4:
            loops = box(faces)
            uv[loops] *= usual * 1.5 / ratios[k]
    needles = any(r > usual * 4 for r in ratios.values())
    longest = 0.5 * math.sqrt(area / 0.6)
    far = float(uv.max()) + 1
    cuts = 0
    for faces in islands.values():
        loops = [i for f in faces for i in f.loop_indices]
        p = uv[loops]
        middle = p.mean(0)
        way = np.linalg.eigh(np.cov((p - middle).T))[1][:, 1] if len(p) > 2 else np.array((1.0, 0))
        along = (p - middle) @ way
        length = along.max() - along.min()
        if length <= longest: continue
        parts = math.ceil(length / longest)
        for f in faces:
            mine = list(f.loop_indices)
            k = min(parts - 1, int(((uv[mine].mean(0) - middle) @ way - along.min()) / length * parts))
            if k: uv[mine] += np.array((0, far * (k + cuts)), np.float32)
        cuts += parts
    print('cut across:', cuts, 'needles:', sum(r > usual * 4 for r in ratios.values()))
    if cuts or needles: layer.foreach_set('uv', uv.ravel())


PASSES = ('colour', 'normal', 'hollow', 'rough')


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
    common = dict(use_selected_to_active=True, cage_extrusion=reach, max_ray_distance=reach * 2.2, margin=0, use_clear=False, target='IMAGE_TEXTURES')
    others = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render and o is not low and o not in tall]
    for name in PASSES:
        for o in others: o.hide_render = name != 'hollow'  # only shade needs them, and they take long to sort
        node.image = pictures[name]
        scene.cycles.samples = samples  # weave, rings and hair are finer than a dot of the picture: fewer would leave grain
        if name == 'colour': bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, **common)
        elif name == 'normal': bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT', **common)
        elif name == 'rough': bpy.ops.object.bake(type='ROUGHNESS', **common)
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
        image.generated_color = {'colour': (0.2, 0.15, 0.1, 1), 'normal': (0.5, 0.5, 1, 1), 'hollow': (1, 1, 1, 1), 'rough': (0.8, 0.8, 0.8, 1)}[p]
        out[p] = image
    return out


def pixels(image):
    """(height, width, 3), the first row at the bottom, as stored"""
    a = np.empty(len(image.pixels), np.float32)
    image.pixels.foreach_get(a)
    return a.reshape(image.size[1], image.size[0], 4)[:, :, :3]


def widen(thing, side, least=1.6):
    """Triangles that are narrower than a pixel on the picture would show what is next to them there. They take the colour of a neighbour on the thing instead. After packing."""
    mesh = thing.data
    layer = mesh.uv_layers['atlas'].data
    uv = np.empty(len(mesh.loops) * 2, np.float32)
    layer.foreach_get('uv', uv)
    uv = uv.reshape(-1, 2) * side
    piece = mesh.attributes['piece'].data
    at, wide = {}, np.zeros(len(mesh.polygons))
    for f in mesh.polygons:
        p = uv[list(f.loop_indices)]
        area = abs(sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p))))
        wide[f.index] = area / max(1e-6, max(np.linalg.norm(p[i] - p[i - 1]) for i in range(len(p))))
        for v in f.vertices: at.setdefault(v, []).append(f.index)
    poor = [f.index for f in mesh.polygons if wide[f.index] < least]
    good = {i for i in range(len(mesh.polygons)) if wide[i] >= least * 1.5}
    for i in poor:
        f = mesh.polygons[i]
        seen, edge, found = {i}, list(f.vertices), None
        for _ in range(5):  # from neighbour to neighbour, until one is wide enough
            ring = [j for v in edge for j in at[v] if j not in seen and piece[j].value == piece[i].value]
            best = [j for j in ring if j in good]
            if best:
                found = max(best, key=lambda j: (len(set(mesh.polygons[j].vertices) & set(f.vertices)), wide[j]))
                break
            seen.update(ring)
            edge = [v for j in ring for v in mesh.polygons[j].vertices]
        if found is None: continue
        g = mesh.polygons[found]
        middle = uv[list(g.loop_indices)].mean(0)
        places = {v: uv[l] for v, l in zip(g.vertices, g.loop_indices)}
        for l, v in zip(f.loop_indices, f.vertices): uv[l] = middle + (places[v] - middle) * 0.5 if v in places else middle
    print('too narrow for a pixel:', len(poor), 'of', len(mesh.polygons))
    layer.foreach_set('uv', (uv / side).astype(np.float32).ravel())


def coverage(thing, side):
    """The number of the piece whose triangles lie on each pixel, or -1"""
    mesh = thing.data
    mesh.calc_loop_triangles()
    uv = np.empty(len(mesh.loops) * 2, np.float32)
    mesh.uv_layers['atlas'].data.foreach_get('uv', uv)
    uv, out = uv.reshape(-1, 2) * side, np.full((side, side), -1)
    piece = np.array([d.value for d in mesh.attributes['piece'].data])
    for t in mesh.loop_triangles:
        a, b, c = uv[list(t.loops)]
        low, high = np.maximum(np.floor(np.minimum(np.minimum(a, b), c)).astype(int), 0), np.minimum(np.ceil(np.maximum(np.maximum(a, b), c)).astype(int), side - 1)
        det = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(det) < 1e-9 or (high < low).any(): continue
        x, y = np.meshgrid(np.arange(low[0], high[0] + 1) + 0.5, np.arange(low[1], high[1] + 1) + 0.5)
        k = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / det
        m = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / det
        out[low[1]:high[1] + 1, low[0]:high[0] + 1][(k >= 0) & (m >= 0) & (k + m <= 1)] = piece[t.polygon_index]
    return out


def found(colour, owner):
    """Of the pixels on the mesh those for which the baking met something"""
    covered = owner >= 0
    empty = np.array((0.2, 0.15, 0.1))
    return covered & (np.abs(colour - empty).max(2) > 0.006) & (colour.max(2) > 0.004)


def calmed(hollow, owner, pieces, size=3.5, clear=0.96):
    """
    Between hairs it is dark from one dot to the next: nothing but grain, which also dims the whole animal. Of [pieces] with hair only the shade of what is larger is kept: folds, straps, a rider's leg.
    """
    out = hollow.copy()
    far = int(size * 3)
    line = np.exp(-0.5 * (np.arange(-far, far + 1) / size) ** 2)
    def soft(a):
        for axis in (0, 1): a = sum(w * np.roll(a, k - far, axis) for k, w in enumerate(line / line.sum()))
        return a
    for i in pieces:
        mine = owner == i
        if mine.sum() < 60: continue
        light = soft(hollow[:, :, 0] * mine) / np.maximum(soft(mine.astype(float)), 1e-3)
        light = light / np.percentile(light[mine], 80) * clear
        out[mine] = np.clip(light, 0, 1)[mine][:, None]
    return out


def filled(a, known, owner, rounds=10):
    """
    Colours run over the edges of their islands, into what is empty alone: Blender's own margin, baked part after part into one picture, would run over the neighbours.
    """
    a, known = a.copy(), known.copy()
    for i in np.unique(owner[(owner >= 0) & ~known]):  # where the baking met nothing, a thing has the colour that it mostly has
        mine = owner == i
        if (mine & known).any(): a[mine & ~known] = np.median(a[mine & known], 0)
    known |= owner >= 0
    for turn in range(rounds):
        total, count = np.zeros_like(a), np.zeros(known.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            there = np.roll(known, (dy, dx), (0, 1))
            total += np.roll(a, (dy, dx), (0, 1)) * there[:, :, None]
            count += there
        new = ~known & (count > 0)
        a[new] = total[new] / count[new][:, None]
        known |= new
    return a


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
