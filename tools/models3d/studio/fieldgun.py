"""
Quick-firing field guns of 1897 to 1918, the unit Artillery: one file, as all armies built the same machine in their own way. A barrel that slides back on its cradle while the carriage stays where it is,
a shield, a trail with a spade, two seats. What differs is in SPECS: where the recoil cylinder sits, how the breech opens, the shape of shield and trail, and the paint.
    Artillery            Krupp 7.5 cm of 1903, which went to Turkey, China, Japan, Romania, Chile and a dozen others
    Artillery-France     canon de 75 modele 1897        Artillery-America   the same gun, as the American army had it in 1918
    Artillery-Germany    7.7 cm FK 96 n.A.              Artillery-England   QF 18-pounder Mk II          Artillery-Russia   76 mm model 1902
Sheets: docs/ios-port/units/refs/Artillery.md.
"""
import math
import bpy  # before bmesh, which it brings along
from mathutils import Matrix, Vector
import finish as F
from hard import *
from tank import BOW, flank, handle, hinge, put_all

SCALE, MAN, AHEAD = 0.415, 0.525, 0.50
WHEEL, GAUGE = 0.680, 0.780
PIVOT = Vector((0, 0.02, 0.985))
ELEVATED = 7.0
BORE0 = 0.075                                  # the barrel lies that much above the trunnions
AWAY, DEEP = 2.2, 6.0
BREECH = 0.62                                  # behind the trunnions
SHELL = 0.58                                   # how long a round is
SPIKE = (Vector((0, 2.32, 0.355)), Vector((0, 3.30, 0.60)))
TRIGGER, LINE = Vector((-0.135, 0.43, 1.035)), Vector((-0.185, 0.53, 0.790))  # the firing lanyard: where it is made fast, and its end as it hangs
SEATS = (Vector((0.515, 0.97, 0.60)), Vector((-0.515, 0.97, 0.60)))
BONES = {'frame': (None, (0, 0, WHEEL)), 'gun': ('frame', tuple(PIVOT)), 'tube': ('gun', tuple(PIVOT + Vector((0, 0, BORE0)))), 'breech': ('tube', (0, 0.60, 1.0)),
         'axleL': ('frame', (GAUGE, 0, WHEEL)), 'axleR': ('frame', (-GAUGE, 0, WHEEL)), 'shell': (None, (0, 0, -2.0)), 'case': (None, (0, 0, -2.6)), 'stores': (None, (0, 1.2, 0)), 'line': ('gun', tuple(LINE)),
         'ropeL': (None, (0.5, -0.6 + AWAY, 0.8 - DEEP)), 'ropeR': (None, (-0.5, -0.6 + AWAY, 0.8 - DEEP))}

SPECS = {
    'any': dict(paint=(0.120, 0.118, 0.070), recoil='below', breech='wedge', trail='box', muzzle=1.72, top=1.50),
    'France': dict(spokes=14, paint=(0.118, 0.150, 0.176), recoil='box', breech='screw', trail='box', muzzle=1.86, top=1.46),
    'America': dict(spokes=14, paint=(0.098, 0.092, 0.044), recoil='box', breech='screw', trail='box', muzzle=1.86, top=1.46),
    'Germany': dict(paint=(0.120, 0.128, 0.110), recoil='below', breech='wedge', trail='box', muzzle=1.48, top=1.52, second=(0.115, 0.050, 0.024), third=(0.195, 0.150, 0.060)),
    'England': dict(paint=(0.078, 0.086, 0.042), recoil='above', breech='door', trail='pole', muzzle=1.66, top=1.50),
    'Russia': dict(paint=(0.098, 0.125, 0.052), recoil='below', breech='door', trail='box', muzzle=1.72, top=1.56),
}


def tilt(at=ELEVATED):
    """From the barrel laid level to how it stands at rest"""
    return T(PIVOT) @ R(-at, 'X') @ T(-PIVOT)


def along_bore(h=BORE0): return along(tuple(PIVOT + Vector((0, 0, h))), tuple(PIVOT + Vector((0, -1, h))))


def build(w, nation='any'):
    spec = SPECS[nation]
    soft = dict(second=spec['second'], third=spec['third'], patches=1.9, cover=(0.53, 0.57)) if 'second' in spec else {}
    paint = F.paint('field paint', spec['paint'], rough=0.60, chips=0.6, dust=0.32, mud=0.8, height=0.75, **soft)
    wood = F.paint('painted ash', spec['paint'], rough=0.68, under=(0.16, 0.095, 0.045), bare=(0.20, 0.125, 0.065), chips=0.7, dust=0.34, mud=0.9, height=0.9, cast=0.0014, **soft)
    steel, iron, black = F.iron('bright steel', (0.155, 0.150, 0.142), rust=0.08, mud=0.1), F.iron('black iron', (0.030, 0.029, 0.029), rust=0.25), F.flat('black', (0.006, 0.006, 0.006))
    brass, hemp, leather = F.bronze('brass', (0.46, 0.31, 0.11), patina=(0.30, 0.19, 0.07), green=0.02, rough=0.30), F.rope('hemp', (0.36, 0.265, 0.150)), F.canvas('leather', (0.085, 0.045, 0.024), stains=0.5)
    crate_wood, glass = F.timber('crate', (0.150, 0.100, 0.052), grey=0.35, mud=0.5), F.flat('glass', (0.05, 0.055, 0.05), 0.15)
    up = tilt()
    bore = up @ along_bore()
    low_bore = up @ along_bore(-0.085)

    # --- Barrel: everything on the bone that slides back
    M, B = spec['muzzle'], -BREECH
    if spec['recoil'] == 'box':  # the French one: a long smooth jacket, and the rollers it runs on under the muzzle
        shape = [(0.108, B), (0.116, B + 0.01), (0.116, B + 0.62), (0.098, B + 0.66), (0.090, 0.55), (0.072, 0.60), (0.060, M - 0.10), (0.066, M - 0.085), (0.066, M - 0.015), (0.058, M), (0.039, M), (0.039, M - 0.16)]
    elif spec['recoil'] == 'above':
        shape = [(0.105, B), (0.112, B + 0.01), (0.112, B + 0.55), (0.094, B + 0.60), (0.086, 0.62), (0.076, 0.64), (0.062, M - 0.14), (0.074, M - 0.10), (0.076, M - 0.05), (0.068, M), (0.0425, M), (0.0425, M - 0.16)]
    else:
        shape = [(0.100, B), (0.108, B + 0.01), (0.108, B + 0.52), (0.090, B + 0.56), (0.084, 0.52), (0.092, 0.525), (0.092, 0.60), (0.080, 0.605), (0.076, 0.95), (0.064, 0.97), (0.056, M - 0.13), (0.064, M - 0.11), (0.066, M - 0.02), (0.058, M), (0.0385, M), (0.0385, M - 0.16)]
    tube = turned(shape, paint, 'armour', 15, 8, 0.006, 0.02, name='barrel', sharp=40, bevel=0.002)
    tube += turned([(0.040, M - 0.13), (0.0, M - 0.13)], black, 'black', 9, far=False, bevel=0, name='bore')
    w.add('tube', tube, bore)
    bare = turned([(shape[-3][0] + 0.0005, M + 0.0008), (shape[-2][0] - 0.0005, M + 0.0008)], steel, far=False, bevel=0)[0]
    bpy.data.objects.remove(bare.low)
    tube[0].tall += put_all(bare.tall, Matrix.Identity(4))
    if spec['recoil'] == 'box':
        for s in (-1, 1):
            lug = beam(0.055, 0.10, 0.13, paint, 'armour', name='roller box', bevel=0.010, rough=0, far=None)
            lug[0].tall += put_all(turned([(0.0, 0.0), (0.032, 0.0), (0.030, 0.012), (0.0, 0.016)], steel, far=False)[0].tall, T((s * 0.028, 0.0, 0.065)) @ R(90 * s, 'Y'))
            w.add('tube', lug, bore @ T((s * 0.062, -0.068, M - 0.17)))
    if spec['breech'] == 'wedge':
        block = beam(0.245, 0.235, 0.26, paint, 'armour', name='breech ring', bevel=0.020, rough=0.001)
        block[0].tall += put_all(turned([(0.055, -0.001), (0.0, -0.001)], black, far=False, bevel=0)[0].tall, R(180, 'X'))
        w.add('tube', block, bore @ T((0, 0, B - 0.20)))
        wedge = beam(0.285, 0.135, 0.115, steel, 'gunmetal', name='breech block', bevel=0.010, rough=0, far=None)
        wedge[0].tall += put_all(turned([(0.030, 0.0), (0.030, 0.012), (0.0, 0.014)], iron, far=False)[0].tall, T((0, 0, 0.0)) @ R(180, 'X'))
        w.add('breech', wedge, bore @ T((0, 0, B - 0.155)))
        w.add('breech', rod([tuple((bore @ T((-0.15, 0.02, B - 0.11))).translation), tuple((bore @ T((-0.225, 0.05, B - 0.13))).translation), tuple((bore @ T((-0.24, 0.16, B - 0.14))).translation)], 0.014, steel, 'gunmetal', 5, far=False, name='breech lever'))
    else:
        r0 = 0.118 if spec['breech'] == 'screw' else 0.112
        ring_ = turned([(0.052, B - 0.02), (r0 - 0.004, B - 0.02), (r0, B - 0.012), (r0, B + 0.06), (r0 - 0.006, B + 0.07)], steel, 'gunmetal', 14, 8, 0.006, 0.02, name='breech ring', bevel=0.003)
        ring_ += turned([(0.053, B - 0.005), (0.0, B - 0.005)], black, 'black', 10, far=False, bevel=0, name='chamber')
        w.add('tube', ring_, bore)
        door = turned([(0.0, B - 0.075), (0.070, B - 0.075), (0.100, B - 0.055), (0.104, B - 0.022), (0.0, B - 0.022)], steel, 'gunmetal', 12, far=False, name='breech block', bevel=0.006)
        door[0].tall += put_all(turned([(0.0, 0.0), (0.030, 0.0), (0.034, 0.03), (0.0, 0.03)], iron, far=False)[0].tall, T((0, 0, B - 0.10))) + put_all(beam(0.15, 0.030, 0.022, iron, rough=0, bevel=0.006)[0].tall, T((0, 0.0, B - 0.090)))
        w.add('breech', door, bore)
        a, b, c = ((-0.08, 0.02, B - 0.085), (-0.17, 0.09, B - 0.10), (-0.175, 0.20, B - 0.16)) if spec['breech'] == 'door' else ((-0.02, 0.05, B - 0.085), (-0.13, 0.10, B - 0.11), (-0.265, 0.14, B - 0.15))
        w.add('breech', rod([tuple((bore @ T(p)).translation) for p in (a, b, c)], 0.015, steel, 'gunmetal', 5, far=False, name='breech lever'))

    # --- Cradle and recoil gear, which are laid with the barrel and stay when it slides
    if spec['recoil'] == 'box':
        y = (-0.085, -0.265)
        trough = loft([(-0.50, [(0.0, y[1]), (0.060, y[1]), (0.090, y[1] + 0.05), (0.092, y[0]), (0.0, y[0])]), (1.28, [(0.0, y[1] + 0.03), (0.050, y[1] + 0.03), (0.082, y[1] + 0.07), (0.084, y[0]), (0.0, y[0])])], paint, smooth=2, low_smooth=0, rough=0, bottom=True, creases=((0, 1), (1, 1)), name='cradle', sharp=30)
        w.add('gun', trough, bore)
        cap = turned([(0.0, 0.0), (0.058, 0.0), (0.062, -0.02)], paint, steps=9, far=False, name='recoil cap')
        w.add('gun', cap, bore @ T((0, -0.172, 1.305)))
    elif spec['recoil'] == 'above':
        top = bore @ T((0, 0.205, 0))
        cylinder = turned([(0.0, -0.18), (0.060, -0.18), (0.072, -0.16), (0.074, 0.78), (0.064, 0.80), (0.064, 0.95), (0.082, 0.96), (0.086, 1.02), (0.080, 1.14), (0.056, 1.20), (0.0, 1.215)], paint, 'armour', 12, 7, 0.007, 0.02, name='recuperator')
        for k in range(20): cylinder[0].tall += put_all(turned([(0.073, -0.018), (0.083, -0.008), (0.083, 0.008), (0.073, 0.018)], hemp, far=False, bevel=0)[0].tall, T((0, 0, -0.06 + 0.040 * k)))
        w.add('gun', cylinder, top)
        for z in (0.06, 0.62): w.add('gun', beam(0.10, 0.16, 0.07, paint, 'armour', name='cradle band', bevel=0.012, rough=0, far=None), bore @ T((0, 0.10, z)))
        ring_ = turned([(0.115, -0.15), (0.136, -0.14), (0.136, 0.66), (0.115, 0.67)], paint, 'armour', 13, 7, 0.006, 0.02, closed=True, name='ring cradle')
        w.add('gun', ring_, bore)
    else:
        under = bore @ T((0, -0.185, 0))
        cylinder = turned([(0.0, -0.44), (0.078, -0.44), (0.088, -0.42), (0.088, 0.98), (0.096, 0.985), (0.096, 1.09), (0.084, 1.10), (0.0, 1.105)], paint, 'armour', 12, 7, 0.006, 0.02, name='recoil cylinder')
        cylinder[0].tall += heads([(0.066 * math.cos(a), 0.066 * math.sin(a), 1.100) for a in (math.pi * k / 4 for k in range(8))], (0, 0, 1), 0.020, paint, 'hex') + put_all(turned([(0.0, 1.10), (0.022, 1.10), (0.022, 1.125), (0.0, 1.13)], steel, far=False)[0].tall, Matrix.Identity(4))
        w.add('gun', cylinder, under)
        for s in (-1, 1): w.add('gun', beam(0.022, 0.050, 1.42, paint, 'armour', name='guide', bevel=0.005, rough=0, far=None), bore @ T((s * 0.088, -0.098, -0.42)))
    trunnion = turned([(0.0, -0.215), (0.055, -0.215), (0.055, 0.215), (0.0, 0.215)], steel, 'forged', 9, far=False, name='trunnion')
    def hung(p):
        t = min(1, max(0, (p - TRIGGER).dot(LINE - TRIGGER) / (LINE - TRIGGER).length_squared))
        return {'line': t, 'gun': 1 - t}
    w.add('line', cord([tuple(TRIGGER), tuple(TRIGGER.lerp(LINE, 0.5) + Vector((-0.01, -0.01, 0))), tuple(LINE)], 0.0075, hemp, name='lanyard', sides=4, low_step=0.2, far=False), weights=hung)
    w.add('line', beam(0.026, 0.026, 0.11, wood, name='toggle', bevel=0.008, rough=0, far=None), along(tuple(LINE + Vector((0, -0.055, 0))), tuple(LINE + Vector((0, 1, 0)))))
    w.add('gun', beam(0.05, 0.06, 0.06, iron, 'forged', name='firing gear', bevel=0.008, rough=0, far=None), T(TRIGGER + Vector((0.02, -0.01, -0.02))))
    w.add('gun', trunnion, up @ along((0, PIVOT.y, PIVOT.z - 0.02), (1, PIVOT.y, PIVOT.z - 0.02)))

    # --- Top carriage and trail
    def trail_box(points, name):
        """Sides of pressed steel, tapering backwards: [(y, bottom, top, half width)]"""
        pts, fs = {}, []
        for i, (y, z0, z1, x) in enumerate(points):
            for s, q in (('L', 1), ('R', -1)): pts[f'{i}b{s}'], pts[f'{i}t{s}'] = (q * x, y, z0), (q * x, y, z1)
        n = len(points)
        for i in range(n - 1): fs += [(f'{i}tL', f'{i}tR', f'{i+1}tR', f'{i+1}tL'), (f'{i}bL', f'{i}bR', f'{i+1}bR', f'{i+1}bL'), (f'{i}bL', f'{i}tL', f'{i+1}tL', f'{i+1}bL'), (f'{i}bR', f'{i}tR', f'{i+1}tR', f'{i+1}bR')]
        fs += [('0bL', '0bR', '0tR', '0tL'), (f'{n-1}bL', f'{n-1}bR', f'{n-1}tR', f'{n-1}tL')]
        box = box_of(pts, fs, paint, bevel=0.012, name=name)
        for (y0, a0, b0, x0), (y1, a1, b1, x1) in zip(points, points[1:]):
            count = max(2, int((y1 - y0) / 0.09))
            for i in range(count):
                u = (i + 0.5) / count
                for s in (1, -1):
                    for q in (0.14, 0.86):
                        z = (a0 + (a1 - a0) * u) * (1 - q) + (b0 + (b1 - b0) * u) * q
                        box[0].tall.append(head((s * (x0 + (x1 - x0) * u + 0.001), y0 + (y1 - y0) * u, z), (s, 0, 0), 0.018, paint, 'dome'))
        return box
    if spec['trail'] == 'box':
        w.add('frame', trail_box([(-0.10, 0.60, 0.80, 0.150), (0.45, 0.545, 0.760, 0.150), (1.10, 0.38, 0.575, 0.125), (2.35, 0.10, 0.245, 0.085), (2.58, 0.07, 0.19, 0.080)], 'trail'))
    else:
        pole = turned([(0.0, 0.0), (0.082, 0.0), (0.086, 0.5), (0.078, 1.6), (0.066, 2.36), (0.0, 2.36)], paint, 'armour', 10, 6, 0.008, 0.02, name='pole trail')
        for z in (0.30, 0.9, 1.9): pole[0].tall += put_all(turned([(0.080, -0.03), (0.094, -0.025), (0.094, 0.025), (0.080, 0.03)], paint, far=False)[0].tall, T((0, 0, z)))
        w.add('frame', pole, along((0, 0.28, 0.60), (0, 2.58, 0.13)))
        w.add('frame', trail_box([(-0.10, 0.58, 0.80, 0.150), (0.38, 0.52, 0.74, 0.140), (0.62, 0.50, 0.64, 0.100)], 'body'))
    for s in (-1, 1):  # cheeks that carry the trunnions
        cheek = slab([(-0.22, 0.60), (-0.14, 0.90), (-0.06, 0.985), (0.02, 1.015), (0.10, 0.985), (0.22, 0.86), (0.46, 0.64), (0.40, 0.56), (-0.16, 0.56)], 0.030, paint, 'armour', bevel=0.008, rough=0, name='cheek', far=None)
        cheek[0].tall += heads([(0.975, q * 0.016, 0.02) for q in (1, -1)], (0, s, 0), 0.07, steel, 'round')
        side = Matrix((Vector((0, 0, 1)), Vector((1, 0, 0)), Vector((0, 1, 0)))).transposed().to_4x4()
        w.add('frame', cheek, T((s * 0.185, 0, 0)) @ side)
    spade = box_of({'a': (-0.25, 2.50, 0.24), 'b': (0.25, 2.50, 0.24), 'c': (0.25, 2.66, -0.16), 'd': (-0.25, 2.66, -0.16), 'e': (-0.25, 2.515, 0.245), 'f': (0.25, 2.515, 0.245), 'g': (0.25, 2.675, -0.155), 'h': (-0.25, 2.675, -0.155)},
                   [('a', 'b', 'c', 'd'), ('e', 'f', 'g', 'h'), ('a', 'b', 'f', 'e'), ('c', 'd', 'h', 'g'), ('b', 'c', 'g', 'f'), ('a', 'd', 'h', 'e')], paint, bevel=0.004, name='spade')
    w.add('frame', spade)
    w.add('frame', turned([(0.035, -0.018), (0.062, -0.016), (0.062, 0.016), (0.035, 0.018)], steel, 'forged', 9, closed=True, far=False, name='towing eye'), T((0, 2.74, 0.17)) @ R(8, 'X'))
    w.add('frame', rod([(0, 2.58, 0.16), (0, 2.69, 0.168)], 0.030, paint, 'armour', 6, far=False, name='eye shank'))
    for s in (-1, 1):
        w.add('frame', handle((s * 0.092, 2.12, 0.22), (s * 0.085, 2.40, 0.18), (s, 0, 0.5), iron, 0.011, 0.10, 'forged'))
        w.add('frame', handle((s * 0.10, 1.66, 0.35), (s * 0.095, 1.90, 0.28), (s, 0, 0.5), iron, 0.011, 0.09, 'forged'))
    lever = turned([(0.0, 0.0), (0.026, 0.0), (0.026, 0.55), (0.020, 0.57), (0.020, 0.98), (0.026, 0.99), (0.022, 1.01), (0.0, 1.01)], iron, 'forged', 7, 4, 0.006, 0.02, name='trail spike')
    w.add('frame', lever, along(*SPIKE))
    w.add('frame', beam(0.075, 0.13, 0.12, iron, 'forged', name='spike socket', bevel=0.010, rough=0, far=None), T((0, 2.34, 0.24)))

    # Axle, its arms, stays from the trail, brakes that reach behind the wheels
    w.add('frame', turned([(0.052, -0.66), (0.052, 0.66)], paint, 'armour', 9, 6, name='axle', bevel=0), along((0, 0, WHEEL), (1, 0, WHEEL)))
    for s in (-1, 1):
        w.add('frame', rod([(s * 0.40, 0.02, WHEEL - 0.04), (s * 0.200, 0.40, 0.575), (s * 0.135, 0.68, 0.53)], 0.020, paint, 'armour', 6, far=False, name='stay', low_step=0.7))
        shoe = beam(0.075, 0.055, 0.24, paint, 'armour', name='brake block', bevel=0.010, rough=0, far=None)
        a = math.radians(64)
        w.add('frame', shoe, T((s * GAUGE, math.sin(a) * (WHEEL + 0.034), WHEEL + math.cos(a) * (WHEEL + 0.034))) @ R(-math.degrees(a) + 0, 'X') @ R(90, 'X') @ T((0, 0, -0.12)))
        w.add('frame', rod([(s * 0.60, 0.05, 0.70), (s * 0.66, 0.38, 1.00), (s * (GAUGE - 0.045), 0.66, 0.985)], 0.016, paint, 'armour', 5, far=False, name='brake arm', low_step=0.5))
    # Seats on brackets, with a rest for the feet
    for s in (-1, 1):
        at = SEATS[0 if s > 0 else 1]
        seat = turned([(0.0, 0.000), (0.120, 0.000), (0.155, 0.014), (0.160, 0.034), (0.130, 0.030), (0.0, 0.018)], paint, 'armour', 11, 7, 0.006, 0.02, name='seat')
        for k in range(8): seat[0].tall += put_all(turned([(0.014, 0.0), (0.0, 0.0)], black, far=False, bevel=0)[0].tall, R(45 * k, 'Z') @ T((0.085, 0, 0.0265)))
        w.add('frame', seat, T(at - Vector((0, 0, 0.03))) @ Matrix.Diagonal((1.0, 1.12, 1, 1)))
        w.add('frame', rod([(s * 0.12, at.y, 0.50), (s * 0.34, at.y, 0.52), (at.x, at.y, at.z - 0.03)], 0.018, paint, 'armour', 5, far=False, name='seat arm', low_step=0.25))

    # --- Shield, with the window for barrel and sight
    top, S = spec['top'], -0.135
    thick = 0.012
    def plate(outline, at, lean=0.0, name='shield', rivets=True, far='low'):
        p = sheet(outline, thick, paint, name=name, bevel=0.003, far=far)
        if rivets:
            for (x0, y0), (x1, y1) in zip(outline, outline[1:] + outline[:1]):
                d = Vector((x1 - x0, y1 - y0))
                n = Vector((-d.y, d.x)).normalized()
                for i in range(int(d.length / 0.11)):
                    c = Vector((x0, y0)) + d * (i + 0.5) / max(1, int(d.length / 0.11)) + n * 0.028
                    p[0].tall += [head((c.x, c.y, thick), (0, 0, 1), 0.020, paint, 'dome'), head((c.x, c.y, 0.0), (0, 0, -1), 0.020, paint, 'dome')]
        w.add('frame', p, T(at) @ BOW @ R(-lean, 'X') if lean else T(at) @ BOW)
        return p
    if nation in ('France', 'America'):
        for s in (-1, 1):
            plate([(s * x, z) for x, z in ((0.155, 0.02), (0.640, 0.02), (0.655, top - 0.42), (0.625, top - 0.40), (0.155, top - 0.40))][::s], (0, S, 0.40))
        plate([(-0.625, 0.0), (0.625, 0.0), (0.600, 0.265), (-0.600, 0.265)], (0, S, top - 0.015), 5, 'shield flap')
    else:
        bottom = 0.36 if nation != 'England' else 0.44
        for s in (-1, 1): plate([(s * x, z) for x, z in ((0.17, 0.0), (0.58, 0.0), (0.655, 0.10), (0.660, top - bottom - 0.24), (0.17, top - bottom - 0.24))][::s], (0, S, bottom))
        plate([(-0.17, 0.0), (0.17, 0.0), (0.17, 0.10), (-0.17, 0.10)], (0, S + 0.002, top - 0.34), name='shield bridge', rivets=False)
        plate([(-0.655, 0.0), (0.655, 0.0), (0.635, 0.255), (-0.635, 0.255)], (0, S, top - 0.235), {'England': 24, 'Russia': 16}.get(nation, 20), 'shield flap')
        for x in (-0.45, 0.45): w.add('frame', beam(0.12, 0.022, 0.09, iron, 'forged', name='shield hinge', bevel=0.005, rough=0, far=None), T((x, S - 0.018, top - 0.28)))
    for s in (-1, 1): w.add('frame', rod([(s * 0.42, S + 0.01, top - 0.30), (s * 0.34, 0.20, 0.86), (s * 0.17, 0.42, 0.70)], 0.014, paint, 'armour', 4, far=False, name='shield stay', low_step=0.9))

    # --- What the layer works with: two handwheels and the sight, in brass and bright steel
    def handwheel(r, name):
        wheel = turned([(r - 0.012, 0.0), (r, 0.010), (r - 0.012, 0.020), (r - 0.024, 0.010)], steel, 'gunmetal', 12, closed=True, far=False, name=name, tolerance=0.003)
        wheel += turned([(0.0, -0.05), (0.018, -0.05), (0.018, 0.03), (0.0, 0.03)], brass, 'bronze', 6, far=False, name=name + ' hub')
        spoke = beam(0.014, 0.014, 2 * r - 0.03, steel, 'gunmetal', name=name + ' spoke', bevel=0.003, rough=0, far=None)
        wheel += put(spoke, T((0, 0, 0.010)) @ R(90, 'X') @ T((0, 0, -r + 0.015)))
        wheel += turned([(0.011, 0.0), (0.014, 0.05), (0.0, 0.055)], brass, 'bronze', 5, far=False, name=name + ' knob')
        put(wheel[-1:], T((0, r - 0.012, 0.012)))
        return wheel
    w.add('frame', handwheel(0.105, 'elevating wheel'), along((0.255, 0.44, 0.84), (1, 0.44, 0.84)))
    w.add('frame', rod([(0.16, 0.44, 0.84), (0.25, 0.44, 0.84)], 0.014, steel, 'gunmetal', 5, far=False, name='wheel shaft'))
    w.add('frame', handwheel(0.085, 'traversing wheel'), along((0.205, 0.25, 0.72), (0.38, 1.0, 0.85)))
    sight = beam(0.045, 0.06, 0.20, brass, 'bronze', name='sight post', bevel=0.008, rough=0, far=None)
    w.add('gun', sight, up @ T((0.185, 0.17, PIVOT.z + 0.07)))
    w.add('gun', turned([(0.0, -0.07), (0.022, -0.07), (0.026, 0.06), (0.020, 0.07), (0.0, 0.07)], iron, 'gunmetal', 7, far=False, name='sight'), up @ along((0.185, 0.17, PIVOT.z + 0.295), (0.185, -1, PIVOT.z + 0.295)))

    # --- Wheels
    wheel = spoked(WHEEL, wood, iron, spec.get('spokes', 12), 0.115, 0.27, (0.072, 0.085), 0.013, 0.030, (0.052, 0.040), 'coachwork', far_spokes=6, painted=wood, name='wheel', steps=26)
    w.mirrored('axleL', wheel, T((GAUGE, 0, WHEEL)), other='axleR')

    # --- A round, an empty case, what lies about
    def round_(whole=True):
        case = turned([(0.0, 0.0), (0.050, 0.0), (0.050, 0.006), (0.044, 0.010), (0.0425, 0.30), (0.0385, 0.335), (0.0385, 0.355)] + ([] if whole else [(0.036, 0.355), (0.036, 0.30), (0.0, 0.30)]), brass, 'bronze', 8, far=False, bevel=0.001, name='case')
        if whole: case += turned([(0.0385, 0.350), (0.0385, 0.44), (0.028, 0.52), (0.013, 0.565), (0.0, 0.58)], F.paint('shell paint', (0.105, 0.040, 0.030) if nation == 'France' else (0.11, 0.10, 0.060), chips=0.3, mud=0.1, dust=0.1), 'armour', 8, far=False, bevel=0, name='projectile')
        return case
    w.add('shell', round_(), T((0, 0, -2.0 - SHELL / 2)))
    w.add('case', round_(False), T((0, 0, -2.6 - 0.18)))
    basket = T((1.36, 1.96, 0)) @ R(-16, 'Z') @ Matrix.Diagonal((0.86, 0.86, 0.86, 1))
    chest = box_of({'a': (-0.27, -0.33, 0.03), 'b': (0.27, -0.33, 0.03), 'c': (0.27, 0.33, 0.03), 'd': (-0.27, 0.33, 0.03), 'e': (-0.27, -0.33, 0.34), 'f': (0.27, -0.33, 0.34), 'g': (0.27, 0.33, 0.34), 'h': (-0.27, 0.33, 0.34)},
                   [('a', 'b', 'f', 'e'), ('b', 'c', 'g', 'f'), ('c', 'd', 'h', 'g'), ('d', 'a', 'e', 'h'), ('e', 'f', 'g', 'h')], crate_wood, 'timber', bevel=0.006, rough=0.003, name='ammunition chest')
    chest[0].tall += put_all(beam(0.48, 0.60, 0.004, black, rough=0, bevel=0.001)[0].tall, T((0, 0, 0.338)))
    for x in (-0.16, 0.0, 0.16):
        for y in (-0.22, -0.075, 0.075, 0.22): chest[0].tall += put_all(turned([(0.0, 0.0), (0.012, 0.002), (0.014, 0.0), (0.046, 0.0), (0.050, 0.004), (0.050, 0.02), (0.0, 0.02)], brass, far=False, bevel=0)[0].tall, T((x, y, 0.363)) @ R(180, 'X'))
    for y in (-0.332, 0.332): chest[0].tall += put_all(handle((-0.08, y, 0.25), (0.08, y, 0.25), (0, 1 if y > 0 else -1, -0.6), hemp, 0.012, 0.05)[0].tall, Matrix.Identity(4))
    chest[0].tall += [strap([(x, s * 0.333, 0.04), (x, s * 0.333, 0.33)], [(0, s, 0)] * 2, 0.04, 0.004, iron) for x in (-0.20, 0.20) for s in (-1, 1)]
    w.add('stores', chest, basket)
    lid = sheet([(-0.285, 0.0), (0.285, 0.0), (0.285, 0.70), (-0.285, 0.70)], 0.022, crate_wood, 'timber', name='lid', bevel=0.004, rough=0.002)
    w.add('stores', lid, T((1.62, 2.38, 0.01)) @ R(38, 'Z') @ Matrix.Diagonal((0.86, 0.86, 0.86, 1)))
    empty = round_(False)
    lay = lambda x, y, a, z=0.045, tip=86: T((x, y, z)) @ R(a, 'Z') @ R(tip, 'X')
    spots = [lay(-0.62, 1.84, 20), lay(-0.78, 1.74, 75), lay(-0.70, 2.06, -40), lay(-0.98, 1.94, 130), lay(-0.74, 1.88, 100, 0.125, 80), lay(-0.52, 2.20, 160)]
    w.add('stores', empty, spots[0], copies=[(m @ spots[0].inverted(), 'stores') for m in spots[1:]])
    from cannon import loop
    for s, bone in ((1, 'ropeL'), (-1, 'ropeR')):
        a, b = Vector((s * 0.62, -0.06, WHEEL)), Vector((s * 0.52, -2.56, 1.45))
        off = Vector((0, AWAY, -DEEP))
        line = [a, a.lerp(b, 0.5) - Vector((0, 0, 0.06)), b]
        w.add(bone, cord([tuple(p + off) for p in line], 0.016, hemp, 'hemp', 4, name='drag rope', low_step=0.35, far=False))
        w.add(bone, [loop(tuple(b + off), 0.20, 0.27, leather)])


MODEL = 'Artillery'
from fieldgun_crew import CREW, TOUCH, PICTURE, SKIN, FAR_MAN, clips, crew_of


def crew(k): return crew_of('any', k)
