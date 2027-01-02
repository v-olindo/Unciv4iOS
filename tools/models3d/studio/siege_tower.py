"""
Siege Tower of Assyria: the six-wheeled engine on the wall panel from the North-West Palace at Nimrud, about 865 BC (British Museum 124536): a long low shed covered with mats of willow, in front of it a turret with a
drum and a dome, behind that a higher tower for two archers, and a beam with a broad iron blade that strikes upwards, between the bricks of the wall. Measured in photographs of the relief; what is across the engine no
relief shows, that is a proposal. Sheet: docs/ios-port/units/refs/Siege-Tower.md.
Metres of the engine: x to its left, y to its rear, 0 on the ground under the middle of the chassis.
"""
import math
import random
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import finish as F
from cover import cow
from hard import *
from hard import _tube
from onager import spun
from tank import put_all

MODEL, SCALE, MAN, AHEAD = 'Siege Tower', 0.285, 0.385, -0.35
WHEEL, TRACK, AXLES = 0.70, 0.86, (1.76, -0.10, -1.98)
SHED, FRONT, REAR = 2.81, -1.89, 2.50            # its roof; the front and the rear wall
TOP, FLOOR, PARAPET = 4.80, 5.12, 6.20           # of the archers' tower: where the mats end, what they stand on, its edge
TOWER = (-0.36, 1.06)                            # its front and its rear
DRUM = Vector((0, -1.14, 4.26))
SLOPE = math.radians(33)
WAY = Vector((0, -math.cos(SLOPE), math.sin(SLOPE)))   # of the beam, forwards
TIP = Vector((0, -4.53, 4.12))
SLOT = Vector((0, -2.45, 2.77))
BAR = Vector((0, 2.92, 0.98))                    # what it is pushed by, behind
M = MAN / SCALE                                  # a metre of a man in metres of the engine
LIMB, NOCK = 0.56 * M, 0.17 * M                  # of a bow: half its length, and how far its string is from the grip
BONES = {'frame': (None, (0, 0, 0.75)), 'turret': ('frame', (0, 0.35, SHED)), 'ram': ('frame', tuple(SLOT)), **{f'axle{n}': ('frame', (0, y, WHEEL)) for n, y in zip('BMF', AXLES)},
         **{f'{b}{j}': (None, (3.0 * j, 0, -5.0 - z)) for j in (0, 1) for b, z in (('bow', 0), ('draw', 0), ('arrow', 0))}}


def mat(wide, high, look, band, seed):
    """One of the mats the engine is covered with: bundles of willow rods one over the other, two plaits that hold them. It lies in x and z, and looks along -y"""
    rnd = random.Random(seed)
    out, n = [], 9
    for i in range(n):
        z = high * (i + 0.5) / n
        pts = [(-wide / 2 + 0.012 * rnd.random() + wide * (1 - 0.02 * rnd.random()) * k / 6, -0.020 + 0.006 * rnd.uniform(-1, 1), z + 0.007 * rnd.uniform(-1, 1)) for k in range(7)]
        out.append(mesh(_tube([Vector(p) for p in pts], 0.0225 * rnd.uniform(0.9, 1.12), 8), 'willow rod', look))
    for x in (-wide * 0.47, 0.02):
        zig = [(x + (0.026 if k % 2 else -0.026), -0.044, high * k / 10) for k in range(11)]
        out.append(mesh(_tube([Vector(p) for p in zig], 0.0125, 6), 'plait', band))
        out.append(mesh(_tube([Vector((2 * x - p[0], p[1] - 0.006, p[2])) for p in zig], 0.0125, 6), 'plait', band))
    return out


def covered(low, place, wide, high, columns, rows, looks, band, seed, made):
    """Mats in straight columns on a wall. [place]: matrix from the wall's lower middle (x along it, z up, -y out of it)"""
    rnd = random.Random(seed)
    w_, h_ = wide / columns, high / rows
    for c in range(columns):
        for r in range(rows):
            kind = rnd.randrange(len(made))
            at = place @ T((-wide / 2 + w_ * (c + 0.5), 0, h_ * r)) @ R(rnd.uniform(-1.2, 1.2), 'Y') @ Matrix.Diagonal((w_ / 0.85 * 0.985, 1, h_ / 0.42 * 0.97, 1))
            for o in made[kind]:
                twin = bpy.data.objects.new(o.name, o.data)
                bpy.context.scene.collection.objects.link(twin)
                twin.matrix_world = at @ o.matrix_world
                low.tall.append(twin)


def windows(tall, places, black, frame):
    """Small square holes with a sharp frame: [places]: (matrix: -y looks out)"""
    for m in places:
        tall += put_all(beam(0.180, 0.016, 0.180, black, rough=0, bevel=0)[0].tall, m @ T((0, 0, -0.09)))
        for s in (1, -1):
            tall += put_all(beam(0.030, 0.034, 0.240, frame, rough=0.001, bevel=0.004)[0].tall, m @ T((s * 0.105, 0, -0.12)))
            tall += put_all(beam(0.030, 0.034, 0.180, frame, rough=0.001, bevel=0.004)[0].tall, m @ T((-0.09, 0, s * 0.105)) @ R(90, 'Y'))


def build(w):
    poplar = F.timber('poplar', (0.215, 0.150, 0.088), grey=0.52, hewn=0.007, mud=0.7, height=0.9)
    cedar = F.timber('cedar', (0.235, 0.115, 0.058), grey=0.22, hewn=0.005, mud=0.1)
    willows = [F.timber(f'willow {i}', c, grey=g, hewn=0.0, mud=0.25, height=1.2, cracks=0.3) for i, (c, g) in enumerate((((0.300, 0.190, 0.088), 0.25), ((0.255, 0.155, 0.075), 0.40), ((0.330, 0.225, 0.110), 0.18)))]
    withy, hemp, iron, black = F.rope('withies', (0.215, 0.135, 0.065)), F.rope('hemp', (0.34, 0.26, 0.155)), F.iron('wrought iron', rust=0.60), F.flat('dark', (0.010, 0.008, 0.006))
    hide, skin = cow('tanned hide', 'flesh'), F.canvas('leather', (0.190, 0.095, 0.045), rough=0.66, stains=0.7, dust=0.25)
    dyed, horn, string, reed, feather = F.dyed('dyed leather'), F.timber('horn and wood', (0.120, 0.058, 0.026), grey=0.0, hewn=0, mud=0, cracks=0.0), F.rope('bowstring', (0.50, 0.44, 0.33)), F.timber('reed', (0.400, 0.300, 0.150), grey=0.05, hewn=0, mud=0, cracks=0), F.flat('feather', (0.42, 0.39, 0.34), 0.8)
    made = [mat(0.85, 0.42, willows[i % 3], withy, 11 + i) for i in range(4)]
    for group in made:
        for o in group: o.hide_render = True  # patterns only, their twins are seen

    # --- Chassis: two beams on edge, cross beams through them, pegged and bound; the bar behind
    for s in (1, -1):
        side = beam(0.25, 0.42, 5.36, poplar, name='side beam', bevel=0.016, rough=0.012)
        for z in (0.30, 1.72, 3.02, 4.20, 5.06): side[0].tall += put_all([hoop(0.25, 0.42, 0, 0.05, 0.008, hemp)], T((0, 0, z)))
        w.add('frame', side, along((s * 1.06, 2.68, 0.60), (s * 1.06, -2.68, 0.60), (0, 0, 1)))
        for y in (2.35, 0.83, -1.04, -2.50):
            w.add('frame', beam(0.15, 0.17, 0.14, cedar, name='tenon', bevel=0.010, rough=0.004, far=None), along((s * 1.185, y, 0.62), (s * 1.33, y, 0.62), (0, 0, 1)))
    for y in (2.35, 0.83, -1.04, -2.50): w.add('frame', beam(0.19, 0.22, 1.90, poplar, name='cross beam', bevel=0.012, rough=0.008, far=None), along((-0.95, y, 0.62), (0.95, y, 0.62), (0, 0, 1)))
    w.add('frame', beam(0.30, 0.09, 2.24, poplar, name='ledge', bevel=0.012, rough=0.006), along((-1.12, -2.84, 0.775), (1.12, -2.84, 0.775), (0, 0, 1)))
    w.add('frame', rod([(-1.22, BAR.y, BAR.z), (1.22, BAR.y, BAR.z)], 0.052, cedar, 'timber', 7, name='pushing bar'))
    for s in (1, -1): w.add('frame', beam(0.10, 0.12, 0.62, cedar, name='bar post', bevel=0.010, rough=0.004, far=None), along((s * 0.92, 2.58, 0.66), (s * 0.92, BAR.y + 0.04, BAR.z + 0.04), (0, 0, 1)))

    # --- Wheels of three planks with battens, a thick rim; hidden by half behind the beams
    def disc():
        low = mesh(spun([(WHEEL, -0.07), (WHEEL, 0.07), (0.16, 0.085), (0.16, 0.15), (0.0, 0.15)], 16), 'wheel', sharp=35)
        high = []
        for i, (a, b) in enumerate(((-0.70, -0.235), (-0.228, 0.228), (0.235, 0.70))):
            n = 16
            edge = lambda x: math.sqrt(max(0.0, (WHEEL - 0.035) ** 2 - x * x))
            xs = [a + (b - a) * k / n for k in range(n + 1)]
            xs = [max(-WHEEL + 0.04, min(WHEEL - 0.04, x)) for x in xs]
            outline = [(edge(x), x) for x in xs] + [(-edge(x), x) for x in reversed(xs)]
            high += put_all(slab(outline, 0.12, poplar, bevel=0.006, rough=0.005, seed=i)[0].tall, R(90, 'X'))
        rim = turned([(0.600, -0.072), (WHEEL, -0.072), (WHEEL, 0.072), (0.600, 0.072)], F.bent(F.timber, 'bent poplar', (0.205, 0.140, 0.080), grey=0.45, mud=0.95, height=0.8), closed=True, far=False, bevel=0.008, rough=0.006)
        high += rim[0].tall
        for z in (-0.30, 0.30): high += put_all(beam(0.11, 0.05, 1.06, cedar, rough=0.004, bevel=0.008)[0].tall, T((z, 0, 0.082)) @ R(90, 'X') @ T((0, 0, -0.53)))
        high += turned([(0.15, 0.06), (0.16, 0.08), (0.155, 0.15), (0.070, 0.155), (0.0, 0.155)], cedar, far=False, bevel=0.006, rough=0.004)[0].tall
        high += put_all(beam(0.045, 0.045, 0.25, iron, rough=0, bevel=0.004)[0].tall, T((0, 0.125, 0.185)) @ R(90, 'X'))
        high += heads([(0.645 * math.cos(a), 0.645 * math.sin(a), 0.072) for a in (2 * math.pi * k / 14 for k in range(14))], (0, 0, 1), 0.035, iron, 'dome')
        return [Bit(low, high, 'timber', mesh(spun([(WHEEL, -0.07), (WHEEL, 0.07), (0.0, 0.10)], 9), 'wheel far'))]
    places = [(T((s * TRACK, y, WHEEL)) @ (Matrix.Identity(4) if s > 0 else R(180, 'Z')) @ R(90, 'Y'), f'axle{n}') for n, y in zip('BMF', AXLES) for s in (1, -1)]
    w.add(places[0][1], disc(), places[0][0], copies=[(m @ places[0][0].inverted(), b) for m, b in places[1:]])
    for n, y in zip('BMF', AXLES): w.add(f'axle{n}', turned([(0.0, -0.80), (0.065, -0.80), (0.065, 0.80), (0.0, 0.80)], poplar, steps=6, far=False, name='axle'), T((0, y, WHEEL)) @ R(90, 'Y'))

    # --- The shed: walls of mats, a roof of poles under hides
    base = 0.81
    for s in (1, -1):
        out = T((s * 1.10, 0, base)) @ R(90 * s, 'Z')                 # x along the wall, -y out of it
        wall = slab([(0.0, FRONT), (SHED - base, FRONT), (SHED - base, REAR - 0.11), (0.0, REAR)], 0.05, black, 'timber', bevel=0, rough=0, name='shed wall')
        w.add('frame', wall, T((s * 1.08, 0, base)) @ R(90, 'Z'))
        long = REAR - 0.06 - FRONT
        covered(wall[0], out @ T((((REAR - 0.06 + FRONT) / 2) * s, -0.005, 0)), long, SHED - base, 5, 5, willows, withy, 21 + s, made)
        for y in (FRONT + 0.02, REAR - 0.05): wall[0].tall += put_all(beam(0.10, 0.10, SHED - base + 0.04, cedar, rough=0.005, bevel=0.010)[0].tall, T((s * 1.105, y, base)))
    rear = slab([(0.0, -1.08), (SHED - base, -1.08), (SHED - base, 1.08), (0.0, 1.08)], 0.05, black, 'timber', bevel=0, rough=0, name='rear wall')
    w.add('frame', rear, T((0, REAR - 0.05, base)) @ R(3, 'X'))
    for s in (1, -1): covered(rear[0], T((s * 0.745, REAR - 0.02, base)) @ R(180, 'Z') @ R(-3, 'X'), 0.66, SHED - base, 1, 5, willows, withy, 31 + s, made)
    rear[0].tall += put_all(beam(0.86, 0.05, 0.50, cedar, rough=0.004, bevel=0.006)[0].tall, T((0, REAR - 0.07, 2.30)))
    roof = box_of({'a': (1.16, FRONT, SHED), 'b': (1.16, REAR - 0.02, SHED), 'c': (-1.16, REAR - 0.02, SHED), 'd': (-1.16, FRONT, SHED), 'e': (0, FRONT, SHED + 0.16), 'f': (0, REAR - 0.02, SHED + 0.16)},
                  [('a', 'b', 'f', 'e'), ('c', 'd', 'e', 'f'), ('b', 'c', 'f'), ('d', 'a', 'e'), ('a', 'd', 'c', 'b')], poplar, 'timber', bevel=0.01, rough=0.006, name='roof')
    for i in range(18):
        y = 1.12 + 0.075 * i
        for s in (1, -1): roof[0].tall += rod([(s * 1.22, y, SHED - 0.005), (0, y + 0.01, SHED + 0.185)], 0.036, willows[i % 3], far=False, sides=8)[0].tall
    w.add('frame', roof)
    from cover import hide as skin_of
    w.add('frame', skin_of(1.60, 1.35, cow('red hide', 'red'), 5, made_of='rawhide', name='hide'), T((0.52, 1.85, SHED + 0.135)) @ R(8.5, 'Y') @ R(70, 'Z'))
    w.add('frame', skin_of(1.45, 1.25, cow('dun hide', 'dun'), 9, made_of='rawhide', name='hide'), T((-0.56, 1.62, SHED + 0.140)) @ R(-8.5, 'Y') @ R(-20, 'Z'))

    # --- The turret's foot before it, narrower above the shed's roof
    half = 0.84
    body = box_of({f'{a}{b}{c}': (x, y, z) for a, x in (('l', half), ('r', -half)) for b, y in (('f', FRONT + 0.01), ('b', -0.30)) for c, z in (('0', SHED - 0.05), ('1', 4.26))},
                  [('lf0', 'lb0', 'lb1', 'lf1'), ('rf0', 'rf1', 'rb1', 'rb0'), ('lf0', 'lf1', 'rf1', 'rf0'), ('lb0', 'rb0', 'rb1', 'lb1'), ('lf1', 'lb1', 'rb1', 'rf1')], black, 'timber', bevel=0, rough=0, name='turret foot')
    w.add('frame', body)
    for s in (1, -1): covered(body[0], T((s * (half + 0.005), (FRONT - 0.30) / 2, SHED)) @ R(90 * s, 'Z'), -0.30 - FRONT, 4.24 - SHED, 2, 4, willows, withy, 41 + s, made)
    body[0].tall += put_all(beam(2 * half + 0.16, 1.72, 0.07, cedar, rough=0.005, bevel=0.012)[0].tall, T((0, (FRONT - 0.30) / 2, 4.225)))

    # --- The front: hide over a bent frame, in two shells with the slot for the beam between them
    low_curve = [(-1.89, 2.74), (-2.19, 2.66), (-2.49, 2.45), (-2.72, 2.05), (-2.91, 1.48), (-2.98, 1.10), (-3.00, 0.82)]
    high_curve = [(-1.75, 4.27), (-1.98, 4.14), (-2.17, 3.94), (-2.34, 3.52), (-2.44, 3.04)]
    for curve, x, name in ((low_curve, 1.10, 'lower shield'), (high_curve, half + 0.02, 'upper shield')):
        inner = [(FRONT + 0.02, curve[-1][1]), (FRONT + 0.02, curve[0][1])]
        shell = slab([(z, y) for y, z in curve] + [(z, y) for y, z in inner], 2 * x, hide, 'rawhide', bevel=0.035, rough=0.020, seed=int(x * 10), name=name)
        for s in (1, -1):  # the raised edge, and the thongs that hold the hide to it
            edge = [(s * (x - 0.01), y - 0.012, z + 0.010) for y, z in curve]
            shell[0].tall += put_all(rod(edge, 0.030, skin, far=False, sides=8)[0].tall, R(-90, 'Z') @ Matrix.Identity(4))
            for (y0, z0), (y1, z1) in zip(curve, curve[1:]):
                for k in (0.25, 0.75):
                    y, z = y0 + (y1 - y0) * k, z0 + (z1 - z0) * k
                    shell[0].tall += put_all(cord([(s * (x + 0.010), y + 0.05, z - 0.02), (s * (x + 0.005), y - 0.035, z + 0.03), (s * (x - 0.10), y - 0.02, z + 0.015)], 0.010, hemp, far=False)[0].tall, R(-90, 'Z'))
        for q in (-0.5, 0.0, 0.5):  # the bent ribs show through
            rib = [(q * 2 * x * 0.72, y - 0.006, z + 0.004) for y, z in curve]
            shell[0].tall += put_all(rod(rib, 0.032, hide, far=False, sides=8)[0].tall, R(-90, 'Z'))
        w.add('frame', shell, R(90, 'Z'))

    # --- On the bone that falls: the drum with its windows, the dome, and the tower of the archers
    drum = turned([(0.0, -0.02), (0.615, -0.02), (0.622, 0.04), (0.615, 0.54), (0.0, 0.55)], skin, 'rawhide', 15, 9, name='drum', rough=0.010, bevel=0.01)
    windows(drum[0].tall, [R(a, 'Z') @ T((0, -0.612, 0.28)) for a in range(0, 360, 36)], black, cedar)
    for z in (0.06, 0.50): drum[0].tall += turned([(0.612, z - 0.022), (0.640, z - 0.012), (0.640, z + 0.012), (0.612, z + 0.022)], cedar, far=False, bevel=0.004, steps=30)[0].tall
    w.add('turret', drum, T(DRUM))
    bulge = [(0.742 * math.cos(a) ** 0.92 if a < 1.5 else 0.0, 0.54 + 0.68 * math.sin(a)) for a in (math.pi / 2 * k / 7 for k in range(8))]
    dome = turned([(0.0, 0.53), (0.742, 0.53)] + bulge[1:-1] + [(0.0, 1.22)], skin, 'rawhide', 15, 8, 0.012, 0.03, name='dome', rough=0.014, bevel=0.012, sharp=60)
    for k in range(8):  # its eight pieces are sewn together
        line = [(r + 0.004, 0, z) for r, z in bulge]
        dome[0].tall += put_all(rod(line, 0.015, skin, far=False, sides=6)[0].tall, R(45 * k, 'Z'))
    dome[0].tall += turned([(0.735, 0.505), (0.765, 0.515), (0.765, 0.550), (0.735, 0.560)], dyed, far=False, bevel=0.004, steps=36)[0].tall
    w.add('turret', dome, T(DRUM))
    y0, y1 = TOWER
    deep, mid = y1 - y0, (y0 + y1) / 2
    for s in (1, -1):
        side = slab([(0.0, y0), (PARAPET - SHED, y0), (PARAPET - SHED, y1), (0.0, y1)], 0.07, skin, 'rawhide', bevel=0.006, rough=0.008, seed=3 + s, name='tower side', team=1.0)
        w.add('turret', side, T((s * 0.80, 0, SHED)) @ R(90, 'Z'))
        covered(side[0], T((s * 0.835, mid, SHED)) @ R(90 * s, 'Z'), deep, TOP - SHED, 2, 5, willows, withy, 51 + s, made)
        windows(side[0].tall, [T((s * 0.835, mid + d, 5.72)) @ R(90 * s, 'Z') for d in (-0.38, 0.0, 0.38)], black, cedar)
        for z in (TOP + 0.02, PARAPET - 0.02): side[0].tall += put_all(beam(0.06, 0.07, deep + 0.06, cedar, rough=0.004, bevel=0.008)[0].tall, along((s * 0.850, y1 + 0.03, z), (s * 0.850, y0 - 0.03, z), (0, 0, 1)))
    for y, turn in ((y0, 0), (y1, 180)):
        face = slab([(0.0, -0.80), (PARAPET - SHED, -0.80), (PARAPET - SHED, 0.80), (0.0, 0.80)], 0.07, skin, 'rawhide', bevel=0.006, rough=0.008, seed=int(7 + y), name='tower face')
        w.add('turret', face, T((0, y, SHED)) @ R(turn, 'Z'))
        covered(face[0], T((0, y + (-0.035 if turn == 0 else 0.035), SHED)) @ R(turn, 'Z'), 1.66, TOP - SHED, 2, 5, willows, withy, 61 + turn, made)
        windows(face[0].tall, [T((d, y + (-0.035 if turn == 0 else 0.035), 5.72)) @ R(turn, 'Z') for d in (-0.45, 0.0, 0.45)], black, cedar)
        for z in (TOP + 0.02, PARAPET - 0.02): face[0].tall += put_all(beam(0.06, 0.07, 1.72, cedar, rough=0.004, bevel=0.008)[0].tall, along((-0.86, y + (-0.045 if turn == 0 else 0.045), z), (0.86, y + (-0.045 if turn == 0 else 0.045), z), (0, 0, 1)))
    w.add('turret', beam(1.56, deep - 0.06, 0.06, poplar, name='floor', bevel=0.004, rough=0.004, far=None), T((0, mid, FLOOR - 0.06)))
    # The wicker shield that one holds out before the archers stands on the edge; a cloth in the colour of the nation hangs over it
    shield = beam(1.30, 0.05, 0.98, willows[2], name='wicker shield', bevel=0.01, rough=0.004)
    for z in (0.08, 0.90): shield[0].tall += cord([(-0.63 + 0.063 * k, -0.045, z + (0.04 if k % 2 else -0.04)) for k in range(21)], 0.016, withy, far=False)[0].tall
    for i in range(26): shield[0].tall += rod([(-0.63 + 0.0505 * i, -0.030, 0.0), (-0.63 + 0.0505 * i, -0.030, 0.98)], 0.022, willows[i % 3], far=False, sides=6)[0].tall
    w.add('turret', shield, T((-0.10, y0 - 0.10, PARAPET - 0.42)) @ R(7, 'X') @ R(0, 'Z'))
    for s in (1, -1): w.add('turret', put(slab([(0.0, -0.34), (0.56, -0.34), (0.56, 0.34), (0.0, 0.34), (-0.13, 0.17), (0.0, 0.0), (-0.13, -0.17)], 0.02, dyed, 'canvas', bevel=0.004, rough=0.006, name='cloth', team=0.5), Matrix.Identity(4)), T((s * 0.872, mid, 4.86)) @ R(90, 'Z'))

    # --- The beam: cedar with iron rings, a broad blade
    a, b = TIP - WAY * 6.3, TIP - WAY * 0.72
    shaft = turned([(0.0, 0.0), (0.150, 0.0), (0.150, 2.0), (0.138, 3.2), (0.150, 4.2), (0.155, 5.6), (0.0, 5.6)], cedar, 'timber', 11, 7, name='ram', rough=0.008, bevel=0.01, tolerance=0.01)
    for z in (3.90, 4.20, 5.40): shaft[0].tall += turned([(0.150, z - 0.05), (0.172, z - 0.045), (0.172, z + 0.045), (0.150, z + 0.05)], iron, far=False, bevel=0.005, steps=28)[0].tall
    w.add('ram', shaft, along(a, b, (1, 0, 0)))
    blade = loft([(0.0, [(0.0, -0.165), (0.165, -0.160), (0.170, 0.160), (0.0, 0.165)]), (0.30, [(0.0, -0.110), (0.190, -0.105), (0.190, 0.105), (0.0, 0.110)]), (0.58, [(0.0, -0.040), (0.235, -0.036), (0.235, 0.036), (0.0, 0.040)]), (0.72, [(0.0, -0.010), (0.255, -0.008), (0.255, 0.008), (0.0, 0.010)])],
                 iron, 'forged', smooth=1, low_smooth=0, rough=0.005, bottom=True, name='blade', creases=((0, 1), (1, 1), (2, 1), (3, 1)))
    blade[0].tall += heads([(s * 0.10, q * 0.150, 0.10) for s in (1, -1) for q in (1, -1)], (0, 1, 0), 0.05, iron, 'dome')
    w.add('ram', blade, along(b, TIP, (1, 0, 0)))

    # --- Two bows with their strings, two arrows. They wait under the ground at their bones
    for j in (0, 1):
        o = Vector(BONES[f'bow{j}'][1])
        curve = [(0, 0.155, 0.56), (0, 0.120, 0.50), (0, 0.045, 0.34), (0, 0.000, 0.10), (0, 0.0, -0.10), (0, 0.045, -0.34), (0, 0.120, -0.50), (0, 0.155, -0.56)]
        bow = rod([tuple(o + Vector(p) * M) for p in curve], 0.019 * M, horn, 'timber', 5, name='bow', low_step=0.2)
        bow[0].tall += cord([tuple(o + Vector((0.021 * math.cos(a), 0.021 * math.sin(a), -0.06 + 0.12 * a / 31.4)) * M) for a in (2 * math.pi * k / 10 for k in range(51))], 0.004 * M, skin, far=False)[0].tall
        w.add(f'bow{j}', bow)
        nock = o + Vector((0, NOCK, 0))
        for s in (1, -1):
            tip = o + Vector((0, 0.155, 0.56 * s)) * M
            w.add(f'bow{j}', rod([tuple(tip), tuple(nock)], 0.0035 * M, string, 'hemp', 3, far=False, name='string', low_step=9), weights=lambda p, t=tip, n=nock, j=j: {f'draw{j}': min(1, max(0, (p - t).dot(n - t) / (n - t).length_squared)), f'bow{j}': 1 - min(1, max(0, (p - t).dot(n - t) / (n - t).length_squared))})
        arrow = rod([tuple(nock + Vector((0, 0.01, 0))), tuple(nock - Vector((0, 0.74 * M, 0)))], 0.0055 * M, reed, 'timber', 4, far=False, name='arrow')
        arrow[0].tall += put_all(turned([(0.0, -0.10), (0.018, 0.0), (0.006, 0.02), (0.0, 0.02)], iron, far=False, bevel=0)[0].tall, T(nock - Vector((0, 0.74 * M, 0))) @ R(-90, 'X'))
        w.add(f'arrow{j}', arrow)
        for a in (0, 120, 240): w.add(f'arrow{j}', slab([(0.0, 0.006), (0.02, 0.030), (0.10, 0.030), (0.14, 0.006)], 0.003, feather, 'canvas', bevel=0, rough=0, name='feather', far=None), T(nock - Vector((0, 0.02, 0))) @ R(90, 'X') @ R(a, 'Z'))


from siege_tower_crew import CREW, FAR_MAN, PICTURE, RIDE, SKIN, TOUCH, clips, crew
