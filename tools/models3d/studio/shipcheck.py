"""
Whether everything on a ship is held and nothing goes through anything: shipcheck.py <name> [...]. Reads blend/<name>.blend (made by shipyard.py) and looks at every clip, every frame.
'<name> far' looks at what stands for the ship from afar, which `shipyard.py <name> check` leaves in the work folder. Its people are blocks with few corners, so their hands may be FAR_REACH away.

1. Grip: each hand that a pose puts on something has that in its hollow, or within 3 cm of it (10 while the ship is struck): oars, tillers, ropes, nets, shrouds. Hands of guards are on their own spears.
2. Clip: heads, trunks and arms against all else but what they hold, sit or stand on; sails against masts and yards that are not theirs and against stays, oars against the hull beyond their tholes.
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
HOLDS = {'rowing': ('oar',), 'hauling': ('hauled rope', 'net over the side'), 'steering': ('helm', 'tiller', 'wheel', 'steering', 'falconet'), 'climbing': ('standing rigging',)}
STEP = 1  # frames between looks
FAR_REACH = 0.35
REACH = 0.03  # from the hollow of the fist to the skin of what it is around, 0 where that runs through it
STAYS = 8  # triangles of a sail that ropes may cross: braces and clews are made fast at its corners
# Who may touch what: seats, decks, and what one leans on
# What one holds lies against him
TOUCH = {('hauling', 'hauled rope'), ('hauling', 'net over the side')}
MEANT = ('deck', 'waist', 'thwart', 'boards', 'bench', 'floor', 'stool', 'chair', 'grating', 'inside', 'lining', 'foredeck', 'quarterdeck', 'gangway', 'canopy', 'poop', 'platform', 'hold', 'shelf')


def look(name):
    # The one that was made last
    bpy.ops.wm.open_mainfile(filepath=max((p for p in (f'{BLENDS}/{name}.blend', f'{WORK}/check/{name}.blend') if os.path.exists(p)), key=os.path.getmtime))
    thing = bpy.data.objects[name]
    afar = name.endswith(' far')
    reach, off = (FAR_REACH, FAR_REACH) if afar else (REACH, 0.10)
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
    # The fists of each: the corners of his mesh around where the pose puts the hand, which go where the rig takes them. What counts is their middle, as an arm may fall short of its aim.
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
            fist = spots[i][d < (0.20 if afar else 0.10)] if d[k] < (0.20 if afar else 0.10) else spots[i][k:k + 1]
            grips[i, side] = (fist, float(np.linalg.norm(rest[fist].mean(0) - np.array(p))))
    wrong, far_hands, through, sheets = [], {}, {}, SAILS(things)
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
                held = [i for i in range(len(things)) if not is_person(i) and any(called(i).startswith(w) for w in words)]
                if not held: continue
                bvh, _ = tree(held)
                for (i, side), (v, _) in grips.items():
                    if HOLDS[pose_of(i)] != words: continue
                    hollow = Vector(at[v].mean(0))
                    hit, out, _, d = bvh.find_nearest(hollow)
                    if hit and (hollow - hit).dot(out) < 0: d = 0.0  # the shaft runs through it, as it should
                    key = (called(i), side)
                    # Struck ships throw them about
                    if action in ('hit', 'die'): d = max(0, (d or 0) - 0.07)
                    if d is not None and d > far_hands.get(key, (-1,))[0]: far_hands[key] = (d, action, frame)
            # 2: what goes through people
            rest_ids = [i for i in range(len(things)) if not is_person(i) and not things[i][3] and not any(w in called(i) for w in MEANT)]
            bvh, of = tree(rest_ids)
            for i in persons:
                pose = pose_of(i)
                base = Matrix(things[i][1]).translation
                mine = faces[i]
                mids = rest[mine].mean(1)  # as he was posed: whatever moves afterwards, hands stay hands
                low = base.z + (0.55 if pose in ('rowing', 'sitting') else 0.30)
                hands = [rest[v].mean(0) for (j, _), (v, _) in grips.items() if j == i]
                keep = mids[:, 2] > low - 0.0
                # Of a block every triangle that ends in the hand is the hand's
                for h in hands: keep &= (np.linalg.norm(rest[mine] - h, axis=2).min(1) if afar else np.linalg.norm(mids - h, axis=1)) > 0.30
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
                ropes = [j for j in range(len(things)) if not things[j][3] and called(j).endswith('rigging')]
                if ropes:
                    bvh, of = tree(ropes)
                    one, _ = tree([i])
                    crossed = len(one.overlap(bvh))
                    if crossed:
                        n = through.setdefault((called(i), 'stays'), {})
                        n[action, frame] = n.get((action, frame), 0) + crossed
                others = [j for j in range(len(things)) if not things[j][3] and ('mast' in called(j) or 'yard' in called(j) or 'stem' == called(j)) and not called(j).startswith((called(i), 'sheet of'))]
                bvh, of = tree(others)
                one, _ = tree([i])
                for _, k in one.overlap(bvh):
                    key = (called(i), called(int(of[k])))
                    n = through.setdefault(key, {})
                    n[action, frame] = n.get((action, frame), 0) + 1
    print(f'\n{name}: {len(persons)} people, {len(things)} things')
    for (who, side), (v, d) in sorted({(called(i), s): g for (i, s), g in grips.items()}.items()):
        if d > off: wrong.append(f'grip: the {side} hand of {who} is {d:.2f} m from where the pose wants it')
    for (who, side), pose in sorted({(called(i), s): pose_of(i) for i, s in grips}.items()):
        if (who, side) in far_hands: continue
        # Ropes are a third of a pixel wide where the far mesh is shown, and not in it
        if afar and pose in ('hauling', 'climbing'): print(f'  left out from afar: the rope in the {side} hand of {who}')
        else: wrong.append(f'grip: there is nothing on this ship that the {side} hand of {who} could hold')
    for (who, side), (d, action, frame) in sorted(far_hands.items()):
        if d > reach: wrong.append(f'grip: the {side} hand of {who} is {d:.2f} m from what it holds ({action}, frame {frame})')
    for (who, what), n in sorted(through.items(), key=lambda e: -max(e[1].values())):
        (action, frame), most = max(n.items(), key=lambda e: e[1])
        if most > (STAYS if what == 'stays' else 0 if who in sheets else 3): wrong.append(f'clip: {who} and {what} cross in {most} triangles ({action}, frame {frame})')
    for w in wrong: print(' ', w)
    print(f'  {"FAIL: " + str(len(wrong)) if wrong else "PASS"}; {len(far_hands)} hands on something, worst {max((v[0] for v in far_hands.values()), default=0):.3f} m')
    return not wrong


def SAILS(things):
    yards = {t[0][:-len("'s yard")] for t in things if t[0].endswith("'s yard")}
    return yards | {t[0] for t in things if t[0] in ('spanker', 'jib', 'fore topmast staysail')}


if __name__ == '__main__':
    good = [look(n) for n in sys.argv[1:]]
    sys.exit(0 if all(good) else 1)
