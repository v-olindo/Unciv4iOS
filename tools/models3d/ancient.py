"""
Gear of the other Ancient and Classical units: barbarians, the soldiers of single nations, great people and clergy, the ram, boats.
Like early.py: what each carries is large and has colours of its own. Notes on the real things: docs/ios-port/Unit-models.md.
"""
from math import cos, pi, sin
import armour
import early
import geometry
import kit
import outfits
import ships
from early import BRASS, CLAY, ROPE, SACK, TIMBER, WICKER, who
from figure import NATION1, NATION2, PLAIN
from geometry import Fur, Leather, Metal, add, ball, box, moved, multiply, plate, ring_points, rotation, scale, skin, translation, tube
from rigs import RAM_AXLES, RAM_LOG

WOLF, WOLF_PALE, BEAR, FOX = Fur((0.66, 0.60, 0.52)), Fur((0.88, 0.84, 0.77)), Fur((0.50, 0.33, 0.20)), Fur((0.76, 0.44, 0.20))
BONE, IVORY = (0.92, 0.87, 0.74), (0.95, 0.91, 0.80)


class only:
    """with only(f): what is too small to be seen from afar"""
    def __init__(self, f): self.f = f
    def __enter__(self): self.was, self.f.fine = self.f.fine, True
    def __exit__(self, *_): self.f.fine = self.was


# --- On the body

def baldric(f, color=kit.LEATHER, team=PLAIN, wide=0.046, out=0.030, side=1, studs=None):
    """A strap from one shoulder to the other hip, all the way round. [side] 1: from the right shoulder to the left hip."""
    def on(a, dy):
        k = sin(a) * side
        y = 1.265 - 0.185 * k + dy
        if geometry.LEVEL:
            from real import _round_trunk
            return _round_trunk(y, out, a)
        return (0.185 * sin(a), y, 0.150 * cos(a))
    n = 26
    def belt():
        rows = [[on(2 * pi * i / n, d) for i in range(n)] for d in (-wide / 2, wide / 2)]
        solid = []
        for i in range(n):
            j = (i + 1) % n
            for t in ((rows[0][i], rows[0][j], rows[1][j]), (rows[0][i], rows[1][j], rows[1][i])):
                m = geometry.cross(geometry.sub(t[1], t[0]), geometry.sub(t[2], t[0]))
                c = ((t[0][0] + t[1][0] + t[2][0]) / 3, 0, (t[0][2] + t[1][2] + t[2][2]) / 3)
                solid.append(geometry.flat(*(t if geometry.dot(m, c) > 0 else (t[0], t[2], t[1]))))
        f.put('torso', solid, color, team)
        if studs:
            with only(f):
                for i in range(-4, 5):
                    f.put('torso', ball(on(0.24 * i, 0), 0.011, 0.011, 0.009, 6, 4), studs)
    f.later(3, belt)


def wolf_hood(f, color=WOLF, pale=WOLF_PALE):
    """The beast's own head over the brow, its skin down the back"""
    if geometry.LEVEL:
        from sculpt import both, carve, chain, ell, melt
        from real import _hair
        skull = melt(0.03, carve(0.012, ell((0, 1.700, -0.030), 0.112, 0.118, 0.130), ell((0, 1.600, 0.110), 0.068, 0.078, 0.095), ell((0, 1.625, 0.010), 0.082, 0.095, 0.086)),
                     chain([(0, 1.775, 0.050, 0.066, 0.044), (0, 1.760, 0.130, 0.046, 0.034), (0, 1.742, 0.205, 0.030, 0.024)]), *both(lambda s: chain([(s * 0.070, 1.790, -0.030, 0.034, 0.020), (s * 0.090, 1.880, -0.040, 0.008)])),
                     *both(lambda s: chain([(s * 0.098, 1.64, -0.02, 0.026, 0.060), (s * 0.100, 1.54, 0.00, 0.030, 0.060), (s * 0.090, 1.47, 0.05, 0.022, 0.040)])), ell((0, 1.560, -0.100), 0.110, 0.130, 0.060))
        _hair(f, skull, color, 620, f'wolf{tuple(color)}')
    else:
        f.put('head', ball((0, 1.700, -0.03), 0.118, 0.118, 0.128, 8, 5), color)
        f.put('head', tube((0, 1.775, 0.05), (0, 1.742, 0.215), 0.056, 0.026, 6), color)
    for s in (-1, 1):
        f.put('head', ball((s * 0.036, 1.800, 0.098), 0.012, 0.011, 0.014, 7, 5), (0.95, 0.72, 0.16))
        f.put('head', tube((s * 0.022, 1.728, 0.190), (s * 0.022, 1.690, 0.196), 0.009, 0.001, 5), IVORY)
        with only(f): f.put('head', tube((s * 0.036, 1.735, 0.155), (s * 0.036, 1.712, 0.157), 0.008, 0.001, 5), IVORY)
    f.put('head', ball((0, 1.750, 0.228), 0.017, 0.014, 0.013, 7, 5), Fur((0.10, 0.08, 0.08)))


def shaggy_cape(f, color=WOLF, pale=WOLF_PALE, length=0.66):
    """Skins sewn together, in rows of tufts, down the back to the calves"""
    early.pelt(f, color, pale)
    for row in range(4):
        y, wide = 1.34 - 0.19 * row * length / 0.60, 0.215 + 0.028 * row
        for i in range(6):
            a = pi + (i - 2.5) * 0.36 + (0.18 if row % 2 else 0)
            p = (wide * sin(a), y, (wide * 0.72 + 0.030) * cos(a) - 0.012 * row)
            q = ((wide + 0.022) * sin(a), y - 0.225, (wide * 0.72 + 0.062) * cos(a) - 0.014 * row)
            f.put('torso', tube(p, q, 0.052, 0.020, 6, 0.6), scale(color, (0.78, 1.06, 0.92)[(i + row) % 3]))


def bone_necklace(f):
    for i in range(9):
        a = (i - 4) * 0.27
        x, y, z = 0.128 * sin(a), 1.425 - 0.085 * cos(a), 0.075 + 0.090 * cos(a)
        f.put('torso', tube((x, y, z), (x * 1.06, y - 0.060, z + 0.012), 0.014, 0.003, 5), BONE)


def face_paint(f, team=NATION2):
    """A broad band over the eyes, and stripes on the arms"""
    f.put('head', skin([[(0.0885 * sin(a), y, 0.006 + 0.1035 * cos(a)) for a in (-1.0 + 2.0 * i / 8 for i in range(9))] for y in (1.632, 1.662)], close=False, caps=False), kit.WHITE, team)
    for s, side in ((-1, 'R'), (1, 'L')):
        for y in (1.325, 1.275): f.put('arm' + side, tube((s * 0.2255, y, 0), (s * 0.2285, y - 0.028, 0), 0.0640, 0.0615, 10, caps=False), kit.WHITE, team)


def wrapped_shins(f, color=WOLF):
    """Fur tied round the shins with thongs"""
    for s, side in ((-1, 'R'), (1, 'L')):
        f.put('shin' + side, tube((s * 0.111, 0.44, 0), (s * 0.111, 0.10, 0.002), 0.074, 0.066, 9), color)
        with only(f):
            for y in (0.38, 0.28, 0.18): f.put('shin' + side, tube((s * 0.111, y, 0), (s * 0.111, y - 0.018, 0), 0.077, 0.077, 9, caps=False), kit.LEATHER)


# --- In the hands of barbarians

def spiked_club(f):
    """A root as thick as a thigh, iron spikes driven through it"""
    at = kit._in_right_hand((12, 0, 10))
    f.hold('foreR', tube((0, -0.22, 0), (0, 0.18, 0), 0.0215, 0.0330, 8), TIMBER, at=at)
    f.hold('foreR', tube((0, 0.18, 0), (0, 0.56, 0), 0.0330, 0.0880, 10), TIMBER, at=at)
    f.hold('foreR', ball((0, 0.57, 0), 0.090, 0.060, 0.090, 10, 6), scale(TIMBER, 0.85), at=at)
    for y, r in ((0.335, 0.064), (0.505, 0.088)): f.hold('foreR', tube((0, y, 0), (0, y + 0.030, 0), r, r + 0.005, 10, caps=False), armour.DARK_STEEL, at=at)
    for i in range(12):
        a, y = i * 2.4, 0.285 + 0.025 * i
        r = 0.050 + 0.16 * (y - 0.285)
        f.hold('foreR', tube((r * cos(a), y, r * sin(a)), ((r + 0.070) * cos(a), y + 0.012, (r + 0.070) * sin(a)), 0.017, 0.001, 5), Metal((0.66, 0.66, 0.68)), at=at)
    with only(f):
        for i in range(5): f.hold('foreR', tube((0, -0.12 + 0.036 * i, 0), (0, -0.095 + 0.036 * i, 0), 0.0285, 0.0285, 8, caps=False), kit.LEATHER, at=at)


def jawbone_axe(f):
    """A crude iron head in a split haft, teeth and tails hanging from it"""
    early.big_axe(f, Metal((0.52, 0.53, 0.56)))
    at = kit._in_right_hand((8, -90, 8))
    for dx, long in ((-0.03, 0.17), (-0.055, 0.12)): f.hold('foreR', tube((dx, 0.36, 0.02), (dx - 0.02, 0.36 - long, 0.03), 0.022, 0.006, 6), FOX, at=at)


def plank_shield(f, radius=0.34):
    """Boards nailed together, no two alike, hacked at the rim, a claw mark painted over them"""
    at = kit._on_left_arm(0.0)
    edges = [-1.0, -0.62, -0.20, 0.22, 0.60, 1.0]
    for i, (a, b) in enumerate(zip(edges, edges[1:])):
        a, b = a + 0.015, b - 0.015
        high = [(1 - min(0.97, abs(x)) ** 2) ** 0.5 for x in (a, b)]
        top, low = (0.02, -0.05, 0.03, -0.02, 0.04)[i], (-0.03, 0.04, -0.02, 0.05, -0.01)[i]
        board = [(a * radius, -high[0] * radius + low * 0.5), (b * radius, -high[1] * radius + low), (b * radius, high[1] * radius + top), (a * radius, high[0] * radius + top * 0.5)]
        f.hold('foreL', plate(board, 0.026), scale(Leather((0.60, 0.43, 0.26)), (0.80, 1.08, 0.92, 1.16, 0.84)[i]), at=at)
    for y in (-0.17, 0.17): f.hold('foreL', box((0, y, -0.022), radius * 1.55, 0.050, 0.020), kit.DARK_WOOD, at=at)
    for i in range(3):
        x = (i - 1) * 0.105
        claw = [(x - 0.016, 0.20), (x + 0.040, 0.235), (x + 0.018, 0.0), (x - 0.055, -0.24), (x - 0.040, 0.0)][::-1]
        f.hold('foreL', moved(plate(claw, 0.008), translation((0, 0, 0.017))), kit.WHITE, NATION2, at=at)
    f.hold('foreL', plate(ring_points(0.100, 0.100, 14), 0.014, 0.020), Metal((0.48, 0.49, 0.52)), at=multiply(at, translation((0, 0, 0.022))))
    f.hold('foreL', ball((0, 0, 0.046), 0.062, 0.062, 0.042, 11, 6), Metal((0.66, 0.66, 0.68)), at=at)
    with only(f):
        for i in range(8):
            a = 2 * pi * i / 8 + 0.2
            f.hold('foreL', ball((radius * 0.80 * cos(a), radius * 0.80 * sin(a), 0.018), 0.014, 0.014, 0.010, 6, 4), Metal((0.66, 0.66, 0.68)), at=at)


ragged = outfits._shield(plank_shield)


# --- Soldiers of single nations

def pilum(f):
    """Long iron shank out of a wooden block on an ash shaft"""
    at = kit._in_right_hand((4, 0, 3))
    f.hold('foreR', tube((0, -0.76, 0), (0, 0.44, 0), 0.0190, 0.0210, 8), TIMBER, at=at)
    f.hold('foreR', skin([[(-0.030, 0.42, -0.016), (0.030, 0.42, -0.016), (0.030, 0.42, 0.016), (-0.030, 0.42, 0.016)][::-1], [(-0.020, 0.60, -0.012), (0.020, 0.60, -0.012), (0.020, 0.60, 0.012), (-0.020, 0.60, 0.012)][::-1]]), scale(TIMBER, 0.7), at=at)
    f.hold('foreR', tube((0, 0.58, 0), (0, 1.16, 0), 0.0105, 0.0095, 6), armour.STEEL, at=at)
    f.hold('foreR', tube((0, 1.14, 0), (0, 1.29, 0), 0.0240, 0.001, 4), armour.STEEL, at=at)
    f.hold('foreR', tube((0, -0.72, 0), (0, -0.88, 0), 0.0230, 0.003, 7), armour.STEEL, at=at)


def pomegranate(f):
    """The silver fruit at the foot of the guard's spear"""
    at = kit._in_right_hand((4, 0, 3))
    f.hold('foreR', ball((0, -0.84, 0), 0.046, 0.050, 0.046, 10, 6), armour.SILVER, at=at)
    f.hold('foreR', tube((0, -0.88, 0), (0, -0.93, 0), 0.016, 0.030, 7), armour.SILVER, at=at)


def stone_pouch(f):
    """Bag of sling stones at the left hip, its strap, stones on top"""
    f.put('hips', ball((0.225, 0.90, 0.03), 0.090, 0.115, 0.085, 10, 6), Leather((0.58, 0.38, 0.22)))
    for dx, dz in ((-0.02, 0.03), (0.03, -0.01), (-0.01, -0.03)): f.put('hips', ball((0.225 + dx, 1.000, 0.03 + dz), 0.033, 0.030, 0.033, 7, 4), (0.72, 0.70, 0.66))
    baldric(f, Leather((0.50, 0.32, 0.18)), side=1)


def war_sling(f):
    """Braided wool with a stone as large as an egg in its cradle"""
    x, y, z = kit.HAND_R
    for s in (-1, 1):
        last = (x + s * 0.008, y, z)
        for i in range(5):
            k = (i + 1) / 5
            here = (x + s * (0.008 + 0.050 * sin(k * 2.2)), y - 0.46 * k, z + 0.05 * k)
            f.hold('foreR', tube(last, here, 0.0095, 0.0095, 5, caps=False), ROPE if i % 2 else kit.WHITE, PLAIN if i % 2 else NATION2)
            last = here
    f.hold('foreR', ball((x, y - 0.485, z + 0.05), 0.072, 0.034, 0.050, 9, 5), kit.LEATHER)
    f.hold('foreR', ball((x, y - 0.462, z + 0.05), 0.046, 0.042, 0.042, 9, 6), (0.74, 0.72, 0.68))


def thrower_and_darts(f):
    """Atlatl with a feathered dart on its hook, a sheaf of darts in the other hand"""
    at = kit._in_right_hand((66, 0, 0))
    shaft = Leather((0.86, 0.72, 0.48))
    f.hold('foreR', tube((0, -0.44, -0.024), (0, 0.10, -0.024), 0.026, 0.024, 7), kit.DARK_WOOD, at=at)
    f.hold('foreR', ball((0, -0.44, 0.0), 0.020, 0.026, 0.030, 7, 5), BONE, at=at)
    for s in (-1, 1): f.hold('foreR', plate(ring_points(0.032, 0.032, 9), 0.014), BONE, at=multiply(at, translation((s * 0.036, 0.0, -0.024))))
    def dart(hand, at, low, high):
        f.hold(hand, tube((0, low, 0), (0, high, 0), 0.0115, 0.0115, 6), shaft, at=at)
        f.hold(hand, plate([(-0.030, high - 0.01), (0.030, high - 0.01), (0.0, high + 0.14)], 0.014, 0.008), kit.BLACK, at=at)
        for turn in (0, 90): f.hold(hand, moved(plate([(-0.046, low + 0.05), (0.046, low + 0.05), (0.030, low + 0.20), (-0.030, low + 0.20)], 0.006), rotation(0, turn, 0)), kit.WHITE, NATION1, at=at)
    dart('foreR', multiply(at, translation((0, 0, 0.020))), -0.42, 0.92)
    for i, dx in enumerate((-0.05, 0.0, 0.05)): dart('foreL', multiply(translation((kit.HAND_L[0] + dx * 0.4, kit.HAND_L[1], kit.HAND_L[2])), rotation(0, 30 * i, -dx * 90)), -0.42, 0.78 + 0.05 * (i % 2))


def patu(f, color=Metal((0.16, 0.34, 0.26))):
    """Short flat club of greenstone"""
    at = kit._in_right_hand((20, -40, 16))
    f.hold('foreR', plate([(-0.022, -0.08), (0.022, -0.08), (0.026, 0.08), (0.064, 0.20), (0.054, 0.31), (0.0, 0.35), (-0.054, 0.31), (-0.064, 0.20), (-0.026, 0.08)], 0.026, 0.010), color, at=at)
    f.hold('foreR', ball((0, -0.095, 0), 0.032, 0.022, 0.022, 8, 5), color, at=at)


def quiver_at_hip(f, color=Leather((0.56, 0.28, 0.14)), at=None):
    """Open quiver of riders, arrows with their feathers up, and a tassel"""
    at = at or multiply(translation((-0.245, 0.96, -0.08)), rotation(-30, 0, 4))
    f.put('hips', moved(tube((0, -0.30, 0), (0, 0.18, 0), 0.062, 0.092, 9), at), color)
    for y in (-0.26, 0.13): f.put('hips', moved(tube((0, y, 0), (0, y + 0.034, 0), 0.070 if y < 0 else 0.096, 0.070 if y < 0 else 0.097, 9, caps=False), at), kit.WHITE, NATION2)
    for i in range(6):
        a = 2 * pi * i / 6
        x, z = 0.052 * cos(a), 0.052 * sin(a)
        f.put('hips', moved(tube((x, 0.14, z), (x * 1.25, 0.32, z * 1.25), 0.008, 0.008, 5), at), Leather((0.86, 0.72, 0.48)))
        f.put('hips', moved(moved(box((0, 0, 0), 0.060, 0.100, 0.010), rotation(0, 50 * i, 0)), multiply(at, translation((x * 1.25, 0.31, z * 1.25)))), kit.WHITE, NATION1 if i % 2 else PLAIN)


def wicker_eight(f):
    """Violin-shaped guard's shield: willow bound in leather, the rods showing, a silver boss with a ring of small ones"""
    at = kit._on_left_arm(-0.02)
    half = [(0.0, 0.47), (0.12, 0.45), (0.215, 0.38), (0.255, 0.27), (0.225, 0.14), (0.140, 0.0), (0.225, -0.14), (0.255, -0.27), (0.215, -0.38), (0.12, -0.45), (0.0, -0.47)]
    outline = half[::-1] + [(-x, y) for x, y in half[1:-1]]
    f.hold('foreL', plate(outline, 0.022, 0.030), kit.WHITE, NATION1, at=at)
    f.back_of(lambda: f.hold('foreL', moved(plate([(x * 0.97, y * 0.97) for x, y in outline], 0.012), translation((0, 0, -0.018))), WICKER, at=at))
    for a, b in zip(outline, outline[1:] + outline[:1]): f.hold('foreL', tube((*a, 0.004), (*b, 0.004), 0.018, 0.018, 6, caps=False), Leather((0.72, 0.50, 0.26)), at=at)
    for y in (-0.36, -0.28, -0.20, 0.20, 0.28, 0.36): f.hold('foreL', tube((-0.19, y, 0.034), (0.19, y, 0.034), 0.012, 0.012, 5), WICKER, at=at)
    f.hold('foreL', ball((0, 0, 0.044), 0.080, 0.080, 0.040, 12, 6), armour.SILVER, at=at)
    for y in (-0.28, 0.28): f.hold('foreL', ball((0, y, 0.044), 0.046, 0.046, 0.024, 10, 5), armour.SILVER, at=at)


wicker = outfits._shield(wicker_eight)


def car_fittings(f, metal=BRASS):
    """Nave caps and linch pins on the wheels, bosses along the rail, spears and a quiver in their case"""
    from rigs import CHARIOT_AXLE, CHARIOT_FLOOR
    x, y, z = CHARIOT_AXLE
    for s in (-1, 1):
        f.put('axle', tube((s * 0.52, y, z), (s * 0.62, y, z), 0.056, 0.042, 11), scale(metal, 0.85))
        f.put('car', moved(tube((0, -0.24, 0), (0, 0.24, 0), 0.062, 0.088, 9), multiply(translation((s * 0.475, 0.78, z + 0.18)), rotation(28, 0, 0))), Leather((0.56, 0.28, 0.14)))
        for i in range(4):
            dx, dz = 0.034 * cos(i * 1.6), 0.034 * sin(i * 1.6)
            at = multiply(translation((s * 0.475 + dx, 0.78, z + 0.18 + dz)), rotation(28, 0, 0))
            f.put('car', moved(tube((0, 0.18, 0), (0, 0.50 + 0.04 * (i % 2), 0), 0.010, 0.010, 5), at), Leather((0.86, 0.72, 0.48)))
            f.put('car', moved(box((0, 0.48, 0), 0.056, 0.100, 0.012), multiply(at, rotation(0, 45 * i, 0))), kit.WHITE, NATION2)
    for i in range(7):
        a = (i - 3) * 0.33
        f.put('car', ball((0.40 * sin(a) * 1.06, CHARIOT_FLOOR + 0.26, z + 0.16 + 0.345 * cos(a)), 0.030, 0.030, 0.026, 8, 5), metal)


def tusk_rings(f):
    """Gilt bands and points on the tusks"""
    for s in (-1, 1):
        f.put('neck', tube((s * 0.200, 1.045, 1.265), (s * 0.204, 1.015, 1.315), 0.054, 0.053, 9, caps=False), armour.GOLD)


# --- Great people and clergy

class for_robe:
    """Meanwhile of a culture's dress only skin, hair and beard are drawn: a robe goes over the rest"""
    WORN = ((kit, ('cloak', 'shoulder_wrap', 'tunic', 'kilt', 'belt', 'sash_panel', 'hem_squares', 'hem_band', 'loincloth', 'trousers', 'fringe', 'legging_fringe', 'necklace')), (armour, ('fringed_wrap', 'caftan')))

    def __enter__(self):
        self.kept = [(module, name, getattr(module, name)) for module, names in self.WORN for name in names]
        for module, name, _ in self.kept: setattr(module, name, lambda *a, **k: None)

    def __exit__(self, *_):
        for module, name, was in self.kept: setattr(module, name, was)


def toga(f, color=kit.WHITE, team=NATION1, border=NATION2):
    """A mantle wound under the right arm and over the left shoulder, hanging to the shins on the left"""
    def fold(rows): return geometry.smooth(skin(rows, close=False, caps=False))
    rows = []
    for k in range(7):
        t = k / 6
        row = []
        for i in range(17):
            a = -2.6 + 4.6 * i / 16
            r = 0.215 + 0.050 * t + 0.010 * cos(a * 9 + k)
            row.append((r * sin(a), 1.20 - 0.66 * t + 0.16 * sin(a) * (1 - 0.5 * t) + 0.02 * cos(3 * a), 0.006 + r * 0.84 * cos(a)))
        rows.append(row)
    f.put('hips', fold(rows[::-1]), color, team)
    f.put('hips', fold([[(x * 1.012, y - 0.045, z * 1.012) for x, y, z in rows[-1]], [(x * 1.012, y + 0.010, z * 1.012) for x, y, z in rows[-1]]]), kit.WHITE, border)
    kit.shoulder_wrap(f, color, team, 0.022)


def painted_jar(f, color=CLAY, dark=(0.16, 0.10, 0.08)):
    """The work in hand: a two-handled vase under the left arm, half of its figures painted"""
    at = multiply(translation((0.275, 1.09, 0.110)), rotation(10, 0, -12))  # held against the side, whatever the arm does
    rows = [(-0.20, 0.050), (-0.185, 0.066), (-0.16, 0.046), (-0.10, 0.092), (0.00, 0.138), (0.08, 0.142), (0.15, 0.108), (0.19, 0.056), (0.27, 0.050), (0.30, 0.076)]
    tones = [dark, dark, color, color, color, color, dark, dark, dark]
    for (a, c) in zip(zip(rows, rows[1:]), tones): f.put('torso', moved(geometry.smooth(skin([[(r * sin(2 * pi * i / 16), y, r * cos(2 * pi * i / 16)) for i in range(16)] for y, r in a], caps=False)), at), c)
    for y, r, h, team in ((0.015, 0.1400, 0.018, NATION1), (0.100, 0.1385, 0.022, NATION2), (-0.085, 0.1010, 0.014, NATION1)): f.put('torso', moved(tube((0, y, 0), (0, y + h, 0), r + 0.003, r + 0.002, 16, caps=False), at), kit.WHITE, team)
    with only(f):
        for i in range(9):
            a = 2 * pi * i / 9
            f.put('torso', moved(ball((0.143 * sin(a), 0.066, 0.143 * cos(a)), 0.016, 0.026, 0.008, 6, 4), at), dark)
    for s in (-1, 1):
        last = (s * 0.054, 0.26, 0)
        for p in ((s * 0.118, 0.25, 0), (s * 0.140, 0.18, 0), (s * 0.118, 0.11, 0)):
            f.put('torso', moved(tube(last, p, 0.014, 0.014, 6), at), dark)
            last = p


def long_brush(f):
    at = kit._in_right_hand((40, 0, 16))
    f.hold('foreR', tube((0, -0.18, 0), (0, 0.28, 0), 0.013, 0.015, 7), TIMBER, at=at)
    f.hold('foreR', tube((0, 0.26, 0), (0, 0.31, 0), 0.021, 0.024, 8), BRASS, at=at)
    f.hold('foreR', tube((0, 0.31, 0), (0, 0.43, 0), 0.026, 0.002, 8), kit.WHITE, NATION1, at=at)


def paint_pots(f):
    """Shells of pigment and a mallet at the belt"""
    for i, c in enumerate(((0.80, 0.22, 0.14), (0.16, 0.36, 0.66), (0.94, 0.74, 0.20))):
        a = -0.95 + 0.42 * i
        x, z = 0.215 * sin(a), 0.190 * cos(a)
        f.put('hips', tube((x, 0.90, z), (x, 0.975, z), 0.034, 0.042, 8), (0.90, 0.82, 0.66))
        f.put('hips', tube((x, 0.970, z), (x, 0.985, z), 0.036, 0.036, 8), c)


def great_sphere(f):
    """The circles of the heavens on a handle, as large as a head"""
    at = kit._in_right_hand((6, 0, 8))
    f.hold('foreR', tube((0, -0.10, 0), (0, 0.16, 0), 0.020, 0.016, 8), kit.DARK_WOOD, at=at)
    f.hold('foreR', tube((0, 0.15, 0), (0, 0.19, 0), 0.034, 0.022, 9), BRASS, at=at)
    centre = multiply(at, translation((0, 0.39, 0)))
    def hoop(r, thick, turn, color, wide=1.0):
        n = 22
        p = [(r * cos(2 * pi * i / n), 0, r * sin(2 * pi * i / n)) for i in range(n)]
        solid = []
        for i in range(n):
            a, b = p[i], p[(i + 1) % n]
            solid += skin([[(a[0] * k, h, a[2] * k) for k, h in ((1, -thick * wide), (1 + thick / r, -thick * wide), (1 + thick / r, thick * wide), (1, thick * wide))], [(b[0] * k, h, b[2] * k) for k, h in ((1, -thick * wide), (1 + thick / r, -thick * wide), (1 + thick / r, thick * wide), (1, thick * wide))]], caps=False)
        f.hold('foreR', moved(solid, rotation(*turn)), color, at=centre)
    hoop(0.190, 0.013, (90, 0, 0), armour.GOLD)
    hoop(0.186, 0.013, (0, 0, 0), armour.GOLD)
    hoop(0.182, 0.012, (24, 0, 12), armour.GOLD, 2.0)
    hoop(0.178, 0.011, (90, 90, 0), armour.GOLD)
    f.hold('foreR', ball((0, 0, 0), 0.052, 0.052, 0.052, 11, 7), (0.18, 0.40, 0.66), at=centre)
    f.hold('foreR', tube((0, -0.215, 0), (0, 0.215, 0), 0.008, 0.008, 5), armour.GOLD, at=centre)


def wide_scroll(f, paper=(0.95, 0.90, 0.76)):
    """Papyrus, unrolled, with lines of writing and a figure"""
    at = multiply(translation(add(kit.HAND_L, (-0.02, 0.10, 0.08))), rotation(-44, 14, 0))
    rows = [[(x, y, 0.016 * cos(y * 16)) for x in (-0.17, 0.17)] for y in (-0.16, -0.08, 0.0, 0.08, 0.16)]
    f.hold('foreL', early._front(skin(rows, close=False, caps=False)) + early._front(skin(rows, close=False, caps=False), -1), paper, at=at)
    for y in (-0.175, 0.175):
        f.hold('foreL', tube((-0.18, y, 0.0), (0.18, y, 0.0), 0.030, 0.030, 9), scale(paper, 0.86), at=at)
        for s in (-1, 1): f.hold('foreL', tube((s * 0.18, y, 0), (s * 0.235, y, 0), 0.014, 0.017, 7), kit.DARK_WOOD, at=at)
    with only(f):
        for i in range(6): f.hold('foreL', box((0.03 if i < 3 else 0.0, 0.10 - 0.040 * i, 0.021), 0.16 if i < 3 else 0.25, 0.013, 0.004), (0.26, 0.18, 0.13), at=at)
        f.hold('foreL', plate([(-0.135, 0.02), (-0.060, 0.02), (-0.097, 0.10)], 0.004), (0.66, 0.20, 0.14), at=multiply(at, translation((0, 0, 0.020))))


def carpet_pack(f):
    """Rolls of dyed cloth across the shoulders, higher than the head, a chest below them"""
    z = -0.26
    f.put('torso', box((0, 1.13, z), 0.36, 0.26, 0.20), Leather((0.56, 0.36, 0.20)))
    for x in (-0.13, 0.13): f.put('torso', box((x, 1.13, z), 0.035, 0.27, 0.212), BRASS)
    for y, x, r, color, team in ((1.36, 0.0, 0.085, kit.WHITE, NATION1), (1.50, -0.02, 0.078, (0.84, 0.34, 0.20), PLAIN), (1.63, 0.03, 0.072, kit.WHITE, NATION2)):
        f.put('torso', tube((x - 0.31, y, z), (x + 0.31, y, z), r, r, 11), color, team)
        for s in (-1, 1):
            f.put('torso', tube((x + s * 0.305, y, z), (x + s * 0.318, y, z), r * 0.66, r * 0.66, 10), scale(color, 0.72), team)
            f.put('torso', tube((x + s * 0.205, y, z), (x + s * 0.225, y, z), r + 0.006, r + 0.006, 11, caps=False), ROPE)
            with only(f):
                for i in range(6): f.put('torso', tube((x + s * 0.315, y + r * 0.85 * cos(i * 1.05), z + r * 0.85 * sin(i * 1.05)), (x + s * 0.350, y - 0.02 + r * 0.9 * cos(i * 1.05), z + r * 0.9 * sin(i * 1.05)), 0.008, 0.005, 4), (0.95, 0.88, 0.66))
    for s in (-1, 1): f.put('torso', box((s * 0.115, 1.34, 0.135), 0.036, 0.28, 0.018), kit.LEATHER)


def great_scales(f):
    """Beam balance with pans as wide as plates: gold in one, weights in the other"""
    x, y, z = kit.HAND_R
    f.hold('foreR', tube((x, y - 0.03, z), (x, y + 0.20, z), 0.014, 0.014, 7), BRASS)
    f.hold('foreR', tube((x - 0.25, y + 0.20, z), (x + 0.25, y + 0.20, z), 0.015, 0.015, 7), BRASS)
    f.hold('foreR', ball((x, y + 0.235, z), 0.026, 0.034, 0.018, 8, 5), BRASS)
    for s in (-1, 1):
        px, py = x + s * 0.24, y - 0.15
        for i in range(3):
            a = 2 * pi * i / 3
            f.hold('foreR', tube((px, y + 0.20, z), (px + 0.090 * cos(a), py, z + 0.090 * sin(a)), 0.006, 0.006, 4, caps=False), BRASS)
        f.hold('foreR', tube((px, py - 0.030, z), (px, py, z), 0.055, 0.098, 12), BRASS)
    for i in range(6): f.hold('foreR', ball((x - 0.24 + 0.042 * cos(i * 1.1), y - 0.135 + 0.012 * (i % 2), z + 0.042 * sin(i * 1.1)), 0.030, 0.016, 0.030, 7, 4), armour.GOLD)
    for dx in (-0.030, 0.032): f.hold('foreR', tube((x + 0.24 + dx, y - 0.15, z), (x + 0.24 + dx, y - 0.085, z), 0.026, 0.018, 8), armour.DARK_STEEL)


def groma(f):
    """The builder's cross-staff: four plumb lines from a cross of wood with bronze at its ends"""
    at = kit._in_right_hand((3, 20, 3))
    f.hold('foreR', tube((0, -0.80, 0), (0, 0.78, 0), 0.020, 0.018, 8), TIMBER, at=at)
    f.hold('foreR', tube((0, -0.78, 0), (0, -0.90, 0), 0.025, 0.004, 7), armour.DARK_STEEL, at=at)
    for turn in (0, 90):
        bar = multiply(translation((0, 0.79, 0)), rotation(0, turn, 0))
        f.hold('foreR', moved(box((0, 0, 0), 0.50, 0.034, 0.030), bar), TIMBER, at=at)
        for s in (-1, 1):
            f.hold('foreR', moved(box((s * 0.245, 0, 0), 0.045, 0.044, 0.040), bar), BRASS, at=at)
            f.hold('foreR', moved(tube((s * 0.235, -0.01, 0), (s * 0.235, -0.25, 0), 0.0048, 0.0048, 4, caps=False), bar), ROPE, at=at)
            f.hold('foreR', moved(tube((s * 0.235, -0.24, 0), (s * 0.235, -0.32, 0), 0.024, 0.002, 7), bar), BRASS, at=at)
    f.hold('foreR', ball((0, 0.825, 0), 0.030, 0.026, 0.030, 9, 5), BRASS, at=at)


def big_plans(f):
    """Three rolls under the left arm, one open at its end, and a square"""
    at = multiply(translation(add(kit.HAND_L, (0.0, 0.05, 0.03))), rotation(-20, 0, 62))
    paper = (0.95, 0.90, 0.76)
    for dx, dy, dz, color in ((0, 0, 0, paper), (0.06, 0.055, 0.02, scale(paper, 0.88)), (0.02, 0.015, 0.060, (0.80, 0.68, 0.48))): f.hold('foreL', tube((-0.27 + dx, dy, dz), (0.27 + dx, dy, dz), 0.035, 0.035, 10), color, at=at)
    for x in (-0.11, 0.13): f.hold('foreL', tube((x, 0.022, 0.024), (x + 0.03, 0.022, 0.024), 0.080, 0.080, 10, caps=False), kit.WHITE, NATION2, at=at)
    square = multiply(at, translation((-0.02, -0.07, 0.05)))
    f.hold('foreL', box((0, 0, 0), 0.40, 0.036, 0.016), BRASS, at=square)
    f.hold('foreL', box((-0.19, 0.11, 0), 0.036, 0.24, 0.016), BRASS, at=square)


def censer(f):
    """Bronze burner on chains, and the smoke of its incense"""
    x, y, z = add(kit.HAND_L, (0.01, 0, 0.02))
    for i in range(3):
        a = 2 * pi * i / 3
        f.hold('foreL', tube((x, y, z), (x + 0.060 * cos(a), y - 0.24, z + 0.060 * sin(a)), 0.006, 0.006, 4, caps=False), BRASS)
    rows = [(-0.36, 0.030), (-0.35, 0.052), (-0.31, 0.078), (-0.26, 0.082), (-0.255, 0.070), (-0.20, 0.048), (-0.165, 0.012)]
    for (h0, r0), (h1, r1) in zip(rows, rows[1:]): f.hold('foreL', tube((x, y + h0, z), (x, y + h1, z), r0, r1, 12, caps=h0 == -0.36), BRASS if h0 != -0.26 else kit.WHITE, PLAIN if h0 != -0.26 else NATION1)


def sun_staff(f):
    """Taller than its bearer, with a sun wheel at its top and ribbons below it"""
    at = kit._in_right_hand((3, 24, 3))
    f.hold('foreR', tube((0, -0.82, 0), (0, 0.86, 0), 0.022, 0.018, 8), TIMBER, at=at)
    top = multiply(at, translation((0, 1.01, 0)))
    n = 18
    for i in range(n):
        a, b = 2 * pi * i / n, 2 * pi * (i + 1) / n
        f.hold('foreR', tube((0.120 * cos(a), 0.120 * sin(a), 0), (0.120 * cos(b), 0.120 * sin(b), 0), 0.016, 0.016, 6, caps=False), BRASS, at=top)
    for i in range(4):
        a = pi * i / 4
        f.hold('foreR', tube((0.118 * cos(a), 0.118 * sin(a), 0), (-0.118 * cos(a), -0.118 * sin(a), 0), 0.009, 0.009, 5, caps=False), BRASS, at=top)
    f.hold('foreR', ball((0, 0, 0), 0.036, 0.036, 0.024, 9, 6), kit.WHITE, NATION2, at=top)
    f.hold('foreR', tube((0, 0.82, 0), (0, 0.90, 0), 0.032, 0.024, 8), BRASS, at=at)
    for s in (-1, 1): f.hold('foreR', moved(plate([(-0.020, 0.0), (0.020, 0.0), (0.034, -0.27), (0.0, -0.23), (-0.026, -0.27)], 0.008), multiply(translation((s * 0.030, 0.83, 0.02)), rotation(0, 0, s * 9))), kit.WHITE, NATION1, at=at)


def rays(f):
    """Behind the head, as large as a shield: a holy person of no particular faith"""
    at = translation((0, 1.690, -0.130))
    n = 24
    for i in range(n):
        a, b = 2 * pi * i / n, 2 * pi * (i + 1) / n
        f.put('head', moved(tube((0.205 * cos(a), 0.205 * sin(a), 0), (0.205 * cos(b), 0.205 * sin(b), 0), 0.015, 0.015, 6, caps=False), at), armour.GOLD)
    for i in range(16):
        a, long = 2 * pi * i / 16, 0.335 if i % 2 == 0 else 0.285
        ray = plate([(-0.022, 0.215), (0.022, 0.215), (0.0, long)], 0.010)
        f.put('head', moved(moved(ray, rotation(0, 0, a * 180 / pi)), at), armour.GOLD)


def stole(f):
    """Two long ends of the nation's cloth down the front, with a fringe"""
    for s in (-1, 1):
        rows = [[(s * (0.085 + dx), y, z) for dx in (-0.034, 0.034)] for y, z in ((0.58, 0.262), (0.80, 0.246), (1.02, 0.205), (1.22, 0.170), (1.42, 0.135), (1.49, 0.060))]
        f.put('torso', early._front(skin(rows[2:], close=False, caps=False)), kit.WHITE, NATION1)
        f.put('hips', early._front(skin(rows[:3], close=False, caps=False)), kit.WHITE, NATION1)
        f.put('hips', early._front(skin([[(x, y - 0.005, z + 0.003) for x, y, z in rows[0]], [(x, y + 0.055, z + 0.002) for x, y, z in rows[0]]], close=False, caps=False)), kit.WHITE, NATION2)


# Clay and slip of the painters: light and dark
WARES = {'-Mediterranean': ((0.86, 0.44, 0.20), (0.10, 0.07, 0.07)), '-EastAsia': ((0.90, 0.90, 0.86), (0.18, 0.30, 0.56)), '-Egypt': ((0.88, 0.76, 0.56), (0.24, 0.44, 0.62)), '-Mesoamerica': ((0.90, 0.60, 0.32), (0.52, 0.14, 0.10)),
         '-Andes': ((0.92, 0.74, 0.50), (0.46, 0.14, 0.12)), '-NearEast': ((0.84, 0.66, 0.44), (0.16, 0.32, 0.50)), '-NorthAmerica': ((0.84, 0.70, 0.52), (0.24, 0.16, 0.12)), '-Oceania': ((0.66, 0.40, 0.24), (0.92, 0.86, 0.72))}


# --- The ram

def hun_ram(f):
    """
    As Priscus describes them before Naissus: a beam hung by chains from timbers that lean together, its point of metal, on wheels, screened with woven willow and raw hides.
    Bones as in mounts.ram_shed: shed, two axles, ram.
    """
    oak, dark, iron = Leather((0.64, 0.46, 0.27)), Leather((0.42, 0.28, 0.17)), armour.DARK_STEEL
    x0, y0, z0 = RAM_LOG
    # Bed: two sills joined by cross beams
    for s in (-1, 1):
        f.put('shed', box((s * 0.37, 0.345, 0), 0.105, 0.110, 1.62), oak)
        for z in (-0.76, 0.76): f.put('shed', box((s * 0.37, 0.345, z), 0.118, 0.122, 0.050), iron)
    for z in (-0.72, 0.0, 0.72): f.put('shed', box((0, 0.320, z), 0.84, 0.080, 0.085), dark)
    # Three pairs of timbers leaning together, lashed at the top, and the ridge pole
    for z in (-0.66, 0.0, 0.66):
        for s in (-1, 1): f.put('shed', tube((s * 0.42, 0.34, z), (-s * 0.075, 1.50, z), 0.044, 0.034, 8), oak)
        for dy in (0, 0.035, 0.070): f.put('shed', tube((0, 1.285 + dy, z - 0.055), (0, 1.285 + dy, z + 0.055), 0.066, 0.066, 8, caps=False), ROPE)
    f.put('shed', tube((0, 1.355, -0.86), (0, 1.355, 0.86), 0.046, 0.046, 9), dark)
    # Roof. Hides in three rows like shingles, each a little different, short enough to show the beam below
    def slope(s, t, out): return (s * (0.045 + 0.395 * t + out * 0.94), 1.400 - 0.800 * t + out * 0.34)
    hides = (Leather((0.78, 0.58, 0.38)), Leather((0.56, 0.37, 0.23)), Fur((0.86, 0.78, 0.66)), Leather((0.68, 0.46, 0.28)), Fur((0.50, 0.33, 0.21)))
    for s in (-1, 1):
        for row, (t0, t1, count) in enumerate(((0.44, 0.84, 4), (0.20, 0.58, 3), (0.0, 0.32, 4))):
            for i in range(count):
                za, zb = -0.84 + 1.68 * i / count - 0.035, -0.84 + 1.68 * (i + 1) / count + 0.035
                out = 0.020 + 0.022 * row + 0.010 * (i % 2)
                n = 7
                ragged_ = [0.045 * sin(i * 3.1 + k * 2.3 + row) for k in range(n)]
                lines = []
                for t, sag in ((t0, 0.0), ((t0 + t1) / 2, 0.018), (t1, 0.004)):
                    line = []
                    for k in range(n):
                        z = za + (zb - za) * k / (n - 1)
                        x, y = slope(s, t + (ragged_[k] if t == t1 else 0), out - sag * sin(pi * k / (n - 1)))
                        line.append((x, y, z))
                    lines.append(line)
                sheet = skin(lines, close=False, caps=False)
                up = [geometry.flat(*(p for p, _ in t)) for t in sheet]
                up = [t if t[0][1][0] * s + t[0][1][1] > 0 else geometry.flat(t[0][0], t[2][0], t[1][0]) for t in up]
                painted = row == 1 and i == 1
                f.put('shed', geometry.smooth(up), kit.WHITE if painted else hides[(i * 2 + row * 3 + (s > 0)) % 5], NATION1 if painted else PLAIN)
                f.put('shed', [geometry.flat(*((p[0] - s * 0.016, p[1] - 0.010, p[2]) for p in (t[0][0], t[2][0], t[1][0]))) for t in up], scale(hides[1], 0.8))
                with only(f):
                    for z in (za + 0.05, zb - 0.05):
                        x, y = slope(s, t0 + 0.03, out + 0.008)
                        f.put('shed', ball((x, y, z), 0.016, 0.016, 0.016, 6, 4), BONE)
        # Willow screen below the hides, woven in and out
        for r in range(4):
            y = 0.44 + 0.055 * r
            for i in range(9):
                za, zb = -0.76 + 0.169 * i, -0.76 + 0.169 * (i + 1)
                bulge = 0.012 if (i + r) % 2 else -0.012
                f.put('shed', tube((s * (0.425 + bulge), y, za), (s * (0.425 + bulge), y, zb), 0.029, 0.029, 5, caps=False), scale(WICKER, 1.06 if (i + r) % 2 else 0.78))
    # A horned skull on the front gable and the nation's strips
    f.put('shed', ball((0, 1.235, 0.800), 0.062, 0.080, 0.050, 9, 6), BONE)
    f.put('shed', tube((0, 1.20, 0.82), (0, 1.095, 0.855), 0.046, 0.030, 8), BONE)
    for s in (-1, 1):
        f.put('shed', tube((s * 0.050, 1.285, 0.80), (s * 0.170, 1.325, 0.80), 0.026, 0.018, 7), scale(BONE, 0.82))
        f.put('shed', tube((s * 0.170, 1.325, 0.80), (s * 0.215, 1.440, 0.81), 0.018, 0.002, 7), scale(BONE, 0.62))
        f.put('shed', ball((s * 0.030, 1.245, 0.842), 0.016, 0.016, 0.012, 7, 4), (0.10, 0.07, 0.06))
        f.put('shed', moved(plate([(-0.035, 0.0), (0.035, 0.0), (0.045, -0.34), (0.0, -0.29), (-0.045, -0.34)], 0.010), multiply(translation((s * 0.20, 1.06, 0.80)), rotation(0, 0, s * 25))), kit.WHITE, NATION2)
    # The beam: a whole trunk, longer than its roof, banded; a ram's head of iron
    bark = Leather((0.58, 0.40, 0.24))
    f.put('ram', tube((0, y0, -0.98), (0, y0, 1.10), 0.092, 0.118, 12), bark)
    f.put('ram', tube((0, y0, -0.995), (0, y0, -0.975), 0.080, 0.093, 12), Leather((0.88, 0.72, 0.48)))
    for z in (-0.80, -0.30, 0.20, 0.80, 0.96): f.put('ram', tube((0, y0, z), (0, y0, z + 0.045), 0.112 + 0.012 * z, 0.113 + 0.012 * z, 12, caps=False), iron)
    f.put('ram', tube((0, y0, 1.06), (0, y0, 1.20), 0.138, 0.150, 14), iron)
    f.put('ram', tube((0, y0, 1.20), (0, y0, 1.30), 0.150, 0.116, 14), scale(armour.STEEL, 0.9))
    f.put('ram', tube((0, y0, 1.30), (0, y0 - 0.01, 1.44), 0.116, 0.020, 14), armour.STEEL)
    for z in (-0.55, 0.50):
        for s in (-1, 1): f.put('ram', tube((s * 0.085, y0 + 0.07, z), (s * 0.022, 1.32, z), 0.016, 0.016, 6), iron)
    # Wheels: solid discs of planks with iron tyres and big hubs
    for bone, at in (('axleF', RAM_AXLES[0]), ('axleB', RAM_AXLES[1])):
        f.put(bone, tube((-0.56, 0.24, at), (0.56, 0.24, at), 0.042, 0.042, 8), dark)
        for s in (-1, 1):
            f.put(bone, tube((s * 0.470, 0.24, at), (s * 0.535, 0.24, at), 0.222, 0.222, 18), scale(oak, 1.06))
            f.put(bone, tube((s * 0.463, 0.24, at), (s * 0.542, 0.24, at), 0.240, 0.240, 18, caps=False), iron)
            f.put(bone, skin([[(s * 0.542, 0.24 + r * cos(a), at + r * sin(a)) for a in (2 * pi * i / 18 * s for i in range(18))] for r in (0.240, 0.204)], caps=False), iron)
            for dz in (-0.09, 0.09): f.put(bone, box((s * 0.540, 0.24, at + dz), 0.022, 0.355, 0.050), scale(oak, 0.70))
            f.put(bone, tube((s * 0.535, 0.24, at), (s * 0.590, 0.24, at), 0.066, 0.052, 11), dark)


# --- Boats

def hatch(f, x, y, z, wide=0.20, long=0.26):
    """Grating over the hold, light bars over dark"""
    f.put('hull', box((x, y + 0.010, z), wide + 0.04, 0.024, long + 0.04), kit.DARK_WOOD)
    f.put('hull', box((x, y + 0.021, z), wide, 0.006, long), (0.10, 0.07, 0.05))
    for i in range(5): f.put('hull', box((x, y + 0.028, z + long * ((i + 0.5) / 5 - 0.5)), wide, 0.010, 0.018), scale(TIMBER, 1.15))
    for i in range(3): f.put('hull', box((x + wide * ((i + 0.5) / 3 - 0.5), y + 0.030, z), 0.016, 0.010, long), TIMBER)


def spear_rack(f, x, y, z, s=1):
    """Spears and a shield leaning on trestles"""
    for dz in (-0.16, 0.16):
        for dx in (-0.045, 0.045): f.put('hull', tube((x + dx, y, z + dz), (x, y + 0.15, z + dz), 0.010, 0.010, 5), TIMBER)
    for i in range(4): f.put('hull', tube((x - 0.03 + 0.020 * i, y + 0.145, z - 0.27), (x - 0.03 + 0.020 * i, y + 0.145, z + 0.25), 0.0085, 0.0085, 5), Leather((0.80, 0.62, 0.38)))
    for i in range(4): f.put('hull', tube((x - 0.03 + 0.020 * i, y + 0.145, z + 0.25), (x - 0.03 + 0.020 * i, y + 0.145, z + 0.33), 0.017, 0.001, 4), kit.BRONZE)
    at = multiply(translation((x + s * 0.055, y + 0.085, z)), rotation(0, s * 90, 0))
    f.put('hull', moved(plate(ring_points(0.085, 0.085, 14), 0.012, 0.020), at), kit.WHITE, NATION2)
    f.put('hull', moved(ball((0, 0, 0.026), 0.026, 0.026, 0.014, 8, 5), at), kit.BRONZE)


def deck_bow(f, x, y, z):
    """A small bolt thrower on a post"""
    f.put('hull', tube((x, y, z), (x, y + 0.16, z), 0.022, 0.018, 7), TIMBER)
    f.put('hull', box((x, y + 0.175, z - 0.02), 0.040, 0.030, 0.36), TIMBER)
    f.put('hull', box((x, y + 0.190, z + 0.13), 0.20, 0.105, 0.045), BRASS)
    for s in (-1, 1):
        f.put('hull', tube((x + s * 0.070, y + 0.19, z + 0.12), (x + s * 0.205, y + 0.19, z + 0.02), 0.015, 0.008, 6), kit.DARK_WOOD)
        f.put('hull', tube((x + s * 0.205, y + 0.19, z + 0.02), (x, y + 0.195, z - 0.13), 0.004, 0.004, 4), (0.94, 0.88, 0.68))
    f.put('hull', tube((x, y + 0.205, z - 0.13), (x, y + 0.205, z + 0.24), 0.008, 0.003, 5), (0.86, 0.72, 0.48))


def wales(f, stations, levels=((0.55, 0.013), (0.80, 0.011)), color=Leather((0.30, 0.19, 0.12))):
    """Heavy planks along the side, which give a hull its lines"""
    from math import cos as c
    for s in (-1, 1):
        for t, r in levels:
            a = t ** 0.82 * pi / 2
            path = [(s * (w * (0.10 + 0.90 * sin(a) ** 0.72) + 0.006), keel + (rail - keel) * (1 - c(a)) ** 0.92, z) for z, w, keel, rail in stations]
            if geometry.LEVEL:
                from sculpt import _dense
                path = _dense(path)
            for p, q in zip(path, path[1:]): f.put('hull', tube(p, q, r, r, 6, caps=False), color)


def patch(f, z, x, y, wide, high, color, team=PLAIN, turn=0):
    """Sewn on a sail, with its stitches"""
    at = multiply(translation((x, y, z)), rotation(0, 0, turn))
    w, h = wide / 2, high / 2
    f.put('sail', moved(plate([(-w, -h), (w, -h * 0.9), (w * 0.92, h), (-w * 1.05, h * 0.95)], 0.006), at), color, team)
    with only(f):
        for i in range(4):
            for sy in (-1, 1): f.put('sail', moved(box((-w + wide * (i + 0.5) / 4, sy * h, 0.004), 0.008, 0.034, 0.006), at), (0.20, 0.14, 0.10))


def amphorae(f, places, y=0.16, r=0.052):
    for i, (x, z) in enumerate(places): early._jar(f, 'hull', (x, y, z), r, scale(CLAY, (1.0, 1.16, 0.84)[i % 3]))


def sacks(f, places, y=0.15):
    for i, (x, z, r) in enumerate(places): f.put('hull', ball((x, y + r * 0.6, z), r, r * 0.72, r * 0.9, 9, 6), scale(SACK, (1.0, 0.84, 1.10)[i % 3]))


def crates(f, places, y=0.15):
    for i, (x, z, w, h) in enumerate(places):
        f.put('hull', box((x, y + h / 2, z), w, h, w * 0.86), scale(TIMBER, (1.10, 0.86, 1.0)[i % 3]))
        for dz in (-0.28, 0.28): f.put('hull', box((x, y + h / 2, z + w * dz), w * 1.06, h * 1.06, w * 0.10), kit.DARK_WOOD)


def coil(f, x, z, y, r=0.055):
    for i in range(3): f.put('hull', tube((x, y + 0.016 * i, z), (x, y + 0.016 * i + 0.013, z), r, r, 10), scale(ROPE, 1.0 if i % 2 else 0.80))


def fish(f, bone, at, long=0.15, turn=0, tone=(0.66, 0.76, 0.84)):
    silver = Metal(tone)
    place = multiply(translation(at), rotation(0, turn, 0))
    f.put(bone, moved(ball((0, 0, 0), long * 0.50, long * 0.15, long * 0.20, 8, 5), place), silver)
    f.put(bone, moved(plate([(-long * 0.44, 0.0), (-long * 0.74, long * 0.20), (-long * 0.74, -long * 0.20)], 0.008), multiply(place, rotation(90, 0, 0))), scale(silver, 0.8))


# --- The bolt thrower

def bolt_thrower(f):
    """
    Two skeins of sinew standing in a frame of oak sheathed in bronze, an arm in each; the slider runs back along the stock to the winch.
    Bones as in mounts.ballista: frame, two axles, two bow arms turning at the skeins, shot.
    """
    from rigs import THROWER_AXLES
    oak, dark, iron, bronze = Leather((0.68, 0.48, 0.28)), Leather((0.44, 0.29, 0.17)), armour.DARK_STEEL, Metal((0.84, 0.60, 0.28))
    z0 = 0.42
    # Bed of the cart with planks, rails and a case of bolts
    for s in (-1, 1):
        f.put('frame', box((s * 0.30, 0.345, 0), 0.090, 0.115, 1.50), oak)
        f.put('frame', box((s * 0.30, 0.345, 0.735), 0.100, 0.125, 0.040), iron)
    for z in (-0.64, 0.0, 0.64): f.put('frame', box((0, 0.335, z), 0.66, 0.075, 0.080), dark)
    for i in range(5): f.put('frame', box((-0.21 + 0.105 * i, 0.410, -0.42), 0.098, 0.024, 0.54), scale(oak, (0.90, 1.08, 0.96, 1.12, 0.88)[i]))
    f.put('frame', box((0.15, 0.49, -0.44), 0.19, 0.15, 0.40), scale(dark, 1.15))
    for i in range(6): f.put('frame', tube((0.085 + 0.026 * i, 0.58 + 0.012 * (i % 2), -0.62), (0.085 + 0.026 * i, 0.60, -0.20), 0.012, 0.012, 5), TIMBER)
    for i in range(6): f.put('frame', box((0.085 + 0.026 * i, 0.60, -0.60), 0.012, 0.065, 0.090), kit.WHITE, NATION2)
    # Column with three struts
    f.put('frame', tube((0, 0.36, 0.28), (0, 0.84, 0.28), 0.070, 0.058, 10), oak)
    for x, z in ((-0.24, 0.02), (0.24, 0.02), (0.0, 0.66)): f.put('frame', tube((x, 0.39, z), (0, 0.74, 0.28), 0.034, 0.030, 7), dark)
    for y in (0.42, 0.78): f.put('frame', tube((0, y, 0.28), (0, y + 0.045, 0.28), 0.080, 0.078, 11, caps=False), iron)
    # Stock, slider and winch
    f.put('frame', box((0, 0.800, -0.02), 0.115, 0.085, 1.36), oak)
    for s in (-1, 1): f.put('frame', box((s * 0.045, 0.852, -0.02), 0.026, 0.024, 1.34), scale(oak, 0.78))
    f.put('frame', box((0, 0.858, -0.12), 0.050, 0.022, 1.08), kit.WHITE, NATION1)
    f.put('frame', box((0, 0.885, -0.42), 0.060, 0.050, 0.095), bronze)
    f.put('frame', tube((-0.20, 0.80, -0.62), (0.20, 0.80, -0.62), 0.040, 0.040, 9), dark)
    f.put('frame', tube((-0.045, 0.80, -0.62), (0.045, 0.80, -0.62), 0.054, 0.054, 9), ROPE)
    for s in (-1, 1):
        for turn in (20, 110): f.put('frame', moved(tube((0, -0.17, 0), (0, 0.17, 0), 0.015, 0.013, 6), multiply(translation((s * 0.205, 0.80, -0.62)), rotation(turn, 0, 0))), oak)
    # Spring frame: two thick plates, four posts, all with sheets of bronze nailed on
    for y in (0.655, 1.095):
        f.put('frame', box((0, y, z0), 0.66, 0.070, 0.185), oak)
        f.put('frame', box((0, y, z0 + 0.096), 0.66, 0.072, 0.010), bronze)
    for s in (-1, 1):
        f.put('frame', box((s * 0.300, 0.875, z0), 0.050, 0.38, 0.165), oak)
        f.put('frame', box((s * 0.330, 0.875, z0), 0.012, 0.38, 0.170), bronze)
        f.put('frame', box((s * 0.092, 0.875, z0), 0.042, 0.38, 0.150), oak)
        f.put('frame', box((s * 0.092, 0.875, z0 + 0.078), 0.048, 0.38, 0.010), bronze)
        # Skeins, and the washers and bars that twist them
        for i in range(8):
            a, b = 2 * pi * i / 8, 2 * pi * i / 8 + 1.0
            f.put('frame', tube((s * 0.198 + 0.042 * cos(a), 0.66, z0 + 0.042 * sin(a)), (s * 0.198 + 0.042 * cos(b), 1.09, z0 + 0.042 * sin(b)), 0.021, 0.021, 5, caps=False), scale((0.94, 0.84, 0.60), (1.0, 0.76)[i % 2]))
        for y, up in ((0.620, -1), (1.130, 1)):
            f.put('frame', tube((s * 0.198, y, z0), (s * 0.198, y + up * 0.055, z0), 0.086 if up > 0 else 0.076, 0.076 if up > 0 else 0.070, 13), bronze)
            f.put('frame', box((s * 0.198, y + up * 0.060, z0), 0.145, 0.022, 0.030), iron)
    # Shield before the gap, with the nation's colours, bent outward in its middle
    face = [[(x, y, z0 + 0.112 + 0.055 * (1 - (x / 0.30) ** 2)) for x in (-0.30, -0.18, -0.06, 0.06, 0.18, 0.30)] for y in (0.945, 1.055)]
    f.put('frame', early._front(skin(face, close=False, caps=False)), kit.WHITE, NATION1)
    f.put('frame', early._front(skin(face, close=False, caps=False), -1), oak)
    for s in (-1, 1): f.put('frame', moved(plate(ring_points(0.042, 0.042, 12), 0.012, 0.016), translation((s * 0.16, 1.00, z0 + 0.155))), kit.WHITE, NATION2)
    f.put('frame', moved(plate(ring_points(0.050, 0.050, 12), 0.014, 0.030), translation((0, 1.00, z0 + 0.172))), bronze)
    # Arms and string
    for side, s in (('R', -1), ('L', 1)):
        f.put('bow' + side, tube((s * 0.198, 0.875, z0 - 0.02), (s * 0.66, 0.875, 0.12), 0.050, 0.026, 8), dark)
        for k in (0.35, 0.55, 0.75): f.put('bow' + side, tube(geometry.lerp((s * 0.198, 0.875, z0 - 0.02), (s * 0.66, 0.875, 0.12), k), geometry.lerp((s * 0.198, 0.875, z0 - 0.02), (s * 0.66, 0.875, 0.12), k + 0.05), 0.050 - 0.020 * k, 0.050 - 0.020 * k, 8, caps=False), ROPE)
        f.put('bow' + side, tube((s * 0.645, 0.875, 0.13), (0, 0.885, -0.40), 0.011, 0.011, 5), (0.94, 0.88, 0.68))
    # The bolt
    f.put('shot', tube((0, 0.905, -0.38), (0, 0.905, 0.58), 0.019, 0.019, 7), Leather((0.84, 0.70, 0.46)))
    f.put('shot', tube((0, 0.905, 0.56), (0, 0.905, 0.62), 0.026, 0.030, 8), iron)
    f.put('shot', tube((0, 0.905, 0.62), (0, 0.905, 0.80), 0.042, 0.001, 4), armour.STEEL)
    for turn in (90, 210, 330): f.put('shot', moved(box((0.050, 0, 0), 0.090, 0.012, 0.19), multiply(translation((0, 0.905, -0.25)), rotation(0, 0, turn))), kit.WHITE, NATION2)
    # Eight-spoked wheels with iron tyres
    for bone, at in (('axleF', THROWER_AXLES[0]), ('axleB', THROWER_AXLES[1])):
        f.put(bone, tube((-0.47, 0.22, at), (0.47, 0.22, at), 0.034, 0.034, 8), dark)
        for s in (-1, 1):
            f.put(bone, geometry.wheel((s * 0.44, 0.22, at), 0.205, 8, 0.050, 0.045, 18), scale(oak, 1.10))
            f.put(bone, geometry.wheel((s * 0.44, 0.22, at), 0.222, 0, 0.056, 0.018, 18), iron)
            f.put(bone, tube((s * 0.40, 0.22, at), (s * 0.50, 0.22, at), 0.056, 0.046, 10), bronze)


def catch(f):
    """Baskets heaped with fish, a net with its floats over the side, an eel pot"""
    for x, z, r in ((-0.11, 0.14, 0.088), (0.11, 0.05, 0.082), (-0.10, -0.06, 0.074)):
        early._basket(f, 'hull', (x, 0.09, z), r, 0.11, rows=3, load=(0.66, 0.76, 0.84))
        for i in range(4): fish(f, 'hull', (x + 0.030 * cos(i * 1.7), 0.222 + 0.012 * (i % 2), z + 0.030 * sin(i * 1.7)), 0.110, 50 * i, ((0.72, 0.82, 0.90), (0.90, 0.62, 0.40))[i % 2])
    brown = (0.62, 0.50, 0.34)
    f.put('hull', ball((0.02, 0.13, -0.38), 0.145, 0.070, 0.120, 9, 5), brown)
    for i in range(6): f.put('hull', tube((0.235, 0.215, 0.16 + 0.052 * i), (0.315, 0.02, 0.14 + 0.062 * i), 0.0055, 0.0055, 4, caps=False), ROPE)
    for k in range(4):
        x, y = 0.245 + 0.020 * k, 0.185 - 0.048 * k
        f.put('hull', tube((x, y, 0.155), (x, y, 0.425 + 0.012 * k), 0.0050, 0.0050, 4, caps=False), ROPE)
    for i in range(4): f.put('hull', ball((0.325, 0.02, 0.16 + 0.085 * i), 0.026, 0.026, 0.026, 7, 5), (0.88, 0.46, 0.20))
    for i in range(3): f.put('hull', ball((-0.06 + 0.07 * i, 0.20, -0.36 - 0.02 * i), 0.028, 0.028, 0.028, 7, 5), (0.88, 0.46, 0.20))


def wolf_figurehead(f, at, wood=Leather((0.62, 0.42, 0.24))):
    """Carved, its jaws open, its teeth and eyes painted"""
    x, y, z = at
    def put(solid, color, team=PLAIN): f.put('hull', moved(solid, translation(at)), color, team)
    put(ball((0, 0.02, 0.02), 0.078, 0.082, 0.100, 11, 7), wood)
    put(tube((0, 0.030, 0.070), (0, 0.020, 0.225), 0.056, 0.032, 9), wood)
    put(tube((0, -0.035, 0.050), (0, -0.075, 0.185), 0.040, 0.020, 8), scale(wood, 0.8))
    put(tube((0, -0.005, 0.060), (0, -0.032, 0.190), 0.028, 0.016, 7), kit.WHITE, NATION2)
    put(ball((0, 0.030, 0.232), 0.022, 0.018, 0.016, 7, 5), (0.10, 0.08, 0.08))
    for s in (-1, 1):
        put(tube((s * 0.050, 0.080, -0.010), (s * 0.068, 0.175, -0.050), 0.030, 0.003, 6), wood)
        put(ball((s * 0.046, 0.066, 0.088), 0.018, 0.018, 0.014, 8, 5), (0.97, 0.90, 0.55))
        for dz in (0.14, 0.175, 0.205): put(tube((s * 0.026, 0.005, dz), (s * 0.026, -0.030, dz), 0.010, 0.001, 5), IVORY)
    for i in range(4): put(tube((0, 0.060 - 0.055 * i, -0.060 - 0.012 * i), (0, 0.090 - 0.055 * i, -0.140 - 0.008 * i), 0.030, 0.006, 6), kit.WHITE, NATION1)


def claw_marks(f, z, y):
    """Three slashes across the sail in the colour of blood"""
    for i in range(3):
        x = (i - 1) * 0.145
        slash = [(-0.020, 0.215), (0.036, 0.235), (0.016, 0.0), (-0.046, -0.225), (-0.040, 0.0)][::-1]
        f.put('sail', moved(plate(slash, 0.006), translation((x, y, z - 0.10 * (x / 0.5) ** 2 - 0.012 * abs(i - 1)))), kit.WHITE, NATION2)


def falling_plume(p, team=NATION1):
    """Horsehair from the top of a helmet, over and down the back"""
    path = [(1.765, -0.015, 0.014), (1.880, -0.030, 0.030), (1.930, -0.095, 0.044), (1.880, -0.175, 0.046), (1.760, -0.215, 0.036), (1.640, -0.225, 0.012)]
    for (y0, z0, r0), (y1, z1, r1) in zip(path, path[1:]): p.put('head', tube((0, y0, z0), (0, y1, z1), r0, r1, 8), kit.WHITE, team)
