"""
Hwach'a, for Korea: the fire cart of King Munjong, 1451, with the board for a hundred rocket arrows, after the measures of 1474 and the copies in Seoul. A light handcart carries the board high above its axle, so that it
can be tipped far back; the powder tubes sit in the holes, a metre of bamboo with feathers hangs out behind. Sheet: docs/ios-port/units/refs/Hwacha.md.
Two gunners load, one of them lights row after row with a smouldering cord, the leader gives the sign.
"""
import math
import bpy  # before bmesh, which it brings along
from mathutils import Matrix, Vector
import finish as F
from hard import *
from onager import put_tall, spun_ring

MODEL, SCALE, MAN, AHEAD = "Hwach'a", 0.560, 0.560, 0.45
WHEEL = 0.4375
UNDER = WHEEL + 0.588            # of the body, above the ground
FRONT, GRIPS = -0.79, 1.52
LEAN = 17.0                      # degrees the board leans back, and the arrows point up
HOLE = 0.0552
BOARD = Vector((0, -0.02, 1.335))  # middle of the lowest row of holes, in the middle of the thickness
ROWS = 7
TIPPED = 25.0                    # degrees the cart is tipped back to shoot
CORD = 0.80                      # the staff with the smouldering cord
STAFF = Vector((1.05, 0.55, 0.0))
BONES = {'frame': (None, (0, 0, WHEEL)), 'axle': ('frame', (0, 0, WHEEL)), **{f'row{r}': ('frame', tuple(BOARD + Vector((0, math.sin(math.radians(LEAN)), math.cos(math.radians(LEAN)))) * HOLE * (ROWS - 1 - r))) for r in range(ROWS)},
         'staff': (None, tuple(STAFF)), 'prop': (None, (0, 1.30, 0)), 'stores': (None, (0, 2.65, 0))}
BAKE = dict(longest=0.24)        # a hundred arrows cut as short as on a gun would be sixteen thousand triangles
TRAY = Vector((0, 2.72, 0.26))   # where the arrows lie that come next


def board():
    """Axes of the board: x across, y up along it, z to the front; origin in the middle of the lowest row"""
    s, c = math.sin(math.radians(LEAN)), math.cos(math.radians(LEAN))
    m = Matrix((Vector((1, 0, 0)), Vector((0, s, c)), Vector((0, -c, s)))).transposed().to_4x4()
    m.translation = BOARD
    return m


def holes(row): return [i for i in range(15) if row < 6 or i < 5 or i > 9]


def build(w):
    pine, dark = F.timber('red pine', (0.175, 0.088, 0.044), grey=0.28, hewn=0.0025), F.timber('dark pine', (0.120, 0.062, 0.034), grey=0.34, hewn=0.003)
    wheel_wood, iron = F.timber('zelkova', (0.165, 0.098, 0.055), grey=0.42, mud=0.9), F.iron('black iron', (0.040, 0.036, 0.034), rust=0.3)
    bamboo, paper = F.timber('bamboo', (0.400, 0.255, 0.105), grey=0.08, hewn=0, mud=0), F.canvas('paper', (0.560, 0.510, 0.400), stains=0.4)
    feather, black, hemp = F.canvas('feather', (0.230, 0.175, 0.115), stains=0.3), F.flat('hole', (0.006, 0.005, 0.005)), F.rope('fuse', (0.520, 0.480, 0.390))
    Z = UNDER + 0.05

    # --- The body: two long beams that are its shafts as well, boards in front, two round bars behind, all carried by two broad posts
    for s in (1, -1):
        outline = [(0.0, -0.040), (0.03, -0.050), (1.18, -0.050), (2.31, -0.010), (2.31, 0.040), (2.28, 0.050), (0.03, 0.050), (0.0, 0.040)]
        shaft = slab([(a, b) for a, b in outline], 0.090, pine, bevel=0.008, rough=0.003, seed=4 + s, name='shaft')
        plate = put_tall(sheet([(math.cos(a) * 0.055, math.sin(a) * 0.036) for a in (k * math.pi / 3 for k in range(6))], 0.004, iron, bevel=0.001)[0].tall, Matrix.Identity(4))
        w.add('frame', shaft, along((s * 0.3225, FRONT, Z), (s * 0.3225, GRIPS, Z), (0, 0, 1)) @ R(90, 'Z'))
        w.add('frame', [Bit(lonely(sheet([(-0.055, -0.036), (0.055, -0.036), (0.055, 0.036), (-0.055, 0.036)], 0.003, iron, bevel=0.0)[0]), plate + put_tall(beam(0.030, 0.014, 0.006, black, rough=0, bevel=0.002)[0].tall, Matrix.Identity(4)) + heads([(math.cos(a) * 0.043, math.sin(a) * 0.028, 0.004) for a in (k * 2 * math.pi / 5 for k in range(5))], (0, 0, 1), 0.010, iron, 'dome'), 'forged', None)],
              T((s * 0.3675, -0.42, Z)) @ Matrix((Vector((0, s, 0)), Vector((0, 0, 1)), Vector((s, 0, 0)))).transposed().to_4x4())
    edge = beam(0.100, 0.085, 0.735, pine, name='front beam', bevel=0.008, rough=0.003)
    for x in (-0.21, 0.0, 0.21):
        edge[0].tall += put_tall(beam(0.030, 0.004, 0.10, iron, rough=0, bevel=0.002)[0].tall, T((0.0, 0.0, 0.3675 + x - 0.05)) @ T((0, 0.0435, 0))) + put_tall(beam(0.016, 0.006, 0.055, black, rough=0, bevel=0.001)[0].tall, T((0, 0.0440, 0.3675 + x - 0.0275)))
    w.add('frame', edge, along((0.3675, FRONT + 0.04, Z), (-0.3675, FRONT + 0.04, Z), (0, 0, 1)) @ R(90, 'Z'))
    for i in range(5): w.add('frame', beam(0.128, 0.022, 0.56, pine, name='floor', bevel=0.004, rough=0.002, seed=i * 1.7, far='low' if i % 2 else None), along((-0.28, -0.645 + 0.132 * i, Z + 0.010), (0.28, -0.645 + 0.132 * i, Z + 0.010), (0, 0, 1)))
    ring = rod([(0.030 * math.cos(a), 0, 0.030 * math.sin(a)) for a in (2 * math.pi * i / 9 for i in range(10))], 0.004, iron, 'forged', 4, far=False, name='ring')
    w.add('frame', ring, T((0, -0.50, Z + 0.025)) @ R(75, 'X'))
    for y, z, r in ((1.44, Z + 0.062, 0.0175), (0.62, UNDER - 0.022, 0.0175)): w.add('frame', rod([(-0.475, y, z), (0.475, y, z)], r, dark, 'timber', 6, far=y > 1 and True, name='cross bar'))
    for s in (1, -1):
        post = beam(0.060, 0.234, 0.547, dark, name='post', bevel=0.007, rough=0.003)
        w.add('frame', post, T((s * 0.285, 0.0, WHEEL + 0.041)))
    for x in (-0.168, 0.0, 0.168): w.add('frame', beam(0.166, 0.022, 0.50, pine, name='panel board', bevel=0.004, rough=0.003, seed=x * 20, far='low' if x == 0 else None), T((x, -0.085, WHEEL + 0.065)))
    for z, d in ((WHEEL + 0.085, 0.085), (UNDER - 0.045, 0.070)): w.add('frame', beam(0.045, d, 0.52, dark, name='rail', bevel=0.005, rough=0.002, far=None), along((-0.26, -0.105, z), (0.26, -0.105, z), (0, 0, 1)) @ R(90, 'Z'))
    w.add('frame', beam(0.030, 0.030, 0.50, dark, name='stile', bevel=0.004, rough=0.002, far=None), T((0, -0.105, WHEEL + 0.065)))

    # Axle and wheels: fifteen flat spokes, a rim of short bent pieces, no iron on it
    w.add('frame', beam(0.115, 0.075, 0.56, dark, name='axle bed', bevel=0.008, far=None), along((-0.28, 0, WHEEL + 0.012), (0.28, 0, WHEEL + 0.012), (0, 0, 1)) @ R(90, 'Z'))
    axle = turned([(0.0, -0.656), (0.024, -0.656), (0.0275, -0.645), (0.0275, 0.645), (0.024, 0.656), (0.0, 0.656)], dark, 'timber', 7, 4, far=True, name='axle', bevel=0.002)
    for s in (1, -1): axle[0].tall += put_tall(rod([(0, -0.05, s * 0.545), (0, 0.05, s * 0.545)], 0.006, iron, far=False)[0].tall, Matrix.Identity(4))
    w.add('axle', axle, along((0, 0, WHEEL), (1, 0, WHEEL)))
    wheel = spoked(WHEEL, wheel_wood, iron, 15, 0.100, 0.25, (0.060, 0.045), 0.0, 0.0, (0.060, 0.030), 'timber', far_spokes=6, name='wheel', steps=22) if False else plain_wheel(wheel_wood, dark)
    w.mirrored('axle', wheel, T((0.390, 0, WHEEL)))

    # --- The board: a box of a hundred little blocks with a hole each, between two uprights, on a cross beam with blocks
    m = board()
    top = HOLE * 6 + HOLE / 2
    face = []
    for side, z, dark_ in ((1, 0.116, True), (-1, -0.116, True)):
        for r in range(ROWS):
            for i in holes(r):
                c = T(((i - 7) * HOLE, (6 - r) * HOLE, z)) @ (Matrix.Identity(4) if side > 0 else R(180, 'X'))
                face += put_tall(turned([(0.0262, 0.0), (0.0240, 0.0035), (0.0232, 0.0), (0.0228, -0.004), (0.0, -0.005)], pine, far=False, bevel=0, high_steps=18, name='hole')[0].tall, c)
                face += put_tall(turned([(0.0222, 0.0008), (0.0, 0.0008)], black, far=False, bevel=0, high_steps=16, name='hole')[0].tall, c)
    block = beam(15 * HOLE, 0.228, top + HOLE / 2, pine, name='board', bevel=0.003, rough=0.001, seed=3)
    bpy.data.objects.remove(block[0].tall.pop())
    for side in (1, -1):  # blocks side by side, for the lines between them
        for r in range(ROWS):
            for i in range(15):
                if r == 6 and 5 <= i <= 9: continue
                face += put_tall(beam(HOLE - 0.0016, HOLE - 0.0016, 0.010, pine, bevel=0.0012, rough=0, seed=r * 15 + i + side)[0].tall, T(((i - 7) * HOLE, (6 - r) * HOLE, side * 0.1145 - 0.005)))
    face += put_tall(beam(5 * HOLE, HOLE - 0.002, 0.228, pine, bevel=0.002, rough=0)[0].tall, T((0, 0, -0.114)))
    face += put_tall(beam(15 * HOLE, 0.222, top + HOLE / 2, pine, bevel=0.003, rough=0.001)[0].tall, T((0, -HOLE / 2, 0)) @ R(-90, 'X'))
    block[0].low.matrix_world = T((0, -HOLE / 2, 0)) @ R(-90, 'X') @ block[0].low.matrix_world
    block[0].tall = face
    w.add('frame', block, m)
    for s in (1, -1):
        w.add('frame', beam(0.022, 0.236, top + HOLE / 2 + 0.02, dark, name='side board', bevel=0.004, rough=0.002, far=None), m @ T((s * (7.5 * HOLE + 0.011), -HOLE / 2, 0)) @ R(-90, 'X'))
        upright = slab([(0.0, -0.070), (0.53, -0.070), (0.575, 0.0), (0.53, 0.070), (0.0, 0.070)], 0.050, dark, bevel=0.005, rough=0.002, seed=s, name='upright')
        w.add('frame', upright, m @ T((s * (7.5 * HOLE + 0.050), -0.155, 0.01)) @ Matrix((Vector((0, 0, 1)), Vector((1, 0, 0)), Vector((0, 1, 0)))).transposed().to_4x4())
    for z, d in ((0.055, 0.075), (-0.060, 0.075)): w.add('frame', beam(d, 0.052, 15 * HOLE + 0.05, dark, name='top rail', bevel=0.006, rough=0.002), m @ along((-(7.5 * HOLE + 0.025), top + 0.028, z), (7.5 * HOLE + 0.025, top + 0.028, z), (0, 1, 0)))
    w.add('frame', beam(0.215, 0.022, 15 * HOLE + 0.02, dark, name='lower board', bevel=0.004, rough=0.002, far=None), m @ along((-(7.5 * HOLE + 0.01), -HOLE / 2 - 0.014, 0), (7.5 * HOLE + 0.01, -HOLE / 2 - 0.014, 0), (0, 1, 0)))
    foot = beam(0.120, 0.070, 1.06, dark, name='foot beam', bevel=0.007, rough=0.003)
    w.add('frame', foot, m @ along((-0.53, -0.165, 0.005), (0.53, -0.165, 0.005), (0, 1, 0)))
    for x in (-0.33, -0.11, 0.11, 0.33): w.add('frame', beam(0.055, 0.110, 0.075, pine, name='little block', bevel=0.004, rough=0.002, far=None), m @ T((x, -0.130, 0.0)) @ R(-90, 'X'))

    # --- A hundred arrows: bamboo with a tube of paper behind the head, the head just outside of its hole, feathers at the far end
    def arrow():
        tail = rod([(0, 0, 0.02), (0, 0, -1.15)], 0.0066, bamboo, 'timber', 3, far=False, name='arrow')
        tail[0].tall += put_tall(turned([(0.0150, -0.09), (0.0160, -0.085), (0.0160, 0.105), (0.0120, 0.112), (0.0, 0.113)], paper, far=False, bevel=0, high_steps=10)[0].tall, Matrix.Identity(4))
        tip_ = turned([(0.0165, -0.118), (0.0165, 0.118), (0.0110, 0.126), (0.0125, 0.145), (0.0, 0.190)], iron, 'forged', 4, far=False, name='arrow head', bevel=0, sharp=50)
        tip_[0].tall += put_tall(turned([(0.0168, -0.118), (0.0168, 0.118), (0.0, 0.1185)], paper, far=False, bevel=0, high_steps=10)[0].tall, Matrix.Identity(4))
        vane = sheet([(-0.026, 0.0), (0.0, 0.03), (0.026, 0.0), (0.024, 0.15), (0.0, 0.165), (-0.024, 0.15)], 0.0016, feather, 'canvas', bevel=0, name='feathers', far=None)
        put(vane, T((0, 0, -1.15)) @ R(90, 'X'))
        return tail + tip_ + vane
    places = []
    for r in range(ROWS):
        for i in holes(r): places.append((m @ T(((i - 7) * HOLE, (6 - r) * HOLE, 0)) @ R((i * 47 + r * 31) % 90 - 45, 'Z'), f'row{r}'))
    first = places[0][0]
    w.add('row0', arrow(), first, copies=[(p @ first.inverted(), b) for p, b in places[1:]])
    # Far away they are a few dark combs
    for r in (0, 2, 4, 6):
        comb = sheet([(-7 * HOLE, 0), (7 * HOLE, 0), (7 * HOLE, 1.02), (-7 * HOLE, 1.02)], 0.012, bamboo, 'timber', bevel=0, name=f'comb {r}', far='low')
        w.add(f'row{r}', only_far(comb), m @ T((0, (6 - r) * HOLE, -1.15)) @ R(90, 'X'))

    # --- The staff with the cord, the prop under the shafts, and the next arrows in their tray on the ground
    staff = rod([(0, 0, 0.0), (0, 0, CORD)], 0.0115, bamboo, 'timber', 5, far=False, name='staff')
    staff += rod([(0, 0, CORD - 0.16), (0.018, 0, CORD - 0.06), (0.004, 0.004, CORD + 0.02), (0.030, 0.004, CORD + 0.065)], 0.0075, hemp, 'hemp', 4, far=False, name='match cord', low_step=0.05)
    staff += turned([(0.0, 0.0), (0.0095, 0.004), (0.008, 0.016), (0.0, 0.020)], F.flat('ember', (0.90, 0.16, 0.02), 0.9), 'timber', 5, far=False, bevel=0, name='ember')
    put(staff[-1:], T((0.030, 0.004, CORD + 0.062)))
    w.add('staff', staff, T(STAFF))
    for s in (1, -1): w.add('prop', beam(0.050, 0.055, 0.31, dark, name='prop leg', bevel=0.005, rough=0.003), along((s * 0.34, 1.30, 0.0), (s * 0.30, 1.30, 0.30)))
    w.add('prop', beam(0.060, 0.060, 0.86, dark, name='prop beam', bevel=0.006, rough=0.003), along((-0.43, 1.30, 0.325), (0.43, 1.30, 0.325), (0, 0, 1)))
    for s in (1, -1): w.add('stores', beam(0.030, 0.17, 1.30, pine, name='tray side', bevel=0.004, rough=0.003), along((s * 0.455, 2.02, 0.105), (s * 0.455, 3.32, 0.105), (0, 0, 1)))
    for y in (2.03, 3.31): w.add('stores', beam(0.030, 0.17, 0.88, pine, name='tray end', bevel=0.004, rough=0.003, far=None), along((-0.44, y, 0.105), (0.44, y, 0.105), (0, 0, 1)))
    w.add('stores', beam(0.88, 0.020, 1.28, pine, name='tray floor', bevel=0.003, rough=0.002), along((0, 2.03, 0.035), (0, 3.31, 0.035), (0, 0, 1)))
    lying = arrow()
    flat = [(T(((i - 7) * HOLE + 0.006 * math.sin(i * 5 + j), 2.18 + 0.02 * math.sin(i * 3 + j * 2), 0.066 + 0.033 * j)) @ R(90, 'X') @ R((i * 53 + j * 29) % 90 - 45, 'Z'), 'stores') for j in range(2) for i in range(15)]
    w.add('stores', lying, flat[0][0], copies=[(p @ flat[0][0].inverted(), b) for p, b in flat[1:]])


def lonely(bit):
    """The low mesh of a piece, without its tall ones"""
    for t in bit.tall: bpy.data.objects.remove(t)
    return bit.low


def only_far(bits):
    """A piece that is there from afar alone: the near one is folded up to nothing"""
    for b in bits:
        b.far = mesh_copy(b.low)
        for v in b.low.data.vertices: v.co = v.co * 0.0005
        for t in b.tall:
            for v in t.data.vertices: v.co = v.co * 0.0005
    return bits


def mesh_copy(thing):
    o = thing.copy()
    o.data = thing.data.copy()
    bpy.context.collection.objects.link(o)
    return o


def plain_wheel(wood, dark):
    """Around x, its outer side to +x"""
    lying = along((0, 0, 0), (1, 0, 0), (0, 0, 1))
    rim = turned([(WHEEL - 0.046, -0.030), (WHEEL - 0.003, -0.030), (WHEEL, -0.026), (WHEEL, 0.026), (WHEEL - 0.003, 0.030), (WHEEL - 0.046, 0.030)], wood, 'timber', 24, 11, 0.003, 0.03, closed=True, name='rim', bevel=0.003, sharp=25)
    black = F.flat('joint', (0.02, 0.014, 0.010))
    for k in range(8):
        for z in (-0.0305, 0.0305): rim[0].tall += put_tall(beam(0.0022, 0.003, 0.044, black, rough=0, bevel=0)[0].tall, R(45 * k + 8, 'Z') @ T((WHEEL - 0.045, 0, z)) @ R(90, 'Y'))
    nave = turned([(0.0, -0.125), (0.066, -0.125), (0.072, -0.118), (0.092, -0.040), (0.100, 0.0), (0.092, 0.040), (0.070, 0.118), (0.064, 0.125), (0.0, 0.125)], dark, 'timber', 10, 6, 0.004, 0.02, name='nave', bevel=0.003)
    nave[0].tall += put_tall(turned([(0.034, 0.1252), (0.0, 0.1252)], black, far=False, bevel=0)[0].tall, Matrix.Identity(4))
    spoke = beam(0.029, 0.062, WHEEL - 0.120, wood, name='spoke', taper=0.86, taper_d=0.80, bevel=0.005, rough=0.001)
    one = put(spoke, R(90, 'Y') @ T((0, 0, 0.085)) @ R(90, 'Z'))
    one[0].around = [R(24 * k, 'Z') for k in range(1, 15)]
    return put(rim + nave + one, lying)


from hwacha_crew import CREW, PICTURE, SKIN, TOUCH, clips, crew
