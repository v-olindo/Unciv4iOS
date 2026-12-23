"""
Civilian clothes of the later eras. Uniforms (real_cloth.py) are drawn in by a belt and made of thick wool; these hang from the shoulders, each garment falls
in its own way, and sleeves follow the arm. Every garment has a [cut] and a [seed], so that no two people wear the same folds.
"""
import numpy as np
from figure import PLAIN
from real import _arm, _dyed, _leg, _leg_volume, _trunk, _skirt
from real_cloth import BUST, _back, _near
from sculpt import chain, cut as trimmed, grow, mesh, waves

# How far each cut stands off the body, how deep its folds are at the chest, waist, elbow, wrist and knee, in metres, and how wide sleeves and legs are
TAILORED = dict(off=0.021, drag=0.0024, waist=0.0030, drape=0.0012, elbow=0.0050, wrist=0.0008, knee=0.0030, ankle=0.0050, arm=0.055, leg=0.012, crease=0.0055)
LOOSE = dict(off=0.024, drag=0.0010, waist=0.0070, drape=0.0095, elbow=0.0058, wrist=0.0050, knee=0.0048, ankle=0.0060, arm=0.060, leg=0.016, crease=0.0)
WORK = dict(off=0.022, drag=0.0018, waist=0.0056, drape=0.0026, elbow=0.0062, wrist=0.0026, knee=0.0062, ankle=0.0085, arm=0.057, leg=0.016, crease=0.0)


def _odd(seed, k): return float(np.sin(seed * 12.9898 + k * 78.233) * 43758.5453 % 1.0)


def hang(cut, seed, skirt):
    """Folds of the trunk: [skirt] says that it goes on below the waist instead of being tucked in"""
    turn, more, tilt = 6.28 * _odd(seed, 1), 5 + int(4 * _odd(seed, 2)), 0.6 + 0.8 * _odd(seed, 3)
    button = 1.165 + 0.05 * _odd(seed, 4)
    def folds(p):
        x, y, a = p[:, 0], p[:, 1], np.arctan2(p[:, 0], p[:, 2])
        low = np.clip((1.38 - y) / 0.30, 0, 1)
        # Long folds from the shoulder blades and the chest downwards, deeper the further they fall
        out = cut['drape'] * low * _back(a * more + turn + 1.6 * np.sin(a * 2 + turn) + tilt * 3 * (1.3 - y))
        # Cloth pulled towards the button that is closed, on both sides of it
        away = np.hypot(np.abs(x) - 0.02, (y - button) * 1.4)
        out += cut['drag'] * np.exp(-((away - 0.075) / 0.050) ** 2) * (p[:, 2] > 0) * _back(np.arctan2(y - button, np.abs(x) + 0.02) * (6 + 3 * tilt) + turn)
        # What hangs over the waistband, or gives where the body bends
        out += cut['waist'] * _near(y, 1.085 + 0.012 * np.sin(2 * a + turn), 0.034) * (0.45 if skirt else 1.0)
        # Shoulder blades and the hollow between them
        out += cut['drag'] * 1.4 * (p[:, 2] < 0) * _near(np.abs(x), 0.115, 0.035) * _near(y, 1.33, 0.085)
        return out + 0.0014 * waves(p, 1.0 + 5 * seed)
    return folds


def smooth(cut):
    """What lies on the coat follows this and not every fold"""
    return trimmed(grow(BUST, cut['off'] + 0.0045), high=1.503)


def around(shell, y, lift=0.002, steps=32):
    """A closed line around the trunk"""
    out = []
    for i in range(steps + 1):
        a, low, high = 2 * np.pi * i / steps, 0.0, 0.40
        for _ in range(14):
            m = (low + high) / 2
            if shell(np.array([[m * np.sin(a), y, m * np.cos(a)]]))[0] < 0: low = m
            else: high = m
        out.append((float((high + lift) * np.sin(a)), y, float((high + lift) * np.cos(a))))
    return out


def coat(f, cloth, team, material, cut, seed, dip=0.022, skirt=False):
    top = lambda p: 1.500 - dip * np.exp(-((p[:, 0] / 0.05) ** 2)) * (p[:, 2] > 0)
    folds = hang(cut, seed, skirt)
    trunk = grow(BUST, lambda p: cut['off'] + folds(p))
    if skirt:
        # Goes over into the skirts without a seam
        def flared(p):
            y = p[:, 1]
            cone = np.hypot(p[:, 0], p[:, 2] / 0.82) - (0.1885 + 0.10 * np.clip(1.06 - y, 0, 1) + folds(p) * 0.6)
            t = np.clip((1.15 - y) / 0.10, 0, 1)
            t = t * t * (3 - 2 * t)
            return trunk(p) * (1 - t) + cone * t
        shape = flared
    else: shape = trunk
    shell = trimmed(shape, low=0.99, high=top)
    f.sculpt(mesh(shell, (-0.31, 0.97, -0.21), (0.31, 1.53, 0.21), 900, 0.0075, ('civil coat', cut['off'], cut['drape'], seed, dip, skirt)), _dyed(cloth, relief=lambda p: folds(p) * 1.1 - 0.001), team, _trunk, material)
    return shell


def sleeves(f, cloth, team, material, cut, seed):
    f.hidden.add('arms')
    wide = cut['arm']
    for side, s in (('R', -1), ('L', 1)):
        turn, tilt = 6.28 * _odd(seed, 10 + s), 20 + 30 * _odd(seed, 13 + s)
        volume = chain([(s * 0.193, 1.418, 0, 0.060, 0.062), (s * 0.212, 1.34, 0, wide, wide * 1.04), (s * 0.240, 1.14, 0, wide * 0.86, wide * 0.92), (s * 0.249, 0.93, 0.006, wide * 0.70, wide * 0.78)])
        def crease(p, s=s, turn=turn, tilt=tilt):
            y, z = p[:, 1], p[:, 2]
            inner = np.clip(0.5 + z * 12, 0.15, 1)  # they gather in the crook, the elbow itself is smooth
            out = cut['elbow'] * _near(y, 1.145, 0.045) * inner * _back(y * 96 + tilt * z + turn)
            out += cut['elbow'] * 0.7 * _near(y, 1.33, 0.08) * _back(y * 34 - (30 + tilt) * z + s * 20 * p[:, 0] + turn)
            out += cut['wrist'] * _near(y, 0.980, 0.034) * _back(y * 150 + tilt * z + turn)
            return out + 0.0012 * waves(p * 1.3, s + 7 * seed)
        f.sculpt(mesh(trimmed(grow(volume, crease), low=0.930), (min(s * 0.11, s * 0.37), 0.90, -0.12), (max(s * 0.11, s * 0.37), 1.50, 0.12), 380, 0.0065, ('civil sleeve', side, wide, cut['drape'], seed)),
                 _dyed(cloth, relief=crease), team, _arm(side), material)


def trousers(f, color, cut, seed, low=0.105):
    f.hidden.add('legs')
    for side, s in (('R', -1), ('L', 1)):
        turn, tilt = 6.28 * _odd(seed, 20 + s), 10 + 22 * _odd(seed, 23 + s)
        def crease(p, s=s, turn=turn, tilt=tilt):
            y, x, z = p[:, 1], p[:, 0] - s * 0.105, p[:, 2]
            inside = np.clip(0.5 - s * x * 9, 0, 1)
            behind = np.clip(0.5 - z * 9, 0.1, 1)
            out = cut['knee'] * _near(y, 0.515, 0.050) * behind * _back(y * 88 - tilt * z + turn)
            out += cut['knee'] * 0.9 * _near(y, 0.865, 0.055) * inside * _back(y * 52 + 46 * x * s + turn)
            # Down the shin a fold or two, resting on the shoe
            out += cut['knee'] * 0.5 * np.clip((0.80 - y) / 0.3, 0, 1) * _back(y * 17 + 30 * z + turn)
            out += cut['ankle'] * _near(y, low + 0.055, 0.030) * (0.5 + 0.5 * _back(y * 95 + tilt * z + turn))
            # Pressed: an edge at the front and the back
            out += cut['crease'] * _near(x, 0, 0.013) * np.clip((0.90 - y) / 0.08, 0, 1)
            return out + 0.0012 * waves(p, s + 9 * seed)
        m = mesh(trimmed(grow(_leg_volume(s), lambda p: cut['leg'] + crease(p)), low=low), (min(-s * 0.03, s * 0.24), low - 0.02, -0.17), (max(-s * 0.03, s * 0.24), 1.05, 0.17), 420, 0.0080, ('civil trouser', side, low, cut['leg'], cut['knee'], seed))
        f.sculpt(m, _dyed(color, hem=max(low, 0.10), relief=crease), PLAIN, _leg(side), getattr(color, 'material', 0))
