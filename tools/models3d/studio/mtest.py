"""
Looks through every moment of every clip of a finished machine for things that go through each other: blender/bin/python studio/mtest.py cannon [clip ...] [every n-th moment]
Parts of the machine and what its crew carries against heads, trunks, arms and legs, and the men against each other. It counts the triangles of the near mesh that cut through the other thing and says when it is worst.
Hands and forearms may touch what they hold, and who falls or sits lies on the ground: both are left out. The grip test is in stage.py, at the end of each clip.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from film import posed
from machine import WORK

PREFIX = ('', 'b_', 'c_', 'd_')
BODY = {'head': 'head', 'torso': 'trunk', 'hips': 'trunk', 'armR': 'arms', 'armL': 'arms', 'legR': 'legs', 'legL': 'legs', 'shinR': 'legs', 'shinL': 'legs', 'footR': 'legs', 'footL': 'legs'}


def main(name, wanted, step):
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    d = np.load(f'{WORK}/{name}-film.npz')
    names = [str(n) for n in d['names']]
    triangles = d['near_triangles']
    first = d['near_bones'][triangles[:, 0], 0]
    groups = {}
    for i, bone in enumerate(names):
        who = next((k for k in (3, 2, 1) if bone.startswith(PREFIX[k])), 0)
        plain = bone[len(PREFIX[who]):]
        key = (who, BODY[plain]) if plain in BODY else None if plain in ('handR', 'handL', 'foreR', 'foreL', 'hair') else ('m', bone)
        if key: groups.setdefault(key, []).append(np.flatnonzero(first == i))
    groups = {k: np.concatenate(v) for k, v in groups.items()}
    men = sorted({k[0] for k in groups if k[0] != 'm'})
    clips = wanted or [str(k)[6:] for k in d.keys() if str(k).startswith('times_') and str(k)[6:] not in ('die', 'rest')]
    bad = 0
    for clip in clips:
        worst = {}
        times = d['times_' + clip]
        for t in times[::step]:
            places = posed(d, clip, float(t))
            trees = {}
            for key, mine in groups.items():
                used, index = np.unique(triangles[mine], return_inverse=True)
                trees[key] = BVHTree.FromPolygons([Vector(p) for p in places[used]], index.reshape(-1, 3).tolist())
            pairs = [(a, b) for a in groups for b in groups if (a[0] == 'm' and b[0] != 'm') or (a[0] != 'm' and b[0] != 'm' and a[0] < b[0])]
            for a, b in pairs:
                cut = len({i for i, _ in trees[a].overlap(trees[b])})
                if cut > worst.get((a, b), (3,))[0]: worst[a, b] = (cut, round(float(t), 2))
        for (a, b), (cut, t) in sorted(worst.items(), key=lambda x: -x[1][0]):
            bad += 1
            what = a[1] if a[0] == 'm' else f'the {a[1]} of {a[0]}'
            print(f'{clip}: {what} cuts the {b[1]} of {b[0]}: {cut} triangles at {t}')
        if not worst: print(clip, 'clear')
    print(name, 'pairs that touch:', bad)


if __name__ == '__main__':
    given = [a for a in sys.argv[2:] if not a.isdigit()]
    main(sys.argv[1], given, next((int(a) for a in sys.argv[2:] if a.isdigit()), 3))
