"""
Animals that are ridden or carry, besides the horse: from an openly licensed sculpt to a symmetrical body with a skeleton of the horse's bones, so that gaits, riders, tack and the game itself treat them alike.
camel.py and elephant.py say where the joints are, what the skin is like and what grows on it. Everybody looks along -y and stands at 0; metres.
"""
import hashlib
import inspect
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # before bmesh, which it brings along
import bmesh
import numpy as np
from mathutils import Matrix, Vector
import craft
import fetch_animals
import horse_fur as fur
import horse_rig
import horse_sculpt

WORK = os.environ.get('STUDIO_WORK') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work')


def raw(name, tall):
    """The sculpt [name] in one piece: looking along -y, its middle at y = 0, [tall] metres to its highest point"""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=fetch_animals.fetch(name))
    bpy.context.view_layer.update()
    b = bmesh.new()
    for o in set(bpy.data.objects) - before:
        if o.type == 'MESH':
            o.data.transform(o.matrix_world)
            b.from_mesh(o.data)
        bpy.data.objects.remove(o)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)  # cut up for its file
    thing = craft.from_bmesh(b, name)
    p = fur._points(thing.data)
    lo, hi = np.percentile(p, 0.05, 0), np.percentile(p, 99.95, 0)
    long = int((hi - lo)[1] > (hi - lo)[0])
    head = p[p[:, 2] > lo[2] + 0.9 * (hi[2] - lo[2])][:, long].mean() < (lo[long] + hi[long]) / 2
    turn = {(1, True): 0, (1, False): math.pi, (0, True): math.pi / 2, (0, False): -math.pi / 2}[long, bool(head)]
    middle = (lo + hi) / 2
    thing.data.transform(Matrix.Scale(tall / (hi[2] - lo[2]), 4) @ Matrix.Rotation(turn, 4, 'Z') @ Matrix.Translation((-middle[0], -middle[1], -lo[2])))
    thing.data.materials.clear()
    return thing


def mirrored(thing, side=1):
    """One half of it twice: no sculptor makes both sides alike, and mirrored weights and pictures need it"""
    b = bmesh.new()
    b.from_mesh(thing.data)
    bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 0, 0), plane_no=(-side, 0, 0), clear_outer=True, dist=1e-5)
    for v in b.verts:
        if abs(v.co.x) < 2e-4: v.co.x = 0
    bmesh.ops.mirror(b, geom=b.verts[:] + b.edges[:] + b.faces[:], axis='X', merge_dist=3e-4)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(thing.data)
    b.free()
    return thing


def even(thing, voxel, rounds=3):
    """Closed, its points equally far apart"""
    craft.modify(thing, 'REMESH', mode='VOXEL', voxel_size=voxel)
    craft.modify(thing, 'SMOOTH', factor=0.5, iterations=rounds)
    craft.settle(thing)
    craft.modify(thing, 'TRIANGULATE')
    craft.settle(thing)
    thing.data.polygons.foreach_set('use_smooth', [True] * len(thing.data.polygons))
    return thing


def put(mesh, p):
    mesh.vertices.foreach_set('co', p.astype(np.float32).ravel())
    mesh.update()


def about(p, at, far, both=True):
    """1 at a place of the left side and, with [both], the same one of the right; falling off over [far], a number or one for each axis"""
    q = np.concatenate((np.abs(p[:, :1]), p[:, 1:]), 1) if both else p
    return np.exp(-(((q - np.array(at, np.float32)) / np.array(far, np.float32)) ** 2).sum(1))


def ramp(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def flow(mesh, lies):
    """Which way hair points, from a few places where it is known: as horse_fur.flow"""
    p, n = fur._points(mesh), fur._points(mesh, 'normal')
    side = np.where(p[:, :1] >= 0, 1.0, -1.0).astype(np.float32)
    flip = np.concatenate((side, np.ones((len(p), 2), np.float32)), 1)
    q, total = p * flip, np.zeros_like(p)
    for at, way in lies: total += (1 / (((q - np.array(at, np.float32)) ** 2).sum(1) + 0.004) ** 2)[:, None] * np.array(way, np.float32)
    out = fur._unit(total) * flip
    out = fur._even(out - n * (out * n).sum(1, keepdims=True), fur._edges(mesh), 20)
    return fur._unit(out - n * (out * n).sum(1, keepdims=True))


def write(mesh, **values):
    for name, a in values.items():
        name = name.replace('_', ' ')
        old = mesh.attributes.get(name)
        if old: mesh.attributes.remove(old)
        wide = a.ndim > 1
        mesh.attributes.new(name, 'FLOAT_VECTOR' if wide else 'FLOAT', 'POINT').data.foreach_set('vector' if wide else 'value', a.astype(np.float32).ravel())


class Beast:
    """What horse.Horse offers, for another animal. Subclasses give: sculpt() → body at rest, BONES, paint(), eyes(), grown() → horse_hair.Groom, SIZE (gaits are those of a horse of 1.63 m times this), BOUND"""
    SIZE, BOUND, BARE = 1.0, {}, False

    def __init__(self, **look):
        self.look, self._groom, self.hair = look, None, dict(hair=look.get('hair', (0.1, 0.06, 0.03)), rough=look.get('rough', 0.3))
        sources = ''.join(open(sys.modules[c.__module__].__file__).read() for c in type(self).__mro__[:-1])
        name = hashlib.sha1(repr((sorted(look.items()), sources)).encode()).hexdigest()[:12]
        path = os.path.join(WORK, f'{type(self).__name__.lower()}-{name}.blend')
        if os.path.exists(path): return self._read(path)
        self.body, cage = self._kept()
        self.rig = horse_rig.armature(at=self.bones())
        horse_rig.bind(self.body, cage, self.rig, **self.BOUND)
        bpy.data.objects.remove(cage)
        mesh = self.body.data
        write(mesh, at_rest=fur._points(mesh))
        self.paint(mesh)
        mesh.materials.clear()
        mesh.materials.append(self.skin())
        self.parts = {'body': [self.body], **self.more()}
        for kind, things in self.parts.items():
            if kind != 'body': horse_rig.follow(things, self.body, self.rig, 'poll' if kind == 'eyes' else None)
            for t in things: t['kind'] = kind
        self.size = self.rig['size'] = self.SIZE
        self.tree = craft.tree_of(self.body)
        bpy.data.libraries.write(path, {self.rig, *self.things()}, compress=False)

    def _kept(self):
        name = type(self).__name__.lower()
        made = hashlib.sha1((inspect.getsource(type(self).sculpt) + inspect.getsource(raw) + inspect.getsource(even)).encode()).hexdigest()[:8]
        path = os.path.join(WORK, f'{name}-bare-{made}.blend')
        if not os.path.exists(path):
            high = self.sculpt()
            high.name = name
            bpy.data.libraries.write(path, {high, horse_sculpt.cage(high)}, compress=True)
            for o in [o for o in bpy.data.objects if o.name in (name, 'cage')]: bpy.data.objects.remove(o)
        with bpy.data.libraries.load(path) as (there, here): here.objects = [name, 'cage']
        for o in here.objects: bpy.context.collection.objects.link(o)
        return list(here.objects)

    def bones(self):
        out = {b: (p, Vector(h), Vector(t)) for b, (p, h, t) in self.SPINE.items()}
        for side, s in (('L', 1), ('R', -1)):
            for b, (p, h, t) in self.LEGS.items(): out[b + side] = (p if p in self.SPINE else p + side, Vector((h[0] * s, *h[1:])), Vector((t[0] * s, *t[1:])))
        return out

    def _read(self, path):
        import horse
        horse.Horse._read(self, path)

    things, at = (lambda self: [t for things in self.parts.values() for t in things]), (lambda self, bone, tail=False: (self.rig.data.bones[bone].tail_local if tail else self.rig.data.bones[bone].head_local).copy())

    def skin(self): return fur.under_look()

    def more(self): return {}

    def groom(self):
        if self._groom is None: self._groom = self.grown()
        return self._groom

    def sweated(self, tack, rough=0.4):
        fur.worn(self.body, tack, 0.030, rough)
        self.tack = tack

    def grow(self, count=1300000, near=None):
        """All its hair, for a picture"""
        self.parts['hair'] = ([] if self.BARE else [fur.coat(self.body, count, avoid=getattr(self, 'tack', None), near=near)]) + [*self.groom().curves()]
        return self.parts['hair']

    def to_bake(self, count=110000):
        if self.BARE: return {'coat': [self.body], **{k: [lot.bands(9000, 0.0042)] for k, lot in self.groom().items()}}
        nodes = fur.under_look().node_tree.nodes
        nodes['between hairs'].inputs[7].default_value, nodes['gloss between hairs'].inputs[6].default_value = (0.84, 0.83, 0.82, 1), (0.68, 0.68, 0.68, 1)
        return {'coat': [self.body, fur.locks(self.body, count, avoid=getattr(self, 'tack', None))], **{k: [lot.bands(9000, 0.0042)] for k, lot in self.groom().items()}}
