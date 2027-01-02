"""
Triplane: the Fokker Dr.I of 1917. Three thick wings without wires, a round cowl before a flat-sided body, a little fourth wing around the axle, a rudder like a comma and no fin. Streaky olive over pale linen, turquoise below.
Sheet: docs/ios-port/units/refs/Triplane.md; measured in three square-on plates of a captured one, November 1918.
"""
import math
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import craft
import finish as F
from hard import *
from tank import BOW, flank, put_all
from aero import *
from aero import _piped

MODEL, SCALE, MAN = 'Triplane', 0.215, 0.228
AXIS = 1.57                       # height of the crankshaft over the wheels' lowest point
UP = HIGH / SCALE - 1.72          # everything is built as if it stood on its wheels, tail up, and lifted at the end
HUB = Vector((0, -1.10, AXIS))
BONES = {'plane': (None, (0, 0.05, 1.72 + UP)), 'prop0': ('plane', (0, HUB.y, AXIS + UP))}
SEAT = (0, 1.05, 0.45)

BODY = Body([(-0.70, 0.49, 2.06, 1.08, 1.57), (-0.46, 0.50, 2.08, 1.13, 1.58, 2, 2.4), (-0.18, 0.47, 2.05, 1.12, 1.64, 2, 3.5), (0.20, 0.45, 2.02, 0.98, 1.72, 2, 8), (0.58, 0.43, 2.00, 0.96, 1.75, 2, 12), (0.83, 0.42, 1.92, 0.95, 1.74, 2, 14),
             (1.07, 0.41, 1.86, 0.95, 1.73, 2, 14), (1.27, 0.39, 1.96, 0.955, 1.73, 2, 14), (1.63, 0.36, 1.87, 0.96, 1.72, 2, 14), (2.32, 0.25, 1.74, 0.99, 1.65, 2, 14), (3.01, 0.14, 1.61, 1.04, 1.56, 2, 14), (3.71, 0.05, 1.50, 1.12, 1.47, 2, 14), (3.91, 0.02, 1.44, 1.13, 1.42, 2, 14)])
TOP = Wing([(0.0, -0.45, 0.30, 2.80), (1.06, -0.45, 0.30, 2.80), (1.20, -0.45, 0.36, 2.80), (1.72, -0.45, 0.56, 2.80), (3.02, -0.45, 0.56, 2.80), (3.13, -0.40, 0.56, 2.80, 0.12, 5), (3.20, -0.28, 0.56, 2.78, 0.06, 5)], thick=0.135, camber=0.035, flat=1, blunt=1.25, at=0.33)
MID = Wing([(0.30, -0.25, 0.24, 1.95, 0.22), (0.50, -0.25, 0.26, 1.95, 0.21), (0.62, -0.25, 0.36, 1.95, 0.18), (0.70, -0.25, 0.56, 1.95, 0.15), (0.80, -0.25, 0.75, 1.95), (2.92, -0.25, 0.75, 1.95), (3.04, -0.20, 0.78, 1.95, 0.12), (3.11, -0.08, 0.80, 1.93, 0.06)], thick=0.135, camber=0.035, flat=1, blunt=1.25, at=0.33)
LOW = Wing([(0.0, -0.05, 0.95, 1.04), (2.67, -0.05, 0.95, 1.04), (2.79, 0.0, 0.98, 1.04, 0.12), (2.86, 0.12, 1.00, 1.02, 0.06)], thick=0.135, camber=0.035, flat=1, blunt=1.25, at=0.33)
for w_ in (TOP, MID, LOW):
    for r_ in w_.rows: r_[5] = 5.0


def build(w):
    olive = doped('streaky olive', (0.088, 0.086, 0.058), (0.215, 0.235, 0.175), along='ring', streak=7.0)
    wings = doped('streaky wings', (0.088, 0.086, 0.058), (0.215, 0.235, 0.175), along='y', streak=7.0, below=(0.140, 0.235, 0.250))
    turquoise = F.paint('turquoise', (0.125, 0.215, 0.225), chips=0.25, dust=0.1, mud=0, streaks=0.3, cast=0)
    cowling = F.paint('cowling', (0.062, 0.074, 0.070), chips=0.5, under=(0.30, 0.30, 0.29), bare=(0.42, 0.42, 0.41), rough=0.42, dust=0.06, mud=0, streaks=0.6, cast=0)
    own = doped('colour of the squadron', (0.80, 0.80, 0.80), (0.95, 0.95, 0.95), along='ring', streak=4.0, dirt=0.25)
    white, black = F.decal('white field', (0.56, 0.54, 0.48)), F.decal('cross black', (0.014, 0.014, 0.014))
    gap, seam = F.flat('gap', (0.012, 0.011, 0.010), 0.8), F.paint('seam', (0.060, 0.058, 0.040), chips=0, mud=0, dust=0.1, cast=0)
    gunmetal, steel, iron = F.iron('gun steel', (0.050, 0.050, 0.054), rust=0.08, mud=0), F.iron('cylinder steel', (0.145, 0.135, 0.125), rust=0.15, rough=0.45, mud=0, beaten=0), F.flat('black', (0.006, 0.006, 0.006))
    wood, leather, rubber_ = F.timber('varnished walnut', (0.285, 0.145, 0.060), grey=0, rough=0.35, hewn=0, dirt=0.25, dust=0.0, mud=0, cracks=0), F.canvas('cockpit leather', (0.105, 0.052, 0.026), dust=0.05), F.rubber('tyre', (0.10, 0.095, 0.085), mud=0)
    linen = doped('wheel cover', (0.125, 0.200, 0.205), (0.160, 0.240, 0.240), along='ring', streak=3)

    # --- The body: cloth over steel tube behind, plywood before; the middle in the colour of the squadron, as they did it
    tub = pit(oval(0, 1.03, 0.285, 0.235, 24), 1.50, 2.30, F.canvas('cockpit dark', (0.055, 0.040, 0.026), dust=0))
    front = BODY.skin(olive, sides='boxed', far_sides='boxed', name='front of the body', rear=1.50, holes=[tub], ends=(True, False))
    band = BODY.skin(own, sides='boxed', far_sides='boxed', name='band', front=1.50, rear=2.02, ends=(False, False), low_rings=[], team=0.15)
    back = BODY.skin(olive, sides='boxed', far_sides='boxed', name='rear of the body', front=2.02, ends=(False, True), low_rings=[3.01, 3.71])
    for bits in (front, band, back):
        y0, y1 = (min(v.co.y for v in bits[0].low.data.vertices), max(v.co.y for v in bits[0].low.data.vertices))
        for s in (1, -1):
            for y in (0.20, 0.62, 1.07, 1.52, 1.95, 2.38, 2.80, 3.25):  # the uprights of the frame, and the longerons
                if y0 + 0.02 < y < y1 - 0.02: bits[0].tall.append(BODY.line([(y, s * 93), (y, s * 152)], olive if bits is not band else own, 0.007))
            for a in (92, 150): bits[0].tall.append(BODY.line([(max(0.0, y0 + 0.01), s * a), (y1 - 0.01, s * a)], olive if bits is not band else own, 0.006))
    for s in (1, -1):
        way = T((s * 0.6, 2.47, 1.37)) @ flank(s)
        back[0].tall += laid([rect(0.80, 0.80, white), *cross(0.70, black, white, rim=0.045)], back[0].tall[0], way, far=1.0)
        front[0].tall.append(BODY.line([(-0.60, s * 120), (-0.18, s * 110), (0.05, s * 98)], seam, 0.006))
        front[0].tall += heads([tuple(BODY.at(-0.64, s * a)) for a in range(8, 170, 14)], (0, 0, 1), 0.014, steel, 'dome')
    w.add('plane', front); w.add('plane', band); w.add('plane', back)
    rim = [Vector((x, y, BODY.over(x, y) + 0.008)) for x, y in oval(0, 1.03, 0.295, 0.245, 26)]
    w.add('plane', rod(rim, 0.026, leather, 'leather', 5, far=False, closed=True, low_step=0.14, name='padded rim'))

    # --- Cowl, cut open below, and behind it the engine, which turns with the propeller
    shell = [(0.275, 0.86), (0.275, 0.990), (0.300, 1.010), (0.380, 1.005), (0.465, 0.965), (0.515, 0.895), (0.530, 0.800), (0.530, 0.680), (0.505, 0.680), (0.505, 0.800), (0.490, 0.870), (0.440, 0.930), (0.380, 0.950)]
    cowl = turned(shell, cowling, 'armour', 20, 9, 0.010, 0.05, closed=True, bevel=0.003, name='cowl')
    for s in (1, -1): cowl[0].tall += put_all([disc(0.055, iron)], T((s * 0.16 * 2.15, 0.11 * 2.15, 1.0085)))
    cowl[0].tall += heads([(math.cos(a) * 0.5305, math.sin(a) * 0.5305, 0.715) for a in (2 * math.pi * k / 20 for k in range(20))], (0, 0, 1), 0.014, steel, 'dome')
    put(cowl, T((0, 0, AXIS)) @ BOW)
    def jaw(fine):
        b = bmesh.new()
        bmesh.ops.create_cube(b, size=1.0)
        o = mesh(b, 'jaw', cowling if fine else None)
        o.matrix_world = T((0, -0.90, AXIS - 0.60)) @ Matrix.Diagonal((1.4, 0.60, 0.62, 1))
        return o
    cut(cowl[0].tall[0], jaw(True)); cut(cowl[0].low, jaw(False))
    w.add('plane', cowl)
    w.add('plane', turned([(0.0, 0.69), (0.49, 0.69), (0.49, 0.70)], iron, 'black', 14, far=False, bevel=0, name='fire wall'), T((0, 0, AXIS)) @ BOW)
    cylinder = turned([(0.052, 0.15), (0.052, 0.20), *[(r, 0.205 + 0.0125 * k + d) for k in range(17) for r, d in ((0.068, 0.0), (0.068, 0.004), (0.055, 0.005), (0.055, 0.012))], (0.060, 0.43), (0.045, 0.455), (0.0, 0.458)], steel, 'forged', 7, far=False, bevel=0, low_profile=[(0.060, 0.15), (0.066, 0.43), (0.040, 0.458), (0.0, 0.460)], name='cylinder')
    cylinder[0].tall += put_all(rod([(0.085, 0, 0.10), (0.088, 0, 0.455), (0.030, 0, 0.480)], 0.009, gunmetal, far=False)[0].tall, Matrix.Identity(4))
    put(cylinder, T((0, -0.82, 0)))
    cylinder[0].around = [R(40 * k, 'Y') for k in range(1, 9)]
    w.add('prop0', cylinder, T((0, 0, AXIS)))
    w.add('prop0', turned([(0.150, 0.72), (0.165, 0.76), (0.165, 0.88), (0.120, 0.93), (0.070, 0.96), (0.060, 1.05), (0.0, 1.05)], steel, 'forged', 10, far=False, name='crankcase'), T((0, 0, AXIS)) @ BOW)
    def chord(u): return 0.095 + 0.125 * math.sin(math.pi * min(1, u * 0.80 + 0.10)) ** 1.2 - 0.14 * max(0, u - 0.86) ** 1.2 * 6.2
    w.add('prop0', propeller(1.31, 2, wood, chord, twist=(52, 14), thick=0.17, root=0.05), T(HUB))
    hub = turned([(0.0, -0.075), (0.085, -0.075), (0.115, -0.060), (0.115, 0.050), (0.085, 0.062), (0.085, 0.070), (0.030, 0.072), (0.030, 0.105), (0.0, 0.107)], wood, 'timber', 12, far=False, name='hub')
    hub[0].tall += turned([(0.084, 0.060), (0.084, 0.071), (0.028, 0.073), (0.028, 0.108), (0.0, 0.110)], steel, far=False)[0].tall + heads([(math.cos(a) * 0.062, math.sin(a) * 0.062, 0.071) for a in (2 * math.pi * k / 8 for k in range(8))], (0, 0, 1), 0.020, steel, 'hex')
    w.add('prop0', hub, T(HUB) @ BOW)

    # --- Wings: cloth over ribs, a saw-toothed edge of plywood under it along the nose
    def covered(wing, name, **more):
        bits = wing.skin(wings, 'armour', ribs=0.33, sag=0.075, scallop=0.022, name=name, closed=(False, True), **more)
        teeth, x, last = [], wing.rows[0][0] + 0.1, wing.rows[-1][0] - 0.16
        while x < last:
            teeth += [(x, 0.20), (x + 0.0825, 0.285)]
            x += 0.165
        bits[0].tall += wing.both(teeth, seam, 0.0035) if len(teeth) > 1 else []
        return bits
    top = covered(TOP, 'upper wing', low_x=[0, 1.06, 1.72, 3.02, 3.20])
    hinge_ = lambda x: (x, (0.215 - TOP.row(x)[1]) / (TOP.row(x)[2] - TOP.row(x)[1]))
    top[0].tall += TOP.both([(1.12, 0.999), hinge_(1.13), hinge_(1.72), hinge_(3.18)], gap, 0.0075)
    top[0].tall += laid([rect(1.12, 0.94, white), *cross(0.86, black, white, rim=0.05)], top[0].tall[0], T((1.95, 0.02, 3.4)), far=1.2)
    w.mirrored('plane', top)
    horn = plate([(3.20, 0.60), (3.205, 0.02), (3.27, -0.02), (3.44, 0.00), (3.56, 0.08), (3.595, 0.20), (3.595, 0.50), (3.55, 0.59), (3.45, 0.625)], 0.045, wings, name='horn')
    w.mirrored('plane', horn, T((0, 0, 2.755)) @ T((0, 0.2, 0)) @ R(-5, 'X') @ T((0, -0.2, 0)))
    w.mirrored('plane', covered(MID, 'middle wing', low_x=[0.30, 0.50, 0.66, 0.80, 2.92, 3.11]))
    low = covered(LOW, 'lower wing')
    low[0].tall += laid(cross(0.80, black, white, rim=0.05), low[0].tall[0], T((2.05, 0.46, 0.4)) @ R(180, 'X'), far=1.2)
    w.mirrored('plane', low)
    # One broad thin strut a side through all three, feet spread; the tubes that carry the upper wing; two wires between them
    for a, b in (((2.50, -0.10, 2.745), (2.50, 0.09, 1.965)), ((2.50, 0.11, 1.875), (2.50, 0.28, 1.06))): w.mirrored('plane', strut(a, b, 0.135, 0.032, turquoise, made_of='armour', far=True, name='strut between the wings'))
    for (x0, y0, z0), (x1, y1, z1) in (((0.43, -0.48, 1.90), (0.75, -0.14, 2.755)), ((0.42, 0.27, 1.90), (0.75, -0.06, 2.755))): w.mirrored('plane', strut((x0, y0, z0), (x1, y1, z1), 0.050, 0.034, turquoise, made_of='armour', name='cabane'))
    w.mirrored('plane', wire((0.43, -0.46, 1.95), (-0.74, -0.12, 2.74), gunmetal))
    w.mirrored('plane', rod([(2.50, 0.20, 0.93), (2.50, 0.55, 0.80), (2.50, 0.85, 0.735), (2.50, 1.07, 0.74)], 0.016, wood, 'timber', 4, far=False, name='skid'))

    # --- Two machine guns before his face
    jacket = turned([(0.020, -0.03), (0.020, 0.0), (0.046, 0.0), (0.046, 0.66), (0.030, 0.67)], gunmetal, 'forged', 8, far=False, name='cooling jacket', bevel=0.002)
    for k in range(6):
        for q in range(5): jacket[0].tall += put_all(beam(0.014, 0.004, 0.075, iron, rough=0, bevel=0)[0].tall, R(60 * k, 'Z') @ T((0, 0.0455, 0.05 + 0.118 * q)))
    breech = beam(0.075, 0.125, 0.46, gunmetal, 'forged', bevel=0.005, rough=0.001, far=None, name='breech')
    breech[0].tall += put_all(beam(0.005, 0.10, 0.20, gunmetal, rough=0, bevel=0.002)[0].tall, T((0.040, 0.0, 0.06))) + heads([(0.039, y, z) for y in (-0.045, 0.045) for z in (0.05, 0.28, 0.40)], (1, 0, 0), 0.014, gunmetal, 'hex') + put_all(rod([(-0.045, -0.03, 0.40), (-0.085, -0.03, 0.40), (-0.095, 0.02, 0.36)], 0.009, gunmetal, far=False)[0].tall, Matrix.Identity(4))
    for s in (1, -1):
        w.add('plane', [b.copy() for b in jacket], along((s * 0.16, 0.27, 2.125), (s * 0.16, -0.42, 2.125)))
        w.add('plane', [b.copy() for b in breech], along((s * 0.16, 0.26, 2.125), (s * 0.16, 0.76, 2.125)))
    w.add('plane', strip([Vector((0, y, z)) for y, z in ((0.33, 2.02), (0.33, 2.17), (0.40, 2.19), (0.47, 2.17))], 0.20, gunmetal, (1, 0, 0), 0.01, 'forged', name='ammunition chute', far=None))

    # --- Tail: no fin, a rudder like a comma, white as it nearly always was
    half = [(0.0, 2.64), (0.22, 2.70), (0.95, 3.46), (1.16, 3.60), (1.27, 3.80), (1.32, 4.02), (1.29, 4.18), (1.18, 4.29), (1.02, 4.30), (0.44, 4.30), (0.32, 4.24), (0.08, 3.96)]
    tail = plate(half + [(-x, y) for x, y in reversed(half[1:])], 0.040, own, ribs=[((0.0, 2.75), (0.0, 3.85)), *(((s * a, b), (s * c, d)) for s in (1, -1) for a, b, c, d in ((0.10, 2.80, 0.52, 3.90), (0.10, 2.80, 0.92, 3.50), (0.52, 3.92, 0.60, 4.28), (0.92, 3.92, 0.96, 4.28)))], name='tailplane', team=0.15,
                 low=[half[i] for i in (1, 2, 4, 5, 7, 9, 11)] + [(-half[i][0], half[i][1]) for i in (11, 9, 7, 5, 4, 2, 1)])
    for s in (1, -1): tail[0].tall += [mesh(_piped([(s * 0.06, 3.905, z), (s * 0.97, 3.905, z), (s * 0.97, 3.50, z)], 0.008, 6), 'gap', gap) for z in (0.010, -0.010)]
    w.add('plane', tail, T((0, 0, 1.475)))
    upright = Matrix((Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0)))).transposed().to_4x4()
    comma = [(3.90, 1.16), (3.99, 1.17), (4.20, 1.18), (4.40, 1.25), (4.54, 1.40), (4.585, 1.60), (4.54, 1.80), (4.40, 1.96), (4.20, 2.03), (4.00, 2.00), (3.85, 1.89), (3.76, 1.74), (3.74, 1.58), (3.80, 1.50), (3.92, 1.46)]
    rudder = plate(comma, 0.045, white, ribs=[((3.94, 1.20), (3.94, 1.96)), ((3.94, 1.55), (4.56, 1.62)), ((3.94, 1.75), (4.46, 1.88)), ((3.94, 1.38), (4.48, 1.33))], name='rudder', low=[comma[i] for i in (0, 2, 3, 5, 7, 8, 10, 12, 14)])
    put(rudder, upright)
    for s in (1, -1): rudder[0].tall += laid(cross(0.58, black, white, rim=0.0), rudder[0].tall, T((s * 0.3, 4.14, 1.62)) @ flank(s), far=0.6)
    w.add('plane', rudder)
    for s in (1, -1):
        w.add('plane', rod([(s * 0.02, 3.86, 1.17), (s * 0.55, 3.75, 1.46)], 0.016, turquoise, 'armour', 4, far=False, name='tail strut'))
        w.add('plane', wire((s * 0.24, 2.60, 1.45), (s * 0.05, 3.92, 1.72), gunmetal, 0.0035))
    w.add('plane', rod([(0, 3.62, 1.16), (0, 3.80, 1.03), (0, 3.96, 0.93)], 0.024, wood, 'timber', 4, far=False, name='tail skid'))

    # --- Undercarriage
    tyre = turned([(0.318, 0.050), (0.345, 0.045), (0.365, 0.022), (0.367, 0.0), (0.365, -0.022), (0.345, -0.045), (0.318, -0.050), (0.300, -0.030), (0.300, 0.030)], rubber_, 'rubber', 18, 9, 0.006, 0.03, closed=True, name='tyre')
    cover = turned([(0.0, 0.125), (0.030, 0.125), (0.036, 0.095), (0.055, 0.088), (0.308, 0.038), (0.308, -0.038), (0.055, -0.060), (0.0, -0.062)], linen, 'armour', 18, far=False, name='wheel cover')
    cover[0].tall += [mesh(_piped([(math.cos(a) * 0.06, math.sin(a) * 0.06, 0.086), (math.cos(a + 0.2) * 0.30, math.sin(a + 0.2) * 0.30, 0.040)], 0.0022, 5), 'spoke', linen) for a in (2 * math.pi * k / 18 for k in range(18))]
    axle = T((0.83, -0.37, 0.37)) @ R(90, 'Y')
    w.mirrored('plane', tyre, axle); w.mirrored('plane', cover, axle)
    foil = Wing([(0.0, -0.66, -0.02, 0.37), (0.70, -0.66, -0.02, 0.37), (0.75, -0.60, -0.06, 0.37, 0.10)], thick=0.16, camber=0.03)
    w.mirrored('plane', foil.skin(turquoise, name='axle wing', closed=(False, True), low_x=[0, 0.75], fine=16))
    for (y0, x0) in ((-0.55, 0.44), (-0.03, 0.43)): w.mirrored('plane', strut((x0, y0, 1.16), (0.74, -0.37 + 0.04 * (1 if y0 > -0.3 else -1), 0.39), 0.075, 0.036, turquoise, made_of='armour', far=True, name='leg'))
    w.mirrored('plane', wire((0.43, -0.53, 1.14), (-0.72, -0.40, 0.42), gunmetal))
    lifted(w, UP)


# --- Its pilot

TOUCH = {('plane', 'trunk'): 'he sits in the cockpit', ('plane', 'hips'): 'he sits in the cockpit'}
CREW, RIDE = 1, {0: ('plane', (SEAT[0], SEAT[1], SEAT[2] + UP))}
PICTURE = ((1024, 768), [(0, 0, 768), (768, 0, 256)])
SKIN, FAR_MAN = 1500, 300


def crew(k):
    from crews import aviator
    return aviator('1917')


def clips(stage):
    from stage import Free, Pose
    def rest(head=(0, 0, 0), lean=(4, 0, 0), sink=0.02): return Pose(at=(0, 0, 0), trunk=lean, look=head, sink=sink, R=Free((-0.10, 1.13, 0.30), (-0.5, -0.5, -0.4), (0, 0, 0)), L=Free((0.16, 1.12, 0.28), (0.5, -0.5, -0.4), (0, 0, 0)))
    still = rest()
    stage.stand(still)
    def pilot(clip, seconds):
        if clip == 'idle': return [[(0, still), (0.8, rest((-4, 42, 0), (4, 10, 0))), (1.5, rest((-8, 50, 4), (4, 12, 0))), (2.3, rest((4, -30, 0), (6, -8, 0))), (2.9, rest((8, -36, 0), (6, -8, 0))), (seconds, still)]]
        if clip == 'walk': return [[(0, still), (seconds, still)]]
        if clip == 'attack': return [[(0, still), (0.2, rest((-10, 0, 0), (13, 0, 0))), (0.6, rest((-8, 0, 0), (13, 0, 0))), (seconds, still)]]
        if clip == 'hit': return [[(0, still), (0.12, rest((20, 10, 8), (12, 4, 8))), (seconds, still)]]
        return [[(0, still), (0.15, rest((-20, 0, 10), (-6, 0, 6))), (0.5, rest((34, 8, 14), (22, 4, 12), 0.05)), (seconds, rest((36, 8, 16), (26, 4, 14), 0.06))]]
    fly(stage, ['prop0'], dive=18, pilot=pilot)
