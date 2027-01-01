"""Bodies, clothes and equipment. Sizes in metres. The hands are at HAND_R and HAND_L in the idle pose."""
from math import cos, pi, sin
from figure import NATION1, NATION2, PLAIN
import geometry
from geometry import Fur, Hard, Leather, Linen, Metal, Wood, Skin, add, ball, box, flat, loft, moved, multiply, plate, point, ring_points, rotation, scale, skin, spot, translation, tube
from rigs import HUMANOID, STAND

HAND_R = point(HUMANOID.posed('foreR', STAND), (-0.25, 0.87, 0.02))
HAND_L = point(HUMANOID.posed('foreL', STAND), (0.25, 0.87, 0.02))

WOOD, DARK_WOOD = Wood((0.56, 0.41, 0.26)), Wood((0.40, 0.28, 0.18))
# Metals: square roots of their reflectance (physicallybased.info), a little tarnished. Bronze lies between copper and brass.
STONE, BRONZE, COPPER = Hard((0.60, 0.59, 0.56)), Metal((0.90, 0.68, 0.41)), Metal((0.90, 0.60, 0.45))
HIDE, FUR, LEATHER = Leather((0.66, 0.50, 0.33)), Fur((0.38, 0.27, 0.18)), Leather((0.45, 0.29, 0.17))
LINEN, BLACK = Linen((0.95, 0.92, 0.84)), (0.10, 0.08, 0.08)
WHITE = (1, 1, 1)


def body(f, skin, chest=None, chest_team=PLAIN, shoes=None, covered=False):
    """Bare or shirted body; everything else goes over it. [covered]: a suit hides the limbs, so leave them out."""
    skin = Skin(skin)
    if geometry.LEVEL:
        _fine_body(f, skin, chest, chest_team, shoes, covered)
        return
    chest = chest or skin
    f.put('torso', tube((0, 1.00, 0), (0, 1.26, 0.01), 0.135, 0.185, 8, 0.68, caps=False) + tube((0, 1.26, 0.01), (0, 1.47, 0), 0.185, 0.115, 8, 0.66), chest, chest_team)
    f.put('torso', tube((0, 1.44, 0), (0, 1.55, 0.01), 0.055, 0.05, 6, caps=False), skin)
    f.put('head', ball((0, 1.635, 0.012), 0.088, 0.115, 0.10), skin)
    f.put('head', box((0, 1.622, 0.112), 0.026, 0.040, 0.03), skin)
    for s in (-1, 1):
        f.put('head', [flat((s * 0.034 - 0.011, 1.632, 0.1085), (s * 0.034 + 0.011, 1.632, 0.1085), (s * 0.034, 1.656, 0.1045))], (0.10, 0.07, 0.06))
    f.put('hips', tube((0, 0.86, 0), (0, 1.03, 0), 0.145, 0.138, 8, 0.72), skin)
    for side, s in (('R', -1), ('L', 1)):
        f.put('arm' + side, ball((s * 0.205, 1.415, 0), 0.072, 0.075, 0.07, 6, 3), chest, chest_team)
        if not covered:
            f.put('arm' + side, tube((s * 0.215, 1.42, 0), (s * 0.24, 1.13, 0), 0.056, 0.043, caps=False), skin)
            f.put('fore' + side, tube((s * 0.24, 1.15, 0), (s * 0.25, 0.92, 0.01), 0.045, 0.034), skin)
            f.put('leg' + side, tube((s * 0.095, 0.93, 0), (s * 0.11, 0.49, 0), 0.085, 0.056, caps=False), skin)
            f.put('shin' + side, tube((s * 0.11, 0.51, 0), (s * 0.11, 0.07, -0.01), 0.058, 0.036), skin)
        f.put('fore' + side, ball((s * 0.25, 0.87, 0.015), 0.036, 0.055, 0.045, 5, 3), skin)
        f.put('shin' + side, box((s * 0.11, 0.035, 0.045), 0.078, 0.07, 0.22), shoes or skin)


def _limb(f, bones, path, color, team=PLAIN, squash=1.0):
    """Muscled limb: (point, radius) from the body outwards. [bones]: (bone, first, last index)."""
    for bone, first, last in bones:
        for (a, r0), (b, r1) in zip(path[first:last], path[first + 1:last + 1]): f.put(bone, tube(a, b, r0, r1, 6, squash, caps=False), color, team)


def _fine_body(f, skin, chest, chest_team, shoes, covered):
    """The same figure up close: a face, ears, hands with fingers, muscles, shoes with soles"""
    dark, lip = Skin(tuple(c * 0.62 for c in skin)), Skin((skin[0] * 0.82, skin[1] * 0.60, skin[2] * 0.58))
    bare = chest is None
    chest = chest or skin
    f.put('torso', geometry.smooth(tube((0, 1.00, 0), (0, 1.12, 0.004), 0.135, 0.146, 8, 0.70, caps=False) + tube((0, 1.12, 0.004), (0, 1.29, 0.012), 0.146, 0.188, 8, 0.69, caps=False)
          + tube((0, 1.29, 0.012), (0, 1.41, 0.004), 0.188, 0.165, 8, 0.67, caps=False) + tube((0, 1.41, 0.004), (0, 1.475, 0), 0.165, 0.075, 8, 0.70)), chest, chest_team)
    if bare:
        for s in (-1, 1):
            f.put('torso', ball((s * 0.074, 1.335, 0.094), 0.082, 0.058, 0.040, 7, 4), skin)
            f.put('torso', ball((s * 0.075, 1.318, 0.131), 0.010, 0.010, 0.006, 4, 3), dark)
            for y in (1.19, 1.12, 1.055): f.put('torso', ball((s * 0.032, y, 0.090), 0.034, 0.032, 0.022, 5, 3), skin)
    f.put('torso', tube((0, 1.43, -0.006), (0, 1.56, 0.012), 0.062, 0.052, 7, caps=False), skin)
    # Head: skull, jaw and chin, then features
    f.put('head', ball((0, 1.650, 0.004), 0.089, 0.103, 0.102, 9, 6), skin)
    f.put('head', ball((0, 1.588, 0.030), 0.066, 0.066, 0.070, 8, 5), skin)
    f.put('head', ball((0, 1.545, 0.072), 0.026, 0.020, 0.022, 5, 3), skin)
    f.put('head', geometry.smooth([flat((-0.010, 1.664, 0.100), (0.010, 1.664, 0.100), (0.0, 1.612, 0.138)), flat((0.010, 1.664, 0.100), (0.021, 1.606, 0.098), (0.0, 1.612, 0.138)),
                                   flat((-0.021, 1.606, 0.098), (-0.010, 1.664, 0.100), (0.0, 1.612, 0.138)), flat((0.021, 1.606, 0.098), (-0.021, 1.606, 0.098), (0.0, 1.612, 0.138))]), skin)
    f.put('head', ball((0, 1.574, 0.094), 0.026, 0.0075, 0.010, 6, 3), lip)
    for s in (-1, 1):
        f.put('head', ball((s * 0.036, 1.648, 0.0935), 0.0165, 0.0115, 0.0100, 7, 4), (0.95, 0.94, 0.91))
        f.put('head', ball((s * 0.035, 1.647, 0.1015), 0.0080, 0.0085, 0.0045, 5, 3), (0.13, 0.08, 0.06))
        f.put('head', moved(box((0, 0, 0), 0.040, 0.0095, 0.014), multiply(translation((s * 0.037, 1.669, 0.0975)), rotation(0, s * 16, s * -7))), (0.15, 0.09, 0.06))
        f.put('head', ball((s * 0.044, 1.606, 0.076), 0.026, 0.024, 0.020, 5, 3), skin)
        f.put('head', ball((s * 0.090, 1.632, -0.004), 0.012, 0.030, 0.020, 5, 4), skin)
    f.put('hips', tube((0, 0.85, 0), (0, 1.03, 0), 0.148, 0.138, 8, 0.72), skin)
    for side, s in (('R', -1), ('L', 1)):
        f.put('arm' + side, ball((s * 0.205, 1.415, 0), 0.072, 0.075, 0.070, 7, 4), chest, chest_team)
        if not covered:
            _limb(f, [('arm' + side, 0, 3)], [((s * 0.215, 1.42, 0), 0.055), ((s * 0.224, 1.32, 0.006), 0.059), ((s * 0.234, 1.20, 0.0), 0.047), ((s * 0.240, 1.13, 0), 0.043)], skin)
            _limb(f, [('fore' + side, 0, 3)], [((s * 0.24, 1.150, 0), 0.043), ((s * 0.243, 1.085, 0.002), 0.050), ((s * 0.247, 0.98, 0.006), 0.039), ((s * 0.25, 0.905, 0.01), 0.030)], skin)
            f.put('fore' + side, ball((s * 0.241, 1.138, -0.012), 0.038, 0.036, 0.036, 6, 4), skin)
            _limb(f, [('leg' + side, 0, 3)], [((s * 0.095, 0.94, 0), 0.084), ((s * 0.100, 0.80, 0.008), 0.086), ((s * 0.107, 0.62, 0.004), 0.066), ((s * 0.11, 0.49, 0), 0.055)], skin)
            f.put('shin' + side, ball((s * 0.11, 0.500, 0.012), 0.053, 0.050, 0.052, 7, 4), skin)
            _limb(f, [('shin' + side, 0, 3)], [((s * 0.11, 0.50, 0), 0.053), ((s * 0.111, 0.38, -0.012), 0.061), ((s * 0.11, 0.20, -0.008), 0.043), ((s * 0.11, 0.085, -0.008), 0.035)], skin)
        # Hand closed round whatever it holds
        f.put('fore' + side, ball((s * 0.250, 0.880, 0.010), 0.026, 0.040, 0.036, 6, 4), skin)
        for i in range(4):
            z = 0.036 - 0.0175 * i
            f.put('fore' + side, tube((s * 0.268, 0.862 - 0.002 * i, z + 0.004), (s * 0.262, 0.826, z + 0.004), 0.0095, 0.0090, 5), skin)
            f.put('fore' + side, tube((s * 0.262, 0.828, z + 0.004), (s * 0.236, 0.834, z + 0.004), 0.0090, 0.0080, 5), skin)
        f.put('fore' + side, tube((s * 0.240, 0.888, 0.040), (s * 0.232, 0.842, 0.054), 0.0115, 0.0090, 5), skin)
        # Foot or shoe
        color = shoes or skin
        f.put('shin' + side, moved(geometry.loft([(0.055, -0.062, 0.020, 0.040), (0.052, -0.030, 0.036, 0.050), (0.048, 0.050, 0.038, 0.044), (0.034, 0.120, 0.042, 0.032), (0.026, 0.155, 0.030, 0.022)], 7), translation((s * 0.11, 0, 0))), color)
        if shoes: f.put('shin' + side, box((s * 0.11, 0.008, 0.045), 0.088, 0.016, 0.225), scale(color, 0.45))
        else:
            for i in range(4): f.put('shin' + side, ball((s * 0.11 + (i - 1.5) * 0.018, 0.016, 0.158 - 0.004 * abs(i - 1)), 0.010, 0.012, 0.016, 5, 3), skin)


def kilt(f, color, length=0.40, flare=0.20, team=PLAIN):
    f.put('hips', tube((0, 1.04, 0), (0, 1.04 - length, 0.01), 0.150, flare, 8, 0.78, caps=False), color, team)


def belt(f, color, team=PLAIN):
    f.put('hips', tube((0, 1.00, 0), (0, 1.065, 0), 0.172, 0.168, 8, 0.82, caps=False), color, team)
    if geometry.LEVEL:
        for y, r in ((1.002, 0.1745), (1.058, 0.1705)): f.put('hips', tube((0, y, 0), (0, y + 0.007, 0), r, r, 8, 0.82, caps=False), scale(color, 0.62), team)
        f.put('hips', box((0.0, 1.032, 0.143), 0.062, 0.058, 0.014), BRONZE)
        f.put('hips', box((0.0, 1.032, 0.149), 0.036, 0.032, 0.012), scale(color, 0.7), team)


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


def hem_squares(f):
    for i in range(6):
        a = pi * (i + 0.5) / 3
        f.put('hips', box((sin(a) * 0.222, 0.70, cos(a) * 0.188 + 0.01), 0.055, 0.055, 0.055), (0.95, 0.92, 0.84))


def hem_band(f, color): f.put('hips', tube((0, 0.80, 0.01), (0, 0.73, 0.01), 0.190, 0.200, 8, 0.80, caps=False), color)


def legging_fringe(f, color):
    for side, s in (('R', -1), ('L', 1)):
        for y in (0.44, 0.34, 0.24): f.put('shin' + side, [flat((s * 0.17, y, 0), (s * 0.23, y - 0.05, 0.01), (s * 0.165, y - 0.07, 0))], color)


def blue_crown(f): f.put('head', ball((0, 1.735, -0.03), 0.120, 0.135, 0.140, 8, 4), (0.16, 0.30, 0.62))


def necklace(f, color, team=PLAIN, y=1.445, drop=0.030, beads=22):
    f.put('torso', tube((0, y - 0.010, 0.004), (0, y + 0.015, 0), 0.128, 0.112, 8, 0.82, caps=False), color, team)


def headband(f, color, team=PLAIN):
    f.put('head', tube((0, 1.675, 0), (0, 1.71, -0.004), 0.107, 0.106, 8, caps=False), color, team)


def shoulder_fur(f, color):
    """Pelt over the back and one shoulder"""
    f.put('torso', ball((0.10, 1.43, -0.02), 0.17, 0.085, 0.145, 7, 3), color)
    f.put('torso', ball((0.0, 1.24, -0.115), 0.17, 0.24, 0.055, 7, 4), color)


def scale_vest(f, color, trim, trim_team=PLAIN):
    f.put('torso', tube((0, 0.98, 0), (0, 1.27, 0.01), 0.165, 0.205, 8, 0.74, caps=False) + tube((0, 1.27, 0.01), (0, 1.47, 0), 0.205, 0.135, 8, 0.70), color)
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
    f.hold('foreR', tube((0, -0.74, 0), (0, 0.72, 0), 0.017, 0.017, 6), DARK_WOOD, at=at)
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
    if geometry.LEVEL:
        f.hold('foreL', moved(ball((0, 0, 0), radius * 0.17, radius * 0.17, 0.034, 8, 4), translation((0, 0, 0.078))), BRONZE, at=at)
        for i in range(12): f.hold('foreL', ball((radius * 0.935 * cos(pi * i / 6), radius * 0.935 * sin(pi * i / 6), 0.018), 0.0135, 0.0135, 0.009, 5, 3), BRONZE, at=at)
        for i in range(6):
            a = pi * i / 3 + 0.26
            f.hold('foreL', ball((radius * 0.60 * cos(a), radius * 0.60 * sin(a), 0.052), 0.012, 0.012, 0.009, 5, 3), BRONZE, at=at)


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


# --- Clothes

def tunic(f, color, length=0.42, team=PLAIN, trim=None, trim_team=PLAIN):
    """Loose garment over chest and hips"""
    f.put('torso', tube((0, 0.98, 0), (0, 1.27, 0.01), 0.158, 0.200, 8, 0.72, caps=False) + tube((0, 1.27, 0.01), (0, 1.475, 0), 0.200, 0.115, 8, 0.70), color, team)
    f.put('hips', tube((0, 1.04, 0), (0, 1.04 - length, 0.01), 0.158, 0.250, 8, 0.84, caps=False), color, team)
    for side, s in (('R', -1), ('L', 1)):
        f.put('arm' + side, tube((s * 0.205, 1.45, 0), (s * 0.232, 1.24, 0), 0.080, 0.070, 6, caps=False), color, team)
    if trim:
        low = 1.04 - length
        f.put('hips', tube((0, low + 0.045, 0.01), (0, low, 0.01), 0.246, 0.262, 8, 0.84, caps=False), trim, trim_team)


def cloak(f, color, team=PLAIN, length=0.80):
    """Hangs from the shoulders down the back"""
    top, low = 1.46, 1.46 - length
    f.put('torso', tube((0, top, -0.02), (0, low, -0.12), 0.160, 0.275, 8, 0.62, caps=False), color, team)
    f.put('torso', ball((0, 1.455, 0.0), 0.185, 0.055, 0.13, 7, 3), color, team)


def shoulder_wrap(f, color, team=PLAIN, over=0.0):
    """Cloth wound round the body and thrown over the left shoulder. [over]: how thick the clothes under it are."""
    f.put('torso', tube((-0.08, 1.12, 0.0), (0.09, 1.44, 0.0), 0.200 + over, 0.155 + over, 8, 0.80, caps=False), color, team)
    f.put('torso', ball((0.17, 1.43, 0), 0.10 + over, 0.065, 0.115, 6, 3), color, team)


def shoulder_wrap_feathers(f):
    """Short Hawaiian cape of feathers in two colours"""
    cloak(f, WHITE, NATION1, 0.52)
    f.put('torso', tube((0, 1.02, -0.095), (0, 0.93, -0.105), 0.238, 0.262, 8, 0.62, caps=False), WHITE, NATION2)


def loincloth(f, color, team=PLAIN):
    f.put('hips', tube((0, 1.04, 0), (0, 0.84, 0), 0.153, 0.150, 8, 0.76, caps=False), color, team)
    for z in (0.135, -0.135):
        f.put('hips', box((0, 0.80, z), 0.13, 0.30, 0.02), color, team)


def trousers(f, color):
    for side, s in (('R', -1), ('L', 1)):
        f.put('leg' + side, tube((s * 0.095, 0.95, 0), (s * 0.11, 0.49, 0), 0.098, 0.076, 6, caps=False), color)
        f.put('shin' + side, tube((s * 0.11, 0.52, 0), (s * 0.11, 0.14, -0.01), 0.076, 0.058, 6, caps=False), color)


def fringe(f, color, y, radius, count=10, bone='hips', depth=0.84):
    """Row of hanging strips round a hem"""
    for i in range(count):
        a, b, c = (2 * pi * (i + k) / count for k in (0.1, 0.5, 0.9))
        f.put(bone, [flat((sin(a) * radius, y, cos(a) * radius * depth), (sin(b) * radius * 1.08, y - 0.10, cos(b) * radius * 1.08 * depth), (sin(c) * radius, y, cos(c) * radius * depth))], color)


# --- Heads

def cropped_hair(f, color=BLACK):
    f.put('head', ball((0, 1.672, -0.012), 0.094, 0.092, 0.103, 7, 4), color)


def topknot(f, color=BLACK):
    cropped_hair(f, color)
    f.put('head', ball((0, 1.785, -0.02), 0.036, 0.040, 0.036, 6, 3), color)


def straw_hat(f, radius=0.185, height=0.125, color=(0.86, 0.74, 0.44)):
    """Cone of plaited straw"""
    f.put('head', tube((0, 1.695, 0), (0, 1.695 + height, 0), radius, 0.012, 9), color)


def sun_hat(f, color=(0.80, 0.68, 0.42)):
    """Petasos: low crown, broad flat brim"""
    f.put('head', tube((0, 1.70, 0), (0, 1.715, 0), 0.172, 0.165, 9), color)
    f.put('head', ball((0, 1.72, 0), 0.105, 0.075, 0.108, 7, 4), color)


def head_wrap(f, color, team=PLAIN):
    f.put('head', ball((0, 1.70, -0.012), 0.112, 0.085, 0.120, 8, 4), color, team)
    f.put('head', ball((0, 1.72, -0.09), 0.055, 0.055, 0.045, 6, 3), color, team)


def feather_band(f, feathers, team=NATION1, count=5):
    headband(f, (0.80, 0.62, 0.30))
    for i in range(count):
        lean = (i - (count - 1) / 2) * 22
        at = multiply(translation((0, 1.70, -0.085)), rotation(-14, 0, -lean))
        f.put('head', moved(plate([(-0.024, 0), (0.024, 0), (0.030, 0.15), (0, 0.22), (-0.030, 0.15)], 0.010), at), feathers, team)


def fur_hood(f, color=FUR):
    f.put('head', ball((0, 1.675, -0.022), 0.118, 0.120, 0.118, 7, 4), color)
    f.put('torso', ball((0, 1.475, -0.01), 0.165, 0.055, 0.125, 7, 3), color)


# --- Loads carried on the back

def knitted_cap(f):
    f.put('head', ball((0, 1.72, -0.012), 0.116, 0.105, 0.120, 8, 4), WHITE, NATION1)
    f.put('head', tube((0, 1.668, -0.004), (0, 1.710, -0.006), 0.124, 0.120, 8, 1.03, caps=False), WHITE, NATION2)


def neck_cloth(f, team=NATION1): f.put('torso', ball((0, 1.485, 0.02), 0.115, 0.045, 0.105, 7, 3), WHITE, team)


def back_basket(f, color=(0.70, 0.53, 0.30)):
    f.put('torso', tube((0, 1.04, -0.25), (0, 1.40, -0.27), 0.115, 0.175, 7, 0.85), color)
    f.put('torso', ball((0, 1.42, -0.27), 0.150, 0.075, 0.125, 7, 3), (0.86, 0.78, 0.60))
    for s in (-1, 1):
        f.put('torso', box((s * 0.12, 1.36, 0.115), 0.035, 0.26, 0.02), LEATHER)


def bedroll(f, color, team=PLAIN, height=1.56):
    f.put('torso', tube((-0.27, height, -0.24), (0.27, height, -0.24), 0.085, 0.085, 7), color, team)
    for s in (-0.14, 0.14):
        f.put('torso', tube((s - 0.018, height, -0.24), (s + 0.018, height, -0.24), 0.091, 0.091, 7, caps=False), LEATHER)


def cooking_pot(f, color=(0.62, 0.34, 0.20)):
    f.put('hips', ball((-0.225, 0.93, -0.06), 0.085, 0.090, 0.085, 7, 4), color)
    f.put('hips', tube((-0.225, 1.00, -0.06), (-0.225, 1.035, -0.06), 0.045, 0.058, 7), color)


def waterskin(f):
    f.put('hips', ball((0.205, 0.92, -0.02), 0.055, 0.105, 0.065, 6, 4), HIDE)


# --- Tools and weapons

def staff(f, length=1.75, hook=False):
    """Walking staff, its foot on the ground"""
    x, y, z = HAND_R
    f.hold('foreR', tube((x - 0.01, 0.42, z + 0.06), (x, length, z - 0.03), 0.020, 0.017, 6), WOOD)
    if hook:
        f.hold('foreR', tube((x, length, z - 0.03), (x, length + 0.05, z + 0.08), 0.018, 0.015, 5), WOOD)


def _handled(f, length, lean=(16, -90, 10)):
    at = _in_right_hand(lean)
    f.hold('foreR', tube((0, -0.34, 0), (0, length, 0), 0.020, 0.020, 6), WOOD, at=at)
    return at


def hoe(f, blade=STONE, length=0.52):
    """Blade set at an angle to the handle"""
    at = _handled(f, length)
    f.hold('foreR', moved(plate([(-0.075, -0.24), (0.075, -0.24), (0.055, 0.02), (-0.055, 0.02)], 0.022),
                          multiply(translation((0.05, length, 0)), rotation(0, 90, 24))), blade, at=at)


def pickaxe(f, metal=BRONZE, length=0.52):
    at = _handled(f, length)
    f.hold('foreR', tube((0, length, 0), (0.27, length - 0.07, 0), 0.034, 0.006, 5), metal, at=at)
    f.hold('foreR', tube((0, length, 0), (-0.21, length - 0.04, 0), 0.034, 0.012, 5), metal, at=at)


def digging_stick(f):
    """Coa: a pole with a flattened, fire-hardened blade at the foot"""
    x, y, z = HAND_R
    f.hold('foreR', tube((x, 0.56, z + 0.07), (x, 1.55, z - 0.02), 0.020, 0.018, 6), WOOD)
    f.hold('foreR', moved(plate([(-0.02, -0.20), (0.05, -0.12), (0.055, 0.03), (-0.02, 0.06)], 0.024), translation((x, 0.60, z + 0.07))), DARK_WOOD)


def spear(f, point_color=STONE, length=0.92):
    at = _in_right_hand((5, 0, 4))
    f.hold('foreR', tube((0, -0.62, 0), (0, length, 0), 0.019, 0.017, 6), WOOD, at=at)
    f.hold('foreR', plate([(-0.016, -0.04), (0.016, -0.04), (0.060, 0.07), (0.0, 0.27), (-0.060, 0.07)], 0.022), point_color, at=multiply(at, translation((0, length, 0))))


# Upper half of each bow as (height, forward), from grip to tip
SELF_BOW = [(0, 0.10), (0.28, 0.07), (0.50, -0.01), (0.64, -0.12)]
LONG_BOW = [(0, 0.09), (0.36, 0.06), (0.64, -0.01), (0.82, -0.11)]
RECURVE_BOW = [(0, 0.04), (0.16, 0.12), (0.38, 0.05), (0.50, -0.09), (0.60, -0.07)]
ANGULAR_BOW = [(0, 0.13), (0.30, 0.02), (0.58, -0.10)]


def bow(f, shape=SELF_BOW, color=WOOD):
    at = multiply(translation(add(HAND_L, (0, 0, 0.03))), rotation(0, 62, -12))  # turned to be seen from the front
    for s in (1, -1):
        for (y0, z0), (y1, z1) in zip(shape, shape[1:]):
            f.hold('foreL', tube((0, s * y0, z0 - shape[0][1]), (0, s * y1, z1 - shape[0][1]), 0.022, 0.016, 5, caps=False), color, at=at)
    tip_y, tip_z = shape[-1]
    f.hold('foreL', tube((0, -tip_y, tip_z - shape[0][1]), (0, tip_y, tip_z - shape[0][1]), 0.006, 0.006, 3), (0.90, 0.86, 0.74), at=at)


def arrow(f):
    at = _in_right_hand((78, 0, 0))
    f.hold('foreR', tube((0, -0.30, 0), (0, 0.42, 0), 0.009, 0.009, 4), (0.82, 0.70, 0.48), at=at)
    f.hold('foreR', tube((0, 0.42, 0), (0, 0.49, 0), 0.020, 0.0, 4), STONE, at=at)
    f.hold('foreR', box((0, -0.25, 0), 0.055, 0.09, 0.008), WHITE, NATION1, at=at)


def quiver(f, color=LEATHER):
    at = multiply(translation((-0.06, 1.24, -0.155)), rotation(0, 0, 24))
    f.put('torso', moved(tube((0, -0.24, 0), (0, 0.24, 0), 0.050, 0.066, 6), at), color)
    for x, z in ((-0.025, 0.01), (0.025, 0.015), (0.0, -0.025)):
        f.put('torso', moved(box((x, 0.29, z), 0.030, 0.13, 0.012), at), WHITE, NATION1)


def atlatl(f):
    """Spear-thrower with a dart laid along it, and spare darts in the other hand"""
    at = _in_right_hand((66, 0, 0))
    f.hold('foreR', tube((0, -0.42, -0.02), (0, 0.10, -0.02), 0.022, 0.020, 5), DARK_WOOD, at=at)
    f.hold('foreR', tube((0, -0.40, 0.025), (0, 0.95, 0.025), 0.011, 0.011, 4), (0.82, 0.70, 0.48), at=at)
    f.hold('foreR', tube((0, 0.95, 0.025), (0, 1.05, 0.025), 0.026, 0.0, 4), BLACK, at=at)
    for x in (-0.03, 0.0, 0.03):
        f.hold('foreL', tube((HAND_L[0] + x, 0.52, HAND_L[2]), (HAND_L[0] + x * 2, 1.65, HAND_L[2]), 0.010, 0.010, 4), (0.82, 0.70, 0.48))


def sling(f):
    x, y, z = HAND_R
    for dx in (-0.012, 0.012):
        f.hold('foreR', tube((x + dx, y, z), (x + dx * 2, y - 0.40, z + 0.04), 0.007, 0.007, 3), (0.86, 0.78, 0.60))
    f.hold('foreR', ball((x, y - 0.43, z + 0.04), 0.050, 0.038, 0.050, 6, 3), LEATHER)
    f.put('hips', ball((0.20, 0.93, 0.03), 0.085, 0.10, 0.075, 6, 4), HIDE)
