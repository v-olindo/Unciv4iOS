"""
From a ship modelled in Blender (shipwright.py, galleys.py, boats.py, sailing.py) to a model of the game:
  blender/bin/python studio/shipyard.py trireme          models, bakes, rigs, writes the model, its pictures and blend/trireme.blend
  blender/bin/python studio/shipyard.py trireme draft    the same with small, quick pictures
  blender/bin/python studio/shipyard.py trireme rig      with the pictures of the last time, if only bones, weights or clips are others
  blender/bin/python studio/shipyard.py trireme check    without pictures and without touching the game's files, for shipcheck.py trireme
  blender/bin/python studio/shipyard.py trireme look     only builds and keeps <work>/trireme.blend, to look at with shiplook.py
What people have in unit.py, for things that are many pieces on few bones: hulls that are the same on both sides are baked once, oars and crews are placed many times, spars and ropes
lie on a swatch of their timber or hemp. A sail has two shapes of the simulation, which a bone blends between.
"""
import importlib
import json
import math
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.kdtree import KDTree
import craft
import maps
import rig as rigging

WORK = os.environ.get('STUDIO_WORK') or os.path.join(HERE, 'work')
BLENDS = os.path.join(HERE, 'blend')
FPS = 30
# What the exporter knows by another name
KNOWN_AS = {'rope': 'wool', 'pitch': 'horn', 'paint': 'hull paint', 'black iron': 'wood'}  # guns and anchors are tarred or painted, and do not flash like bare metal


class Swatch:
    """A piece of timber, hemp or paint that whatever is made of it shares: [long] x [wide] metres, grain along its length"""
    def __init__(self, name, material, made_of='wood', long=2.4, wide=0.30, tall=None):
        self.name, self.material, self.made_of, self.long, self.wide, self.tall = name, material, made_of, long, wide, tall
        self.at = None

    def lay(self, k):
        """(low, [tall])"""
        where = Vector((k * 3.0, 0, -60))
        def plane(x, y, name):
            b = bmesh.new()
            layer = b.loops.layers.uv.new('atlas')
            grain = b.loops.layers.uv.new('grain')
            verts = [b.verts.new((px * x / 2, py * y / 2, 0)) for px, py in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            f = b.faces.new(verts)
            for l in f.loops: l[layer].uv = l[grain].uv = (l.vert.co.y, l.vert.co.x)
            b.normal_update()
            return craft.move(craft.from_bmesh(b, name), at=where)
        low = plane(self.wide, self.long, 'swatch ' + self.name)
        if self.tall: tall = [craft.move(t, at=where) for t in self.tall(self.long * 1.1, self.wide * 1.1)]
        else:
            tall = [plane(self.wide * 1.2, self.long * 1.2, 'swatch of ' + self.name)]
            tall[0].data.materials.append(self.material)
        return low, tall


class Piece:
    """
    [low]: what the phone draws, in metres of the ship or around its own origin if it has [places] (matrices, or (matrix, bone)). [tall]: what is baked onto it, or a [swatch] instead.
    [on]: a bone, or a function from a place on the ship to {bone: weight}. [team]: 1 its own colour, 0.5 and 0 those of the nation, or a function of a face.
    [far]: what stands for it from afar: a share of its triangles, a list of objects that are made where it is, a tuple of objects to be put in each of its places, or None. [every]: only each so many of its places then. [mirror]: the other side of the ship is the same.
    """
    def __init__(self, name, low, tall=None, made_of='wood', on='hull', team=1.0, swatch=None, places=None, mirror=False, far=None, every=1, larger=1.0, reach=0.10, sharp=45, both=False,
                 alone=False, shade=None, near=True):
        self.name, self.low, self.made_of, self.on, self.team, self.swatch, self.mirror = name, low, made_of, on, team, swatch, mirror
        self.tall = tall if isinstance(tall, list) else [tall] if tall else []
        self.places = [p if isinstance(p, tuple) else (p, None) for p in (places or [Matrix.Identity(4)])]
        self.far, self.every, self.larger, self.reach, self.sharp, self.both, self.shade, self.near = far, every, larger, reach, sharp, both, shade, near
        self.alone = alone or bool(places)


class Ship:
    """What the file of a family gives: [pieces], [bones] {name: (parent, place)}, [actions](rig) → {clip: action}, [model]: its name in the game, [also]: others that look the same."""
    def __init__(self, model, pieces, bones, actions, length, flags=(), also=(), picture=768, far=3600, hull_of=None):
        self.model, self.pieces, self.bones, self.actions, self.also, self.flags, self.picture, self.far = model, pieces, bones, actions, also, flags, picture, far
        # [length]: of the finished model in the game's units, from the foremost to the last thing of its hull
        self.length, self.hull_of = length, hull_of


def soft(thing, degrees):
    """Edges sharper than that stay sharp"""
    thing.data.polygons.foreach_set('use_smooth', [True] * len(thing.data.polygons))
    if degrees: thing.data.set_sharp_from_angle(angle=math.radians(degrees))
    if 'look' in thing.data.attributes: thing.data.normals_split_custom_set_from_vertices([d.vector[:] for d in thing.data.attributes['look'].data])


def laid_out(thing):
    """'atlas' in metres, each face seen from the side it looks to, for what has none and lies on a swatch"""
    layer = thing.data.uv_layers.new(name='atlas').data
    for f in thing.data.polygons:
        n = [abs(c) for c in f.normal]
        k = n.index(max(n))
        for l in f.loop_indices:
            p = thing.data.vertices[thing.data.loops[l].vertex_index].co
            layer[l].uv = (p.z, p.y) if k == 0 else (p.z, p.x) if k == 1 else (p.y, p.x)


def teams(piece, thing):
    data = thing.data
    if 'team' in data.attributes: return [d.value for d in data.attributes['team'].data]
    return [piece.team(f) for f in data.polygons] if callable(piece.team) else [piece.team] * len(data.polygons)


def kinds(piece, thing):
    from crew import MADE
    data = thing.data
    names = [MADE[d.value] for d in data.attributes['made'].data] if 'made' in data.attributes else [piece.made_of] * len(data.polygons)
    return [KNOWN_AS.get(k, k) for k in names]


def part_of(whole, number, name):
    b = bmesh.new()
    b.from_mesh(whole.data)
    layer = b.faces.layers.int['piece']
    bmesh.ops.delete(b, geom=[f for f in b.faces if f[layer] != number], context='FACES')
    return craft.from_bmesh(b, name)


def on_its_place(plain, low, part):
    """[plain] with its 'atlas' moved to where that of [part], which is [low] on the picture, has gone"""
    def spots(thing, layer): return {tuple(round(c, 4) for c in thing.data.vertices[l.vertex_index].co): layer[l.index].uv[:] for l in thing.data.loops}
    was, now = spots(low, low.data.uv_layers['atlas'].data), spots(part, part.data.uv_layers['atlas'].data)
    both = [k for k in was if k in now]
    move, _, _, _ = np.linalg.lstsq(np.array([(*was[k], 1.0) for k in both]), np.array([now[k] for k in both]), rcond=None)
    layer = plain.data.uv_layers['atlas'].data
    uv = np.zeros(len(layer) * 2, np.float32)
    layer.foreach_get('uv', uv)
    layer.foreach_set('uv', (np.column_stack((uv.reshape(-1, 2), np.ones(len(layer)))) @ move).astype(np.float32).ravel())
    soft(plain, 0)
    plain.hide_render = False
    return plain


def fold(x, size): return 0.02 + 0.96 * (1 - abs((x / size) % 2 - 1))


class Arrays:
    """Meshes of all pieces one after the other, as the exporter takes them"""
    def __init__(self):
        self.places, self.normals, self.triangles, self.loops, self.faces = [], [], [], [], []
        self.kinds, self.team, self.weights, self.uv, self.colors, self.owner = [], [], [], [], [], []
        self.instances, self.places_of = [], []  # of each face: the how manyeth thing that was added; and of each of those: (piece, matrix, mirrored, back)

    def add(self, thing, number, matrix, kind, team, on, uv=None, mirrored=False, back=False, color=None):
        m = thing.data
        m.calc_loop_triangles()
        turn = matrix.to_3x3().inverted().transposed()
        flip = Matrix.Scale(-1, 4, (1, 0, 0)) if mirrored else Matrix.Identity(4)
        first, loops, faces = len(self.places), len(self.normals), len(self.kinds)
        spots = [flip @ (matrix @ v.co) for v in m.vertices]
        self.places += spots
        self.weights += [({on: 1.0} if isinstance(on, str) else on(p)) for p in spots]
        flipn = flip.to_3x3()
        sign = -1 if back else 1
        self.normals += [sign * (flipn @ (turn @ Vector(n.vector))).normalized() for n in m.corner_normals]
        turned = (mirrored != back) != (matrix.determinant() < 0)
        for t in m.loop_triangles:
            a, l = list(t.vertices), list(t.loops)
            if turned: a.reverse(); l.reverse()
            self.triangles.append([first + i for i in a])
            self.loops.append([loops + i for i in l])
            self.faces.append(faces + t.polygon_index)
        self.kinds += kind
        self.team += list(team)
        self.owner += [number] * len(m.polygons)
        self.instances += [len(self.places_of)] * len(m.polygons)
        self.places_of.append((number, [list(r) for r in matrix], mirrored, back))
        self.uv += uv if uv is not None else [(0.0, 0.0)] * len(m.loops)
        if color is not None: self.colors += color if isinstance(color, list) else [color] * len(m.loops)

    def count(self): return len(self.triangles)


class _Mesh:
    """What export.rows_of needs of a mesh"""
    class Triangle:
        def __init__(self, loops, vertices, face): self.loops, self.vertices, self.polygon_index = loops, vertices, face
    class Normal:
        def __init__(self, v): self.vector = v
    def __init__(self, a):
        self.corner_normals = [self.Normal(n) for n in a.normals]
        self.loop_triangles = [self.Triangle(*t) for t in zip(a.loops, a.triangles, a.faces)]
    def calc_loop_triangles(self): pass


def armature(bones):
    """One bone for each, pointing up, so that what is keyed is in the axes of the ship"""
    data = bpy.data.armatures.new('ship')
    rig = bpy.data.objects.new('ship rig', data)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    for name, (parent, at) in bones.items():
        e = data.edit_bones.new(name)
        e.head = Vector(at)
        e.tail = e.head + Vector((0, 0, 1.0))
        if parent: e.parent = data.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    for p in rig.pose.bones: p.rotation_mode = 'QUATERNION'
    return rig


class Act:
    """
    One clip, set like an animator does: act.key(second, bone=(moved x, y, z) or (x, y, z, pitch, yaw, roll)), what is not named keeps its last key. Axes of the ship: x port, y astern,
    z up; degrees, pitch: bow up, yaw: bow to port, roll: over to port.
    """
    def __init__(self, rig, name, seconds, cyclic=False, easing='BEZIER'):
        self.rig, self.seconds, self.cyclic, self.easing, self.name = rig, seconds, cyclic, easing, name
        rig.animation_data_create()
        self.action = bpy.data.actions.new(name)
        self.action.use_fake_user = True
        rig.animation_data.action = self.action
        for p in rig.pose.bones: p.matrix_basis = Matrix.Identity(4)
        for p in rig.pose.bones: self._set(p.name, (0, 0, 0), 0)

    def _set(self, bone, how, frame):
        p = self.rig.pose.bones[bone]
        x, y, z, pitch, yaw, roll = (*how, 0, 0, 0)[:6]
        rest = self.rig.data.bones[bone].matrix_local.to_3x3()
        turn = Matrix.Rotation(math.radians(yaw), 3, 'Z') @ Matrix.Rotation(math.radians(-pitch), 3, 'X') @ Matrix.Rotation(math.radians(roll), 3, 'Y')
        q = (rest.inverted() @ turn @ rest).to_quaternion()
        if q.dot(p.rotation_quaternion) < 0: q.negate()
        p.location, p.rotation_quaternion = rest.inverted() @ Vector((x, y, z)), q
        p.keyframe_insert('location', frame=frame)
        p.keyframe_insert('rotation_quaternion', frame=frame)

    def key(self, second, **bones):
        for bone, how in bones.items():
            if bone in self.rig.pose.bones: self._set(bone, how, second * FPS)
        return self

    def done(self):
        for curve in rigging.curves(self.action):
            for k in curve.keyframe_points:
                k.interpolation, k.handle_left_type, k.handle_right_type = self.easing, 'AUTO_CLAMPED', 'AUTO_CLAMPED'
            if self.cyclic: curve.modifiers.new('CYCLES')
            curve.update()
        self.action['seconds'] = self.seconds
        return self.action


def sampled(rig, act, bones, step=2):
    """[(second, {bone: (turn against the parent as the game has it, shift or None)})]; a bone that never moves has no shift"""
    scene = bpy.context.scene
    rig.animation_data.action = act
    if act.slots: rig.animation_data.action_slot = act.slots[0]
    last = round(act['seconds'] * FPS)
    axes = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))
    rows = []
    for frame in [*range(0, last, step), last]:
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        row = {}
        for b, (parent, _) in bones.items():
            if parent: turn, moved = rigging._against(rig, b, parent)
            else:
                m = rig.pose.bones[b].matrix @ rig.data.bones[b].matrix_local.inverted()
                turn, at = m.to_3x3().normalized(), rig.data.bones[b].matrix_local.translation
                moved = m @ at - at
            q = (axes @ turn @ axes.transposed()).to_quaternion()
            row[b] = ((q.x, q.y, q.z, q.w), axes @ moved)
        rows.append((frame / FPS, row))
    for b in bones:
        moves = any(row[b][1].length > 1e-4 for _, row in rows)
        for _, row in rows: row[b] = (row[b][0], tuple(row[b][1]) if moves else None)
    return rows


def flag_rows(flags, metre, unit, names, isnear):
    """As figure.py draws them: (bone, upper corner at the pole, to the end of the cloth, down), in metres of the ship. The game paints them and lets them wave."""
    from export import axes
    import pack
    rows, order = [], []
    across, along = (8, 4) if isnear else (5, 3)
    for bone, hoist, fly, down in flags:
        a, f, d = (np.array(axes(p)) * metre for p in (hoist, fly, down))
        normal = np.cross(d, f)
        normal /= np.linalg.norm(normal)
        long, here = float(np.linalg.norm(f)), names.index(bone)
        for side in (1, -1):
            start = len(rows)
            for i in range(across + 1):
                for k in range(along + 1):
                    u, v = i / across, k / along
                    p = a + f * u + d * v + side * normal * 0.0015
                    r, g, far = round(u * 63), round(v * 63), round((0.5 + side * min(1.0, long) / 2) * 63)
                    rows.append((*(round(float(q) / unit) for q in p), *pack.folded(tuple(float(side * q) for q in normal)), g, r - g, far - g, 2, here, here, 15, 6, 3, *((0, 0) if isnear else ())))
            for i in range(across):
                for k in range(along):
                    n = start + i * (along + 1) + k
                    order += [n, n + 1, n + along + 2, n, n + along + 2, n + along + 1]
    return rows, order


def dyed(thing, piece, nation=((0.030, 0.085, 0.36), (0.80, 0.76, 0.66))):
    """What the game does with the nation's colours, for pictures of the tall meshes: each face takes those of the nearest one of the low mesh"""
    from mathutils.bvhtree import BVHTree
    low = piece.low
    told = teams(piece, low)
    if min(told) > 0.9: return
    if thing is low: values = told
    else:
        if len(thing.data.polygons) < 20000:  # or edges of what is painted would be steps
            b = bmesh.new()
            b.from_mesh(thing.data)
            bmesh.ops.subdivide_edges(b, edges=b.edges, cuts=5, use_grid_fill=True)
            b.to_mesh(thing.data)
            b.free()
        tree = BVHTree.FromPolygons([v.co.copy() for v in low.data.vertices], [tuple(f.vertices) for f in low.data.polygons])
        values = []
        for f in thing.data.polygons:
            hit = tree.find_nearest(f.center)
            values.append(told[hit[2]] if hit[2] is not None else 1.0)
    mesh = thing.data
    colors = np.ones((len(mesh.loops), 4), np.float32)
    for f, k in zip(mesh.polygons, values):
        if k < 0.9: colors[f.loop_start:f.loop_start + f.loop_total, :3] = nation[0] if k > 0.25 else nation[1]
    mesh.color_attributes.new('nation', 'FLOAT_COLOR', 'CORNER').data.foreach_set('color', colors.ravel())
    for i, slot in enumerate(list(mesh.materials)):
        if not slot or not slot.node_tree: continue
        m = mesh.materials[i] = slot.copy()
        tree_ = m.node_tree
        shader = next(n for n in tree_.nodes if n.type == 'BSDF_PRINCIPLED')
        paint, mix = tree_.nodes.new('ShaderNodeVertexColor'), tree_.nodes.new('ShaderNodeMix')
        paint.layer_name, mix.data_type, mix.blend_type = 'nation', 'RGBA', 'MULTIPLY'
        mix.inputs[0].default_value = 1.0
        given = shader.inputs['Base Color']
        if given.links: tree_.links.new(given.links[0].from_socket, mix.inputs[6])
        else: mix.inputs[6].default_value = given.default_value
        tree_.links.new(paint.outputs[0], mix.inputs[7])
        tree_.links.new(mix.outputs[2], given)


def packed(whole, larger, margin):
    """Like maps.pack, but hulls and sails stay in one piece however long they are, and lie closer together"""
    maps._edit(whole, lambda: bpy.ops.uv.average_islands_scale())
    layer = whole.data.uv_layers['atlas'].data
    for f, k in zip(whole.data.polygons, larger):
        if k != 1:
            for i in f.loop_indices: layer[i].uv *= k
    maps._edit(whole, lambda: bpy.ops.uv.pack_islands(rotate=True, margin=margin, shape_method='CONVEX'))


def whole_ship(ship):
    """Everything in its place as it was modelled, for pictures: both sides, all oars, the whole crew. What has no tall version of its own is shown as the phone has it."""
    scene = bpy.context.scene
    seen = set()
    for p in ship.pieces:
        if not p.near: continue
        things = [t for t in (getattr(p, 'show', None) if getattr(p, 'show', None) is not None else p.tall) or [p.low] if t.name not in seen]  # an eye is painted on the planks of the hull
        seen |= {t.name for t in things}
        if not p.tall:
            p.low.data.materials.clear()
            p.low.data.materials.append(p.swatch.material if p.swatch else bpy.data.materials.new('plain'))
            soft(p.low, p.sharp)
        for t in things: dyed(t, p)
        for t in things:
            for matrix, _ in p.places:
                for mirrored in ((False, True) if p.mirror else (False,)):
                    copy = bpy.data.objects.new(t.name, t.data)
                    scene.collection.objects.link(copy)
                    copy.matrix_world = (Matrix.Scale(-1, 4, (1, 0, 0)) if mirrored else Matrix.Identity(4)) @ matrix
                    copy['whole'] = 1
        for t in {p.low, *p.tall, *things}: t.hide_render = True


def make(name, draft=False, only_look=False, only_check=False, anew=True):
    module = importlib.import_module(FAMILY.get(name, name))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ship = getattr(module, name.replace(' ', '_').replace('-', '_'))()
    os.makedirs(WORK, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    for o in bpy.data.objects: o.hide_render = True  # only what is asked for is seen and throws shade
    if only_look:
        whole_ship(ship)
        bpy.ops.wm.save_as_mainfile(filepath=f'{WORK}/{name}.blend', compress=True)
        return
    side = ship.picture // 2 if draft else ship.picture * 2  # twice as fine, or what is thinner than a pixel, as seams are, would come out as dots

    # One picture for all that is not on a swatch, and for the swatches
    pieces, swatches = ship.pieces, list(dict.fromkeys(p.swatch for p in ship.pieces if p.swatch))
    lows, larger = [], {}
    for i, p in enumerate(pieces):
        soft(p.low, p.sharp)
        if p.swatch:
            if 'atlas' not in p.low.data.uv_layers: laid_out(p.low)
            continue
        if 'atlas' not in p.low.data.uv_layers: maps.unwrap(p.low)
        copy = p.low.copy()
        copy.data = p.low.data.copy()
        bpy.context.scene.collection.objects.link(copy)
        larger[i] = p.larger
        copy.data.attributes.new('piece', 'INT', 'FACE').data.foreach_set('value', [i] * len(copy.data.polygons))
        lows.append(copy)
    laid = {}
    for k, s in enumerate(swatches):
        low, tall = s.lay(k)
        laid[s] = low, tall
        number = len(pieces) + k
        low.data.attributes.new('piece', 'INT', 'FACE').data.foreach_set('value', [number])
        copy = low.copy()
        copy.data = low.data.copy()
        bpy.context.scene.collection.objects.link(copy)
        larger[number] = 1.0
        lows.append(copy)
        low.hide_render = True
    for o in lows:
        for layer in [l.name for l in o.data.uv_layers if l.name != 'atlas']: o.data.uv_layers.remove(o.data.uv_layers[layer])
    whole = craft.join(lows, 'atlas of all')
    owner = [d.value for d in whole.data.attributes['piece'].data]
    packed(whole, [larger[o] for o in owner], 4.0 / side)
    pictures = maps.pictures(side, name)
    # What was baked last time, if it lies in the same places on the picture
    uv = np.empty(len(whole.data.loops) * 2, np.float32)
    whole.data.uv_layers['atlas'].data.foreach_get('uv', uv)
    kept = f'{WORK}/{name} pictures.npz'
    before = None if anew or only_check or not os.path.exists(kept) else np.load(kept)
    if before is not None and (before['uv'].shape != uv.shape or np.abs(before['uv'] - uv).max() > 1e-5 or int(before['side']) != side): raise SystemExit(f'{name} lies differently on its picture than when that was baked')
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new('dark')
    scene.world.light_settings.distance = 1.6
    whole.hide_render = True
    parts = {}
    fixed = [t for p in pieces if not p.alone for t in p.tall]
    every = [t for p in pieces for t in p.tall] + [t for _, tall in laid.values() for t in tall]
    hidden_low = [o for p in pieces for o in [p.low, *([p.plain] if getattr(p, 'plain', None) else []), *(p.far if isinstance(p.far, (list, tuple)) else [])]]
    for o in hidden_low: o.hide_render = True
    size = {}
    for f, o in zip(whole.data.polygons, owner): size[o] = size.get(o, 0) + f.area * larger[o] ** 2
    # Small ones first: every bake runs a few pixels over its edge, and what is large must not suffer from that
    for i in sorted(larger, key=lambda k: size[k] if k < len(pieces) else 1e9):
        parts[i] = part_of(whole, i, f'part {i}')
        # Joining gave these layers to all, empty where there were none
        for layer in ('team', 'made', 'look'):
            if layer in parts[i].data.attributes and (i >= len(pieces) or layer not in pieces[i].low.data.attributes): parts[i].data.attributes.remove(parts[i].data.attributes[layer])
        if 'look' in parts[i].data.attributes: soft(parts[i], pieces[i].sharp)
        tall = pieces[i].tall if i < len(pieces) else laid[swatches[i - len(pieces)]][1]
        alone = i >= len(pieces) or pieces[i].alone
        if not tall: raise SystemExit(f'{pieces[i].name} has nothing to be baked from')
        for t in every: t.hide_render = t not in tall if alone else t not in fixed
        target = parts[i]
        if i < len(pieces) and getattr(pieces[i], 'plain', None):
            target = on_its_place(pieces[i].plain, pieces[i].low, parts[i])
            parts[i].hide_render = True  # it lies in the same place, and would keep the light off
        if not only_check and before is None: maps.bake(target, tall, pictures, pieces[i].reach if i < len(pieces) else 0.05, samples=6 if draft else 24)
        parts[i].hide_render = target.hide_render = True
    import export
    export.SORTS.update({'canvas': 0, 'hull paint': 5, 'sail': 5})
    export.matter.KINDS['sail'] = export.matter.KINDS['canvas']  # from afar sails count as painted, or the crowd would fade their colours like those of clothes
    # Colours run on over the edges of their pieces, into what is empty
    covered = maps.coverage(whole, side)
    baked = {p: maps.pixels(pictures[p]) if before is None else before[p].astype(np.float32) for p in maps.PASSES}
    if before is None and not only_check and not draft: np.savez_compressed(kept, uv=uv, side=side, **{p: a.astype(np.float16) for p, a in baked.items()})
    known = maps.found(baked['colour'], covered)
    colour, normal, hollow, rough = (maps.filled(baked[p], known, covered) for p in maps.PASSES)
    # Where the baking looked into a fold from behind it met the wrong side of the cloth
    normal[normal[:, :, 2] < 0.58] = (0.5, 0.5, 1.0)
    for k, s in enumerate(swatches):
        layer = parts[len(pieces) + k].data.uv_layers['atlas'].data
        m = parts[len(pieces) + k].data
        spot = {(m.vertices[m.loops[l].vertex_index].co.x > laid[s][0].data.vertices[0].co.x + 1e-4, m.vertices[m.loops[l].vertex_index].co.y > -s.long / 2 + 1e-4): layer[l].uv.copy() for l in range(len(m.loops))}
        corner = spot[False, False]
        s.at = corner, spot[False, True] - corner, spot[True, False] - corner  # along its length, across it

    # Everything in its place, with its picture
    near = Arrays()
    for i, p in enumerate(pieces):
        mesh = p.low if p.swatch else parts[i]
        soft(mesh, p.sharp)
        layer = mesh.data.uv_layers['atlas'].data
        if p.swatch:
            corner, along, across = p.swatch.at
            uv = [tuple(corner + along * fold(l.uv[0], p.swatch.long) + across * fold(l.uv[1], p.swatch.wide)) for l in layer]
        else: uv = [tuple(l.uv) for l in layer]
        p.uv, p.mesh = uv, mesh
        if not p.near: continue
        team, made = teams(p, mesh), kinds(p, mesh)
        for matrix, on in p.places:
            for mirrored in ((False, True) if p.mirror else (False,)):
                for back in ((False, True) if p.both else (False,)):
                    near.add(mesh, i, matrix, made, team, on or p.on, uv, mirrored, back)
    from unit import corner_colors
    d = dict(colour=colour, hollow=hollow, near_uv=np.array(near.uv), near_loops=np.array(near.loops), near_triangles=np.array(near.triangles), near_places=np.array([p[:] for p in near.places]))
    near.colors = corner_colors(d)

    # From afar: pieces thinned out or made anew, in the colours of the near ones around them
    kds, shades = {}, {}
    vertex_color = np.zeros((len(near.places), 3))
    vertex_color[np.array(near.triangles).ravel()] = near.colors[np.array(near.loops).ravel()]
    face_of = {}
    for t, f in zip(near.triangles, near.faces): face_of.setdefault(near.owner[f], set()).update(t)
    for i, verts in face_of.items():
        kd = KDTree(len(verts))
        for v in verts: kd.insert(near.places[v], v)
        kd.balance()
        kds[i] = kd
        shades[i] = tuple(np.mean([vertex_color[v] for v in verts], 0))
    away = Arrays()
    for i, p in enumerate(pieces):
        if p.far is None: continue
        things = list(p.far) if isinstance(p.far, (list, tuple)) else None
        if not things:
            thing = p.mesh.copy()
            thing.data = p.mesh.data.copy()
            bpy.context.scene.collection.objects.link(thing)
            if p.far < 1: maps.thin(thing, max(4, int(maps.count(thing) * p.far)))
            things = [thing]
        for thing in things:
            soft(thing, p.sharp)
            team, made = teams(p, thing), ['sail' if k == 'canvas' else k for k in kinds(p, thing)]
            own = isinstance(p.far, list)
            for k, (matrix, on) in enumerate(p.places):
                if k % p.every and not own: continue
                for mirrored in ((False, True) if p.mirror else (False,)):
                    for back in ((False, True) if p.both else (False,)):
                        colors = []
                        flip = -1 if mirrored else 1
                        for l in thing.data.loops:
                            if p.shade: colors.append(p.shade); continue
                            if i not in kds: raise SystemExit(f'{p.name}: nothing near to take colours from')
                            at = matrix @ thing.data.vertices[l.vertex_index].co
                            found = kds[i].find_n((at.x * flip, at.y, at.z), 6)
                            w = [1 / (q[2] + 0.05) for q in found]
                            colors.append(tuple(np.average([vertex_color[q[1]] for q in found], 0, w)))
                        away.add(thing, i, matrix, made, team, on or p.on, None, mirrored, back, colors)
                if own: break

    # The skeleton of a ship takes the place of that of people
    rig = armature(ship.bones)
    actions = ship.actions(rig)
    clips = {n: sampled(rig, a, ship.bones) for n, a in sorted(actions.items())}
    rigging.BONES.clear()
    rigging.BONES.update({b: (parent, None) for b, (parent, _) in ship.bones.items()})
    ys = [p.y for p, w in zip(near.places, near.weights)]
    size = (ship.hull_of or (max(ys) - min(ys)))
    scale = ship.length / export.METRE / size  # metres of a figure for each of the ship's
    def scaled(v): return tuple(c * scale for c in v)
    if only_check:
        open_file(name, rig, near, ship, colour, normal, pieces, f'{WORK}/check')
        return open_file(f'{name} far', rig, away, ship, colour, normal, pieces, f'{WORK}/check')
    small = {n: [(t, {b: (q, None if s is None else scaled(s)) for b, (q, s) in row.items()}) for t, row in rows] for n, rows in clips.items()}
    head = export.skeleton({b: Vector(scaled(at)) for b, (_, at) in ship.bones.items()}, [(0, 0, 0)], small, broadside=True)
    def rows(a, pictured):
        r, o = export.rows_of(_Mesh(a), [Vector(scaled(p)) for p in a.places], a.kinds, a.team, a.weights, 0, a.colors, a.uv if pictured else None)
        fr, fo = flag_rows(ship.flags, export.METRE * scale, export.UNIT, list(ship.bones), pictured)
        return r + fr, o + [len(r) + k for k in fo]
    far_rows, near_rows = rows(away, False), rows(near, True)
    assert len(near_rows[0]) < 65536, f'{len(near_rows[0])} corners'
    # Writing one model reads all others, so two ships built at the same time have to wait for each other here
    import fcntl
    with open(f'{WORK}/writing.lock', 'w') as door:
        fcntl.flock(door, fcntl.LOCK_EX)
        path = export.write(ship.model, head, far_rows, near_rows, True)
        export.same(ship.model, ship.also)
    from PIL import Image
    relief = np.concatenate((normal[:, :, :2], hollow[:, :, :1], rough[:, :, :1]), 2)
    for picture, suffix, shrink in ((colour, '', 1), (relief, '-relief', 2)):
        image = Image.fromarray((np.clip(picture[::-1], 0, 1) * 255 + 0.5).astype(np.uint8)).resize((ship.picture // shrink,) * 2, Image.LANCZOS)
        export.ktx(path[:-4] + suffix + '.ktx', image)
    np.savez_compressed(f'{WORK}/{name}.npz', colour=colour, normal=normal, hollow=hollow)
    open_file(name, rig, near, ship, colour, normal, pieces)
    import collections
    by = collections.Counter(pieces[near.owner[f]].name for f in near.faces)
    byfar = collections.Counter(pieces[away.owner[f]].name for f in away.faces)
    print(name, 'near', near.count(), 'triangles', len(near_rows[0]), 'corners; far', away.count(), '; bones', len(ship.bones), '; scale', round(scale, 4), {k: round(os.path.getsize(path[:-4] + k) / 1024) for k in ('.u3d', '.ktx', '-relief.ktx')}, 'KB')
    print(' near:', dict(by.most_common()))
    print(' far:', dict(byfar.most_common()))


def open_file(name, rig, near, ship, colour, normal, pieces, folder=BLENDS):
    """<ship>.blend to open and to look at: what the phone draws, with its pictures, on the armature with all actions"""
    for o in list(bpy.data.objects):
        if o is not rig: bpy.data.objects.remove(o)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([p[:] for p in near.places], [], near.triangles)
    mesh.polygons.foreach_set('use_smooth', [True] * len(mesh.polygons))
    mesh.normals_split_custom_set([near.normals[l] for t in near.loops for l in t])
    mesh.uv_layers.new(name='atlas').data.foreach_set('uv', np.array(near.uv)[np.array(near.loops)].ravel().astype(np.float32))
    nation = mesh.color_attributes.new('nation', 'FLOAT_COLOR', 'CORNER')
    values = np.ones((len(mesh.loops), 4), np.float32)
    for i, f in enumerate(near.faces):
        k = near.team[f]
        if k < 0.9: values[i * 3:i * 3 + 3, :3] = (0.05, 0.13, 0.45) if k > 0.25 else (0.85, 0.80, 0.70)
    nation.data.foreach_set('color', values.ravel())
    # For shipcheck.py: what each triangle belongs to
    mesh.attributes.new('instance', 'INT', 'FACE').data.foreach_set('value', [near.instances[f] for f in near.faces])
    mesh['things'] = json.dumps([[pieces[i].name, m, mirrored, back, getattr(pieces[i], 'pose', None)] for i, m, mirrored, back in near.places_of])
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(thing)
    for b in ship.bones:
        group = thing.vertex_groups.new(name=b)
        for v, w in enumerate(near.weights):
            if w.get(b, 0) > 0.001: group.add((v,), w[b], 'REPLACE')
    m = thing.modifiers.new('rig', 'ARMATURE')
    m.object = rig
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    tree = material.node_tree
    shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Roughness'].default_value = 0.7
    mix = tree.nodes.new('ShaderNodeMix')
    mix.data_type, mix.blend_type = 'RGBA', 'MULTIPLY'
    mix.inputs[0].default_value = 1.0
    paint = tree.nodes.new('ShaderNodeVertexColor')
    paint.layer_name = 'nation'
    tree.links.new(paint.outputs[0], mix.inputs[7])
    tree.links.new(mix.outputs[2], shader.inputs['Base Color'])
    n_side = colour.shape[0]
    for key, data, space in (('colour', colour, 'sRGB'), ('normal', normal, 'Non-Color')):
        image = bpy.data.images.new(f'{name} {key}', n_side, n_side)
        image.colorspace_settings.name = space
        image.pixels.foreach_set(np.concatenate((data, np.ones((n_side, n_side, 1), np.float32)), 2).astype(np.float32).ravel())
        image.file_format = 'JPEG'
        image.pack()
        node = tree.nodes.new('ShaderNodeTexImage')
        node.image = image
        if key == 'colour': tree.links.new(node.outputs[0], mix.inputs[6])
        else:
            bump = tree.nodes.new('ShaderNodeNormalMap')
            tree.links.new(node.outputs[0], bump.inputs['Color'])
            tree.links.new(bump.outputs[0], shader.inputs['Normal'])
    mesh.materials.append(material)
    rig.show_in_front = True
    rig.animation_data.action = bpy.data.actions['idle']
    if bpy.data.actions['idle'].slots: rig.animation_data.action_slot = bpy.data.actions['idle'].slots[0]
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    os.makedirs(folder, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=f'{folder}/{name}.blend', compress=True)


# In which file each ship is
FAMILY = {'trireme': 'galleys', 'galley': 'galleys', 'work boats': 'boats', 'caravel': 'sailing', 'frigate': 'sailing'}

if __name__ == '__main__': make(sys.argv[1], 'draft' in sys.argv[2:] or 'check' in sys.argv[2:], 'look' in sys.argv[2:], 'check' in sys.argv[2:], 'rig' not in sys.argv[2:])
