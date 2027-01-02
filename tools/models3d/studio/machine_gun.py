"""
Machine Gun, for everybody and for Germany: Maxim's water-cooled gun as the MG 08 of 1908 to 1918, armoured jacket, flash disc and telescope, on its four-legged iron sledge, with belt box, water can and hose.
Measured in photographs of the Canadian War Museum and of Rama; sheet: docs/ios-port/units/refs/Machine-Gun.md.
Three serve it: the gunner sits behind it on the ground, one kneels at the belt, one brings boxes.
Metres of the gun: x to its left, y to its rear, 0 under the front plate of the receiver.
"""
import math
import random
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import finish as F
from hard import *
from tank import put_all

MODEL, SCALE, MAN, AHEAD = 'Machine Gun', 0.610, 0.630, 0.05
AXIS = 0.77                                     # of the barrel, in the high setting
TRUNNION = Vector((0, -0.125, AXIS))
MUZZLE = Vector((0, -0.75, AXIS))
CRANK, BALL = Vector((-0.050, 0.37, AXIS - 0.026)), Vector((-0.068, 0.272, AXIS + 0.018))
HANDLE = Vector((0.050, 0.520, AXIS - 0.040))   # the middle of the left one
PIVOT = Vector((0.13, -0.12, 0.62))             # of a front leg
FOOT, SHOE = Vector((0.26, -0.71, 0.0)), Vector((0.28, 0.89, 0.0))
BOX, SPARE, SPARE_TURN = Vector((-0.30, 0.325, 0)), Vector((-0.58, 1.14, 0)), 12.0    # where the belt box stands, and the next one
CAN = Vector((-0.21, -0.82, 0))
BONES = {'frame': (None, (0, 0, 0.40)), 'gun': ('frame', tuple(TRUNNION)), 'muzzle': ('gun', (0, -0.60, AXIS)), 'crank': ('gun', tuple(CRANK)), 'legs': ('frame', (0, PIVOT.y, PIVOT.z)),
         'belt': (None, (-0.11, 0.11, 0.70)), 'box': (None, tuple(BOX)), 'spare': (None, tuple(SPARE)), 'can': (None, tuple(CAN)), 'heap': (None, (0, -0.30, 0))}


def feed_path(): return [(-0.030, 0.11, AXIS + 0.012), (-0.085, 0.11, AXIS + 0.006), (-0.118, 0.108, AXIS - 0.075), (-0.130, 0.104, 0.45), (-0.150, 0.100, 0.24), (-0.200, 0.100, 0.145), (-0.262, 0.112, 0.160), (-0.300, 0.150, 0.178), (-0.300, 0.230, 0.160)]


def belt(path, cloth, brass, lead, loaded=True, name='belt', every=0.021):
    """Cloth with a round in every loop, points to the front; the low one is a flat band with their picture"""
    line = _even([Vector(p) for p in path], every)
    tall = []
    for i, (p, d) in enumerate(line):
        side = Vector((0, 1, 0))
        out = d.cross(side).normalized()
        if loaded:
            at = Matrix((side, out, side.cross(out))).transposed().to_4x4()
            at.translation = p
            # z of a round along the gun, its point to the front (-y)
            round_ = put_all(turned([(0.0, 0.040), (0.0060, 0.040), (0.0060, 0.037), (0.0052, 0.036), (0.0060, 0.035), (0.0057, -0.010), (0.0042, -0.016), (0.0041, -0.021)], brass, far=False, bevel=0, steps=10)[0].tall, at @ R(90, 'Y'))
            point = put_all(turned([(0.0041, -0.020), (0.0038, -0.032), (0.0020, -0.042), (0.0, -0.045)], lead, far=False, bevel=0, steps=10)[0].tall, at @ R(90, 'Y'))
            tall += round_ + point
    b = bmesh.new()
    fine = _even([Vector(p) for p in path], every / 4)
    rows = []
    for i, (p, d) in enumerate(fine):
        out = d.cross(Vector((0, 1, 0))).normalized()
        wave = 0.0045 * abs(math.sin(math.pi * i / 4)) if loaded else 0.0
        rows.append([b.verts.new(p + Vector((0, y, 0)) + out * o) for y, o in ((-0.008, 0.0035 + wave), (0.034, 0.0035 + wave), (0.034, -0.0035 - wave), (-0.008, -0.0035 - wave))])
    for r, q in zip(rows, rows[1:]):
        for j in range(4): b.faces.new((r[j], r[(j + 1) % 4], q[(j + 1) % 4], q[j]))
    tall.append(mesh(b, name + ' cloth', cloth, sharp=50))
    b, rows = bmesh.new(), []
    wide = ((-0.044, 0.038) if loaded else (-0.008, 0.034))
    for p, d in _even([Vector(p) for p in path], 0.075):
        out = d.cross(Vector((0, 1, 0))).normalized() * (0.007 if loaded else 0.004)
        rows.append([b.verts.new(p + Vector((0, y, 0)) + out * o) for y, o in ((wide[0], 1), (wide[1], 1), (wide[1], -1), (wide[0], -1))])
    for r, q in zip(rows, rows[1:]):
        for j in range(4): b.faces.new((r[j], r[(j + 1) % 4], q[(j + 1) % 4], q[j]))
    b.faces.new(list(reversed(rows[0])))
    b.faces.new(rows[-1])
    low = mesh(b, name, sharp=60)
    return [Bit(low, tall, 'canvas', 'low' if loaded else None)]


def _even(points, step):
    """[(place, direction)] at even distances along a smooth line through the points"""
    from hard import _smooth_path
    line = [Vector(p) for p in _smooth_path(points, step / 3)]
    far = [0.0]
    for a, b in zip(line, line[1:]): far.append(far[-1] + (b - a).length)
    n = max(2, round(far[-1] / step))
    out, j = [], 0
    for i in range(n + 1):
        s = far[-1] * i / n
        while j < len(line) - 2 and far[j + 1] < s: j += 1
        k = (s - far[j]) / max(1e-9, far[j + 1] - far[j])
        out.append((line[j].lerp(line[j + 1], min(1, k)), (line[j + 1] - line[j]).normalized()))
    return out


def curved(outline, each=5):
    """The same outline without corners, [each] points for one"""
    n, out = len(outline), []
    for i in range(n):
        a, b, c, d = (Vector((*outline[(i + k) % n], 0)) for k in (-1, 0, 1, 2))
        for j in range(each):
            t = j / each
            p = 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - 3 * c + d - a) * t ** 3)
            out.append((p.x, p.y))
    return out


def box_(look, dark, name='belt box', open_=False):
    """For a belt of 250: brown sheet iron, a lid with hinges, a handle that folds down. It stands on z 0, long along y"""
    b = beam(0.080, 0.410, 0.165, look, 'armour', name=name, bevel=0.005, rough=0.0006)
    rim = [hoop(0.080, 0.410, z, 0.012, 0.0015, look) for z in (0.146, 0.006)]
    add_tall(b[0], *rim)
    for s in (1, -1):
        for z in (0.040, 0.118): add_tall(b[0], *rod([(s * 0.040, -0.165, z), (s * 0.040, 0.165, z)], 0.0032, look, far=False)[0].tall)
        add_tall(b[0], *put_all(beam(0.010, 0.030, 0.030, dark, rough=0, bevel=0.002)[0].tall, T((0, s * 0.2055, 0.125))))
    b += put(rod([(0, -0.085, 0.166), (0, -0.080, 0.186), (0, 0.080, 0.186), (0, 0.085, 0.166)], 0.0065, dark, 'forged', 5, far=False, name='box handle', low_step=0.06), Matrix.Identity(4))
    return b


def build(w, field=(0.066, 0.070, 0.038)):
    green = F.paint('field green', field, rough=0.60, under=(0.15, 0.060, 0.034), bare=(0.13, 0.122, 0.115), chips=0.50, dust=0.22, mud=0.9, height=0.30, cast=0.0006)
    coat = F.paint('armour paint', tuple(c * s for c, s in zip(field, (1.12, 1.0, 0.95))), rough=0.60, under=(0.14, 0.075, 0.045), chips=0.35, dust=0.25, mud=0.0, cast=0.0009)
    blued = F.iron('blued steel', (0.024, 0.026, 0.031), rough=0.36, rust=0.10, mud=0.0, dust=0.12, beaten=0, worn=(0.20, 0.20, 0.21))
    steel, black = F.iron('bright steel', (0.19, 0.185, 0.175), rough=0.34, rust=0.08, mud=0, beaten=0), F.flat('black', (0.006, 0.006, 0.006))
    shod = F.iron('shoes', (0.075, 0.070, 0.064), rust=0.5, mud=0.8, height=0.12)
    brown = F.paint('box paint', (0.066, 0.047, 0.034), rough=0.58, under=(0.13, 0.055, 0.03), chips=0.6, dust=0.3, mud=0.8, height=0.15, cast=0.0005)
    wood = F.timber('walnut', (0.155, 0.072, 0.034), grey=0.05, hewn=0, mud=0, cracks=0.3)
    brass, lead = F.bronze('cartridge brass', (0.66, 0.46, 0.18), patina=(0.42, 0.28, 0.10), green=0.0, rough=0.28), F.bronze('bullet', (0.50, 0.33, 0.20), patina=(0.33, 0.2, 0.12), green=0.0, rough=0.34)
    cloth, leather, hose, glass = F.canvas('belt cloth', (0.50, 0.43, 0.31), stains=0.5), F.canvas('pad leather', (0.085, 0.048, 0.028), stains=0.4), F.rubber('hose', (0.040, 0.030, 0.026), mud=0.5, height=0.1), F.flat('glass', (0.02, 0.03, 0.035), 0.06)
    fore = along((0, 0, AXIS), (0, -1, AXIS))      # z along the barrel, 0 at the front plate of the receiver

    # --- The gun: jacket full of water, the armour over its front half with the upright plate, caps, the cone that hides the flame
    jacket = turned([(0.0, -0.002), (0.0575, -0.002), (0.0575, 0.566), (0.0625, 0.568), (0.0625, 0.578), (0.0, 0.578)], blued, 'forged', 14, 8, name='jacket', bevel=0.002, tolerance=0.004)
    for z0, z1 in ((0.098, 0.152),):
        jacket[0].tall += put_all(turned([(0.0575, z0), (0.0640, z0 + 0.002), (0.0640, z1 - 0.002), (0.0575, z1)], blued, far=False, bevel=0.001)[0].tall, Matrix.Identity(4))
    cap = put_all(turned([(0.011, 0.055), (0.011, 0.066), (0.0, 0.067)], blued, far=False, bevel=0.001, steps=6)[0].tall, T((0, 0, 0.040)) @ R(-90, 'X'))
    jacket[0].tall += cap
    w.add('gun', jacket, fore)
    armour = turned([(0.0, 0.205), (0.0700, 0.205), (0.0700, 0.571), (0.0640, 0.573), (0.0, 0.573)], coat, 'armour', 14, 8, name='armour', bevel=0.0015, tolerance=0.004)
    armour[0].tall += heads([(math.cos(a) * 0.070, math.sin(a) * 0.070, z) for z in (0.222, 0.555) for a in (2 * math.pi * (k + 0.5) / 9 for k in range(9))], (0, 0, 1), 0.004, coat, 'dome')
    armour[0].tall += put_all(beam(0.030, 0.006, 0.34, coat, rough=0, bevel=0.0015)[0].tall, T((0, 0.0705, 0.215)))   # its seam, below
    w.add('gun', armour, fore)
    shield = slab([(AXIS - 0.045, -0.082), (AXIS + 0.060, -0.086), (AXIS + 0.120, -0.078), (AXIS + 0.168, -0.050), (AXIS + 0.190, -0.022), (AXIS + 0.190, 0.022), (AXIS + 0.168, 0.050), (AXIS + 0.120, 0.078), (AXIS + 0.060, 0.086), (AXIS - 0.045, 0.082)], 0.006, coat, 'armour', bevel=0.0015, rough=0.0005, name='upright plate')
    shield[0].tall += put_all(slab([(AXIS + 0.100, -0.008), (AXIS + 0.100, 0.008), (AXIS + 0.155, 0.011), (AXIS + 0.155, -0.011)], 0.0075, black, rough=0, bevel=0)[0].tall, Matrix.Identity(4))
    shield[0].tall += heads([(s * 0.060, -0.0035, AXIS + z) for s in (1, -1) for z in (0.02, 0.085)], (0, -1, 0), 0.010, coat, 'dome')
    w.add('gun', shield, T((0, -0.205, 0)))
    for y, r in ((-0.53, 0.070), (-0.045, 0.0575)):
        w.add('gun', turned([(0.012, 0.0), (0.012, 0.010), (0.007, 0.012), (0.007, 0.018), (0.0, 0.019)], blued, 'forged', 6, far=False, name='filling cap', bevel=0.001), T((0, y, AXIS + r - 0.002)))
    w.add('gun', turned([(0.010, 0.0), (0.010, 0.022), (0.014, 0.024), (0.014, 0.034), (0.0, 0.035)], blued, 'forged', 6, far=False, name='hose joint', bevel=0.001), T((0, -0.515, AXIS - 0.066)) @ R(180, 'X'))
    w.add('muzzle', turned([(0.0, 0.57), (0.0150, 0.57), (0.0150, 0.600), (0.0185, 0.603), (0.0185, 0.632), (0.0150, 0.636), (0.0160, 0.660), (0.0245, 0.745), (0.0225, 0.746), (0.013, 0.665), (0.0, 0.665)], blued, 'forged', 9, 5, name='muzzle', bevel=0.0008, tolerance=0.004), fore)
    disc = turned([(0.016, 0.655), (0.070, 0.655), (0.071, 0.657), (0.070, 0.659), (0.016, 0.659)], coat, 'armour', 13, 7, name='flash disc', bevel=0)
    w.add('gun', disc, fore)

    # --- The box behind it, of two riveted plates; what is on its sides, its lid and its back
    body = beam(0.088, 0.168, 0.467, blued, 'forged', name='receiver', bevel=0.003, rough=0.0003)
    at = along((0, 0, AXIS - 0.041), (0, 0.467, AXIS - 0.041), (0, 0, 1))
    def onto_box(things): return add_tall(body[0], *[_moved(t, at.inverted()) for t in things])
    for s in (1, -1):
        onto_box(heads([(s * 0.0445, y, AXIS + z) for y, z in ((0.018, 0.025), (0.018, -0.108), (0.449, 0.025), (0.449, -0.108), (0.235, -0.112), (0.12, -0.112), (0.34, -0.112))], (s, 0, 0), 0.013, blued, 'dome'))
        onto_box(put_all(slab([(-0.125, 0.455), (0.040, 0.455), (0.040, 0.425), (0.022, 0.420), (-0.108, 0.420), (-0.125, 0.430)], 0.003, blued, rough=0, bevel=0.001)[0].tall, T((s * 0.0450, 0, AXIS)) @ R(90, 'Z')))
        onto_box(put_all(beam(0.004, 0.125, 0.064, black, rough=0, bevel=0)[0].tall, T((s * 0.0435, 0.110, AXIS - 0.022))))
        onto_box(put_all(beam(0.010, 0.080, 0.014, steel, rough=0, bevel=0.002)[0].tall, T((s * 0.0455, 0.110, AXIS + 0.024))))
        onto_box(put_all(turned([(0.010, -0.045), (0.010, 0.045), (0.0, 0.046)], steel, far=False, bevel=0.001)[0].tall, T((s * 0.0475, 0.110, AXIS - 0.018)) @ R(90, 'X')))
    w.add('gun', body, at)
    lid = beam(0.092, 0.010, 0.430, blued, 'forged', name='lid', bevel=0.002, rough=0, far=None)
    w.add('gun', lid, along((0, 0.030, AXIS + 0.046), (0, 0.460, AXIS + 0.046), (0, 0, 1)))
    leaf = beam(0.030, 0.014, 0.145, blued, 'forged', name='sight', bevel=0.002, rough=0, far=None)
    add_tall(leaf[0], *put_all(beam(0.044, 0.018, 0.020, steel, rough=0, bevel=0.002)[0].tall, T((0, 0.004, 0.050))))
    w.add('gun', leaf, along((0, 0.230, AXIS + 0.058), (0, 0.375, AXIS + 0.058), (0, 0, 1)))
    spring = slab([(AXIS - 0.044, 0.375), (AXIS - 0.032, 0.412), (AXIS - 0.002, 0.422), (AXIS + 0.024, 0.400), (AXIS + 0.028, 0.355), (AXIS + 0.014, 0.060), (AXIS + 0.008, 0.032), (AXIS - 0.012, 0.032), (AXIS - 0.018, 0.060)], 0.028, blued, 'forged', bevel=0.007, rough=0.0003, name='spring cover', far=None)
    w.add('gun', spring, T((0.058, 0, 0)) @ R(90, 'Z'))
    # Crank at the right: an S of steel with a ball, its stop behind it
    arm = [(CRANK.z - 0.014, 0.400), (CRANK.z + 0.008, 0.400), (CRANK.z + 0.015, 0.370), (CRANK.z + 0.012, 0.335), (BALL.z + 0.012, 0.300), (BALL.z + 0.008, 0.268), (BALL.z - 0.008, 0.272), (BALL.z - 0.014, 0.300), (CRANK.z - 0.010, 0.330), (CRANK.z - 0.016, 0.370)]
    w.add('crank', slab(curved(arm), 0.010, blued, 'forged', bevel=0.0025, rough=0, name='crank arm', far=None, low=arm), T((CRANK.x - 0.008, 0, 0)) @ R(90, 'Z'))
    w.add('crank', turned([(0.0, -0.020), (0.012, -0.016), (0.0175, -0.004), (0.0165, 0.008), (0.009, 0.017), (0.0, 0.0185)], steel, 'forged', 8, far=False, name='crank ball', bevel=0), T(BALL) @ R(90, 'Y'))
    w.add('crank', turned([(0.014, 0.0), (0.014, 0.018), (0.012, 0.021), (0.0, 0.021)], blued, 'forged', 8, far=False, name='crank hub', bevel=0.001), T((CRANK.x + 0.002, CRANK.y, CRANK.z)) @ R(-90, 'Y'))
    hook = [(CRANK.z - 0.012, 0.445), (CRANK.z + 0.014, 0.446), (CRANK.z + 0.034, 0.424), (CRANK.z + 0.044, 0.398), (CRANK.z + 0.050, 0.392), (CRANK.z + 0.046, 0.410), (CRANK.z + 0.030, 0.412), (CRANK.z + 0.004, 0.420)]
    stop = slab(curved(hook), 0.009, blued, 'forged', bevel=0.002, rough=0, name='crank stop', far=None, low=hook)
    stop[0].tall += put_all(turned([(0.021, 0.0), (0.021, 0.006), (0.018, 0.007), (0.013, 0.007), (0.013, 0.016), (0.008, 0.019), (0.0, 0.019)], blued, far=False, bevel=0.0008)[0].tall, T((0.432, 0, CRANK.z)) @ R(-90, 'X'))
    w.add('gun', stop, T((-0.050, 0, 0)) @ R(90, 'Z'))
    onto_box(put_all(beam(0.004, 0.050, 0.014, black, rough=0, bevel=0)[0].tall, T((-0.0435, 0.398, CRANK.z + 0.004))))
    # The two handles, their irons, and the trigger between them
    for s in (1, -1):
        grip = turned([(0.0, -0.062), (0.013, -0.062), (0.0145, -0.045), (0.0150, 0.0), (0.0145, 0.045), (0.013, 0.062), (0.0, 0.062)], wood, 'timber', 7, 4, name='handle', bevel=0.001)
        for z in (-0.064, 0.064, 0.0): grip[0].tall += put_all(turned([(0.0135 if z else 0.0152, -0.006), (0.0172 if z else 0.0160, -0.004), (0.0172 if z else 0.0160, 0.004), (0.0135 if z else 0.0152, 0.006)], blued, far=False, bevel=0.0008)[0].tall, T((0, 0, z)))
        w.add('gun', grip, T((s * HANDLE.x, HANDLE.y, HANDLE.z)))
        for z in (-0.068, 0.068): w.add('gun', rod([(s * 0.036, 0.462, HANDLE.z + z), (s * HANDLE.x, 0.495, HANDLE.z + z), (s * HANDLE.x, HANDLE.y + 0.004, HANDLE.z + z)], 0.0075, blued, 'forged', 4, far=False, name='handle iron', low_step=0.05))
    w.add('gun', slab([(HANDLE.z - 0.050, -0.010), (HANDLE.z + 0.040, -0.012), (HANDLE.z + 0.058, -0.022), (HANDLE.z + 0.058, 0.022), (HANDLE.z + 0.040, 0.012), (HANDLE.z - 0.050, 0.010)], 0.007, blued, 'forged', bevel=0.002, rough=0, name='trigger', far=None), T((0, 0.492, 0)))
    # Telescope on the left of the lid
    w.add('gun', beam(0.026, 0.062, 0.060, blued, 'forged', name='telescope foot', bevel=0.004, rough=0, far=None, taper=0.7, taper_d=0.45), T((0.030, 0.415, AXIS + 0.050)))
    tele = turned([(0.0, -0.085), (0.013, -0.085), (0.017, -0.070), (0.017, -0.040), (0.021, -0.034), (0.021, 0.020), (0.017, 0.026), (0.017, 0.066), (0.020, 0.072), (0.020, 0.095), (0.0, 0.096)], coat, 'armour', 8, far=False, name='telescope', bevel=0.001)
    for z in (-0.0855, 0.0965): tele[0].tall += put_all(turned([(0.0115, -0.001), (0.0115, 0.001), (0.0, 0.001)], glass, far=False, bevel=0)[0].tall, T((0, 0, z)))
    w.add('gun', tele, T((0.030, 0.420, AXIS + 0.128)) @ R(90, 'X'))
    w.add('gun', turned([(0.0, 0.0), (0.0185, 0.0), (0.0195, 0.004), (0.0195, 0.016), (0.0, 0.018)], blued, 'forged', 8, far=False, name='drum', bevel=0.001), T((0.050, 0.420, AXIS + 0.128)) @ R(90, 'Y'))

    # --- Sledge: two side plates with their rows of holes, joined by the cradle; legs, runners, elevating gear
    fan = [(0.430, -0.005), (0.560, 0.010), (0.700, -0.010), (AXIS + 0.005, -0.070), (AXIS + 0.016, -0.125), (AXIS + 0.006, -0.180), (0.755, -0.235), (0.712, -0.290), (0.650, -0.328), (0.585, -0.340), (0.522, -0.325), (0.472, -0.285), (0.436, -0.225), (0.415, -0.140)]
    for s in (1, -1):
        side = slab(curved(fan), 0.012, green, 'armour', bevel=0.003, rough=0.0005, name='side plate', low=fan)
        kidney = [(0.500, -0.060), (0.560, -0.040), (0.640, -0.055), (0.690, -0.100), (0.690, -0.170), (0.655, -0.225), (0.600, -0.245), (0.545, -0.225), (0.505, -0.160)]
        side[0].tall += put_all(slab(curved(kidney), 0.021, green, bevel=0.007, rough=0)[0].tall, Matrix.Identity(4))
        for i in range(12):
            a = math.radians(-52 + 15.0 * i)          # round the middle of the fan, from behind below to the top
            c = Vector((0, -0.140 - 0.165 * math.cos(a), 0.600 + 0.150 * math.sin(a)))
            hole = put_all(turned([(0.0, -0.0066), (0.0085, -0.0066), (0.0085, 0.0066), (0.0, 0.0066)], black, far=False, bevel=0)[0].tall, T((c.y, 0, c.z)) @ R(-math.degrees(a), 'Y') @ Matrix.Diagonal((0.8, 1, 1.7, 1)) @ R(90, 'X'))
            side[0].tall += hole
        side[0].tall += heads([(y, -0.0065 * 1, z) for y, z in ((-0.030, 0.455), (-0.030, 0.530))], (0, -1, 0), 0.014, green, 'dome') + heads([(y, 0.0065, z) for y, z in ((-0.030, 0.455), (-0.030, 0.530))], (0, 1, 0), 0.014, green, 'dome')
        w.add('frame', side, T((s * 0.130, 0, 0)) @ R(90, 'Z'))
        w.add('legs', turned([(0.0, -0.022), (0.021, -0.022), (0.021, 0.014), (0.012, 0.016), (0.012, 0.030), (0.0, 0.030)], green, 'armour', 7, far=False, name='pivot', bevel=0.0015), T((s * PIVOT.x, PIVOT.y, PIVOT.z)) @ R(90 * s, 'Y'))
        # Front leg: a pressed channel with a kink, a grip half way, a spade for a foot
        kink, foot = Vector((s * 0.158, -0.290, 0.510)), Vector((s * FOOT.x, FOOT.y + 0.015, 0.028))
        upper = beam(0.026, 0.056, (Vector((s * 0.144, PIVOT.y, PIVOT.z)) - kink).length + 0.02, green, 'armour', name='leg', bevel=0.005, rough=0.0004, taper_d=0.82)
        w.add('legs', upper, along((s * 0.146, PIVOT.y, PIVOT.z), kink, (0, 0, 1)))
        lower = beam(0.026, 0.048, (kink - foot).length + 0.015, green, 'armour', name='leg', bevel=0.005, rough=0.0004, taper_d=0.70)
        for u in (0.12, 0.34, 0.56): lower[0].tall += put_all(beam(0.029, 0.012, 0.09, black, rough=0, bevel=0.002)[0].tall, T((0, 0, u * 0.66)))
        w.add('legs', lower, along(kink, foot, (0, 0, 1)))
        w.add('legs', beam(0.014, 0.022, 0.120, green, 'armour', name='grip plate', bevel=0.003, rough=0, far=None), along(kink.lerp(foot, 0.30) + Vector((s * 0.020, 0, 0.012)), kink.lerp(foot, 0.62) + Vector((s * 0.020, 0, 0.012)), (0, 0, 1)))
        spade = slab([(-0.055, -0.020), (-0.045, -0.034), (0.030, -0.030), (0.045, -0.016), (0.045, 0.016), (0.030, 0.030), (-0.045, 0.034), (-0.055, 0.020)], 0.012, shod, 'forged', bevel=0.003, rough=0.0006, name='spade', far=None)
        w.add('legs', spade, along((s * FOOT.x, FOOT.y, 0.010), (s * FOOT.x * 1.08, FOOT.y - 0.2, 0.004), (0, 0, 1)))
        # Runner: U-iron that goes down to the rear, thinner at its end, with a shoe
        way = [Vector((s * 0.128, -0.100, 0.470)), Vector((s * 0.205, 0.360, 0.262)), Vector((s * 0.262, 0.690, 0.118)), Vector((s * SHOE.x, 0.850, 0.030))]
        for (a, b), (wide, high, thin) in zip(zip(way, way[1:]), ((0.036, 0.062, 1.0), (0.036, 0.062, 0.86), (0.026, 0.040, 0.85))):
            run = beam(wide, high, (b - a).length + 0.022, green, 'armour', name='runner', bevel=0.005, rough=0.0005, taper_d=thin)
            run[0].tall += put_all(beam(wide + 0.002, high * 0.50, (b - a).length * 0.90, green, rough=0, bevel=0.004)[0].tall, T((0, 0, (b - a).length * 0.05)))
            w.add('frame', run, along(a - (b - a).normalized() * 0.01, b, (0, 0, 1)))
        shoe = slab([(-0.040, -0.016), (0.030, -0.020), (0.052, -0.012), (0.052, 0.012), (0.030, 0.020), (-0.040, 0.016)], 0.034, shod, 'forged', bevel=0.006, rough=0.0006, name='shoe', far=None)
        w.add('frame', shoe, along((s * SHOE.x, SHOE.y - 0.030, 0.018), (s * SHOE.x * 1.05, SHOE.y + 0.2, 0.012), (0, 0, 1)))
        pad = beam(0.064, 0.036, 0.145, leather, 'canvas', name='pad', bevel=0.014, rough=0.0025)
        add_tall(pad[0], *[hoop(0.064, 0.036, z, 0.010, 0.0012, leather) for z in (0.025, 0.120)])
        w.add('frame', pad, along((s * 0.236, 0.520, 0.240), (s * 0.258, 0.655, 0.178), (0, 0, 1)))
    w.add('legs', rod([(-0.216, -0.500, 0.262), (-0.110, -0.545, 0.285), (0.110, -0.545, 0.285), (0.216, -0.500, 0.262)], 0.0085, green, 'armour', 4, far=False, name='leg strut', low_step=0.12))
    w.add('frame', turned([(0.0, -0.150), (0.020, -0.150), (0.020, 0.150), (0.0, 0.150)], green, 'armour', 7, far=False, name='cradle shaft', bevel=0.001), T((0, TRUNNION.y, AXIS - 0.090)) @ R(90, 'Y'))
    for s in (1, -1): w.add('frame', slab([(AXIS - 0.115, -0.165), (AXIS - 0.050, -0.160), (AXIS + 0.012, -0.145), (AXIS + 0.012, -0.105), (AXIS - 0.050, -0.090), (AXIS - 0.115, -0.085)], 0.014, green, 'armour', bevel=0.003, rough=0, name='cradle cheek', far=None), T((s * 0.078, 0, 0)) @ R(90, 'Z'))
    w.add('frame', beam(0.050, 0.030, 0.32, green, 'armour', name='cross iron', bevel=0.004, rough=0), along((-0.160, 0.110, 0.370), (0.160, 0.110, 0.370), (0, 0, 1)))
    w.add('frame', beam(0.044, 0.026, 0.46, green, 'armour', name='cross iron', bevel=0.004, rough=0, far=None), along((-0.230, 0.545, 0.180), (0.230, 0.545, 0.180), (0, 0, 1)))
    tool = beam(0.235, 0.165, 0.095, green, 'armour', name='tool box', bevel=0.006, rough=0.0005)
    add_tall(tool[0], *put_all(beam(0.245, 0.175, 0.012, green, rough=0, bevel=0.003)[0].tall, T((0, 0, 0.088))), *put_all(beam(0.030, 0.010, 0.030, blued, rough=0, bevel=0.002)[0].tall, T((0, 0.086, 0.060))))
    w.add('frame', tool, T((0, 0.425, 0.205)) @ R(-24, 'X'))
    w.add('frame', rod([(0, 0.110, 0.385), (0, 0.200, 0.560), (0, 0.222, AXIS - 0.128)], 0.0135, blued, 'forged', 5, far=False, name='elevating screw', low_step=0.10))
    arc = []
    for i in range(9):
        a = math.radians(200 + 9.0 * i)
        arc.append((AXIS + math.sin(a) * 0.36, TRUNNION.y - math.cos(a) * 0.36))
    band = arc + [(z + 0.026 * math.sin(math.radians(20 + 9 * (8 - i))), y - 0.026 * math.cos(math.radians(20 + 9 * (8 - i)))) for i, (z, y) in enumerate(reversed(arc))]
    scale_ = slab(band, 0.008, F.paint('scale paint', (0.52, 0.50, 0.42), rough=0.5, under=(0.1, 0.1, 0.1), chips=0.35, dust=0.2, mud=0, cast=0.0002), 'armour', bevel=0.001, rough=0, name='elevation arc', far=None)
    w.add('frame', scale_, T((-0.056, 0, 0)) @ R(90, 'Z'))
    knob = turned([(0.040, -0.007), (0.050, -0.006), (0.052, 0.0), (0.050, 0.006), (0.040, 0.007)], blued, 'forged', 11, closed=True, far=False, name='hand wheel', bevel=0.001)
    for a in (0, 60, 120): knob[0].tall += put_all(beam(0.007, 0.005, 0.088, blued, rough=0, bevel=0.001)[0].tall, R(a, 'Z') @ T((0, 0.044, 0)) @ R(90, 'X'))
    w.add('frame', knob, T((0.062, 0.200, 0.560)) @ R(90, 'Y'))

    # --- Belt, boxes, water can with its hose, brass in the grass
    w.add('belt', belt(feed_path(), cloth, brass, lead))
    w.add('belt', belt([(0.040, 0.11, AXIS + 0.004), (0.075, 0.11, AXIS + 0.004), (0.098, 0.110, AXIS - 0.050), (0.102, 0.112, AXIS - 0.150), (0.094, 0.116, AXIS - 0.245)], cloth, brass, lead, loaded=False, name='empty belt'))
    w.add('box', box_(brown, blued), T(BOX))
    w.add('spare', box_(brown, blued, 'next box'), T(SPARE) @ R(SPARE_TURN, 'Z'))
    can = beam(0.095, 0.165, 0.185, brown, 'armour', name='water can', bevel=0.010, rough=0.0006)
    add_tall(can[0], hoop(0.095, 0.165, 0.012, 0.014, 0.002, brown), hoop(0.095, 0.165, 0.170, 0.014, 0.002, brown), *put_all(beam(0.100, 0.004, 0.13, brown, rough=0, bevel=0.0015)[0].tall, T((0, 0.0825, 0.028)) @ R(0, 'Z')))
    w.add('can', can, T(CAN) @ R(-14, 'Z'))
    w.add('can', turned([(0.018, 0.0), (0.018, 0.016), (0.011, 0.018), (0.011, 0.034), (0.0, 0.035)], blued, 'forged', 6, far=False, name='spout', bevel=0.001), T(CAN + Vector((0.0, 0.040, 0.183))))
    w.add('can', rod([(0, -0.515, AXIS - 0.098), (0.004, -0.530, 0.52), (-0.010, -0.560, 0.33), (-0.060, -0.600, 0.16), (-0.145, -0.560, 0.10), (-0.200, -0.600, 0.20), (-0.160, -0.690, 0.300), (-0.190, -0.765, 0.290), (-0.210, -0.780, 0.215)], 0.0115, hose, 'rubber', 4, far=False, name='hose', low_step=0.10))
    rnd, heap = random.Random(8), []
    for i in range(40):
        x, y = rnd.gauss(0.0, 0.07), rnd.gauss(-0.30, 0.12)
        heap += put_all(turned([(0.0060, 0.0), (0.0060, 0.0015), (0.0052, 0.002), (0.0058, 0.004), (0.0055, 0.045), (0.0042, 0.050), (0.0042, 0.057), (0.003, 0.057)], brass, far=False, bevel=0, steps=8)[0].tall, T((x, y, 0.010 + 0.012 * math.exp(-(x ** 2 + (y + 0.30) ** 2) / 0.008))) @ R(rnd.uniform(0, 360), 'Z') @ R(90 + rnd.uniform(-12, 12), 'Y'))
    flat = mesh(_disc(0.17, 9, 0.0, 0.010), 'spent cases', sharp=180)
    flat.matrix_world = T((0.0, -0.30, 0.0))
    earth = mesh(_disc(0.17, 40, -0.01, 0.003), 'earth', F.canvas('earth', (0.085, 0.062, 0.040), stains=0.6), sharp=180)
    earth.matrix_world = T((0.0, -0.30, 0.0))
    w.add('heap', [Bit(flat, heap + [earth], 'bronze', None)])


def _moved(o, m):
    o.matrix_world = m @ o.matrix_world
    return o


def _disc(r, steps, z0, z1):
    from gatling import _disc as disc
    return disc(r, steps, z0, z1)


from machine_gun_crew import CREW, PICTURE, SKIN, FAR_MAN, TOUCH, clips, crew_of


def crew(k): return crew_of('any', k)
