"""What great people, merchants and clergy carry. Same conventions as kit.py."""
from math import cos, pi, sin
import armour
import kit
from armour import GOLD
from figure import NATION1, NATION2, PLAIN
from geometry import add, ball, box, flat, moved, multiply, plate, ring_points, rotation, scale, translation, tube
from kit import BRONZE, DARK_WOOD, HAND_L, HAND_R, LEATHER, WHITE, WOOD, _in_right_hand

PAPER = (0.95, 0.90, 0.76)


def _left(turn=(0, 0, 0), up=0.0, forward=0.05): return multiply(translation(add(HAND_L, (0, up, forward))), rotation(*turn))


def _hoop(radius, thick, turn, count=10):
    """Thin ring around its own y axis, turned"""
    p = [(radius * cos(2 * pi * i / count), 0, radius * sin(2 * pi * i / count)) for i in range(count)]
    return moved([t for i in range(count) for t in tube(p[i], p[(i + 1) % count], thick, thick, 3, caps=False)], rotation(*turn))


def palette_and_brush(f):
    at = _left((-52, 16, 0), 0.05)
    outline = [(x - 0.02, y) for x, y in ring_points(0.20, 0.145, 11)]
    f.hold('foreL', plate(outline, 0.018), WOOD, at=at)
    for i, color in enumerate(((0.85, 0.20, 0.15), (0.95, 0.78, 0.20), (0.20, 0.45, 0.80), (0.25, 0.60, 0.28), (0.95, 0.94, 0.90))):
        a = 0.6 + i * 0.75
        f.hold('foreL', ball((0.125 * cos(a) - 0.02, 0.088 * sin(a), 0.014), 0.028, 0.026, 0.014, 5, 3), color, at=at)
    at = _in_right_hand((38, 0, 16))
    f.hold('foreR', tube((0, -0.16, 0), (0, 0.24, 0), 0.010, 0.012, 4), WOOD, at=at)
    f.hold('foreR', tube((0, 0.24, 0), (0, 0.33, 0), 0.020, 0.004, 5), WHITE, NATION1, at=at)


def beret(f):
    f.put('head', ball((0.02, 1.755, -0.02), 0.138, 0.050, 0.138, 8, 4), WHITE, NATION2)


def open_scroll(f):
    at = _left((-48, 14, 0), 0.08, 0.06)
    f.hold('foreL', plate([(-0.15, -0.12), (0.15, -0.12), (0.15, 0.12), (-0.15, 0.12)], 0.008), PAPER, at=at)
    for y in (-0.13, 0.13): f.hold('foreL', tube((-0.18, y, 0.005), (0.18, y, 0.005), 0.026, 0.026, 6), scale(PAPER, 0.88), at=at)
    for y in (-0.06, 0.0, 0.06): f.hold('foreL', box((0, y, 0.008), 0.20, 0.012, 0.006), (0.30, 0.22, 0.16), at=at)


def armillary_sphere(f):
    """Rings of the heavens on a handle"""
    at = _in_right_hand((6, 0, 6))
    f.hold('foreR', tube((0, -0.08, 0), (0, 0.20, 0), 0.018, 0.014, 5), DARK_WOOD, at=at)
    center = multiply(at, translation((0, 0.35, 0)))
    for turn in ((0, 0, 0), (0, 0, 90), (90, 0, 0), (0, 30, 24)): f.hold('foreR', _hoop(0.145, 0.011, turn), GOLD, at=center)
    f.hold('foreR', ball((0, 0, 0), 0.045, 0.045, 0.045, 6, 4), WHITE, NATION1, at=center)


def scales(f):
    """Beam balance held up by its middle"""
    x, y, z = HAND_R
    f.hold('foreR', tube((x, y, z), (x, y + 0.10, z), 0.012, 0.012, 4), GOLD)
    f.hold('foreR', tube((x - 0.20, y + 0.10, z), (x + 0.20, y + 0.10, z), 0.012, 0.012, 4), GOLD)
    for s in (-1, 1):
        for d in (-0.055, 0.055): f.hold('foreR', tube((x + s * 0.19, y + 0.10, z), (x + s * 0.19 + d, y - 0.13, z), 0.005, 0.005, 3), GOLD)
        f.hold('foreR', tube((x + s * 0.19, y - 0.15, z), (x + s * 0.19, y - 0.12, z), 0.045, 0.072, 7), GOLD)
    f.hold('foreR', ball((x - 0.19, y - 0.11, z), 0.045, 0.03, 0.045, 5, 3), (0.95, 0.80, 0.35))


def money_bag(f):
    at = _left((0, 0, 0), -0.10, 0.03)
    f.hold('foreL', ball((0, -0.03, 0), 0.080, 0.090, 0.075, 7, 4), LEATHER, at=at)
    f.hold('foreL', tube((0, 0.045, 0), (0, 0.10, 0), 0.028, 0.050, 6), LEATHER, at=at)
    f.hold('foreL', tube((0, 0.045, 0), (0, 0.062, 0), 0.034, 0.034, 6, caps=False), GOLD, at=at)


def bales(f):
    """Rolled cloth and a bundle on the back"""
    f.put('torso', box((0, 1.20, -0.25), 0.34, 0.30, 0.19), (0.62, 0.45, 0.30))
    for y, color, team in ((1.41, WHITE, NATION1), (1.52, WHITE, NATION2)): f.put('torso', tube((-0.23, y, -0.25), (0.23, y, -0.25), 0.066, 0.066, 7), color, team)
    for s in (-0.11, 0.11): f.put('torso', box((s, 1.20, -0.25), 0.030, 0.31, 0.20), LEATHER)


def leather_apron(f):
    f.put('hips', box((0, 0.80, 0.200), 0.25, 0.42, 0.024), LEATHER)
    f.put('torso', box((0, 1.18, 0.165), 0.20, 0.36, 0.024), LEATHER)


def set_square(f):
    """Builder's square and dividers"""
    at = _in_right_hand((4, 14, 8))
    f.hold('foreR', box((0, 0.18, 0), 0.040, 0.52, 0.020), WOOD, at=at)
    f.hold('foreR', box((-0.15, 0.42, 0), 0.30, 0.040, 0.020), WOOD, at=at)
    f.hold('foreR', tube((-0.01, 0.20, 0), (-0.20, 0.41, 0), 0.011, 0.011, 4), GOLD, at=at)


def rolled_plans(f):
    at = _left((-20, 0, 58), 0.02, 0.05)
    for dx, dy, color, team in ((0, 0, PAPER, PLAIN), (0.055, 0.02, (0.55, 0.68, 0.80), PLAIN), (0.02, -0.05, PAPER, PLAIN)):
        f.hold('foreL', tube((-0.24 + dx, dy, 0), (0.24 + dx, dy, 0), 0.032, 0.032, 6), color, team, at=at)
    f.hold('foreL', tube((-0.02, -0.01, 0), (0.02, -0.01, 0), 0.085, 0.085, 7, caps=False), WHITE, NATION2, at=at)


def book(f, color=LEATHER, team=PLAIN):
    at = _left((-14, 20, 0), 0.05, 0.07)
    f.hold('foreL', box((0, 0, 0), 0.21, 0.27, 0.070), PAPER, at=at)
    for z in (-0.038, 0.038): f.hold('foreL', box((0.005, 0, z), 0.23, 0.29, 0.014), color, team, at=at)
    f.hold('foreL', ball((0, 0, 0.044), 0.045, 0.045, 0.012, 6, 3), GOLD, at=at)


def sun_disc(f):
    """Rays behind the head: a holy person of no particular faith"""
    at = translation((0, 1.68, -0.115))
    f.put('head', moved(_hoop(0.185, 0.014, (90, 0, 0), 14), at), GOLD)
    for i in range(14):
        a = 2 * pi * i / 14
        ray = [(cos(a - 0.09) * 0.20, sin(a - 0.09) * 0.20, 0), (cos(a + 0.09) * 0.20, sin(a + 0.09) * 0.20, 0), (cos(a) * (0.28 if i % 2 else 0.24), sin(a) * (0.28 if i % 2 else 0.24), 0)]
        f.put('head', moved([flat(*ray), flat(*ray[::-1])] if ray else [], at), GOLD)


def ring_staff(f):
    kit.staff(f, 1.72)
    x, y, z = HAND_R
    at = translation((x, 1.82, z - 0.035))
    f.hold('foreR', _hoop(0.080, 0.013, (90, 20, 0), 9), GOLD, at=at)
    f.hold('foreR', ball((0, 0, 0), 0.030, 0.030, 0.030, 5, 3), WHITE, NATION1, at=at)


def torch(f):
    at = _in_right_hand((8, 0, 8))
    f.hold('foreR', tube((0, -0.18, 0), (0, 0.32, 0), 0.018, 0.026, 5), WOOD, at=at)
    f.hold('foreR', tube((0, 0.30, 0), (0, 0.40, 0), 0.040, 0.050, 6), (0.22, 0.18, 0.15), at=at)
    f.hold('foreR', ball((0, 0.45, 0), 0.058, 0.075, 0.058, 6, 3), (1.0, 0.55, 0.12), at=at)
    f.hold('foreR', tube((0, 0.46, 0), (0.02, 0.62, 0), 0.042, 0.0, 5), (1.0, 0.85, 0.30), at=at)


def long_hood(f, color, team=PLAIN):
    f.put('head', ball((0, 1.68, -0.030), 0.126, 0.128, 0.122, 8, 4), color, team)
    f.put('head', tube((0, 1.79, -0.05), (0, 1.88, -0.13), 0.070, 0.0, 6), color, team)
    f.put('torso', tube((0, 1.36, 0), (0, 1.50, 0), 0.215, 0.110, 8, 0.80, caps=False), color, team)


def white_beard(f, color=(0.92, 0.91, 0.88)):
    f.put('head', ball((0, 1.550, 0.060), 0.072, 0.075, 0.060, 6, 3), color)
    f.put('head', tube((0, 1.55, 0.085), (0, 1.36, 0.115), 0.062, 0.008, 6), color)
    f.put('head', ball((0, 1.675, -0.026), 0.108, 0.108, 0.112, 7, 4), color)


def straight_sword(f, blade=(0.80, 0.81, 0.84), lean=(24, -30, 14), length=0.56):
    at = _in_right_hand(lean)
    f.hold('foreR', tube((0, -0.085, 0), (0, 0.055, 0), 0.017, 0.017, 5), DARK_WOOD, at=at)
    f.hold('foreR', box((0, 0.06, 0), 0.15, 0.026, 0.034), GOLD, at=at)
    f.hold('foreR', ball((0, -0.095, 0), 0.026, 0.026, 0.026, 5, 3), GOLD, at=at)
    f.hold('foreR', plate([(-0.030, 0.07), (0.030, 0.07), (0.026, length), (0.0, length + 0.09), (-0.026, length)], 0.014), blade, at=at)


def curved_sabre(f, blade=(0.80, 0.81, 0.84)):
    at = _in_right_hand((24, -60, 14))
    f.hold('foreR', tube((0, -0.08, 0), (0, 0.055, 0), 0.017, 0.017, 5), DARK_WOOD, at=at)
    f.hold('foreR', box((0, 0.06, 0), 0.12, 0.024, 0.034), GOLD, at=at)
    edge = [(0.0, 0.07), (0.012, 0.22), (0.045, 0.38), (0.105, 0.53), (0.185, 0.66)]
    back = [(-0.042, 0.07), (-0.034, 0.23), (0.002, 0.40), (0.060, 0.55)]
    for i in range(3): f.hold('foreR', plate([back[i], edge[i], edge[i + 1], back[i + 1]], 0.013), blade, at=at)
    f.hold('foreR', plate([back[3], edge[3], edge[4]], 0.013), blade, at=at)


def standard(f, bone, foot, top, pennant=0.34):
    """Banner on a pole, fixed to a mount or ship"""
    x, y, z = foot
    f.put(bone, tube(foot, (x, top, z), 0.018, 0.014, 5), WOOD)
    f.put(bone, ball((x, top + 0.03, z), 0.030, 0.042, 0.030, 5, 3), GOLD)
    rows = [((x, top - 0.02, z - 0.01), (x, top - 0.30, z - 0.01)), ((x + 0.03, top - 0.04, z - pennant * 0.5), (x + 0.03, top - 0.29, z - pennant * 0.5)), ((x, top - 0.08, z - pennant), (x, top - 0.24, z - pennant))]
    for (a, b), (c, d) in zip(rows, rows[1:]): f.put(bone, [flat(a, b, d), flat(a, d, c)], WHITE, NATION1)
    a, b, c = (x + 0.012, top - 0.10, z - 0.06), (x + 0.012, top - 0.22, z - 0.06), (x + 0.030, top - 0.16, z - 0.20)
    f.put(bone, [flat(a, b, c)], WHITE, NATION2)
    f.put(bone, [flat(*((2 * x - p[0] + 0.03, p[1], p[2]) for p in (a, b, c)))], WHITE, NATION2)
