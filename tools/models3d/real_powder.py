"""The realistic style, continued: coats, hats, boots, plate harness and firearms of the gunpowder ages. See real.py."""
from math import cos, pi, sin
import numpy as np
import armour
import geometry
import guns
import kit
from figure import NATION1, NATION2, PLAIN
from geometry import Leather, Metal, add, ball, box, flat, lerp, moved, multiply, plate, ring_points, rotation, scale, skin, smooth, translation, tube
from real import BRASS, trousers, _TORSO, _arm, _dyed, _ease, _facing, _leg, _leg_volume, _round_trunk, _sleeve, _strap, _trunk, sheet, upper
from real_dress import _feather, _lathe, _material
from real_medieval import _onto_front, _long_sleeves_one
from sculpt import both, carve, chain, cut, ell, grow, melt, mesh, waves

CLOTH = scale(kit.WHITE, 0.92)


def boots(f, color, high=0.52, cuff=None, loose=0.012):
    """Gaiters or boots up to below, or over, the knee. [cuff]: colour of a turned-down top"""
    made = _material(color) or (2 if max(color) < 0.7 else 0)
    for side, s in (('R', -1), ('L', 1)):
        by = lambda p, s=s: loose + 0.004 * np.exp(-((p[:, 1] - 0.13) / 0.05) ** 2) * np.sin(p[:, 1] * 160 + 3 * np.sin(p[:, 0] * 60)) + 0.012 * np.clip((p[:, 1] - high + 0.10) / 0.10, 0, 1) ** 2
        f.sculpt(mesh(cut(grow(_leg_volume(s), by), low=0.070, high=high), (min(s * 0.01, s * 0.22), 0.05, -0.12), (max(s * 0.01, s * 0.22), high + 0.03, 0.12), 300, 0.0085, ('boot', side, high, loose)), _dyed(color, hem=0.07), bones=_leg(side), material=made)
        if cuff: f.put('shin' + side if high < 0.5 else 'leg' + side, _lathe([(high - 0.075, 0.078, 0.082, 0.004), (high - 0.070, 0.086, 0.090, 0.004), (high + 0.012, 0.098, 0.102, 0.006), (high + 0.016, 0.088, 0.092, 0.006)], 16, (s * 0.110, 0)), cuff)
        elif made == 0:
            for i in range(7): f.put('shin' + side, ball((s * (0.110 + 0.052 + 0.012 * sin(pi * i / 6)), 0.14 + (high - 0.20) * i / 6, -0.004), 0.005, 0.006, 0.006, 5, 3), BRASS)


def long_coat(f, color=kit.WHITE, team=NATION1, facing=kit.WHITE, facing_team=NATION2, length=0.44, crossbelts=(0.94, 0.92, 0.86), breeches=(0.90, 0.87, 0.78), gaiters=(0.16, 0.14, 0.15)):
    """Woollen coat: turned-back lapels with buttons, standing collar, deep cuffs, skirts open in front and hooked back"""
    cloth, trim = scale(color, 0.92), scale(facing, 0.92)
    trousers(f, breeches, 0.42)
    boots(f, gaiters, loose=0.016)
    f.dressed = f.armoured = True
    volume = melt(0.05, _TORSO, *both(lambda s: ell((s * 0.180, 1.405, 0), 0.052, 0.050, 0.062)))
    fold = lambda p: 0.024 + 0.0035 * np.sin(p[:, 1] * 34 + 4 * np.sin(p[:, 0] * 16)) + 0.003 * waves(p, 1.0)
    shell = cut(grow(volume, fold), low=0.99, high=lambda p: 1.500 - 0.030 * np.exp(-((p[:, 0] / 0.05) ** 2)) * (p[:, 2] > 0))
    f.sculpt(mesh(shell, (-0.30, 0.97, -0.20), (0.30, 1.53, 0.19), 760, 0.009, 'coat'), _dyed(cloth, relief=lambda p: fold(p) - 0.024), team, _trunk, _material(color))
    if not getattr(f, 'has_sleeves', False):
        for side, s in (('R', -1), ('L', 1)):
            _long_sleeves_one(f, cloth, team, side, s, 0.068)
            f.sculpt(mesh(_cuff(s), (min(s * 0.17, s * 0.33), 0.92, -0.09), (max(s * 0.17, s * 0.33), 1.06, 0.10), 150, 0.0075, ('coat cuff', side)), _dyed(trim), facing_team, 'fore' + side)
            for i in range(3): f.put('fore' + side, ball((s * 0.312, 0.965 + 0.022 * i, 0.006), 0.005, 0.006, 0.006, 5, 3), BRASS)
    f.put('torso', _lathe([(1.478, 0.082, 0.080, -0.012), (1.480, 0.088, 0.086, -0.012), (1.520, 0.079, 0.077, -0.006), (1.522, 0.072, 0.070, -0.006)], 20), trim, facing_team)
    # Lapels, waistcoat and buttons
    for s in (-1, 1):
        rows = [[_onto_front(shell, s * x, y, 0.006) for x in (0.012, 0.012 + wide * 0.5, 0.012 + wide)] for y, wide in ((1.445, 0.050), (1.41, 0.080), (1.35, 0.078), (1.27, 0.066), (1.18, 0.054), (1.09, 0.042), (1.035, 0.036))]
        f.put('torso', sheet(rows, 0.006, (0, 1.25, 0)), trim, facing_team)
        for y, x in ((1.405, 0.078), (1.345, 0.076), (1.28, 0.066), (1.21, 0.056), (1.14, 0.047), (1.075, 0.040)): f.put('torso', ball(_onto_front(shell, s * x, y, 0.009), 0.0065, 0.0065, 0.005, 6, 3), BRASS)
    f.put('torso', sheet([[_onto_front(shell, x, y, 0.004) for x in (-0.016, 0.016)] for y in (1.44, 1.30, 1.16, 1.03)], 0.005, (0, 1.25, 0)), scale(breeches, 0.95))
    # Skirts, with the corners turned back to show the lining
    low, count = 1.045 - length, 21
    def hanging(t, out=0.0):
        row = []
        for i in range(count):
            a = 0.50 + (2 * pi - 1.0) * i / (count - 1)
            r = (0.192 + 0.088 * t) * (1 + 0.055 * t * cos(a * 9)) + out
            row.append((r * sin(a), 1.045 - length * t - 0.03 * t * abs(cos(a / 2)), r * 0.84 * cos(a)))
        return row
    grid = [hanging(t) for t in (0, 0.25, 0.5, 0.75, 1.0)]
    f.put('hips', smooth(sheet(grid, 0.009, (0, 0.9, 0), back=False)), cloth, team)
    f.put('hips', smooth(_facing(skin([hanging(t, -0.010) for t in (0, 0.5, 1.0)], None, False), (0, 0.9, 0)))[:0] + [tuple((p, tuple(-k for k in n)) for p, n in reversed(t)) for t in _facing(skin([hanging(t, -0.010) for t in (0, 0.5, 1.0)], None, False), (0, 0.9, 0))], trim, facing_team)
    for e in (0, -1):
        rows = [[lerp(row[e], row[1 if e == 0 else -2], k * w) for k in (0, 0.5, 1.0)] for row, w in zip(grid, (0.05, 0.4, 0.9, 1.5, 2.1))]
        f.put('hips', sheet([[add(p, (p[0] * 0.05, 0, p[2] * 0.07)) for p in row] for row in rows], 0.005, (0, 0.8, 0), back=True), trim, facing_team)
    if crossbelts:
        for s in (-1, 1): f.put('torso', _strap([_onto_front(shell, s * (-0.115 + 0.235 * k / 9), 1.462 - 0.432 * k / 9, 0.017 + 0.003 * s) for k in range(10)], 0.036, (0, 1.25, 0)), crossbelts)
        f.put('torso', moved(plate([(-0.018, -0.024), (0.018, -0.024), (0.018, 0.024), (-0.018, 0.024)], 0.006), translation(_onto_front(shell, 0, 1.25, 0.026))), BRASS)
        f.put('hips', moved(box((0, 0, 0), 0.15, 0.115, 0.060), multiply(translation((-0.155, 0.90, -0.165)), rotation(0, 40, 0))), Leather((0.13, 0.11, 0.10)))
        f.put('hips', moved(box((0, 0.030, 0.006), 0.155, 0.060, 0.062), multiply(translation((-0.155, 0.90, -0.165)), rotation(0, 40, 0))), Leather((0.17, 0.14, 0.13)))


def waistcoat(f, team=NATION1, length=0.20):
    """Sleeveless, buttoned down the front, with pocket flaps"""
    f.dressed = f.armoured = True
    volume = cut(grow(_TORSO, lambda p: 0.030 + 0.003 * waves(p, 1.0)), low=0.99, high=lambda p: 1.470 - 0.075 * np.exp(-((p[:, 0] / 0.045) ** 2)) * (p[:, 2] > 0) - 0.5 * np.maximum(np.abs(p[:, 0]) - 0.145, 0))
    f.sculpt(mesh(volume, (-0.29, 0.97, -0.20), (0.29, 1.49, 0.19), 640, 0.009, 'waistcoat'), _dyed(CLOTH), team, _trunk)
    from real import _skirt_mesh
    _skirt_mesh(f, CLOTH, team, 1.045, length, 0.182, 0.212, 5, 0.030, 320, 0.80)
    for i in range(8): f.put('torso', ball(_onto_front(volume, 0.004, 1.37 - 0.045 * i, 0.004), 0.0070, 0.0070, 0.005, 6, 3), BRASS)
    for s in (-1, 1): f.put('hips', moved(box((0, 0, 0), 0.085, 0.030, 0.008), multiply(translation((s * 0.115, 0.945, 0.142)), rotation(0, s * 36, 0))), CLOTH, team)


def _cuff(s): return cut(grow(chain([(s * 0.247, 1.045, 0.002, 0.054), (s * 0.250, 0.945, 0.007, 0.058)]), 0.0), low=0.945, high=1.035)


def tricorn(f, color=(0.15, 0.13, 0.13), trim=kit.WHITE, team=NATION2):
    """Felt with its brim cocked up on three sides, laced along the edge, a cockade on the left"""
    crown = melt(0.02, ell((0, 1.705, -0.008), 0.098, 0.078, 0.112), ell((0, 1.735, -0.008), 0.080, 0.050, 0.092))
    f.sculpt(mesh(cut(crown, low=1.690), (-0.12, 1.67, -0.14), (0.12, 1.80, 0.12), 200, 0.008, 'hat crown'), _dyed(color), bones='head')
    count = 36
    def ring(t):
        row = []
        for i in range(count + 1):
            a = 2 * pi * i / count
            corner = (0.5 + 0.5 * cos(3 * a)) ** 1.6  # 1 at the points: front and both sides behind
            r = 0.100 + (0.045 + 0.082 * corner) * t
            row.append((r * sin(a), 1.690 + (0.115 * (1 - corner) + 0.022 * corner) * t ** 1.4, -0.008 + r * 1.08 * cos(a)))
        return row
    rows = [ring(t) for t in (0, 0.35, 0.7, 1.0)]
    f.put('head', smooth(sheet(rows, 0.006, (0, 1.3, 0), back=True)), color)
    edge = rows[-1]
    for a, b in zip(edge, edge[1:]): f.put('head', tube(a, b, 0.0065, 0.0065, 5, caps=False), scale(trim, 0.92), team)
    at = rows[3][30]
    f.put('head', moved(plate(ring_points(0.024, 0.024, 10), 0.006, 0.005), multiply(translation(add(at, (0.006, -0.030, 0.012))), rotation(0, 40, 0))), CLOTH, NATION1)


def wide_hat(f, color=(0.24, 0.19, 0.16), plume=kit.WHITE, team=NATION2):
    """Broad felt, one side turned up, a band and an ostrich feather"""
    crown = melt(0.025, ell((0, 1.720, -0.008), 0.096, 0.090, 0.110), ell((0, 1.775, -0.010), 0.074, 0.044, 0.084))
    f.sculpt(mesh(cut(crown, low=1.690), (-0.12, 1.67, -0.14), (0.12, 1.85, 0.12), 240, 0.008, 'cavalier crown'), _dyed(color), bones='head')
    count, rows = 32, []
    for t in (0, 0.35, 0.7, 1.0):
        row = []
        for i in range(count + 1):
            a = 2 * pi * i / count
            up = max(0.0, cos(a + 1.75)) ** 2
            r = 0.099 + (0.118 - 0.045 * up) * t
            row.append((r * sin(a), 1.694 + t * t * (0.10 * up - 0.020 + 0.012 * sin(3 * a)), -0.008 + r * 1.06 * cos(a)))
        rows.append(row)
    f.put('head', smooth(sheet(rows, 0.006, (0, 1.3, 0), back=True)), color)
    f.put('head', _lathe([(1.700, 0.097, 0.111, -0.008), (1.702, 0.101, 0.115, -0.008), (1.726, 0.100, 0.114, -0.008), (1.728, 0.095, 0.109, -0.008)], 24), CLOTH, NATION1)
    for wide, lift in ((0.044, 0), (0.034, 6)): f.put('head', _feather(multiply(translation((-0.095, 1.730, 0.060)), rotation(-62 - lift, 14, 12)), 0.33, wide, 0.13), scale(plume, 0.95), team)


def plate_limbs(f, color=armour.STEEL):
    """White harness: laminated shoulders, couters and poleyns with wings, closed vambraces, cuisses and greaves"""
    for side, s in (('R', -1), ('L', 1)):
        for i in range(4):
            y, r = 1.470 - 0.032 * i, 0.076 - 0.003 * i
            x = 0.196 + 0.009 * i
            arc = [pi * (0.5 * s) + 1.75 * (k / 8 * 2 - 1) for k in range(9)]
            f.put('arm' + side, sheet([[(s * x + (r + d) * sin(a) * 0.95, y - h, (r + d) * 1.05 * cos(a)) for a in arc] for h, d in ((-0.012, -0.018), (0.010, 0.0), (0.040, 0.004))], 0.005, (s * 0.10, y, 0)), scale(color, 0.94 + 0.06 * (i % 2)))
        arm = grow(chain([(s * 0.220, 1.36, 0, 0.050), (s * 0.236, 1.18, 0, 0.044), (s * 0.244, 1.08, 0.002, 0.048), (s * 0.250, 0.930, 0.007, 0.036)]), 0.007)
        f.sculpt(mesh(cut(arm, low=0.925, high=1.37), (min(s * 0.15, s * 0.32), 0.90, -0.08), (max(s * 0.15, s * 0.32), 1.40, 0.09), 260, 0.008, ('plate arm', side)), color, bones=_arm(side), material=3)
        leg = lambda p, s=s: 0.017 + 0.006 * np.exp(-np.abs(p[:, 0] - s * 0.108) / 0.012) * (p[:, 2] > 0)
        f.sculpt(mesh(cut(grow(_leg_volume(s), leg), low=0.090, high=0.90), (min(0, s * 0.23), 0.07, -0.15), (max(0, s * 0.23), 0.93, 0.16), 460, 0.009, ('plate leg', side)), color, bones=_leg(side), material=3)
        for bone, at, r in (('fore', (s * 0.240, 1.135, -0.006), 0.056), ('shin', (s * 0.110, 0.505, 0.020), 0.066)):
            f.put(bone + side, ball(at, r, r * 0.86, r * 1.02, 12, 8), scale(color, 0.92))
            f.put(bone + side, moved(plate(ring_points(r * 0.80, r * 0.80, 12), 0.005, 0.010), multiply(translation((at[0] + s * r * 1.0, at[1], at[2])), rotation(0, 90 * s, 0))), scale(color, 1.05))


def closed_helmet(f, color=armour.STEEL):
    """Armet: round skull with a comb, pointed visor with sight and breaths, a plume streaming back"""
    skull = melt(0.012, ell((0, 1.690, -0.012), 0.103, 0.106, 0.120), chain([(0, 1.62, -0.006, 0.092, 0.102), (0, 1.535, -0.002, 0.084, 0.094)]), *[ell((0, 1.735, -0.020), 0.006, 0.078, 0.110)])
    f.sculpt(mesh(cut(skull, low=1.520), (-0.13, 1.50, -0.15), (0.13, 1.84, 0.12), 520, 0.0065, 'armet'), color, bones='head', material=3)
    visor = melt(0.02, ell((0, 1.640, 0.040), 0.098, 0.066, 0.090), chain([(0, 1.650, 0.090, 0.034), (0, 1.622, 0.150, 0.010)]))
    f.sculpt(mesh(lambda p: np.maximum(grow(visor, 0.004)(p), 0.010 - p[:, 2]), (-0.12, 1.55, -0.01), (0.12, 1.73, 0.18), 420, 0.0062, 'visor'), scale(color, 0.96), bones='head', material=3)
    dark = (0.03, 0.03, 0.035)
    for s in (-1, 1):
        f.put('head', sheet([[_onto_front(grow(visor, 0.004), s * x, y, 0.0015) for x in (0.010, 0.030, 0.050, 0.066)] for y in (1.6765, 1.684)], 0.002, (0, 1.65, 0)), dark)
        for i in range(4):
            for y in (1.600, 1.618): f.put('head', ball(_onto_front(grow(visor, 0.004), s * (0.022 + 0.013 * i), y, 0.0), 0.0035, 0.0045, 0.0025, 5, 3), dark)
        f.put('head', ball((s * 0.102, 1.672, 0.006), 0.010, 0.014, 0.014, 9, 5), BRASS)
    for turn, team in ((-9, NATION1), (9, NATION2), (0, NATION1)): f.put('head', _feather(multiply(translation((0, 1.785, -0.060)), rotation(-50 + abs(turn), turn, 0)), 0.34, 0.040, 0.15), CLOTH, team)


def musket(f, bayonet=True, length=0.86, wood=kit.WOOD, smoke=True):
    """Smoothbore flintlock: walnut stock to the muzzle with a drooping butt, barrel bands, ramrod, lock with cock and pan"""
    at = armour._level()
    wood = Leather(wood) if not _material(wood) else wood
    f.hold('foreR', tube((0, 0.012, -0.08), (0, 0.016, length), 0.0135, 0.0110, 10), guns.GUNMETAL, at=at)
    f.hold('foreR', tube((0, 0.016, length - 0.002), (0, 0.016, length + 0.001), 0.0075, 0.0075, 8), (0.02, 0.02, 0.02), at=at)
    stock = melt(0.012, chain([(0, -0.050, -0.345, 0.0155, 0.052), (0, -0.044, -0.250, 0.0165, 0.040), (0, -0.026, -0.150, 0.0160, 0.022), (0, -0.010, -0.060, 0.0185, 0.021), (0, -0.006, 0.060, 0.0175, 0.019), (0, 0.000, length - 0.14, 0.0135, 0.0130)]))
    m = mesh(lambda p: np.maximum(stock(p), -0.352 - p[:, 2]), (-0.03, -0.12, -0.37), (0.03, 0.03, length - 0.10), 260, 0.006, ('stock', length))
    f.hold('foreR', [tuple((tuple(m.points[i]), tuple(m.normals[i])) for i in t) for t in m.triangles], wood, at=at)
    f.hold('foreR', tube((0, -0.0165, 0.10), (0, -0.0120, length - 0.01), 0.0036, 0.0036, 5), armour.STEEL, at=at)
    for z in (0.22, 0.42, length - 0.16): f.hold('foreR', tube((0, 0.001, z), (0, 0.001, z + 0.016), 0.0205, 0.0205, 10, 1.15, caps=False), BRASS, at=at)
    f.hold('foreR', box((0, -0.052, -0.353), 0.030, 0.105, 0.008), BRASS, at=at)
    # Lock, cock with its flint, frizzen, trigger and guard
    f.hold('foreR', moved(plate([(-0.070, -0.012), (0.050, -0.010), (0.056, 0.010), (-0.040, 0.014)], 0.005), multiply(translation((0.0200, -0.002, -0.030)), rotation(0, 90, 0))), armour.STEEL, at=at)
    for a, b, r in (((0.025, 0.004, -0.050), (0.025, 0.036, -0.066), 0.0058), ((0.025, 0.036, -0.066), (0.025, 0.044, -0.042), 0.0062), ((0.025, 0.006, -0.012), (0.025, 0.038, -0.006), 0.0055)): f.hold('foreR', tube(a, b, r, r * 0.8, 6), armour.STEEL, at=at)
    loop = [(0, -0.026, -0.120), (0, -0.056, -0.100), (0, -0.058, -0.060), (0, -0.028, -0.030)]
    for a, b in zip(loop, loop[1:]): f.hold('foreR', tube(a, b, 0.0036, 0.0036, 5, caps=False), BRASS, at=at)
    f.hold('foreR', tube((0, -0.026, -0.078), (0, -0.048, -0.084), 0.0030, 0.0022, 5), armour.STEEL, at=at)
    if bayonet:
        f.hold('foreR', tube((0, 0.016, length - 0.070), (0, 0.016, length - 0.006), 0.0165, 0.0165, 8, caps=False), armour.STEEL, at=at)
        f.hold('foreR', tube((0.018, 0.016, length - 0.030), (0.026, 0.016, length + 0.030), 0.006, 0.006, 5), armour.STEEL, at=at)
        f.hold('foreR', tube((0.026, 0.016, length + 0.028), (0.026, 0.016, length + 0.36), 0.0095, 0.0005, 3), armour.STEEL, at=at)
    guns._flash(f, at, length, 1.0, smoke)


def bandolier(f, color, team=PLAIN, wide=0.040):
    """A strap or sash from the left shoulder to the right hip and round the back"""
    def draw():
        out = 0.036 if f.armoured else 0.044
        steps = [2 * pi * k / 24 for k in range(25)]
        f.put('torso', _strap([_round_trunk(min(1.455, 1.245 + 0.255 * sin(a + 0.35)), out, a) for a in steps], wide, (0, 1.25, 0)), color, team)
    f.later(3, draw)


def jib(f, foot, head, clew, color=(0.88, 0.84, 0.74), team=PLAIN):
    """Three-cornered sail, hollowed by the wind from abeam"""
    rows = []
    for j in range(7):
        t = j / 6
        a, b = lerp(foot, head, t), lerp(clew, head, t)
        rows.append([add(lerp(a, b, k / 5), (0.10 * sin(pi * k / 5) * (1 - t) ** 0.7, 0, 0)) for k in range(6)])
    f.put('sail', sheet(rows, 0.006, (-9, 0, 0), back=True), color, team)
    f.put('sail', tube(foot, head, 0.006, 0.006, 5, caps=False), kit.DARK_WOOD)


SHIPS = ('jib',)
ARMOUR = ('bandolier', 'plate_limbs', 'waistcoat', 'closed_helmet')
GUNS = ('boots', 'long_coat', 'tricorn', 'wide_hat', 'musket')
