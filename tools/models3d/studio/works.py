"""
From a machine built in Blender (hard.py) to a model of the game: everything is baked onto one picture, thinned for afar, put on bones, joined with its crew.

    blender/bin/python studio/works.py onager build       only modelled: <work>/onager-tall.blend, for mproof.py
    blender/bin/python studio/works.py onager body        the machine alone: <work>/onager-body.npz, .blend
    blender/bin/python studio/works.py onager man 0       one of its crew, as unit.py makes soldiers
    blender/bin/python studio/works.py onager join        actions, model and pictures of the game, and blend/onager.blend to open

A file of a machine (onager.py) has: build(works), which adds its pieces with the bone each hangs on; BONES; and what stage.py needs for its actions.

Baking: each piece is taken out of the machine, so that none is in the light of another, and baked with its own bolts and edges. What the pieces shade of each other
is baked once more with the machine in one piece, on its ground.
"""
import importlib
import math
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import craft
import hard
import maps

WORK = os.environ.get('STUDIO_WORK') or os.path.join(HERE, 'work')
SIDE = int(os.environ.get('MACHINE_SIDE', 1024))  # pixels of the picture as it is baked
APART = 9.0  # metres between pieces while they are baked
GAME = 0.64 * 1.015  # units of the map for a metre of a person on foot, as in export.py


class Part:
    def __init__(self, bit, bone, copies, weights): self.bit, self.bone, self.copies, self.weights = bit, bone, copies, weights

    def places(self, for_far=False):
        """(where, bone) of each time the piece is there, from where it was built"""
        for m, bone in [(Matrix.Identity(4), self.bone), *self.copies]:
            for a in [Matrix.Identity(4), *([] if for_far and self.bit.far_whole else self.bit.around)]: yield m @ a, bone


class Works:
    """The pieces of a machine. Whoever builds it adds them: on which bone, and where else the same piece is."""
    def __init__(self, name, scale):
        """[scale]: units of the map for a metre of the real thing"""
        self.name, self.scale, self.parts = name, scale, []

    def add(self, bone, bits, at=None, copies=(), weights=None, **change):
        """
        [at]: a matrix, or a place. [copies]: further (matrix from here to there, bone), which share the picture. [weights]: function of the place → {bone: share}, for ropes.
        [change]: far=None and so on, for all of these pieces
        """
        bits = list(bits)
        if at is not None: hard.put(bits, at if isinstance(at, Matrix) else Matrix.Translation(at))
        flipped = set()
        for bit in bits:
            for key, value in change.items(): setattr(bit, key, value)
            for o in bit.things():
                # Whatever was mirrored to get here would be baked inside out: the mirror goes into the mesh, where it can be seen to
                if o.matrix_world.determinant() < 0:
                    mirror = Matrix.Diagonal((-1, 1, 1, 1))
                    if o.data.name not in flipped:
                        flipped.add(o.data.name)
                        o.data.transform(mirror)
                        o.data.flip_normals()
                    o.matrix_world = o.matrix_world @ mirror
            self.parts.append(Part(bit, bone, [(m, b or bone) for m, b in copies], weights))
        return bits

    def mirrored(self, bone, bits, at=None, other=None, **more):
        """On both sides: the right one is the left one's mirror image"""
        return self.add(bone, bits, at, copies=[(Matrix.Diagonal((-1, 1, 1, 1)), other or bone)], **more)


def told(works):
    """Writes into every tall mesh what its material asks: the place in the piece, which piece it is, and the place in the whole machine, for stripes and streaks that do not stop at a seam"""
    import random
    for t in {t.name: t for p in works.parts for t in p.bit.tall}.values():
        n = len(t.data.vertices)
        co = np.empty(n * 3, np.float32)
        t.data.vertices.foreach_get('co', co)
        m = np.array(t.matrix_world)
        facing = np.empty(n * 3, np.float32)
        t.data.vertex_normals.foreach_get('vector', facing)
        if any(s.material and s.material.get('grain') for s in t.material_slots):
            # Wood is cut along its grain: whatever way a piece lies in its own axes, the longest is z for what asks for the grain
            size = np.ptp(co.reshape(-1, 3), axis=0)
            if size[2] < 0.6 * size.max():
                turn = [2, 1, 0] if size[0] >= size[1] else [0, 2, 1]
                co_, facing = co.reshape(-1, 3)[:, turn].ravel().copy(), facing.reshape(-1, 3)[:, turn].ravel().copy()
            else: co_ = co
        else: co_ = co
        whole = (co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]).astype(np.float32).ravel()
        for name, kind, key, values in (('own', 'FLOAT_VECTOR', 'vector', co_), ('facing', 'FLOAT_VECTOR', 'vector', facing), ('whole', 'FLOAT_VECTOR', 'vector', whole), ('who', 'FLOAT', 'value', np.full(n, random.Random(t.name).random(), np.float32))):
            a = t.data.attributes.get(name) or t.data.attributes.new(name, kind, 'POINT')
            a.data.foreach_set(key, values)


# --- Baking

def _joined(objects, name):
    """One mesh in the axes of the scene, with the number of each object on its faces"""
    b = bmesh.new()
    layer = b.faces.layers.int.new('bit')
    atlas = b.loops.layers.uv.new('atlas')
    for i, (o, m) in enumerate(objects):
        part = bmesh.new()
        part.from_mesh(o.data)
        part.transform(m)
        if m.determinant() < 0: bmesh.ops.reverse_faces(part, faces=part.faces)
        me = bpy.data.meshes.new('part')
        part.to_mesh(me)
        part.free()
        before = len(b.faces)
        b.from_mesh(me)
        b.faces.ensure_lookup_table()
        for f in b.faces[before:]: f[layer] = i
        bpy.data.meshes.remove(me)
    return craft.from_bmesh(b, name)


def refine(thing, longest, whole=()):
    """
    Cuts long triangles, so that the colours at their corners can show what is baked: between zoom 1 and 3.5 the game has no other.
    [whole]: pieces to leave as they are, such as ropes stretched between two bones, which are only right at their ends
    """
    b = bmesh.new()
    b.from_mesh(thing.data)
    bmesh.ops.triangulate(b, faces=b.faces)
    of = b.faces.layers.int.get('bit')
    for _ in range(7):
        long = [e for e in b.edges if e.calc_length() > longest and not (whole and any(f[of] in whole for f in e.link_faces))]
        if not long: break
        bmesh.ops.subdivide_edges(b, edges=long, cuts=1)
        bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 3])
    b.to_mesh(thing.data)
    b.free()


def _slots(parts):
    """Pieces that have a tall mesh in common stay together"""
    slot, of = {}, []
    for p in parts:
        known = {slot[t.name] for t in p.bit.tall if t.name in slot}
        here = min(known) if known else len(set(slot.values()) | set(of))
        for name, s in list(slot.items()):
            if s in known: slot[name] = here
        of = [here if s in known else s for s in of]
        for t in p.bit.tall: slot[t.name] = here
        of.append(here)
    return of


def bake(works, reach=0.020, samples=10, longest=0.085):
    """Everything baked. Returns (arrays of the near mesh, of the far mesh, pictures as arrays)"""
    import bpy
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    parts = works.parts
    slots = _slots(parts)
    count = max(slots) + 1
    print(len(parts), 'pieces in', count, 'places,', sum(maps.count(t) for t in {t.name: t for p in parts for t in p.bit.tall}.values()), 'triangles tall')
    tall = {t.name: t for p in parts for t in p.bit.tall}

    # The low pieces, each in its place apart, unwrapped and packed
    def away(s): return Matrix.Translation(((s - count / 2) * APART, 0, 0))
    for p in parts:
        if not p.bit.low.data.uv_layers.get('atlas'): maps.unwrap(p.bit.low, 62, 0.004)
        for layer in [l.name for l in p.bit.low.data.uv_layers if l.name != 'atlas']: p.bit.low.data.uv_layers.remove(p.bit.low.data.uv_layers[layer])
    low = _joined([(p.bit.low, away(s) @ p.bit.low.matrix_world) for p, s in zip(parts, slots)], 'low')
    def owner(): return np.array([d.value for d in low.data.attributes['bit'].data])
    of = owner()
    dense = [p.bit.dense for p in parts]
    maps.pack(low, lambda f: dense[of[f.index]], margin=0.004)
    refine(low, longest / works.scale, {i for i, p in enumerate(parts) if getattr(p.bit, 'taut', False)})
    of = owner()

    outwards(parts)
    # One mesh of all tall ones: Blender looks through every one it is given for each pixel
    copies = []
    for t in tall.values():
        o = t.copy()
        o.data = t.data.copy()
        scene.collection.objects.link(o)
        o.matrix_world = away(next(s for p, s in zip(parts, slots) if t in p.bit.tall)) @ t.matrix_world
        copies.append(o)
        t.hide_render = True
    bpy.context.view_layer.update()
    high = craft.join(copies, 'tall')
    for p in parts:
        for o in (p.bit.low, p.bit.far):
            if isinstance(o, bpy.types.Object): o.hide_render = True
    scene.world = scene.world or bpy.data.worlds.new('sky')
    scene.world.light_settings.distance = 0.25
    pictures = maps.pictures(SIDE, works.name)
    _look_down(low, high, pictures, *_cage(low, tall, parts, slots, count, reach), samples)
    colour, normal, hollow, rough = (maps.pixels(pictures[k]) for k in maps.PASSES)

    # Once more in one piece: what they shade of each other, and the ground of them
    bpy.data.objects.remove(high)
    shade = low.copy()
    shade.data = low.data.copy()
    scene.collection.objects.link(shade)
    low.hide_render = True
    co = np.empty(len(shade.data.vertices) * 3, np.float32)
    shade.data.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    vertex_of = np.zeros(len(co), int)
    for f in shade.data.polygons:
        for v in f.vertices: vertex_of[v] = of[f.index]
    co[:, 0] -= np.array([(s - count / 2) * APART for s in slots])[vertex_of]
    shade.data.vertices.foreach_set('co', co.ravel())
    shade.data.update()
    others = [(p.bit.low, m @ p.bit.low.matrix_world) for p in parts for i, (m, _) in enumerate(p.places()) if i]
    if others: _joined(others, 'others')
    ground = craft.from_bmesh(_plane(30), 'ground')
    scene.world.light_settings.distance = 1.2
    image = bpy.data.images.new('shade', SIDE, SIDE, alpha=False, float_buffer=False)
    image.colorspace_settings.name, image.generated_color = 'Non-Color', (1, 1, 1, 1)
    _bake_shade(shade, image, samples * 3)
    hollow = hollow * (0.25 + 0.75 * maps.pixels(image))
    bpy.data.objects.remove(shade)
    bpy.data.objects.remove(ground)
    if others: bpy.data.objects.remove(bpy.data.objects['others'])
    for t in tall.values(): t.hide_render = False
    # Dirt stays where no hand and no rain gets to
    dirt = np.clip(1 - hollow[:, :, :1], 0, 1) ** 2
    colour = colour * (1 - 0.35 * dirt) + np.array((0.36, 0.30, 0.235)) * 0.35 * dirt * colour.mean(2, keepdims=True) * 1.6
    near = arrays(works, low, of, slots, count)
    middle = near['uv'][near['loops']].mean(1)
    inwards = normal[np.clip((middle[:, 1] * SIDE).astype(int), 0, SIDE - 1), np.clip((middle[:, 0] * SIDE).astype(int), 0, SIDE - 1), 2] < 0.5
    for i in np.unique(near['bits'][inwards]):
        bad, all_ = int((near['bits'][inwards] == i).sum()), int((near['bits'] == i).sum())
        if bad > 0.25 * all_: print('RELIEF INWARDS:', works.parts[i].bit.low.name, bad, 'of', all_)
    shade = hollow[np.clip((middle[:, 1] * SIDE).astype(int), 0, SIDE - 1), np.clip((middle[:, 0] * SIDE).astype(int), 0, SIDE - 1), 0]
    for i in np.unique(near['bits']):
        if shade[near['bits'] == i].mean() < 0.16: print('IN THE DARK:', works.parts[i].bit.low.name, round(float(shade[near['bits'] == i].mean()), 2))
    return near, far(works, low, of, slots, count, colour, hollow), dict(colour=colour, normal=normal, hollow=hollow, rough=rough[:, :, :1])


def _cage(low, tall, parts, slots, count, reach, most=0.16, near=0.23):
    """What the rays set out from. A box that stands further out than they begin would be looked at from inside, and comes out pitch black: there they begin further out.
    Returns (the cage, how far the longest ray has to go)"""
    from mathutils.bvhtree import BVHTree
    from mathutils.kdtree import KDTree
    here, normals = [v.co.copy() for v in low.data.vertices], [n.vector.copy() for n in low.data.corner_normals]
    tree = BVHTree.FromPolygons(here, [f.vertices[:] for f in low.data.polygons])
    proud = []
    for p, s in zip(parts, slots):
        shift = Vector(((s - count / 2) * APART, 0, 0))
        for t in p.bit.tall:
            vs = t.data.vertices
            for v in list(vs)[::max(1, len(vs) // 3000)]:
                c = t.matrix_world @ v.co + shift
                at, n, _, far = tree.find_nearest(c)
                if at is not None and reach * 0.8 < far < most and (c - at).dot(n) > 0.75 * far: proud.append((at, far))
    known = KDTree(max(1, len(proud)))
    for i, (at, _) in enumerate(proud): known.insert(at, i)
    known.balance()
    out = [max([reach] + [proud[i][1] + 0.010 for _, i, _ in known.find_range(c, near)]) if proud else reach for c in here]
    verts, faces = [], []
    for f in low.data.polygons:
        faces.append(tuple(range(len(verts), len(verts) + len(f.vertices))))
        verts += [here[v] + normals[l] * out[v] for v, l in zip(f.vertices, f.loop_indices)]
    data = bpy.data.meshes.new('cage')
    data.from_pydata(verts, [], faces)
    cage = bpy.data.objects.new('cage', data)
    bpy.context.scene.collection.objects.link(cage)
    cage.matrix_world = low.matrix_world
    cage.hide_render = True
    print(len(proud), 'places stand proud, rays from up to', round(max(out), 3))
    return cage, max(out) + 1.2 * reach


def _look_down(low, high, pictures, cage, longest, samples):
    """maps.bake with a cage of our own"""
    scene = bpy.context.scene
    scene.render.engine, scene.cycles.device, scene.cycles.use_denoising = 'CYCLES', 'CPU', False
    m = bpy.data.materials.new('baked')
    m.use_nodes = True
    node = m.node_tree.nodes.new('ShaderNodeTexImage')
    node.name = 'target'
    m.node_tree.nodes.active = node
    low.visible_diffuse = low.visible_glossy = low.visible_shadow = low.visible_transmission = low.visible_volume_scatter = False
    was, slots = list(low.data.materials), [p.material_index for p in low.data.polygons]
    low.data.materials.clear()
    low.data.materials.append(m)
    low.data.uv_layers.active = low.data.uv_layers['atlas']
    low.data.uv_layers['atlas'].active_render = True
    bpy.ops.object.select_all(action='DESELECT')
    high.select_set(True)
    low.select_set(True)
    bpy.context.view_layer.objects.active = low
    common = dict(use_selected_to_active=True, use_cage=True, cage_object=cage.name, max_ray_distance=longest, margin=0, use_clear=False, target='IMAGE_TEXTURES')
    kinds = dict(colour=dict(type='DIFFUSE', pass_filter={'COLOR'}), normal=dict(type='NORMAL', normal_space='TANGENT'), rough=dict(type='ROUGHNESS'), hollow=dict(type='AO'))
    others = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render and o not in (low, high, cage)]
    for name in maps.PASSES:
        for o in others: o.hide_render = name != 'hollow'  # only shade needs them, and they take long to sort
        node.image = pictures[name]
        scene.cycles.samples = samples if name == 'hollow' else 4
        bpy.ops.object.bake(**kinds[name], **common)
    for o in others: o.hide_render = False
    bpy.data.objects.remove(cage)
    low.data.materials.clear()
    for x in was: low.data.materials.append(x)
    low.data.polygons.foreach_set('material_index', slots)


def outwards(parts):
    """An open shape, such as a tube without ends, does not tell Blender which side is out. Baked the wrong way round it is black in the game: the low one knows."""
    from mathutils.bvhtree import BVHTree
    done = set()
    for p in parts:
        low = p.bit.low
        m = low.matrix_world
        tree = BVHTree.FromPolygons([m @ v.co for v in low.data.vertices], [f.vertices[:] for f in low.data.polygons])
        for t in p.bit.tall:
            if t.data.name in done: continue
            done.add(t.data.name)
            n, agree = t.matrix_world.to_3x3().inverted().transposed() * (1 if t.matrix_world.determinant() > 0 else -1), []
            faces = t.data.polygons
            for f in list(faces)[::max(1, len(faces) // 160)]:
                hit = tree.find_nearest(t.matrix_world @ f.center)
                if hit[0] is not None: agree.append((n @ f.normal).normalized().dot(hit[1]))
            agree.sort()
            if agree and agree[len(agree) // 2] < -0.3:
                t.data.flip_normals()
                print('turned outside out:', t.name)


def _plane(size):
    b = bmesh.new()
    bmesh.ops.create_grid(b, x_segments=1, y_segments=1, size=size)
    return b


def _bake_shade(low, image, samples):
    scene = bpy.context.scene
    m = bpy.data.materials['baked']
    m.node_tree.nodes['target'].image = image
    low.data.materials.clear()
    low.data.materials.append(m)
    low.data.uv_layers.active = low.data.uv_layers['atlas']
    bpy.ops.object.select_all(action='DESELECT')
    low.select_set(True)
    bpy.context.view_layer.objects.active = low
    scene.cycles.samples = samples
    bpy.ops.object.bake(type='AO', margin=6, use_clear=False, target='IMAGE_TEXTURES')


def _mesh_arrays(m):
    m.calc_loop_triangles()
    n = len(m.loop_triangles)
    def take(data, key, count, kind, wide):
        a = np.empty(count * wide, kind)
        data.foreach_get(key, a)
        return a.reshape(-1, wide) if wide > 1 else a
    return dict(places=take(m.vertices, 'co', len(m.vertices), np.float32, 3).astype(float), normals=take(m.corner_normals, 'vector', len(m.loops), np.float32, 3).astype(float),
                triangles=take(m.loop_triangles, 'vertices', n, np.int32, 3), loops=take(m.loop_triangles, 'loops', n, np.int32, 3), faces=take(m.loop_triangles, 'polygon_index', n, np.int32, 1))


def _assemble(works, of_parts):
    """[(arrays of a piece in the axes of the scene, matrix, bone, part, far?)] as one"""
    places, normals, uvs, triangles, kinds, teams, weights, bits = [], [], [], [], [], [], [], []
    at = corner = 0
    loops = []
    for a, m, bone, i, kind in of_parts:
        p = works.parts[i]
        n3 = np.array(m.to_3x3().inverted().transposed())
        co = a['places'] @ np.array(m.to_3x3()).T + np.array(m.translation)
        nn = a['normals'] @ n3.T
        nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
        t, l = a['triangles'], a['loops']
        if m.determinant() < 0: t, l = t[:, ::-1], l[:, ::-1]
        places.append(co)
        normals.append(nn)
        uvs.append(a['uv'])
        triangles.append(t + at)
        loops.append(l + corner)
        kinds += [kind] * len(t)
        teams += [p.bit.team] * len(t)
        bits += [i] * len(t)
        weights += [p.weights(Vector(c)) for c in co] if p.weights else [{bone: 1.0}] * len(co)
        at += len(co)
        corner += len(nn)
    return dict(places=np.concatenate(places), normals=np.concatenate(normals), uv=np.concatenate(uvs), triangles=np.concatenate(triangles), loops=np.concatenate(loops), faces=np.arange(len(kinds)),
                kinds=np.array(kinds), team=np.array(teams, float), weights=weights, bits=np.array(bits))


def arrays(works, low, of, slots, count):
    """The near mesh with everything that is there more than once"""
    m = low.data
    a = _mesh_arrays(m)
    uv = np.empty(len(m.loops) * 2, np.float32)
    m.uv_layers['atlas'].data.foreach_get('uv', uv)
    uv = uv.reshape(-1, 2).astype(float)
    a['places'][:, 0] -= 0
    out = []
    bit_of = of[a['faces']]
    for i, p in enumerate(works.parts):
        mine = np.flatnonzero(bit_of == i)
        if not len(mine) or not getattr(p.bit, 'near', True): continue  # there for the far mesh only
        v, t = np.unique(a['triangles'][mine], return_inverse=True)
        l, k = np.unique(a['loops'][mine], return_inverse=True)
        co = a['places'][v].copy()
        co[:, 0] -= (slots[i] - count / 2) * APART
        piece = dict(places=co, normals=a['normals'][l], uv=uv[l], triangles=t.reshape(-1, 3), loops=k.reshape(-1, 3))
        for matrix, bone in p.places(): out.append((piece, matrix, bone, i, p.bit.made_of))
    return _assemble(works, out)


def far(works, low, of, slots, count, colour, hollow):
    """For afar: each piece as it is, or its simpler twin, or nothing. Colours in the corners, taken from the picture around the nearest place of the piece itself."""
    from matter_more import afar
    lit = blurred(colour * np.sqrt(0.30 + 0.70 * hollow[:, :, :1]), SIDE // 90)
    m = low.data
    a = _mesh_arrays(m)
    uv = np.empty(len(m.loops) * 2, np.float32)
    m.uv_layers['atlas'].data.foreach_get('uv', uv)
    uv = uv.reshape(-1, 2)
    bit_of = of[a['faces']]
    out = []
    for i, p in enumerate(works.parts):
        if p.bit.far is None: continue
        o = p.bit.low if p.bit.far == 'low' else p.bit.far
        twin = _joined([(o, o.matrix_world)], 'twin')
        twin.data.set_sharp_from_angle(angle=math.radians(40))
        d = _mesh_arrays(twin.data)
        bpy.data.objects.remove(twin)
        mine = np.flatnonzero(bit_of == i)
        shift = np.array(((slots[i] - count / 2) * APART, 0, 0))
        corners = a['places'][a['triangles'][mine]] - shift
        tree = BVHTree.FromPolygons([tuple(c) for c in corners.reshape(-1, 3)], [(3 * k, 3 * k + 1, 3 * k + 2) for k in range(len(mine))])
        where = uv[a['loops'][mine]]
        colors = np.full((len(d['normals']), 3), 0.3)
        for t, l in zip(d['triangles'], d['loops']):
            middle = d['places'][t].mean(0)
            for v, k in zip(t, l):
                spot = d['places'][v] * 0.72 + middle * 0.28
                hit, _, f, _ = tree.find_nearest(Vector(spot))
                if f is None: continue
                A, B, C = corners[f]
                w = _inside(np.array(hit), A, B, C)
                x, y = np.clip((where[f] * w[:, None]).sum(0) * SIDE, 0, SIDE - 1).astype(int)
                colors[k] = lit[y, x]
        d['uv'] = colors  # carried along the same way
        for matrix, bone in p.places(for_far=True): out.append((d, matrix, bone, i, afar(p.bit.made_of)))
    whole = _assemble(works, out)
    whole['colors'] = np.clip(whole.pop('uv'), 0, 1)
    return whole


def tints(d):
    """
    The colours of the far mesh once more, from the finished pictures: of each corner what is around the nearest place of the same piece, and of nothing else. Thin pieces lie in thin strips of the picture, and with the
    empty ground between the strips mixed in, a trebuchet was dark as chocolate from afar and grey oak from near.
    """
    side = d['colour'].shape[0]
    lit = d['colour'] * np.sqrt(0.30 + 0.70 * d['hollow'][:, :, :1])
    covered = np.zeros((side, side), bool)
    uv = d['near_uv'][d['near_loops']] * side
    for a, b, c in uv:
        x0, y0 = np.maximum(0, np.floor(np.minimum(np.minimum(a, b), c)).astype(int))
        x1, y1 = np.minimum(side - 1, np.ceil(np.maximum(np.maximum(a, b), c)).astype(int))
        y, x = np.mgrid[y0:y1 + 1, x0:x1 + 1]
        x, y = x + 0.5, y + 0.5
        e = [(q[0] - p[0]) * (y - p[1]) - (q[1] - p[1]) * (x - p[0]) for p, q in ((a, b), (b, c), (c, a))]
        covered[y0:y1 + 1, x0:x1 + 1] |= ((e[0] >= 0) & (e[1] >= 0) & (e[2] >= 0)) | ((e[0] <= 0) & (e[1] <= 0) & (e[2] <= 0))
    r = side // 170
    soft = blurred(lit * covered[:, :, None], r) / np.maximum(blurred(covered[:, :, None].astype(float), r), 0.02)
    corners = d['near_places'][d['near_triangles']]
    out = np.array(d['far_colors'], dtype=float)
    for bit in np.unique(d['far_bits']):
        mine = np.flatnonzero(d['near_bits'] == bit)
        if not len(mine): continue
        tree = BVHTree.FromPolygons([tuple(c) for c in corners[mine].reshape(-1, 3)], [(3 * k, 3 * k + 1, 3 * k + 2) for k in range(len(mine))])
        for f in np.flatnonzero(d['far_bits'] == bit):
            t, l = d['far_triangles'][f], d['far_loops'][f]
            middle = d['far_places'][t].mean(0)
            for v, k in zip(t, l):
                hit, _, g, _ = tree.find_nearest(Vector(d['far_places'][v] * 0.66 + middle * 0.34))
                if g is None: continue
                w = _inside(np.array(hit), *corners[mine[g]])
                x, y = np.clip((uv[mine[g]] * w[:, None]).sum(0), 0, side - 1).astype(int)
                out[k] = soft[y, x]
    return np.clip(out, 0, 1)


def _inside(p, a, b, c):
    v0, v1, v2 = b - a, c - a, p - a
    d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
    den = d00 * d11 - d01 * d01
    if abs(den) < 1e-12: return np.array((1.0, 0, 0))
    v, w = (d11 * d20 - d01 * d21) / den, (d00 * d21 - d01 * d20) / den
    out = np.clip(np.array((1 - v - w, v, w)), 0, 1)
    return out / out.sum()


def blurred(picture, r):
    """Box of 2 r + 1, along both ways"""
    for axis in (0, 1):
        pad = [(0, 0)] * 3
        pad[axis] = (r + 1, r)
        s = np.cumsum(np.pad(picture, pad, mode='edge'), axis)
        n = picture.shape[axis]
        picture = (np.take(s, np.arange(2 * r + 1, 2 * r + 1 + n), axis) - np.take(s, np.arange(0, n), axis)) / (2 * r + 1)
    return picture


def body(name, only_build=False):
    import time
    began = time.time()
    if not only_build and os.path.exists(f'{WORK}/{name}-body.npz'): os.remove(f'{WORK}/{name}-body.npz')  # so that nobody takes the old one if this fails
    unit = importlib.import_module(name)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    works = Works(name, unit.SCALE)
    unit.build(works)
    os.makedirs(WORK, exist_ok=True)
    bpy.context.view_layer.update()
    told(works)
    tall = {t.name: t for p in works.parts for t in p.bit.tall}.values()
    print(f'built in {time.time() - began:.0f} s:', len(works.parts), 'pieces,', len(tall), 'tall meshes of', sum(maps.count(t) for t in tall), 'triangles')
    if only_build:  # with its twins, for a look at the whole
        outwards(works.parts)
        there = set()  # several low pieces may look at the same tall one
        for p in works.parts:
            for i, (m, _) in enumerate(p.places()):
                if not i: continue
                for t in p.bit.tall:
                    key = (t.name, *(round(x, 3) for row in m for x in row))
                    if key in there: continue
                    there.add(key)
                    o = t.copy()
                    scene = bpy.context.scene.collection.objects.link(o)
                    o.matrix_world = m @ t.matrix_world
                    if o.matrix_world.determinant() < 0:  # the materials ask for edges and hollows, and take a mirrored thing for one turned inside out
                        o.data = t.data.copy()
                        o.data.transform(o.matrix_world)
                        o.data.flip_normals()
                        o.matrix_world = Matrix.Identity(4)
        bpy.ops.wm.save_as_mainfile(filepath=f'{WORK}/{name}-tall.blend')
        print(f'saved after {time.time() - began:.0f} s')
        return
    near, away, pictures = bake(works, **getattr(unit, 'BAKE', {}))
    out = {'near_' + k: v for k, v in near.items() if k != 'weights'}
    out.update({'far_' + k: v for k, v in away.items() if k != 'weights'})
    bones = list(unit.BONES)
    for kind, mesh in (('near', near), ('far', away)): out[kind + '_bones'] = np.array([[w.get(b, 0.0) for b in bones] for w in mesh['weights']])
    out['far_colors'] = tints({**out, **pictures})
    np.savez_compressed(f'{WORK}/{name}-body.npz', **out, **pictures)
    print(name, 'near', len(near['triangles']), 'far', len(away['triangles']))


def people_colors(d):
    from unit import corner_colors
    return corner_colors(d)


if __name__ == '__main__':
    what = sys.argv[2]
    if what in ('body', 'build'): body(sys.argv[1], what == 'build')
    elif what == 'tint':  # only the colours from afar
        kept = dict(np.load(f'{WORK}/{sys.argv[1]}-body.npz', allow_pickle=True))
        before, kept['far_colors'] = kept['far_colors'], tints(kept)
        np.savez_compressed(f'{WORK}/{sys.argv[1]}-body.npz', **kept)
        print('from afar', before.mean(0).round(3), 'to', kept['far_colors'].mean(0).round(3), 'the near ones', people_colors(kept).mean(0).round(3))
    else:
        import stage
        if what == 'man': stage.man(sys.argv[1], int(sys.argv[3]))
        elif what == 'act': stage.act(sys.argv[1], *sys.argv[3:])
        else: stage.join(sys.argv[1], *sys.argv[3:])
