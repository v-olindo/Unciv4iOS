"""
Anti-Aircraft Gun: the 40 mm Bofors, which nearly everybody had in the 1940s, as the American M1 on its M2 carriage: a long barrel with a trumpet at its mouth, a box behind it with two curved horns that the clips go
down between, two seats, a low cross on four jacks, four wheels that are off the ground while it stands.
Measured in a plate of the manual TM 9-252 whose camera could be recovered; sheet: docs/ios-port/units/refs/Anti-Aircraft-Gun.md.
Metres of the gun: x to its left, y to its rear, 0 on the ground under the pivot. The drawbar is in front: on the march it leads, and the gun is turned to point backwards.
"""
import math
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import finish as F
from hard import *
from onager import spun
from tank import handle, put_all

MODEL, SCALE, MAN, AHEAD = 'Anti-Aircraft Gun', 0.345, 0.440, 0.05
TRUNNION = Vector((0, 0, 1.23))
FLOOR = 0.55                                    # the platform that turns with the gun
SEAT = Vector((0.45, 0.26, 0.90))
CRANK, ARM = Vector((0.50, -0.26, 1.00)), 0.130  # of the left one, how long its handles are
LOADER = Vector((0.30, 0.66, FLOOR))
HORNS = Vector((0, 0.02, 1.37))                 # where a clip sits down on the box
CLIP, ROUND = 0.235, 0.447                      # four rounds high, one long
WHEEL, AXLE, TRACK = 0.405, 1.60, 0.735
UP = 0.355                                      # how much higher the carriage is on the road
BAR, PUSH = Vector((0, -2.10, 0.700)), Vector((0, 1.93, 0.520))  # what it is pulled and pushed by
RACK = Vector((-0.30, 0.90, 0.60))              # the clips at hand, on the platform behind
BONES = {'frame': (None, (0, 0, 0.30)), 'mount': ('frame', (0, 0, FLOOR)), 'gun': ('mount', tuple(TRUNNION)), 'tube': ('gun', (0, -1.0, TRUNNION.z)), 'clip': ('gun', tuple(HORNS)), 'crankL': ('mount', tuple(CRANK)), 'crankR': ('mount', (-CRANK.x, CRANK.y, CRANK.z)),
         'legLeft': ('frame', (0.90, 0, 0.30)), 'legRight': ('frame', (-0.90, 0, 0.30)), 'axleF': ('frame', (0, -AXLE, 0.42)), 'axleB': ('frame', (0, AXLE, 0.42)), 'drawbar': ('frame', (0, -1.17, 0.50)), 'next': (None, (0, 0, -2.0)), 'stores': (None, (-1.9, 1.5, 0))}


def clip(brass, shot, band, strip_):
    """Four rounds one above the other, points to -y, in their strip; 0 at the middle below"""
    out = []
    for i in range(4):
        r = turned([(0.0, 0.0), (0.031, 0.0), (0.031, 0.006), (0.0275, 0.008), (0.0285, 0.018), (0.0265, 0.235), (0.0205, 0.262), (0.0200, 0.311), (0.0195, 0.345), (0.0140, 0.415), (0.0060, 0.447), (0.0, 0.447)], brass, 'bronze', 7, 5, 0.006, 0.02, name='round', bevel=0.0006)
        for a, b, look in (((0.0203, 0.311), (0.0198, 0.345), shot), ((0.0198, 0.345), (0.0143, 0.415), shot), ((0.0143, 0.415), (0.0063, 0.4475), band)):
            r[0].tall += put_all(turned([a, b], look, far=False, bevel=0)[0].tall, Matrix.Identity(4))
        out += put(r, T((0, 0.175, 0.031 + 0.0575 * i)) @ R(90, 'X'))
    out += put(beam(0.016, 0.018, CLIP, strip_, 'gunmetal', name='clip', bevel=0.002, rough=0, far=None), T((0, 0.172, 0.0)))
    return out


def road_wheel(tyre, paint, iron):
    low_ = [(0.255, -0.070), (0.320, -0.084), (0.380, -0.078), (0.403, -0.055), (0.403, 0.055), (0.380, 0.078), (0.320, 0.084), (0.255, 0.070)]
    high_ = [(0.250, -0.066), (0.268, -0.080), (0.305, -0.087), (0.345, -0.086), (0.374, -0.080), (0.392, -0.066), (0.399, -0.040), (0.401, 0.0), (0.399, 0.040), (0.392, 0.066), (0.374, 0.080), (0.345, 0.086), (0.305, 0.087), (0.268, 0.080), (0.250, 0.066)]
    tall = [mesh(spun(high_, 80), 'tyre high', tyre)]
    for i in range(40):
        for x in (-0.046, -0.016, 0.016, 0.046): tall += put_all(beam(0.026, 0.008, 0.042, tyre, rough=0, bevel=0.002)[0].tall, R(9 * i + (4.5 if abs(x) < 0.03 else 0), 'Z') @ T((0.4015 - (0.006 if abs(x) > 0.03 else 0), -0.021, x)) @ R(-90, 'X') @ R(90, 'Z'))
    out = [Bit(mesh(spun(low_, 16), 'tyre'), tall, 'rubber', mesh(spun([(0.26, -0.07), (0.395, -0.066), (0.395, 0.066), (0.26, 0.07)], 9), 'tyre far'))]
    disc = turned([(0.0, 0.105), (0.052, 0.103), (0.070, 0.090), (0.078, 0.060), (0.130, 0.050), (0.165, 0.030), (0.205, 0.014), (0.232, 0.030), (0.250, 0.058), (0.262, 0.078), (0.256, 0.080), (0.244, 0.062)], paint, 'armour', 13, 8, 0.008, 0.03, name='disc', bevel=0.002)
    disc[0].tall += heads([(0.104 * math.cos(a), 0.104 * math.sin(a), 0.056) for a in (2 * math.pi * k / 6 for k in range(6))], (0, 0, 1), 0.030, iron, 'dome')
    for k in range(8): disc[0].tall += put_all(turned([(0.016, 0.0), (0.016, 0.002), (0.0, 0.002)], F.flat('black', (0.006, 0.006, 0.006)), far=False, bevel=0)[0].tall, R(45 * k + 22, 'Z') @ T((0.190, 0, 0.0185)))
    return out + disc + turned([(0.250, -0.066), (0.215, -0.010), (0.0, 0.0)], paint, 'armour', 11, far=False, name='disc, inside', bevel=0.002)


def build(w, color=(0.060, 0.058, 0.029)):
    paint = F.paint('service paint', color, rough=0.56, chips=0.50, dust=0.28, mud=0.80, height=0.40, cast=0.0006)
    steel, iron, black = F.iron('bright steel', (0.155, 0.150, 0.142), rust=0.08, mud=0.1, beaten=0), F.iron('black iron', (0.030, 0.029, 0.029), rust=0.22, mud=0.1), F.flat('black', (0.006, 0.006, 0.006))
    gunsteel = F.iron('barrel steel', (0.040, 0.040, 0.038), rough=0.42, rust=0.08, mud=0, beaten=0, worn=(0.16, 0.16, 0.155))
    brass, shot, band = F.bronze('brass', (0.56, 0.38, 0.14), patina=(0.36, 0.23, 0.08), green=0.0, rough=0.28), F.paint('shell paint', (0.060, 0.064, 0.030), rough=0.5, chips=0.2, dust=0.1, mud=0, cast=0), F.paint('fuze', (0.30, 0.21, 0.06), rough=0.4, chips=0.1, dust=0.1, mud=0, cast=0)
    tyre, grip_ = F.rubber('tyre', mud=0.95, height=0.35), F.flat('grip', (0.022, 0.018, 0.016), 0.6)
    tin = F.paint('box paint', tuple(c * 0.85 for c in color), rough=0.6, chips=0.6, dust=0.35, mud=0.7, height=0.25, cast=0.0005)
    fore = along(tuple(TRUNNION), tuple(TRUNNION + Vector((0, -1, 0))), (0, 0, 1))   # z along the barrel, y up

    # --- What recoils: the barrel with its trumpet, and the collar that squeezes the spring
    tube = turned([(0.0, 0.60), (0.046, 0.60), (0.046, 1.27), (0.0425, 1.29), (0.0315, 2.74), (0.0360, 2.75), (0.0360, 2.80), (0.0300, 2.81), (0.0330, 2.84), (0.0565, 2.950), (0.0575, 2.960), (0.0520, 2.962), (0.0230, 2.86), (0.0205, 2.84)], gunsteel, 'forged', 11, 6, 0.005, 0.02, name='barrel', bevel=0.0015, sharp=40)
    tube += turned([(0.0235, 2.865), (0.0, 2.865)], black, 'black', 8, far=False, bevel=0, name='bore')
    w.add('tube', tube, fore)
    collar = turned([(0.046, 1.215), (0.078, 1.217), (0.084, 1.225), (0.084, 1.262), (0.074, 1.272), (0.046, 1.274)], paint, 'armour', 11, far=False, name='collar', bevel=0.002)
    for k in range(8): collar[0].tall += put_all(beam(0.014, 0.010, 0.030, paint, rough=0, bevel=0.002)[0].tall, R(45 * k, 'Z') @ T((0.085, 0, 1.229)))
    w.add('tube', collar, fore)

    # --- What is laid up and down: spring housing, recoil cylinder, the box with its door, horns, sights
    coil = turned([(0.050, 0.66), (0.072, 0.66), (0.072, 1.22), (0.050, 1.22)], iron, 'forged', 10, 6, name='spring', bevel=0)
    coil[0].tall = [rod([(0.064 * math.cos(a), 0.064 * math.sin(a), 0.875 + 0.0255 * a / (2 * math.pi)) for a in (2 * math.pi * k / 16 for k in range(16 * 13 + 1))], 0.0078, steel, far=False, sides=8)[0].tall[0], mesh(spun([(0.050, 0.66), (0.052, 1.22)], 24), 'core', gunsteel)]
    w.add('gun', coil, fore)
    sleeve = turned([(0.074, 0.640), (0.094, 0.642), (0.098, 0.655), (0.094, 0.690), (0.083, 0.700), (0.083, 0.870), (0.088, 0.874), (0.088, 0.892), (0.074, 0.894)], paint, 'armour', 12, 7, 0.005, 0.02, name='housing', bevel=0.002)
    w.add('gun', sleeve, fore)
    w.add('gun', turned([(0.0, 0.58), (0.034, 0.58), (0.036, 0.59), (0.036, 1.000), (0.030, 1.010), (0.016, 1.015), (0.016, 1.235), (0.0, 1.235)], paint, 'armour', 8, far=False, name='recoil cylinder', bevel=0.002), fore @ T((0, -0.138, 0)))
    for z in (0.70, 0.96): w.add('gun', beam(0.090, 0.075, 0.030, paint, 'armour', name='cylinder band', bevel=0.006, rough=0, far=None), fore @ T((0, -0.115, z)))
    Z = TRUNNION.z
    side = [(Z - 0.110, -0.660), (Z + 0.085, -0.660), (Z + 0.100, -0.640), (Z + 0.140, -0.560), (Z + 0.140, 0.170), (Z + 0.120, 0.260), (Z + 0.040, 0.440), (Z - 0.040, 0.490), (Z - 0.150, 0.470), (Z - 0.160, 0.300), (Z - 0.150, 0.000), (Z - 0.150, -0.560)]
    box = slab(side, 0.230, paint, 'armour', bevel=0.010, rough=0.0005, name='breech casing')
    for q in (1, -1):
        face = lambda y, z: (y, q * 0.115, z)
        door = put_all(slab([(Z - 0.095, -0.500), (Z + 0.100, -0.500), (Z + 0.100, -0.100), (Z - 0.095, -0.100)], 0.010, paint, rough=0, bevel=0.003)[0].tall, T((0, q * 0.117, 0)))
        box[0].tall += door + heads([face(y, z) for y in (-0.62, -0.02, 0.14, 0.30) for z in (Z - 0.11, Z + 0.10)], (0, q, 0), 0.018, paint, 'dome') + heads([(y, q * 0.122, z) for y in (-0.47, -0.30, -0.13) for z in (Z - 0.075, Z + 0.080)], (0, q, 0), 0.013, paint, 'dome')
        for y in (-0.42, -0.18): box[0].tall += put_all(turned([(0.011, -0.035), (0.011, 0.035), (0.0, 0.036)], iron, far=False, bevel=0.001)[0].tall, T((y, q * 0.120, Z + 0.106)) @ R(90, 'Y'))
    w.add('gun', box, R(90, 'Z'))
    w.add('gun', turned([(0.0, -0.275), (0.062, -0.275), (0.066, -0.268), (0.066, -0.235), (0.100, -0.228), (0.104, -0.215), (0.104, 0.215), (0.100, 0.228), (0.066, 0.235), (0.066, 0.268), (0.062, 0.275), (0.0, 0.275)], paint, 'armour', 11, 7, name='trunnions', bevel=0.003), T(TRUNNION) @ R(90, 'Y'))
    for y, tall_, lean, back in ((-0.085, 0.240, -7, -1), (0.125, 0.300, 11, 1)):  # the horns: two gutters that open towards each other, wider at the top
        line = [(0, y, Z + 0.120), (0, y + 0.10 * tall_ * back * 0.2, Z + 0.120 + tall_ * 0.5), (0, y + back * 0.050, Z + 0.120 + tall_ * 0.84), (0, y + back * 0.085, Z + 0.120 + tall_)]
        web = strip(line, 0.116, paint, axis=(1, 0, 0), thick=0.007, name='horn', far='low')
        w.add('gun', web)
        for q in (1, -1): w.add('gun', strip([(q * 0.056, p[1] - back * 0.020, p[2]) for p in line], 0.046, paint, axis=(0, 1, 0), thick=0.006, name='horn flange', far=None))
    w.add('gun', beam(0.150, 0.300, 0.026, paint, 'armour', name='loader', bevel=0.005, rough=0, far=None), T((0, 0.020, Z + 0.128)))
    # Ring sights: each layer has one, on a bar that goes along with the gun
    for s, y in ((1, -0.90), (-1, -0.90)):
        stalk = [(s * 0.095, -0.60, Z + 0.10), (s * 0.240, -0.62, Z + 0.22), (s * 0.300, -0.70, Z + 0.30)]
        w.add('gun', rod(stalk, 0.011, paint, 'armour', 5, far=False, name='sight bar', low_step=0.12))
        ring_ = rod([(s * 0.300 + 0.062 * math.cos(a), -0.72, Z + 0.365 + 0.062 * math.sin(a)) for a in (2 * math.pi * k / 12 for k in range(13))], 0.0045, iron, 'forged', 4, far=False, name='ring sight', low_step=0.05)
        for a in (0, 90): ring_[0].tall += rod([(s * 0.300 - 0.062 * math.cos(math.radians(a)), -0.72, Z + 0.365 - 0.062 * math.sin(math.radians(a))), (s * 0.300 + 0.062 * math.cos(math.radians(a)), -0.72, Z + 0.365 + 0.062 * math.sin(math.radians(a)))], 0.0020, iron, far=False)[0].tall
        w.add('gun', ring_)
        w.add('gun', rod([(s * 0.118, -0.05, Z + 0.10), (s * 0.290, -0.06, Z + 0.20), (s * 0.300, -0.10, Z + 0.345)], 0.009, paint, 'armour', 4, far=False, name='rear sight', low_step=0.15))
    w.add('gun', rod([(0.120, 0.02, Z + 0.05), (0.175, 0.02, Z + 0.05), (0.180, 0.05, Z + 0.26)], 0.012, steel, 'gunmetal', 5, far=False, name='hand lever', low_step=0.1))
    w.add('clip', clip(brass, shot, band, steel), T(HORNS))

    # --- What turns with it: side frames, platform, seats, the gear with its cranks, rests for feet, the rail behind
    for s in (1, -1):
        cheek = slab([(FLOOR, -0.480), (FLOOR, 0.420), (0.700, 0.330), (0.900, 0.160), (1.130, 0.105), (1.255, 0.105), (1.330, 0.040), (1.330, -0.050), (1.240, -0.115), (1.080, -0.160), (0.900, -0.330), (0.720, -0.460)], 0.030, paint, 'armour', bevel=0.006, rough=0.0005, name='side frame')
        for q in (1, -1):
            cheek[0].tall += heads([(y, q * 0.015, z) for y, z in ((-0.40, 0.60), (-0.15, 0.60), (0.10, 0.60), (0.33, 0.60), (-0.34, 0.76), (0.22, 0.76))], (0, q, 0), 0.020, paint, 'dome')
            cheek[0].tall += put_all(slab([(0.640, -0.330), (0.640, 0.240), (0.820, 0.130), (1.040, 0.020), (1.040, -0.080), (0.860, -0.260)], 0.008, paint, rough=0, bevel=0.003)[0].tall, T((0, q * 0.013, 0)))
        w.add('mount', cheek, T((s * 0.285, 0, 0)) @ R(90, 'Z'))
    plate_ = [(-0.62, -0.50), (-0.50, -0.72), (0.0, -0.78), (0.60, -0.78), (0.86, -0.62), (0.95, -0.35), (0.95, 0.35), (0.86, 0.62), (0.60, 0.78), (0.0, 0.78), (-0.50, 0.72), (-0.62, 0.50)]
    floor = slab(plate_, 0.022, paint, 'armour', bevel=0.004, rough=0.0005, name='platform')
    for i in range(18):
        for j in range(16):
            y, x = -0.55 + 0.085 * i, -0.68 + 0.09 * j
            if abs(x) < 0.30 and y < 0.30 or (abs(y) > 0.85 and abs(x) > 0.5): continue
            floor[0].tall += put_all(beam(0.008, 0.005, 0.034, paint, rough=0, bevel=0.0015)[0].tall, T((x, 0.011, y)) @ R(45 if (i + j) % 2 else -45, 'Y') @ T((0, 0, -0.017)))
    w.add('mount', floor, T((0, 0, FLOOR - 0.011)) @ R(-90, 'X') @ R(180, 'Z'))
    w.add('mount', turned([(0.0, 0.415), (0.300, 0.415), (0.310, 0.425), (0.310, 0.500), (0.340, 0.510), (0.340, 0.535), (0.0, 0.535)], paint, 'armour', 14, 8, name='turntable', bevel=0.004))
    for s in (1, -1):
        dish = turned([(0.0, -0.012), (0.110, -0.006), (0.165, 0.012), (0.178, 0.030), (0.170, 0.032), (0.105, 0.008), (0.0, 0.002)], paint, 'armour', 11, 7, name='seat', bevel=0.002, tolerance=0.004)
        for k in range(6): dish[0].tall += put_all(turned([(0.010, 0.0), (0.010, 0.006), (0.0, 0.006)], black, far=False, bevel=0)[0].tall, R(60 * k, 'Z') @ T((0.080, 0, 0.001)))
        w.add('mount', dish, T((s * SEAT.x, SEAT.y, SEAT.z)))
        w.add('mount', rod([(s * SEAT.x, SEAT.y, SEAT.z - 0.01), (s * SEAT.x, SEAT.y + 0.03, 0.78), (s * 0.40, SEAT.y + 0.05, 0.66), (s * 0.32, SEAT.y + 0.02, FLOOR)], 0.020, paint, 'armour', 6, far=False, name='seat post', low_step=0.1))
        w.add('mount', rod([(s * 0.300, -0.18, 0.600), (s * 0.440, -0.30, 0.640), (s * 0.560, -0.46, 0.660), (s * 0.600, -0.62, 0.660), (s * 0.540, -0.72, 0.660), (s * 0.420, -0.70, 0.660), (s * 0.330, -0.52, 0.640), (s * 0.300, -0.40, 0.600)], 0.014, paint, 'armour', 5, far=False, name='foot rest', low_step=0.14))
        gear = turned([(0.0, -0.085), (0.085, -0.085), (0.095, -0.075), (0.095, 0.060), (0.080, 0.075), (0.030, 0.080), (0.030, 0.110), (0.0, 0.110)], paint, 'armour', 11, 6, name='gear box', bevel=0.003)
        gear[0].tall += heads([(0.083 * math.cos(a), 0.083 * math.sin(a), 0.073) for a in (2 * math.pi * k / 8 for k in range(8))], (0, 0, 1), 0.014, paint, 'hex')
        w.add('mount', gear, T((s * (CRANK.x - 0.110), CRANK.y, CRANK.z)) @ R(90 * s, 'Y'))
        w.add('mount', beam(0.110, 0.140, 0.420, paint, 'armour', name='gear post', bevel=0.010, rough=0), T((s * 0.380, CRANK.y, FLOOR)))
        # A crank for both hands, one handle up and one down
        bone, bx = ('crankL' if s > 0 else 'crankR'), s * CRANK.x
        bar = beam(0.030, 0.014, 2 * ARM + 0.030, iron, 'forged', name='crank', bevel=0.003, rough=0)
        w.add(bone, bar, T((bx + s * 0.005, CRANK.y, CRANK.z - ARM - 0.015)) @ R(90, 'Z'))
        for z, o in ((ARM, 1), (-ARM, -1)):
            h = turned([(0.008, 0.0), (0.014, 0.006), (0.017, 0.050), (0.015, 0.108), (0.0, 0.114)], grip_, 'rubber', 7, far=False, name='crank handle', bevel=0.001)
            w.add(bone, h, T((bx + s * (0.012 if o * s > 0 else -0.002), CRANK.y, CRANK.z + z)) @ R(90 * s * (1 if o > 0 else -1) * (1 if s > 0 else -1) * s, 'Y'))
    rail = [(0.560, 0.62, FLOOR), (0.560, 0.66, 0.95), (0.540, 0.74, 1.10), (0.380, 0.90, 1.12), (0.0, 0.96, 1.12), (-0.380, 0.90, 1.12), (-0.540, 0.74, 1.10), (-0.560, 0.66, 0.95), (-0.560, 0.62, FLOOR)]
    w.add('mount', rod(rail, 0.019, paint, 'armour', 6, name='guard rail', low_step=0.16))
    w.add('mount', slab([(0.10, 0.045), (0.10, -0.045), (-0.05, -0.040), (-0.05, 0.040)], 0.014, steel, 'gunmetal', bevel=0.002, rough=0, name='pedal', far=None), T((0.220, 0.42, FLOOR + 0.045)) @ R(-72, 'X'))
    shelf = beam(0.62, 0.20, 0.030, paint, 'armour', name='rack', bevel=0.003, rough=0)
    w.add('mount', shelf, T((RACK.x + 0.06, RACK.y - 0.03, FLOOR + 0.010)))
    for i in range(4): w.add('mount', clip(brass, shot, band, steel), T((RACK.x - 0.16 + 0.15 * i, RACK.y - 0.06, FLOOR + 0.045)) @ R(90, 'X') @ T((0, 0.175, -0.10)))

    # --- The cross: a long box with the drum in its middle, arms with their hinges, four jacks, tubes for the stakes
    w.add('frame', beam(0.210, 0.250, 3.62, paint, 'armour', name='long beam', bevel=0.010, rough=0.0006), along((0, 1.81, 0.285), (0, -1.81, 0.285), (0, 0, 1)))
    drum = turned([(0.0, 0.150), (0.290, 0.150), (0.300, 0.160), (0.300, 0.405), (0.290, 0.415), (0.0, 0.415)], paint, 'armour', 14, 8, name='drum', bevel=0.006)
    w.add('frame', drum)
    for s in (1, -1): w.add('frame', beam(0.200, 0.240, 0.64, paint, 'armour', name='stub', bevel=0.010, rough=0.0005), along((s * 0.22, 0, 0.285), (s * 0.86, 0, 0.285), (0, 0, 1)))
    def jack(): 
        j = turned([(0.0, 0.0), (0.170, 0.0), (0.174, 0.006), (0.170, 0.014), (0.060, 0.022), (0.036, 0.040), (0.036, 0.150), (0.050, 0.152), (0.052, 0.160), (0.052, 0.540), (0.044, 0.552), (0.022, 0.556), (0.022, 0.600), (0.0, 0.602)], paint, 'armour', 11, 7, 0.006, 0.02, name='jack', bevel=0.002)
        for k in range(8): j[0].tall += put_all(turned([(0.018, 0.0), (0.018, 0.0155), (0.0, 0.0155)], black, far=False, bevel=0)[0].tall, R(45 * k, 'Z') @ T((0.122, 0, 0.0)))
        j[0].tall += put_all(turned([(0.0, -0.085), (0.009, -0.085), (0.009, 0.085), (0.0, 0.086)], iron, far=False, bevel=0.001)[0].tall, T((0, 0, 0.580)) @ R(90, 'X'))
        return j
    for y in (1.735, -1.735): w.add('frame', jack(), T((0.165, y, 0)))
    for s, bone in ((1, 'legLeft'), (-1, 'legRight')):
        w.add(bone, turned([(0.0, 0.145), (0.120, 0.145), (0.126, 0.152), (0.126, 0.418), (0.120, 0.425), (0.0, 0.425)], paint, 'armour', 11, 7, name='hinge', bevel=0.004), T((s * 0.90, 0, 0)))
        w.add(bone, beam(0.180, 0.220, 0.90, paint, 'armour', name='arm', bevel=0.010, rough=0.0006), along((s * 0.95, 0, 0.285), (s * 1.85, 0, 0.285), (0, 0, 1)))
        w.add(bone, jack(), T((s * 1.91, 0, 0)))
        w.add(bone, turned([(0.0, 0.02), (0.036, 0.02), (0.036, 0.440), (0.0, 0.440)], paint, 'armour', 7, far=False, name='stake tube', bevel=0.001), T((s * 1.56, 0.128, 0)))
        w.add(bone, turned([(0.0, -0.02), (0.014, 0.0), (0.014, 0.500), (0.030, 0.502), (0.030, 0.530), (0.0, 0.532)], iron, 'forged', 6, far=False, name='stake', bevel=0.001), T((s * 1.56, 0.128, 0)))

    # --- Wheels and axles, the drawbar folded back over the front axle
    made = road_wheel(tyre, paint, iron)
    for bone, y in (('axleF', -AXLE), ('axleB', AXLE)):
        w.add('frame', turned([(0.0, -TRACK), (0.040, -TRACK), (0.040, TRACK), (0.0, TRACK)], paint, 'armour', 7, 4, name='axle', bevel=0), T((0, y, 0.42)) @ R(90, 'Y'))
        w.add('frame', beam(0.150, 0.130, 0.40, paint, 'armour', name='axle block', bevel=0.010, rough=0), along((-0.20, y, 0.43), (0.20, y, 0.43), (0, 0, 1)))
    places = [(T((s * TRACK, y, 0.42)) @ (Matrix.Identity(4) if s > 0 else R(180, 'Z')), bone) for bone, y in (('axleF', -AXLE), ('axleB', AXLE)) for s in (1, -1)]
    first = places[0][0]
    w.add('axleF', made, first @ R(90, 'Y'), copies=[(m @ first.inverted(), bone) for m, bone in places[1:]])
    a, b = Vector((0, -1.17, 0.560)), Vector((0, -2.20, 0.700))
    w.add('drawbar', turned([(0.0, 0.0), (0.050, 0.0), (0.056, 0.02), (0.056, 0.80), (0.046, 0.86), (0.036, 1.00), (0.0, 1.01)], paint, 'armour', 9, 5, name='drawbar', bevel=0.002), along(a, b))
    way = (b - a).normalized()
    w.add('drawbar', rod([tuple(b + way * (0.075 - 0.075 * math.cos(t)) + Vector((0.075 * math.sin(t), 0, 0))) for t in (2 * math.pi * k / 10 for k in range(11))], 0.020, iron, 'forged', 5, far=False, name='towing eye', low_step=0.07))
    w.add('drawbar', rod([(-0.46, BAR.y, BAR.z), (0.46, BAR.y, BAR.z)], 0.017, iron, 'forged', 6, name='towing bar'))
    w.add('frame', rod([(-0.64, PUSH.y, PUSH.z), (0.64, PUSH.y, PUSH.z)], 0.017, iron, 'forged', 6, name='pushing bar'))
    for s in (1, -1): w.add('frame', rod([(s * 0.07, 1.80, 0.38), (s * 0.07, PUSH.y, PUSH.z)], 0.016, paint, 'armour', 5, far=False, name='bar bracket'))
    w.add('frame', beam(0.120, 0.080, 0.170, paint, 'armour', name='drawbar post', bevel=0.006, rough=0, far=None), T((0, -1.17, 0.400)))

    # --- A clip in the loader's hands, and open boxes with more of them on the ground
    w.add('next', clip(brass, shot, band, steel), T((0, 0, -2.0 - CLIP / 2)))
    for x, y, turn in ((-1.62, 1.30, 20), (-2.06, 1.62, -12)):
        at = T((x, y, 0)) @ R(turn, 'Z')
        case = beam(0.40, 0.54, 0.22, tin, 'armour', name='clip box', bevel=0.005, rough=0.0005)
        case[0].tall += put_all(beam(0.36, 0.50, 0.005, black, rough=0, bevel=0)[0].tall, T((0, 0, 0.218)))
        for z in (0.05, 0.17): case[0].tall.append(hoop(0.40, 0.54, z, 0.018, 0.003, tin))
        w.add('stores', case, at)
        for i in range(3): w.add('stores', clip(brass, shot, band, steel), at @ T((-0.12 + 0.12 * i, 0.0, 0.03)))


from aagun_crew import CREW, PICTURE, RIDE, SKIN, FAR_MAN, TOUCH, clips, crew_of


def crew(k): return crew_of('any', k)
