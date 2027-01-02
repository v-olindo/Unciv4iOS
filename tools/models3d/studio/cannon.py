"""
The Cannon: canon de 12 of the system of Gribeauval, 1765 to 1815, as it stands in the court of the Invalides. Bronze tube on two brackets of oak, wheels as tall as a boy, and three gunners
who run it up again, sponge, load, ram, prime and give fire. The nation's colour is on their coats. France and England have their own: cannon_france.py, cannon_england.py.
Sheet: docs/ios-port/units/refs/Cannon.md.
"""
import math
import bpy  # before bmesh, which it brings along
from mathutils import Matrix, Vector
import finish as F
from hard import *
from tank import handle, hinge, put_all

MODEL, SCALE, MAN, AHEAD = 'Cannon', 0.420, 0.535, 0.45
WHEEL, GAUGE = 0.745, 0.800
AXLE, TRUNNION = Vector((0, 0, WHEEL)), Vector((0, -0.16, 1.190))
ELEVATED = 2.5                       # degrees, at rest
MUZZLE, VENT = 1.245, -0.885          # along the tube from the trunnions, to the front
TAIL = 2.62                          # where the trail ends
STAFF = Vector((-1.84, -1.38, 0.0))  # the foot of the rammer as somebody holds it upright
LONG = 2.15                          # of the rammer
LINSTOCK = Vector((1.20, 0.98, 0.0))
AWAY, DEEP = 2.2, 6.0                # where the drag ropes are as long as nobody needs them: far below the ground
BONES = {'frame': (None, tuple(AXLE)), 'tube': ('frame', tuple(TRUNNION)), 'axleL': ('frame', (GAUGE, 0, WHEEL)), 'axleR': ('frame', (-GAUGE, 0, WHEEL)), 'rammer': (None, tuple(STAFF + Vector((0, 0, 1.2)))),
         'linstock': (None, tuple(LINSTOCK + Vector((0, 0, 0.6)))), 'charge': (None, (0.0, 0.0, -2.0)), 'stores': (None, (0, 1.2, 0.0)),
         'ropeL': (None, (0.5, -0.6 + AWAY, 0.8 - DEEP)), 'ropeR': (None, (-0.5, -0.6 + AWAY, 0.8 - DEEP))}
OLIVE = (0.095, 0.100, 0.038)
SIDE = Matrix((Vector((0, 0, 1)), Vector((1, 0, 0)), Vector((0, 1, 0)))).transposed().to_4x4()  # outlines (y, z), thick across x


def bore(at): return along(tuple(TRUNNION), tuple(TRUNNION + Vector((0, -math.cos(math.radians(at)), math.sin(math.radians(at))))))


def build(w, color=OLIVE, metal=None, block=False, wheels=None):
    wood = F.paint('painted oak', color, rough=0.68, under=(0.16, 0.095, 0.045), bare=(0.20, 0.125, 0.065), chips=0.7, dust=0.34, mud=0.75, height=0.75, cast=0.0016)
    raw, ash = F.timber('oak', (0.165, 0.086, 0.037), grey=0.34), F.timber('ash', (0.265, 0.160, 0.072), grey=0.15, hewn=0.002, mud=0.1)
    iron, bronze, black = F.iron('black iron', (0.030, 0.029, 0.029), rust=0.25), metal or F.bronze('gun bronze', (0.330, 0.205, 0.084), patina=(0.200, 0.122, 0.054), green=0.04, rough=0.36), F.flat('black', (0.006, 0.006, 0.006))
    brass, hemp, fleece = F.bronze('brass', (0.42, 0.28, 0.10), green=0.05), F.rope('hemp', (0.36, 0.265, 0.150)), F.canvas('sheepskin', (0.235, 0.205, 0.165), stains=0.9)
    leather, shot, linen = F.canvas('leather', (0.085, 0.045, 0.024), stains=0.5), F.iron('cast shot', (0.040, 0.038, 0.037), rust=0.5), F.canvas('serge', (0.42, 0.36, 0.26), stains=0.4)

    # --- Carriage
    if block: trail_of_one(w, wood, iron)
    else:
        # Two brackets, a hand thick, that come closer towards the front, held apart by transoms
        outline = [(-0.46, 0.90), (-0.46, 1.10), (-0.40, 1.185), (-0.245, 1.205), (-0.235, 1.135), (-0.16, 1.105), (-0.085, 1.135), (-0.075, 1.205), (0.08, 1.215), (0.16, 1.130), (0.95, 0.880), (1.62, 0.560), (2.30, 0.345), (2.52, 0.290), (2.62, 0.215), (2.66, 0.120), (2.60, 0.035), (2.48, 0.0), (2.28, 0.012), (1.90, 0.110), (1.45, 0.305), (0.86, 0.605), (0.12, 0.810), (-0.30, 0.830)]
        bracket = slab(outline, 0.105, wood, 'coachwork', bevel=0.010, rough=0.004, name='bracket')
        turn = lambda x, a: T((x, 0, 0)) @ R(a, 'Z') @ SIDE
        strap_ = lambda pts, wide, face: bracket[0].tall.append(strap([(z, face * 0.0535, y) for y, z in pts], [(0, face, 0)] * len(pts), wide, 0.008, iron))
        for face in (1, -1):
            strap_([(-0.43, 1.07), (-0.30, 1.155), (-0.27, 1.16)], 0.05, face)
            for y, z0, z1 in ((-0.36, 0.84, 1.18), (0.06, 0.82, 1.20), (0.72, 0.68, 0.95), (1.42, 0.33, 0.66), (1.98, 0.10, 0.44)): strap_([(y, z0), (y, z1)], 0.055, face)
            bracket[0].tall += heads([(z, face * 0.060, y) for y, z in ((-0.36, 0.90), (-0.36, 1.12), (0.06, 0.88), (0.06, 1.14), (0.30, 1.00), (0.72, 0.74), (0.72, 0.90), (1.05, 0.66), (1.42, 0.40), (1.42, 0.60), (1.98, 0.17), (1.98, 0.38), (2.42, 0.12), (2.42, 0.24))], (0, face, 0), 0.042, iron, 'round')
        # Iron all along the upper edge and around the end that drags on the ground
        over = [(0.18, 1.130), (0.95, 0.886), (1.62, 0.566), (2.30, 0.351), (2.52, 0.296), (2.625, 0.218), (2.666, 0.120), (2.605, 0.030), (2.48, -0.005), (2.28, 0.006), (1.95, 0.090)]
        normal = lambda a, b: Vector((b[0] - a[0], 0, -(b[1] - a[1]))).normalized()
        pts = [Vector((z, 0, y)) for y, z in over]
        ns = []
        for i in range(len(pts)):
            d = (pts[min(len(pts) - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
            ns.append(Vector((d.z, 0, -d.x)))
        bracket[0].tall.append(strap(pts, ns, 0.095, 0.007, iron))
        w.add('frame', bracket, turn(0.225, 1.1), copies=[(Matrix.Diagonal((-1, 1, 1, 1)), 'frame')])
        for y, z, h, wide in ((-0.28, 1.00, 0.24, 0.35), (0.80, 0.78, 0.13, 0.37), (1.62, 0.44, 0.12, 0.42), (2.30, 0.20, 0.16, 0.44)):
            piece = beam(0.12 if y < 2 else 0.34, h, wide, wood, 'coachwork', bevel=0.010, rough=0.004, name='transom', far='low' if y > 2 or y < 0 else None)
            w.add('frame', piece, along((-wide / 2, y, z), (wide, y, z)) @ R(0, 'Z'))
        # The eye in the last one goes over the pin of the limber
        w.add('frame', turned([(0.045, 0.0), (0.085, 0.0), (0.090, 0.012), (0.045, 0.014)], iron, steps=8, far=False, closed=True, name='trail eye'), T((0, 2.34, 0.282)) @ R(-16, 'X') @ R(90, 'Z'))
        for s in (-1, 1):  # handles at the trail, rings for the handspike
            w.add('frame', handle((s * 0.335, 1.78, 0.40), (s * 0.345, 2.06, 0.32), (s, 0, 0.5), iron, 0.013, 0.10, 'forged'))
            w.add('frame', handle((s * 0.330, 0.62, 0.90), (s * 0.330, 0.84, 0.84), (s, 0, 0.35), iron, 0.011, 0.075, 'forged'))
        for y, r in ((1.66, 0.052), (2.40, 0.060)):
            ring_ = turned([(r, -0.02), (r + 0.016, -0.018), (r + 0.016, 0.018), (r, 0.02)], iron, steps=8, closed=True, far=False, name='spike ring')
            w.add('frame', ring_, T((0.0, y, 0.52 - (y - 1.66) * 0.27)) @ R(-106, 'X'))
        chain = []
        for i in range(17):
            u = i / 16
            c = Vector((-0.300 - 0.05 * math.sin(math.pi * u), 0.70 + 0.95 * u, 0.70 - 0.36 * u - 0.36 * math.sin(math.pi * u)))
            d = Vector((0, 0.95, -0.36 - 1.13 * math.cos(math.pi * u))).normalized()
            link = _ring(0.030, 0.052, 0.0075, iron)
            chain.append((link, T(c) @ d.to_track_quat('Y', 'Z').to_matrix().to_4x4() @ R(90 * (i % 2), 'Y')))
        flat_ = rod([(-0.300, 0.70, 0.70), (-0.345, 0.94, 0.36), (-0.35, 1.18, 0.16), (-0.345, 1.42, 0.22), (-0.300, 1.65, 0.34)], 0.022, black, 'forged', 4, far=False, name='chain', low_step=0.3)
        bpy.data.objects.remove(flat_[0].tall[0])
        flat_[0].tall = []
        for link, m in chain:
            link.matrix_world = m
            flat_[0].tall.append(link)
        w.add('frame', flat_)
    # The handspike stays in its rings: whoever moves the trail has it in his hands
    spike = turned([(0.0, 0.0), (0.030, 0.0), (0.034, 0.35), (0.032, 0.9), (0.024, 1.43), (0.018, 1.45), (0.0, 1.45)], ash, 'timber', 7, 4, 0.010, 0.02, bevel=0.003, rough=0.002, name='handspike')
    spike[0].tall += put_all(turned([(0.031, 0.0), (0.036, 0.002), (0.038, 0.20), (0.033, 0.21)], iron, far=False)[0].tall, Matrix.Identity(4))
    w.add('frame', spike, along(*SPIKE))
    # Axle: an iron one let into a bed of oak
    bed = beam(0.17, 0.17, 1.16, wood, 'coachwork', bevel=0.014, rough=0.005, name='axle bed')
    for z in (0.10, 0.33, 0.83, 1.06): bed[0].tall.append(hoop(0.17, 0.17, z, 0.05, 0.007, iron))
    w.add('frame', bed, along((-0.58, 0, WHEEL + 0.005), (1, 0, WHEEL + 0.005)))
    w.add('frame', turned([(0.045, -0.62), (0.045, 0.62)], iron, steps=8, far=False, name='axle arm'), along((0, 0, WHEEL), (1, 0, WHEEL)))
    # Caps over the trunnions with their keys on chains, the elevating screw under the breech
    for s in (-1, 1):
        cap = strap_bit([(-0.30, 1.212), (-0.235, 1.216), (-0.215, 1.245), (-0.16, 1.262), (-0.105, 1.245), (-0.085, 1.216), (0.06, 1.222)], 0.085, 0.012, iron)
        w.add('frame', cap, T((s * 0.232, 0, 0)))
        cap[0].tall += heads([(0, y, 1.226) for y in (-0.275, 0.025)], (0, 0, 1), 0.035, iron, 'hex', 0.8)
        y = -0.49
        w.add('frame', rod([(s * 0.235, y + 0.03, 1.00), (s * 0.235, y - 0.06, 1.00), (s * 0.235, y - 0.075, 0.955), (s * 0.235, y - 0.035, 0.94)], 0.013, iron, 'forged', 5, far=False, name='drag hook'))
    screw = turned([(0.022, 0.0), (0.022, 0.30), (0.05, 0.305), (0.05, 0.32), (0.0, 0.32)], iron, steps=7, far=False, name='elevating screw')
    for k in range(18): screw[0].tall += put_all(turned([(0.020, -0.005), (0.027, 0.0), (0.020, 0.005)], iron, far=False, bevel=0)[0].tall, T((0, 0, 0.03 + 0.014 * k)))
    w.add('frame', screw, T((0, 0.66, 0.735)))
    w.add('frame', rod([(-0.15, 0.66, 0.80), (0.0, 0.67, 0.79), (0.15, 0.66, 0.80)], 0.011, iron, 'forged', 5, far=False, name='screw handles'))

    # --- The tube, with the lines of the founder: base ring, two reinforces, astragal and swell, dolphins over the trunnions, a button behind
    B, M = VENT - 0.055, MUZZLE
    shape = [(0.0, B - 0.245), (0.030, B - 0.242), (0.058, B - 0.215), (0.066, B - 0.175), (0.055, B - 0.135), (0.034, B - 0.100), (0.040, B - 0.080), (0.085, B - 0.060), (0.145, B - 0.030), (0.158, B - 0.012), (0.186, B - 0.008), (0.190, B + 0.000), (0.190, B + 0.050), (0.180, B + 0.056), (0.177, B + 0.066), (0.181, B + 0.074), (0.172, B + 0.084), (0.170, B + 0.12),
             (0.163, -0.27), (0.168, -0.262), (0.168, -0.235), (0.160, -0.226), (0.157, 0.12), (0.161, 0.128), (0.161, 0.150), (0.148, 0.158), (0.145, 0.20), (0.113, M - 0.27), (0.119, M - 0.262), (0.122, M - 0.250), (0.119, M - 0.238), (0.112, M - 0.230), (0.114, M - 0.17), (0.124, M - 0.11), (0.140, M - 0.062), (0.146, M - 0.040), (0.144, M - 0.022), (0.132, M - 0.014), (0.128, M), (0.0655, M), (0.061, M - 0.012), (0.061, M - 0.20)]
    tube = turned(shape, bronze, 'bronze', 16, 9, 0.007, 0.022, bevel=0.002, name='tube', sharp=40)
    tube += turned([(0.0615, M - 0.16), (0.0, M - 0.16)], black, 'black', 10, far=False, bevel=0, name='bore')
    here = bore(ELEVATED)
    tube[0].tall += put_all(turned([(0.010, 0.0), (0.0, 0.0)], black, far=False, bevel=0)[0].tall, T((0, 0.175, VENT + 0.055)) @ R(-90, 'X'))
    crest = text('XII', 0.10, bronze, bold=0.006)
    crest.matrix_world = T((0, 0.1625, -0.48)) @ R(-90, 'X') @ R(180, 'Z')
    tube[0].tall += onto([crest], tube[0].tall[0], 0.2, 0.001)
    w.add('tube', tube, here)
    for s in (-1, 1):  # dolphins
        w.add('tube', rod([(s * 0.062, 0.140, -0.155), (s * 0.072, 0.205, -0.125), (s * 0.074, 0.222, -0.045), (s * 0.072, 0.205, 0.035), (s * 0.062, 0.140, 0.065)], 0.0165, bronze, 'bronze', 6, far=False, name='dolphin', low_step=0.07), here)
    pins = turned([(0.0, -0.285), (0.060, -0.285), (0.060, 0.285), (0.0, 0.285)], bronze, 'bronze', 10, far=False, name='trunnions')
    w.add('tube', pins, along((0, TRUNNION.y, TRUNNION.z), (1, TRUNNION.y, TRUNNION.z)))

    # --- Wheels of twelve spokes, seven feet of felloe each side
    wheel = spoked(WHEEL, wood, iron, 12, 0.150, 0.36, (0.085, 0.100), 0.016, 0.045, (0.062, 0.046), 'coachwork', far_spokes=6, strakes=True, painted=wood, name='wheel', steps=26)
    w.mirrored('axleL', wheel, T((GAUGE, 0, WHEEL)), other='axleR')

    # --- Tools: a sponge at one end of the staff and the rammer at the other, the linstock with its match
    staff = turned([(0.0, 0.0), (0.050, 0.0), (0.056, 0.012), (0.056, 0.150), (0.040, 0.165), (0.0185, 0.175), (0.0185, LONG - 0.30), (0.036, LONG - 0.295)], ash, 'timber', 7, 5, 0.008, 0.02, bevel=0.003, name='rammer')
    staff[0].tall += put_all(turned([(0.0565, 0.02), (0.058, 0.022), (0.058, 0.045), (0.0565, 0.047)], brass, far=False)[0].tall, Matrix.Identity(4))
    sponge = turned([(0.030, LONG - 0.32), (0.056, LONG - 0.30), (0.062, LONG - 0.27), (0.062, LONG - 0.05), (0.052, LONG - 0.015), (0.025, LONG), (0.0, LONG)], fleece, 'canvas', 7, 5, 0.010, 0.02, bevel=0, rough=0.016, name='sponge')
    w.add('rammer', staff + sponge, T(STAFF))
    lin = turned([(0.0, 0.0), (0.006, 0.0), (0.014, 0.10), (0.0155, 0.12), (0.0155, 1.02), (0.022, 1.03), (0.022, 1.06), (0.0, 1.06)], ash, 'timber', 6, 4, 0.006, 0.02, bevel=0.002, name='linstock')
    w.add('linstock', lin, T(LINSTOCK))
    for s in (-1, 1): w.add('linstock', rod([(s * 0.006, 0, 1.05), (s * 0.055, 0, 1.11), (s * 0.050, 0, 1.19), (s * 0.018, 0, 1.24)], 0.008, iron, 'forged', 4, far=False, name='fork'), T(LINSTOCK))
    match = cord([(0.0, -0.02, 1.30), (0.0, 0.0, 1.20), (0.03, 0.01, 1.10), (-0.025, 0.015, 1.02), (0.028, -0.01, 0.94), (-0.022, 0.012, 0.84), (0.0, 0.03, 0.76)], 0.0085, hemp, 'hemp', 4, far=False, name='match', low_step=0.14)
    match[0].tall += put_all(turned([(0.0, -0.012), (0.0095, 0.0), (0.0, 0.016)], F.flat('ember', (0.80, 0.16, 0.02)), far=False, bevel=0)[0].tall, T((0, -0.022, 1.305)))
    w.add('linstock', match, T(LINSTOCK))
    # A bag of powder with the ball strapped before it
    bag = turned([(0.0, -0.13), (0.045, -0.13), (0.056, -0.10), (0.057, 0.06), (0.040, 0.085), (0.0, 0.085)], linen, 'canvas', 7, far=False, bevel=0, rough=0.008, name='cartridge')
    bag += turned([(0.0, 0.055), (0.035, 0.065), (0.056, 0.100), (0.056, 0.125), (0.035, 0.160), (0.0, 0.168)], shot, 'forged', 8, far=False, name='ball', bevel=0)
    w.add('charge', bag, T((0, 0, -2.0)))

    # --- On the ground around it: the chest with its lid open, round shot in a heap, the bucket for the sponge
    chest = box_of({'a': (-0.33, -0.21, 0.06), 'b': (0.33, -0.21, 0.06), 'c': (0.33, 0.21, 0.06), 'd': (-0.33, 0.21, 0.06), 'e': (-0.33, -0.21, 0.40), 'f': (0.33, -0.21, 0.40), 'g': (0.33, 0.21, 0.40), 'h': (-0.33, 0.21, 0.40)},
                   [('a', 'b', 'f', 'e'), ('b', 'c', 'g', 'f'), ('c', 'd', 'h', 'g'), ('d', 'a', 'e', 'h'), ('e', 'f', 'g', 'h')], wood, 'coachwork', bevel=0.008, rough=0.004, name='chest')
    chest[0].tall += put_all(beam(0.60, 0.36, 0.004, black, rough=0, bevel=0.001)[0].tall, T((0, 0, 0.399)))
    for x in (-0.20, 0.0, 0.20):
        for y in (-0.09, 0.09): chest[0].tall += put_all(turned([(0.0, 0.0), (0.035, 0.003), (0.052, 0.018), (0.0, 0.05)], linen, far=False, bevel=0)[0].tall, T((x, y, 0.400)))
    for x in (-0.25, 0.25):
        for s in (-1, 1): chest[0].tall.append(strap([(x, s * 0.213, 0.07), (x, s * 0.213, 0.39)], [(0, s, 0)] * 2, 0.045, 0.005, iron))
    for s in (-1, 1): chest[0].tall += put_all(handle((s * 0.335, -0.08, 0.27), (s * 0.335, 0.08, 0.27), (s, 0, -0.5), iron, 0.010, 0.06, 'forged')[0].tall, Matrix.Identity(4))
    place = T((-1.52, 2.62, 0)) @ R(24, 'Z')
    w.add('stores', chest, place)
    lid = sheet([(-0.35, 0.0), (0.35, 0.0), (0.35, 0.44), (-0.35, 0.44)], 0.030, wood, 'coachwork', name='chest lid', bevel=0.008, rough=0.003)
    for x in (-0.25, 0.25): lid[0].tall += [strap([(x, 0.02, z), (x, 0.42, z)], [(0, 0, q)] * 2, 0.045, 0.005, iron) for z, q in ((0.033, 1), (-0.003, -1))]
    w.add('stores', lid, place @ T((0, 0.215, 0.40)) @ R(104, 'X'))
    ball = turned([(0.0, -0.060), (0.030, -0.052), (0.052, -0.030), (0.060, 0.0), (0.052, 0.030), (0.030, 0.052), (0.0, 0.060)], shot, 'forged', 7, 5, 0.004, 0.02, bevel=0, name='round shot', rough=0.001)
    heap = [(x * 0.122 - 0.122, y * 0.122 - 0.061, 0.058) for x in range(3) for y in range(2)] + [(x * 0.122 - 0.061, 0.0, 0.145) for x in range(2)]
    base = T((-1.88, 1.96, 0)) @ R(-12, 'Z')
    w.add('stores', ball, base @ T(heap[0]), copies=[(base @ T(p) @ R(40 * i, 'X') @ (base @ T(heap[0])).inverted(), 'stores') for i, p in enumerate(heap[1:], 1)])
    bucket = turned([(0.0, 0.0), (0.105, 0.0), (0.110, 0.01), (0.135, 0.25), (0.126, 0.25), (0.122, 0.215), (0.0, 0.215)], raw, 'timber', 10, 6, 0.008, 0.02, name='bucket', bevel=0.002)
    for z, r in ((0.05, 0.117), (0.19, 0.131)): bucket[0].tall += put_all(turned([(r, -0.014), (r + 0.005, -0.012), (r + 0.006, 0.012), (r, 0.014)], iron, far=False)[0].tall, T((0, 0, z)))
    bucket[0].tall += put_all(turned([(0.121, 0.216), (0.0, 0.217)], F.flat('water', (0.012, 0.014, 0.014), 0.08), far=False, bevel=0)[0].tall, Matrix.Identity(4))
    w.add('stores', bucket, T((-1.36, -2.10, 0)))
    w.add('stores', rod([(-1.49, -2.10, 0.24), (-1.52, -2.16, 0.14), (-1.48, -2.24, 0.06)], 0.008, iron, 'forged', 4, far=False, name='bail'))

    # --- Ropes that two men haul with, from the hooks of the carriage to a loop over the shoulder
    for s, bone in ((1, 'ropeL'), (-1, 'ropeR')):
        a, b = Vector((s * 0.235, -0.56, 0.96)), Vector((s * 0.52, -2.74, 1.39))
        off = Vector((0, AWAY, -DEEP))
        head_ = BONES[bone][1]
        def taut(c, s=s, off=off): return {bone_of[s]: 1.0}
        line = [a, a.lerp(b, 0.5) - Vector((0, 0, 0.05)), b]
        w.add(bone, cord([tuple(p + off) for p in line], 0.017, hemp, 'hemp', 4, name='drag rope', low_step=0.35, far=False))
        w.add(bone, [loop(tuple(b + off), 0.20, 0.27, leather)])


bone_of = {1: 'ropeL', -1: 'ropeR'}
SPIKE = (Vector((0, 1.56, 0.545)), Vector((0, 2.98, 0.818)))


def strap_bit(points, wide, thick, look):
    """Iron bent over something, (y, z), as a piece of its own"""
    import bmesh
    high = strap([(0, y, z) for y, z in points], [(0, 0, 1)] * len(points), wide, thick, look)
    b = bmesh.new()
    rows = [[b.verts.new((s * wide / 2, y, z + h)) for s, h in ((-1, 0), (-1, thick * 1.2), (1, thick * 1.2), (1, 0))] for y, z in points]
    for p, q in zip(rows, rows[1:]):
        for i in range(3): b.faces.new((p[i], p[i + 1], q[i + 1], q[i]))
    return [Bit(mesh(b, 'trunnion cap', sharp=40), [high], 'forged', None)]


def _ring(x, y, r, look):
    """A link of a chain"""
    import bmesh
    from tank import Tube
    pts = [Vector((math.sin(a) * x, math.cos(a) * y, 0)) for a in (2 * math.pi * k / 14 for k in range(15))]
    return mesh(Tube(pts, r, 6), 'link', look, sharp=180)


def loop(at, across, high, look):
    """The bight of a drag rope: a band over the shoulder and across the chest of somebody who leans ahead"""
    import bmesh
    from tank import Tube
    c = Vector(at)
    pts = [c + Vector((0.0, 0.0, 0.0)) + Vector((math.sin(a) * across * 0.55, -across * 0.5 + math.cos(a) * across * 0.5, math.sin(a) * 0.05 + 0.10 * (1 - math.cos(a)))) for a in (2 * math.pi * k / 20 for k in range(21))]
    high_ = mesh(Tube(pts, 0.022, 8), 'bight high', look, sharp=180)
    low = mesh(Tube(pts[::2], 0.024, 4), 'bight', sharp=60)
    return Bit(low, [high_], 'rawhide', None)


def trail_of_one(w, wood, iron):
    """The block trail the British had from about 1800: one beam, with two short cheeks for the trunnions"""
    beam_ = slab([(-0.20, 0.66), (-0.20, 0.86), (0.35, 0.90), (1.00, 0.80), (1.80, 0.52), (2.45, 0.30), (2.66, 0.24), (2.70, 0.14), (2.62, 0.03), (2.45, 0.0), (2.10, 0.10), (1.30, 0.42), (0.40, 0.64)], 0.245, wood, 'coachwork', bevel=0.018, rough=0.004, name='trail')
    for y, z0, z1 in ((0.45, 0.64, 0.88), (1.35, 0.42, 0.68), (2.05, 0.14, 0.43)):
        for face in (1, -1): beam_[0].tall.append(strap([(z0, face * 0.1235, y), (z1, face * 0.1235, y)], [(0, face, 0)] * 2, 0.06, 0.008, iron))
    shoe = [(2.30, 0.358), (2.45, 0.306), (2.655, 0.246), (2.706, 0.14), (2.625, 0.025), (2.45, -0.005), (2.20, 0.065)]
    pts = [Vector((z, 0, y)) for y, z in shoe]
    ns = []
    for i in range(len(pts)):
        d = (pts[min(len(pts) - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        ns.append(Vector((d.z, 0, -d.x)))
    beam_[0].tall.append(strap(pts, ns, 0.235, 0.008, iron))
    w.add('frame', beam_, SIDE)
    cheek = slab([(-0.46, 0.86), (-0.46, 1.10), (-0.40, 1.185), (-0.245, 1.205), (-0.235, 1.135), (-0.16, 1.105), (-0.085, 1.135), (-0.075, 1.205), (0.08, 1.215), (0.20, 1.10), (0.48, 0.98), (0.56, 0.88), (0.50, 0.76), (0.12, 0.74), (-0.30, 0.78)], 0.100, wood, 'coachwork', bevel=0.010, rough=0.004, name='cheek')
    for face in (1, -1):
        for y, z0, z1 in ((-0.36, 0.84, 1.16), (0.06, 0.78, 1.20), (0.40, 0.78, 1.00)): cheek[0].tall.append(strap([(z0, face * 0.051, y), (z1, face * 0.051, y)], [(0, face, 0)] * 2, 0.055, 0.008, iron))
        cheek[0].tall += heads([(z, face * 0.056, y) for y, z in ((-0.36, 0.90), (-0.36, 1.10), (0.06, 0.84), (0.06, 1.14), (0.24, 0.92), (0.40, 0.86))], (0, face, 0), 0.042, iron, 'round')
    w.add('frame', cheek, T((0.228, 0, 0)) @ SIDE, copies=[(Matrix.Diagonal((-1, 1, 1, 1)), 'frame')])
    w.add('frame', turned([(0.050, 0.0), (0.092, 0.0), (0.096, 0.02), (0.050, 0.022)], iron, steps=9, far=False, closed=True, name='trail eye'), T((0, 2.74, 0.20)) @ R(70, 'X'))
    for s in (-1, 1): w.add('frame', handle((s * 0.128, 1.88, 0.36), (s * 0.128, 2.18, 0.26), (s, 0, 0.4), iron, 0.013, 0.10, 'forged'))
    for y, r in ((1.66, 0.052), (2.40, 0.060)):
        ring_ = turned([(r, -0.02), (r + 0.016, -0.018), (r + 0.016, 0.018), (r, 0.02)], iron, steps=8, closed=True, far=False, name='spike ring')
        w.add('frame', ring_, T((0.0, y, 0.60 - (y - 1.66) * 0.30)) @ R(-106, 'X'))


from cannon_crew import CREW, TOUCH, PICTURE, SKIN, FAR_MAN, clips, crew_of


def crew(k): return crew_of('any', k)
