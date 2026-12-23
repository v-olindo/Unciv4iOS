"""The realistic style, continued: uniforms, headgear and small arms from about 1850 on. See real.py."""
from math import cos, pi, sin
import numpy as np
import armour
import geometry
import guns
import kit
from figure import NATION1, NATION2, PLAIN
from geometry import Leather, Metal, add, ball, box, lerp, moved, multiply, plate, ring_points, rotation, scale, skin, smooth, translation, tube
from guns import GUNMETAL
from real import BRASS, _TORSO, _dyed, _facing, _hair, _round_trunk, _skirt_mesh, _strap, _trunk, sheet, trousers as _trousers
from real_dress import _dome, _feather, _lathe, _material
from real_medieval import _blade, _grip, _long_sleeves_one, _onto_front
from real_powder import CLOTH, boots as _boots
from sculpt import both, carve, chain, cut, ell, grow, melt, mesh, waves

BLACK_LEATHER = Leather((0.13, 0.11, 0.10))


def tunic_uniform(f, color=kit.WHITE, team=NATION1, trousers=(0.40, 0.42, 0.48), boots=kit.BLACK, belt=kit.LEATHER, collar=kit.WHITE, collar_team=NATION2, length=0.30, stripe=None, buttons=True, pack=True, epaulettes=False, anklets=None):
    """Buttoned wool tunic with a standing collar and shoulder straps, trousers tucked into boots, belt with pouches, knapsack with a rolled blanket"""
    cloth, trim = scale(color, 0.92) if color is kit.WHITE else color, scale(collar, 0.92) if collar is kit.WHITE else collar
    _trousers(f, trousers, 0.17 if anklets else 0.33)
    _boots(f, boots, 0.17 if anklets else 0.43, loose=0.016)
    if anklets:
        # Short canvas gaiters with two straps, closing the trousers over laced boots
        for side, s in (('R', -1), ('L', 1)):
            f.put('shin' + side, _lathe([(0.118, 0.060, 0.064, -0.010), (0.120, 0.070, 0.074, -0.010), (0.170, 0.066, 0.070, -0.010), (0.226, 0.077, 0.081, -0.008), (0.230, 0.064, 0.068, -0.008)], 16, (s * 0.110, 0)), anklets)
            for y, r in ((0.144, 0.0705), (0.200, 0.0745)): f.put('shin' + side, _lathe([(y - 0.007, r - 0.002, r + 0.002, -0.009), (y, r + 0.003, r + 0.007, -0.009), (y + 0.007, r - 0.002, r + 0.002, -0.009)], 14, (s * 0.110, 0)), scale(anklets, 0.62))
    f.dressed = f.armoured = True
    fold = lambda p: 0.023 + 0.0035 * np.sin(p[:, 1] * 38 + 4 * np.sin(p[:, 0] * 17)) + 0.003 * waves(p, 1.0) + 0.005 * np.exp(-((p[:, 1] - 1.10) / 0.03) ** 2)
    shell = cut(grow(melt(0.05, _TORSO, *both(lambda s: ell((s * 0.180, 1.405, 0), 0.050, 0.048, 0.060))), fold), low=0.99, high=lambda p: 1.500 - 0.022 * np.exp(-((p[:, 0] / 0.05) ** 2)) * (p[:, 2] > 0))
    f.sculpt(mesh(shell, (-0.30, 0.97, -0.20), (0.30, 1.53, 0.19), 760, 0.009, 'tunic coat'), _dyed(cloth, relief=lambda p: fold(p) - 0.024), team, _trunk, _material(color))
    _skirt_mesh(f, cloth, team, 1.050, length, 0.186, 0.200 + 0.14 * length, 7, 0.045, 460, 0.82)
    for side, s in (('R', -1), ('L', 1)):
        _long_sleeves_one(f, cloth, team, side, s, 0.064)
        f.put('fore' + side, _lathe([(0.948, 0.043, 0.046, 0.007), (0.950, 0.050, 0.053, 0.007), (0.992, 0.053, 0.056, 0.006), (0.994, 0.046, 0.049, 0.006)], 14, (s * 0.250, 0)), trim, collar_team)
        f.put('torso', _strap([(s * 0.110, 1.496, 0.004), (s * 0.150, 1.490, 0.002), (s * 0.200, 1.468, 0.0)], 0.038, (0, 1.35, 0)), trim, collar_team)
        if stripe: f.put('leg' + side, sheet([[(s * (0.193 - 0.014 * k), 0.90 - 0.11 * k, z) for z in (-0.016, 0.016)] for k in range(5)], 0.004, (0, 0.7, 0)), *stripe)
        if epaulettes:
            f.put('arm' + side, ball((s * 0.222, 1.475, 0), 0.052, 0.016, 0.056, 12, 4), scale(BRASS, 1.0))
            for i in range(11):
                a = -1.7 + 3.4 * i / 10
                f.put('arm' + side, tube((s * (0.222 + 0.048 * cos(a)), 1.470, 0.054 * sin(a)), (s * (0.226 + 0.054 * cos(a)), 1.425, 0.060 * sin(a)), 0.006, 0.007, 5), BRASS)
    f.put('torso', _lathe([(1.474, 0.080, 0.078, -0.012), (1.476, 0.086, 0.084, -0.012), (1.518, 0.077, 0.075, -0.005), (1.520, 0.070, 0.068, -0.005)], 20), trim, collar_team)
    f.shell = shell
    f.put('torso', sheet([[_onto_front(shell, x, y, 0.004) for x in (-0.004, 0.020)] for y in (1.46, 1.34, 1.22, 1.10, 1.01)], 0.004, (0, 1.25, 0)), scale(cloth, 0.86), team)
    if buttons:
        for i in range(7): f.put('torso', ball(_onto_front(shell, 0.008, 1.430 - 0.057 * i, 0.007), 0.0085, 0.0085, 0.006, 8, 4), BRASS)
    if belt:
        kit.belt(f, belt)
        if pack:
            for s in (-1, 1): f.put('hips', moved(box((0, 0, 0), 0.080, 0.070, 0.036), multiply(translation((s * 0.105, 1.030, 0.158)), rotation(0, s * 32, 0))), Leather(scale(belt, 0.85)))
    if pack:
        hide = Leather((0.30, 0.19, 0.11))
        f.put('torso', smooth(box((0, 1.265, -0.215), 0.275, 0.265, 0.115)) if False else box((0, 1.265, -0.215), 0.275, 0.265, 0.115), hide)
        f.put('torso', box((0, 1.330, -0.218), 0.285, 0.140, 0.122), scale(hide, 1.12))
        for x in (-0.08, 0.08): f.put('torso', box((x, 1.262, -0.279), 0.018, 0.150, 0.006), BLACK_LEATHER)
        _roll(f, 1.445, (0.55, 0.53, 0.50), PLAIN)
        for s in (-1, 1): f.put('torso', _strap(_brace(shell, s, 1.14, 0.128), 0.028, (0, 1.30, 0)), BLACK_LEATHER)


def _brace(shell, s, low, x):
    """From the belt up the chest, over the shoulder and down the back"""
    front = [_onto_front(shell, s * (x + (0.112 - x) * k / 5), low + (1.455 - low) * k / 5, 0.007) for k in range(6)]
    def up(z):
        lo, hi = 1.30, 1.60
        for _ in range(14):
            m = (lo + hi) / 2
            if np.maximum(shell(np.array([[s * 0.112, m, z]]))[0], -1) < 0: lo = m
            else: hi = m
        return s * 0.112, hi + 0.007, z
    return front + [up(0.040), up(0.0), up(-0.045)] + [(s * (0.112 - 0.02 * k), 1.42 - 0.12 * k, -0.150 - 0.004 * k) for k in range(3)]


def _roll(f, y, color, team, r=0.050):
    """Blanket rolled up and strapped to the top of the pack"""
    volume = grow(chain([(-0.185, y, -0.215, r), (0.185, y, -0.215, r)]), lambda p: 0.003 * np.sin(np.arctan2(p[:, 1] - y, p[:, 2] + 0.215) * 7 + p[:, 0] * 30))
    f.sculpt(mesh(lambda p: np.maximum(volume(p), np.abs(p[:, 0]) - 0.190), (-0.22, y - 0.08, -0.30), (0.22, y + 0.08, -0.13), 200, 0.009, ('roll', y, r)), _dyed(color), team, 'torso')
    for x in (-0.10, 0.10): f.put('torso', tube((x - 0.008, y, -0.215), (x + 0.008, y, -0.215), r + 0.007, r + 0.007, 14, caps=False), BLACK_LEATHER)


def field_dress(f, color, trousers=None, boots=kit.BLACK, webbing=(0.60, 0.56, 0.42), length=0.26, puttees=None, pack=True, collar=None, anklets=None):
    """Drab wool or cotton with webbing: braces, ammunition pouches, water bottle; the nation shows in armbands and the blanket roll"""
    tunic_uniform(f, color, PLAIN, trousers=trousers or scale(color, 0.92), boots=puttees or boots, belt=webbing, collar=collar or scale(color, 0.94), collar_team=PLAIN, length=length, buttons=False, pack=False, anklets=anklets)
    if puttees:
        for side, s in (('R', -1), ('L', 1)):
            for i in range(9):
                y = 0.115 + 0.036 * i
                r = float(np.interp(y, (0.10, 0.22, 0.36, 0.45), (0.046, 0.050, 0.068, 0.062)))
                f.put('shin' + side, _lathe([(y - 0.004, r - 0.002, r + 0.002, -0.010), (y, r + 0.006, r + 0.009, -0.010), (y + 0.034, r + 0.003, r + 0.006, -0.010), (y + 0.038, r - 0.004, r, -0.010)], 14, (s * 0.110, 0)), scale(puttees, 0.92 + 0.10 * (i % 2)))
    for side, s in (('R', -1), ('L', 1)):
        f.put('arm' + side, _lathe([(1.262, 0.066, 0.068), (1.264, 0.071, 0.073), (1.352, 0.073, 0.075), (1.354, 0.066, 0.068)], 16, (s * 0.224, 0)), CLOTH, NATION1)
        f.put('torso', _strap(_brace(f.shell, s, 1.06, 0.098), 0.030, (0, 1.28, 0)), webbing)
        for k in range(2):
            a = s * (0.52 + 0.36 * k)
            at = multiply(translation((0.212 * sin(a), 1.045, 0.176 * cos(a))), rotation(0, a * 57, 0))
            f.put('hips', moved(box((0, 0, 0), 0.066, 0.085, 0.036), at), webbing)
            f.put('hips', moved(box((0, 0.026, 0.003), 0.070, 0.036, 0.040), at), scale(webbing, 0.90))
            f.put('hips', moved(ball((0, 0.012, 0.024), 0.006, 0.006, 0.004, 6, 3), at), BRASS)
    f.put('hips', moved(ball((0, 0, 0), 0.056, 0.074, 0.036, 12, 7), multiply(translation((-0.185, 0.935, -0.105)), rotation(0, 58, 0))), scale(webbing, 0.80))
    f.put('hips', tube((-0.185, 1.005, -0.105), (-0.185, 1.028, -0.105), 0.014, 0.014, 8), BLACK_LEATHER)
    if pack:
        body = scale(webbing, 0.86)
        f.put('torso', box((0, 1.260, -0.215), 0.265, 0.270, 0.120), body)
        f.put('torso', box((0, 1.345, -0.222), 0.275, 0.110, 0.128), scale(body, 1.08))
        for x in (-0.075, 0.075):
            f.put('torso', box((x, 1.255, -0.282), 0.020, 0.170, 0.006), scale(webbing, 0.66))
            f.put('torso', box((x, 1.285, -0.287), 0.026, 0.020, 0.006), Metal((0.45, 0.45, 0.42)))
        _roll(f, 1.445, CLOTH, NATION1, 0.056)


# --- Headgear

def _peak(f, color, y=1.684, tilt=0.030, reach=0.050, wide=1.0):
    """Leather peak over the eyes"""
    arc = [-0.95 * wide + 1.9 * wide * i / 10 for i in range(11)]
    f.put('head', sheet([[((0.099 + reach * t * max(0, cos(a)) ** 0.6 * 0.4) * sin(a), y - tilt * t, -0.010 + (0.114 + reach * t * max(0, cos(a)) ** 0.6) * cos(a)) for a in arc] for t in (0, 0.5, 1.0)], 0.004, (0, 1.4, 0), back=True), color)


def _strap_under_chin(f, color=kit.LEATHER):
    for s in (-1, 1): f.put('head', _strap([(s * 0.098, 1.690, 0.004), (s * 0.084, 1.610, 0.020), (s * 0.050, 1.548, 0.048), (0, 1.532, 0.064)], 0.011, (0, 1.62, 0)), color)


def kepi(f, color=kit.WHITE, team=NATION1, peak=kit.BLACK, cover=None):
    cloth, own = cover or (scale(color, 0.92) if color is kit.WHITE else color), PLAIN if cover else team
    f.put('head', _lathe([(1.682, 0.100, 0.115, -0.010), (1.712, 0.100, 0.115, -0.008), (1.770, 0.092, 0.104, 0.002), (1.790, 0.087, 0.098, 0.006), (1.790, 0.087, 0.098, 0.006), (1.791, 0.070, 0.080, 0.006), (1.792, 0.002, 0.002, 0.006)], 24), cloth, own)
    f.put('head', _lathe([(1.680, 0.099, 0.114, -0.010), (1.682, 0.1035, 0.1185, -0.010), (1.712, 0.1030, 0.1180, -0.009), (1.714, 0.098, 0.113, -0.009)], 24), scale(cloth, 0.95), team if cover or team == PLAIN else NATION2)
    _peak(f, BLACK_LEATHER)
    for s in (-1, 1): f.put('head', ball((s * 0.100, 1.700, 0.022), 0.006, 0.007, 0.007, 7, 4), BRASS)
    if cover: f.put('head', sheet([[((0.100 + 0.012 * t) * sin(a), 1.690 - 0.170 * t, -0.012 + (0.115 + 0.030 * t) * cos(a) + 0.004 * sin(a * 9) * t) for a in (pi - 1.5 + 3.0 * i / 16 for i in range(17))] for t in (0, 0.33, 0.66, 1)], 0.004, (0, 1.6, 0), back=True), cover)


def shako(f, color=(0.14, 0.13, 0.14), plume=kit.WHITE, team=NATION1):
    felt = color
    f.put('head', _lathe([(1.680, 0.100, 0.115, -0.010), (1.760, 0.102, 0.116, -0.012), (1.850, 0.110, 0.124, -0.016), (1.866, 0.112, 0.126, -0.016), (1.866, 0.112, 0.126, -0.016), (1.867, 0.09, 0.10, -0.016), (1.868, 0.002, 0.002, -0.016)], 26), felt)
    for y, w in ((1.680, 0.1045), (1.842, 0.1145)): f.put('head', _lathe([(y, w - 0.004, w + 0.010, -0.012), (y + 0.002, w, w + 0.015, -0.012), (y + 0.022, w, w + 0.015, -0.013), (y + 0.024, w - 0.004, w + 0.010, -0.013)], 26), BLACK_LEATHER)
    _peak(f, BLACK_LEATHER, reach=0.042)
    f.put('head', moved(plate(ring_points(0.034, 0.040, 12), 0.006, 0.010), translation((0, 1.755, 0.106))), BRASS)
    f.sculpt(mesh(grow(chain([(0, 1.862, 0.098, 0.012), (0, 1.93, 0.098, 0.019), (0, 1.99, 0.095, 0.018), (0, 2.02, 0.092, 0.008)]), lambda p: 0.002 * np.sin(p[:, 1] * 190)), (-0.04, 1.84, 0.05), (0.04, 2.05, 0.14), 130, 0.007, 'pompom'), scale(plume, 0.92), team, 'head', 4)
    _strap_under_chin(f, BRASS)


def peaked_cap(f, color=kit.WHITE, team=NATION1, band=kit.WHITE, band_team=NATION2):
    cloth = scale(color, 0.92) if color is kit.WHITE else color
    f.put('head', _lathe([(1.682, 0.100, 0.115, -0.010), (1.720, 0.101, 0.116, -0.010), (1.722, 0.101, 0.116, -0.010), (1.748, 0.128, 0.142, -0.008), (1.758, 0.134, 0.148, -0.008), (1.766, 0.126, 0.138, -0.008), (1.772, 0.060, 0.066, -0.008), (1.774, 0.002, 0.002, -0.008)], 26), cloth, team)
    f.put('head', _lathe([(1.681, 0.099, 0.114, -0.010), (1.683, 0.1035, 0.1185, -0.010), (1.720, 0.1035, 0.1185, -0.010), (1.722, 0.099, 0.114, -0.010)], 26), scale(band, 0.92) if band is kit.WHITE else band, band_team)
    _peak(f, BLACK_LEATHER, tilt=0.034)
    f.put('head', moved(plate(ring_points(0.013, 0.013, 9), 0.005, 0.005), translation((0, 1.702, 0.108))), BRASS)


def fez(f, color=(0.68, 0.12, 0.12), team=PLAIN):
    f.put('head', _lathe([(1.690, 0.100, 0.113, -0.012), (1.692, 0.101, 0.114, -0.012), (1.800, 0.084, 0.095, -0.016), (1.812, 0.080, 0.090, -0.016), (1.812, 0.080, 0.090, -0.016), (1.814, 0.002, 0.002, -0.016)], 24), scale(color, 0.85), team)
    path = [(0, 1.818, -0.016), (0.045, 1.822, -0.045), (0.088, 1.800, -0.070), (0.098, 1.745, -0.076)]
    for a, b in zip(path, path[1:]): f.put('head', tube(a, b, 0.0045, 0.0045, 5, caps=False), kit.BLACK)
    f.put('head', tube((0.098, 1.752, -0.076), (0.104, 1.690, -0.080), 0.007, 0.012, 7), kit.BLACK)


def pickelhaube(f):
    """Boiled leather with brass: spike on a cross-shaped base, front plate, trimmed visor"""
    black = Leather((0.10, 0.09, 0.09))
    f.put('head', _lathe(_dome(1.680, 1.800, 0.103, 0.119, -0.012), 26), black)
    _peak(f, black, 1.690, 0.040, 0.046, 1.1)
    back = [pi - 1.0 + 2.0 * i / 10 for i in range(11)]
    f.put('head', sheet([[((0.101 + 0.022 * t) * sin(a), 1.688 - 0.050 * t, -0.012 + (0.117 + 0.030 * t) * cos(a)) for a in back] for t in (0, 0.5, 1.0)], 0.004, (0, 1.7, 0), back=True), black)
    f.put('head', _lathe([(1.796, 0.044, 0.048, -0.012), (1.800, 0.046, 0.050, -0.012), (1.812, 0.018, 0.018, -0.012), (1.835, 0.012, 0.012, -0.012), (1.910, 0.002, 0.002, -0.012)], 14), BRASS)
    wings = [(0, -0.030), (0.020, -0.026), (0.034, -0.004), (0.058, 0.022), (0.030, 0.018), (0.012, 0.020), (0.010, 0.040), (-0.010, 0.040), (-0.012, 0.020), (-0.030, 0.018), (-0.058, 0.022), (-0.034, -0.004), (-0.020, -0.026)]
    f.put('head', moved(plate(wings, 0.006, 0.008), multiply(translation((0, 1.732, 0.103)), rotation(-12, 0, 0))), BRASS)
    _strap_under_chin(f, black)


def pith_helmet(f, color=(0.88, 0.82, 0.66)):
    """Cork under cloth: high crown, brim longer before and behind, a wound scarf"""
    f.put('head', _lathe(_dome(1.690, 1.832, 0.106, 0.122, -0.012), 26), color)
    count, rows = 32, []
    for t in (0.0, 0.5, 1.0): rows.append([((0.105 + 0.036 * t) * sin(a), 1.694 - (0.026 + 0.022 * cos(a) ** 2) * t, -0.012 + (0.121 + (0.036 + 0.026 * abs(cos(a)) ** 3) * t) * cos(a)) for a in (2 * pi * i / count for i in range(count + 1))])
    f.put('head', smooth(sheet(rows, 0.005, (0, 1.2, 0), back=True)), color)
    for k in range(3): f.put('head', _lathe([(1.698 + 0.012 * k, 0.104, 0.120, -0.012), (1.704 + 0.012 * k, 0.1105, 0.1265, -0.012), (1.710 + 0.012 * k, 0.103, 0.119, -0.012)], 26), CLOTH, NATION1)
    f.put('head', ball((0, 1.834, -0.012), 0.014, 0.008, 0.014, 9, 4), color)
    _strap_under_chin(f)


def _fur_hat(f, color, rows_top, wide, deep, name):
    """Sheepskin or bearskin"""
    volume = melt(0.03, chain([(0, 1.715, -0.010, wide, deep), (0, rows_top - 0.04, -0.012, wide * 1.04, deep * 1.03)]))
    volume = lambda p, v=volume: np.maximum(v(p), np.maximum(1.682 - p[:, 1], p[:, 1] - rows_top))
    a = lambda p: np.arctan2(p[:, 0], p[:, 2] + 0.01)
    curls = lambda p: 0.0055 * np.sin(a(p) * 16 + 3 * np.sin(p[:, 1] * 70)) * np.sin(p[:, 1] * 95 + 2 * np.sin(a(p) * 7))
    f.sculpt(mesh(grow(volume, curls), (-0.19, 1.65, -0.20), (0.19, rows_top + 0.05, 0.18), 520, 0.0075, name), lambda p, n: np.array(color) * (1.0 + 45 * curls(p))[:, None], bones='head', material=4)


def papakha(f, color=(0.18, 0.16, 0.16)):
    _fur_hat(f, color, 1.835, 0.112, 0.124, 'papakha')
    f.put('head', _lathe([(1.836, 0.104, 0.116, -0.012), (1.846, 0.080, 0.090, -0.012), (1.850, 0.002, 0.002, -0.012)], 20), CLOTH, NATION1)


def fur_busby(f, color=(0.15, 0.12, 0.11), bag=NATION1):
    _fur_hat(f, color, 1.880, 0.108, 0.120, 'busby')
    f.put('head', sheet([[(0.060 + 0.066 * t, 1.890 - 0.012 * t if t < 0.6 else 1.890 - 0.42 * (t - 0.6) - 0.008, z * (1.1 - 0.5 * t)) for z in (-0.050, 0, 0.050)] for t in (0, 0.35, 0.6, 0.8, 1.0)], 0.005, (0, 1.7, 0), back=True), CLOTH, bag)
    f.put('head', _feather(translation((0, 1.880, 0.100)), 0.17, 0.018, 0.01, False), CLOTH, NATION2)
    _strap_under_chin(f, BRASS)


def bearskin(f):
    _fur_hat(f, (0.10, 0.09, 0.09), 2.010, 0.112, 0.124, 'bearskin')
    f.put('head', _feather(multiply(translation((0.118, 1.780, 0.0)), rotation(0, 90, 0)), 0.15, 0.020, 0.0, False), CLOTH, NATION2)
    _strap_under_chin(f, BRASS)


def slouch_hat(f, color=(0.20, 0.18, 0.20), cord=armour.GOLD, team=PLAIN):
    """Broad felt with a creased crown"""
    crown = carve(0.02, melt(0.02, ell((0, 1.715, -0.010), 0.099, 0.090, 0.114), ell((0, 1.775, -0.012), 0.082, 0.048, 0.096)), ell((0, 1.835, -0.012), 0.018, 0.026, 0.080))
    f.sculpt(mesh(cut(crown, low=1.690), (-0.12, 1.67, -0.14), (0.12, 1.85, 0.12), 300, 0.0075, 'slouch crown'), _dyed(color), bones='head')
    count = 32
    rows = [[((0.100 + 0.084 * t) * sin(a), 1.695 + t * t * (0.030 * abs(sin(a)) ** 3 - 0.018 * cos(a) ** 2), -0.010 + (0.115 + 0.084 * t) * cos(a)) for a in (2 * pi * i / count for i in range(count + 1))] for t in (0, 0.35, 0.7, 1.0)]
    f.put('head', smooth(sheet(rows, 0.005, (0, 1.2, 0), back=True)), color)
    f.put('head', _lathe([(1.698, 0.099, 0.114, -0.010), (1.700, 0.103, 0.118, -0.010), (1.718, 0.102, 0.117, -0.010), (1.720, 0.097, 0.112, -0.010)], 24), scale(cord, 0.92) if cord is kit.WHITE else cord, team)


def _steel(f, color, rows, band_y, team=NATION2, sides=28):
    """A helmet of the world wars: painted steel, with a band for the nation"""
    paint = scale(color, 1.0)
    f.put('head', _lathe(rows, sides), Leather(paint))
    w, d, z = (float(np.interp(band_y + 0.012, [r[0] for r in rows], [r[i] for r in rows])) for i in (1, 2, 3))
    f.put('head', _lathe([(band_y, w - 0.002, d - 0.002, z), (band_y + 0.001, w + 0.004, d + 0.004, z), (band_y + 0.022, w + 0.0025, d + 0.0025, z), (band_y + 0.023, w - 0.004, d - 0.004, z)], sides), CLOTH, team)
    _strap_under_chin(f)


def _brim(f, color, inner, outer, sides=30):
    """[inner], [outer]: functions of the angle to (radius across, radius along, height)"""
    rows = []
    for t in (0, 0.5, 1.0):
        row = []
        for i in range(sides + 1):
            a = 2 * pi * i / sides
            p, q = inner(a), outer(a)
            w, d, y = (x + (e - x) * t for x, e in zip(p, q))
            row.append((w * sin(a), y, -0.010 + d * cos(a)))
        rows.append(row)
    f.put('head', smooth(sheet(rows, 0.004, (0, 1.3, 0), back=True)), Leather(color))


def rimless_helmet(f, color):
    """Paratrooper's: no rim to catch the wind, padded leather harness with a chin cup"""
    _steel(f, color, _dome(1.680, 1.806, 0.108, 0.126, -0.008, 2.25), 1.690)
    leather = Leather((0.34, 0.22, 0.13))
    for s in (-1, 1):
        for back in (0.020, -0.050): f.put('head', _strap([(s * 0.100, 1.690, back), (s * 0.092, 1.625, 0.010), (s * 0.074, 1.575, 0.030), (s * 0.034, 1.542, 0.066), (0, 1.536, 0.074)], 0.018, (0, 1.62, 0)), leather)


def cloth_cover(f):
    """Camouflage cloth stretched over the helmet"""
    base = np.array((0.40, 0.44, 0.29))
    def spots(p, n):
        a, b = waves(p * 2.6, 1.0), waves(p * 2.9, 4.0)
        out = np.where((a > 0.30)[:, None], np.array((0.27, 0.21, 0.13)), base)
        return np.where(((b > 0.38) & (a <= 0.30))[:, None], np.array((0.55, 0.50, 0.34)), out)
    volume = cut(grow(ell((0, 1.690, -0.008), 0.113, 0.126, 0.132), lambda p: 0.0015 * np.sin(p[:, 0] * 90 + p[:, 2] * 60)), low=1.722)
    f.sculpt(mesh(volume, (-0.14, 1.70, -0.16), (0.14, 1.84, 0.15), 520, 0.0065, 'helmet cover'), spots, bones='head')


def fringed_epaulettes(f, color):
    wool = Leather(color)
    for side, s in (('R', -1), ('L', 1)):
        f.put('arm' + side, ball((s * 0.222, 1.478, 0), 0.050, 0.014, 0.054, 14, 5), wool)
        for i in range(15):
            a = -1.75 + 3.5 * i / 14
            f.put('arm' + side, tube((s * (0.222 + 0.046 * cos(a)), 1.474, 0.052 * sin(a)), (s * (0.226 + 0.053 * cos(a)), 1.432, 0.060 * sin(a)), 0.0065, 0.0075, 5), scale(wool, 0.86 + 0.14 * (i % 2)))


def harness(f, color=(0.80, 0.77, 0.62)):
    """Parachute harness: over the shoulders, meeting at the chest, down to the reserve"""
    web = scale(color, 0.92)
    for s in (-1, 1):
        f.put('torso', _strap([_onto_front(f.shell, s * (0.112 - 0.075 * k / 7), 1.455 - 0.34 * k / 7, 0.012) for k in range(8)], 0.034, (0, 1.25, 0)), web)
        f.put('torso', box(_onto_front(f.shell, s * 0.070, 1.27, 0.016), 0.044, 0.030, 0.010), Metal((0.50, 0.50, 0.48)))
    f.put('torso', _strap([_onto_front(f.shell, -0.085 + 0.17 * k / 5, 1.27, 0.013) for k in range(6)], 0.030, (0, 1.25, 0)), web)


def knitted_cap(f):
    """Ribbed wool with a turned-up edge"""
    a = lambda p: np.arctan2(p[:, 0], p[:, 2] + 0.012)
    ribs = lambda p: 0.0030 * np.sin(a(p) * 34)
    crown = cut(ell((0, 1.700, -0.012), 0.103, 0.122, 0.118), low=1.700)
    edge = cut(ell((0, 1.700, -0.012), 0.112, 0.200, 0.127), low=1.676, high=1.722)
    box_ = (-0.14, 1.66, -0.16), (0.14, 1.85, 0.14)
    f.sculpt(mesh(grow(crown, ribs), *box_, 420, 0.0065, 'knit'), _dyed(CLOTH), NATION1, 'head')
    f.sculpt(mesh(grow(edge, ribs), *box_, 360, 0.0065, 'knit edge'), _dyed(CLOTH), NATION2, 'head')


def neck_cloth(f, team=NATION1):
    """Silk scarf, wound twice"""
    volume = cut(grow(_TORSO, lambda p: 0.020 + 0.007 * np.sin(p[:, 1] * 190 + 2.5 * np.sin(np.arctan2(p[:, 0], p[:, 2]) * 2 + 1))), low=1.455, high=lambda p: 1.535 - 0.020 * (p[:, 2] > 0.02))
    f.sculpt(mesh(volume, (-0.17, 1.43, -0.14), (0.17, 1.56, 0.17), 420, 0.0065, 'scarf'), _dyed(CLOTH), team, 'torso')


def lion_mane(f, color=(0.70, 0.46, 0.20)):
    """A ruff of lion's mane round the brow"""
    a = lambda p: np.arctan2(p[:, 0], p[:, 1] - 1.70)
    tufts = lambda p: 0.012 * np.sin(a(p) * 17 + 2 * np.sin(p[:, 2] * 50)) + 0.006 * np.sin(a(p) * 41)
    ruff = chain([(0.106 * sin(t), 1.700 + 0.122 * cos(t), -0.020 - 0.02 * abs(t), 0.034) for t in (-2.0 + 4.0 * i / 12 for i in range(13))])
    f.sculpt(mesh(grow(ruff, tufts), (-0.20, 1.56, -0.14), (0.20, 1.92, 0.06), 700, 0.0072, 'lion mane'), lambda p, n: np.array(color) * (0.95 + 22 * tufts(p))[:, None], bones='head', material=4)


def brodie(f, color=(0.40, 0.40, 0.30)):
    _steel(f, color, _dome(1.704, 1.790, 0.110, 0.126, -0.010, 2.2), 1.706)
    _brim(f, color, lambda a: (0.109, 0.125, 1.706), lambda a: (0.158, 0.172, 1.690 + 0.006 * cos(a) ** 2))


def stahlhelm(f, color=(0.38, 0.41, 0.39)):
    _steel(f, color, _dome(1.690, 1.808, 0.110, 0.128, -0.010, 2.3), 1.712)
    _brim(f, color, lambda a: (0.109, 0.127, 1.694), lambda a: (0.120 + 0.006 * (cos(a) < 0), 0.150 + 0.012 * max(0, cos(a)), 1.676 - 0.066 * max(0.0, min(1.0, 0.75 - 1.5 * cos(a)))))


def adrian(f, color=(0.42, 0.48, 0.58)):
    _steel(f, color, _dome(1.694, 1.806, 0.104, 0.120, -0.010), 1.700)
    _brim(f, color, lambda a: (0.103, 0.119, 1.697), lambda a: (0.120, 0.158, 1.682 - 0.012 * abs(cos(a))))
    arc = [(-1.2 + 2.4 * i / 10) for i in range(11)]
    for a, b in zip(arc, arc[1:]): f.put('head', tube((0, 1.690 + 0.124 * cos(a), -0.010 + 0.124 * sin(a)), (0, 1.690 + 0.124 * cos(b), -0.010 + 0.124 * sin(b)), 0.011, 0.011, 6, caps=False), Leather(color))
    f.put('head', moved(plate(ring_points(0.022, 0.026, 10), 0.006, 0.006), multiply(translation((0, 1.745, 0.104)), rotation(-18, 0, 0))), BRASS)


def m1_helmet(f, color=(0.36, 0.40, 0.25), net=False):
    _steel(f, color, _dome(1.678, 1.812, 0.111, 0.130, -0.008, 2.3), 1.700)
    _brim(f, color, lambda a: (0.110, 0.129, 1.682), lambda a: (0.118, 0.142 + 0.010 * max(0, cos(a)), 1.668 + 0.008 * cos(a) ** 2))


def ssh_helmet(f, color=(0.34, 0.40, 0.26)):
    _steel(f, color, _dome(1.686, 1.818, 0.110, 0.126, -0.008, 2.15), 1.704)
    _brim(f, color, lambda a: (0.109, 0.125, 1.690), lambda a: (0.128, 0.146, 1.652 + 0.014 * max(0, cos(a))))
    star = [(0.028 * (1 if i % 2 == 0 else 0.42) * cos(pi / 2 + pi * i / 5), 0.028 * (1 if i % 2 == 0 else 0.42) * sin(pi / 2 + pi * i / 5)) for i in range(10)]
    f.put('head', moved(plate(star, 0.004, 0.003), multiply(translation((0, 1.755, 0.110)), rotation(-24, 0, 0))), (0.66, 0.12, 0.10))


def type90(f, color=(0.56, 0.50, 0.32)):
    _steel(f, color, _dome(1.692, 1.808, 0.106, 0.122, -0.010), 1.700)
    _brim(f, color, lambda a: (0.105, 0.121, 1.695), lambda a: (0.116, 0.138, 1.678))
    for k in range(4):
        a0 = pi - 1.15 + 0.60 * k
        f.put('head', sheet([[((0.104 + 0.014 * t) * sin(a), 1.686 - 0.165 * t, -0.012 + (0.120 + 0.026 * t) * cos(a)) for a in (a0, a0 + 0.24, a0 + 0.50)] for t in (0, 0.33, 0.66, 1)], 0.004, (0, 1.6, 0), back=True), (0.68, 0.60, 0.42))


# --- Arms

def _stock(length_to, name, butt=0.040, low=-0.350):
    """Rifle stock of one piece, from the butt to under the barrel"""
    volume = melt(0.012, chain([(0, -0.048, low, 0.0155, butt + 0.012), (0, -0.040, low + 0.10, 0.0165, butt), (0, -0.030, -0.150, 0.0160, 0.022), (0, -0.030, -0.095, 0.0150, 0.018), (0, -0.010, -0.040, 0.0180, 0.022), (0, -0.006, 0.120, 0.0185, 0.021), (0, 0.000, length_to, 0.0150, 0.0145)]))
    m = mesh(lambda p: np.maximum(volume(p), low - 0.005 - p[:, 2]), (-0.03, -0.12, low - 0.03), (0.03, 0.03, length_to + 0.03), 260, 0.006, ('gunstock', name))
    return [tuple((tuple(m.points[i]), tuple(m.normals[i])) for i in t) for t in m.triangles]


def _trigger(f, at, z=-0.075):
    loop = [(0, -0.024, z - 0.035), (0, -0.052, z - 0.020), (0, -0.053, z + 0.015), (0, -0.026, z + 0.035)]
    for a, b in zip(loop, loop[1:]): f.hold('foreR', tube(a, b, 0.0036, 0.0036, 5, caps=False), GUNMETAL, at=at)
    f.hold('foreR', tube((0, -0.024, z), (0, -0.046, z - 0.004), 0.0030, 0.0022, 5), armour.STEEL, at=at)


def rifle(f, wood=(0.44, 0.28, 0.16), bayonet=False, magazine=False, length=0.74):
    """Bolt action: receiver, turned-down bolt, sights, bands, sling"""
    at = armour._level()
    f.hold('foreR', _stock(length - 0.12, ('rifle', length)), Leather(wood), at=at)
    f.hold('foreR', tube((0, 0.014, 0.02), (0, 0.016, length), 0.0120, 0.0090, 10), GUNMETAL, at=at)
    f.hold('foreR', tube((0, 0.014, -0.110), (0, 0.014, 0.050), 0.0155, 0.0160, 10), GUNMETAL, at=at)
    f.hold('foreR', tube((0.010, 0.016, -0.070), (0.044, 0.004, -0.074), 0.0055, 0.0050, 6), armour.STEEL, at=at)
    f.hold('foreR', ball((0.048, 0.000, -0.074), 0.0095, 0.0095, 0.0095, 8, 5), armour.STEEL, at=at)
    f.hold('foreR', box((0, 0.033, 0.110), 0.016, 0.010, 0.050), GUNMETAL, at=at)
    f.hold('foreR', box((0, 0.031, length - 0.022), 0.004, 0.020, 0.010), GUNMETAL, at=at)
    for z in (0.30, length - 0.15): f.hold('foreR', tube((0, 0.003, z), (0, 0.003, z + 0.015), 0.0205, 0.0205, 10, 1.1, caps=False), GUNMETAL, at=at)
    f.hold('foreR', box((0, -0.048, -0.357), 0.028, 0.090, 0.006), GUNMETAL, at=at)
    if magazine: f.hold('foreR', moved(box((0, 0, 0), 0.024, 0.056, 0.074), multiply(translation((0, -0.048, 0.000)), rotation(-6, 0, 0))), GUNMETAL, at=at)
    _trigger(f, at)
    path = [(0, -0.070, -0.270), (0.010, -0.105, -0.080), (0.010, -0.090, 0.120), (0, -0.026, 0.300)]
    for a, b in zip(path, path[1:]): f.hold('foreR', tube(a, b, 0.0050, 0.0050, 4, caps=False), kit.LEATHER, at=at)
    if bayonet:
        f.hold('foreR', plate([(-0.008, 0), (0.008, 0), (0.008, 0.22), (0.0, 0.29), (-0.008, 0.25)], 0.006, 0.003), armour.STEEL, at=multiply(at, multiply(translation((0, -0.006, length - 0.02)), rotation(90, 0, 0))))
        f.hold('foreR', box((0, -0.006, length - 0.050), 0.018, 0.022, 0.085), BLACK_LEATHER, at=at)
    guns._flash(f, at, length, 0.8, False)


def smg(f, drum=False, wood=(0.44, 0.28, 0.16)):
    at = armour._level()
    f.hold('foreR', _stock(0.06, 'smg', 0.036, -0.320), Leather(wood), at=at)
    f.hold('foreR', tube((0, 0.014, -0.110), (0, 0.014, 0.400), 0.0190, 0.0190, 12), GUNMETAL, at=at)
    for i in range(6): f.hold('foreR', tube((-0.0195, 0.014, 0.17 + 0.036 * i), (0.0195, 0.014, 0.17 + 0.036 * i), 0.0065, 0.0065, 6), (0.03, 0.03, 0.03), at=at)
    f.hold('foreR', tube((0, 0.014, 0.400), (0, 0.014, 0.480), 0.0085, 0.0085, 8), GUNMETAL, at=at)
    f.hold('foreR', tube((0.018, 0.020, 0.0), (0.040, 0.020, 0.0), 0.0045, 0.0055, 6), armour.STEEL, at=at)
    f.hold('foreR', box((0, 0.040, 0.385), 0.004, 0.018, 0.010), GUNMETAL, at=at)
    if drum:
        for x in (0.020, 0.023): f.hold('foreR', tube((-x, -0.066, 0.115), (x, -0.066, 0.115), 0.066 if x < 0.022 else 0.054, 0.066 if x < 0.022 else 0.054, 18), GUNMETAL, at=at)
    else: f.hold('foreR', moved(box((0, 0, 0), 0.020, 0.170, 0.034), multiply(translation((0, -0.085, 0.115)), rotation(5, 0, 0))), GUNMETAL, at=at)
    _trigger(f, at)
    guns._flash(f, at, 0.48, 0.7, False)


def assault_rifle(f, kind='western'):
    at = armour._level()
    west = kind == 'western'
    furniture = Leather((0.13, 0.14, 0.14) if west else (0.46, 0.26, 0.13))
    f.hold('foreR', box((0, 0.012, 0.015), 0.030, 0.050, 0.235), GUNMETAL, at=at)
    f.hold('foreR', box((0, 0.012, 0.010), 0.034, 0.014, 0.200), scale(GUNMETAL, 1.15), at=at)
    f.hold('foreR', _facing(skin([[(x * k, y * k + 0.012, z) for x, y in ((-0.019, -0.020), (0.019, -0.020), (0.022, 0.0), (0.017, 0.020), (-0.017, 0.020), (-0.022, 0.0))] for z, k in ((0.130, 0.9), (0.145, 1.05), (0.300, 0.95), (0.325, 0.75))]), (0, 0.012, 0.22)), furniture, at=at)
    f.hold('foreR', tube((0, 0.014, 0.320), (0, 0.014, 0.540), 0.0080, 0.0080, 9), GUNMETAL, at=at)
    f.hold('foreR', tube((0, 0.014, 0.535), (0, 0.014, 0.580), 0.0115, 0.0110, 9), GUNMETAL, at=at)
    stock = [(0.024, -0.105), (0.026, -0.290), (-0.080, -0.290), (-0.066, -0.250), (-0.022, -0.130), (-0.014, -0.105)]
    f.hold('foreR', plate([(-z, y) for y, z in stock], 0.030, 0.006), furniture, at=multiply(at, rotation(0, 90, 0)))
    f.hold('foreR', moved(box((0, 0, 0), 0.024, 0.085, 0.034), multiply(translation((0, -0.050, -0.090)), rotation(24, 0, 0))), furniture, at=at)
    path = [(0, -0.012, 0.075), (0, -0.075, 0.082 if west else 0.090), (0, -0.140, 0.094 if west else 0.125), (0, -0.175, 0.104 if west else 0.160)]
    for a, b in zip(path, path[1:]):
        d = geometry.sub(b, a)
        turn = np.degrees(np.arctan2(-d[2], -d[1]))
        f.hold('foreR', moved(box((0, 0, 0), 0.020, 0.072, 0.040), multiply(translation(lerp(a, b, 0.5)), rotation(float(turn), 0, 0))), GUNMETAL if west else scale(GUNMETAL, 0.8), at=at)
    if west:
        for z in (-0.055, 0.085): f.hold('foreR', box((0, 0.046, z), 0.012, 0.028, 0.014), GUNMETAL, at=at)
        f.hold('foreR', box((0, 0.062, 0.015), 0.014, 0.010, 0.170), GUNMETAL, at=at)
        f.hold('foreR', plate([(-0.012, 0), (0.012, 0), (0, 0.040)], 0.006), GUNMETAL, at=multiply(at, translation((0, 0.020, 0.335))))
    else:
        f.hold('foreR', tube((0, 0.036, 0.130), (0, 0.032, 0.360), 0.0085, 0.0085, 8), GUNMETAL, at=at)
        f.hold('foreR', box((0, 0.042, 0.510), 0.006, 0.040, 0.010), GUNMETAL, at=at)
        f.hold('foreR', box((0, 0.044, 0.120), 0.014, 0.012, 0.030), GUNMETAL, at=at)
    _trigger(f, at, -0.045)
    guns._flash(f, at, 0.58, 0.7, False)


def sabre(f):
    """Cavalry sabre: brass guard of three bars, wired grip"""
    at = kit._in_right_hand((24, -30, 14))
    line = []
    for i in range(9):
        t = i / 8
        bow = 0.080 * t ** 2
        line.append((0.066 + 0.72 * t, bow - 0.0145, bow + 0.0145) if i < 8 else (0.786, bow + 0.008, bow + 0.010))
    _blade(f, at, line, 0.0044, armour.STEEL)
    _grip(f, at, -0.072, 0.050, BLACK_LEATHER)
    side = multiply(at, rotation(0, 70, 0))
    f.hold('foreR', ball((0, 0.058, 0), 0.036, 0.007, 0.026, 12, 5), BRASS, at=side)
    for z in (-0.016, 0.0, 0.016):
        path = [(0.030, 0.056, z), (0.052, 0.020, z * 1.4), (0.046, -0.035, z * 1.2), (0.010, -0.078, 0)]
        for a, b in zip(path, path[1:]): f.hold('foreR', tube(a, b, 0.0038, 0.0038, 5, caps=False), BRASS, at=side)
    f.hold('foreR', ball((0, -0.082, 0), 0.013, 0.012, 0.015, 9, 5), BRASS, at=at)


GUNS = ('tunic_uniform', 'field_dress', 'kepi', 'shako', 'peaked_cap', 'fez', 'pickelhaube', 'pith_helmet', 'papakha', 'fur_busby', 'bearskin', 'slouch_hat', 'brodie', 'stahlhelm', 'adrian', 'm1_helmet', 'ssh_helmet', 'type90', 'rifle', 'smg', 'assault_rifle', 'sabre', 'rimless_helmet', 'cloth_cover', 'fringed_epaulettes', 'lion_mane', 'harness')
KIT = ('neck_cloth', 'knitted_cap')
ARMOUR = ()
