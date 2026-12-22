"""Bodies, clothes and equipment. Sizes in metres. The hands are at HAND_R and HAND_L in the idle pose."""
from math import pi
from g3dj import NATION1, NATION2, PLAIN
from geometry import add, ball, box, flat, moved, multiply, plate, point, ring_points, rotation, translation, tube
from rigs import HUMANOID, STAND

HAND_R = point(HUMANOID.posed('foreR', STAND), (-0.25, 0.87, 0.02))
HAND_L = point(HUMANOID.posed('foreL', STAND), (0.25, 0.87, 0.02))

WOOD, DARK_WOOD = (0.50, 0.35, 0.20), (0.34, 0.23, 0.14)
STONE, BRONZE, COPPER = (0.56, 0.55, 0.52), (0.80, 0.58, 0.26), (0.82, 0.50, 0.30)
HIDE, FUR, LEATHER = (0.66, 0.50, 0.33), (0.38, 0.27, 0.18), (0.45, 0.29, 0.17)
LINEN, BLACK = (0.95, 0.92, 0.84), (0.10, 0.08, 0.08)
WHITE = (1, 1, 1)


def body(f, skin, chest=None, chest_team=PLAIN, shoes=None):
    """Bare or shirted body; everything else goes over it"""
    chest = chest or skin
    f.put('torso', tube((0, 1.00, 0), (0, 1.26, 0.01), 0.135, 0.185, 8, 0.68, caps=False), chest, chest_team)
    f.put('torso', tube((0, 1.26, 0.01), (0, 1.47, 0), 0.185, 0.115, 8, 0.66), chest, chest_team)
    f.put('torso', tube((0, 1.44, 0), (0, 1.55, 0.01), 0.055, 0.05, 6, caps=False), skin)
    f.put('head', ball((0, 1.635, 0.012), 0.088, 0.115, 0.10), skin)
    f.put('head', box((0, 1.625, 0.115), 0.028, 0.045, 0.03), skin)
    f.put('hips', tube((0, 0.86, 0), (0, 1.03, 0), 0.145, 0.138, 8, 0.72), skin)
    for side, s in (('R', -1), ('L', 1)):
        f.put('arm' + side, ball((s * 0.205, 1.415, 0), 0.072, 0.075, 0.07, 6, 3), chest, chest_team)
        f.put('arm' + side, tube((s * 0.215, 1.42, 0), (s * 0.24, 1.13, 0), 0.056, 0.043), skin)
        f.put('fore' + side, tube((s * 0.24, 1.15, 0), (s * 0.25, 0.92, 0.01), 0.045, 0.034), skin)
        f.put('fore' + side, ball((s * 0.25, 0.87, 0.015), 0.036, 0.055, 0.045, 5, 3), skin)
        f.put('leg' + side, tube((s * 0.095, 0.93, 0), (s * 0.11, 0.49, 0), 0.085, 0.056), skin)
        f.put('shin' + side, tube((s * 0.11, 0.51, 0), (s * 0.11, 0.07, -0.01), 0.058, 0.036), skin)
        f.put('shin' + side, box((s * 0.11, 0.035, 0.045), 0.078, 0.07, 0.22), shoes or skin)


def kilt(f, color, length=0.40, flare=0.20, team=PLAIN):
    f.put('hips', tube((0, 1.04, 0), (0, 1.04 - length, 0.01), 0.150, flare, 8, 0.78, caps=False), color, team)


def belt(f, color, team=PLAIN):
    f.put('hips', tube((0, 1.00, 0), (0, 1.06, 0), 0.157, 0.155, 8, 0.76, caps=False), color, team)


def sash_panel(f, color, team=PLAIN, length=0.36):
    """Cloth hanging down the front of a kilt"""
    f.put('hips', box((0, 1.02 - length / 2, 0.145), 0.11, length, 0.03), color, team)


def short_hair(f, color):
    f.put('head', ball((0, 1.675, -0.018), 0.100, 0.105, 0.108, 7, 4), color)


def bobbed_hair(f, color):
    f.put('head', ball((0, 1.68, -0.012), 0.102, 0.095, 0.108, 7, 4), color)
    for s in (-1, 1):
        f.put('head', box((s * 0.088, 1.59, -0.012), 0.045, 0.17, 0.12), color)
    f.put('head', box((0, 1.59, -0.085), 0.20, 0.17, 0.05), color)


def beard(f, color):
    f.put('head', ball((0, 1.555, 0.055), 0.066, 0.075, 0.06, 6, 3), color)


def headband(f, color, team=PLAIN):
    f.put('head', tube((0, 1.675, 0), (0, 1.71, -0.004), 0.107, 0.106, 8, caps=False), color, team)


def shoulder_fur(f, color):
    """Pelt over the back and one shoulder"""
    f.put('torso', ball((0.10, 1.43, -0.02), 0.17, 0.085, 0.145, 7, 3), color)
    f.put('torso', ball((0.0, 1.24, -0.115), 0.17, 0.24, 0.055, 7, 4), color)


def scale_vest(f, color, trim, trim_team=PLAIN):
    f.put('torso', tube((0, 0.98, 0), (0, 1.27, 0.01), 0.165, 0.205, 8, 0.74, caps=False), color)
    f.put('torso', tube((0, 1.27, 0.01), (0, 1.47, 0), 0.205, 0.135, 8, 0.70), color)
    f.put('torso', box((0, 1.25, 0.150), 0.10, 0.30, 0.02), trim, trim_team)


def crested_helmet(f, color, crest, crest_team=PLAIN):
    f.put('head', ball((0, 1.69, -0.004), 0.112, 0.105, 0.120, 8, 4), color)
    f.put('head', tube((0, 1.78, -0.004), (0, 1.86, -0.01), 0.018, 0.012, 5), color)
    f.put('head', ball((0, 1.90, -0.035), 0.030, 0.055, 0.075, 6, 4), crest, crest_team)


def _in_right_hand(lean=(0, 0, 0)):
    return multiply(translation(HAND_R), rotation(*lean))


def club(f):
    at = _in_right_hand((12, 0, 10))
    f.hold('foreR', tube((0, -0.12, 0), (0, 0.42, 0), 0.020, 0.030, 6), WOOD, at=at)
    f.hold('foreR', ball((0, 0.47, 0), 0.075, 0.095, 0.075, 7, 4), STONE, at=at)
    f.hold('foreR', tube((0, 0.36, 0), (0, 0.42, 0), 0.042, 0.050, 6), LEATHER, at=at)


def crescent_axe(f):
    at = _in_right_hand((8, -90, 8))
    f.hold('foreR', tube((0, -0.18, 0), (0, 0.50, 0), 0.018, 0.018, 6), WOOD, at=at)
    blade = [(0.0, -0.10), (0.05, -0.12), (0.115, -0.075), (0.135, 0.0), (0.115, 0.075), (0.05, 0.12), (0.0, 0.10)]
    f.hold('foreR', plate(blade, 0.018), COPPER, at=multiply(at, translation((0.012, 0.38, 0))))


def dagger_axe(f):
    """Ge: a pole with a blade set crosswise near the top"""
    at = _in_right_hand((4, -90, 3))
    f.hold('foreR', tube((0, -0.98, 0), (0, 0.72, 0), 0.017, 0.017, 6), DARK_WOOD, at=at)
    blade = [(-0.10, -0.022), (0.0, -0.10), (0.035, -0.03), (0.25, -0.015), (0.29, 0.012), (0.24, 0.035), (0.0, 0.035), (-0.10, 0.022)]
    f.hold('foreR', plate(blade, 0.018), BRONZE, at=multiply(at, translation((0.0, 0.62, 0))))
    f.hold('foreR', tube((0, 0.70, 0), (0, 0.80, 0), 0.020, 0.0, 5), BRONZE, at=at)


def _on_left_arm(up=0.0, turn=16):
    return multiply(translation(add(HAND_L, (-0.02, up, 0.075))), rotation(-4, turn, 0))


def round_shield(f, radius=0.30):
    at = _on_left_arm(0.03)
    f.hold('foreL', plate(ring_points(radius, radius, 12), 0.025, 0.05), LEATHER, at=at)
    f.hold('foreL', plate(ring_points(radius * 0.88, radius * 0.88, 12), 0.02, 0.05), WHITE, NATION1, at=multiply(at, translation((0, 0, 0.012))))
    f.hold('foreL', plate(ring_points(radius * 0.34, radius * 0.34, 8), 0.02, 0.03), WHITE, NATION2, at=multiply(at, translation((0, 0, 0.05))))


def cowhide_shield(f):
    """Tall, flat-bottomed and rounded on top, covered in piebald hide"""
    at = _on_left_arm(-0.05)
    def shape(k): return [(-0.24 * k, -0.42 * k), (0.24 * k, -0.42 * k), (0.255 * k, 0.12 * k)] + ring_points(0.255 * k, 0.32 * k, 7, 0.2, pi - 0.2, (0, 0.12 * k)) + [(-0.255 * k, 0.12 * k)]
    f.hold('foreL', plate(shape(1), 0.022), LEATHER, at=at)
    f.hold('foreL', plate(shape(0.92), 0.012, 0.01), (0.93, 0.88, 0.78), at=multiply(at, translation((0, 0, 0.012))))
    for x, y, rx, ry in ((-0.11, 0.20, 0.085, 0.10), (0.12, -0.24, 0.09, 0.11), (-0.13, -0.27, 0.06, 0.07)):
        f.hold('foreL', plate(ring_points(rx, ry, 7), 0.012), (0.36, 0.20, 0.12), at=multiply(at, translation((x, y, 0.022))))
    f.hold('foreL', plate([(-0.225, -0.05), (0.225, -0.05), (0.225, 0.05), (-0.225, 0.05)], 0.012), WHITE, NATION1, at=multiply(at, translation((0, 0, 0.026))))


def tall_shield(f):
    """Slightly waisted hide shield on a wooden frame"""
    at = _on_left_arm(-0.02)
    def shape(k): return [(-0.22 * k, -0.40 * k), (0.22 * k, -0.40 * k), (0.195 * k, 0.0), (0.20 * k, 0.40 * k), (-0.20 * k, 0.40 * k), (-0.195 * k, 0.0)]
    f.hold('foreL', plate(shape(1), 0.025, 0.02), DARK_WOOD, at=at)
    f.hold('foreL', plate(shape(0.88), 0.018, 0.02), WHITE, NATION1, at=multiply(at, translation((0, 0, 0.012))))
    for y in (-0.19, 0.19):
        f.hold('foreL', plate(ring_points(0.075, 0.075, 8), 0.016, 0.01), WHITE, NATION2, at=multiply(at, translation((0, y, 0.026))))
