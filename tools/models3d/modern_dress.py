"""What set townspeople of one part of the world apart from another in the first half of the 20th century, when all wore suits: mostly what was on the head, and the cut of the jacket.

Near East: the tarbush of the effendi, up to the 1950s; headcloth and cord with the Arab Legion. South Asia: the cap of homespun cotton since the 1920s, turbans, closed coats and long shirts.
East Asia: the closed jacket with four pockets since 1912, the long gown of scholars and painters. Andes: brimmed felt hats, ponchos; the kepi of armies trained by French officers.
Africa south of the Sahara: the round embroidered cap, the safari jacket; the bush hat of the King's African Rifles."""
from math import cos, pi, sin
import armour
import geometry
import kit
from figure import NATION1, NATION2, PLAIN
from geometry import Leather, ball, box, scale, skin, tube


def round_cap(f, color=kit.WHITE, team=NATION1, band=armour.GOLD):
    """Low and flat, embroidered around"""
    f.put('head', tube((0, 1.695, -0.012), (0, 1.782, -0.018), 0.102, 0.097, 20, 1.13), scale(color, 0.92), team)
    f.put('head', ball((0, 1.782, -0.018), 0.097, 0.012, 0.109, 20, 3), scale(color, 0.92), team)
    for y in (1.706, 1.766): f.put('head', tube((0, y, -0.012), (0, y + 0.007, -0.012), 0.1045, 0.1045, 20, 1.13, caps=False), band)
    for i in range(14):
        a = 2 * pi * i / 14
        f.put('head', ball((0.0995 * sin(a), 1.739, -0.015 + 0.1125 * cos(a)), 0.0062, 0.016, 0.0062, 4, 3), band)


def cotton_cap(f, color=(0.95, 0.94, 0.91)):
    """Folded like an envelope: pointed in front and behind, creased along the top"""
    count = 20
    def ring(y, wide, deep): return [(wide * sin(a), y + lift, -0.012 + deep * cos(a)) for a in (2 * pi * i / count for i in range(count)) for lift in (0.010 * abs(cos(a)) ** 2,)]
    f.put('head', skin([ring(1.692, 0.103, 0.122), ring(1.735, 0.097, 0.122), ring(1.768, 0.070, 0.114), ring(1.780, 0.030, 0.104), ring(1.782, 0.006, 0.098)]), color)
    f.put('head', skin([ring(1.690, 0.107, 0.127), ring(1.728, 0.105, 0.128)], caps=False), scale(color, 0.90))


def headcloth(f, cloth=(0.93, 0.91, 0.86), check=(0.70, 0.16, 0.15), cord=(0.10, 0.09, 0.09)):
    """Held by a doubled cord, falling over neck and shoulders"""
    rows = []
    for k, (y, wide, deep, z) in enumerate(((1.797, 0.002, 0.002, -0.020), (1.780, 0.075, 0.084, -0.020), (1.735, 0.104, 0.118, -0.014), (1.700, 0.110, 0.122, -0.014), (1.620, 0.120, 0.112, -0.040), (1.540, 0.132, 0.106, -0.055), (1.450, 0.172, 0.118, -0.070))):
        open_ = 0.0 if k < 4 else 0.85 # the face stays free
        rows.append([(wide * sin(a) * (1 + 0.035 * k * 0.25 * cos(7 * a)), y - (0.05 * cos(a / 2) ** 2 if k == 6 else 0), z + deep * cos(a)) for a in (open_ + (2 * pi - 2 * open_) * i / 26 for i in range(27))])
    f.put('head', skin([row[::-1] for row in rows], close=False, caps=False), cloth)
    f.put('head', skin([[(x * 0.985, y, z + 0.002) for x, y, z in row] for row in rows[3:]], close=False, caps=False), scale(cloth, 0.80))
    for row in rows[3:]:
        for a, b in list(zip(row, row[1:]))[::2]: f.put('head', tube(a, b, 0.0045, 0.0045, 4, caps=False), check)
    for y in (1.722, 1.740): f.put('head', tube((0, y, -0.014), (0, y + 0.013, -0.014), 0.112, 0.111, 20, 1.13, caps=False), cord)


def long_sword(f):
    """A curved sword in its scabbard, hung from the belt"""
    path = [(0.225, 1.020 - 0.62 * t, 0.115 - 0.50 * t - 0.10 * t * t) for t in (0, 0.25, 0.5, 0.75, 1)]
    for a, b in zip(path, path[1:]): f.put('hips', tube(a, b, 0.017, 0.015, 7), Leather((0.30, 0.21, 0.11)))
    f.put('hips', tube((0.225, 1.020, 0.115), (0.225, 1.032, 0.126), 0.034, 0.034, 10), armour.GOLD)
    f.put('hips', tube((0.225, 1.032, 0.126), (0.225, 1.140, 0.215), 0.015, 0.014, 8), (0.86, 0.83, 0.74))
    f.put('hips', ball((0.225, 1.142, 0.217), 0.017, 0.013, 0.015, 7, 4), armour.GOLD)


def pockets(f, color, low=True):
    """Two on the chest, two larger ones below"""
    if not geometry.LEVEL: return
    from real import sheet
    from real_medieval import _onto_front
    rows = [(0.088, 1.330, 0.040, 0.085)] + ([(0.108, 1.150, 0.048, 0.105)] if low else [])
    for x, y, half, deep in rows:
        for s in (-1, 1):
            across = [s * (x + half * k / 2) for k in range(-2, 3)]
            if s < 0: across.reverse()
            f.put('torso', sheet([[_onto_front(f.shell, a, y - deep * t, 0.007) for a in across] for t in (0, 0.5, 1)], 0.005, (0, 1.2, 0)), scale(color, 0.93))
            f.put('torso', sheet([[_onto_front(f.shell, a, y + 0.004 - 0.030 * t, 0.013) for a in across] for t in (0, 1)], 0.005, (0, 1.2, 0)), scale(color, 0.84))
            f.put('torso', ball(_onto_front(f.shell, s * x, y - 0.018, 0.018), 0.007, 0.007, 0.005, 6, 3), scale(color, 0.45))


def scarf(f, color=kit.WHITE, team=NATION1):
    """Knitted of alpaca wool, once around the neck, the ends hanging down in front"""
    f.put('torso', tube((0, 1.492, -0.012), (0, 1.530, -0.004), 0.098, 0.088, 18, 0.98, caps=False), scale(color, 0.92), team)
    f.put('torso', tube((0, 1.480, -0.010), (0, 1.508, -0.008), 0.110, 0.104, 18, 0.98, caps=False), scale(color, 0.84), team)
    if not geometry.LEVEL: return
    from real import sheet
    from real_medieval import _onto_front
    for s, low in ((-1, 1.16), (1, 1.10)):
        across = [s * (0.048 + 0.017 * k) for k in range(-1, 3)]
        if s < 0: across.reverse()
        steps = [1.485 + (low - 1.485) * t / 6 for t in range(7)]
        f.put('torso', sheet([[_onto_front(f.shell, x, y, 0.019) for x in across] for y in steps], 0.008, (0, 1.3, 0)), scale(color, 0.92), team)
        for y in (low + 0.035, low + 0.070): f.put('torso', sheet([[_onto_front(f.shell, x, y - d, 0.025) for x in across] for d in (0, 0.014)], 0.004, (0, 1.3, 0)), kit.WHITE, NATION2)


def poncho(f, color=kit.WHITE, team=NATION1):
    """A striped blanket with a slit for the head, hanging over both shoulders to the elbows"""
    count = 36
    def ring(y, wide, deep, z, dip): return [(wide * sin(a), y - dip * abs(cos(a)) ** 1.5, z + deep * cos(a) * (1 + 0.03 * cos(9 * a) * (1.5 - y) * 2.4)) for a in (2 * pi * i / count for i in range(count))]
    rows = [ring(1.540, 0.088, 0.092, -0.004, 0.025), ring(1.525, 0.180, 0.140, -0.004, 0.035), ring(1.482, 0.272, 0.188, 0.000, 0.045), ring(1.380, 0.322, 0.205, 0.004, 0.060), ring(1.260, 0.345, 0.232, 0.008, 0.070), ring(1.140, 0.365, 0.250, 0.010, 0.085)]
    bands = ((0, 2, color, team), (2, 3, armour.GOLD, PLAIN), (3, 4, color, team), (4, 5, color, NATION2 if team == NATION1 else team))
    from geometry import smooth
    for a, b, paint, side in bands: f.put('torso', smooth(skin([row[::-1] for row in rows[a:b + 1]], caps=False)), scale(paint, 0.90), side)
    f.put('torso', smooth(skin([[(x * 0.97, y - 0.006, z * 0.97) for x, y, z in row] for row in rows], caps=False)), scale(color, 0.55), team)
    for x, y, z in rows[-1]: f.put('torso', tube((x, y, z), (x * 1.01, y - 0.034, z * 1.01), 0.005, 0.003, 4), (0.90, 0.86, 0.74))
