"""Hulls, rigging, oars and small crews. Lengths are those of the finished model, not of the real ship: a warship is about 2.5 long."""
import geometry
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


# --- Age of sail

def gun_deck(f, stations, x_at, y, size=0.055):
    """Open ports with muzzles along both sides. [x_at]: half width of the hull by z."""
    for s in (-1, 1):
        for z in stations:
            x = x_at(z)
            r, out = size * 0.62, s * (x + 0.008)
            port = [(out, y - r, z - r), (out, y - r, z + r), (out, y + r, z + r), (out, y + r, z - r)]
            f.put('hull', [flat(*port[:3]), flat(port[0], port[2], port[3])], (0.62, 0.16, 0.12))
            f.put('hull', tube((s * (x - 0.02), y, z), (s * (x + 0.060), y, z), size * 0.36, size * 0.30, 4), (0.12, 0.12, 0.14))


def width_at(stations):
    def at(z):
        for (z0, w0, *_), (z1, w1, *_) in zip(stations, stations[1:]):
            if z0 <= z <= z1: return w0 + (w1 - w0) * (z - z0) / (z1 - z0) + 0.004
        return stations[0][1]
    return at


def square_rig(f, z, foot, top, width, courses=3, sail_team=PLAIN, striped=0, color=CANVAS, flag=True):
    """Mast with sails one above the other, each narrower"""
    mast(f, z, foot, top, 0.030)
    low, span = foot + 0.16, (top - foot - 0.20) / courses
    for i in range(courses):
        w = width * (1 - 0.20 * i)
        square_sail(f, z + 0.035, low + span * i + 0.02, low + span * (i + 1) - 0.03, w, color, sail_team, stripes=striped if i == 0 else 0, belly=0.10, narrow=1.10)
    if flag:
        for a, b in (((0.0, top, z), (0.0, top - 0.09, z)),): f.put('sail', [flat(a, b, (0.03, top - 0.05, z - 0.24))], WHITE, NATION1)


def tops(f, z, y, r=0.075): f.put('hull', tube((0, y, z), (0, y + 0.035, z), r * 0.8, r, 7), DARK_WOOD)


def shrouds(f, z, y_low, y_high, x):
    for s in (-1, 1):
        for dz in (-0.07, -0.13): f.put('hull', tube((s * x, y_low, z + dz), (0, y_high, z), 0.006, 0.004, 3, caps=False), (0.24, 0.20, 0.17))


def bowsprit(f, y, z, length=0.5, sail=True):
    f.put('hull', tube((0, y, z), (0, y + length * 0.42, z + length), 0.026, 0.013, 5), WOOD)


def jib(f, foot, head, clew, color=CANVAS, team=PLAIN):
    cloth = [tuple((p, (0.0, 0.8, 0.6)) for p, _ in flat(foot, clew, head))]
    f.put('sail', cloth, color, team)


def spanker(f, z, low, high, length, color=CANVAS, team=PLAIN):
    """Fore-and-aft sail behind a mast"""
    a, b, c, d = (0.02, low, z), (0.07, low + 0.02, z - length), (0.09, high + 0.08, z - length * 0.8), (0.02, high - 0.06, z)
    f.put('sail', [tuple((p, (0.0, 0.8, 0.6)) for p, _ in t) for t in (flat(a, b, c), flat(a, c, d))], color, team)
    f.put('sail', tube(a, b, 0.014, 0.012, 4), WOOD)
    f.put('sail', tube(d, c, 0.014, 0.012, 4), WOOD)


def stern_gallery(f, z, y, w, h, color=(0.80, 0.60, 0.26)):
    f.put('hull', box((0, y, z), w * 2, h, 0.05), color)
    for x in (-0.55, 0.0, 0.55): f.put('hull', box((x * w, y + h * 0.10, z - 0.028), w * 0.36, h * 0.42, 0.012), (0.98, 0.86, 0.48))


def broadside(f, stations, x_at, y, size=0.62):
    import guns
    for s in (-1, 1):
        for z in stations: guns.muzzle_flash(f, (s * (x_at(z) + 0.05), y, z), size * 0.5, toward=(s, 0, 0))


# --- Steel warships

SEA_GREY, DECK = (0.56, 0.60, 0.64), (0.62, 0.50, 0.36)


def steel_hull(f, st, color=SEA_GREY, deck=DECK, band=True):
    hull(f, st, color, WHITE if band else color, NATION1 if band else PLAIN, (0.44, 0.15, 0.13), deck, deck_drop=0.02, band_height=0.035)


def gun_turret(f, z, y, facing=1, barrels=3, size=1.0, color=SEA_GREY, flash=True, bone='hull'):
    """Armoured gun house with its barrels, and the flash in front of them"""
    import guns
    w, l, h = 0.155 * size, 0.25 * size, 0.105 * size
    f.put(bone, tube((0, y - 0.05, z), (0, y + 0.01, z), w * 1.05, w * 1.05, 9), scale(color, 0.85))
    plan = [(-w * 0.72, l * 0.62), (w * 0.72, l * 0.62), (w, l * 0.10), (w * 0.86, -l * 0.62), (-w * 0.86, -l * 0.62), (-w, l * 0.10)]
    rows = [[(x, y, z + facing * dz) for x, dz in plan], [(x * 0.9, y + h, z + facing * (dz * 0.88 - 0.01)) for x, dz in plan]]
    f.put(bone, geometry.outward(skin(rows, caps=False), (0, y + h / 2, z)), color)
    top = rows[1]
    f.put(bone, [tuple((p, (0, 1, 0)) for p in ((0, y + h, z), a, b)) for a, b in zip(top, top[1:] + top[:1])], scale(color, 1.12))
    for i in range(barrels):
        x = (i - (barrels - 1) / 2) * 0.080 * size
        f.put(bone, tube((x, y + h * 0.5, z + facing * l * 0.5), (x, y + h * 0.85, z + facing * (l * 0.5 + 0.34 * size)), 0.021 * size, 0.016 * size, 5), scale(color, 0.72))
    if flash: guns.muzzle_flash(f, (0, y + h * 0.9, z + facing * (l * 0.5 + 0.36 * size)), 0.75 * size, toward=(0, 0.1, facing))


def funnel(f, z, y, h, r=0.075, rake=-0.04, color=SEA_GREY, smoke=True):
    f.put('hull', tube((0, y, z), (0, y + h, z + rake), r * 1.15, r, 9), color)
    f.put('hull', tube((0, y + h * 0.80, z + rake * 0.8), (0, y + h + 0.012, z + rake), r * 1.07, r * 1.05, 9), (0.13, 0.13, 0.14))
    if smoke:
        for i, (dy, dz, k) in enumerate(((0.07, -0.05, 0.8), (0.16, -0.16, 1.0), (0.25, -0.32, 1.25))): f.put('sail', ball((0.02 * i, y + h + dy, z + rake + dz), r * k, r * k * 0.8, r * k, 6, 4), (0.44, 0.43, 0.44))


def blocks(f, items, color=SEA_GREY):
    """Superstructure: (z, y, width, height, length)"""
    for z, y, w, h, l in items: f.put('hull', box((0, y + h / 2, z), w, h, l), color)


def windows(f, z, y, w, facing=1): f.put('hull', box((0, y, z), w, 0.022, 0.010), (0.10, 0.13, 0.17))


def lattice_mast(f, z, y, top, arms=0.16, radar=False, color=SEA_GREY):
    f.put('hull', tube((0, y, z), (0, top, z - 0.03), 0.018, 0.010, 5), color)
    f.put('hull', tube((-arms, y + (top - y) * 0.70, z - 0.02), (arms, y + (top - y) * 0.70, z - 0.02), 0.008, 0.008, 3), color)
    if radar: f.put('hull', box((0, top - 0.02, z - 0.02), 0.19, 0.065, 0.018), scale(color, 0.75))


def lifeboats(f, zs, x, y):
    for s in (-1, 1):
        for z in zs: f.put('hull', ball((s * x, y, z), 0.028, 0.026, 0.080, 6, 3), (0.90, 0.88, 0.82))


def secondary(f, zs, x, y, color=SEA_GREY):
    for s in (-1, 1):
        for z in zs:
            f.put('hull', ball((s * x, y, z), 0.045, 0.040, 0.050, 6, 3), color)
            f.put('hull', tube((s * x, y + 0.01, z), (s * (x + 0.10), y + 0.04, z + 0.02), 0.009, 0.007, 4), scale(color, 0.7))
