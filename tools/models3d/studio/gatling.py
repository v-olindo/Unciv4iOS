"""
Gatling Gun: Colt's long ten-barrelled gun of 1874 on its field carriage. Ten barrels round a shaft, open to view, in a light black frame; a bronze casing at the breech, a tall case of forty cartridges on top, a crank at
the right; all of it in an iron fork on the axle of a small gun carriage. Sheet: docs/ios-port/units/refs/Gatling-Gun.md, measured in the photograph of the one at Fort Laramie.
"""
import math
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import finish as F
from hard import *
from tank import put_all

MODEL, SCALE, MAN, AHEAD = 'Gatling Gun', 0.460, 0.540, 0.45
WHEEL, GAUGE = 0.686, 0.785
AXIS = 1.08                                   # of the barrels, above the ground
TRUNNION = Vector((0, 0.12, AXIS))
ROUND = 0.075                                 # of the circle the barrels stand on
HOPPER = Vector((0, 0.345, AXIS + 0.13))
CASE_FOOT, CASE = Vector((0, 0.345, 1.325)), 0.585   # where a case stands in the hopper, and how long it is
CRANK, ARM = Vector((-0.15, 0.50, 1.11)), 0.19
TAIL = (Vector((0, 0.05, 0.80)), Vector((0, 2.02, 0.15)))
CHEST = Vector((1.12, 1.66, 0))               # with the next cases, on the ground at the left
BONES = {'frame': (None, (0, 0, WHEEL)), 'gun': ('frame', tuple(TRUNNION)), 'tube': ('gun', (0, 0, AXIS)), 'crank': ('gun', tuple(CRANK)), 'case': (None, tuple(CASE_FOOT)),
         'axleL': ('frame', (GAUGE, 0, WHEEL)), 'axleR': ('frame', (-GAUGE, 0, WHEEL)), 'stores': (None, (0, 1.2, 0)), 'ropeL': (None, (0.5, 1.4, -5.2)), 'ropeR': (None, (-0.5, 1.4, -5.2))}


def build(w):
    paint = F.paint('olive paint', (0.150, 0.146, 0.084), rough=0.66, under=(0.17, 0.10, 0.05), bare=(0.22, 0.14, 0.075), chips=0.55, dust=0.28, mud=0.8, height=0.8, cast=0.0012)
    black, blued = F.iron('black iron', (0.026, 0.025, 0.026), rust=0.18, mud=0.3), F.iron('blued steel', (0.030, 0.032, 0.038), rough=0.34, rust=0.04, mud=0.0)
    tyre, dark = F.iron('tyre', (0.085, 0.080, 0.074), rust=0.35), F.flat('black', (0.005, 0.005, 0.005))
    gold, brass = F.bronze('gun bronze', (0.70, 0.470, 0.205), patina=(0.50, 0.325, 0.135), green=0.0, rough=0.22), F.bronze('cartridge brass', (0.66, 0.46, 0.18), patina=(0.42, 0.28, 0.10), green=0.0, rough=0.28)
    lead, tin, leather = F.flat('lead', (0.13, 0.13, 0.135), 0.5), F.iron('case steel', (0.075, 0.073, 0.072), rough=0.42, rust=0.08, mud=0), F.canvas('black leather', (0.030, 0.026, 0.024), stains=0.3)
    roll_cloth, crate, hemp = F.canvas('tool roll', (0.120, 0.112, 0.068)), F.timber('chest', (0.175, 0.120, 0.064), grey=0.25, mud=0.5), F.rope('hemp', (0.36, 0.265, 0.150))
    fore = along((0, 0, AXIS), (0, -1, AXIS))     # z along the barrels, 0 over the axle

    # --- What turns: ten barrels in their plates, and the knob at the front end of the shaft
    barrels = []
    for i in range(10):
        a = 2 * math.pi * i / 10
        one = turned([(0.0135, -0.20), (0.0135, 0.10), (0.0120, 0.52), (0.0062, 0.52), (0.0060, 0.47)], blued, 'forged', 5, far=False, name='barrel', bevel=0.0012)
        one[0].tall += put_all(turned([(0.0064, 0.485), (0.0, 0.485)], dark, far=False, bevel=0)[0].tall, Matrix.Identity(4))
        barrels += put(one, T((math.cos(a) * ROUND, math.sin(a) * ROUND, 0)))
    w.add('tube', barrels, fore)
    shaft = turned([(0.014, -0.25), (0.014, 0.53), (0.014, 0.555), (0.0, 0.556)], black, 'forged', 5, far=False, name='shaft')
    knob = turned([(0.0, 0.555), (0.026, 0.558), (0.033, 0.572), (0.033, 0.592), (0.024, 0.606), (0.0, 0.610)], gold, 'bronze', 9, far=False, name='knob')
    plate = turned([(0.030, 0.405), (0.108, 0.405), (0.112, 0.410), (0.112, 0.424), (0.108, 0.430), (0.030, 0.430)], gold, 'bronze', 13, 7, name='barrel ring', tolerance=0.003)
    back = turned([(0.02, -0.235), (0.098, -0.235), (0.098, -0.215), (0.02, -0.215)], blued, 'forged', 11, far=False, name='rear plate')
    w.add('tube', shaft + knob + plate + back, fore)
    far = mesh(_disc(ROUND + 0.013, 6, -0.20, 0.52), 'bundle far', sharp=40)  # from afar the ten are one
    barrels[0].far = far

    # --- What they turn in: two bars, the front plate, the casing with its rim and its cover
    for s in (1, -1): w.add('gun', beam(0.012, 0.062, 1.10, black, 'forged', name='side bar', bevel=0.003, rough=0), along((s * 0.122, -0.545, 1.035), (s * 0.122, 0.555, 1.035), (0, 0, 1)))
    front = slab([(-0.045, -0.128), (-0.045, 0.128), (0.000, 0.128), (0.020, 0.060), (0.046, 0.034), (0.052, 0.0), (0.046, -0.034), (0.020, -0.060), (0.000, -0.128)], 0.014, black, 'forged', bevel=0.003, rough=0, name='front plate', far=None)
    w.add('gun', front, T((0, -0.545, AXIS)))
    casing = turned([(0.108, -0.290), (0.130, -0.290), (0.134, -0.298), (0.134, -0.325), (0.126, -0.335), (0.126, -0.600), (0.134, -0.606), (0.134, -0.622), (0.110, -0.640), (0.050, -0.648), (0.042, -0.675), (0.0, -0.680)], gold, 'bronze', 15, 8, 0.005, name='casing', bevel=0.002)
    w.add('gun', casing, fore)
    for a in (-38, 38): casing[0].tall += put_all(turned([(0.012, 0.0), (0.012, 0.006), (0.0, 0.007)], black, far=False, bevel=0.001)[0].tall, fore.inverted() @ T((0, 0.47, AXIS)) @ R(a, 'Y') @ T((0, 0, 0.126)))
    plaque = put_all(beam(0.085, 0.045, 0.003, gold, rough=0, bevel=0.0015)[0].tall, fore.inverted() @ T((0, 0.475, AXIS + 0.126)))
    casing[0].tall += plaque
    hopper = loft([(0.0, [(0.0, -0.075), (0.050, -0.070), (0.056, 0.0), (0.050, 0.060), (0.0, 0.064)]), (0.055, [(0.0, -0.052), (0.046, -0.048), (0.050, 0.0), (0.046, 0.046), (0.0, 0.050)]), (0.125, [(0.0, -0.036), (0.042, -0.034), (0.045, 0.0), (0.042, 0.034), (0.0, 0.036)])], gold, 'bronze', smooth=2, low_smooth=0, rough=0.001, creases=((2, 0.9),), name='hopper')
    hopper[0].tall += put_all(beam(0.062, 0.048, 0.004, dark, 'black', rough=0, bevel=0)[0].tall, T((0, 0, 0.1235)))
    w.add('gun', hopper, T((0, HOPPER.y, AXIS + 0.122)))
    for s in (1, -1): w.add('gun', turned([(0.028, 0.0), (0.028, 0.035), (0.0, 0.037)], black, steps=8, far=False, name='trunnion'), T((s * 0.126, TRUNNION.y, TRUNNION.z)) @ R(90 * s, 'Y'))
    sight = slab([(0.0, -0.012), (0.0, 0.012), (0.050, 0.004), (0.050, -0.004)], 0.006, gold, 'bronze', bevel=0.001, rough=0, name='front sight', far=None)
    w.add('gun', sight, T((-0.128, -0.50, 1.066)))
    w.add('gun', slab([(0.0, -0.014), (0.0, 0.014), (0.110, 0.012), (0.110, -0.012)], 0.006, black, 'forged', bevel=0.001, rough=0, name='rear sight', far=None), T((-0.095, 0.60, AXIS + 0.085)))
    # Crank at the right, with its shaft housing
    w.add('gun', turned([(0.034, 0.0), (0.034, 0.030), (0.020, 0.040), (0.0, 0.040)], gold, 'bronze', 9, far=False, name='crank bearing'), T((-0.112, CRANK.y, CRANK.z)) @ R(-90, 'Y'))
    handle = rod([(CRANK.x + 0.02, CRANK.y, CRANK.z), (CRANK.x - 0.012, CRANK.y, CRANK.z), (CRANK.x - 0.016, CRANK.y, CRANK.z - ARM), (CRANK.x - 0.030, CRANK.y, CRANK.z - ARM)], 0.0095, black, 'forged', 5, name='crank')
    handle += put(turned([(0.0095, 0.0), (0.016, 0.006), (0.019, 0.055), (0.016, 0.110), (0.0, 0.114)], crate, 'timber', 7, far=False, name='crank handle'), T((CRANK.x - 0.026, CRANK.y, CRANK.z - ARM)) @ R(-90, 'Y'))
    w.add('crank', handle)

    # --- The case of forty: a steel gutter, the row of cartridges in its slot, a sleeve of bronze above
    def case():
        body = beam(0.050, 0.075, CASE, tin, 'forged', name='cartridge case', bevel=0.003, rough=0)
        for i in range(21):
            z = 0.010 + 0.0154 * i
            body[0].tall += put_all(turned([(0.0062, -0.034), (0.0064, 0.018), (0.0056, 0.024), (0.0, 0.032)], brass, far=False, bevel=0)[0].tall, T((0.0245, 0.004, z)) @ R(90, 'X'))
        body[0].tall += put_all(beam(0.004, 0.056, 0.325, dark, 'black', rough=0, bevel=0)[0].tall, T((0.0236, 0, 0.005)))
        body += put(beam(0.060, 0.085, 0.255, gold, 'bronze', name='case sleeve', bevel=0.004, rough=0, far=None), T((0, 0, CASE - 0.250)))
        return body
    w.add('case', case(), T(CASE_FOOT))

    # --- Fork on its turntable, elevating screw, the seat, the roll of tools
    fork = slab([(-0.17, -0.165), (-0.21, -0.10), (-0.22, 0.0), (-0.21, 0.10), (-0.17, 0.165), (0.03, 0.172), (0.035, 0.132), (-0.13, 0.120), (-0.155, 0.06), (-0.16, 0.0), (-0.155, -0.06), (-0.13, -0.120), (0.035, -0.132), (0.03, -0.172)], 0.062, black, 'forged', bevel=0.010, rough=0.001, name='fork')
    w.add('frame', fork, T(TRUNNION))
    table = turned([(0.0, 0.0), (0.155, 0.0), (0.155, 0.026), (0.140, 0.032), (0.140, 0.045), (0.060, 0.052), (0.050, 0.085), (0.0, 0.085)], black, steps=13, far_steps=7, name='turntable', tolerance=0.006)
    table[0].tall += heads([(math.cos(a) * 0.147, math.sin(a) * 0.147, 0.026) for a in (2 * math.pi * k / 8 for k in range(8))], (0, 0, 1), 0.020, black, 'hex')
    w.add('frame', table, T((0, TRUNNION.y, 0.800)))
    screw = turned([(0.0, 0.0), (0.013, 0.0), (0.013, 0.25), (0.0, 0.25)], black, steps=6, far=False, name='elevating screw')
    spring = [(math.cos(a) * 0.021, math.sin(a) * 0.021, 0.10 + 0.0068 * a) for a in (0.5 * k for k in range(38))]
    screw[0].tall += rod(spring, 0.0035, black, far=False)[0].tall
    w.add('frame', screw, T((-0.05, 0.27, 0.80)))
    hand = turned([(0.050, -0.005), (0.056, 0.0), (0.050, 0.005), (0.044, 0.0)], gold, 'bronze', 11, closed=True, far=False, name='hand wheel')
    for a in (0, 60, 120): hand[0].tall += put_all(beam(0.008, 0.005, 0.096, gold, rough=0, bevel=0.001)[0].tall, R(a, 'Z') @ T((0, 0.048, 0)) @ R(90, 'X'))
    w.add('frame', hand, T((-0.05, 0.27, 0.845)))
    seat = beam(0.13, 0.030, 0.40, leather, 'canvas', name='seat', bevel=0.010, rough=0.002)
    w.add('frame', seat, along((-0.305, 0.11, 0.868), (-0.305, 0.51, 0.868), (0, 0, 1)))
    w.add('frame', rod([(-0.305, 0.18, 0.855), (-0.305, 0.20, 0.775), (-0.17, 0.20, 0.755)], 0.012, black, 'forged', 4, far=False, name='seat bracket'), copies=[(T((0, 0.25, -0.03)), 'frame')])
    roll = turned([(0.0, -0.19), (0.046, -0.19), (0.050, -0.18), (0.050, 0.18), (0.046, 0.19), (0.0, 0.19)], roll_cloth, 'canvas', 8, far=False, name='tool roll', rough=0.003)
    for z in (-0.15, 0.15): roll[0].tall += put_all(turned([(0.0505, -0.030), (0.0525, -0.028), (0.0525, 0.028), (0.0505, 0.030)], leather, far=False, bevel=0)[0].tall, T((0, 0, z)))
    w.add('frame', roll, T((0, -0.115, 0.825)) @ R(90, 'Y'))

    # --- Carriage: a wooden body round the axle, a trail of two cheeks that become one beam, light wheels of sixteen spokes
    body = beam(0.125, 0.115, 1.25, paint, name='axle body', bevel=0.008, rough=0.002)
    body[0].tall += heads([(x, -0.063, z) for x, z in ((-0.02, 0.10), (-0.02, 0.45), (-0.02, 0.80), (-0.02, 1.15))], (0, -1, 0), 0.030, black, 'dome')
    w.add('frame', body, along((-0.625, 0, 0.740), (0.625, 0, 0.740), (0, 0, 1)) @ R(90, 'Z'))
    w.add('frame', turned([(0.0, -0.64), (0.028, -0.64), (0.028, 0.64), (0.0, 0.64)], black, steps=6, far=False, name='axle'), T((0, 0, WHEEL)) @ R(90, 'Y'))
    for s in (1, -1):
        cheek = slab([(0.0, 0.055), (0.62, 0.050), (1.05, 0.045), (1.05, -0.050), (0.60, -0.065), (0.0, -0.065)], 0.055, paint, bevel=0.006, rough=0.002, name='cheek')
        a, b = Vector((s * 0.165, 0.02, 0.79)), Vector((s * 0.060, 1.10, 0.455))
        w.add('frame', cheek, along(a, b, (1, 0, 0)))
    pole = beam(0.130, 0.110, 1.11, paint, name='trail', bevel=0.014, rough=0.002, taper=0.86)
    w.add('frame', pole, along((0, 0.96, 0.505), TAIL[1], (0, 0, 1)))
    shoe = slab([(-0.06, 0.05), (0.16, 0.05), (0.21, 0.0), (0.16, -0.05), (-0.06, -0.05)], 0.115, black, 'forged', bevel=0.006, rough=0, name='trail shoe', far=None)
    w.add('frame', shoe, along(TAIL[1] - Vector((0, 0.14, -0.045)), TAIL[1] + Vector((0, 0.10, -0.032)), (1, 0, 0)))
    w.add('frame', rod([(0, 2.06, 0.155), (0, 2.16, 0.150), (0.035, 2.21, 0.148), (0, 2.25, 0.146), (-0.035, 2.21, 0.148), (0, 2.16, 0.150)], 0.013, black, 'forged', 5, far=False, name='lunette', low_step=0.05))
    for s in (1, -1): w.add('frame', rod([(s * 0.02, 1.62, 0.335), (s * 0.19, 1.63, 0.345), (s * 0.20, 1.80, 0.290), (s * 0.03, 1.81, 0.275)], 0.011, black, 'forged', 4, far=False, name='trail handle'))
    wheel = spoked(WHEEL, paint, tyre, 16, nave=0.080, nave_long=0.35, felloe=(0.057, 0.060), tyre=0.012, dish=0.045, spoke=(0.036, 0.030), far_spokes=7, name='wheel')
    w.add('axleL', wheel, T((GAUGE, 0, WHEEL)), copies=[(T((-GAUGE, 0, WHEEL)) @ Matrix.Diagonal((-1, 1, 1, 1)) @ T((GAUGE, 0, WHEEL)).inverted(), 'axleR')])
    for s in (1, -1):  # straps with rings in front, for the drag ropes
        w.add('frame', rod([(s * 0.12, -0.072, 0.70), (s * 0.12, -0.085, 0.655), (s * 0.085, -0.087, 0.625), (s * 0.12, -0.088, 0.595), (s * 0.155, -0.087, 0.625), (s * 0.12, -0.085, 0.655)], 0.0075, black, 'forged', 4, far=False, name='drag ring', low_step=0.04))
    from cover import chain
    w.add('frame', chain(0.34, black, 0.060, 0.0060, name='drag chain', far=False), T((-0.44, -0.07, 0.690)))
    w.add('frame', rod([(-0.08, -0.20, 0.61), (-0.08, 0.90, 0.60)], 0.022, paint, 'timber', 5, far=False, name='wiper'))

    # --- On the ground: the chest with the next cases, empty cases of brass in the grass
    box = beam(0.62, 0.40, 0.30, crate, name='ammunition chest', bevel=0.008, rough=0.002)
    for z in (0.05, 0.25): box[0].tall.append(hoop(0.62, 0.40, z, 0.030, 0.004, black))
    box[0].tall += put_all(beam(0.56, 0.34, 0.006, dark, 'black', rough=0, bevel=0)[0].tall, T((0, 0, 0.297)))
    w.add('stores', box, T(CHEST))
    for i in range(5): w.add('stores', beam(0.050, 0.075, 0.34, gold, 'bronze', name='case in the chest', bevel=0.004, rough=0, far=None), T(CHEST + Vector((-0.20 + 0.10 * i, 0.02, 0.06))) @ R(3 * (i % 3 - 1), 'Y'))
    w.add('stores', beam(0.40, 0.022, 0.62, crate, name='lid', bevel=0.004, rough=0.002), along(CHEST + Vector((-0.31, 0.275, 0.485)), CHEST + Vector((0.31, 0.275, 0.485)), (0, 1, 0.42)))
    import random
    rnd = random.Random(5)
    heap = []
    for i in range(46):
        x, y = rnd.gauss(0.02, 0.10), rnd.gauss(0.52, 0.11)
        heap += put_all(turned([(0.0077, 0.0), (0.0077, 0.0018), (0.0064, 0.002), (0.0062, 0.053), (0.005, 0.053), (0.005, 0.045)], brass, far=False, bevel=0)[0].tall, T((x, y, 0.012 + 0.020 * math.exp(-((x - 0.02) ** 2 + (y - 0.52) ** 2) / 0.012))) @ R(rnd.uniform(0, 360), 'Z') @ R(rnd.uniform(70, 110), 'X'))
    flat = mesh(_disc(0.20, 9, 0.0, 0.016), 'spent cases', sharp=180)
    flat.matrix_world = T((0.02, 0.52, 0.0))
    w.add('stores', [Bit(flat, heap + [_ground(F)], 'bronze', None)])
    # Drag ropes: loops over the shoulders, made fast at the rings; under the ground until the march
    for s, bone in ((1, 'ropeL'), (-1, 'ropeR')):
        pts = [(s * 0.12, -0.10 + 2.0, 0.63 - 6.0), (s * 0.34, -0.80 + 2.0, 0.84 - 6.0), (s * 0.50, -1.45 + 2.0, 1.16 - 6.0), (s * 0.50, -1.72 + 2.0, 1.33 - 6.0), (s * 0.48, -1.86 + 2.0, 1.16 - 6.0), (s * 0.46, -1.84 + 2.0, 0.86 - 6.0)]
        w.add(bone, cord(pts, 0.012, hemp, name='drag rope', sides=4, low_step=0.22, far=False))


def _disc(r, steps, z0, z1):
    b = bmesh.new()
    rings = [[b.verts.new((math.cos(2 * math.pi * i / steps) * r, math.sin(2 * math.pi * i / steps) * r, z)) for i in range(steps)] for z in (z0, z1)]
    for i in range(steps): b.faces.new((rings[0][i], rings[0][(i + 1) % steps], rings[1][(i + 1) % steps], rings[1][i]))
    b.faces.new(rings[1])
    b.faces.new(list(reversed(rings[0])))
    return b


def _ground(F):
    """Trampled earth under the spent cases"""
    o = mesh(_disc(0.20, 40, -0.01, 0.004), 'earth', F.canvas('earth', (0.085, 0.062, 0.040), stains=0.6), sharp=180)
    o.matrix_world = T((0.02, 0.52, 0.0))
    return o


from gatling_crew import CREW, FIRES, PICTURE, SKIN, FAR_MAN, TOUCH, clips, crew
