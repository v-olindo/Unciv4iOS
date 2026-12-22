"""Skeletons and animation clips. A pose maps bone names to rotations in degrees (x, y, z); bones it leaves out stay at rest."""
from geometry import IDENTITY, multiply, quaternion, rotation, sub, translation


class Rig:
    def __init__(self, bones, clips, shape=None, hand_scale=1.0):
        self.bones = bones  # name -> (parent, position at rest)
        self.clips = clips  # name -> [(seconds, pose, height offset)]
        self.shape = shape or {}  # name -> (position in the stylised figure, scale around it)
        self.hand_scale = hand_scale  # of things held
        assert len(bones) <= 16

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
            matrix = multiply(matrix, multiply(translation(self.local(name)), rotation(*pose.get(name, (0, 0, 0)))))
        return multiply(matrix, translation(tuple(-c for c in self.bones[chain[0]][1])))


def _merge(base, **changes):
    pose = dict(base)
    for bone, turn in changes.items():
        old = pose.get(bone, (0, 0, 0))
        pose[bone] = tuple(a + b for a, b in zip(old, turn))
    return pose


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

STAND = {
    'torso': (3, 8, 0), 'head': (0, -8, 0),
    'armR': (-12, 0, -14), 'foreR': (-78, 0, 0),
    'armL': (-22, 0, 14), 'foreL': (-62, 0, 0),
    'legR': (8, 0, -5), 'shinR': (4, 0, 2), 'legL': (-12, 0, 5), 'shinL': (8, 0, -2),
}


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
}, _SHAPE, 1.35)


# Bow in the left hand: lift it, draw to the cheek, loose
_AIM = _merge(STAND, torso=(-3, -50, 0), head=(0, 46, 0), armL=(-62, 0, 26), foreL=(56, 0, 0), legL=(-8, 0, 0))
ARCHER = Rig(_HUMANOID, dict(HUMANOID.clips, attack=[
    (0.0, STAND, 0),
    (0.22, _merge(_AIM, armR=(-60, 0, 30), foreR=(10, 0, 0)), -0.02),
    (0.48, _merge(_AIM, armR=(-62, 0, -44), foreR=(-52, 0, 0)), -0.02),
    (0.58, _merge(_AIM, armR=(-50, 0, -58), foreR=(-40, 0, 0)), -0.02),
    (0.9, STAND, 0),
]), _SHAPE, 1.35)


def keyframes(rig, clip):
    """bone -> [(seconds, quaternion, translation or None)], for the bones that move or are not at rest"""
    out = {}
    for bone in rig.bones:
        keys = []
        for seconds, pose, height in rig.clips[clip]:
            lift = None
            if rig.bones[bone][0] is None:
                x, y, z = rig.local(bone)
                lift = (x, y + height, z)
            keys.append((seconds, quaternion(*pose.get(bone, (0, 0, 0))), lift))
        out[bone] = keys
    return out
