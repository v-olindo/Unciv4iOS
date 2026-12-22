"""Hulls, rigging, oars and small crews. Lengths are those of the finished model, not of the real ship: a warship is about 2.5 long."""
from math import pi, sin
import kit
from figure import NATION1, NATION2, PLAIN, Person
from geometry import add, ball, box, flat, moved, multiply, plate, ring_points, rotation, scale, skin, translation, tube
from kit import BRONZE, DARK_WOOD, WHITE, WOOD
from rigs import STAND, UPPER

ROPE, CANVAS, PITCH = (0.80, 0.70, 0.50), (0.93, 0.88, 0.76), (0.22, 0.17, 0.14)


def hull(f, stations, color=WOOD, band=WHITE, band_team=NATION1, below=PITCH, deck=(0.70, 0.54, 0.34), deck_drop=0.04, band_height=0.07):
    """[stations]: (z, half width, keel height, rail height) from stern to bow. The sea is at height 0."""
    def row(points): return [[(x, y, s[0]) for x, y in points(*s[1:])] for s in stations]
    def shell(points): return skin(row(points), close=False, caps=False)
    def side(w, keel, rail): return [(-w, rail - band_height), (-w * 0.94, 0.05), (-w * 0.55, keel), (w * 0.55, keel), (w * 0.94, 0.05), (w, rail - band_height)]
    f.put('hull', shell(lambda w, k, r: side(w, k, r)), color)
    f.put('hull', shell(lambda w, k, r: [(-w * 0.97 - 0.006, 0.035), (-w * 0.94 - 0.006, 0.02), (-w * 0.55, k - 0.004), (w * 0.55, k - 0.004), (w * 0.94 + 0.006, 0.02), (w * 0.97 + 0.006, 0.035)]), below)
    for s in (-1, 1):
        def strake(w, k, r, s=s):
            edge = [(s * w, r - band_height), (s * (w + 0.012), r)]
            return edge if s > 0 else edge[::-1]
        f.put('hull', (shell(strake)), band, band_team)
    f.put('hull', shell(lambda w, k, r: [(w, r - deck_drop), (-w, r - deck_drop)]), deck)


def prow(f, foot, points, radius=0.035, color=DARK_WOOD, tip=None, tip_team=PLAIN):
    """Curved stem or stern post through [points] (y, z)"""
    path = [foot] + points
    for i, ((y0, z0), (y1, z1)) in enumerate(zip(path, path[1:])):
        k0, k1 = 1 - 0.5 * i / len(points), 1 - 0.5 * (i + 1) / len(points)
        f.put('hull', tube((0, y0, z0), (0, y1, z1), radius * k0, radius * k1, 5), tip if tip and i == len(points) - 1 else color, tip_team if tip and i == len(points) - 1 else PLAIN)


def ram(f, z, y=0.0, length=0.24, color=BRONZE):
    """Three-finned bronze ram at the waterline"""
    f.put('hull', tube((0, y + 0.02, z - 0.10), (0, y + 0.01, z + length), 0.065, 0.040, 6), color)
    for dy in (-0.03, 0.03): f.put('hull', box((0, y + dy + 0.01, z + length), 0.14, 0.022, 0.07), color)
    f.put('hull', box((0, y + 0.01, z + length + 0.01), 0.030, 0.12, 0.06), color)


def eyes(f, x, y, z, turn=12, size=0.065):
    for s in (-1, 1):
        at = multiply(translation((s * x, y, z)), rotation(0, s * (90 - turn), 0))
        f.put('hull', moved(plate(ring_points(size * 1.35, size, 8), 0.012), at), (0.96, 0.95, 0.90))
        f.put('hull', moved(plate(ring_points(size * 0.5, size * 0.6, 6), 0.010), multiply(at, translation((0, 0, 0.008)))), (0.05, 0.05, 0.08))


def oars(f, stations, rowlock, length=0.46, reach=0.9, color=(0.82, 0.68, 0.44)):
    """One bank of oars. [rowlock]: (x, y). They slope down to the water; [reach] is the outward part of their length."""
    x, y = rowlock
    for bone, s in (('oarsR', -1), ('oarsL', 1)):
        for z in stations:
            end = (s * (x + length * reach), y - (y + 0.03), z)
            start = (s * x * 0.9, y + 0.01, z)
            f.put(bone, tube(start, end, 0.010, 0.010, 3, caps=False), color)
            f.put(bone, box(end, 0.11, 0.012, 0.045), scale(color, 0.9))


def mast(f, z, foot, top, radius=0.026): f.put('hull', tube((0, foot, z), (0, top, z), radius, radius * 0.7, 6), WOOD)


def square_sail(f, z, low, high, width, color=CANVAS, team=PLAIN, stripes=0, stripe=WHITE, stripe_team=NATION1, belly=0.14, narrow=1.0, bone='sail'):
    """Sail filled by a wind from astern. [stripes]: vertical ones in the nation's colour."""
    columns, rows = 2 * stripes + 1 if stripes else 4, 3
    def at(i, j):
        u, v = i / columns * 2 - 1, j / rows
        half = width / 2 * (narrow + (1 - narrow) * v)
        return (u * half, low + (high - low) * v, z + belly * (1 - u * u * 0.8) * sin(pi * (0.12 + 0.80 * v)))
    for i in range(columns):
        cloth = (skin([[at(i, j), at(i + 1, j)] for j in range(rows + 1)], close=False, caps=False))
        striped = stripes and i % 2 == 1
        f.put(bone, cloth, stripe if striped else color, stripe_team if striped else team)
    f.put(bone, tube((-width / 2 - 0.04, high, z), (width / 2 + 0.04, high, z), 0.018, 0.018, 5), WOOD)


def lateen_sail(f, z, low, high, length, color=CANVAS, team=PLAIN, bone='sail', yard_y=None):
    """Triangular sail on a long slanting yard, set along the ship"""
    front, back = (0.03, low, z + length * 0.55), (0.03, high, z - length * 0.45)
    clew = (0.16, low - 0.02, z - length * 0.50)
    middle = scale(add(add(front, back), clew), 1 / 3)
    middle = (middle[0] + 0.10, middle[1], middle[2])
    # Lit evenly: the sun shines through the cloth, whichever side is seen
    cloth = [tuple((p, (0.0, 0.8, 0.6)) for p, _ in t) for t in (flat(front, middle, clew), flat(clew, middle, back), flat(back, middle, front))]
    f.put(bone, cloth, color, team)
    ahead, behind = add(front, scale(add(front, scale(back, -1)), 0.06)), add(back, scale(add(back, scale(front, -1)), 0.06))
    f.put(bone, tube(ahead, behind, 0.020, 0.014, 5), WOOD)


def rigging(f, z, top, ends):
    for x, y, end in ends: f.put('hull', tube((0, top, z), (x, y, end), 0.006, 0.006, 3, caps=False), ROPE)


def steering_oars(f, x, y, z, both=True):
    for s in ((-1, 1) if both else (-1,)):
        f.put('steer', tube((s * x, y + 0.16, z + 0.05), (s * (x + 0.05), -0.04, z - 0.10), 0.014, 0.014, 4), WOOD)
        f.put('steer', box((s * (x + 0.05), 0.0, z - 0.085), 0.018, 0.16, 0.075), DARK_WOOD)


def shields(f, stations, x, y, radius=0.075):
    for s in (-1, 1):
        for i, z in enumerate(stations):
            at = multiply(translation((s * x, y, z)), rotation(0, 90 * s, 0))
            f.put('hull', moved(plate(ring_points(radius, radius, 8), 0.014, 0.02), at), WHITE, NATION1 if i % 2 == 0 else NATION2)


# --- Crews: tiny people of few triangles

def sailor(p, skin=(0.72, 0.52, 0.38), cloth=WHITE, team=NATION1, hair=(0.14, 0.10, 0.08), legs=True, helmet=None):
    p.put('torso', tube((0, 0.98, 0), (0, 1.47, 0), 0.17, 0.15, 6, 0.72), cloth, team)
    p.put('head', ball((0, 1.635, 0.012), 0.092, 0.118, 0.10, 6, 3), skin)
    p.put('head', ball((0, 1.68, -0.014), 0.104, 0.100, 0.110, 6, 3), helmet or hair)
    if helmet: p.put('head', tube((0, 1.76, -0.01), (0, 1.84, -0.03), 0.03, 0.05, 4), WHITE, NATION2)
    for side, s in (('R', -1), ('L', 1)):
        p.put('arm' + side, tube((s * 0.205, 1.44, 0), (s * 0.24, 1.13, 0), 0.066, 0.046, 4), skin)
        p.put('fore' + side, tube((s * 0.24, 1.15, 0), (s * 0.25, 0.85, 0.01), 0.046, 0.040, 4), skin)
        if legs:
            p.put('leg' + side, tube((s * 0.095, 0.95, 0), (s * 0.11, 0.49, 0), 0.105, 0.062, 4), cloth if team == PLAIN else (0.80, 0.72, 0.58))
            p.put('shin' + side, tube((s * 0.11, 0.51, 0), (s * 0.11, 0.0, 0), 0.062, 0.045, 4), skin)


ROWING = dict(STAND, torso=(-6, 0, 0), armR=(-58, 0, -10), foreR=(-20, 0, 0), armL=(-58, 0, 10), foreL=(-20, 0, 0))
STEERING = dict(STAND, armR=(-34, 0, -30), foreR=(-30, 0, 0), armL=(-34, 0, 30), foreL=(-30, 0, 0))


def rowers(f, stations, x, y, size=0.34, **look):
    """They face the stern"""
    for z in stations:
        for s in (-1, 1): sailor(Person(f, 'rowers', (s * x, y, z), size, pose=ROWING, facing=180), legs=False, **look)


def steersman(f, at, size=0.38, **look): sailor(Person(f, 'hull', at, size, pose=STEERING), **look)


def deckhand(f, at, size=0.38, facing=0, **look):
    p = Person(f, 'hull', at, size, facing=facing)
    sailor(p, **look)
    return p


def leader(f, at, size=0.42): return Person(f, 'hull', at, size, UPPER)
