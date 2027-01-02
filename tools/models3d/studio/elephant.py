"""
Elephants from "Elephant" by Felix.Barthel (CC BY 4.0, see fetch_animals.py), an African animal standing square. `kind`:
  asian   India and Siam: twin domes with a groove, dished forehead, small ears, back highest in the middle, smooth trunk, freckles
  forest  the small elephant of North Africa that Carthage had: as sculpted, with rounder ears and thin, straight tusks
Skin is a net of creases that hold mud; no hair but the brush of the tail. It ambles: no trot, no gallop, two or three feet always on the ground.
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector, noise
import beast
import craft
import horse_fur as fur
import horse_gaits
import horse_hair
import materials as M
from beast import about, near, put, ramp

# Read off the sculpt from the side, from above and ahead, in metres, with its highest point at 3.05 m; legs of the left side
SPINE = {
    'body': (None, (0, 0.50, 2.00), (0, -0.50, 2.00)),
    'croup': ('body', (0, 0.60, 2.05), (0, 1.35, 2.15)),
    'neck': ('body', (0, -0.95, 2.20), (0, -1.52, 2.35)),
    'neck2': ('neck', (0, -1.52, 2.35), (0, -2.08, 2.38)),
    'poll': ('neck2', (0, -2.24, 1.95), (0, -2.37, 1.28)),
    'trunk': ('poll', (0, -2.37, 1.28), (0, -2.33, 0.66)),
    'trunkTip': ('trunk', (0, -2.33, 0.66), (0, -2.72, 0.07)),
    'ears': ('neck2', (0, -2.00, 2.75), (0, -2.00, 2.90)),
    'earL': ('neck2', (0.44, -1.78, 2.32), (1.02, -1.16, 2.30)),
    'earR': ('neck2', (-0.44, -1.78, 2.32), (-1.02, -1.16, 2.30)),
    'tail': ('croup', (0, 1.53, 2.30), (0, 1.68, 1.72)),
    'tail2': ('tail', (0, 1.68, 1.72), (0, 1.68, 1.05)),
}
LEGS = {
    'foreBlade': ('body', (0.36, -0.55, 2.40), (0.46, -1.00, 1.82)),
    'foreLeg': ('foreBlade', (0.46, -1.00, 1.82), (0.42, -0.74, 1.30)),
    'foreArm': ('foreLeg', (0.42, -0.74, 1.30), (0.36, -0.875, 0.64)),
    'foreShin': ('foreArm', (0.36, -0.875, 0.64), (0.345, -0.855, 0.27)),
    'foreFoot': ('foreShin', (0.345, -0.855, 0.27), (0.345, -0.850, 0.14)),
    'foreHoof': ('foreFoot', (0.345, -0.850, 0.14), (0.345, -0.960, 0.035)),
    'hindLeg': ('croup', (0.36, 1.12, 1.95), (0.42, 1.02, 1.16)),
    'hindGaskin': ('hindLeg', (0.42, 1.02, 1.16), (0.36, 1.30, 0.55)),
    'hindShin': ('hindGaskin', (0.36, 1.30, 0.55), (0.345, 1.285, 0.26)),
    'hindFoot': ('hindShin', (0.345, 1.285, 0.26), (0.345, 1.275, 0.14)),
    'hindHoof': ('hindFoot', (0.345, 1.275, 0.14), (0.345, 1.165, 0.035)),
}
EYE = (0.392, -2.185, 2.235)
TUSK = ((0.46, -2.30, 1.60), (0.44, -2.62, 1.42), (0.43, -2.95, 1.32), (0.42, -3.26, 1.345))
SKINS = {
    'asian': dict(body=(0.155, 0.138, 0.122), crease=(0.060, 0.050, 0.043), mud=(0.290, 0.205, 0.135), flesh=(0.400, 0.235, 0.185)),
    'forest': dict(body=(0.185, 0.155, 0.128), crease=(0.070, 0.054, 0.044), mud=(0.330, 0.200, 0.115), flesh=(0.260, 0.175, 0.145)),
}
GAITS = {
    'walk': dict(seconds=1.70, stride=1.72, beats=dict(hindL=0.0, foreL=0.25, hindR=0.50, foreR=0.75), down=dict(fore=0.66, hind=0.66), limbs='walk', sink=0.006, vigour=0.42),
    'trot': dict(seconds=1.08, stride=2.45, beats=dict(hindL=0.0, foreL=0.22, hindR=0.50, foreR=0.72), down=dict(fore=0.54, hind=0.54), limbs='walk', sink=0.012, vigour=0.55),
    'canter': dict(seconds=0.90, stride=3.10, beats=dict(hindL=0.0, foreL=0.20, hindR=0.50, foreR=0.70), down=dict(fore=0.46, hind=0.46), limbs='walk', sink=0.018, vigour=0.62),
    'gallop': dict(seconds=0.80, stride=4.60, beats=dict(hindL=0.0, foreL=0.20, hindR=0.50, foreR=0.70), down=dict(fore=0.34, hind=0.34), limbs='walk', sink=0.022, vigour=0.66),
}


# An Indian ear spread flat: from the top of its root back, down and to the point, and up to the lower end of the root; metres from its root backwards and above its middle
EAR = ((0.00, 0.30), (0.10, 0.385), (0.24, 0.400), (0.38, 0.350), (0.475, 0.235), (0.505, 0.080), (0.480, -0.080), (0.410, -0.235), (0.315, -0.375), (0.215, -0.490), (0.145, -0.525), (0.090, -0.455), (0.045, -0.330), (0.00, -0.240))


def _ear(s, rows=70, columns=150):
    """One ear as a closed sheet, and of each of its points: how far from root to rim, and along the rim"""
    flat = np.array(EAR) * (1.16, 1.12)
    t = np.linspace(0, 1, len(flat))
    fine = np.linspace(0, 1, 800)
    from numpy.polynomial import chebyshev
    line = np.stack([chebyshev.chebval(2 * fine - 1, chebyshev.chebfit(2 * t - 1, flat[:, k], 9)) for k in (0, 1)], 1)
    long = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))))
    v = np.linspace(0, 1, columns)
    rim = np.stack([np.interp(v * long[-1], long, line[:, k]) for k in (0, 1)], 1)
    rim[:, 0] += 0.007 * np.sin(v * 39) * np.sin(math.pi * v)
    root = np.stack((np.full(columns, -0.10), np.interp(v, (0, 1), (0.25, -0.20))), 1)
    u = np.linspace(0, 1, rows)[:, None]
    q = root[None] * (1 - u[..., None]) + rim[None] * u[..., None]
    a, h = q[..., 0], q[..., 1]
    clouds = np.array([[noise.fractal(Vector((x * 7, z * 7, 3.3)), 1.0, 2.0, 2) for x, z in zip(r, w)] for r, w in zip(a, h)])
    u = np.broadcast_to(u, a.shape)
    # It stands off the neck, hollow like a dish, waves towards its rim; its upper edge is folded over to the front
    off = 0.20 * a + 0.50 * np.maximum(a, 0) ** 2 * ramp(0.45, 0.0, a) + 0.022 * u ** 3 * np.sin(v[None] * 23 + 1.0) * np.sin(math.pi * v[None]) + 0.016 * clouds * u
    off = off + 0.0075 * u * np.sin(v[None] * 75 + 4 * clouds) * ramp(0.25, 0.75, u) * ramp(1.02, 0.9, u)      # veins and ribs of gristle fan out from the root
    fold = ramp(0.215, 0.37, h - 0.24 * np.abs(a - 0.24)) * u
    off, h = off + 0.085 * np.sin(math.pi * 0.85 * fold), h - 0.115 * fold ** 2
    lean = math.radians(38)                     # from the flank outwards
    e, f = np.array((math.sin(lean), math.cos(lean), 0)), np.array((math.cos(lean), -math.sin(lean), 0))
    p = np.array((0.425, -1.72, 2.36)) + a[..., None] * e + off[..., None] * f + h[..., None] * np.array((0, 0.10, 1.0))
    d1, d2 = np.gradient(p, axis=0), np.gradient(p, axis=1)
    n = np.cross(d1, d2)
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
    thick = (0.030 * (1 - u) ** 2 + 0.0125) * np.sqrt(np.clip(1 - (u - 0.94).clip(0) / 0.0601, 0.05, 1))
    b = bmesh.new()
    sides = [[[b.verts.new(Vector((s * x, y, z))) for x, y, z in r] for r in p + k * n * thick[..., None]] for k in (1, -1)]
    for grid, way in zip(sides, (1, -1)):
        for i in range(rows - 1):
            for j in range(columns - 1): b.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j])[::way * (1 if s > 0 else -1)])
    loop = [(0, j) for j in range(columns)] + [(i, columns - 1) for i in range(1, rows)] + [(rows - 1, j) for j in range(columns - 2, -1, -1)] + [(i, 0) for i in range(rows - 2, 0, -1)]
    for (i, j), (k, l) in zip(loop, loop[1:] + loop[:1]): b.faces.new((sides[0][i][j], sides[0][k][l], sides[1][k][l], sides[1][i][j]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    mesh = bpy.data.meshes.new('ear')
    b.to_mesh(mesh)
    b.free()
    return mesh, p * (s, 1, 1), u, np.broadcast_to(v[None], a.shape)


def _net(p, size, seed=0):
    """Creases of the skin: 1 in them. Cells of many sizes, drawn out and bent, and not everywhere alike"""
    bend = np.stack([fur._clouds(p, 1.6 / size, 61 + seed + i, 3) for i in range(3)], 1) * 0.55 / size
    q = (p + bend) * (size * 0.72, size * 1.15, size)
    cells = np.array([noise.voronoi(Vector(a))[0][:2] for a in q.tolist()], np.float32)
    return ramp(0.30, 0.0, cells[:, 1] - cells[:, 0]) * (0.35 + 0.65 * ramp(-0.35, 0.35, fur._clouds(p, 0.17, 71 + seed, 3)))


def install():
    """Gaits of this animal instead of those of the horse; before actions are made"""
    horse_gaits.GAITS.update(GAITS)
    horse_gaits.PACES = True
    horse_gaits.CENTRE.update(fore=0.0, hind=0.10)  # it stands with its hind feet a little behind the hips, and walks beneath them
    horse_gaits.NECK = {'walk': (0, 0), 'trot': (-2, 1), 'canter': (-4, 2), 'gallop': (-7, 3)}
    horse_gaits.SWAY = _sway
    horse_gaits._HOOF = ((-0.145, -0.097), (0.120, -0.097), (-0.030, 0.045))  # a broad round foot: toe and heel are further from the ankle


def _sway(gait, t):
    """Something so heavy never leaves the ground: trunk and head stay almost level, it rolls a little from side to side"""
    a, k = 2 * math.pi * t, {'walk': 0.6, 'trot': 0.85, 'canter': 1.0, 'gallop': 1.15}[gait]
    return dict(pitch=0.9 * k * math.sin(2 * a + 0.6), up=-0.013 * k * math.cos(2 * (a - math.pi * horse_gaits.GAITS[gait]['down']['fore'])), croup=0.9 * k * math.sin(2 * a + 1), nod=3.4 * k * math.sin(2 * a + 0.9), head=-1.2 * k * math.sin(2 * a + 0.6),
                roll=2.1 * k * math.sin(a - 0.7), yaw=1.1 * k * math.sin(a), lift={'walk': 0, 'trot': 3, 'canter': 14, 'gallop': 26}[gait], flow=6 * k * math.sin(a))


def _quarters(cage):
    """Rump and flank stay with the trunk: a pillar turns beneath them, the hip does not go back with it"""
    groups = {g.name: g for g in cage.vertex_groups}
    for v in cage.data.vertices:
        x, y, z = v.co
        if z < 1.15 or y < 0.4: continue
        keep = float(ramp(2.20, 1.45, z) * (1 - 0.60 * ramp(1.20, 1.55, y) * ramp(1.15, 1.55, z)))
        moved = 0.0
        for side in 'LR':
            for name in ('hindLeg' + side, 'hindGaskin' + side):
                g = next((g for g in v.groups if g.group == groups[name].index), None)
                if g and g.weight > 0:
                    moved += g.weight * (1 - keep)
                    groups[name].add((v.index,), g.weight * keep, 'REPLACE')
        if moved: groups['croup'].add((v.index,), moved, 'ADD')


class Elephant(beast.Beast):
    SPINE, LEGS = SPINE, LEGS
    SIZE = 1.30 / 0.903              # elbows are this much higher than those of the horse whose strides the gaits give
    BOUND = dict(legs=(1.00, 1.35), throat=(-1.35, -1.00), mend=_quarters)
    BARE, SHAPED, CAGE = True, ('kind',), dict(faces=30000, voxel=0.0100)

    def sculpt(self):
        kind = self.look.get('kind', 'asian')
        thing = beast.raw('elephant', 3.05)
        b = bmesh.new()
        b.from_mesh(thing.data)
        bmesh.ops.delete(b, geom=[v for v in b.verts if v.co.y > 1.50 and v.co.z > 2.22 and abs(v.co.x) < 0.25], context='VERTS')  # its tail stands out like a rod: see grown()
        bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0)
        bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4])
        b.to_mesh(thing.data)
        b.free()
        thing = beast.mirrored(thing)
        print('open edges:', beast.open_edges(thing))
        if kind == 'asian': thing = self._shorn(thing)
        p = fur._points(thing.data).copy()
        x, y, z = p.T
        side, edges = np.sign(x), fur._edges(thing.data)
        if kind == 'asian':
            w = (0.95 * np.clip(about(p, (0.20, -1.80, 2.90), (0.30, 0.40, 0.25)), 0, 1))[:, None]  # the ridge between the ears of the other kind
            p = p * (1 - w) + fur._even(p, edges, 60) * w
            put(thing.data, p)
            n = fur._points(thing.data, 'normal')
            # Two domes with a groove between them, and the brow beneath hollow
            p += n * (0.155 * about(p, (0.185, -1.88, 2.86), (0.17, 0.25, 0.20)) - 0.050 * np.exp(-(p[:, 0] / 0.05) ** 2) * about(p, (0, -1.95, 2.90), (9, 0.30, 0.25)) - 0.055 * about(p, (0.0, -2.26, 2.50), (0.20, 0.15, 0.17)))[:, None]
            # The back rises to its middle and falls to the tail; the withers are lower
            x, y, z = p.T
            top = ramp(1.75, 2.45, z) * ramp(-1.45, -1.15, y)
            p[:, 2] += top * (0.175 * np.exp(-((y - 0.18) / 0.62) ** 2) - 0.085 * np.exp(-((y + 0.72) / 0.30) ** 2) - 0.060 * ramp(0.95, 1.45, y))
        else:
            w = np.clip(1.5 * near(p, (0, 1.50, 2.55), (0, 1.62, 2.28), 0.17), 0, 1)[:, None]  # what is left of its tail
            p = p * (1 - w) + fur._even(p, edges, 700) * w
            put(thing.data, p)
        # Tusks: thin and straight down ahead, or strong ones of a bull
        x, y, z = p.T
        line = np.array(TUSK, np.float32)
        t = np.clip((-2.30 - y) / 0.96, 0, 1)
        middle = np.stack([np.interp(t, (0, 0.33, 0.68, 1.0), line[:, k]) for k in range(3)], 1)
        tusk = (y < -2.33) & (np.linalg.norm(np.stack((np.abs(x), z), 1) - middle[:, [0, 2]], axis=1) < 0.13) & (np.abs(x) > 0.28)
        off = np.stack((np.abs(x), z), 1) - middle[:, [0, 2]]
        k = (1.25 if kind == 'asian' else 0.72)
        new = middle[:, [0, 2]] + off * k + np.stack((0.0 * t, (0.10 if kind == 'asian' else -0.42) * t ** 1.6), 1)
        p[:, 0] = np.where(tusk, side * new[:, 0], p[:, 0])
        p[:, 2] = np.where(tusk, new[:, 1], p[:, 2])
        put(thing.data, p)
        n = fur._points(thing.data, 'normal').copy()
        x, y, z = p.T
        # Folds: across knees and elbows, behind the ears, where legs meet the belly; the net of the skin, coarse on the trunk's sides and quarters
        bare = ~tusk
        def rings(at, far, many, high): return high * np.sin(z * many + 2.5 * fur._clouds(p, 0.25, 3, 2)) * about(p, at, far)
        folds = rings((0.36, -0.86, 0.66), (0.35, 0.35, 0.16), 112, 0.0042) + rings((0.36, 1.25, 0.60), (0.35, 0.35, 0.17), 104, 0.0042) + rings((0.5, -0.80, 1.20), (0.35, 0.30, 0.22), 70, 0.0065) + rings((0.45, 1.02, 1.10), (0.35, 0.35, 0.25), 65, 0.0060)
        folds += 0.010 * np.sin(x * 0 + y * 46 + 3 * fur._clouds(p, 0.3, 5, 2)) * about(p, (0.45, -1.22, 1.95), (0.30, 0.22, 0.45))
        nose = ramp(-2.24, -2.34, y) * ramp(1.95, 1.55, z) * bare
        folds += nose * 0.0042 * np.sin(z * 150 + 9 * (y + 2.3) + 2.2 * fur._clouds(p, 0.20, 15, 2)) * (0.6 + 0.4 * fur._clouds(p, 0.10, 17, 2))
        eye = np.concatenate((np.abs(p[:, :1]), p[:, 1:]), 1) - np.array(EYE)
        far = np.linalg.norm(eye * (0.6, 0.85, 1.25), axis=1)
        folds += 0.0050 * np.sin(far * 190 + 1.2 * fur._clouds(p, 0.06, 19, 2)) * ramp(0.034, 0.050, far) * ramp(0.150, 0.070, far)
        net = np.maximum(_net(p, 17), 0.6 * _net(p, 34, 3)) * (1 - 0.5 * ramp(-1.75, -1.95, y))
        loose = 0.45 + 0.55 * np.clip(about(p, (0.7, 0.55, 1.55), (0.5, 1.0, 0.7)) + about(p, (0.55, 1.3, 1.5), (0.4, 0.4, 0.6)) + about(p, (0.6, -0.8, 1.7), (0.4, 0.4, 0.6)), 0, 1)
        p += n * (bare * (folds - 0.0055 * net * loose + 0.006 * fur._clouds(p, 0.16, 11, 3)))[:, None]
        # Nails: five ahead, four behind
        for at_y, count in ((-0.86, 5), (1.27, 4)):
            for i in range(count):
                a = math.radians(-64 + 128 * i / (count - 1))
                spot = (0.345 + 0.205 * math.sin(a), at_y - 0.205 * math.cos(a), 0.065)
                d = np.linalg.norm((np.concatenate((np.abs(p[:, :1]), p[:, 1:]), 1) - np.array(spot)) * (1, 1, 0.85), axis=1)
                p += n * (0.013 * ramp(0.052, 0.040, d))[:, None]
        p[:, 2] = np.where(p[:, 2] < 0.10, np.maximum(p[:, 2], 0.004), p[:, 2])
        put(thing.data, p)
        if kind == 'asian':
            b = bmesh.new()
            b.from_mesh(thing.data)
            for s in (1, -1): b.from_mesh(_ear(s)[0])
            b.to_mesh(thing.data)
            b.free()
        return beast.even(thing, 0.0090, 1)

    @staticmethod
    def _shorn(thing):
        """Without the ears of the African animal; where they were the side of its head is closed"""
        p = fur._points(thing.data)
        a = np.stack((np.abs(p[:, 0]) - 0.42, p[:, 1] + 1.80), 1)
        along, through = a @ np.array((0.66, 0.75)), a @ np.array((0.75, -0.66))
        tree, normals, thin = craft.tree_of(thing), fur._points(thing.data, 'normal'), np.zeros(len(p), np.float32)
        for i in np.flatnonzero((along > 0.0) & (np.abs(through) < 0.50) & (p[:, 1] < -0.72) & (p[:, 2] > 1.35)):
            q, w = Vector(p[i]), Vector(normals[i])
            thin[i] = tree.ray_cast(q - w * 0.004, -w, 0.13)[0] is not None  # whoever goes inwards from its skin comes out on the other side at once
        gone = fur._even(thin[:, None], fur._edges(thing.data), 12)[:, 0] > 0.20
        b = bmesh.new()
        b.from_mesh(thing.data)
        b.verts.ensure_lookup_table()
        bmesh.ops.delete(b, geom=[b.verts[i] for i in np.flatnonzero(gone)], context='VERTS')
        seen, pieces = set(), []
        for v in b.verts:
            if v in seen: continue
            piece, todo = [], [v]
            seen.add(v)
            while todo:
                w = todo.pop()
                piece.append(w)
                for e in w.link_edges:
                    o = e.other_vert(w)
                    if o not in seen:
                        seen.add(o)
                        todo.append(o)
            pieces.append(piece)
        pieces.sort(key=len)
        print('pieces:', [len(q) for q in pieces[-5:]])
        bmesh.ops.delete(b, geom=[v for q in pieces[:-1] for v in q], context='VERTS')
        bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0)
        bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4])
        b.to_mesh(thing.data)
        b.free()
        thing = beast.even(thing, 0.0100, 1)
        p = fur._points(thing.data).copy()
        edges = fur._edges(thing.data)
        for a, b, far, rounds in (((0.42, -1.78, 2.72), (0.42, -1.70, 1.95), 0.20, 120), ((0.36, -1.62, 2.94), (0.24, -1.50, 2.72), 0.15, 500), ((0, 1.50, 2.55), (0, 1.62, 2.28), 0.17, 700)):
            w = np.clip(1.5 * near(p, a, b, far), 0, 1)[:, None]
            p = p * (1 - w) + fur._even(p, edges, rounds) * w
        put(thing.data, p)
        return thing

    def _eared(self, p, root=0.15):
        """Of each point: is it on an ear, from [root] on, and how near the rim"""
        from mathutils import kdtree
        if self.look.get('kind', 'asian') != 'asian':
            a = np.stack((np.abs(p[:, 0]) - 0.42, p[:, 1] + 1.80), 1)
            along, through = a @ np.array((0.66, 0.75)), a @ np.array((0.75, -0.66))
            return ramp(root * 0.67, root * 0.67 + 0.15, along) * (np.abs(through) < 0.24) * (p[:, 1] < -0.78), ramp(0.3, 0.85, along)
        _, at, u, _ = _ear(1)
        at, u = at.reshape(-1, 3), u.ravel()
        tree = kdtree.KDTree(len(at))
        for i, q in enumerate(at): tree.insert(q, i)
        tree.balance()
        found = [tree.find((abs(a), b, c))[1:] for a, b, c in p.tolist()]
        i, far = np.array([q[0] for q in found]), np.array([q[1] for q in found], np.float32)
        return ramp(0.075, 0.045, far) * ramp(root, root + 0.20, u[i]), u[i].astype(np.float32)

    def paint(self, mesh):
        kind = self.look.get('kind', 'asian')
        c = {k: np.array(v, np.float32)[None] for k, v in SKINS[kind].items()}
        p, n, seed = fur._points(mesh), fur._points(mesh, 'normal'), self.look.get('seed', 1)
        x, y, z = p.T
        large, medium, fine = fur._clouds(p, 0.55, seed, 3), fur._clouds(p, 0.10, seed + 3, 3), fur._clouds(p, 0.026, seed + 9, 2)
        k = lambda a: np.clip(a, 0, 1)[:, None].astype(np.float32)
        def mix(a, b, t): return a * (1 - t) + b * t
        skin = np.repeat(c['body'], len(p), 0) * (1 + 0.22 * large + 0.16 * medium + 0.12 * fine)[:, None]
        net = np.maximum(0.8 * _net(p, 17) * (1 - 0.6 * ramp(-1.75, -1.95, y)), 0.75 * _net(p, 55, 5))
        skin = mix(skin, c['crease'], k(0.42 * net))
        # It throws mud and dust on itself: back, head and flanks; legs are wet earth up to the knee
        dust = ramp(0.0, 0.9, n[:, 2] + 0.5 * large) * ramp(1.9, 2.5, z) * 0.55 + 0.40 * ramp(0.15, 0.6, fur._clouds(p, 0.35, seed + 21, 4)) + 0.6 * ramp(0.75, 0.10, z + 0.12 * medium)
        skin = mix(skin, c['mud'] * (1 + 0.15 * medium)[:, None], k(dust * (1 - 0.55 * net) * 0.75))
        ear, much = self._eared(p)
        if kind == 'asian':  # freckles of bare pink on trunk, brow, cheeks and the rims of the ears
            rim = ear * ramp(0.45, 1.0, much)
            where = 0.9 * about(p, (0.0, -2.42, 1.6), (0.22, 0.22, 0.75)) + 0.5 * about(p, (0.0, -2.28, 2.45), (0.25, 0.2, 0.25)) + 0.7 * rim
            spots = ramp(0.16, 0.42, fur._clouds(p, 0.022, seed + 31, 2) + 0.35 * fur._clouds(p, 0.10, seed + 33, 2)) * np.clip(where, 0, 1)
            skin = mix(skin, c['flesh'] * (1 + 0.15 * fine)[:, None], k(0.75 * spots))
        # Nails, ivory, tears below the eye
        horn = np.zeros(len(p), np.float32)
        for at_y, count in ((-0.86, 5), (1.27, 4)):
            for i in range(count):
                a = math.radians(-64 + 128 * i / (count - 1))
                d = np.linalg.norm((np.concatenate((np.abs(p[:, :1]), p[:, 1:]), 1) - np.array((0.345 + 0.212 * math.sin(a), at_y - 0.212 * math.cos(a), 0.065))) * (1, 1, 0.85), axis=1)
                horn = np.maximum(horn, ramp(0.050, 0.042, d))
        skin = mix(skin, np.array((0.300, 0.230, 0.165), np.float32)[None] * (1 + 0.12 * medium)[:, None], k(0.85 * horn))
        line = np.array(TUSK, np.float32)
        t = np.clip((-2.30 - y) / 0.96, 0, 1)
        middle = np.stack([np.interp(t, (0, 0.33, 0.68, 1.0), line[:, j]) for j in range(3)], 1)
        middle[:, 2] += (0.10 if kind == 'asian' else -0.42) * t ** 1.6
        ivory = (y < -2.36) * ramp(0.15, 0.11, np.linalg.norm(np.stack((np.abs(x), z), 1) - middle[:, [0, 2]], axis=1)) * (np.abs(x) > 0.30)
        skin = mix(skin, np.array((0.560, 0.475, 0.330), np.float32)[None] * (1 - 0.25 * ramp(0.25, 0.0, t) + 0.08 * medium)[:, None], k(ivory))
        eye = np.linalg.norm(np.concatenate((np.abs(p[:, :1]), p[:, 1:]), 1) - np.array(EYE), axis=1)
        tears = about(p, (0.43, -2.13, 2.36), (0.08, 0.030, 0.09)) * (kind == 'asian') + ramp(0.07, 0.035, eye)
        skin = mix(skin, skin * 0.30, k(0.8 * tears))
        gloss = np.clip(0.10 + 0.75 * ivory + 0.35 * horn + 0.5 * tears, 0, 1)
        smooth = 1 - np.clip(ivory + horn, 0, 1)
        beast.write(mesh, creased=smooth * (1 - 0.75 * np.maximum(ear, ramp(-1.75, -1.95, y))), fine=smooth, hue=np.clip(skin, 0.002, 0.9), skin=np.clip(skin, 0.002, 0.9), bare=np.ones(len(p), np.float32), gloss=gloss, far=np.zeros(len(p), np.float32), lies=np.repeat(np.array((0, 0, -1.0), np.float32)[None], len(p), 0))

    def skin(self):
        m, tree, shader = M._new('hide of an elephant', 0.85)
        if not tree: return m
        def read(name, fac=False):
            a = tree.nodes.new('ShaderNodeAttribute')
            a.attribute_name = name
            return a.outputs['Fac' if fac else 'Color'], a
        tree.links.new(read('skin')[0], shader.inputs['Base Color'])
        place = read('at rest')[1].outputs['Vector']
        skin, fine = read('creased', True)[0], read('fine', True)[0]
        def times(a, b):
            out = M._node(tree, 'ShaderNodeMath', operation='MULTIPLY')
            for i, x in enumerate((a, b)):
                if isinstance(x, (int, float)): out.inputs[i].default_value = x
                else: tree.links.new(x, out.inputs[i])
            return out.outputs[0]
        # Nets of creases, bent and drawn out: coarse on the body, fine on head, trunk and ears, none on ivory and nails
        bend = M._node(tree, 'ShaderNodeTexNoise', Scale=9.0, Detail=4.0)
        tree.links.new(place, bend.inputs['Vector'])
        add = M._node(tree, 'ShaderNodeVectorMath', operation='MULTIPLY_ADD')
        add.inputs[1].default_value = (0.055, 0.055, 0.055)
        tree.links.new(bend.outputs['Color'], add.inputs[0])
        tree.links.new(place, add.inputs[2])
        patchy = M._grey(tree, M._noise(tree, place, 7, 3), 0.30, 0.70, 0.35, 1.0)
        for scale, squash, high, share, where in ((40.0, (0.7, 1.2, 1.0), 0.0050, 0.60, skin), (85.0, (1.0, 1.0, 1.35), 0.0026, 0.60, None), (190.0, (1.0, 1.0, 1.0), 0.0014, 0.70, None)):
            wide = M._node(tree, 'ShaderNodeVectorMath', operation='MULTIPLY')
            wide.inputs[1].default_value = squash
            tree.links.new(add.outputs[0], wide.inputs[0])
            net = M._node(tree, 'ShaderNodeTexVoronoi', Scale=scale, feature='DISTANCE_TO_EDGE')
            tree.links.new(wide.outputs[0], net.inputs['Vector'])
            M._bump(tree, shader, M._ramp(tree, net.outputs[0], (0.0, (0, 0, 0)), (0.16, (1, 1, 1))), high, times(times(patchy, share), where or fine))
        M._bump(tree, shader, M._noise(tree, place, 300, 3), 0.0008, times(0.6, fine))
        tree.links.new(M._ramp(tree, read('gloss', True)[0], (0.0, (0.90,) * 3), (1.0, (0.30,) * 3)), shader.inputs['Roughness'])
        shader.inputs['Specular IOR Level'].default_value = 0.35
        return m

    def more(self):
        """Eyes, small under heavy lids, and the tail with its skin"""
        out = []
        for s in (1, -1):
            b = bmesh.new()
            bmesh.ops.create_uvsphere(b, u_segments=32, v_segments=20, radius=0.030)
            ball = craft.from_bmesh(b, 'eye of an elephant')
            for name, color, rough in (('iris of an elephant', (0.110, 0.045, 0.014), 0.06), ('pupil of a horse', (0.003, 0.003, 0.005), 0.03)):
                m, tree, shader = M._new(name, rough)
                if tree: shader.inputs['Base Color'].default_value = (*color, 1)
                ball.data.materials.append(m)
            for f in ball.data.polygons: f.material_index = int(f.center.z > 0 and math.hypot(f.center.x, f.center.y) < 0.0125)
            ball.data.transform(Vector((s, -0.55, 0.02)).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4())
            at = (s * (EYE[0] - 0.016), EYE[1], EYE[2])
            out.append(craft.move(ball, at=at))
            lid, *_ = beast.lids(at, 0.030, s, M.plain('lid of an elephant', (0.105, 0.088, 0.075), 0.95, bumps=260, deep=0.0016), top=0.22, low=-0.45)
            out.append(lid)
        return {'eyes': out, 'cord': [craft.rope(self._tail()[:7], [0.060, 0.050, 0.042, 0.031, 0.024, 0.020, 0.012], 'tail', self.body.data.materials[0], sides=5)]}

    def _tail(self):
        root, bend, tip = (self.SPINE_AT(b) for b in ('tail', 'tail2', None))
        return [root + Vector((0, -0.16, 0.03)), root + Vector((0, 0.03, -0.05)), root.lerp(bend, 0.5) + Vector((0, 0.02, 0)), bend, bend.lerp(tip, 0.55), tip + Vector((0, 0, 0.02)), tip + Vector((0, 0.01, -0.08)), tip + Vector((0.01, 0.01, -0.30))]

    def SPINE_AT(self, b): return Vector(self.SPINE[b][1]) if b else Vector(self.SPINE['tail2'][2])

    def grown(self):
        """The tail: a cord of skin with a brush of wire at its end"""
        out, seed, path = horse_hair.Groom(), self.look.get('seed', 1), self._tail()
        line = [path[4], path[5] + Vector((0, 0, 0.08)), path[5] - Vector((0, 0, 0.02)), path[6], path[7]]
        out['tail'] = horse_hair.brush(line, [0.021, 0.030, 0.042, 0.046, 0.022], (0.022, 0.017, 0.014), 4000, seed + 4, strand=0.005, kind='tail', fray=0.25, thick=2.2e-4)
        return out


if __name__ == '__main__':
    import daylight
    S, out = sys.argv[1], sys.argv[2]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    c = Elephant(kind=sys.argv[3] if len(sys.argv) > 3 else 'asian')
    c.grow(1000)
    camera = daylight.stage(24)
    for i, view in enumerate(((0, -0.45, 1.5, 90, 2, 5.0), (0, -0.5, 1.6, 35, 6, 4.4), (0, -2.1, 2.2, 55, 4, 1.9))): daylight.shoot(camera, f'{out}-{i}.jpg', *view, (900, 760))
