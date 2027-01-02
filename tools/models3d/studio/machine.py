"""
Engines and ships: bones that carry rigid things, moved by keys of Blender actions, and things that are modelled and baked once and then stand in many places: oars, shields, rowers.
Places are given as the game has them: x to the left, y up, z ahead.
"""
import math
import bpy
from mathutils import Matrix, Quaternion, Vector
import rig as R
from wardrobe import Somebody

# What reaches for a place with inverse kinematics: {lower bone: (upper bone, where the elbow points)}. Its control is called '<bone>.ik'
REACHES = {}
AXES = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))  # game = AXES @ scene
REST, ENDS = {}, {}
_known = set(R.BONES)  # of people on foot, before they are replaced


def _on_foot(name):
    for part, bone in R._MERGED:
        if name.startswith(part): return bone + name[-1] if bone + 'R' in _known else bone
    return 'head'


def at(x, y, z): return Vector((x, -z, y))


def use(bones, reaches=()):
    """[bones]: {name: (parent, place) or (parent, place, end)}"""
    REACHES.update(reaches)
    ENDS.update({b: at(*rest[0]) for b, (_, _, *rest) in bones.items() if rest})
    bones = {b: v[:2] for b, v in bones.items()}
    R.BONES.clear()
    R.BONES.update({b: (parent, None) for b, (parent, _) in bones.items()})
    R.LOOSE.update({b: (parent, None) for b, (parent, _) in bones.items() if parent})
    R.merged = _on_foot
    REST.update({b: at(*place) for b, (_, place) in bones.items()})
    R.joints, R.build, R.Poser, R.ride, R._key_ride = lambda full: dict(REST), build, Poser, lambda turns: None, lambda *a: None


class Poser:
    wrists = {}
    def __init__(self, rig, grips=None): self.rig, self.p = rig, rig.pose.bones
    def _whole(self, bone): return (self.p[bone].matrix @ self.rig.data.bones[bone].matrix_local.inverted()).to_3x3().normalized()


def build(full=None, name='rig'):
    data = bpy.data.armatures.new(name)
    rig = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    for b, (parent, _) in R.BONES.items():
        e = data.edit_bones.new(b)
        e.head, e.tail = REST[b], ENDS.get(b, REST[b] + Vector((0, 0, 0.1)))
        if parent: e.parent = data.edit_bones[parent]
    for lower, (upper, way) in REACHES.items():
        for name_, place in ((lower + '.ik', ENDS[lower]), (lower + '.pole', REST[lower] + at(*way))):
            e = data.edit_bones.new(name_)
            e.head, e.tail, e.use_deform = place, place + Vector((0, 0, 0.08)), False
    bpy.ops.object.mode_set(mode='POSE')
    for lower, (upper, _) in REACHES.items():
        c = rig.pose.bones[lower].constraints.new('IK')
        c.target, c.subtarget, c.pole_target, c.pole_subtarget, c.chain_count = rig, lower + '.ik', rig, lower + '.pole', 2
        c.pole_angle = R._pole_angle(rig, upper, lower, lower + '.pole')
    bpy.ops.object.mode_set(mode='OBJECT')
    for b in rig.pose.bones: b.rotation_mode = 'QUATERNION'
    bpy.context.view_layer.update()
    return rig


def turned(x=0, y=0, z=0):
    """Degrees around the axes of the game, x first"""
    m = Matrix.Rotation(math.radians(z), 3, 'Z') @ Matrix.Rotation(math.radians(y), 3, 'Y') @ Matrix.Rotation(math.radians(x), 3, 'X')
    return AXES.transposed() @ m @ AXES


def action(rig, name, keys, cyclic=True, fps=30, sharp=()):
    """[keys]: (second, {bone: (x, y, z, aside, up, ahead)}), turns in degrees and then shifts, both as far as they are given. What reaches: {'foreR': place of the wrist}"""
    rig.animation_data_create()
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    rig.animation_data.action = act
    for second, pose in keys:
        pose = {**{b: v for b, v in pose.items() if b not in REACHES}, **{b + '.ik': (0, 0, 0, *(AXES @ (at(*v) - ENDS[b]))) for b, v in pose.items() if b in REACHES}}
        for b in rig.pose.bones:
            turn = (tuple(pose.get(b.name, ())) + (0,) * 6)[:6]
            rest = rig.data.bones[b.name].matrix_local.to_3x3()
            b.rotation_quaternion = (rest.inverted() @ turned(*turn[:3]) @ rest).to_quaternion()
            b.location = rest.inverted() @ at(*turn[3:])
            b.keyframe_insert('location', frame=second * fps)
            b.keyframe_insert('rotation_quaternion', frame=second * fps)
    for curve in R.curves(act):
        for k in curve.keyframe_points:
            k.interpolation, k.handle_left_type, k.handle_right_type = 'BEZIER', 'AUTO_CLAMPED', 'AUTO_CLAMPED'
            if any(a * fps - 0.1 <= k.co.x < b * fps - 0.1 for a, b in sharp): k.interpolation, k.easing = 'QUAD', 'EASE_IN'
        if cyclic: curve.modifiers.new('CYCLES')
        curve.update()
    act['seconds'] = keys[-1][0]
    return act


class Thing(Somebody):
    """What unit.py takes, without somebody in it"""
    def __init__(self, seed=0):
        self.seed, self.parts, self.low, self.worn, self.hats, self.later = seed, {}, [], [], [], []

    def pieces(self): return [make() for make in self.low]


def _apart(thing, who, pieces):
    """Everybody is dressed on the same spot. Left there, one would count as what lies hidden beneath the clothes of the next, and shade them. So each gets a place of their own, off the machine."""
    thing.crew = getattr(thing, 'crew', 0) + 1
    aside = Matrix.Translation((5.0 * thing.crew, 0, 0))
    for kind, things in who.parts.items(): thing.put(f'{kind} {thing.crew}', *things)
    moved = {o.data.name: o for q in pieces for o in (q.low, q.away, *q.tall) if o}
    moved.update({o.data.name: o for things in who.parts.values() for o in things})
    for o in moved.values(): o.data.transform(aside)
    for q in pieces: q.copies = [(m @ aside.inverted(), on) for m, on in q.copies]


def aboard(thing, who, places, bone, triangles):
    """
    Somebody who is modelled and baked once at their own size, and then stands in [places], matrices from there to the ship. [triangles]: how many of theirs are kept, of all pieces together
    """
    pieces = who.pieces(1400)
    import maps
    total = sum(maps.count(q.low) for q in pieces)
    for q in pieces:
        low = maps.thin(q.low, max(12, round(maps.count(q.low) * triangles / total)))
        q.low, q.on, q.copies, q.far = low, bone, [(m, bone) for m in places], False
    _apart(thing, who, pieces)
    return pieces


def crewman(thing, who, place, names, triangles, kept=()):
    """
    Somebody who works a machine: dressed at their own size and place, and then put at [place], a matrix, on the bones [names]: {bone of a person: bone here}. Each piece takes its weights
    from their own body. [triangles]: of all their pieces together; those named [kept] stay as they are, as what is thin and bent would lose its bend.
    """
    import maps
    from mathutils.kdtree import KDTree
    back, rows = place.inverted(), who.rows
    tree = KDTree(len(rows))
    for v in who.body.data.vertices: tree.insert(v.co, v.index)
    tree.balance()
    def weights(on):
        def of(q, _):
            q = back @ q
            w = {}
            for _, i, d in tree.find_n(q, 4):
                for b, x in rows[i].items(): w[b] = w.get(b, 0) + x / (d + 0.002)
            if isinstance(on, str): w = {on: 1.0}
            elif on: w = on(q, w)
            out = {}
            for b, x in w.items(): out[names[b]] = out.get(names[b], 0) + x
            return out
        return of
    pieces = who.pieces(2600)
    still = [q for q in pieces if q.low.name.split('.')[0] in kept]
    triangles -= sum(maps.count(q.low) for q in still)
    total = sum(maps.count(q.low) for q in pieces if q not in still)
    for q in pieces:
        if total > triangles and q not in still: q.low = maps.thin(q.low, max(12, round(maps.count(q.low) * triangles / total)))
        q.on = weights(q.on)
        q.copies = [(place, q.on)]
    _apart(thing, who, pieces)
    return pieces
