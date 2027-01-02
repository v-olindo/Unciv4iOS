"""
Anti-Tank Gun: the 6-pounder of 1941 that Britain designed and America built as the 57 mm M1. Low and wide: a long barrel between two fat wheels, a shield of two sheets with three waves along its top and wings that are
folded back, an apron before the axle, two trails spread like a V.
    Anti-Tank Gun            as Mk IV with the round muzzle brake        Anti-Tank Gun-America    57 mm M1, bare muzzle
    Anti-Tank Gun-England    Mk IV in the paint of 1944
Measured in a photograph whose camera could be recovered; sheet: docs/ios-port/units/refs/Anti-Tank-Gun.md.
Metres of the gun: x to its left, y to its rear, 0 on the ground under the axle.
"""
import math
import bpy  # before bmesh, which it brings along
from mathutils import Matrix, Vector
import finish as F
from hard import *
from onager import spun
from tank import handle, put_all

SCALE, MAN, AHEAD = 0.400, 0.500, 0.10
WHEEL, GAUGE = 0.360, 0.775
AXIS = 0.90
TRUNNION = Vector((0, 0.10, 0.78))              # the barrel is laid up and down around it
BREECH = 0.57                                   # the back of the breech ring
SHELL = 0.60                                    # how long a round is, 0 at its rim
HIP = Vector((0.33, 0.15, 0.42))                # where a trail is hinged
TAIL = Vector((1.50, 2.66, 0.10))               # and where it ends, spread
SPREAD = math.degrees(math.atan2(TAIL.x - HIP.x, TAIL.y - HIP.y))
WHEEL_HAND = Vector((0.235, 0.34, 0.76))        # the hand wheel for height, at the left of the breech
REST = Vector((0.215, 0.46, 0.98))              # the pad for the shoulder
BOX = Vector((-0.78, 2.04, 0))                  # rounds stand ready there
FIRING = Vector((0.155, 0.40, 0.885))
BONES = {'frame': (None, (0, 0, WHEEL)), 'mount': ('frame', (0, -0.02, 0.46)), 'gun': ('mount', tuple(TRUNNION)), 'tube': ('gun', (0, 0.2, AXIS)), 'block': ('tube', (0, 0.44, AXIS)),
         'trailL': ('frame', tuple(HIP)), 'trailR': ('frame', (-HIP.x, HIP.y, HIP.z)), 'flap': ('frame', (0, -0.175, 0.37)), 'axleL': ('frame', (GAUGE, 0, WHEEL)), 'axleR': ('frame', (-GAUGE, 0, WHEEL)),
         'shell': (None, (0, 0, -2.0)), 'case': (None, (0, 0, -2.6)), 'stores': (None, tuple(BOX))}

SPECS = {
    'any': dict(paint=(0.060, 0.060, 0.030), brake=True),
    'America': dict(paint=(0.058, 0.052, 0.026), brake=False),
    'England': dict(paint=(0.070, 0.058, 0.030), second=(0.022, 0.024, 0.016), brake=True),
}


def along_bore(): return along((0, 0, AXIS), (0, -1, AXIS))


def round_(brass, paint, band):
    """One round, its rim at z 0, its point up"""
    case = turned([(0.0, 0.0), (0.045, 0.0), (0.045, 0.006), (0.0405, 0.008), (0.0415, 0.018), (0.0395, 0.340), (0.0305, 0.385), (0.0295, 0.441), (0.0, 0.441)], brass, 'bronze', 9, 6, 0.004, 0.02, name='case', bevel=0.0008)
    shot = turned([(0.0, 0.438), (0.0283, 0.438), (0.0283, 0.500), (0.0240, 0.548), (0.0130, 0.588), (0.0, 0.600)], paint, 'armour', 9, 5, 0.004, 0.02, name='projectile', bevel=0)
    shot[0].tall += put_all(turned([(0.0287, 0.472), (0.0287, 0.486)], band, far=False, bevel=0)[0].tall, Matrix.Identity(4))
    return case + shot


def build(w, nation='any'):
    spec = SPECS[nation]
    soft = dict(second=spec['second'], patches=1.5, cover=(0.50, 0.53)) if 'second' in spec else {}
    paint = F.paint('service paint', spec['paint'], rough=0.58, chips=0.50, dust=0.30, mud=0.85, height=0.55, cast=0.0007, **soft)
    bore_ = along_bore()
    steel, iron, black = F.iron('bright steel', (0.155, 0.150, 0.142), rust=0.08, mud=0.1, beaten=0), F.iron('black iron', (0.030, 0.029, 0.029), rust=0.25), F.flat('black', (0.006, 0.006, 0.006))
    brass, shot, white = F.bronze('brass', (0.56, 0.38, 0.14), patina=(0.36, 0.23, 0.08), green=0.0, rough=0.28), F.paint('projectile paint', (0.020, 0.020, 0.021), rough=0.5, under=(0.12, 0.11, 0.10), chips=0.3, dust=0.15, mud=0, cast=0), F.decal('white band', (0.60, 0.58, 0.52))
    tyre, pad, glass = F.rubber('tyre', mud=0.95, height=0.5), F.canvas('leather pad', (0.070, 0.040, 0.024), stains=0.4), F.flat('glass', (0.02, 0.03, 0.035), 0.06)
    wood, tin = F.timber('ash handle', (0.255, 0.155, 0.075), grey=0.12, hewn=0.001, mud=0.2, cracks=0.4), F.paint('ammunition box', tuple(c * 0.9 for c in spec['paint']), rough=0.6, chips=0.6, dust=0.35, mud=0.7, height=0.25, cast=0.0005)

    # --- What slides back: barrel, jacket, breech ring
    M = 2.40
    if spec['brake']:
        profile = [(0.0, -0.36), (0.079, -0.36), (0.079, 0.120), (0.0735, 0.128), (0.0640, 0.140), (0.0610, 0.60), (0.0565, M - 0.235), (0.062, M - 0.230), (0.062, M - 0.205), (0.078, M - 0.185), (0.097, M - 0.150), (0.101, M - 0.110), (0.101, M - 0.060), (0.092, M - 0.020), (0.078, M), (0.050, M), (0.046, M - 0.02), (0.046, M - 0.15)]
    else: profile = [(0.0, -0.36), (0.079, -0.36), (0.079, 0.120), (0.0735, 0.128), (0.0640, 0.140), (0.0610, 0.60), (0.0500, M - 0.130), (0.0560, M - 0.120), (0.0560, M - 0.020), (0.0510, M), (0.0330, M), (0.0300, M - 0.01), (0.0300, M - 0.15)]
    tube = turned(profile, paint, 'armour', 13, 7, 0.006, 0.02, name='barrel', sharp=40, bevel=0.002)
    if spec['brake']:
        for s in (1, -1):  # open at both sides, where the gas goes out
            window = put_all(slab([(M - 0.172, -0.030), (M - 0.172, 0.030), (M - 0.130, 0.056), (M - 0.085, 0.060), (M - 0.052, 0.040), (M - 0.052, -0.040), (M - 0.085, -0.060), (M - 0.130, -0.056)], 0.060, black, rough=0, bevel=0.002)[0].tall, T((s * 0.0755, 0, 0)) @ R(90, 'Z'))
            tube[0].tall += window
    w.add('tube', tube, bore_)
    w.add('tube', turned([(0.0465 if spec['brake'] else 0.0305, M - 0.13), (0.0, M - 0.13)], black, 'black', 8, far=False, bevel=0, name='bore'), bore_)
    for z in (-0.02, 0.09): tube[0].tall += put_all(turned([(0.079, z - 0.012), (0.0835, z - 0.010), (0.0835, z + 0.010), (0.079, z + 0.012)], paint, far=False, bevel=0.001)[0].tall, Matrix.Identity(4))
    ring = beam(0.205, 0.235, 0.285, paint, 'armour', name='breech ring', bevel=0.014, rough=0.0006)
    ring[0].tall += put_all(beam(0.108, 0.240, 0.115, black, rough=0, bevel=0)[0].tall, T((0, -0.001, 0.055)))                   # the slot the block drops through
    ring[0].tall += heads([(s * 0.078, y, 0.0) for s in (1, -1) for y in (-0.085, 0.085)], (0, 0, -1), 0.020, paint, 'hex')
    w.add('tube', ring, bore_ @ T((0, 0, -BREECH)))
    chamber = turned([(0.046, -BREECH - 0.001), (0.0, -BREECH - 0.001)], black, 'black', 9, far=False, bevel=0, name='chamber')
    w.add('tube', chamber, bore_)
    block = beam(0.100, 0.185, 0.090, steel, 'gunmetal', name='breech block', bevel=0.005, rough=0, far=None)
    block[0].tall += put_all(turned([(0.018, -0.002), (0.014, -0.004), (0.0, -0.004)], iron, far=False, bevel=0)[0].tall, Matrix.Identity(4))
    w.add('block', block, bore_ @ T((0, 0.004, -BREECH - 0.004)))
    w.add('tube', rod([(-0.100, 0.47, AXIS + 0.085), (-0.150, 0.47, AXIS + 0.085), (-0.165, 0.49, AXIS + 0.150), (-0.165, 0.53, AXIS + 0.185)], 0.011, steel, 'gunmetal', 5, far=False, name='breech lever', low_step=0.08))
    for s in (1, -1): w.add('tube', beam(0.030, 0.040, 0.60, steel, 'gunmetal', name='slide', bevel=0.004, rough=0, far=None), along((s * 0.060, 0.42, AXIS - 0.098), (s * 0.060, -0.18, AXIS - 0.098)))

    # --- The cradle with the recoil gear in it, and what the layer needs at its left
    low = along((0, 0, 0.735), (0, -1, 0.735))
    cradle = turned([(0.0, -0.20), (0.068, -0.20), (0.072, -0.19), (0.072, 0.760), (0.080, 0.765), (0.088, 0.775), (0.088, 0.870), (0.080, 0.900), (0.050, 0.918), (0.0, 0.922)], paint, 'armour', 12, 7, 0.006, 0.02, name='cradle', bevel=0.002)
    cradle[0].tall += heads([(0.070 * math.cos(a), 0.070 * math.sin(a), 0.905) for a in (math.pi * (k + 0.5) / 4 for k in range(8))], (0, 0, 1), 0.018, paint, 'hex')
    for z in (0.05, 0.30, 0.55): cradle[0].tall += put_all(turned([(0.072, z - 0.014), (0.077, z - 0.012), (0.077, z + 0.012), (0.072, z + 0.014)], paint, far=False, bevel=0.001)[0].tall, Matrix.Identity(4))
    w.add('gun', cradle, low)
    w.add('gun', turned([(0.0, 0.0), (0.034, 0.0), (0.036, 0.020), (0.030, 0.100), (0.0, 0.105)], paint, 'armour', 7, far=False, name='filler', bevel=0.002), T((0.070, -0.795, 0.715)) @ R(90, 'X'))
    guide = beam(0.135, 0.036, 1.02, paint, 'armour', name='guide', bevel=0.004, rough=0)
    guide[0].tall += heads([(s * 0.056, 0.019, 0.06 + 0.10 * i) for s in (1, -1) for i in range(10)], (0, 1, 0), 0.011, paint, 'dome')
    w.add('gun', guide, along((0, 0.24, 0.808), (0, -0.78, 0.808), (0, 0, 1)))
    for s in (1, -1): w.add('gun', slab([(0.640, 0.000), (0.640, 0.200), (0.760, 0.270), (0.850, 0.250), (0.850, 0.030), (0.760, -0.030)], 0.016, paint, 'armour', bevel=0.003, rough=0, name='gun side', far=None), T((s * 0.110, 0, 0)) @ R(90, 'Z'))
    w.add('gun', rod([(0.118, 0.14, 0.86), (0.200, 0.24, 0.92), (REST.x, REST.y - 0.02, REST.z - 0.075)], 0.013, paint, 'armour', 5, far=False, name='shoulder bar', low_step=0.12))
    cushion = loft([(-0.085, [(0.0, -0.022), (0.040, -0.018), (0.048, 0.006), (0.0, 0.016)]), (0.0, [(0.0, -0.030), (0.052, -0.024), (0.060, 0.008), (0.0, 0.006)]), (0.085, [(0.0, -0.022), (0.040, -0.018), (0.048, 0.006), (0.0, 0.016)])], pad, 'canvas', smooth=2, low_smooth=0, rough=0.002, bottom=True, name='shoulder pad')
    w.add('gun', cushion, T(REST))
    wheel_ = turned([(0.074, -0.008), (0.083, -0.007), (0.085, 0.0), (0.083, 0.007), (0.074, 0.008)], iron, 'forged', 11, closed=True, far=False, name='height wheel', bevel=0.001)
    for a in (0, 60, 120): wheel_[0].tall += put_all(beam(0.011, 0.007, 0.150, iron, rough=0, bevel=0.0015)[0].tall, R(a, 'Z') @ T((0, 0.075, 0)) @ R(90, 'X'))
    w.add('gun', wheel_, T(WHEEL_HAND) @ R(90, 'Y'))
    w.add('gun', turned([(0.0, 0.0), (0.016, 0.0), (0.016, 0.115), (0.0, 0.115)], iron, 'forged', 6, far=False, name='wheel shaft'), T(WHEEL_HAND - Vector((0.118, 0, 0))) @ R(90, 'Y'))
    sight = turned([(0.0, -0.17), (0.020, -0.17), (0.024, -0.155), (0.024, -0.05), (0.018, -0.04), (0.018, 0.13), (0.027, 0.15), (0.027, 0.19), (0.0, 0.19)], iron, 'forged', 7, far=False, name='telescope', bevel=0.001)
    for z in (-0.171, 0.191): sight[0].tall += put_all(turned([(0.018, -0.001), (0.018, 0.001), (0.0, 0.001)], glass, far=False, bevel=0)[0].tall, T((0, 0, z)))
    w.add('gun', sight, along((0.200, 0.190, 1.105), (0.200, -1, 1.105)))
    w.add('gun', beam(0.030, 0.045, 0.170, paint, 'armour', name='sight arm', bevel=0.004, rough=0, far=None), along((0.118, 0.16, 0.90), (0.195, 0.17, 1.085), (0, 1, 0)))
    w.add('gun', rod([(0.112, 0.33, 0.86), (0.150, 0.36, 0.865), (0.155, 0.43, 0.900)], 0.009, steel, 'gunmetal', 4, far=False, name='firing lever', low_step=0.1))

    # --- The shield: two sheets that meet in the middle, waves along their top, wings folded back by forty degrees
    LEAN = 6.0
    lay = T((0, 0.06, 0.50)) @ R(-LEAN, 'X') @ T((0, 0, -0.50))
    wave = lambda x: 1.272 + 0.020 * math.cos(2 * math.pi * x / 0.345)
    for s in (1, -1):
        top = [(wave(0.557 * i / 24), 0.557 * i / 24) for i in range(24, -1, -1)]
        foot = [(1.000, 0.0), (0.995, 0.045), (0.970, 0.085), (0.920, 0.102), (0.800, 0.106), (0.620, 0.106), (0.500, 0.125), (0.500, 0.557)]
        plain = [(wave(x), x) for x in (0.557, 0.435, 0.345, 0.255, 0.172, 0.085, 0.0)]
        sheet_ = slab(top + foot, 0.008, paint, 'armour', bevel=0.0015, rough=0.0005, name='shield', low=plain + foot)
        rivets = [(x, z) for z in (0.56, 0.74, 0.90, 1.06, 1.21) for x in (0.530,)] + [(x, 0.535) for x in (0.18, 0.30, 0.42)] + [(0.022, z) for z in (1.06, 1.14, 1.22)] + [(0.135, z) for z in (0.62, 0.74, 0.86, 0.96)] + [(0.28, 1.225), (0.40, 1.225)]
        sheet_[0].tall += heads([(x, -0.004, z) for x, z in rivets], (0, -1, 0), 0.020, paint, 'dome') + heads([(x, 0.004, z) for x, z in rivets], (0, 1, 0), 0.020, paint, 'dome')
        if s < 0: sheet_ = put(sheet_, Matrix.Diagonal((-1, 1, 1, 1)))
        w.add('mount', sheet_, lay)
        wing = [(0.500, 0.0), (0.500, 0.055), (0.840, 0.135), (0.905, 0.180), (0.950, 0.215), (0.950, 0.330), (1.300, 0.330), (1.322, 0.315), (1.330, 0.285), (wave(0.557), 0.0)]
        side = slab(wing, 0.007, paint, 'armour', bevel=0.0015, rough=0.0005, name='wing')
        side[0].tall += heads([(0.026, q * 0.0035, z) for q in (1,) for z in (0.56, 0.74, 0.90, 1.06, 1.21)], (0, 1, 0), 0.016, paint, 'dome') + heads([(0.026, -0.0035, z) for z in (0.56, 0.74, 0.90, 1.06, 1.21)], (0, -1, 0), 0.016, paint, 'dome')
        fold = lay @ T((0.557, 0, 0)) @ R(40, 'Z')
        if s < 0: side, fold = put(side, Matrix.Diagonal((-1, 1, 1, 1))), lay @ T((-0.557, 0, 0)) @ R(-40, 'Z')
        w.add('mount', side, fold)
        if nation == 'England':  # the number of the battery on red over blue, as the anti-tank regiments had it
            flag = [decal([[(-0.075, 0.0), (0.075, 0.0), (0.075, 0.075), (-0.075, 0.075)]], F.decal('red', (0.36, 0.022, 0.020))), decal([[(-0.075, -0.075), (0.075, -0.075), (0.075, 0.0), (-0.075, 0.0)]], F.decal('blue', (0.020, 0.045, 0.20))), text('2', 0.10, white, lift=0.003)]
            side[0].tall += put_all(flag, fold @ T((s * 0.215, -0.0045, 1.16)) @ R(90, 'X'))
        if nation == 'America' and s > 0: side[0].tall += put_all([decal([star(0.085)], white)], fold @ T((0.200, -0.0045, 1.15)) @ R(90, 'X'))
        for z in (1.14, 0.70): w.add('mount', handle((s * 0.335, 0.055 if z > 1 else 0.055, z), (s * 0.465, 0.055 if z > 1 else 0.055, z), (0, -1, 0), iron, r=0.007, rise=0.040), T((0, (z - 0.5) * math.tan(math.radians(LEAN)), 0)))
    window = beam(0.140, 0.006, 0.120, black, 'black', name='sight window', bevel=0, rough=0, far=None)
    window[0].tall += put_all(beam(0.170, 0.004, 0.150, paint, rough=0, bevel=0.001)[0].tall, T((0, 0, -0.015)))
    w.add('mount', window, lay @ T((0.200, -0.005, 1.045)))
    w.add('mount', put(beam(0.140, 0.006, 0.120, black, 'black', name='sight window', bevel=0, rough=0, far=None), Matrix.Identity(4)), lay @ T((0.200, 0.005, 1.045)))
    chest = beam(0.300, 0.120, 0.170, paint, 'armour', name='sight box', bevel=0.006, rough=0.0005)
    chest[0].tall += put_all(beam(0.310, 0.130, 0.040, paint, rough=0, bevel=0.003)[0].tall, T((0, 0, 0.135))) + put_all(beam(0.034, 0.012, 0.050, iron, rough=0, bevel=0.002)[0].tall, T((0, -0.064, 0.080)))
    w.add('mount', chest, lay @ T((0.330, -0.068, 0.895)))

    # --- Under it: the box it turns on, the apron with its flap, the axle
    bow = [(0.0, 0.300)] + [(0.235 * math.sin(math.pi * k / 12), 0.300 * math.cos(math.pi * k / 12)) for k in range(1, 12)] + [(0.0, -0.300)]
    box = slab(bow, 0.200, paint, 'armour', bevel=0.010, rough=0.0006, name='turning box', low=[(0.0, 0.300), (0.118, 0.260), (0.204, 0.150), (0.235, 0.0), (0.204, -0.150), (0.118, -0.260), (0.0, -0.300)])
    box[0].tall += heads([(0.255 * math.cos(math.pi * k / 8), 0.100, 0.012 + 0.19 * math.sin(math.pi * k / 8)) for k in range(1, 8)], (0, 1, 0), 0.022, paint, 'hex')
    w.add('frame', box, T((0, -0.175, 0.360)) @ R(90, 'X'))
    w.add('frame', rod([(math.cos(a) * 0.045, -0.418 - 0.012 * math.sin(a), 0.352 + math.sin(a) * 0.045) for a in (2 * math.pi * k / 10 for k in range(11))], 0.011, iron, 'forged', 4, far=False, name='towing ring', low_step=0.05))
    w.add('frame', slab([(0.370, -0.600), (0.740, -0.600), (0.800, -0.560), (0.800, -0.330), (0.560, -0.300), (0.560, 0.300), (0.760, 0.330), (0.760, 0.560), (0.720, 0.600), (0.370, 0.600)], 0.008, paint, 'armour', bevel=0.0015, rough=0.0005, name='apron'), T((0, -0.175, 0)))
    high = slab([(0.740, -0.585), (1.205, -0.585), (1.205, -0.520), (0.760, -0.345)], 0.008, paint, 'armour', bevel=0.0015, rough=0.0005, name='apron, right')
    high[0].tall += put_all(beam(0.030, 0.020, 0.420, paint, rough=0, bevel=0.003)[0].tall, T((-0.545, -0.012, 0.760)) @ R(6, 'Y'))
    w.add('frame', high, T((0, -0.183, 0)))
    flap = slab([(0.090, -0.560), (0.365, -0.600), (0.365, 0.600), (0.090, 0.560)], 0.008, paint, 'armour', bevel=0.0015, rough=0.0006, name='flap')
    for x in (-0.42, 0.0, 0.42): flap[0].tall += put_all(turned([(0.011, -0.05), (0.011, 0.05), (0.0, 0.05)], paint, far=False, bevel=0.001)[0].tall, T((x, -0.004, 0.368)) @ R(90, 'Y')) + put_all(beam(0.060, 0.006, 0.090, paint, rough=0, bevel=0.001)[0].tall, T((x, -0.005, 0.270)))
    w.add('flap', flap, T((0, -0.175, 0)))
    for s in (1, -1): w.add('flap', beam(0.050, 0.060, 0.090, paint, 'armour', name='foot', bevel=0.005, rough=0, far=None, taper=0.6), T((s * 0.33, -0.160, 0.095)) @ R(180, 'X'))
    w.add('frame', beam(0.100, 0.110, 1.36, paint, 'armour', name='axle', bevel=0.008, rough=0.0006), along((-0.68, 0.0, WHEEL + 0.01), (0.68, 0.0, WHEEL + 0.01), (0, 0, 1)))
    w.add('mount', turned([(0.0, 0.0), (0.155, 0.0), (0.155, 0.030), (0.110, 0.045), (0.085, 0.240), (0.0, 0.240)], paint, 'armour', 11, far=False, name='pivot', bevel=0.004), T((0, 0.04, 0.455)))
    for s in (1, -1): w.add('frame', beam(0.085, 0.150, 0.150, paint, 'armour', name='trail hinge', bevel=0.010, rough=0.0005, far=None), T((s * HIP.x, HIP.y - 0.06, HIP.z - 0.075)))

    # --- Wheels of a lorry: fat tyres with a coarse tread, rims bolted together, the cross handle on the hub
    def wheel():
        low_ = [(0.215, -0.085), (0.270, -0.100), (0.325, -0.096), (0.358, -0.072), (0.358, 0.072), (0.325, 0.096), (0.270, 0.100), (0.215, 0.085)]
        high_ = [(0.210, -0.080), (0.225, -0.096), (0.262, -0.104), (0.300, -0.103), (0.328, -0.096), (0.342, -0.082), (0.346, -0.050), (0.347, 0.0), (0.346, 0.050), (0.342, 0.082), (0.328, 0.096), (0.300, 0.103), (0.262, 0.104), (0.225, 0.096), (0.210, 0.080)]
        tall = [mesh(spun(high_, 72), 'tyre high', tyre)]
        for i in range(26):
            for s in (1, -1):
                lug = beam(0.040, 0.020, 0.112, tyre, rough=0, bevel=0.005)[0].tall
                tall += put_all(lug, R(360 / 26 * (i + 0.25 * s), 'Z') @ T((0.3485, 0, 0)) @ R(s * 26, 'X') @ T((0, 0, 0.002 if s > 0 else -0.110)) @ R(90, 'Z'))
        out = [Bit(mesh(spun(low_, 16), 'tyre'), tall, 'rubber', mesh(spun([(0.22, -0.09), (0.350, -0.085), (0.350, 0.085), (0.22, 0.09)], 9), 'tyre far'))]
        disc = turned([(0.0, 0.068), (0.045, 0.068), (0.060, 0.050), (0.100, 0.046), (0.120, 0.020), (0.165, 0.012), (0.185, 0.050), (0.212, 0.062), (0.222, 0.088), (0.216, 0.090), (0.205, 0.070)], paint, 'armour', 13, 8, 0.008, 0.03, name='rim', bevel=0.002)
        disc[0].tall += heads([(0.140 * math.cos(a), 0.140 * math.sin(a), 0.016) for a in (2 * math.pi * k / 8 for k in range(8))], (0, 0, 1), 0.024, iron, 'hex') + heads([(0.196 * math.cos(a), 0.196 * math.sin(a), 0.060) for a in (2 * math.pi * (k + 0.5) / 10 for k in range(10))], (0, 0, 1), 0.016, iron, 'hex')
        back = turned([(0.215, -0.085), (0.190, -0.020), (0.0, -0.010)], paint, 'armour', 11, far=False, name='rim, inside', bevel=0.002)
        hub = turned([(0.040, 0.060), (0.040, 0.105), (0.030, 0.118), (0.0, 0.120)], iron, 'forged', 8, far=False, name='hub', bevel=0.002)
        for a in (0, 90): hub[0].tall += put_all(turned([(0.0, -0.062), (0.008, -0.060), (0.008, 0.060), (0.0, 0.062)], iron, far=False, bevel=0.001)[0].tall, R(a, 'Z') @ T((0, 0, 0.112)) @ R(90, 'X'))
        return out + disc + back + hub
    made = wheel()
    w.add('axleL', made, T((GAUGE, 0, WHEEL)) @ R(90, 'Y'), copies=[(T((-GAUGE, 0, WHEEL)) @ R(180, 'Z') @ T((GAUGE, 0, WHEEL)).inverted(), 'axleR')])

    # --- Two trails, each on its hinge: a box of steel, spade, handles; the clamp on the left, the towing eye on the right one
    for s, bone in ((1, 'trailL'), (-1, 'trailR')):
        a, b = Vector((s * HIP.x, HIP.y, HIP.z)), Vector((s * TAIL.x, TAIL.y, TAIL.z))
        long = (b - a).length
        at = along(a, b, (0, 0, 1))
        leg = beam(0.095, 0.120, long, paint, 'armour', name='trail', bevel=0.006, rough=0.0006, taper_d=0.82)
        for z in (0.35, 1.05, 1.75): leg[0].tall += put_all(beam(0.100, 0.126, 0.050, paint, rough=0, bevel=0.002)[0].tall, T((0, 0.0, z)))
        for z in (0.55, 0.85): leg[0].tall += heads([(q * 0.048, 0.0, z) for q in (1, -1)], (1, 0, 0), 0.016, paint, 'dome')
        w.add(bone, leg, at)
        spade = slab([(0.030, -0.040), (0.050, 0.030), (0.020, 0.130), (-0.070, 0.200), (-0.235, 0.215), (-0.250, 0.195), (-0.110, 0.155), (-0.040, 0.085), (-0.030, 0.0)], 0.250, paint, 'armour', bevel=0.004, rough=0.0008, name='spade')
        w.add(bone, spade, T(b + Vector((0, -0.055, 0.055))) @ R(math.degrees(math.atan2(-(b - a).x, (b - a).y)), 'Z') @ R(90, 'Z'))
        side = (b - a).cross(Vector((0, 0, 1))).normalized()
        for q in (1, -1): w.add(bone, rod([tuple(a.lerp(b, 0.875) + side * q * 0.045 + Vector((0, 0, 0.01))), tuple(a.lerp(b, 0.875) + side * q * 0.125 + Vector((0, 0, 0.025))), tuple(a.lerp(b, 0.955) + side * q * 0.125 + Vector((0, 0, 0.025))), tuple(a.lerp(b, 0.955) + side * q * 0.045 + Vector((0, 0, 0.01)))], 0.012, iron, 'forged', 5, far=False, name='lifting handle', low_step=0.09))
        if s > 0: w.add(bone, beam(0.070, 0.055, 0.190, iron, 'forged', name='clamp', bevel=0.008, rough=0, far=None), along(a.lerp(b, 0.90) + Vector((0, 0, 0.085)), a.lerp(b, 1.0) + Vector((0, 0, 0.085)), (0, 0, 1)))
        else: w.add(bone, rod([tuple(b + Vector((0, 0, 0.10)) + (b - a).normalized() * (0.03 + 0.055 * (1 - math.cos(t))) + side * 0.055 * math.sin(t)) for t in (2 * math.pi * k / 9 for k in range(10))], 0.016, iron, 'forged', 5, far=False, name='towing eye', low_step=0.05))
    a, b = Vector((-HIP.x, HIP.y, HIP.z)), Vector((-TAIL.x, TAIL.y, TAIL.z))
    lift = Vector((0, 0, 0.085))
    rammer = rod([tuple(a.lerp(b, 0.16) + lift), tuple(a.lerp(b, 0.74) + lift)], 0.014, wood, 'timber', 5, far=False, name='rammer')
    rammer[0].tall += put_all(turned([(0.0, -0.05), (0.030, -0.05), (0.034, 0.0), (0.030, 0.05), (0.0, 0.05)], F.canvas('brush', (0.10, 0.075, 0.045), stains=0.5), far=False, bevel=0.002)[0].tall, along(a.lerp(b, 0.18) + lift, a.lerp(b, 0.3) + lift))
    w.add('trailR', rammer)

    # --- Rounds: in the hands, as an empty case, and on the ground before the third man
    w.add('shell', round_(brass, shot, white), T((0, 0, -2.0 - SHELL / 2)))
    spent = turned([(0.0, 0.0), (0.045, 0.0), (0.045, 0.006), (0.0405, 0.008), (0.0415, 0.018), (0.0395, 0.340), (0.0305, 0.385), (0.0295, 0.441), (0.026, 0.441), (0.026, 0.30)], brass, 'bronze', 9, 5, 0.004, 0.02, name='empty case', bevel=0.0008)
    w.add('case', spent, T((0, 0, -2.6 - 0.22)))
    crate = beam(0.62, 0.34, 0.24, tin, 'armour', name='round box', bevel=0.006, rough=0.0005)
    crate[0].tall += put_all(beam(0.57, 0.29, 0.006, black, rough=0, bevel=0)[0].tall, T((0, 0, 0.237)))
    for z in (0.06, 0.18): crate[0].tall.append(hoop(0.62, 0.34, z, 0.020, 0.003, tin))
    w.add('stores', crate, T(BOX) @ R(-20, 'Z'))
    for i in range(4): w.add('stores', round_(brass, shot, white), T(BOX) @ R(-20, 'Z') @ T((-0.21 + 0.14 * i, 0.03, 0.03)) @ R(2.0 * (i % 3 - 1), 'Y'))
    w.add('stores', beam(0.62, 0.022, 0.34, tin, 'armour', name='lid', bevel=0.003, rough=0.0005, far=None), T(BOX) @ R(-20, 'Z') @ T((0, 0.185, 0.235)) @ R(-58, 'X'))
    for i, (x, y, turn) in enumerate(((0.10, 1.86, 24), (0.42, 2.22, -40), (0.16, 2.52, 74))):
        w.add('stores', put(turned([(0.0, 0.0), (0.045, 0.0), (0.045, 0.006), (0.0405, 0.008), (0.0395, 0.340), (0.0305, 0.385), (0.0295, 0.441), (0.0, 0.441)], brass, 'bronze', 7, far=False, name='spent case', bevel=0.0008), Matrix.Identity(4)), T((x, y, 0.042)) @ R(turn, 'Z') @ R(90, 'X'))


MODEL = 'Anti-Tank Gun'
from atgun_crew import CREW, PICTURE, SKIN, FAR_MAN, TOUCH, clips, crew_of


def crew(k): return crew_of('any', k)
