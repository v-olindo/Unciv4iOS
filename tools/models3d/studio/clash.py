"""
Does anything go through anything? Every frame of every clip of a unit, on its finished low mesh: hands, forearms and what they hold against head, trunk, skirt and legs.
Prints for each clip how deep, where and when. blender/bin/python studio/clash.py archer 0 [clips]
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import rig as R
import unit

ALLOWED = 0.012  # metres: skin and cloth give way a little
SOLID = {'head': ('head',), 'trunk': ('torso', 'hips'), 'thigh': ('legR', 'legL')}
MOVES = {'right hand': ('handR',), 'left hand': ('handL',), 'right forearm': ('foreR',), 'left forearm': ('foreL',), 'string': ('string',), 'arrow': ('arrow',)}


def plays(clip, k, clips):
    """Whether the game ever shows the k-th outfit in a clip, see Individual.kt"""
    usual = {'idle': (0,), 'idle2': (1, 2), 'idle3': (2,), 'walk': (0,), 'walk2': (1,), 'walk3': (2,), 'rest': (0,) if 'rest2' in clips else (0, 1), 'rest2': (1,), 'guard': (0, 1)}
    return k in usual.get(clip, (0, 1, 2))


class Posed:
    """A person of a unit on the armature, as the game will have it"""
    def __init__(self, name, k, draft=False):
        self.unit = unit.load(name)
        d = self.d = np.load(unit.finished(name, k, draft))
        bpy.ops.wm.open_mainfile(filepath=f'{unit.WORK}/{name}0.blend')
        full = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
        first = np.load(f'{unit.WORK}/{name}0.npz')
        self.common = first['joints']
        self.rig = R.build(full)
        R.action.poser = R.Poser(self.rig, {s: tuple(Vector(v) for v in first['grips'][i]) for i, s in enumerate('RL')})
        if hasattr(self.unit, 'rigged'): self.unit.rigged(R.action.poser, False)
        self.names = list(R.BONES)
        w = d['near_bones'] / d['near_bones'].sum(1, keepdims=True)
        order = np.argsort(-w, 1)[:, :2]  # two bones, as the game has it
        self.w = np.zeros_like(w)
        np.put_along_axis(self.w, order, np.take_along_axis(w, order, 1), 1)
        self.w /= self.w.sum(1, keepdims=True)
        self.main = order[:, 0]
        self.places = d['near_places'] + w @ (self.common - d['joints'])
        self.triangles = d['near_triangles']

    def moments(self, act, step=2):
        """(second, places of all vertices) from what is written into the file"""
        axes = np.array(((1, 0, 0), (0, 0, 1), (0, -1, 0)), float)
        from mathutils import Quaternion
        for second, row in R.sampled(self.rig, act, step=step):
            whole, at, out = {}, {}, np.zeros_like(self.places)
            for i, b in enumerate(self.names):
                (x, y, z, w), shift = row[b]
                turn = axes.T @ np.array(Quaternion((w, x, y, z)).to_matrix()) @ axes
                move = axes.T @ np.array(shift) if shift else np.zeros(3)
                parent = R.BONES[b][0]
                if parent:
                    j = self.names.index(parent)
                    whole[b] = whole[parent] @ turn
                    at[b] = at[parent] + whole[parent] @ (self.common[i] - self.common[j] + move)
                else: whole[b], at[b] = turn, self.common[i] + move
                out += self.w[:, i:i + 1] * ((self.places - self.common[i]) @ whole[b].T + at[b])
            yield second, out

    def part(self, bones):
        """Triangles that belong to some bones alone"""
        ids = [self.names.index(b) for b in bones if b in self.names]
        mine = np.isin(self.main, ids)
        return self.triangles[mine[self.triangles].all(1)]


def depth(points, tree):
    """How far inside a surface each point is: 0 outside. By what it meets on its way out in several directions."""
    out = np.zeros(len(points))
    for i, p in enumerate(points):
        p = Vector(p)
        near, normal, _, distance = tree.find_nearest(p, 0.20)
        if near is None or (p - near).dot(normal) > 0: continue
        votes = 0
        for way in ((1, 0.13, 0.21), (-1, 0.11, 0.17), (0.12, 1, 0.19), (0.15, -1, 0.23), (0.17, 0.14, 1)):
            hit = tree.ray_cast(p, Vector(way))
            votes += hit[0] is not None and hit[1].dot(Vector(way)) > 0
        if votes >= 4: out[i] = distance
    return out


def hull(places, ids):
    """Heads are open below and under their hair, so they count as the closed shape around their skin. Triangles of it, by the numbers of the vertices."""
    import bmesh
    b = bmesh.new()
    verts = [b.verts.new(places[i]) for i in ids]
    b.verts.index_update()
    bmesh.ops.convex_hull(b, input=verts)
    bmesh.ops.triangulate(b, faces=b.faces)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    out = np.array([[ids[v.index] for v in f.verts] for f in b.faces])
    b.free()
    return out


def check(name, k, clips=None, step=4):
    posed = Posed(name, k, draft=True)
    actions = posed.unit.actions(posed.rig)
    worst = {}
    solid = {n: posed.part(b) for n, b in SOLID.items()}
    skin = np.unique(posed.triangles[np.array([x == 'skin' for x in posed.d['near_kinds']])[posed.d['near_faces']]])
    face = skin[posed.main[skin] == posed.names.index('head')]
    low = posed.places[face, 2].min()
    solid['head'] = hull(posed.places, face[posed.places[face, 2] > low + 0.02])
    moving = {n: np.unique(posed.part(b)) for n, b in MOVES.items()}
    # What is carried: surfaces that cross others, as a shaft has corners at its ends only
    faces = np.array([x for x in posed.d['near_kinds']])[posed.d['near_faces']]
    main = posed.main[posed.triangles]
    def of(bones, skin): return posed.triangles[np.isin(main, [posed.names.index(b) for b in bones if b in posed.names]).all(1) & ((faces == 'skin') if skin else (faces != 'skin'))]
    carried = {'what the right hand holds': of(('handR',), False), 'what the left hand holds': of(('handL',), False), 'arrow': of(('arrow',), False)}
    met = {'head': solid['head'], 'trunk': of(('torso', 'hips'), False), 'legs': of(('legR', 'legL', 'shinR', 'shinL', 'footR', 'footL'), True), 'skirt': of(('skirtF', 'skirtB', 'skirtR', 'skirtL'), False)}
    crossed = {}
    for clip, act in actions.items():
        if clip not in clips if clips else not plays(clip, k, actions): continue
        for second, places in posed.moments(act, step):
            spots = [Vector(p) for p in places]
            trees = {s: BVHTree.FromPolygons(spots, x.tolist()) for s, x in {**carried, **met}.items() if len(x)}
            for a, b in [(c, s) for c in carried for s in met] + [('what the right hand holds', 'what the left hand holds')]:
                if a not in trees or b not in trees or b == 'skirt' and 'left' in a: continue
                if len(trees[a].overlap(trees[b])) > 3:
                    first, moments = crossed.get((clip, a, b), (second, 0))
                    crossed[clip, a, b] = (first, moments + 1)
            for s, triangles in solid.items():
                if not len(triangles): continue
                tree = BVHTree.FromPolygons([Vector(p) for p in places], triangles.tolist())
                for m, ids in moving.items():
                    if s == 'trunk' and 'forearm' in m or not len(ids): continue
                    some = ids[::max(1, len(ids) // 150)]
                    deep = depth(places[some], tree)
                    if deep.max() > worst.get((clip, m, s), (ALLOWED, 0))[0]: worst[clip, m, s] = (deep.max(), second, int((deep > ALLOWED).sum()), len(some))
    for (clip, what, s), (second, moments) in crossed.items(): print(f'{name}{k} {clip}: {what} crosses the {s}, first at {second:.2f} s, in {moments} moments')
    for (clip, m, s), (deep, second, count, of) in sorted(worst.items(), key=lambda e: -e[1][0]): print(f'{name}{k} {clip}: {m} {deep * 100:.1f} cm inside the {s} at {second:.2f} s ({count} of {of} points)')
    if not worst and not crossed: print(f'{name}{k}: nothing goes through anything')
    return worst


if __name__ == '__main__': check(sys.argv[1], int(sys.argv[2]), sys.argv[3].split(',') if len(sys.argv) > 3 else None)
