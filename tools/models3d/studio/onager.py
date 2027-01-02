"""
Catapult, for everybody: the one-armed onager of the Romans, which throws with a skein of twisted sinew and kicks like the wild ass it is named for.
Built after Payne-Gallwey's reconstruction (The Crossbow, 1903) and the one at Mora in Spain, which has wheels. Sheet: docs/ios-port/units/refs/Catapult.md.
Three ballistarii serve it: one at the winch, one with the stones, and the one who pulls the pin.
"""
import math
import random
import bpy  # before bmesh, which it brings along
from mathutils import Matrix, Vector
import finish as F
from hard import *

MODEL, SCALE, MAN = 'Catapult', 0.455, 0.570
SKEIN = Vector((0, -0.15, 0.74))
REST = 21.0  # degrees of the arm above the ground, drawn back
LONG = 2.72
TIP = SKEIN + Vector((0, math.cos(math.radians(REST)), math.sin(math.radians(REST)))) * LONG
WINCH = Vector((0, 1.36, 0.80))
FRONT, BACK, WHEEL = -1.16, 1.22, 0.37
AWAY, DEEP = 2.2, 6.0    # where the hauling rope is as long as nobody needs it: under the machine, far below the ground
BONES = {'frame': (None, (0, 0, 0.5)), 'axleF': ('frame', (0, FRONT, WHEEL)), 'axleB': ('frame', (0, BACK, WHEEL)), 'arm': ('frame', tuple(SKEIN)), 'sling': ('arm', tuple(TIP)),
         'shot': ('sling', tuple(TIP + Vector((0, 0.02, -0.62)))), 'winch': ('frame', tuple(WINCH)), 'rope0': (None, (0.30, -1.80 + AWAY, 0.72 - DEEP)), 'rope1': (None, (0.14, -3.40 + AWAY, 1.725 - DEEP)), 'stores': (None, (1.3, 0.3, 0.0)), 'pin': ('arm', tuple(SKEIN + (TIP - SKEIN) * 0.66))}
LINE, LOOP = Vector((-0.416, 2.669, 1.265)), Vector((-0.35, 1.87, 0.800))  # the end of the lanyard: in the hand of the one who pulls it, and hung over the end of the frame
BONES['line'] = (None, tuple(LINE))
TOUCH = {('rope1', part): 'the hauling rope lies over his shoulder' for part in ('trunk', 'arms', 'head')}  # contacts that are meant, for mtest.py
TRACE = ((-0.005, -0.17, -0.030), (-0.025, -0.33, -0.220), (-0.040, -0.37, -0.560))  # from the top of his left shoulder down before his chest
CROSS, GRIP = 1.19, 0.50  # of the bars the winch is turned with: how far out, and how far from the middle the hands are
ROPE_AT = SKEIN + (TIP - SKEIN) * 0.66 + Vector((0, 0, -0.07))


def build(w):
    oak = F.timber('oak', (0.142, 0.098, 0.060), grey=0.80)
    dark = F.timber('tarred oak', (0.088, 0.056, 0.033), grey=0.50, dust=0.35)
    ash = F.timber('ash', (0.245, 0.140, 0.062), grey=0.18, hewn=0.003)
    plank = F.timber('elm', (0.128, 0.085, 0.050), grey=0.66)
    iron, sinew, hemp, hide = F.iron('wrought iron', rust=0.85), F.rope('sinew', (0.47, 0.355, 0.205)), F.rope('hemp', (0.36, 0.265, 0.150)), F.canvas('sacking', (0.40, 0.315, 0.20), stains=0.8)
    bronze, stone = F.bronze('washer bronze'), F.stone()
    X = 0.74
    def up(x, y, z): return along((x, y, z), (x, y - 1, z), (0, 0, 1))  # along the machine to the front, height is y

    # Two soles, deeper where the skein goes through them
    half, rise = 0.17, 0.075
    outline = [(0, -half), (3.72, -half), (3.72, half * 0.55), (3.60, half), (2.62, half), (2.44, half + rise), (1.76, half + rise), (1.58, half), (0.12, half), (0, half * 0.55)]
    sole = slab(outline, 0.27, oak, bevel=0.016, rough=0.010, seed=3, name='sole', low=outline)
    # slab: along z, across x. Here across is up, so it is turned on its side
    hard_sole = put(sole, R(90, 'Z'))
    add_tall(sole[0])
    for z, wide in ((0.16, 0.07), (1.34, 0.055), (2.84, 0.055), (3.56, 0.07)):
        sole[0].tall.append(hoop(0.27, 2 * half, z, wide, 0.010, iron))
    for z in (0.16, 1.34, 2.84, 3.56):
        for s in (-1, 1): sole[0].tall += heads([(s * 0.147, h, z) for h in (-0.09, 0.09)], (s, 0, 0), 0.040, iron, 'dome')
    w.mirrored('frame', sole, along((X, 1.96, 0.66), (X, -1.76, 0.66)))

    # Beams across, their tenons through the soles and wedged
    for y, z, tall, wide in ((1.74, 0.66, 0.21, 0.20), (0.62, 0.60, 0.20, 0.19), (-1.55, 0.66, 0.22, 0.20)):
        b = beam(wide, tall, 2 * (X - 0.135), dark, name=f'cross {y}')
        w.add('frame', b, along((-X + 0.135, y, z), (X - 0.135, y, z), (0, 0, 1)))
        end = beam(wide * 0.62, tall * 0.56, 0.13, oak, name=f'tenon {y}', bevel=0.010)
        add_tall(end[0], *put_tall(beam(0.05, tall * 0.95, 0.035, ash, name='wedge')[0].tall, T((0, 0, 0.045))))
        w.mirrored('frame', end, along((X + 0.135, y, z), (X + 0.265, y, z), (0, 0, 1)), far=None)
    # Floor boards before the winch, where stones wait
    for i, x in enumerate((-0.42, -0.14, 0.14, 0.42)): w.add('frame', beam(0.265, 0.045, 1.06, plank, bevel=0.006, rough=0.005, seed=i * 3.3, name=f'board {i}'), along((x, 1.66, 0.79), (x, 0.60, 0.755)), far='low' if i in (1, 2) else None)

    # The buffer: two posts, a beam on top of them, and struts to the front
    Y, TOP = -0.66, 2.42
    post = slab([(0, -0.15), (TOP - 0.90, -0.15), (TOP - 0.82, -0.10), (TOP - 0.82, 0.10), (TOP - 0.90, 0.15), (0, 0.15)], 0.28, oak, bevel=0.014, rough=0.008, seed=8, name='post')
    post[0].tall += [hoop(0.30, 0.28, z, 0.065, 0.010, iron) for z in (0.10, 0.98, 1.44)]
    w.mirrored('frame', post, T((X, Y, 0.82)))
    shoe = beam(0.34, 0.38, 0.09, oak, name='post foot', bevel=0.02)
    w.mirrored('frame', shoe, T((X, Y, 0.80)), far=None)
    head_beam = beam(0.25, 0.29, 2.14, oak, name='buffer beam', bevel=0.016, rough=0.010)
    head_beam[0].tall += [hoop(0.25, 0.29, z, 0.06, 0.010, iron) for z in (0.10, 2.04)]
    w.add('frame', head_beam, along((-1.07, Y + 0.17, 2.06), (1.07, Y + 0.17, 2.06), (0, 0, 1)))
    bolts = [head((s * 1.0 * X + dx, Y + 0.17 + 0.145, 2.06 + dz), (0, 1, 0), 0.06, iron) for s in (-1, 1) for dx, dz in ((-0.06, 0.07), (0.06, -0.07))]
    for o in bolts: o.matrix_world = head_beam[0].low.matrix_world.inverted() @ o.matrix_world
    add_tall(head_beam[0], *bolts)
    strut = beam(0.17, 0.19, (Vector((0, Y - 0.12, 2.02)) - Vector((0, -1.62, 0.86))).length, dark, name='strut', bevel=0.012)
    w.mirrored('frame', strut, along((X, -1.62, 0.86), (X, Y - 0.12, 2.02)))
    heel = beam(0.22, 0.13, 0.30, oak, name='strut heel')
    w.mirrored('frame', heel, along((X, -1.50, 0.87), (X, -1.76, 0.87)), far=None)

    # The cushion the arm strikes: sacking stuffed with chaff, corded onto the beam
    bag = [(0.02, -0.30), (0.15, -0.285), (0.205, -0.20), (0.215, 0.0), (0.205, 0.20), (0.15, 0.285), (0.02, 0.30)]
    pad = turned(bag, hide, 'canvas', 14, 8, 0.012, 0.03, bevel=0, rough=0.035, seed=4, name='cushion')
    for z in (-0.19, -0.065, 0.065, 0.19): pad[0].tall += put_tall(cord([(0.222 * math.cos(a), 0.222 * math.sin(a), z + 0.008 * math.sin(3 * a)) for a in (2 * math.pi * k / 20 for k in range(21))], 0.014, hemp)[0].tall, Matrix.Identity(4))
    w.add('frame', pad, along((-0.001, Y + 0.255, 2.06), (1, Y + 0.255, 2.06)) @ Matrix.Diagonal((1.12, 0.86, 1, 1)))

    # The skein: cords of sinew, twisted against the arm from both ends, over iron bars on bronze washers
    def twist(x0, x1, turns, r0, r1):
        """A bundle that narrows to where the arm sits"""
        things = []
        for s in range(9):
            pts = []
            for i in range(25):
                t = i / 24
                a = 2 * math.pi * (s / 9 + turns * t)
                r = (r0 + (r1 - r0) * t) * 0.72
                pts.append((x0 + (x1 - x0) * t, math.cos(a) * r, math.sin(a) * r))
            things += cord(pts, r0 * 0.36, sinew, strands=3, far=False, name='skein')[0].tall
        low = mesh(tube_of([(x0, 0, 0), ((x0 + x1) / 2, 0, 0), (x1, 0, 0)], lambda t: r0 + (r1 - r0) * t, 10), 'skein', sharp=180)
        return [Bit(low, things, 'hemp', 'low')]
    for s in (-1, 1): w.add('frame', twist(s * (X + 0.235), s * 0.075, 1.35 * s, 0.135, 0.120), T(SKEIN))
    plate = beam(0.46, 0.46, 0.024, iron, 'forged', name='counter plate', bevel=0.006, rough=0.0)
    plate[0].tall += heads([(a * 0.18, b * 0.18, 0.024) for a in (-1, 1) for b in (-1, 1)], (0, 0, 1), 0.055, iron, 'dome')
    w.mirrored('frame', plate, along((X + 0.135, *SKEIN[1:]), (X + 0.2, *SKEIN[1:]), (0, 0, 1)), far=None)
    teeth = 22
    gear = [((0.215 if k % 4 in (1, 2) else 0.185) * math.cos(2 * math.pi * k / (teeth * 4)), (0.215 if k % 4 in (1, 2) else 0.185) * math.sin(2 * math.pi * k / (teeth * 4))) for k in range(teeth * 4)]
    ring = mesh(prism(gear, 0.05), 'washer high', bronze)
    inner = mesh(spun([(0.165, 0.05), (0.168, 0.095), (0.150, 0.105), (0.132, 0.095), (0.130, 0.04)], 48), 'washer rim', bronze)
    low = mesh(spun([(0.20, 0), (0.20, 0.05), (0.165, 0.055), (0.158, 0.10), (0.125, 0.095), (0.120, 0.05)], 16), 'washer')
    bar = beam(0.050, 0.085, 0.36, iron, 'forged', name='lever', bevel=0.008, rough=0.002)
    at = along((X + 0.159, *SKEIN[1:]), (X + 1, *SKEIN[1:]), (0, 0, 1))
    w.mirrored('frame', [Bit(low, [ring, inner], 'gunmetal', None)], at)
    w.mirrored('frame', bar, at @ T((0, -0.18, 0.105)) @ R(-90, 'X'), far='low')
    # Outside, the cords come out of the washer, lie over the bar and go in again beside it
    ends = []
    for i in range(8):
        z, lean = -0.094 + 0.027 * i, 0.016 * math.sin(i * 2.3)
        half_ = math.sqrt(max(0.0, 0.118 ** 2 - z ** 2))
        pts = [(-0.06, -half_ * 0.55, z * 0.9), (0.065, -half_ * 0.72, z), (0.125, -0.052 - lean * 0.3, z + lean * 0.4), (0.152, 0.0, z + lean), (0.125, 0.052 - lean * 0.3, z + lean * 0.7), (0.065, half_ * 0.72, z), (-0.06, half_ * 0.55, z * 0.9)]
        ends += cord([(z_, y_, x_) for x_, y_, z_ in pts], 0.0155, sinew, strands=3, far=False, name='skein')[0].tall
    over = beam(0.205, 0.185, 0.095, sinew, 'hemp', name='ends of the skein', bevel=0, rough=0, taper=0.62, far=None)
    bpy.data.objects.remove(over[0].tall.pop())
    over[0].tall += ends
    over[0].low.matrix_world = T((0, 0, 0.060))
    w.mirrored('frame', over, at)
    pawl = beam(0.045, 0.05, 0.16, iron, 'forged', name='pawl', taper=0.5, bevel=0.006, rough=0)
    w.mirrored('frame', pawl, along((X + 0.18, SKEIN.y + 0.34, SKEIN.z + 0.13), (X + 0.18, SKEIN.y + 0.19, SKEIN.z + 0.08)), far=None)

    # The arm: ash, eight-sided, bound with cord so that it does not split
    way = (TIP - SKEIN).normalized()
    shaft = arm_of(ash, LONG + 0.34)
    for z in (0.52, 0.98, 1.46, 1.96, 2.40, 2.92):
        r = 0.105 - 0.052 * z / 3.06
        for k in range(5): shaft[0].tall += cord([(math.cos(a) * (r + 0.008), math.sin(a) * (r + 0.008), z + 0.021 * (k + a / 6.283)) for a in (2 * math.pi * j / 16 for j in range(17))], 0.0115, hemp, far=False)[0].tall
    w.add('arm', shaft, along(SKEIN - way * 0.34, TIP))
    hook = rod([(0, 0, -0.10), (0, 0, 0.06), (0, -0.035, 0.115), (0, -0.085, 0.10)], 0.020, iron, name='sling hook', far=False, sides=5)
    w.add('arm', hook, along(TIP, TIP + way, (0, 0, 1)))
    cap = turned([(0.062, -0.10), (0.064, -0.02), (0.050, 0.0), (0, 0.0)], iron, steps=8, name='ferrule', far=False)
    w.add('arm', cap, along(TIP, TIP + way))
    # Iron eye where the winch takes hold, with the slip hook and its lanyard
    eye = turned([(0.090, -0.045), (0.100, -0.04), (0.100, 0.04), (0.090, 0.045)], iron, steps=10, name='arm band', far=False)
    w.add('arm', eye, along(SKEIN + way * LONG * 0.66 - way * 0.02, TIP))
    w.add('pin', rod([tuple(ROPE_AT), tuple(ROPE_AT + Vector((0, 0.01, -0.11))), tuple(ROPE_AT + Vector((0, 0.06, -0.15))), tuple(ROPE_AT + Vector((0, 0.05, -0.08)))], 0.017, iron, name='slip hook', far=False, sides=5))

    # The lanyard: from the trip of the hook to the hand of the one who lets the shot go
    l0, l1 = ROPE_AT + Vector((-0.01, 0.07, -0.07)), LINE
    def drawn(p, a=l0, b=l1):
        t = min(1, max(0, (p - a).dot(b - a) / (b - a).length_squared))
        return {'line': t, 'pin': 1 - t}
    w.add('line', cord([tuple(l0), tuple(l0.lerp(l1, 0.33) - Vector((0, 0, 0.035))), tuple(l0.lerp(l1, 0.67) - Vector((0, 0, 0.035))), tuple(l1)], 0.010, hemp, name='lanyard', sides=4, low_step=0.3, far=False), weights=drawn)
    w.add('line', cord([tuple(l1 + Vector((0.040 * math.cos(a), 0, -0.055 + 0.055 * math.sin(a)))) for a in (math.pi / 2 + 2 * math.pi * i / 8 for i in range(9))], 0.010, hemp, name='loop', sides=4, low_step=0.03, far=False))

    # The sling: two cords to a pouch of hide with the stone
    shot = TIP + Vector((0, 0.02, -0.62))
    for x in (-1, 1):
        w.add('sling', cord([tuple(TIP + Vector((0, -0.06 * (x > 0), 0.02))), tuple(shot + Vector((x * 0.13, 0.05 * x, 0.26))), tuple(shot + Vector((x * 0.168, 0, 0.03)))], 0.015, hemp, name='sling cord', sides=4, low_step=0.25))
    pouch = turned([(0.155, 0.055), (0.172, 0.0), (0.160, -0.07), (0.115, -0.135), (0.0, -0.165)], F.canvas('hide', (0.22, 0.125, 0.062), stains=0.5), 'rawhide', 12, 7, 0.01, 0.03, bevel=0, rough=0.02, name='pouch')
    # Sewn of four pieces: the seams with their stitches, a rope in the hem, and the two straps that carry it
    bowl = [(0.158, 0.050), (0.176, 0.0), (0.165, -0.07), (0.119, -0.138), (0.03, -0.168)]
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        line = [(math.cos(a) * r, math.sin(a) * r, z) for r, z in bowl]
        pouch[0].tall += rod(line, 0.0055, F.canvas('hide', (0.16, 0.088, 0.045), stains=0.5), far=False, sides=6)[0].tall
        for i in range(11):
            t = (i + 0.5) / 11 * (len(line) - 1)
            p = Vector(line[int(t)]).lerp(Vector(line[int(t) + 1]), t % 1)
            side = Vector((-math.sin(a), math.cos(a), 0)) * 0.014
            pouch[0].tall += rod([tuple(p - side), tuple(p * 1.03), tuple(p + side)], 0.0024, hemp, far=False, sides=5)[0].tall
    pouch[0].tall += cord([(0.160 * math.cos(a), 0.160 * math.sin(a), 0.055) for a in (2 * math.pi * k / 24 for k in range(25))], 0.0095, hemp, far=False)[0].tall
    strap_ = [(0.168, 0.07), (0.181, 0.0), (0.170, -0.07), (0.123, -0.142), (0.0, -0.172)]
    for s in (-1, 1):
        band = strip([(s * r, 0, z) for r, z in strap_], 0.045, F.canvas('hide', (0.13, 0.070, 0.036), stains=0.4), axis=(0, 1, 0), thick=0.005, made_of='rawhide', name='sling strap', far=None)
        pouch[0].tall += put_tall(band[0].tall, Matrix.Identity(4))
    w.add('sling', pouch, T(shot) @ Matrix.Diagonal((1.08, 0.94, 1, 1)))
    ball = ball_of(0.130, stone, 5)
    w.add('shot', ball, T(shot + Vector((0, 0, 0.005))))

    # The winch, its ratchet, and the rope to the arm
    roller = turned([(0.0, -0.98), (0.085, -0.98), (0.085, -0.61), (0.098, -0.58), (0.098, 0.58), (0.085, 0.61), (0.085, 0.98), (0.0, 0.98)], ash, 'timber', 12, 7, 0.004, 0.03, name='winch')
    for z in (-0.90, 0.90):
        for k in range(2): roller[0].tall += put_tall(beam(0.055, 0.055, 0.06, F.flat('hole', (0.012, 0.009, 0.007)), name='socket', rough=0)[0].tall, T((0, 0, z)) @ R(90 * k, 'Z') @ R(90, 'Y') @ T((0, 0, 0.030)))
    for z in (-0.94, 0.94): roller[0].tall += put_tall(turned([(0.088, -0.02), (0.096, -0.016), (0.096, 0.016), (0.088, 0.02)], iron, far=False)[0].tall, T((0, 0, z)))
    lying = along(WINCH, WINCH + Vector((1, 0, 0)))
    w.add('winch', roller, lying)
    cog = [((0.155 if k % 2 else 0.118) * math.cos(math.pi * k / 14 + (0.16 if k % 2 else 0)), (0.155 if k % 2 else 0.118) * math.sin(math.pi * k / 14 + (0.16 if k % 2 else 0))) for k in range(28)]
    w.mirrored('winch', [Bit(mesh(spun([(0.142, 0), (0.142, 0.03), (0, 0.032)], 14), 'ratchet'), [mesh(prism(cog, 0.03, 0.0), 'ratchet high', iron)], 'forged', None)], along(WINCH + Vector((X + 0.145, 0, 0)), WINCH + Vector((2, 0, 0))))
    for x in (-0.13, 0.13):
        turns = [(math.cos(a) * 0.116, math.sin(a) * 0.116, x - 0.045 + 0.09 * a / (2 * math.pi * 4)) for a in (2 * math.pi * 4 * k / 64 for k in range(65))]
        coil = cord(turns, 0.0145, hemp, far=False)[0].tall
        w.add('winch', [Bit(mesh(spun([(0.098, x - 0.060), (0.130, x - 0.052), (0.130, x + 0.052), (0.098, x + 0.060)], 12), 'coil'), coil, 'hemp', None)], lying)
    a0, a1 = ROPE_AT + Vector((0, 0.03, -0.14)), WINCH + Vector((0, -0.05, 0.115))
    def hauls(p, a0=a0, a1=a1):  # one end goes with the arm, the other with the frame
        t = min(1, max(0, (p - a1).dot(a0 - a1) / (a0 - a1).length_squared))
        return {'pin': t, 'frame': 1 - t}
    for x in (-0.13, 0.13): w.add('pin', cord([tuple(a0 + Vector((x * 0.1, 0, 0))), tuple((a0 + a1) / 2 + Vector((x * 0.6, 0, 0))), tuple(a1 + Vector((x, 0, 0)))], 0.0145, hemp, name='hauling rope', sides=4, low_step=0.3), weights=hauls)

    # A cross of bars at either end, outside of the wheels, to wind it with
    for s in (-1, 1):
        w.add('winch', rod([(s * 0.96, 0, 0), (s * (CROSS + 0.05), 0, 0)], 0.062, ash, 'timber', sides=8, far=False, name='roller end'), T(WINCH))
    spoke = turned([(0.0, -GRIP - 0.07), (0.021, -GRIP - 0.065), (0.025, -GRIP + 0.10), (0.036, -0.10), (0.036, 0.10), (0.025, GRIP - 0.10), (0.021, GRIP + 0.065), (0.0, GRIP + 0.07)], ash, 'timber', 6, 4, 0.004, 0.02, name='bar')
    turns = [(T(Vector((s * CROSS, 0, 0)) - Vector((CROSS, 0, 0))) @ T(WINCH) @ R(90 * k, 'X') @ T(-WINCH), 'winch') for s in (1, -1) for k in (0, 1) if (s, k) != (1, 0)]
    w.add('winch', spoke, T(WINCH + Vector((CROSS, 0, 0))) @ R(45, 'X'), copies=turns)

    # A rope to haul it by, which is under the ground unless somebody has it over his shoulder
    a, b = Vector(BONES['rope0'][1]), Vector(BONES['rope1'][1])
    def taut(p, a=a, b=b):
        t = min(1, max(0, (p - a).dot(b - a) / (b - a).length_squared))
        return {'rope1': t, 'rope0': 1 - t}
    w.add('rope0', cord([tuple(a), tuple(a.lerp(b, 0.5) - Vector((0, 0, 0.03))), tuple(b), *(tuple(b + Vector(p)) for p in TRACE)], 0.020, hemp, name='trace', sides=4, low_step=0.16, far=False), weights=taut)

    # Axles and wheels of planks with battens, shod with iron
    for bone, y in (('axleF', FRONT), ('axleB', BACK)):
        block = beam(0.20, 0.20, 1.50, dark, name='axle bed')
        w.add('frame', block, along((-0.75, y, 0.41), (0.75, y, 0.41), (0, 0, 1)), far=None)
    wheel = plank_wheel(WHEEL, plank, oak, iron)
    places = []
    for bone, y in (('axleF', FRONT), ('axleB', BACK)):
        for s in (-1, 1):
            if bone == 'axleF' and s == 1: continue
            places.append((T((0, y - FRONT, 0)) @ Matrix.Diagonal((s, 1, 1, 1)) @ (R(37, 'X') if False else Matrix.Identity(4)), bone))
    w.add('axleF', wheel, T((X + 0.285, FRONT, WHEEL)), copies=places)

    # On the ground beside it: stones, handspikes, a tub of water for the skein's pads
    rnd = random.Random(4)
    spots = [(1.52, 0.46, 0), (1.80, 0.34, 0), (1.62, 0.72, 0), (1.90, 0.62, 0), (1.70, 0.53, 0.20)]
    for i, (x, y, z) in enumerate(spots):
        b = ball_of(0.132, stone, i + 11, name=f'stone {i}')
        w.add('stores', b, T((x, y, 0.125 + z)) @ R(rnd.uniform(0, 360), 'X') @ R(rnd.uniform(0, 360), 'Z'))
    w.add('stores', beam(0.055, 0.050, 1.55, ash, name='spare handspike', taper=0.72, bevel=0.012), along((-1.52, 0.95, 0.035), (-1.66, -0.55, 0.035)))


def put_tall(things, m):
    for t in things: t.matrix_world = m @ t.matrix_world
    return things


def prism(outline, thick, z=0.0):
    """An outline in x and y, thick along z"""
    import bmesh
    b = bmesh.new()
    face = b.faces.new([b.verts.new((x, y, z)) for x, y in outline])
    out = bmesh.ops.extrude_face_region(b, geom=[face])
    bmesh.ops.translate(b, verts=[g for g in out['geom'] if isinstance(g, bmesh.types.BMVert)], vec=(0, 0, thick))
    return b


def tube_of(points, radius, sides):
    import hard
    return hard._tube([Vector(p) for p in points], radius, sides)


def spun(profile, steps):
    import hard
    return hard._spun(profile, steps)


def arm_of(look, long):
    """Eight-sided, thickest where it sits in the skein"""
    import hard
    def r(t): return 0.088 + 0.030 * math.sin(math.pi * min(1, t / 0.24)) - 0.050 * max(0, t - 0.12)
    n = 14
    points = [Vector((0, 0.05 * math.sin(math.pi * i / n) * 0.5, long * i / n)) for i in range(n + 1)]
    high = mesh(hard._tube(points, r, 8), 'arm high', look, sharp=30)
    uneven(high, 0.008, 0.2, 6)
    bevelled(high, 0.010, 2, 25)
    low = mesh(hard._tube([points[i] for i in (0, 3, 8, 14)], r, 6), 'arm', sharp=180)
    return [Bit(low, [high], 'timber', mesh(hard._tube([points[0], points[-1]], lambda t: r(t) * 1.1, 4), 'arm far', sharp=60))]


def ball_of(radius, look, seed, name='stone', made_of='rock', rough=0.14):
    import bmesh
    b = bmesh.new()
    bmesh.ops.create_icosphere(b, subdivisions=5, radius=radius)
    high = mesh(b, name + ' high', look, sharp=180)
    uneven(high, radius * rough, radius * 0.8, seed)
    def low(k):
        b = bmesh.new()
        bmesh.ops.create_icosphere(b, subdivisions=k, radius=radius * 1.01)
        return b
    return [Bit(mesh(low(2), name, sharp=180), [high], made_of, mesh(low(1), name + ' far', sharp=180))]


def plank_wheel(radius, plank, batten, iron, thick=0.10):
    """Three planks side by side, held by two battens, an iron tyre nailed around. Around x, its outer side to +x."""
    import bmesh
    highs = []
    rim = radius - 0.012
    for i, (x0, x1) in enumerate(((-rim, -0.135), (-0.131, 0.128), (0.132, rim))):
        edge, steps = [], 14
        for k in range(steps + 1):
            x = x0 + (x1 - x0) * k / steps
            edge.append((x, math.sqrt(max(0, rim ** 2 - x ** 2))))
        outline = [(v, u) for u, v in edge] + [(-v, u) for u, v in reversed(edge)]
        clean = [p for j, p in enumerate(outline) if (Vector(p) - Vector(outline[j - 1])).length > 1e-4]
        part = slab(clean, thick, plank, bevel=0.007, rough=0.006, seed=i * 5 + 2, name=f'wheel plank {i}')
        highs += put_tall(part[0].tall, R(90, 'Z'))  # lies in the plane of y and z, thick along x
        bpy.data.objects.remove(part[0].low)
    for s in (-1, 1):
        b = beam(0.085, 0.045, 0.56, batten, name='batten', bevel=0.010, rough=0.003)
        t = along((thick / 2 + 0.012, -0.28, s * 0.155), (thick / 2 + 0.012, 0.28, s * 0.155), (1, 0, 0))
        highs += put_tall(b[0].tall, t)
        bpy.data.objects.remove(b[0].low)
        highs += heads([(thick / 2 + 0.034, y, s * 0.155) for y in (-0.22, -0.07, 0.07, 0.22)], (1, 0, 0), 0.030, iron, 'dome')
    tyre = mesh(spun_ring([(rim, -thick / 2), (radius, -thick / 2), (radius, thick / 2), (rim, thick / 2)], 96), 'tyre high', iron)
    tyre.matrix_world = LYING
    highs.append(tyre)
    for k in range(18):
        a = 2 * math.pi * k / 18
        highs.append(head((0.0, math.cos(a) * radius, math.sin(a) * radius), (0, math.cos(a), math.sin(a)), 0.026, iron, 'square'))
    hub = turned([(0.0, thick / 2 + 0.10), (0.050, thick / 2 + 0.10), (0.058, thick / 2 + 0.02), (0.100, thick / 2 + 0.015), (0.105, thick / 2 - 0.01)], iron, 'forged', 10, 6, 0.004, 0.02, name='wheel hub', far=False)
    put(hub, LYING)
    pin = beam(0.022, 0.030, 0.17, iron, 'forged', name='linch pin', bevel=0.004, rough=0)
    hub[0].tall += put_tall(pin[0].tall, T((thick / 2 + 0.075, 0, -0.085)))
    bpy.data.objects.remove(pin[0].low)
    low = mesh(spun([(0.0, thick / 2), (radius, thick / 2), (radius, -thick / 2), (0.0, -thick / 2)], 20), 'wheel', sharp=40)
    low.matrix_world = LYING
    away = mesh(spun([(0.0, thick / 2), (radius, thick / 2), (radius, -thick / 2), (0.0, -thick / 2)], 11), 'wheel far', sharp=40)
    away.matrix_world = LYING
    return [Bit(low, highs, 'timber', away), *hub]


def spun_ring(profile, steps):
    import hard
    return hard._spun(profile, steps, True)


# --- The crew

CREW = 3
PICTURE = ((1536, 768), [(0, 0, 768), (768, 0, 384), (1152, 0, 384), (768, 384, 384)])
SKIN = 2300


def crew(k):
    """Ballistarii: wool tunics girt up for work, boots of straps, a scarf against the chafing of ropes. Two in the nation's colour, one in undyed wool."""
    import materials as M
    from uniforms import gunner
    build_, seed, scowl, photo, tint, hair, iris = (
        ('broad', 41, 0.45, 'middleage_caucasian_male', (0.84, 0.66, 0.53), (0.050, 0.034, 0.024), (0.11, 0.07, 0.03)),
        ('soldier', 52, 0.25, 'young_caucasian_male', (0.88, 0.71, 0.58), (0.085, 0.050, 0.028), (0.13, 0.08, 0.04)),
        ('veteran', 63, 0.65, 'middleage_caucasian_male', (0.80, 0.62, 0.50), (0.19, 0.17, 0.15), (0.10, 0.11, 0.09)))[k]
    p = gunner(build_, seed, scowl, k, skin=photo, tint=tint, hair=hair, iris=iris)
    dye = M.woven('dyed wool', (0.80, 0.80, 0.80), threads=700, deep=0.88)
    wool = M.woven('undyed wool', (0.52, 0.43, 0.30), threads=700, deep=0.88)
    leather, hide = M.hide(f'leather {k}', (0.13, 0.065, 0.032), rough=0.6), M.hide(f'boot {k}', (0.19, 0.095, 0.045))
    bronze, cord_ = M.metal('bronze', (0.60, 0.40, 0.20)), M.plain('lace', (0.24, 0.13, 0.06), 0.8)
    cloth, team = ((dye, 0.5), (wool, 1.0), (dye, 0.5))[k]
    trim = ((0.10, M.woven('dyed trim', (0.80, 0.80, 0.80), threads=700, deep=0.88)) if k == 1 else None)
    p.shirt(cloth, sleeve=0.52, team=team, triangles=900)
    p.skirt(cloth, long=0.34, flare=0.34, folds=9, team=team, triangles=460, trim=trim, trim_team=0.5)
    p.belt(leather, wide=0.055, knot=False, buckle=bronze, triangles=200)
    if k != 1: p.scarf(wool if k == 0 else M.woven('red wool', (0.36, 0.075, 0.045), threads=700, deep=0.88), team=1.0, triangles=280, end=0.10)
    p.hair(long=(0.030, 0.040, 0.026)[k], lift=0.30, curl=0.45, triangles=620, few=36, count=2400)
    if k == 2:
        p.beard(0.017, triangles=420, count=1500)
        p.moustache(0.034, 0.012, count=1300, long=0.013)
    p.brows()
    p.shoes(hide, high=0.060, cord=cord_, triangles=200)
    if k == 0: p.cuff(leather, 'R', cord=cord_, triangles=110)
    return p


# --- How it is served

def clips(stage):
    from moves import CHEST, HIP, LOOSE, SHADE, breathing, cycle, falling, flinching, gait, going, sitting, waiting
    from stage import Free, On, Pose, smooth, where
    k, m = stage.k, 1 / (MAN / 0.65)
    TOP = 69.0                       # degrees from drawn back to the cushion
    TURNS = -1080.0                  # degrees of the winch to draw it
    def soft(a, b, t): return smooth(min(1, max(0, (t - a) / (b - a))))

    # Where they stand: behind the bars of the winch on either side, and the third beside the arm's end
    A = (CROSS * k, WINCH.y * k + 0.575, 4)
    B = (-CROSS * k, WINCH.y * k + 0.575, -4)
    C = (-0.62, 2.02, 28)

    def spoke_at(s, a):
        """A place on a bar of the winch [a] degrees from the top towards the men, in the metres of the machine as it is at rest: the bone carries it on"""
        r = math.radians(a)
        return (s * CROSS, WINCH.y + math.sin(r) * GRIP, WINCH.z + math.cos(r) * GRIP)
    def on_bar(s, side, turned_, lean=0.0):
        """Hands that wind: each holds one bar through an eighth of a turn and more, and reaches back for the next but one, while the other pulls"""
        first = 45 + (0 if (side == 'R') == (s > 0) else 90)
        def hold(angle):  # of the bar now
            own = angle - turned_                     # where that place is when the winch is at rest
            x = s * CROSS + (0.02 if side == 'L' else -0.02)
            r = math.radians(own)
            return On('winch', (x, WINCH.y + math.sin(r) * GRIP, WINCH.z + math.cos(r) * GRIP), (0, math.sin(r), math.cos(r)) if True else None, (0, -math.cos(r), math.sin(r)), (0.5 if side == 'L' else -0.5, -0.55, -0.25))
        u = ((turned_ + first + 8) % 180) / 180      # 0: takes hold
        start, far = -8.0, 100.0
        if u < far / 180: return hold(start + u * 180)
        v = (u - far / 180) / (1 - far / 180)
        r = math.radians(start + far - far * smooth(v))
        out = GRIP * k / (MAN / 0.65)
        return None if False else Lifted(s, side, start + far - far * smooth(v), 0.10 * math.sin(math.pi * v))

    class Lifted:
        """On the way back to the next bar: along the same circle, a little outside of it"""
        def __init__(self, s, side, angle, off): self.s, self.side, self.angle, self.off = s, side, angle, off
        def now(self, st, man):
            r = math.radians(self.angle)
            own = man.place_now.inverted() @ st.whole('frame')
            p = own @ Vector((self.s * CROSS, WINCH.y + math.sin(r) * (GRIP + self.off), WINCH.z + math.cos(r) * (GRIP + self.off)))
            ax = lambda v: Vector((v.x, v.z, -v.y))
            shaft = ax((own.to_3x3() @ Vector((0, math.sin(r), math.cos(r)))).normalized())
            knuckles = ax((own.to_3x3() @ Vector((0, -math.cos(r), math.sin(r)))).normalized())
            return ax(p) + man.wrist_from_fist(shaft, knuckles), shaft, knuckles, Vector((0.5 if self.side == 'L' else -0.5, -0.55, -0.25))

    def at_bar(side, s, a, x=0.0): return lambda t: on_fixed(side, s, a)
    def on_fixed(side, s, a):
        r = math.radians(a)
        return On('winch', (s * CROSS, WINCH.y + math.sin(r) * GRIP, WINCH.z + math.cos(r) * GRIP), (0, math.sin(r), math.cos(r)), (0, -math.cos(r), math.sin(r)), (0.5 if side == 'L' else -0.5, -0.5, -0.3))

    # --- Waiting, drawn and loaded
    def still(st, t):
        st.turn('sling', x=1.6 * math.sin(2 * math.pi * t / 3.0), y=2.2 * math.sin(2 * math.pi * t / 4.0 + 1))
        st.shift('line', z=0.015 * math.sin(2 * math.pi * t / 4.0))
    def nearer(script): return [(t, p.but(ahead=0.07, hips=(4, *p.hips[1:]))) for t, p in script]
    a = nearer(breathing(A, 0, 12.0, [(0, (4, 8, 0), 0), (3.0, (2, -32, 0), 0.5), (5.2, (16, -20, 0), 0.4), (7.0, (2, 24, 0), 0.2), (9.6, (6, 4, 0), 0.1)], lambda b, t: dict(R=HIP['R'](b), L=on_fixed('L', 1, 45))))
    b = breathing(B, 1, 12.0, [(0, (3, -6, 0), 0), (2.2, (10, 30, 0), 0.6), (4.6, (0, -28, 0), 0.0), (8.4, (4, 12, 0), 0.3)], lambda b, t: dict(R=on_fixed('R', -1, 45) if t < 4.0 or t > 9 else LOOSE['R'](0.02, b), L=HIP['L'](b) if t < 5 or t > 10.5 else CHEST['L'](b)))
    def lanyard(b=0): return On('line', tuple(LINE + Vector((0, 0, -0.06))), (0.88, 0.47, 0), (0.42, -0.79, 0.3), (0.5, -0.4, -0.4))
    c = breathing(C, 0, 12.0, [(0, (2, -14, 0), 0), (1.6, (-3, -30, 0), 0.3), (5.4, (4, 10, 0), 0.5), (8.0, (12, -18, 0), 0.1)], lambda b, t: dict(R=SHADE['R']() if 1.4 < t < 5.0 else HIP['R'](b), L=lanyard(b)))
    stage.stand(a[0][1], b[0][1], c[0][1])
    ready = (a[0][1], b[0][1], c[0][1])
    stage.clip('idle', 12.0, still, (a, b, c), fps=10)

    # --- The throw: pin out at 0.28, on the cushion at 0.44. The stone leaves the sling a moment before that.
    OFF, HITS = 0.28, 0.44
    DROPPED = Vector((0.05, 1.02, 0.98))  # where the slip hook lies on the boards
    def arm_at(t):
        if t < OFF: return 0.0
        if t < HITS: return TOP * ((t - OFF) / (HITS - OFF)) ** 1.9
        u = t - HITS
        return TOP + 2.0 * math.exp(-u * 9) - 11 * abs(math.sin(u * 13)) * math.exp(-u * 6.5)
    def whip(t):
        """Of the sling in the scene: it trails, swings over the top, hangs down again"""
        keys = [(0, 0), (OFF, 0), (0.33, 30), (0.38, 74), (0.415, 128), (0.44, 190), (0.48, 262), (0.54, 318), (0.62, 352), (0.70, 372), (0.80, 352), (0.90, 364)]
        for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
            if t <= t1: return v0 + (v1 - v0) * (t - t0) / (t1 - t0)
        return 360
    def kick(st, t):
        u = t - HITS
        if u <= 0:
            lift = -0.7 * soft(OFF, HITS, t)          # sits down as the arm pulls at it
            st.turn('frame', x=lift)
            return
        lift = 5.6 * abs(math.sin(u * 10.5)) * math.exp(-u * 5.0)
        r = Matrix.Rotation(math.radians(lift), 3, 'X')
        foot = Vector((0, FRONT, 0)) - Vector((0, 0, 0.5))
        st.turn('frame', x=lift)
        d = foot - r @ foot
        st.shift('frame', y=d.y + 0.06 * math.exp(-u * 4) * math.sin(u * 9), z=d.z)
    FREE = 0.420
    def in_sling(t):
        """Where the stone is as long as the sling holds it"""
        rest = Vector(BONES['shot'][1])
        arm, cords = Matrix.Rotation(math.radians(arm_at(t)), 3, 'X'), Matrix.Rotation(math.radians(whip(t)), 3, 'X')
        return SKEIN + arm @ (TIP - SKEIN) + cords @ (rest - TIP)
    def gone_by(t):
        way = (in_sling(FREE) - in_sling(FREE - 0.01)).normalized()
        return in_sling(FREE) + way * 17.0 * (t - FREE)
    def throw(st, t):
        kick(st, t)
        th = arm_at(t)
        st.turn('arm', x=th)
        st.turn('sling', x=whip(t) - th)
        if t > FREE: st.put('shot', gone_by(t) if t < 0.502 else Vector((0, 0, -12)))  # the game takes it over at half a second, where it is then
        st.turn('winch', x=-6 * soft(OFF, OFF + 0.05, t) * (1 - soft(0.5, 0.8, t)))
        fallen(st, t, OFF)
        st.carry('line', LINE, tugged(t), (0, 0, 1))
    def own(pose, x, ahead, up): return (pose.place(MAN / 0.65) @ Vector((x, -ahead, up))) / k  # a place as somebody has it, in metres of the machine
    LOW = own(Pose(at=C), 0.310, 0.210, 0.880)  # the end of the lanyard in a hand that hangs down
    TUG = LINE + (LINE - ROPE_AT).normalized() * 0.42 + Vector((0, 0, 0.16))
    def tugged(t):
        keys = [(0.0, LINE), (0.18, LINE + Vector((0.02, -0.08, 0.05))), (OFF + 0.02, TUG), (0.50, TUG), (0.9, LOW)]
        for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
            if t <= t1: return v0.lerp(v1, smooth((t - t0) / (t1 - t0)))
        return LOW
    def fallen(st, t, since):
        """The slip hook drops onto the boards with its rope"""
        u = soft(since, since + 0.22, t)
        if u <= 0: return
        # Against the arm, which has gone without it
        st.put('pin', Vector(BONES['pin'][1]).lerp(DROPPED, u) + Vector((0, 0, 0.10)) * math.sin(math.pi * u), Matrix.Rotation(math.radians(-60 * u), 3, 'X'))
    pull = ready[2].but(hips=(-8, 16, -2), trunk=(-14, 20, -6), look=(10, -26, 4), sink=0.07, ahead=-0.06, L=lanyard(), R=Free((-0.420, 1.000, 0.120), (-0.5, -0.1, -0.5), (0, 8, 10)))
    set_ = ready[2].but(hips=(4, 6, 0), trunk=(12, 4, 0), look=(-4, -12, 0), sink=0.06, ahead=0.03, L=lanyard())
    ducks = [r.but(hips=(8, 10 * s, 4 * s), trunk=(18, 14 * s, 8 * s), look=(6, -20 * s, -6 * s), sink=0.10, ahead=-0.07, R=Free((-0.220, 1.380, 0.240), (-0.7, -0.5, -0.1), (10, 6, 30)) if s < 0 else r.R, L=Free((0.200, 1.400, 0.240), (0.7, -0.5, -0.1), (10, 6, 30)) if s > 0 else r.L) for r, s in ((ready[0], 1), (ready[1], -1))]
    after = [waiting(p, j, 0, 0.2, (-10, 0, 0), R=HIP['R']() if j else LOOSE['R'](0.03), L=LOOSE['L'](0.05)) for j, p in enumerate((A, B, C))]
    after[2] = after[2].but(L=lanyard())
    stage.clip('attack', 0.9, throw, ([(0, ready[0]), (0.24, ducks[0]), (0.52, ducks[0]), (0.9, after[0])], [(0, ready[1]), (0.28, ducks[1]), (0.56, ducks[1]), (0.9, after[1])], [(0, ready[2]), (0.20, set_), (0.30, pull), (0.50, pull), (0.9, after[2])]), fps=30, cyclic=False)

    # --- Drawn and loaded again. The third man has the longest way: he hangs the lanyard up, climbs onto the boards from behind, hooks the rope to the arm, steps down beside the stones and carries one round to the sling.
    SECONDS, WIND, DOWN = 9.8, 2.65, 7.6
    def wound(t):  # share of the way: in pulls, with a breath in between
        x = min(1, max(0, (t - WIND) / (DOWN - WIND)))
        return x - 0.011 * math.sin(2 * math.pi * x * TURNS / 90)
    pile = Vector((1.62 * k, 0.53 * k, 0))
    def line_then(t):
        """The end of the lanyard: hung over the end of the frame as long as nobody has a hand for it"""
        if t < 0.42: return LOW.lerp(LOOP, soft(0.02, 0.36, t)) + Vector((0, 0, 0.14)) * math.sin(math.pi * soft(0.02, 0.36, t)), (0, 0, 1)
        return LOOP.lerp(LINE, soft(8.95, 9.45, t)) + Vector((0, 0, 0.14)) * math.sin(math.pi * soft(8.95, 9.45, t)), (0, 0, 1)
    def serve(st, t):
        x = wound(t)
        st.carry('line', LINE, *line_then(t))
        # The rope is taken in at one speed, the arm comes down faster near the end
        th = TOP * math.sqrt(max(0, 1 - x ** 1.25)) if x < 1 else 0.0
        st.turn('arm', x=th)
        st.turn('sling', x=-th + 3 * math.sin(t * 4) * (1 - 0.6 * x))
        st.turn('winch', x=TURNS * x)
        if t < 2.50: hook(st, t)
        st.turn('frame', x=0.25 * math.sin(2 * math.pi * x * 11) * (0 < x < 1))
        if t < 8.3: carried(st, t)
    def hook(st, t):
        """From the boards up to the arm, in the hand of the third man"""
        bpy.context.view_layer.update()
        u = soft(2.02, 2.42, t)
        m = st.rig.pose.bones['arm'].matrix @ st.rig.data.bones['arm'].matrix_local.inverted()
        want = DROPPED.lerp(m @ Vector(BONES['pin'][1]), u) + Vector((-0.22, 0.12, 0)) * math.sin(math.pi * u)
        st.put('pin', want, Matrix.Rotation(math.radians(-60 + (60 + TOP) * u), 3, 'X'))
    BALL = Vector(BONES['shot'][1]) + Vector((0, 0, 0.005))
    def carried(st, t):
        """The new stone: on top of the pile, then between the hands of the third man, then in the sling"""
        bpy.context.view_layer.update()
        m = st.rig.pose.bones['sling'].matrix @ st.rig.data.bones['sling'].matrix_local.inverted()
        want, turn = hand_place(t)
        if t > 7.8: want = want.lerp(m @ BALL, soft(7.8, 8.2, t))
        st.put('shot', want - Vector((0, 0, 0.005)), Matrix.Rotation(math.radians(turn), 3, 'Z'))
    # The way of the third man: round the back to the pile, and back to the sling
    at_pile, at_sling = (1.42, 0.90, -24), (0.02, TIP.y * k + 0.62, 0)
    HELD = {side: On('shot', tuple(BALL + Vector((x, 0.01, -0.03))), (0, -0.3, 1), (0, -1, -0.3), (x * 5, -0.35, -0.35)) for side, x in (('R', -0.130), ('L', 0.130))}
    carrying = going([at_pile[:2], (1.56, 1.35), (1.46, 1.90), (0.95, 2.22), (0.35, 2.46), at_sling[:2]], 5.15, 6.95, MAN / 0.65, pace=1.1, R=HELD['R'], L=HELD['L'], last=at_sling[2])
    TOP_STONE = Vector((1.70, 0.53, 0.325))
    def hand_place(t):
        """Middle of his hands, in metres of the machine, and where he faces"""
        if t < 3.96: return TOP_STONE, at_pile[2]
        ps = [(4.0, at_pile, None, False), (4.55, at_pile, (0.0, 0.95, 0.36), False), (4.95, at_pile, (0.0, 1.03, 0.33), False), *((t, p.at, (0.0, 1.03, 0.33), p.even) for t, p in carrying), (7.15, at_sling, (0.0, 1.04, 0.34), False), (7.65, at_sling, (0.0, 0.98, 0.50), False), (19, at_sling, (0.0, 0.98, 0.50), False)]
        i = max(0, sum(1 for p in ps if p[0] <= t) - 1)
        (t0, w0, h0, e0), (t1, w1, h1, e1) = ps[i], ps[min(i + 1, len(ps) - 1)]
        u = min(1, max(0, (t - t0) / max(1e-6, t1 - t0)))
        if not (e0 and e1): u = smooth(u)
        turn = w0[2] + ((w1[2] - w0[2] + 180) % 360 - 180) * u
        here = Pose(at=(w0[0] + (w1[0] - w0[0]) * u, w0[1] + (w1[1] - w0[1]) * u, turn))
        if h0 is None: return TOP_STONE.lerp(own(here, h1[0], h1[2], h1[1]), u), turn
        h = [p + (q - p) * u for p, q in zip(h0, h1)]
        return own(here, h[0], h[2], h[1]), turn
    gone = lambda p, **how: Pose(at=p, trunk=(10, 0, 0), look=(-2, 0, 0), sink=0.045, **how)
    # The frame, as high as it is for him: the top of a sole and the boards
    sole, board = 0.830 * k / (MAN / 0.65), 0.785 * k / (MAN / 0.65)
    HOOK = On('pin', tuple(ROPE_AT + Vector((-0.01, 0.02, -0.085))), (0, 0, 1), (-1, 0, 0), (0.6, -0.4, -0.2))
    step = lambda x, y, turn, up, feet, lift, **how: Pose(at=(x, y, turn), sink=-up, feet=feet, lift=lift, **how)
    hangs = Pose(at=(-0.35, 1.80, 14), hips=(22, 0, 0), trunk=(32, -14, 0), look=(4, 0, 0), sink=0.14, ahead=-0.04, feet=((0.12, 0.16, 8), (0.13, -0.14, 20)), L=lanyard(), R=LOOSE['R'](0.05))
    beam_ = 0.765 * k / (MAN / 0.65)
    swings = lambda a: dict(R=LOOSE['R'](a), L=LOOSE['L'](-a))
    stoops = step(0.27, 0.57, -66, board - 0.38, ((0.13, -0.14, 16), (0.11, 0.16, 10)), (board + 0.05, board + 0.03), hips=(44, 0, 0), trunk=(46, -12, 0), look=(-14, 0, 0), ahead=-0.06, L=HOOK, R=Free((-0.16, 0.86, 0.40), (-0.6, -0.3, -0.4), (0, 6, 20)))
    reaches = step(0.34, 0.47, -42, board - 0.01, ((0.12, -0.10, 16), (0.10, 0.10, 8)), (board, board), hips=(8, 0, 0), trunk=(16, -14, 0), look=(-16, -4, 0), ahead=0.05, L=HOOK, R=Free((-0.20, 1.20, 0.30), (-0.6, -0.4, -0.3), (0, 6, 20)))
    bent = Pose(at=at_pile, hips=(38, 0, 0), trunk=(44, 0, 0), look=(-10, 0, 0), sink=0.34, ahead=-0.16, feet=((0.17, 0.06, 22), (0.17, -0.10, 22)), **HELD)
    third = [(0.0, after[2]), (0.34, hangs), (0.44, hangs), *going([(-0.35, 1.80), (0.0, 2.00), (0.37, 1.74)], 0.50, 0.95, MAN / 0.65, last=0),
             (1.14, step(0.37, 1.60, 0, -0.06, ((0.09, 0.37, 4), (0.10, -0.06, 10)), (beam_ + 0.14, 0.0), hips=(12, 0, 0), trunk=(26, 0, 0), look=(-6, 0, 0), **swings(0.12))),
             (1.36, step(0.36, 1.24, 0, beam_ - 0.14, ((0.09, 0.05, 4), (0.10, -0.28, 10)), (beam_, 0.66), hips=(10, 0, 0), trunk=(24, 0, 0), look=(0, 0, 0), **swings(-0.06))),
             (1.56, step(0.36, 1.00, -4, board - 0.05, ((0.09, -0.14, 6), (0.09, 0.24, 6)), (board + 0.02, board + 0.10), hips=(8, 0, 0), trunk=(16, 0, 0), look=(8, 0, 0), **swings(-0.14))),
             (1.76, step(0.34, 0.74, -20, board - 0.08, ((0.10, 0.20, 8), (0.10, 0.02, 8)), (board + 0.10, board + 0.02), hips=(20, 0, 0), trunk=(26, 0, 0), look=(6, 0, 0), **swings(0.12))),
             (1.98, stoops), (2.06, stoops), (2.42, reaches), (2.50, reaches), (2.64, reaches.but(at=(0.37, 0.50, -6), trunk=(6, 0, 0), L=Free((0.22, 1.20, 0.30), (0.6, -0.4, -0.3), (0, 6, 20)))),
             (2.84, step(0.52, 0.66, 66, sole - 0.06, ((0.10, -0.10, 14), (0.10, 0.12, 8)), (board, sole), hips=(14, 0, 0), trunk=(18, 0, 0), look=(10, 0, 0), **swings(0.0))),
             (3.04, step(0.84, 0.74, 80, 0.20, ((0.12, -0.18, 14), (0.11, 0.20, 8)), (0.34, 0.10), hips=(6, 0, 0), trunk=(12, 0, 0), look=(8, 0, 0), R=Free((-0.36, 1.10, 0.10), (-0.5, -0.1, -0.5), (0, 8, 10)), L=Free((0.36, 1.10, 0.10), (0.5, -0.1, -0.5), (0, 8, 10)))),
             (3.22, step(1.06, 0.80, 92, -0.22, ((0.13, -0.10, 14), (0.12, 0.10, 8)), (0.0, 0.0), hips=(22, 0, 0), trunk=(28, 0, 0), look=(-6, 0, 0), **swings(0.0))),
             (3.56, Pose(at=(1.32, 0.96, 20), trunk=(10, 0, 0), look=(14, 0, 0), sink=0.05, **swings(0.06))), (3.92, bent), (4.02, bent),
             (4.55, Pose(at=at_pile, hips=(4, 0, 0), trunk=(0, 0, 0), look=(6, 0, 0), sink=0.05, **HELD)), (4.95, Pose(at=at_pile, hips=(-4, 0, 0), trunk=(-6, 0, 0), look=(8, 0, 0), sink=0.05, **HELD)),
             *((t, p.but(hips=(-3, 0, 0), trunk=(-5, 0, 0), look=(8, 0, 0), sink=0.07)) for t, p in carrying), (7.15, Pose(at=at_sling, hips=(-3, 0, 0), trunk=(-4, 0, 0), look=(14, 0, 0), sink=0.05, **HELD)),
             (7.65, Pose(at=at_sling, hips=(10, 0, 0), trunk=(16, 0, 0), look=(8, 0, 0), sink=0.08, **HELD)), (8.18, Pose(at=at_sling, hips=(10, 0, 0), trunk=(18, 0, 0), look=(8, 0, 0), sink=0.07, **HELD)),
             (8.45, gone((-0.30, 2.14, 10))), (8.88, hangs), (8.97, hangs), (9.45, ready[2]), (SECONDS, ready[2])]
    def winder(s, place, before, end):
        side_in = lambda side: lambda t: on_bar(s, side, -TURNS * wound(t))
        def pulling(t):
            p = (-TURNS * wound(t) / 90) % 1
            dip = math.sin(math.pi * p) ** 2
            return Pose(at=place, hips=(8 + 10 * dip, 0, 0), trunk=(14 + 16 * dip, 7 * math.sin(2 * math.pi * p) * s, 0), look=(-6 - 8 * dip, 0, 0), sink=0.07 + 0.10 * dip, ahead=-0.02 - 0.05 * dip, feet=((0.13, 0.16, 12), (0.14, -0.20, 22)), R=side_in('R'), L=side_in('L'))
        n = 72
        return [(0.0, before), (1.2, waiting(place, 0 if s > 0 else 1, 0, 0.4, (2, -16 * s, 0))), (WIND - 0.35, Pose(at=place, hips=(4, 0, 0), trunk=(8, 0, 0), look=(0, 0, 0), sink=0.05)), *((WIND + (DOWN - WIND) * i / n, pulling(WIND + (DOWN - WIND) * i / n)) for i in range(n + 1)), (DOWN + 1.0, waiting(place, 0 if s > 0 else 1, 1, 0.3, (10, 12 * s, 0), R=on_fixed('R', s, 45) if s < 0 else LOOSE['R'](), L=on_fixed('L', s, 45) if s > 0 else LOOSE['L']()).but(ahead=0.05)), (SECONDS, end)]
    stage.clip('reload', SECONDS, serve, (winder(1, A, after[0], ready[0]), winder(-1, B, after[1], ready[1]), third), fps=15, cyclic=False)

    # --- On the march: two push at the ends of the soles, one pulls with a rope over his shoulder
    STRIDE, LAPS = 1.60, 0.72      # metres of a man in two steps
    way = STRIDE * MAN / 0.65 / k  # of the machine
    def rolls(st, t):
        for bone in ('axleF', 'axleB'): st.turn(bone, x=math.degrees(way * t / LAPS / WHEEL))
        st.shift('stores', z=-3.0)
        u = 2 * math.pi * t / LAPS
        st.shift('rope0', y=-AWAY, z=DEEP)
        st.shift('rope1', y=-AWAY, z=DEEP + 0.022 * math.cos(2 * u))  # it lies on his shoulder and rises and falls with it
        st.turn('sling', x=3.0 * math.sin(u), y=2.5 * math.cos(u))
        st.carry('line', LINE, LOOP, (0, 0, 1))
        st.shift('frame', z=0.006 * math.sin(2 * u))
    behind = 1.99 * k + 0.475
    def pushes(s, shift):
        def make(u):
            g = gait((s * 0.74 * k, behind, 0), u + shift, STRIDE, lean=40, back=0.24, low=0.12, hips=0.42, sway=3,
                     R=On('frame', (s * 0.74 - 0.08, 1.925, 0.782), (1, 0, 0), (0, 0.5, 1), (-0.6, -0.35, -0.3)), L=On('frame', (s * 0.74 + 0.08, 1.925, 0.782), (1, 0, 0), (0, 0.5, 1), (0.6, -0.35, -0.3)))
            return g
        return cycle(LAPS, 30, make)
    ahead = -2.9 * k
    def held(share, knuckles, elbow):
        """A hand on the rope before his chest"""
        a, b = (Vector(BONES['rope1'][1]) + Vector(p) for p in TRACE[:2])
        return On('rope1', tuple(a.lerp(b, share)), tuple(b - a), knuckles, elbow)
    def pulls(u):
        g = gait((0.02, ahead - 0.20, 0), u + 0.25, STRIDE, lean=30, back=0.16, low=0.08, hips=0.45, R=held(0.95, (-0.5, -0.9, 0.1), (-0.6, -0.4, -0.7)), L=held(0.30, (0.4, -0.9, 0.3), (0.75, -0.35, -0.5)))
        return g
    stage.clip('walk', LAPS, rolls, (pushes(1, 0.0), pushes(-1, 0.5), cycle(LAPS, 30, pulls)), fps=30)

    # Halted: back to their posts, the third one around the machine
    K = MAN / 0.65
    LASTS = 3.6
    def rolled(st, t):
        st.shift('stores', z=-0.45 * (1 - soft(0.2, 1.2, t)))
        u = soft(0.0, 0.5, t)
        if u < 1:
            for rope in ('rope0', 'rope1'): st.shift(rope, y=-AWAY, z=DEEP - 1.2 * u)
        st.turn('sling', x=5 * math.sin(t * 5) * math.exp(-t * 1.2))
        v = soft(2.72, 3.20, t)
        st.carry('line', LINE, LOOP.lerp(LINE, v) + Vector((0, 0, 0.14)) * math.sin(math.pi * v), (0, 0, 1))
    def steps_up(s, place, end):
        first = pushes(s, 0.25)[0][1]
        return [(0.0, first), (0.45, first.but(hips=(4, 0, 0), trunk=(6, 0, 0), look=(0, 0, 0), sink=0.05, feet=((0.10, 0.06, 8), (0.10, -0.16, 12)), R=None, L=None)), (1.1, waiting((place[0], place[1], place[2]), 0 if s > 0 else 1, 1, 0.5, (4, 20 * s, 0))), (LASTS, end)]
    walked = going([(0.02, ahead - 0.20), (-0.55, -2.05), (-1.12, -1.35), (-1.55, 0.9), (-1.52, 1.75), (-1.10, 2.26), (-0.62, 2.24), (-0.35, 1.80)], 0.25, 2.55, K, last=18)
    stage.clip('settle', LASTS, rolled, (steps_up(1, A, ready[0]), steps_up(-1, B, ready[1]), [(0.0, pulls(0.0)), *walked, (2.66, hangs), (2.74, hangs), (3.20, ready[2]), (LASTS, ready[2])]), fps=15, cyclic=False)

    # --- Struck, and broken
    def shaken(st, t):
        u = math.exp(-t * 9)
        st.turn('frame', x=-3.2 * math.sin(t * 24) * u, y=3.0 * math.sin(t * 19) * u)
        st.turn('sling', x=14 * math.sin(t * 12) * soft(0, 0.1, t) * (1 - soft(0.3, 0.5, t)))
    stage.clip('hit', 0.5, shaken, tuple(flinching(r, s) for r, s in zip(ready, (1, -1, 1))), fps=30)
    def breaks(st, t):
        """A front wheel goes, the corner comes down, the arm springs and hangs over the side"""
        u, v = soft(0.05, 0.42, t), soft(0.10, 0.34, t)
        bounce = math.exp(-max(0, t - 0.42) * 7) * abs(math.sin(max(0, t - 0.42) * 16))
        st.turn('frame', x=8.5 * u - 2.5 * bounce, y=-13 * u + 4 * bounce)
        st.shift('frame', z=-0.13 * u + 0.05 * bounce, x=0.08 * u)
        st.turn('axleF', z=34 * v, y=17 * u, x=40 * v)
        st.shift('axleF', x=0.10 * v, y=-0.34 * v, z=0.10 * u)
        th = TOP * ((min(t, 0.24) - 0.08) / 0.16) ** 1.9 if t > 0.08 else 0.0
        st.turn('arm', x=th + 20 * soft(0.3, 0.6, t), y=30 * soft(0.30, 0.75, t))
        st.turn('sling', x=-th - 20 * soft(0.3, 0.6, t), y=-20 * soft(0.3, 0.8, t))
        if t > 0.1: st.shift('shot', z=-9.0, y=-9.0)
        st.turn('stores', z=0)
        fallen(st, t, 0.08)
        v = soft(0.10, 0.60, t) ** 1.5
        st.carry('line', LINE, LINE.lerp(Vector((-0.55, 2.35, 0.06)), v), (0, 0.9 * v, 1.02 - v))
    stage.clip('die', 1.2, breaks, tuple(falling(r, j) for j, r in enumerate(ready)), fps=30, cyclic=False)

    def hung(st, t): st.carry('line', LINE, LOOP, (0, 0, 1))
    stage.clip('rest', 7.0, hung, (sitting((1.34, 1.25, 30), 0), sitting((-1.20, 1.35, -25), 1), sitting((-0.72, 2.30, 15), 2)), fps=10)
