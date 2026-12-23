"""
Tailored wool and canvas for the gunpowder and modern eras: folds where cloth bunches or is pulled, collars, pockets, boots with soles.
Depths are in metres. Folds have round backs and sharp valleys, like cloth and unlike waves.
"""
from math import pi
import numpy as np
import kit
from figure import PLAIN
import geometry
from geometry import Leather, ball, box, scale
from real import BRASS, _TORSO, _arm, _dyed, _foot_volume, _leg, _leg_volume, _strap, _trunk, sheet
from real_dress import _material
from real_medieval import _badge, _onto_front
from sculpt import both, chain, cut, ell, grow, melt, mesh, waves


def _back(t): return 2 * np.abs(np.sin(t / 2)) - 1


def _near(value, at, reach): return np.exp(-((value - at) / reach) ** 2)


BUST = melt(0.05, _TORSO, *both(lambda s: ell((s * 0.180, 1.405, 0), 0.051, 0.049, 0.061)))
THICK = 0.023
SMOOTH = cut(grow(BUST, THICK + 0.010), high=1.503)  # what lies on the coat follows this and not every fold


def folds(p):
    """A coat drawn in by a belt: it hangs over it in gathers, and is pulled from the armpits towards the buttons"""
    x, y, a = np.abs(p[:, 0]), p[:, 1], np.arctan2(p[:, 0], p[:, 2])
    low = np.clip((1.23 - y) / 0.13, 0, 1)
    turn = 2 * pi * geometry.wear(1)
    out = 0.0105 * _near(y, 1.105, 0.036) + 0.0066 * low * _back(a * (11 + geometry.WEAR % 5) + turn + 2.4 * np.sin(2 * a + 7 * y + turn))
    pull = np.arctan2(y - 1.385, np.maximum(0.215 - x, 0.01))
    out += 0.0050 * _near(x, 0.125, 0.050) * _near(y, 1.305, 0.070) * _back(pull * (11 + 6 * geometry.wear(2)) + turn + 2 * np.sin(x * 30))
    out += 0.0036 * np.clip((1.44 - y) / 0.2, 0, 1) * _back(y * (56 + 22 * geometry.wear(3)) + 5 * np.cos(a + turn) + 3 * np.sin(3 * a + 1))
    return out + 0.0025 * waves(p, 1.0)


def coat(f, cloth, team, material, name, dip=0.022):
    """The trunk of a coat. [dip]: how far it is open at the throat. Returns the volume, for what lies on it."""
    top = lambda p: 1.500 - dip * np.exp(-((p[:, 0] / 0.05) ** 2)) * (p[:, 2] > 0)
    shell = cut(grow(BUST, lambda p: THICK + folds(p)), low=0.99, high=top)
    f.sculpt(mesh(shell, (-0.31, 0.97, -0.21), (0.31, 1.53, 0.21), 1000, 0.0075, name), _dyed(cloth, relief=lambda p: folds(p) * 1.2 - 0.003), team, _trunk, material)
    return shell


def sleeves(f, cloth, team, material, wide=0.064):
    for side, s in (('R', -1), ('L', 1)):
        volume = chain([(s * 0.196, 1.415, 0, 0.062, 0.064), (s * 0.214, 1.34, 0, wide, wide * 1.02), (s * 0.240, 1.14, 0, wide * 0.84, wide * 0.88), (s * 0.249, 0.93, 0.006, wide * 0.66, wide * 0.72)])
        def crease(p, s=s):
            y, z = p[:, 1], p[:, 2]
            # In the crook of the arm, twisting down from the shoulder, and pushed up over the wrist
            turn = 2 * pi * geometry.wear(10 + s)
            inner = np.clip(0.55 + z * 12, 0.25, 1)
            return 0.0072 * _near(y, 1.140, 0.050) * inner * _back(y * 100 + 30 * z + turn) + 0.0045 * _near(y, 1.310, 0.080) * _back(y * 46 - 44 * z + turn) + 0.0036 * _near(y, 0.985, 0.032) * _back(y * 160 + 20 * z + turn) + 0.0015 * waves(p * 1.5, s + geometry.WEAR)
        f.sculpt(mesh(cut(grow(volume, crease), low=0.930), (min(s * 0.11, s * 0.37), 0.90, -0.12), (max(s * 0.11, s * 0.37), 1.50, 0.12), 400, 0.0065, ('wool sleeve', side, wide)),
                 _dyed(cloth, relief=crease), team, _arm(side), material)


def trousers(f, color, low=0.105, loose=0.013, over=None):
    """Creased at the groin and behind the knee, sagging over boots or gaiters whose upper edge is at [over]"""
    for side, s in (('R', -1), ('L', 1)):
        def crease(p, s=s):
            y, z = p[:, 1], p[:, 2]
            inside = np.clip(0.5 - s * (p[:, 0] - s * 0.105) * 9, 0, 1)
            turn = 2 * pi * geometry.wear(20 + s)
            behind = np.clip(0.55 - z * 9, 0.2, 1)
            return 0.0056 * _near(y, 0.510, 0.055) * behind * _back(y * 92 - 26 * z + turn) + 0.0058 * _near(y, 0.858, 0.058) * inside * _back(y * 60 + 55 * p[:, 0] * s + turn) + 0.0026 * _back(y * 20 + 34 * z + turn) * np.clip((0.86 - y) / 0.2, 0, 1) \
                + 0.0085 * _near(y, over + 0.035 if over else low + 0.055, 0.034) * (0.6 + 0.5 * _back(y * 110 + 18 * z + turn)) + 0.0014 * waves(p, s + geometry.WEAR)
        m = mesh(cut(grow(_leg_volume(s), lambda p: (loose + crease(p)) * (np.clip((p[:, 1] - over + 0.010) / 0.022, 0.12, 1) if over else 1)), low=low), (min(-s * 0.03, s * 0.24), low - 0.02, -0.17), (max(-s * 0.03, s * 0.24), 1.05, 0.17), 430, 0.0080, ('wool trouser', side, low, loose, over))
        f.sculpt(m, _dyed(color, hem=max(low, 0.10), relief=crease), PLAIN, _leg(side), getattr(color, 'material', 0))


def soles(f, color=(0.12, 0.10, 0.09)):
    """Thick soles and heels under whatever is on the feet"""
    for side, s in (('R', -1), ('L', 1)):
        volume = grow(cut(_foot_volume(s), high=0.012), 0.0095)
        f.sculpt(mesh(lambda p: np.maximum(volume(p), np.maximum(p[:, 1] - 0.019, -p[:, 1])), (min(s * 0.04, s * 0.20), -0.01, -0.11), (max(s * 0.04, s * 0.20), 0.04, 0.22), 90, 0.006, 'sole' + side), Leather(color), bones='shin' + side)
        f.put('shin' + side, box((s * 0.110, 0.013, -0.045), 0.074, 0.026, 0.066), Leather(color))


def collar(f, color, team=PLAIN, high=1.540, open_=0.020):
    """Folded over, its points lying on the chest"""
    neck = grow(_TORSO, 0.017)
    volume = cut(neck, low=lambda p: 1.466 + 0.020 * np.clip(-p[:, 2] / 0.06, 0, 1), high=lambda p: high - 0.040 * np.exp(-((p[:, 0] / open_) ** 2)) * (p[:, 2] > 0))
    narrow = lambda p: np.maximum(volume(p), np.hypot(p[:, 0] / 1.05, p[:, 2] + 0.012) - 0.092)
    f.sculpt(mesh(narrow, (-0.13, 1.44, -0.13), (0.13, 1.56, 0.12), 200, 0.006, ('wool collar', high, open_)), _dyed(color), team, 'torso', _material(color))
    for s in (-1, 1):
        rows = [[_onto_front(SMOOTH, s * x, y, 0.004) for x, y in row] for row in (((0.010, 1.470), (0.034, 1.482), (0.062, 1.486)), ((0.016, 1.452), (0.042, 1.462), (0.070, 1.472)), ((0.030, 1.428), (0.046, 1.438), (0.066, 1.452)))]
        f.put('torso', sheet(rows, 0.005, (0, 1.35, 0)), color, team)


def pockets(f, cloth, team=PLAIN, x=0.088, y=1.305):
    """Two on the chest, pleated, with buttoned flaps"""
    for s in (-1, 1):
        a, b = sorted((s * (x - 0.043), s * (x + 0.043)))
        _badge(f, SMOOTH, a, b, y - 0.070, y + 0.020, scale(cloth, 0.94), team, lift=0.001)
        _badge(f, SMOOTH, s * x - 0.008, s * x + 0.008, y - 0.068, y - 0.012, scale(cloth, 0.84), team, lift=0.004)
        _badge(f, SMOOTH, a - 0.003, b + 0.003, y - 0.006, y + 0.030, scale(cloth, 1.04), team, lift=0.006)
        f.put('torso', ball(_onto_front(SMOOTH, s * x, y + 0.002, 0.013), 0.0065, 0.0065, 0.005, 6, 3), BRASS)


def placket(f, cloth, team=PLAIN, buttons=5, color=BRASS):
    """The front edge with its row of buttons"""
    f.put('torso', sheet([[_onto_front(SMOOTH, x, y, 0.001) for x in (-0.004, 0.024)] for y in (1.455, 1.40, 1.34, 1.28, 1.22, 1.16, 1.10, 1.02)], 0.005, (0, 1.25, 0)), scale(cloth, 0.90), team)
    for i in range(buttons): f.put('torso', ball(_onto_front(SMOOTH, 0.010, 1.425 - 0.300 * i / max(1, buttons - 1), 0.007), 0.0078, 0.0078, 0.005, 6, 3), color)


# --- Faces: the same head seen through a bent glass

def bent(k):
    """0: as it is; 1: broad jaw and a strong nose; 2: narrow and long"""
    if not k: return lambda p: p
    wide, chin, nose = ((0.11, -0.004, 0.0060), (-0.085, 0.0095, -0.0025))[k - 1]
    def warp(p):
        q = p.copy()
        jaw = np.clip((1.640 - p[:, 1]) / 0.055, 0, 1) * np.clip((p[:, 1] - 1.50) / 0.03, 0, 1)
        q[:, 0] = p[:, 0] / (1 + wide * jaw)
        q[:, 1] = p[:, 1] + chin * np.clip((1.605 - p[:, 1]) / 0.05, 0, 1) * np.clip((p[:, 1] - 1.50) / 0.03, 0, 1)
        q[:, 2] = p[:, 2] - nose * np.exp(-((p[:, 0] / 0.016) ** 2 + ((p[:, 1] - 1.630) / 0.026) ** 2)) * (p[:, 2] > 0.05)
        return q
    return warp
