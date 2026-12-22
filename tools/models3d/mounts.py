"""Animals, chariots and siege engines, and the people on them. Sizes in metres next to the stylised people of rigs.py."""
from math import pi
from figure import NATION1, NATION2, PLAIN, Person
from geometry import add, ball, box, flat, loft, moved, multiply, plate, ring_points, rotation, scale, skin, translation, tube, wheel
from kit import BRONZE, DARK_WOOD, LEATHER, WHITE, WOOD
from rigs import (ARM_PIVOT, THROWER_AXLES, ARCHER_AT, BATTERING_RAM, CHARIOT_AXLE, CHARIOT_FLOOR, CREW_SIZE, HOWDAH_AT, HOWDAH_SIZE, PUSHERS_AT, PUSHERS_SIZE, RAM_AXLES, RAM_LOG,
                  RIDER_AT, RIDER_SIZE, STAND, TEAM_AT, UPPER, _PUSH)

BAY, DUN, GREY, CHESTNUT = (0.46, 0.27, 0.15), (0.74, 0.58, 0.36), (0.74, 0.72, 0.69), (0.60, 0.33, 0.17)

SEATED = dict(STAND, hips=(0, 0, 0), legR=(-52, 0, -34), shinR=(58, 0, 20), legL=(-52, 0, 34), shinL=(58, 0, -20))


def rider(f): return Person(f, 'body', RIDER_AT, RIDER_SIZE, UPPER, SEATED)


# --- Horses

def horse(f, coat=BAY, mane=(0.12, 0.08, 0.06), at=(0, 0, 0), mirrored=False, socks=None):
    """[mirrored]: second animal of a team. It uses the first one's bones, stepping with the other leg."""
    def put(bone, solid, color, team=PLAIN): f.put(bone, moved(solid, translation(at)), color, team)

    muzzle = scale(coat, 0.62)
    put('body', loft([(0.98, -0.66, 0.10, 0.12), (0.98, -0.56, 0.21, 0.22), (0.95, -0.36, 0.245, 0.255), (0.92, -0.05, 0.235, 0.245), (0.94, 0.26, 0.235, 0.265),
                      (1.00, 0.46, 0.19, 0.23), (1.03, 0.55, 0.09, 0.12)], 8), coat)
    put('neck', loft([(1.00, 0.38, 0.15, 0.21), (1.22, 0.58, 0.115, 0.165), (1.42, 0.72, 0.095, 0.125), (1.50, 0.78, 0.07, 0.08)], 7), coat)
    put('neck', loft([(1.53, 0.70, 0.075, 0.075), (1.49, 0.82, 0.105, 0.115), (1.38, 0.96, 0.080, 0.085), (1.28, 1.07, 0.064, 0.062)], 7), coat)
    put('neck', loft([(1.31, 1.03, 0.072, 0.070), (1.24, 1.11, 0.060, 0.056)], 7), muzzle)
    for s in (-1, 1):
        put('neck', tube((s * 0.055, 1.55, 0.74), (s * 0.070, 1.67, 0.73), 0.034, 0.0, 4), coat)
        put('neck', ball((s * 0.095, 1.46, 0.87), 0.014, 0.022, 0.022, 4, 3), (0.05, 0.04, 0.04))
    # Mane along the crest of the neck, and a forelock
    crest = [(1.60, 0.74), (1.55, 0.62), (1.42, 0.52), (1.26, 0.40), (1.16, 0.28)]
    base = [(1.50, 0.78), (1.42, 0.70), (1.28, 0.62), (1.12, 0.50), (1.10, 0.32)]
    for (a, b), (c, d) in zip(zip(crest, base), list(zip(crest, base))[1:]):
        for x in (-0.028, 0.028):
            face = [(x, *a), (x, *c), (x, *d), (x, *b)]
            put('neck', [flat(face[0], face[1], face[2]), flat(face[0], face[2], face[3])], mane)
    put('tail', loft([(1.12, -0.60, 0.045, 0.05), (1.02, -0.74, 0.065, 0.065), (0.72, -0.82, 0.07, 0.06), (0.46, -0.84, 0.025, 0.02)], 5), mane)
    for side, s in (('R', -1), ('L', 1)):
        bone = {'R': 'L', 'L': 'R'}[side] if mirrored else side
        put('foreLeg' + bone, tube((s * 0.14, 0.92, 0.37), (s * 0.14, 0.42, 0.40), 0.105, 0.058, 6), coat)
        put('foreShin' + bone, tube((s * 0.14, 0.44, 0.40), (s * 0.14, 0.10, 0.39), 0.058, 0.046, 6), socks or scale(coat, 0.75))
        put('foreShin' + bone, tube((s * 0.14, 0.11, 0.39), (s * 0.14, 0.0, 0.42), 0.052, 0.072, 6), (0.16, 0.13, 0.11))
        put('hindLeg' + bone, tube((s * 0.15, 0.96, -0.42), (s * 0.15, 0.44, -0.49), 0.150, 0.062, 6), coat)
        put('hindShin' + bone, tube((s * 0.15, 0.47, -0.51), (s * 0.15, 0.10, -0.46), 0.060, 0.046, 6), socks or scale(coat, 0.75))
        put('hindShin' + bone, tube((s * 0.15, 0.11, -0.46), (s * 0.15, 0.0, -0.43), 0.052, 0.072, 6), (0.16, 0.13, 0.11))


def saddle_cloth(f, color=WHITE, team=NATION1, trim=None, trim_team=PLAIN, at=(0, 0, 0), front=0.20, back=-0.36, low=0.80):
    """Cloth over the back, hanging down both flanks"""
    def sheet(low, high_z, low_z, out):
        arc = [(-0.275 - out, low), (-0.262 - out, 0.98), (-0.19 - out, 1.13 + out), (0, 1.215 + out), (0.19 + out, 1.13 + out), (0.262 + out, 0.98), (0.275 + out, low)]
        return moved(skin([[(-x, y, low_z) for x, y in arc], [(-x, y, high_z) for x, y in arc]], close=False, caps=False), translation(at))
    f.put('body', sheet(low, front, back, 0.0), color, team)
    if trim: f.put('body', sheet(low - 0.05, back + 0.07, back - 0.02, 0.006), trim, trim_team)


def bridle(f, color=LEATHER, at=(0, 0, 0), plume=None, plume_team=PLAIN):
    def put(bone, solid, color, team=PLAIN): f.put(bone, moved(solid, translation(at)), color, team)
    put('neck', loft([(1.335, 1.00, 0.084, 0.084), (1.315, 1.025, 0.082, 0.082)], 7, caps=False), color)
    put('neck', loft([(1.515, 0.765, 0.102, 0.104), (1.500, 0.80, 0.108, 0.112)], 7, caps=False), color)
    if plume:
        put('neck', tube((0, 1.58, 0.76), (0, 1.66, 0.76), 0.02, 0.02, 4), BRONZE)
        for lean in (-0.05, 0.0, 0.05):
            put('neck', tube((lean * 0.4, 1.64, 0.76), (lean * 1.3, 1.90, 0.70), 0.028, 0.012, 3), plume, plume_team)


# --- Chariots

def chariot(f, body=LEATHER, wood=WOOD, spokes=6, radius=0.40, team=NATION1, panel=WHITE, front_height=0.52, at_x=0.27):
    """Light two-wheeled car with the axle at its rear, a pole and a yoke for two horses, which stand [at_x] left and right"""
    x, y, z = CHARIOT_AXLE
    for s in (-1, 1):
        f.put('axle', wheel((s * 0.56, y, z), radius, spokes), wood)
        f.put('axle', wheel((s * 0.56, y, z), radius + 0.012, 0, 0.056, 0.02), LEATHER)
    f.put('axle', tube((-0.6, y, z), (0.6, y, z), 0.028, 0.028, 5), wood)
    floor = CHARIOT_FLOOR
    f.put('car', box((0, floor - 0.02, z + 0.12), 0.84, 0.04, 0.66), wood)
    # Curved front and low sides
    arc = [(-0.42, z - 0.16, 0.24), (-0.42, z + 0.24, 0.40), (-0.32, z + 0.42, front_height), (0, z + 0.50, front_height + 0.04), (0.32, z + 0.42, front_height), (0.42, z + 0.24, 0.40), (0.42, z - 0.16, 0.24)]
    low, high = [(px, floor, pz) for px, pz, _ in arc], [(px, floor + h, pz) for px, pz, h in arc]
    wall = skin([low, high], close=False, caps=False)
    f.put('car', (wall), panel, team)
    for a, b in zip(high, high[1:]): f.put('car', tube(a, b, 0.024, 0.024, 4), body)
    band = [[(px * 1.012, floor + h * k, pz + (0.012 if pz > z + 0.3 else 0)) for px, pz, h in arc] for k in (0.40, 0.60)]
    f.put('car', skin(band, close=False, caps=False), WHITE, NATION2)
    # Pole and yoke
    reach = TEAM_AT[2] + 0.42
    f.put('car', tube((0, floor - 0.05, z + 0.3), (0, 1.02, reach - 0.25), 0.028, 0.024, 5), wood)
    f.put('car', tube((0, 1.02, reach - 0.25), (0, 1.27, reach), 0.024, 0.022, 5), wood)
    f.put('car', tube((-at_x - 0.12, 1.29, reach - 0.06), (at_x + 0.12, 1.29, reach - 0.06), 0.026, 0.026, 5), wood)


def team(f, coats=(BAY, CHESTNUT), at_x=0.27, **harness):
    x, y, z = TEAM_AT
    for s, coat in zip((-1, 1), coats):
        at = (s * at_x, y, z)
        horse(f, coat, at=at, mirrored=s > 0)
        if 'cloth' in harness: saddle_cloth(f, *harness['cloth'], at=at)
        bridle(f, harness.get('leather', LEATHER), at, harness.get('plume'), harness.get('plume_team', PLAIN))
        # Breast strap
        f.put('body', moved(loft([(1.05, 0.20, 0.215, 0.215), (1.10, 0.27, 0.215, 0.205)], 8, caps=False), translation(at)), harness.get('leather', LEATHER))


def chariot_archer(f): return Person(f, 'car', ARCHER_AT, CREW_SIZE, UPPER)


DRIVING = dict(STAND, torso=(10, 4, 0), armR=(-46, 0, -6), foreR=(-34, 0, 0), armL=(-46, 0, 6), foreL=(-34, 0, 0), legR=(-6, 0, -6), shinR=(10, 0, 2), legL=(-2, 0, 6), shinL=(6, 0, 0))


def chariot_driver(f, at=(-0.21, CHARIOT_FLOOR, -0.50)): return Person(f, 'car', at, CREW_SIZE, pose=DRIVING)


def reins(f, at_x=0.27, x=-0.21):
    for s in (-1, 1):
        f.put('car', tube((x + s * 0.18, 1.33, -0.18), (s * at_x, 1.36, TEAM_AT[2] + 0.50), 0.009, 0.009, 3), LEATHER)


# --- Elephant

HIDE_GREY = (0.50, 0.47, 0.45)


def elephant(f, hide=HIDE_GREY, ears=1.0):
    skin_pink = (0.66, 0.52, 0.47)
    f.put('body', loft([(1.30, -0.96, 0.16, 0.20), (1.34, -0.84, 0.38, 0.40), (1.36, -0.50, 0.49, 0.52), (1.34, -0.05, 0.52, 0.55), (1.34, 0.34, 0.47, 0.53), (1.38, 0.58, 0.34, 0.42), (1.42, 0.70, 0.18, 0.24)], 9), hide)
    f.put('neck', loft([(1.44, 0.52, 0.27, 0.33), (1.54, 0.74, 0.26, 0.32), (1.60, 0.90, 0.28, 0.33), (1.50, 1.08, 0.21, 0.27), (1.40, 1.18, 0.12, 0.16)], 8), hide)
    for s in (-1, 1): f.put('neck', ball((s * 0.10, 1.86, 0.84), 0.12, 0.09, 0.13, 6, 3), hide)
    f.put('trunk', loft([(1.44, 1.12, 0.135, 0.145), (1.16, 1.24, 0.110, 0.110), (0.80, 1.24, 0.085, 0.085)], 7), hide)
    f.put('trunkTip', loft([(0.84, 1.24, 0.086, 0.086), (0.50, 1.24, 0.066, 0.066), (0.30, 1.34, 0.056, 0.056)], 7), hide)
    for side, s in (('R', -1), ('L', 1)):
        f.put('neck', tube((s * 0.15, 1.28, 1.08), (s * 0.20, 1.02, 1.30), 0.048, 0.040, 5), (0.95, 0.91, 0.80))
        f.put('neck', tube((s * 0.20, 1.02, 1.30), (s * 0.18, 1.00, 1.54), 0.040, 0.004, 5), (0.95, 0.91, 0.80))
        f.put('neck', ball((s * 0.245, 1.60, 1.02), 0.020, 0.028, 0.030, 5, 3), (0.06, 0.05, 0.05))
        ear = [(0.0, 0.16), (0.10, 0.24), (0.30, 0.20), (0.36, 0.02), (0.28, -0.22), (0.16, -0.36), (0.04, -0.20)]
        ear = [(a * ears, b * ears) for a, b in ear]
        turned = multiply(translation((s * 0.26, 1.62, 0.80)), rotation(0, 52 if s > 0 else -52, 0))
        outline = ear if s > 0 else [(-a, b) for a, b in reversed(ear)]
        f.put('ear' + side, moved(plate(outline, 0.035), turned), scale(hide, 0.92))
        inner = [(a * 0.86 + 0.02 * s, b * 0.86) for a, b in outline]
        f.put('ear' + side, moved(plate(inner, 0.012), multiply(turned, translation((0, 0, 0.018)))), skin_pink)
        for where, top, z in (('fore', 1.24, 0.46), ('hind', 1.20, -0.52)):
            f.put(where + 'Leg' + side, tube((s * 0.27, top, z), (s * 0.27, 0.50, z), 0.215, 0.165, 7), hide)
            f.put(where + 'Shin' + side, tube((s * 0.27, 0.54, z), (s * 0.27, 0.0, z + 0.01), 0.165, 0.185, 7), scale(hide, 0.92))
            f.put(where + 'Shin' + side, tube((s * 0.27, 0.0, z + 0.03), (s * 0.27, 0.06, z + 0.03), 0.195, 0.190, 7), (0.80, 0.74, 0.62))
    f.put('tail', tube((0, 1.46, -0.90), (0, 0.84, -1.02), 0.045, 0.022, 5), hide)
    f.put('tail', ball((0, 0.78, -1.02), 0.045, 0.09, 0.045, 5, 3), (0.14, 0.12, 0.11))


def caparison(f):
    """Long cloth in the nation's colour with a fringe, a headcloth and gold bosses"""
    def arc(low, out): return [(-0.54 - out, low), (-0.56 - out, 1.20), (-0.44 - out, 1.66 + out), (0, 1.92 + out), (0.44 + out, 1.66 + out), (0.56 + out, 1.20), (0.54 + out, low)]
    def sheet(z0, z1, low, out): return skin([[(-x, y, z) for x, y in arc(low, out)] for z in (z0, (z0 + z1) / 2, z1)], close=False, caps=False)
    f.put('body', sheet(-0.66, 0.34, 0.86, 0.0), WHITE, NATION1)
    for z0, z1 in ((-0.68, -0.58), (0.26, 0.36)): f.put('body', sheet(z0, z1, 0.84, 0.012), WHITE, NATION2)
    for s in (-1, 1):
        f.put('body', box((s * 0.56, 0.86, -0.16), 0.03, 0.09, 1.02), WHITE, NATION2)
        f.put('body', moved(plate(ring_points(0.13, 0.13, 8), 0.02, 0.03), multiply(translation((s * 0.585, 1.12, -0.16)), rotation(0, 90 * s, 0))), (0.92, 0.72, 0.28))
    # Headcloth
    f.put('neck', loft([(1.86, 0.80, 0.24, 0.10), (1.78, 1.04, 0.19, 0.09), (1.56, 1.17, 0.13, 0.07), (1.40, 1.26, 0.03, 0.04)], 6), WHITE, NATION1)
    f.put('neck', ball((0, 1.70, 1.17), 0.055, 0.055, 0.04, 6, 3), (0.92, 0.72, 0.28))


def howdah(f):
    x, y, z = HOWDAH_AT
    f.put('body', box((0, y + 0.29, z), 0.84, 0.06, 0.84), DARK_WOOD)
    for s in (-1, 1):
        f.put('body', box((s * 0.40, y + 0.47, z), 0.05, 0.32, 0.84), WOOD)
        f.put('body', box((s * 0.43, y + 0.50, z), 0.02, 0.16, 0.76), WHITE, NATION2)
        f.put('body', box((0, y + 0.47, z + s * 0.40), 0.84, 0.32, 0.05), WOOD)
        f.put('body', box((0, y + 0.50, z + s * 0.43), 0.76, 0.16, 0.02), WHITE, NATION2)


def howdah_archer(f): return Person(f, 'body', add(HOWDAH_AT, (0, 0.30, 0)), HOWDAH_SIZE, UPPER)


def mahout(f):
    pose = dict(SEATED, legR=(-40, 0, -44), shinR=(60, 0, 30), legL=(-40, 0, 44), shinL=(60, 0, -30))
    return Person(f, 'body', (0, 1.16, 0.62), 0.80, pose=pose)


# --- Siege

def ram_shed(f, hide=(0.60, 0.45, 0.30)):
    """Wheeled frame roofed with raw hides against arrows and fire"""
    for bone, z in (('axleF', RAM_AXLES[0]), ('axleB', RAM_AXLES[1])):
        for s in (-1, 1):
            f.put(bone, tube((s * 0.42, 0.24, z), (s * 0.50, 0.24, z), 0.24, 0.24, 10), WOOD)
            f.put(bone, tube((s * 0.40, 0.24, z), (s * 0.54, 0.24, z), 0.06, 0.06, 6), DARK_WOOD)
            f.put(bone, box((s * 0.505, 0.24, z), 0.012, 0.42, 0.06), DARK_WOOD)
        f.put(bone, tube((-0.45, 0.24, z), (0.45, 0.24, z), 0.035, 0.035, 5), DARK_WOOD)
    for s in (-1, 1):
        f.put('shed', box((s * 0.36, 0.33, 0), 0.08, 0.08, 1.50), DARK_WOOD)
        for z in (-0.68, 0.0, 0.68):
            f.put('shed', tube((s * 0.36, 0.33, z), (s * 0.36, 0.98, z), 0.036, 0.034, 5), WOOD)
            f.put('shed', tube((s * 0.42, 0.94, z), (0, 1.34, z), 0.034, 0.032, 5), WOOD)
    # Three hides a side, overlapping, the middle one dyed
    for s in (-1, 1):
        for z0, z1, color, team, out in ((-0.80, -0.22, hide, PLAIN, 0.0), (0.22, 0.80, scale(hide, 0.86), PLAIN, 0.0), (-0.30, 0.30, WHITE, NATION1, 0.018)):
            low, high = [(s * (0.50 + out), 0.86, z0), (s * (0.50 + out), 0.86, z1)], [(0, 1.38 + out, z0), (0, 1.38 + out, z1)]
            rows = [low, high] if s < 0 else [low[::-1], high[::-1]]
            f.put('shed', (skin(rows, close=False, caps=False)), color, team)
        f.put('shed', (skin([[(s * 0.515, 0.90, -0.78), (s * 0.515, 0.90, 0.78)], [(s * 0.525, 0.62, -0.74), (s * 0.525, 0.66, 0.74)]], close=False, caps=False)), scale(hide, 0.74))
    f.put('shed', tube((0, 1.38, -0.84), (0, 1.38, 0.84), 0.04, 0.04, 5), DARK_WOOD)
    x, y, z = RAM_LOG
    f.put('ram', tube((0, y, -0.86), (0, y, 0.98), 0.095, 0.105, 7), (0.44, 0.31, 0.19))
    f.put('ram', tube((0, y, 0.92), (0, y, 1.10), 0.135, 0.125, 8), (0.42, 0.42, 0.45))
    f.put('ram', tube((0, y, 1.10), (0, y, 1.20), 0.125, 0.05, 8), (0.42, 0.42, 0.45))
    for at in (-0.5, 0.45):
        f.put('ram', tube((0, y, at - 0.03), (0, y, at + 0.03), 0.112, 0.112, 7, caps=False), (0.86, 0.78, 0.60))
        f.put('ram', tube((0, y + 0.08, at), (0, 1.30, at), 0.016, 0.016, 4), (0.86, 0.78, 0.60))


def pushers(f):
    """Two men side by side on one set of bones"""
    pose = dict(STAND, armR=(-74, 0, -4), foreR=(-20, 0, 0), armL=(-74, 0, 4), foreL=(-20, 0, 0))
    x, y, z = PUSHERS_AT
    return [Person(f, 'shed', (x + dx, y, z), PUSHERS_SIZE, _PUSH, pose) for dx in (-0.30, 0.30)]


def _carriage(f, wood=WOOD, radius=0.22, spokes=0):
    """Two axles and two long beams, seen from the outside as a low wagon"""
    for bone, z in (('axleF', THROWER_AXLES[0]), ('axleB', THROWER_AXLES[1])):
        for s in (-1, 1):
            if spokes: f.put(bone, wheel((s * 0.44, 0.22, z), radius, spokes, 0.05, 0.04, 10), wood)
            else:
                f.put(bone, tube((s * 0.40, 0.22, z), (s * 0.47, 0.22, z), radius, radius, 10), wood)
                f.put(bone, box((s * 0.475, 0.22, z), 0.012, radius * 1.8, 0.06), DARK_WOOD)
        f.put(bone, tube((-0.44, 0.22, z), (0.44, 0.22, z), 0.035, 0.035, 5), DARK_WOOD)
    for s in (-1, 1): f.put('frame', box((s * 0.29, 0.34, 0), 0.10, 0.13, 1.40), wood)
    for z in (-0.64, -0.18, 0.64): f.put('frame', box((0, 0.34, z), 0.58, 0.10, 0.10), DARK_WOOD)


def catapult(f):
    """Torsion engine with a single arm that stops against a padded beam"""
    _carriage(f)
    x, y, z = ARM_PIVOT
    f.put('frame', tube((-0.36, y - 0.08, z), (0.36, y - 0.08, z), 0.095, 0.095, 8), (0.84, 0.74, 0.52))  # the twisted rope
    for s in (-1, 1):
        f.put('frame', tube((s * 0.35, y - 0.08, z), (s * 0.41, y - 0.08, z), 0.125, 0.125, 8), BRONZE)
        f.put('frame', box((s * 0.29, 0.70, z + 0.14), 0.09, 0.72, 0.10), WOOD)
        f.put('frame', tube((s * 0.29, 0.98, z + 0.14), (s * 0.29, 0.38, z + 0.46), 0.036, 0.036, 5), WOOD)
    f.put('frame', box((0, 1.05, z + 0.14), 0.70, 0.11, 0.12), WOOD)
    f.put('frame', tube((-0.15, 1.05, z + 0.07), (0.15, 1.05, z + 0.07), 0.080, 0.080, 7), WHITE, NATION1)
    f.put('arm', tube((x, y, z), (x, 0.60, -0.66), 0.052, 0.038, 6), DARK_WOOD)
    f.put('arm', ball((x, 0.60, -0.74), 0.115, 0.050, 0.115, 8, 3), DARK_WOOD)
    f.put('shot', ball((x, 0.68, -0.74), 0.092, 0.088, 0.092, 7, 4), (0.58, 0.57, 0.54))
    # Winch, and stones ready between the beams
    f.put('frame', tube((-0.40, 0.46, -0.60), (0.40, 0.46, -0.60), 0.040, 0.040, 6), DARK_WOOD)
    for s in (-1, 1): f.put('frame', box((s * 0.42, 0.46, -0.60), 0.03, 0.30, 0.04), WOOD)
    for px, pz in ((-0.12, -0.36), (0.10, -0.42), (0.0, -0.05)): f.put('frame', ball((px, 0.42, pz), 0.075, 0.070, 0.075, 6, 3), (0.52, 0.51, 0.49))


def ballista(f):
    """Two springs of twisted sinew in bronze-plated frames, a slider and an iron-headed bolt"""
    _carriage(f, spokes=6)
    f.put('frame', tube((0, 0.36, 0.30), (0, 0.80, 0.30), 0.06, 0.05, 6), WOOD)
    for z in (0.62, -0.22): f.put('frame', tube((0, 0.38, z), (0, 0.74, 0.26), 0.032, 0.032, 5), WOOD)
    f.put('frame', box((0, 0.82, 0.02), 0.11, 0.07, 1.24), WOOD)
    f.put('frame', box((0, 0.86, 0.02), 0.05, 0.03, 1.20), WHITE, NATION1)
    for y in (0.72, 1.02): f.put('frame', box((0, y, 0.42), 0.62, 0.05, 0.15), BRONZE)
    for side, s in (('R', -1), ('L', 1)):
        f.put('frame', tube((s * 0.20, 0.70, 0.42), (s * 0.20, 1.04, 0.42), 0.058, 0.058, 7), (0.86, 0.78, 0.58))
        f.put('frame', box((s * 0.30, 0.87, 0.42), 0.035, 0.32, 0.15), WHITE, NATION1)
        for y in (0.685, 1.055): f.put('frame', tube((s * 0.20, y - 0.02, 0.42), (s * 0.20, y + 0.02, 0.42), 0.075, 0.075, 7), BRONZE)
        f.put('bow' + side, tube((s * 0.20, 0.87, 0.42), (s * 0.62, 0.87, 0.14), 0.045, 0.028, 5), DARK_WOOD)
        f.put('bow' + side, tube((s * 0.62, 0.87, 0.14), (0, 0.88, -0.38), 0.008, 0.008, 3), (0.90, 0.84, 0.66))
        f.put('frame', tube((s * 0.05, 0.80, -0.56), (s * 0.22, 0.80, -0.56), 0.018, 0.018, 5), DARK_WOOD)
        f.put('frame', box((s * 0.22, 0.80, -0.56), 0.025, 0.24, 0.035), WOOD)
    f.put('shot', tube((0, 0.895, -0.36), (0, 0.895, 0.52), 0.016, 0.016, 5), WOOD)
    f.put('shot', tube((0, 0.895, 0.52), (0, 0.895, 0.68), 0.034, 0.0, 5), (0.42, 0.42, 0.45))
    for turn in (0, 90): f.put('shot', moved(box((0, 0, 0), 0.11, 0.010, 0.13), multiply(translation((0, 0.895, -0.28)), rotation(0, 0, turn + 45))), WHITE, NATION2)


def crew(f, bone='frame'):
    pose = dict(STAND, armR=(-74, 0, -4), foreR=(-20, 0, 0), armL=(-74, 0, 4), foreL=(-20, 0, 0))
    x, y, z = PUSHERS_AT
    return [Person(f, bone, (x + dx, y, z + 0.10), PUSHERS_SIZE, _PUSH, pose) for dx in (-0.26, 0.26)]


def barding(f, metal=(0.70, 0.71, 0.74), trim=WHITE, trim_team=NATION1):
    """Scale armour for horse: body, neck and face"""
    for low, front, back, out in ((0.62, 0.50, -0.64, 0.0),):
        def arc(k, y0): return [(-0.29 * k - 0.01, y0), (-0.285 * k, 0.94), (-0.20 * k, 1.15), (0, 1.235), (0.20 * k, 1.15), (0.285 * k, 0.94), (0.29 * k + 0.01, y0)]
        rows = [[(-x, y, z) for x, y in arc(k, low)] for z, k in ((back, 0.80), (back + 0.16, 1.0), (0.0, 1.0), (front - 0.16, 0.98), (front, 0.80))]
        f.put('body', skin(rows, close=False, caps=False), metal)
        for y0 in (0.86,):
            for s in (-1, 1): f.put('body', box((s * 0.292, y0, -0.07), 0.012, 0.022, 0.92), scale(metal, 0.62))
        for s in (-1, 1): f.put('body', box((s * 0.300, 0.63, -0.07), 0.016, 0.07, 1.00), trim, trim_team)
    f.put('body', skin([[(-0.24, 0.62, 0.52), (0, 0.60, 0.60), (0.24, 0.62, 0.52)], [(-0.20, 1.12, 0.46), (0, 1.14, 0.56), (0.20, 1.12, 0.46)]], close=False, caps=False), metal)
    f.put('neck', loft([(1.02, 0.39, 0.175, 0.235), (1.22, 0.57, 0.142, 0.200), (1.42, 0.71, 0.115, 0.150)], 7, caps=False), metal)
    f.put('neck', loft([(1.55, 0.78, 0.112, 0.100), (1.46, 0.90, 0.100, 0.098), (1.34, 1.03, 0.078, 0.074)], 7, caps=False), scale(metal, 1.1))
