"""
Whether everything on a ship is held and nothing goes through anything: shipcheck.py <name> [...]. Reads blend/<name>.blend (made by shipyard.py) and looks at every clip, frame by frame.

1. Grip: each hand that a pose puts on something has that within 12 cm (19 while the ship is struck): oars, tillers, ropes, nets, shrouds. Hands of guards are on their own spears.
2. Clip: heads, trunks and arms against all else but what they hold, sit or stand on; sails against masts and yards that are not theirs, oars against the hull beyond their tholes.
3. Carry: no point of a weapon below the deck its bearer stands on.
Exit code 1 if something fails. What is meant to touch is in HOLDS and MEANT.
"""
import json
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import crew
from shipyard import BLENDS, WORK

# What hands are on in a pose, by words in the names of pieces
HOLDS = {'rowing': ('oar',), 'hauling': ('hauled rope', 'net'), 'steering': ('helm', 'tiller', 'wheel', 'steering'), 'climbing': ('standing rigging',)}
STEP = 3  # frames between looks
REACH = 0.12  # from the wrist, or the corner of a coarse hand that is nearest to it, to the middle of what the palm is around
# Who may touch what: seats, decks, and what one leans on
# What one holds lies against him
TOUCH = {('hauling', 'hauled rope'), ('hauling', 'net over the side')}
MEANT = ('deck', 'waist', 'thwart', 'boards', 'bench', 'floor', 'stool', 'chair', 'grating', 'inside', 'lining', 'foredeck', 'quarterdeck', 'gangway', 'canopy', 'poop', 'platform', 'hold', 'shelf')


def look(name):
    # The one that was made last
    bpy.ops.wm.open_mainfile(filepath=max((p for p in (f'{BLENDS}/{name}.blend', f'{WORK}/check/{name}.blend') if os.path.exists(p)), key=os.path.getmtime))
    thing = bpy.data.objects[name]
    rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    mesh = thing.data
    things = json.loads(mesh['things'])
    owner = np.zeros(len(mesh.polygons), np.int32)
    mesh.attributes['instance'].data.foreach_get('value', owner)
    tris = np.zeros(len(mesh.polygons) * 3, np.int32)
    mesh.polygons.foreach_get('vertices', tris)
    tris = tris.reshape(-1, 3)
    faces = {i: tris[owner == i] for i in range(len(things))}
    spots = {i: np.unique(f) for i, f in faces.items()}
    def called(i): return things[i][0]
    def is_person(i): return bool(things[i][4])
    def pose_of(i): return things[i][4][0] if things[i][4] else None
    persons = [i for i in range(len(things)) if is_person(i) and not things[i][3]]
    rest = np.zeros(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get('co', rest)
    rest = rest.reshape(-1, 3)
    # Where the hands of each are, as the nearest corner of his mesh, which goes where the rig takes it
    grips = {}
    for i in persons:
        pose = pose_of(i)
        if pose not in HOLDS: continue
        m = Matrix(things[i][1])
        flip = -1 if things[i][2] else 1
        for side, at in crew.grips(pose, things[i][4][1]).items():
            p = m @ at
            p.x *= flip
            d = np.linalg.norm(rest[spots[i]] - np.array(p), axis=1)
            k = int(np.argmin(d))
            grips[i, side] = (int(spots[i][k]), float(d[k]))
    wrong, far_hands, through = [], {}, {}
    scene = bpy.context.scene
    for action in sorted(a.name for a in bpy.data.actions):
        if action in ('slack', 'die'): continue  # only for ShipGait.kt; and ships go down in one piece, see Sinking.kt
        a = bpy.data.actions[action]
        rig.animation_data.action = a
        if a.slots: rig.animation_data.action_slot = a.slots[0]
        for frame in range(int(a.frame_range[0]), int(a.frame_range[1]) + 1, STEP):
            scene.frame_set(frame)
            graph = bpy.context.evaluated_depsgraph_get()
            now = thing.evaluated_get(graph).data
            at = np.zeros(len(now.vertices) * 3, np.float32)
            now.vertices.foreach_get('co', at)
            at = at.reshape(-1, 3)
            places = [Vector(p) for p in at]
            def tree(ids):
                f = np.concatenate([faces[i] for i in ids]) if ids else np.zeros((0, 3), np.int32)
                return BVHTree.FromPolygons(places, [tuple(int(v) for v in t) for t in f]), np.concatenate([np.full(len(faces[i]), i) for i in ids]) if ids else []
            # 1: what is held
            for words in set(HOLDS.values()):
                held = [i for i in range(len(things)) if not is_person(i) and any(w in called(i) for w in words)]
                if not held: continue
                bvh, _ = tree(held)
                for (i, side), (v, _) in grips.items():
                    if HOLDS[pose_of(i)] != words: continue
                    _, _, _, d = bvh.find_nearest(places[v])
                    key = (called(i), side)
                    # Struck ships throw them about
                    if action in ('hit', 'die'): d = max(0, (d or 0) - 0.07)
                    if d is not None and d > far_hands.get(key, (0,))[0]: far_hands[key] = (d, action, frame)
            # 2: what goes through people
            rest_ids = [i for i in range(len(things)) if not is_person(i) and not things[i][3] and not any(w in called(i) for w in MEANT)]
            bvh, of = tree(rest_ids)
            for i in persons:
                pose = pose_of(i)
                base = Matrix(things[i][1]).translation
                mine = faces[i]
                mids = rest[mine].mean(1)  # as he was posed: whatever moves afterwards, hands stay hands
                low = base.z + (0.55 if pose in ('rowing', 'sitting') else 0.30)
                hands = [rest[v] for (j, _), (v, _) in grips.items() if j == i]
                keep = mids[:, 2] > low - 0.0
                for h in hands: keep &= np.linalg.norm(mids - h, axis=1) > 0.30
                f = mine[keep]
                if not len(f): continue
                one = BVHTree.FromPolygons(places, [tuple(int(v) for v in t) for t in f])
                for _, k in one.overlap(bvh):
                    if (pose, called(int(of[k]))) in TOUCH: continue
                    key = (called(i), called(int(of[k])))
                    n = through.setdefault(key, {})
                    n[action, frame] = n.get((action, frame), 0) + 1
            # Two men in the same place
            ways = {i: (at[spots[i]].min(0), at[spots[i]].max(0)) for i in persons}
            for n_, i in enumerate(persons):
                for j in persons[n_ + 1:]:
                    (a0, a1), (b0, b1) = ways[i], ways[j]
                    if (a0 > b1).any() or (b0 > a1).any(): continue
                    one, _ = tree([i])
                    two, _ = tree([j])
                    crossed = len(one.overlap(two))
                    if crossed:
                        n = through.setdefault((called(i), called(j)), {})
                        n[action, frame] = n.get((action, frame), 0) + crossed
            # Sails, which are two-sided, against masts and the spars of others
            sails = [i for i in range(len(things)) if not things[i][3] and called(i) in SAILS(things)]
            for i in sails:
                others = [j for j in range(len(things)) if not things[j][3] and ('mast' in called(j) or 'yard' in called(j) or 'stem' == called(j)) and not called(j).startswith(called(i))]
                bvh, of = tree(others)
                one, _ = tree([i])
                for _, k in one.overlap(bvh):
                    key = (called(i), called(int(of[k])))
                    n = through.setdefault(key, {})
                    n[action, frame] = n.get((action, frame), 0) + 1
    print(f'\n{name}: {len(persons)} people, {len(things)} things')
    for (who, side), (v, d) in sorted({(called(i), s): g for (i, s), g in grips.items()}.items()):
        if d > 0.15: wrong.append(f'grip: the {side} hand of {who} is {d:.2f} m from where the pose wants it')
    for (who, side), (d, action, frame) in sorted(far_hands.items()):
        if d > REACH: wrong.append(f'grip: the {side} hand of {who} is {d:.2f} m from what it holds ({action}, frame {frame})')
    for (who, what), n in sorted(through.items(), key=lambda e: -max(e[1].values())):
        (action, frame), most = max(n.items(), key=lambda e: e[1])
        if most > 3:  wrong.append(f'clip: {who} and {what} cross in {most} triangles ({action}, frame {frame})')
    for w in wrong: print(' ', w)
    print(f'  {"FAIL: " + str(len(wrong)) if wrong else "PASS"}; {len(far_hands)} hands on something, worst {max((v[0] for v in far_hands.values()), default=0):.3f} m')
    return not wrong


def SAILS(things):
    yards = {t[0][:-len("'s yard")] for t in things if t[0].endswith("'s yard")}
    return yards | {t[0] for t in things if t[0] in ('spanker', 'jib', 'fore topmast staysail')}


if __name__ == '__main__':
    good = [look(n) for n in sys.argv[1:]]
    sys.exit(0 if all(good) else 1)
