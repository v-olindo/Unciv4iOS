"""
Looks through every moment of every clip of a finished machine for things that go through each other: blender/bin/python studio/mtest.py cannon [clip ...] [every n-th moment]
Parts of the machine and what its crew carries against heads, trunks, arms and legs, and the men against each other. It counts the triangles of the near mesh that cut through the other thing and says when it is worst.
Hands and forearms may touch what they hold, and who falls or sits lies on the ground: both are left out. The grip test is in stage.py, at the end of each clip.
"""
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from film import posed
from works import WORK

PREFIX = ('', 'b_', 'c_', 'd_')
BODY = {'head': 'head', 'torso': 'trunk', 'hips': 'trunk', 'armR': 'arms', 'armL': 'arms', 'legR': 'legs', 'legL': 'legs', 'shinR': 'legs', 'shinL': 'legs', 'footR': 'legs', 'footL': 'legs'}


def main(name, wanted, step):
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    d = np.load(f'{WORK}/{name}-film.npz')
    import importlib
    module = importlib.import_module(name)
    unit, ahead = module.SCALE, getattr(module, 'AHEAD', 0)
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
    bad, fine = 0, {}
    corners, share = d['near_bones'][triangles], d['near_weight'][triangles]
    for who in men:
        def on(*bones): return np.isin(corners, [names.index(PREFIX[who] + b) for b in bones if PREFIX[who] + b in names]) & (np.stack((share, 1 - share), -1) > 0.3)
        torn = (on('foreR', 'foreL', 'handR', 'handL').any((1, 2)) & on('hips', 'legR', 'legL', 'skirtF', 'skirtL', 'skirtB', 'skirtR').any((1, 2))).sum()
        if torn: print(f'RAG: {torn} triangles of {who} hang between an arm and the legs')
        for hand in ('handR', 'handL'):
            i = names.index(PREFIX[who] + hand)
            if (first == i).sum() < 100: print(f'HANDLESS: {hand} of {who} has {(first == i).sum()} triangles')
    allowed = getattr(module, 'TOUCH', {})  # {(part, 'trunk'): why}: contacts that are meant
    def meant(a, b): return allowed.get((a[1] if a[0] == 'm' else 'man', b[1]))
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
                through = {i for i, _ in trees[a].overlap(trees[b])}
                if len(through) > worst.get((a, b), (3,))[0]:
                    x, y, z = places[triangles[groups[a]][sorted(through)]].reshape(-1, 3).mean(0) / unit
                    worst[a, b] = (len(through), round(float(t), 2), f'({x:.2f}, {-z + ahead:.2f}, {y:.2f})')
        for (a, b), (cut, t, at) in sorted(worst.items(), key=lambda x: -x[1][0]):
            if meant(a, b):
                fine[a[1], b[1]] = max(fine.get((a[1], b[1]), 0), cut)
                continue
            bad += 1
            what = a[1] if a[0] == 'm' else f'the {a[1]} of {a[0]}'
            print(f'{clip}: {what} cuts the {b[1]} of {b[0]}: {cut} triangles at {t}, around {at}')
        if not worst: print(clip, 'clear')
    for (a, b), cut in fine.items(): print(f'meant: {a} and {b} touch, {allowed[a, b]} ({cut} triangles)')
    print(name, 'pairs that touch:', bad)
    if not wanted:
        grips(name, clips)
        release(d, name, module, names, first)
        carried(d, names, first, unit)


def grips(name, clips):
    """What stage.py noted when it worked the clips out: how far each hand was from what it held"""
    for clip in clips + ['die', 'rest']:
        file = f'{WORK}/{name}-grips-{clip}.json'
        if not os.path.exists(file): continue
        for hand, (moments, far, t, what, *_) in sorted(json.load(open(file)).items()): print(f'grip {clip}: hand {hand} holds at {moments} moments, at worst {far * 100:.0f} cm off{f" (the {what}, at {t})" if far > 0.005 else ""}')


def release(d, name, module, names, first):
    """Does the shot leave where and when the game lets it go? Fight3D.LOOSED_SHARE: five ninths of the clip, tanks fire sooner"""
    unit, long_ = module.SCALE, float(d['times_attack'][-1])
    places, triangles = d['near_places'], d['near_triangles']
    if 'shot' in names:
        t, i = long_ * 5 / 9 - 0.004, names.index('shot')
        stone = np.unique(triangles[first == i])
        at, before, after = (posed(d, 'attack', x)[stone].mean(0) / unit for x in (t, t - 0.033, t + 0.045))
        v = (at - before) / 0.033
        print(f'release: at {t:.2f} s the stone is {at[1]:.2f} m up and {at[2]:.2f} m ahead and flies with {v[2]:.1f} m/s ahead, {v[1]:.1f} m/s up; the game takes it over there (UnitModel.loosed); a moment later the one of the model is {"gone" if after[1] < -1 else "STILL THERE"}')
        return
    bone = next(names.index(b) for b in ('recoil', 'tube') if b in names)
    t = getattr(module, 'FIRES', None) or (0.13 if 'runL0' in names else long_ * 5 / 9)
    barrel = np.unique(triangles[first == bone])
    ahead = places[barrel][:, 2].max()
    rim = barrel[places[barrel][:, 2] > ahead - 0.03]
    rest, now, later = places[rim].mean(0) / unit, posed(d, 'attack', t)[rim].mean(0) / unit, posed(d, 'attack', t + 0.067)[rim].mean(0) / unit
    print(f'release: at {t:.2f} s the mouth is {np.linalg.norm(now - rest) * 100:.1f} cm from where the game lets the shell go (UnitModel.muzzle); 0.07 s later it has run back {(now - later)[2]:.2f} m')


def carried(d, names, first, unit):
    """Nothing that is carried or drives dips into the ground, standing or on the road"""
    triangles = d['near_triangles']
    for clip in ('idle', 'walk'):
        low = {}
        for t in d['times_' + clip][::3]:
            up = posed(d, clip, float(t))[:, 1] / unit
            for i, bone in enumerate(names):
                mine = up[np.unique(triangles[first == i])]
                if len(mine) and mine.max() > 0.02: low[bone] = min(low.get(bone, 9), float(mine.min()))
        deep = {b: round(-v, 2) for b, v in low.items() if v < -0.03}
        print(f'carry {clip}:', 'nothing below the ground' if not deep else 'below the ground, metres: ' + ', '.join(f'{b} {v}' for b, v in deep.items()))


if __name__ == '__main__':
    given = [a for a in sys.argv[2:] if not a.isdigit()]
    main(sys.argv[1], given, next((int(a) for a in sys.argv[2:] if a.isdigit()), 3))
