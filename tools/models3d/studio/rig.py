"""
The skeleton units have in the game, as an armature with inverse kinematics: hands and feet are controls that stay where they are put, elbows and knees follow and point
at their poles. Poses become keys of Blender actions, with Blender's own curves between them. One action for each clip of the game.
"""
import math
import bpy
import human
from mathutils import Matrix, Quaternion, Vector

# bone of the game: (parent, where it begins in the full skeleton of human.py)
BONES = {
    'hips': (None, 'spine05'), 'torso': ('hips', 'spine04'), 'head': ('torso', 'neck02'),
    **{f'{b}{s}': (p if p == 'torso' or p == 'hips' else p + s, f'{j}.{s}') for s in 'RL' for b, p, j in (
        ('arm', 'torso', 'upperarm01'), ('fore', 'arm', 'lowerarm01'), ('hand', 'fore', 'wrist'), ('leg', 'hips', 'upperleg01'), ('shin', 'leg', 'lowerleg01'), ('foot', 'shin', 'foot'))}}
# What swings: four panels of a kilt or skirt, hinged at the belt, and long hair. Where they hang is in joints().
PANELS = ('skirtF', 'skirtB', 'skirtR', 'skirtL')
SWINGING = {**{b: 'hips' for b in PANELS}, 'hair': 'head'}
BONES.update({b: (parent, None) for b, parent in SWINGING.items()})
# parts of names of the full skeleton, first match counts
_MERGED = (('upperarm', 'arm'), ('lowerarm', 'fore'), ('wrist', 'hand'), ('metacarpal', 'hand'), ('finger', 'hand'), ('upperleg', 'leg'), ('lowerleg', 'shin'), ('foot', 'foot'), ('toe', 'foot'),
           ('spine05', 'hips'), ('pelvis', 'hips'), ('root', 'hips'), ('spine', 'torso'), ('clavicle', 'torso'), ('shoulder', 'torso'), ('breast', 'torso'), ('neck01', 'torso'))


# What only some units have, such as the string of a bow: extend() adds it. {bone: (parent, function of the full skeleton → (head, tail))}. They may also move, not only turn.
LOOSE = {}


def extend(more):
    LOOSE.update(more)
    BONES.update({b: (parent, None) for b, (parent, _) in more.items()})


ALIAS = {}  # bones that a skeleton does not have: what carries them there. See mounted.py


def carried(w):
    """Weights for the skeleton that is in use"""
    if not ALIAS: return w
    out = {}
    for b, x in w.items(): out[ALIAS.get(b, b)] = out.get(ALIAS.get(b, b), 0) + x
    return out


def merged(name):
    for part, bone in _MERGED:
        if name.startswith(part): return bone + name[-1] if bone + 'R' in BONES else bone
    return 'head'


def joints(full):
    at = {b: human.at(full, j) for b, (_, j) in BONES.items() if j}
    belt = (human.at(full, 'spine05') + human.at(full, 'spine04')) / 2 - Vector((0, 0, 0.03))
    for b, (x, y) in {'skirtF': (0, -0.115), 'skirtB': (0, 0.115), 'skirtR': (-0.155, 0), 'skirtL': (0.155, 0)}.items(): at[b] = belt + Vector((x, y, 0))
    nape = human.at(full, 'neck03')
    at['hair'] = nape + Vector((0, 0.055, 0.02))
    for b, (_, ends) in LOOSE.items(): at[b] = ends(full)[0]
    return at


def build(full, name='rig'):
    """The armature with its controls, from where the joints of a frozen person are"""
    joint = joints(full)
    ends = {**{b: joint[b] + Vector((0, 0, -0.35)) for b in PANELS}, 'hair': joint['hair'] + Vector((0, 0.03, -0.2)), 'hips': joint['torso'], 'torso': joint['head'], 'head': joint['head'] + Vector((0, 0, 0.2))}
    ends.update({b: where(full)[1] for b, (_, where) in LOOSE.items()})
    for s in 'RL':
        ends.update({'arm' + s: joint['fore' + s], 'fore' + s: joint['hand' + s], 'hand' + s: human.at(full, f'finger3-1.{s}'), 'leg' + s: joint['shin' + s], 'shin' + s: joint['foot' + s],
                     'foot' + s: human.at(full, f'toe2-1.{s}')})
    data = bpy.data.armatures.new(name)
    rig = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    for b, (parent, _) in BONES.items():
        e = data.edit_bones.new(b)
        e.head, e.tail = joint[b], ends[b]
        if parent: e.parent = data.edit_bones[parent]
    for s in 'RL':
        for control, like in (('hand.ik.', 'hand'), ('foot.ik.', 'foot')):
            e, l = data.edit_bones.new(control + s), data.edit_bones[like + s]
            e.head, e.tail, e.roll, e.use_deform = l.head, l.tail, l.roll, False
        for pole, upper, far in (('elbow.', 'fore', Vector((0, 0.45, 0))), ('knee.', 'shin', Vector((0, -0.55, 0)))):
            e = data.edit_bones.new(pole + s)
            e.head = joint[upper + s] + far
            e.tail, e.use_deform = e.head + Vector((0, 0, 0.08)), False
    bpy.ops.object.mode_set(mode='POSE')
    for s in 'RL':
        for lower, control, pole in (('fore', 'hand.ik.', 'elbow.'), ('shin', 'foot.ik.', 'knee.')):
            c = rig.pose.bones[lower + s].constraints.new('IK')
            c.target, c.subtarget, c.pole_target, c.pole_subtarget, c.chain_count = rig, control + s, rig, pole + s, 2
            c.pole_angle = _pole_angle(rig, {'fore': 'arm', 'shin': 'leg'}[lower] + s, lower + s, pole + s)
        for bone, control in (('hand', 'hand.ik.'), ('foot', 'foot.ik.')):
            c = rig.pose.bones[bone + s].constraints.new('COPY_ROTATION')
            c.target, c.subtarget = rig, control + s
    for b in rig.pose.bones: b.rotation_mode = 'QUATERNION'
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()
    return rig


def _pole_angle(rig, upper, lower, pole):
    """The angle that leaves the limb as it is at rest"""
    a, b = rig.data.bones[upper], rig.data.bones[lower]
    at = rig.data.bones[pole].head_local
    along = b.tail_local - a.head_local
    normal = along.cross(at - a.head_local)
    projected = normal.cross(a.tail_local - a.head_local)
    x = a.matrix_local.to_3x3().col[0]
    angle = x.angle(projected)
    return -angle if x.cross(projected).angle(a.tail_local - a.head_local) < 1 else angle


# --- Posing

def spot(x, up, ahead): return Vector((x, -ahead, up))


# --- Wrists. How far real ones go, in degrees: bent back and towards the palm, towards thumb and little finger, and the forearm's turn from thumb up to palm down or up
BENT, ASIDE, TURNED = (-50, 50), (-16, 32), (-75, 75)
FOREARM = 0.65  # share of the turn that the forearm takes, where the two bones lie across each other; the rest is at the wrist


class Wrist:
    """Takes the turn of a hand against its forearm apart into what anatomy knows, and puts it together again"""
    def __init__(self, rig, side, grip):
        fore, hand = rig.data.bones['fore' + side], rig.data.bones['hand' + side]
        self.along = (hand.head_local - fore.head_local).normalized()
        shaft = grip[0]
        self.across = (shaft - self.along * shaft.dot(self.along)).normalized()  # towards the thumb
        back = self.along.cross(self.across)
        self.back = back if back.dot(grip[1]) > 0 else -back                     # of the hand

    def apart(self, turn):
        """(bent, aside, turned) of a rotation matrix"""
        q = turn.to_quaternion()
        v = Vector((q.x, q.y, q.z))
        twist = Quaternion((q.w, *(self.along * v.dot(self.along))))
        if twist.magnitude < 1e-6: twist = Quaternion()
        twist.normalize()
        swing = q @ twist.inverted()
        if swing.w < 0: swing.negate()
        angle = 2 * math.acos(max(-1, min(1, swing.w)))
        axis = Vector((swing.x, swing.y, swing.z))
        w = axis.normalized() * math.degrees(angle) if axis.length > 1e-6 else Vector()
        turned = math.degrees(2 * math.atan2(Vector((twist.x, twist.y, twist.z)).dot(self.along), twist.w))
        turned = (turned + 180) % 360 - 180
        s = 1 if self.across.cross(self.along).dot(-self.back) > 0 else -1
        t = 1 if self.back.cross(self.along).dot(-self.across) > 0 else -1
        return w.dot(self.across) * s, w.dot(self.back) * t, turned

    def together(self, bent, aside, turned):
        s = 1 if self.across.cross(self.along).dot(-self.back) > 0 else -1
        t = 1 if self.back.cross(self.along).dot(-self.across) > 0 else -1
        w = self.across * bent * s + self.back * aside * t
        swing = Matrix.Rotation(math.radians(w.length), 3, w.normalized()) if w.length > 1e-6 else Matrix.Identity(3)
        return swing @ Matrix.Rotation(math.radians(turned), 3, self.along)

    def possible(self, turn):
        """The nearest a wrist can do, and by how many degrees it falls short"""
        parts = self.apart(turn)
        kept = [max(low, min(high, x)) for x, (low, high) in zip(parts, (BENT, ASIDE, TURNED))]
        return self.together(*kept), max(abs(a - b) for a, b in zip(parts, kept))


class Poser:
    """Sets controls the way an animator does. Places in metres: aside (left is +), up, ahead."""
    def __init__(self, rig, grips):
        """[grips]: for each hand the way of the shaft in it and the way its knuckles look, at rest"""
        self.rig, self.grips = rig, grips
        self.wrists = {s: Wrist(rig, s, grips[s]) for s in grips}
        self.short = {}
        self.p = rig.pose.bones
        self.pulls = {}  # constraints whose influence is keyed: {name: (bone, constraint, at rest)}

    def reset(self):
        for b in self.p: b.matrix_basis = Matrix.Identity(4)
        for name, (_, _, usual) in self.pulls.items(): self.pull(name, usual)

    def pull(self, name, share):
        bone, constraint, _ = self.pulls[name]
        self.p[bone].constraints[constraint].influence = share

    def _turned(self, bone, x, y, z):
        """Turned around the axes of the scene: x bows, y turns to the left, z leans to the left. Degrees."""
        rest = self.rig.data.bones[bone].matrix_local.to_3x3()
        r = Matrix.Rotation(math.radians(y), 3, 'Z') @ Matrix.Rotation(math.radians(x), 3, 'X') @ Matrix.Rotation(math.radians(z), 3, 'Y')
        self.p[bone].rotation_quaternion = (rest.inverted() @ r @ rest).to_quaternion()

    def body(self, hips=(0, 0, 0), trunk=(0, 0, 0), look=(0, 0, 0), sink=0.0, aside=0.0, ahead=0.0):
        self._turned('hips', *hips)
        self._turned('torso', *trunk)
        self._turned('head', *look)
        rest = self.rig.data.bones['hips'].matrix_local.to_3x3()
        self.p['hips'].location = rest.inverted() @ spot(aside, -sink, ahead)
        # Hair hangs down whatever the head does, as far as the neck lets it. Keyed a little later, it swings.
        bow, lean = hips[0] + trunk[0] + look[0], hips[2] + trunk[2] + look[2]
        self._turned('hair', max(-55, min(25, -0.75 * bow)), -0.25 * look[1], -0.6 * lean)

    def hand(self, side, at, shaft=None, knuckles=None, pole=None, wrist=None):
        """
        [at]: where the wrist is, [shaft]: which way what it holds points, [knuckles]: which way the back of the fingers looks; as near to that as a wrist can.
        [wrist]: or what the wrist does, (bent, aside, turned), and the rest follows from the forearm.
        """
        control = self.p['hand.ik.' + side]
        rest = self.rig.data.bones['hand.ik.' + side].matrix_local
        turn = Matrix.Identity(3)
        if shaft is not None:
            s0, k0 = self.grips[side]
            s, k = spot(*shaft).normalized(), spot(*(knuckles or (0, 0, 1)))
            k = (k - s * k.dot(s)).normalized()
            turn = Matrix((s, k, s.cross(k))).transposed() @ Matrix((s0, k0, s0.cross(k0)))
        m = Matrix.Translation(spot(*at)) @ (turn @ rest.to_3x3()).to_4x4()
        control.matrix_basis = rest.inverted() @ m
        if pole is not None: self._pole('elbow.' + side, spot(*at) + spot(*pole))
        bpy.context.view_layer.update()
        fore = self._carried('fore' + side)
        if wrist is not None: turn = fore @ self.wrists[side].together(*wrist)
        else:
            kept, short = self.wrists[side].possible(fore.inverted() @ turn)
            self.short[side] = short
            turn = fore @ kept
        m = Matrix.Translation(spot(*at)) @ (turn @ rest.to_3x3()).to_4x4()
        control.matrix_basis = rest.inverted() @ m

    def _carried(self, bone):
        """The same as [_whole], against what carries the person: the ground, or a horse"""
        return self._whole(bone)

    def _whole(self, bone):
        """How a bone is turned against its rest, as all constraints have it"""
        return (self.p[bone].matrix @ self.rig.data.bones[bone].matrix_local.inverted()).to_3x3().normalized()

    def foot(self, side, x, ahead, out=0.0, lift=0.0, pitch=0.0, tiptoe=0.0):
        """Where the ankle stands. [out]: degrees the toes point outwards, [pitch]: toes down"""
        control = self.p['foot.ik.' + side]
        rest = self.rig.data.bones['foot.ik.' + side].matrix_local
        s = 1 if side == 'L' else -1
        turn = Matrix.Rotation(math.radians(out * s), 3, 'Z') @ Matrix.Rotation(math.radians(pitch), 3, 'X')
        up = rest.translation.z + lift
        control.matrix_basis = rest.inverted() @ Matrix.Translation(spot(x * s, up, ahead)) @ (turn @ rest.to_3x3()).to_4x4()
        a = math.radians(out * s)
        self._pole('knee.' + side, spot(x * s, 0.5, ahead) + Vector((math.sin(a) * 0.7 + 0.03 * s, -math.cos(a) * 0.7, 0)))

    def _pole(self, name, at):
        rest = self.rig.data.bones[name].matrix_local
        self.p[name].matrix_basis = rest.inverted() @ Matrix.Translation(at) @ rest.to_3x3().to_4x4()

    CONTROLS = ('hips', 'torso', 'head', 'hair', *(c + s for s in 'RL' for c in ('hand.ik.', 'foot.ik.', 'elbow.', 'knee.')))

    def key(self, frame, late={}):
        """Keys all controls. [late]: frames some come later than the rest, so that not everything moves at once"""
        for c in self.CONTROLS:
            b = self.p[c]
            at = frame + late.get(c, 0)
            b.keyframe_insert('location', frame=at)
            b.keyframe_insert('rotation_quaternion', frame=at)
        for bone, constraint, _ in self.pulls.values(): self.p[bone].constraints[constraint].keyframe_insert('influence', frame=frame)


def action(rig, name, seconds, keys, fps=30, cyclic=True, late=None, sharp=()):
    """
    One clip: [keys] are (second, function that sets the pose). A cyclic one ends as it begins. [sharp]: seconds between which things go as fast as they can, such as a blow.
    """
    late = {'hair': 3, **(late or {})}
    rig.animation_data_create()
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    rig.animation_data.action = act
    poser = action.poser
    last = None
    for second, pose in keys:
        poser.reset()
        poser.short = {}
        pose(poser)
        for side, degrees in poser.short.items():
            if degrees > 12: print(f'{name} at {second:.2f}: the {side} wrist falls {degrees:.0f} degrees short')
        for b in rig.pose.bones:  # the short way round
            q = b.rotation_quaternion
            if last and last[b.name].dot(q) < 0: b.rotation_quaternion = -q
        last = {b.name: b.rotation_quaternion.copy() for b in rig.pose.bones}
        poser.key(second * fps, late if 0 < second < seconds else {})
    for curve in curves(act):
        for k in curve.keyframe_points:
            if curve.data_path.endswith('["hidden"].influence'):  # from one frame to the next
                k.interpolation = 'CONSTANT'
                continue
            k.interpolation, k.handle_left_type, k.handle_right_type = 'BEZIER', 'AUTO_CLAMPED', 'AUTO_CLAMPED'
            if any(a * fps - 0.1 <= k.co.x < b * fps - 0.1 for a, b in sharp): k.interpolation, k.easing = 'QUAD', 'EASE_IN'
        if cyclic: curve.modifiers.new('CYCLES')
        curve.update()
    act['seconds'] = seconds
    _key_ride(rig, act, round(seconds * fps))
    return act


def _key_ride(rig, act, last):
    """So that it is seen in Blender, too. What goes into the game is worked out anew from the legs, see sampled()."""
    if act.slots: rig.animation_data.action_slot = act.slots[0]
    poser = action.poser
    for frame in range(0, last + 1, 3):
        bpy.context.scene.frame_set(frame)
        turns = {b: poser._whole(b) for b in ('hips', 'legR', 'legL')}
        ride(turns)
        for b in PANELS:
            rest = rig.data.bones[b].matrix_local.to_3x3()
            bone = rig.pose.bones[b]
            bone.rotation_quaternion = (rest.inverted() @ (turns['hips'].inverted() @ turns[b]) @ rest).to_quaternion()
            bone.keyframe_insert('rotation_quaternion', frame=frame)


def lifted(thigh):
    """
    How far a panel has to turn at the belt to lie on a thigh that is turned at the hip, both in radians: it touches the thigh a hand's breadth above the knee.
    The same is in Gaits.kt, `lifted`. Hinge and hip: 10 cm above and 12.5 cm before it; the thigh: 26 cm down, 14.5 cm thick, with air and folds, to one side.
    """
    return max(0.0, math.atan2(0.26 * math.sin(thigh) + 0.145 * math.cos(thigh) - 0.125, 0.10 + 0.26 * math.cos(thigh) - 0.145 * math.sin(thigh)))


def ride(turns):
    """The front of a kilt lies on the thigh that is foremost, its back on the hindmost, its sides go out and along with the leg beneath them"""
    ahead, out = {}, {}
    for s, k in (('R', -1), ('L', 1)):
        d = (turns['hips'].inverted() @ turns['leg' + s]) @ Vector((0, 0, -1))
        ahead[s], out[s] = math.atan2(-d.y, max(0.05, -d.z)), math.asin(max(-1.0, min(1.0, d.x * k)))
    turns['skirtF'] = turns['hips'] @ Matrix.Rotation(-lifted(max(ahead.values())), 3, 'X')
    sitting = min(1.0, max(0.0, (math.degrees(min(ahead.values())) - 55) / 25))  # on the ground its back lies behind
    turns['skirtB'] = turns['hips'] @ Matrix.Rotation(max(lifted(-min(ahead.values())), math.radians(78) * sitting), 3, 'X')
    for s, k in (('R', -1), ('L', 1)): turns['skirt' + s] = turns['hips'] @ Matrix.Rotation(-ahead[s], 3, 'X') @ Matrix.Rotation(-k * max(0.0, 1.3 * out[s]), 3, 'Y')


def unlock(rig, turns):
    """Arms and legs of the living are never quite straight, also where a hand reaches for more than it can: a little of the bend comes from above the joint, a little from below, so that the hand hardly moves"""
    rest = rig.data.bones
    for upper, lower, end, least in (('arm', 'fore', 'hand', 11.0), ('leg', 'shin', 'foot', 6.0)):
        for s in 'RL':
            if any(b + s not in rest for b in (upper, lower, end)) or upper + s not in turns: continue
            a, b = rest[lower + s].head_local - rest[upper + s].head_local, rest[end + s].head_local - rest[lower + s].head_local
            u, f = (turns[upper + s] @ a).normalized(), (turns[lower + s] @ b).normalized()
            bend = math.degrees(u.angle(f))
            if bend >= least: continue
            hinge = u.cross(f) if bend > 1.5 else turns[upper + s] @ (Vector((1, 0, 0)) if upper == 'leg' else a.cross(b))
            half = math.radians(least - bend) / 2
            turns[upper + s] = Matrix.Rotation(-half, 3, hinge.normalized()) @ turns[upper + s]
            turns[lower + s] = Matrix.Rotation(half, 3, hinge.normalized()) @ turns[lower + s]


def curves(act):
    """Actions have layers, strips and slots since Blender 4.4"""
    if hasattr(act, 'fcurves'): return list(act.fcurves)
    return [c for layer in act.layers for strip in layer.strips for bag in strip.channelbags for c in bag.fcurves]


def sampled(rig, act, fps=30, step=2):
    """[(second, {bone: (turn against the parent in axes of the game, shift of the hips)})]"""
    scene = bpy.context.scene
    poser = action.poser
    rig.animation_data.action = act
    if hasattr(rig.animation_data, 'action_slot') and act.slots: rig.animation_data.action_slot = act.slots[0]
    last = round(act['seconds'] * fps)
    out = []
    axes = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))  # of the game: x left, y up, z ahead
    for frame in [*range(0, last, step), last]:
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        whole = {}
        row = {}
        turns = {b: poser._whole(b) for b in BONES}
        loose = {b: _against(rig, b, parent) for b, (parent, _) in LOOSE.items()}
        unlock(rig, turns)
        ride(turns)
        for s, w in poser.wrists.items():
            # Between two poses a hand may take a way that no wrist can
            turns['hand' + s] = turns['fore' + s] @ w.possible(turns['fore' + s].inverted() @ turns['hand' + s])[0]
            parts = w.apart(turns['fore' + s].inverted() @ turns['hand' + s])
            for i, x in enumerate(parts): act[f'wrist {s}{i}'] = [min(x, act.get(f'wrist {s}{i}', (x, x))[0]), max(x, act.get(f'wrist {s}{i}', (x, x))[1])]
            turns['fore' + s] = turns['fore' + s] @ Matrix.Rotation(math.radians(parts[2] * FOREARM), 3, w.along)
        for b, (parent, _) in BONES.items():
            p = rig.pose.bones[b]
            turn = turns[b]
            whole[b] = turn
            local = whole[parent].inverted() @ turn if parent else turn
            q = (axes @ local @ axes.transposed()).to_quaternion()
            shift = None
            if parent is None: shift = tuple(axes @ (p.matrix.translation - rig.data.bones[b].head_local))
            if b in loose:
                local, moved = loose[b]
                whole[b], q, shift = whole[parent] @ local, (axes @ local @ axes.transposed()).to_quaternion(), tuple(axes @ moved)
            row[b] = ((q.x, q.y, q.z, q.w), shift)
        out.append((frame / fps, row))
    return out


def _against(rig, bone, parent):
    """How a bone is turned and moved against its parent, in the axes of the scene as they are at rest"""
    a, b = rig.pose.bones[parent], rig.pose.bones[bone]
    ra, rb = rig.data.bones[parent].matrix_local, rig.data.bones[bone].matrix_local
    m = (a.matrix @ ra.inverted()).inverted() @ (b.matrix @ rb.inverted())  # of the scene at rest onto itself
    return m.to_3x3().normalized(), m @ rb.translation - rb.translation


def weights(thing, full_names=True):
    """Collapses the groups of the full skeleton into the bones of the game. Each vertex: {bone: weight}"""
    names = {g.index: merged(g.name) for g in thing.vertex_groups}
    out = []
    for v in thing.data.vertices:
        w = {}
        for g in v.groups:
            if g.group in names: w[names[g.group]] = w.get(names[g.group], 0) + g.weight
        out.append(w)
    return out


def bind(thing, rig):
    """Vertex groups of the game's bones and the armature modifier, for a look in Blender"""
    found = weights(thing)
    thing.vertex_groups.clear()
    groups = {b: thing.vertex_groups.new(name=b) for b in BONES}
    for i, w in enumerate(found):
        best = sorted(w.items(), key=lambda e: -e[1])[:2]
        total = sum(x for _, x in best) or 1
        for b, x in best: groups[b].add((i,), x / total, 'REPLACE')
    thing.parent = rig
    thing.modifiers.new('rig', 'ARMATURE').object = rig
