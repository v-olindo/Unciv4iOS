"""
How people stand, wait, walk, strike and fall. Nobody is posed by angles here: a [Stance] says where the feet are, on which the weight is, how hips and shoulders are turned,
where somebody looks, where each hand is and which way the thing in it points. Hips, knees, shoulders, elbows, forearms and wrists are worked out from that,
so a hand is where its weapon is held, a foot stays where it was put, and no limb is ever quite straight.

Units of the realistic style only. People with long guns have drill.py, which does the same with both hands on one gun.
"""
from copy import copy
from math import atan2, cos, pi, sin
import numpy as np
import rigs
from drill import _angles, _unit
from geometry import rotation

WRIST = (0.2475, 0.912, 0.010)
FIST = (0.25, 0.872, 0.02)
ANKLE = (0.110, 0.085, -0.012)
SIDES = ((-1, 'R'), (1, 'L'))


def turned(x=0, y=0, z=0): return np.array(rotation(x, y, z))[:3, :3]


_REST = {name: np.array(at, float) for name, (_, at) in rigs._HUMANOID.items()}
# Things are authored as they lie in the hands of a figure in this pose
_AUTHORED = {side: np.array(rigs.HUMANOID.posed('fore' + side, rigs.STAND))[:3, :3] for _, side in SIDES}


def _about(axis, angle):
    k = np.array(((0, -axis[2], axis[1]), (axis[2], 0, -axis[0]), (-axis[1], axis[0], 0)))
    return np.eye(3) + sin(angle) * k + (1 - cos(angle)) * k @ k


def _frame(x, y):
    y = _unit(y)
    x = _unit(x - (x @ y) * y)
    return np.stack((x, y, np.cross(x, y)), 1)


def _onto(a, b):
    """The smallest turn that takes direction [a] to [b]"""
    axis, c = np.cross(a, b), float(np.clip(a @ b, -1, 1))
    n = np.linalg.norm(axis)
    return np.eye(3) if n < 1e-6 else _about(axis / n, atan2(n, c))


def _limited(m, most):
    """A turn by at most so many degrees"""
    c = np.clip((np.trace(m) - 1) / 2, -1, 1)
    angle = np.arccos(c)
    if angle <= np.radians(most): return m
    axis = np.array((m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1]))
    return _about(_unit(axis), np.radians(most))


def _limb(joint, middle, end, target, pole, backwards):
    """Two bones from [joint] over [middle] to [end], given at rest, so that the end comes to [target]. [backwards]: bends like a knee. Turns of both, and how far it got."""
    upper, lower = np.linalg.norm(middle - joint), np.linalg.norm(end - middle)
    away = target - joint
    # Never quite stretched: 0.985 of the whole length leaves an angle of some 20 degrees
    distance = float(np.clip(np.linalg.norm(away), abs(upper - lower) + 0.02, (upper + lower) * 0.985))
    away = _unit(away)
    along = (upper ** 2 - lower ** 2 + distance ** 2) / (2 * distance)
    out = _unit(np.array(pole, float) - (np.array(pole, float) @ away) * away)
    bend = joint + away * along + out * np.sqrt(max(upper ** 2 - along ** 2, 0))
    a, b = _unit(bend - joint), _unit(joint + away * distance - bend)
    hinge = np.cross(out, away) if backwards else np.cross(away, out)
    x = np.array((1.0, 0, 0))
    return _frame(hinge, a) @ _frame(x, middle - joint).T, _frame(hinge, b) @ _frame(x, end - middle).T, b


class Hand:
    """
    [at]: where the fist is, with the trunk upright. [up]: which way the shaft of what it holds points, if that matters; [face]: and its front.
    [lean]: how the thing was authored, as given to kit._in_right_hand. [pole]: where the elbow points. [ground]: [at], [up] and [face] are of the world, not of the trunk.
    """
    def __init__(self, at, up=None, face=None, pole=None, lean=(0, 0, 0), ground=False):
        self.at, self.up, self.face = np.array(at, float), None if up is None else _unit(np.array(up, float)), None if face is None else _unit(np.array(face, float))
        self.pole, self.lean, self.ground = None if pole is None else np.array(pole, float), lean, ground

    def moved(self, x=0, y=0, z=0, up=None, face=None):
        out = copy(self)
        out.at = self.at + np.array((x, y, z))
        if up is not None: out.up = _unit(self.up + np.array(up, float))
        if face is not None: out.face = _unit(self.face + np.array(face, float))
        return out

    def solved(self, s, side, trunk, trunk_at):
        """Turns of upper arm, forearm and hand, each against the one before"""
        mirror = np.array((s, 1, 1))
        shoulder, elbow = _REST['arm' + side], _REST['fore' + side]
        wrist, fist = np.array(WRIST) * mirror, np.array(FIST) * mirror
        at, up, face = self.at, self.up, self.face
        if self.ground:
            at = trunk.T @ (at - trunk_at)
            up, face = (None if v is None else trunk.T @ v for v in (up, face))
        pole = self.pole if self.pole is not None else np.array((s * 0.55, -0.55, -0.75))
        held = _AUTHORED[side].T @ turned(*self.lean) @ np.array((0, 1.0, 0))  # the shaft, in the hand at rest
        whole = None
        if up is not None and face is not None:
            z = _unit(face - (face @ up) * up)
            whole = np.stack((np.cross(up, z), up, z), 1) @ turned(*self.lean).T @ _AUTHORED[side]
        hand = whole if whole is not None else np.eye(3)
        for _ in range(6):
            target = at - hand @ (fist - wrist)
            upper, lower, b = _limb(shoulder, elbow, wrist, target, pole, False)
            # The forearm turns about itself as far as it can, the wrist does the rest
            if whole is not None:
                relative = whole @ lower.T
                twist = atan2(np.array((relative[2, 1] - relative[1, 2], relative[0, 2] - relative[2, 0], relative[1, 0] - relative[0, 1])) @ b, np.trace(relative) - b @ relative @ b)
            elif up is not None:
                across, wanted = lower @ held, up - (up @ b) * b
                across = across - (across @ b) * b
                twist = atan2(np.cross(across, wanted) @ b, across @ wanted) if np.linalg.norm(wanted) > 0.15 else 0.0
            else: twist = 0.0
            lower = _about(b, float(np.clip(twist, -1.45, 1.45))) @ lower
            if whole is not None: hand = whole
            elif up is not None: hand = _onto(lower @ held, up) @ lower
            else: hand = lower @ turned(-8, 0, s * -6)
            hand = lower @ _limited(lower.T @ hand, 62)
        return _angles(upper), _angles(upper.T @ lower), _angles(lower.T @ hand)


class Stance:
    """
    [feet]: for the right and the left one: how far to the side, ahead, turned outwards (degrees) and lifted. [weight]: -1 on the right leg, 1 on the left.
    [hips], [trunk], [look]: pitch, yaw and roll, each against the world. Yaw to the left is positive. [low]: how far the hips are lowered.
    """
    def __init__(self, right, left, weight=0.0, feet=((0.115, -0.03, 14, 0), (0.115, 0.05, 14, 0)), hips=(0, 0, 0), trunk=(0, 0, 0), look=(0, 0, 0), low=0.012, aside=None, ahead=0.0, curl=(0, 0)):
        self.right, self.left, self.weight, self.feet = right, left, weight, np.array(feet, float)
        self.hips, self.trunk, self.look = (np.array(v, float) for v in (hips, trunk, look))
        self.low, self.aside, self.ahead = low, aside, ahead

    def but(self, **changes):
        """The same with other values; those that end in _ are added to what there is"""
        out = copy(self)
        for name, value in changes.items():
            if name.endswith('_'): setattr(out, name[:-1], getattr(out, name[:-1]) + np.array(value, float) if not isinstance(value, dict) else getattr(out, name[:-1]).moved(**value))
            else: setattr(out, name, np.array(value, float) if name in ('feet', 'hips', 'trunk', 'look') else value)
        return out

    def body(self):
        """Pose of everything but the arms, height of the hips, and how the trunk lies in the world"""
        w = self.weight
        aside = self.aside if self.aside is not None else 0.052 * w
        # The hip over the leg that carries is the higher one, the shoulders make up for it
        hips = turned(self.hips[0], self.hips[1], self.hips[2] + 4.5 * w)
        trunk = turned(self.trunk[0], self.trunk[1], self.trunk[2] - 3.5 * w)
        pose = {'hips': (*_angles(hips), aside, 0, self.ahead), 'torso': _angles(hips.T @ trunk), 'head': _angles(trunk.T @ turned(self.look[0], self.look[1], self.look[2] + 1.5 * w))}
        root = _REST['hips'] + np.array((aside, -self.low, self.ahead))
        for (s, side), (x, z, out, lift) in zip(SIDES, self.feet):
            joint = root + hips @ (_REST['leg' + side] - _REST['hips'])
            knee, ankle = _REST['shin' + side], np.array(ANKLE) * np.array((s, 1, 1))
            pole = np.array((s * sin(np.radians(out)), 0.0, cos(np.radians(out))))
            upper, lower, _ = _limb(_REST['leg' + side], knee, ankle, _REST['leg' + side] + np.array((s * x, ANKLE[1] + lift, z + ANKLE[2])) - joint, pole, True)
            pose['leg' + side], pose['shin' + side] = _angles(hips.T @ upper), _angles(upper.T @ lower)
        return pose, -self.low, trunk, root + hips @ (_REST['torso'] - _REST['hips']) - trunk @ _REST['torso']

    def solved(self):
        pose, height, trunk, at = self.body()
        for (s, side), hand in zip(SIDES, (self.right, self.left)):
            pose['arm' + side], pose['fore' + side], pose['hand' + side] = hand.solved(s, side, trunk, at)
        return pose, height


def _mixed_hands(a, b, k):
    if a is b: return a
    if a.ground != b.ground or (a.up is None) != (b.up is None) or (a.face is None) != (b.face is None) or a.lean != b.lean: return None
    out = copy(a)
    def mix(p, q): return None if p is None else p + (q - p) * k
    out.at, out.up, out.face = mix(a.at, b.at), mix(a.up, b.up), mix(a.face, b.face)
    out.up, out.face = (None if v is None else _unit(v) for v in (out.up, out.face))
    poles = [h.pole if h.pole is not None else np.array((0.0, -0.55, -0.75)) for h in (a, b)]
    out.pole = None if a.pole is None and b.pole is None else mix(*poles)
    return out


def between(a, b, k):
    """Solved pose between two stances"""
    if a is b or k <= 0: return a.solved()
    if k >= 1: return b.solved()
    out = copy(a)
    for name in ('weight', 'feet', 'hips', 'trunk', 'look', 'low', 'ahead'): setattr(out, name, getattr(a, name) + (getattr(b, name) - getattr(a, name)) * k)
    out.aside = None if a.aside is None and b.aside is None else (1 - k) * (0.052 * a.weight if a.aside is None else a.aside) + k * (0.052 * b.weight if b.aside is None else b.aside)
    pose, height, trunk, at = out.body()
    for (s, side), first, second in zip(SIDES, (a.right, a.left), (b.right, b.left)):
        hand = _mixed_hands(first, second, k)
        bones = ('arm' + side, 'fore' + side, 'hand' + side)
        if hand is not None: pose.update(zip(bones, hand.solved(s, side, trunk, at)))
        else:
            # One holds something and the other does not: from one turn to the other on the shortest way
            for bone, p, q in zip(bones, first.solved(s, side, trunk, at), second.solved(s, side, trunk, at)):
                m, n = turned(*p), turned(*q)
                rest = m.T @ n
                angle = np.arccos(np.clip((np.trace(rest) - 1) / 2, -1, 1))
                axis = np.array((rest[2, 1] - rest[1, 2], rest[0, 2] - rest[2, 0], rest[1, 0] - rest[0, 1]))
                pose[bone] = _angles(m @ _about(_unit(axis), angle * k)) if angle > 1e-3 else p
    return pose, height


def _unwound(keys):
    """Angles that do not jump by a whole turn from one moment to the next"""
    out, last = [], {}
    for t, pose, height in keys:
        pose = dict(pose)
        for bone, value in pose.items():
            turn = np.array(value[:3], float)
            if bone in last:
                options = [turn, np.array((turn[0] + 180, 180 - turn[1], turn[2] + 180))]
                options = [o + 360 * np.round((last[bone] - o) / 360) for o in options]
                turn = min(options, key=lambda o: np.abs(o - last[bone]).sum())
            last[bone] = turn
            pose[bone] = (*(round(float(v), 2) for v in turn), *(round(float(v), 4) for v in value[3:]))
        out.append((t, pose, round(float(height), 4)))
    return out


def _smooth(k): return k * k * (3 - 2 * k)


def clip(keys, step=0.34, breath=0.0, sway=0.0, ease=_smooth):
    """
    Through the stances [keys]: (seconds, stance). [breath]: chest and shoulders rise and fall. [sway]: nobody stands still: the weight wanders, the head follows late.
    """
    end = keys[-1][0]
    times = sorted({round(t, 3) for t, _ in keys} | ({round(end * i / round(end / step), 3) for i in range(round(end / step) + 1)} if step else set()))
    breaths, out = max(1, round(end / 3.4)), []
    for t in times:
        for (t0, a), (t1, b) in zip(keys, keys[1:]):
            if t <= t1: break
        k = ease((t - t0) / (t1 - t0)) if t1 > t0 else 1.0
        if breath or sway:
            up, side = sin(2 * pi * breaths * t / end), sin(2 * pi * t / end * 2 + 0.7) - sin(0.7)
            def alive(stance):
                extra = stance.but(trunk_=(-1.3 * breath * up, 0.8 * sway * side, 0), look_=(0.5 * breath * up, 1.6 * sway * side, 0.5 * sway * side), right_=dict(y=0.006 * breath * up), left_=dict(y=0.006 * breath * up))
                extra.aside = (0.052 * stance.weight if stance.aside is None else stance.aside) + 0.006 * sway * side
                return extra
            same = a is b
            a = alive(a)
            b = a if same else alive(b)
        out.append((t, *between(a, b, k)))
    return _unwound(out)


def visits(base, seconds, *others, over=0.7):
    """A loop: from [base] to other stances and back. [others]: (when it is left, stance, how long it is kept)"""
    keys = [(0.0, base)]
    for start, stance, kept in others: keys += [(start, base), (round(start + over, 3), stance), (round(start + over + kept, 3), stance), (round(start + 2 * over + kept, 3), base)]
    return keys + [(seconds, base)]
