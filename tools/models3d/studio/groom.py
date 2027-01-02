"""
Hair, beards, brows and moustaches for the crews, groomed of real strands: tens of thousands for a head, a fifth of a millimetre thick and thinner at the tip, which follow a few simulated guides (craft.fallen), gather into
small bunches and those into locks, and go their own way towards the ends. Roots thin out at the hairline, and under the hair the skin is shaved dark, not bare. For the phone it stays what the wardrobe makes of hair: a skin
with a few broad locks, on a swatch; the swatch is groomed of fine strands too.
    class Crewman(Groomed, Somebody)
Playbook: "People: hair, skin and faces".
"""
import math
import bpy
import numpy as np
from mathutils import Vector
import craft
import maps

THICK = 0.00021  # radius at the root in metres. Hair has 0.04 mm and a head 100,000 of them: this is four times as thick, with a third of the count
MANY = 15        # strands for each of the old, thick ones


def fine(name, points, thick, material, sides=3):
    """Tubes for many strands at once: points (strands, steps, 3), thick (strands, steps). UV x runs from root to tip, as materials.strands wants it"""
    n, steps = points.shape[:2]
    along = np.gradient(points, axis=1)
    along /= np.maximum(np.linalg.norm(along, axis=2, keepdims=True), 1e-9)
    other = np.where(np.abs(along[..., 2:3]) < 0.9, np.array((0, 0, 1.0)), np.array((1.0, 0, 0)))
    a = np.cross(along, other)
    a /= np.maximum(np.linalg.norm(a, axis=2, keepdims=True), 1e-9)
    b = np.cross(along, a)
    turns = 2 * np.pi * np.arange(sides) / sides
    ring = points[:, :, None] + thick[:, :, None, None] * (np.cos(turns)[:, None] * a[:, :, None] + np.sin(turns)[:, None] * b[:, :, None])
    def at(i, k, s): return (i * steps + k) * sides + s % sides
    i, k, s = (x.ravel() for x in np.meshgrid(np.arange(n), np.arange(steps - 1), np.arange(sides), indexing='ij'))
    quads = np.stack((at(i, k, s), at(i, k, s + 1), at(i, k + 1, s + 1), at(i, k + 1, s)), 1)
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(n * steps * sides)
    mesh.vertices.foreach_set('co', ring.astype(np.float32).ravel())
    mesh.loops.add(len(quads) * 4)
    mesh.loops.foreach_set('vertex_index', quads.astype(np.int32).ravel())
    mesh.polygons.add(len(quads))
    mesh.polygons.foreach_set('loop_start', np.arange(0, len(quads) * 4, 4, dtype=np.int32))
    mesh.polygons.foreach_set('loop_total', np.full(len(quads), 4, np.int32))
    mesh.update(calc_edges=True)
    u = np.stack((k, k, k + 1, k + 1), 1) / (steps - 1)
    mesh.uv_layers.new(name='strand').data.foreach_set('uv', np.stack((u, np.zeros_like(u)), 2).astype(np.float32).ravel())
    mesh.shade_smooth()
    mesh.materials.append(material)
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(thing)
    return thing


def rooted(thing, count, where, rnd, soft=0.005):
    """Places on the skin and its ways out. Asked a little beside itself whether hair grows there, each root answers for itself: the edge is no line"""
    mesh = thing.data
    mesh.calc_loop_triangles()
    faces = [t for t in mesh.loop_triangles if any(where(sum((mesh.vertices[v].co for v in t.vertices), Vector()) / 3 + Vector(d) * soft) for d in ((0, 0, 0), (0, 0, 2), (0, 0, -2), (0, 1.5, 0), (0, -1.5, 0)))]
    if not faces: return np.zeros((0, 3)), np.zeros((0, 3))
    corners = np.array([[mesh.vertices[v].co for v in t.vertices] for t in faces])
    out = np.array([[mesh.vertices[v].normal for v in t.vertices] for t in faces])
    area = np.array([t.area for t in faces])
    pick = rnd.choice(len(faces), count, p=area / area.sum())
    u = np.sort(rnd.random((count, 2)), axis=1)
    w = np.stack((u[:, 0], u[:, 1] - u[:, 0], 1 - u[:, 1]), 1)[:, :, None]
    roots, normals = (corners[pick] * w).sum(1), (out[pick] * w).sum(1)
    beside = roots + rnd.normal(0, soft, roots.shape)
    keep = np.array([bool(where(Vector(p))) for p in beside])
    return roots[keep], normals[keep] / np.linalg.norm(normals[keep], axis=1, keepdims=True)


def nearest(places, asked, k=1):
    """For each of [asked] the numbers of the [k] nearest [places] and how far they are"""
    from mathutils.kdtree import KDTree
    tree = KDTree(len(places))
    for i, p in enumerate(places): tree.insert(p, i)
    tree.balance()
    found = [tree.find_n(p, k) for p in asked]
    return np.array([[f[1] for f in row] for row in found]), np.array([[f[2] for f in row] for row in found])


def bunched(points, rnd, size, k, power=1.4):
    """Draws the strands towards one leader in every [size] metres, more so towards the tips"""
    roots = points[:, 0]
    wide = np.ptp(roots, axis=0)
    count = int(max(4, min(len(points) // 3, (wide[0] * wide[1] + wide[1] * wide[2] + wide[0] * wide[2]) * 1.6 / size ** 2)))
    lead = rnd.choice(len(points), count, replace=False)
    near = lead[nearest(roots[lead], roots)[0][:, 0]]
    t = np.linspace(0, 1, points.shape[1])[None, :, None]
    own = (k * rnd.uniform(0.5, 1.15, (len(points), 1, 1))).clip(0, 0.97)
    return points + (points[near] - points) * own * t ** power


def groomed(body, name, count, length, guides, where, push, look, seed=1, curl=0.3, steps=8, thick=THICK, locks=0.016, clump=0.6, lift=0.0, flat=0.45):
    """Strands that go the way of the [guides]. push: (place, how far off the skin) → outside of everybody's clothes"""
    rnd = np.random.default_rng(seed)
    roots, out = rooted(body, count, where, rnd)
    ways = np.array([[np.array(g[1][min(int(x), len(g[1]) - 2)]) * (1 - (x - min(int(x), len(g[1]) - 2))) + np.array(g[1][min(int(x), len(g[1]) - 2) + 1]) * (x - min(int(x), len(g[1]) - 2))
                      for x in np.linspace(0, len(g[1]) - 1, steps)] for g in guides])
    ways /= np.maximum(np.array([g[2] for g in guides]), 0.004)[:, None, None]  # for hair of one metre
    # What lies over the skin, a scarf or a collar, leaves nothing of the hair beneath it
    bare = np.array([(push(Vector(p), 0.0) - Vector(p)).length < 0.006 for p in roots])
    roots, out = roots[bare], out[bare]
    near, far = nearest([g[0] for g in guides], roots, min(4, len(guides)))
    w = 1 / (far + 0.004)
    way = (ways[near] * (w / w.sum(1, keepdims=True))[:, :, None, None]).sum(1)
    long = np.array([length(Vector(p)) if callable(length) else length for p in roots]) * rnd.triangular(0.55, 1.0, 1.22, len(roots))
    t = np.linspace(0, 1, steps)[None, :, None]
    out_ = (way * out[:, None]).sum(2, keepdims=True)
    way = way - out[:, None] * np.maximum(out_, 0) * flat  # lies closer than the guides, which were left room for clothes
    points = roots[:, None] + way * long[:, None, None] + out[:, None] * (rnd.random((len(roots), 1, 1)) ** 2 * (0.004 + lift * 0.012) * np.sin(np.pi * np.minimum(t * 1.2, 1)))
    points = bunched(points, rnd, locks, clump)
    points = bunched(points, rnd, locks * 0.28, min(0.9, clump + 0.15), 1.0)
    # Waves that neighbours share by half, and each its own way at the end
    phase = (roots @ rnd.normal(0, 60, (3, 3)))[:, None] + rnd.normal(0, 0.9, (len(roots), 1, 3))
    points += np.sin(phase + t * (5 + 16 * curl)) * (curl * 0.055 * long)[:, None, None] * t
    points += rnd.normal(0, 1, (len(roots), 1, 3)) * (long * (0.03 + 0.10 * curl) * rnd.random(len(roots)) ** 3)[:, None, None] * t ** 1.5
    for i in range(1, steps):
        off = 0.0006 + 0.0022 * rnd.random(len(points))
        points[:, i] = [push(Vector(p), o) for p, o in zip(points[:, i], off)]
    points[:, 0] -= out * 0.0015
    thickness = thick * rnd.uniform(0.7, 1.25, (len(points), 1)) * (1 - 0.72 * t[..., 0] ** 2)
    return fine(name, points, thickness, look)


def fine_swatch(material, name, seed=1, thick=None, at=(0, 0, -5)):
    """As maps.swatch: a low plane and the strands that are baked onto it, here as fine as on the head"""
    half = maps.SWATCH / 2
    def plane(size, name):
        import bmesh
        b = bmesh.new()
        bmesh.ops.create_grid(b, x_segments=1, y_segments=1, size=size)
        return craft.move(craft.from_bmesh(b, name), at=at)
    ground = plane(half * 1.5, 'swatch ground')
    ground.data.materials.append(material)
    rnd = np.random.default_rng(seed)
    n, steps = 42000, 7
    t = np.linspace(0, 1, steps)[None, :, None]
    roots = np.stack((rnd.uniform(-1.5, 1.5, n) * half, rnd.uniform(-1.5, 1.7, n) * half, np.zeros(n)), 1)
    way = np.array((0, -0.085, 0)) * rnd.uniform(0.6, 1.2, (n, 1))
    points = roots[:, None] + way[:, None] * t
    points[:, :, 2] += (0.0015 + 0.010 * rnd.random((n, 1))) * np.sin(np.pi * np.minimum(0.9, 0.12 + t[..., 0]))
    points = bunched(points, rnd, 0.022, 0.66)
    points = bunched(points, rnd, 0.0065, 0.72, 1.0)
    points += np.sin((roots @ rnd.normal(0, 50, (3, 3)))[:, None] + t * 7) * 0.0022 * t + rnd.normal(0, 1, (n, 1, 3)) * 0.0022 * t ** 1.5
    points[:, :, 2] = np.maximum(points[:, :, 2], 0.0004)
    strands = fine(name + ' strands', points + np.array(at), 0.00042 * rnd.uniform(0.7, 1.3, (n, 1)) * (1 - 0.7 * t[..., 0]), material)
    return plane(half, name), [ground, strands]


_thick_swatch = maps.swatch
def _swatch(material, name, *args, **more): return (fine_swatch if material.get('fine') else _thick_swatch)(material, name, *args, **more)
maps.swatch = _swatch


class Groomed:
    """Before wardrobe.Somebody: the same words, other hair"""
    SHAVED = 0.85  # how dark the skin is below the hair

    def _shaved(self, where, k=None):
        """Under the hair the skin is dark of roots. materials.skin reads it from the corners"""
        a = self.body.data.attributes.get('beard')
        if a is None: return
        for v, d in zip(self.body.data.vertices, a.data):
            if where(v.co): d.value = max(d.value, self.SHAVED if k is None else k)

    def _locks(self, name, where, length, flow, lift, curl, count, few, triangles, on, thick, clump, steps, seed, guides=110, hold=0.25):
        push, where = self.outermost(), self._bare(where)
        mesh = self.body.data
        if not any(where(f.center) for f in mesh.polygons): return
        under = self.collider(hats=False)
        fallen = craft.fallen(self.body, guides, length, flow, where, [under], push, lift, seed, hold=hold)
        bpy.data.objects.remove(under)
        self._shaved(where)
        self.hair_look['fine'] = True
        beard = name == 'beard'
        strands = groomed(self.body, name, count * (MANY if not beard else 8), length, fallen, where, push, self.hair_look, seed, curl, steps, locks=0.016 if not beard else 0.009, clump=0.62 if not beard else 0.50, lift=lift, flat=0.40 if not beard else 0.62)
        self.put('hair', strands)
        low = craft.coat(self.body, few, (lambda p: length(p) * 1.12) if callable(length) else length * 1.12, 'locks', None, steps=3, thick=0.0125, flat=0.55, flow=flow, lift=lift, curl=curl, seed=seed + 7, where=where,
                         clump=clump, guides=fallen, push=lambda q: push(q, 0.011))
        low.hide_render = True
        from unit import Piece
        def shell():
            low_ = maps.tufts([strands], low, 'low ' + name, triangles, self.head + Vector((0, 0, 0.11)))
            for v in low_.data.vertices: v.co = push(v.co, 0.0065)
            return low_
        self.piece(shell, [strands], 'fur', on, hair=self.hair_look, margin=0.03)

    def _straight(self, name, roots, ways, long, thick, steps=5, bend=0.25, rise=0.25, seed=1):
        """Short hair that no simulation is needed for"""
        rnd = np.random.default_rng(seed)
        points = []
        for p, w, l in zip(roots, ways, long):
            hit, n, _, _ = self.tree.find_nearest(Vector(p))
            way = Vector(w) + Vector(rnd.normal(0, bend, 3))
            way = (way - n * way.dot(n)).normalized()
            row, at = [hit - n * 0.001], hit
            for k in range(1, steps):
                t = k / (steps - 1)
                at = at + (way + n * rise * (1 - t)).normalized() * l / (steps - 1)
                row.append(at)
            points.append([tuple(v) for v in row])
        points, t = np.array(points), np.linspace(0, 1, steps)[None]
        return fine(name, points, thick * rnd.uniform(0.7, 1.2, (len(points), 1)) * (1 - 0.75 * t ** 2), self.hair_look)

    def brows(self, thick=0.00013, count=720):
        """Denser and upright at the inner end, lying outwards along an arch that thins out"""
        self.hair_look['fine'] = True
        rnd = np.random.default_rng(self.seed + 90)
        for s in (-1, 1):
            e = self.at('eye.L' if s > 0 else 'eye.R')
            roots, ways, long = [], [], []
            for _ in range(count):
                x = rnd.beta(1.15, 1.35)  # from the nose outwards
                high = (0.0046 * (1 - x) ** 0.5 + 0.0016) * rnd.normal(0, 0.55)
                z = e.z + 0.0185 + 0.0065 * math.sin(math.pi * min(1, 0.15 + 0.75 * x)) - 0.006 * x ** 3 + high
                hit, n, _, _ = self.tree.ray_cast(Vector((e.x + s * (-0.020 + 0.046 * x), -1, z)), Vector((0, 1, 0)))
                if hit is None: continue
                up = 0.85 * (1 - x) ** 2 - 0.28 * x - 70 * high * (x > 0.25)
                roots.append(tuple(hit))
                ways.append((s * (0.35 + x), 0.1, up))
                long.append(rnd.uniform(0.0045, 0.0085) * (1 - 0.35 * x))
            self.put('hair', self._straight('brow', roots, ways, long, thick, bend=0.16, rise=0.12, seed=self.seed + 91 + s))

    def moustache(self, wide=0.036, droop=0.010, count=1500, long=0.016, thick=0.00017):
        """Combed from the middle of the lip to both sides; [wide]: half of it, [droop]: how far down its ends go"""
        self.hair_look['fine'] = True
        rnd, eye = np.random.default_rng(self.seed + 70), self.at('eye.L')
        roots, ways, lengths, middle = [], [], [], []
        for _ in range(count):
            x = rnd.uniform(-1, 1)
            z = eye.z - 0.0610 - droop * abs(x) ** 1.6 + rnd.normal(0, 0.0034) * (1 - 0.5 * abs(x))
            hit, n, _, _ = self.tree.ray_cast(Vector((x * wide * 0.86, -1, z)), Vector((0, 1, 0)))
            if hit is None: continue
            roots.append(tuple(hit))
            s = math.copysign(1, x)
            ways.append((s * (0.35 + abs(x)), 0.12, -0.75 * (1 - abs(x)) - droop * 32 * abs(x)))
            lengths.append(long * rnd.uniform(0.6, 1.1))
        strands = self._straight('moustache', roots, ways, lengths, thick, bend=0.22, seed=self.seed + 71)
        for i in range(9):
            t = -1 + i / 4
            hit, n, _, _ = self.tree.ray_cast(Vector((t * wide, -1, eye.z - 0.0625 - droop * abs(t) ** 1.6)), Vector((0, 1, 0)))
            if hit is not None: middle.append(hit + n * 0.0025)
        self.put('hair', strands)
        if len(middle) < 5: return
        low = craft.rope(middle, [0.002, 0.004, 0.0062, 0.0066, 0.005, 0.0066, 0.0062, 0.004, 0.002][:len(middle)], 'low moustache', None, sides=1)
        low.hide_render = True
        from unit import Piece
        self.piece(lambda: maps.thin(low, 30), [strands], 'fur', 'head', far=False, reach=0.008)
