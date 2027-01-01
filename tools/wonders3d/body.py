"""People for statues: MakeHuman's CC0 body in a pose, as a Blender mesh bent by a Blender armature. Metres, feet on z = 0, facing -y; x is their left.

Needs `MAKEHUMAN`, the folder of https://github.com/makehumancommunity/makehuman (CC0 data)."""
import json
import math
import os

import bpy
import numpy as np
from mathutils import Matrix, Vector

DATA = os.path.join(os.environ.get("MAKEHUMAN", "makehuman"), "makehuman", "data")


def _lines(path):
    with open(os.path.join(DATA, path)) as f:
        return f.read().splitlines()


def _base():
    verts, faces, group = [], [], ""
    for line in _lines("3dobjs/base.obj"):
        a = line.split()
        if not a: continue
        if a[0] == "v": verts.append([float(q) for q in a[1:4]])
        elif a[0] == "g": group = a[1]
        elif a[0] == "f" and group == "body": faces.append([int(t.split("/")[0]) - 1 for t in a[1:]])
    return np.array(verts), faces


def _target(v, name, weight):
    for line in _lines(f"targets/{name}.target"):
        a = line.split()
        if a and a[0][0] not in "#\"": v[int(a[0])] += weight * np.array([float(q) for q in a[1:4]])


def _turned(v):
    """From their axes, y up and z to the front in decimetres, to Blender's in metres"""
    return np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1) / 10


def person(name, targets, pose, height=1.0, lift=0.0):
    """`targets`: {path below data/targets: weight}. `pose`: {bone: [(axis, degrees), ...]}, in the directions of the world ("x", "y", "z"), or ("twist", degrees)
    along the bone; children follow their parents. Returns the mesh as it stands, and the places of its joints: {bone: (head, tail)}."""
    v, faces = _base()
    for path, weight in targets.items(): _target(v, path, weight)
    rig = json.load(open(os.path.join(DATA, "rigs/default.mhskel")))
    weights = json.load(open(os.path.join(DATA, "rigs/default_weights.mhw")))["weights"]
    v = _turned(v)
    stature = np.ptp(v[sorted({i for f in faces for i in f}), 2])
    joint = {k: Vector(v[i].mean(0)) for k, i in rig["joints"].items()}
    bones = rig["bones"]

    used = sorted({i for f in faces for i in f})
    number = {old: i for i, old in enumerate(used)}
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(v[used].tolist(), [], [[number[i] for i in f] for f in faces])
    body = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(body)

    armature = bpy.data.armatures.new(name + " bones")
    frame = bpy.data.objects.new(name + " bones", armature)
    bpy.context.scene.collection.objects.link(frame)
    bpy.context.view_layer.objects.active = frame
    bpy.ops.object.mode_set(mode="EDIT")
    for b, d in bones.items():
        e = armature.edit_bones.new(b)
        e.head, e.tail = joint[d["head"]], joint[d["tail"]]
        if (e.tail - e.head).length < 1e-4: e.tail = e.head + Vector((0, 0, 0.01))
    for b, d in bones.items():
        if d["parent"]: armature.edit_bones[b].parent = armature.edit_bones[d["parent"]]
    bpy.ops.object.mode_set(mode="POSE")
    order = []
    def down(b):
        order.append(b)
        for c in bones:
            if bones[c]["parent"] == b: down(c)
    down(next(b for b in bones if not bones[b]["parent"]))
    axes = {"x": Vector((1, 0, 0)), "y": Vector((0, 1, 0)), "z": Vector((0, 0, 1))}
    for b in order:
        if b not in pose: continue
        p = frame.pose.bones[b]
        for axis, degrees in pose[b]:
            bpy.context.view_layer.update()
            if axis.startswith("knuckles"):
                side = axis[-1]
                about = (frame.pose.bones[f"finger5-1.{side}"].head - frame.pose.bones[f"finger2-1.{side}"].head).normalized() * (1 if side == "L" else -1)
            else: about = axes.get(axis) or (p.tail - p.head).normalized()
            at = Matrix.Translation(p.head)
            p.matrix = at @ Matrix.Rotation(math.radians(degrees), 4, about) @ at.inverted() @ p.matrix
    bpy.context.view_layer.update()
    bpy.ops.object.mode_set(mode="OBJECT")
    for b, list_ in weights.items():
        if b not in bones: continue
        group = body.vertex_groups.new(name=b)
        for i, w in list_:
            if i in number: group.add([number[i]], w, "REPLACE")
    body.modifiers.new("bones", "ARMATURE").object = frame
    bpy.context.view_layer.update()
    joints = {b: (frame.pose.bones[b].head.copy(), frame.pose.bones[b].tail.copy()) for b in bones}
    with_pose = bpy.data.meshes.new_from_object(body.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    body.modifiers.clear()
    body.data = with_pose
    bpy.data.objects.remove(frame)
    at = np.empty(len(with_pose.vertices) * 3)
    with_pose.vertices.foreach_get("co", at)
    at = at.reshape(-1, 3)
    low = at[:, 2].min()
    grown = height / stature
    with_pose.transform(Matrix.Scale(grown, 4) @ Matrix.Translation((0, 0, -low + lift)))
    for p in with_pose.polygons: p.use_smooth = True
    joints = {b: tuple((q + Vector((0, 0, lift - low))) * grown for q in pair) for b, pair in joints.items()}
    return body, joints


def built(sex="male", age="young", muscle=0.5, weight=0.5, ancestry="caucasian"):
    """The targets for a body, as MakeHuman mixes them. `muscle` and `weight` from 0 to 1"""
    out = {f"macrodetails/{ancestry}-{sex}-{age}": 1.0}
    def parts(x, name): return [(n, w) for n, w in (("min" + name, max(0, 1 - 2 * x)), ("average" + name, 1 - abs(2 * x - 1)), ("max" + name, max(0, 2 * x - 1))) if w > 0]
    for m, a in parts(muscle, "muscle"):
        for w, b in parts(weight, "weight"): out[f"macrodetails/universal-{sex}-{age}-{m}-{w}"] = a * b
    return out


def fist(side, curl=70, thumb=30):
    """Fingers closed around something. They turn about the line of the knuckles, whichever way the arm points"""
    pose = {}
    for f in range(2, 6):
        for k in range(1, 4): pose[f"finger{f}-{k}.{side}"] = [("knuckles." + side, curl * (0.9 if k == 1 else 1.0))]
    for k in (2, 3): pose[f"finger1-{k}.{side}"] = [("knuckles." + side, thumb)]
    return pose


def without(o, joints, *parts):
    """Takes limbs away: everything beyond the start of a bone, such as "lowerarm01.L" """
    import bmesh
    b = bmesh.new()
    b.from_mesh(o.data)
    for part in parts:
        head, tail = joints[part]
        along = (tail - head).normalized()
        side = 1 if part.endswith(".L") else -1
        chest = joints["spine01"][0]
        near = [g for g in b.verts if (g.co - head).dot(along) > 0 and (g.co - chest).length > 0.11 * 1.7 * 0.5 and (g.co - head).length < 0.55 * 1.7 and g.co.x * side > head.x * side - 0.10]
        keep = {"upperarm01.L", "upperarm01.R", "lowerarm01.L", "lowerarm01.R"}
        assert part in keep
        # Only what hangs together beyond the cut
        inside = set(near)
        far = max(near, key=lambda g: (g.co - head).dot(along))
        group, rest = {far}, [far]
        while rest:
            for e in rest.pop().link_edges:
                for w in e.verts:
                    if w in inside and w not in group:
                        group.add(w)
                        rest.append(w)
        bmesh.ops.delete(b, geom=list(group), context="VERTS")
    bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0)
    b.to_mesh(o.data)
    b.free()
    return o
