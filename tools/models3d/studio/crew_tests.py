"""
The checks of a unit that carries several people (war elephants, chariots) on its finished low mesh, in every action and every second frame: does what somebody holds go through the animal, through another of the crew or
through themselves, do hands go through anything, do the feet stand on the ground.
    blender/bin/python studio/crew_tests.py war_elephant:India [attack,die]     prints a table, and writes it as Markdown to <work>/tests-<unit>.md
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
import rig as R
import unit
from clash import depth
from mounted_tests import GROUND, Ride

HELD = ('goad', 'glaive', 'javelin', 'stave', 'shaft', 'fan', 'spear', 'quill')   # low meshes are named after the first thing baked onto them
FEET = [b + s for b in ('foreHoof', 'hindHoof') for s in 'LR']


class Crew(Ride):
    def __init__(self, name):
        super().__init__(name, 0)
        d = self.d
        pieces, alone = [str(n).split('.')[0][4:] for n in d['names']], d['alone']
        owner, self.parts, self.pairs = d['near_owner'][d['near_faces']], {}, []
        bones = self.main[self.triangles]
        beast = [i for i, n in enumerate(pieces) if n == 'horse']
        starts = [i for i, n in enumerate(pieces) if n == 'body']
        self.parts['animal'] = self.triangles[np.isin(owner, beast)]
        self.parts['feet'] = self.triangles[np.isin(owner, beast) & np.isin(bones, FEET).all(1)]
        people = []
        for k, (a, b) in enumerate(zip(starts, starts[1:] + [len(pieces)])):
            who = self.who(k)
            mine = range(a, b)
            held = [i for i in mine if alone[i] and pieces[i].startswith(HELD)]
            worn = [i for i in mine if not alone[i]]
            hand = np.char.find(bones.astype(str), 'fore') >= 0
            self.parts[who] = self.triangles[np.isin(owner, worn) & ~hand.any(1)]
            elbow = np.array([self.common[self.names.index(b)] if 'fore' in b and b.endswith(('R', 'L')) else np.zeros(3) for b in self.main])
            beyond = np.linalg.norm(self.places - elbow, axis=1) > 0.21   # the forearm itself may press on the upper arm, as flesh does
            self.parts['hands of the ' + who] = self.triangles[np.isin(owner, [a]) & hand.all(1) & beyond[self.triangles].all(1)]
            if held: self.parts['weapon of the ' + who] = self.triangles[np.isin(owner, held)]
            people.append(who)
        for who in people:
            weapon, hands = 'weapon of the ' + who, 'hands of the ' + who
            if weapon in self.parts:
                self.pairs += [(weapon, 'animal', 0.015), (weapon, who, 0.015)] + [(weapon, other, 0.010) for other in people if other != who]
            self.pairs += [(hands, 'animal', 0.015), (hands, who, 0.020)] + [(hands, other, 0.010) for other in people if other != who]
        self.parts = {n: t for n, t in self.parts.items() if len(t)}

    def who(self, k):
        crew = self.unit.CREW[self.unit.PEOPLE] if self.unit.PEOPLE in self.unit.CREW else self.unit.CREW
        return [c[0] for c in crew.values()][k]


def check(name, clips=None):
    u, ride = unit.load(name), Crew(name)
    bpy.ops.wm.open_mainfile(filepath=f'{unit.WORK}/{ride.file}0.blend')
    people_ = [o for o in bpy.data.objects if o.type == 'ARMATURE']
    armature = u.armature(next((o for o in people_ if o.name.startswith('man')), people_[0]))
    R.action.poser = u.Poser(armature, None)
    lines = [f'# Checks of {name}', '', '| Action | What | Deepest | At | Allowed |', '|---|---|---|---|---|']
    bad = count = 0
    for clip, act in u.actions(armature).items():
        if clips and clip not in clips: continue
        worst = {}
        for second, row in u.sampled(armature, act, step=2):
            places, trees = ride.pose(row), {}
            count += 1
            for a, b, may in ride.pairs:
                if a not in ride.parts or b not in ride.parts: continue
                if b not in trees: trees[b] = BVHTree.FromPolygons(places.tolist(), ride.parts[b].tolist())
                ids = np.unique(ride.parts[a])
                some = ids[::max(1, len(ids) // 120)]
                sunk = depth(places[some], trees[b])
                deep = sunk.max()
                if deep > worst.get((a, b), (may, 0))[0]: worst[a, b] = (deep, second, may, ride.main[some[int(sunk.argmax())]][-5:])
            low = -places[np.unique(ride.parts['feet']), 2].min()
            if low > worst.get(('feet', 'ground'), (GROUND, 0))[0] and clip != 'die': worst['feet', 'ground'] = (low, second, GROUND, '')
        for (a, b), (deep, second, may, bone) in sorted(worst.items(), key=lambda e: -e[1][0]):
            bad += 1
            lines.append(f'| {clip} | {a}{' (' + bone + ')' if bone else ''} into {b} | {deep * 100:.1f} cm | {second:.2f} s | {may * 100:.1f} cm |')
    lines += ['', f'{count} poses looked at, {bad} faults.']
    with open(f'{unit.WORK}/tests-{ride.file}.md', 'w') as out: out.write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__': check(sys.argv[1], sys.argv[2].split(',') if len(sys.argv) > 2 else None)
