"""
Ballista, for Rome: the cart ballista of Trajan's Column (AD 113), which shoots bolts with two stiff arms in two upright skeins of sinew. Bronze cases keep the rain off the skeins, an iron strut with an arch in
the middle holds them apart, so that whoever aims looks through under it. Iron and measures after the finds of Orsova, the cart after the column and a wheel from Newstead. Sheet: docs/ios-port/units/refs/Ballista.md.
Three ballistarii: two at the crosses of the windlass, of whom one aims and looses, the third brings the bolts.
"""
import math
import bpy  # before bmesh, which it brings along
from mathutils import Matrix, Vector
import finish as F
from hard import *
from onager import put_tall, spun, tube_of

MODEL, SCALE, MAN, AHEAD = 'Ballista', 0.475, 0.560, 0.30
WHEEL, TRACK = 0.52, 1.47
PIVOT = Vector((0, -0.30, 1.38))      # of the stock on its post
SPRING = Vector((0.725, -0.45, 1.46)) # where the left arm turns
REACH = 0.50                          # of an arm from there to its tip
OPEN, DRAWN = 5.0, 55.0               # degrees an arm points to the rear, let go and drawn
WINCH = Vector((0, 1.10, 1.455))
CROSS, GRIP = 0.150, 0.300            # of the spokes of the windlass: how far out, and how far from the middle the hands are


def tip(a): return SPRING + Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0)) * REACH


HALF = tip(OPEN).x                    # half of the string, which is straight when the arms are open


def nock(a):
    """How far to the rear the middle of the string is when the arms are at [a]"""
    t = tip(a)
    return t.y + math.sqrt(max(0, HALF ** 2 - t.x ** 2))


NOCK = Vector((0, nock(DRAWN), 1.535))
DRAW = nock(DRAWN) - nock(OPEN)
BOLT = 0.60
THONG = Vector((-0.215, 0.99, 1.40))  # the end of the leather thong that trips the claw, where a hand has it
AWAY, DEEP = 1.5, 6.0                 # where a prop is that nobody needs
BONES = {'frame': (None, (0, 0, WHEEL)), 'axle': ('frame', (0, 0, WHEEL)), 'stock': ('frame', tuple(PIVOT)), 'slider': ('stock', (0, NOCK.y, 1.53)), 'claw': ('slider', (0, NOCK.y + 0.07, 1.575)), 'nock': ('stock', tuple(NOCK)),
         'limbL': ('stock', tuple(SPRING)), 'limbR': ('stock', (-SPRING.x, SPRING.y, SPRING.z)), 'winch': ('stock', tuple(WINCH)), 'shot': (None, tuple(NOCK + Vector((0, -BOLT / 2, 0.012)))), 'line': (None, tuple(THONG)),
         'prop': (None, (0, -2.05, 0)), 'stores': (None, (-1.47, 0.98, 0))}


def build(w):
    ash, box_wood = F.timber('oiled ash', (0.300, 0.165, 0.075), grey=0.10, hewn=0.002, mud=0.2), F.timber('boards', (0.190, 0.088, 0.045), grey=0.30, mud=0.6)
    pale, dark = F.timber('bare ash', (0.430, 0.320, 0.200), grey=0.10, hewn=0.0015, mud=0.1), F.timber('willow', (0.170, 0.100, 0.050), grey=0.38, mud=0.9)
    bronze, iron = F.bronze('case bronze', (0.42, 0.265, 0.100), patina=(0.19, 0.125, 0.055), green=0.10, rough=0.30), F.iron('forged iron', (0.052, 0.045, 0.040), rust=0.30)
    steel, sinew, hemp = F.iron('bright iron', (0.170, 0.160, 0.150), rust=0.10), F.rope('sinew', (0.38, 0.235, 0.105)), F.rope('hemp', (0.40, 0.310, 0.190))
    leather, bowstring = F.canvas('thong leather', (0.150, 0.075, 0.036), stains=0.4), F.rope('string', (0.33, 0.25, 0.15))
    along_x = along((0, 0, 0), (1, 0, 0), (0, 0, 1))

    # --- The two springs. Bronze all around but for the gap in which the arm swings; the skein is seen in there
    def spring(s):
        at = Vector((s * SPRING.x, SPRING.y, 0))
        lower = turned([(0.092, 1.285), (0.100, 1.283), (0.104, 1.292), (0.1005, 1.302), (0.100, 1.405), (0.104, 1.411), (0.104, 1.421), (0.094, 1.423), (0.092, 1.415)], bronze, 'bronze', 14, 8, 0.004, 0.02, name='lower case', bevel=0.002)
        upper = turned([(0.092, 1.505), (0.094, 1.497), (0.104, 1.499), (0.104, 1.509), (0.100, 1.515), (0.100, 1.605), (0.106, 1.612), (0.106, 1.640), (0.099, 1.647), (0.092, 1.690), (0.070, 1.745), (0.040, 1.782), (0.016, 1.792), (0.0, 1.793)], bronze, 'bronze', 14, 8, 0.004, 0.02, name='upper case', bevel=0.002)
        for case, rows in ((lower, (1.315, 1.392)), (upper, (1.530, 1.592))):  # a seam with straps and rivets down one side
            for z in rows: case[0].tall += heads([(math.cos(a) * 0.1005, math.sin(a) * 0.1005, z) for a in (math.radians(d) for d in range(0, 360, 30))], (0, 0, 1), 0.010, iron, 'dome', high=0.3)
        put(lower, T(at)); put(upper, T(at))
        w.add('stock', lower); w.add('stock', upper)
        # The frame within: two bars, rings below and above, the washer with its bar below
        for a in (-62, 118) if s > 0 else (-118, 62):
            d = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0)) * 0.082
            w.add('stock', beam(0.040, 0.014, 0.10, iron, 'forged', name='frame bar', bevel=0.002, rough=0, far=None), T(at + d + Vector((0, 0, 1.41))) @ R(a + 90, 'Z'))
        cover = [(math.cos(math.radians(a)) * 0.0985, math.sin(math.radians(a)) * 0.0985) for a in (range(150, 271, 15) if s > 0 else range(270, 391, 15))]
        w.add('stock', strip([Vector((x, y, 1.460)) + at for x, y in cover], 0.084, bronze, (0, 0, 1), 0.004, 'bronze', name='case side', far=None))
        cords = []
        for k in range(9):
            a = 2 * math.pi * k / 9
            cords += cord([tuple(at + Vector((math.cos(a + t * 0.9) * 0.036, math.sin(a + t * 0.9) * 0.036, 1.40 + 0.13 * t))) for t in (0, 0.25, 0.5, 0.75, 1)], 0.014, sinew, far=False)[0].tall
        w.add('stock', [Bit(mesh(tube_of([at + Vector((0, 0, 1.40)), at + Vector((0, 0, 1.53))], 0.049, 8), 'skein', sharp=180), cords, 'hemp', None)])
        washer = turned([(0.030, 1.285), (0.062, 1.283), (0.068, 1.262), (0.060, 1.240), (0.046, 1.238), (0.0, 1.250)], bronze, 'bronze', 10, far=False, name='washer', bevel=0.002)
        washer[0].tall += put_tall(beam(0.020, 0.032, 0.12, iron, rough=0, bevel=0.003)[0].tall, T((0, 0, 1.235)) @ R(90, 'Y') @ T((0, 0, -0.06)))
        w.add('stock', washer, T(at))
    for s in (1, -1): spring(s)

    # Strut with its arch, forked at the ends; the ladder below; plates that hold it to the stock
    Y = SPRING.y - 0.01
    arch = [(-0.60, Y, 1.575), (-0.40, Y - 0.02, 1.575), (-0.205, Y - 0.03, 1.575), (-0.170, Y - 0.03, 1.605), (-0.150, Y - 0.03, 1.675), (-0.085, Y - 0.03, 1.732), (0.0, Y - 0.03, 1.748), (0.085, Y - 0.03, 1.732), (0.150, Y - 0.03, 1.675), (0.170, Y - 0.03, 1.605), (0.205, Y - 0.03, 1.575), (0.40, Y - 0.02, 1.575), (0.60, Y, 1.575)]
    w.add('stock', rod(arch, 0.0165, iron, 'forged', 5, 4, name='strut', low_step=0.075))
    for s in (1, -1):
        for d in (-1, 1): w.add('stock', rod([(s * 0.585, Y, 1.575), (s * 0.640, Y + d * 0.055, 1.575), (s * 0.700, Y + 0.01 + d * 0.101, 1.575), (s * 0.740, Y + 0.01 + d * 0.103, 1.575)], 0.012, iron, 'forged', 4, far=False, name='fork', low_step=0.07))
    for z in (1.290, 1.368):
        bar = beam(0.085, 0.034, 1.29, ash, name='ladder beam', bevel=0.005, rough=0.002)
        bar[0].tall += heads([(0.0, -0.018, q) for q in (0.05, 0.12, 0.56, 0.73, 1.17, 1.24)], (0, -1, 0), 0.016, iron, 'dome')
        w.add('stock', bar, T((-0.645, SPRING.y, z)) @ R(90, 'Y') @ R(90, 'Z'))
    for x in (-0.46, -0.26, 0.26, 0.46): w.add('stock', beam(0.030, 0.050, 0.05, ash, name='ladder rung', bevel=0.003, rough=0.001, far=None), T((x, SPRING.y, 1.304)))
    for s in (1, -1):
        plate = beam(0.012, 0.16, 0.20, iron, 'forged', name='side plate', bevel=0.003, rough=0, far=None)
        plate[0].tall += heads([(0.007, y, z) for y in (-0.055, 0.055) for z in (0.03, 0.10, 0.17)], (1, 0, 0), 0.020, iron, 'dome')
        w.add('stock', plate, T((s * 0.067, SPRING.y, 1.285)) @ (Matrix.Identity(4) if s > 0 else R(180, 'Z')))

    # --- Arms of ash, bound and shod
    def arm(s):
        bits = beam(0.055, 0.046, REACH + 0.045, pale, name='arm', taper=0.68, bevel=0.007, rough=0.001)
        bits[0].tall += [hoop(0.051, 0.043, 0.20, 0.022, 0.004, iron), hoop(0.046, 0.039, 0.33, 0.022, 0.004, iron)]
        shoe = beam(0.043, 0.036, 0.105, iron, 'forged', name='arm shoe', bevel=0.005, rough=0, far=None)
        shoe[0].tall += put_tall(turned([(0.0, -0.006), (0.010, -0.006), (0.012, 0.030), (0.0, 0.034)], iron, far=False)[0].tall, T((0, 0.016, 0.075)) @ R(-90, 'X'))
        way = Vector((s * math.cos(math.radians(DRAWN)), math.sin(math.radians(DRAWN)), 0))
        at = along(Vector((s * SPRING.x, SPRING.y, SPRING.z)) - way * 0.030, Vector((s * SPRING.x, SPRING.y, SPRING.z)) + way, (0, 0, 1))
        w.add('limbL' if s > 0 else 'limbR', bits, at)
        w.add('limbL' if s > 0 else 'limbR', shoe, at @ T((0, 0, REACH - 0.065)))
    for s in (1, -1): arm(s)
    for s in (1, -1):
        t = tip(DRAWN)
        a, b = Vector((s * (t.x - 0.012), t.y + 0.012, 1.475)), NOCK.copy()
        def taut(p, a=a, b=b, bone='limbL' if s > 0 else 'limbR'):
            u = min(1, max(0, (p - a).dot(b - a) / (b - a).length_squared))
            return {'nock': u, bone: 1 - u}
        w.add('nock', cord([tuple(a), tuple(a.lerp(b, 0.5)), tuple(b)], 0.0085, bowstring, name='string', sides=4, low_step=0.35), weights=taut)

    # --- Stock with its slider, the claw that holds the string, the windlass in its pocket
    case = beam(0.120, 0.140, 1.80, ash, name='stock', bevel=0.007, rough=0.0015, seed=5)
    black = F.flat('groove', (0.02, 0.012, 0.008))
    case[0].tall += [hoop(0.120, 0.140, 1.76, 0.030, 0.005, iron), hoop(0.120, 0.140, 1.53, 0.026, 0.005, iron)]
    w.add('stock', case, along((0, -0.60, 1.460), (0, 1.20, 1.460), (0, 0, 1)))
    w.add('stock', beam(0.078, 0.150, 0.004, black, 'black', name='pocket', bevel=0.001, rough=0, far=None), T((0, WINCH.y, 1.5285)))
    slide = beam(0.066, 0.042, 1.10, pale, name='slider', bevel=0.004, rough=0.001)
    slide[0].tall += put_tall(beam(0.026, 0.008, 1.00, black, rough=0, bevel=0.003)[0].tall, T((0, 0.0195, 0.0)))
    w.add('slider', slide, along((0, NOCK.y - 0.98, 1.548), (0, NOCK.y + 0.12, 1.548), (0, 0, 1)))
    w.add('slider', beam(0.190, 0.045, 0.012, steel, 'gunmetal', name='trigger plate', bevel=0.003, rough=0, far=None), T((0, NOCK.y + 0.085, 1.571)))
    for s in (1, -1): w.add('slider', beam(0.012, 0.030, 0.040, steel, 'gunmetal', name='trigger ear', bevel=0.003, rough=0, far=None), T((s * 0.027, NOCK.y + 0.055, 1.570)))
    claw = strip([(0, NOCK.y - 0.018, 1.545), (0, NOCK.y - 0.016, 1.575), (0, NOCK.y + 0.010, 1.592), (0, NOCK.y + 0.07, 1.594), (0, NOCK.y + 0.150, 1.590)], 0.040, steel, thick=0.011, made_of='gunmetal', name='claw', far=None)
    w.add('claw', claw)
    roller = turned([(0.0, -CROSS - 0.02), (0.018, -CROSS - 0.02), (0.018, -0.062), (0.044, -0.060), (0.044, 0.060), (0.018, 0.062), (0.018, CROSS + 0.02), (0.0, CROSS + 0.02)], iron, 'forged', 9, far=False, name='windlass')
    turns = [(math.cos(a) * 0.050, math.sin(a) * 0.050, -0.045 + 0.09 * a / (2 * math.pi * 5)) for a in (2 * math.pi * 5 * k / 70 for k in range(71))]
    roller[0].tall += cord(turns, 0.009, hemp, far=False)[0].tall
    w.add('winch', roller, along(WINCH, WINCH + Vector((1, 0, 0))))
    spoke = turned([(0.0, -GRIP - 0.045), (0.012, -GRIP - 0.045), (0.015, -GRIP + 0.10), (0.019, -0.06), (0.019, 0.06), (0.015, GRIP - 0.10), (0.012, GRIP + 0.045), (0.0, GRIP + 0.045)], ash, 'timber', 6, 4, 0.002, 0.02, name='spoke')
    places = [(T(Vector((s * CROSS, 0, 0)) - Vector((CROSS, 0, 0))) @ T(WINCH) @ R(90 * k, 'X') @ T(-WINCH), 'winch') for s in (1, -1) for k in (0, 1) if (s, k) != (1, 0)]
    w.add('winch', spoke, T(WINCH + Vector((CROSS, 0, 0))) @ R(45, 'X'), copies=places)
    cog = mesh(spun([(0.050, 0.0), (0.050, 0.012), (0.0, 0.013)], 10), 'ratchet')
    teeth = [((0.056 if k % 2 else 0.042) * math.cos(math.pi * k / 9), (0.056 if k % 2 else 0.042) * math.sin(math.pi * k / 9)) for k in range(18)]
    from onager import prism
    w.add('winch', [Bit(cog, [mesh(prism(teeth, 0.012), 'ratchet high', iron)], 'forged', None)], along(WINCH + Vector((-0.066, 0, 0)), WINCH + Vector((-1, 0, 0))))
    w.add('stock', beam(0.016, 0.020, 0.085, iron, 'forged', name='pawl', taper=0.6, bevel=0.003, rough=0, far=None), along((-0.072, WINCH.y - 0.12, WINCH.z + 0.055), (-0.072, WINCH.y - 0.04, WINCH.z + 0.035)))
    a0, a1 = Vector((0, NOCK.y + 0.12, 1.552)), WINCH + Vector((0, -0.01, 0.052))
    def hauls(p, a=a0, b=a1):
        u = min(1, max(0, (p - b).dot(a - b) / (a - b).length_squared))
        return {'slider': u, 'stock': 1 - u}
    w.add('slider', cord([tuple(a0), tuple(a0.lerp(a1, 0.5)), tuple(a1)], 0.010, hemp, name='hauling rope', sides=4, low_step=0.25, far=False), weights=hauls)
    # The thong, from the plate under the claw to a hand
    b0 = Vector((-0.098, NOCK.y + 0.088, 1.575))
    def slack(p, a=b0, b=THONG):
        u = min(1, max(0, (p - a).dot(b - a) / (b - a).length_squared))
        return {'line': u, 'slider': 1 - u}
    w.add('line', rod([tuple(b0), tuple(b0.lerp(THONG, 0.5) - Vector((0, 0, 0.02))), tuple(THONG)], 0.0075, leather, 'rawhide', 4, far=False, name='thong', low_step=0.10), weights=slack)
    w.add('line', rod([tuple(THONG), tuple(THONG + Vector((-0.02, 0.01, -0.05))), tuple(THONG + Vector((-0.01, 0.01, -0.10)))], 0.0085, leather, 'rawhide', 4, far=False, name='thong end', low_step=0.05))

    # --- The bolt: ash, thickest before the vanes, three vanes of maple, a pyramid of iron
    def bolt():
        shaft = turned([(0.0, 0.0), (0.011, 0.0), (0.014, 0.10), (0.012, 0.35), (0.009, 0.50), (0.0, 0.50)], pale, 'timber', 6, far=False, name='bolt', bevel=0)
        for k in range(3): shaft += put(sheet([(0.010, 0.02), (0.036, 0.03), (0.034, 0.13), (0.010, 0.19)], 0.003, dark, 'timber', name='vane', bevel=0, far=None), R(120 * k + 90, 'Z') @ R(90, 'X'))
        shaft += turned([(0.0105, 0.47), (0.0115, 0.50), (0.0100, 0.53), (0.0125, 0.545), (0.0, 0.615)], iron, 'forged', 4, far=False, name='bolt head', bevel=0, sharp=20)
        return shaft
    lay = along(NOCK + Vector((0, 0.0, 0.012)), NOCK + Vector((0, -1, 0.012)), (0, 0, 1))
    w.add('shot', bolt(), lay)

    # --- The cart: a box of boards on one axle, the post with two struts, the pole with its yoke
    X, Y0, Y1, Z0, Z1 = 0.525, -0.95, 0.72, 0.50, 1.09
    for s in (1, -1):
        for i in range(3): w.add('frame', beam(0.030, 0.190, Y1 - Y0, box_wood, name='side board', bevel=0.005, rough=0.003, seed=3.1 * i + s), along((s * X, Y0, Z0 + 0.10 + 0.195 * i), (s * X, Y1, Z0 + 0.10 + 0.195 * i), (0, 0, 1)))
        for y in (Y0 + 0.10, 0.0, Y1 - 0.10):
            post = beam(0.060, 0.030, Z1 - Z0 + 0.02, dark, name='stave', bevel=0.005, rough=0.002, far=None)
            post[0].tall += heads([(0, -0.016, z) for z in (0.08, 0.18, 0.28, 0.38, 0.48)], (0, -1, 0), 0.014, iron, 'dome')
            w.add('frame', post, T((s * (X + 0.030), y, Z0 - 0.02)) @ R(90 * s, 'Z'))
    for y, n in ((Y0, -1), (Y1, 1)):
        for i in range(3): w.add('frame', beam(0.030, 0.190, 2 * X, box_wood, name='end board', bevel=0.005, rough=0.003, seed=2.3 * i + n, far='low' if i == 1 else None), along((-X, y, Z0 + 0.10 + 0.195 * i), (X, y, Z0 + 0.10 + 0.195 * i), (0, 0, 1)))
    for i, x in enumerate((-0.40, -0.135, 0.135, 0.40)): w.add('frame', beam(0.258, 0.032, Y1 - Y0 + 0.06, box_wood, name='lid board', bevel=0.005, rough=0.003, seed=4.7 * i), along((x, Y0 - 0.03, Z1 + 0.012), (x, Y1 + 0.03, Z1 + 0.012), (0, 0, 1)))
    for s in (1, -1):
        for y in (Y0, Y1):
            angle = strip([(s * (X - 0.09), y + math.copysign(0.0175, y), 0), (s * (X + 0.0175), y + math.copysign(0.0175, y), 0), (s * (X + 0.0175), y - math.copysign(0.09, y), 0)], 0.045, iron, (0, 0, 1), 0.006, 'forged', name='corner iron', far=None)
            for z in (Z0 + 0.09, Z1 - 0.09): w.add('frame', angle if z < 0.8 else strip([(s * (X - 0.09), y + math.copysign(0.0175, y), 0), (s * (X + 0.0175), y + math.copysign(0.0175, y), 0), (s * (X + 0.0175), y - math.copysign(0.09, y), 0)], 0.045, iron, (0, 0, 1), 0.006, 'forged', name='corner iron', far=None), T((0, 0, z)))
    roll = turned([(0.0, -0.44), (0.070, -0.435), (0.082, -0.40), (0.078, 0.0), (0.084, 0.40), (0.070, 0.435), (0.0, 0.44)], F.canvas('cow hide', (0.150, 0.090, 0.050), stains=0.7), 'rawhide', 9, 5, 0.01, 0.03, bevel=0, rough=0.012, seed=7, name='rolled hide')
    for z in (-0.26, 0.24): roll[0].tall += put_tall(turned([(0.080, -0.012), (0.090, -0.008), (0.090, 0.008), (0.080, 0.012)], leather, far=False)[0].tall, T((0, 0, z)))
    w.add('frame', roll, along((0.02, -0.80, Z1 + 0.100), (1, -0.80, Z1 + 0.100)) @ Matrix.Diagonal((0.9, 1.1, 1, 1)))
    w.add('frame', beam(0.56, 0.012, 1.55, black, 'black', name='floor', bevel=0.001, rough=0, far=None), along((0, -0.85, Z0 + 0.02), (0, 0.70, Z0 + 0.02), (0, 0, 1)) @ Matrix.Diagonal((1.8, 1, 1, 1)))
    w.add('frame', beam(0.110, 0.110, 0.235, ash, name='post', bevel=0.008), T((0, PIVOT.y, Z1)))
    for s in (1, -1): w.add('frame', beam(0.055, 0.055, 0.31, ash, name='strut of the post', bevel=0.005, far=None), along((s * 0.26, PIVOT.y, Z1 + 0.02), (s * 0.05, PIVOT.y, Z1 + 0.225), (0, 1, 0)))
    for s in (1, -1):
        cheek = beam(0.012, 0.070, 0.16, iron, 'forged', name='joint', bevel=0.004, rough=0, far=None)
        cheek[0].tall += heads([(0.007, 0, 0.115)], (1, 0, 0), 0.034, iron, 'round')
        w.add('frame', cheek, T((s * 0.0675, PIVOT.y, 1.275)) @ (Matrix.Identity(4) if s > 0 else R(180, 'Z')))
    w.add('frame', turned([(0.0, -TRACK / 2 - 0.13), (0.036, -TRACK / 2 - 0.13), (0.040, -0.55), (0.046, -0.52), (0.046, 0.52), (0.040, 0.55), (0.036, TRACK / 2 + 0.13), (0.0, TRACK / 2 + 0.13)], dark, 'timber', 8, 6, name='axle', bevel=0.003), along((0, 0, WHEEL), (1, 0, WHEEL)))
    w.add('frame', beam(0.095, 0.10, 1.00, dark, name='axle bed', bevel=0.008, far=None), along((-0.50, 0, WHEEL - 0.035), (0.50, 0, WHEEL - 0.035), (0, 0, 1)))
    pole = turned([(0.0, 0.0), (0.050, 0.0), (0.048, 0.6), (0.036, 2.05), (0.0, 2.07)], dark, 'timber', 8, 5, 0.004, 0.02, name='pole')
    w.add('frame', pole, along((0, -0.62, 0.535), (0, -2.55, 0.935)))
    yoke = turned([(0.0, -0.66), (0.022, -0.66), (0.027, -0.45), (0.034, 0.0), (0.027, 0.45), (0.022, 0.66), (0.0, 0.66)], ash, 'timber', 7, 4, 0.002, 0.02, name='yoke')
    yoke[0].tall += cord([(0.044 * math.cos(a), 0.044 * math.sin(a), -0.05 + 0.10 * a / (2 * math.pi * 6)) for a in (2 * math.pi * 6 * k / 84 for k in range(85))], 0.008, hemp, far=False)[0].tall
    w.add('frame', yoke, along((0, YOKE.y, YOKE.z), (1, YOKE.y, YOKE.z)))
    from hard import spoked
    wheel = spoked(WHEEL, dark, iron, 8, 0.095, 0.33, (0.060, 0.060), 0.0095, 0.022, (0.050, 0.040), 'timber', far_spokes=6, name='wheel', steps=22)
    w.mirrored('axle', wheel, T((TRACK / 2, 0, WHEEL)))

    # --- What stands about: the forked prop under the pole, a tub of bolts, a spare skein, a shield against the wheel
    fork = rod([(0, 0, 0.0), (0, 0, 0.76)], 0.026, dark, 'timber', 6, far=False, name='prop')
    for s in (1, -1): fork += rod([(0, 0, 0.73), (s * 0.05, 0, 0.80), (s * 0.062, 0, 0.90)], 0.018, dark, 'timber', 5, far=False, name='prop fork', low_step=0.08)
    w.add('prop', fork, T((0, -2.05, 0)))
    tub = turned([(0.0, 0.02), (0.130, 0.02), (0.135, 0.0), (0.150, 0.0), (0.172, 0.34), (0.160, 0.34), (0.145, 0.06), (0.0, 0.06)], F.canvas('leather tub', (0.120, 0.062, 0.030), stains=0.5), 'rawhide', 10, 6, 0.01, 0.03, name='tub', bevel=0.003)
    at_tub = Vector((-1.47, 0.98, 0))
    w.add('stores', tub, T(at_tub))
    for k, (x, y, a, b) in enumerate(((0.05, 0.03, 8, -6), (-0.06, 0.04, -9, -4), (0.01, -0.07, 3, 9), (-0.03, -0.02, -4, 2), (0.08, -0.04, 10, 5))): w.add('stores', bolt(), T(at_tub + Vector((x, y, 0.64 + 0.012 * (k % 3)))) @ R(a, 'Y') @ R(b, 'X') @ R(180, 'X'), far=None)


YOKE = Vector((0, -2.48, 0.955))


# --- The crew

from ballista_crew import TOUCH, clips
CREW = 3
PICTURE = ((1536, 768), [(0, 0, 768), (768, 0, 384), (1152, 0, 384), (768, 384, 384)])
SKIN = 2300


def crew(k):
    from onager import crew as ballistarius
    return ballistarius(k)
