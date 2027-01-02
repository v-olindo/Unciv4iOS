"""
Battering Ram, for the Huns: the shed with a hanging beam that Priscus saw at Naissus. Timbers that lean together like a V upside down, plaited willow and raw hides over them, and a beam with a point of iron on
long slack chains, which is hauled back by ropes and let go. Sheet: docs/ios-port/units/refs/Battering-Ram.md, built after the two photographs of the shed at Les Baux.
Two haul at the rear end of the beam, the third minds the shed and gives the beat.
"""
import math
import random
import bpy  # before bmesh, which it brings along
from mathutils import Matrix, Vector
import finish as F
from hard import *
from cover import chain, cow, hide, hurdle
from onager import plank_wheel, put_tall

MODEL, SCALE, MAN, AHEAD = 'Battering Ram', 0.370, 0.480, 0.55
FOOT, SILL, RIDGE = 0.98, 0.62, 3.85     # of the slopes: half the width at the sill, its height, the height of the ridge
Y0, Y1 = -2.30, 2.30
BEAM, LOG = 1.65, 3.32                   # heights of the beam and of the log it hangs from
LONG = LOG - BEAM                        # from the log to the middle of the beam
POINT, END = -3.15, 2.62                 # the iron, and the rear end of the beam
CHAINS = (-0.95, 0.95)
WHEEL, AXLES = 0.40, (-1.60, 1.60)
RAIL = Vector((0, 2.44, 1.27))           # the long bar at the rear at which they push
BAKE = dict(longest=0.30)            # a shed of planks and hides has large flat faces
ROPE = {1: (Vector((0.15, END - 0.16, BEAM)), Vector((0.47, 3.42, 1.42))), -1: (Vector((-0.15, END - 0.16, BEAM)), Vector((-0.47, 3.42, 1.42)))}  # where a hauling rope is made fast, and the middle of the hands that hold it
BONES = {'frame': (None, (0, 0, 0.5)), 'axleF': ('frame', (0, AXLES[0], WHEEL)), 'axleB': ('frame', (0, AXLES[1], WHEEL)), 'beam': ('frame', (0, 0, BEAM)), 'chainF': ('frame', (0, CHAINS[0], LOG)), 'chainB': ('frame', (0, CHAINS[1], LOG)),
         'haulL': (None, tuple(ROPE[1][1])), 'haulR': (None, tuple(ROPE[-1][1])), 'stores': (None, (1.75, 0.9, 0))}


def half(z): return FOOT * (RIDGE - z) / (RIDGE - SILL)  # of the width inside at a height


def wall(s):
    """Axes of a slope: x along it as one reads from outside, y up, z outwards; origin at its foot in the middle of the shed"""
    long = math.hypot(FOOT, RIDGE - SILL)
    a, b = FOOT / long, (RIDGE - SILL) / long
    m = Matrix((Vector((0, s, 0)), Vector((-s * a, 0, b)), Vector((s * b, 0, a)))).transposed().to_4x4()
    m.translation = Vector((s * FOOT, 0, SILL))
    return m, long


def build(w):
    oak, rough_wood = F.timber('hewn oak', (0.190, 0.115, 0.062), grey=0.30, hewn=0.006), F.timber('round wood', (0.150, 0.088, 0.048), grey=0.35, hewn=0.008)
    peeled, board = F.timber('peeled pine', (0.330, 0.190, 0.085), grey=0.14, hewn=0.004), F.timber('boards', (0.200, 0.125, 0.070), grey=0.45)
    willow, iron, hemp = F.timber('willow', (0.270, 0.170, 0.085), grey=0.25, hewn=0.0, mud=0.4), F.iron('black iron', (0.040, 0.036, 0.034), rust=0.35), F.rope('hemp', (0.360, 0.275, 0.165))
    skins = {kind: cow(kind + ' hide', kind) for kind in ('red', 'black', 'dun', 'pied', 'flesh')}
    rnd = random.Random(7)

    # --- Two sills on each side with the wheels between them, cross beams, the leaning timbers, collars and the log
    for s in (1, -1):
        for x in (FOOT, 0.64):
            sill = beam(0.19, 0.19, Y1 - Y0 + 0.36, oak, name='sill', bevel=0.014, rough=0.008, seed=x * 9 + s)
            w.add('frame', sill, along((s * x, Y0 - 0.18, SILL - 0.10), (s * x, Y1 + 0.18, SILL - 0.10), (0, 0, 1)), far='low' if x == FOOT else None)
    for y, size, out in ((Y0 - 0.03, 0.16, 1.16), (Y1 + 0.02, 0.21, 1.24)):
        cross = beam(size, size, 2 * out, oak, name='cross beam', bevel=0.014, rough=0.008)
        w.add('frame', cross, along((-out, y, SILL + 0.08), (out, y, SILL + 0.08), (0, 0, 1)))
    for i, y in enumerate((Y0 + 0.14, -0.75, 0.75, Y1 - 0.12)):
        for s in (1, -1):
            a, b = Vector((s * (FOOT - 0.085), y + s * 0.065, SILL)), Vector((-s * 0.10, y + s * 0.065, RIDGE + 0.22))
            w.add('frame', beam(0.13, 0.125, (b - a).length, rough_wood, name='leaning timber', bevel=0.016, rough=0.012, seed=i * 5 + s), along(a, b, (0, 1, 0)), far='low' if i in (0, 3) else None)
    for y in (Y0 + 0.16, Y1 - 0.14):
        h = half(LOG - 0.16) - 0.03
        w.add('frame', beam(0.11, 0.13, 2 * h + 0.24, oak, name='collar', bevel=0.012, rough=0.006, far=None), along((-h - 0.12, y, LOG - 0.155), (h + 0.12, y, LOG - 0.155), (0, 0, 1)))
    log = turned([(0.0, 0.0), (0.082, 0.0), (0.092, 0.02), (0.088, 2.4), (0.094, 4.98), (0.084, 5.0), (0.0, 5.0)], rough_wood, 'timber', 9, 5, 0.006, 0.02, rough=0.012, name='carrying log', bevel=0.004)
    w.add('frame', log, along((0, -2.50, LOG), (0, 2.50, LOG)))
    # Props inside the rear gable, from the cross beam to the collar
    for s in (1, -1): w.add('frame', beam(0.105, 0.105, 2.52, rough_wood, name='prop', bevel=0.012, rough=0.008, seed=s, far=None), along((s * 0.66, Y1 - 0.06, SILL + 0.14), (s * 0.13, Y1 - 0.10, LOG - 0.20), (0, 1, 0)))
    # Battens along the slopes, their ends stand out
    for s in (1, -1):
        m, long = wall(s)
        for v in (0.72, 1.62, 2.52): w.add('frame', beam(0.070, 0.070, Y1 - Y0 + 0.30, rough_wood, name='batten', bevel=0.010, rough=0.008, far=None), m @ along((-(Y1 - Y0 + 0.30) / 2, v, -0.015), ((Y1 - Y0 + 0.30) / 2, v, -0.015), (0, 0, 1)))
    # The bar they push at, lashed across the rear timbers
    rail = turned([(0.0, -1.62), (0.040, -1.62), (0.046, -1.0), (0.050, 0.0), (0.046, 1.0), (0.040, 1.62), (0.0, 1.62)], rough_wood, 'timber', 8, 5, 0.004, 0.02, rough=0.006, name='push bar', bevel=0.004)
    for z in (-half(RAIL.z) + 0.07, half(RAIL.z) - 0.07): rail[0].tall += put_tall(cord([(0.056 * math.cos(a), 0.056 * math.sin(a), z - 0.06 + 0.12 * a / (2 * math.pi * 6)) for a in (2 * math.pi * 6 * k / 84 for k in range(85))], 0.0105, hemp, far=False)[0].tall, Matrix.Identity(4))
    w.add('frame', rail, along(RAIL, RAIL + Vector((1, 0, 0))))
    for i in range(4): w.add('frame', beam(0.27, 0.035, 2.9, board, name='floor board', bevel=0.005, rough=0.004, seed=i * 2.1, far=None), along((-0.42 + 0.28 * i, -0.75, SILL + 0.02), (-0.42 + 0.28 * i, 2.15, SILL + 0.02), (0, 0, 1)))

    # --- The skin: willow below and all around, hides lapped over it from below upwards
    for s in (1, -1):
        m, long = wall(s)
        wide = Y1 - Y0
        w.add('frame', hurdle(wide, 0.92, willow, name='lower hurdle'), m @ T((-wide / 2, -0.06, 0.055)))
        # What the hides lie on, seen from inside and between them
        w.add('frame', sheet([(-wide / 2, 0.84), (wide / 2, 0.84), (wide / 2, long - 0.02), (-wide / 2, long - 0.02)], 0.030, willow, 'timber', 0.002, 'upper hurdle', far='low'), m @ T((0, 0, 0.030)))
        kinds = ['red', 'pied', 'black', 'flesh', 'red', 'dun', 'red', 'black', 'pied', 'red', 'flesh', 'red', 'black', 'red', 'dun', 'pied']
        rnd.shuffle(kinds)
        n = 0
        for row, (v, high, count) in enumerate(((1.02, 1.34, 4), (1.76, 1.36, 4), (2.48, 1.34, 4), (3.04, 1.10, 4))):
            for i in range(count):
                u = (i + 0.5 - count / 2) * 1.17 + (0.20 if row % 2 else -0.14) + rnd.uniform(-0.09, 0.09)
                skin = hide(1.66 + rnd.uniform(-0.16, 0.16), high * rnd.uniform(0.92, 1.06), skins[kinds[n % len(kinds)]], seed=100 * (s > 0) + 10 * row + i)
                w.add('frame', skin, m @ T((u, v + rnd.uniform(-0.07, 0.07), 0.062 + 0.012 * (i % 2) + 0.008 * row)) @ R(-3.2, 'X') @ R(rnd.uniform(-11, 11), 'Z'))
                n += 1
    # The ridge is closed with skins laid over it
    for i, kind in enumerate(('black', 'red', 'dun', 'red', 'black')):
        y = -1.92 + 0.96 * i
        pts = [Vector((math.sin(a) * 0.055 + math.copysign(min(0.34, max(0, abs(q) - 0.06)) * 0.29, q), 0, RIDGE + 0.055 + math.cos(a) * 0.03 - max(0, abs(q) - 0.06) * 0.95)) for q, a in ((-0.48, -1.5), (-0.24, -1.5), (-0.07, -1.2), (0.0, 0), (0.07, 1.2), (0.24, 1.5), (0.48, 1.5))]
        w.add('frame', strip(pts, 1.06, skins[kind], (0, 1, 0), 0.016, 'rawhide', name='ridge hide'), T((0, y, 0.012 * (i % 2))))

    # --- The gable in front: hurdles with hides, an opening for the beam, a flap of leather propped over it
    zo, zu = 2.38, 1.22
    front = T((0, Y0 - 0.005, 0)) @ Matrix((Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, -1, 0)))).transposed().to_4x4()
    gable = lambda pts, name: w.add('frame', hurdle(2 * FOOT, RIDGE - SILL, willow, name=name, outline=[(x + FOOT, z - SILL) for x, z in pts]), front @ T((-FOOT, SILL, 0.02)))
    gable([(-FOOT, SILL), (-0.36, SILL), (-0.36, zo), (-half(zo), zo)], 'left gable')
    gable([(0.36, SILL), (FOOT, SILL), (half(zo), zo), (0.36, zo)], 'right gable')
    gable([(-half(zo), zo), (half(zo), zo), (0.03, RIDGE - 0.06), (-0.03, RIDGE - 0.06)], 'upper gable')
    gable([(-0.36, SILL), (0.36, SILL), (0.36, zu), (-0.36, zu)], 'lower gable')
    w.add('frame', hide(1.02, 1.02, skins['red'], 71, name='gable hide'), front @ T((0.02, 2.86, 0.045)) @ R(-4, 'X'))
    w.add('frame', hide(0.62, 1.12, skins['black'], 72, name='gable hide'), front @ T((0.63, 1.28, 0.050)) @ R(-3, 'X') @ R(13, 'Z'))
    w.add('frame', hide(0.62, 1.12, skins['dun'], 73, name='gable hide'), front @ T((-0.63, 1.26, 0.050)) @ R(-3, 'X') @ R(-13, 'Z'))
    flap = [Vector((0, Y0 - 0.06, zo + 0.10)), Vector((0, Y0 - 0.26, zo + 0.035)), Vector((0, Y0 - 0.46, zo - 0.06)), Vector((0, Y0 - 0.60, zo - 0.17))]
    w.add('frame', strip(flap, 0.90, skins['flesh'], (1, 0, 0), 0.014, 'rawhide', name='flap'))
    for s in (1, -1): w.add('frame', rod([(s * 0.40, Y0 - 0.04, zo - 0.42), (s * 0.41, Y0 - 0.50, zo - 0.105)], 0.014, rough_wood, 'timber', 5, far=False, name='stick'))

    # --- The beam, its iron, its chains, the ropes at its end
    trunk = turned([(0.0, END), (0.105, END), (0.150, END - 0.10), (0.172, END - 0.16), (0.176, 1.6), (0.168, 0.0), (0.158, -1.5), (0.150, -2.42), (0.0, -2.42)], peeled, 'timber', 11, 6, 0.006, 0.02, rough=0.016, name='beam', bevel=0.006)
    spin = T((0, 0, BEAM)) @ along((0, 0, 0), (0, 1, 0), (0, 0, 1))
    for y in CHAINS:
        for k in range(7): trunk[0].tall += put_tall(cord([(math.cos(a) * 0.186, math.sin(a) * 0.186, y - 0.10 + 0.030 * (k + a / 6.2832)) for a in (2 * math.pi * j / 22 for j in range(23))], 0.0145, hemp, far=False)[0].tall, Matrix.Identity(4))
    for a in (0.4, 1.97, 3.54, 5.11): trunk[0].tall.append(strap([(math.cos(a) * 0.155, math.sin(a) * 0.155, z) for z in (-2.40, -2.15, -1.86)], [(math.cos(a), math.sin(a), 0)] * 3, 0.050, 0.009, iron))
    w.add('beam', trunk, spin)
    socket = turned([(0.150, -2.28), (0.176, -2.28), (0.180, -2.33), (0.166, -2.36), (0.160, -2.60), (0.140, -2.66), (0.0, -2.66)], iron, 'forged', 10, 5, 0.005, 0.02, name='socket', bevel=0.005)
    socket[0].tall += heads([(math.cos(a) * 0.168, math.sin(a) * 0.168, -2.47) for a in (k * math.pi / 3 for k in range(6))], (0, 0, 1), 0.030, iron, 'dome')
    w.add('beam', socket, spin)
    spike = beam(0.205, 0.205, 0.56, iron, 'forged', taper=0.13, bevel=0.010, rough=0.004, name='point')
    w.add('beam', spike, along((0, -2.60, BEAM), (0, POINT, BEAM), (0, 0, 1)) @ R(45, 'Z'))
    for bone, y in zip(('chainF', 'chainB'), CHAINS):
        w.add(bone, chain(LONG - 0.19, iron), T((0, y, LOG)))
        w.add('frame', turned([(0.090, -0.035), (0.104, -0.030), (0.104, 0.030), (0.090, 0.035)], iron, 'forged', 8, far=False, name='ring on the log', bevel=0.003), along((0, y, LOG), (0, y + 1, LOG)))
    for s, bone in ((1, 'haulL'), (-1, 'haulR')):
        a, b = ROPE[s]
        way = (b - a).normalized()
        def taut(p, a=a, b=b, bone=bone):
            t = min(1, max(0, (p - a).dot(b - a) / (b - a).length_squared))
            return {bone: t, 'beam': 1 - t}
        pts = [a, a.lerp(b, 0.5), b, b + way * 0.15, b + way * 0.19 + Vector((-s * 0.05, 0.0, -0.13)), b + way * 0.19 + Vector((-s * 0.07, -0.01, -0.48))]
        w.add(bone, cord([tuple(p) for p in pts], 0.017, hemp, name='hauling rope', sides=4, low_step=0.16, far=False), weights=taut)

    # --- Wheels between the sills
    wheel = plank_wheel(WHEEL, board, oak, iron, 0.105)
    places = [(T((0, y - AXLES[0], 0)) @ Matrix.Diagonal((s, 1, 1, 1)), bone) for bone, y in zip(('axleF', 'axleB'), AXLES) for s in (1, -1) if (bone, s) != ('axleF', 1)]
    w.add('axleF', wheel, T((0.81, AXLES[0], WHEEL)), copies=places)
    for y in AXLES: w.add('frame', beam(0.10, 0.10, 2.0, oak, name='axle', bevel=0.012, far=None), along((-1.0, y, WHEEL), (1.0, y, WHEEL), (0, 0, 1)))

    # Arrows of the defenders in the front half of the hides
    shaft, feather = F.timber('arrow', (0.330, 0.235, 0.130), grey=0.2, hewn=0), F.flat('feather', (0.42, 0.39, 0.34), 0.8)
    for s, u, v, a, c in ((1, -1.75, 1.35, 20, 12), (1, -1.30, 2.35, -14, 24), (1, -0.55, 1.75, 8, 30), (1, -1.95, 2.75, 16, 8), (-1, 1.70, 1.55, -18, 14), (-1, 1.20, 2.60, 10, 22), (-1, 0.65, 1.30, -6, 28)):
        m, long = wall(s)
        arrow = rod([(0, 0, -0.02), (0, 0, 0.56)], 0.0085, shaft, 'timber', 3, far=False, name='arrow')
        arrow += put(sheet([(-0.030, 0.0), (0.030, 0.0), (0.030, 0.11), (0.0, 0.14), (-0.030, 0.11)], 0.003, feather, 'timber', bevel=0, name='fletching', far=None), T((0, 0, 0.43)) @ R(90, 'X'))
        w.add('frame', arrow, m @ T((u, v, 0.09)) @ R(a, 'Y') @ R(-c, 'X'))

    # --- On the ground beside it: a tub of water against fire, with wet rags, and two wedges for the wheels
    tub = turned([(0.0, 0.03), (0.235, 0.03), (0.240, 0.0), (0.255, 0.0), (0.285, 0.42), (0.265, 0.42), (0.252, 0.30), (0.0, 0.30)], board, 'timber', 11, 6, 0.008, 0.03, name='tub', bevel=0.004)
    tub[0].tall += [hoop_ for z in (0.10, 0.31) for hoop_ in put_tall(turned([(0.262 + z * 0.06, z - 0.022), (0.272 + z * 0.06, z - 0.018), (0.272 + z * 0.06, z + 0.018), (0.262 + z * 0.06, z + 0.022)], iron, far=False)[0].tall, Matrix.Identity(4))]
    w.add('stores', tub, T((1.78, 0.75, 0)))
    water = turned([(0.262, 0.36), (0.0, 0.362)], F.flat('water', (0.035, 0.045, 0.045), 0.08), 'black', 11, far=False, bevel=0, name='water')
    w.add('stores', water, T((1.78, 0.75, 0)))
    for s in (1, -1):
        wedge = beam(0.16, 0.16, 0.30, oak, taper=1.0, taper_d=0.16, name='wedge', bevel=0.008, far=None)
        w.add('stores', wedge, along((s * 0.81, AXLES[1] + 0.56, 0.055), (s * 0.81, AXLES[1] + 0.26, 0.030), (0, 0, 1)))


from ram_crew import CREW, PICTURE, SKIN, TOUCH, clips, crew
