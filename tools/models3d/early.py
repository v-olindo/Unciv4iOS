"""
The ten units everybody sees first, made to be told apart on a phone: what each carries is large, and each role has an outline, cloth and group of its own.
Gear that the roles in units.py and classical.py put over the dress of a culture. Notes on the real things: docs/ios-port/Unit-models.md.

People of a group differ by more than a hat here: [outfits.CURRENT] says who is being drawn (0, 1, 2). From afar without Blender (level 0) all look like the first.
"""
from math import cos, pi, sin
import armour
import geometry
import kit
import outfits
import ships
from figure import NATION1, NATION2, PLAIN
from geometry import Fur, Leather, Metal, add, ball, box, lerp, moved, multiply, plate, point, ring_points, rotation, scale, skin, translation, tube

# Where the three of a family on the move stand, and the two of a working party
FAMILY = [(0.06, 0, 0.30), (-0.36, 0, -0.08), (0.38, 0, -0.16)]
PARTY = [(-0.25, 0, 0.16), (0.27, 0, -0.12)]

WICKER, ROPE, BRASS = Leather((0.74, 0.55, 0.30)), (0.84, 0.72, 0.48), Metal((0.86, 0.64, 0.30))
CLAY, SACK, TIMBER = (0.74, 0.38, 0.22), (0.80, 0.68, 0.46), Leather((0.66, 0.46, 0.26))


def who(): return outfits.CURRENT if geometry.LEVEL else 0


def _rope(f, bone, points, r=0.010, color=ROPE):
    for a, b in zip(points, points[1:]): f.put(bone, tube(a, b, r, r, 5, caps=False), color)


def _basket(f, bone, at, r, high, color=WICKER, load=SACK, load_team=PLAIN, rows=5):
    """Woven in rings, wider at the top, heaped with whatever is in it"""
    x, y, z = at
    for i in range(rows):
        a, b = i / rows, (i + 1) / rows
        ra, rb = r * (0.70 + 0.30 * a), r * (0.70 + 0.30 * b)
        bulge = 1.07 if i % 2 else 1.0
        f.put(bone, tube((x, y + high * a, z), (x, y + high * b, z), ra * bulge, rb * bulge, 9, caps=i == 0), scale(color, 1.08 if i % 2 else 0.80))
    f.put(bone, tube((x, y + high * 0.98, z), (x, y + high * 1.10, z), r * 1.10, r * 1.06, 9), scale(color, 0.66))
    for i in range(4):
        a = i * 1.7 + 0.4
        f.put(bone, ball((x + r * 0.42 * cos(a), y + high * 1.10, z + r * 0.42 * sin(a)), r * 0.52, r * 0.42, r * 0.50, 7, 4), scale(load, (1.0, 0.84, 1.1, 0.92)[i]), load_team if i % 2 else PLAIN)


def _turned(rows, sides=16, center=(0, 0)):
    """Smooth round body. [rows]: (height, half width, half depth) upwards"""
    cx, cz = center
    n = geometry.finer(sides)
    rings = [[(cx + a * sin(2 * pi * i / n), y, cz + b * cos(2 * pi * i / n)) for i in range(n)] for y, a, b in rows]
    return geometry.smooth(skin(rings, caps=False))


def _jar(f, bone, at, r, color=CLAY):
    x, y, z = at
    rows = [(0.0, 0.35), (0.35, 0.90), (0.95, 1.0), (1.55, 0.80), (1.90, 0.42), (2.10, 0.40), (2.25, 0.56)]
    for (h0, w0), (h1, w1) in zip(rows, rows[1:]): f.put(bone, tube((x, y + h0 * r, z), (x, y + h1 * r, z), w0 * r, w1 * r, 9, caps=h0 == 0), color)
    f.put(bone, tube((x, y + 1.02 * r, z), (x, y + 1.20 * r, z), r * 1.03, r * 0.98, 9, caps=False), (0.20, 0.12, 0.09))


# --- Settlers: a family that carries its household

def long_dress(f, color, team=PLAIN, trim=NATION2):
    """Ankle-length, belted, in folds; the outline that says this is not a soldier"""
    def rings(rows, n=36): return [[((r * (1 + d * cos(9 * a + 0.8 * sin(2 * a)))) * sin(a), y, 0.006 + (r * (1 + d * cos(9 * a + 0.8 * sin(2 * a)))) * 0.88 * cos(a)) for a in (2 * pi * i / n for i in range(n))] for y, r, d in rows]
    f.put('hips', geometry.smooth(skin(rings([(0.26, 0.300, 0.085), (0.45, 0.290, 0.080), (0.62, 0.285, 0.060), (0.80, 0.262, 0.045), (0.95, 0.215, 0.030), (1.05, 0.190, 0.010)]), caps=False)), color, team)
    f.put('hips', geometry.smooth(skin(rings([(0.17, 0.312, 0.085), (0.26, 0.303, 0.085)]), caps=False)), kit.WHITE, trim)
    f.put('hips', _turned([(1.005, 0.200, 0.168), (1.035, 0.206, 0.174), (1.070, 0.196, 0.164)]), kit.WHITE, trim)


def head_cloth(f, color=kit.WHITE, team=NATION1):
    """Over the hair and down to the shoulders"""
    f.put('head', ball((0, 1.690, -0.026), 0.114, 0.112, 0.124, 12, 7), color, team)
    f.put('head', geometry.smooth(skin([[((0.108 + 0.050 * k) * sin(a), 1.70 - 0.24 * k, -0.030 - 0.020 * k + (0.118 - 0.020 * k) * cos(a)) for a in (pi - 1.9 + 3.8 * i / 14 for i in range(15))] for k in (1, 0.66, 0.33, 0)], close=False, caps=False)), color, team)


def basket_on_head(f):
    f.put('head', tube((0, 1.775, -0.01), (0, 1.815, -0.01), 0.075, 0.085, 9), ROPE)
    _basket(f, 'head', (0, 1.81, -0.01), 0.185, 0.17, load=SACK, load_team=NATION2)


def shoulder_yoke(f):
    """A pole across the shoulders with a load at either end"""
    y, z = 1.535, -0.075
    half = 0.56
    for s in (-1, 1):
        f.put('torso', tube((0, y, z), (s * half, y - 0.045, z), 0.022, 0.017, 7), kit.WOOD)
        x = s * (half - 0.04)
        for dx, dz in ((-0.09, 0), (0.09, 0), (0, 0.09), (0, -0.09)): _rope(f, 'torso', [(x, y - 0.03, z), (x + dx, 1.04, z + dz)], 0.007)
    _basket(f, 'torso', (-half + 0.04, 0.80, z), 0.150, 0.24)
    _jar(f, 'torso', (half - 0.04, 0.78, z), 0.125)


def pack_frame(f):
    """Two uprights and boards with a rolled tent, a sack and a pot lashed on, higher than the head"""
    z = -0.235
    for s in (-1, 1): f.put('torso', tube((s * 0.13, 0.94, z + 0.05), (s * 0.155, 1.74, z), 0.017, 0.015, 6), kit.WOOD)
    for y in (1.02, 1.30, 1.70): f.put('torso', box((0, y, z + 0.02), 0.34, 0.035, 0.022), kit.WOOD)
    f.put('torso', ball((0, 1.16, z - 0.075), 0.175, 0.165, 0.110, 10, 6), SACK)
    f.put('torso', tube((-0.29, 1.43, z - 0.07), (0.29, 1.43, z - 0.07), 0.100, 0.100, 10), kit.WHITE, NATION1)
    f.put('torso', tube((-0.24, 1.60, z - 0.05), (0.24, 1.60, z - 0.05), 0.078, 0.078, 10), Leather((0.62, 0.44, 0.26)))
    for s in (-0.15, 0.15):
        f.put('torso', tube((s - 0.012, 1.43, z - 0.07), (s + 0.012, 1.43, z - 0.07), 0.107, 0.107, 10, caps=False), kit.LEATHER)
        f.put('torso', tube((s - 0.012, 1.60, z - 0.05), (s + 0.012, 1.60, z - 0.05), 0.085, 0.085, 10, caps=False), kit.LEATHER)
    _jar(f, 'torso', (-0.235, 0.98, z - 0.02), 0.075, Metal((0.66, 0.40, 0.24)))
    for s in (-1, 1): f.put('torso', box((s * 0.115, 1.36, 0.128), 0.036, 0.26, 0.018), kit.LEATHER)


# What the women of each culture wear on the way: the skirt, whether they cover their hair, whether they need a bodice over what the culture's dress leaves bare, and how they carry
WOMEN = {
    '': ((0.66, 0.44, 0.27), True, False, 'head'), '-Egypt': ((0.94, 0.90, 0.80), False, True, 'head'), '-EastAsia': ((0.42, 0.50, 0.56), False, False, 'back'),
    '-Mediterranean': ((0.72, 0.42, 0.28), True, False, 'head'), '-Mesoamerica': ((0.80, 0.34, 0.26), False, True, 'back'), '-SubSaharan': ((0.84, 0.56, 0.22), True, True, 'head'),
    '-NorthEurope': ((0.40, 0.46, 0.34), True, False, 'back'), '-NearEast': ((0.56, 0.26, 0.24), True, False, 'head'), '-Steppe': ((0.60, 0.26, 0.20), False, False, 'back'),
    '-SouthAsia': ((0.86, 0.48, 0.20), True, True, 'head'), '-Andes': ((0.34, 0.22, 0.20), False, False, 'back'), '-EastEurope': ((0.66, 0.22, 0.20), True, False, 'back'),
    '-Oceania': ((0.82, 0.68, 0.46), False, True, 'back'), '-America': ((0.50, 0.42, 0.50), True, False, 'back'), '-NorthAmerica': ((0.78, 0.60, 0.40), False, True, 'back'),
}
# Where it is hot nobody works in a leather apron or scouts in a hide
WARM = ('-Egypt', '-SubSaharan', '-SouthAsia', '-Oceania', '-Mesoamerica')


def woman(f, culture):
    skirt, is_covered, has_bodice, load = WOMEN[culture]
    if has_bodice: kit.tunic(f, skirt, 0.24)
    long_dress(f, skirt)
    if is_covered: head_cloth(f)
    if load == 'head': basket_on_head(f)
    else: kit.back_basket(f)


# --- Workers: two at it, sleeves up, with tools one can name

def apron(f, color=Leather((0.40, 0.23, 0.12))):
    """Hide from the chest to the knees, wrapped a little round the hips"""
    def bent(rows, out): return [[(w * k, y, out + d * (1 - 0.9 * k * k)) for k in (-1, -0.6, -0.2, 0.2, 0.6, 1)] for y, w, d in rows]
    f.put('hips', _front(skin(bent([(0.56, 0.185, 0.135), (0.80, 0.175, 0.118), (1.05, 0.150, 0.085)], 0.118), close=False, caps=False)), color)
    f.put('torso', _front(skin(bent([(1.06, 0.140, 0.080), (1.22, 0.115, 0.078), (1.36, 0.080, 0.060)], 0.118), close=False, caps=False)), color)
    for s in (-1, 1): f.put('torso', box((s * 0.078, 1.42, 0.118), 0.026, 0.13, 0.016), color)
    f.put('hips', _turned([(1.015, 0.205, 0.178), (1.045, 0.208, 0.181)]), ROPE)


def log_on_shoulder(f):
    """A trimmed trunk over the left shoulder, pale where it was cut"""
    a, b = (0.19, 1.60, -0.46), (0.17, 1.60, 0.54)
    f.put('torso', tube(a, b, 0.078, 0.070, 10, caps=False), Leather((0.46, 0.32, 0.19)))
    for end, out, r in ((a, -0.012, 0.079), (b, 0.012, 0.071)):
        f.put('torso', tube((end[0], end[1], end[2] - out), (end[0], end[1], end[2] + out), r, r, 10), Leather((0.90, 0.74, 0.48)))
    for z, side in ((-0.24, 1), (0.30, -1)): f.put('torso', tube((0.185, 1.64, z), (0.185 + 0.06 * side, 1.73, z + 0.02), 0.022, 0.016, 6), Leather((0.52, 0.37, 0.22)))


def spade(f, metal=armour.STEEL):
    """Ash shaft, wooden blade with an iron shoe; carried upright"""
    at = kit._in_right_hand((7, -20, 6))
    f.hold('foreR', tube((0, -0.27, 0), (0, 0.62, 0), 0.023, 0.020, 8), TIMBER, at=at)
    f.hold('foreR', tube((-0.075, -0.27, 0), (0.075, -0.27, 0), 0.022, 0.022, 8), TIMBER, at=at)
    f.hold('foreR', moved(plate([(-0.085, 0.0), (0.085, 0.0), (0.105, 0.22), (0.060, 0.33), (-0.060, 0.33), (-0.105, 0.22)], 0.022, 0.012), translation((0, 0.58, 0))), TIMBER, at=at)
    f.hold('foreR', moved(plate([(-0.107, 0.21), (0.107, 0.21), (0.064, 0.35), (-0.064, 0.35)], 0.032, 0.008), translation((0, 0.58, 0))), metal, at=at)


def tool_belt(f):
    f.put('hips', box((-0.185, 0.93, 0.06), 0.055, 0.13, 0.09), kit.LEATHER)
    f.put('hips', tube((-0.185, 0.96, 0.08), (-0.185, 1.10, 0.09), 0.013, 0.013, 6), TIMBER)
    f.put('hips', box((-0.185, 1.11, 0.09), 0.030, 0.038, 0.095), armour.DARK_STEEL)
    f.put('hips', ball((0.190, 0.94, 0.03), 0.060, 0.080, 0.060, 8, 5), ROPE)


class for_work:
    """Meanwhile nobody puts on the cloak or shoulder cloth of his culture"""
    def __enter__(self):
        self.kept = [(name, getattr(kit, name)) for name in ('cloak', 'shoulder_wrap')]
        for name, _ in self.kept: setattr(kit, name, lambda *a, **k: None)

    def __exit__(self, *_):
        for name, was in self.kept: setattr(kit, name, was)


def kerchief(f):
    """Knotted round the neck, a corner down the back; and a broad sash with its ends hanging"""
    f.put('torso', _turned([(1.420, 0.150, 0.128), (1.455, 0.140, 0.120), (1.490, 0.104, 0.098), (1.505, 0.086, 0.084)]), kit.WHITE, NATION1)
    f.put('torso', _front(skin([[(-0.13, 1.44, -0.135), (0.13, 1.44, -0.135)], [(-0.01, 1.24, -0.160), (0.01, 1.24, -0.160)]], close=False, caps=False), -1), kit.WHITE, NATION1)
    f.put('torso', ball((0.03, 1.435, 0.125), 0.030, 0.026, 0.022, 7, 5), kit.WHITE, NATION1)
    for s in (-1, 1): f.put('torso', moved(plate([(-0.014, 0), (0.014, 0), (0.030, -0.13), (-0.022, -0.12)], 0.010), multiply(translation((0.03 + s * 0.016, 1.430, 0.138)), rotation(-8, 0, s * 20))), kit.WHITE, NATION1)
    f.put('hips', _turned([(0.985, 0.204, 0.178), (1.010, 0.212, 0.186), (1.060, 0.208, 0.182), (1.085, 0.194, 0.168)]), kit.WHITE, NATION1)
    for i, turn in enumerate((6, -8)): f.put('hips', moved(plate([(-0.028, 0), (0.028, 0), (0.042, -0.25), (-0.034, -0.25 - 0.03 * i)], 0.012), multiply(translation((0.150 + 0.035 * i, 1.02, 0.145 - 0.030 * i)), rotation(-8, 40, turn))), kit.WHITE, NATION2 if i else NATION1)


def earth_basket(f):
    """What was dug, on the back"""
    _basket(f, 'torso', (0, 1.00, -0.275), 0.185, 0.36, load=(0.42, 0.28, 0.18), rows=6)
    for s in (-1, 1): f.put('torso', box((s * 0.115, 1.34, 0.130), 0.034, 0.26, 0.018), kit.LEATHER)


# --- Scouts: hooded, in the colours of the land, with what one needs to live off it

def scout_cape(f, color=Leather((0.76, 0.56, 0.33))):
    """A deer's hide round the shoulders, longer behind, with its pale spots"""
    def rings(rows, n=30):
        out = []
        for y, r, drop in rows:
            row = []
            for i in range(n):
                a = 2 * pi * i / n
                back = 0.5 - 0.5 * cos(a)
                k = r * (1 + 0.045 * cos(8 * a) * min(1, drop * 6))
                row.append((k * sin(a), y - drop * (0.55 + 1.05 * back) - 0.014 * cos(5 * a) * (drop > 0.2), -0.014 + k * 0.80 * cos(a)))
            out.append(row)
        return out
    f.put('torso', geometry.smooth(skin(rings([(1.44, 0.272, 0.25), (1.44, 0.268, 0.18), (1.44, 0.250, 0.08), (1.46, 0.196, 0.02), (1.49, 0.112, 0.0)]), caps=False)), color)
    for i in range(9):
        a, y = pi + (i - 4) * 0.33, 1.28 - 0.07 * (i % 3)
        f.put('torso', ball((0.262 * sin(a), y, -0.014 + 0.212 * cos(a)), 0.016, 0.016, 0.012, 6, 4), Leather((0.92, 0.84, 0.66)))


def long_cape(f, color=Leather((0.62, 0.45, 0.27))):
    """To the calves behind and open in front, weathered, the nation's colour along its hem"""
    def rings(rows, n=34):
        out = []
        for y, r, drop in rows:
            row = []
            for i in range(n):
                a = 0.42 + (2 * pi - 0.84) * i / (n - 1)
                back = (0.5 - 0.5 * cos(a)) ** 0.7
                k = r * (1 + 0.055 * cos(11 * a) * min(1, drop * 3))
                row.append((k * sin(a), y - drop * (0.50 + 0.62 * back), -0.014 + k * 0.82 * cos(a)))
            out.append(row)
        return out
    rows = rings([(1.46, 0.325, 0.88), (1.46, 0.318, 0.62), (1.46, 0.296, 0.34), (1.45, 0.276, 0.16), (1.46, 0.246, 0.07), (1.47, 0.190, 0.02), (1.49, 0.112, 0.0)])
    f.put('torso', geometry.smooth(skin(rows, close=False, caps=False)), color)
    f.put('torso', geometry.smooth(skin([[(-p[0] * 0.97, p[1], -0.014 + (p[2] + 0.014) * 0.97) for p in row] for row in rows[:5]], close=False, caps=False)), scale(color, 0.62))
    low, high = ([(p[0] * 1.02, p[1] + d, -0.014 + (p[2] + 0.014) * 1.02) for p in rows[0]] for d in (-0.012, 0.055))
    f.put('torso', geometry.smooth(skin([low, high], close=False, caps=False)), kit.WHITE, NATION1)


def hide_mantle(f, color=Leather((0.80, 0.60, 0.36))):
    """Where it is hot: a light spotted skin over one shoulder and tied at the other hip"""
    rows = []
    for k in range(6):
        t = k / 5
        rows.append([((0.232 + 0.024 * t) * sin(a), 1.47 - 0.52 * t - 0.085 * sin(a) - 0.03 * (k == 5) * cos(5 * a), (0.176 + 0.020 * t) * cos(a)) for a in (2 * pi * i / 26 for i in range(26))])
    f.put('torso', geometry.smooth(skin(rows[::-1], caps=False)), color)
    for i in range(16):
        a, t = i * 2.4, 0.18 + 0.72 * ((i * 0.618) % 1)
        f.put('torso', ball(((0.236 + 0.024 * t) * sin(a), 1.47 - 0.52 * t - 0.085 * sin(a), (0.180 + 0.020 * t) * cos(a)), 0.024, 0.020, 0.020, 6, 4), Leather((0.34, 0.20, 0.12)))


def cape_hood(f, color=(0.60, 0.43, 0.26)): armour.wool_hood(f, Leather(color))


def scout_scarf(f):
    f.put('torso', tube((0, 1.430, 0.002), (0, 1.520, 0.0), 0.155, 0.098, 12, 0.88, caps=False), kit.WHITE, NATION1)
    f.put('torso', moved(box((0, 0, 0), 0.085, 0.30, 0.020), multiply(translation((0.085, 1.28, 0.205)), rotation(-3, 0, 7))), kit.WHITE, NATION1)


def satchel(f):
    f.put('hips', box((0.235, 0.90, -0.02), 0.085, 0.17, 0.20), Leather((0.58, 0.40, 0.23)))
    f.put('hips', box((0.262, 0.935, -0.02), 0.045, 0.10, 0.21), Leather((0.44, 0.29, 0.16)))
    f.put('hips', ball((0.290, 0.895, -0.02), 0.012, 0.014, 0.014, 6, 4), BRASS)


def hare(f):
    """Today's dinner, hanging from the belt"""
    fur = Fur((0.56, 0.42, 0.28))
    f.put('hips', ball((-0.205, 0.80, 0.05), 0.050, 0.125, 0.055, 8, 5), fur)
    f.put('hips', ball((-0.205, 0.655, 0.07), 0.034, 0.050, 0.038, 7, 5), fur)
    for dx in (-0.014, 0.014): f.put('hips', tube((-0.205 + dx, 0.63, 0.07), (-0.205 + dx * 2, 0.54, 0.06), 0.013, 0.008, 5), fur)


# --- Warriors: hide, paint and heavy things

def pelt(f, color=Fur((0.47, 0.44, 0.41)), pale=Fur((0.84, 0.79, 0.70))):
    """A wolf's or bear's skin over both shoulders and down the back, paws in front"""
    for s in (-1, 1):
        f.put('torso', ball((s * 0.150, 1.455, -0.012), 0.125, 0.078, 0.135, 10, 6), color)
        f.put('torso', tube((s * 0.120, 1.44, 0.118), (s * 0.055, 1.20, 0.165), 0.046, 0.030, 8), color)
        f.put('torso', ball((s * 0.050, 1.180, 0.172), 0.036, 0.042, 0.028, 7, 5), pale)
    f.put('torso', ball((0, 1.24, -0.140), 0.225, 0.290, 0.070, 11, 7), color)
    f.put('torso', ball((0, 0.965, -0.165), 0.130, 0.130, 0.050, 9, 6), scale(color, 0.85))
    f.put('torso', tube((0, 0.90, -0.17), (0.02, 0.56, -0.21), 0.034, 0.020, 7), pale)


def hide_skirt(f, color=Leather((0.72, 0.52, 0.32))):
    """Strips of hide over each other, and a length of the nation's cloth drawn through the belt"""
    f.put('hips', tube((0, 1.03, 0), (0, 0.66, 0.008), 0.160, 0.222, 11, 0.84, caps=False), scale(color, 0.72))
    for row, (top, low, count) in enumerate(((1.03, 0.72, 13), (1.03, 0.62, 11))):
        for i in range(count):
            a = 2 * pi * (i + 0.5 * row) / count
            r0, r1 = 0.166 + 0.006 * (1 - row), 0.232 - 0.004 * row
            p, q = (r0 * sin(a), top, r0 * 0.84 * cos(a)), (r1 * sin(a), low - 0.03 * ((i * 7) % 3), 0.008 + r1 * 0.84 * cos(a))
            f.put('hips', tube(p, q, 0.030, 0.046, 5, 0.36), scale(color, (0.90, 1.12, 1.0)[(i + row) % 3]))


def nation_cloth(f):
    for side in (1, -1):
        rows = [[(0.085 * k * (1 + 0.25 * t), 1.03 - 0.50 * t, side * (0.172 + 0.090 * t + 0.012 * cos(6 * k))) for k in (-1, -0.5, 0, 0.5, 1)] for t in (1.0, 0.94, 0.6, 0.3, 0.0)]
        f.put('hips', _front(skin(rows[1:], close=False, caps=False), side), kit.WHITE, NATION1)
        f.put('hips', _front(skin(rows[:2], close=False, caps=False), side), kit.WHITE, NATION2)


def war_paint(f, team=NATION2):
    """Broad stripes on the chest and arms, wide enough to be seen"""
    for s in (-1, 1):
        f.put('arm' + ('R' if s < 0 else 'L'), tube((s * 0.226, 1.30, 0), (s * 0.231, 1.245, 0), 0.0605, 0.0580, 10, caps=False), kit.WHITE, team)


def big_axe(f, metal=kit.STONE, double=False):
    """A head as long as a hand, bound into a knee of wood"""
    at = kit._in_right_hand((8, -90, 8))
    f.hold('foreR', tube((0, -0.30, 0), (0, 0.50, 0), 0.0195, 0.0225, 8), TIMBER, at=at)
    def head(s): return [(s * 0.02, -0.045), (s * 0.115, -0.065), (s * 0.205, -0.118), (s * 0.232, 0.0), (s * 0.205, 0.108), (s * 0.115, 0.058), (s * 0.02, 0.045)][::s]
    for s in ((1, -1) if double else (1,)): f.hold('foreR', moved(plate(head(s), 0.034, 0.012), translation((0, 0.42, 0))), metal, at=at)
    if not double: f.hold('foreR', box((-0.045, 0.42, 0), 0.08, 0.070, 0.042), metal, at=at)
    for y in (0.345, 0.375, 0.465): f.hold('foreR', tube((0, y, 0), (0, y + 0.020, 0), 0.032, 0.032, 8), ROPE, at=at)
    for i in range(5): f.hold('foreR', tube((0, -0.10 + 0.034 * i, 0), (0, -0.078 + 0.034 * i, 0), 0.0250, 0.0250, 8, caps=False), kit.LEATHER, at=at)


def big_club(f, head=kit.STONE):
    """A root with stones set into its head"""
    at = kit._in_right_hand((10, 0, 10))
    f.hold('foreR', tube((0, -0.20, 0), (0, 0.24, 0), 0.0200, 0.0300, 8), TIMBER, at=at)
    f.hold('foreR', tube((0, 0.24, 0), (0, 0.50, 0), 0.0300, 0.0760, 9), TIMBER, at=at)
    f.hold('foreR', ball((0, 0.52, 0), 0.082, 0.070, 0.082, 10, 6), TIMBER, at=at)
    for i in range(9):
        a, y = i * 2.4, 0.36 + 0.022 * i
        r = 0.050 + 0.030 * (y - 0.34) / 0.18
        f.hold('foreR', ball((r * cos(a), y, r * sin(a)), 0.024, 0.024, 0.024, 6, 4), head, at=at)
    for i in range(4): f.hold('foreR', tube((0, -0.10 + 0.036 * i, 0), (0, -0.076 + 0.036 * i, 0), 0.0265, 0.0265, 8, caps=False), kit.LEATHER, at=at)


def hide_shield(f, radius=0.345):
    """Raw hide laced into a hoop, with a painted sign: a ring and four rays"""
    at = kit._on_left_arm(0.0)
    f.hold('foreL', plate(ring_points(radius, radius, 20), 0.020, 0.045), scale(kit.WHITE, 0.88), NATION1, at=at)
    f.back_of(lambda: f.hold('foreL', moved(plate(ring_points(radius * 0.97, radius * 0.97, 20), 0.012), translation((0, 0, -0.016))), Leather((0.62, 0.45, 0.28)), at=at))
    for i in range(20):
        a, b = 2 * pi * i / 20, 2 * pi * (i + 1) / 20
        f.hold('foreL', tube((radius * cos(a), radius * sin(a), 0.004), (radius * cos(b), radius * sin(b), 0.004), 0.019, 0.019, 6, caps=False), Leather((0.50, 0.34, 0.19)), at=at)
        if i % 2 == 0: f.hold('foreL', moved(box((radius * 0.94, 0, 0.018), 0.060, 0.014, 0.014), rotation(0, 0, 18 * i)), ROPE, at=at)
    for i in range(4):
        ray = [(radius * 0.30, -0.030), (radius * 0.80, -0.052), (radius * 0.80, 0.052), (radius * 0.30, 0.030)]
        f.hold('foreL', moved(plate(ray, 0.010), multiply(rotation(0, 0, 90 * i + 45), translation((0, 0, 0.040)))), scale(kit.WHITE, 0.94), NATION2, at=at)
    f.hold('foreL', moved(plate(ring_points(radius * 0.30, radius * 0.30, 14), 0.020, 0.030), translation((0, 0, 0.045))), scale(kit.WHITE, 0.94), NATION2, at=at)
    f.hold('foreL', ball((0, 0, 0.082), 0.040, 0.040, 0.026, 9, 5), kit.STONE, at=at)


# --- Archers

def _curve(rows):
    """A smooth line through the points, four steps to each"""
    def beyond(a, b): return tuple(2 * p - q for p, q in zip(a, b))
    ends, out = [beyond(rows[0], rows[1]), *rows, beyond(rows[-1], rows[-2])], []
    for a, b, c, d in zip(ends, ends[1:], ends[2:], ends[3:]):
        for t in (0, 0.25, 0.5, 0.75): out.append(tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (3 * q - p - 3 * r + s) * t ** 3) for p, q, r, s in zip(a, b, c, d)))
    return out + [rows[-1]]


def war_bow(f, shape, color=kit.WOOD):
    """As the bow of the culture, with limbs thick enough to be seen and horn tips"""
    at = multiply(translation(add(kit.HAND_L, (0, 0, 0.03))), rotation(0, 62, -12))
    z = shape[0][1]
    grown = [(y * 1.10, (d - z) * 1.20) for y, d in shape]
    half = _curve([(0, y, d) for y, d in grown])
    for s in (1, -1):
        for i, (a, b) in enumerate(zip(half, half[1:])):
            k, n = i / len(half), (i + 1) / len(half)
            f.hold('foreL', tube((0, s * a[1], a[2]), (0, s * b[1], b[2]), 0.0245 - 0.011 * k, 0.0245 - 0.011 * n, 7, caps=False), color, at=at)
        f.hold('foreL', ball((0, s * half[-1][1], half[-1][2]), 0.015, 0.030, 0.015, 7, 4), Leather((0.92, 0.86, 0.70)), at=at)
    f.hold('foreL', tube((0, -0.07, 0), (0, 0.07, 0), 0.029, 0.029, 9), kit.WHITE, NATION2, at=at)
    f.hold('foreL', tube((0, -half[-1][1], half[-1][2]), (0, half[-1][1], half[-1][2]), 0.0055, 0.0055, 4), (0.94, 0.90, 0.78), at=at)


def war_arrow(f, tip=kit.STONE):
    at = kit._in_right_hand((78, 0, 0))
    f.hold('foreR', tube((0, -0.38, 0), (0, 0.38, 0), 0.0095, 0.0095, 6), Leather((0.84, 0.70, 0.46)), at=at)
    f.hold('foreR', plate([(-0.024, 0.36), (0.024, 0.36), (0.0, 0.47)], 0.014), tip, at=at)
    for turn in (0, 60, 120): f.hold('foreR', moved(box((0, -0.31, 0), 0.075, 0.120, 0.005), rotation(0, turn, 0)), scale(kit.WHITE, 0.95), NATION2, at=at)


def full_quiver(f, color=Leather((0.52, 0.30, 0.16))):
    """On the back, its fletchings standing above the shoulder where the player sees them"""
    at = multiply(translation((-0.085, 1.30, -0.205)), rotation(8, 0, 22))
    f.put('torso', moved(tube((0, -0.30, 0), (0, 0.22, 0), 0.056, 0.082, 11), at), color)
    for y, r in ((-0.27, 0.062), (-0.02, 0.077), (0.19, 0.088)): f.put('torso', moved(tube((0, y, 0), (0, y + 0.030, 0), r, r, 11, caps=False), at), kit.WHITE, NATION1)
    for i in range(8):
        a = 2 * pi * i / 8 if i else 0
        x, z = (0.050 * cos(a), 0.050 * sin(a)) if i else (0, 0)
        top = 0.40 + 0.022 * (i % 3)
        f.put('torso', moved(tube((x, 0.18, z), (x * 1.35, top, z * 1.35), 0.0070, 0.0070, 5), at), Leather((0.84, 0.70, 0.46)))
        for turn in (0, 90): f.put('torso', moved(moved(box((0, 0, 0), 0.056, 0.100, 0.005), rotation(0, turn + 25 * i, 0)), multiply(at, translation((x * 1.33, top - 0.045, z * 1.33)))), scale(kit.WHITE, 0.96), NATION2 if i % 3 else PLAIN)
    f.put('torso', moved(box((0, 0, 0), 0.040, 0.52, 0.018), multiply(translation((0.0, 1.25, 0.168)), rotation(-3, 0, -42))), color)


def bracers(f, color=kit.LEATHER):
    for side, s in (('R', -1), ('L', 1)):
        f.put('fore' + side, tube((s * 0.243, 1.07, 0.002), (s * 0.249, 0.925, 0.008), 0.056, 0.043, 10, caps=False), color)
        for y in (1.04, 0.99, 0.945): f.put('fore' + side, tube((s * 0.246, y, 0.005), (s * 0.246, y - 0.011, 0.005), 0.0565 - (1.04 - y) * 0.09, 0.0560 - (1.04 - y) * 0.09, 10, caps=False), scale(color, 0.55))


# --- Spearmen and swordsmen

def war_spear(f, head=kit.BRONZE, length=1.06, tail=0.76, shaft=Leather((0.60, 0.42, 0.24)), pennon=NATION2):
    """A leaf as long as a forearm on a shaft of ash, and a strip of cloth under it"""
    at = kit._in_right_hand((4, 0, 3))
    f.hold('foreR', tube((0, -tail, 0), (0, length, 0), 0.0200, 0.0165, 8), shaft, at=at)
    f.hold('foreR', tube((0, length - 0.11, 0), (0, length + 0.06, 0), 0.0240, 0.0130, 8), head, at=at)
    for turn in (0, 90): f.hold('foreR', moved(plate([(-0.010, 0.0), (0.010, 0.0), (0.050, 0.10), (0.036, 0.20), (0.0, 0.345), (-0.036, 0.20), (-0.050, 0.10)] if turn == 0 else [(-0.008, 0.0), (0.008, 0.0), (0.014, 0.12), (0.0, 0.33), (-0.014, 0.12)], 0.014, 0.008), multiply(translation((0, length, 0)), rotation(0, turn + 12, 0))), head, at=at)
    f.hold('foreR', tube((0, -tail + 0.04, 0), (0, -tail - 0.13, 0), 0.0240, 0.004, 8), head, at=at)
    if pennon is not None:
        f.hold('foreR', tube((0, length - 0.17, 0), (0, length - 0.11, 0), 0.030, 0.030, 9), scale(kit.WHITE, 0.95), pennon, at=at)
        f.hold('foreR', tube((0, length - 0.30, 0), (0, length - 0.16, 0), 0.058, 0.024, 9), scale(kit.WHITE, 0.95), pennon, at=at)
    for i in range(6): f.hold('foreR', tube((0, -0.09 + 0.034 * i, 0), (0, -0.066 + 0.034 * i, 0), 0.0240, 0.0240, 8, caps=False), kit.LEATHER, at=at)


def feathers(f, count=3, team=NATION2, high=0.30, at=(0, 1.765, -0.02)):
    """Upright feathers on a helmet; Polybius has them a cubit high"""
    for i in range(count):
        lean = (i - (count - 1) / 2) * 17
        f.put('head', moved(plate([(-0.016, 0), (0.016, 0), (0.036, high * 0.55), (0.024, high * 0.92), (0.0, high), (-0.024, high * 0.92), (-0.036, high * 0.55)], 0.014, 0.006), multiply(translation(at), rotation(-8, 0, -lean))), scale(kit.WHITE, 0.95), team)


def montefortino(f, color=kit.BRONZE):
    """Conical bowl with a knob, a brow band, a short neck guard and cheek pieces"""
    at = (0, -0.012)
    f.put('head', _turned([(1.672, 0.118, 0.134), (1.700, 0.115, 0.131), (1.735, 0.106, 0.121), (1.770, 0.089, 0.101), (1.800, 0.064, 0.072), (1.822, 0.036, 0.040), (1.838, 0.014, 0.015)], 18, at), color)
    f.put('head', ball((0, 1.850, -0.012), 0.022, 0.024, 0.022, 9, 6), color)
    f.put('head', _turned([(1.664, 0.119, 0.135), (1.668, 0.127, 0.144), (1.684, 0.127, 0.144), (1.689, 0.117, 0.133)], 18, at), scale(color, 0.80))
    f.put('head', geometry.smooth(skin([[((0.120 + 0.030 * k) * sin(a), 1.672 - 0.050 * k, -0.012 + (0.134 + 0.065 * k) * cos(a)) for a in (pi - 1.2 + 2.4 * i / 10 for i in range(11))] for k in (1, 0.5, 0)], close=False, caps=False)), color)
    for s in (-1, 1): f.put('head', moved(plate([(-0.030, 0.050), (-0.022, -0.040), (0.018, -0.090), (0.052, -0.030), (0.040, 0.050)], 0.010, 0.006), multiply(translation((s * 0.098, 1.615, 0.022)), rotation(0, s * 76, 0))), color)


def long_scutum(f):
    """Republican shield: a long oval, curved, as high as from shoulder to knee, with a spine and an iron boss"""
    at = kit._on_left_arm(-0.05)
    wide, high = 0.290, 0.560
    def z(x): return 0.070 - 1.05 * x * x
    def rim(k, n=26): return [(wide * k * (abs(cos(a)) ** 0.85) * (1 if cos(a) >= 0 else -1), high * k * (abs(sin(a)) ** 0.85) * (1 if sin(a) >= 0 else -1)) for a in (2 * pi * i / n for i in range(n))]
    def ring(k, out): return [(x, y, z(x) + out) for x, y in rim(k)]
    def face(inner, outer, out, color, team=PLAIN): f.hold('foreL', _front(skin([ring(outer, out), ring(inner, out)], caps=False)), color, team, at=at)
    face(0.02, 0.99, 0.008, scale(kit.WHITE, 0.88), NATION1)
    f.back_of(lambda: f.hold('foreL', _front(skin([ring(0.98, -0.010), ring(0.02, -0.010)], caps=False), -1), TIMBER, at=at))
    edge = ring(1.0, 0.0)
    for a, b in zip(edge, edge[1:] + edge[:1]): f.hold('foreL', tube(a, b, 0.016, 0.016, 6, caps=False), BRASS, at=at)
    face(0.80, 0.87, 0.014, scale(kit.WHITE, 0.94), NATION2)
    for s in (-1, 1):
        for t in (-1, 1):
            # Wings that spread from the boss
            wing = [(s * 0.055, t * 0.090), (s * 0.165, t * 0.170), (s * 0.190, t * 0.330), (s * 0.110, t * 0.250), (s * 0.050, t * 0.200)]
            f.hold('foreL', _front(skin([[(x, y, z(x) + 0.014) for x, y in wing], [(s * 0.115, t * 0.215, z(0.115) + 0.016)] * 5], caps=False)), scale(kit.WHITE, 0.94), NATION2, at=at)
    f.hold('foreL', tube((0, 0.06, 0.092), (0, 0.44, 0.078), 0.026, 0.010, 7), TIMBER, at=at)
    f.hold('foreL', tube((0, -0.06, 0.092), (0, -0.44, 0.078), 0.026, 0.010, 7), TIMBER, at=at)
    f.hold('foreL', box((0, 0, 0.060), 0.250, 0.085, 0.018), armour.STEEL, at=at)
    f.hold('foreL', ball((0, 0, 0.088), 0.060, 0.110, 0.045, 11, 7), armour.STEEL, at=at)


def _front(solid, side=1):
    """All triangles of a flat thing towards its front"""
    out = []
    for t in solid:
        (a, _), (b, _), (c, _) = t
        n = geometry.cross(geometry.sub(b, a), geometry.sub(c, a))
        if geometry.dot(n, n) < 1e-14: continue
        out.append(geometry.flat(a, b, c) if n[2] * side > 0 else geometry.flat(a, c, b))
    return out


def war_sword(f, length=0.62, blade=Metal((0.86, 0.87, 0.90)), lean=(24, -30, 14)):
    """Broad enough that its light can be seen: waisted blade with a ridge, guard, ribbed grip, round pommel"""
    at = multiply(kit._in_right_hand(lean), rotation(0, 70, 0))
    rows = [(0.060, 0.032), (0.20, 0.029), (length * 0.62, 0.036), (length * 0.86, 0.032), (length + 0.07, 0.001)]
    solid = []
    for (y0, w0), (y1, w1) in zip(rows, rows[1:]):
        for s in (-1, 1):
            for z in (-1, 1):
                p = [(0, y0, z * 0.0080), (s * w0, y0, 0), (s * w1, y1, 0), (0, y1, z * 0.0080 * (1 if y1 < length else 0.1))]
                if s * z < 0: p.reverse()
                solid += [geometry.flat(p[0], p[1], p[2]), geometry.flat(p[0], p[2], p[3])]
    f.hold('foreR', solid, blade, at=at)
    f.hold('foreR', ball((0, 0.050, 0), 0.058, 0.022, 0.032, 10, 6), BRASS, at=at)
    f.hold('foreR', tube((0, -0.060, 0), (0, 0.040, 0), 0.0185, 0.0185, 9), kit.DARK_WOOD, at=at)
    f.hold('foreR', ball((0, -0.085, 0), 0.034, 0.030, 0.032, 10, 6), BRASS, at=at)


def scabbard(f):
    at = multiply(translation((0.205, 0.88, -0.02)), rotation(18, 0, 6))
    f.put('hips', moved(box((0, -0.10, 0), 0.034, 0.52, 0.075), at), Leather((0.42, 0.22, 0.13)))
    for y in (0.13, 0.0, -0.33): f.put('hips', moved(box((0, y, 0), 0.042, 0.035, 0.084), at), BRASS)


def breastplate(f, color=kit.BRONZE):
    """Three discs of beaten bronze, two above one, on straps (southern Italy, 5th to 4th century BC), and greaves"""
    at = multiply(translation((0, 1.290, 0.150)), rotation(-4, 0, 0))
    for x, y in ((-0.068, 0.045), (0.068, 0.045), (0.0, -0.072)):
        disc = multiply(at, translation((x, y, 0.006 if y > 0 else 0.0)))
        f.put('torso', moved(plate(ring_points(0.078, 0.078, 16), 0.014, 0.014), disc), color)
        f.put('torso', moved(ball((0, 0, 0.018), 0.046, 0.046, 0.016, 12, 5), disc), scale(color, 1.12))
    for s in (-1, 1): f.put('torso', box((s * 0.115, 1.445, 0.085), 0.040, 0.060, 0.090), kit.LEATHER)
    shin_guards(f)


def shin_guards(f, color=Metal((0.72, 0.53, 0.28))):
    """Greaves with a ridge down the shin, a rolled edge and the straps that hold them"""
    armour.greaves(f, color)
    for side, s in (('R', -1), ('L', 1)):
        f.put('shin' + side, tube((s * 0.111, 0.475, 0.066), (s * 0.111, 0.16, 0.050), 0.010, 0.007, 5), scale(color, 1.3))
        for y, r in ((0.535, 0.071), (0.120, 0.050)): f.put('shin' + side, tube((s * 0.111, y, 0), (s * 0.111, y - 0.020, 0), r, r, 10, caps=False), scale(color, 0.55))
        for y in (0.40, 0.24): f.put('shin' + side, tube((s * 0.111, y, -0.004), (s * 0.111, y - 0.016, -0.004), 0.066, 0.065, 9, caps=False), kit.LEATHER)


# --- Riders

def parma(f, radius=0.27):
    """The rider's round shield, on the arm that holds the reins"""
    at = multiply(kit._on_left_arm(0.04), rotation(0, 34, 0))
    f.hold('foreL', plate(ring_points(radius, radius, 18), 0.022, 0.050), scale(kit.WHITE, 0.90), NATION1, at=at)
    for i in range(18):
        a, b = 2 * pi * i / 18, 2 * pi * (i + 1) / 18
        f.hold('foreL', tube((radius * cos(a), radius * sin(a), 0), (radius * cos(b), radius * sin(b), 0), 0.014, 0.014, 6, caps=False), BRASS, at=at)
    f.hold('foreL', moved(plate([(radius * 0.72 * (1 if i % 2 == 0 else 0.34) * sin(pi * i / 6), radius * 0.72 * (1 if i % 2 == 0 else 0.34) * cos(pi * i / 6)) for i in range(12)][::-1], 0.010), translation((0, 0, 0.040))), scale(kit.WHITE, 0.95), NATION2, at=at)
    f.hold('foreL', ball((0, 0, 0.066), 0.052, 0.052, 0.030, 10, 6), BRASS, at=at)


def breast_strap(f):
    """Collar across the horse's chest with discs, and a crupper under the tail"""
    color = Leather((0.50, 0.22, 0.13))
    path = [(-0.225, 1.03, 0.16), (-0.205, 0.98, 0.36), (-0.120, 0.93, 0.50), (0.0, 0.915, 0.545), (0.120, 0.93, 0.50), (0.205, 0.98, 0.36), (0.225, 1.03, 0.16)]
    for a, b in zip(path, path[1:]): f.put('body', tube(a, b, 0.019, 0.019, 6, caps=False), color)
    for p in path[1:-1]:
        f.put('body', ball(p, 0.034, 0.034, 0.030, 9, 6), BRASS)
        f.put('body', tube((p[0], p[1] - 0.03, p[2] + 0.005), (p[0], p[1] - 0.095, p[2] + 0.005), 0.010, 0.017, 6), kit.WHITE, NATION2)
    for s in (-1, 1):
        back = [(s * 0.205, 1.05, -0.36), (s * 0.200, 1.02, -0.52), (s * 0.120, 1.05, -0.64)]
        for a, b in zip(back, back[1:]): f.put('body', tube(a, b, 0.014, 0.014, 6, caps=False), color)


# --- The stone thrower

def onager(f):
    """
    One arm in a skein of sinew between two great side beams. It flies up against a padded crossbeam and lets its sling go.
    Bones as in mounts.catapult: frame, two axles, arm, shot.
    """
    from rigs import ARM_PIVOT, THROWER_AXLES
    oak, dark, iron = Leather((0.60, 0.42, 0.24)), Leather((0.38, 0.25, 0.15)), armour.DARK_STEEL
    x, y, z = ARM_PIVOT
    # Side beams, deep and heavy, tapering to both ends, with iron bands and pegs
    for s in (-1, 1):
        side = [(-0.78, 0.26), (-0.78, 0.38), (-0.42, 0.44), (0.02, 0.56), (0.40, 0.56), (0.74, 0.40), (0.80, 0.26)]
        f.put('frame', moved(plate([(a, b) for a, b in side][::-1], 0.105), multiply(translation((s * 0.315, 0, 0)), rotation(0, -90, 0))), scale(oak, 1.0 if s < 0 else 0.94))
        for at in (-0.60, -0.28, 0.58):
            top = 0.41 if at == -0.60 else 0.49 if at < 0 else 0.49
            f.put('frame', box((s * 0.315, (0.25 + top) / 2, at), 0.122, top - 0.235, 0.045), iron)
    for at, high in ((-0.70, 0.30), (-0.34, 0.31), (0.70, 0.32)):
        f.put('frame', box((0, high, at), 0.86, 0.085, 0.085), dark)
        for s in (-1, 1): f.put('frame', box((s * 0.405, high, at), 0.030, 0.125, 0.045), oak)  # wedge through the tenon
    # Deck planks at the back, where the crew stands the stones
    for i in range(4): f.put('frame', box((-0.19 + 0.127 * i, 0.345, -0.52), 0.118, 0.026, 0.34), scale(oak, (0.86, 1.02, 0.92, 1.06)[i]))
    # The skein: ropes side by side, and the washers that twist them
    for i in range(8):
        a = 2 * pi * i / 8
        f.put('frame', tube((-0.30, y - 0.05 + 0.062 * cos(a), z + 0.062 * sin(a)), (0.30, y - 0.05 + 0.062 * cos(a + 1.1), z + 0.062 * sin(a + 1.1)), 0.034, 0.034, 6, caps=False), scale((0.92, 0.80, 0.55), (1.0, 0.78)[i % 2]))
    for s in (-1, 1):
        f.put('frame', tube((s * 0.368, y - 0.05, z), (s * 0.415, y - 0.05, z), 0.150, 0.150, 14), BRASS)
        f.put('frame', tube((s * 0.410, y - 0.05, z), (s * 0.450, y - 0.05, z), 0.105, 0.098, 12), scale(BRASS, 0.82))
        f.put('frame', moved(box((0, 0, 0), 0.036, 0.25, 0.045), multiply(translation((s * 0.458, y - 0.05, z)), rotation(28, 0, 0))), iron)
        for i in range(8):
            a = 2 * pi * i / 8
            f.put('frame', ball((s * 0.418, y - 0.05 + 0.128 * cos(a), z + 0.128 * sin(a)), 0.012, 0.014, 0.014, 6, 4), iron)
    # Uprights and the beam that stops the arm, with a sack of chaff bound to it
    stop = z + 0.17
    for s in (-1, 1):
        f.put('frame', box((s * 0.285, 0.80, stop), 0.085, 0.62, 0.105), oak)
        f.put('frame', tube((s * 0.285, 1.02, stop + 0.03), (s * 0.300, 0.44, 0.66), 0.040, 0.040, 7), dark)
        f.put('frame', box((s * 0.285, 1.03, stop), 0.100, 0.040, 0.122), iron)
    f.put('frame', box((0, 1.075, stop), 0.74, 0.115, 0.125), oak)
    f.put('frame', tube((-0.20, 1.04, stop - 0.100), (0.20, 1.04, stop - 0.100), 0.088, 0.088, 11), kit.WHITE, NATION1)
    for s in (-0.12, 0.0, 0.12): f.put('frame', tube((s - 0.013, 1.04, stop - 0.100), (s + 0.013, 1.04, stop - 0.100), 0.094, 0.094, 11, caps=False), ROPE)
    # Arm, bound with cord, and the sling at its end with the stone in it
    tip = (x, 0.64, -0.60)
    f.put('arm', tube((x, y - 0.05, z + 0.03), tip, 0.066, 0.040, 9), dark)
    for k in (0.22, 0.38, 0.54, 0.70, 0.86):
        a, b = lerp((x, y - 0.05, z), tip, k), lerp((x, y - 0.05, z), tip, k + 0.045)
        f.put('arm', tube(a, b, 0.074 - 0.026 * k, 0.073 - 0.026 * k, 9, caps=False), ROPE)
    f.put('arm', tube(tip, (x, 0.70, -0.66), 0.026, 0.018, 7), iron)
    hold = (x, 0.60, -0.80)
    for s in (-1, 1): _rope(f, 'arm', [(x + s * 0.03, 0.655, -0.62), (x + s * 0.105, 0.62, -0.72), (x + s * 0.085, 0.59, -0.80)], 0.012)
    f.put('arm', ball((hold[0], hold[1] - 0.035, hold[2]), 0.125, 0.060, 0.125, 11, 5), Leather((0.50, 0.30, 0.17)))
    f.put('shot', ball((x, 0.66, -0.79), 0.105, 0.100, 0.103, 9, 6), (0.66, 0.64, 0.60))
    # Winch with handspikes, rope to the arm
    f.put('frame', tube((-0.46, 0.46, -0.66), (0.46, 0.46, -0.66), 0.045, 0.045, 9), dark)
    f.put('frame', tube((-0.13, 0.46, -0.66), (0.13, 0.46, -0.66), 0.066, 0.066, 10), ROPE)
    for s in (-1, 1):
        f.put('frame', box((s * 0.385, 0.46, -0.66), 0.045, 0.16, 0.11), oak)
        for turn in (35, 125): f.put('frame', moved(tube((0, -0.19, 0), (0, 0.19, 0), 0.016, 0.014, 6), multiply(translation((s * 0.450, 0.46, -0.66)), rotation(turn, 0, 0))), oak)
    _rope(f, 'frame', [(0, 0.50, -0.64), (0, 0.60, -0.52)], 0.014)
    # Stones for the next shots
    for px, pz, r in ((-0.15, -0.50, 0.080), (0.02, -0.42, 0.074), (0.17, -0.52, 0.078), (0.16, -0.10, 0.070), (-0.14, -0.08, 0.074)): f.put('frame', ball((px, 0.36 + r * 0.9, pz), r, r * 0.95, r, 8, 5), (0.58, 0.56, 0.52))
    # Wheels of three planks with battens, iron tyres and hub caps
    for bone, at in (('axleF', THROWER_AXLES[0]), ('axleB', THROWER_AXLES[1])):
        f.put(bone, tube((-0.50, 0.22, at), (0.50, 0.22, at), 0.040, 0.040, 8), dark)
        for s in (-1, 1):
            f.put(bone, tube((s * 0.415, 0.22, at), (s * 0.475, 0.22, at), 0.205, 0.205, 18), scale(oak, 1.10))
            f.put(bone, tube((s * 0.408, 0.22, at), (s * 0.482, 0.22, at), 0.222, 0.222, 18, caps=False), iron)
            f.put(bone, skin([[(s * 0.482, 0.22 + 0.222 * cos(a), at + 0.222 * sin(a)) for a in (2 * pi * i / 18 * s for i in range(18))], [(s * 0.482, 0.22 + 0.188 * cos(a), at + 0.188 * sin(a)) for a in (2 * pi * i / 18 * s for i in range(18))]], caps=False), iron)
            for dz in (-0.085, 0.085): f.put(bone, box((s * 0.480, 0.22, at + dz), 0.020, 0.33, 0.048), scale(oak, 0.72))
            f.put(bone, tube((s * 0.478, 0.22, at), (s * 0.522, 0.22, at), 0.058, 0.046, 11), BRASS)


# --- The ship with three rows of oars

def _sheer(z, mid=0.40, bow=0.50, stern=0.66):
    return mid + (bow - mid) * max(0.0, z / 1.25) ** 2.6 + (stern - mid) * max(0.0, -z / 1.25) ** 2.6


def trireme_hull(f):
    """Long, narrow and low; an outrigger along either side, a deck down the middle with rowers in the open below it"""
    f.hull_lines = [(-1.30, 0.030, 0.30, _sheer(-1.30)), (-1.10, 0.125, 0.06, _sheer(-1.10)), (-0.80, 0.200, -0.06, _sheer(-0.80)), (-0.40, 0.235, -0.10, _sheer(-0.40)), (0.30, 0.235, -0.10, _sheer(0.30)),
                    (0.76, 0.175, -0.08, _sheer(0.76)), (1.10, 0.085, -0.04, _sheer(1.10)), (1.30, 0.030, 0.02, _sheer(1.30))]
    ships.hull(f, f.hull_lines, color=Leather((0.72, 0.47, 0.27)), band=scale(kit.WHITE, 0.92), band_height=0.060, deck=(0.58, 0.43, 0.27), deck_drop=0.13)
    oak = Leather((0.66, 0.47, 0.28))
    for s in (-1, 1):
        # Outrigger: a box beam on brackets, the upper tholes on it
        f.put('hull', box((s * 0.325, 0.375, -0.04), 0.045, 0.050, 1.66), scale(kit.WHITE, 0.92), NATION2)
        f.put('hull', box((s * 0.315, 0.318, -0.04), 0.030, 0.030, 1.66), oak)
        for i in range(12): f.put('hull', tube((s * 0.225, 0.20, -0.82 + 0.142 * i), (s * 0.325, 0.34, -0.82 + 0.142 * i), 0.012, 0.012, 5, caps=False), oak)
        # Two wales along the side
        for y, r in ((0.145, 0.013), (0.255, 0.011)):
            path = [(s * (w * (0.965 if y < 0.2 else 1.0) + 0.004), y + 0.35 * max(0, _sheer(z) - 0.42), z) for z, w, _, _ in f.hull_lines[1:-1]]
            for a, b in zip(path, path[1:]): f.put('hull', tube(a, b, r, r, 6, caps=False), Leather((0.30, 0.19, 0.12)))


def trireme_deck(f):
    """The narrow deck on posts over the rowers, whose heads and shoulders show on both sides"""
    plank = Leather((0.80, 0.62, 0.38))
    for i in range(3): f.put('hull', box((-0.086 + 0.086 * i, 0.520, -0.04), 0.082, 0.024, 1.56), scale(plank, (0.94, 1.05, 0.98)[i]))
    for s in (-1, 1):
        f.put('hull', box((s * 0.133, 0.535, -0.04), 0.018, 0.044, 1.56), Leather((0.42, 0.27, 0.16)))
        for i in range(8): f.put('hull', tube((s * 0.120, 0.28, -0.74 + 0.20 * i), (s * 0.120, 0.52, -0.74 + 0.20 * i), 0.012, 0.012, 5, caps=False), Leather((0.42, 0.27, 0.16)))
    tones = ((0.66, 0.46, 0.32), (0.76, 0.55, 0.40), (0.56, 0.38, 0.26))
    for s in (-1, 1):
        for i in range(10):
            x, z = s * 0.195, -0.70 + 0.145 * i
            flesh = geometry.Skin(tones[(i * 5 + (s > 0)) % 3])
            f.put('rowers', ball((x, 0.370, z), 0.036, 0.052, 0.030, 7, 5), flesh if (i + (s > 0)) % 3 else scale(kit.WHITE, 0.86), PLAIN if (i + (s > 0)) % 3 else NATION1)
            f.put('rowers', ball((x, 0.437, z + 0.004), 0.022, 0.026, 0.024, 7, 5), flesh)
            f.put('rowers', ball((x, 0.446, z - 0.003), 0.0235, 0.0225, 0.0245, 7, 5), Fur((0.16, 0.10, 0.07)))
            f.put('rowers', tube((x + s * 0.018, 0.395, z + 0.012), (s * 0.290, 0.385, z + 0.055), 0.012, 0.010, 5), flesh)


def trireme_oars(f):
    """Three rows, each a little forward of and below the one above it, the blades in one line"""
    pale = Leather((0.90, 0.75, 0.48))
    for bone, s in (('oarsR', -1), ('oarsL', 1)):
        for row, (x, y, out, shift, tone) in enumerate(((0.330, 0.400, 0.84, 0.0, 1.0), (0.240, 0.265, 0.80, 0.048, 0.90), (0.220, 0.150, 0.74, 0.096, 0.80))):
            for i in range(9 if row == 0 else 8):
                z = -0.70 + 0.145 * i + shift
                a, b = (s * x * 0.86, y + 0.01, z), (s * out, -0.035, z - 0.03)
                f.put(bone, tube(a, b, 0.0100, 0.0085, 5, caps=False), scale(pale, tone))
                c, d = lerp(a, b, 0.84), lerp(a, b, 1.05)
                f.put(bone, [t for t in skin([[(c[0], c[1] + 0.004, c[2] - 0.010), (c[0], c[1] + 0.004, c[2] + 0.010)], [(d[0], d[1] + 0.006, d[2] - 0.030), (d[0], d[1] + 0.006, d[2] + 0.030)]][::s], close=False, caps=False)], scale(pale, tone * 1.05))


def trireme_ends(f):
    """Ram of three fins sheathed in bronze, upright stem, and the stern curling forward into a fan"""
    bronze = Metal((0.84, 0.62, 0.28))
    f.put('hull', tube((0, 0.060, 1.16), (0, 0.030, 1.56), 0.085, 0.050, 10), bronze)
    for y in (0.085, 0.035, -0.015): f.put('hull', box((0, y, 1.55), 0.170, 0.020, 0.100), bronze)
    f.put('hull', box((0, 0.035, 1.555), 0.030, 0.155, 0.090), bronze)
    f.put('hull', tube((0, 0.27, 1.24), (0, 0.24, 1.44), 0.040, 0.026, 8), bronze)
    ships.prow(f, (0.36, 1.26), [(0.54, 1.36), (0.70, 1.37), (0.80, 1.28)], 0.046, color=Leather((0.36, 0.22, 0.13)))
    f.put('hull', ball((0, 0.80, 1.28), 0.036, 0.036, 0.036, 9, 6), bronze)
    stern = [(0.60, -1.26), (0.80, -1.38), (1.00, -1.36), (1.14, -1.20)]
    ships.prow(f, (0.42, -1.22), stern, 0.056, color=Leather((0.36, 0.22, 0.13)))
    for i in range(5):
        a = -0.9 + 0.42 * i
        f.put('hull', tube((0, 1.02, -1.30), (0, 1.02 + 0.34 * cos(a), -1.30 + 0.34 * sin(a) + 0.10), 0.024, 0.013, 6), kit.WHITE, NATION2)
        f.put('hull', ball((0, 1.02 + 0.34 * cos(a), -1.30 + 0.34 * sin(a) + 0.10), 0.022, 0.022, 0.022, 7, 5), bronze)
    ships.eyes(f, 0.125, 0.300, 1.04, 22, 0.075)


def trireme_shields(f):
    """The marines' shields along the stern rail"""
    for s in (-1, 1):
        for i, z in enumerate((-1.02, -0.90)):
            at = multiply(translation((s * (0.150 + 0.045 * i), _sheer(z) + 0.02, z)), rotation(0, 90 * s + s * 12, 0))
            f.put('hull', moved(plate(ring_points(0.078, 0.078, 14), 0.014, 0.018), at), kit.WHITE, NATION1 if i else NATION2)
            f.put('hull', moved(ball((0, 0, 0.026), 0.026, 0.026, 0.014, 8, 5), at), BRASS)


# --- Who is who

class as_woman:
    """No beards meanwhile"""
    PLACES = ((kit, 'beard'), (armour, 'square_beard'), (armour, 'moustache'), (armour, 'white_beard'))

    def __init__(self, isso): self.isso, self.kept = isso, []

    def __enter__(self):
        if not self.isso: return
        import sys
        for module, name in self.PLACES + tuple((sys.modules['real'], n) for n in ('moustache', 'beard') if 'real' in sys.modules):
            if not hasattr(module, name): continue
            self.kept.append((module, name, getattr(module, name)))
            setattr(module, name, lambda *a, **k: None)

    def __exit__(self, *_):
        for module, name, was in self.kept: setattr(module, name, was)


shield = outfits._shield(hide_shield)
scutum = outfits._shield(long_scutum)
