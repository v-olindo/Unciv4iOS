"""The realistic style, continued: mail, plate, helmets, shields, blades and mounts of the Medieval era. See real.py."""
from math import cos, exp, pi, sin
import numpy as np
import armour
import geometry
import kit
from figure import NATION1, NATION2, PLAIN
from geometry import Leather, Metal, Skin, add, ball, box, lerp, moved, multiply, plate, ring_points, rotation, scale, skin, smooth, translation, tube
from real import (BRASS, _BARREL, _FACE, _HORSE_HEAD, _NECK, _TORSO, _arm, _axe_head, _bust, _dyed, _ease, _facing, _haft, _hanging, _leg, _leg_volume, _lower, _neck, _over, _round_trunk, _skirt, _skirt_mesh, _sleeve, _strap, _tint, _trunk, sheet)
from real_dress import _aventail, _bowl, _dome, _feather, _lathe, _long_sleeves, _material, _yoke, split
from sculpt import both, carve, chain, cut, ell, grow, melt, mesh, waves

DARK = Metal((0.60, 0.59, 0.58))
CLOTH = scale(kit.WHITE, 0.92)
BLACK = (0.13, 0.12, 0.14)


def _rings(color):
    """Knitted iron. The rings are in the picture, see surfaces.py"""
    c = np.array(color)
    def paint(p, n): return c * (0.97 + 0.06 * waves(p))[:, None]
    paint.matter = 'mail'
    return paint


def _lacquer(color): return color if isinstance(color, geometry.Paint) else (Metal(color) if min(color) > 0.45 or color[0] > 0.6 else Leather(color))


# --- Close-fitting clothes under armour

def covered(f, color, team):
    """Sleeves to the wrist and hose to the ankle, of cloth or of mail"""
    iron = _material(color) == 3
    paint = _rings(DARK) if iron else _dyed(color)
    if iron:
        f.mailed = True
        f.sculpt(mesh(cut(grow(_TORSO, 0.016), low=1.34, high=1.545), (-0.28, 1.32, -0.17), (0.28, 1.56, 0.16), 320, 0.009, 'mail collar'), paint, team, _neck, 3)
    else:
        from real import upper
        upper(f, color, team)
    f.has_sleeves = False
    # What a coat and trousers hide would only show as specks where a crease dips under it
    f.later(0, lambda: _hose(f, color, team, iron, paint))


def _hose(f, color, team, iron, paint):
    for side, s in (('R', -1), ('L', 1)):
        if 'arms' in f.hidden: pass
        elif iron: f.sculpt(mesh(_sleeve(s, 0.930, 0.066, s), (min(s * 0.12, s * 0.36), 0.90, -0.12), (max(s * 0.12, s * 0.36), 1.50, 0.12), 420, 0.0075, ('mail arm', side)), paint, team, _arm(side), 3)
        else: _long_sleeves_one(f, color, team, side, s)
        if 'legs' in f.hidden: continue
        loose = lambda p: (0.009 if iron else 0.006) + 0.003 * np.sin(p[:, 1] * 60 + 7 * np.sin(p[:, 2] * 22 + s))
        f.sculpt(mesh(cut(grow(_leg_volume(s), loose), low=0.085), (min(-s * 0.02, s * 0.23), 0.06, -0.16), (max(-s * 0.02, s * 0.23), 1.05, 0.16), 420, 0.009, ('hose', side, iron)), paint, team, _leg(side), 3 if iron else _material(color))


def _long_sleeves_one(f, color, team, side, s, wide=0.060):
    f.has_sleeves = False
    f.sculpt(mesh(_sleeve(s, 0.930, wide, s), (min(s * 0.12, s * 0.36), 0.90, -0.12), (max(s * 0.12, s * 0.36), 1.50, 0.12), 340, 0.0075, ('tight sleeve', side, wide)), _dyed(color), team, _arm(side), _material(color))


def mail_sleeves(f, color=DARK, legs=True):
    if getattr(f, 'mailed', False): return
    for side, s in (('R', -1), ('L', 1)):
        f.sculpt(mesh(_sleeve(s, 0.960 if legs else 1.02, 0.069, s), (min(s * 0.12, s * 0.36), 0.93, -0.12), (max(s * 0.12, s * 0.36), 1.50, 0.12), 400, 0.0075, ('mail sleeve long', side, legs)), _rings(DARK), bones=_arm(side), material=3)
        if legs: f.sculpt(mesh(cut(grow(_leg_volume(s), 0.010), low=0.085), (min(-s * 0.02, s * 0.23), 0.06, -0.16), (max(-s * 0.02, s * 0.23), 1.05, 0.16), 420, 0.009, ('mail leg', side)), _rings(DARK), bones=_leg(side), material=3)


# --- Badges: strips of cloth that lie on what is under them

def _front_of(volume, x, y):
    lo, hi = 0.0, 0.40
    for _ in range(16):
        m = (lo + hi) / 2
        if volume(np.array([[x, y, m]]))[0] < 0: lo = m
        else: hi = m
    return hi


def _onto_front(volume, x, y, lift=0.006):
    """The point on the front of a volume, a little above it"""
    return x, y, _front_of(volume, x, y) + lift


def _badge(f, volume, x0, x1, y0, y1, color, team, bone='torso', lift=0.007):
    across, up = max(2, int((x1 - x0) / 0.022)), max(2, int((y1 - y0) / 0.022))
    f.put(bone, sheet([[(x, y, _front_of(volume, x, y) + lift) for x in (x0 + (x1 - x0) * i / across for i in range(across + 1))] for y in (y0 + (y1 - y0) * j / up for j in range(up + 1))], 0.004, (0, (y0 + y1) / 2, 0)), color, team)


def _cross(f, volume, y, tall, wide, thick, team, bone='torso', lift=0.007):
    _badge(f, volume, -thick, thick, y - tall * 0.62, y + tall * 0.38, CLOTH, team, bone, lift)
    for s in (-1, 1): _badge(f, volume, *sorted((s * thick, s * wide)), y - thick, y + thick, CLOTH, team, bone, lift)


def surcoat(f, team=NATION1, cross=NATION2, length=0.46):
    """Linen coat over the mail: slit for riding, edged in the second colour, a cross on the chest"""
    f.armoured = True
    volume = _bust(0.027, collar=1.470)
    f.sculpt(mesh(volume, (-0.31, 0.96, -0.21), (0.31, 1.52, 0.19), 760, 0.009, 'surcoat'), _dyed(CLOTH), team, _trunk)
    _skirt_mesh(f, CLOTH, team, 1.050, length, 0.190, 0.262, 10, 0.090, 760, 0.82, (0.030, CLOTH, cross))
    _cross(f, volume, 1.300, 0.230, 0.080, 0.017, cross)


# --- Armour of small plates

def _lames(f, low, high, color, count, out, across=32, bone='torso', shape=None, lace=None, every=2):
    """Rows of upright plates, each lying over the edge of the next one; [lace]: (colour, team) of the cords that show between rows"""
    h, around = (high - low) / count, shape or _round_trunk
    steps = [2 * pi * i / 22 for i in range(23)]
    f.put(bone, smooth(_facing(skin([[around(low + (high - low) * k / 3, out - 0.002, a) for a in steps] for k in range(4)], None, False), (0, (low + high) / 2, 0))), scale(color, 0.60))
    f.fine = True
    for i in range(count):
        y0, y1, solids = low + h * i - h * 0.12, low + h * (i + 1) - h * 0.10, ([], [])
        for j in range(across):
            a, b = 2 * pi * (j + 0.06) / across, 2 * pi * (j + 1.02) / across
            p, q, r, t = around(y0, out + 0.0075, a), around(y0, out + 0.0035, b), around(y1, out + 0.0010, b), around(y1, out + 0.0045, a)
            solids[(j + i) % 2].extend(_facing([geometry.flat(p, q, r), geometry.flat(p, r, t)], (0, (y0 + y1) / 2, 0)))
        for k, solid in enumerate(solids): f.put(bone, solid, scale(color, 0.94 + 0.07 * k))
        if lace and i % every == 0 and i: f.put(bone, sheet([[around(y0 + d, out + 0.010, a) for a in steps] for d in (0.002, 0.014)], 0.003, (0, y0, 0)), *lace)
    f.fine = False


def _split_skirt(y, out, a):
    r = 0.196 + 0.18 * max(0.0, 1.05 - y)
    return (r + out) * sin(a), y, (r + out) * 0.82 * cos(a)


def _shoulder_board(f, color, lace, rows=5, wide=0.092, drop=0.040, far=0.262):
    """Laced plates hanging over the upper arm"""
    for side, s in (('R', -1), ('L', 1)):
        for k in range(rows):
            top, x = 1.452 - drop * k, far - 0.026 + 0.009 * k + 0.014 * min(k, 1)
            line = [wide * (i / 6 * 2 - 1) for i in range(7)]
            def at(y, e): return [(s * (x + e - 2.6 * z * z), y, z) for z in line]
            f.put('arm' + side, sheet([at(top, 0), at(top - drop * 0.6, 0.007), at(top - drop * 1.12, 0.010)], 0.005, (0, top, 0)), scale(color, 0.90 + 0.12 * (k % 2)))
            if lace: f.put('arm' + side, sheet([at(top - drop * 0.86, 0.0115), at(top - drop * 1.10, 0.0130)], 0.003, (0, top, 0)), *lace)


def lamellar(f, color=(0.42, 0.14, 0.12), lace=kit.WHITE, team=NATION1):
    """Small plates laced in rows: a coat to the thigh, boards over the shoulders"""
    f.armoured = True
    metal, cords = _lacquer(color), (scale(lace, 0.90), team)
    _yoke(f, scale(metal, 0.74), 'scale yoke')
    _lames(f, 1.000, 1.400, metal, 7, 0.024, lace=cords)
    _lames(f, 0.735, 1.030, metal, 5, 0.004, 30, 'hips', _split_skirt, cords)
    f.put('hips', _lathe([(0.742, 0.254, 0.210), (0.738, 0.264, 0.219), (0.718, 0.266, 0.221), (0.714, 0.254, 0.210)]), *cords)
    _shoulder_board(f, metal, cords)


def plate_cuirass(f, color=armour.STEEL, tassets=True):
    """Breastplate with a keel, backplate, and hoops over the belly"""
    f.armoured = True
    chest = melt(0.05, _TORSO, ell((0, 1.265, 0.070), 0.120, 0.125, 0.082))
    keel = lambda p: 0.022 + 0.009 * np.exp(-np.abs(p[:, 0]) / 0.016) * (p[:, 2] > 0) + 0.012 * np.clip((1.075 - p[:, 1]) / 0.04, 0, 1) ** 2
    volume = cut(grow(chest, keel), low=1.030, high=lambda p: 1.462 - 0.050 * np.exp(-((p[:, 0] / 0.07) ** 2)) * (p[:, 2] > 0) - 0.55 * np.maximum(np.abs(p[:, 0]) - 0.135, 0))
    f.sculpt(mesh(volume, (-0.29, 1.01, -0.19), (0.29, 1.49, 0.22), 1100, 0.0085, 'plate'), color, bones='torso', material=3)
    f.put('torso', _lathe([(1.450, 0.094, 0.088, -0.010), (1.480, 0.076, 0.072, -0.010), (1.512, 0.074, 0.070, -0.006), (1.516, 0.079, 0.075, -0.006), (1.521, 0.074, 0.070, -0.006)]), scale(color, 0.94))
    for i in range(3):
        y, r = 1.045 - 0.034 * i, 0.194 + 0.009 * i
        f.put('hips', _lathe([(y, r, r * 0.80), (y - 0.030, r + 0.008, (r + 0.008) * 0.80), (y - 0.040, r + 0.011, (r + 0.011) * 0.80), (y - 0.042, r + 0.004, (r + 0.004) * 0.80)], 26), scale(color, 0.92 + 0.07 * (i % 2)))
    for s in (-1, 1):
        f.put('torso', _strap([(s * 0.118, 1.440, 0.108), (s * 0.114, 1.478, 0.070), (s * 0.110, 1.503, 0.010), (s * 0.110, 1.492, -0.050), (s * 0.116, 1.440, -0.105)], 0.030, (0, 1.36, 0)), kit.LEATHER)
        if tassets:
            for i in range(4):
                y, e = 0.945 - 0.052 * i, 0.006 * i
                arc = [s * (0.12 + 0.78 * k / 6) for k in range(7)]
                f.put('hips', sheet([[((0.216 + e + d) * sin(a), y - h, (0.216 + e + d) * 0.82 * cos(a)) for a in arc] for h, d in ((0, 0), (0.034, 0.008), (0.060, 0.010))], 0.005, (0, y, 0)), scale(color, 0.92 + 0.07 * (i % 2)))


# --- Helmets

def _coif(f, low=1.500): _aventail(f, DARK, low)


def great_helm(f, color=armour.STEEL):
    """Riveted plates round the whole head, flat on top; brass cross over the sights, breaths on the right"""
    rows = [(1.490, 0.114, 0.134, 0.006), (1.560, 0.110, 0.130, 0.004), (1.652, 0.108, 0.127, 0.0), (1.655, 0.112, 0.131, 0.0), (1.730, 0.105, 0.121, -0.004), (1.790, 0.092, 0.105, -0.008), (1.790, 0.092, 0.105, -0.008), (1.800, 0.060, 0.070, -0.008), (1.803, 0.002, 0.002, -0.008)]
    f.put('head', _lathe(rows, 26), color)
    def on(y, a, out=0.003):
        w, d, z = (np.interp(y, [r[0] for r in rows[:6]], [r[i] for r in rows[:6]]) for i in (1, 2, 3))
        return float((w + out) * sin(a)), y, float(z + (d + out) * cos(a))
    arc = [-1.10 + 2.20 * i / 10 for i in range(11)]
    f.put('head', sheet([[on(1.668, a, 0.006) for a in arc], [on(1.690, a, 0.006) for a in arc]], 0.004, (0, 1.67, 0)), BRASS)
    f.put('head', sheet([[on(y, a, 0.006) for a in (-0.085, 0, 0.085)] for y in (1.500, 1.56, 1.62, 1.66, 1.72, 1.785)], 0.004, (0, 1.65, 0)), BRASS)
    for s in (-1, 1):
        slit = [s * (0.15 + 0.62 * i / 4) for i in range(5)]
        f.put('head', sheet([[on(1.641, a, 0.0045) for a in slit], [on(1.653, a, 0.0045) for a in slit]], 0.002, (0, 1.64, 0)), (0.03, 0.03, 0.035))
        for i in range(4):
            for j in range(3): f.put('head', ball(on(1.540 + 0.026 * j, s * (0.26 + 0.14 * i), 0.001), 0.0042, 0.0042, 0.0030, 5, 3), (0.04, 0.04, 0.045))
    for i in range(12): f.put('head', ball(on(1.700, 1.30 + 3.68 * i / 11, 0.001), 0.0042, 0.0042, 0.0042, 5, 3), scale(color, 1.1))


def bascinet(f, color=armour.STEEL, coif=armour.DARK_STEEL):
    """Tall skull drawn to a point behind, brow rim, mail laced to its edge and spread over the shoulders"""
    skull = carve(0.008, cut(melt(0.03, ell((0, 1.685, -0.014), 0.103, 0.118, 0.120), chain([(0, 1.77, -0.035, 0.060), (0, 1.830, -0.060, 0.024), (0, 1.858, -0.070, 0.006)]), chain([(0, 1.67, -0.030, 0.101, 0.104), (0, 1.575, -0.030, 0.099, 0.100)])), low=1.560),
                  ell((0, 1.585, 0.105), 0.064, 0.098, 0.090))
    f.sculpt(mesh(skull, (-0.13, 1.54, -0.16), (0.13, 1.88, 0.13), 640, 0.006, 'bascinet'), color, bones='head', material=3)
    _mail_cape(f)


def _mail_cape(f):
    volume = melt(0.03, carve(0.012, chain([(0, 1.640, -0.022, 0.097, 0.108), (0, 1.560, -0.018, 0.096, 0.104), (0, 1.510, -0.014, 0.100, 0.096)]), ell((0, 1.640, 0.100), 0.056, 0.080, 0.085)),
                  cut(grow(_TORSO, lambda p: 0.036 + 0.006 * np.sin(np.arctan2(p[:, 0], p[:, 2]) * 11)), low=1.375, high=1.50), *both(lambda s: cut(ell((s * 0.185, 1.405, 0), 0.076, 0.076, 0.078), low=1.375)))
    f.sculpt(mesh(volume, (-0.30, 1.35, -0.21), (0.30, 1.68, 0.19), 700, 0.0085, 'mail cape'), _rings(DARK), bones=lambda p: (['head'] * len(p), ['torso'] * len(p), _ease((p[:, 1] - 1.52) / 0.08 + 0.5)), material=3)


def kettle_hat(f, color=armour.STEEL):
    """Iron hat: a riveted bowl over a broad sloping brim"""
    under = [[(r * sin(2 * pi * i / 24), y, -0.008 + r * 1.08 * cos(2 * pi * i / 24)) for i in range(24)] for y, r in ((1.700, 0.092), (1.664, 0.156))]
    f.put('head', _facing(skin(under, caps=False), (0, 9, 0)), scale(color, 0.45))
    f.put('head', _lathe([(1.660, 0.156, 0.168, -0.008), (1.665, 0.160, 0.172, -0.008), (1.684, 0.128, 0.142, -0.008), (1.702, 0.103, 0.118, -0.008), (1.702, 0.103, 0.118, -0.008), (1.745, 0.099, 0.113, -0.008), (1.780, 0.082, 0.094, -0.008), (1.803, 0.050, 0.057, -0.008), (1.812, 0.002, 0.002, -0.008)], 26), color)
    f.put('head', _lathe([(1.703, 0.103, 0.118, -0.008), (1.705, 0.1065, 0.1215, -0.008), (1.720, 0.1055, 0.1205, -0.008), (1.722, 0.101, 0.116, -0.008)], 26), scale(color, 0.84))
    for i in range(12):
        a = 2 * pi * i / 12
        f.put('head', ball((0.107 * sin(a), 1.7125, -0.008 + 0.122 * cos(a)), 0.0045, 0.0045, 0.0045, 5, 3), scale(color, 1.1))
    for a in (0.0, pi / 2): f.put('head', _strap([(0.103 * k * cos(a), y, -0.008 + 0.118 * k * sin(a)) for k, y in ((-0.99, 1.725), (-0.82, 1.783), (-0.5, 1.806), (0, 1.815), (0.5, 1.806), (0.82, 1.783), (0.99, 1.725))], 0.014, (0, 1.70, -0.008)), scale(color, 0.84))
    for s in (-1, 1): f.put('head', _strap([(s * 0.090, 1.690, 0.010), (s * 0.079, 1.600, 0.030), (s * 0.044, 1.545, 0.055), (0, 1.532, 0.064)], 0.012, (0, 1.62, 0)), kit.LEATHER)


def turban_helmet(f, color=armour.STEEL):
    """Fluted steel drawn to a finial, a cloth wound round the brow, mail to the shoulders"""
    count, rows = 48, [(1.690, 0.103, 0.118), (1.740, 0.103, 0.116), (1.790, 0.088, 0.098), (1.830, 0.060, 0.067), (1.860, 0.032, 0.036), (1.885, 0.012, 0.013), (1.930, 0.006, 0.006), (1.935, 0.001, 0.001)]
    rings = [[(w * (1 + 0.035 * k * cos(16 * 2 * pi * i / count)) * sin(2 * pi * i / count), y, -0.012 + d * (1 + 0.035 * k * cos(16 * 2 * pi * i / count)) * cos(2 * pi * i / count)) for i in range(count)] for (y, w, d), k in zip(rows, (0.4, 1, 1, 1, 0.6, 0, 0, 0))]
    f.put('head', smooth(_facing(skin(rings, caps=False), (0, 1.70, -0.012))), color)
    f.put('head', ball((0, 1.900, -0.012), 0.012, 0.012, 0.012, 8, 5), BRASS)
    def wound(p):
        x, y, z = p[:, 0], p[:, 1] - 1.700 - 0.06 * p[:, 2], (p[:, 2] + 0.012) / 1.12
        a, r = np.arctan2(x, z), np.hypot(x, z)
        return np.hypot((r - 0.108) / 0.026, y / 0.034) * 0.028 - 0.028 + 0.0040 * np.sin(y * 190 + 5 * np.sin(a * 2) + 3 * a)
    f.sculpt(mesh(wound, (-0.16, 1.64, -0.18), (0.16, 1.76, 0.17), 560, 0.006, 'wound cloth'), _dyed(CLOTH), NATION1, 'head')
    f.put('head', moved(plate([(-0.006, -0.075), (0.006, -0.075), (0.010, 0.0), (0.006, 0.040), (-0.006, 0.040), (-0.010, 0.0)], 0.006), multiply(translation((0, 1.690, 0.140)), rotation(-14, 0, 0))), color)
    _coif(f)


def eagle_helmet(f):
    """Cuauhtli: a feathered eagle's head of wood and quilted cotton, the warrior looking out of the beak"""
    brown, beak = np.array((0.36, 0.24, 0.14)), Leather((0.92, 0.70, 0.22))
    shell = carve(0.010, melt(0.03, ell((0, 1.705, -0.020), 0.116, 0.118, 0.130), ell((0, 1.735, 0.080), 0.072, 0.050, 0.060), chain([(0, 1.62, -0.050, 0.100, 0.080), (0, 1.53, -0.055, 0.098, 0.070)])), ell((0, 1.605, 0.120), 0.064, 0.088, 0.110))
    ruffled = grow(shell, lambda p: 0.0045 * np.abs(np.sin(p[:, 1] * 95 + 2.6 * np.sin(np.arctan2(p[:, 0], p[:, 2]) * 9))))
    f.sculpt(mesh(ruffled, (-0.15, 1.45, -0.18), (0.15, 1.85, 0.17), 900, 0.0065, 'eagle'), lambda p, n: brown * (0.80 + 0.45 * np.abs(np.sin(p[:, 1] * 95 + 2.6 * np.sin(np.arctan2(p[:, 0], p[:, 2]) * 9))))[:, None], bones='head', material=4)
    f.sculpt(mesh(chain([(0, 1.738, 0.110, 0.046, 0.034), (0, 1.732, 0.165, 0.036, 0.030), (0, 1.708, 0.212, 0.022, 0.022), (0, 1.668, 0.228, 0.006)]), (-0.07, 1.64, 0.07), (0.07, 1.80, 0.26), 260, 0.006, 'eagle beak'), beak, bones='head', material=2)
    f.sculpt(mesh(chain([(-0.060, 1.575, 0.050, 0.012), (-0.034, 1.535, 0.110, 0.014), (0, 1.522, 0.150, 0.014), (0.034, 1.535, 0.110, 0.014), (0.060, 1.575, 0.050, 0.012)]), (-0.09, 1.49, 0.02), (0.09, 1.61, 0.18), 200, 0.006, 'eagle jaw'), beak, bones='head', material=2)
    for s in (-1, 1):
        f.put('head', ball((s * 0.066, 1.752, 0.098), 0.017, 0.017, 0.015, 9, 6), Skin((0.92, 0.80, 0.30)))
        f.put('head', ball((s * 0.071, 1.753, 0.110), 0.008, 0.009, 0.006, 6, 4), Skin((0.03, 0.03, 0.03)))
    for i in range(9):
        lean = (i - 4) * 13
        f.put('head', _feather(multiply(translation((lean * -0.0008, 1.790, -0.070)), rotation(-38, 0, -lean)), 0.25 - 0.004 * abs(lean) * 0.5, 0.021, 0.05), CLOTH, NATION2 if i % 2 else NATION1)


def morion(f, color=armour.STEEL):
    """High comb, brim turned up to a point before and behind, a row of brass rivets"""
    _bowl(f, color, _dome(1.690, 1.812), scale(color, 0.85))
    count, rows = 40, []
    for t in (0.0, 0.35, 0.7, 1.0):
        row = []
        for i in range(count + 1):
            a = 2 * pi * i / count
            c = abs(cos(a))
            wide, deep = 0.101 + 0.062 * t, 0.116 + (0.044 + 0.052 * c ** 7) * t
            row.append((wide * sin(a), 1.694 - 0.030 * t * (1 - c ** 2) + 0.070 * t * t * c ** 5, -0.012 + deep * cos(a)))
        rows.append(row)
    f.put('head', sheet(rows, 0.004, (0, 1.2, 0), back=True), scale(color, 0.94))
    spine = [(-1.25 + 2.5 * i / 12) for i in range(13)]
    comb = [[(x * 0.5 * (1 - k), 1.700 + (0.108 + 0.042 * k) * cos(b), -0.014 + (0.112 + 0.034 * k) * sin(b)) for b in spine] for k, x in ((0, 0.014), (1, 0.0))]
    for s in (-1, 1): f.put('head', _facing(skin([[(s * x, y, z) for x, y, z in row] for row in comb], None, False), (-s * 9, 1.8, 0)), color)
    for i in range(14):
        a = 2 * pi * i / 14
        f.put('head', ball((0.106 * sin(a), 1.704, -0.013 + 0.121 * cos(a)), 0.006, 0.006, 0.006, 6, 4), BRASS)


def plumed_beret(f):
    """Tellerbarett: a broad slashed plate of felt with ostrich feathers"""
    volume = melt(0.02, ell((0.012, 1.742, -0.012), 0.168, 0.026, 0.172, -5), ell((0, 1.728, -0.012), 0.104, 0.052, 0.116))
    felt = grow(volume, lambda p: 0.004 * np.sin(np.arctan2(p[:, 0], p[:, 2]) * 12))
    top, slashes = mesh(felt, (-0.20, 1.66, -0.22), (0.22, 1.82, 0.20), 620, 0.0068, 'beret plate'), lambda p: np.where(np.hypot(p[:, 0], p[:, 2]) > 0.118, np.cos(np.arctan2(p[:, 0], p[:, 2]) * 12) - 0.35, -1.0)
    for part, team in zip(split(top, slashes), (NATION1, NATION2)): f.sculpt(part, _dyed(CLOTH), team, 'head')
    for k, (turn, lean, team) in enumerate(((-28, -52, NATION2), (6, -62, PLAIN), (38, -56, NATION2))):
        for wide, length, fall in ((0.040, 0.30, 0.10), (0.030, 0.31, 0.13)): f.put('head', _feather(multiply(translation((0.045 - 0.03 * k, 1.752, -0.030)), rotation(lean, turn, 0)), length, wide, fall), (0.92, 0.90, 0.84), team)


# --- Blades

def _blade(f, at, line, thick, metal, turn=70):
    """[line]: (height, back edge, cutting edge). Ground from a ridge to both edges."""
    solid = []
    for (y0, b0, c0), (y1, b1, c1) in zip(line, line[1:]):
        m0, m1 = (b0 + c0) / 2, (b1 + c1) / 2
        for z in (-1, 1):
            for e0, e1 in ((b0, b1), (c0, c1)):
                for tri in (((m0, y0, z * thick), (e0, y0, 0), (e1, y1, 0)), ((m0, y0, z * thick), (e1, y1, 0), (m1, y1, z * thick * (0.2 if y1 == line[-1][0] else 1)))):
                    t = geometry.flat(*tri)
                    solid.append(t if t[0][1][2] * z >= 0 else geometry.flat(tri[1], tri[0], tri[2]))
    f.hold('foreR', solid, metal, at=multiply(at, rotation(0, turn, 0)))


def _grip(f, at, low, high, color, r=0.0145):
    count = max(3, int((high - low) / 0.020))
    for i in range(count): f.hold('foreR', ball((0, low + (high - low) * (i + 0.5) / count, 0), r, 0.0125, r, 8, 4), color, at=at)


def long_sword(f, metal=armour.STEEL, length=0.86):
    """Hand-and-a-half sword: tapering blade, straight cross, wheel pommel"""
    at = kit._in_right_hand((22, -30, 14))
    _blade(f, at, [(0.060, -0.026, 0.026), (length * 0.5, -0.021, 0.021), (length * 0.92, -0.013, 0.013), (length + 0.06, -0.001, 0.001)], 0.0050, metal)
    _grip(f, at, -0.115, 0.045, Leather((0.26, 0.15, 0.10)))
    side = multiply(at, rotation(0, 70, 0))
    f.hold('foreR', tube((-0.100, 0.052, 0), (0.100, 0.052, 0), 0.0095, 0.0095, 8), armour.DARK_STEEL, at=side)
    for s in (-1, 1): f.hold('foreR', ball((s * 0.100, 0.052, 0), 0.013, 0.011, 0.011, 7, 4), armour.DARK_STEEL, at=side)
    f.hold('foreR', moved(plate(ring_points(0.026, 0.026, 14), 0.022, 0.006), translation((0, -0.136, 0))), BRASS, at=side)


def leaf_sword(f, metal=Metal((0.62, 0.63, 0.67))):
    at = kit._in_right_hand((22, -30, 14))
    _blade(f, at, [(0.060, -0.020, 0.020), (0.18, -0.022, 0.022), (0.34, -0.040, 0.040), (0.46, -0.052, 0.052), (0.55, -0.040, 0.040), (0.65, -0.001, 0.001)], 0.0060, metal)
    _grip(f, at, -0.070, 0.045, kit.DARK_WOOD)
    f.hold('foreR', ball((0, 0.054, 0), 0.038, 0.012, 0.022, 10, 5), BRASS, at=multiply(at, rotation(0, 70, 0)))
    f.hold('foreR', ball((0, -0.086, 0), 0.028, 0.014, 0.028, 10, 5), BRASS, at=at)


def curved_sabre(f, blade=Metal((0.80, 0.78, 0.76))):
    """Single-edged, curved, broadened towards the point"""
    at = kit._in_right_hand((24, -30, 14))
    line = []
    for i in range(9):
        t = i / 8
        bow, wide = 0.115 * t ** 2.2, 0.017 * (1 + 0.25 * sin(pi * min(1, t * 1.15))) if i < 8 else 0.001
        line.append((0.060 + 0.66 * t, bow - wide, bow + wide))
    _blade(f, at, line, 0.0048, Metal(blade))
    _grip(f, at, -0.070, 0.045, kit.DARK_WOOD)
    side = multiply(at, rotation(0, 70, 0))
    f.hold('foreR', tube((-0.062, 0.054, 0), (0.062, 0.054, 0), 0.008, 0.008, 7), BRASS, at=side)
    f.hold('foreR', tube((0, -0.070, 0), (-0.024, -0.100, 0), 0.014, 0.012, 8), BRASS, at=side)


def katana(f):
    at = kit._in_right_hand((24, -30, 14))
    line = []
    for i in range(9):
        t = i / 8
        bow = -0.055 * t ** 1.7
        line.append((0.072 + 0.70 * t, bow - 0.0135, bow + 0.0135) if i < 8 else (0.772, bow - 0.010, bow - 0.008))
    _blade(f, at, line, 0.0044, armour.STEEL)
    _grip(f, at, -0.150, 0.055, scale(kit.WHITE, 0.8))
    for i in range(6): f.hold('foreR', ball((0, -0.130 + 0.032 * i, 0), 0.0155, 0.006, 0.0155, 8, 4), CLOTH, NATION1, at)
    f.hold('foreR', moved(plate(ring_points(0.037, 0.037, 16), 0.007), multiply(translation((0, 0.064, 0)), rotation(90, 0, 0))), BRASS, at=at)


def dane_axe(f): _axe_head(f, _haft(f, -0.42, 0.66, (14, -90, 10)), 0.61, armour.STEEL, 1.35)


# --- Shields

def _bent(half, high, low, bend, up=9, across=8):
    """Rows of points on a board bent round the body. [half]: half width at a height."""
    return [[(x, y, bend(x)) for x in (half(y) * (i / across * 2 - 1) for i in range(across + 1))] for y in (high + (low - high) * j / up for j in range(up + 1))]


def heater_shield(f):
    """Lime wood under gesso and leather, bent to the body, with the cross of the realm"""
    at = kit._on_left_arm(0.0)
    bend = lambda x: 0.050 - 1.15 * x * x
    half = lambda y: 0.200 * (1 - max(0.0, (0.06 - y) / 0.375) ** 1.9) + 0.002
    rows = _bent(half, 0.240, -0.312, bend, 11)
    f.hold('foreL', sheet(rows, 0.011, (0, 0, -5)), CLOTH, NATION1, at)
    f.hold('foreL', _facing(skin([[(x, y, z - 0.012) for x, y, z in row] for row in rows], None, False), (0, 0, 9)), kit.WOOD, at=at)
    from real import _behind
    _behind(f, at, 0.115, 0.20, bend(0) - 0.026)
    border = rows[0] + [row[-1] for row in rows[1:]] + [row[0] for row in reversed(rows[1:])]
    for a, b in zip(border, border[1:] + border[:1]): f.hold('foreL', tube(add(a, (0, 0, -0.005)), add(b, (0, 0, -0.005)), 0.0085, 0.0085, 5, caps=False), armour.DARK_STEEL, at=at)
    def strip(points): f.hold('foreL', sheet([[(x, y, bend(x) + 0.004) for x, y in row] for row in points], 0.005, (0, 0, -5)), CLOTH, NATION2, at)
    strip([[(x, y) for x in (-0.024, 0, 0.024)] for y in (0.234, 0.12, 0.0, -0.12, -0.22, -0.285)])
    for s in (-1, 1): strip([[(s * x, y) for x in (0.024, 0.07, 0.11, 0.15, 0.193)] for y in (0.108, 0.060)])


def pavise(f):
    """Archer's wall, carried on the back: a board with a hollow keel down the middle, painted and tarred"""
    bend = lambda x: 0.034 * exp(-(x / 0.055) ** 2) - 0.45 * x * x
    at = multiply(translation((0, 1.13, -0.225)), rotation(4, 180, 0))
    half = lambda y: 0.215 - 0.02 * max(0.0, (y - 0.30) / 0.1) - 0.02 * max(0.0, (-0.36 - y) / 0.1)
    rows = _bent(half, 0.370, -0.430, bend, 5, 12)
    f.put('torso', moved(sheet(rows, 0.014, (0, 0, -5)), at), CLOTH, NATION1)
    f.put('torso', moved(_facing(skin([[(x, y, z - 0.015) for x, y, z in row] for row in rows], None, False), (0, 0, 9)), at), kit.WOOD)
    border = rows[0] + [row[-1] for row in rows[1:]] + list(reversed(rows[-1][:-1])) + [row[0] for row in reversed(rows[1:-1])]
    for a, b in zip(border, border[1:] + border[:1]): f.put('torso', moved(tube(a, b, 0.010, 0.010, 5, caps=False), at), kit.LEATHER)
    for s in (-1, 1): f.put('torso', moved(sheet([[(s * x, y, bend(x) + 0.005) for x in (0.085, 0.13, 0.175)] for y in (0.32, 0.0, -0.36)], 0.005, (0, 0, -5)), at), CLOTH, NATION2)
    f.put('torso', _strap([_round_trunk(1.42, 0.034, -0.50), _round_trunk(1.30, 0.040, 0.05), _round_trunk(1.14, 0.036, 0.75)], 0.032, (0, 1.30, 0)), kit.LEATHER)


# --- Landsknecht and samurai

def slashed_clothes(f, color=(0.92, 0.80, 0.30)):
    """Sleeves and breeches cut to ribbons over a lining of the other colour, tied into puffs"""
    def puffs(rows, name, side, count, low, high, bones, triangles):
        volume = chain(rows)
        xs, ys, zs = [r[0] for r in rows][::-1], [r[1] for r in rows][::-1], [r[2] for r in rows][::-1]
        def angle(p): return np.arctan2(p[:, 0] - np.interp(p[:, 1], ys, xs), p[:, 2] - np.interp(p[:, 1], ys, zs))
        m = mesh(grow(volume, lambda p: 0.006 * np.cos(angle(p) * count)), low, high, triangles, 0.0075, (name, side))
        for part, team in zip(split(m, lambda p: np.cos(angle(p) * count) + 0.15), (NATION2, NATION1)): f.sculpt(part, _dyed(CLOTH), team, bones)
    for side, s in (('R', -1), ('L', 1)):
        puffs([(s * 0.196, 1.430, 0, 0.056), (s * 0.214, 1.365, 0, 0.084), (s * 0.224, 1.275, 0, 0.055), (s * 0.234, 1.205, 0, 0.078), (s * 0.241, 1.125, 0, 0.048), (s * 0.245, 1.060, 0.002, 0.064), (s * 0.249, 0.960, 0.006, 0.036)], 'slashed arm', side, 7,
              (min(s * 0.11, s * 0.34), 0.91, -0.12), (max(s * 0.11, s * 0.34), 1.52, 0.12), _arm(side), 560)
        puffs([(s * 0.100, 0.960, -0.004, 0.090), (s * 0.106, 0.840, 0.002, 0.112), (s * 0.108, 0.715, 0.004, 0.074), (s * 0.110, 0.620, 0.004, 0.092), (s * 0.110, 0.500, 0.004, 0.056)], 'slashed leg', side, 8,
              (min(-s * 0.04, s * 0.25), 0.42, -0.14), (max(-s * 0.04, s * 0.25), 1.07, 0.14), _leg(side), 620)
        f.put('shin' + side, _lathe([(0.480, 0.054, 0.058, 0.002), (0.482, 0.060, 0.064, 0.002), (0.462, 0.061, 0.065, 0.002), (0.460, 0.054, 0.058, 0.002)], 14, (s * 0.110, 0)), color)


def samurai_armour(f):
    """O-yoroi: lacquered lames laced with silk, great shoulder boards, a skirt of four boards, splinted sleeves and shins"""
    f.armoured = True
    lacquer, silk = Leather(BLACK), (CLOTH, NATION1)
    _yoke(f, lacquer, 'scale yoke')
    _lames(f, 1.000, 1.385, lacquer, 7, 0.026, 26, lace=silk, every=1)
    _shoulder_board(f, lacquer, silk, 6, 0.125, 0.043, 0.272)
    for k in range(4):
        middle = pi / 2 * k + pi / 4
        for i in range(5):
            y, r = 0.995 - 0.055 * i, 0.196 + 0.017 * i
            arc = [middle + 0.70 * (j / 6 * 2 - 1) for j in range(7)]
            def at(h, d): return [((r + d) * sin(a), y - h, (r + d) * 0.86 * cos(a)) for a in arc]
            f.put('hips', sheet([at(0, 0), at(0.040, 0.012), at(0.060, 0.014)], 0.005, (0, y, 0)), scale(lacquer, 0.90 + 0.25 * (i % 2)))
            f.put('hips', sheet([at(0.034, 0.0145), at(0.056, 0.0175)], 0.003, (0, y, 0)), *silk)
    _long_sleeves(f, CLOTH, NATION2, 0.960, 0.072, 'robe sleeve narrow')
    for side, s in (('R', -1), ('L', 1)):
        for i in range(5):
            a = s * (0.5 + 0.55 * i)
            p, q = [(s * x + r * sin(a), y, z + r * cos(a)) for x, y, z, r in ((0.244, 1.105, 0.002, 0.050), (0.249, 0.950, 0.006, 0.042))]
            f.put('fore' + side, _strap([p, lerp(p, q, 0.5), q], 0.018, (s * 0.247, 1.03, 0.004)), lacquer)
        f.sculpt(mesh(_shin_guard(s), (min(s * 0.03, s * 0.19), 0.09, -0.06), (max(s * 0.03, s * 0.19), 0.58, 0.10), 300, 0.0080, 'greave' + side), lacquer, bones='shin' + side, material=2)


def _shin_guard(s):
    volume = grow(_leg_volume(s), 0.032)
    return lambda p: np.maximum(np.maximum(volume(p), np.maximum(0.115 - p[:, 1], p[:, 1] - 0.520)), -(p[:, 2] + 0.020))


def kabuto(f):
    """Ridged iron bowl, a neck guard of flaring laced lames, gilt hoe-shaped horns, and a snarling half mask"""
    lacquer, count = Metal((0.20, 0.20, 0.23)), 48
    rings = [[(w * (1 + 0.022 * cos(12 * 2 * pi * i / count)) * sin(2 * pi * i / count), y, -0.012 + d * (1 + 0.022 * cos(12 * 2 * pi * i / count)) * cos(2 * pi * i / count)) for i in range(count)] for y, w, d in _dome_rows(1.690, 1.815)]
    f.put('head', smooth(_facing(skin(rings, caps=False), (0, 1.70, -0.012))), lacquer)
    f.put('head', ball((0, 1.815, -0.012), 0.016, 0.007, 0.016, 9, 4), BRASS)
    brow = [-1.15 + 2.3 * i / 12 for i in range(13)]
    f.put('head', sheet([[(r * sin(a), y, -0.012 + r * 1.14 * cos(a)) for a in brow] for r, y in ((0.101, 1.698), (0.118, 1.688), (0.130, 1.676))], 0.005, (0, 1.4, 0)), Leather(BLACK))
    back = [pi - 2.05 + 4.1 * i / 20 for i in range(21)]
    for k in range(4):
        r, y = 0.106 + 0.020 * k, 1.694 - 0.034 * k
        def lame(h, d): return [((r + d) * sin(a), y - h, -0.014 + (r + d) * 1.08 * cos(a)) for a in back]
        f.put('head', sheet([lame(0, 0), lame(0.024, 0.017), lame(0.038, 0.024)], 0.004, (0, 1.75, 0), back=True), Leather(scale(BLACK, 1.0 + 0.3 * (k % 2))))
        f.put('head', sheet([lame(0.018, 0.0165), lame(0.034, 0.0255)], 0.003, (0, 1.75, 0)), CLOTH, NATION1)
    for s in (-1, 1):
        f.put('head', sheet([[(s * (0.112 + 0.006 * i), 1.700 - 0.022 * j, 0.072 + 0.018 * i) for i in range(3)] for j in range(4)], 0.005, (0, 1.68, 0), back=True), CLOTH, NATION1)
        path = [(0.012, 1.722, 0.014), (0.048, 1.742, 0.016), (0.078, 1.790, 0.017), (0.092, 1.850, 0.016), (0.090, 1.915, 0.013), (0.074, 1.965, 0.001)]
        f.put('head', sheet([[(s * (x - w), y + 0.4 * w, 0.122 - 0.10 * (y - 1.72)), (s * (x + w), y - 0.4 * w, 0.122 - 0.10 * (y - 1.72))] for x, y, w in path], 0.004, (0, 1.8, -5), back=True), Metal((0.90, 0.70, 0.26)))
    f.put('head', moved(plate(ring_points(0.022, 0.022, 12), 0.008, 0.006), translation((0, 1.722, 0.124))), Metal((0.90, 0.70, 0.26)))
    mask = cut(grow(_FACE, lambda p: 0.008 + 0.004 * np.abs(np.sin(p[:, 1] * 150 + 60 * np.abs(p[:, 0])))), high=1.622)
    f.sculpt(mesh(lambda p: np.maximum(mask(p), 0.005 - p[:, 2]), (-0.10, 1.51, -0.01), (0.10, 1.64, 0.15), 360, 0.0055, 'mask'), Leather((0.40, 0.11, 0.09)), bones='head', material=2)
    armour.moustache(f, (0.86, 0.84, 0.78))


def _dome_rows(low, top): return [(y, w, d) for y, w, d, _ in _dome(low, top, 0.100, 0.115)]


# --- Mounts

def caparison_horse(f, color=kit.WHITE, team=NATION1, trim=kit.WHITE, trim_team=NATION2, head=None):
    """Cloth over the whole horse: a fitted back and neck, below them a curtain in folds to the fetlocks, bordered; a chanfron or a hood with eyeholes"""
    cloth, edge = scale(color, 0.92), scale(trim, 0.92)
    trunk = melt(0.05, _BARREL, cut(_NECK, high=1.20))
    f.sculpt(mesh(cut(grow(trunk, lambda p: 0.020 + 0.003 * waves(p, 2)), low=0.985), (-0.28, 0.97, -0.80), (0.28, 1.30, 0.80), 620, 0.014, 'cloth back'), _dyed(cloth), team, 'body')
    count = 56
    def ring(y, out, folds):
        points = []
        for i in range(count + 1):
            a = 2 * pi * i / count
            d = np.array((0.42 * sin(a), 0.0, 1.0 * cos(a)))
            lo, hi, c = 0.0, 1.4, np.array((0.0, max(y, 0.93), -0.05))
            for _ in range(14):
                m = (lo + hi) / 2
                if trunk((c + d * m)[None])[0] < 0: lo = m
                else: hi = m
            x, _, z = c + d * hi
            free = 1 - 0.80 * exp(-((z - 0.06) / 0.20) ** 2)  # close to the horse under the rider's leg
            push = 0.022 + (out + folds * sin(a * 13 + 1.2 * sin(3 * a))) * free
            n = np.array((sin(a), 0, cos(a)))
            points.append((float(x + n[0] * push), y, float(z + n[2] * push)))
        return points
    rows = [ring(1.000, 0.0, 0.0), ring(0.900, 0.006, 0.003), ring(0.760, 0.020, 0.012), ring(0.600, 0.036, 0.020), ring(0.470, 0.048, 0.026)]
    f.put('body', smooth(_facing(skin(rows, None, False), (0, 0.8, -0.05))), cloth, team)
    inner = [ring(y, out - 0.012, folds) for y, out, folds in ((0.760, 0.020, 0.012), (0.600, 0.036, 0.020), (0.470, 0.048, 0.026))]
    f.put('body', smooth([tuple((p, tuple(-k for k in n)) for p, n in reversed(t)) for t in _facing(skin(inner, None, False), (0, 0.8, -0.05))]), scale(cloth, 0.5), team)
    f.put('body', sheet([rows[-1], ring(0.415, 0.054, 0.029)], 0.006, (0, 0.5, -0.05), back=True), edge, trim_team)
    # A disc of the second colour on each flank and on the breast
    def patch(middle, y, size):
        grid = []
        for j in range(5):
            line = []
            for i in range(5):
                u, v = i / 2 - 1, j / 2 - 1
                u, v = u * (1 - v * v / 2) ** 0.5, v * (1 - (i / 2 - 1) ** 2 / 2) ** 0.5
                h, k = y + v * size, middle + u * size * 5.2
                t = np.interp(-h, [-1.0, -0.9, -0.76, -0.6, -0.47], range(5))
                a, b = rows[int(min(t, 3))], rows[int(min(t, 3)) + 1]
                p, q = (lerp(r[int(k) % count], r[(int(k) + 1) % count], k - int(k)) for r in (a, b))
                x, yy, z = lerp(p, q, t - int(min(t, 3)))
                n = np.array((x, 0, (z + 0.05) * 0.18 if abs(x) > 0.1 else z))
                n = n / np.linalg.norm(n) * 0.012
                line.append((x + n[0], yy, z + n[2]))
            grid.append(line)
        f.put('body', sheet(grid, 0.004, (0, y, -0.05)), edge, trim_team)
    for m in (count * 0.345, count * 0.655): patch(m, 0.72, 0.085)
    blended = lambda p: (['neck'] * len(p), ['body'] * len(p), _ease(((p[:, 1] - 1.02) * 0.6 + (p[:, 2] - 0.36) * 0.8) / 0.20 + 0.25))
    f.sculpt(mesh(cut(grow(_NECK, lambda p: 0.022 + 0.005 * np.sin(p[:, 1] * 50 + p[:, 2] * 40)), low=1.00), (-0.17, 0.98, 0.10), (0.17, 1.62, 0.90), 460, 0.0115, 'cloth neck'), _dyed(cloth), team, blended)
    eyes = both(lambda s: ell((s * 0.072, 1.4725, 0.868), 0.030, 0.024, 0.028))
    hood = carve(0.006, grow(_HORSE_HEAD, 0.011), *eyes)
    if head: shell, name = (lambda p: np.maximum(hood(p), 0.012 - (p[:, 1] - 1.40) * 0.76 - (p[:, 2] - 0.89) * 0.65 + 3 * np.maximum(p[:, 2] - 1.07, 0))), 'chanfron'
    else: shell, name = (lambda p: np.maximum(hood(p), p[:, 2] - 1.03)), 'cloth hood'
    f.sculpt(mesh(shell, (-0.12, 1.15, 0.64), (0.12, 1.62, 1.18), 520, 0.0085, name), head or _dyed(cloth), PLAIN if head else team, 'neck', _material(head) if head else 0)
    if head:
        f.put('neck', moved(tube((0, 0, 0), (0, 0.10, 0), 0.010, 0.001, 8), multiply(translation((0, 1.500, 0.905)), rotation(50, 0, 0))), BRASS)
        f.put('neck', moved(plate(ring_points(0.026, 0.026, 10), 0.008, 0.008), multiply(translation((0, 1.495, 0.900)), rotation(-40, 0, 0))), BRASS)


_CAMEL = melt(0.07, chain([(0, 1.220, -0.68, 0.085, 0.120), (0, 1.235, -0.52, 0.165, 0.200), (0, 1.230, -0.28, 0.205, 0.235), (0, 1.200, 0.02, 0.215, 0.255), (0, 1.170, 0.28, 0.185, 0.250), (0, 1.160, 0.48, 0.110, 0.170)]),
              ell((0, 1.500, -0.130), 0.120, 0.170, 0.220), ell((0, 1.000, 0.330), 0.065, 0.075, 0.100), *both(lambda s: ell((s * 0.110, 1.120, -0.470), 0.085, 0.180, 0.140, 6), lambda s: ell((s * 0.115, 1.080, 0.370), 0.066, 0.170, 0.100, -8)))
_CAMEL_FRONT = carve(0.008, melt(0.03, chain([(0, 1.180, 0.400, 0.095, 0.165), (0, 1.060, 0.600, 0.075, 0.130), (0, 1.060, 0.790, 0.062, 0.098), (0, 1.200, 0.945, 0.055, 0.080), (0, 1.420, 1.000, 0.050, 0.068), (0, 1.640, 0.990, 0.050, 0.062)]),
                    chain([(0, 1.745, 0.960, 0.056, 0.058), (0, 1.750, 1.050, 0.064, 0.066), (0, 1.700, 1.165, 0.046, 0.050), (0, 1.660, 1.270, 0.040, 0.043), (0, 1.640, 1.330, 0.034, 0.036)]),
                    *both(lambda s: ell((s * 0.050, 1.785, 1.070), 0.022, 0.016, 0.034, 20), lambda s: ell((s * 0.020, 1.640, 1.340), 0.018, 0.024, 0.020), lambda s: chain([(s * 0.046, 1.790, 0.965, 0.016), (s * 0.066, 1.830, 0.945, 0.015), (s * 0.076, 1.865, 0.935, 0.004)]))),
                    *both(lambda s: ell((s * 0.068, 1.760, 1.085), 0.012, 0.011, 0.017, 20), lambda s: ell((s * 0.026, 1.672, 1.345), 0.007, 0.005, 0.014, 30)), ell((0, 1.628, 1.345), 0.040, 0.003, 0.050, 18))


def camel(f, coat=(0.80, 0.62, 0.38)):
    """Dromedary: a pillar-kneed, long-necked animal with shaggy hump, throat and shoulders, under a saddle cloth with tassels"""
    shaggy = lambda p: 0.007 * np.clip((p[:, 1] - 1.38) / 0.1, 0, 1) * np.sin(p[:, 2] * 85 + 6 * np.sin(p[:, 0] * 30)) + 0.004 * waves(p, 1)
    dark = (0.66, 0.60, 0.56)
    f.sculpt(mesh(grow(_CAMEL, shaggy), (-0.28, 0.85, -0.86), (0.28, 1.72, 0.68), 1000, 0.016, 'camel'), _tint(coat, (lambda p: _ease((p[:, 1] - 1.42) / 0.14), dark), (lambda p: _ease((1.02 - p[:, 1]) / 0.10), (1.06, 1.08, 1.12))), bones='body', material=4)
    throat = lambda p: 0.006 * np.clip((1.25 - p[:, 1]) / 0.1, 0, 1) * np.sin(p[:, 2] * 95 + 5 * np.sin(p[:, 0] * 40))
    f.sculpt(mesh(grow(_CAMEL_FRONT, throat), (-0.15, 0.88, 0.22), (0.15, 1.90, 1.40), 1300, 0.0105, 'camel front'), _tint(coat, (lambda p: _ease((1.10 - p[:, 1]) / 0.10) * (p[:, 2] > 0.4), dark), (lambda p: _ease((p[:, 2] - 1.27) / 0.06), (0.62, 0.56, 0.54))), material=4,
             bones=lambda p: (['neck'] * len(p), ['body'] * len(p), _ease((p[:, 2] - 0.42) / 0.20 + 0.3)))
    for s in (-1, 1): f.put('neck', ball((s * 0.058, 1.760, 1.085), 0.0125, 0.0130, 0.0165, 8, 5), Skin((0.07, 0.045, 0.035)))
    for side, s in (('R', -1), ('L', 1)):
        for name, z0, z1, volume, height in (
                ('fore', 0.16, 0.60, chain([(s * 0.128, 1.12, 0.370, 0.058, 0.095), (s * 0.130, 0.90, 0.385, 0.050, 0.068), (s * 0.130, 0.70, 0.405, 0.042, 0.050), (s * 0.130, 0.560, 0.420, 0.049, 0.053), (s * 0.130, 0.44, 0.412, 0.033, 0.036), (s * 0.130, 0.24, 0.400, 0.029, 0.032), (s * 0.130, 0.10, 0.402, 0.035, 0.038), (s * 0.130, 0.035, 0.425, 0.056, 0.036)]), 0.56),
                ('hind', -0.76, -0.24, chain([(s * 0.135, 1.16, -0.440, 0.078, 0.135), (s * 0.138, 0.95, -0.440, 0.066, 0.100), (s * 0.140, 0.74, -0.480, 0.044, 0.056), (s * 0.140, 0.590, -0.525, 0.040, 0.046), (s * 0.140, 0.44, -0.515, 0.031, 0.034), (s * 0.140, 0.24, -0.490, 0.029, 0.032), (s * 0.140, 0.10, -0.475, 0.035, 0.038), (s * 0.140, 0.035, -0.450, 0.056, 0.036)]), 0.58)):
            m = mesh(cut(volume, low=0.0), (min(s * 0.02, s * 0.25), -0.02, z0), (max(s * 0.02, s * 0.25), 1.32, z1), 360, 0.0105, ('camel leg', name, side))
            f.sculpt(m, _tint(coat, (lambda p: _ease((0.10 - p[:, 1]) / 0.06) * 0.8, (0.6, 0.55, 0.5)), (lambda p: np.exp(-((p[:, 1] - 0.57) / 0.05) ** 2) * 0.7, (0.76, 0.70, 0.66))), bones=_lower(name + 'Leg' + side, name + 'Shin' + side, height, 0.045), material=4)
    tail = chain([(0, 1.290, -0.720, 0.026), (0, 1.12, -0.785, 0.020), (0, 0.94, -0.795, 0.024), (0, 0.80, -0.795, 0.034), (0, 0.70, -0.790, 0.008)])
    f.sculpt(mesh(tail, (-0.06, 0.66, -0.86), (0.06, 1.34, -0.66), 200, 0.010, 'camel tail'), _tint(coat, (lambda p: _ease((0.95 - p[:, 1]) / 0.1), (0.45, 0.40, 0.38))), bones='tail', material=4)
    # Saddle cloth over the hump, borders, tassels, halter
    def draped(z0, z1, low, out, rows=8, columns=17):
        grid = []
        for k in range(rows):
            z = z0 + (z1 - z0) * k / (rows - 1)
            angles = [(i / (columns - 1) * 2 - 1) * 2.0 for i in range(columns)]
            on = _over(_CAMEL, [((sin(min(1.55, abs(a))) * (1 if a >= 0 else -1) * 0.5, 1.22 + 0.5 * cos(min(1.55, abs(a))), z), (0, 1.22)) for a in angles], 0.018 + out)
            row = []
            for a, (x, y, _) in zip(angles, on):
                if abs(a) > 1.55:
                    t = (abs(a) - 1.55) / 0.45
                    y -= t * (y - low)
                    x = (1 if x > 0 else -1) * (abs(x) + 0.018 * t + 0.014 * t * sin(z * 34))
                row.append((x, y, z))
            grid.append(row)
        return grid
    f.put('body', sheet(draped(-0.42, 0.20, 0.96, 0.0), 0.009, (0, 1.2, -0.1)), CLOTH, NATION1)
    for z0, z1 in ((-0.435, -0.375), (0.155, 0.215)): f.put('body', sheet(draped(z0, z1, 0.95, 0.008, 2), 0.006, (0, 1.2, z0)), CLOTH, NATION2)
    full = draped(-0.43, 0.21, 0.95, 0.008, 9)
    for i, j in ((0, 1), (16, 15)):
        low = [row[i] for row in full]
        f.put('body', sheet([low, [lerp(p, row[j], 0.5) for p, row in zip(low, full)]], 0.006, (0, 1.2, -0.1)), CLOTH, NATION2)
        for x, y, z in low: f.put('body', tube((x, y, z), (x * 1.01, y - 0.085, z), 0.007, 0.017, 6), CLOTH, NATION2)
    red = Leather((0.52, 0.16, 0.12))
    def round_head(y, z, r, lean): return [(r * cos(a), y + r * 1.12 * sin(a) * cos(lean), z + r * 1.12 * sin(a) * sin(lean)) for a in (2 * pi * i / 14 for i in range(15))]
    for y, z, r, lean in ((1.672, 1.225, 0.0485, 0.45), (1.735, 1.010, 0.0700, 0.10)):
        loop = round_head(y, z, r, -lean)
        for a, b in zip(loop, loop[1:]): f.put('neck', tube(a, b, 0.0065, 0.0065, 5, caps=False), red)
    for s in (-1, 1): f.put('neck', tube((s * 0.049, 1.680, 1.225), (s * 0.069, 1.735, 1.010), 0.006, 0.006, 5, caps=False), red)


ARMOUR = ('mail_sleeves', 'surcoat', 'lamellar', 'plate_cuirass', 'great_helm', 'bascinet', 'kettle_hat', 'turban_helmet', 'eagle_helmet', 'morion', 'plumed_beret', 'long_sword', 'leaf_sword', 'katana', 'dane_axe', 'heater_shield', 'pavise', 'slashed_clothes', 'samurai_armour', 'kabuto')
PROPS = ('curved_sabre',)
MOUNTS = ('caparison_horse', 'camel')
