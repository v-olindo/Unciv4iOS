"""
Cromwell Mk IV (A27M) of 1944, the Tank of England: five large Christie wheels a side, a turret like a box of thick slabs held by conical bolts, 75 mm gun in a hole of its front plate,
bins and air intakes along the track guards. Sheet: docs/ios-port/units/refs/Tank-England.md.
"""
import math
import bpy  # before bmesh, which it brings along
from mathutils import Matrix, Vector
import finish as F
from hard import *
from tank import *

MODEL, SCALE, MAN = 'Tank-England', 0.275, 0.330
RING, GUN_Z = Vector((0, -0.28, 1.70)), 2.045
ROAD = [(-1.84 + 0.92 * i, 0.450, 0.395) for i in range(5)]
HELD = [(-1.38, 0.895, 0.07), (-0.46, 0.905, 0.07), (0.46, 0.905, 0.07), (1.38, 0.895, 0.07)]  # small rollers behind the wheels, not to be seen
GEAR = Gear(1.265, ROAD, (-2.68, 0.735, 0.270), (2.70, 0.690, 0.315), HELD, pitch=0.110, thick=0.050, sag=0.016, wide=0.370)
CUPOLA = Vector((0.40, RING.y + 0.34, 2.375))
BONES = {'hull': (None, (0, 0, 0.7)), 'turret': ('hull', tuple(RING)), 'gun': ('turret', (0, RING.y - 0.76, GUN_Z)), 'recoil': ('gun', (0, RING.y - 1.1, GUN_Z)), 'hatch': ('turret', tuple(CUPOLA + Vector((-0.31, 0, 0.13)))), **GEAR.bones()}


def build(w):
    olive = F.paint('olive drab, British', (0.066, 0.076, 0.032), chips=0.5, dust=0.22, mud=0.85, height=0.95, streaks=0.5)
    steel, black, tyre = F.track(), F.flat('black', (0.006, 0.006, 0.006)), F.rubber(height=1.0)
    wood, iron = F.timber('tool wood', (0.20, 0.115, 0.052), grey=0.2, mud=0.2), F.iron('tool iron', rust=0.35)
    white, glass = F.decal('white paint', (0.62, 0.61, 0.56)), F.flat('glass', (0.05, 0.055, 0.05), 0.15)
    net, tarp, band = F.canvas('scrim net', (0.050, 0.046, 0.022)), F.canvas('tarpaulin', (0.125, 0.098, 0.052)), F.iron('strap', (0.060, 0.038, 0.020), rust=0)
    burnt = F.iron('burnt steel', (0.065, 0.040, 0.028), rust=0.9)

    # --- Hull between the tracks, with the nose that leans out
    pts, H = {}, 0.965
    def both(store, k, x, y, z): store[k + 'L'], store[k + 'R'] = (x, y, z), (-x, y, z)
    for k, *at in (('a', H, -2.42, 0.42), ('b', H, -2.99, 0.70), ('c', H, -3.05, 0.94), ('d', H, -1.74, 1.195), ('e', H, 2.86, 1.195), ('f', H, 2.98, 0.90), ('g', H, 2.56, 0.42)): both(pts, k, *at)
    f = [(p + 'L', p + 'R', q + 'R', q + 'L') for p, q in ('ab', 'bc', 'cd', 'de', 'ef', 'fg', 'ga')] + [tuple(k + s for k in 'abcdefg') for s in 'LR']
    lower = box_of(pts, f, olive, bevel=0.012, welds=[('bL', 'bR'), ('cL', 'cR')], bead=0.018, name='hull', drop=(3,))
    w.add('hull', lower)
    on_low = lambda *things: lower[0].tall.extend(things)
    nose = lambda x, t: Matrix.Translation(Vector((x, -2.99, 0.70)).lerp(Vector((x, -3.05, 0.94)), t)) @ leaning((0, -2.99, 0.70), (0, -3.05, 0.94)).to_3x3().to_4x4()
    serial = text('T 187642', 0.135, white, bold=0.006)
    serial.matrix_world = nose(0, 0.5) @ T((0, 0, 0.003))
    on_low(serial)
    for s in (-1, 1):
        w.add('hull', hook(olive, 0.19), nose(s * 0.62, 0.35) @ R(0, 'X'), far=None)
        on_low(*heads([tuple((nose(s * x, 0.85)).translation) for x in (0.20, 0.40, 0.80, 0.92)], (0, -1, -0.2), 0.045, olive, 'dome'))
    lie = leaning((0, -3.05, 0.94), (0, -1.74, 1.195))
    glacis = lambda x, y, z=0.0: lie @ T((x, y, z))
    for x in [-0.90 + 0.15 * i for i in range(13)]: on_low(head(tuple(glacis(x, 0.05).translation), tuple(lie.to_3x3().col[2]), 0.035, olive, 'dome'))
    for s in (-1, 1):  # bars over the lamps, lamps, a spare link each side
        w.add('hull', lamp(olive, glass, 0.075), T(glacis(s * 0.66, 0.34, 0.13).translation) @ R(90, 'X'))
        for dx in (-0.11, 0.11):
            w.add('hull', rod([tuple(glacis(s * 0.66 + dx, 0.20).translation), tuple(glacis(s * 0.66 + dx, 0.22, 0.20).translation), tuple(glacis(s * 0.66 + dx, 0.34, 0.25).translation), tuple(glacis(s * 0.66 + dx, 0.52, 0.0).translation)], 0.011, olive, 'armour', 4, far=False, name='lamp guard', low_step=0.14))
    for i in range(5): w.add('hull', [cast_link(steel, GEAR, ribs=(0.0,), stringers=(-0.47, 0.47), horns=((0, 0.05, 0.07, 0.07),), pins=6)], glacis(-0.24 + 0.12 * i, 0.72, 0.05) @ R(180, 'X') @ R(90, 'Z'), far=None)

    # --- The body above: an upright plate with the driver behind it, a flat roof, the engine deck a step lower
    up, W = {}, 1.03
    for k, *at in (('a', W, -1.76, 1.16), ('b', W, -1.76, 1.685), ('c', W, 0.92, 1.700), ('d', W, 1.02, 1.625), ('e', W, 2.84, 1.560), ('f', W, 2.98, 1.16)): both(up, k, *at)
    f = [(p + 'L', p + 'R', q + 'R', q + 'L') for p, q in ('ab', 'bc', 'cd', 'de', 'ef', 'fa')] + [tuple(k + s for k in 'abcdef') for s in 'LR']
    upper = box_of(up, f, olive, bevel=0.014, welds=[('bL', 'bR'), ('aL', 'bL'), ('aR', 'bR'), ('eL', 'eR')], bead=0.018, name='body', drop=(5,))
    w.add('hull', upper)
    on = lambda *things: upper[0].tall.extend(things)
    on(*heads([(s * 0.96, -1.762, z) for s in (-1, 1) for z in (1.24, 1.42, 1.60)], (0, -1, 0), 0.055, olive, 'dome'))
    # Driver's visor on the right, a door with a block of glass in it; the hull gun on the left in a bolted ring
    door = sheet([(-0.24, -0.18), (0.24, -0.18), (0.24, 0.18), (-0.24, 0.18)], 0.075, olive, name='visor', bevel=0.016)
    door[0].tall += put_all(beam(0.20, 0.030, 0.010, black, rough=0, bevel=0.002)[0].tall, T((0.02, 0.06, 0.074))) + put_all(hinge(0.26, olive), T((-0.24, 0, 0.03)) @ R(90, 'Z'))
    sign = [[(0, 0.13), (-0.13, -0.10), (0.13, -0.10)]]
    w.add('hull', door, T((-0.46, -1.76, 1.43)) @ BOW)
    ring = turned([(0.255, 0.0), (0.255, 0.035), (0.215, 0.050), (0.180, 0.045), (0.165, 0.10), (0.115, 0.155), (0.06, 0.18), (0.0, 0.18)], olive, steps=14, far_steps=8, name='gun mount', tolerance=0.010)
    ring[0].tall += heads([(0.232 * math.cos(a), 0.232 * math.sin(a), 0.040) for a in (math.pi * k / 6 for k in range(12))], (0, 0, 1), 0.032, olive, 'hex')
    w.add('hull', ring, T((0.46, -1.76, 1.43)) @ BOW)
    w.add('hull', rod([(0.46, -1.90, 1.43), (0.46, -2.26, 1.43)], 0.026, iron, 'forged', 6, far=False, name='hull gun'))
    # On the roof: hatches, the two doors of the driver, mushrooms of the fans, periscopes
    for x, a in ((-0.62, 0), (-0.28, 0), (0.46, 0)):
        lid = sheet([(-0.16, -0.24), (0.16, -0.24), (0.16, 0.24), (-0.16, 0.24)] if x < 0 else [(-0.26, -0.22), (0.26, -0.22), (0.26, 0.22), (-0.26, 0.22)], 0.032, olive, name='hull hatch', bevel=0.008, far=None)
        lid[0].tall += put_all(hinge(0.3, olive), T((-0.16 if x < -0.4 else 0.16 if x < 0 else -0.26, 0, 0.02)) @ R(90, 'Z'))
        w.add('hull', lid, T((x, -1.46, 1.683)))
    dome = turned([(0.15, -0.02), (0.155, 0.04), (0.125, 0.075), (0.0, 0.090)], olive, steps=10, far=False, name='fan cover')
    w.add('hull', dome, T((0.06, -1.56, 1.69)))
    # Engine deck: hinged doors, three sets of louvres across, the cowl that turns the exhaust away from the sky
    for s in (-1, 1):
        lid = sheet([(-0.44, -0.30), (0.44, -0.30), (0.44, 0.30), (-0.44, 0.30)], 0.028, olive, name='engine door', bevel=0.007, far=None)
        lid[0].tall += put_all(hinge(0.18, olive), T((-0.25, 0.30, 0.018))) + put_all(hinge(0.18, olive), T((0.25, 0.30, 0.018))) + put_all(handle((-0.1, -0.2, 0.028), (0.1, -0.2, 0.028), (0, 0, 1), olive, 0.010, 0.045)[0].tall, Matrix.Identity(4))
        w.add('hull', lid, T((s * 0.475, 1.38, 1.610)) @ R(-2.0, 'X'))
    vents = grille(1.72, 0.46, 9, olive, black)
    w.add('hull', vents, T((0, 2.02, 1.588)) @ R(-2.0, 'X'))
    cowl = box_of({'aL': (0.66, 2.36, 1.55), 'aR': (-0.66, 2.36, 1.55), 'bL': (0.66, 2.36, 1.60), 'bR': (-0.66, 2.36, 1.60), 'cL': (0.66, 2.66, 1.80), 'cR': (-0.66, 2.66, 1.80), 'dL': (0.66, 2.98, 1.74), 'dR': (-0.66, 2.98, 1.74), 'eL': (0.66, 2.96, 1.54), 'eR': (-0.66, 2.96, 1.54)},
                  [('aL', 'aR', 'bR', 'bL'), ('bL', 'bR', 'cR', 'cL'), ('cL', 'cR', 'dR', 'dL'), ('dL', 'dR', 'eR', 'eL'), ('aL', 'bL', 'cL', 'dL', 'eL'), ('aR', 'bR', 'cR', 'dR', 'eR')], burnt, 'forged', bevel=0.012, rough=0.006, name='exhaust cowl')
    w.add('hull', cowl)
    for k in range(6): cowl[0].tall += put_all(beam(0.19, 0.020, 0.12, black, rough=0, bevel=0.003)[0].tall, T((-0.525 + 0.21 * k, 2.975, 1.58)))
    # Behind: the back plate with its tow hooks and a towing bracket, smoke pots
    for s in (-1, 1):
        w.add('hull', hook(olive, 0.19), T((s * 0.66, 2.95, 0.82)) @ R(-80, 'X') @ R(180, 'Z'), far=None)
        pot = turned([(0.0, -0.19), (0.085, -0.19), (0.085, 0.19), (0.06, 0.205), (0.0, 0.205)], olive, steps=8, far=False, name='smoke pot')
        w.add('hull', pot, along((s * 0.66, 3.05, 1.35), (1 + s, 3.05, 1.35)))
    w.add('hull', beam(0.30, 0.10, 0.24, olive, 'armour', name='towing bracket', rough=0.002, bevel=0.02, far=None), T((0, 3.0, 0.72)))

    # --- Track guards with what stands on them, and the curved mudguards in front with a cheek outside
    guard = strip([(1.235, -3.13, 0.80), (1.235, -3.07, 0.98), (1.235, -2.92, 1.105), (1.235, -2.66, 1.165), (1.235, -2.3, 1.172), (1.235, 2.55, 1.172), (1.235, 2.84, 1.13), (1.235, 3.04, 1.00)], 0.50, olive, name='mudguard', thick=0.007)
    guard[0].tall += heads([(1.455, -2.2 + 0.23 * i, 1.175) for i in range(21)], (0, 0, 1), 0.022, olive, 'dome')
    w.mirrored('hull', guard)
    cheek = sheet([(-3.13, 0.78), (-3.07, 0.98), (-2.92, 1.105), (-2.66, 1.165), (-1.72, 1.170), (-1.72, 1.10), (-2.30, 0.98), (-2.95, 0.72)], 0.010, olive, name='cheek', bevel=0.002)
    w.mirrored('hull', cheek, T((1.478, 0, 0)) @ Matrix((Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0)))).transposed().to_4x4())
    def bin_(y0, y1, z1, z2, name, lids):
        """A box on the guard whose lid falls away to the outside"""
        x0, x1 = W + 0.005, 1.43
        p = {}
        for k, y in (('f', y0), ('b', y1)):
            for c, x, z in (('0', x0, 1.17), ('1', x1, 1.17), ('2', x1, z1), ('3', x0 + 0.05, z2), ('4', x0, z2)): p[k + c] = (x, y, z)
        fs = [('f0', 'f1', 'f2', 'f3', 'f4'), ('b0', 'b1', 'b2', 'b3', 'b4')] + [(f'f{a}', f'f{c}', f'b{c}', f'b{a}') for a, c in ('12', '23', '34', '01', '40')]
        box = box_of(p, fs, olive, bevel=0.012, rough=0.003, name=name, drop=(5, 6))
        slope = Vector((x0 + 0.05, 0, z2)) - Vector((x1, 0, z1))
        for i in range(lids):
            a, b_ = y0 + (y1 - y0) * i / lids, y0 + (y1 - y0) * (i + 1) / lids
            m = Matrix((Vector((0, 1, 0)), slope.normalized(), Vector((0, 1, 0)).cross(slope.normalized()))).transposed().to_4x4()
            m.translation = Vector((x1, (a + b_) / 2, z1)) + slope * 0.5
            if m.to_3x3().col[2].z < 0: m = m @ R(180, 'Y')
            wide, deep = b_ - a - 0.05, slope.length * 0.86
            plate = sheet([(-wide / 2, -deep / 2), (wide / 2, -deep / 2), (wide / 2, deep / 2), (-wide / 2, deep / 2)], 0.010, olive, name='lid', bevel=0.003, far=None)[0]
            things = plate.tall + put_all(hinge(0.10, olive), T((-wide * 0.3, deep / 2, 0.01))) + put_all(hinge(0.10, olive), T((wide * 0.3, deep / 2, 0.01)))
            bpy.data.objects.remove(plate.low)
            box[0].tall += put_all(things, m)
            box[0].tall += put_all(beam(0.05, 0.030, 0.014, iron, rough=0, bevel=0.003)[0].tall, T((x1, (a + b_) / 2, z1 - 0.03)) @ R(90, 'Y'))
        return box
    w.mirrored('hull', bin_(-1.70, -0.55, 1.44, 1.56, 'front bin', 2))
    w.mirrored('hull', bin_(-0.50, 0.66, 1.50, 1.62, 'air intake', 1))
    w.mirrored('hull', bin_(1.55, 2.48, 1.36, 1.44, 'rear bin', 2))
    w.add('hull', tools('shovel', wood, iron), T((1.31, 1.08, 1.20)))
    w.add('hull', tools('axe', wood, iron), T((-1.31, 1.08, 1.20)))
    w.add('hull', bedroll(tarp, band, 1.05, 0.13, 3, far=True), along((0.0, 1.20, 1.76), (1, 1.20, 1.76)))
    w.add('hull', jerrycan(olive), T((-0.75, 1.17, 1.625)) @ R(4, 'Z'))
    w.add('hull', jerrycan(olive), T((0.76, 1.15, 1.625)) @ R(-7, 'Z'))
    w.add('hull', cord([(-1.06, -1.2, 1.64), (-1.075, -0.4, 1.655), (-1.07, 0.3, 1.64), (-1.075, 1.4, 1.60), (-1.06, 2.3, 1.55)], 0.016, iron, 'forged', 4, strands=6, far=False, name='tow rope', lay=9, low_step=0.8))

    # --- Turret: slabs, 76 mm in front, with the heads of their bolts; the gun looks out of a hole
    tp, Z0, Z1, Z2 = {}, 1.735, 2.335, 2.385
    FY = RING.y - 1.02
    for k, x, y in (('a', 0.84, -1.02), ('b', 0.965, -0.20), ('c', 0.965, 0.62), ('d', 0.77, 1.14)):
        both(tp, k + '0', x, RING.y + y, Z0)
        both(tp, k + '1', x - 0.015, RING.y + y * 0.99, Z1 if y < -0.9 else Z2)
    hx, h0, h1, deep = 0.33, GUN_Z - 0.185, GUN_Z + 0.185, 0.26
    for s, x in (('L', hx), ('R', -hx)):
        for k, z in (('0', h0), ('1', h1)):
            tp['h' + k + s] = (x, FY + 0.01 * (z - Z0) / (Z1 - Z0), z)
            tp['k' + k + s] = (x, FY + deep, z)
    f = [('a0L', 'a0R', 'h0R', 'h0L'), ('a1L', 'a1R', 'h1R', 'h1L'), ('a0L', 'a1L', 'h1L', 'h0L'), ('a0R', 'a1R', 'h1R', 'h0R'), ('k0L', 'k0R', 'k1R', 'k1L')]
    f += [('h0L', 'h0R', 'k0R', 'k0L'), ('h1L', 'h1R', 'k1R', 'k1L'), ('h0L', 'h1L', 'k1L', 'k0L'), ('h0R', 'h1R', 'k1R', 'k0R')]
    f += [('d0L', 'd0R', 'd1R', 'd1L'), ('a1L', 'a1R', 'b1R', 'b1L'), ('b1L', 'b1R', 'c1R', 'c1L'), ('c1L', 'c1R', 'd1R', 'd1L')]
    for s in 'LR': f += [(p + '0' + s, q + '0' + s, q + '1' + s, p + '1' + s) for p, q in ('ab', 'bc', 'cd')]
    turret = box_of(tp, f, olive, bevel=0.016, welds=[('a1L', 'b1L'), ('a1R', 'b1R'), ('b1L', 'c1L'), ('b1R', 'c1R')], bead=0.016, name='turret')
    w.add('turret', turret)
    w.add('turret', turned([(0.80, -0.05), (0.80, 0.05), (0.70, 0.05)], olive, steps=18, far=False, name='turret ring'), T(RING))
    # Bolts as large as a fist, cones with a flat top
    bolt = turned([(0.066, 0.0), (0.066, 0.010), (0.034, 0.042), (0.0, 0.044)], olive, steps=6, far=False, bevel=0.004, name='bolt')
    bolt[0].tall += heads([(0, 0, 0.044)], (0, 0, 1), 0.030, olive, 'hex')
    places = []
    def wall(p, q, spots):
        """(share along, share up) on the wall between two corners seen from above"""
        for s in 'LR':
            A, B, C = Vector(tp[p + '0' + s]), Vector(tp[q + '0' + s]), Vector(tp[p + '1' + s])
            n = (B - A).cross(C - A).normalized()
            if n.dot(Vector(((A + B) / 2).xyz) - Vector((0, RING.y, A.z))) < 0: n = -n
            for u, v in spots:
                at = A.lerp(B, u) + (C - A) * v
                places.append(T(at) @ n.to_track_quat('Z', 'Y').to_matrix().to_4x4())
    wall('a', 'b', [(0.14, 0.20), (0.14, 0.80), (0.88, 0.80), (0.88, 0.20)])
    wall('b', 'c', [(0.52, 0.82), (0.52, 0.18), (0.95, 0.5)])
    wall('c', 'd', [(0.5, 0.78), (0.5, 0.22)])
    for s in (-1, 1): places += [T((s * 0.70, FY, z)) @ BOW for z in (1.83, 2.24)] + [T((s * 0.52, RING.y + 1.137, z)) @ R(-90, 'X') for z in (1.86, 2.24)]
    places += [T((s * 0.42, FY, 2.275)) @ BOW for s in (-1, 1)]
    w.add('turret', bolt, places[0], copies=[(m @ places[0].inverted(), 'turret') for m in places[1:]])
    for s in (1, -1):
        big = [[(0, 0.17), (-0.185, -0.135), (0.185, -0.135)]]
        gone = [[(0, 0.085), (-0.10, -0.090), (0.10, -0.090)]]
        turret_side = T((s * 0.965, RING.y + 0.24, 2.06)) @ flank(s)
        for shape, look, lift in ((big, white, 0.003), (gone, F.flat('olive within', (0.070, 0.068, 0.031)), 0.005)):
            o = decal(shape, look, lift=lift)
            o.matrix_world = turret_side
            turret[0].tall.append(o)

    # Gun: a round shield on trunnions within the hole, the sleeve, the tube in steps, a brake with two rims
    G = BONES['gun'][1]
    fwd = along((0, G[1], GUN_Z), (0, G[1] - 1, GUN_Z))
    w.add('gun', turned([(0.0, -0.315), (0.165, -0.315), (0.165, 0.315), (0.0, 0.315)], olive, steps=12, far_steps=7, name='mantlet', rough=0.002), along((0, G[1] + 0.02, GUN_Z), (1, G[1] + 0.02, GUN_Z)))
    w.add('gun', turned([(0.135, 0.05), (0.135, 0.24), (0.110, 0.28), (0.105, 0.44), (0.090, 0.46), (0.0, 0.46)], olive, steps=11, far_steps=6, name='sleeve', tolerance=0.008), fwd)
    w.add('gun', turned([(0.030, 0.1), (0.030, 0.30), (0.0, 0.30)], black, 'black', 6, far=False, name='coaxial gun'), fwd @ T((-0.20, 0.0, 0)))
    tube = turned([(0.078, 0.44), (0.078, 1.02), (0.070, 1.05), (0.058, 2.04), (0.066, 2.05), (0.100, 2.10), (0.104, 2.20), (0.100, 2.21), (0.070, 2.225), (0.070, 2.265), (0.098, 2.28), (0.098, 2.33), (0.086, 2.345), (0.046, 2.345), (0.046, 2.28)], olive, steps=12, far_steps=7, name='barrel', tolerance=0.006, sharp=40)
    tube += turned([(0.047, 2.30), (0.0, 2.30)], black, 'black', 8, far=False, bevel=0, name='bore')
    w.add('recoil', tube, fwd)

    # Roof: the cupola of the commander with its periscopes, a hatch in two halves beside it, and what else sticks out
    cup = turned([(0.375, -0.03), (0.375, 0.055), (0.345, 0.085), (0.325, 0.125), (0.290, 0.130), (0.280, 0.08), (0.0, 0.08)], olive, steps=16, far_steps=9, name='cupola', tolerance=0.008)
    w.add('turret', cup, T(CUPOLA))
    scope = beam(0.125, 0.055, 0.095, olive, 'armour', name='periscope', rough=0, bevel=0.010, far=None)
    scope[0].tall += put_all(beam(0.095, 0.008, 0.040, glass, rough=0, bevel=0.001)[0].tall, T((0, -0.029, 0.045)))
    at = [T(CUPOLA) @ R(45 * k + 22.5, 'Z') @ T((0, -0.345, 0.055)) for k in range(8)]
    w.add('turret', scope, at[0], copies=[(m @ at[0].inverted(), 'turret') for m in at[1:]])
    half = [(0.285 * math.sin(math.radians(a)), -0.285 * math.cos(math.radians(a))) for a in range(0, 181, 20)]
    for s, bone in ((-1, 'hatch'), (1, 'turret')):
        lid = sheet([(x, y) for x, y in half], 0.030, olive, name='cupola door', bevel=0.007)
        lid[0].tall += put_all(hinge(0.20, olive), T((0.262, 0, 0.0)) @ R(90, 'Z'))
        m = T(CUPOLA + Vector((s * 0.31, 0, 0.13))) @ (Matrix.Identity(4) if s > 0 else R(180, 'Z')) @ R(122, 'Y') @ T((-0.285, 0, 0))
        w.add(bone, lid, m)
    lid2 = sheet([(-0.27, -0.24), (0.27, -0.24), (0.27, 0.24), (-0.27, 0.24)], 0.034, olive, name='loader hatch', bevel=0.008, far=None)
    lid2[0].tall += put_all(hinge(0.3, olive), T((-0.27, 0, 0.02)) @ R(90, 'Z')) + put_all(hinge(0.3, olive), T((0.27, 0, 0.02)) @ R(90, 'Z')) + put_all(beam(0.008, 0.48, 0.006, black, rough=0, bevel=0.001)[0].tall, T((0, 0, 0.032)))
    w.add('turret', lid2, T((-0.42, RING.y + 0.24, 2.378)))
    for x, y in ((0.46, -0.45), (-0.46, -0.45)):
        w.add('turret', beam(0.15, 0.13, 0.11, olive, 'armour', name='roof periscope', rough=0, bevel=0.016, far=None), T((x, RING.y + y, 2.352)))
    w.add('turret', turned([(0.14, -0.02), (0.145, 0.04), (0.115, 0.07), (0.0, 0.082)], olive, steps=10, far=False, name='turret fan'), T((0.0, RING.y + 0.78, 2.385)))
    for x in (-0.60, 0.60):
        w.add('turret', rod([(x, RING.y + 0.98, 2.36), (x, RING.y + 0.98, 2.50), (x * 1.02, RING.y + 1.06, 3.50 if x > 0 else 3.2)], lambda t: 0.014 - 0.006 * t, iron, 'forged', 3, far=False, name='aerial', low_step=0.7))
    # A box behind with a blanket on it, a net thrown over the right side
    back = beam(0.98, 0.32, 0.36, olive, 'armour', name='turret bin', bevel=0.016, rough=0.005, far='low')
    back[0].tall += put_all(hinge(0.16, olive), T((-0.3, 0.16, 0.33))) + put_all(hinge(0.16, olive), T((0.3, 0.16, 0.33)))
    w.add('turret', back, T((0, RING.y + 1.31, 1.83)))
    w.add('turret', bedroll(tarp, band, 0.92, 0.105, 8), along((0, RING.y + 1.31, 2.29), (1, RING.y + 1.31, 2.29)))
    w.add('turret', bundle(net, (0.24, 0.78, 0.20), 2, 0.045), T((-0.93, RING.y + 0.42, 2.395)) @ R(8, 'Y'))

    # --- Running gear
    tracks(w, GEAR, [cast_link(steel, GEAR, ribs=(0.0,), stringers=(-0.47, -0.16, 0.16, 0.47), horns=((0.0, 0.050, 0.060, 0.080),), thick=0.022, pins=7, rib=0.026)])
    def road():
        bits = turned([(0.0, 0.190), (0.040, 0.190), (0.070, 0.175), (0.085, 0.130), (0.130, 0.105), (0.200, 0.085), (0.255, 0.075), (0.290, 0.095), (0.302, 0.128)], olive, steps=14, far_steps=8, tolerance=0.010, far_tolerance=0.03, name='wheel disc')
        for k in range(8):
            a = math.pi * k / 4
            bits[0].tall += heads([(0.110 * math.cos(a), 0.110 * math.sin(a), 0.116)], (0, 0, 1), 0.030, olive, 'hex')
            if k % 2: bits[0].tall += put_all(turned([(0.026, 0.0), (0.0, 0.0)], black, far=False, bevel=0)[0].tall, T((0.215 * math.cos(a), 0.215 * math.sin(a), 0.084)) @ R(8, 'X')) + put_all(turned([(0.032, 0.0), (0.028, 0.008), (0.024, 0.0)], olive, far=False, bevel=0)[0].tall, T((0.215 * math.cos(a), 0.215 * math.sin(a), 0.082)))
        bits += turned([(0.300, 0.130), (0.380, 0.132), (0.395, 0.118), (0.395, 0.030), (0.32, 0.020)], tyre, 'rubber', 15, 8, 0.008, 0.03, name='tyre', bevel=0.005)
        for k in range(24): bits[-1].tall += put_all(turned([(0.011, 0.0), (0.0, 0.0)], black, far=False, bevel=0)[0].tall, R(15 * k, 'Z') @ T((0.350, 0, 0.1325)))
        bits += turned([(0.32, -0.020), (0.395, -0.030), (0.395, -0.118), (0.380, -0.132), (0.16, -0.132)], tyre, 'rubber', 15, far=False, name='inner tyre', bevel=0.005)
        return put(bits, LYING)
    def drive():
        bits = turned([(0.0, 0.175), (0.085, 0.175), (0.100, 0.150), (0.110, 0.115), (0.19, 0.115), (0.235, 0.130), (0.270, 0.130), (0.270, 0.10), (0.20, 0.085)], olive, steps=14, far_steps=8, tolerance=0.010, name='sprocket disc')
        for k in range(8):
            a = R(45 * k, 'Z')
            bits[0].tall += heads([tuple(a @ Vector((0.150, 0, 0.115)))], (0, 0, 1), 0.028, olive, 'hex') + put_all(turned([(0.030, 0.0), (0.0, 0.0)], black, far=False, bevel=0)[0].tall, a @ R(22.5, 'Z') @ T((0.205, 0, 0.1235)) @ R(-15, 'Y'))
        bits = put(bits, LYING)
        for s in (1, -1): bits += put(toothed(0.345, 0.290, 20, 0.024, steel), T((s * 0.112, 0, 0)))
        bits += put(turned([(0.19, -0.10), (0.19, 0.10)], olive, steps=10, far=False, name='drum', bevel=0), LYING)
        return bits
    def idler():
        rim = turned([(0.205, 0.120), (0.262, 0.120), (0.270, 0.105), (0.270, -0.105), (0.262, -0.120), (0.205, -0.120), (0.200, 0.0)], olive, steps=14, far_steps=8, closed=True, tolerance=0.006, name='idler rim')
        hub = turned([(0.0, 0.160), (0.062, 0.160), (0.085, 0.140), (0.095, 0.060), (0.095, -0.08), (0.0, -0.08)], olive, steps=9, far=False, name='idler hub')
        hub[0].tall += heads([(0.070 * math.cos(a), 0.070 * math.sin(a), 0.150) for a in (math.pi * k / 3 for k in range(6))], (0, 0, 1), 0.022, olive, 'hex')
        web = turned([(0.095, 0.05), (0.205, 0.045)], olive, steps=12, far=False, name='idler web', bevel=0)
        for k in range(8):
            web[0].tall += put_all(beam(0.014, 0.030, 0.12, olive, rough=0, bevel=0.004)[0].tall, R(45 * k, 'Z') @ T((0.090, 0, 0.06)) @ R(90, 'Y'))
            web[0].tall += put_all(turned([(0.022, 0.0), (0.0, 0.0)], black, far=False, bevel=0)[0].tall, R(45 * k + 22.5, 'Z') @ T((0.152, 0, 0.0505)))
        return put(rim + hub + web, LYING)
    wheels(w, GEAR, road, idler, drive)
    w.mirrored('hull', turned([(0.0, -0.13), (0.21, -0.13), (0.24, -0.06), (0.22, 0.05), (0.0, 0.06)], olive, steps=12, far=False, name='final drive'), T((1.03, *GEAR.rear[:2])) @ LYING)


# --- Its commander, and what it does

TOUCH = {('turret', 'trunk'): 'he stands in the hatch: below the rim he goes through the dark floor of its opening'}
CREW, RIDE = 1, {0: ('turret', tuple(CUPOLA + Vector((0, 0.03, 0.14 - 1.06 * MAN / SCALE))))}
PICTURE = ((1024, 768), [(0, 0, 768), (768, 0, 256)])
SKIN, FAR_MAN = 1500, 330


def crew(k):
    from crews import commander
    return commander('England')


def clips(stage): tank_clips(stage, GEAR, recoil=0.34, rim=(CUPOLA, 0.308, 0.13, 24, 'RL'))
