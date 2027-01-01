"""
Skeletons and animation clips. A pose maps bone names to rotations in degrees (x, y, z), optionally followed by a shift (x, y, z);
bones it leaves out stay at rest.

Two tricks keep bone counts low:
- Limbs that turn around the x axis only can be shared by everything standing side by side: both horses of a team, both men at a ram.
- People on a mount or vehicle have bones only for what moves; the rest is welded on in a fixed pose. See figure.Person.
"""
import os
from geometry import IDENTITY, add, multiply, quaternion, rotation, scale, sub, translation

MAX_BONES = 24


class Rig:
    def __init__(self, bones, clips, shape=None, hand_scale=1.0):
        self.bones = bones  # name -> (parent, position at rest)
        self.clips = clips  # name -> [(seconds, pose, height offset)]
        self.shape = shape or {}  # name -> (position in the stylised figure, scale around it)
        self.hand_scale = hand_scale  # of things held
        assert len(bones) <= MAX_BONES, len(bones)

    def stylised(self):
        """The skeleton that is exported: same bones and clips, exaggerated proportions"""
        return Rig({b: (parent, self.shape.get(b, (at,))[0]) for b, (parent, at) in self.bones.items()}, self.clips)

    def stylise(self, bone, p):
        """Moves a point of the realistic figure, which is what kit is authored for, to the stylised one"""
        at = self.bones[bone][1]
        to, k = self.shape.get(bone, (at, (1, 1, 1)))
        return tuple(to[i] + (p[i] - at[i]) * k[i] for i in range(3))

    def local(self, bone):
        parent, position = self.bones[bone]
        return sub(position, self.bones[parent][1]) if parent else position

    def posed(self, bone, pose):
        """Transform taking a point of the rest pose to the given pose"""
        matrix = IDENTITY
        chain = []
        while bone:
            chain.append(bone)
            bone = self.bones[bone][0]
        for name in reversed(chain):
            turn = pose.get(name, (0, 0, 0))
            matrix = multiply(matrix, multiply(translation(add(self.local(name), shift_of(turn))), rotation(*turn[:3])))
        return multiply(matrix, translation(tuple(-c for c in self.bones[chain[0]][1])))


def shift_of(turn): return turn[3:] or (0, 0, 0)


def _sum(a, b):
    length = max(len(a), len(b))
    a, b = (tuple(v) + (0,) * (length - len(v)) for v in (a, b))
    return tuple(x + y for x, y in zip(a, b))


def _merge(base, **changes):
    pose = dict(base)
    for bone, turn in changes.items(): pose[bone] = _sum(pose.get(bone, (0, 0, 0)), turn)
    return pose


def pose_at(keys, seconds):
    """(pose, height offset) at a moment of a clip"""
    for (t0, a, h0), (t1, b, h1) in zip(keys, keys[1:]):
        if seconds <= t1:
            k = (seconds - t0) / (t1 - t0)
            blend = {n: tuple(x + (y - x) * k for x, y in zip(_sum(a.get(n, ()), (0,) * 6), _sum(b.get(n, ()), (0,) * 6))) for n in {**a, **b}}
            return blend, h0 + (h1 - h0) * k
    return keys[-1][1], keys[-1][2]


def together(first, second):
    """One clip out of two that move different bones and last equally long"""
    assert first[-1][0] == second[-1][0]
    out = []
    for t in sorted({key[0] for key in first + second}):
        (a, height), (b, _) = pose_at(first, t), pose_at(second, t)
        out.append((t, {**a, **b}, height))
    return out


# Facing +z, so the right hand is at negative x. Negative x rotation lifts a hanging limb forward.
_HUMANOID = {
    'hips': (None, (0, 0.95, 0)),
    'torso': ('hips', (0, 1.02, 0)),
    'head': ('torso', (0, 1.50, 0)),
    'armR': ('torso', (-0.21, 1.42, 0)),
    'foreR': ('armR', (-0.24, 1.14, 0)),
    'armL': ('torso', (0.21, 1.42, 0)),
    'foreL': ('armL', (0.24, 1.14, 0)),
    'legR': ('hips', (-0.10, 0.92, 0)),
    'shinR': ('legR', (-0.11, 0.50, 0)),
    'legL': ('hips', (0.10, 0.92, 0)),
    'shinL': ('legL', (0.11, 0.50, 0)),
    'handR': ('foreR', (-0.2475, 0.912, 0.010)),
    'handL': ('foreL', (0.2475, 0.912, 0.010)),
}

# About four and a half heads tall, with big hands and thick limbs: readable at the size of a fingernail
_SHAPE = {
    'hips': ((0, 0.70, 0), (1.42, 0.80, 1.55)),
    'torso': ((0, 0.76, 0), (1.34, 1.0, 1.60)),
    'head': ((0, 1.215, 0.01), (1.72, 1.72, 1.72)),
    'armR': ((-0.285, 1.13, 0), (1.55, 0.90, 1.55)), 'foreR': ((-0.330, 0.878, 0), (1.75, 0.88, 1.75)),
    'armL': ((0.285, 1.13, 0), (1.55, 0.90, 1.55)), 'foreL': ((0.330, 0.878, 0), (1.75, 0.88, 1.75)),
    'legR': ((-0.130, 0.68, 0), (1.50, 0.72, 1.50)), 'shinR': ((-0.145, 0.378, 0), (1.55, 0.756, 1.50)),
    'legL': ((0.130, 0.68, 0), (1.50, 0.72, 1.50)), 'shinL': ((0.145, 0.378, 0), (1.55, 0.756, 1.50)),
}

# The realistic style: true proportions, but for a slightly larger head and hands. Chosen before anything is built, see build.py.
REALISTIC = os.environ.get('MODELS_STYLE') == 'realistic'
# Heads are an eighth and hands a sixth larger than life: at the closest zoom a face is some 14 pixels high.
if REALISTIC: _SHAPE = {'head': ((0, 1.50, 0), (1.14, 1.14, 1.14))}
HAND = 1.18  # see real.body
_GRIP = 1.16 if REALISTIC else 1.35

STAND = {
    'torso': (3, 8, 0), 'head': (0, -8, 0),
    'armR': (-12, 0, -14), 'foreR': (-78, 0, 0),
    'armL': (-22, 0, 14), 'foreL': (-62, 0, 0),
    'legR': (8, 0, -5), 'shinR': (4, 0, 2), 'legL': (-12, 0, 5), 'shinL': (8, 0, -2),
}


_FALLEN = {'hips': (-88, 10, 0), 'torso': (-2, 0, 0), 'head': (4, 26, 0), 'armR': (-8, 0, -62), 'foreR': (-20, 0, 0), 'armL': (-14, 0, 70), 'foreL': (-28, 0, 0),
           'legR': (-4, 0, -14), 'shinR': (10, 0, 0), 'legL': (-26, 0, 10), 'shinL': (50, 0, 0)}


def _walk():
    keys = []
    base = {k: v for k, v in STAND.items() if not k.startswith(('leg', 'shin'))}
    for i, swing in enumerate((1, 0, -1, 0, 1)):
        bend_r, bend_l = ((10, 14), (8, 55), (14, 10), (55, 8), (10, 14))[i]
        pose = _merge(base, torso=(5, -7 * swing, 0), armR=(10 * swing, 0, 0), armL=(-8 * swing, 0, 0),
                      legR=(-30 * swing - (18 if i == 3 else 0), 0, 0), shinR=(bend_r, 0, 0),
                      legL=(30 * swing - (18 if i == 1 else 0), 0, 0), shinL=(bend_l, 0, 0))
        keys.append((i * 0.18, pose, 0.0 if i % 2 == 1 else -0.035))
    return keys


WALKING = _walk()
HUMANOID = Rig(_HUMANOID, {
    'idle': [
        (0.0, STAND, 0),
        (1.2, _merge(STAND, torso=(1.5, 2, 0), head=(-2, 14, 0), armR=(-3, 0, 0), armL=(-2, 0, 0)), -0.006),
        (2.4, _merge(STAND, torso=(0, 0, 0), head=(0, -10, 0), foreR=(-4, 0, 0)), 0),
        (3.6, STAND, 0),
    ],
    'walk': _walk(),
    'attack': [
        (0.0, STAND, 0),
        (0.25, _merge(STAND, torso=(-10, -28, 0), armR=(-120, 0, -10), foreR=(20, 0, 0), legL=(-14, 0, 0)), -0.02),
        (0.42, _merge(STAND, torso=(20, 30, 0), armR=(-40, 0, 14), foreR=(48, 0, 0), legL=(-22, 0, 0), shinL=(20, 0, 0)), -0.07),
        (0.9, STAND, 0),
    ],
    'hit': [
        (0.0, STAND, 0),
        (0.12, _merge(STAND, hips=(-6, 14, 0), torso=(-20, 16, 0), head=(-14, 0, 0), armR=(-16, 0, -22), armL=(-20, 0, 20), legR=(14, 0, 0), shinR=(10, 0, 0)), -0.04),
        (0.5, STAND, 0),
    ],
    # Knees give way, then onto the back
    'die': [
        (0.0, STAND, 0),
        (0.2, _merge(STAND, torso=(-16, 12, 0), head=(-16, 0, 0), armR=(-20, 0, -30), armL=(-20, 0, 30)), -0.03),
        (0.5, _merge(STAND, hips=(-34, 8, 0), torso=(8, 6, 0), legR=(-40, 0, 0), shinR=(76, 0, 0), legL=(-30, 0, 0), shinL=(70, 0, 0), armR=(-30, 0, -36), armL=(-30, 0, 36)), -0.24),
        (0.8, dict(_FALLEN, hips=(-90, 10, 0)), -0.56),
        (0.9, dict(_FALLEN, hips=(-84, 10, 0)), -0.53),
        (1.0, _FALLEN, -0.56),
        (1.2, _FALLEN, -0.56),
    ],
}, _SHAPE, _GRIP)


DYING = HUMANOID.clips['die']


# Bow in the left hand: lift it, draw to the cheek, loose
_AIM = _merge(STAND, torso=(-3, -50, 0), head=(0, 46, 0), armL=(-62, 0, 26), foreL=(56, 0, 0), legL=(-8, 0, 0))
ARCHER = Rig(_HUMANOID, dict(HUMANOID.clips, attack=[
    (0.0, STAND, 0),
    (0.22, _merge(_AIM, armR=(-60, 0, 30), foreR=(10, 0, 0)), -0.02),
    (0.48, _merge(_AIM, armR=(-62, 0, -44), foreR=(-52, 0, 0)), -0.02),
    (0.58, _merge(_AIM, armR=(-50, 0, -58), foreR=(-40, 0, 0)), -0.02),
    (0.9, STAND, 0),
]), _SHAPE, _GRIP)


# Spear upright at rest: lower it, draw back, thrust from the hip with the weight behind it
def _reach(arm, fore, **rest): return dict(_merge(STAND, **rest), armR=(arm, 0, -10), foreR=(fore, 0, 0))


SPEARMAN = Rig(_HUMANOID, dict(HUMANOID.clips, attack=[
    (0.0, STAND, 0),
    (0.24, _reach(48, -64, torso=(4, -26, 0), head=(0, 20, 0), legL=(-6, 0, 0)), -0.03),
    (0.40, _reach(-26, -4, torso=(18, 26, 0), head=(-12, -20, 0), legL=(-26, 0, 0), shinL=(24, 0, 0), legR=(14, 0, 0)), -0.08),
    (0.52, _reach(-22, -8, torso=(16, 22, 0), head=(-12, -18, 0), legL=(-26, 0, 0), shinL=(24, 0, 0), legR=(14, 0, 0)), -0.08),
    (0.9, STAND, 0),
]), _SHAPE, _GRIP)


# Crossbow or gun: held level at the hip with both hands, raised to the shoulder to shoot. It is authored with its grip in the right hand.
READY = _merge(STAND, armL=(-26, -30, -10), foreL=(16, -14, 0))


def _from_stand(clips, base):
    """The same clips for another resting position of the arms"""
    arms = ('armR', 'foreR', 'armL', 'foreL')
    shift = {b: tuple(base[b][i] - STAND[b][i] for i in range(3)) for b in arms}
    return {clip: [(t, _merge(pose, **shift), h) for t, pose, h in keys] for clip, keys in clips.items()}


_SHOULDERED = _merge(dict(READY, armR=(-60, 0, -6), foreR=(-22, 12, 0), armL=(-80, -34, 0), foreL=(-8, -10, 0)), torso=(0, -14, 0), head=(6, 10, 0), legL=(-8, 0, 0))
SHOOTER = Rig(_HUMANOID, dict(_from_stand(HUMANOID.clips, READY), attack=[
    (0.0, READY, 0), (0.22, _SHOULDERED, -0.02), (0.44, _SHOULDERED, -0.02),
    (0.50, _merge(_SHOULDERED, torso=(-8, -4, 0), armR=(-6, 0, 0)), -0.01), (0.64, _SHOULDERED, -0.02), (0.9, READY, 0)]), _SHAPE, _GRIP)


# Fire and smoke at a muzzle has a bone of its own. It waits deep under the ground and comes up only for the moment of the shot.
BURIED = (0, 0, 0, 0, -6, 0)


def flashing(rig, parent, at, moments, bone='flash', buried=BURIED):
    """[moments]: (start, end) in the attack clip"""
    clips = {}
    for clip, keys in rig.clips.items():
        track = [(0.0, {bone: buried}, 0)]
        if clip == 'attack':
            for start, end in moments: track += [(start - 0.01, {bone: buried}, 0), (start, {bone: (0, 0, 0)}, 0), (end, {bone: (0, 0, 0)}, 0), (end + 0.01, {bone: buried}, 0)]
        clips[clip] = together(keys, track + [(keys[-1][0], {bone: buried}, 0)])
    shape = dict(rig.shape, **{bone: rig.shape[parent]}) if parent in rig.shape else rig.shape
    return Rig({**rig.bones, bone: (parent, at or rig.bones[parent][1])}, clips, shape, rig.hand_scale)


# Under the ground wherever the gun points: it would show if it were only moved along the barrel
BURIED_AHEAD = (0, 0, 0, 0, -9, -9)

# The flash is held in the right hand along with the gun, hence no turn of its own: it is buried along the forearm's axes instead
GUNNER = flashing(SHOOTER, 'foreR', _HUMANOID['foreR'][1], [(0.46, 0.60)], buried=(0, 0, 0, 0, 0, -6))
# Automatic weapons
AUTOMATIC = flashing(Rig(_HUMANOID, dict(SHOOTER.clips, attack=[(0.0, READY, 0), (0.18, _SHOULDERED, -0.02)] + [
    (round(0.24 + 0.05 * i, 2), _merge(_SHOULDERED, torso=(-3 if i % 2 else 0, 0, 0)), -0.02) for i in range(10)] + [(0.9, READY, 0)]), _SHAPE, _GRIP),
    'foreR', _HUMANOID['foreR'][1], [(0.24 + 0.1 * i, 0.29 + 0.1 * i) for i in range(5)], buried=(0, 0, 0, 0, 0, -6))
# A gun in place of the right hand. Stays like this in every style, unlike the two above, see drill.py.
ROBOT = Rig(dict(AUTOMATIC.bones), dict(AUTOMATIC.clips), dict(AUTOMATIC.shape), AUTOMATIC.hand_scale)


# --- Animals. Same names and clips for anything on four legs.

def _four_legs(parent, shoulder, hip, knee, hock, fore_x, hind_x):
    """[shoulder], [hip]: (height, z) where legs meet the body. [knee], [hock]: where they bend."""
    bones = {}
    for side, s in (('R', -1), ('L', 1)):
        bones['fore' + 'Leg' + side] = (parent, (s * fore_x, *shoulder))
        bones['foreShin' + side] = ('foreLeg' + side, (s * fore_x, *knee))
        bones['hindLeg' + side] = (parent, (s * hind_x, *hip))
        bones['hindShin' + side] = ('hindLeg' + side, (s * hind_x, *hock))
    return bones


def _trot(swing=30, bend=55, lift=0.05, seconds=0.72):
    """Diagonal legs move together, so a second animal beside the first can use the same bones with left and right swapped"""
    keys = []
    for i in range(9):
        phase = i / 8
        pose = {}
        for legs, offset in ((('foreR', 'hindL'), 0.0), (('foreL', 'hindR'), 0.5)):
            p = (phase + offset) % 1
            # First half: foot on the ground, moving back. Second half: lifted and brought forward.
            angle = -swing + 4 * swing * p if p < 0.5 else swing - 4 * swing * (p - 0.5)
            lifted = 0 if p < 0.5 else 1 - abs(p - 0.75) * 4
            for leg in legs:
                fore = leg.startswith('fore')
                side = leg[-1]
                pose[leg[:4] + 'Leg' + side] = (angle * (1.0 if fore else 0.85) - (lifted * 12 if fore else -lifted * 6), 0, 0)
                pose[leg[:4] + 'Shin' + side] = (lifted * bend * (1 if fore else 0.8), 0, 0)
        bob = (phase * 2) % 1
        pose['neck'] = (-4 + 8 * abs(bob - 0.5) * 2, 0, 0)
        pose['tail'] = (22, 0, 10 - 20 * abs(phase - 0.5) * 2)
        keys.append((round(phase * seconds, 3), pose, lift * (1 - abs(bob - 0.5) * 2)))
    return keys


GRAZE = {'neck': (0, 0, 0), 'tail': (0, 0, 0)}


def _collapse(root, sink, roll=84):
    """An animal stumbles and goes down on its side, with whoever sits on it"""
    bent = {b + s: turn for s in 'RL' for b, turn in (('foreLeg', (-46, 0, 0)), ('foreShin', (84, 0, 0)), ('hindLeg', (-30, 0, 0)), ('hindShin', (52, 0, 0)))}
    down = {**{b: tuple(a * 0.5 for a in turn) for b, turn in bent.items()}, 'neck': (16, 0, 0), 'tail': (10, 0, 0), root: (0, 0, roll)}
    return [(0.0, GRAZE, 0), (0.3, {**bent, 'neck': (-16, 0, 0), root: (10, 0, 6)}, sink * 0.45), (0.75, down, sink), (0.85, {**down, root: (0, 0, roll - 5)}, sink * 0.96), (1.2, down, sink)]


_ANIMAL = {
    'idle': [(0.0, GRAZE, 0), (0.9, {'neck': (6, 8, 0), 'tail': (4, 0, 14)}, 0), (1.5, {'neck': (3, 6, 0), 'tail': (0, 0, -14)}, 0),
             (2.3, {'neck': (-4, -8, 0), 'tail': (6, 0, 6)}, 0), (3.6, GRAZE, 0)],
    'walk': _trot(),
    'hit': [(0.0, GRAZE, 0), (0.12, {'neck': (-20, 10, 0), 'tail': (20, 0, 0), 'body': (-5, 0, 4)}, 0.02), (0.5, GRAZE, 0)],
    'die': _collapse('body', -0.62),
    'attack': [(0.0, GRAZE, 0), (0.25, {'neck': (-10, 0, 0), 'tail': (14, 0, 10)}, 0), (0.45, {'neck': (6, 0, 0), 'tail': (8, 0, -10)}, 0), (0.9, GRAZE, 0)],
}


def _crew(clips, bones, prefix='', still=()):
    """Clips of the humanoid for only some of its bones, with a prefix for their names. In the clips named by [still] they rest."""
    out = {}
    for clip, keys in clips.items():
        length = keys[-1][0]
        if clip in still: keys = [(t, STAND, 0) for t in (0.0, length)]
        out[clip] = [(t, {prefix + b: pose.get(b, (0, 0, 0)) for b in bones}, 0) for t, pose, _ in keys]
    return out


def _combine(*sets): return {clip: _reduce([s[clip] for s in sets]) for clip in sets[0]}


def _reduce(clips):
    out = clips[0]
    for clip in clips[1:]: out = together(out, clip)
    return out


UPPER = ('torso', 'head', 'armR', 'foreR', 'armL', 'foreL', 'handR', 'handL')


def person_bones(parent, at, size, live=UPPER, prefix='', on=None):
    """The moving bones of someone whose feet would stand at [at], as part of a larger skeleton. [on] is the parent of the topmost one."""
    source = HUMANOID.stylised().bones
    bones = {}
    for name in live:
        above, position = source[name]
        while above and above not in live: above = source[above][0]
        bones[prefix + name] = (prefix + above if above else on or parent, add(at, scale(position, size)))
    return bones


# Horse: stands 1.2 at the withers, about the size of a real one next to the stylised people
RIDER_AT, RIDER_SIZE = ((0, 0.485, -0.02), 0.80) if REALISTIC else ((0, 0.52, -0.04), 0.92)
_HORSE = {
    'body': (None, (0, 0.95, 0)), 'neck': ('body', (0, 1.06, 0.40)), 'tail': ('body', (0, 1.12, -0.56)),
    **_four_legs('body', (0.80, 0.38), (0.84, -0.42), (0.42, 0.40), (0.44, -0.50), 0.14, 0.15),
}


def _mounted(clips, still=()):
    return Rig({**_HORSE, **person_bones('body', RIDER_AT, RIDER_SIZE)}, _combine(_ANIMAL, _crew(clips, UPPER, still=still)))


RIDER_CLIPS = dict(HUMANOID.clips, walk=[(0.0, _merge(STAND, torso=(6, 0, 0)), 0), (0.36, _merge(STAND, torso=(1, 0, 0)), 0), (0.72, _merge(STAND, torso=(6, 0, 0)), 0)])
RIDER = _mounted(RIDER_CLIPS)
MOUNTED_CLIPS = dict(ARCHER.clips, walk=[(0.0, _merge(STAND, torso=(8, 0, 0)), 0), (0.36, _merge(STAND, torso=(3, 0, 0)), 0), (0.72, _merge(STAND, torso=(8, 0, 0)), 0)])
MOUNTED_ARCHER = _mounted(MOUNTED_CLIPS)


CARBINEER = flashing(_mounted(dict(_from_stand(RIDER_CLIPS, READY), attack=SHOOTER.clips['attack'])), 'foreR', None, [(0.46, 0.60)], buried=(0, 0, 0, 0, 0, -6))
LANCER = _mounted(dict(RIDER_CLIPS, attack=SPEARMAN.clips['attack']))


# Camel: longer legs, and the rider sits higher, on the hump
CAMEL_RIDER_AT = (0, 0.86, -0.10)
_CAMEL = {
    'body': (None, (0, 1.20, 0)), 'neck': ('body', (0, 1.22, 0.50)), 'tail': ('body', (0, 1.30, -0.62)),
    **_four_legs('body', (1.02, 0.40), (1.06, -0.44), (0.54, 0.42), (0.56, -0.52), 0.13, 0.14),
}
CAMEL_ARCHER = Rig({**_CAMEL, **person_bones('body', CAMEL_RIDER_AT, RIDER_SIZE)}, _combine(dict(_ANIMAL, die=_collapse('body', -0.86)), _crew(MOUNTED_CLIPS, UPPER)))


# Two-wheeled chariot with a pair of horses in front; the origin is between them
CHARIOT_AXLE, CHARIOT_FLOOR, TEAM_AT = (0, 0.40, -0.78), 0.50, (0, 0, 0.55)
ARCHER_AT, CREW_SIZE = (0.20, CHARIOT_FLOOR, -0.62), 0.92


def _rolling(axle='axle', seconds=0.72, turns=1):
    steps = 6 * turns
    return [(round(i * seconds / steps, 3), {axle: (360 * turns * i / steps, 0, 0)}, 0) for i in range(steps + 1)]


def _halt(bone, seconds): return [(0.0, {bone: (0, 0, 0)}, 0), (seconds, {bone: (0, 0, 0)}, 0)]


def _with_wheels(clips, *axles):
    return _combine(clips, *({clip: _rolling(axle, keys[-1][0]) if clip == 'walk' else _halt(axle, keys[-1][0]) for clip, keys in clips.items()} for axle in axles))


_TEAM = {name: ('car' if parent is None else parent, add(at, TEAM_AT)) for name, (parent, at) in _HORSE.items()}
_CAR_JOLT = {'idle': _halt('car', 3.6), 'attack': _halt('car', 0.9),
             'hit': [(0.0, {}, 0), (0.12, {'car': (-3, 0, 5)}, 0.03), (0.5, {}, 0)],
             'die': [(0.0, {}, 0), (0.3, {'car': (4, 0, 10)}, 0.06), (0.75, {'car': (0, 0, 80)}, 0.10), (0.85, {'car': (0, 0, 76)}, 0.12), (1.2, {'car': (0, 0, 80)}, 0.10)],
             'walk': [(0.0, {'car': (0, 0, 0)}, 0), (0.18, {'car': (1.2, 0, 0.8)}, 0.01), (0.36, {'car': (0, 0, 0)}, 0), (0.54, {'car': (1.2, 0, -0.8)}, 0.01), (0.72, {'car': (0, 0, 0)}, 0)]}
CHARIOT = Rig(
    {'car': (None, (0, 0.40, 0)), 'axle': ('car', CHARIOT_AXLE), **_TEAM, **person_bones('car', ARCHER_AT, CREW_SIZE)},
    _with_wheels(_combine(_CAR_JOLT, dict(_ANIMAL, die=_halt('neck', 1.2)), _crew(MOUNTED_ARCHER.clips, UPPER)), 'axle'))


# Elephant: 1.9 at the shoulder, a mahout on the neck and an archer in the howdah
HOWDAH_AT, HOWDAH_SIZE = (0, 1.62, -0.18), 0.68 if REALISTIC else 0.82
_BEAST = {
    'body': (None, (0, 1.30, 0)), 'neck': ('body', (0, 1.50, 0.62)), 'tail': ('body', (0, 1.50, -0.84)),
    **_four_legs('body', (1.05, 0.46), (1.05, -0.52), (0.52, 0.47), (0.52, -0.54), 0.27, 0.27),
    'trunk': ('neck', (0, 1.36, 1.10)), 'trunkTip': ('trunk', (0, 0.82, 1.24)),
    'earR': ('neck', (-0.27, 1.60, 0.78)), 'earL': ('neck', (0.27, 1.60, 0.78)),
}
_BEAST_CLIPS = _combine(dict(_ANIMAL, walk=_trot(17, 26, 0.03, 0.96), die=_collapse('body', -0.80)), {
    'hit': [(0.0, {}, 0), (0.12, {'trunk': (-50, 0, 0), 'trunkTip': (-40, 0, 0), 'earR': (0, 30, 0), 'earL': (0, -30, 0)}, 0), (0.5, {}, 0)],
    'die': [(0.0, {}, 0), (0.3, {'trunk': (-60, 0, 0), 'trunkTip': (-50, 0, 0)}, 0), (0.8, {'trunk': (10, 0, 0)}, 0), (1.2, {'trunk': (10, 0, 0)}, 0)],
    'idle': [(0.0, {}, 0), (0.9, {'trunk': (-8, 0, 6), 'trunkTip': (-20, 0, 0), 'earR': (0, 24, 0), 'earL': (0, -24, 0)}, 0),
             (1.8, {'trunk': (6, 0, -6), 'trunkTip': (14, 0, 0)}, 0), (2.7, {'trunkTip': (-10, 0, 0), 'earR': (0, 24, 0), 'earL': (0, -24, 0)}, 0), (3.6, {}, 0)],
    'walk': [(0.0, {}, 0), (0.24, {'trunk': (-6, 0, 7), 'trunkTip': (-12, 0, 0), 'earR': (0, 16, 0), 'earL': (0, -16, 0)}, 0), (0.48, {}, 0),
             (0.72, {'trunk': (-6, 0, -7), 'trunkTip': (-12, 0, 0), 'earR': (0, 16, 0), 'earL': (0, -16, 0)}, 0), (0.96, {}, 0)],
    'attack': [(0.0, {}, 0), (0.3, {'trunk': (-70, 0, 0), 'trunkTip': (-50, 0, 0), 'earR': (0, 34, 0), 'earL': (0, -34, 0)}, 0),
               (0.5, {'trunk': (-60, 0, 0), 'trunkTip': (-60, 0, 0), 'earR': (0, 34, 0), 'earL': (0, -34, 0)}, 0), (0.9, {}, 0)],
})
_HOWDAH_CLIPS = dict(ARCHER.clips, walk=[(0.0, STAND, 0), (0.48, _merge(STAND, torso=(3, 4, 0)), 0), (0.96, STAND, 0)])
ELEPHANT = Rig({**_BEAST, **person_bones('body', add(HOWDAH_AT, (0, 0.30, 0)), HOWDAH_SIZE)}, _combine(_BEAST_CLIPS, _crew(_HOWDAH_CLIPS, UPPER)))


# Battering ram: a shed on two axles, the log hung inside it, and a pair of men pushing from behind
RAM_AXLES, RAM_LOG, PUSHERS_AT, PUSHERS_SIZE = (0.46, -0.46), (0, 0.62, 0), (0, 0, -1.02), 0.92
_PUSH = ('hips', 'torso', 'head', 'legR', 'shinR', 'legL', 'shinL')


def _wreck(root):
    """An engine shudders, or breaks down on one side"""
    return {'hit': [(0.0, {}, 0), (0.12, {root: (-3, 0, 4)}, 0.02), (0.5, {}, 0)],
            'die': [(0.0, {}, 0), (0.25, {root: (-5, 0, -6)}, 0.05), (0.6, {root: (9, 0, 20)}, -0.12), (0.7, {root: (8, 0, 17)}, -0.10), (1.2, {root: (9, 0, 20)}, -0.12)]}


def _pushing():
    lean = {'torso': (16, 0, 0), 'head': (-10, 0, 0)}
    stance = {**lean, 'legR': (22, 0, 0), 'shinR': (6, 0, 0), 'legL': (-22, 0, 0), 'shinL': (24, 0, 0)}
    walk = [(t, {**lean, **{b: (pose[b][0], 0, 0) for b in ('legR', 'shinR', 'legL', 'shinL')}}, 0) for t, pose, _ in _walk()]
    return {'idle': [(0.0, stance, 0), (1.8, _merge(stance, torso=(-3, 0, 0)), 0), (3.6, stance, 0)], 'walk': walk, 'attack': [(0.0, stance, 0), (0.9, stance, 0)],
            'hit': [(0.0, stance, 0), (0.12, _merge(stance, torso=(-26, 0, 0)), 0), (0.5, stance, 0)],
            'die': [(0.0, stance, 0), (0.45, {**lean, 'hips': (-40, 0, 0, 0, -0.22, -0.05), 'legR': (-40, 0, 0), 'shinR': (70, 0, 0), 'legL': (-30, 0, 0), 'shinL': (70, 0, 0)}, 0),
                    (0.8, dict(_FALLEN, hips=(-88, 0, 0, 0, -0.52, -0.12)), 0), (1.2, dict(_FALLEN, hips=(-88, 0, 0, 0, -0.52, -0.12)), 0)]}


BATTERING_RAM = Rig(
    {'shed': (None, (0, 0.30, 0)), 'axleF': ('shed', (0, 0.24, RAM_AXLES[0])), 'axleB': ('shed', (0, 0.24, RAM_AXLES[1])), 'ram': ('shed', RAM_LOG),
     **person_bones('shed', PUSHERS_AT, PUSHERS_SIZE, _PUSH)},
    _with_wheels(_combine(_pushing(), {
        'idle': [(0.0, {'ram': (0, 0, 0)}, 0), (1.8, {'ram': (0, 0, 0, 0, 0, 0.03)}, 0), (3.6, {'ram': (0, 0, 0)}, 0)],
        'walk': [(0.0, {'ram': (0, 0, 0)}, 0), (0.36, {'ram': (0, 0, 0, 0, 0, 0.05)}, 0), (0.72, {'ram': (0, 0, 0)}, 0)],
        'hit': _wreck('shed')['hit'], 'die': _wreck('shed')['die'],
        'attack': [(0.0, {'ram': (0, 0, 0)}, 0), (0.3, {'ram': (0, 0, 0, 0, 0.03, -0.30)}, 0), (0.45, {'ram': (0, 0, 0, 0, 0.02, 0.45)}, 0), (0.9, {'ram': (0, 0, 0)}, 0)],
    }), 'axleF', 'axleB'))


# Stone thrower and bolt thrower: two axles, a pair of men pushing, and what flies has a bone of its own, which leaves and is back at the end
THROWER_AXLES, ARM_PIVOT = (0.44, -0.44), (0, 0.50, 0.20)
_THROWER = {'frame': (None, (0, 0.30, 0)), 'axleF': ('frame', (0, 0.22, THROWER_AXLES[0])), 'axleB': ('frame', (0, 0.22, THROWER_AXLES[1])),
            **person_bones('frame', PUSHERS_AT, PUSHERS_SIZE, _PUSH)}


def _thrower(bones, attack):
    still = {'idle': [(0.0, {}, 0), (3.6, {}, 0)], 'walk': [(0.0, {}, 0), (0.72, {}, 0)], 'attack': attack, **_wreck('frame')}
    return Rig({**_THROWER, **bones}, _with_wheels(_combine(_pushing(), still), 'axleF', 'axleB'))


CATAPULT = _thrower({'arm': ('frame', ARM_PIVOT), 'shot': ('arm', (0, 0.66, -0.74))}, [
    (0.0, {}, 0), (0.18, {'arm': (-5, 0, 0)}, 0), (0.32, {'arm': (88, 0, 0), 'frame': (0, 0, 0)}, 0.02), (0.38, {'arm': (80, 0, 0), 'shot': (0, 0, 0, 0, 0.8, -0.5)}, 0),
    (0.60, {'arm': (84, 0, 0), 'shot': (0, 0, 0, 0, 4.0, -1.0)}, 0), (0.61, {'arm': (82, 0, 0)}, 0), (0.9, {}, 0)])
BALLISTA = _thrower({'bowR': ('frame', (-0.20, 0.86, 0.42)), 'bowL': ('frame', (0.20, 0.86, 0.42)), 'shot': ('frame', (0, 0.88, 0.2))}, [
    (0.0, {}, 0), (0.2, {}, 0), (0.26, {'bowR': (0, 34, 0), 'bowL': (0, -34, 0), 'shot': (0, 0, 0, 0, 0, 0.5), 'frame': (-2, 0, 0)}, 0), (0.55, {'bowR': (0, 34, 0), 'bowL': (0, -34, 0), 'shot': (0, 0, 0, 0, 0.2, 4.0)}, 0),
    (0.56, {'bowR': (0, 34, 0), 'bowL': (0, -34, 0)}, 0), (0.9, {}, 0)])


# Field gun on two wheels: the barrel jumps back, the crew of two stand behind it
def field_gun(muzzle=(0, 0.66, 1.0), recoil=0.22, moments=((0.30, 0.50),), jump=5, hands=((-0.10, 0.70, 0.02), (0.05, 0.62, 0.06)), **crew):
    """[hands], [crew]: see drill.served, for the realistic style"""
    if REALISTIC:
        import drill
        return drill.served(muzzle, recoil, moments, jump, hands, **crew)
    return plain_field_gun(muzzle, recoil, moments, jump)


def plain_field_gun(muzzle, recoil, moments, jump):
    first = moments[0][0]
    keys = [(0.0, {}, 0), (first - 0.01, {}, 0), (first + 0.03, {'barrel': (0, 0, 0, 0, 0.0, -recoil), 'frame': (-jump, 0, 0)}, 0.01), (first + 0.18, {'barrel': (0, 0, 0, 0, 0, -recoil * 0.5)}, 0), (0.9, {}, 0)]
    return flashing(_thrower({'barrel': ('frame', (0, muzzle[1], 0.2))}, keys), 'frame', muzzle, moments)


# Counterweight engine: the arm swings over the top, its weight hangs straight down all the while
TREBUCHET_PIVOT = (0, 1.34, 0.10)
TREBUCHET = _thrower({'arm': ('frame', TREBUCHET_PIVOT), 'weight': ('arm', (0, 1.72, 0.52)), 'shot': ('arm', (0, 0.42, -0.62))}, [
    (0.0, {}, 0), (0.14, {}, 0), (0.36, {'arm': (118, 0, 0), 'weight': (-118, 0, 0), 'shot': (0, 0, 0)}, 0.02), (0.60, {'arm': (134, 0, 0), 'weight': (-140, 0, 0), 'shot': (0, 0, 0, 0, 3.6, 1.4)}, 0),
    (0.61, {'arm': (134, 0, 0), 'weight': (-134, 0, 0)}, 0), (0.9, {}, 0)])
ROCKET_CART = _thrower({'shot': ('frame', (0, 0.9, 0.2))}, [
    (0.0, {}, 0), (0.2, {}, 0), (0.30, {'shot': (0, 0, 0, 0, 0.45, 0.6), 'frame': (-3, 0, 0)}, 0), (0.65, {'shot': (0, 0, 0, 0, 2.2, 4.0)}, 0), (0.66, {}, 0), (0.9, {}, 0)])


# Ships. All oars of a side share one bone: they dip around the line of the rowlocks and slide back and forth.
# The deck crew are one person's upper body; everyone else is welded on.
def ship(rowlock=(0.30, 0.20), crew_at=(0, 0.3, 0.5), crew_size=0.42, clips=None, stroke=0.16, sail_at=(0, 0.3, 0), guns=None):
    x, y = rowlock
    bones = {'hull': (None, (0, 0, 0)), 'oarsR': ('hull', (-x, y, 0)), 'oarsL': ('hull', (x, y, 0)), 'rowers': ('hull', (0, y, 0)),
             'sail': ('hull', sail_at), 'steer': ('hull', (0, y, -1)), **person_bones('hull', crew_at, crew_size)}

    def row(seconds, reach):
        keys = []
        for i, (z, dip) in enumerate(((1, 4), (0, 9), (-1, 4), (0, -13), (1, 4))):
            keys.append((round(i * seconds / 4, 3), {
                'oarsR': (0, 0, dip, 0, 0, z * reach), 'oarsL': (0, 0, -dip, 0, 0, z * reach), 'rowers': (0, 0, 0, 0, 0, z * reach * 0.35),
                'steer': (0, 6 * z, 0), 'sail': (0, 3 * z, 0), 'hull': (1.2 * z, 0, 1.5 * (1 if i % 2 else -1) * (0 if i % 2 == 0 else 1))}, 0.012 * z))
        return keys

    rest = {'oarsR': (0, 0, -6), 'oarsL': (0, 0, 6)}
    calm = [(0.0, _merge(rest, hull=(1, 0, 2)), 0), (0.9, _merge(rest, hull=(0, 0, 0), sail=(0, 3, 0), oarsR=(0, 0, 2), oarsL=(0, 0, 2)), 0.012),
            (1.8, _merge(rest, hull=(-1, 0, -2), steer=(0, 5, 0)), 0), (2.7, _merge(rest, hull=(0, 0, 0), sail=(0, -3, 0), oarsR=(0, 0, -2), oarsL=(0, 0, -2)), -0.012), (3.6, _merge(rest, hull=(1, 0, 2)), 0)]
    attack = [(0.0, _merge(rest, hull=(1, 0, 2)), 0), (0.3, _merge(rest, hull=(-3, 0, 0), oarsR=(0, 0, 10, 0, 0, -stroke), oarsL=(0, 0, -10, 0, 0, -stroke)), 0.02),
              (0.55, _merge(rest, hull=(3, 0, 0)), -0.01), (0.9, _merge(rest, hull=(1, 0, 2)), 0)]
    clips = clips or HUMANOID.clips
    at_ease = clips['idle'][0][1]
    clips = {clip: clips[clip] for clip in ('walk', 'attack', 'hit', 'die')}
    clips['idle'] = [(0.0, at_ease, 0), (1.2, _merge(at_ease, torso=(-1.5, -6, 0), head=(-2, 22, 0)), 0), (2.4, _merge(at_ease, torso=(0, 4, 0), head=(0, -14, 0)), 0), (3.6, at_ease, 0)]
    crew = _crew(dict(clips, walk=[(0.0, STAND, 0), (0.45, _merge(STAND, torso=(3, 5, 0)), 0), (0.9, STAND, 0)]), UPPER)
    hit = [(0.0, calm[0][1], 0), (0.12, _merge(rest, hull=(-3, 0, -8)), -0.03), (0.5, calm[0][1], 0)]
    # Heels over and goes down by the stern
    die = [(0.0, calm[0][1], 0), (0.4, _merge(rest, hull=(-8, 0, 16)), -0.08), (1.2, _merge(rest, hull=(-34, 0, 30)), -1.15)]
    if guns: attack = [(0.0, calm[0][1], 0), (0.24, _merge(rest, hull=(0, 0, 1)), 0), (0.34, _merge(rest, hull=(0, 0, -5)), -0.01), (0.60, _merge(rest, hull=(0, 0, 3)), 0), (0.9, calm[0][1], 0)]
    rig = Rig(bones, _combine({'idle': calm, 'walk': row(0.9, stroke), 'attack': attack, 'hit': hit, 'die': die}, crew))
    return flashing(rig, 'hull', (0, y, 0), guns) if guns else rig


# --- Engines of the 20th century. All have "smoke" that comes up from under the ground when they are destroyed.

def _burning(rig, root, at):
    """Adds the bone of the black smoke of a wreck"""
    clips = {}
    for clip, keys in rig.clips.items():
        track = [(0.0, {'smoke': BURIED}, 0), (keys[-1][0], {'smoke': BURIED}, 0)]
        if clip == 'die': track = [(0.0, {'smoke': BURIED}, 0), (0.29, {'smoke': BURIED}, 0), (0.30, {'smoke': (0, 0, 0, 0, -0.35, 0)}, 0), (1.2, {'smoke': (0, 40, 0, 0, 0.10, -0.05)}, 0)]
        clips[clip] = together(keys, track)
    return Rig({**rig.bones, 'smoke': (root, at)}, clips, rig.shape, rig.hand_scale)


def tracked(axles, wheel_y, muzzle, turret=(0, 0.6, 0), recoil=0.14, moments=((0.30, 0.46),), pitch=0.12, top=None):
    """Tank. [axles]: z of the road wheels, [pitch]: length of a track link, [top]: height of the upper run"""
    names = [f'axle{i}' for i in range(len(axles))]
    bones = {'hull': (None, (0, 0.3, 0)), 'turret': ('hull', turret), 'barrel': ('turret', (muzzle[0], muzzle[1], turret[2])),
             'upper': ('hull', (0, top or wheel_y * 2, 0)), 'lower': ('hull', (0, 0, 0)), **{n: ('hull', (0, wheel_y, z)) for n, z in zip(names, axles)}}
    first = moments[0][0]
    clips = {
        'idle': [(0.0, {}, 0), (1.2, {'turret': (0, 7, 0)}, 0), (2.4, {'turret': (0, -5, 0)}, 0), (3.6, {}, 0)],
        'attack': [(0.0, {}, 0), (first - 0.01, {}, 0), (first + 0.04, {'barrel': (0, 0, 0, 0, 0, -recoil), 'hull': (-3.5, 0, 0)}, 0.0), (first + 0.22, {'barrel': (0, 0, 0, 0, 0, -recoil * 0.3), 'hull': (1.5, 0, 0)}, 0), (0.9, {}, 0)],
        'hit': [(0.0, {}, 0), (0.1, {'hull': (-2, 0, 4), 'turret': (0, 9, 0)}, 0.02), (0.5, {}, 0)],
        'die': [(0.0, {}, 0), (0.28, {'hull': (0, 0, 0)}, 0), (0.42, {'hull': (-4, 0, 5), 'turret': (-14, 24, 8, 0.04, 0.22, 0)}, 0.05), (0.62, {'hull': (3, 0, 9), 'turret': (-8, 34, -12, 0.10, 0.03, -0.06), 'barrel': (9, 0, 0)}, -0.05), (1.2, {'hull': (3, 0, 9), 'turret': (-8, 34, -12, 0.10, 0.02, -0.06), 'barrel': (11, 0, 0)}, -0.05)],
    }
    # Links move one place and jump back, which nobody can see
    seconds, runs = 0.72, 4
    walk = []
    for i in range(runs):
        a, b = i * seconds / runs, (i + 1) * seconds / runs
        jolt = {'hull': (0.7 if i % 2 else -0.7, 0, 0)}
        walk += [(round(a, 3), {**jolt, 'upper': (0, 0, 0, 0, 0, 0), 'lower': (0, 0, 0, 0, 0, 0)}, 0.004), (round(b - 0.005, 3), {'upper': (0, 0, 0, 0, 0, pitch), 'lower': (0, 0, 0, 0, 0, -pitch)}, 0)]
    clips['walk'] = walk + [(seconds, {'hull': (-0.7, 0, 0)}, 0.004)]
    rig = Rig(bones, _with_wheels(clips, *names))
    return _burning(flashing(rig, 'hull', muzzle, moments), 'hull', (0, 0.6, 0))


FLIGHT = 1.25  # height at which aircraft are shown


def aircraft(props=(), muzzle=(0, FLIGHT, 0.6), moments=((0.30, 0.34), (0.40, 0.44), (0.50, 0.54)), rotor=None, tail=None, dive=18, seconds=0.72):
    """[props]: hubs of the propellers. A helicopter has a main [rotor] and a [tail] rotor instead."""
    x, y = 0, FLIGHT
    bones = {'plane': (None, (0, FLIGHT, 0)), **{f'prop{i}': ('plane', at) for i, at in enumerate(props)}}
    if rotor: bones['rotor'] = ('plane', rotor)
    if tail: bones['tail'] = ('plane', tail)

    def spin(length):
        steps = max(4, round(length / 0.045))
        keys = []
        for i in range(steps + 1):
            # A whole number of quarter turns, so that the clip loops
            pose = {f'prop{k}': (0, 0, 90 * i * (1 if k % 2 == 0 else -1)) for k in range(len(props))}
            if rotor: pose['rotor'] = (0, 90 * i, 0)
            if tail: pose['tail'] = (90 * i, 0, 0)
            keys.append((round(length * i / steps, 3), pose, 0))
        return keys

    level = {'idle': [(0.0, {}, 0), (0.9, {'plane': (0, 0, 4)}, 0.03), (1.8, {'plane': (1, 0, 0)}, 0), (2.7, {'plane': (0, 0, -4)}, -0.03), (3.6, {}, 0)],
             'walk': [(0.0, {'plane': (3, 0, 0)}, 0), (seconds / 2, {'plane': (3, 0, 3)}, 0.02), (seconds, {'plane': (3, 0, 0)}, 0)],
             'attack': [(0.0, {}, 0), (0.25, {'plane': (dive, 0, 0)}, -0.05), (0.55, {'plane': (dive * 0.7, 0, 0)}, -0.22), (0.9, {}, 0)],
             'hit': [(0.0, {}, 0), (0.12, {'plane': (-4, 0, 16)}, 0.05), (0.5, {}, 0)],
             'die': [(0.0, {}, 0), (0.3, {'plane': (6, 0, 28)}, 0.02), (0.8, {'plane': (34, 0, 120)}, -0.62), (0.95, {'plane': (24, 0, 168)}, -1.12), (1.2, {'plane': (24, 0, 170)}, -1.14)]}
    rig = Rig(bones, _combine(level, {clip: spin(keys[-1][0]) for clip, keys in level.items()}) if props or rotor else level)
    return _burning(flashing(rig, 'plane', muzzle, moments), 'plane', (0, FLIGHT, -0.3))


MISSILE = Rig({'plane': (None, (0, 0.75, 0))}, {
    'idle': [(0.0, {}, 0), (3.6, {}, 0)], 'walk': [(0.0, {'plane': (4, 0, 0)}, 0.2), (0.72, {'plane': (4, 0, 0)}, 0.2)],
    'attack': [(0.0, {}, 0), (0.3, {'plane': (-30, 0, 0)}, 0.3), (0.6, {'plane': (-42, 0, 0, 0, 0, 1.6)}, 1.6), (0.89, {'plane': (30, 0, 0, 0, 0, 4.0)}, 2.2), (0.9, {}, 0)],
    'hit': [(0.0, {}, 0), (0.5, {}, 0)], 'die': [(0.0, {}, 0), (0.5, {'plane': (40, 0, 20)}, -0.5), (1.2, {'plane': (40, 0, 20)}, -0.55)]})


def keyframes(rig, clip):
    """bone -> [(seconds, quaternion, translation or None)], for the bones that move or are not at rest"""
    out = {}
    for bone in rig.bones:
        keys = []
        slides = any(any(shift_of(pose.get(bone, ()))) for _, pose, _ in rig.clips[clip])
        for seconds, pose, height in rig.clips[clip]:
            turn = pose.get(bone, (0, 0, 0))
            lift = None
            if slides or rig.bones[bone][0] is None:
                lift = add(add(rig.local(bone), shift_of(turn)), (0, height if rig.bones[bone][0] is None else 0, 0))
            keys.append((seconds, quaternion(*turn[:3]), lift))
        out[bone] = keys
    return out
