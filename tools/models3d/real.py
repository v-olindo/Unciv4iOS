"""
The realistic style: sculpted bodies, clothes that lie on them, and armour made of its actual parts. install() puts these in the place of the
functions of the same name in kit.py, armour.py, props.py and mounts.py; whatever has no counterpart here is drawn as before, on the true proportions.
Only the detailed mesh uses them: seen from afar the simple shapes do. What each piece was modelled after is in REFERENCES.md.
"""
from math import cos, pi, sin
import numpy as np
import armour
import geometry
import kit
import mounts
import props
import rigs
from figure import NATION1, NATION2, PLAIN
from geometry import Fur, Leather, Metal, Skin, add, ball, box, flat, moved, multiply, plate, ring_points, rotation, scale, skin, smooth, translation, tube
from sculpt import both, carve, chain, cut, ell, grow, melt, mesh, stack, waves

BRASS, IRON_RINGS = Metal((0.80, 0.60, 0.28)), Metal((0.44, 0.45, 0.48))


# --- Which bones a point follows

def _ease(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def _between(upper, lower, height, reach):
    """Soft joint across a limb"""
    def bones(p): return [upper] * len(p), [lower] * len(p), _ease((p[:, 1] - height) / (2 * reach) + 0.5)
    return bones


def _arm(side):
    s = -1 if side == 'R' else 1
    def bones(p):
        low, wrist = p[:, 1] < 1.24, p[:, 1] < 0.985
        first = ['fore' + side if w else 'arm' + side for w in wrist]
        second = ['hand' + side if w else 'fore' + side if l else 'torso' for l, w in zip(low, wrist)]
        inwards = _ease((s * p[:, 0] - 0.150) / 0.060) * 0.75 + 0.25
        return first, second, np.where(wrist, _ease((p[:, 1] - 0.915) / 0.060 + 0.5), np.where(low, _ease((p[:, 1] - 1.14) / 0.09 + 0.5), inwards))
    return bones


def _fist(side): return lambda p: (['hand' + side] * len(p), ['fore' + side] * len(p), _ease((0.930 - p[:, 1]) / 0.040 + 0.5))


def _leg(side):
    def bones(p):
        low = p[:, 1] < 0.70
        return ['leg' + side] * len(p), ['shin' + side if l else 'hips' for l in low], np.where(low, _ease((p[:, 1] - 0.50) / 0.12 + 0.5), 1 - 0.6 * _ease((p[:, 1] - 0.86) / 0.10))
    return bones


def _trunk(p): return ['torso'] * len(p), ['hips'] * len(p), _ease((p[:, 1] - 1.04) / 0.10 + 0.5)


def _neck(p): return ['head'] * len(p), ['torso'] * len(p), _ease((p[:, 1] - 1.505) / 0.07 + 0.5)


def _skirt(p):
    """Cloth below the belt goes along with the thighs"""
    down, aside = np.clip((0.96 - p[:, 1]) / 0.34, 0, 1), np.clip(np.abs(p[:, 0]) / 0.10, 0, 1)
    return ['hips'] * len(p), ['legR' if x < 0 else 'legL' for x in p[:, 0]], 1 - 0.72 * down ** 0.7 * aside


# --- The body

_TORSO = melt(0.045,
    stack([(0.835, -0.004, 0.100, 0.080), (0.89, -0.010, 0.158, 0.106), (0.955, -0.010, 0.166, 0.110), (1.02, -0.002, 0.150, 0.100), (1.10, 0.004, 0.136, 0.092),
           (1.20, 0.008, 0.147, 0.100), (1.30, 0.010, 0.166, 0.112), (1.38, 0.004, 0.170, 0.106), (1.435, -0.006, 0.142, 0.080), (1.475, -0.012, 0.075, 0.058)], 2.3),
    chain([(0, 1.45, -0.016, 0.060), (0, 1.52, -0.004, 0.054), (0, 1.575, 0.008, 0.053)]),
    *both(lambda s: chain([(s * 0.02, 1.535, -0.026, 0.034), (s * 0.10, 1.468, -0.020, 0.040), (s * 0.182, 1.425, -0.008, 0.044)]),
          lambda s: ell((s * 0.078, 1.338, 0.076), 0.084, 0.058, 0.044), lambda s: ell((s * 0.070, 0.905, -0.062), 0.082, 0.088, 0.072),
          lambda s: ell((s * 0.034, 1.19, 0.082), 0.036, 0.034, 0.026), lambda s: ell((s * 0.034, 1.12, 0.074), 0.036, 0.034, 0.026),
          lambda s: ell((s * 0.085, 1.33, -0.080), 0.070, 0.100, 0.040)))


def _arm_volume(s):
    return melt(0.028,
        ell((s * 0.202, 1.396, -0.002), 0.060, 0.074, 0.062),
        chain([(s * 0.208, 1.40, 0, 0.044), (s * 0.224, 1.28, 0, 0.042), (s * 0.240, 1.14, 0, 0.036), (s * 0.245, 1.06, 0.002, 0.040), (s * 0.249, 0.97, 0.006, 0.030), (s * 0.250, 0.905, 0.008, 0.023, 0.028)]),
        ell((s * 0.222, 1.280, 0.024), 0.040, 0.070, 0.036), ell((s * 0.234, 1.295, -0.026), 0.037, 0.078, 0.033),
        ell((s * 0.252, 1.085, 0.010), 0.043, 0.066, 0.045), ell((s * 0.240, 1.140, -0.020), 0.026, 0.030, 0.026))


def _hand_volume(s):
    """A fist round a shaft that runs from the back of the hand to the front"""
    fingers = []
    for i in range(4):
        z = 0.050 - 0.0185 * i
        long = (0.94, 1.0, 0.97, 0.84)[i]
        fingers.append(chain([(s * 0.266, 0.872, z, 0.0105), (s * 0.271, 0.872 - 0.042 * long, z, 0.0100), (s * 0.252, 0.872 - 0.056 * long, z, 0.0095), (s * 0.236, 0.872 - 0.036 * long, z, 0.0085)]))
    return melt(0.007, melt(0.02, chain([(s * 0.250, 0.920, 0.008, 0.022, 0.028), (s * 0.260, 0.892, 0.016, 0.017, 0.038), (s * 0.264, 0.868, 0.021, 0.013, 0.040)])),
                chain([(s * 0.250, 0.900, 0.040, 0.014), (s * 0.234, 0.876, 0.060, 0.0125), (s * 0.236, 0.846, 0.058, 0.0100)]), *fingers)


def _leg_volume(s):
    return melt(0.035,
        chain([(s * 0.092, 0.95, -0.006, 0.078, 0.088), (s * 0.100, 0.82, 0.004, 0.078, 0.084), (s * 0.107, 0.65, 0.006, 0.061, 0.066), (s * 0.110, 0.50, 0.004, 0.047, 0.050),
               (s * 0.111, 0.38, -0.010, 0.047, 0.052), (s * 0.110, 0.22, -0.010, 0.035, 0.038), (s * 0.110, 0.085, -0.014, 0.029, 0.034)]),
        ell((s * 0.104, 0.74, 0.030), 0.056, 0.150, 0.050), ell((s * 0.110, 0.500, 0.026), 0.034, 0.040, 0.030),
        ell((s * 0.092, 0.372, -0.036), 0.037, 0.086, 0.042), ell((s * 0.128, 0.388, -0.033), 0.034, 0.080, 0.040), ell((s * 0.128, 0.62, -0.020), 0.030, 0.140, 0.036))


def _foot_volume(s):
    return cut(melt(0.02, chain([(s * 0.110, 0.13, -0.014, 0.030, 0.036), (s * 0.110, 0.055, -0.010, 0.034, 0.042)]),
                    chain([(s * 0.110, 0.030, -0.042, 0.033, 0.030), (s * 0.108, 0.044, 0.030, 0.035, 0.040), (s * 0.116, 0.026, 0.105, 0.045, 0.026), (s * 0.118, 0.018, 0.158, 0.036, 0.017)])), low=0.004)


_FACE = carve(0.010, melt(0.014,
    melt(0.045, ell((0, 1.672, -0.012), 0.076, 0.086, 0.096), ell((0, 1.640, 0.020), 0.066, 0.075, 0.076), ell((0, 1.585, 0.036), 0.052, 0.050, 0.054)),
    ell((0, 1.547, 0.078), 0.021, 0.017, 0.018),
    *both(lambda s: ell((s * 0.046, 1.618, 0.066), 0.022, 0.016, 0.020), lambda s: chain([(s * 0.006, 1.667, 0.0905, 0.010), (s * 0.028, 1.671, 0.0885, 0.010), (s * 0.052, 1.664, 0.070, 0.009)])),
    chain([(0, 1.664, 0.090, 0.008), (0, 1.640, 0.102, 0.0085), (0, 1.618, 0.1135, 0.0115)]),
    *both(lambda s: ell((s * 0.0125, 1.614, 0.101), 0.0085, 0.008, 0.010)),
    ell((0, 1.5835, 0.0925), 0.022, 0.0055, 0.009), ell((0, 1.5725, 0.0900), 0.019, 0.0060, 0.009)),
    *both(lambda s: ell((s * 0.0315, 1.6470, 0.100), 0.016, 0.0080, 0.019)), ell((0, 1.5782, 0.1015), 0.022, 0.0014, 0.0065))
_HEAD = melt(0.006, _FACE, *both(lambda s: carve(0.006, ell((s * 0.080, 1.632, -0.004), 0.010, 0.031, 0.019), ell((s * 0.090, 1.634, 0.002), 0.006, 0.020, 0.011))))


def _flesh(tone):
    """Blood under the skin: warmer where it is thin, darker between muscles"""
    tone = np.array(tone)
    def color(p, n):
        y, z = p[:, 1], p[:, 2]
        warm = np.zeros(len(p))
        for center, r in ((1.10, 0.05), (0.86, 0.06), (0.50, 0.06), (0.03, 0.06)): warm += np.exp(-((y - center) / r) ** 2)
        # Shade where muscles part: under the shoulder, along the upper arm, below the breast, down the belly, behind the knee and beside the calf
        x = np.abs(p[:, 0])
        def line(d, wide): return np.exp(-(d / wide) ** 2)
        arm, leg, trunk = (x > 0.185) & (y < 1.42) & (y > 0.9), (y < 0.84) & (x < 0.20), (x < 0.185) & (y > 0.96)
        parts = arm * (line(z - 0.002, 0.007) * (y > 1.20) * (y < 1.34) * 0.9 + line(y - 1.345 + 0.5 * (x - 0.21), 0.010) * 0.6 + line(z - 0.012, 0.006) * (y > 1.0) * (y < 1.09) * 0.5)
        parts = parts + leg * (line(z + 0.012, 0.008) * (y > 0.30) * (y < 0.46) * 0.8 + line(y - 0.470, 0.008) * (z > 0.01) * 0.6 + line(y - 0.545, 0.010) * (z > 0.02) * 0.4 + line(z + 0.010, 0.010) * (y > 0.58) * 0.4)
        parts = parts + trunk * (z > 0) * (line(y - 1.287 - 0.35 * np.clip(x - 0.07, 0, 1), 0.009) * (x > 0.015) * 0.9 + line(x, 0.007) * (y < 1.38) * 0.7 + line(y - 1.155, 0.007) * (x < 0.07) * 0.5 + line(y - 1.215, 0.007) * (x < 0.07) * 0.5 + line(y - 1.432 + 0.10 * x, 0.007) * (x > 0.03) * 0.7)
        parts = parts + trunk * (z < 0) * line(x, 0.010) * 0.8
        shade = (1 + 0.05 * waves(p)) * (1 - 0.34 * np.clip(parts, 0, 1)) * (1 + 0.05 * np.clip(n[:, 1], -1, 1))
        return tone * shade[:, None] * (1 - warm[:, None] * np.array((0.02, 0.10, 0.12)))
    return color


def _complexion(tone, stubble=0.0):
    tone = np.array(tone)
    def color(p, n):
        x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        def blob(cx, cy, cz, r): return np.exp(-((x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2) / (r * r))
        red = blob(0.045, 1.612, 0.075, 0.024) * 0.7 + blob(0, 1.616, 0.112, 0.016) * 0.7 + blob(0.085, 1.632, 0, 0.03) * 0.5
        lips = np.where((np.abs(y - 1.5782) < 0.0095) & (x < 0.021) & (z > 0.085), 1.0, 0.0)
        eyes = np.clip(blob(0.0315, 1.6490, 0.085, 0.0205) * 1.15, 0, 1)
        # Shade under the brow, the nose, the cheekbones and the jaw, as painters of miniatures put it
        under = np.clip(blob(0.0, 1.604, 0.100, 0.013) * 0.5 + np.exp(-((y - 1.600) / 0.016) ** 2) * np.clip((x - 0.034) / 0.02, 0, 1) * (z > 0.01) * 0.42 + np.clip((1.566 - y) / 0.02, 0, 1) * 0.55, 0, 0.6)
        high = blob(0.0, 1.640, 0.110, 0.014) * 0.16 + blob(0.042, 1.628, 0.085, 0.017) * 0.12 + blob(0.0, 1.700, 0.085, 0.035) * 0.08
        out = tone * (1 - red[:, None] * np.array((0.0, 0.16, 0.18)))
        out = out * (1 - lips[:, None] * np.array((0.20, 0.36, 0.34))) * (1 - eyes[:, None] * np.array((0.42, 0.48, 0.47))) * (1 - under + high)[:, None]
        chin = np.clip((1.605 - y) / 0.03, 0, 1) * np.clip((z + 0.01) / 0.05, 0, 1) * (1 - lips)
        return out * (1 - stubble * chin[:, None])
    return color


def _larger(m, at, k): return type(m)((m.points - np.array(at)) * k + np.array(at), m.normals, m.triangles)


def _knuckles(tone):
    """Skin of a hand: dark between the fingers, so that it is not a ball"""
    flesh = _flesh(tone)
    def color(p, n):
        gaps = 0.5 - 0.5 * np.cos((p[:, 2] + 0.012) / (0.0185 * rigs.HAND) * 2 * pi)
        fingers = _ease((0.885 - p[:, 1]) / 0.02) * (p[:, 2] < 0.075)
        return flesh(p, n) * (1 - 0.28 * (1 - gaps) * fingers)[:, None] * (0.94 + 0.10 * np.clip(n[:, 1], -1, 1))[:, None]
    return color


def body(f, tone, chest=None, chest_team=PLAIN, shoes=None, covered=False):
    flesh, iron = _flesh(tone), covered and getattr(chest, 'material', 0) == 3
    f.dressed, f.tone = chest is not None, tone
    if covered:
        import real_medieval
        real_medieval.covered(f, chest, chest_team)
    if chest is None: f.sculpt(mesh(_TORSO, (-0.27, 0.82, -0.18), (0.27, 1.60, 0.16), 800, 0.009, 'torso'), flesh, bones=_trunk, material=1)
    else:
        # Under the clothes only the neck shows
        f.sculpt(mesh(cut(_TORSO, low=1.42), (-0.26, 1.40, -0.12), (0.26, 1.60, 0.10), 220, 0.009, 'neck'), flesh, bones=_neck, material=1)
    face(f, tone)
    for side, s in (('R', -1), ('L', 1)):
        # Under sleeves the shoulder makes room for them; long ones hide the arm
        arm = _arm_volume(s) if chest is None else grow(_arm_volume(s), lambda p: -0.013 * _ease((p[:, 1] - 1.24) / 0.06))
        if not covered: f.sculpt(mesh(arm, (min(s * 0.13, s * 0.31), 0.88, -0.09), (max(s * 0.13, s * 0.31), 1.49, 0.09), 320, 0.007, ('arm', side, chest is None)), flesh, bones=_arm(side), material=1)
        f.sculpt(_larger(mesh(_hand_volume(s), (min(s * 0.21, s * 0.30), 0.79, -0.05), (max(s * 0.21, s * 0.30), 0.95, 0.09), 240, 0.0035, 'hand' + side), (s * 0.25, 0.895, 0.015), rigs.HAND), chest if iron else _knuckles(tone), bones=_fist(side), material=3 if iron else 1)
        # Thighs a little thinner, or they come through skirts when the legs part
        if not covered: f.sculpt(mesh(grow(_leg_volume(s), lambda p: -0.014 * _ease((p[:, 1] - 0.60) / 0.10)) if chest is not None else _leg_volume(s), (min(0, s * 0.21), 0.05, -0.13), (max(0, s * 0.21), 1.06, 0.13), 380, 0.009, ('leg', side, chest is None)), flesh, bones=_leg(side), material=1)
        bones = lambda p, side=side: (['shin' + side] * len(p), ['shin' + side] * len(p), np.ones(len(p)))
        if shoes: shoe(f, side, s, shoes)
        else: f.sculpt(mesh(_foot_volume(s), (min(s * 0.05, s * 0.18), -0.01, -0.09), (max(s * 0.05, s * 0.18), 0.17, 0.20), 260, 0.006, 'foot' + side), flesh, bones='shin' + side, material=1)


def face(f, tone, stubble=0.0):
    head, skin, k = _HEAD, _complexion(tone, stubble), 0
    # Comrades who are no twins
    if True:
        import outfits
        from real_cloth import bent
        k = getattr(f, 'head_shape', outfits.CURRENT)
        warp, smooth = bent(k), _complexion(tone, (0.06, 0.0, 0.20)[k])
        head, skin = lambda p: _HEAD(warp(p)), lambda p, n: smooth(warp(p), n)
    f.sculpt(mesh(head, (-0.11, 1.50, -0.13), (0.11, 1.78, 0.15), 860, 0.0042, ('head', k)), skin, bones='head', material=1)
    for s in (-1, 1):
        f.put('head', ball((s * 0.0320, 1.6462, 0.0780), 0.0150, 0.0088, 0.0132, 8, 5), Skin((0.88, 0.85, 0.80)))
        f.put('head', ball((s * 0.0315, 1.6458, 0.0885), 0.0074, 0.0080, 0.0042, 7, 4), Skin((0.11, 0.07, 0.05)))
        brow = [(s * 0.012, 1.6690, 0.0995), (s * 0.030, 1.6745, 0.0975), (s * 0.050, 1.6690, 0.0835)]
        for a, b in zip(brow, brow[1:]): f.put('head', tube(a, b, 0.0068, 0.0056, 5), Fur(tuple(c * 0.24 for c in tone)))


def shoe(f, side, s, color):
    """Ankle boot of one piece of leather, laced over the instep"""
    volume = grow(cut(_foot_volume(s), high=0.128), 0.005)
    f.sculpt(mesh(volume, (min(s * 0.05, s * 0.19), -0.01, -0.10), (max(s * 0.05, s * 0.19), 0.17, 0.21), 200, 0.006, 'shoe' + side),
             lambda p, n: np.array(color) * (0.62 + 0.45 * np.clip(p[:, 1] / 0.05, 0, 1))[:, None], bones='shin' + side, material=getattr(color, 'material', 0) or 2)
    if getattr(color, 'material', 0) == 3: return
    for i in range(3): f.put('shin' + side, tube((s * 0.110 - 0.022, 0.082 + 0.017 * i, 0.034 - 0.012 * i), (s * 0.110 + 0.022, 0.082 + 0.017 * i, 0.034 - 0.012 * i), 0.0042, 0.0042, 4), scale(color, 0.5))


# --- Cloth. Volumes grown from the body, with folds: they gather at the belt and open towards the hem.

def _dyed(color, hem=0.0, relief=None, fold=None):
    """Worn cloth: uneven dye, dusty towards the hem"""
    made_of, color = getattr(color, 'matter', None), np.array(color)
    def paint(p, n):
        out = color * (0.90 + 0.07 * waves(p * 0.6, 3.0) + 0.05 * waves(p * 2.2, 1.0))[:, None]
        # Hollows of folds are dark and their backs pale, more than the light alone would make them: that is what says cloth from afar
        if relief: out = out * np.clip(1 + relief(p) * 30, 0.50, 1.16)[:, None]
        if fold: out = out * np.clip(1 + fold(p), 0.48, 1.18)[:, None]
        if hem:
            dust = np.clip((hem + 0.16 - p[:, 1]) / 0.16, 0, 1)[:, None] * 0.30
            out = out * (1 - dust) + color * np.array((0.62, 0.55, 0.45)) * dust
        return out
    paint.matter = made_of
    return paint


def _wrinkles(p, at, reach, depth, seed=0.0):
    """Bunched cloth near a height"""
    near = np.exp(-((p[:, 1] - at) / reach) ** 2)
    return depth * near * np.sin(np.arctan2(p[:, 0], p[:, 2]) * 13 + 14 * p[:, 1] + 1.5 * np.sin(p[:, 0] * 40 + seed))


def _gathers(p):
    """Loose cloth over the chest: folds run from the shoulders to the belt, bunch above it, and sag across"""
    a = np.arctan2(p[:, 0], p[:, 2])
    down = np.clip((1.42 - p[:, 1]) / 0.36, 0, 1)
    turn, more = 2 * pi * geometry.wear(1), 9 + geometry.WEAR % 4
    return 0.0085 * down ** 1.4 * np.sin(a * more + turn + (1.0 + geometry.wear(2)) * np.sin(2 * a + turn + 6 * p[:, 1])) + 0.0042 * np.sin(p[:, 1] * (34 + 12 * geometry.wear(3)) + 5 * np.cos(a + turn) + 2 * np.sin(a * 3)) * (0.4 + down)


def _bust(thick, low=0.98, collar=1.485, rough=0.006):
    """Cloth over the trunk"""
    def by(p): return thick + 0.004 + _gathers(p) + 0.009 * np.exp(-((p[:, 1] - 1.115) / 0.040) ** 2)
    return cut(grow(_TORSO, by), low=low, high=lambda p: collar - 0.055 * np.exp(-((p[:, 0] / 0.05) ** 2)) * (p[:, 2] > 0) - 0.02 * (np.abs(p[:, 0]) < 0.09))


def _hanging(top, low, waist, hem, depth, folds, squash=0.80, forward=0.0):
    """Cloth hanging from the belt in folds"""
    def f(p):
        t = np.clip((top - p[:, 1]) / (top - low), 0, 1.2)
        x, z = p[:, 0], (p[:, 2] - forward * t) / squash
        a = np.arctan2(x, z)
        r = waist + (hem - waist) * t ** 0.85
        # The same for all: trims along the hem are laid over these folds
        wave = np.cos(a * folds + 1.1 * np.sin(2 * a + 0.7) + 0.8 * np.sin(5 * a))
        r = r * (1 + depth * (0.18 + 0.82 * t) * (wave - 0.35))
        return np.maximum((np.hypot(x, z) / r - 1) * r * 0.72, np.maximum(p[:, 1] - top, low + 0.010 * wave * t - p[:, 1]))
    return f


def _sleeve(s, low, wide, seed=0.0):
    rows = [(s * 0.194, 1.415, 0, 0.066, 0.068), (s * 0.214, 1.34, 0, wide * 0.96, wide * 1.03), (s * 0.228, low, 0, wide, wide * 1.04)]
    if low < 1.1: rows = [(s * 0.196, 1.415, 0, 0.062, 0.064), (s * 0.214, 1.34, 0, wide, wide * 1.02), (s * 0.240, 1.14, 0, wide * 0.82, wide * 0.86), (s * 0.249, low, 0.006, wide * 0.66, wide * 0.72)]
    volume = chain(rows)
    return cut(grow(volume, lambda p: 0.0045 * np.sin(p[:, 1] * (50 + 20 * geometry.wear(4)) + 9 * np.sin(p[:, 2] * 24 + seed + 6 * geometry.wear(5)) + p[:, 0] * 30) + 0.003 * waves(p * 1.5, seed)), low=low)


def _creases_of(s):
    """Across a short sleeve, slanting from the armpit"""
    return lambda p: 0.24 * np.sin(p[:, 1] * 78 + s * p[:, 0] * 46 + 2.2 * np.sin(p[:, 2] * 22 + s)) - 0.22 * np.clip((s * p[:, 0] - 0.0) / -0.2, 0, 1) - 0.16 * np.exp(-((p[:, 1] - 1.40) / 0.03) ** 2)


def _skirt_mesh(f, color, team, top, length, waist, hem, folds, depth, triangles, squash=0.80, border=None):
    """[border]: (height, colour, team) of a band along the hem"""
    low = top - length
    m = mesh(_hanging(top, low, waist, hem, depth, folds, squash), (-hem * 1.3, low - 0.03, -hem * 1.2), (hem * 1.3, top + 0.02, hem * 1.2), triangles, 0.0085, ('skirt', top, length, waist, hem, folds, depth, squash))
    if border:
        from real_dress import split
        wide, trim, trim_team = border
        band, m = split(m, lambda p: p[:, 1] - low - wide)
        f.sculpt(band, trim, trim_team, _skirt, getattr(trim, 'material', 0))
    def fold(p):
        """The same wave as in [_hanging]"""
        a, t = np.arctan2(p[:, 0], p[:, 2] / squash), np.clip((top - p[:, 1]) / (top - low), 0, 1)
        return 0.34 * (0.35 + 0.65 * t) * (np.cos(a * folds + 1.1 * np.sin(2 * a + 0.7) + 0.8 * np.sin(5 * a)) - 0.25) - 0.20 * np.exp(-((top - p[:, 1]) / 0.05) ** 2)
    f.sculpt(m, _dyed(color, hem=low, fold=fold), team, _skirt, getattr(color, 'material', 0))


def outside(f):
    """How far from the skin the next thing over the trunk lies"""
    return (0.048 if f.armoured else 0.040 if f.dressed else 0.008) + (0.034 if f.wrapped else 0)


def upper(f, color, team=PLAIN):
    """Loose cloth over the chest, or what shows of it round the armour worn over it"""
    f.dressed = True
    def draw():
        material = getattr(color, 'material', 0)
        if f.armoured: f.sculpt(mesh(cut(grow(_TORSO, 0.012), low=1.36, high=lambda p: 1.492 - 0.045 * np.exp(-((p[:, 0] / 0.05) ** 2)) * (p[:, 2] > 0)), (-0.28, 1.34, -0.17), (0.28, 1.52, 0.16), 220, 0.009, 'collar'), color, team, 'torso', material)
        else: f.sculpt(mesh(_bust(0.016), (-0.30, 0.96, -0.20), (0.30, 1.52, 0.18), 760, 0.009, 'bust'), _dyed(color, relief=_gathers), team, _trunk, material)
    f.later(0, draw)


def tunic(f, color, length=0.42, team=PLAIN, trim=None, trim_team=PLAIN):
    upper(f, color, team)
    _skirt_mesh(f, color, team, 1.045, length, 0.176, 0.236, 11, 0.085, 620, border=(0.045, trim, trim_team) if trim else None)
    for side, s in (('R', -1), ('L', 1)):
        f.sculpt(mesh(_sleeve(s, 1.225, 0.063, s), (min(s * 0.12, s * 0.32), 1.20, -0.10), (max(s * 0.12, s * 0.32), 1.50, 0.10), 300, 0.007, 'sleeve' + side), _dyed(color, fold=_creases_of(s)), team, _arm(side), getattr(color, 'material', 0))


def kilt(f, color, length=0.40, flare=0.20, team=PLAIN):
    _skirt_mesh(f, color, team, 1.05, length, 0.170, max(0.230, flare * 1.08), 12, 0.080, 620)


def trousers(f, color, low=0.105):
    for side, s in (('R', -1), ('L', 1)):
        def loose(p):
            turn = 2 * pi * geometry.wear(20 + s)
            y, z = p[:, 1], p[:, 2]
            # Long folds down the leg; across it only behind the knee and where it is gathered at the ankle
            sag = 0.0030 * np.sin(y * 15 + 26 * z + 20 * p[:, 0] + turn) + 0.0050 * np.exp(-((y - 0.50) / 0.055) ** 2) * np.clip(0.5 - 8 * z, 0.1, 1) * np.sin(y * 85 - 20 * z + turn) + 0.0050 * np.exp(-((y - 0.17) / 0.05) ** 2) * np.sin(y * 95 + 16 * z + turn)
            return 0.013 + sag + 0.014 * np.exp(-((p[:, 1] - 0.17) / 0.07) ** 2)
        m = mesh(cut(grow(_leg_volume(s), loose), low=low), (min(-s * 0.02, s * 0.23), 0.08, -0.16), (max(-s * 0.02, s * 0.23), 1.05, 0.16), 420, 0.009, ('trouser', side, low))
        f.sculpt(m, _dyed(color, hem=0.10, fold=lambda p: 0.20 * np.sin(p[:, 1] * 15 + 26 * p[:, 2] + 20 * p[:, 0] + 2) + 0.26 * np.exp(-((p[:, 1] - 0.49) / 0.06) ** 2) * np.sin(p[:, 1] * 80 - 20 * p[:, 2]) + 0.24 * np.exp(-((p[:, 1] - 0.17) / 0.06) ** 2) * np.sin(p[:, 1] * 95 + 16 * p[:, 2])), PLAIN, _leg(side), getattr(color, 'material', 0))


def belt(f, color, team=PLAIN, out=0.0):
    f.later(1, lambda: _belt(f, color, team, out + getattr(f, 'belt_out', 0.022 if f.armoured else 0.0)))


def _belt(f, color, team, out):
    rows = [[((0.184 + out) * k * sin(a), y, (0.184 + out) * k * 0.755 * cos(a)) for a in (2 * pi * i / 28 for i in range(28))] for y, k in ((1.016, 0.985), (1.018, 1.045), (1.040, 1.055), (1.062, 1.045), (1.064, 0.985))]
    f.put('hips', smooth(skin(rows, caps=False)), color, team)
    f.put('hips', box((0.0, 1.040, 0.148 + out * 0.8), 0.050, 0.052, 0.010), BRASS)
    f.put('hips', box((0.0, 1.040, 0.152 + out * 0.8), 0.030, 0.032, 0.008), scale(color, 0.6), team)
    # The end of the strap hangs down
    f.put('hips', moved(box((0.036, 0.965, 0.146 + out), 0.026, 0.130, 0.008), rotation(0, 0, 3)), scale(color, 0.92), team)


def _facing(solid, center):
    """Turns the triangles of a closed or bent shape away from a point inside"""
    out = []
    for t in solid:
        n, at = t[0][1], [sum(p[k] for p, _ in t) / 3 - center[k] for k in range(3)]
        out.append(t if sum(a * b for a, b in zip(n, at)) >= 0 else flat(t[0][0], t[2][0], t[1][0]))
    return out


def _as_mesh(solid):
    """Triangles of geometry.py for [Figure.sculpt], which can paint them point by point"""
    from sculpt import Mesh
    return Mesh(np.array([p for t in solid for p, _ in t], float), np.array([n for t in solid for _, n in t], float), np.arange(len(solid) * 3).reshape(-1, 3))


def cloak(f, color, team=PLAIN, length=0.80):
    """Nobody wears two: the last one counts"""
    f.cloaks = mine = getattr(f, 'cloaks', 0) + 1
    f.later(2, lambda: _cloak(f, color, team, length, (0.010 if f.armoured else 0.0) + (0.054 if f.wrapped else 0.0)) if mine == f.cloaks else None)


def _cloak(f, color, team, length, out):
    """Heavy wool pinned on the right shoulder, falling down the back in deep folds"""
    low, rows = 1.50 - length, []
    for k in range(7):
        d = k / 6
        row = []
        for i in range(33):
            b = (i / 32 * 2 - 1) * (1.72 - 0.16 * d)
            fold = cos(b * 8 + 1.3 * sin(3 * b)) * (0.75 + 0.25 * cos(3 * b + 1))
            r = (0.194 + out + 0.075 * d) * (1 + (0.022 + 0.085 * d) * fold)
            row.append((r * sin(b) * (1.10 - 0.12 * (1 - d)), 1.435 - (1.435 - low) * d + 0.012 * d * fold - 0.030 * (1 - d) * abs(b), -0.012 - 0.050 * d - 0.80 * r * cos(b)))
        rows.append(row)
    def fold(p):
        b, d = np.arctan2(p[:, 0], -(p[:, 2] + 0.03)), np.clip((1.435 - p[:, 1]) / (1.435 - low), 0, 1)
        return (0.16 + 0.24 * d) * (np.cos(b * 8 + 1.3 * np.sin(3 * b)) * (0.75 + 0.25 * np.cos(3 * b + 1)) - 0.2)
    f.sculpt(_as_mesh(smooth(_facing(skin(rows, None, False), (0, 1.1, 0.0)))), _dyed(color, hem=low, fold=fold), team, 'torso', getattr(color, 'material', 0))
    collar = cut(grow(melt(0.06, _TORSO, *both(lambda s: ell((s * 0.19, 1.395, 0), 0.062, 0.066, 0.066))), lambda p: 0.030 + out + 0.008 * np.sin(p[:, 1] * 95 + p[:, 0] * 16 * np.sign(p[:, 2]) + 3 * np.sin(p[:, 0] * 14))),
                 low=lambda p: 1.372 + 0.05 * (p[:, 2] > 0) * np.clip(p[:, 2] / 0.08, 0, 1) - 0.30 * np.abs(p[:, 0] + 0.03) * (p[:, 2] < 0.05), high=lambda p: 1.515 + (0.9 * max(out - 0.030, 0)) - 0.25 * np.clip(p[:, 2], 0, 1))
    f.sculpt(mesh(collar, (-0.33, 1.28, -0.23), (0.33, 1.58, 0.22), 480, 0.0085, ('cloak collar', out)), _dyed(color), team, 'torso', getattr(color, 'material', 0))
    f.put('torso', moved(plate(ring_points(0.024, 0.024, 10), 0.008, 0.010), multiply(translation((-0.105, 1.432, 0.134 + out)), rotation(-28, -14, 0))), BRASS)


# --- Hair

def _hair(f, volume, color, triangles, name, strands=110, bones='head'):
    color = np.array(color)
    def lock(p):
        a = np.arctan2(p[:, 0], p[:, 2] - 0.02)
        return 0.0035 * np.sin(a * 21 + 26 * p[:, 1] + 1.5 * np.sin(p[:, 1] * 40)) + 0.0025 * np.sin(a * 47 + 9)
    m = mesh(grow(volume, lock), (-0.19, 1.30, -0.22), (0.19, 1.80, 0.17), triangles, 0.0055, name)
    f.sculpt(m, lambda p, n: color * (0.88 + 60 * lock(p) + 0.10 * waves(p * 3))[:, None], bones=bones, material=4)


_CAP = carve(0.012, ell((0, 1.684, -0.018), 0.086, 0.090, 0.101), ell((0, 1.606, 0.095), 0.074, 0.084, 0.075), *both(lambda s: ell((s * 0.098, 1.615, 0.006), 0.022, 0.042, 0.030)))


def short_hair(f, color):
    # Down over the temples to the ears
    sides = both(lambda s: carve(0.008, ell((s * 0.052, 1.668, -0.022), 0.036, 0.052, 0.074), ell((s * 0.092, 1.618, 0.006), 0.022, 0.034, 0.026)))
    _hair(f, melt(0.02, _CAP, cut(ell((0, 1.625, -0.050), 0.076, 0.060, 0.062), low=1.578), *sides), color, 420, 'short hair')


def cropped_hair(f, color=kit.BLACK): short_hair(f, color)


def wild_hair(f, color):
    """Long hair swept back over the shoulders, and the drooping moustache of the Gauls"""
    volume = melt(0.03, _CAP, chain([(0, 1.66, -0.070, 0.080, 0.045), (0, 1.56, -0.088, 0.088, 0.036), (0, 1.45, -0.112, 0.098, 0.026), (0, 1.39, -0.128, 0.080, 0.012)]),
                  *both(lambda s: chain([(s * 0.078, 1.68, 0.0, 0.020), (s * 0.090, 1.60, -0.012, 0.022), (s * 0.096, 1.50, -0.020, 0.018), (s * 0.090, 1.43, -0.006, 0.008)])))
    _hair(f, volume, color, 900, 'wild hair', bones=_neck)
    moustache(f, color)


def moustache(f, color):
    volume = melt(0.006, *both(lambda s: chain([(s * 0.003, 1.5945, 0.104, 0.0085), (s * 0.018, 1.591, 0.100, 0.0085), (s * 0.034, 1.574, 0.087, 0.0070), (s * 0.038, 1.545, 0.080, 0.0035)])))
    f.sculpt(mesh(volume, (-0.06, 1.53, 0.06), (0.06, 1.61, 0.13), 180, 0.004, 'moustache'), color, bones='head', material=4)


def beard(f, color):
    volume = carve(0.008, melt(0.02, ell((0, 1.560, 0.052), 0.060, 0.050, 0.050), ell((0, 1.528, 0.072), 0.036, 0.044, 0.032)), ell((0, 1.590, 0.108), 0.022, 0.015, 0.022), ell((0, 1.65, 0.06), 0.08, 0.042, 0.08))
    _hair(f, melt(0.01, volume, *both(lambda s: chain([(s * 0.003, 1.5945, 0.102, 0.008), (s * 0.026, 1.584, 0.094, 0.008), (s * 0.044, 1.562, 0.074, 0.010)]))), color, 420, 'beard')


def wool_hood(f, color=(0.44, 0.38, 0.30)):
    """Hood with a shoulder cape, its peak falling back"""
    volume = melt(0.04, carve(0.012, melt(0.05, ell((0, 1.680, -0.022), 0.102, 0.109, 0.119), chain([(0, 1.70, -0.08, 0.050), (0, 1.715, -0.130, 0.032), (0, 1.690, -0.180, 0.013)])), ell((0, 1.605, 0.115), 0.062, 0.092, 0.085)),
                  chain([(0, 1.60, -0.025, 0.094, 0.090), (0, 1.52, -0.018, 0.094, 0.088)]),
                  cut(grow(_TORSO, lambda p: 0.044 + 0.007 * np.sin(np.arctan2(p[:, 0], p[:, 2]) * 12 + 9 * p[:, 1])), low=lambda p: 1.385 + 0.012 * np.sin(np.arctan2(p[:, 0], p[:, 2]) * 12), high=1.52),
                  *both(lambda s: cut(ell((s * 0.19, 1.40, 0), 0.088, 0.092, 0.092), low=1.372)))
    volume = grow(carve(0.012, volume, ell((0, 1.608, 0.120), 0.058, 0.088, 0.095), ell((0, 1.625, 0.01), 0.074, 0.105, 0.083)), lambda p: 0.004 * waves(p * 1.6, 5.0))
    f.sculpt(mesh(volume, (-0.32, 1.35, -0.22), (0.32, 1.85, 0.19), 900, 0.008, 'hood'), _dyed(color), PLAIN,
             lambda p: (['head'] * len(p), ['torso'] * len(p), _ease((p[:, 1] - 1.52) / 0.09 + 0.5)))


# --- Things made of sheet: rows of points with an edge that shows its thickness

def sheet(rows, thick, out=None, back=False):
    """A bent plate. [rows]: points of its outer face, ordered so that right-hand rule from along the row to the next row points outwards or not: both sides are drawn."""
    rows = [[np.array(p, float) for p in row] for row in rows]
    grid = np.array(rows)
    du, dv = np.gradient(grid, axis=1), np.gradient(grid, axis=0)
    n = np.cross(du, dv)
    n /= np.maximum(np.linalg.norm(n, axis=2), 1e-9)[..., None]
    if out is not None and np.sum(n * (grid - np.array(out))) < 0: n = -n
    inner = grid - n * thick
    solid, middle = [], tuple(grid.reshape(-1, 3).mean(axis=0))
    J, I = grid.shape[:2]
    def corner(g, m, j, i): return tuple(g[j, i]), tuple(m[j, i])
    for j in range(J - 1):
        for i in range(I - 1):
            a, b, c, d = (corner(grid, n, *q) for q in ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)))
            tri = [(a, b, c), (a, c, d)]
            face = np.cross(np.array(b[0]) - a[0], np.array(c[0]) - a[0])
            if face @ n[j, i] < 0: tri = [tuple(reversed(t)) for t in tri]
            solid += tri
    edge = [(0, i) for i in range(I)] + [(j, I - 1) for j in range(1, J)] + [(J - 1, i) for i in range(I - 2, -1, -1)] + [(j, 0) for j in range(J - 2, 0, -1)]
    for q, r in zip(edge, edge[1:] + edge[:1]):
        a, b, c, d = tuple(grid[q]), tuple(grid[r]), tuple(inner[r]), tuple(inner[q])
        # Away from the next row in
        near = [tuple(grid[min(max(j, 1), J - 2) if J > 2 else j, min(max(i, 1), I - 2) if I > 2 else i]) for j, i in (q, r)]
        if near == [a, b]: near = [middle, middle]
        solid += _facing([flat(a, b, c), flat(a, c, d)], geometry.lerp(*near, 0.5))
    if back: solid += [tuple((tuple(np.array(p) - np.array(m) * thick), tuple(-k for k in m)) for p, m in reversed(tri)) for tri in solid[:2 * (I - 1) * (J - 1)]]
    return solid


def _round_trunk(y, out, a, squash=1.0):
    """Point around the trunk at an angle from the front"""
    rows = _ROWS
    z, wide, deep = (np.interp(y, rows[:, 0], rows[:, i]) for i in (1, 2, 3))
    return ((wide + out) * sin(a), y, z + (deep + out) * squash * cos(a))


from sculpt import _dense
_ROWS = _dense([(0.89, -0.010, 0.158, 0.106), (0.955, -0.010, 0.166, 0.112), (1.02, -0.002, 0.152, 0.108), (1.10, 0.004, 0.150, 0.108), (1.20, 0.008, 0.156, 0.114), (1.30, 0.010, 0.170, 0.126), (1.38, 0.004, 0.176, 0.122), (1.44, -0.004, 0.150, 0.094)])


def segmented_plate(f, color):
    """Lorica segmentata: overlapping girth hoops tied in front, collar plates with hinges, four lames over each shoulder"""
    steps = [i / 26 * 2 * pi for i in range(27)]
    for i in range(6):
        low, high = 1.012 + 0.050 * i, 1.012 + 0.050 * i + 0.060
        rows = [[_round_trunk(y, o, a) for a in steps] for y, o in ((high, 0.020), (low + 0.020, 0.0262), (low, 0.0285), (low, 0.019))]
        f.put('torso', sheet(rows, 0.001, (0, low, 0))[:26 * 6], scale(color, 0.94 + 0.03 * (i % 2)))
        for s in (-1, 1): f.put('torso', moved(box((0, 0, 0), 0.046, 0.016, 0.006), multiply(translation(_round_trunk(low + 0.026, 0.0275, s * 0.24)), rotation(0, s * 12, 0))), BRASS)
        f.put('torso', ball(_round_trunk(low + 0.026, 0.031, 0), 0.008, 0.006, 0.004, 5, 3), kit.LEATHER)
    # Breast and back plates
    for front in (1, -1):
        for s in (-1, 1):
            rows = []
            for y in (1.335, 1.375, 1.415, 1.448):
                turn = [(0.03 + 0.21 * k) * s for k in range(6)]
                rows.append([_round_trunk(y, 0.026, a if front > 0 else pi - a) for a in turn])
            f.put('torso', sheet(rows, 0.004, (0, 1.40, 0)), color)
    # Shoulder guards: an arc from the breast over the shoulder to the back
    for side, s in (('R', -1), ('L', 1)):
        def lame(x0, x1, y0, y1, reach, r):
            rows = []
            for k in range(4):
                t = k / 3
                x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + 0.006 * sin(pi * t)
                rows.append([(s * (x + 0.010 * (1 - cos(b))), y - r * 0.92 * (1 - cos(b)), r * 1.05 * sin(b) - 0.004) for b in (reach * (i / 11 * 2 - 1) for i in range(12))])
            return sheet(rows, 0.0045, (s * 0.12, 1.30, 0))
        f.put('torso', lame(0.088, 0.152, 1.512, 1.505, 1.60, 0.120), color)
        f.put('torso', lame(0.142, 0.214, 1.508, 1.486, 1.55, 0.120), scale(color, 0.96))
        for i in range(3):
            f.put('arm' + side, lame(0.198 + 0.020 * i, 0.262 + 0.012 * i, 1.496 - 0.036 * i, 1.440 - 0.044 * i, 1.12 - 0.04 * i, 0.108 - 0.004 * i), scale(color, (0.92, 0.98)[i % 2]))
        for z in (-1, 1):
            # Hinges and rosettes
            for x, y in ((0.118, 1.496), (0.174, 1.484)): f.put('torso', moved(box((s * x, y, z * 0.066), 0.020, 0.006, 0.040), IDENT), BRASS)
            f.put('torso', ball((s * 0.128, 1.462, z * 0.102), 0.012, 0.012, 0.010, 8, 4), BRASS)
    # The scarf that keeps the plates off the neck
    wool = (0.46, 0.13, 0.10)
    volume = melt(0.012, cut(grow(_TORSO, lambda p: 0.018 + 0.006 * np.sin(p[:, 1] * 230 + 2.5 * np.sin(np.arctan2(p[:, 0], p[:, 2]) * 2 + 1))), low=1.462, high=lambda p: 1.522 - 0.022 * (p[:, 2] > 0.02)),
                  chain([(0.0, 1.470, 0.066, 0.018), (0.004, 1.435, 0.108, 0.018), (0.012, 1.395, 0.134, 0.010)]))
    f.sculpt(mesh(volume, (-0.16, 1.37, -0.13), (0.16, 1.55, 0.17), 460, 0.006, 'focale'), _dyed(wool), bones='torso')


IDENT = ((1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0))


def apron(f, strips=5, color=kit.LEATHER, length=0.27):
    """Cingulum: studded straps hanging from the belt"""
    for i in range(strips):
        x = (i - (strips - 1) / 2) * 0.032
        top, z = 1.020, 0.142 - 0.8 * x * x
        for bone, y0, y1 in (('hips', top, top - length),):
            f.put(bone, box((x, (y0 + y1) / 2, z + 0.028), 0.026, y0 - y1, 0.006), color)
            for j in range(6): f.put(bone, ball((x, y0 - 0.026 - j * (length - 0.04) / 5, z + 0.032), 0.0078, 0.0078, 0.0045, 6, 3), Metal((0.70, 0.69, 0.66)))
            f.put(bone, plate([(x - 0.012, y1 - 0.030), (x, y1 - 0.042), (x + 0.012, y1 - 0.030), (x + 0.012, y1), (x - 0.012, y1)], 0.006), BRASS) if False else None
            f.put(bone, moved(plate([(-0.012, -0.034), (0.0, -0.046), (0.012, -0.034), (0.013, 0), (-0.013, 0)], 0.006), translation((x, y1, z + 0.028))), BRASS)


def gallic_helmet(f, color=kit.BRONZE):
    """Imperial Gallic helmet: bowl, brow guard, sloping neck guard, hinged cheek pieces that follow the jaw, brass edging"""
    bowl = cut(grow(ell((0, 1.688, -0.010), 0.096, 0.098, 0.112), lambda p: 0.0022 * np.cos(np.clip((p[:, 1] - 1.70) / 0.012, -3.1, 3.1)) * (p[:, 2] > 0.02)), low=1.664)
    f.sculpt(mesh(bowl, (-0.12, 1.65, -0.14), (0.12, 1.81, 0.12), 460, 0.006, 'gallic bowl'), color, bones='head', material=3)
    def around(y, wide, deep, angles, z=-0.010): return [(wide * sin(a), y, z + deep * cos(a)) for a in angles]
    def flared(y, wide, deep):
        out = []
        for a in back:
            k = max(0.0, cos((a - pi) * 1.06)) ** 0.45
            out.append(((0.098 + (wide - 0.098) * k) * sin(a), y + 0.022 * (1 - k), -0.010 + (0.114 + (deep - 0.114) * k) * cos(a)))
        return out
    full = [i / 24 * 2 * pi for i in range(25)]
    f.put('head', sheet([around(1.686, 0.099, 0.115, full), around(1.672, 0.1005, 0.1165, full), around(1.658, 0.099, 0.115, full)], 0.003, (0, 1.67, 0)), BRASS)
    brow = [-1.35 + 2.7 * i / 14 for i in range(15)]
    f.put('head', sheet([around(1.706, 0.098, 0.114, brow), around(1.702, 0.108, 0.130, brow), around(1.696, 0.111, 0.134, brow)], 0.004, (0, 1.60, 0)), color)
    back = [pi - 1.45 + 2.9 * i / 14 for i in range(15)]
    f.put('head', sheet([around(1.668, 0.097, 0.113, back), around(1.630, 0.098, 0.114, back), flared(1.606, 0.108, 0.128), flared(1.592, 0.130, 0.160), flared(1.584, 0.150, 0.186)], 0.0035, (0, 1.70, -0.01)), color)
    f.put('head', sheet([flared(1.5865, 0.1475, 0.183), flared(1.5835, 0.1530, 0.190)], 0.004, (0, 1.70, -0.01)), BRASS)
    for s in (-1, 1):
        # Cheek piece: outline in (forwards, up), bent round the jaw
        def on_jaw(z, y): return (s * (0.088 - 0.9 * max(0, z - 0.012) ** 1.55 * 5.2 - 0.16 * max(0, 1.60 - y)), y, z)
        front, rear = [(0.040, 1.664), (0.050, 1.640), (0.036, 1.618), (0.056, 1.596), (0.066, 1.570), (0.056, 1.545)], [(-0.030, 1.664), (-0.030, 1.640), (-0.028, 1.612), (-0.020, 1.585), (0.0, 1.558), (0.030, 1.538)]
        rows = [[on_jaw(r[0] + (a[0] - r[0]) * k / 5, r[1] + (a[1] - r[1]) * k / 5) for k in range(6)] for a, r in zip(front, rear)]
        f.put('head', sheet(rows, 0.0035, (0, 1.60, 0)), color)
        edge = [row[-1] for row in rows] + [p for p in reversed(rows[-1][:-1])] + [row[0] for row in reversed(rows[:-1])]
        for a, b in zip(edge, edge[1:]): f.put('head', tube(a, b, 0.0036, 0.0036, 4, caps=False), BRASS)
        f.put('head', ball(on_jaw(0.012, 1.630), 0.008, 0.008, 0.008, 6, 3), BRASS)
        f.put('head', ball((s * 0.101, 1.690, 0.020), 0.008, 0.012, 0.012, 7, 4), BRASS)


def _crest(f, color, team, across=False, height=0.10, low=1.79):
    """Horsehair set in a wooden box on the crown"""
    def spine(a, r): return (r * 1.10 * cos(a), r * sin(a))
    def f0(p):
        q = p if not across else p[:, ::-1]
        z, y = q[:, 2] + 0.010, q[:, 1] - (low - 0.102)
        a, r = np.arctan2(y, z), np.hypot(z / 1.12, y)
        inner, outer = 0.112, 0.112 + height * (0.72 + 0.25 * np.sin(np.clip(a, 0, pi))) + 0.0045 * np.sin(a * 46) + 0.003 * np.sin(a * 91 + 60 * q[:, 0])
        thick = 0.014 + 0.012 * np.clip((r - inner) / height, 0, 1) + 0.0022 * np.sin(a * 46 + 2)
        d = np.maximum(np.maximum(r - outer, inner - r), np.abs(q[:, 0]) - thick)
        return np.maximum(d, (np.maximum(0.42 - a, a - 2.95) * r)) * 0.85
    reach = 0.30
    m = mesh(f0, (-reach, low - 0.10, -reach) if across else (-0.04, low - 0.09, -reach), (reach, low + 0.20, reach) if across else (0.04, low + 0.20, reach), 560, 0.0052, ('crest', across, height, low))
    f.sculpt(m, lambda p, n: np.array(color) * (0.86 + 0.16 * np.sin(np.arctan2(p[:, 1] - low + 0.10, p[:, 2]) * 46) + 1.2 * (p[:, 1] - low))[:, None], team, 'head', 4)
    turn = 90 if across else 0
    arc = [(sin(b) * 0.128, cos(b) * 0.113) for b in (-1.15 + 2.30 * i / 9 for i in range(10))]
    for (z0, y0), (z1, y1) in zip(arc, arc[1:]): f.put('head', moved(tube((0, low - 0.102 + y0, z0 - 0.01), (0, low - 0.102 + y1, z1 - 0.01), 0.0085, 0.0085, 4, caps=False), rotation(0, turn, 0)), kit.DARK_WOOD)


# --- In the hands

def _painted(f, bone, at, bend, outline, color, team, lift=0.007, fan=None):
    """A painted shape lying on a curved board. [bend]: (x, y) to z."""
    cx, cy = fan or (sum(p[0] for p in outline) / len(outline), sum(p[1] for p in outline) / len(outline))
    solid = []
    for a, b in zip(outline, outline[1:] + outline[:1]):
        tri = [(x, y, bend(x, y) + lift) for x, y in (a, b, (cx, cy))]
        t = flat(*tri)
        if t[0][1][2] < 0: t = flat(tri[1], tri[0], tri[2])
        solid.append(t)
    f.hold(bone, solid, color, team, at)


def scutum(f):
    """Curved board of glued strips, painted with eagle's wings and thunderbolts, brass binding, iron boss"""
    at = kit._on_left_arm(-0.07)
    wide, high = 0.280, 0.470
    def bend(x, y): return 0.060 - 1.35 * x * x
    xs, ys = [wide * (i / 10 * 2 - 1) for i in range(11)], [high * (j / 6 * 2 - 1) for j in range(7)]
    f.hold('foreL', sheet([[(x, y, bend(x, y)) for x in xs] for y in ys], 0.010, (0, 0, -5)), scale(kit.WHITE, 0.86), NATION1, at)
    f.hold('foreL', _facing(skin([[(x, y, bend(x, y) - 0.012) for x in xs] for y in (ys[0], ys[-1])], None, False), (0, 0, 5)), kit.WOOD, at=at)
    _behind(f, at, wide * 0.55, high, bend(0, 0) - 0.030)
    border = [(x, ys[0]) for x in xs] + [(xs[-1], y) for y in ys[1:]] + [(x, ys[-1]) for x in xs[-2::-1]] + [(xs[0], y) for y in ys[-2:0:-1]]
    for a, b in zip(border, border[1:] + border[:1]): f.hold('foreL', tube((*a, bend(*a) - 0.004), (*b, bend(*b) - 0.004), 0.0095, 0.0095, 5, caps=False), BRASS, at=at)
    paint = scale(kit.WHITE, 0.92)
    for s in (-1, 1):
        for t in (-1, 1):
            # Feathers fan out from the boss
            for i in range(6):
                a, length = 0.20 + 0.155 * i, 0.235 - 0.022 * i
                c, d = cos(a), sin(a)
                x0, y0 = 0.050 * c, 0.055 + 0.030 * i
                tip = (x0 + length * c, y0 + length * d * 0.62)
                nx, ny = -d * 0.017, c * 0.017
                _painted(f, 'foreL', at, bend, [(s * x, t * y) for x, y in ((x0 - nx, y0 - ny), (tip[0] - nx * 0.8, tip[1] - ny * 0.8), (tip[0] + 0.014 * c, tip[1] + 0.014 * d), (tip[0] + nx * 0.8, tip[1] + ny * 0.8), (x0 + nx, y0 + ny))], scale(paint, 1.0 - 0.07 * (i % 2)), NATION2)
            # Thunderbolt towards the corner
            bolt = [(0.060, 0.255), (0.130, 0.335), (0.108, 0.352), (0.196, 0.440)]
            for (x0, y0), (x1, y1) in zip(bolt, bolt[1:]):
                nx, ny = (y1 - y0), -(x1 - x0)
                k = 0.0075 / (nx * nx + ny * ny) ** 0.5
                nx, ny = nx * k, ny * k
                _painted(f, 'foreL', at, bend, [(s * x, t * y) for x, y in ((x0 - nx, y0 - ny), (x1 - nx, y1 - ny), (x1 + nx, y1 + ny), (x0 + nx, y0 + ny))], paint, NATION2, 0.008)
            _painted(f, 'foreL', at, bend, [(s * x, t * y) for x, y in ((0.180, 0.452), (0.226, 0.468), (0.214, 0.420))], paint, NATION2, 0.008)
    for t in (-1, 1): _painted(f, 'foreL', at, bend, [(-0.013, t * 0.07), (0.013, t * 0.07), (0.007, t * 0.44), (0, t * 0.47), (-0.007, t * 0.44)], paint, NATION2, 0.009)
    iron = armour.STEEL
    f.hold('foreL', sheet([[(x, y, bend(x, y) + 0.010) for x in (-0.085, -0.03, 0.03, 0.085)] for y in (-0.095, 0, 0.095)], 0.005, (0, 0, -5)), scale(iron, 0.9), at=at)
    dome = [[(0.062 * cos(b) * cos(a), 0.062 * cos(b) * sin(a), 0.068 + 0.046 * sin(b)) for a in (2 * pi * i / 16 for i in range(16))] for b in (0, 0.35, 0.75, 1.15, 1.5)]
    f.hold('foreL', smooth(skin(dome)), iron, at=at)
    for x in (-0.07, 0.07):
        for y in (-0.08, 0.08): f.hold('foreL', ball((x, y, bend(x, y) + 0.013), 0.007, 0.007, 0.005, 6, 3), BRASS, at=at)


def straight_sword(f, blade=Metal((0.80, 0.78, 0.76)), lean=(24, -30, 14), length=0.56):
    """Blade with a ridge and a tapering point, turned wooden guard and pommel, ribbed bone grip"""
    at = kit._in_right_hand(lean)
    if length < 0.5: length += 0.06
    wide = 0.027
    rows = [(0.055, wide), (0.12, wide * 0.97), (length * 0.55, wide * 0.90), (length * 0.86, wide * 0.96), (length + 0.07, 0.001)]
    solid = []
    for (y0, w0), (y1, w1) in zip(rows, rows[1:]):
        for s in (-1, 1):
            for z in (-1, 1):
                p = [(0, y0, z * 0.0050), (s * w0, y0, 0), (s * w1, y1, 0), (0, y1, z * 0.0050)]
                if s * z < 0: p.reverse()
                solid += [flat(p[0], p[1], p[2]), flat(p[0], p[2], p[3])]
    f.hold('foreR', solid, Metal(blade), at=multiply(at, rotation(0, 70, 0)))  # flat side to the viewer
    f.hold('foreR', ball((0, 0.048, 0), 0.040, 0.018, 0.026, 10, 5), kit.DARK_WOOD, at=at)
    f.hold('foreR', tube((0, 0.054, 0), (0, 0.060, 0), 0.036, 0.034, 10, 0.55), BRASS, at=at)
    for i in range(4): f.hold('foreR', ball((0, 0.026 - 0.022 * i, 0), 0.0155, 0.0125, 0.0155, 8, 4), Leather((0.80, 0.72, 0.56)), at=at)
    f.hold('foreR', ball((0, -0.072, 0), 0.028, 0.025, 0.026, 10, 6), kit.DARK_WOOD, at=at)
    f.hold('foreR', ball((0, -0.099, 0), 0.007, 0.006, 0.007, 6, 3), BRASS, at=at)


def _rim(rows):
    solid = skin(rows, caps=False)
    count = len(rows[0])
    # Each piece turns away from the middle of its own section
    out = []
    for t in solid:
        x, y = sum(p[0] for p, _ in t) / 3, sum(p[1] for p, _ in t) / 3
        k = sum((r[0][0] ** 2 + r[0][1] ** 2) ** 0.5 for r in rows) / len(rows) / max((x * x + y * y) ** 0.5, 1e-6)
        out += _facing([t], (x * k, y * k, sum(r[0][2] for r in rows) / len(rows) - 0.004))
    return smooth(out)


def _behind(f, at, wide, high, z):
    """What the bearer sees of a shield: seams between planks, battens, a grip and an arm strap"""
    dark = scale(kit.WOOD, 0.62)
    for i in range(1, 6):
        x = wide * (i / 3 - 1)
        reach = high * max(0.0, 1 - (x / wide) ** 2 * 0.9) ** 0.5 * 0.80
        f.hold('foreL', box((x, 0, z), 0.0035, reach * 2, 0.003), dark, at=at)
    f.hold('foreL', box((0, 0, z - 0.008), wide * 1.70, 0.032, 0.012), scale(kit.WOOD, 0.82), at=at)
    for y in (-0.085, 0.085): f.hold('foreL', box((-wide * 0.10, y, z - 0.012), wide * 0.95, 0.024, 0.006), kit.LEATHER, at=at)
    for x in (-wide * 0.62, wide * 0.62): f.hold('foreL', ball((x, 0, z - 0.016), 0.009, 0.009, 0.005, 7, 3), armour.DARK_STEEL, at=at)


def round_shield(f, radius=0.30):
    """Planks under painted hide, stitched rawhide rim, iron boss over the grip"""
    at = kit._on_left_arm(0.0)
    radius = radius * 0.98
    def dome(r): return 0.034 * (1 - (r / radius) ** 2)
    def rings(rows, count=30): return [[(r * cos(2 * pi * i / count), r * sin(2 * pi * i / count), z) for i in range(count)] for r, z in rows]
    f.hold('foreL', smooth(skin(rings([(radius * k, dome(radius * k) + 0.008) for k in (0.97, 0.80, 0.55, 0.30)]))), scale(kit.WHITE, 0.84), NATION1, at)
    f.back_of(lambda: f.hold('foreL', _facing(skin(rings([(radius * 0.98, -0.008), (radius * 0.4, 0.002), (radius * 0.05, 0.003)]), caps=False), (0, 0, 5)), kit.WOOD, at=at))
    f.back_of(lambda: _behind(f, at, radius * 0.92, radius * 0.92, -0.006))
    f.hold('foreL', _rim(rings([(radius * 0.940, 0.020), (radius * 0.975, 0.023), (radius * 1.015, 0.008), (radius * 1.015, -0.006), (radius * 0.97, -0.014)])), scale(kit.LEATHER, 0.95), at=at)
    for i in range(26):
        a = 2 * pi * i / 26
        f.hold('foreL', moved(box((radius * 0.962, 0, 0.023), 0.020, 0.007, 0.006), rotation(0, 0, 360 * i / 26)), (0.80, 0.72, 0.56), at=at)
    # Painted whirl
    paint = scale(kit.WHITE, 0.92)
    for i in range(3):
        base = 2 * pi * i / 3
        inner = [(radius * (0.30 + 0.56 * k / 7), base + 1.25 * k / 7) for k in range(8)]
        for (r0, a0), (r1, a1), k in zip(inner, inner[1:], range(7)):
            w0, w1 = 0.27 * sin(pi * (k + 0.35) / 7.6) , 0.27 * sin(pi * (k + 1.35) / 8.6)
            quad = [(r0 * cos(a0 - w0), r0 * sin(a0 - w0)), (r1 * cos(a1 - w1), r1 * sin(a1 - w1)), (r1 * cos(a1 + w1), r1 * sin(a1 + w1)), (r0 * cos(a0 + w0), r0 * sin(a0 + w0))]
            _painted(f, 'foreL', at, lambda x, y: dome((x * x + y * y) ** 0.5) + 0.008, quad, paint, NATION2, 0.006)
    iron = armour.DARK_STEEL
    f.hold('foreL', smooth(skin(rings([(radius * 0.27, 0.043), (radius * 0.265, 0.048), (radius * 0.19, 0.050), (radius * 0.18, 0.070), (radius * 0.13, 0.090), (radius * 0.05, 0.099)], 16))), iron, at=at)
    for i in range(6): f.hold('foreL', ball((radius * 0.23 * cos(pi * i / 3), radius * 0.23 * sin(pi * i / 3), 0.050), 0.006, 0.006, 0.005, 6, 3), BRASS, at=at)


def _haft(f, low, high, lean, wood=kit.WOOD):
    """Ash handle, slightly bowed, with a swelling at the end"""
    at = kit._in_right_hand(lean)
    volume = chain([(0, low, 0, 0.019, 0.022), (0, low + 0.05, 0.002, 0.0135, 0.0165), (0, 0.1, 0.004, 0.0140, 0.0175), (0, high, -0.004, 0.0150, 0.0190)])
    m = mesh(volume, (-0.04, low - 0.04, -0.04), (0.04, high + 0.04, 0.04), 200, 0.006, ('haft', low, high))
    solid = [tuple((tuple(m.points[i]), tuple(m.normals[i])) for i in t) for t in m.triangles]
    f.hold('foreR', solid, wood, at=at)
    return at


def _axe_head(f, at, y, metal, size=1.0):
    """Bearded iron head: thick round the eye, thin at the ground edge"""
    outline = [(-0.030, 0.020, 0.018), (-0.030, -0.020, 0.018), (0.020, -0.026, 0.014), (0.075, -0.042, 0.0065), (0.130, -0.095, 0.0030), (0.158, -0.040, 0.0004), (0.160, 0.020, 0.0004), (0.146, 0.070, 0.0012), (0.075, 0.034, 0.0065), (0.020, 0.024, 0.014)]
    outline = [(a * size, b * size, c) for a, b, c in outline]
    solid = []
    for z in (-1, 1):
        ring = [(a, b, z * c) for a, b, c in outline]
        mid = [(0.02 * size, 0, z * 0.0165), (0.085 * size, -0.006, z * 0.0062)]
        for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
            c = mid[1] if 3 <= i <= 7 else mid[0]
            t = flat(p, q, c)
            solid.append(t if t[0][1][2] * z > 0 else flat(q, p, c))
        for i in (2, 8):
            t = flat(ring[i if i == 2 else 9], mid[0], mid[1]) if i == 2 else flat(ring[8], mid[0], mid[1])
        for a, b in ((3, None), (8, None)):
            t = flat(ring[a], mid[0], mid[1])
            solid.append(t if t[0][1][2] * z > 0 else flat(mid[0], ring[a], mid[1]))
    for (a, b, c), (d, e, g) in zip(outline, outline[1:] + outline[:1]): solid += [flat((a, b, -c), (d, e, -g), (d, e, g)), flat((a, b, -c), (d, e, g), (a, b, c))]
    f.hold('foreR', solid, metal, at=multiply(at, translation((0, y, 0))))
    f.hold('foreR', box((0, y + 0.026 * size, 0), 0.020, 0.012, 0.026), scale(kit.WOOD, 1.15), at=at)
    for i in range(4): f.hold('foreR', tube((0, y - 0.055 - 0.012 * i, 0), (0, y - 0.045 - 0.012 * i, 0), 0.0190, 0.0190, 8, 1.15, caps=False), kit.LEATHER, at=at)


def battle_axe(f, metal=kit.BRONZE): _axe_head(f, _haft(f, -0.30, 0.42, (8, -90, 8)), 0.385, metal)
def felling_axe(f, metal): _axe_head(f, _haft(f, -0.34, 0.50, (16, -90, 10)), 0.46, metal, 1.1)


# --- Animals

def _tint(color, *marks):
    """[marks]: functions from points to (n,) amounts with the colour factor they fade to"""
    color = np.array(color)
    def paint(p, n):
        out = color * (0.94 + 0.06 * waves(p * 0.7, 2.0))[:, None]
        for amount, factor in marks: out = out * (1 - amount(p)[:, None] * (1 - np.array(factor)))
        return out
    return paint


def _shift(at, body): return lambda p: body(p - np.array(at))


_BARREL = melt(0.05,
    chain([(0, 0.985, -0.585, 0.095, 0.130), (0, 0.970, -0.44, 0.170, 0.205), (0, 0.945, -0.22, 0.190, 0.225), (0, 0.928, 0.02, 0.200, 0.238), (0, 0.930, 0.22, 0.188, 0.245), (0, 0.950, 0.38, 0.150, 0.225), (0, 0.985, 0.48, 0.105, 0.150)]),
    ell((0, 1.150, 0.20), 0.055, 0.050, 0.150), ell((0, 1.110, -0.40), 0.110, 0.080, 0.170),
    *both(lambda s: ell((s * 0.092, 0.930, -0.440), 0.092, 0.190, 0.155, 8), lambda s: ell((s * 0.112, 0.900, 0.335), 0.070, 0.190, 0.100, -14), lambda s: ell((s * 0.055, 0.870, 0.465), 0.060, 0.085, 0.055)))
_NECK = melt(0.04, chain([(0, 1.000, 0.330, 0.115, 0.190), (0, 1.170, 0.480, 0.082, 0.165), (0, 1.350, 0.620, 0.062, 0.125), (0, 1.480, 0.730, 0.056, 0.095)]), ell((0, 1.40, 0.60), 0.034, 0.120, 0.120, -38))
_HORSE_HEAD = carve(0.010, melt(0.022,
    chain([(0, 1.505, 0.750, 0.058, 0.078), (0, 1.445, 0.845, 0.066, 0.088), (0, 1.350, 0.955, 0.050, 0.066), (0, 1.260, 1.050, 0.038, 0.048), (0, 1.205, 1.105, 0.038, 0.043)]),
    *both(lambda s: ell((s * 0.036, 1.405, 0.835), 0.034, 0.085, 0.070, -30), lambda s: ell((s * 0.056, 1.475, 0.868), 0.018, 0.018, 0.030, 40), lambda s: ell((s * 0.024, 1.238, 1.118), 0.020, 0.026, 0.022), lambda s: ell((s * 0.034, 1.36, 0.97), 0.012, 0.075, 0.012, -48)),
    ell((0, 1.185, 1.090), 0.026, 0.020, 0.032)),
    *both(lambda s: ell((s * 0.034, 1.243, 1.136), 0.009, 0.014, 0.011, 30), lambda s: ell((s * 0.072, 1.4725, 0.868), 0.012, 0.011, 0.016, 40)), ell((0, 1.199, 1.125), 0.040, 0.003, 0.045, 38))
_HORSE_FRONT = melt(0.03, _NECK, _HORSE_HEAD, *both(lambda s: carve(0.006, chain([(s * 0.036, 1.545, 0.745, 0.021, 0.019), (s * 0.044, 1.595, 0.748, 0.021, 0.017), (s * 0.046, 1.655, 0.762, 0.005)]), ell((s * 0.050, 1.605, 0.768), 0.010, 0.040, 0.010))))


def _foreleg(s):
    x = s * 0.118
    return melt(0.022, chain([(x, 0.93, 0.350, 0.052, 0.090), (x, 0.76, 0.360, 0.050, 0.068), (x, 0.60, 0.378, 0.043, 0.056), (x, 0.455, 0.396, 0.032, 0.036), (x, 0.36, 0.396, 0.0255, 0.0290), (x, 0.20, 0.394, 0.0240, 0.0280), (x, 0.135, 0.396, 0.026, 0.030), (x, 0.085, 0.416, 0.022, 0.024), (x, 0.050, 0.430, 0.030, 0.032)]),
                ell((x, 0.432, 0.402), 0.031, 0.040, 0.034), ell((x, 0.70, 0.378), 0.042, 0.095, 0.045), ell((x, 0.115, 0.378), 0.016, 0.022, 0.016))


def _hindleg(s):
    x = s * 0.122
    return melt(0.025, chain([(x, 0.98, -0.42, 0.070, 0.135), (x, 0.80, -0.395, 0.072, 0.120), (x, 0.65, -0.420, 0.050, 0.074), (x, 0.545, -0.475, 0.036, 0.050), (x, 0.455, -0.520, 0.032, 0.042), (x, 0.36, -0.518, 0.027, 0.033), (x, 0.20, -0.497, 0.0255, 0.0310), (x, 0.135, -0.488, 0.027, 0.031), (x, 0.085, -0.466, 0.023, 0.025), (x, 0.050, -0.452, 0.030, 0.032)]),
                ell((x, 0.475, -0.545), 0.018, 0.036, 0.018), ell((x, 0.70, -0.345), 0.045, 0.080, 0.050), ell((x, 0.115, -0.508), 0.016, 0.022, 0.016))


def _lower(upper, lower, height, reach): return lambda p: ([upper] * len(p), [lower] * len(p), _ease((p[:, 1] - height) / (2 * reach) + 0.5))


def _placed(m, at): return m if at == (0, 0, 0) else type(m)(m.points + np.array(at, float), m.normals, m.triangles)


def horse(f, coat=mounts.BAY, mane=(0.12, 0.08, 0.06), at=(0, 0, 0), mirrored=False, socks=None):
    at = tuple(float(k) for k in at)
    up = at[1]
    def put(bone, solid, color, team=PLAIN): f.put(bone, moved(solid, translation(at)), color, team)
    local = lambda paint: lambda p, n: paint(p - np.array(at), n)
    dark = lambda p: _ease((0.62 - p[:, 1]) / 0.22)
    points = (0.30, 0.26, 0.26) if socks is None else tuple(a / b for a, b in zip(socks, coat))
    def groove(line, wide):
        """Shade between two muscles along a line of (height, z)"""
        def amount(p):
            best = np.zeros(len(p))
            for (y0, z0), (y1, z1) in zip(line, line[1:]):
                d = np.array((y1 - y0, z1 - z0))
                t = np.clip(((p[:, 1] - y0) * d[0] + (p[:, 2] - z0) * d[1]) / (d @ d), 0, 1)
                best = np.maximum(best, np.exp(-((p[:, 1] - y0 - t * d[0]) ** 2 + (p[:, 2] - z0 - t * d[1]) ** 2) / wide ** 2))
            return best * np.clip(np.abs(p[:, 0]) / 0.06, 0, 1)
        return amount
    def glow(y, z, r): return lambda p: np.exp(-(((p[:, 1] - y) / (0.8 * r)) ** 2 + ((p[:, 2] - z) / r) ** 2)) * np.clip(np.abs(p[:, 0]) / 0.06, 0, 1)
    dark_, pale = (0.72, 0.68, 0.67), (1.20, 1.18, 1.15)
    # Shoulder blade and elbow, the flank before the thigh, the line over the belly; light on shoulder, ribs and haunch
    body_paint = _tint(coat, (lambda p: _ease((0.80 - p[:, 1]) / 0.12), (0.70, 0.70, 0.72)), (groove([(1.10, 0.10), (0.96, 0.16), (0.82, 0.20)], 0.040), dark_), (groove([(1.08, -0.20), (0.95, -0.24), (0.84, -0.19)], 0.040), dark_),
                       (groove([(1.02, 0.42), (0.90, 0.48)], 0.030), dark_), (groove([(1.06, -0.50), (0.90, -0.58)], 0.035), (0.74, 0.70, 0.70)), (glow(1.02, 0.30, 0.10), pale), (glow(1.04, -0.38, 0.13), pale), (glow(1.06, -0.04, 0.14), (1.20, 1.18, 1.15)))
    front_paint = _tint(coat, (groove([(1.08, 0.36), (1.22, 0.52), (1.38, 0.68)], 0.030), (0.74, 0.70, 0.70)), (groove([(1.46, 0.80), (1.34, 0.86)], 0.026), dark_), (glow(1.24, 0.44, 0.10), (1.25, 1.22, 1.18)), (lambda p: np.exp(-(np.abs(p[:, 0]) / 0.020) ** 2) * _ease((p[:, 2] - 0.86) / 0.06) * (p[:, 1] > 1.24) * _ease((p[:, 1] - 1.22) / 0.05), (1.45, 1.45, 1.42)),
                         (lambda p: _ease((p[:, 2] - 1.03) / 0.09), (0.36, 0.32, 0.34)), (lambda p: np.exp(-((np.abs(p[:, 0]) - 0.066) ** 2 + (p[:, 1] - 1.4725) ** 2 + (p[:, 2] - 0.87) ** 2) / 0.022 ** 2), (0.35, 0.32, 0.32)))
    f.sculpt(_placed(mesh(_BARREL, (-0.24, 0.62, -0.75), (0.24, 1.24, 0.72), 900, 0.014, 'barrel'), at), local(body_paint), bones='body', material=4)
    f.sculpt(_placed(mesh(_HORSE_FRONT, (-0.16, 0.78, 0.12), (0.16, 1.69, 1.19), 1300, 0.0095, 'horse front'), at), local(front_paint), material=4,
             bones=lambda p: (['neck'] * len(p), ['body'] * len(p), _ease(((p[:, 1] - up - 1.02) * 0.6 + (p[:, 2] - at[2] - 0.36) * 0.8) / 0.20 + 0.25)))
    for s in (-1, 1): put('neck', ball((s * 0.0595, 1.4725, 0.8685), 0.0125, 0.0125, 0.0160, 7, 5), Skin((0.07, 0.045, 0.035)))
    for side, s in (('R', -1), ('L', 1)):
        bone = {'R': 'L', 'L': 'R'}[side] if mirrored else side
        for name, volume, height, z0, z1 in (('fore', _foreleg(s), 0.43, 0.22, 0.52), ('hind', _hindleg(s), 0.48, -0.60, -0.22)):
            m = mesh(cut(grow(volume, 0.0065), low=0.048), (min(s * 0.03, s * 0.22), 0.03, z0), (max(s * 0.03, s * 0.22), 1.15, z1), 380, 0.0085, (name, side))
            f.sculpt(_placed(m, at), local(_tint(coat, (dark, points))), bones=_lower(name + 'Leg' + bone, name + 'Shin' + bone, height + up, 0.045), material=4)
            x, z = (s * 0.118, 0.430) if name == 'fore' else (s * 0.122, -0.452)
            hoof = [[(x + r * sin(a), y, z + dz + r * 1.12 * cos(a)) for a in (2 * pi * i / 12 for i in range(12))] for y, r, dz in ((0.0, 0.048, 0.012), (0.030, 0.042, 0.006), (0.060, 0.033, 0.0))]
            put(name + 'Shin' + bone, smooth(_facing(skin(hoof), (x, 0.03, z))), (0.20, 0.17, 0.15))
    # Mane falling to the right, forelock, tail
    hair = np.array(mane)
    def strands(p): return 0.0036 * np.sin(p[:, 2] * 105 - p[:, 1] * 40 + 1.5 * np.sin(p[:, 1] * 24))
    crest = [(1.560, 0.700), (1.505, 0.610), (1.425, 0.520), (1.330, 0.430), (1.245, 0.335), (1.185, 0.250)]
    fall = melt(0.02, *[chain([(-0.002, y + 0.014, z - 0.004, 0.024, 0.050), (-0.050, y - 0.016, z + 0.012, 0.018, 0.050), (-0.078 - 0.010 * i, y - 0.125, z + 0.030, 0.016, 0.047), (-0.090 - 0.012 * i, y - 0.235, z + 0.034, 0.006, 0.026)]) for i, (y, z) in enumerate(crest)],
                chain([(0, 1.565, 0.735, 0.022), (0, 1.535, 0.815, 0.024), (0.004, 1.455, 0.885, 0.014), (0.006, 1.40, 0.93, 0.005)]))
    f.sculpt(_placed(mesh(grow(fall, strands), (-0.21, 0.88, 0.14), (0.07, 1.64, 0.97), 700, 0.0085, 'mane'), at), lambda p, n: np.clip(hair * 1.25 * (1 + 95 * strands(p - np.array(at)))[:, None], 0, 1), bones='neck', material=4)
    tail = grow(chain([(0, 1.105, -0.600, 0.026), (0, 1.075, -0.690, 0.036), (0, 0.93, -0.765, 0.060), (0, 0.72, -0.790, 0.068, 0.060), (0, 0.50, -0.780, 0.056, 0.046), (0, 0.32, -0.765, 0.012)]),
                lambda p: 0.005 * np.sin(np.arctan2(p[:, 0], p[:, 2] + 0.76) * 7 + p[:, 1] * 12) + 0.003 * np.sin(np.arctan2(p[:, 0], p[:, 2] + 0.76) * 15))
    f.sculpt(_placed(mesh(tail, (-0.10, 0.28, -0.88), (0.10, 1.16, -0.54), 420, 0.0085, 'tail'), at), lambda p, n: hair * (1.05 + 0.50 * np.sin(np.arctan2(p[:, 0] - at[0], p[:, 2] - at[2] + 0.76) * 7 + (p[:, 1] - up) * 12))[:, None], bones='tail', material=4)


def saddle_cloth(f, color=kit.WHITE, team=NATION1, trim=None, trim_team=PLAIN, at=(0, 0, 0), front=0.20, back=-0.36, low=0.80):
    """Blanket lying on the back, with a woven border and a girth"""
    def draped(out, y0, side, z0, z1, rows=9, columns=13):
        grid = []
        for k in range(rows):
            z = z0 + (z1 - z0) * k / (rows - 1)
            row = []
            for i in range(columns):
                t = i / (columns - 1) * 2 - 1
                # Along the barrel's section, straight down below its widest point
                a = t * 2.05
                p = np.array([[0.6 * sin(min(1.62, abs(a))) * (1 if a >= 0 else -1), 0.94 + 0.6 * cos(min(1.62, abs(a))), z]])
                c = np.array([[0, 0.94, z]])
                lo, hi = 0.0, 1.0
                for _ in range(18):
                    m = (lo + hi) / 2
                    if _BARREL(c + (p - c) * m)[0] < 0: lo = m
                    else: hi = m
                x, y, _z = (c + (p - c) * hi)[0]
                k0 = 1 + (0.012 + out) / 0.2
                x, y = x * k0, 0.94 + (y - 0.94) * k0
                if abs(a) > 1.62: y -= (abs(a) - 1.62) / 0.43 * (0.94 - y0)
                ripple = 0.006 * sin(z * 34 + 2 * t) * max(0, abs(a) - 1.2)
                row.append((x + (ripple if x > 0 else -ripple), y, z))
            grid.append(row)
        return grid
    cloth = draped(0.0, low, 0, back, front)
    f.put('body', moved(sheet(cloth, 0.006, (0, 0.9, (front + back) / 2)), translation(at)), scale(color, 0.90) if color is kit.WHITE else color, team)
    if trim:
        for z0, z1 in ((back - 0.012, back + 0.028), (front - 0.028, front + 0.012)):
            f.put('body', moved(sheet(draped(0.006, low - 0.012, 0, z0, z1, 2), 0.004, (0, 0.9, (z0 + z1) / 2)), translation(at)), scale(trim, 0.9), trim_team)
        side = [[row[i] for row in draped(0.006, low - 0.012, 0, back, front)] for i in (0, 1)], [[row[i] for row in draped(0.006, low - 0.012, 0, back, front)] for i in (11, 12)]
        for strip in side:
            a, b = strip
            outer = a if abs(a[0][1]) < abs(b[0][1]) else b
            f.put('body', moved(sheet([outer, [(x, y + 0.035, z) for x, y, z in outer]], 0.004, (0, 0.9, -0.1)), translation(at)), scale(trim, 0.9), trim_team)
        for s in (-1, 1):
            for i in range(9): f.put('body', moved(chainlet((s * 0.232, low - 0.012, back + 0.04 + (front - back - 0.08) * i / 8), 0.045), translation(at)), scale(trim, 0.9), trim_team)


def chainlet(p, length): return tube(p, (p[0], p[1] - length, p[2]), 0.007, 0.010, 4)  # a tassel


def _strap(points, wide, normal_from):
    """Flat leather strap through points on a surface"""
    out = []
    for a, b in zip(points, points[1:]):
        along = geometry.unit(geometry.sub(b, a))
        n = geometry.unit(geometry.sub(geometry.lerp(a, b, 0.5), normal_from))
        side = scale(geometry.unit(geometry.cross(along, n)), wide / 2)
        out += _facing([flat(add(a, side), geometry.sub(a, side), geometry.sub(b, side)), flat(add(a, side), geometry.sub(b, side), add(b, side))], normal_from)
    return out


def bridle(f, color=kit.LEATHER, at=(0, 0, 0), plume=None, plume_team=PLAIN):
    """Headstall fitted to the skull, bronze bit rings and discs"""
    def put(bone, solid, tone, team=PLAIN): f.put(bone, moved(solid, translation(at)), tone, team)
    def ring(center, across, wide):
        """Strap round the head in the plane of x and [across] (y, z)"""
        points = []
        for i in range(17):
            a = 2 * pi * i / 16
            d = np.array((sin(a), across[0] * cos(a), across[1] * cos(a)))
            lo, hi = 0.0, 0.22
            for _ in range(16):
                m = (lo + hi) / 2
                if _HORSE_HEAD((np.array(center) + d * m)[None])[0] < 0: lo = m
                else: hi = m
            points.append(tuple(np.array(center) + d * (hi + 0.004)))
        put('neck', _strap(points, wide, center), color)
        return points
    ring((0, 1.310, 0.985), (0.72, 0.69), 0.020)
    ring((0, 1.500, 0.800), (0.80, 0.60), 0.020)
    for s in (-1, 1):
        put('neck', _strap([(s * 0.058, 1.50, 0.800), (s * 0.072, 1.40, 0.875), (s * 0.052, 1.305, 0.985), (s * 0.044, 1.215, 1.065)], 0.016, (0, 1.36, 0.93)), color)
        put('neck', ball((s * 0.047, 1.212, 1.070), 0.006, 0.020, 0.020, 8, 4), kit.BRONZE)
        for y, z, x in ((1.492, 0.812, 0.068), (1.306, 0.985, 0.054)): put('neck', ball((s * x, y, z), 0.006, 0.014, 0.014, 8, 4), kit.BRONZE)
        # Rein to the rider's hands
        put('neck', _strap([(s * 0.047, 1.205, 1.065), (s * 0.090, 1.130, 0.840), (s * 0.120, 1.160, 0.560), (s * 0.105, 1.260, 0.300)], 0.012, (0, 1.10, 0.70)), color)
    if plume: mounts_bridle_plume(put, plume, plume_team)


def mounts_bridle_plume(put, plume, team):
    put('neck', tube((0, 1.55, 0.75), (0, 1.62, 0.75), 0.014, 0.016, 6), kit.BRONZE)
    for lean in (-0.05, 0.0, 0.05): put('neck', tube((lean * 0.4, 1.61, 0.75), (lean * 1.3, 1.86, 0.69), 0.026, 0.010, 5), plume, team)


# Elephant

_BULK = melt(0.09,
    chain([(0, 1.260, -0.900, 0.150, 0.200), (0, 1.310, -0.700, 0.330, 0.390), (0, 1.350, -0.400, 0.430, 0.500), (0, 1.375, -0.050, 0.470, 0.545), (0, 1.360, 0.280, 0.420, 0.510), (0, 1.380, 0.560, 0.290, 0.400), (0, 1.440, 0.720, 0.200, 0.280)]),
    *both(lambda s: ell((s * 0.235, 1.140, -0.560), 0.200, 0.360, 0.270), lambda s: ell((s * 0.235, 1.180, 0.440), 0.180, 0.350, 0.220)))
_SKULL = melt(0.07,
    chain([(0, 1.470, 0.600, 0.215, 0.285), (0, 1.560, 0.800, 0.215, 0.270), (0, 1.600, 0.960, 0.190, 0.220)]),
    *both(lambda s: ell((s * 0.082, 1.830, 0.900), 0.120, 0.130, 0.150), lambda s: ell((s * 0.150, 1.480, 0.960), 0.090, 0.150, 0.150)),
    chain([(0, 1.660, 1.030, 0.150, 0.150), (0, 1.480, 1.120, 0.132, 0.135), (0, 1.320, 1.165, 0.112, 0.112)]),
    chain([(0, 1.330, 0.930, 0.100, 0.075), (0, 1.230, 1.040, 0.065, 0.050), (0, 1.190, 1.110, 0.028, 0.022)]),
    *both(lambda s: chain([(s * 0.110, 1.390, 1.060, 0.066, 0.066), (s * 0.135, 1.290, 1.130, 0.056, 0.056), (s * 0.150, 1.220, 1.180, 0.046, 0.046)]), lambda s: ell((s * 0.190, 1.655, 1.000), 0.030, 0.026, 0.050)))


def _creases(p): return 0.0035 * np.sin(p[:, 1] * 46 + 5 * np.sin(p[:, 0] * 9 + p[:, 2] * 7)) + 0.006 * waves(p * 0.7, 1.0)


def _pillar(s, z, hind):
    x = s * 0.255
    if hind: rows = [(x, 1.20, z + 0.02, 0.165, 0.250), (x, 0.90, z + 0.05, 0.150, 0.205), (x, 0.62, z + 0.02, 0.122, 0.145), (x, 0.40, z - 0.03, 0.108, 0.118), (x, 0.20, z - 0.02, 0.112, 0.120), (x, 0.06, z + 0.010, 0.128, 0.142), (x, 0.02, z + 0.012, 0.128, 0.142)]
    else: rows = [(x, 1.20, z, 0.165, 0.210), (x, 0.90, z + 0.01, 0.142, 0.165), (x, 0.62, z + 0.015, 0.120, 0.132), (x, 0.50, z + 0.018, 0.122, 0.130), (x, 0.32, z, 0.108, 0.112), (x, 0.16, z, 0.114, 0.118), (x, 0.06, z + 0.012, 0.132, 0.140), (x, 0.02, z + 0.012, 0.132, 0.140)]
    return cut(grow(chain(rows), lambda p: 0.0035 * np.sin(p[:, 1] * 70 + 4 * np.sin(p[:, 2] * 14)) * np.exp(-((p[:, 1] - 0.45) / 0.22) ** 2) + 0.004 * waves(p, 3.0)), low=0.0)


def elephant(f, hide=mounts.HIDE_GREY, ears=1.0):
    pink = (0.74, 0.55, 0.47)
    dusty = _tint(hide, (lambda p: _ease((0.42 - p[:, 1]) / 0.40) * 0.8, (1.12, 1.02, 0.86)), (lambda p: _ease((_creases(p) * -120) - 0.05) * 0.5, (0.72, 0.70, 0.70)))
    freckled = _tint(hide, (lambda p: _ease((p[:, 2] - 1.02) / 0.12) * _ease((1.62 - p[:, 1]) / 0.35) * (0.55 + 0.45 * np.sin(p[:, 0] * 95 + 3 * np.sin(p[:, 1] * 60)) * np.sin(p[:, 1] * 80)), (1.42, 1.06, 0.94)),
                     (lambda p: np.exp(-((np.abs(p[:, 0]) - 0.21) ** 2 + (p[:, 1] - 1.625) ** 2 + (p[:, 2] - 1.02) ** 2) / 0.045 ** 2), (0.55, 0.52, 0.52)))
    f.sculpt(mesh(grow(_BULK, _creases), (-0.56, 0.74, -1.12), (0.56, 2.00, 0.98), 1300, 0.026, 'bulk'), dusty, bones='body', material=2)
    f.sculpt(mesh(grow(_SKULL, lambda p: _creases(p) * 0.6), (-0.32, 1.12, 0.28), (0.32, 2.02, 1.34), 1300, 0.0165, 'skull'), freckled, material=2,
             bones=lambda p: ([('trunk' if z > 1.05 and y < 1.42 and abs(x) < 0.10 else 'neck') for x, y, z in p], ['neck'] * len(p), np.where((p[:, 2] > 1.05) & (np.abs(p[:, 0]) < 0.10), _ease((1.42 - p[:, 1]) / 0.12), 1.0)))
    trunk = grow(chain([(0, 1.400, 1.130, 0.118, 0.122), (0, 1.180, 1.200, 0.098, 0.100), (0, 0.960, 1.235, 0.082, 0.083), (0, 0.720, 1.245, 0.067, 0.067), (0, 0.480, 1.245, 0.054, 0.053), (0, 0.280, 1.270, 0.045, 0.043), (0, 0.175, 1.335, 0.040, 0.037), (0, 0.185, 1.415, 0.036, 0.030)]),
                 lambda p: 0.0042 * np.sin(p[:, 1] * 150 + 3 * np.cos(p[:, 0] * 18)) * np.clip((1.40 - p[:, 1]) / 0.2, 0, 1))
    rings = lambda p: _ease(0.5 - 0.5 * np.sin(p[:, 1] * 150 + 3 * np.cos(p[:, 0] * 18))) * 0.6
    f.sculpt(mesh(trunk, (-0.14, 0.10, 0.98), (0.14, 1.54, 1.48), 900, 0.0125, 'trunk'), _tint(hide, (rings, (0.76, 0.74, 0.74)), (lambda p: _ease((0.9 - p[:, 1]) / 0.6) * 0.6, (1.30, 1.04, 0.94))),
             bones=lambda p: (['trunk'] * len(p), ['trunkTip'] * len(p), _ease((p[:, 1] - 0.82) / 0.26 + 0.5)), material=2)
    for side, s in (('R', -1), ('L', 1)):
        curve = _dense([(s * 0.148, 1.230, 1.170, 0.036), (s * 0.170, 1.080, 1.290, 0.034), (s * 0.172, 0.990, 1.440, 0.028), (s * 0.150, 0.990, 1.600, 0.018), (s * 0.125, 1.040, 1.700, 0.004)])
        for a, b in zip(curve, curve[1:]): f.put('neck', tube(tuple(a[:3]), tuple(b[:3]), a[3], b[3], 6, caps=False), (0.90, 0.85, 0.72))
        for i in (5, 9): f.put('neck', tube(tuple(curve[i][:3]), tuple(curve[i + 1][:3]), curve[i][3] + 0.006, curve[i + 1][3] + 0.007, 7), kit.BRONZE)
        f.put('neck', ball((s * 0.203, 1.630, 1.022), 0.018, 0.015, 0.020, 8, 5), Skin((0.13, 0.07, 0.04)))
        # Ear: folded over at the top, hanging in waves, pink and freckled at the edge
        rows = []
        for j in range(7):
            v = j / 6
            row = []
            for i in range(7):
                u = i / 6
                reach = (0.06 + 0.40 * sin(pi * min(1, 0.22 + 0.66 * v)) ** 0.8 * (1 - 0.30 * v)) * ears
                x = u * reach
                y = 0.25 - 0.72 * v * (1 - 0.22 * u) + 0.05 * u * (1 - v)
                bend = 0.045 * sin(u * 4 + v * 5) * u + (0.055 * u * u * (1 - v) ** 3)
                row.append((x, y * ears, bend))
            rows.append(row)
        place = multiply(translation((s * 0.205, 1.62, 0.80)), rotation(0, s * 42, 0))
        rows = [[geometry.point(place, (s * x, y, z)) for x, y, z in row] for row in rows]
        f.put('ear' + side, sheet(rows, 0.012, (0, 1.6, 0.0), back=True), scale(hide, 0.92))
        f.put('ear' + side, sheet([[geometry.lerp(p, q, k) for p, q in zip(edge, inner)] for k in (-0.02, 0.8) for edge, inner in ([[row[-1] for row in rows], [row[-2] for row in rows]],)], 0.016, (0, 1.6, 0.0)), pink)
        for where, z, hind in (('fore', 0.46, False), ('hind', -0.52, True)):
            m = mesh(_pillar(s, z, hind), (min(s * 0.05, s * 0.46), -0.02, z - 0.28), (max(s * 0.05, s * 0.46), 1.45, z + 0.32), 420, 0.018, (where, side, 'pillar'))
            f.sculpt(m, dusty, bones=_lower(where + 'Leg' + side, where + 'Shin' + side, 0.52, 0.10), material=2)
            for i in range(5):
                a = (i - 2) * 0.42
                f.put(where + 'Shin' + side, ball((s * 0.255 + 0.128 * sin(a), 0.036, z + 0.014 + 0.136 * cos(a)), 0.026, 0.030, 0.014, 6, 4), (0.80, 0.72, 0.58))
    f.sculpt(mesh(chain([(0, 1.440, -0.900, 0.048), (0, 1.300, -1.030, 0.036), (0, 1.050, -1.075, 0.024), (0, 0.800, -1.070, 0.016)]), (-0.08, 0.76, -1.16), (0.08, 1.52, -0.80), 200, 0.012, 'elephant tail'), hide, bones='tail')
    f.put('tail', ball((0, 0.735, -1.068), 0.026, 0.100, 0.034, 7, 5), Fur((0.10, 0.08, 0.07)))


def _over(volume, points, out):
    """Moves points along the line from the middle of the animal onto its surface, [out] above it"""
    done = []
    for (x, y, z), (cx, cy) in points:
        c, d = np.array((cx, cy, z)), np.array((x - cx, y - cy, 0.0))
        lo, hi = 0.0, 2.0
        for _ in range(18):
            m = (lo + hi) / 2
            if volume((c + d * m)[None])[0] < 0: lo = m
            else: hi = m
        done.append(tuple(c + d * (hi + out / max(np.linalg.norm(d), 1e-6))))
    return done


def caparison(f):
    """Quilted cloth that follows the back and hangs in folds, bordered and tasselled, with gold discs; a headcloth with a jewelled border"""
    def draped(z0, z1, low, out, rows=9, columns=19):
        grid = []
        for k in range(rows):
            z = z0 + (z1 - z0) * k / (rows - 1)
            angles = [(i / (columns - 1) * 2 - 1) * 2.0 for i in range(columns)]
            on = _over(_BULK, [((sin(min(1.55, abs(a))) * (1 if a >= 0 else -1) * 0.5, 1.36 + 0.5 * cos(min(1.55, abs(a))), z), (0, 1.36)) for a in angles], 0.022 + out)
            widest = max(abs(p[0]) for p in on)
            row = []
            for a, (x, y, _) in zip(angles, on):
                if abs(a) > 1.55:
                    t = (abs(a) - 1.55) / 0.45
                    y -= t * (y - low)
                    x = (1 if x > 0 else -1) * (abs(x) + 0.03 * t + 0.022 * t * sin(z * 26) + 0.010 * t)
                row.append((x, y, z))
            grid.append(row)
        return grid
    cloth = scale(kit.WHITE, 0.88)
    f.put('body', sheet(draped(-0.68, 0.36, 0.86, 0.0), 0.010, (0, 1.3, -0.15)), cloth, NATION1)
    for z0, z1 in ((-0.695, -0.625), (0.305, 0.375)): f.put('body', sheet(draped(z0, z1, 0.85, 0.009, 2), 0.006, (0, 1.3, (z0 + z1) / 2)), cloth, NATION2)
    full = draped(-0.69, 0.37, 0.85, 0.009)
    for i, j in ((0, 1), (18, 17)):
        low = [row[i] for row in full]
        f.put('body', sheet([low, [geometry.lerp(p, row[j], 0.45) for p, row in zip(low, full)]], 0.006, (0, 1.3, -0.15)), cloth, NATION2)
        for p, q in zip(low, low[1:]):
            for t in (0.15, 0.65):
                x, y, z = geometry.lerp(p, q, t)
                f.put('body', ball((x, y - 0.012, z), 0.010, 0.010, 0.010, 5, 3), armour.GOLD)
                f.put('body', tube((x, y - 0.018, z), (x, y - 0.075, z), 0.008, 0.016, 5), cloth, NATION2)
        s = 1 if low[0][0] > 0 else -1
        for z, y in ((-0.46, 1.10), (-0.29, 1.32), (-0.03, 1.32), (0.14, 1.10)):
            x = max(abs(p[0]) for p in full[4]) + 0.002
            f.put('body', moved(plate(ring_points(0.075, 0.075, 14), 0.010, 0.016), multiply(translation((s * x, y, z)), rotation(0, 90 * s, 0))), armour.GOLD)
    # Headcloth
    rows = []
    for k in range(7):
        t = k / 6
        row = []
        for i in range(9):
            u = i / 8 * 2 - 1
            wide = 0.215 * (1 - 0.75 * t ** 2)
            y, z = 1.90 - 0.40 * t ** 1.3, 0.84 + 0.42 * t ** 0.6
            c = np.array((u * wide, 1.62, 0.92))
            d = np.array((0.0, y - 1.62, z - 0.92))
            lo, hi = 0.0, 1.6
            for _ in range(18):
                m = (lo + hi) / 2
                if _SKULL((c + d * m)[None])[0] < 0: lo = m
                else: hi = m
            row.append(tuple(c + d * (hi + 0.040 / np.linalg.norm(d))))
        rows.append(row)
    f.put('neck', sheet(rows, 0.008, (0, 1.6, 0.85)), cloth, NATION1)
    edge = [row[0] for row in rows] + rows[-1][1:-1] + [row[-1] for row in reversed(rows)]
    for a, b in zip(edge, edge[1:]): f.put('neck', tube(a, b, 0.010, 0.010, 5, caps=False), armour.GOLD)
    f.put('neck', moved(plate(ring_points(0.045, 0.045, 12), 0.010, 0.018), multiply(translation(add(rows[3][4], (0, 0.004, 0.006))), rotation(-28, 0, 0))), armour.GOLD)


def howdah(f):
    """Framed box of turned posts and woven panels, lashed on over the cloth"""
    x, y, z = mounts.HOWDAH_AT
    base = y + 0.30
    half = 0.36
    f.put('body', box((0, base, z), 0.80, 0.045, 0.80), kit.DARK_WOOD)
    for s in (-1, 1):
        for t in (-1, 1):
            f.put('body', tube((s * half, base - 0.05, z + t * half), (s * half, base + 0.36, z + t * half), 0.024, 0.020, 8), kit.DARK_WOOD)
            f.put('body', ball((s * half, base + 0.375, z + t * half), 0.026, 0.030, 0.026, 8, 5), armour.GOLD)
        for h in (0.09, 0.32):
            f.put('body', tube((s * half, base + h, z - half), (s * half, base + h, z + half), 0.016, 0.016, 6), kit.WOOD)
            f.put('body', tube((-half, base + h, z + s * half), (half, base + h, z + s * half), 0.016, 0.016, 6), kit.WOOD)
        cane = Leather((0.70, 0.56, 0.34))
        f.put('body', box((s * half, base + 0.205, z), 0.012, 0.21, 2 * half - 0.04), cane)
        f.put('body', box((0, base + 0.205, z + s * half), 2 * half - 0.04, 0.21, 0.012), cane)
        for i in range(5):
            k = -half + 0.12 * (i + 1)
            f.put('body', tube((s * (half + 0.008), base + 0.10, z + k), (s * (half + 0.008), base + 0.31, z + k), 0.007, 0.007, 4), kit.WOOD)
            f.put('body', tube((k, base + 0.10, z + s * (half + 0.008)), (k, base + 0.31, z + s * (half + 0.008)), 0.007, 0.007, 4), kit.WOOD)
        # A cloth over the rail
        f.put('body', box((s * (half + 0.016), base + 0.275, z), 0.014, 0.10, 0.44), scale(kit.WHITE, 0.9), NATION2)
        f.put('body', box((0, base + 0.275, z + s * (half + 0.016)), 0.44, 0.10, 0.014), scale(kit.WHITE, 0.9), NATION2)
        # Ropes under the belly
        rope = [(s * 0.40, base - 0.02, z + 0.02), (s * 0.545, 1.42, z + 0.02), (s * 0.560, 1.10, z + 0.02)]
        for a, b in zip(rope, rope[1:]): f.put('body', tube(a, b, 0.014, 0.014, 5, caps=False), (0.72, 0.60, 0.40))


def turban(f, cloth=kit.WHITE, team=NATION1, jewel=armour.GOLD):
    """Long cloth wound round and round"""
    volume = ell((0, 1.728, -0.016), 0.096, 0.082, 0.106)
    wraps = [ell((0.006 * (-1) ** i, 1.692 + 0.021 * i, -0.014), 0.118 - 0.010 * i, 0.021, 0.130 - 0.011 * i, (-12, 10, -9, 7)[i]) for i in range(4)]
    volume = melt(0.01, volume, chain([(0.02, 1.70, -0.125, 0.022, 0.010), (0.034, 1.60, -0.140, 0.026, 0.009), (0.038, 1.50, -0.150, 0.024, 0.008)]))
    def f0(p): return melt(0.008, volume, *wraps)(p) - 0.003 * np.sin(p[:, 1] * 210 + 26 * p[:, 0] * np.sign(p[:, 2]) + 8 * p[:, 2])
    f.sculpt(mesh(f0, (-0.15, 1.47, -0.18), (0.15, 1.84, 0.15), 760, 0.0062, 'turban'), _dyed(cloth), team, lambda p: (['head'] * len(p), ['torso'] * len(p), _ease((p[:, 1] - 1.52) / 0.09 + 0.5)))
    f.put('head', ball((0, 1.722, 0.124), 0.010, 0.014, 0.007, 8, 4), jewel)


def loincloth(f, color, team=PLAIN):
    _skirt_mesh(f, color, team, 1.05, 0.30, 0.170, 0.200, 9, 0.10, 620)


# --- Bows, spears

def bow(f, shape=kit.SELF_BOW, color=kit.WOOD):
    at = multiply(translation(add(kit.HAND_L, (0, 0, 0.03))), rotation(0, 62, -12))
    z = shape[0][1]
    half = _dense([(0, y, d - z) for y, d in shape])
    for s in (1, -1):
        for i, (a, b) in enumerate(zip(half, half[1:])):
            k = i / len(half)
            f.hold('foreL', tube((0, s * a[1], a[2]), (0, s * b[1], b[2]), 0.0165 - 0.009 * k, 0.0165 - 0.009 * (k + 1 / len(half)), 7, caps=False), color, at=at)
        f.hold('foreL', ball((0, s * half[-1][1], half[-1][2]), 0.0090, 0.018, 0.0090, 6, 3), Leather((0.86, 0.80, 0.66)), at=at)
    f.hold('foreL', tube((0, -0.055, 0), (0, 0.055, 0), 0.0195, 0.0195, 8), kit.LEATHER, at=at)
    tip_y, tip_z = half[-1][1], half[-1][2]
    f.hold('foreL', tube((0, -tip_y, tip_z), (0, tip_y, tip_z), 0.0032, 0.0032, 4), (0.88, 0.84, 0.72), at=at)


def arrow(f):
    at = kit._in_right_hand((78, 0, 0))
    f.hold('foreR', tube((0, -0.36, 0), (0, 0.36, 0), 0.0055, 0.0055, 5), Leather((0.80, 0.68, 0.46)), at=at)
    f.hold('foreR', plate([(-0.004, -0.02), (0.004, -0.02), (0.013, 0.012), (0, 0.065), (-0.013, 0.012)], 0.008), armour.STEEL, at=multiply(at, translation((0, 0.37, 0))))
    for turn in (0, 60, 120): f.hold('foreR', moved(box((0, -0.29, 0), 0.050, 0.090, 0.003), rotation(0, turn, 0)), scale(kit.WHITE, 0.9), NATION1, at=at)


def long_spear(f, head=kit.BRONZE, length=1.02, tail=0.78, butt=None, shaft=kit.WOOD, leaf=1.0, tassel=None):
    """Ash shaft, leaf-shaped socketed head with a ridge, a grip of cord and a bronze butt spike"""
    at = kit._in_right_hand((4, 0, 3))
    f.hold('foreR', tube((0, -tail, 0), (0, length, 0), 0.0145, 0.0125, 8), shaft, at=at)
    f.hold('foreR', tube((0, length - 0.09, 0), (0, length + 0.05, 0), 0.0165, 0.0095, 8), head, at=at)
    rows = [(0.02, 0.006), (0.075, 0.034 * leaf), (0.14, 0.027 * leaf), (0.21, 0.013 * leaf), (0.255, 0.0006)]
    solid = []
    for (y0, w0), (y1, w1) in zip(rows, rows[1:]):
        for s in (-1, 1):
            for z in (-1, 1):
                p = [(0, y0, z * 0.0085), (s * w0, y0, 0), (s * w1, y1, 0), (0, y1, z * 0.0085 * (1 if y1 < 0.25 else 0.1))]
                if s * z < 0: p.reverse()
                solid += [flat(p[0], p[1], p[2]), flat(p[0], p[2], p[3])]
    f.hold('foreR', solid, head, at=multiply(at, translation((0, length, 0))))
    f.hold('foreR', tube((0, -tail + 0.03, 0), (0, -tail - 0.12, 0), 0.0165, 0.003, 8), butt or kit.BRONZE, at=at)
    for i in range(7): f.hold('foreR', tube((0, -0.07 + 0.02 * i, 0), (0, -0.054 + 0.02 * i, 0), 0.0165, 0.0165, 8, caps=False), kit.LEATHER, at=at)
    if tassel is not None: f.hold('foreR', tube((0, length - 0.17, 0), (0, length - 0.05, 0), 0.040, 0.015, 9), kit.WHITE, tassel, at=at)


def sandals(f):
    """Caligae: a hobnailed sole and a net of straps up to the ankle"""
    for side, s in (('R', -1), ('L', 1)):
        sole = [(0.0, -0.074), (0.030, -0.052), (0.034, 0.03), (0.050, 0.105), (0.040, 0.165), (0.010, 0.184), (-0.026, 0.165), (-0.038, 0.10), (-0.030, 0.02), (-0.028, -0.052)]
        turned = [(s * a, -b) for a, b in sole]
        if s < 0: turned.reverse()
        f.put('shin' + side, moved(plate(turned[::-1], 0.012), multiply(translation((s * 0.111, 0.006, 0)), rotation(-90, 0, 0))), scale(kit.LEATHER, 0.6))
        straps = grow(_foot_volume(s), 0.0035)
        for low, high in ((0.112, 0.126), (0.086, 0.098)):
            f.sculpt(mesh(cut(straps, low=low, high=high), (min(s * 0.05, s * 0.18), low - 0.01, -0.10), (max(s * 0.05, s * 0.18), high + 0.01, 0.10), 60, 0.005, ('strap', side, low)), kit.LEATHER, bones='shin' + side, material=2)
        for z0, z1 in ((0.020, 0.034), (0.054, 0.068), (0.090, 0.103), (0.128, 0.140)):
            band = lambda p, z0=z0, z1=z1: np.maximum(np.maximum(straps(p), z0 - p[:, 2] - 0.15 * (p[:, 1] - 0.04)), p[:, 2] - z1 + 0.15 * (p[:, 1] - 0.04))
            f.sculpt(mesh(band, (min(s * 0.05, s * 0.18), -0.01, z0 - 0.03), (max(s * 0.05, s * 0.18), 0.12, z1 + 0.03), 50, 0.005, ('band', side, z0)), kit.LEATHER, bones='shin' + side, material=2)


# --- Units whose parts differ from the simple ones

def legion():
    from figure import SQUAD, Figure
    from rigs import HUMANOID
    import ancient
    import early
    f = Figure(HUMANOID)
    f.gear = 1.12
    body(f, (0.76, 0.55, 0.41), kit.WHITE, NATION1)
    _skirt_mesh(f, scale(kit.WHITE, 0.92), NATION1, 1.05, 0.43, 0.172, 0.222, 12, 0.085, 620)
    for side, s in (('R', -1), ('L', 1)):
        f.sculpt(mesh(_sleeve(s, 1.215, 0.060, s), (min(s * 0.12, s * 0.32), 1.19, -0.10), (max(s * 0.12, s * 0.32), 1.50, 0.10), 260, 0.007, 'sleeve legion' + side), _dyed(scale(kit.WHITE, 0.92)), NATION1, _arm(side))
    sandals(f)
    segmented_plate(f, armour.STEEL)
    belt(f, kit.LEATHER, out=0.016)
    apron(f)
    gallic_helmet(f, armour.STEEL)
    _crest(f, scale(kit.WHITE, 0.95), NATION2, height=0.085)
    ancient.baldric(f, kit.LEATHER, out=0.050, side=-1, studs=kit.BRONZE)
    early.scabbard(f)
    armour.scutum(f)
    if early.who() == 0: early.war_sword(f, 0.50)
    else: ancient.pilum(f)
    return f, SQUAD


UNITS = {'Legion': legion}


# --- What replaces what

_KIT = ('body', 'tunic', 'kilt', 'trousers', 'belt', 'cloak', 'short_hair', 'cropped_hair', 'beard', 'round_shield', 'loincloth', 'bow', 'arrow')
_ARMOUR = ('segmented_plate', 'gallic_helmet', '_crest', 'scutum', 'wild_hair', 'moustache', 'wool_hood', 'battle_axe', 'felling_axe', 'turban', 'long_spear')
_PROPS = ('straight_sword',)
_MOUNTS = ('horse', 'saddle_cloth', 'bridle', 'elephant', 'caparison', 'howdah')


def install():
    """Before units.py is imported, because its tables keep what they find. Seen from afar (level 0) everything stays simple."""
    def choice(simple, sculpted): return lambda *a, **k: (sculpted if geometry.LEVEL else simple)(*a, **k)
    import real_dress
    import guns
    import real_medieval
    import real_modern
    import real_powder
    import real_ships
    import real_steel
    import ships
    here = globals()
    for source, module, names in ((here, kit, _KIT), (here, armour, _ARMOUR), (here, props, _PROPS), (here, mounts, _MOUNTS),
                                  (vars(real_dress), kit, real_dress.KIT), (vars(real_dress), armour, real_dress.ARMOUR), (vars(real_dress), props, real_dress.PROPS), (vars(real_dress), mounts, real_dress.MOUNTS), (vars(real_ships), ships, real_ships.NAMES),
                                  (vars(real_medieval), armour, real_medieval.ARMOUR), (vars(real_medieval), props, real_medieval.PROPS), (vars(real_medieval), mounts, real_medieval.MOUNTS),
                                  (vars(real_powder), armour, real_powder.ARMOUR), (vars(real_powder), guns, real_powder.GUNS), (vars(real_modern), guns, real_modern.GUNS), (vars(real_modern), kit, real_modern.KIT), (vars(real_powder), ships, real_powder.SHIPS), (vars(real_steel), ships, real_steel.SHIPS)):
        for name in names: setattr(module, name, choice(getattr(module, name), source[name]))
    import outfits
    outfits.install()
    import classical
    for name, build in UNITS.items(): classical.UNITS[name] = choice(classical.UNITS[name], build)
