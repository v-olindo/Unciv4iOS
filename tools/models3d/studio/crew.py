"""
People who work ships: the studio's base human, dressed, posed by its rig with inverse kinematics, then brought down to what a man of some 20 pixels needs. Each is kept in the work folder
once made. figure(...) gives (what is baked, what the phone draws): feet on the floor at the origin, looking along -y. Faces carry 'team' and 'made', see shipyard.py.
"""
import hashlib
import json
import math
import os
import random
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import bmesh
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree
import craft
import human
import maps
import materials as M
import rig as rigging
import shipwright as S

WORK = os.environ.get('STUDIO_WORK') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work')
MADE = ('wood', 'skin', 'wool', 'linen', 'leather', 'bronze', 'iron', 'fur', 'rope', 'steel', 'paint')  # numbers of the layer 'made'
PEOPLES = {'south': {'caucasian': .8, 'african': .2}, 'north': {'caucasian': 1.0}, 'africa': {'african': 1.0}, 'east': {'asian': 1.0}, 'america': {'asian': .8, 'caucasian': .2}, 'orient': {'caucasian': .7, 'asian': .15, 'african': .15},
           'pacific': {'asian': .6, 'african': .4}}
# Photograph of the studio's skins, and its tone
SKINS = {'south': ('young_caucasian_male', (0.80, 0.63, 0.49)), 'north': ('middleage_caucasian_male', (1.0, 0.92, 0.86)), 'africa': ('young_african_male', (0.95, 0.90, 0.86)), 'east': ('young_asian_male', (0.96, 0.86, 0.74)), 'america': ('middleage_asian_male', (0.80, 0.64, 0.52)), 'orient': ('young_caucasian_male2', (0.72, 0.57, 0.45)), 'pacific': ('young_asian_male', (0.70, 0.54, 0.43))}


# --- Poses. Metres beside, above and ahead of where he stands

def standing(p, lean=0, look=(4, 0, 0), wide=0.16, hands=None, turn=0, step=0.0):
    p.body((0, turn * 0.4, 0), (lean, turn * 0.6, 0), look, sink=0.02)
    p.foot('L', wide, step, out=14)
    p.foot('R', wide, -step, out=18)
    hands = hands or {}
    for s, k in (('L', 1), ('R', -1)):
        at = hands.get(s, (0.24 * k, 0.86, 0.04))
        p.hand(s, at[:3], at[3] if len(at) > 3 else (0, 0.1, 1), at[4] if len(at) > 4 else (0, -1, 0.1) if len(at) < 4 else None, (0.25 * k, -0.25, -0.35))


def rowing(p, pull=0.0, out=0.0, legs=0.52, slope=0.0, look=(0, 0, 0)):
    """On a thwart. [look]: where his head is turned. [pull]: 0 arms stretched ahead, 1 drawn to the chest, [slope]: how steep the handle rises towards his left"""
    p.body((0, 0, 0), (22 - 40 * pull, 0, 0), (-8 + 22 * pull + look[0], look[1], look[2]), sink=0.50, ahead=-0.06)
    for s in 'LR': p.foot(s, 0.13, legs, out=8)
    for s, k in (('L', 1), ('R', -1)):
        p.hand(s, (0.15 * k + out, 0.755 + 0.06 * pull + 0.15 * k * slope, 0.62 - 0.40 * pull), (-k, 0, 0), (0, 0.5, 1), (0.35 * k, -0.25, -0.3))


def sitting(p, look=(6, 20, 0)):
    p.body((0, 0, 0), (14, 6, 0), look, sink=0.50)
    for s in 'LR': p.foot(s, 0.17, 0.46, out=14)
    p.hand('L', (0.17, 0.62, 0.36), (-1, 0, 0.3), (0, 0.5, 1), (0.4, -0.1, -0.3))
    p.hand('R', (-0.17, 0.62, 0.34), (1, 0, 0.3), (0, 0.5, 1), (-0.4, -0.1, -0.3))


def hauling(p, low=0.0, side=1, aside=0.0):
    """Leaning back on a rope or a net, one hand before the other. [aside]: how far to his right the rope runs, as it does not go through him"""
    p.body((-14, 0, 0), (-6 + 46 * low, 0, 0), (10, 0, 0), sink=0.16 + 0.12 * low, ahead=-0.14)
    p.foot('L', 0.13, 0.34, out=6)
    p.foot('R', 0.15, -0.20, out=24)
    p.hand('L', (0.06 * side - aside, 1.15 - 0.45 * low, 0.36 - 0.25 * aside + 0.10 * low), (-0.4, 1, 0), (0, 0, 1), (0.5, -0.3, -0.3))
    p.hand('R', (-0.05 * side - aside, 1.05 - 0.45 * low, 0.22 - 0.35 * aside), (0.4, 1, 0), (0, 0, 1), (-0.5, -0.3, -0.3))


def bending(p):
    """Both hands down in a net or a basket"""
    p.body((20, 0, 0), (44, 0, 0), (-10, 8, 0), sink=0.20, ahead=-0.05)
    p.foot('L', 0.17, 0.16, out=14)
    p.foot('R', 0.17, -0.12, out=18)
    p.hand('L', (0.17, 0.50, 0.50), (-1, 0.2, 0.3), (0, -1, 0.4), (0.5, 0, -0.2))
    p.hand('R', (-0.17, 0.46, 0.46), (1, 0.2, 0.3), (0, -1, 0.4), (-0.5, 0, -0.2))


def steering(p, side=0, up=1.02, out=0.30, at=None):
    """A tiller in each hand, or both hands on one at his [side]: 1 left, -1 right. [at]: or where exactly the left and the right hand are"""
    if at: return standing(p, lean=5, look=(2, -12 * side, 0), wide=0.19, hands={s: (*at[i], (-k, 0.1, 0), (0, 0.5, 1)) for i, (s, k) in enumerate((('L', 1), ('R', -1)))}, step=0.14)
    standing(p, lean=4, look=(2, -8 * side, 0), wide=0.19, hands={s: (out * k if side == 0 else 0.25 * side + 0.13 * k, up, 0.34, (-k, 0.1, 0), (0, 0.5, 1)) for s, k in (('L', 1), ('R', -1))}, step=0.14)


def on_guard(p, look=(0, -12, 0)):
    """Shield before the chest, spear upright in the right hand"""
    standing(p, lean=3, look=look, wide=0.18, step=0.10, turn=-12,
             hands={'L': (0.20, 1.12, 0.30, (0.25, 1, 0), (0.1, 0, 1)), 'R': (-0.34, 1.10, 0.20, (0, 1, 0.03), (-0.3, 0, 1))})


def pointing(p):
    standing(p, lean=2, look=(-4, 4, 0), wide=0.18, step=0.16, hands={'R': (-0.20, 1.44, 0.56, (0, 1, 0), (-0.4, 0, 1)), 'L': (0.25, 0.90, 0.10)})


def climbing(p, k=0):
    """On the shrouds: [k] flips which leg is up"""
    a, b = ('L', 'R') if k == 0 else ('R', 'L')
    p.body((6, 0, 0), (4, 0, 0), (-24, 0, 0), sink=0.02)
    p.foot(a, 0.12, 0.17, lift=0.34, pitch=20)
    p.foot(b, 0.12, 0.16, lift=0.0, pitch=20)
    for s, k_, up in ((a, 1 if a == 'L' else -1, 1.42), (b, 1 if b == 'L' else -1, 1.72)): p.hand(s, (0.17 * k_, up, 0.55), (1, 0, 0), (0, 0.3, 1), (0.4 * k_, -0.4, -0.2))


GRIPPING = ('rowing', 'hauling', 'steering', 'climbing', 'on_guard')  # where a pose says where a hand is, that is the hollow of its fist


class Fists(rigging.Poser):
    hollow = None  # where that is, against the control of the hand

    def hand(self, side, at, *a, **k):
        super().hand(side, at, *a, **k)
        if not self.hollow: return
        aim, wrist = rigging.spot(*at), rigging.spot(*at)
        for _ in range(5):  # as another wrist has other limits
            bpy.context.view_layer.update()
            wrist += aim - self.p['hand.ik.' + side].matrix @ self.hollow[side]
            super().hand(side, (wrist.x, wrist.z, -wrist.y), *a, **k)


class Hands:
    """Takes the place of a man's rig when a pose is only asked where it puts the hands"""
    def __init__(self): self.at = {}
    def hand(self, side, at, *a, **k): self.at[side] = at
    def __getattr__(self, name): return lambda *a, **k: None


def grips(pose, how=None):
    """{'L', 'R': where that hand is}, in the coordinates of figure(...)"""
    stub = Hands()
    POSES[pose](stub, **(how or {}))
    return {s: Vector((p[0], -p[2], p[1])) for s, p in stub.at.items()}


def holding(place, pose, how, base, bones, reach=0.55):
    """Weights of somebody whose hands go wherever that goes which they hold: [bones] {'L', 'R': bone, or {bone: share}}. The rest of him follows [base], arms are in between."""
    hands = {s: place @ v for s, v in grips(pose, how).items() if s in bones}
    def on(p):
        side, far = min(((s, (p - v).length) for s, v in hands.items()), key=lambda e: e[1])
        k = max(0.0, min(1.0, (reach - far) / (reach - 0.17)))
        k = k * k * (3 - 2 * k)
        out = {b: w * (1 - k) for b, w in base(p).items()}
        goes = bones[side] if isinstance(bones[side], dict) else {bones[side]: 1.0}
        for b, w in goes.items(): out[b] = out.get(b, 0) + k * w
        return out
    return on


POSES = dict(standing=standing, rowing=rowing, sitting=sitting, hauling=hauling, bending=bending, steering=steering, on_guard=on_guard, pointing=pointing, climbing=climbing)


# --- Dress. Colours as on the screen; 'nation': the game's

def _z(full, b): return human.at(full, b).z


class Man:
    def __init__(self, people, build, seed, hair=(0.05, 0.035, 0.025)):
        body, details = human.somebody(build, PEOPLES[people], seed)
        self.body, self.full = human.build('sailor', body, details)
        human.neutral(self.full, head=1.16, hands=1.22)
        for s in 'RL': human.grip(self.full, s)
        human.freeze(self.body, self.full)
        self.rows = rigging.weights(self.body)
        self.bare = {}
        self.parts = [('skin', 1.0, self.body, None)]  # made of, team, thing, bone or None: as the body beneath
        for ball in human.eyes(self.full, (0.12, 0.17, 0.20) if people == 'north' and seed % 2 else (0.10, 0.055, 0.028)):
            at_ = human.at(self.full, 'eye.' + ball.name.split('.')[0][-1])
            ball.data.transform(Matrix.Translation(at_) @ Matrix.Scale(1.13, 4) @ Matrix.Translation(-at_))  # as large as the head
            self.parts.append(('skin', 1.0, ball, 'head'))
        self.hides, self.solids = [], []
        self.seed = seed
        self.body.data.materials.clear()
        # The studio's skin: red where blood is near, tanned where the sun gets, unshaven. Those who row and haul in the open wear little, so the sun gets nearly everywhere
        human.complexion(self.body, self.full, 0.8, 1.0, seed)
        for layer, least in (('tan', 0.85), ('red', 0.06)):
            values = self.body.data.attributes[layer].data
            for v in values: v.value = max(v.value, least)
        photo, tint = SKINS[people]
        self.body.data.materials.append(M.skin(f'skin {people} {seed % 5}', photo, tuple(c * (0.90 + 0.05 * (seed % 5)) for c in tint)))
        self.lowgear = []
        self.hair = hair
        f = self.full
        self.waist, self.knee, self.neck, self.hip = (_z(f, 'spine05') + _z(f, 'spine04')) / 2, _z(f, 'lowerleg01.L'), _z(f, 'neck01'), _z(f, 'upperleg01.L')
        self.head = human.at(f, 'head')
        self.top = max(v.co.z for v in self.body.data.vertices)
        self.eye = _z(f, 'eye.L')
        names = {g.index for g in self.body.vertex_groups if g.name.startswith(('wrist', 'finger', 'lowerarm', 'upperarm', 'metacarpal'))}
        self.arm = [sum(g.weight for g in v.groups if g.group in names) > 0.5 for v in self.body.data.vertices]
        b = bmesh.new()
        b.from_mesh(self.body.data)
        bmesh.ops.delete(b, geom=[v for v in b.verts if self.arm[v.index]], context='VERTS')
        trunk = craft.from_bmesh(b, 'trunk')
        self.trunk = BVHTree.FromPolygons([v.co.copy() for v in trunk.data.vertices], [tuple(p.vertices) for p in trunk.data.polygons])
        bpy.data.objects.remove(trunk)

    def along(self, p, s):
        """Share of the way down an arm: 0 shoulder, 1 elbow, 2 wrist"""
        a, b, c = (human.at(self.full, j + '.' + s) for j in ('upperarm01', 'lowerarm01', 'wrist'))
        t = (p - a).dot(b - a) / (b - a).length_squared
        return max(0, t) if t < 1 else 1 + max(0, (p - b).dot(c - b) / (c - b).length_squared)

    def is_arm(self, i): return self.arm[i]

    def garment(self, kind, color, where, off=0.014, team=1.0, covers=True, thick=0.0, folds=0.0, name='garment', material=None, wrapped=False):
        """Cut from the body's own surface. Its edges lie close to the skin; [folds]: how deep they are in which it hangs from the shoulders, or lies around the hips if [wrapped]."""
        b = bmesh.new()
        b.from_mesh(self.body.data)
        b.verts.ensure_lookup_table()
        keep = [where(f.calc_center_median(), sum(self.arm[v.index] for v in f.verts) > 2) for f in b.faces]
        layer = b.verts.layers.int.new('like')
        for v in b.verts: v[layer] = v.index
        if covers: self.hides.append([f.index for f, k in zip(b.faces, keep) if k])
        bmesh.ops.delete(b, geom=[f for f, k in zip(b.faces, keep) if not k], context='FACES')
        b.normal_update()
        rim = {v for v in b.verts if v.is_boundary}
        for _ in range(4):  # a hem is no staircase of faces
            to = {v: sum((e.other_vert(v).co for e in v.link_edges if e.is_boundary), Vector()) / max(1, sum(1 for e in v.link_edges if e.is_boundary)) for v in rim}
            for v, q in to.items(): v.co = v.co.lerp(q, 0.6)
        if folds:
            out = self._drape(b, off, folds, wrapped)
        else:
            next_ = {o for v in rim for e in v.link_edges for o in [e.other_vert(v)]} - rim
            for v, n in [(v, v.normal.copy()) for v in b.verts]:
                v.co += n * (off(v.co) if callable(off) else off) * (0.35 if v in rim else 0.8 if v in next_ else 1.0)
            out = craft.from_bmesh(b, name)
        out.data.materials.clear()
        out.data.materials.append(material or self.cloth(kind, color, team))
        self.parts.append((kind, team, out, None))
        return out

    def _drape(self, b, off, folds, wrapped):
        """Cloth does not show each muscle: it spans hollows, hangs in folds from the shoulders, which deepen towards the belt, and bulges over that; what is [wrapped] lies in turns around the hips"""
        from mathutils.kdtree import KDTree
        layer = b.verts.layers.int['like']
        kd = KDTree(len(b.verts))
        for v in b.verts: kd.insert(v.co, v[layer])
        kd.balance()
        for _ in range(2): bmesh.ops.subdivide_edges(b, edges=list(b.edges), cuts=1, use_grid_fill=True, smooth=0.6)
        inner = [v for v in b.verts if not v.is_boundary]
        for _ in range(14): bmesh.ops.smooth_vert(b, verts=inner, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        b.normal_update()
        y, high, low = human.at(self.full, 'spine05').y, self.neck, self.waist
        skin = BVHTree.FromPolygons([v.co.copy() for v in self.body.data.vertices], [tuple(p.vertices) for p in self.body.data.polygons])
        edge = {v: 0 for v in b.verts if v.is_boundary}  # steps from the nearest hem
        front = set(edge)
        for k in range(1, 9):
            front = {o for v in front for e in v.link_edges for o in [e.other_vert(v)]} - set(edge)
            for v in front: edge[v] = k
        def ridge(x, sharp=1.5): return (1 - min(1, abs(x) * 2.4)) ** sharp
        moved = []
        for v in b.verts:
            c = v.co
            like = kd.find(c)[1]
            far = off(c) if callable(off) else off
            a = math.atan2(c.x, -(c.y - y))
            s = self.seed * 3.7
            if wrapped:
                turn = c.z * 30 + math.sin(a + s) * 1.3 + 0.9 * noise.noise(Vector((math.cos(a), math.sin(a), c.z * 6 + s)))
                far += folds * (ridge(noise.noise(Vector((turn, math.sin(a) * 0.5, s)))) + 0.35 * ridge(noise.noise(Vector((turn * 2.3, math.cos(a), s + 9)))))
            elif self.arm[like]:
                t = self.along(c, 'L' if c.x > 0 else 'R')
                far += folds * 0.8 * ridge(noise.noise(Vector((t * 5.5 + c.z * 5, c.y * 9, s))))
            else:
                t = max(0, min(1, (high - c.z) / max(0.01, high - low)))
                wander = a + 0.20 * noise.noise(Vector((c.z * 4, math.sin(a), s)))
                deep = 0.25 + 0.9 * t
                def round_(r, z, s_): return noise.noise(Vector((math.cos(wander) * r, math.sin(wander) * r, z + s_)))
                far += folds * deep * (1.1 * ridge(round_(3.2, c.z * 1.3, s)) + 0.45 * ridge(round_(7.5, c.z * 2.6, s + 5))) - 0.25 * folds * t
                if c.z > low - 0.02: far += folds * 1.1 * math.exp(-((c.z - low - 0.055) / 0.042) ** 2)  # bulges over the belt
                far += folds * 0.28 * math.exp(-abs(c.z - low) / 0.05) * math.sin(a * 23 + 3 * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, s))))
                far *= 1 - 0.80 * math.exp(-((c.z - low) / 0.020) ** 2)  # drawn in by it
            k = edge.get(v, 9)
            far *= 0.30 + 0.70 * min(1, k / 6)
            hit, n, _, _ = skin.find_nearest(c)
            under = (c - hit).dot(n)
            moved.append((v, c + v.normal * (far - min(under, far * 0.6)), like))
        for v, at, like in moved:
            v.co = at
            v[layer] = like
        bmesh.ops.smooth_vert(b, verts=inner, factor=0.35, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        for _ in range(12):  # hems are cut, not torn
            to = {v: [e.other_vert(v).co for e in v.link_edges if e.is_boundary] for v in b.verts if v.is_boundary}
            to = {v: sum(q, Vector()) / len(q) for v, q in to.items()}
            for v, q in to.items(): v.co = v.co.lerp(q, 0.5)
        near = [v for v in b.verts if 0 < edge.get(v, 9) < 4]
        for _ in range(4): bmesh.ops.smooth_vert(b, verts=near, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        for v in b.verts:  # nobody shines through
            hit, n, _, _ = skin.find_nearest(v.co)
            out = (v.co - hit).dot(n)
            least = 0.004 if edge.get(v, 9) < 2 else 0.008
            if out < least: v.co += n * (least - out)
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        return craft.from_bmesh(b, 'garment')

    def cloth(self, kind, color, team):
        if team < 0.9: color = (0.82, 0.82, 0.82)
        if kind in ('wool', 'linen'): return M.woven(f'{kind} {tuple(round(c, 2) for c in color)}', color, 0.9, threads=420, deep=0.3)
        return M.plain(f'{kind} {tuple(round(c, 2) for c in color)}', color, 0.88, bumps=9, deep=0.01)

    def tunic(self, kind, color, sleeve=0.5, hem=0.35, team=1.0, girdle=(0.20, 0.11, 0.06), folds=0.022):
        """[sleeve]: along the arm, [hem]: metres below the waist"""
        side = lambda p: 'L' if p.x > 0 else 'R'
        self.garment(kind, color, lambda p, arm: self.hip - 0.02 < p.z < self.neck - 0.005 and not arm or arm and self.along(p, side(p)) < sleeve, 0.014, team, folds=folds)
        self.skirt(kind, color, hem, team)
        if girdle: self.ring(self.waist, 0.05, 0.024, 'leather', girdle)

    def ring(self, z, deep, off, kind, color, team=1.0):
        y = human.at(self.full, 'spine05').y
        points, _ = craft.around(self.trunk, (0, y, z), (0, 0, 1), count=20, off=off)
        b = bmesh.new()
        low, high = ([b.verts.new(p + Vector((0, 0, dz))) for p in points] for dz in (-deep / 2, deep / 2))
        for i in range(len(points)): b.faces.new((low[i], low[(i + 1) % len(points)], high[(i + 1) % len(points)], high[i]))
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        self.parts.append((kind, team, craft.from_bmesh(b, 'ring', self.cloth(kind, color, team)), None))

    def skirt(self, kind, color, hem, team=1.0, flare=0.30):
        """Hangs from the waist in folds; its weights are those of the thighs beneath"""
        y = human.at(self.full, 'spine05').y
        count, rows = 108, 14
        b = bmesh.new()
        ring, _ = craft.around(self.trunk, (0, y, self.waist), (0, 0, 1), count=count, off=0.018)
        rnd = random.Random(self.seed)
        phase = rnd.uniform(0, 6)
        grid = []
        for r in range(rows + 1):
            t = r / rows
            line = []
            for i, p in enumerate(ring):
                a = 2 * math.pi * i / count
                # Gathered under the belt, in fewer and deeper folds the further down
                wave = noise.noise(Vector((math.cos(a) * 2.6, math.sin(a) * 2.6, phase + t * 0.5)))
                fold = 1 + (0.02 + 0.10 * t) * math.sin(a * 9 + phase + 5 * wave) + 0.05 * t * math.sin(a * 5 + 3 * wave) + 0.018 * (1 - 0.5 * t) * math.sin(a * 21 + 8 * wave)
                wide = (1 + (0.16 if t < 0.3 else 0.16) * min(1, t * 2.5) + flare * max(0, t - 0.25)) * fold
                line.append(b.verts.new((p.x * wide * 1.02, y + (p.y - y) * wide * 1.12, p.z - hem * t)))
            grid.append(line)
        for r in range(rows):
            for i in range(count): b.faces.new((grid[r][i], grid[r][(i + 1) % count], grid[r + 1][(i + 1) % count], grid[r + 1][i]))
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        out = craft.from_bmesh(b, 'skirt', self.cloth(kind, color, team))
        solid = maps.duplicate([out], 'solid skirt')
        b = bmesh.new()
        b.from_mesh(solid.data)
        bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0)
        b.to_mesh(solid.data)
        b.free()
        self.solids.append(solid)
        craft.modify(out, 'SOLIDIFY', thickness=0.012, offset=1)
        craft.settle(out)
        self.parts.append((kind, team, out, None))

    def loincloth(self, color, kind='linen', team=1.0):
        self.garment(kind, color, lambda p, arm: not arm and self.hip - 0.13 < p.z < self.waist, 0.012, team, folds=0.017, wrapped=True)
        self.ring(self.waist - 0.005, 0.045, 0.030, kind, tuple(c * 0.9 for c in color), team)  # its end, rolled in

    def trousers(self, kind, color, down=0.06, off=0.020):
        self.garment(kind, color, lambda p, arm: not arm and down < p.z < self.waist, lambda p: off + 0.030 * max(0, min(1, (self.knee - p.z) / 0.3)) if p.z < self.knee else off, folds=0.012)

    def shirt(self, kind, color, sleeve=1.9, off=0.022, team=1.0):
        side = lambda p: 'L' if p.x > 0 else 'R'
        self.garment(kind, color, lambda p, arm: not arm and self.waist - 0.08 < p.z < self.neck + 0.01 or arm and self.along(p, side(p)) < sleeve, off, team, folds=0.014)

    def mop(self, beard=False, color=None, covered=False, long=0.030):
        """Hair: a lumpy cap for its mass, and strands that grow out of it for the picture. Around the ears and to the nape; [covered]: only what looks out under a hat"""
        c, head, k = color or self.hair, self.head, 1.16  # heads are that much larger than life
        eye = human.at(self.full, 'eye.L')
        middle, top = head.z + (self.top - head.z) * 0.55, self.top
        def scalp(p, arm=False):
            if arm or p.z < head.z - 0.02: return False
            back = (p.y - eye.y) / (0.19 * k)
            edge = eye.z + 0.064 * k - max(0, back - 0.18) * 0.34 + 0.006 * noise.noise(p * 60)
            if back > 0.42 and abs(p.x) > 0.060 * k: edge = min(edge, eye.z + 0.02)
            return p.z > edge and back > -0.02 and not (covered and p.z > eye.z + 0.030)
        def comb(p, n):
            away = p - Vector((0, head.y + 0.045, top))
            along = away - n * away.dot(n)
            whorl = min(1, away.length / 0.045)
            return (along.normalized() * whorl + Vector((0.5, -0.9, 0.0)) * (1 - whorl)) + Vector((0, 0.15, -1.1 if p.z < middle + 0.06 else -0.45))
        look = M.strands(f'hair {tuple(round(x, 3) for x in c)}', c, tips=1.7)
        dense = M.strands(f'hair beneath {tuple(round(x, 3) for x in c)}', tuple(x * 0.7 for x in c))
        def mass(far, size): return lambda p: far + 0.005 * max(-0.6, noise.noise(p * size + Vector((self.seed * 2.3, 0, 0))))
        def grown(where, how, far, count, length, flow, seed):
            if not any(where(f.center) for f in self.body.data.polygons): return
            self.garment('fur', c, where, mass(far, 46), covers=False, name='hair', material=dense)
            strands = craft.coat(self.body, count, length, 'strands', look, flow=flow, lift=how, curl=0.60, thick=0.0023, seed=seed, where=where, steps=6, clump=0.70)
            self.parts.append(('fur', 1.0, strands, 'head'))
        grown(scalp, 0.95, 0.006, 5200 if not covered else 1800, long * 1.25, comb, self.seed + 60)
        if not covered:  # nobody is bald where it parts
            crown = Vector((0, head.y + 0.045, top))
            more = craft.coat(self.body, 800, long * 1.1, 'strands', look, flow=lambda p, n: (0.5 * math.sin(p.x * 90), -1, 0.25), lift=0.5, curl=0.7, thick=0.0023, seed=self.seed + 70, where=lambda p: (p - crown).length < 0.060, steps=6, clump=0.5)
            self.parts.append(('fur', 1.0, more, 'head'))
        if not covered or beard:
            for s in (-1, 1):
                e = human.at(self.full, 'eye.L' if s > 0 else 'eye.R')
                brow = craft.coat(self.body, 170, 0.0085, 'brow', look, flow=lambda p, n, s=s, e=e: (s, 0, 0.35 - 14 * max(0, s * (p.x - e.x))), lift=0.22, curl=0.10, thick=0.0010, seed=self.seed + 90 + s, steps=3, where=lambda p, e=e: 0.014 < p.z - e.z < 0.0215 and abs(p.x - e.x) < 0.027 and p.y < e.y + 0.02)
                self.parts.append(('fur', 1.0, brow, 'head'))
        if not beard: return
        jaw = human.at(self.full, 'jaw')
        mouth = (human.at(self.full, 'oris05') + human.at(self.full, 'oris01')) / 2
        def chin(p, arm=False):
            if arm or p.y > eye.y + 0.075 * k or p.z < jaw.z - 0.13 * k: return False
            side = abs(p.x)
            if p.z > mouth.z + (0.022 + max(0, side / k - 0.045) * 0.9) * k: return False
            lips = side < 0.028 * k and abs(p.z - mouth.z) < 0.010 * k
            return not lips and (p - head).length < 0.24 * k and p.z > mouth.z - 0.075 * k and not (side < 0.012 and p.z > mouth.z + 0.016 * k)
        grown(chin, 0.60, 0.004, 2600, 0.036, lambda p, n: (p.x * 2.0, -0.28, -1), self.seed + 80)

    def cloak(self, color=(1, 1, 1), team=0.5, down=0.95, kind='wool', front=-35, back=205):
        """Pinned on the right shoulder, over the left and down his back in deep folds. [front], [back]: how far round him it goes, in degrees from straight ahead over his left"""
        y = human.at(self.full, 'spine05').y
        rows, count, rnd = 16, 46, random.Random(self.seed + 5)
        phase = rnd.uniform(0, 6)
        high = self.neck - 0.02
        levels = []
        for z in (high, high - 0.06, high - 0.14, high - 0.30, self.waist, self.hip - 0.05):
            points, _ = craft.around(self.trunk, (0, y, z), (0, 0, 1), count=90, off=0.0)
            levels.append((z, sorted((math.degrees(math.atan2(p.x, -(p.y - y))) % 360, math.hypot(p.x, p.y - y)) for p in points)))
        def wide(level, a):
            a %= 360
            return min(level, key=lambda q: min(abs(q[0] - a), 360 - abs(q[0] - a)))[1]
        b = bmesh.new()
        grid = []
        for r in range(rows + 1):
            t = r / rows
            z = high - down * t
            above_, below_ = next(((p, q) for p, q in zip(levels, levels[1:]) if p[0] >= z >= q[0]), (levels[-1], levels[-1]))
            w = 0 if above_ is below_ else (above_[0] - z) / (above_[0] - below_[0])
            line = []
            for i in range(count + 1):
                u = i / count
                a = front + (back - front) * u
                deep = wide(above_[1], a) * (1 - w) + wide(below_[1], a) * w
                deep = max(deep, (0.13 + 0.03 * abs(math.cos(math.radians(a)))) if t > 0.25 else 0.0)
                fold = math.sin(u * 2 * math.pi * 7 + phase + 1.5 * t) + 0.5 * math.sin(u * 2 * math.pi * 12 + phase * 2)
                far = deep + 0.030 + 0.05 * t + 0.022 * min(1, 0.25 + t * 1.4) * fold
                x = far * math.sin(math.radians(a))
                line.append(b.verts.new((x, y - far * math.cos(math.radians(a)), z + 0.05 * (1 - t) * math.cos(math.radians(a - 100)) - 0.10 * t * max(0, math.cos(math.radians(a - 90))))))
            grid.append(line)
        for p, q in zip(grid, grid[1:]):
            for i in range(count): b.faces.new((p[i], p[i + 1], q[i + 1], q[i]))
        b.normal_update()
        out = craft.from_bmesh(b, 'cloak', self.cloth(kind, color, team))
        craft.modify(out, 'SUBSURF', levels=1, render_levels=1)
        craft.settle(out)
        solid = maps.duplicate([out], 'solid cloak')
        craft.modify(solid, 'SOLIDIFY', thickness=0.034, offset=0)
        craft.settle(solid)
        self.solids.append(solid)
        craft.modify(out, 'SOLIDIFY', thickness=0.010, offset=0)
        craft.settle(out)
        self.parts.append((kind, team, out, None))

    def flaps(self, color, deep=0.15, wide=0.055, off=0.045, kind='linen', rows=2):
        """Pteruges: strips that hang from a corselet"""
        y = human.at(self.full, 'spine05').y
        for r in range(rows):
            points, normals = craft.around(self.trunk, (0, y, self.waist - 0.035), (0, 0, 1), count=int(0.95 / wide), off=off - 0.008 * r, start=0.14 * r)
            b = bmesh.new()
            for p, n in zip(points, normals):
                n = Vector((n.x, n.y, 0)).normalized()
                side = Vector((-n.y, n.x, 0)) * wide * 0.46
                rows_ = [[b.verts.new(p + s * side + n * (0.05 * t) + Vector((0, 0, -deep * t))) for s in (-1, 1)] for t in (0, 0.5, 1)]
                for q, o in zip(rows_, rows_[1:]): b.faces.new((q[0], q[1], o[1], o[0]))
            bmesh.ops.recalc_face_normals(b, faces=b.faces)
            out = craft.from_bmesh(b, 'flaps', self.cloth(kind, tuple(c * (1 - 0.12 * r) for c in color), 1.0))
            craft.modify(out, 'SOLIDIFY', thickness=0.006, offset=0)
            craft.settle(out)
            self.parts.append((kind, 1.0, out, None))

    def helmet(self, bronze=(0.62, 0.42, 0.17), open_face=False):
        """Corinthian: one sheet of bronze with slits for eyes and mouth and a long nose piece; or the later kind, with the face free and cheek pieces"""
        profile = [(0.121, -0.135), (0.121, -0.09), (0.122, -0.04), (0.125, 0.00), (0.124, 0.03), (0.116, 0.07), (0.098, 0.110), (0.066, 0.140), (0.030, 0.153), (0.0, 0.156)]
        fine = []
        for p, q in zip(profile, profile[1:]):
            n = max(1, round(math.hypot(q[0] - p[0], q[1] - p[1]) / 0.007))
            fine += [(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n) for i in range(n)]
        fine.append(profile[-1])
        metal = M.metal('bronze of helmets', bronze, 0.34, patina=(0.16, 0.20, 0.13), corroded=0.25)
        out = craft.lathe(fine, 'helmet', metal, steps=120)
        b = bmesh.new()
        b.from_mesh(out.data)
        rest = -0.030  # of its origin against the eyes, see below
        def gone(c):
            x, z = abs(c.x), c.z - rest
            if c.y > 0: return z < -0.062 + 0.02 * min(1, c.y / 0.05) if c.y < 0.045 else False  # cut away over the ears and shoulders
            if open_face: return x < 0.070 and z < 0.030 and not (x > 0.046 and z < -0.02) and not (x < 0.008 and z > -0.03)
            eyes = ((x - 0.040) / 0.027) ** 2 + ((z - 0.004) / 0.018) ** 2 < 1
            return eyes or 0.0 <= x < 0.013 + 0.05 * max(0, -z - 0.085) and z < -0.052
        bmesh.ops.delete(b, geom=[f for f in b.faces if gone(f.calc_center_median())], context='FACES')
        for v in b.verts:  # drawn forward over the cheeks, flared over the neck
            if v.co.z < rest:
                k = min(1, (rest - v.co.z) / 0.10)
                v.co.y += (-0.018 if v.co.y < 0 else 0.022) * k
        b.to_mesh(out.data)
        b.free()
        craft.modify(out, 'SOLIDIFY', thickness=0.006, offset=0)
        craft.modify(out, 'BEVEL', width=0.0015, segments=1, limit_method='ANGLE', angle_limit=math.radians(50))
        craft.settle(out)
        low = craft.lathe([(0.123, -0.13), (0.126, 0.0), (0.116, 0.07), (0.070, 0.138), (0.0, 0.156)], 'helmet low', None, steps=8)
        for t_ in (out, low): craft.move(t_, at=(0, self.head.y - 0.030, self.eye - rest))
        self.parts.append(('bronze', 1.0, out, 'head'))
        self.lowgear.append(('bronze', 1.0, low, 'head'))

    def hat(self, kind, color, profile, tilt=0, team=1.0):
        """Turned on a lathe: [(radius, height above the brow)]"""
        out = craft.lathe(profile, 'hat', self.cloth(kind, color, team), steps=18)
        craft.move(out, turn=(tilt, 0, 0))
        craft.move(out, at=(0, self.head.y - 0.030, self.eye + 0.045))
        self.gear(out, 'head', kind, team, steps=8, profile=profile, tilt=tilt)

    def gear(self, thing, bone, kind, team=1.0, steps=None, profile=None, tilt=0, low=None):
        """Something stiff on a bone. The phone draws [low], or the lathe again with fewer steps."""
        if low is None and profile:
            low = craft.lathe(profile, 'hat low', None, steps=steps)
            craft.move(low, turn=(tilt, 0, 0))
            craft.move(low, at=(0, self.head.y - 0.030, self.eye + 0.045))
        self.parts.append((kind, team, thing, bone))
        self.lowgear.append((kind, team, low or maps.duplicate([thing], 'gear low'), bone))

    def in_hand(self, side, things, lows, kind, team=1.0):
        from wardrobe import held, grasp
        m = grasp(*held(self.full, side))
        for t, l in zip(things, lows):
            t.data.transform(m)
            l.data.transform(m)
            self.gear(t, 'hand' + side, kind, team, low=l)

    def spear(self, long=2.3, side='R', low_grip=0.95):
        shaft = S.spar((0, 0, -low_grip), (0, 0, long - low_grip), (0.016, 0.015), 'shaft', S.timber('ash', (0.44, 0.30, 0.16), 'Z'), 10)
        thin = S.spar((0, 0, -low_grip), (0, 0, long - low_grip), (0.030, 0.028), 'shaft low', None, 3)
        self.in_hand(side, [shaft], [thin], 'wood')
        points = [(0.0, 0.0), (0.05, 0.07), (0.018, 0.30), (0.0, 0.34)]
        head = craft.lathe(points, 'point', M.metal('iron of spears', (0.42, 0.42, 0.43), 0.4), steps=12)
        dull = craft.lathe([(0.0, 0.0), (0.06, 0.08), (0.0, 0.36)], 'point low', None, steps=4)
        for t in (head, dull): craft.move(t, at=(0, 0, long - low_grip - 0.02))
        self.in_hand(side, [head], [dull], 'iron')

    def axe(self, long=0.95, grip=0.30, side='R'):
        shaft = S.spar((0, 0, -grip), (0, 0, long - grip), (0.017, 0.016), 'haft', S.timber('ash', (0.44, 0.30, 0.16), 'Z'), 8)
        thin = S.spar((0, 0, -grip), (0, 0, long - grip), (0.028, 0.028), 'haft low', None, 3)
        self.in_hand(side, [shaft], [thin], 'wood')
        def blade(k):
            b = bmesh.new()
            rim = [(0.02, 0.05), (0.10, 0.085), (0.20, 0.14), (0.235, 0.03), (0.215, -0.09), (0.10, -0.045), (0.02, -0.04)]
            for y in (-0.016 * k, 0.016 * k): b.faces.new([b.verts.new((0.0 + y * (0.3 if x > 0.18 else 1), -x * k, z * k + long - grip - 0.10)) for x, z in rim])
            b.verts.ensure_lookup_table()
            n = len(rim)
            for i in range(n): b.faces.new((b.verts[i], b.verts[(i + 1) % n], b.verts[n + (i + 1) % n], b.verts[n + i]))
            bmesh.ops.recalc_face_normals(b, faces=b.faces)
            return b
        self.in_hand(side, [craft.from_bmesh(blade(1), 'axe', M.metal('iron of spears', (0.42, 0.42, 0.43), 0.4))], [craft.from_bmesh(blade(1.25), 'axe low')], 'iron')

    def round_shield(self, radius=0.44, team=0.5, rim=(0.62, 0.42, 0.17), bowl=0.11):
        """The hoplite's: a bowl with a flat rim of bronze, painted in the nation's colours"""
        from wardrobe import shield_place
        face = [(radius * k, bowl * (1 - k ** 2.4)) for k in (0.0, 0.25, 0.5, 0.7, 0.86)]
        tall = craft.lathe(face + [(radius * 0.86, 0.0), (0.0, 0.0)][:0] + [(radius * 0.87, bowl * 0.28)], 'shield', self.cloth('paint', (0.8, 0.8, 0.8), team), steps=36)
        edge = craft.lathe([(radius * 0.86, bowl * 0.30), (radius * 0.90, bowl * 0.24), (radius, bowl * 0.18), (radius, bowl * 0.10), (radius * 0.86, bowl * 0.12)], 'rim', M.metal('bronze of shields', rim, 0.35), steps=36)
        back = craft.lathe([(0.0, bowl * 0.7), (radius * 0.6, bowl * 0.5), (radius * 0.9, bowl * 0.10)], 'back', M.hide('hide of shields', (0.26, 0.15, 0.08)), steps=24)
        lows = [craft.lathe([(0.0, bowl), (radius * 0.55, bowl * 0.78), (radius * 0.86, bowl * 0.30)], 'shield low', None, steps=10),
                craft.lathe([(radius * 0.86, bowl * 0.30), (radius, bowl * 0.16)], 'rim low', None, steps=10), craft.lathe([(0.0, bowl * 0.7), (radius, bowl * 0.12)], 'back low', None, steps=8)]
        for t in (back, lows[2]): t.data.flip_normals()  # its hollow side
        m = shield_place(self.full)
        for t, l, kind, k in ((tall, lows[0], 'paint', team), (edge, lows[1], 'bronze', 1.0), (back, lows[2], 'leather', 1.0)):
            t.data.transform(m)
            l.data.transform(m)
            self.gear(t, 'handL', kind, k, low=l)

    # --- Done: posed, and the low one made

    def finish(self, pose, triangles=420, **how):
        bones = rigging.build(self.full)
        from wardrobe import held
        fists = {s: held(self.full, s) for s in 'RL'}
        poser = Fists(bones, {s: fists[s][1:] for s in 'RL'})
        if pose in GRIPPING: poser.hollow = {s: bones.data.bones['hand.ik.' + s].matrix_local.inverted() @ fists[s][0] for s in 'RL'}
        names = list(rigging.BONES)
        # Skin under clothes is not needed
        hidden = {i for some in self.hides for i in some}
        b = bmesh.new()
        b.from_mesh(self.body.data)
        layer = b.verts.layers.int.new('like')
        for v in b.verts: v[layer] = v.index
        b.faces.ensure_lookup_table()
        # A little of it stays at the edge
        bmesh.ops.delete(b, geom=[f for f in b.faces if f.index in hidden and all(all(g.index in hidden for g in e.link_faces) for e in f.edges)], context='FACES')
        skin = craft.from_bmesh(b, 'skin', self.body.data.materials[0])
        whole_body = maps.duplicate([self.body], 'whole body')
        self.parts[0] = ('skin', 1.0, skin, None)
        kd = None
        def weigh(thing, bone):
            nonlocal kd
            # Copies of the body still have the numbers of its groups in them
            b = bmesh.new()
            b.from_mesh(thing.data)
            for layer in list(b.verts.layers.deform.values()): b.verts.layers.deform.remove(layer)
            b.to_mesh(thing.data)
            b.free()
            thing.vertex_groups.clear()
            groups = {n: thing.vertex_groups.new(name=n) for n in names}
            like = thing.data.attributes.get('like')
            if bone is None and like is None:
                from mathutils.kdtree import KDTree
                if kd is None:
                    kd = KDTree(len(self.body.data.vertices))
                    for v in self.body.data.vertices:
                        if not self.arm[v.index]: kd.insert(v.co, v.index)
                    kd.balance()
            for v in thing.data.vertices:
                if bone: w = {bone: 1.0}
                else:
                    i = like.data[v.index].value if like else kd.find(v.co)[1]
                    w = self.rows[i]
                for n, x in sorted(w.items(), key=lambda e: -e[1])[:3]: groups[n].add((v.index,), x, 'REPLACE')
            m = thing.modifiers.new('rig', 'ARMATURE')
            m.object = bones
        layer = whole_body.data.attributes.new('like', 'INT', 'POINT')
        layer.data.foreach_set('value', range(len(whole_body.data.vertices)))
        sources = [whole_body, *self.solids]
        for _, _, t, bone in self.parts + self.lowgear: weigh(t, bone)
        for t in sources: weigh(t, None)
        poser.reset()
        POSES[pose](poser, **how)
        for b_ in rigging.PANELS: pass
        bpy.context.view_layer.update()
        for s, d in poser.short.items():
            if d > 12: print(f'  {pose}: the {s} wrist falls {d:.0f} degrees short')
        for t in [t for _, _, t, _ in self.parts + self.lowgear] + sources: craft.settle(t)
        talls = [t for _, _, t, _ in self.parts]
        # The low one: a skin around all that is soft, thinned out, and its gear
        gear = {id(t) for _, _, t, bone in self.parts if bone}
        low = maps.duplicate(sources, 'low')
        craft.modify(low, 'REMESH', mode='VOXEL', voxel_size=0.014)
        craft.modify(low, 'SMOOTH', factor=0.5, iterations=3)
        craft.settle(low)
        maps.thin(low, triangles)
        trees = [(BVHTree.FromObject(t, bpy.context.evaluated_depsgraph_get()), kind, team) for kind, team, t, _ in self.parts if id(t) not in gear]
        # What a face is made of is what most of it will be painted with: seen from as far outside as the baking looks from
        def worn(f):
            votes = {}
            for w in ((1, 1, 1), (4, 1, 1), (1, 4, 1), (1, 1, 4)):
                corners = [low.data.vertices[i].co for i in list(f.vertices)[:3]]
                at = sum((c * k for c, k in zip(corners, w)), Vector()) / sum(w) + f.normal * 0.05
                hits = [(hit[3], i) for i, (tree, _, _) in enumerate(trees) for hit in [tree.ray_cast(at, -f.normal, 0.12)] if hit[0]]
                i = min(hits)[1] if hits else min(((tree.find_nearest(f.center)[3] or 9), i) for i, (tree, _, _) in enumerate(trees))[1]
                votes[i] = votes.get(i, 0) + 1
            return max(votes, key=votes.get)
        self._mark(low, worn, [(k, t) for _, k, t in trees])
        # Out to the cloth that lies on the body
        around = BVHTree.FromPolygons([v.co.copy() for t in talls if id(t) not in gear for v in t.data.vertices], self._polygons([t for t in talls if id(t) not in gear]))
        for v in low.data.vertices:
            hit, n, _, far = around.find_nearest(v.co, 0.06)
            if hit and (hit - v.co).dot(v.normal) > 0: v.co = hit
        whole = [low]
        for kind, team, t, _ in self.lowgear:
            self._mark(t, lambda f: 0, [(kind, team)])
            whole.append(t)
        for t in whole:
            for l in [l.name for l in t.data.uv_layers]: t.data.uv_layers.remove(t.data.uv_layers[l])
            t.data.materials.clear()
            t.vertex_groups.clear()
        low = craft.join(whole, 'low')
        tall = craft.join(talls, 'tall')
        tall.vertex_groups.clear()
        for o in (bones, self.full, self.body, *sources): bpy.data.objects.remove(o)
        return tall, low

    @staticmethod
    def _polygons(things):
        out, first = [], 0
        for t in things:
            out += [tuple(first + i for i in p.vertices) for p in t.data.polygons]
            first += len(t.data.vertices)
        return out

    def _mark(self, thing, which, what):
        team, made = thing.data.attributes.new('team', 'FLOAT', 'FACE'), thing.data.attributes.new('made', 'INT', 'FACE')
        for f in thing.data.polygons:
            kind, t = what[which(f)]
            team.data[f.index].value, made.data[f.index].value = t, MADE.index(kind)


# --- Who they are: one function for each kind of sailor

OCHRE, CREAM, BROWN, RUST, GREY, INDIGO, WHITE = (0.52, 0.34, 0.13), (0.72, 0.62, 0.45), (0.24, 0.14, 0.08), (0.42, 0.16, 0.08), (0.34, 0.33, 0.31), (0.09, 0.13, 0.24), (0.78, 0.74, 0.66)


def oarsman(m, color=CREAM, bare=False):
    """Of the Mediterranean: in the heat with no more than a cloth round the hips"""
    if bare: m.loincloth(color)
    else:
        m.garment('wool', color, lambda p, arm: not arm and m.hip - 0.17 < p.z < m.neck - 0.005, 0.014, folds=0.022)
        m.ring(m.waist, 0.024, 0.028, 'rope', (0.34, 0.25, 0.15))
    m.mop(beard=m.seed % 2 == 0)


def seaman(m, color=OCHRE, hem=0.34, felt=True):
    """Exomis and the pointed felt cap of sailors, as Odysseus wears it on vases"""
    m.tunic('wool', color, sleeve=0.2, hem=hem)
    m.mop(beard=True, covered=felt)
    if felt: m.hat('wool', (0.46, 0.30, 0.16), [(0.112, -0.03), (0.110, 0.02), (0.085, 0.09), (0.045, 0.15), (0.0, 0.185)], tilt=10)


def hoplite(m, linen=True):
    """Marine of the 5th century: stiff linen corselet, crested helmet, greaves, large round shield, spear"""
    m.tunic('wool', RUST if m.seed % 2 else CREAM, sleeve=0.55, hem=0.36, girdle=None, folds=0.006)
    white = (0.76, 0.70, 0.56)
    plate = white if linen else (0.62, 0.42, 0.17)
    bronze = (0.62, 0.42, 0.17)
    metal = M.metal('bronze of crews', bronze, 0.36, patina=(0.16, 0.20, 0.13), corroded=0.25)
    m.garment('linen' if linen else 'bronze', plate, lambda p, arm: not arm and m.waist - 0.07 < p.z < m.neck + 0.01, 0.034, material=None if linen else metal)
    m.garment('linen' if linen else 'bronze', tuple(c * 0.92 for c in plate), lambda p, arm: not arm and p.z > m.neck - 0.17 and 0.055 < abs(p.x) < 0.125 and p.z < m.neck + 0.01, 0.042, covers=False, material=None if linen else metal)  # its shoulder pieces
    m.ring(m.waist + 0.02, 0.045, 0.040, 'leather', (0.22, 0.10, 0.05))
    m.flaps(white)
    m.garment('bronze', bronze, lambda p, arm: not arm and 0.10 < p.z < m.knee + 0.03 and p.y < human.at(m.full, 'lowerleg01.L').y + 0.03, 0.014, material=metal)
    m.helmet(bronze, open_face=m.seed % 2 == 0)
    m.mop(beard=True, covered=True)
    # The crest stands along the head, in the nation's colour
    def crest(wide, n):
        pts = [Vector((0, m.head.y - 0.030 + 0.165 * math.sin(a), m.eye + 0.075 + 0.160 * math.cos(a))) for a in [math.radians(-48 + 172 * i / n) for i in range(n + 1)]]
        return pts
    tall = S.beam(crest(0, 12), 'crest', m.cloth('fur', (0.8, 0.8, 0.8), 0.5), wide=0.035, deep=0.085, up=[Vector((0, p.y - m.head.y, p.z - m.head.z - 0.1)).normalized() for p in crest(0, 12)])
    low = S.beam(crest(0, 5), 'crest low', None, wide=0.05, deep=0.10, up=[Vector((0, p.y - m.head.y, p.z - m.head.z - 0.1)).normalized() for p in crest(0, 5)], tall=False)
    m.gear(tall, 'head', 'fur', 0.5, low=low)
    m.round_shield()
    m.spear()


def officer(m):
    """Trierarch: a cloak in the nation's colour over a white tunic"""
    m.tunic('wool', WHITE, sleeve=0.6, hem=0.38)
    m.cloak()
    m.mop(beard=True)


def mariner(m, shirt=CREAM, hose=(0.36, 0.28, 0.20), cap=(0.52, 0.09, 0.06)):
    """Seaman of about 1500: loose shirt to the hips, wide breeches to the knee, the red knitted cap of Portuguese sailors"""
    m.trousers('linen', hose, down=0.36, off=0.026)
    m.shirt('linen', shirt, sleeve=1.55)
    m.skirt('linen', shirt, 0.17, flare=0.10)
    m.mop(beard=m.seed % 2 == 0, covered=True)
    m.hat('wool', cap, [(0.118, -0.035), (0.126, 0.005), (0.112, 0.07), (0.06, 0.13), (0.0, 0.145)], tilt=8)


def captain(m):
    """Of the same time: dark doublet with skirts, cloak in the nation's colour, broad flat hat"""
    m.trousers('wool', (0.10, 0.09, 0.10), down=0.05, off=0.014)
    m.tunic('wool', (0.13, 0.10, 0.10), sleeve=1.9, hem=0.30)
    m.cloak(down=0.80, front=-30, back=210)
    m.mop(beard=True, covered=True)
    m.hat('wool', (0.10, 0.08, 0.09), [(0.20, -0.005), (0.205, 0.012), (0.125, 0.022), (0.130, 0.075), (0.09, 0.105), (0.0, 0.11)], tilt=6)


def tar(m, jacket=(0.07, 0.10, 0.20), trousers=(0.74, 0.70, 0.60), hat=(0.06, 0.055, 0.05)):
    """Man-of-war's man of about 1790: short jacket or checked shirt, wide trousers, round tarred hat"""
    m.trousers('linen', trousers, down=0.10, off=0.026)
    m.shirt('wool', jacket, sleeve=1.9)
    m.mop(covered=True)
    if hat: m.hat('leather', hat, [(0.185, -0.01), (0.19, 0.005), (0.122, 0.015), (0.120, 0.10), (0.0, 0.108)], tilt=4)


def sea_officer(m):
    """Coat in the nation's colour, white breeches, a cocked hat worn across"""
    m.trousers('linen', (0.80, 0.77, 0.70), down=0.36, off=0.014)
    m.garment('linen', (0.80, 0.78, 0.72), lambda p, arm: not arm and 0.06 < p.z < 0.36, 0.010)
    m.tunic('wool', (1, 1, 1), sleeve=1.9, hem=0.42, team=0.5, girdle=None)
    m.mop(covered=True)
    brim = [(0.0, 0.10), (0.11, 0.09), (0.13, 0.0), (0.0, -0.01)]
    m.hat('wool', (0.05, 0.05, 0.06), [(0.225, 0.03), (0.17, 0.02), (0.125, 0.0), (0.118, 0.07), (0.07, 0.115), (0.0, 0.125)], tilt=0)


def marine(m, musket=True):
    """Soldier aboard: coat in the nation's colour with crossed white belts, tall hat, musket at his side"""
    m.trousers('linen', (0.80, 0.77, 0.70), down=0.06, off=0.016)
    m.tunic('wool', (1, 1, 1), sleeve=1.9, hem=0.24, team=0.5, girdle=(0.78, 0.76, 0.70))
    m.mop(covered=True)
    m.hat('wool', (0.05, 0.05, 0.055), [(0.165, -0.01), (0.17, 0.005), (0.118, 0.012), (0.110, 0.16), (0.0, 0.165)], tilt=2)


def fisher(m, color=OCHRE, straw=True, bare=False):
    """Girt-up tunic that leaves a shoulder free, or only a cloth round the hips; hat of straw"""
    if bare: m.loincloth(color)
    else: m.tunic('wool', color, sleeve=0.12, hem=0.27)
    m.mop(beard=m.seed % 2 == 1, covered=straw)
    if straw: m.hat('linen', (0.66, 0.50, 0.24), [(0.27, -0.035), (0.275, -0.02), (0.125, 0.02), (0.110, 0.085), (0.05, 0.12), (0.0, 0.125)], tilt=7)


def pirate(m, color=BROWN, helmet=False, shield=False, hide=(0.20, 0.13, 0.08)):
    """Of no one's fleet: whatever he took. A hide over the shoulder, an axe or a spear"""
    m.tunic('wool', color, sleeve=0.3, hem=0.30)
    m.garment('fur', hide, lambda p, arm: not arm and m.neck - 0.20 < p.z < m.neck + 0.015 and (p.x > -0.02 or p.y > 0), 0.030, covers=False)
    m.mop(beard=True, covered=helmet)
    if helmet: m.hat('iron', (0.20, 0.19, 0.185), [(0.126, -0.03), (0.126, 0.03), (0.10, 0.10), (0.04, 0.15), (0.0, 0.19)], tilt=6)
    if shield: m.round_shield(0.36, rim=(0.16, 0.10, 0.06), bowl=0.08)
    m.axe()


KINDS = dict(fisher=fisher, pirate=pirate, mariner=mariner, captain=captain, tar=tar, sea_officer=sea_officer, marine=marine, oarsman=oarsman, seaman=seaman, hoplite=hoplite, officer=officer)


def figure(kind, pose, people='south', build='lean', seed=1, triangles=420, hair=(0.05, 0.035, 0.025), dress=None, how=None):
    """(tall, low) from the work folder, or made now"""
    told = json.dumps([kind, pose, people, build, seed, triangles, hair, dress, how], sort_keys=True, default=list)
    with open(os.path.abspath(__file__), 'rb') as file: version = hashlib.sha1(file.read()).hexdigest()[:8]
    key = hashlib.sha1((told + version).encode()).hexdigest()[:12]
    path = f'{WORK}/crew/{kind}-{pose}-{key}.blend'
    if not os.path.exists(path):
        os.makedirs(f'{WORK}/crew', exist_ok=True)
        m = Man(people, build, seed, hair)
        KINDS[kind](m, **(dress or {}))
        tall, low = m.finish(pose, triangles, **(how or {}))
        tall.name, low.name = 'crew tall', 'crew low'
        maps.unwrap(low, margin=0.004)
        bpy.data.libraries.write(path, {tall, low}, compress=True)
        for o in (tall, low): bpy.data.objects.remove(o)
    with bpy.data.libraries.load(path) as (source, into): into.objects = list(source.objects)
    found = {o.name.split('.')[0]: o for o in into.objects}
    for o in into.objects: bpy.context.scene.collection.objects.link(o)
    return found['crew tall'], found['crew low']


if __name__ == '__main__':
    # A sheet to look at: crew.py out.jpg kind:pose kind:pose ...
    import look
    bpy.ops.wm.read_factory_settings(use_empty=True)
    shown = []
    for k, name in enumerate(sys.argv[2:]):
        kind, pose = name.split(':')
        tall, low = figure(kind, pose, seed=k + 1)
        print(name, maps.count(tall), maps.count(low))
        craft.move(tall, at=(k * 1.3, 0, 0.0))
        craft.move(low, at=(k * 1.3, 0, -2.6))
        shown.append(tall)
    n = len(sys.argv) - 2
    look.shoot(sys.argv[1], at=((n - 1) * 0.65, 0, -0.35), yaw=28, pitch=10, tall=5.0, size=(260 * n + 160, 900), samples=16)
