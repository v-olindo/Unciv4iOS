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
import horse_hair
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


def open_edges(thing):
    """How many edges have only one face: with a hole in it a body cannot be made even"""
    b = bmesh.new()
    b.from_mesh(thing.data)
    out = sum(e.is_boundary for e in b.edges)
    b.free()
    return out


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


def near(p, a, b, far):
    """1 on the line from a to b of the left side and the same one of the right, falling off over [far]"""
    q, a, b = np.concatenate((np.abs(p[:, :1]), p[:, 1:]), 1), np.array(a, np.float32), np.array(b, np.float32)
    t = np.clip(((q - a) @ (b - a)) / ((b - a) ** 2).sum(), 0, 1)
    return np.exp(-(((q - a - t[:, None] * (b - a)) ** 2).sum(1)) / far ** 2)


def ramp(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def stroke(p, n, line, wide, high, depth=0.25):
    """A sculptor's stroke on both sides, seen from the side: what lies within [wide] of a [line] of (y, z) on the outside rises by [high], or sinks. It fades towards its ends and where the surface turns away"""
    q, far, along = p[:, 1:], np.full(len(p), 9.0, np.float32), np.zeros(len(p), np.float32)
    line = np.array(line, np.float32)
    lengths = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))))
    for a, b, start, end in zip(line, line[1:], lengths, lengths[1:]):
        t = np.clip(((q - a) @ (b - a)) / max(1e-9, ((b - a) ** 2).sum()), 0, 1)
        d = np.linalg.norm(q - a - t[:, None] * (b - a), axis=1)
        near = d < far
        far[near], along[near] = d[near], (start + t * (end - start))[near] / lengths[-1]
    return n * (high * np.exp(-(far / wide) ** 2) * (1 - 0.85 * np.abs(2 * along - 1) ** 3) * ramp(0.05, depth + 0.20, n[:, 0] * np.sign(p[:, 0])))[:, None]


def groomed(thing, kind, where, way, long, count, guides, colour, seed=1, weight=0.10, clear=0.003, thick=7e-5, wave=0.003, bunch=0.006, strand=0.0022, fly=0.06, steps=12, tip=(1.25, 1.18, 1.1)):
    """Long hair in some places, as of a beard: [where]: share of it by place and normal of faces, [way], [long]: functions of the place"""
    rnd = np.random.default_rng(seed)
    skin, tree = horse_hair._Skin(thing), craft.tree_of(thing)
    p, n, at = skin.roots(where(skin.middle, skin.face), count, rnd)
    lines, outs = [], []
    for i in horse_hair._spread(p, guides, rnd):
        g, o = horse_hair._fallen(tree, p[i], way(at[i], n[i], rnd), long(at[i]) * rnd.uniform(0.75, 1.2), steps, weight, clear * rnd.uniform(0.5, 1.6), rnd.normal(0, 0.06, 3))
        lines.append(g)
        outs.append(o)
    pts, outward, s, lock, lone = horse_hair._locks(p, lines, outs, count, rnd, n, bunch, strand, clear, wave, fly, 0.25, fray=0.45)
    return horse_hair.Lot(kind, pts, np.linspace(1, 0.3, steps)[None] * thick * rnd.uniform(0.7, 1.25, (count, 1)), horse_hair._tinted(colour, s, lock, rnd, tip, 0.01), (np.array(lines), np.array(outs)), outward)


def lids(at, radius, side, look, top=0.30, low=-0.62, tilt=0.16):
    """Skin that closes over an eyeball from above, down to [top] of its radius, and from below up to [low]; they meet in the corners"""
    b = bmesh.new()
    grid = []
    for i in range(41):
        a = math.radians(-100 + 200 * i / 40)            # from the front corner to the rear one
        out = Vector((math.cos(a), math.sin(a), 0))
        k = max(0.0, math.cos(a * 0.9)) ** 0.6
        row = []
        for start, end in ((75, math.degrees(math.asin(top)) * k), (-math.degrees(math.asin(-low)) * k, -75)):
            for j in range(9):
                e = math.radians(start + (end - start) * (j / 8 if start > 0 else j / 8))
                edge = (j / 8 if start > 0 else 1 - j / 8)
                r = radius * (1.045 + 0.10 * max(0, edge - 0.55) * (1 - edge) * 4) + 0.0016 * math.exp(-((edge - 0.90) / 0.07) ** 2)
                row.append(out * (r * math.cos(e)) + Vector((0, 0, r * math.sin(e))))
        grid.append(row)
    turn = Matrix.Rotation(tilt * side, 3, 'X') @ Matrix.Diagonal((side, 1, 1))
    rows = [[b.verts.new(Vector(at) + turn @ p) for p in row] for row in grid]
    for p, q in zip(rows, rows[1:]):
        for first in (0, 9):
            for j in range(first, first + 8): b.faces.new((p[j], p[j + 1], q[j + 1], q[j]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    if sum(f.normal.dot(f.calc_center_median() - Vector(at)) for f in b.faces) < 0: bmesh.ops.reverse_faces(b, faces=b.faces)
    thing = craft.from_bmesh(b, 'eyelids', look)
    craft.modify(thing, 'SOLIDIFY', thickness=0.0022, offset=-1)
    craft.settle(thing)
    rim = [Vector(at) + turn @ row[8] for row in grid]
    return thing, rim, [(turn @ Vector(row[8])).normalized() for row in grid]


def lashes(rims, colour, long=0.024, count=150, thick=1.6e-4, seed=1, droop=0.75):
    """From the rim of each upper lid, over the eye and down. [rims]: what lids() gave"""
    rnd, rows, outs = np.random.default_rng(seed), [], []
    for _, rim, ways in rims:
        for _ in range(count):
            u = rnd.uniform(0.10, 0.93) * (len(rim) - 1)
            i = int(u)
            p, w = rim[i].lerp(rim[i + 1], u - i), ways[i].lerp(ways[i + 1], u - i).normalized()
            n = long * rnd.uniform(0.6, 1.1) * (0.55 + 0.45 * math.sin(math.pi * u / (len(rim) - 1)))
            d, q, line = (w + Vector((0, 0, -0.25)) + Vector(rnd.normal(0, 0.10, 3))).normalized(), p, [tuple(p)]
            for j in range(6):
                d = (d + Vector((0, 0, -droop / 6 if j < 3 else droop / 9))).normalized()
                q = q + d * n / 6
                line.append(tuple(q))
            rows.append(line)
            outs.append([tuple(w)] * 7)
    pts = np.array(rows, np.float32)
    s = np.repeat(np.linspace(0, 1, 7)[None], len(pts), 0)
    return horse_hair.Lot('lashes', pts, np.linspace(1, 0.35, 7)[None] * thick * np.ones((len(pts), 1)), np.broadcast_to(np.array(colour, np.float32), (*pts.shape[:2], 3)).copy(), None, np.array(outs, np.float32))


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
    SIZE, BOUND, BARE, SHAPED, CAGE = 1.0, {}, False, (), dict()  # [SHAPED]: what of the look changes the sculpt itself

    def __init__(self, **look):
        self.look, self._groom, self.hair = look, None, dict(hair=look.get('hair', (0.1, 0.06, 0.03)), rough=look.get('rough', 0.3))
        sources = ''.join(open(sys.modules[c.__module__].__file__).read() for c in type(self).__mro__[:-1])
        name = hashlib.sha1(repr((sorted(look.items(), key=str), sources)).encode()).hexdigest()[:12]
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
        made = hashlib.sha1((inspect.getsource(type(self).sculpt) + inspect.getsource(raw) + inspect.getsource(even) + repr([self.look.get(k) for k in self.SHAPED])).encode()).hexdigest()[:8]
        path = os.path.join(WORK, f'{name}-bare-{made}.blend')
        if not os.path.exists(path):
            high = self.sculpt()
            high.name = name
            bpy.data.libraries.write(path, {high, horse_sculpt.cage(high, **self.CAGE)}, compress=True)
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
        if self.BARE: return {'coat': [self.body], **{k: [lot.bands(1600, 0.016, turn=0.16)] for k, lot in self.groom().items()}}
        small = [lot.bands(2600, 0.010, turn=0.25) for k, lot in self.groom().items() if k in ('throat', 'crown')]  # they lie on the coat and are painted with it; what is only woollier has longer locks there
        nodes = fur.under_look().node_tree.nodes
        nodes['between hairs'].inputs[7].default_value, nodes['gloss between hairs'].inputs[6].default_value = (0.84, 0.83, 0.82, 1), (0.68, 0.68, 0.68, 1)
        return {'coat': [self.body, fur.locks(self.body, count, avoid=getattr(self, 'tack', None)), *small], 'tail': [self.groom()['tail'].bands(1600, 0.016, turn=0.16)]}
