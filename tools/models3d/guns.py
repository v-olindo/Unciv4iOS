"""Firearms, uniforms and field guns. Same conventions as kit.py. Guns are held along +z with the grip in the right hand."""
from math import cos, pi, sin
import armour
import kit
import mounts
from armour import DARK_STEEL, GOLD, STEEL, _level
from figure import NATION1, NATION2, PLAIN
from geometry import add, ball, box, flat, loft, moved, multiply, plate, ring_points, rotation, scale, skin, translation, tube, wheel
from kit import BLACK, BRONZE, DARK_WOOD, LEATHER, WHITE, WOOD

IRON, GUNMETAL = (0.30, 0.31, 0.34), (0.22, 0.23, 0.26)
FIRE, SMOKE = (1.0, 0.78, 0.25), (0.90, 0.88, 0.84)


def _flash(f, at, z, size=1.0, smoke=True):
    f.hold('flash', tube((0, 0.01, z), (0, 0.01, z + 0.22 * size), 0.055 * size, 0.0, 6), FIRE, at=at)
    if smoke:
        for dx, dy, dz, r in ((0.0, 0.03, 0.10, 0.075), (0.05, 0.07, 0.20, 0.065), (-0.05, 0.05, 0.27, 0.055)):
            f.hold('flash', ball((dx * size, dy * size, z + dz * size), r * size, r * size, r * size, 6, 3), SMOKE, at=at)


def musket(f, bayonet=True, length=0.86, wood=WOOD, smoke=True):
    at = _level()
    f.hold('foreR', tube((0, 0.012, -0.06), (0, 0.016, length), 0.017, 0.014, 6), GUNMETAL, at=at)
    f.hold('foreR', box((0, -0.010, 0.24), 0.034, 0.040, 0.66), wood, at=at)
    f.hold('foreR', moved(box((0, 0, 0), 0.036, 0.085, 0.26), multiply(translation((0, -0.045, -0.19)), rotation(-14, 0, 0))), wood, at=at)
    f.hold('foreR', box((0.022, 0.030, -0.04), 0.014, 0.050, 0.070), STEEL, at=at)
    for z in (0.26, 0.48): f.hold('foreR', tube((0, 0.003, z), (0, 0.003, z + 0.02), 0.029, 0.029, 6, caps=False), GOLD, at=at)
    if bayonet: f.hold('foreR', tube((0.012, 0.016, length - 0.02), (0.012, 0.016, length + 0.26), 0.013, 0.0, 4), STEEL, at=at)
    _flash(f, at, length, 1.0, smoke)


def rifle(f, wood=(0.44, 0.28, 0.16), bayonet=False, magazine=False, length=0.74):
    """Bolt-action"""
    musket_at = _level()
    f.hold('foreR', tube((0, 0.012, -0.06), (0, 0.014, length), 0.016, 0.013, 6), GUNMETAL, at=musket_at)
    f.hold('foreR', box((0, -0.008, 0.22), 0.036, 0.046, 0.58), wood, at=musket_at)
    f.hold('foreR', moved(box((0, 0, 0), 0.036, 0.085, 0.24), multiply(translation((0, -0.040, -0.18)), rotation(-12, 0, 0))), wood, at=musket_at)
    f.hold('foreR', tube((0.0, 0.028, -0.02), (0.050, 0.010, -0.03), 0.008, 0.012, 4), STEEL, at=musket_at)
    if magazine: f.hold('foreR', box((0, -0.050, 0.06), 0.028, 0.060, 0.080), GUNMETAL, at=musket_at)
    if bayonet: f.hold('foreR', plate([(-0.010, 0), (0.010, 0), (0.008, 0.20), (0, 0.24), (-0.008, 0.20)], 0.010), STEEL, at=multiply(musket_at, multiply(translation((0, -0.012, length - 0.03)), rotation(90, 0, 0))))
    _flash(f, musket_at, length, 0.8, False)


# --- Uniforms, 17th to 19th century

def long_coat(f, color=WHITE, team=NATION1, facing=WHITE, facing_team=NATION2, length=0.44, crossbelts=(0.94, 0.92, 0.86), breeches=(0.90, 0.87, 0.78), gaiters=(0.16, 0.14, 0.15)):
    """Coat with turned-back facings and tails, breeches, gaiters and cross belts"""
    kit.trousers(f, breeches)
    for side, s in (('R', -1), ('L', 1)):
        f.put('shin' + side, tube((s * 0.11, 0.53, 0), (s * 0.11, 0.06, -0.01), 0.080, 0.062, 6, caps=False), gaiters)
        f.put('arm' + side, tube((s * 0.205, 1.46, 0), (s * 0.24, 1.12, 0), 0.080, 0.066, 6, caps=False), color, team)
        f.put('fore' + side, tube((s * 0.24, 1.17, 0), (s * 0.25, 0.94, 0.01), 0.066, 0.058, 6, caps=False), color, team)
        f.put('fore' + side, tube((s * 0.248, 1.02, 0.01), (s * 0.25, 0.93, 0.01), 0.072, 0.070, 6, caps=False), facing, facing_team)
    f.put('torso', tube((0, 0.98, 0), (0, 1.27, 0.01), 0.166, 0.206, 8, 0.76, caps=False) + tube((0, 1.27, 0.01), (0, 1.48, 0), 0.206, 0.115, 8, 0.72), color, team)
    f.put('torso', box((0, 1.25, 0.146), 0.13, 0.38, 0.024), facing, facing_team)
    # Tails: open in front
    arc = [(sin(a), cos(a)) for a in (0.55 + i * (2 * pi - 1.1) / 7 for i in range(8))]
    f.put('hips', skin([[(x * r, y, z * r * 0.86) for x, z in arc] for y, r in ((1.04, 0.168), (1.04 - length, 0.255))], close=False, caps=False), color, team)
    if crossbelts:
        for s in (-1, 1): f.put('torso', moved(box((0, 0, 0), 0.034, 0.46, 0.020), multiply(translation((0, 1.24, 0.163)), rotation(0, 0, s * 27))), crossbelts)
        f.put('hips', box((-0.17, 0.90, -0.12), 0.14, 0.11, 0.06), (0.16, 0.13, 0.12))


def tricorn(f, color=(0.15, 0.13, 0.13), trim=WHITE, team=NATION2):
    f.put('head', ball((0, 1.725, 0), 0.105, 0.080, 0.108, 7, 3), color)
    corners = [(0, 0.225), (0.205, -0.125), (-0.205, -0.125)]
    for i, (x0, z0) in enumerate(corners):
        x1, z1 = corners[(i + 1) % 3]
        mx, mz = (x0 + x1) / 2 * 0.80, (z0 + z1) / 2 * 0.80
        for (ax, az), (bx, bz) in (((x0, z0), (mx, mz)), ((mx, mz), (x1, z1))):
            a, b = (ax, 1.700, az), (bx, 1.700, bz)
            ta, tb = (ax * 0.92, 1.700 + (0.045 if (ax, az) in corners else 0.105), az * 0.92), (bx * 0.92, 1.700 + (0.045 if (bx, bz) in corners else 0.105), bz * 0.92)
            f.put('head', [flat(a, b, tb), flat(a, tb, ta)], color)
            f.put('head', tube(ta, tb, 0.011, 0.011, 3, caps=False), trim, team)
            f.put('head', [flat((0, 1.705, 0), a, b)], color)


def wide_hat(f, color=(0.24, 0.19, 0.16), plume=WHITE, team=NATION2):
    """Musketeer's hat with an ostrich feather"""
    f.put('head', tube((0, 1.700, 0), (0, 1.718, 0), 0.215, 0.205, 10), color)
    f.put('head', tube((0, 1.715, 0), (0, 1.820, -0.004), 0.112, 0.096, 8), color)
    f.put('head', tube((0, 1.722, 0), (0, 1.748, 0), 0.116, 0.112, 8, caps=False), WHITE, NATION1)
    for i, (y, z, r) in enumerate(((1.785, 0.05, 0.038), (1.820, -0.04, 0.046), (1.800, -0.14, 0.044), (1.745, -0.22, 0.034))): f.put('head', ball((-0.115, y, z), r * 0.6, r, r * 1.35, 5, 3), plume, team)


def shako(f, color=(0.14, 0.13, 0.14), plume=WHITE, team=NATION1):
    f.put('head', tube((0, 1.675, 0), (0, 1.860, -0.012), 0.112, 0.124, 8), color)
    f.put('head', moved(plate([(-0.085, 0), (0.085, 0), (0.060, 0.060), (-0.060, 0.060)], 0.012), multiply(translation((0, 1.685, 0.100)), rotation(72, 0, 0))), color)
    f.put('head', ball((0, 1.770, 0.118), 0.036, 0.042, 0.012, 6, 3), GOLD)
    f.put('head', tube((0, 1.850, 0.095), (0, 1.990, 0.090), 0.022, 0.032, 5), plume, team)


def kepi(f, color=WHITE, team=NATION1, peak=BLACK, cover=None):
    f.put('head', tube((0, 1.670, 0.0), (0, 1.775, 0.018), 0.114, 0.100, 8), cover or color, PLAIN if cover else team)
    f.put('head', tube((0, 1.672, 0.0), (0, 1.700, 0.004), 0.117, 0.114, 8, caps=False), color, NATION2 if not cover else team)
    f.put('head', moved(plate([(-0.080, 0), (0.080, 0), (0.055, 0.065), (-0.055, 0.065)], 0.012), multiply(translation((0, 1.680, 0.102)), rotation(70, 0, 0))), peak)
    if cover: f.put('head', tube((0, 1.44, -0.10), (0, 1.69, -0.06), 0.120, 0.105, 7, 0.40, caps=False), cover)


def pith_helmet(f, color=(0.88, 0.82, 0.66)):
    f.put('head', ball((0, 1.715, -0.004), 0.120, 0.120, 0.130, 8, 4), color)
    f.put('head', tube((0, 1.672, 0.0), (0, 1.705, -0.002), 0.178, 0.122, 9, 1.12), color)
    f.put('head', tube((0, 1.715, 0), (0, 1.742, 0), 0.124, 0.121, 8, 1.06, caps=False), WHITE, NATION1)


def fez(f, color=(0.68, 0.12, 0.12), team=PLAIN):
    f.put('head', tube((0, 1.690, -0.004), (0, 1.840, -0.008), 0.108, 0.088, 8), color, team)
    f.put('head', tube((0.02, 1.845, -0.01), (0.095, 1.720, -0.07), 0.008, 0.018, 4), BLACK)


def fur_busby(f, color=(0.15, 0.12, 0.11), bag=NATION1):
    f.put('head', tube((0, 1.680, 0), (0, 1.880, -0.006), 0.126, 0.132, 8), color)
    f.put('head', ball((0, 1.880, -0.006), 0.132, 0.032, 0.132, 8, 3), color)
    f.put('head', [flat((0.128, 1.885, 0.05), (0.128, 1.885, -0.07), (0.150, 1.690, -0.03))], WHITE, bag)
    f.put('head', tube((0, 1.885, 0.10), (0, 2.01, 0.095), 0.020, 0.030, 5), WHITE, NATION2)


# --- Cannon

def cannon(f, metal=BRONZE, wood=(0.50, 0.34, 0.20), radius=0.42):
    """Smooth-bore field piece on a split-trail carriage with two high wheels"""
    for s in (-1, 1):
        f.put('axleF', wheel((s * 0.42, radius, 0.44), radius, 10, 0.055, 0.050, 12), wood)
        f.put('axleF', tube((s * 0.390, radius, 0.44), (s * 0.475, radius, 0.44), 0.062, 0.062, 7), IRON)
    f.put('axleF', tube((-0.42, radius, 0.44), (0.42, radius, 0.44), 0.040, 0.040, 6), IRON)
    f.put('axleB', tube((-0.03, 0.20, -0.44), (0.03, 0.20, -0.44), 0.02, 0.02, 3), IRON)
    for s in (-1, 1):
        rows = [[(s * 0.115 + dx, y0, z), (s * 0.115 + dx, y1, z)] for dx in (0,) for y0, y1, z in ((0.44, 0.66, 0.62), (0.40, 0.68, 0.34), (0.24, 0.44, -0.20), (0.06, 0.20, -0.72))]
        for dx in (-0.032, 0.032): f.put('frame', skin([[(x + dx, y, z) for x, y, z in row] for row in rows], close=False, caps=False), WHITE if dx * s > 0 else wood, NATION1 if dx * s > 0 else PLAIN)
        f.put('frame', skin([[(x - 0.032, y, z), (x + 0.032, y, z)] for (x, y, z) in (row[1] for row in rows)], close=False, caps=False), wood)
    f.put('frame', box((0, 0.13, -0.66), 0.26, 0.10, 0.12), wood)
    tilt = lambda solid: moved(solid, multiply(translation((0, 0.68, 0.40)), rotation(-7, 0, 0)))
    f.put('barrel', tilt(tube((0, 0, -0.44), (0, 0, 0.62), 0.118, 0.078, 9)), metal)
    f.put('barrel', tilt(tube((0, 0, 0.60), (0, 0, 0.68), 0.100, 0.094, 9)), metal)
    f.put('barrel', tilt(tube((0, 0, 0.675), (0, 0, 0.684), 0.060, 0.060, 7)), (0.06, 0.05, 0.05))
    f.put('barrel', tilt(ball((0, 0, -0.50), 0.050, 0.050, 0.065, 6, 3)), metal)
    for z in (-0.40, -0.12, 0.16): f.put('barrel', tilt(tube((0, 0, z), (0, 0, z + 0.035), 0.124 - 0.03 * (z + 0.4), 0.124 - 0.03 * (z + 0.4), 9, caps=False)), scale(metal, 1.15))
    f.put('barrel', tube((-0.17, 0.67, 0.40), (0.17, 0.67, 0.40), 0.036, 0.036, 6), metal)
    muzzle_flash(f, (0, 0.77, 1.08))
    # Shot in a heap
    for x, y, z in ((0.32, 0.06, -0.30), (0.42, 0.06, -0.30), (0.37, 0.06, -0.39), (0.37, 0.14, -0.33)): f.put('frame', ball((x, y, z), 0.058, 0.058, 0.058, 5, 3), IRON)


def muzzle_flash(f, at, size=1.0, bone='flash', toward=(0, 0, 1)):
    """Fire and a rolling cloud, for cannon and ships"""
    x, y, z = at
    dx, dy, dz = toward
    f.put(bone, tube(at, (x + dx * 0.40 * size, y + dy * 0.40 * size, z + dz * 0.40 * size), 0.12 * size, 0.0, 7), FIRE)
    for out, side, up, r in ((0.16, 0.05, 0.03, 0.15), (0.34, -0.07, 0.10, 0.14), (0.52, 0.04, 0.17, 0.11)):
        f.put(bone, ball((x + dx * out * size + dz * side * size, y + up * size, z + dz * out * size + dx * side * size), r * size, r * size, r * size, 6, 4), SMOKE)


# --- 19th century

def tunic_uniform(f, color=WHITE, team=NATION1, trousers=(0.40, 0.42, 0.48), boots=BLACK, belt=LEATHER, collar=WHITE, collar_team=NATION2, length=0.30, stripe=None, buttons=True, pack=True, epaulettes=False):
    """Single-breasted tunic, trousers and boots; pack and rolled blanket"""
    kit.trousers(f, trousers)
    for side, s in (('R', -1), ('L', 1)):
        f.put('shin' + side, tube((s * 0.11, 0.42, 0), (s * 0.11, 0.06, -0.01), 0.080, 0.064, 6, caps=False), boots)
        f.put('arm' + side, tube((s * 0.205, 1.46, 0), (s * 0.24, 1.12, 0), 0.080, 0.064, 6, caps=False), color, team)
        f.put('fore' + side, tube((s * 0.24, 1.17, 0), (s * 0.25, 0.93, 0.01), 0.064, 0.054, 6, caps=False), color, team)
        f.put('fore' + side, tube((s * 0.249, 0.97, 0.01), (s * 0.25, 0.92, 0.01), 0.060, 0.058, 6, caps=False), collar, collar_team)
        if stripe: f.put('leg' + side, box((s * 0.195, 0.72, 0), 0.016, 0.44, 0.045), *stripe)
        if epaulettes: f.put('arm' + side, tube((s * 0.215, 1.475, 0), (s * 0.255, 1.455, 0), 0.080, 0.092, 7), GOLD)
    f.put('torso', tube((0, 0.98, 0), (0, 1.27, 0.01), 0.166, 0.206, 8, 0.76, caps=False) + tube((0, 1.27, 0.01), (0, 1.48, 0), 0.206, 0.115, 8, 0.72), color, team)
    f.put('hips', tube((0, 1.05, 0), (0, 1.05 - length, 0.01), 0.168, 0.216, 8, 0.86, caps=False), color, team)
    f.put('torso', tube((0, 1.455, 0), (0, 1.52, 0), 0.105, 0.082, 7, 0.95, caps=False), collar, collar_team)
    if buttons:
        for y in (1.10, 1.21, 1.32): f.put('torso', box((0, y, 0.160), 0.026, 0.026, 0.016), GOLD)
    if belt: kit.belt(f, belt)
    if pack:
        f.put('torso', box((0, 1.27, -0.215), 0.27, 0.27, 0.13), LEATHER)
        f.put('torso', tube((-0.18, 1.44, -0.215), (0.18, 1.44, -0.215), 0.052, 0.052, 6), (0.62, 0.60, 0.56))


def pickelhaube(f):
    black = (0.13, 0.12, 0.13)
    f.put('head', ball((0, 1.715, -0.004), 0.116, 0.108, 0.124, 8, 4), black)
    f.put('head', tube((0, 1.672, 0.004), (0, 1.700, 0.0), 0.140, 0.120, 9, 1.10), black)
    f.put('head', tube((0, 1.810, -0.004), (0, 1.935, -0.006), 0.026, 0.004, 6), GOLD)
    f.put('head', ball((0, 1.815, -0.004), 0.045, 0.016, 0.045, 7, 3), GOLD)
    f.put('head', ball((0, 1.735, 0.114), 0.044, 0.038, 0.012, 6, 3), GOLD)


def bearskin(f):
    f.put('head', ball((0, 1.830, -0.010), 0.130, 0.215, 0.132, 8, 5), (0.10, 0.09, 0.09))
    f.put('head', tube((0.128, 1.78, 0.0), (0.140, 1.92, 0.0), 0.018, 0.026, 5), WHITE, NATION2)


def slouch_hat(f, color=(0.20, 0.18, 0.20), cord=GOLD, team=PLAIN):
    f.put('head', tube((0, 1.700, 0), (0, 1.718, 0), 0.195, 0.185, 9, 1.05), color)
    f.put('head', tube((0, 1.715, 0), (0, 1.835, -0.004), 0.114, 0.094, 8), color)
    f.put('head', tube((0, 1.722, 0), (0, 1.742, 0), 0.118, 0.116, 8, caps=False), cord, team)


def peaked_cap(f, color=WHITE, team=NATION1, band=WHITE, band_team=NATION2):
    f.put('head', tube((0, 1.670, 0), (0, 1.725, 0), 0.114, 0.116, 8), band, band_team)
    f.put('head', tube((0, 1.725, 0), (0, 1.765, 0.004), 0.116, 0.150, 9), color, team)
    f.put('head', ball((0, 1.768, 0.004), 0.150, 0.018, 0.150, 9, 3), color, team)
    f.put('head', moved(plate([(-0.080, 0), (0.080, 0), (0.055, 0.062), (-0.055, 0.062)], 0.012), multiply(translation((0, 1.685, 0.104)), rotation(66, 0, 0))), BLACK)


def papakha(f, color=(0.18, 0.16, 0.16)):
    f.put('head', tube((0, 1.680, 0), (0, 1.840, -0.004), 0.130, 0.140, 8), color)
    f.put('head', tube((0, 1.838, -0.004), (0, 1.852, -0.004), 0.128, 0.110, 8), WHITE, NATION1)


def sabre(f):
    at = kit._in_right_hand((24, -60, 14))
    f.hold('foreR', tube((0, -0.08, 0), (0, 0.055, 0), 0.017, 0.017, 5), BLACK, at=at)
    f.hold('foreR', tube((0.02, -0.07, 0), (0.05, 0.0, 0), 0.010, 0.010, 4), GOLD, at=at)
    f.hold('foreR', tube((0.05, 0.0, 0), (0.02, 0.06, 0), 0.010, 0.014, 4), GOLD, at=at)
    line = [(-0.018, 0.07, 0.022), (-0.012, 0.28, 0.026), (0.010, 0.48, 0.044), (0.052, 0.68, 0.076)]
    for (x0, y0, e0), (x1, y1, e1) in zip(line, line[1:]): f.hold('foreR', plate([(x0, y0), (e0, y0), (e1, y1), (x1, y1)], 0.012), STEEL, at=at)


def carbine(f): rifle(f, length=0.56)


def _field_carriage(f, color, radius, trail_low=0.06, wheels=10, at_z=0.44, team=PLAIN):
    for s in (-1, 1):
        f.put('axleF', wheel((s * 0.42, radius, at_z), radius, wheels, 0.055, 0.050, 12), color, team)
        f.put('axleF', tube((s * 0.390, radius, at_z), (s * 0.475, radius, at_z), 0.062, 0.062, 7), IRON)
    f.put('axleF', tube((-0.42, radius, at_z), (0.42, radius, at_z), 0.040, 0.040, 6), IRON)
    f.put('axleB', tube((-0.03, 0.20, -0.44), (0.03, 0.20, -0.44), 0.02, 0.02, 3), IRON)
    for s in (-1, 1): f.put('frame', tube((s * 0.10, 0.60, 0.46), (s * 0.05, trail_low, -0.74), 0.052, 0.042, 5), color, team)
    f.put('frame', box((0, trail_low + 0.02, -0.72), 0.20, 0.10, 0.10), IRON)


def gatling(f):
    """Ring of barrels in a brass housing, a crank at the side and a magazine on top"""
    _field_carriage(f, (0.40, 0.44, 0.34), 0.40)
    y = 0.72
    for i in range(6):
        a = 2 * pi * i / 6
        f.put('barrel', tube((0.048 * cos(a), y + 0.048 * sin(a), 0.42), (0.048 * cos(a), y + 0.048 * sin(a), 1.00), 0.019, 0.019, 5), GUNMETAL)
    for z in (0.60, 0.94): f.put('barrel', tube((0, y, z), (0, y, z + 0.035), 0.080, 0.080, 8), BRONZE)
    f.put('barrel', tube((0, y, 0.06), (0, y, 0.44), 0.095, 0.095, 8), BRONZE)
    f.put('barrel', tube((0.09, y, 0.12), (0.19, y, 0.12), 0.014, 0.014, 4), IRON)
    f.put('barrel', tube((0.19, y, 0.12), (0.19, y + 0.10, 0.12), 0.014, 0.018, 4), WOOD)
    f.put('barrel', box((0.03, y + 0.20, 0.26), 0.05, 0.24, 0.07), IRON)
    f.put('frame', box((0, 0.60, 0.40), 0.20, 0.10, 0.20), IRON)
    for s in (-1, 1): f.put('frame', box((s * 0.24, 0.46, 0.34), 0.13, 0.12, 0.18), WHITE, NATION1)
    muzzle_flash(f, (0, y, 1.02), 0.55)


def howitzer(f, color=(0.42, 0.46, 0.40), length=0.86, radius=0.38, shield=True, bore=0.062, tilt=-22):
    """Breech-loading gun with a recoil cylinder and shield"""
    _field_carriage(f, color, radius)
    lay = lambda solid: moved(solid, multiply(translation((0, 0.66, 0.40)), rotation(tilt, 0, 0)))
    f.put('barrel', lay(tube((0, 0.03, -0.24), (0, 0.03, length), bore * 1.35, bore, 8)), color)
    f.put('barrel', lay(tube((0, 0.03, length - 0.01), (0, 0.03, length + 0.05), bore * 1.35, bore * 1.35, 8)), scale(color, 0.8))
    f.put('barrel', lay(tube((0, 0.03, length + 0.045), (0, 0.03, length + 0.054), bore * 0.8, bore * 0.8, 7)), (0.05, 0.05, 0.05))
    f.put('barrel', lay(box((0, 0.03, -0.29), 0.17, 0.17, 0.15)), IRON)
    f.put('frame', lay(tube((0, -0.085, -0.16), (0, -0.085, length * 0.62), 0.045, 0.045, 6)), scale(color, 0.75))
    if shield:
        for s in (-1, 1):
            f.put('frame', skin([[(s * 0.09, 0.42, 0.58), (s * 0.40, 0.40, 0.52)], [(s * 0.09, 0.98, 0.50), (s * 0.38, 0.94, 0.44)]], close=False, caps=False), color)
            f.put('frame', skin([[(s * 0.13, 0.64, 0.560), (s * 0.34, 0.63, 0.525)], [(s * 0.13, 0.78, 0.540), (s * 0.34, 0.77, 0.505)]], close=False, caps=False), WHITE, NATION1)
    up = tuple(sum(v) for v in zip((0, 0.66, 0.40), (0, 0.03 + sin(-tilt * pi / 180) * length, cos(tilt * pi / 180) * length)))
    muzzle_flash(f, up, 1.0, toward=(0, sin(-tilt * pi / 180), cos(tilt * pi / 180)))
    for i in range(3): f.put('frame', tube((0.34 + 0.08 * i, 0.0, -0.32), (0.34 + 0.08 * i, 0.22, -0.32), 0.034, 0.030, 6), BRONZE)
