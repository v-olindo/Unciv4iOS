"""
How people of the realistic style handle long guns. The gun has a bone of its own on the trunk, and both arms are worked out so that the hands reach it.
A hold says where the gun is: its trigger, where it points and where its top is, with the trunk upright; or on the ground, for a gun that stands on its butt.
"""
from math import acos, asin, atan2, cos, degrees, pi, sin
import numpy as np
import rigs
from geometry import IDENTITY, inverse, multiply, translation
from rigs import STAND, _FALLEN, _merge, pose_at

SHOULDER, ELBOW, FIST = (np.array(p) for p in ((0.21, 1.42, 0.0), (0.24, 1.14, 0.0), (0.25, 0.872, 0.02)))  # left; mirrored for the right
PIVOT = np.array((-0.20, 1.10, 0.22))  # where the trigger is when nothing is posed
GRIP = 1.08  # guns are drawn this much larger than life, like the hands


def _unit(v): return v / max(np.linalg.norm(v), 1e-9)


def _frame(forward, up):
    """Turns z to [forward] and y towards [up]"""
    z = _unit(np.array(forward, float))
    x = _unit(np.cross(up, z))
    return np.stack((x, np.cross(z, x), z), 1)


def _angles(m):
    """Degrees for geometry.rotation, which turns around x first, then y, then z"""
    trial = np.array(rigs.rotation(20, 30, 40))[:3, :3]
    a, b, c = np.radians((20, 30, 40))
    last_z = abs(trial[2, 0] + sin(b)) < 1e-6  # R = Rz Ry Rx
    if last_z: return degrees(atan2(m[2, 1], m[2, 2])), degrees(asin(np.clip(-m[2, 0], -1, 1))), degrees(atan2(m[1, 0], m[0, 0]))
    return degrees(atan2(-m[1, 2], m[2, 2])), degrees(asin(np.clip(m[0, 2], -1, 1))), degrees(atan2(-m[0, 1], m[0, 0]))


def _arm(s, target, shaft, pole):
    """Turns of the upper arm and forearm on side [s] (-1 right) that bring the fist to [target], its shaft along [shaft] as far as a wrist can, the elbow towards [pole]"""
    mirror = np.array((s, 1, 1))
    shoulder, elbow, fist = SHOULDER * mirror, ELBOW * mirror, FIST * mirror
    upper, lower = np.linalg.norm(elbow - shoulder), np.linalg.norm(fist - elbow)
    away = np.array(target, float) - shoulder
    distance = min(np.linalg.norm(away), (upper + lower) * 0.995)
    away = _unit(away)
    along = (upper ** 2 - lower ** 2 + distance ** 2) / (2 * distance)
    out = _unit(np.array(pole, float) - (np.array(pole, float) @ away) * away)
    bend = shoulder + away * along + out * np.sqrt(max(upper ** 2 - along ** 2, 0))
    a, b = _unit(bend - shoulder), _unit(shoulder + away * distance - bend)
    # An elbow is a hinge, across the arm
    hinge = -np.cross(a, b)
    hinge = _unit(hinge) if np.linalg.norm(hinge) > 0.05 else _unit(np.cross(out, away))
    def frame(x, y):
        y = _unit(y)
        x = _unit(x - (x @ y) * y)
        return np.stack((x, y, np.cross(x, y)), 1)
    raised = frame(hinge, a) @ frame(np.array((1.0, 0, 0)), elbow - shoulder).T
    # The forearm turns so that the fist closes around the shaft
    rest = _unit(fist - elbow)
    natural = frame(hinge, b) @ frame(np.array((1.0, 0, 0)), rest).T
    across = natural @ np.array((0, 0, 1.0))
    across = _unit(across - (across @ b) * b)
    wanted = np.array(shaft, float) - (np.array(shaft, float) @ b) * b
    twist = atan2(np.cross(across, wanted) @ b, across @ wanted) if np.linalg.norm(wanted) > 0.12 else 0.0
    twist = np.clip(twist, -1.75, 1.75)
    k = np.array(((0, -b[2], b[1]), (b[2], 0, -b[0]), (-b[1], b[0], 0)))
    turned = np.eye(3) + sin(twist) * k + (1 - cos(twist)) * k @ k
    return _angles(raised), _angles(raised.T @ turned @ natural)


class Hold:
    """[at]: the trigger. [to]: where it points. [top]: which way the sights look. [right], [left]: how far along the gun the hands are; None: that arm has its own pose."""
    def __init__(self, at, to, top=(0, 1, 0), right=-0.125, left=0.26, ground=False, arms=None, poles=((-0.5, -1, -0.5), (0.6, -1, -0.1))):
        self.at, self.to, self.top = np.array(at, float), _unit(np.array(to, float)), np.array(top, float)
        self.right, self.left, self.ground, self.arms, self.poles = right, left, ground, arms or {}, poles

    def mixed(self, other, t):
        t = t * t * (3 - 2 * t)
        def mix(a, b): return a + (b - a) * t
        out = Hold(mix(self.at, other.at), mix(self.to, other.to), mix(self.top, other.top), ground=self.ground, arms=other.arms if t > 0.5 else self.arms)
        out.right, out.left = (a if b is None else b if a is None else mix(a, b) for a, b in ((self.right, other.right), (self.left, other.left)))
        out.poles = tuple(tuple(mix(np.array(a, float), np.array(b, float))) for a, b in zip(self.poles, other.poles))
        return out

    def onto(self, rig, pose, height):
        """[pose] with the gun in place and the arms on it"""
        turn, at = _frame(self.to, self.top), self.at
        if self.ground:
            trunk = np.array(multiply(translation((0, height, 0)), rig.posed('torso', pose)))
            back = trunk[:3, :3].T
            at, turn = back @ (at - trunk[:3, 3]), back @ turn
        out = {b: v for b, v in pose.items() if b not in ('armR', 'foreR', 'armL', 'foreL')}
        out['gun'] = (*_angles(turn), *(at - PIVOT))
        shaft = turn[:, 2]
        for s, side, where, below, pole in ((-1, 'R', self.right, 0.026, self.poles[0]), (1, 'L', self.left, 0.012, self.poles[1])):
            if where is None: out['arm' + side], out['fore' + side] = self.arms[side]
            else: out['arm' + side], out['fore' + side] = _arm(s, at + turn @ np.array((0, -below, where)) * GRIP, shaft, pole)
        return out


def free(s, at, shaft=(0, 0, 1), pole=(0.6, -1, -0.4)):
    """An arm without the gun, its fist at [at]"""
    return _arm(s, at, shaft, pole)


# --- Holds

HIP = {'L': free(1, (0.235, 1.045, 0.075), (0.2, 0.2, 1), (1, -0.1, -0.75))}
BELT = {'L': free(1, (0.115, 1.085, 0.215), (-1, 0.1, 0.2), (0.9, -0.6, -0.3))}
STRAP = {"L": free(1, (0.118, 1.330, 0.168), (0, -1, 0.2), (0.7, -1, 0.0))}
HANGING = {'L': free(1, (0.285, 0.905, 0.085), (0, 0, 1), (0.3, 0, -1))}

READY = Hold((-0.115, 1.130, 0.265), (0.60, 0.64, 0.42))
LOW = Hold((-0.085, 1.235, 0.255), (0.70, -0.44, 0.52), left=0.16)
# With the left shoulder forward: straight ahead once the trunk is turned by 51 degrees
AIMED = Hold((0.125, 1.500, 0.300), (0.777, 0.03, 0.629), left=0.20, poles=((-1, -0.35, -0.2), (0.25, -1, 0.1)))
SLOPED = Hold((-0.185, 1.235, 0.180), (0.05, 0.80, -0.60), (0, -0.60, -0.80), right=-0.21, left=None, arms=STRAP, poles=((-0.5, -1, -0.3), (0.6, -1, 0)))
GROUNDED = Hold((-0.350, 0.392, 0.185), (0.02, 1.0, 0.07), (0, -0.07, -1), right=0.46, left=None, ground=True, arms=HIP, poles=((-0.6, -0.3, -1), (0.6, -1, 0)))
SLUNG = Hold((-0.110, 1.190, 0.250), (0.62, -0.68, 0.36), left=None, arms=BELT)
LAP = Hold((-0.215, 0.392, 0.310), (0.10, 0.97, -0.16), (0, 0.16, -1), right=0.06, left=0.24, ground=True, poles=((-1, -0.6, 0), (1, -0.6, 0)))
FALLEN = Hold((-0.50, 0.035, 0.05), (0.35, 0.0, 0.94), (-1, 0.12, 0), ground=True)


def _run(rig, keys, holds, step=None):
    """[holds]: (seconds, hold), one after the other. Between two that differ the arms are worked out again every [step] seconds."""
    times = {t for t, _, _ in keys} | {t for t, _ in holds}
    for (a, first), (b, second) in zip(holds, holds[1:]):
        if first is not second: times |= {round(a + (b - a) * i / 5, 3) for i in range(6)}
    out = []
    for t in sorted(times):
        pose, height = pose_at(keys, t)
        hold = holds[-1][1]
        for (a, first), (b, second) in zip(holds, holds[1:]):
            if a <= t <= b:
                hold = first if first is second else first.mixed(second, (t - a) / (b - a))
                break
        flash = pose.get('flash')
        pose = hold.onto(rig, {n: v for n, v in pose.items() if n != 'flash'}, height)
        if flash is not None: pose['flash'] = flash
        out.append((t, pose, height))
    return out


def _moved(hold, at=(0, 0, 0), to=(0, 0, 0), **more):
    out = Hold(hold.at + np.array(at), hold.to + np.array(to), hold.top, hold.right, hold.left, hold.ground, hold.arms, hold.poles)
    for name, value in more.items(): setattr(out, name, value)
    return out


def _clips(rig, flash, ready, shots, support, short):
    import life
    legs = life._LEGS
    base = {b: v for b, v in STAND.items() if b in legs}
    def only(pose): return {b: v for b, v in pose.items() if b in legs}
    def still(habit): return [(t, only(p)) for t, p in habit]
    def loop(seconds, stance, height, habits, holds):
        keys = life.loop(seconds, _merge(base, **stance), height, 1.6, habits=[(t, still(h)) for t, h in habits], breathing=dict(torso=(-1.6, 0, 0), head=(1.0, 0, 0)))
        return _run(rig, keys, holds)
    def there_and_back(hold, other, start, hold_for, end, seconds, over=0.7):
        return [(0.0, hold), (start, hold), (start + over, other), (start + over + hold_for, other), (end, hold), (seconds, hold)]
    aimed = _moved(AIMED, left=support)
    old = rig.clips
    clips = {}
    # Muzzle up, on the lookout; now and then he looks the lock over
    look = _moved(ready, (0.02, 0.05, 0.02), (0.15, -0.35, 0.10))
    clips['idle'] = loop(12.0, only(life.PROUD), 0.0, ((1.0, life.LOOK_LEFT), (4.4, life.LOOK_DOWN), (8.0, life.SHIFT)), there_and_back(ready, look, 4.4, 1.4, 7.4, 12.0))
    # Standing easy, the butt on the ground; or with the short gun hanging from its strap
    easy = SLUNG if short else GROUNDED
    clips['idle2'] = loop(14.0, only(life.SLOPED), -0.006, ((1.0, life.LOOK_RIGHT), (4.6, life.SHIFT_BACK), (9.0, life.LOOK_LEFT)), [(0.0, easy), (14.0, easy)])
    # Over the shoulder, a hand on the strap of the pack, taken to the belt for a while
    belt = _moved(SLOPED, arms=BELT)
    slope = there_and_back(SLOPED, _moved(SLOPED, (0.01, 0.02, 0.0), (0.02, 0, 0.06)), 3.6, 1.6, 6.8, 13.0)
    clips['idle3'] = loop(13.0, only(life.AT_EASE), -0.008, ((0.8, life.LOOK_DOWN), (8.2, life.LOOK_RIGHT)), slope)
    # One knee down, ready to shoot
    kneel = _merge(base, **dict(only(life.KNEEL), torso=(8, -50, 0), head=(-6, 44, -8)))
    low = _moved(aimed, (-0.03, -0.09, -0.02), (-0.05, -0.20, 0))
    keys = life.loop(10.0, kneel, -0.440, 1.0, habits=[(2.0, still(life._ease_in(dict(torso=(0, 10, 0), head=(4, 14, 6)), 0.6, 1.6, 0.6))), (6.0, still(life._ease_in(dict(torso=(0, -8, 0), head=(3, -10, 6)), 0.6, 1.4, 0.6)))], breathing=dict(torso=(-1.0, 0, 0)))
    clips['guard'] = _run(rig, keys, [(0.0, aimed), (1.8, aimed), (2.4, low), (4.6, low), (5.2, aimed), (10.0, aimed)])
    # On the ground, leaning on the gun
    lap = LAP if not short else _moved(LAP, right=0.0, left=0.14)
    sit = _merge(base, **{b: v for b, v in life.SIT.items() if b in legs})
    clips['rest'] = _run(rig, life.loop(11.0, sit, -0.795, 1.2, habits=((3.0, life.NOD), (6.0, still(life.LOOK_LEFT))), breathing=dict(torso=(-1.4, 0, 0), head=(0.8, 0, 0))), [(0.0, lap), (11.0, lap)])
    # On the march the gun swings a little with the shoulders
    walk = [(t, only(p), h) for t, p, h in old['walk']]
    sway = [_moved(ready, (0.008 * k, 0.010 * abs(k), 0), (0.03 * k, 0, 0)) for k in (1, 0, -1, 0, 1)]
    sway[4], sway[3] = sway[0], sway[1]
    clips['walk'] = _run(rig, walk, [(key[0], s) for key, s in zip(walk, sway)])
    # Up to the shoulder, shoot, kick, down again
    stand = dict(base)
    shoot = _merge(stand, torso=(-1, -52, 0), head=(4, 50, -7), hips=(0, 0, 0), legL=(-10, 0, 0), shinL=(8, 0, 0), legR=(6, 0, -2))
    kicked = _merge(shoot, torso=(-5, 5, 0), head=(-3, 0, 0))
    kick = _moved(aimed, tuple(-0.045 * aimed.to), (0, 0.13, 0))
    body, holds = [(0.0, stand, 0), (0.20, shoot, -0.02)], [(0.0, ready), (0.20, aimed)]
    for t in shots:
        body += [(t - 0.02, shoot, -0.02), (t + 0.03, _merge(shoot, torso=(-2, 2, 0)) if short else kicked, -0.015)]
        holds += [(t - 0.02, aimed), (t + 0.03, _moved(aimed, tuple(-0.016 * aimed.to), (0, 0.03, 0)) if short else kick)]
    settle = shots[-1] + (0.05 if short else 0.16)
    clips['attack'] = _run(rig, body + [(settle, shoot, -0.02), (0.9, stand, 0)], holds + [(settle, aimed), (0.9, ready)])
    # Thrown back a step, the gun held on to
    hit = [(t, only(p), h) for t, p, h in old['hit']]
    clips['hit'] = _run(rig, hit, [(0.0, ready), (0.12, _moved(ready, (0, 0.04, 0.03), (0.15, 0.25, -0.15))), (0.5, ready)])
    # Drops the gun
    die = [(t, {b: v for b, v in p.items() if b != 'flash'}, h) for t, p, h in old['die']]
    clips['die'] = []
    trunk = np.array(rig.posed('torso', die[0][1]))
    start = Hold(trunk[:3, :3] @ ready.at + trunk[:3, 3], trunk[:3, :3] @ ready.to, trunk[:3, :3] @ ready.top, ground=True)
    first = ready.onto(rig, die[0][1], 0)
    for t in sorted({key[0] for key in die} | {0.35, 0.65}):
        pose, height = pose_at(die, t)
        k = min(1.0, max(0.0, (t - 0.12) / 0.55)) ** 1.6
        fall = Hold(start.at + (FALLEN.at - start.at) * k, start.to + (FALLEN.to - start.to) * k, start.top + (FALLEN.top - start.top) * k, ground=True)
        if t == 0.0: posed = first
        else:
            posed = dict(pose, gun=fall.onto(rig, pose, height)['gun'])
            if t < 0.3:
                for b in ('armR', 'foreR', 'armL', 'foreL'): posed[b] = tuple(np.array(first[b][:3]) * (1 - t / 0.5) + np.array(pose[b][:3]) * (t / 0.5))
        clips['die'].append((t, posed, height))
    # The flash waits out of sight, and shows at the muzzle for the moment of each shot
    for name, keys in clips.items():
        track = [(0.0, {'flash': rigs.BURIED_AHEAD}, 0)]
        for a, b in flash if name == 'attack' else (): track += [(a - 0.01, {'flash': rigs.BURIED_AHEAD}, 0), (a, {'flash': (0, 0, 0)}, 0), (b, {'flash': (0, 0, 0)}, 0), (b + 0.01, {'flash': rigs.BURIED_AHEAD}, 0)]
        clips[name] = rigs.together(_unwound(keys), track + [(keys[-1][0], {'flash': rigs.BURIED_AHEAD}, 0)])
    return clips


def _unwound(keys):
    """Angles that do not jump by a whole turn from one moment to the next"""
    out, last = [], {}
    for t, pose, height in keys:
        pose = dict(pose)
        for bone in ('gun', 'armR', 'foreR', 'armL', 'foreL', 'b_armR', 'b_foreR', 'b_armL', 'b_foreL'):
            if bone not in pose: continue
            turn = np.array(pose[bone][:3], float)
            if bone in last:
                # The same turn can be written in two ways
                options = [turn, np.array((turn[0] + 180, 180 - turn[1], turn[2] + 180))]
                options = [o + 360 * np.round((last[bone] - o) / 360) for o in options]
                turn = min(options, key=lambda o: np.abs(o - last[bone]).sum())
            last[bone] = turn
            pose[bone] = (*turn, *pose[bone][3:])
        out.append((t, pose, height))
    return out


def arm(rig, flash, ready, shots, support=0.20, short=False):
    """Gives a rig of rigs.py a gun of its own"""
    flash_bone = rig.bones.pop('flash')
    rig.bones['gun'], rig.bones['flash'] = ('torso', tuple(PIVOT)), ('gun', tuple(PIVOT))
    rig.shape.pop('flash', None)
    rig.clips = _clips(rig, flash, ready, shots, support, short)


def placed(at):
    """Where something goes that was made for the old way of holding a gun level in the right hand"""
    import armour
    k = GRIP
    return multiply(multiply(translation(tuple(PIVOT)), ((k, 0, 0, 0), (0, k, 0, 0), (0, 0, k, 0))), multiply(inverse(armour._level()), at))


# --- Two men at a gun

_BODY = tuple(b for b in rigs._HUMANOID if not b.startswith('hand'))  # they hold on to the gun, so their wrists need no bones of their own
_LOWER = ('hips', 'legR', 'shinR', 'legL', 'shinL')
_ARMS = ('armR', 'foreR', 'armL', 'foreL')
MEN = 0.92  # their size
STANDING = {'hips': (0, 0, 0), 'legR': (7, 0, 0), 'shinR': (3, 0, 0), 'legL': (-9, 0, 0), 'shinL': (8, 0, 0)}
KNEELING = {'hips': (0, 0, 0), 'legR': (4, 0, 0), 'shinR': (84, 0, 0), 'legL': (-80, 0, 0), 'shinL': (82, 0, 0)}
CRADLE = {'R': (-0.075, 1.115, 0.235), 'L': (0.125, 1.165, 0.225)}  # hands under a shell held before the belly


def men(rig):
    """The places of the gunner and the loader, and which bones each of them has. They share hips and legs, which turn around x only."""
    x, z = rig.men
    return [((-x, 0, z), {b: b for b in _BODY}), ((x, 0, z), {b: b if b in _LOWER else 'b_' + b for b in _BODY})]


def served(muzzle, recoil, moments, jump, hands, at=(0.32, -0.34), kneel=False, feed=None, axle=(0.38, 0.44)):
    """
    Field gun with a crew. [hands]: what the gunner's right and left hand lie on, as places of the model. [at]: how far to the side and behind the axle the two are.
    [feed]: what the loader's hands lie on; without it he has a shell in his arms.
    """
    person = rigs.HUMANOID
    old = rigs.plain_field_gun(muzzle, recoil, moments, jump)
    machine = [b for b in old.bones if b not in rigs._HUMANOID]
    bones = {b: old.bones[b] for b in machine if b != 'flash'}
    bones['axleF'] = ('frame', (0, *axle))
    places = {b: tuple(np.array(p) * MEN + np.array((0, 0, at[1]))) for b, (_, p) in person.stylised().bones.items()}
    for b, (above, _) in person.bones.items():
        if b not in _BODY: continue
        x, y, z = places[b]
        bones[b] = (above or 'frame', (x - at[0], y, z))
        if b not in _LOWER: bones['b_' + b] = ('b_' + above if above not in _LOWER else above, (x + at[0], y, z))
    bones['flash'] = old.bones['flash']

    def local(s, pose, height, target):
        """A place of the model as the trunk of the man on side [s] sees it"""
        p = (np.array(target, float) - np.array((s * at[0], height, at[1]))) / MEN
        trunk = np.array(person.posed('torso', pose))
        return trunk[:3, :3].T @ (p - trunk[:3, 3])

    def pose_of(t, legs, height, gunner, loader, right, left, carried):
        out = {b: (*v[:3], 0, height * MEN, 0) if b == 'hips' else v for b, v in legs.items()}
        out['torso'], out['head'] = gunner
        out['b_torso'], out['b_head'] = loader
        first, second = dict(legs, torso=gunner[0]), dict(legs, torso=loader[0])
        for side, k, target in (('R', -1, right), ('L', 1, left)):
            out['arm' + side], out['fore' + side] = _arm(k, local(-1, first, height * MEN, target), (0, 0.5, 1), (k * 0.8, -1, -0.5))
            if carried is None: at_, shaft = CRADLE[side], (1, 0.15, 0)
            else: at_, shaft = local(1, second, height * MEN, carried[side]), (0, 0.3, 1)
            out['b_arm' + side], out['b_fore' + side] = _arm(k, at_, shaft, (k * 0.8, -1, -0.4))
        return t, out, 0

    down = -0.440 if kneel else -0.004
    legs = KNEELING if kneel else STANDING
    right, left = hands
    def turned(pair, torso=(0, 0, 0), head=(0, 0, 0)): return tuple(tuple(np.array(a) + np.array(b)) for a, b in zip(pair, (torso, head)))
    gunner, loader = ((16, 6, 0), (-9, -4, 0)), ((4, 10, 0), (4, 8, 0))
    # Now one, now the other looks around
    idle = [pose_of(t, legs, down, turned(gunner, *a), turned(loader, *b), right, left, feed) for t, a, b in (
        (0.0, (), ()), (1.4, ((-1.5, 0, 0), (1, 0, 0)), ((-1.5, -6, 0), (0, -30, 0))), (3.0, (), ((0, -6, 0), (0, -34, 0))), (4.2, ((-1.5, 0, 0), (0, 0, 0)), ((-1.5, 0, 0), (0, 0, 0))),
        (5.4, ((-6, 10, 0), (4, 40, 0)), ()), (7.2, ((-7, 12, 0), (4, 44, 0)), ((-1.5, 0, 0), (2, 0, 0))), (8.4, (), ((3, -4, 0), (22, -4, 0))), (9.8, ((-1.5, 0, 0), (1, 0, 0)), ((2, -4, 0), (24, -6, 0))), (11.2, (), ()), (12.0, (), ()))]
    push = {'R': (-at[0] * 0.8, 0.66, at[1] + 0.40), 'L': (-at[0] * 0.2, 0.60, at[1] + 0.40)}
    walk = [pose_of(t, {b: ((p.get(b, (0, 0, 0))[0]), 0, 0) for b in _LOWER}, h, ((20, 0, 0), (-12, 0, 0)), ((13, 0, 0), (-8, 0, 0)), push['R'], push['L'], None) for t, p, h in rigs._walk()]
    first = moments[0][0]
    cord = tuple(np.array(right) + np.array((-0.10, 0.06, -0.20)))
    def moment(t, a=(), b=(), pull=right): return pose_of(t, legs, down, turned(gunner, *a), turned(loader, *b), pull, left, feed)
    away = ((-6, -16, 0), (10, -24, 0)), ((6, 26, 0), (16, 20, 0))
    attack = [moment(0.0), moment(max(0.05, first - 0.12), *away), moment(first, ((-10, -20, 0), (12, -26, 0)), away[1], cord), moment(moments[-1][1], *away, cord), moment(0.9)]
    hit = [moment(0.0), moment(0.12, ((-24, 8, 0), (-10, 0, 0)), ((-22, -8, 0), (-12, 0, 0))), moment(0.5)]
    fall = []
    for t, p, h in [(0.0, {}, 0)] + rigs._pushing()['die'][1:]:
        if not p:
            fall.append(moment(0.0))
            continue
        k = {b: p.get(b, (0, 0, 0)) for b in (*_LOWER, 'torso', 'head')}
        k.update({'b_' + b: tuple(np.array(k[b][:3]) * (1, -1, -1)) for b in ('torso', 'head')})
        for b, v in (('armR', (-8, 0, -62)), ('foreR', (-20, 0, 0)), ('armL', (-14, 0, 70)), ('foreL', (-28, 0, 0))): k[b], k['b_' + b] = v, tuple(np.array(v) * 0.7)
        fall.append((t, k, h))
    def of_machine(clip): return [(t, {b: v for b, v in p.items() if b in machine}, h) for t, p, h in old.clips[clip]]
    def as_long(keys, seconds): return [(t * seconds / keys[-1][0], p, h) for t, p, h in keys]
    clips = {name: rigs.together(as_long(of_machine(name), keys[-1][0]), _unwound(keys)) for name, keys in (('idle', idle), ('walk', walk), ('attack', attack), ('hit', hit), ('die', fall))}
    rig = rigs.Rig(bones, clips, old.shape, old.hand_scale)
    rig.men, rig.loaded = at, feed is None
    return rig
