"""
Trebuchet: the great engine with a counterweight of the 13th and 14th century, after the one that throws at Warwick Castle. Two A-frames carry an arm of ash, a hinged box of earth and stones pulls its short end
down, a sling as long as most of the arm doubles the throw. Two men walk in treadwheels to draw it, the master pulls the cord. On the road it is a wagon load of timber.
Sheet: docs/ios-port/units/refs/Trebuchet.md. Built smaller than Warwick's, a little over half of it, with wheels that are large for it, or the men in them could not be seen.
"""
import math
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import finish as F
from hard import *
from tank import handle, put_all

MODEL, SCALE, MAN, AHEAD = 'Trebuchet', 0.325, 0.465, 0.90
AXLE = Vector((0, 0, 3.60))
LONG, SHORT = 5.00, 1.05                      # of the arm: axle to tip, axle to the hinge of the box
COCKED = -34.7                                # degrees of the long arm above the level, towards the rear
SIDE = 0.62                                   # the A-frames, from the middle
DRUM, R_DRUM, X_DRUM = Vector((0, 1.35, 1.62)), 1.30, 1.28
SLING = 4.00
TROUGH = 0.42                                 # how high the stone lies
HAUL_AT = 3.20                                # where the rope holds the arm
POST = Vector((0, 4.28, 0.95))
BAKE = dict(longest=0.165)                     # its timbers are so long that cutting them as short as on a gun would take all the triangles there are
DEEP = 4.0                                    # the wagon waits that far below the ground
CARTWHEEL = 0.42


def arm_point(s, a=COCKED):
    """A place on the arm, [s] metres from the axle towards the tip, when it stands at [a] degrees"""
    r = math.radians(a)
    return AXLE + Vector((0, math.cos(r), math.sin(r))) * s


HINGE, TIP = arm_point(-SHORT), arm_point(LONG)
POUCH = Vector((0, TIP.y - math.sqrt(SLING ** 2 - (TIP.z - TROUGH) ** 2), TROUGH))
PILE = Vector((-1.82, -2.05, 0))
BONES = {'frame': (None, (0, 0, 0.3)), 'sideL': (None, (SIDE, 0, 0.42)), 'sideR': (None, (-SIDE, 0, 0.42)), 'arm': (None, tuple(AXLE)), 'box': (None, tuple(HINGE)),
         'treadL': (None, (X_DRUM, DRUM.y, DRUM.z)), 'treadR': (None, (-X_DRUM, DRUM.y, DRUM.z)), 'pouch': (None, tuple(POUCH)), 'shot': (None, tuple(POUCH)),
         'haul': (None, (0, DRUM.y, DRUM.z + 2.0)), 'line': (None, (-0.95, 3.70, 1.35)), 'stores': (None, (1.0, 0, 0)),
         'cart': (None, (0, 0, 0.8 - DEEP)), 'axleF': ('cart', (0, -1.45, CARTWHEEL - DEEP)), 'axleB': ('cart', (0, 1.45, CARTWHEEL - DEEP))}


def build(w):
    oak = F.timber('weathered oak', (0.185, 0.135, 0.085), grey=0.50, hewn=0.007, dust=0.30, mud=0.5, height=0.5)
    dark = F.timber('old oak', (0.125, 0.085, 0.050), grey=0.40, hewn=0.006, dust=0.35, mud=0.6, height=0.6)
    ash = F.timber('oiled ash', (0.275, 0.165, 0.070), grey=0.12, hewn=0.005, mud=0.0)
    board = F.timber('elm boards', (0.165, 0.118, 0.072), grey=0.45, hewn=0.003, mud=0.3)
    iron, hemp, hide, stone = F.iron('wrought iron'), F.rope('hemp', (0.34, 0.250, 0.140)), F.canvas('sling leather', (0.150, 0.066, 0.034), stains=0.5), F.stone()
    earth = F.canvas('earth', (0.085, 0.060, 0.038), stains=0.9)

    def timber(bone, a, b, wide, deep, look=oak, far='low', up=(0, 0, 1), seed=None, name='timber', bevel=0.014, rough=0.008, taper=1.0):
        a, b = Vector(a), Vector(b)
        bits = beam(wide, deep, (b - a).length, look, bevel=bevel, rough=rough, seed=seed, far=far, name=name, taper=taper)
        w.add(bone, bits, along(a, b, up))
        return bits
    def pegs(bit, places, out, size=0.045): add_tall(bit, *heads(places, out, size, ash, 'round', 0.7))

    # --- On the ground: two sills, three sleepers under them, the trough between them, the post with the hook at the end
    for s in (-1, 1):
        sill = timber('frame', (s * SIDE, -2.45, 0.30), (s * SIDE, 4.62, 0.30), 0.27, 0.27, seed=3 + s, name='sill', rough=0.011)
        for y in (0.50, 4.40, 2.46): add_tall(sill[0], *put_all(turned([(0.030, -0.15), (0.030, 0.15), (0.0, 0.155)], ash, far=False)[0].tall, T((0, 0, y)) @ R(90, 'Y')))
    for y, half in ((-1.95, 0.95), (1.95, 0.95), (4.25, 0.95)): timber('frame', (-half, y, 0.10), (half, y, 0.10), 0.26, 0.20, dark, far='low' if y > 4 or y < 0 else None, name='sleeper')
    for s in (-1, 1):
        plank = beam(0.30, 0.045, 4.45, board, bevel=0.006, rough=0.005, name='trough', far=None)
        w.add('frame', plank, along((s * 0.165, -0.25, 0.345), (s * 0.165, 5, 0.345)) @ R(-7 * s, 'Z'))
    for s in (-1, 1): timber('frame', (s * 0.40, POST.y + 0.10, 0.42), (s * 0.19, POST.y, 1.42), 0.17, 0.19, dark, far='low', name='post', up=(0, 1, 0))
    timber('frame', (-0.42, POST.y, POST.z - 0.22), (0.42, POST.y, POST.z - 0.22), 0.15, 0.17, dark, far=None, name='cross piece')
    hook = rod([(0.0, POST.y - 0.03, POST.z - 0.16), (0.0, POST.y - 0.06, POST.z + 0.02), (0.0, POST.y - 0.22, POST.z + 0.10), (0.0, POST.y - 0.36, POST.z + 0.02)], 0.022, iron, 'forged', 5, far=False, name='hook')
    w.add('frame', hook)

    # --- What lies under and beside it and is only laid down where it is set up: the great cross beam, braces to it, struts, posts of the drums, stones
    timber('stores', (-2.42, -0.25, 0.14), (2.42, -0.25, 0.14), 0.26, 0.26, dark, name='cross beam', rough=0.010)
    for s in (-1, 1):
        timber('stores', (s * 2.25, -0.33, 0.12), (s * 0.80, -2.28, 0.12), 0.20, 0.20, dark, far='low', name='ground brace')
        timber('stores', (s * 2.25, -0.17, 0.12), (s * 0.80, 2.70, 0.12), 0.20, 0.20, dark, far='low', name='ground brace')
        strut = timber('stores', (s * 2.26, -0.25, 0.26), (s * 0.70, -0.25, 3.34), 0.22, 0.20, seed=8 + s, up=(0, 1, 0), name='strut')
        pegs(strut[0], [(0, q * 0.10, z) for z in (0.16, 3.25) for q in (-1, 1)], (0, 1, 0))
        timber('stores', (s * 1.95, DRUM.y, 0.10), (s * 1.95, DRUM.y, DRUM.z + 0.24), 0.20, 0.24, name='drum post', up=(0, 1, 0))
        timber('stores', (s * 1.95, DRUM.y - 0.45, 0.10), (s * 1.95, DRUM.y + 0.75, 0.10), 0.20, 0.20, dark, far=None, name='foot')
        for q in (-1, 1): timber('stores', (s * 1.95, DRUM.y + (0.62 if q > 0 else -0.38), 0.20), (s * 1.95, DRUM.y + q * 0.08, 0.95), 0.11, 0.12, far=None, name='knee')
    ball = turned([(0.0, -0.175), (0.085, -0.153), (0.150, -0.088), (0.175, 0.0), (0.150, 0.088), (0.085, 0.153), (0.0, 0.175)], stone, 'rock', 8, 6, 0.004, 0.02, bevel=0, rough=0.016, name='stone')
    heap = [(0, 0, 0.17), (0.36, 0.05, 0.17), (0.14, 0.34, 0.17), (-0.26, 0.28, 0.17), (0.10, 0.17, 0.44)]
    spot = T(PILE) @ T(heap[0])
    w.add('stores', ball, spot, copies=[(T(PILE) @ T(p) @ R(70 * i, 'X') @ R(40 * i, 'Z') @ spot.inverted(), 'stores') for i, p in enumerate(heap[1:], 1)])
    w.add('shot', turned([(0.0, -0.175), (0.085, -0.153), (0.150, -0.088), (0.175, 0.0), (0.150, 0.088), (0.085, 0.153), (0.0, 0.175)], stone, 'rock', 8, 6, 0.004, 0.02, bevel=0, rough=0.016, seed=4, name='stone to throw'), T(POUCH + Vector((0, 0, 0.12))))

    # --- The A-frames: legs that cross over the axle, an upright under it, a block it turns in, a brace through both legs
    for s, bone in ((1, 'sideL'), (-1, 'sideR')):
        x = s * SIDE
        for q in (-1, 1):
            leg = timber(bone, (x + 0.02 * q * s, q * 1.98, 0.42), (x + 0.02 * q * s, -q * 0.30, 4.02), 0.20, 0.22, seed=11 + q + 3 * s, name='leg', up=(1, 0, 0))
            pegs(leg[0], [(k * 0.10, 0.0, z) for z in (1.62, 3.60) for k in (-1, 1)], (1, 0, 0))
        upright = timber(bone, (x, 0.0, 0.42), (x, 0.0, 3.34), 0.24, 0.26, seed=20 + s, name='upright', up=(0, 1, 0))
        add_tall(upright[0], hoop(0.24, 0.26, 2.80, 0.07, 0.008, iron))
        block = timber(bone, (x, -0.60, 3.44), (x, 0.60, 3.44), 0.25, 0.22, dark, name='bearing', far='low')
        for z in (0.22, 0.98): add_tall(block[0], hoop(0.25, 0.22, z, 0.05, 0.008, iron))
        brace = timber(bone, (x, -1.52, 1.86), (x, 1.52, 1.86), 0.17, 0.20, name='brace', far='low')
        for z in (0.16, 2.88): add_tall(brace[0], *put_all(beam(0.05, 0.30, 0.05, ash, rough=0)[0].tall, T((0, 0, z))))
        for q in (-1, 1): timber(bone, (x, q * 0.06, 2.55), (x, q * 0.78, 1.94), 0.12, 0.13, far=None, name='knee', up=(1, 0, 0))

    # --- The arm: one great tapering timber made of several, held by bands; the axle through it; an iron sleeve with its pin at the tip
    here = along(AXLE, TIP)
    main = beam(0.30, 0.44, LONG - 0.02, ash, taper=0.50, taper_d=0.40, bevel=0.020, rough=0.010, seed=5, name='arm')
    def size(z): return 0.30 * (1 - 0.50 * max(0, z) / LONG), 0.44 * (1 - 0.60 * max(0, z) / LONG)
    for i, z in enumerate((0.34, 0.95, 1.65, 2.45, 3.30, 4.15)):
        a, b = size(z)
        main[0].tall.append(hoop(a + 0.01, b + 0.01, z, 0.055, 0.010, iron))
        main[0].tall += [head((q * 0.10 * a / 0.30, k * (b / 2 + 0.012), z), (0, k, 0), 0.034, iron, 'square') for q in (-1, 1) for k in (-1, 1)]
    for q in (-1, 1):
        main[0].tall += put_all(beam(0.010, 0.006, 4.4, F.flat('joint', (0.030, 0.018, 0.010)), rough=0, bevel=0.001)[0].tall, T((q * 0.150, 0.03, 0.15)) @ R(-q * 0.86, 'Y'))
    w.add('arm', main, here)
    rear = beam(0.30, 0.44, SHORT + 0.24, ash, taper=0.96, bevel=0.020, rough=0.010, seed=6, name='short arm')
    for z in (0.30, 0.74): rear[0].tall.append(hoop(0.305, 0.445, z, 0.065, 0.010, iron))
    w.add('arm', rear, here @ R(180, 'X'))
    w.add('arm', turned([(0.0, -0.84), (0.115, -0.84), (0.115, 0.84), (0.0, 0.84)], dark, 'timber', 11, 6, name='axle', bevel=0.01), along((0, AXLE.y, AXLE.z), (1, AXLE.y, AXLE.z)))
    sleeve = turned([(0.100, LONG - 0.24), (0.096, LONG - 0.02), (0.040, LONG), (0.022, LONG + 0.02), (0.016, LONG + 0.20), (0.0, LONG + 0.21)], iron, 'forged', 7, far=False, name='pin')
    w.add('arm', sleeve, here)
    w.add('arm', rod([(-0.03, -0.09, LONG - 0.35), (-0.02, -0.15, LONG - 0.33), (0.02, -0.15, LONG - 0.33), (0.03, -0.09, LONG - 0.35)], 0.013, iron, 'forged', 4, far=False, name='eye'), here)

    # --- The box on its two hangers: boards laid level between posts, straps of iron, heaped with earth and stones
    at = T(HINGE)
    w.add('box', turned([(0.0, -0.30), (0.045, -0.30), (0.045, 0.30), (0.0, 0.30)], iron, 'forged', 7, far=False, name='hinge pin'), at @ along((0, 0, 0), (1, 0, 0)))
    for s in (-1, 1):
        hang = beam(0.10, 0.20, 1.10, dark, bevel=0.010, rough=0.005, name='hanger', far='low')
        hang[0].tall += [hoop(0.10, 0.20, 0.10, 0.08, 0.008, iron)]
        w.add('box', hang, at @ T((s * 0.215, 0, 0.12)) @ R(180, 'X'))
    X, Y, Z = 0.43, 0.80, 0.55
    c = Vector((0, 0, -1.45))
    pts = {k: tuple(c + Vector(v)) for k, v in {'a': (-X, -Y + 0.10, -Z), 'b': (X, -Y + 0.10, -Z), 'c': (X, Y - 0.10, -Z), 'd': (-X, Y - 0.10, -Z), 'e': (-X, -Y, -Z + 0.22), 'f': (X, -Y, -Z + 0.22), 'g': (X, Y, -Z + 0.22), 'h': (-X, Y, -Z + 0.22), 'i': (-X, -Y, Z), 'j': (X, -Y, Z), 'k': (X, Y, Z), 'l': (-X, Y, Z)}.items()}
    box = box_of(pts, [('a', 'b', 'c', 'd'), ('a', 'b', 'f', 'e'), ('c', 'd', 'h', 'g'), ('b', 'c', 'g', 'f'), ('d', 'a', 'e', 'h'), ('e', 'f', 'j', 'i'), ('f', 'g', 'k', 'j'), ('g', 'h', 'l', 'k'), ('h', 'e', 'i', 'l'), ('i', 'j', 'k', 'l')], dark, 'timber', bevel=0.010, rough=0.004, name='box')
    for i in range(5):  # boards
        z = -Z + 0.24 + 0.215 * i
        h = 0.200
        for s in (-1, 1):
            box[0].tall += put_all(beam(0.030, h, 2 * Y + 0.02, board, rough=0.006, bevel=0.008, seed=i + 7 * s)[0].tall, T(c + Vector((s * (X + 0.008), -Y - 0.01, z + h / 2))) @ R(-90, 'X'))
            box[0].tall += put_all(beam(0.030, h, 2 * X + 0.02, board, rough=0.006, bevel=0.008, seed=i + 9 * s)[0].tall, T(c + Vector((-X - 0.01, s * (Y + 0.008), z + h / 2))) @ R(90, 'Y') @ R(90, 'Z'))
    for s in (-1, 1):
        for y in (-0.45, 0.45): box[0].tall.append(strap([tuple(c + Vector((s * (X + 0.028), y, z))) for z in (-Z + 0.1, Z)], [(s, 0, 0)] * 2, 0.075, 0.009, iron))
        for y in (-0.45, 0.45): box[0].tall += heads([tuple(c + Vector((s * (X + 0.034), y, z))) for z in (-0.35, -0.10, 0.15, 0.40)], (s, 0, 0), 0.036, iron, 'round')
    w.add('box', box, at)
    import craft
    fill = bmesh.new()
    bmesh.ops.create_icosphere(fill, subdivisions=5, radius=1, matrix=Matrix.Diagonal((X * 0.96, Y * 0.96, 0.20, 1)))
    top = mesh(fill, 'earth high', earth, sharp=180)
    craft.lumps(top, 0.05, 0.14, 2)
    low = bmesh.new()
    bmesh.ops.create_icosphere(low, subdivisions=1, radius=1, matrix=Matrix.Diagonal((X * 0.97, Y * 0.97, 0.21, 1)))
    w.add('box', [Bit(mesh(low, 'earth', sharp=180), [top], 'canvas', 'low', 0.7)], at @ T(c + Vector((0, 0, Z))))

    # --- The treadwheels: a drum of boards between two rims, pairs of spokes that clasp the shaft
    def drum(s):
        m = T((s * X_DRUM, DRUM.y, DRUM.z)) @ LYING
        half = 0.42
        shell_ = turned([(R_DRUM - 0.05, -half), (R_DRUM, -half), (R_DRUM, half), (R_DRUM - 0.05, half)], board, 'timber', 24, 14, 0.002, 0.01, closed=True, bevel=0, name='drum')
        for o in shell_[0].tall: bpy.data.objects.remove(o)
        shell_[0].tall = []
        for k in range(26):
            a = R(360 / 26 * k, 'Z')
            shell_[0].tall += put_all(beam(0.040, 0.300, 2 * half - 0.02, board, rough=0.005, bevel=0.006, seed=k)[0].tall, a @ T((R_DRUM - 0.030, 0, -half + 0.01)))
            if k % 2: shell_[0].tall += put_all(beam(0.030, 0.050, 2 * half - 0.16, dark, rough=0.002, bevel=0.005, seed=k)[0].tall, a @ T((R_DRUM - 0.062, 0, -half + 0.08)))
        for z in (-half, half):
            for k in range(8):
                arc = mesh(_arc(R_DRUM - 0.11, R_DRUM + 0.012, 0.055, 45 - 0.5), 'rim high', oak)
                bevelled(arc, 0.008, 2)
                arc.matrix_world = R(45 * k + (22 if z > 0 else 0), 'Z') @ T((0, 0, z))
                shell_[0].tall.append(arc)
        w.add('treadL' if s > 0 else 'treadR', shell_, m)
        for z in (-half, half):
            rim = turned([(R_DRUM - 0.11, z - 0.028), (R_DRUM + 0.012, z - 0.028), (R_DRUM + 0.012, z + 0.028), (R_DRUM - 0.11, z + 0.028)], oak, 'timber', 24, 14, 0.002, 0.01, closed=True, bevel=0.006, name='rim')
            w.add('treadL' if s > 0 else 'treadR', rim, m)
        for z, turn in ((-half, 0), (half, 0)):
            for k in range(2):
                for q in (-1, 1):
                    spoke = beam(0.085, 0.075, 2 * R_DRUM - 0.16, oak, bevel=0.008, rough=0.004, seed=k * 3 + q, name='spokes', far='low' if z * s > 0 else None)
                    w.add('treadL' if s > 0 else 'treadR', spoke, m @ R(90 * k + 45, 'Z') @ T((q * 0.135, 0, z + 0.02 * (1 if k else -1))) @ R(90, 'X') @ T((0, 0, -R_DRUM + 0.08)))
        shaft = beam(0.19, 0.19, 1.28 + 0.78, dark, bevel=0.03, rough=0.004, name='shaft', far='low')
        for z in (0.10, 1.90): shaft[0].tall.append(hoop(0.19, 0.19, z, 0.05, 0.008, iron))
        w.add('treadL' if s > 0 else 'treadR', shaft, along((0, DRUM.y, DRUM.z), (s, DRUM.y, DRUM.z)))
    drum(1)
    drum(-1)
    coil = []
    for k in range(6): coil.append(turned([(0.118, -0.018), (0.140, -0.012), (0.140, 0.012), (0.118, 0.018)], hemp, far=False, bevel=0)[0])
    wound = turned([(0.120, -0.13), (0.143, -0.12), (0.143, 0.12), (0.120, 0.13)], hemp, 'hemp', 8, far=False, name='rope on the shaft')
    for o in wound[0].tall: bpy.data.objects.remove(o)
    wound[0].tall = []
    for k, c_ in enumerate(coil):
        bpy.data.objects.remove(c_.low)
        wound[0].tall += put_all(c_.tall, T((0, 0, -0.105 + 0.042 * k)))
    w.add('treadL', wound, along((0, DRUM.y, DRUM.z), (1, DRUM.y, DRUM.z)))

    # --- Ropes: stretched between two bones, so they have corners at their ends only
    def taut(a, b, r, bone_a, bone_b, name, sides=4, twist=8):
        a, b = Vector(a), Vector(b)
        bits = cord([tuple(a), tuple(b)], r, hemp, 'hemp', sides, name=name, far=True, lay=twist, low_step=50)
        bits[0].taut = True
        middle, way = (a + b) / 2, (b - a).normalized()
        def weights(c): return {bone_a: 1.0} if (c - middle).dot(way) < 0 else {bone_b: 1.0}
        w.add(bone_a, bits, weights=weights)
    for s in (-1, 1): taut(TIP + Vector((s * 0.03, 0.06 if s > 0 else 0.0, -0.05 + 0.04 * s)), POUCH + Vector((s * 0.10, 0.20, 0.10)), 0.019, 'arm', 'pouch', 'sling')
    taut((0, DRUM.y, DRUM.z + 2.0), (0, DRUM.y, DRUM.z + 0.14), 0.024, 'haul', 'frame', 'hauling rope')
    taut((0, POST.y - 0.02, POST.z + 0.04), tuple(BONES['line'][1]), 0.010, 'frame', 'line', 'cord', 3)
    # The pouch: a folded piece of leather with the stone in it
    b = bmesh.new()
    bmesh.ops.create_uvsphere(b, u_segments=24, v_segments=14, radius=1, matrix=Matrix.Diagonal((0.20, 0.30, 0.20, 1)))
    bmesh.ops.delete(b, geom=[v for v in b.verts if v.co.z > 0.055], context='VERTS')
    bag = mesh(b, 'pouch high', hide, sharp=180)
    craft.lumps(bag, 0.018, 0.10, 3)
    craft.modify(bag, 'SOLIDIFY', thickness=0.014, offset=1)
    craft.settle(bag)
    b = bmesh.new()
    bmesh.ops.create_uvsphere(b, u_segments=8, v_segments=6, radius=1, matrix=Matrix.Diagonal((0.205, 0.305, 0.205, 1)))
    bmesh.ops.delete(b, geom=[v for v in b.verts if v.co.z > 0.055], context='VERTS')
    bag_low = mesh(b, 'pouch', sharp=180)
    craft.modify(bag_low, 'SOLIDIFY', thickness=0.016, offset=1)
    craft.settle(bag_low)
    w.add('pouch', [Bit(bag_low, [bag], 'rawhide', 'low')], T(POUCH + Vector((0, 0, 0.10))))

    # --- The wagon that carries it all from place to place. It waits under the ground.
    D = Vector((0, 0, -DEEP))
    for s in (-1, 1): timber('cart', D + Vector((s * 0.46, -2.30, 0.80)), D + Vector((s * 0.46, 2.35, 0.80)), 0.14, 0.18, name='wagon beam')
    bed = sheet([(-0.66, -2.20), (0.66, -2.20), (0.66, 2.25), (-0.66, 2.25)], 0.045, board, 'timber', name='wagon bed', bevel=0.006, rough=0.004)
    for o in bed[0].tall: bpy.data.objects.remove(o)
    bed[0].tall = []
    for k in range(7): bed[0].tall += put_all(beam(0.180, 0.045, 4.45, board, rough=0.005, bevel=0.007, seed=k)[0].tall, T((-0.565 + 0.188 * k, -2.20, 0.022)) @ R(-90, 'X'))
    w.add('cart', bed, T(D + Vector((0, 0, 0.90))))
    timber('cart', D + Vector((0, -1.40, 0.62)), D + Vector((0, -4.10, 1.36)), 0.11, 0.12, ash, name='draw pole')
    timber('cart', D + Vector((-1.10, -4.02, 1.36)), D + Vector((1.10, -4.02, 1.36)), 0.075, 0.075, ash, name='draw bar')
    timber('cart', D + Vector((-0.72, 3.02, 1.24)), D + Vector((0.72, 3.02, 1.24)), 0.09, 0.09, ash, far=None, name='tail bar')
    for s in (-1, 1): timber('cart', D + Vector((s * 0.50, 2.10, 0.94)), D + Vector((s * 0.50, 3.06, 1.24)), 0.07, 0.08, ash, far=None, name='tail pole')
    for y, bone in ((-1.45, 'axleF'), (1.45, 'axleB')):
        timber('cart', D + Vector((-0.56, y, CARTWHEEL + 0.10)), D + Vector((0.56, y, CARTWHEEL + 0.10)), 0.14, 0.24, dark, far=None, name='axle tree')
    wheel = spoked(CARTWHEEL, oak, iron, 8, 0.10, 0.24, (0.065, 0.070), 0.010, 0.02, (0.046, 0.034), 'timber', far_spokes=4, name='cart wheel', steps=18)
    first = T(D + Vector((0.76, -1.45, CARTWHEEL)))
    others = [(T(D + Vector((s * 0.76, q, CARTWHEEL))) @ Matrix.Diagonal((s, 1, 1, 1)) @ first.inverted(), b_) for s, q, b_ in ((-1, -1.45, 'axleF'), (1, 1.45, 'axleB'), (-1, 1.45, 'axleB'))]
    w.add('axleF', wheel, first, copies=others)


def _arc(r0, r1, thick, degrees):
    """A sawn piece of a rim, closed"""
    b = bmesh.new()
    n, rows = 8, []
    for i in range(n + 1):
        a = math.radians(degrees * (i / n - 0.5))
        rows.append([b.verts.new((math.cos(a) * r, math.sin(a) * r, z)) for r, z in ((r0, -thick / 2), (r1, -thick / 2), (r1, thick / 2), (r0, thick / 2))])
    for p, q in zip(rows, rows[1:]):
        for k in range(4): b.faces.new((p[k], p[(k + 1) % 4], q[(k + 1) % 4], q[k]))
    b.faces.new(rows[0])
    b.faces.new(rows[-1])
    return b


from trebuchet_crew import CREW, PICTURE, SKIN, FAR_MAN, clips, crew
