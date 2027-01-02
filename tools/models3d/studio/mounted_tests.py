"""
The checks of a mounted unit on its finished low mesh, in every action and every second frame: does anything go through anything, do the hooves stand on the ground, do hands hold what they hold.
    blender/bin/python studio/mounted_tests.py horseman:Mediterranean [attack,die]     prints a table, and writes it as Markdown to <work>/tests-<unit>.md
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Quaternion, Vector
from mathutils.bvhtree import BVHTree
import human
import rig as R
import unit
from clash import depth

HORSE = ('body', 'croup', 'neck', 'neck2', 'poll', 'ears', 'foreBladeL', 'foreBladeR', 'foreLegL', 'foreLegR', 'hindLegL', 'hindLegR')
# What moves, what it must not enter, how far it may (metres: flesh, wool and a horse's coat give way)
PAIRS = (('weapon', 'horse', 0.010), ('weapon', 'rider', 0.015), ('weapon', 'shield', 0.006), ('shield', 'horse', 0.015), ('shield', 'rider', 0.020), ('left hand', 'horse', 0.010), ('right hand', 'horse', 0.010), ('right hand', 'rider', 0.015),
         ('left hand', 'rider', 0.015), ('reins', 'horse', 0.008), ('lower legs', 'horse', 0.025), ('tail', 'hind legs', 0.030))
GROUND = 0.020


class Ride:
    """One rider of a unit, posed as the game will pose him"""
    def __init__(self, name, k, first=None):
        self.unit, self.file = unit.load(name), name.replace(':', '-')
        d = self.d = dict(np.load(f'{unit.WORK}/{self.file}{k}.npz'))
        base = dict(np.load(f'{unit.WORK}/{self.file}0.npz')) if k else d
        self.common, self.names = base['joints'], list(R.BONES)
        w = d['near_bones'] / d['near_bones'].sum(1, keepdims=True)
        order = np.argsort(-w, 1)[:, :2]
        self.w = np.zeros_like(w)
        np.put_along_axis(self.w, order, np.take_along_axis(w, order, 1), 1)
        self.w /= self.w.sum(1, keepdims=True)
        self.main = np.array(self.names)[order[:, 0]]
        self.places = d['near_places'] + w @ (self.common - d['joints'])
        self.triangles, kinds = d['near_triangles'], d['near_kinds'][d['near_faces']]
        bones = self.main[self.triangles]
        on = lambda *names: np.isin(bones, names).all(1)
        pure = (self.w.max(1) > 0.99)[self.triangles].all(1)
        skin, coat = kinds == 'skin', kinds == 'coat'
        self.parts = {
            'weapon': ~skin & on('handR') & pure, 'shield': ~skin & on('handL') & pure & np.isin(kinds, ('leather', 'wood', 'bronze')), 'left hand': skin & on('handL'), 'right hand': skin & on('handR'),
            'reins': (kinds == 'leather') & np.isin(bones, ('poll', 'handL')).all(1) & ~pure, 'lower legs': on('shinL', 'shinR'), 'tail': coat & on('tail', 'tail2'),
            'horse': coat & on(*HORSE), 'hind legs': coat & np.isin(bones, [b + s for b in ('hindGaskin', 'hindShin', 'hindFoot') for s in 'LR']).all(1),
            'rider': ~coat & np.isin(bones, ('torso', 'hips', 'head', 'legL', 'legR')).all(1) & (kinds != 'bronze'), 'hooves': coat & np.isin(bones, [b + s for b in ('foreHoof', 'hindHoof') for s in 'LR']).all(1)}
        self.parts = {n: self.triangles[m] for n, m in self.parts.items() if m.any()}
        # The short end of the reins hangs from the fist like a shield would
        if 'shield' in self.parts and np.ptp(self.places[np.unique(self.parts['shield'])], 0).max() < 0.35: del self.parts['shield']

    def pose(self, row):
        axes = np.array(((1, 0, 0), (0, 0, 1), (0, -1, 0)), float)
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
            used = self.w[:, i] > 0
            out[used] += self.w[used, i:i + 1] * ((self.places[used] - self.common[i]) @ whole[b].T + at[b])
        return out


def grips(name, k):
    """How a hand holds its shaft, on the tall mesh: share of the shaft's surface within 6 mm of skin, where the hand is, and how deep it presses into it"""
    file = name.replace(':', '-')
    bpy.ops.wm.open_mainfile(filepath=f'{unit.WORK}/{file}{k}.blend')
    man = next(o for o in bpy.data.objects if o.type == 'ARMATURE' and o.name.startswith('man'))
    body = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('man'))
    tree = BVHTree.FromPolygons([v.co for v in body.data.vertices], [p.vertices[:] for p in body.data.polygons])
    from wardrobe import held
    out = []
    for side, shafts in (('R', ('spear shaft',)),):
        middle, way, _ = held(man, side)
        for o in bpy.data.objects:
            if o.type != 'MESH' or not o.name.startswith(shafts): continue
            points = []
            for p in o.data.polygons:
                for t in np.linspace(0, 1, 60):
                    a, b = (o.data.vertices[i].co for i in (p.vertices[0], p.vertices[len(p.vertices) // 2]))
                    q = a.lerp(b, float(t))
                    if abs((q - middle).dot(way)) < 0.035: points.append(q)
            near = [tree.find_nearest(q) for q in points]
            sunk = [(q - h[0]).dot(h[1]) for q, h in zip(points, near)]
            out.append((o.name, side, sum(abs(x) < 0.006 or x < 0 for x in sunk) / max(1, len(sunk)), max(0.0, -min(sunk)) if sunk else 0.0))
    return out


def check(name, clips=None):
    u = unit.load(name)
    rides = [Ride(name, k) for k in range(u.COUNT)]
    held = [grips(name, k) for k in range(u.COUNT)]
    file = rides[0].file
    bpy.ops.wm.open_mainfile(filepath=f'{unit.WORK}/{file}0.blend')
    full = next(o for o in bpy.data.objects if o.type == 'ARMATURE' and o.name.startswith('man'))
    armature = u.armature(full)
    R.action.poser = u.Poser(armature, {s: tuple(Vector(v) for v in rides[0].d['grips'][i]) for i, s in enumerate('RL')})
    if hasattr(u, 'rigged'): u.rigged(R.action.poser, False)
    lines = [f'# Checks of {name}', '', '| Rider | Action | What | Deepest | At | Allowed |', '|---|---|---|---|---|---|']
    for k, h in enumerate(held):
        for o, side, share, deep in h: lines.append(f'| {k} | grip | {o} in hand {side} | {share * 100:.0f} % of it touched, {deep * 1000:.0f} mm into the skin | | 9 mm, as pads of fingers give way |')
    bad = count = 0
    for clip, act in u.actions(armature).items():
        if clips and clip not in clips: continue
        samples = u.sampled(armature, act, step=2)
        for k, ride in enumerate(rides):
            worst = {}
            for second, row in samples:
                places = ride.pose(row)
                count += 1
                trees = {}
                for a, b, may in PAIRS:
                    if a not in ride.parts or b not in ride.parts: continue
                    if b not in trees: trees[b] = BVHTree.FromPolygons(places.tolist(), ride.parts[b].tolist())
                    ids = np.unique(ride.parts[a])
                    deep = depth(places[ids[::max(1, len(ids) // 120)]], trees[b]).max()
                    if deep > worst.get((a, b), (may, 0))[0]: worst[a, b] = (deep, second, may)
                low = -places[np.unique(ride.parts['hooves']), 2].min()
                if low > worst.get(('hooves', 'ground'), (GROUND, 0))[0] and clip != 'die': worst['hooves', 'ground'] = (low, second, GROUND)
            for (a, b), (deep, second, may) in sorted(worst.items(), key=lambda e: -e[1][0]):
                bad += 1
                lines.append(f'| {k} | {clip} | {a} into {b} | {deep * 100:.1f} cm | {second:.2f} s | {may * 100:.1f} cm |')
    lines += ['', f'{count} poses looked at, {bad} faults.']
    with open(f'{unit.WORK}/tests-{file}.md', 'w') as out: out.write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__': check(sys.argv[1], sys.argv[2].split(',') if len(sys.argv) > 2 else None)
