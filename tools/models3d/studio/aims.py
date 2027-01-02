"""
How each unit's people hold crossbow, musket or rifle to the eye, standing and kneeling: looks for the place of the weapon and the turn of head and trunk with which the butt touches the coat at the
shoulder, the comb the cheek, and the eye is behind the sights, for their clothes, hats and faces. Writes aims.json, which the drills read. After the people are baked, before they are joined.
  blender/bin/python studio/aims.py musketman.Europe
"""
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Vector
from scipy.optimize import minimize
import crossbow_drill
import drills
import human
import later
import longarms
import musket_drill
import rifle_drill
import rig as R
import unit

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'aims.json')


def plain(name):
    """{'aim', 'kneel'}: poses of the drill as they are without this, and the gun"""
    family, people = name.split('.')
    if family == 'crossbowman': return {'aim': crossbow_drill._aimed(), 'kneel': crossbow_drill._knelt()}, None
    if family == 'rifleman':
        import rifleman
        gun = longarms.Gun(longarms.RIFLES[rifleman.GUNS[people][0]][0] * 1.05, hand=0.32, butt=-0.350 * 1.05)
        o = rifle_drill.Rifleman(gun, rifleman.GUNS[people][1])
    else:
        import musketman
        gun = musketman.GUNS[people]
        o = musket_drill.Musketeer(gun, musketman.PEOPLES[people][3])
    return {'aim': o._aimed(), 'kneel': o.knelt()}, gun


def found(drill, pose, gun, full):
    start = {k: getattr(pose, k) for k in drills.Pose.NUMBERS}
    eye = human.at(full, 'eye.R')
    bodies, weapon = drill.solid
    short = gun is None or gun.butt > -0.30  # nothing that reaches the shoulder
    butt = gun.butt if gun else -0.50
    def cost(v, tell=False):
        d = dict(start, at=tuple(v[:3]), look=tuple(a + b for a, b in zip(start['look'], v[3:6])), trunk=(start['trunk'][0] + v[6], start['trunk'][1] + v[7], start['trunk'][2]))
        drill._body(d)
        m = drills.frame(d['at'], d['way'], d['top'])
        whole = np.array(m @ drills.resting(drill.drop).inverted())
        points = weapon @ whole[:3, :3].T + whole[:3, 3]
        turns = {}
        for b in ('torso', 'head'):
            bone = drill.rig.pose.bones[b]
            turns[b] = np.array(bone.matrix @ bone.bone.matrix_local.inverted())
        def inside(p, k, b): return np.linalg.norm(bodies[k][b].out((p - turns[b][:3, 3]) @ turns[b][:3, :3], over=False), axis=1).max()
        deep = [(b, inside(points, k, b)) for k in range(3) for b in ('torso', 'head')]
        head = drill.rig.pose.bones['head']
        at = m.inverted() @ (head.matrix @ head.bone.matrix_local.inverted() @ eye)
        touching = np.mean([inside(np.array(m @ Vector((0, 0.085, butt - 0.012)))[None], k, 'torso') for k in range(3)])
        out = sum((max(0, x - (0.012 if b == 'head' else 0.018)) * 100) ** 2 for b, x in deep) + (at.x * 100) ** 2 * 0.6 + ((-at.y - 0.045) * 100) ** 2 * 0.5 + (max(0, -at.z - 0.20) * 100) ** 2 * 0.02 + (0 if short or touching > 0.001 else 30) + sum((x / 8) ** 2 for x in v[3:]) * 0.25
        for s, hand in (('R', pose.right), ('L', pose.left)):  # both arms long enough
            out += (max(0, (m @ Vector((*hand.off, hand.along)) - drill._shoulder(s)).length - drill._reach(s) + 0.02) * 100) ** 2
        if tell: print(f'  deepest {max(x for _, x in deep) * 100:.1f} cm, eye {at.x * 100:.1f} cm beside and {-at.y * 100:.1f} cm above the barrel, {-at.z * 100:.0f} cm behind the trigger, butt {"on" if touching > 0.001 else "off"} the coat; {out:.0f}')
        return out
    first = np.array([*start['at'], 0, 0, 0, 0, 0])
    cost(first, True)
    best = None
    for more in ((0, 0, 0), (-0.08, 0.02, 0.05), (-0.14, 0.0, 0.09)):
        x = first + np.array([*more, 0, 0, 0, 0, 0])
        r = minimize(cost, x, method='Nelder-Mead', options=dict(maxfev=500, initial_simplex=np.vstack([x, *(x + np.eye(8)[i] * (0.03 if i < 3 else 6) for i in range(8))])))
        if best is None or r.fun < best.fun: best = r
    v = best.x
    cost(v, True)
    r3 = lambda t, n: [round(float(x), n) for x in t]
    return [r3(v[:3], 4), r3([a + b for a, b in zip(start['look'], v[3:6])], 2), r3([start['trunk'][0] + v[6], start['trunk'][1] + v[7], start['trunk'][2]], 2)]


def main(name):
    unit_ = later.load(name)
    R.extend(unit_.BONES)
    bpy.ops.wm.open_mainfile(filepath=f'{unit.WORK}/{name}0.blend')
    full = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    grips = np.load(f'{unit.WORK}/{name}0.npz')['grips']
    rig = R.build(full)
    poser = R.Poser(rig, {s: tuple(Vector(v) for v in grips[i]) for i, s in enumerate('RL')})
    drill = drills.Drill(poser, 0.95)
    poses, gun = plain(name)
    out = {}
    for what, pose in poses.items():
        print(name, what)
        out[what] = found(drill, pose, gun, full)
    import fcntl
    with open(PATH + '.lock', 'w') as lock:  # several may run at once
        fcntl.flock(lock, fcntl.LOCK_EX)
        all_ = json.load(open(PATH)) if os.path.exists(PATH) else {}
        all_[name] = out
        open(PATH, 'w').write('{\n' + ',\n'.join(f'  {json.dumps(k)}: {json.dumps(all_[k])}' for k in sorted(all_)) + '\n}\n')
    os.remove(PATH + '.lock')


if __name__ == '__main__': main(sys.argv[1])
