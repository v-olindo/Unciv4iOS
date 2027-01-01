"""The realistic style, continued: dress, hair, hats, armour, shields and loads of the Ancient and Classical eras. See real.py."""
from math import exp, cos, pi, sin
import numpy as np
import armour
import geometry
import kit
from figure import NATION1, NATION2, PLAIN
from geometry import Fur, Leather, Metal, Skin, add, ball, box, flat, moved, multiply, plate, ring_points, rotation, scale, skin, smooth, translation, tube
from real import (BRASS, _CAP, _TORSO, _arm, _bust, _dyed, _ease, _facing, _gathers, _haft, _hair, _leg_volume, _leg, _neck, _painted, _round_trunk, _skirt, _skirt_mesh, _sleeve, _strap, _trunk, outside, sheet, upper)
from sculpt import _dense, both, carve, chain, cut, ell, grow, melt, mesh, waves

ROPE, STRAW = (0.72, 0.60, 0.40), (0.70, 0.53, 0.30)


def _material(color): return getattr(color, 'material', 0)


def _lathe(rows, sides=22, center=(0, 0)):
    """Rings around an upright axis: (height, half width, half depth, z of the middle). Smooth except where a row is given twice."""
    out, part = [], []
    def ring(y, wide, deep, z): return [(center[0] + wide * sin(2 * pi * i / sides), y, center[1] + z + deep * cos(2 * pi * i / sides)) for i in range(sides)]
    def close():
        if len(part) > 1:
            solid = []
            for a, b in zip(part, part[1:]):
                middle = (center[0], (a[0] + b[0]) / 2 - (0.4 * abs(a[1] - b[1]) if a[0] < b[0] and a[1] > b[1] else 0), center[1] + (a[3] + b[3]) / 2)
                solid += _facing(skin([ring(*a), ring(*b)], caps=False), middle)
            out.extend(smooth(solid))
    for row in rows:
        row = tuple(row) + (0.0,) * (4 - len(row))
        if part and row == part[-1]:
            close()
            part = []
        part.append(row)
    close()
    return out


def split(m, value):
    """Cuts a mesh along the line where [value] of its points is zero. Returns the part below and the part above."""
    from sculpt import Mesh
    v = value(m.points)
    points, normals, sides, middle = list(m.points), list(m.normals), ([], []), {}
    def between(i, j):
        key = (min(i, j), max(i, j))
        if key not in middle:
            t = v[i] / (v[i] - v[j])
            middle[key] = len(points)
            points.append(m.points[i] + (m.points[j] - m.points[i]) * t)
            normals.append(m.normals[i] + (m.normals[j] - m.normals[i]) * t)
        return middle[key]
    for triangle in m.triangles:
        above = [bool(v[i] > 0) for i in triangle]
        if all(above) or not any(above):
            sides[above[0]].append(tuple(triangle))
            continue
        k = next(k for k in range(3) if above.count(above[k]) == 1)
        a, b, c = triangle[k], triangle[(k + 1) % 3], triangle[(k + 2) % 3]
        ab, ac = between(a, b), between(a, c)
        sides[above[k]].append((a, ab, ac))
        sides[not above[k]].extend(((ab, b, c), (ab, c, ac)))
    points, normals = np.array(points), np.array(normals)
    return tuple(Mesh(points, normals, np.array(s, int).reshape(-1, 3)) for s in sides)


def _painted_on(f, m, value, color, bones, out=0.0022, material=1):
    """Paint on skin: the part of a body mesh where [value] is above zero, a hair above it"""
    m = _halved(m)
    marked = split(_halved(m) if bones == 'head' else m, value)[1]
    f.sculpt(type(m)(marked.points + marked.normals * out, marked.normals, marked.triangles), Skin(color), bones=bones, material=material)


def _halved(m):
    """Each triangle in four"""
    from sculpt import Mesh
    a, b, c = m.triangles.T
    pairs = np.sort(np.concatenate([np.stack(p, 1) for p in ((a, b), (b, c), (c, a))]), axis=1)
    unique, where = np.unique(pairs, axis=0, return_inverse=True)
    ab, bc, ca = (where.reshape(-1) + len(m.points)).reshape(3, -1)
    n = m.normals[unique].mean(axis=1)
    return Mesh(np.concatenate((m.points, m.points[unique].mean(axis=1))), np.concatenate((m.normals, n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None])),
                np.concatenate([np.stack(k, 1) for k in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))]))


# --- Dress

def shoulder_wrap(f, color, team=PLAIN, over=0.0):
    def draw():
        _wrap(f, color, team, 0.036 if f.armoured else 0.018 if f.dressed else 0.0)
        f.wrapped = True
    f.later(1, draw)


def _wrap(f, color, team, over):
    """A length of cloth from the left shoulder across the body and under the right arm, its end hanging down the back"""
    slant = 0.80
    turn, many = 2 * np.pi * geometry.wear(7), 17 + 6 * geometry.wear(8)
    def folds(p):
        """They fan out from the shoulder, where they are gathered, and sag where the cloth crosses the belly"""
        x, y = 0.235 - p[:, 0], 1.50 - p[:, 1]
        far = np.hypot(x, y)
        angle = np.arctan2(y, np.maximum(x, 0.004)) + 0.16 * np.sin(far * 9 + turn) * far
        round_ = np.where(p[:, 2] > 0, angle, angle + 1.7)
        return 0.0215 * np.clip(far / 0.18, 0.40, 1) * (np.abs(np.sin(round_ * many / 2 + turn)) ** 0.7 - 0.45)
    belt = lambda p: 0.012 * np.exp(-((p[:, 1] - 1.105) / 0.050) ** 2)
    volume = grow(melt(0.05, _TORSO, ell((0.196, 1.402, 0), 0.066, 0.066, 0.068)), lambda p: 0.0275 + over + belt(p) + folds(p))
    def worn(p):
        x, y = p[:, 0], p[:, 1]
        d = np.maximum(volume(p), y - (1.420 + slant * (x + 0.020)))
        low = 1.045 + 0.50 * np.clip(x + 0.05, 0, 1) * 0.35 + 0.010 * np.sin(x * 60 + p[:, 2] * 40)
        return np.maximum(d, np.maximum(low - y, y - 1.515))
    back = cut(chain([(0.120, 1.440, -0.100 - over, 0.075, 0.016), (0.110, 1.20, -0.150 - over, 0.085, 0.014), (0.105, 0.92, -0.165 - over, 0.092, 0.013)]), low=lambda p: 0.93 + 0.01 * np.sin(p[:, 0] * 70))
    back = grow(back, lambda p: 0.006 * np.sin(p[:, 0] * 95))
    m = mesh(melt(0.02, worn, back), (-0.27, 0.90, -0.23), (0.31, 1.54, 0.21), 1250, 0.0080, ('wrap', over))
    f.sculpt(m, _dyed(color, relief=folds), team, _trunk, _material(color))


def _long_sleeves(f, color, team, low, wide, name):
    for side, s in (('R', -1), ('L', 1)):
        f.sculpt(mesh(_sleeve(s, low, wide, s), (min(s * 0.12, s * 0.36), low - 0.03, -0.12), (max(s * 0.12, s * 0.36), 1.50, 0.12), 340, 0.0075, (name, side)), _dyed(color), team, _arm(side), _material(color))


def _cuffs(f, color, team, y, r):
    for side, s in (('R', -1), ('L', 1)):
        f.put('fore' + side, tube((s * 0.2475, y + 0.030, 0.006), (s * 0.2490, y - 0.005, 0.008), r * 0.96, r, 10, 1.05), color, team)


def _front(out, top, low, wide, turn=0.0, steps=9):
    """A strip lying down the front of the clothed chest"""
    rows = []
    for i in range(steps):
        y = top + (low - top) * i / (steps - 1)
        rows.append([_round_trunk(y, out + 0.006 * sin(y * 40), turn * i / (steps - 1) + a) for a in (-wide, 0, wide)])
    return sheet(rows, 0.006, (0, (top + low) / 2, 0))


def caftan(f, color=kit.WHITE, team=NATION1, trim=kit.FUR):
    """Riding coat closed over the left breast, edged with fur, skirts split for the saddle"""
    upper(f, color, team)
    _skirt_mesh(f, color, team, 1.045, 0.36, 0.174, 0.245, 8, 0.055, 620, 0.86)
    _long_sleeves(f, color, team, 0.945, 0.072, 'coat sleeve')
    f.put('torso', _front(0.043, 1.440, 1.055, 0.16, 0.32), trim)
    edge = melt(0.01, *[chain([(0.082 * sin(a), 1.480 - 0.022 * cos(a), -0.012 + 0.072 * cos(a), 0.020) for a in (2 * pi * i / 10 for i in range(11))])])
    f.sculpt(mesh(grow(edge, lambda p: 0.003 * np.sin(p[:, 0] * 160) * np.sin(p[:, 2] * 150)), (-0.13, 1.42, -0.13), (0.13, 1.53, 0.12), 260, 0.0075, 'fur collar'), trim, bones='torso', material=4)
    _cuffs(f, trim, PLAIN, 0.945, 0.056)
    f.put('hips', _lathe([(0.735, 0.238, 0.206), (0.722, 0.256, 0.222), (0.690, 0.260, 0.225), (0.680, 0.236, 0.204)]), trim)


def long_robe(f, color, team=PLAIN, trim=kit.WHITE, trim_team=NATION1, sleeves=True, dots=None):
    """To the ankles, in deep folds, with wide sleeves and a bordered hem"""
    upper(f, color, team)
    _skirt_mesh(f, color, team, 1.045, 0.90, 0.174, 0.258, 9, 0.085, 900, 0.84, (0.085, trim, trim_team))
    f.put('torso', _front(0.038, 1.425, 1.06, 0.20), trim, trim_team)
    if sleeves:
        _long_sleeves(f, color, team, 0.985, 0.078, 'robe sleeve')
        _cuffs(f, trim, trim_team, 0.985, 0.060)
    if dots:
        for i in range(9):
            a = 2 * pi * (i + 0.5) / 9
            for y, k in ((0.62, 0.232), (0.40, 0.252)): f.put('hips', geometry.spot((sin(a) * k, y, cos(a) * k * 0.86), (sin(a), 0, cos(a)), 0.026), dots)


def _strips(f, bone, path, length, color, team=PLAIN, wide=0.013, lean=0.012):
    """A fringe: threads hanging along a path"""
    for (a, b) in zip(path, path[1:]):
        for t in (0.25, 0.75):
            x, y, z = geometry.lerp(a, b, t)
            k = 1 + lean / max((x * x + z * z) ** 0.5, 0.05)
            along = geometry.scale(geometry.unit(geometry.sub(b, a)), wide)
            low = (x * k, y - length, z * k)
            f.put(bone, _facing([flat(geometry.sub((x, y, z), along), add((x, y, z), along), low)], (0, y, 0)), color, team)


def fringed_wrap(f, color, team=NATION1, fringe=(0.93, 0.84, 0.62)):
    """Mesopotamian robe wound round the body: its fringed edge spirals from the hem to the left shoulder"""
    upper(f, color, team)
    f.fringed = True
    _skirt_mesh(f, color, team, 1.045, 0.56, 0.173, 0.222, 7, 0.045, 700, 0.84)
    for side, s in (('R', -1), ('L', 1)):
        f.sculpt(mesh(_sleeve(s, 1.225, 0.063, s), (min(s * 0.12, s * 0.32), 1.20, -0.10), (max(s * 0.12, s * 0.32), 1.50, 0.10), 300, 0.007, 'sleeve' + side), _dyed(color), team, _arm(side), _material(color))
    def around(y, a):
        t = max(0.0, (1.045 - y) / 0.56)
        r = 0.184 + 0.054 * t ** 0.85
        return (r * 1.02 * sin(a), y, r * 0.86 * cos(a)) if y < 1.045 else _round_trunk(y, 0.026, a)
    steps = 30
    for start, end, a0, a1, bone in ((0.500, 0.500, 0, 2 * pi, 'hips'), (0.640, 0.900, -2.6, 2.6, 'hips'), (1.100, 1.400, -1.7, 0.95, 'torso')):
        path = [around(start + (end - start) * i / steps, a0 + (a1 - a0) * i / steps) for i in range(steps + 1)]
        f.put(bone, sheet([path, [(x, y + 0.024, z) for x, y, z in path]], 0.006, (0, (start + end) / 2, 0)), scale(fringe, 0.92))
        _strips(f, bone, path, 0.065, fringe)


def fringe(f, color, y, radius, count=10, bone='hips', depth=0.84):
    path = [(sin(a) * radius * 1.05, y, cos(a) * radius * 1.05 * depth) for a in (2 * pi * i / (count * 2) for i in range(count * 2 + 1))]
    _strips(f, bone, path, 0.085, color)


def sash_panel(f, color, team=PLAIN, length=0.36):
    """Cloth hanging down the front of a kilt"""
    rows = []
    for i in range(7):
        t = i / 6
        y = 1.025 - length * t
        z = 0.148 + 0.052 * t
        rows.append([(x * (0.046 + 0.018 * t), y, z + 0.004 * cos(x * 7 + 2 * t) - 0.012 * x * x) for x in (-1, -0.5, 0, 0.5, 1)])
    f.put('hips', sheet(rows, 0.006, (0, 0.8, -1)), scale(color, 0.92) if color is kit.WHITE else color, team)


def leather_apron(f): f.later(2, lambda: _apron(f, outside(f) + (0.024 if f.wrapped else 0.022 if getattr(f, 'fringed', False) else 0.0)))


def _apron(f, out):
    hide = Leather((0.50, 0.34, 0.21))
    f.put('torso', _front(out, 1.36, 1.05, 0.62), hide)
    rows = [[((0.192 + 0.066 * t) * sin(a), 1.05 - 0.42 * t, (0.192 + 0.066 * t) * 0.86 * cos(a) + 0.006) for a in (-1.15, -0.75, -0.35, 0, 0.35, 0.75, 1.15)] for t in (0, 0.25, 0.5, 0.75, 1)]
    f.put('hips', sheet(rows, 0.007, (0, 0.8, 0)), hide)
    for s in (-1, 1): f.put('torso', _strap([_round_trunk(1.36, out, s * 0.55), _round_trunk(1.42, out, s * 0.62), (s * 0.085, 1.492, 0.030), (s * 0.075, 1.505, -0.050)], 0.022, (0, 1.36, 0)), hide)


def necklace(f, color, team=PLAIN, y=1.445, drop=0.030, beads=22):
    """Beads lying on the collar bones"""
    for i in range(beads):
        a = 2 * pi * i / beads
        yy = y - drop * (cos(a) * 0.5 + 0.5) + 0.020 * (1 - cos(a)) * 0.5
        x, _, z = _round_trunk(min(yy, 1.44), 0.006, a)
        k = 1 - max(0.0, yy - 1.43) * 6
        f.put('torso', ball((x * k, yy, z * k + 0.004), 0.0095, 0.0095, 0.0085, 6, 4), color, team)


def headband(f, color, team=PLAIN):
    band = cut(grow(ell((0, 1.684, -0.018), 0.0955, 0.101, 0.112), lambda p: 0.0015 * np.sin(p[:, 1] * 260)), low=lambda p: 1.676 - 0.10 * p[:, 2], high=lambda p: 1.704 - 0.10 * p[:, 2])
    f.sculpt(mesh(band, (-0.12, 1.65, -0.15), (0.12, 1.73, 0.12), 190, 0.0055, 'headband'), scale(color, 0.94) if color is kit.WHITE else color, team, 'head', _material(color))
    for s in (-1, 1): f.put('head', moved(box((0, -0.045, 0), 0.018, 0.090, 0.005), multiply(translation((s * 0.012, 1.690, -0.126)), rotation(12, 0, s * 12))), color, team)


def hem_squares(f):
    """Woven squares above the hem of an unku"""
    for i in range(12):
        a = 2 * pi * (i + 0.5) / 12
        k = 0.240
        corners = [((k + 0.014 * (0.70 - y) / 0.05) * sin(a + d), y, (k + 0.014 * (0.70 - y) / 0.05) * 0.82 * cos(a + d)) for d, y in ((-0.17, 0.725), (0.17, 0.725), (0.17, 0.665), (-0.17, 0.665))]
        f.put('hips', _facing([flat(*corners[:3]), flat(corners[0], corners[2], corners[3])], (0, 0.70, 0)), (0.92, 0.88, 0.78) if i % 2 else (0.62, 0.20, 0.15))


def hem_band(f, color):
    path = [((0.232 + 0.010 * d) * sin(a), 0.80 - 0.05 * d, (0.232 + 0.010 * d) * 0.82 * cos(a)) for d in (0,) for a in (2 * pi * i / 30 for i in range(31))]
    f.put('hips', _facing(skin([path, [(x * 1.03, y - 0.05, z * 1.03) for x, y, z in path]], None, False), (0, 0.77, 0)), color)


def legging_fringe(f, color):
    for side, s in (('R', -1), ('L', 1)):
        for i in range(9):
            y = 0.86 - 0.080 * i
            x = 0.176 - 0.045 * (0.86 - y) / 0.64
            f.put(('leg' if y > 0.5 else 'shin') + side, [flat((s * x, y, -0.006), (s * x, y - 0.045, 0.004), (s * (x + 0.050), y - 0.060, 0.0))], color)


# --- Hair and beards

def bobbed_hair(f, color):
    """Straight hair to the shoulders, cut in a fringe over the brow"""
    volume = melt(0.018, carve(0.008, ell((0, 1.684, -0.018), 0.090, 0.094, 0.105), ell((0, 1.594, 0.100), 0.062, 0.078, 0.075)),
                  chain([(0, 1.660, -0.062, 0.084, 0.050), (0, 1.560, -0.078, 0.086, 0.038), (0, 1.495, -0.080, 0.086, 0.030)]),
                  *both(lambda s: chain([(s * 0.080, 1.690, 0.012, 0.018, 0.040), (s * 0.088, 1.600, 0.006, 0.017, 0.044), (s * 0.090, 1.505, 0.004, 0.015, 0.042)])))
    color = np.array(color)
    lock = lambda p: 0.0030 * np.sin(np.arctan2(p[:, 0], p[:, 2] + 0.02) * 40)
    m = mesh(cut(grow(volume, lock), low=1.490), (-0.13, 1.47, -0.16), (0.13, 1.80, 0.12), 760, 0.0058, 'bobbed hair')
    f.sculpt(m, lambda p, n: (color + 0.02) * (1.0 + 90 * lock(p))[:, None], bones=lambda p: (['head'] * len(p), ['torso'] * len(p), 0.55 + 0.45 * _ease((p[:, 1] - 1.50) / 0.10)), material=4)


def topknot(f, color=kit.BLACK):
    volume = melt(0.012, _CAP, ell((0, 1.785, -0.030), 0.030, 0.030, 0.032), cut(ell((0, 1.625, -0.050), 0.070, 0.058, 0.062), low=1.585))
    _hair(f, volume, color, 460, 'topknot')
    f.put('head', tube((0, 1.756, -0.028), (0, 1.768, -0.029), 0.026, 0.025, 9), (0.62, 0.16, 0.12))


def square_beard(f, color=kit.BLACK):
    """Long, curled in rows and cut straight, as on Assyrian reliefs"""
    curl = lambda p: 0.0045 * np.sin(p[:, 1] * 190) * np.cos(p[:, 0] * 130)
    volume = carve(0.008, melt(0.02, ell((0, 1.560, 0.050), 0.064, 0.050, 0.050), chain([(0, 1.560, 0.062, 0.052, 0.034), (0, 1.480, 0.082, 0.046, 0.028), (0, 1.405, 0.112, 0.044, 0.022)])),
                   ell((0, 1.590, 0.108), 0.022, 0.012, 0.022), ell((0, 1.655, 0.06), 0.08, 0.044, 0.08))
    volume = melt(0.008, volume, *both(lambda s: chain([(s * 0.003, 1.5945, 0.102, 0.008), (s * 0.026, 1.586, 0.094, 0.008), (s * 0.044, 1.562, 0.074, 0.010)])))
    color = np.array(color)
    f.sculpt(mesh(cut(grow(volume, curl), low=1.402), (-0.09, 1.38, -0.02), (0.09, 1.63, 0.16), 620, 0.0050, 'square beard'), lambda p, n: (color + 0.03) * (1.0 + 70 * curl(p))[:, None], bones='head', material=4)


def white_beard(f, color=(0.92, 0.91, 0.88)):
    volume = carve(0.008, melt(0.02, ell((0, 1.560, 0.050), 0.064, 0.050, 0.050), chain([(0, 1.550, 0.066, 0.050, 0.034), (0, 1.450, 0.100, 0.042, 0.026), (0, 1.350, 0.136, 0.012, 0.010)])), ell((0, 1.590, 0.108), 0.022, 0.012, 0.022), ell((0, 1.655, 0.06), 0.08, 0.044, 0.08))
    _hair(f, volume, color, 460, 'white beard')
    armour.moustache(f, color)


def roach(f, color=kit.BLACK):
    """Head plucked at the sides, a stiff crest along the middle, a scalp lock behind"""
    crest = lambda p: 0.0
    def ridge(p):
        a = np.arctan2(p[:, 1] - 1.660, p[:, 2] + 0.018)
        r = np.hypot((p[:, 2] + 0.018) / 1.12, p[:, 1] - 1.660)
        top = 0.158 + 0.012 * np.sin(np.clip(a, 0, pi)) + 0.004 * np.sin(a * 60)
        return np.maximum(np.maximum(r - top, 0.085 - r), np.maximum(np.abs(p[:, 0]) - 0.013 - 0.10 * np.clip(0.12 - r, 0, 1), np.maximum(0.75 - a, a - 3.0) * r)) * 0.8
    color = np.array(color)
    f.sculpt(mesh(ridge, (-0.04, 1.62, -0.21), (0.04, 1.84, 0.16), 460, 0.0052, 'roach'), lambda p, n: (color + 0.02) * (0.9 + 0.25 * np.sin(np.arctan2(p[:, 1] - 1.66, p[:, 2]) * 60))[:, None], bones='head', material=4)
    f.sculpt(mesh(chain([(0, 1.66, -0.112, 0.016), (0.004, 1.58, -0.124, 0.013), (0.008, 1.50, -0.132, 0.008)]), (-0.04, 1.47, -0.17), (0.04, 1.70, -0.07), 90, 0.007, 'scalp lock'), color, bones=_neck, material=4)


# --- Hats and helmets

def _cloth_cap(f, volume, color, team, name, triangles=420, low=(-0.17, 1.60, -0.19), high=(0.17, 1.95, 0.17), rough=0.003, step=0.0068):
    f.sculpt(mesh(grow(volume, lambda p: rough * waves(p * 1.8, 2.0)), low, high, triangles, step, name), _dyed(color) if _material(color) == 0 else color, team, 'head', _material(color))


def head_wrap(f, color, team=PLAIN):
    """Cloth tied behind the head, the ends hanging"""
    folds = lambda p: 0.0028 * np.sin(p[:, 1] * 160 + 60 * p[:, 2] * 0.5 + 3 * np.sin(p[:, 0] * 20))
    volume = melt(0.014, cut(ell((0, 1.688, -0.018), 0.094, 0.098, 0.109), low=lambda p: 1.672 - 0.30 * p[:, 2] - 0.02), ell((0, 1.655, -0.122), 0.030, 0.024, 0.022), *both(lambda s: chain([(s * 0.012, 1.645, -0.128, 0.022, 0.009), (s * 0.034, 1.560, -0.136, 0.026, 0.008)])))
    f.sculpt(mesh(grow(volume, folds), (-0.12, 1.53, -0.17), (0.12, 1.81, 0.12), 460, 0.0062, 'head wrap'), _dyed(color, relief=folds), team, 'head')


def _feather(at, length, wide, bend=0.03, notch=True):
    """A feather with a quill, standing on [at]"""
    left, right, quill = [], [], []
    for i in range(6):
        t = i / 5
        w = wide * (0.30 + 1.0 * sin(pi * (0.12 + 0.80 * t)))
        y, z = length * t, -bend * t * t
        left.append((-w, y - 0.012 * (1 - t), z - 0.004))
        right.append((w, y - 0.012 * (1 - t), z - 0.004))
        quill.append((0, y + (0.016 if i == 5 else 0), z))
    solid = []
    for i in range(5):
        for side in (left, right):
            solid += _facing([flat(quill[i], side[i], side[i + 1]), flat(quill[i], side[i + 1], quill[i + 1])], (0, length / 2, -1))
    return moved(smooth(solid), at)


def feather_band(f, feathers, team=NATION1, count=5):
    headband(f, Leather((0.80, 0.62, 0.30)))
    for i in range(count):
        lean = (i - (count - 1) / 2) * (84 / max(count, 3))
        at = multiply(translation((-lean * 0.0009, 1.700, -0.112 + abs(lean) * 0.0004)), rotation(-16, 0, -lean))
        f.put('head', _feather(at, 0.235, 0.016), scale(feathers, 0.92), team)
        f.put('head', _feather(multiply(at, translation((0, 0.175, 0.003))), 0.060, 0.013), (0.13, 0.11, 0.11))


def standing_feathers(f):
    """Gustoweh: a fitted cap with a silver-coloured band, covered in small feathers, one great feather standing in a socket"""
    _cloth_cap(f, cut(ell((0, 1.690, -0.016), 0.094, 0.100, 0.109), low=1.676), Leather((0.70, 0.54, 0.36)), PLAIN, 'gustoweh', 320)
    f.put('head', _lathe([(1.672, 0.0945, 0.1095, -0.016), (1.676, 0.099, 0.1145, -0.016), (1.704, 0.0985, 0.114, -0.016), (1.708, 0.093, 0.108, -0.016)]), scale(kit.WHITE, 0.92), NATION2)
    for i in range(16):
        a = 2 * pi * i / 16
        at = multiply(translation((0.070 * sin(a), 1.735, -0.016 + 0.080 * cos(a))), multiply(rotation(0, a * 180 / pi, 0), rotation(74, 0, 0)))
        f.put('head', _feather(at, 0.085, 0.012, 0.02), (0.92, 0.90, 0.85) if i % 2 else (0.50, 0.42, 0.34))
    for lean, long, c, team in ((0, 0.30, scale(kit.WHITE, 0.95), NATION1), (-34, 0.20, (0.92, 0.90, 0.85), PLAIN), (34, 0.20, (0.92, 0.90, 0.85), PLAIN)):
        f.put('head', _feather(multiply(translation((-lean * 0.0007, 1.775, -0.015)), rotation(-8, 20, -lean)), long, 0.019, 0.04), c, team)


def hair_with_feathers(f, color=kit.BLACK):
    topknot(f, color)
    for lean in (-16, 8):
        at = multiply(translation((0, 1.80, -0.050)), rotation(-16, 0, lean))
        f.put('head', _feather(at, 0.20, 0.014), (0.12, 0.11, 0.12))
        f.put('head', _feather(multiply(at, translation((0, 0.150, 0.003))), 0.055, 0.013), (0.92, 0.90, 0.86))


def blue_crown(f):
    """Khepresh: a tall cap flaring backwards, covered in gold discs, with the cobra on the brow"""
    blue = Leather((0.14, 0.27, 0.58))
    volume = melt(0.02, cut(ell((0, 1.700, -0.016), 0.097, 0.110, 0.113), low=1.668), carve(0.02, ell((0, 1.800, -0.060), 0.086, 0.105, 0.110, -24), *both(lambda s: ell((s * 0.115, 1.80, -0.06), 0.040, 0.10, 0.11))))
    f.sculpt(mesh(volume, (-0.13, 1.64, -0.21), (0.13, 1.94, 0.13), 560, 0.0070, 'blue crown'), blue, bones='head', material=2)
    f.put('head', _lathe([(1.668, 0.097, 0.113, -0.016), (1.670, 0.101, 0.117, -0.016), (1.688, 0.100, 0.116, -0.016), (1.690, 0.096, 0.112, -0.016)]), armour.GOLD)
    f.put('head', tube((0, 1.690, 0.098), (0, 1.745, 0.112), 0.009, 0.013, 7), armour.GOLD)


def leaf_wreath(f, color=(0.30, 0.52, 0.22)):
    for i in range(26):
        a = 2 * pi * i / 26
        at = multiply(translation((0.090 * sin(a), 1.702 + 0.008 * (i % 3), -0.018 + 0.105 * cos(a))), multiply(rotation(0, a * 180 / pi, 0), rotation(-62 + 20 * (i % 2), 0, 62 if i % 2 else -50)))
        f.put('head', _feather(at, 0.062, 0.011, 0.012), scale(color, 0.72 + 0.14 * (i % 4)))


def fur_hood(f, color=kit.FUR):
    tufts = lambda p: 0.005 * np.sin(p[:, 0] * 120 + 2 * np.sin(p[:, 1] * 50)) * np.sin(p[:, 1] * 105 + p[:, 2] * 60)
    volume = melt(0.04, carve(0.012, ell((0, 1.680, -0.022), 0.106, 0.112, 0.122), ell((0, 1.606, 0.115), 0.060, 0.094, 0.085)), chain([(0, 1.60, -0.025, 0.094, 0.090), (0, 1.52, -0.018, 0.094, 0.088)]),
                  cut(grow(_TORSO, 0.042), low=lambda p: 1.390 + 0.014 * np.sin(np.arctan2(p[:, 0], p[:, 2]) * 17), high=1.52), *both(lambda s: cut(ell((s * 0.19, 1.40, 0), 0.084, 0.090, 0.090), low=1.375)))
    volume = grow(carve(0.012, volume, ell((0, 1.608, 0.120), 0.058, 0.088, 0.095), ell((0, 1.625, 0.01), 0.074, 0.105, 0.083)), tufts)
    c = np.array(color)
    f.sculpt(mesh(volume, (-0.32, 1.35, -0.20), (0.32, 1.83, 0.19), 1000, 0.008, 'fur hood'), lambda p, n: c * (1 + 45 * tufts(p))[:, None], bones=lambda p: (['head'] * len(p), ['torso'] * len(p), _ease((p[:, 1] - 1.52) / 0.09 + 0.5)), material=4)


def shoulder_fur(f, color):
    """Pelt over the left shoulder and down the back, a paw hanging in front"""
    tufts = lambda p: 0.006 * np.sin(p[:, 0] * 95 + 2 * np.sin(p[:, 1] * 40)) * np.sin(p[:, 1] * 80 + p[:, 2] * 50)
    over = cut(grow(melt(0.05, _TORSO, ell((0.196, 1.402, 0), 0.068, 0.070, 0.070)), 0.030), low=lambda p: np.where(p[:, 2] < 0, 1.02, 1.27) - 0.55 * np.minimum(0, p[:, 0] - 0.02) + 0.02 * np.sin(p[:, 0] * 45), high=lambda p: 1.470 + 0.55 * np.clip(p[:, 0] - 0.0, -0.3, 0.09))
    volume = melt(0.03, over, chain([(0.100, 1.36, 0.128, 0.050, 0.018), (0.085, 1.22, 0.146, 0.036, 0.016), (0.075, 1.10, 0.150, 0.022, 0.014)]))
    c = np.array(color)
    f.sculpt(mesh(grow(volume, tufts), (-0.26, 0.98, -0.20), (0.31, 1.53, 0.20), 900, 0.009, 'pelt'), lambda p, n: c * (1 + 32 * tufts(p))[:, None], bones=_trunk, material=4)


def pointed_fur_hat(f, cloth=kit.WHITE, team=NATION1, fur=kit.FUR):
    _cloth_cap(f, melt(0.03, cut(ell((0, 1.700, -0.016), 0.094, 0.098, 0.106), low=1.70), chain([(0, 1.76, -0.016, 0.060), (0, 1.845, -0.022, 0.030), (0, 1.900, -0.026, 0.010)])), cloth, team, 'pointed hat')
    _fur_ring(f, fur)


def _fur_ring(f, fur, y=1.695):
    tufts = lambda p: 0.0045 * np.sin(np.arctan2(p[:, 0], p[:, 2]) * 34 + p[:, 1] * 60) * np.sin(p[:, 1] * 130)
    def ring(p):
        r = np.hypot(p[:, 0] / 0.93, (p[:, 2] + 0.016) / 1.07) - 0.104
        return np.hypot(r / 0.75, (p[:, 1] - y - 0.12 * p[:, 2] * -0.4) / 1.25) * 0.8 - 0.022
    c = np.array(fur)
    f.sculpt(mesh(grow(ring, tufts), (-0.15, y - 0.06, -0.18), (0.15, y + 0.06, 0.15), 520, 0.0075, ('fur ring', y)), lambda p, n: c * (1 + 45 * tufts(p))[:, None], bones='head', material=4)


def fur_cap(f, cloth=kit.WHITE, team=NATION2, fur=kit.FUR):
    _cloth_cap(f, cut(ell((0, 1.715, -0.016), 0.100, 0.098, 0.112), low=1.70), cloth, team, 'round cap')
    _fur_ring(f, fur)


def wool_cap(f):
    """Chullo: knitted, with ear flaps, cords and a patterned band"""
    _cloth_cap(f, melt(0.02, cut(ell((0, 1.696, -0.016), 0.096, 0.108, 0.110), low=1.676), chain([(0, 1.79, -0.018, 0.030), (0, 1.835, -0.024, 0.012)]), *both(lambda s: chain([(s * 0.090, 1.690, 0.000, 0.012, 0.036), (s * 0.092, 1.620, 0.004, 0.010, 0.026), (s * 0.090, 1.570, 0.010, 0.008, 0.010)]))),
               scale(kit.WHITE, 0.92), NATION2, 'chullo', 560, (-0.13, 1.54, -0.15))
    f.put('head', _lathe([(1.690, 0.0985, 0.1125, -0.016), (1.692, 0.1005, 0.1145, -0.016), (1.718, 0.0985, 0.1125, -0.016), (1.720, 0.095, 0.109, -0.016)]), scale(kit.WHITE, 0.92), NATION1)
    f.put('head', ball((0, 1.845, -0.024), 0.018, 0.018, 0.018, 8, 5), (0.94, 0.90, 0.80))
    for s in (-1, 1): f.put('head', tube((s * 0.090, 1.575, 0.010), (s * 0.098, 1.450, 0.020), 0.004, 0.008, 5), (0.94, 0.90, 0.80))


def straw_hat(f, radius=0.185, height=0.125, color=(0.86, 0.74, 0.44)):
    """Cone of plaited straw in rings"""
    r = radius * 1.12
    for i in range(7):
        t, u = i / 7, (i + 1) / 7
        f.put('head', _lathe([(1.690 + (height + 0.035) * t ** 0.85, r * (1 - t), r * (1 - t), -0.010), (1.690 + (height + 0.035) * u ** 0.85 - 0.003, r * (1 - u) + 0.004, r * (1 - u) + 0.004, -0.010)], 20), scale(color, 1.0 - 0.10 * (i % 2)))
    f.put('head', _facing(_lathe([(1.690, r, r, -0.010), (1.725, 0.08, 0.08, -0.010)], 20), (0, 2.2, 0)), scale(color, 0.62))


def _brimmed(f, name, brim, crown, color, droop=0.0, turned=0.0, band=None):
    """Felt or straw hat. [brim]: width beyond the head. [turned]: sides rolled up."""
    rows = []
    for k in (0.0, 0.35, 0.70, 1.0):
        rows.append([((0.094 + brim * k) * sin(a), 1.700 - droop * k * k + turned * k * k * abs(sin(a)) ** 3 * brim, -0.014 + (0.108 + brim * k) * cos(a)) for a in (2 * pi * i / 28 for i in range(29))])
    f.put('head', sheet(rows, 0.006, (0, 1.2, 0)), color)
    f.put('head', _facing([flat(*((p[0], p[1] - 0.004, p[2]) for p, _ in reversed(t))) for t in skin(rows, None, False)], (0, 2.4, 0)), scale(color, 0.7))
    _cloth_cap(f, cut(crown, low=1.698), color, PLAIN, name, 320, rough=0.0025)
    if band: f.put('head', _lathe([(1.700, 0.097, 0.111, -0.014), (1.702, 0.101, 0.115, -0.014), (1.724, 0.099, 0.113, -0.014), (1.726, 0.093, 0.107, -0.014)]), scale(kit.WHITE, 0.94), band)


def sun_hat(f, color=(0.80, 0.68, 0.42)): _brimmed(f, 'petasos', 0.080, ell((0, 1.700, -0.014), 0.096, 0.080, 0.110), color, droop=0.010)


def felt_hat(f, color=(0.42, 0.30, 0.20)):
    crown = melt(0.02, ell((0, 1.700, -0.014), 0.095, 0.115, 0.108), chain([(0, 1.70, -0.014, 0.090, 0.098), (0, 1.775, -0.014, 0.080, 0.086)]))
    _brimmed(f, 'felt hat', 0.085, carve(0.02, crown, ell((0, 1.835, -0.014), 0.018, 0.024, 0.08)), Fur(color), turned=0.35, band=NATION2)


def raccoon_cap(f, fur=(0.46, 0.38, 0.30), dark=(0.20, 0.16, 0.13)):
    c, d = np.array(fur), np.array(dark)
    tufts = lambda p: 0.004 * np.sin(np.arctan2(p[:, 0], p[:, 2]) * 30 + p[:, 1] * 70) * np.sin(p[:, 1] * 120)
    volume = cut(ell((0, 1.705, -0.016), 0.108, 0.088, 0.122), low=1.675)
    f.sculpt(mesh(grow(volume, tufts), (-0.13, 1.64, -0.16), (0.13, 1.82, 0.13), 460, 0.0075, 'raccoon cap'), lambda p, n: c * (1 + 50 * tufts(p))[:, None], bones='head', material=4)
    tail = grow(chain([(0.040, 1.690, -0.120, 0.024), (0.060, 1.580, -0.150, 0.032), (0.066, 1.440, -0.158, 0.030), (0.066, 1.360, -0.158, 0.008)]), tufts)
    f.sculpt(mesh(tail, (0.0, 1.33, -0.21), (0.12, 1.72, -0.08), 300, 0.0085, 'raccoon tail'), lambda p, n: np.where((np.sin((p[:, 1] - 1.35) * 78) > 0)[:, None], c, d) * (1 + 40 * tufts(p))[:, None], bones=_neck, material=4)


def nemes(f, cloth=kit.LINEN, stripe=kit.WHITE, team=NATION1):
    """Striped headcloth, tied behind, with lappets on the chest and a bronze cobra on the brow"""
    volume = melt(0.018, cut(ell((0, 1.690, -0.018), 0.095, 0.100, 0.110), low=lambda p: 1.684 - 0.35 * np.clip(-p[:, 2], 0, 1)),
                  *both(lambda s: chain([(s * 0.092, 1.690, -0.030, 0.014, 0.050), (s * 0.122, 1.590, -0.036, 0.014, 0.060), (s * 0.120, 1.510, -0.020, 0.022, 0.050)]),
                        lambda s: chain([(s * 0.108, 1.530, 0.010, 0.032, 0.020), (s * 0.088, 1.440, 0.098, 0.034, 0.010), (s * 0.084, 1.350, 0.128, 0.036, 0.009)])),
                  chain([(0, 1.66, -0.105, 0.060, 0.034), (0, 1.52, -0.118, 0.070, 0.028), (0, 1.42, -0.132, 0.022, 0.018)]))
    m = mesh(volume, (-0.18, 1.32, -0.18), (0.18, 1.81, 0.17), 700, 0.0068, 'nemes')
    bones = lambda p: (['head'] * len(p), ['torso'] * len(p), _ease((p[:, 1] - 1.52) / 0.12 + 0.5))
    stripes = lambda p: np.sin(np.where(p[:, 1] > 1.60, np.hypot(p[:, 0], p[:, 1] - 1.55) * 190, (p[:, 1] - 1.60) * 190 + 9.5)) - 0.1
    for part, c, side in zip(split(_halved(m), stripes), (cloth, scale(stripe, 0.95)), (PLAIN, team)): f.sculpt(part, c, side, bones, 0)
    f.put('head', tube((0, 1.694, 0.090), (0, 1.735, 0.106), 0.010, 0.013, 7), armour.GOLD)
    f.put('head', _lathe([(1.680, 0.095, 0.111, -0.018), (1.682, 0.098, 0.114, -0.018), (1.696, 0.0975, 0.1135, -0.018), (1.698, 0.094, 0.110, -0.018)]), armour.GOLD)


def soft_tiara(f, color=(0.93, 0.80, 0.42), band=kit.WHITE, team=NATION2):
    """Persian felt cap with cheek flaps, its point falling forward"""
    volume = melt(0.03, cut(ell((0, 1.695, -0.018), 0.098, 0.104, 0.112), low=1.680), chain([(0, 1.76, -0.02, 0.060), (0, 1.825, 0.010, 0.036), (0, 1.815, 0.060, 0.018)]),
                  *both(lambda s: chain([(s * 0.088, 1.690, 0.004, 0.014, 0.040), (s * 0.088, 1.590, 0.010, 0.013, 0.038), (s * 0.066, 1.525, 0.040, 0.016, 0.022)])), chain([(0, 1.66, -0.10, 0.070, 0.026), (0, 1.52, -0.10, 0.078, 0.022)]))
    f.sculpt(mesh(volume, (-0.13, 1.49, -0.16), (0.13, 1.88, 0.12), 760, 0.0068, 'tiara'), _dyed(color), bones=lambda p: (['head'] * len(p), ['torso'] * len(p), _ease((p[:, 1] - 1.50) / 0.10 + 0.4)))
    headband(f, band, team)


def long_hood(f, color, team=PLAIN): armour.wool_hood(f, color)


def beret(f):
    _cloth_cap(f, melt(0.02, cut(ell((0, 1.700, -0.016), 0.094, 0.070, 0.108), low=1.695), ell((0.026, 1.752, -0.020), 0.118, 0.036, 0.124, 6)), scale(kit.WHITE, 0.92), NATION1, 'beret', 360)
    f.put('head', tube((0.026, 1.785, -0.020), (0.030, 1.802, -0.022), 0.006, 0.004, 5), scale(kit.WHITE, 0.92), NATION1)


# Helmets are turned shapes with edging, rivets and guards of their own

def _bowl(f, color, rows, trim=None, sides=24):
    f.put('head', _lathe(rows, sides), color)
    y, wide, deep, z = rows[0]
    if trim: f.put('head', _lathe([(y - 0.004, wide * 0.99, deep * 0.99, z), (y - 0.002, wide * 1.035, deep * 1.03, z), (y + 0.018, wide * 1.030, deep * 1.027, z), (y + 0.020, wide * 0.98, deep * 0.98, z)], sides), trim)
    for i in range(10):
        a = 2 * pi * (i + 0.5) / 10
        f.put('head', ball((wide * 1.035 * sin(a), y + 0.008, z + deep * 1.03 * cos(a)), 0.0048, 0.0048, 0.0048, 5, 3), scale(trim or color, 1.1))


def _dome(low, top, wide=0.098, deep=0.113, z=-0.014, power=2.0, count=7):
    """Rows of a helmet's bowl"""
    out = []
    for i in range(count):
        t = i / (count - 1)
        k = max(0.0, 1 - t ** power) ** (1 / power) if t < 1 else 0.02
        out.append((low + (top - low) * t, wide * max(k, 0.02), deep * max(k, 0.02), z))
    return out


def _cheeks(f, color, trim, long=0.110):
    for s in (-1, 1):
        rows = []
        for i in range(5):
            t = i / 4
            half = 0.034 * (1 - 0.45 * t)
            rows.append([(s * (0.095 - 0.012 * t - 0.10 * max(0, z) ** 1.4), 1.668 - long * t, z) for z in (0.006 + 0.026 * t + half * k for k in (-1, -0.33, 0.33, 1))])
        f.put('head', sheet(rows, 0.004, (0, 1.62, 0)), color)


def cap_helmet(f, color=kit.BRONZE):
    _bowl(f, color, _dome(1.676, 1.800), scale(color, 0.85))
    _cheeks(f, scale(color, 0.92), color)


def conical_helmet(f, color=kit.BRONZE, flaps=True):
    """Assyrian: a tall cone with a raised band, over a curtain of scales"""
    _bowl(f, color, [(1.676, 0.099, 0.114, -0.014), (1.720, 0.096, 0.110, -0.014), (1.780, 0.074, 0.085, -0.014), (1.850, 0.040, 0.046, -0.016), (1.905, 0.014, 0.016, -0.018), (1.930, 0.004, 0.004, -0.018)], scale(color, 0.85))
    if flaps: _aventail(f, scale(color, 0.75))


def _aventail(f, color, low=1.520):
    """Mail or scales from the rim to the shoulders, open at the face"""
    for i in range(6):
        y = 1.680 - (1.680 - low) * i / 6
        h = (1.680 - low) / 6
        k = i / 6
        row = [[((0.097 + 0.018 * (k + d)) * sin(a), y - h * d * 1.25, -0.014 + (0.112 + 0.010 * (k + d)) * cos(a)) for a in (pi - 2.25 + 4.5 * j / 22 for j in range(23))] for d in (0, 1)]
        f.put('head', smooth(_facing(skin(row, None, False), (0, y - 0.02, -0.014))), scale(color, 0.90 + 0.14 * (i % 2)))


def spangen_helmet(f, color=Metal((0.62, 0.63, 0.67)), bands=kit.BRONZE):
    """Pointed helmet of plates riveted to a bronze frame, with a nose guard"""
    rows = [(1.676, 0.099, 0.114, -0.014), (1.725, 0.096, 0.111, -0.014), (1.780, 0.078, 0.091, -0.015), (1.835, 0.044, 0.052, -0.017), (1.875, 0.012, 0.014, -0.018), (1.890, 0.003, 0.003, -0.018)]
    _bowl(f, color, rows, bands)
    for i in range(6):
        a = pi * i / 3
        path = [((w + 0.003) * sin(a), y, z + (d + 0.003) * cos(a)) for y, w, d, z in rows[:5]]
        f.put('head', _strap(path, 0.018, (0, 1.70, -0.014)), bands)
        for x, y, z in path[1:4]: f.put('head', ball((x * 1.02, y, z), 0.0042, 0.0042, 0.0042, 5, 3), bands)
    f.put('head', moved(plate([(-0.007, -0.070), (0.007, -0.070), (0.012, 0.0), (0.007, 0.010), (-0.007, 0.010), (-0.012, 0.0)], 0.006), multiply(translation((0, 1.682, 0.110)), rotation(-10, 0, 0))), bands)
    _aventail(f, armour.DARK_STEEL)


def crested_helmet(f, color, crest, crest_team=PLAIN):
    """Chinese bronze helmet: cast in one piece, with a face opening and a plume tube"""
    rows = _dome(1.676, 1.795)
    _bowl(f, color, rows, scale(color, 0.85))
    f.put('head', sheet([[((0.0985 + 0.004 * k) * sin(a), 1.678 - 0.115 * k, -0.014 + (0.1135 + 0.003 * k) * cos(a)) for a in (pi - 2.05 + 4.1 * i / 18 for i in range(19))] for k in (0, 0.5, 1)], 0.004, (0, 1.62, -0.014)), color)
    f.put('head', tube((0, 1.785, -0.014), (0, 1.840, -0.018), 0.011, 0.009, 8), color)
    plume = grow(chain([(0, 1.840, -0.018, 0.012), (0, 1.905, -0.030, 0.026), (0, 1.915, -0.085, 0.030), (0, 1.840, -0.135, 0.022), (0, 1.775, -0.150, 0.006)]), lambda p: 0.004 * np.sin(np.arctan2(p[:, 0], p[:, 1] - 1.87) * 9))
    f.sculpt(mesh(plume, (-0.05, 1.75, -0.20), (0.05, 1.96, 0.02), 340, 0.0075, 'plume'), scale(crest, 0.94), crest_team, 'head', 4)


def comb_helmet(f, color=kit.BRONZE, crest=kit.BRONZE, team=PLAIN):
    """Villanovan: a round cap with a tall pointed comb of sheet bronze"""
    _bowl(f, color, _dome(1.676, 1.790), scale(color, 0.85))
    outline = [(0.120, 1.735), (0.100, 1.800), (0.045, 1.880), (-0.010, 1.945), (-0.070, 1.885), (-0.128, 1.805), (-0.142, 1.735)]
    inner = [(0.103, 1.715), (0.085, 1.755), (0.045, 1.785), (-0.010, 1.792), (-0.065, 1.785), (-0.110, 1.755), (-0.128, 1.715)]
    for x in (-0.004, 0.004):
        f.put('head', _facing(skin([[(x, y, z) for z, y in inner], [(x * 0.4, y, z) for z, y in outline]], None, False), (-x * 100, 1.8, 0)), crest, team)


def corinthian_helmet(f, color=kit.BRONZE, crest=kit.WHITE, team=NATION1):
    """Beaten from one sheet: almond eyes, nose guard, cheeks almost meeting"""
    shell = melt(0.03, ell((0, 1.682, -0.012), 0.096, 0.112, 0.116), chain([(0, 1.67, -0.004, 0.094, 0.108), (0, 1.590, 0.002, 0.092, 0.106), (0, 1.520, -0.002, 0.096, 0.112)]))
    volume = carve(0.006, cut(shell, low=lambda p: 1.522 + 0.45 * np.clip(p[:, 2] - 0.02, 0, 1) * 0.10), ell((0, 1.54, -0.01), 0.080, 0.150, 0.092),
                   *both(lambda s: ell((s * 0.034, 1.648, 0.105), 0.024, 0.0125, 0.050), lambda s: ell((s * 0.013, 1.560, 0.115), 0.0065, 0.078, 0.050)))
    f.sculpt(mesh(volume, (-0.13, 1.50, -0.15), (0.13, 1.81, 0.14), 1300, 0.0050, 'corinthian'), color, bones='head', material=3)
    armour._crest(f, crest, team, height=0.075, low=1.800)


def fibre_helmet(f, color=(0.80, 0.66, 0.36)):
    _bowl(f, color, _dome(1.676, 1.795), scale(color, 0.8))
    armour._crest(f, scale(kit.WHITE, 0.95), NATION2, height=0.05, low=1.79)


# --- Armour

def _scale_rows(f, low, high, color, count, out, across=30, bone='torso', shape=None):
    """Overlapping rows of scales, each a rounded tongue, every second row shifted"""
    h = (high - low) / count
    around = shape or _round_trunk
    steps = [2 * pi * i / 20 for i in range(21)]
    f.put(bone, smooth(_facing(skin([[around(min(low + (high - low) * k / 3, 1.44), out, a) for a in steps] for k in range(4)], None, False), (0, (low + high) / 2, 0))), scale(color, 0.85))
    f.fine = True
    for i in range(count):
        top = low + h * (i + 1) + h * 0.35
        solid = []
        for j in range(across):
            a, half = 2 * pi * (j + 0.5 * (i % 2)) / across, pi / across
            y0, y1, y2 = min(top, 1.44), top - h * 1.05, top - h * 1.45
            p = [around(y0, out, a - half), around(y0, out, a + half), around(y1, out + 0.005, a + half * 0.96), around(y2, out + 0.007, a), around(y1, out + 0.005, a - half * 0.96)]
            m = around(y1, out + 0.0095, a)
            solid += _facing([flat(p[0], p[1], m), flat(p[1], p[2], m), flat(p[2], p[3], m), flat(p[3], p[4], m), flat(p[4], p[0], m)], around((y0 + y2) / 2, -0.05, a))
        f.put(bone, solid, scale(color, (0.74, 1.10, 0.92)[i % 3]))
    f.fine = False


def _yoke(f, color, name, thick=0.024, low=1.375):
    """Covers the shoulders above rows of scales"""
    volume = cut(grow(melt(0.05, _TORSO, *both(lambda s: ell((s * 0.180, 1.405, 0), 0.050, 0.046, 0.058))), thick), low=low, high=lambda p: 1.478 - 0.055 * np.exp(-((p[:, 0] / 0.05) ** 2)) * (p[:, 2] > 0))
    f.sculpt(mesh(volume, (-0.28, low - 0.02, -0.18), (0.28, 1.50, 0.17), 420, 0.009, name), color, bones='torso', material=_material(color))


def scale_vest(f, color, trim, trim_team=PLAIN):
    f.armoured = True
    metal = color if isinstance(color, geometry.Paint) else (Metal(color) if color[0] > 0.6 else Leather(color))
    _yoke(f, metal, 'scale yoke')
    _scale_rows(f, 0.985, 1.385, metal, 9, 0.020)
    def skirt(y, out, a):
        r = 0.200 + 0.17 * max(0.0, 1.04 - y)
        return ((r + out) * sin(a), y, (r + out) * 0.82 * cos(a))
    _scale_rows(f, 0.880, 0.985, metal, 3, 0.006, 26, 'hips', skirt)
    f.put('torso', _front(0.036, 1.415, 1.02, 0.17), scale(trim, 0.92) if trim is kit.WHITE else trim, trim_team)


def _rings(around, low, high, rows, across, color, seed=0):
    """Mail as it looks from some steps away: small bright and dark spots, side by side"""
    c, points, colors, triangles = np.array(color), [], [], []
    for i in range(rows):
        y0, y1 = low + (high - low) * i / rows, low + (high - low) * (i + 1) / rows
        for j in range(across):
            a0, a1 = 2 * pi * j / across, 2 * pi * (j + 1) / across
            tone = (0.76, 1.10)[(j + i + seed) % 2] * (0.95 + 0.10 * ((i * 7 + j * 5) % 3) / 2)
            n = len(points)
            points += [around(y0, a0), around(y0, a1), around(y1, a1), around(y1, a0)]
            colors += [c * tone] * 4
            triangles += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
    return np.array(points, float), np.array(colors), np.array(triangles)


def mail_shirt(f, color=Metal((0.40, 0.41, 0.44))):
    """Knitted iron rings, hanging heavily from the shoulders, gathered by the belt, with a dagged hem and a leather edge"""
    from sculpt import Mesh
    f.armoured = True
    c = np.array(color)
    grain = lambda p, n: c * (0.86 + 0.26 * np.sign(np.sin(p[:, 1] * 148) * np.sin(np.arctan2(p[:, 0], p[:, 2]) * 22)) + 0.06 * waves(p))[:, None]
    def heavy(p): return 0.022 + 0.004 * waves(p * 0.8, 1.0) + 0.010 * np.exp(-((p[:, 1] - 1.09) / 0.035) ** 2)
    volume = cut(grow(melt(0.05, _TORSO, *both(lambda s: ell((s * 0.180, 1.405, 0), 0.050, 0.048, 0.060))), heavy), low=1.34, high=lambda p: 1.480 - 0.045 * np.exp(-((p[:, 0] / 0.05) ** 2)) * (p[:, 2] > 0))
    f.sculpt(mesh(volume, (-0.29, 1.32, -0.19), (0.29, 1.51, 0.18), 900, 0.009, 'mail yoke'), grain, bones=_trunk, material=3)
    def add_rings(around, low, high, rows, across, bones):
        points, colors, triangles = _rings(around, low, high, rows, across, color)
        centre = np.array((0.0, 0.0, 0.0))
        normals = points * (1, 0, 1.35) - centre
        normals /= np.maximum(np.linalg.norm(normals, axis=1), 1e-9)[:, None]
        f.sculpt(Mesh(points, normals, triangles), lambda p, n: colors, bones=bones, material=3)
    f.put('torso', _lathe([(1.03, 0.176, 0.126), (1.20, 0.172, 0.130), (1.36, 0.186, 0.140)], 18), scale(color, 0.8))
    f.fine = True
    add_rings(lambda y, a: _round_trunk(y, 0.027 + 0.006 * exp(-((y - 1.10) / 0.04) ** 2), a), 1.03, 1.37, 16, 44, _trunk)
    f.fine = False
    def skirt(y, a):
        t = (1.045 - y) / 0.245
        r = (0.200 + 0.048 * t) * (1 + 0.030 * t * cos(9 * a))
        return (r * sin(a), y, r * 0.82 * cos(a))
    f.put('hips', _lathe([(0.805, 0.243, 0.199), (0.92, 0.220, 0.180), (1.045, 0.196, 0.160)], 18), scale(color, 0.8))
    f.fine = True
    add_rings(skirt, 0.80, 1.045, 11, 46, _skirt)
    f.fine = False
    for i in range(17):
        a = 2 * pi * i / 17
        x, y, z = skirt(0.80, a)
        f.put('hips', moved(box((0, 0, 0), 0.060, 0.036, 0.012), multiply(translation((x * 1.01, 0.795, z * 1.01)), rotation(0, a * 180 / pi, 0))), kit.LEATHER)
    for side, s in (('R', -1), ('L', 1)):
        f.sculpt(mesh(_sleeve(s, 1.255, 0.074, s), (min(s * 0.12, s * 0.33), 1.23, -0.10), (max(s * 0.12, s * 0.33), 1.50, 0.10), 520, 0.007, 'mail sleeve' + side), grain, bones=_arm(side), material=3)


def _flaps(f, color, team, y, length, count, r=0.196, squash=0.82, edge=None):
    """Pteruges: a skirt of stiff straps"""
    for layer, k, shift in ((0, 0.985, 0.5), (1, 1.03, 0.0)):
        for i in range(count):
            a = 2 * pi * (i + shift) / count
            half = 0.88 * pi / count
            rows = []
            for t in (0, 0.5, 1):
                q = r * k + 0.045 * t
                rows.append([(q * sin(a + d), y - length * t * (1 - 0.06 * (1 - layer)), q * squash * cos(a + d)) for d in (-half, half)])
            bone = 'hips'
            f.put(bone, smooth(_facing(skin(rows, None, False), (0, y - length / 2, 0))), scale(color, 0.94 if layer else 0.80), team)
            if edge and layer: f.put(bone, _facing(skin([[(x * 1.01, yy, z * 1.01) for x, yy, z in rows[2]], [(x * 1.01, yy + 0.022, z * 1.01) for x, yy, z in rows[2]]], None, False), (0, y - length, 0)), edge)


def linen_corslet(f, color=(0.92, 0.89, 0.80), trim=kit.WHITE, team=NATION1):
    """Linothorax: a stiff tube of glued linen, shoulder yokes tied on the breast, straps below"""
    f.armoured = True
    rows = [(1.010, 0.022), (1.10, 0.020), (1.22, 0.020), (1.33, 0.018), (1.375, 0.014)]
    steps = [2 * pi * i / 28 for i in range(29)]
    f.put('torso', sheet([[_round_trunk(y, o, a) for a in steps] for y, o in rows], 0.008, (0, 1.2, 0)), color)
    for y0, y1 in ((1.012, 1.040), (1.150, 1.185)): f.put('torso', sheet([[_round_trunk(y, 0.027, a) for a in steps] for y in (y0, y1)], 0.005, (0, 1.2, 0)), scale(trim, 0.92), team)
    for s in (-1, 1):
        rows = []
        for i in range(9):
            b = -1.25 + 2.75 * i / 8  # from the breast over the shoulder to the back
            y, z = 1.352 + 0.132 * cos(b * 0.95), 0.020 - 0.128 * sin(b) - 0.010
            rows.append([(s * x, y - 0.10 * (x - 0.115) ** 2 * 10, z) for x in (0.075, 0.115, 0.158)])
        f.put('torso', sheet(rows, 0.008, (s * 0.115, 1.30, 0)), scale(color, 0.97))
        f.put('torso', ball((s * 0.112, 1.318, 0.148), 0.012, 0.012, 0.008, 8, 4), kit.BRONZE)
        f.put('torso', tube((s * 0.110, 1.312, 0.150), (s * 0.055, 1.255, 0.154), 0.004, 0.004, 4), kit.LEATHER)
    _flaps(f, color, PLAIN, 1.030, 0.170, 15, edge=None)


def quilted_armour(f, color=(0.94, 0.91, 0.82), trim=kit.WHITE, team=NATION1, cloth_team=PLAIN):
    """Ichcahuipilli: cotton quilted in lozenges, thick as a finger"""
    f.armoured = True
    quilt = lambda p: 0.0055 * np.minimum(np.abs(np.sin(np.arctan2(p[:, 0], p[:, 2]) * 8 + p[:, 1] * 34)), np.abs(np.sin(np.arctan2(p[:, 0], p[:, 2]) * 8 - p[:, 1] * 34)))
    volume = cut(grow(_TORSO, lambda p: 0.026 + quilt(p)), low=0.98, high=lambda p: 1.480 - 0.050 * np.exp(-((p[:, 0] / 0.05) ** 2)) * (p[:, 2] > 0))
    c = np.array(color)
    shade = lambda p, n: c * np.clip(0.74 + quilt(p) * 70, 0.6, 1.02)[:, None]
    f.sculpt(mesh(volume, (-0.30, 0.96, -0.20), (0.30, 1.51, 0.19), 1300, 0.0085, 'quilt'), shade, cloth_team, _trunk)
    f.put('hips', _lathe([(1.045, 0.194, 0.158), (0.93, 0.214, 0.180), (0.80, 0.238, 0.202)], 24), scale(color, 0.92), cloth_team)
    f.put('hips', _lathe([(0.835, 0.234, 0.198), (0.836, 0.239, 0.203), (0.792, 0.244, 0.208), (0.790, 0.234, 0.198)], 24), scale(trim, 0.92), team)


def bronze_cuirass(f, color=kit.BRONZE, flaps=kit.WHITE, team=NATION1):
    """Bell or muscle cuirass: breast and back plate hinged at the sides, over leather straps"""
    f.armoured = True
    model = melt(0.022, _TORSO, *both(lambda s: ell((s * 0.078, 1.338, 0.084), 0.080, 0.056, 0.050), lambda s: ell((s * 0.036, 1.205, 0.090), 0.034, 0.030, 0.028), lambda s: ell((s * 0.036, 1.138, 0.082), 0.034, 0.030, 0.028)))
    volume = cut(grow(model, lambda p: 0.013 + 0.022 * np.clip((1.055 - p[:, 1]) / 0.05, 0, 1) ** 2), low=1.010, high=lambda p: 1.452 - 0.060 * np.exp(-((p[:, 0] / 0.06) ** 2)) * (p[:, 2] > 0))
    f.sculpt(mesh(volume, (-0.28, 0.99, -0.19), (0.28, 1.47, 0.19), 1300, 0.0080, 'cuirass'), color, bones='torso', material=3)
    for s in (-1, 1):
        for y in (1.12, 1.24): f.put('torso', box((s * (0.163 if y < 1.2 else 0.176), y, 0.004), 0.012, 0.050, 0.030), scale(color, 0.8))
    _flaps(f, scale(flaps, 0.92), team, 1.030, 0.185, 13, edge=kit.LEATHER)
    for side, s in (('R', -1), ('L', 1)):
        for i in range(6):
            b = -1.2 + 2.4 * i / 5
            top = (s * 0.232, 1.418 - 0.055 * (1 - cos(b)), 0.066 * sin(b))
            low = (s * 0.272, 1.330 - 0.030 * (1 - cos(b)), 0.082 * sin(b))
            f.put('arm' + side, sheet([[add(top, (0, 0, -0.012)), add(top, (0, 0, 0.012))], [add(low, (0, 0, -0.014)), add(low, (0, 0, 0.014))]], 0.005, (0, 1.35, 0)), scale(flaps, 0.92), team)


def greaves(f, color=kit.BRONZE):
    """Sprung bronze, modelled on the shin and knee"""
    for side, s in (('R', -1), ('L', 1)):
        volume = grow(_leg_volume(s), 0.0085)
        def shell(p, volume=volume, s=s): return np.maximum(np.maximum(volume(p), np.maximum(0.115 - p[:, 1], p[:, 1] - 0.555 + 2.0 * (p[:, 0] - s * 0.11) ** 2 * 6)), -(p[:, 2] + 0.026))
        f.sculpt(mesh(shell, (min(s * 0.03, s * 0.19), 0.09, -0.06), (max(s * 0.03, s * 0.19), 0.58, 0.10), 340, 0.0080, 'greave' + side), color, bones='shin' + side, material=3)


def slat_armour(f, color=(0.70, 0.54, 0.34)):
    """Wooden rods laced side by side round the chest"""
    f.armoured = True
    count = 34
    for i in range(count):
        a = 2 * pi * (i + 0.5) / count
        path = [_round_trunk(y, 0.022, a) for y in (1.00, 1.13, 1.26, 1.37)]
        for p, q in zip(path, path[1:]): f.put('torso', tube(p, q, 0.0125, 0.0125, 5, caps=False), Leather(scale(color, (0.84, 1.0, 0.92)[i % 3])))
    steps = [2 * pi * i / 30 for i in range(31)]
    for y in (1.05, 1.18, 1.32): f.put('torso', sheet([[_round_trunk(y + d, 0.036, a) for a in steps] for d in (-0.008, 0.008)], 0.004, (0, y, 0)), kit.LEATHER)
    for s in (-1, 1): f.put('torso', _strap([_round_trunk(1.36, 0.036, s * 0.60), _round_trunk(1.43, 0.026, s * 0.72), (s * 0.110, 1.502, 0.0), (s * 0.110, 1.470, -0.075), _round_trunk(1.36, 0.036, pi - s * 0.60)], 0.030, (0, 1.36, 0)), kit.LEATHER)


def bronze_disc(f, color=kit.BRONZE):
    """Cardiophylax: a round breastplate on crossed straps"""
    at = multiply(translation((0, 1.300, 0.142)), rotation(-4, 0, 0))
    for r, z, c in ((0.088, 0.0, 1.0), (0.066, 0.006, 0.86), (0.046, 0.011, 1.0), (0.022, 0.018, 0.9)): f.put('torso', moved(plate(ring_points(r, r, 20), 0.008, 0.006), multiply(at, translation((0, 0, z)))), scale(color, c))
    for s in (-1, 1): f.put('torso', _strap([_round_trunk(1.33, 0.010, s * 0.42), _round_trunk(1.42, 0.010, s * 0.66), (s * 0.105, 1.492, 0.010), (s * 0.110, 1.470, -0.070), _round_trunk(1.38, 0.010, pi - s * 0.45), _round_trunk(1.25, 0.010, pi)], 0.026, (0, 1.35, 0)), kit.LEATHER)


# --- Shields: a domed board with a bound edge, a painted face and a wooden back

def _board(f, outline, at, rim, color=kit.WHITE, team=NATION1, bulge=0.03, edge=0.010, back=kit.WOOD, dense=True):
    outline = [tuple(p) for p in outline]
    if dense:
        smoothed = []
        for i in range(len(outline)):
            a, b, c, d = (np.array(outline[(i + k) % len(outline)]) for k in (-1, 0, 1, 2))
            smoothed += [tuple(b), tuple((9 * (b + c) - a - d) / 16)]
        outline = smoothed
    cx, cy = sum(p[0] for p in outline) / len(outline), sum(p[1] for p in outline) / len(outline)
    def ring(k, z): return [(cx + (x - cx) * k, cy + (y - cy) * k, z) for x, y in outline]
    def height(k): return 0.006 + bulge * (1 - k * k)
    face = [ring(k, height(k)) for k in (0.985, 0.80, 0.55, 0.30, 0.06)]
    f.hold('foreL', smooth(_facing(skin(face), (cx, cy, -3))), scale(color, 0.90) if color is kit.WHITE else color, team, at)
    f.back_of(lambda: f.hold('foreL', _facing(skin([ring(0.985, -0.008), ring(0.5, bulge * 0.6 - 0.006), ring(0.05, bulge * 0.8 - 0.006)]), (cx, cy, 3)), back, at=at))
    from real import _behind
    if back is kit.WOOD: f.back_of(lambda: _behind(f, multiply(at, translation((cx, cy, 0))), max(abs(x - cx) for x, _ in outline) * 0.90, max(abs(y - cy) for _, y in outline) * 0.90, -0.009))
    border = ring(1.0, 0.0)
    for a, b in zip(border, border[1:] + border[:1]): f.hold('foreL', tube(a, b, edge, edge, 5, caps=False), rim, at=at)
    big = max(max(abs(x - cx), 1e-6) for x, _ in outline), max(abs(y - cy) for _, y in outline)
    return lambda x, y: height(min(1.0, (((x - cx) / big[0]) ** 2 + ((y - cy) / big[1]) ** 2) ** 0.5))


def _boss(f, at, r, color, z):
    rows = [(r, 0.0), (r * 0.98, 0.006), (r * 0.70, 0.008), (r * 0.64, 0.030), (r * 0.42, 0.048), (r * 0.10, 0.056)]
    f.hold('foreL', smooth(_facing(skin([[(q * cos(2 * pi * i / 16), q * sin(2 * pi * i / 16), z + d) for i in range(16)] for q, d in rows]), (0, 0, z - 0.1))), color, at=at)


def boss(f, at, radius=0.075, color=kit.BRONZE, out=0.055): _boss(f, at, radius, color, max(0.0, out - 0.030))


def _shield(f, outline, color, team, rim, at, bulge=0.05, inner=0.88): _board(f, outline, at, rim, color, team, bulge * 0.8, 0.012, dense=len(outline) > 6)


def _emblem(f, at, bend, shape, team=NATION2, lift=0.008, color=None): _painted(f, 'foreL', at, bend, shape, color or scale(kit.WHITE, 0.92), PLAIN if color else team, lift)


def oval_shield(f, color=kit.WHITE, team=NATION1, rim=kit.LEATHER, spine=True):
    """Celtic or African oval: a wooden spine swelling over the grip, painted curls either side"""
    at = kit._on_left_arm(-0.05)
    bend = _board(f, ring_points(0.225, 0.43, 18), at, rim, color, team, 0.034, dense=False)
    for s in (-1, 1):
        for t in (-1, 1):
            curl = [(s * (0.050 + 0.095 * sin(b)), t * (0.075 + 0.19 * (1 - cos(b)) / 2 * 1.25)) for b in (pi * i / 7 for i in range(8))]
            for (x0, y0), (x1, y1), k in zip(curl, curl[1:], range(7)):
                w = 0.0135 * sin(pi * (k + 0.6) / 7.6) + 0.003
                _emblem(f, at, bend, [(x0 - w, y0), (x1 - w, y1), (x1 + w, y1), (x0 + w, y0)])
    if spine:
        volume = chain([(0, -0.40, 0.012, 0.007, 0.006), (0, -0.14, 0.042, 0.013, 0.012), (0, 0.0, 0.055, 0.040, 0.026), (0, 0.14, 0.042, 0.013, 0.012), (0, 0.40, 0.012, 0.007, 0.006)])
        m = mesh(volume, (-0.06, -0.43, -0.02), (0.06, 0.43, 0.10), 260, 0.008, 'shield spine')
        f.hold('foreL', [tuple((tuple(m.points[i]), tuple(m.normals[i])) for i in t) for t in m.triangles], kit.WOOD, at=at)
        f.hold('foreL', sheet([[(x, y, 0.062 + 0.018 * (1 - (x / 0.085) ** 2)) for x in (-0.085, -0.045, 0, 0.045, 0.085)] for y in (-0.034, 0.034)], 0.004, (0, 0, -1)), armour.DARK_STEEL, at=at)
    else: _boss(f, at, 0.060, armour.DARK_STEEL, 0.040)


def cowhide_shield(f):
    """Egyptian: cowhide with its hair on over a wooden frame, round-topped"""
    at = kit._on_left_arm(-0.05)
    outline = [(-0.215, -0.42), (0.0, -0.43), (0.215, -0.42), (0.230, -0.15), (0.235, 0.14)] + ring_points(0.232, 0.27, 7, 0.35, pi - 0.35, (0, 0.14)) + [(-0.235, 0.14), (-0.230, -0.15)]
    bend = _board(f, outline, at, kit.LEATHER, Fur((0.90, 0.85, 0.74)), PLAIN, 0.022)
    for x, y, rx, ry, seed in ((-0.105, 0.21, 0.085, 0.105, 1), (0.110, -0.21, 0.082, 0.120, 2), (-0.120, -0.26, 0.062, 0.080, 3), (0.130, 0.16, 0.045, 0.060, 4)):
        _emblem(f, at, bend, [(x + rx * cos(a) * (1 + 0.22 * sin(3 * a + seed)), y + ry * sin(a) * (1 + 0.18 * cos(2 * a + seed))) for a in (2 * pi * i / 16 for i in range(16))], color=Fur((0.36, 0.20, 0.12)))
    _emblem(f, at, bend, [(-0.222, -0.045), (0.222, -0.045), (0.224, 0.045), (-0.224, 0.045)], NATION1, 0.012)
    for y in (-0.052, 0.052): _emblem(f, at, bend, [(-0.222, y - 0.006), (0.222, y - 0.006), (0.222, y + 0.006), (-0.222, y + 0.006)], NATION2, 0.014)


def tall_shield(f):
    """Chinese lacquered shield: waisted, ridged down the middle, with painted scrolls"""
    at = kit._on_left_arm(-0.03)
    half = [(0.0, -0.40), (0.205, -0.40), (0.208, -0.22), (0.185, 0.0), (0.190, 0.22), (0.165, 0.33), (0.085, 0.355), (0.060, 0.41), (0.0, 0.42)]
    outline = half + [(-x, y) for x, y in half[-2:0:-1]]
    bend = _board(f, outline, at, Leather((0.16, 0.10, 0.08)), kit.WHITE, NATION1, 0.030, dense=False)
    for t in (-1, 1):
        for s in (-1, 1):
            spiral = [((0.024 + 0.0125 * b) * cos(b), (0.024 + 0.0125 * b) * sin(b)) for b in (0.7 * i for i in range(9))]
            for (x0, y0), (x1, y1) in zip(spiral, spiral[1:]):
                n = geometry.unit((y1 - y0, x0 - x1, 0))
                w = 0.006
                _emblem(f, at, bend, [(s * (0.095 + x), t * (0.185 + y)) for x, y in ((x0 - n[0] * w, y0 - n[1] * w), (x1 - n[0] * w, y1 - n[1] * w), (x1 + n[0] * w, y1 + n[1] * w), (x0 + n[0] * w, y0 + n[1] * w))])
    f.hold('foreL', tube((0, -0.39, 0.016), (0, 0.39, 0.016), 0.010, 0.010, 6), Leather((0.16, 0.10, 0.08)), at=multiply(at, translation((0, 0, 0.014))))


def square_shield(f):
    at = kit._on_left_arm(0.03)
    bend = _board(f, [(-0.20, -0.20), (0.20, -0.20), (0.20, 0.20), (-0.20, 0.20)], at, kit.WOOD, kit.WHITE, NATION1, 0.012, dense=False)
    for k in range(4):
        turn = pi / 2 * k
        for i in range(3):
            shape = [(0.105 + 0.022 * i, -0.012), (0.127 + 0.022 * i, -0.012), (0.127 + 0.022 * i, 0.040 - 0.022 * i), (0.105 + 0.022 * i, 0.040 - 0.022 * i)]
            _emblem(f, at, bend, [(x * cos(turn) - y * sin(turn), x * sin(turn) + y * cos(turn)) for x, y in shape])
    _boss(f, at, 0.062, kit.BRONZE, 0.012)
    for x in (-0.165, 0.165):
        for y in (-0.165, 0.165): f.hold('foreL', ball((x, y, 0.014), 0.013, 0.013, 0.008, 8, 4), kit.BRONZE, at=at)


def feather_shield(f, radius=0.27):
    """Chimalli: feather mosaic in rings, gold edge, a hanging fringe of long feathers"""
    at = kit._on_left_arm(0.03)
    for i in range(13):
        a = pi + 0.35 + (pi - 0.7) * i / 12
        x, y = cos(a) * radius * 0.93, sin(a) * radius * 0.93
        f.hold('foreL', _feather(multiply(translation((x, y, 0.0)), rotation(0, 0, 180 + (a * 180 / pi - 270) * 0.35)), 0.155 + 0.02 * (i % 2), 0.017, -0.02), scale(kit.WHITE, 0.92), NATION2 if i % 2 else NATION1, at=at)
    bend = _board(f, ring_points(radius, radius, 24), at, armour.GOLD, kit.WHITE, NATION1, 0.022, 0.009, dense=False)
    for r0, r1, team, count in ((0.60, 0.80, NATION2, 24), (0.0, 0.34, NATION2, 12)):
        for i in range(count):
            a0, a1 = 2 * pi * i / count, 2 * pi * (i + 1) / count
            _emblem(f, at, bend, [(radius * r * cos(a), radius * r * sin(a)) for r, a in ((r0, a0), (r1, a0), (r1 * 1.05, (a0 + a1) / 2), (r1, a1), (r0, a1))], team, color=None)
    for i in range(12):
        a = 2 * pi * i / 12
        f.hold('foreL', ball((radius * 0.47 * cos(a), radius * 0.47 * sin(a), bend(radius * 0.47, 0) + 0.006), 0.010, 0.010, 0.005, 7, 3), armour.GOLD, at=at)


def hoplon(f, radius=0.36):
    """Aspis: a deep bowl of wood faced with bronze, with a flat rim and a painted device"""
    at = kit._on_left_arm(0.0)
    r = radius * 0.98
    count = 34
    def rings(rows): return [[(r * k * cos(2 * pi * i / count), r * k * sin(2 * pi * i / count), z) for i in range(count)] for k, z in rows]
    f.hold('foreL', smooth(_facing(skin(rings([(0.985, -0.006), (1.0, 0.0), (0.985, 0.008), (0.885, 0.012)]), caps=False), (0, 0, -1))), kit.BRONZE, at=at)
    f.hold('foreL', smooth(_facing(skin(rings([(0.885, 0.010), (0.84, 0.036), (0.65, 0.066), (0.40, 0.082), (0.05, 0.088)])), (0, 0, -1))), scale(kit.WHITE, 0.90), NATION1, at)
    f.hold('foreL', _facing(skin(rings([(0.985, -0.008), (0.84, 0.020), (0.40, 0.066), (0.05, 0.072)])), (0, 0, 3)), kit.LEATHER, at=at)
    bend = lambda x, y: float(np.interp((x * x + y * y) ** 0.5 / r, (0.05, 0.40, 0.65, 0.84), (0.088, 0.082, 0.066, 0.036)))
    for s in (-1, 1):
        for i in range(5):
            y0, y1 = 0.205 - 0.086 * i, 0.205 - 0.086 * (i + 1)
            x0, x1 = 0.008 + 0.034 * i, 0.008 + 0.034 * (i + 1)
            _emblem(f, at, bend, [(s * (x0 - 0.024), y0), (s * (x1 - 0.024), y1), (s * (x1 + 0.024), y1), (s * (x0 + 0.024), y0)], lift=0.007)
    for i in range(20):
        a = 2 * pi * i / 20
        f.hold('foreL', ball((r * 0.935 * cos(a), r * 0.935 * sin(a), 0.012), 0.007, 0.007, 0.005, 6, 3), scale(kit.BRONZE, 1.15), at=at)


def tower_shield(f, color=kit.WHITE, team=NATION1, rim=kit.LEATHER):
    at = kit._on_left_arm(-0.10)
    _board(f, [(-0.23, -0.50), (0.23, -0.50), (0.23, 0.44), (-0.23, 0.44)], at, rim, color, team, 0.018, 0.013, dense=False)
    for y in (0.27, -0.03, -0.33): _boss(f, multiply(at, translation((0, y, 0))), 0.070, kit.BRONZE, 0.014)
    for y in (0.40, 0.12, -0.18, -0.46):
        for i in range(8): f.hold('foreL', ball((-0.19 + 0.38 * i / 7, y, 0.014), 0.008, 0.008, 0.005, 6, 3), kit.BRONZE, at=at)


# --- Loads, tools

def quiver(f, color=kit.LEATHER): f.later(3, lambda: _quiver(f, color, outside(f)))


def _quiver(f, color, out):
    """Stitched leather with a bound mouth, on a strap across the chest, full of fletched arrows"""
    at = multiply(translation((-0.065, 1.235, -0.158)), rotation(6, 0, 24))
    rows = [(-0.255, 0.030, 0.026), (-0.250, 0.040, 0.034), (-0.05, 0.047, 0.038), (0.20, 0.056, 0.044), (0.235, 0.058, 0.046)]
    f.put('torso', moved(_lathe(rows, 14), at), color)
    for y in (0.205, 0.0, -0.20): f.put('torso', moved(_lathe([(y, 0.0555 + 0.030 * (y - 0.2) * 1.1, 0.0445 + 0.028 * (y - 0.2)), (y + 0.018, 0.0600 + 0.030 * (y - 0.2) * 1.1, 0.0485 + 0.028 * (y - 0.2)), (y + 0.036, 0.0565 + 0.030 * (y - 0.2) * 1.1, 0.0450 + 0.028 * (y - 0.2))], 14), at), scale(color, 0.62))
    for i in range(7):
        a = 2 * pi * i / 7
        x, z = 0.032 * cos(a), 0.024 * sin(a)
        f.put('torso', moved(tube((x, 0.20, z), (x * 1.3, 0.335 + 0.012 * (i % 3), z * 1.3), 0.0045, 0.0045, 4), at), (0.80, 0.68, 0.46))
        for turn in (0, 90): f.put('torso', moved(moved(box((0, 0, 0), 0.034, 0.070, 0.003), rotation(0, turn + 30 * i, 0)), multiply(at, translation((x * 1.27, 0.300 + 0.012 * (i % 3), z * 1.27)))), scale(kit.WHITE, 0.94), NATION1)
    path = [_round_trunk(1.05 + 0.375 * t, out, 0.95 - 1.75 * t) for t in (0, 0.2, 0.4, 0.6, 0.8, 1.0)]
    f.put('torso', _strap(path, 0.026, (0, 1.24, 0)), color)


def waterskin(f): f.later(3, lambda: _waterskin(f, outside(f)))


def _waterskin(f, out):
    volume = melt(0.02, ell((0.222, 0.905, -0.015), 0.052, 0.092, 0.062, 10), chain([(0.212, 0.975, 0.005, 0.026), (0.206, 1.030, 0.020, 0.014), (0.204, 1.055, 0.026, 0.012)]))
    f.sculpt(mesh(grow(volume, lambda p: 0.003 * waves(p * 2, 1)), (0.14, 0.79, -0.10), (0.30, 1.08, 0.08), 260, 0.008, 'waterskin'), kit.HIDE, bones='hips', material=2)
    f.put('hips', tube((0.205, 1.040, 0.023), (0.204, 1.052, 0.025), 0.016, 0.016, 8), kit.DARK_WOOD)
    f.put('torso', _strap([_round_trunk(1.06, out, 1.25), _round_trunk(1.18, out, 0.75), _round_trunk(1.30, out, 0.15), _round_trunk(1.42, out, -0.55)], 0.018, (0, 1.24, 0)), kit.LEATHER)


def _lashings(f, bone, points):
    for a, b in zip(points, points[1:]): f.put(bone, tube(a, b, 0.0075, 0.0075, 5, caps=False), ROPE)


def back_basket(f, color=STRAW): f.later(3, lambda: _back_basket(f, color, outside(f)))


def _back_basket(f, color, out):
    """Plaited basket carried on straps, heaped with bundles"""
    for i in range(11):
        t, u = i / 11, (i + 1) / 11
        rows = []
        for k, out in ((t, 0.0), ((t + u) / 2, 0.006), (u, 0.0)):
            r = 0.100 + 0.062 * k
            rows.append((1.02 + 0.38 * k, r + out, r * 0.80 + out, 0.0))
        f.put('torso', _lathe(rows, 18, (0, -0.265)), Leather(scale(color, (0.88, 1.04)[i % 2])))
    f.put('torso', _lathe([(1.395, 0.158, 0.126), (1.408, 0.170, 0.137), (1.420, 0.158, 0.126)], 18, (0, -0.265)), Leather(scale(color, 0.75)))
    sacks = melt(0.012, ell((-0.055, 1.440, -0.260), 0.085, 0.070, 0.080), ell((0.065, 1.430, -0.290), 0.080, 0.062, 0.075), ell((0.050, 1.445, -0.215), 0.062, 0.052, 0.050))
    f.sculpt(mesh(grow(sacks, lambda p: 0.004 * waves(p * 2.2, 3)), (-0.17, 1.36, -0.39), (0.17, 1.53, -0.14), 460, 0.010, 'sacks'), _dyed((0.80, 0.70, 0.52)), bones='torso')
    for s in (-1, 1):
        f.put('torso', _strap([_round_trunk(1.12, out, s * 1.55), _round_trunk(1.22, out, s * 1.0), _round_trunk(1.33, out, s * 0.72), _round_trunk(1.42, out, s * 0.78), (s * 0.115, 1.500, 0.0), (s * 0.110, 1.460, -0.100), (s * 0.090, 1.36, -0.160)], 0.030, (0, 1.30, 0)), kit.LEATHER)


def bedroll(f, color, team=PLAIN, height=1.56):
    """Blanket rolled tight, tied with rope; the ends show its layers"""
    r = 0.072
    def roll(p):
        q = np.hypot(p[:, 1] - height, p[:, 2] + 0.245)
        return np.maximum(q - r - 0.004 * np.sin(np.arctan2(p[:, 1] - height, p[:, 2] + 0.245) * 5 + p[:, 0] * 9) + 0.010 * (np.exp(-((np.abs(p[:, 0]) - 0.14) / 0.018) ** 2)), np.abs(p[:, 0]) - 0.265)
    f.sculpt(mesh(roll, (-0.29, height - 0.10, -0.345), (0.29, height + 0.10, -0.145), 460, 0.0095, ('bedroll', height)), _dyed(scale(color, 0.90)), team, 'torso')
    for s in (-1, 1):
        for q in (0.056, 0.036, 0.016): f.put('torso', moved(tube((0, 0, 0), (0.0045, 0, 0), q, q, 12), translation((s * 0.266 - (0.0045 if s < 0 else 0), height, -0.245))), scale(color, 0.62 if q in (0.036,) else 0.82), team)
        _lashings(f, 'torso', [(s * 0.14, height + 0.067 * cos(a), -0.245 + 0.067 * sin(a)) for a in (2 * pi * i / 12 for i in range(13))])


def cooking_pot(f, color=(0.62, 0.34, 0.20)):
    """Round-bottomed clay pot with a rim and soot, on a cord"""
    c = (-0.245, -0.055)
    rows = [(0.845, 0.010, 0.010), (0.855, 0.045, 0.045), (0.890, 0.074, 0.074), (0.930, 0.080, 0.080), (0.970, 0.066, 0.066), (0.995, 0.044, 0.044), (1.010, 0.040, 0.040), (1.028, 0.054, 0.054), (1.030, 0.046, 0.046), (1.005, 0.034, 0.034)]
    f.put('hips', _lathe(rows[:3], 16, c), scale(color, 0.55))
    f.put('hips', _lathe(rows[2:], 16, c), color)
    _lashings(f, 'hips', [(c[0] + 0.042 * sin(a), 1.003, c[1] + 0.042 * cos(a)) for a in (2 * pi * i / 10 for i in range(11))])
    _lashings(f, 'hips', [(c[0] + 0.04, 1.003, c[1]), (-0.170, 1.045, -0.02)])


def staff(f, length=1.75, hook=False):
    """A peeled branch, a little crooked, with knots"""
    x, y, z = kit.HAND_R
    at = [(x - 0.012, 0.42, z + 0.060), (x + 0.004, 0.70, z + 0.040), (x - 0.004, 1.00, z + 0.018), (x, y, z), (x + 0.006, length, z - 0.030)]
    if hook: at += [(x + 0.006, length + 0.070, z - 0.010), (x + 0.006, length + 0.085, z + 0.045), (x + 0.006, length + 0.030, z + 0.070)]
    volume = grow(chain([(*p, 0.0165 - 0.002 * i / len(at)) for i, p in enumerate(at)]), lambda p: 0.0035 * np.exp(-(((p[:, 1] * 3.1) % 1 - 0.5) / 0.06) ** 2))
    m = mesh(volume, (x - 0.06, 0.38, z - 0.09), (x + 0.06, length + 0.13, z + 0.12), 420, 0.0085, ('staff', length, hook))
    f.hold('foreR', [tuple((tuple(m.points[i]), tuple(m.normals[i])) for i in t) for t in m.triangles], kit.WOOD)


def spear(f, point_color=kit.STONE, length=0.92):
    """Light spear, its head bound into a split shaft with sinew"""
    at = kit._in_right_hand((5, 0, 4))
    f.hold('foreR', tube((0, -0.62, 0), (0, length, 0), 0.0130, 0.0115, 8), kit.WOOD, at=at)
    rows = [(-0.03, 0.010, 0.005), (0.03, 0.024, 0.0085), (0.075, 0.029, 0.0090), (0.14, 0.020, 0.0070), (0.205, 0.001, 0.0006)]
    solid = []
    for (y0, w0, t0), (y1, w1, t1) in zip(rows, rows[1:]):
        for s in (-1, 1):
            for z in (-1, 1): solid += _facing([flat((0, y0, z * t0), (s * w0, y0, 0), (s * w1, y1, 0)), flat((0, y0, z * t0), (s * w1, y1, 0), (0, y1, z * t1))], (0, (y0 + y1) / 2, 0))
    f.hold('foreR', solid, point_color, at=multiply(at, translation((0, length, 0))))
    for i in range(5): f.hold('foreR', tube((0, length - 0.060 + 0.014 * i, 0), (0, length - 0.049 + 0.014 * i, 0), 0.0155, 0.0155, 8, caps=False), (0.84, 0.76, 0.58), at=at)


def _lump(f, volume, low, high, triangles, name, color, at, step=0.008):
    m = mesh(volume, low, high, triangles, step, name)
    f.hold('foreR', [tuple((tuple(m.points[i]), tuple(m.normals[i])) for i in t) for t in m.triangles], color, at=at)


def club(f):
    """A cobble lashed into a cleft stick"""
    at = _haft(f, -0.14, 0.44, (12, 0, 10))
    _lump(f, grow(ell((0, 0.450, 0), 0.070, 0.055, 0.052), lambda p: 0.004 * waves(p * 2.5, 1)), (-0.10, 0.37, -0.08), (0.10, 0.53, 0.08), 220, 'cobble', kit.STONE, at)
    for t in (-1, 1): _lashings_held(f, [(0.044 * sin(a) * t, 0.450 + 0.058 * cos(a), 0.044 * sin(a)) for a in (2 * pi * i / 12 for i in range(13))], at)
    _lashings_held(f, [(0.022 * cos(a), 0.36 + 0.004 * a, 0.024 * sin(a)) for a in (0.7 * i for i in range(20))], at)


def _lashings_held(f, points, at):
    for a, b in zip(points, points[1:]): f.hold('foreR', tube(a, b, 0.0055, 0.0055, 4, caps=False), (0.80, 0.70, 0.52), at=at)


def ball_club(f, head=None):
    """Mace or ball-headed club"""
    metal = head is not None and _material(head) == 3
    at = _haft(f, -0.16, 0.44, (10, -90, 8), kit.DARK_WOOD if head is None else kit.WOOD)
    if head is None:
        _lump(f, melt(0.03, ell((0.012, 0.480, 0), 0.056, 0.056, 0.056), chain([(0, 0.38, 0, 0.018), (0.004, 0.44, 0, 0.026)])), (-0.08, 0.36, -0.08), (0.10, 0.56, 0.08), 260, 'ball club', kit.DARK_WOOD, at)
        f.hold('foreR', tube((0.062, 0.480, 0), (0.108, 0.472, 0), 0.010, 0.001, 6), armour.STEEL, at=at)
        return
    ribs = lambda p: 0.0055 * np.cos(np.arctan2(p[:, 0], p[:, 2]) * 8) * np.clip(1 - np.abs(p[:, 1] - 0.455) / 0.05, 0, 1) if metal else 0.0025 * waves(p * 2.5, 2)
    _lump(f, grow(ell((0, 0.455, 0), 0.044, 0.050, 0.044), ribs), (-0.07, 0.39, -0.07), (0.07, 0.52, 0.07), 320, ('mace', metal), head, at, 0.0065)
    f.hold('foreR', tube((0, 0.395, 0), (0, 0.412, 0), 0.022, 0.022, 9), scale(head, 0.8), at=at)
    f.hold('foreR', tube((0, 0.498, 0), (0, 0.520, 0), 0.018, 0.010, 9), kit.WOOD, at=at)


def crescent_axe(f):
    at = _haft(f, -0.20, 0.48, (8, -90, 8))
    outline = [(0.0, -0.085), (0.045, -0.115), (0.105, -0.080), (0.130, 0.0), (0.105, 0.080), (0.045, 0.115), (0.0, 0.085), (0.030, 0.045), (0.022, 0.0), (0.030, -0.045)]
    solid = []
    middle = [(0.062, -0.075), (0.082, 0.0), (0.062, 0.075)]
    for z in (-1, 1):
        for i, (p, q) in enumerate(zip(outline, outline[1:] + outline[:1])):
            c = min(middle, key=lambda m: abs(m[1] - (p[1] + q[1]) / 2))
            solid += _facing([flat((*p, 0), (*q, 0), (*c, z * 0.007))], (0.07, 0, -z))
        solid += _facing([flat((*middle[0], z * 0.007), (*middle[1], z * 0.007), (*outline[8], 0)), flat((*middle[1], z * 0.007), (*middle[2], z * 0.007), (*outline[8], 0))], (0.07, 0, -z))
    f.hold('foreR', solid, kit.COPPER, at=multiply(at, translation((0.008, 0.37, 0))))
    for y in (0.29, 0.37, 0.45): f.hold('foreR', tube((0, y - 0.014, 0), (0, y + 0.014, 0), 0.0205, 0.0205, 8, 1.2, caps=False), kit.LEATHER, at=at)


def hoe(f, blade=kit.STONE, length=0.52):
    at = _haft(f, -0.36, length + 0.02, (16, -90, 10))
    shape = [(-0.055, -0.235), (0.055, -0.235), (0.066, -0.160), (0.045, -0.030), (0.022, 0.030), (-0.022, 0.030), (-0.045, -0.030), (-0.066, -0.160)]
    place = multiply(translation((0.045, length, 0)), rotation(0, 90, 24))
    f.hold('foreR', moved(plate(shape, 0.014, 0.008), place), blade, at=at)
    _lashings_held(f, [(0.026 * cos(a) + 0.012, length - 0.02 + 0.0045 * a, 0.024 * sin(a)) for a in (0.7 * i for i in range(16))], at)


# --- On the skin

def _body_meshes():
    """(mesh, bones, side) of the bare body, as in real.body"""
    from real import _arm_volume
    from sculpt import done
    yield done('torso'), _trunk, 0
    for side, s in (('R', -1), ('L', 1)):
        if done(('arm', side, True)): yield done(('arm', side, True)), _arm(side), s
        if done(('leg', side, True)): yield done(('leg', side, True)), _leg(side), s


def warpaint(f, color=(0.13, 0.30, 0.55)):
    """Woad: bands round the limbs, spirals on the breast, a stripe across the eyes"""
    def spiral(p):
        x, y = np.abs(p[:, 0]) - 0.080, p[:, 1] - 1.335
        r, a = np.hypot(x, y), np.arctan2(y, x)
        breast = np.where((r < 0.056) & (p[:, 2] > 0.03), np.sin(r * 230 - a) - 0.25, -1.0)
        belly = np.where((p[:, 1] < 1.24) & (p[:, 1] > 1.06), np.sin(p[:, 1] * 105 + 7 * np.abs(p[:, 0])) - 0.45, -1.0)
        return np.maximum(breast, belly)
    def bands(p): return np.where(((p[:, 1] > 1.18) & (p[:, 1] < 1.34)) | ((p[:, 1] > 0.98) & (p[:, 1] < 1.09)) | ((p[:, 1] > 0.26) & (p[:, 1] < 0.45)), np.sin(p[:, 1] * 118 + 2.0 * np.sin(np.arctan2(p[:, 2], p[:, 0]) * 2)) - 0.35, -1.0)
    f.fine = True  # cut so finely that from afar it would take the triangles of everything else
    for m, bones, side in _body_meshes(): _painted_on(f, m, bands if side else spiral, color, bones)
    f.fine = False
    for side, s in (('R', -1), ('L', 1)): f.put('arm' + side, tube((s * 0.226, 1.30, 0), (s * 0.229, 1.25, 0), 0.056, 0.055, 7, caps=False), Skin(color))
    from sculpt import done
    _painted_on(f, done(('head', 0)), lambda p: np.where(p[:, 2] > -0.01, 0.011 - np.abs(p[:, 1] - 1.652 + 0.05 * np.abs(p[:, 0])), -1.0), color, 'head', 0.0016)


def moko(f, color=(0.10, 0.14, 0.13)):
    """Facial tattoo: spirals on the cheeks, rays over the brow, lines round mouth and chin"""
    from sculpt import done
    def lines(p):
        x, y = np.abs(p[:, 0]), p[:, 1]
        r, a = np.hypot(x - 0.050, y - 1.606), np.arctan2(y - 1.606, x - 0.050)
        cheek = np.where(r < 0.028, np.sin(r * 420 - a) - 0.2, -1.0)
        brow = np.where((y > 1.676) & (y < 1.725), np.sin(np.hypot(x, y - 1.62) * 330) - 0.35, -1.0)
        chin = np.where((y < 1.566) & (y > 1.532), np.sin(x * 420) - 0.2, -1.0)
        return np.where(p[:, 2] > 0.02, np.maximum(cheek, np.maximum(brow, chin)), -1.0)
    _painted_on(f, done(('head', 0)), lines, color, 'head', 0.0014)


def jaguar_suit(f, fur=(0.90, 0.64, 0.24), spot=(0.17, 0.10, 0.06)):
    """Ocelotl: a padded suit of jaguar skin; the warrior looks out through the open jaws"""
    f.dressed = True
    def rosettes(p):
        a, b = np.sin(p[:, 0] * 118 + 2 * np.sin(p[:, 1] * 31)), np.sin(p[:, 1] * 104 + 2 * np.sin(p[:, 0] * 37 + p[:, 2] * 25))
        return a * b + 0.5 * np.sin(p[:, 2] * 110 + p[:, 1] * 47) - 0.30
    parts = [(mesh(grow(_TORSO, lambda p: 0.032 + 0.004 * waves(p, 1)), (-0.29, 0.80, -0.20), (0.29, 1.60, 0.18), 240, 0.010, 'jaguar trunk'), _trunk)]
    for side, s in (('R', -1), ('L', 1)):
        parts.append((mesh(_sleeve(s, 0.945, 0.060, s), (min(s * 0.12, s * 0.36), 0.91, -0.12), (max(s * 0.12, s * 0.36), 1.50, 0.12), 110, 0.0080, ('jaguar sleeve', side)), _arm(side)))
        parts.append((mesh(cut(grow(_leg_volume(s), lambda p: 0.015 + 0.004 * waves(p, 2)), low=0.115), (min(-s * 0.02, s * 0.23), 0.09, -0.16), (max(-s * 0.02, s * 0.23), 1.05, 0.16), 140, 0.010, ('jaguar leg', side)), _leg(side)))
    skull = melt(0.02, carve(0.012, ell((0, 1.700, -0.020), 0.108, 0.108, 0.122), ell((0, 1.610, 0.115), 0.062, 0.075, 0.090), ell((0, 1.625, 0.01), 0.078, 0.095, 0.086)), ell((0, 1.735, 0.115), 0.060, 0.034, 0.066), ell((0, 1.722, 0.170), 0.036, 0.024, 0.022),
                 *both(lambda s: ell((s * 0.034, 1.722, 0.160), 0.026, 0.022, 0.026), lambda s: ell((s * 0.078, 1.800, -0.020), 0.030, 0.036, 0.014)), chain([(-0.066, 1.560, 0.060, 0.016), (0, 1.522, 0.128, 0.020), (0.066, 1.560, 0.060, 0.016)]))
    parts.append((mesh(skull, (-0.14, 1.49, -0.16), (0.14, 1.86, 0.21), 330, 0.0065, 'jaguar head'), 'head'))
    for m, bones in parts:
        plain, marked = split(_halved(m), rosettes)
        # Pale on the belly and the inside of the limbs
        pale = np.array((0.94, 0.86, 0.68))
        f.sculpt(plain, lambda p, n: np.array(fur) + (pale - np.array(fur)) * (np.exp(-(p[:, 0] / 0.050) ** 2) * (n[:, 2] > 0.3) * (p[:, 1] < 1.45) * (p[:, 1] > 0.8))[:, None], bones=bones, material=4)
        f.sculpt(marked, Fur(spot), bones=bones, material=4)
    tail = mesh(chain([(0, 0.93, -0.120, 0.026), (0, 0.74, -0.210, 0.022), (0, 0.52, -0.230, 0.018), (0.01, 0.34, -0.270, 0.014), (0.02, 0.26, -0.330, 0.007)]), (-0.05, 0.22, -0.38), (0.06, 0.98, -0.08), 160, 0.009, 'jaguar tail')
    f.sculpt(tail, lambda p, n: np.where((np.sin(p[:, 1] * 95) > 0.35)[:, None], np.array(spot), np.array(fur)), bones='hips', material=4)
    for i in range(5):
        lean = (i - 2) * 17
        f.put('head', _feather(multiply(translation((-lean * 0.0006, 1.800, -0.050)), rotation(-34, 0, -lean)), 0.235, 0.017, 0.05), scale(kit.WHITE, 0.92), NATION2 if i % 2 else NATION1)
    f.put('head', ball((0, 1.736, 0.190), 0.015, 0.010, 0.008, 8, 4), Fur((0.24, 0.13, 0.12)))
    for s in (-1, 1):
        f.put('head', ball((s * 0.040, 1.762, 0.118), 0.012, 0.010, 0.012, 8, 5), Skin((0.80, 0.62, 0.16)))
        f.put('head', ball((s * 0.041, 1.763, 0.128), 0.005, 0.007, 0.004, 6, 3), Skin((0.05, 0.04, 0.03)))
        for x, z, long in ((0.030, 0.172, 0.040), (0.014, 0.182, 0.018), (0.046, 0.150, 0.018)): f.put('head', tube((s * x, 1.704, z), (s * x, 1.704 - long, z - 0.004), 0.0065, 0.001, 6), (0.94, 0.90, 0.80))
        f.put('head', tube((s * 0.026, 1.536, 0.128), (s * 0.026, 1.566, 0.132), 0.0055, 0.001, 6), (0.94, 0.90, 0.80))


KIT = ('blue_crown', 'shoulder_wrap', 'fringe', 'sash_panel', 'necklace', 'hem_squares', 'hem_band', 'legging_fringe', 'headband', 'bobbed_hair', 'topknot', 'head_wrap', 'feather_band', 'fur_hood', 'shoulder_fur', 'straw_hat', 'sun_hat', 'crested_helmet', 'scale_vest',
       'cowhide_shield', 'tall_shield', 'quiver', 'waterskin', 'back_basket', 'bedroll', 'cooking_pot', 'staff', 'spear', 'club', 'crescent_axe', 'hoe')
def barding(f, color=armour.STEEL, trim=kit.WHITE, team=NATION1):
    """Cataphract's horse: a coat of scales over body and neck, a plate on the brow"""
    from real import _BARREL, _HORSE_FRONT, _over
    def around(y0, y1, z0, z1, rows, columns, volume, bone, middle):
        """Rows of scales from the spine down either flank"""
        for s in (-1, 1):
            grid = []
            for k in range(rows + 1):
                line = []
                for i in range(columns + 1):
                    z = z0 + (z1 - z0) * i / columns
                    b = 0.05 + 2.05 * k / rows
                    m = middle(z)
                    if b < 1.6: p = _over(volume, [((s * 0.6 * sin(b), m + 0.6 * cos(b), z), (0, m))], 0.022)[0]
                    else:
                        q = _over(volume, [((s * 0.6 * sin(1.6), m + 0.6 * cos(1.6), z), (0, m))], 0.022)[0]
                        p = (q[0] * 1.02, m - (b - 1.6) / 0.5 * (m - y0), z)
                    line.append(p)
                grid.append(line)
            f.put(bone, _facing(skin(grid, None, False), (0, middle((z0 + z1) / 2), (z0 + z1) / 2)), scale(color, 0.86))
            f.fine = True
            for k in range(rows):
                solid = []
                for i in range(columns):
                    a, b, c, d = grid[k][i], grid[k][i + 1], grid[k + 1][i + 1], grid[k + 1][i]
                    low = geometry.lerp(c, d, 0.5)
                    out = (s * 0.010, -0.018, 0)
                    solid += _facing([flat(a, b, add(low, out)), flat(a, add(low, out), add(d, (s * 0.006, 0, 0))), flat(b, add(c, (s * 0.006, 0, 0)), add(low, out))], (0, middle((z0 + z1) / 2), (a[2] + b[2]) / 2))
                f.put(bone, solid, scale(color, 0.86 + 0.12 * (k % 2)))
            f.fine = False
            edge = grid[-1]
            f.put(bone, sheet([edge, [add(p, (0, -0.045, 0)) for p in edge]], 0.005, (0, 0.8, 0)), scale(trim, 0.92), team)
    around(0.60, 0, -0.58, 0.44, 9, 20, _BARREL, 'body', lambda z: 0.95)
    around(0.98, 0, 0.42, 0.70, 7, 7, _HORSE_FRONT, 'neck', lambda z: 1.02 + (z - 0.40) * 1.25)
    f.put('neck', sheet([[(x * k, y + 0.012 * (1 - abs(x) / 0.05), z - 0.35 * abs(x)) for x in (-0.055, -0.028, 0, 0.028, 0.055)] for y, z, k in ((1.560, 0.850, 1.0), (1.480, 0.940, 1.05), (1.390, 1.020, 0.85), (1.300, 1.090, 0.70))], 0.005, (0, 1.35, 0.85)), color)


ARMOUR = ('warpaint', 'moko', 'jaguar_suit', 'caftan', 'long_robe', 'fringed_wrap', 'square_beard', 'roach', 'standing_feathers', 'hair_with_feathers', 'leaf_wreath', 'pointed_fur_hat', 'fur_cap', 'wool_cap', 'felt_hat', 'raccoon_cap', 'nemes', 'soft_tiara',
          'cap_helmet', 'conical_helmet', 'spangen_helmet', 'comb_helmet', 'corinthian_helmet', 'fibre_helmet', 'mail_shirt', 'linen_corslet', 'quilted_armour', 'bronze_cuirass', 'greaves', 'slat_armour', 'bronze_disc',
          'boss', '_shield', 'oval_shield', 'square_shield', 'feather_shield', 'hoplon', 'tower_shield', 'ball_club')
PROPS = ('leather_apron', 'white_beard', 'long_hood', 'beret')
MOUNTS = ('barding',)
