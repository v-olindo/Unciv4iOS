"""
T-34-85 of 1944, for Russia: sloped hull, turret cast in one piece for three, five large road wheels a side on Christie springs, the track lying on them. Sheet: docs/ios-port/units/refs/Tank-Russia.md.
Its commander looks out of the cupola. Metres, the front at -y, its left side at +x.
"""
import math
import bpy  # before bmesh, which it brings along
from mathutils import Matrix, Vector
import finish as F
from hard import *
from tank import *

MODEL, SCALE, MAN = 'Tank-Russia', 0.275, 0.330
RING, GUN_Z = Vector((0, -0.52, 1.60)), 2.035
GREEN = (0.066, 0.083, 0.032)
ROAD = [(y, 0.475, 0.415) for y in (-1.985, -1.025, 0.035, 0.945, 1.865)]
GEAR = Gear(1.235, ROAD, (-2.72, 0.680, 0.250), (2.640, 0.680, 0.312), pitch=0.172, thick=0.060, sag=0.035, wide=0.50)
TURRET = ('hull', tuple(RING))
BONES = {'hull': (None, (0, 0, 0.7)), 'turret': TURRET, 'gun': ('turret', (0, RING.y - 1.02, GUN_Z)), 'recoil': ('gun', (0, RING.y - 1.2, GUN_Z)), 'hatch': ('turret', (0.42, RING.y + 0.62, 2.735)), **GEAR.bones()}
CUPOLA = Vector((0.43, RING.y + 0.30, 2.44))


def build(w):
    green = F.paint('4BO', GREEN, chips=0.55, dust=0.38, mud=0.85, height=1.0, streaks=0.5)
    cast = F.paint('4BO on casting', GREEN, chips=0.45, dust=0.30, mud=0.2, cast=0.0055, streaks=0.55)
    steel, black, tyre = F.track(), F.flat('black', (0.006, 0.006, 0.006)), F.rubber(height=1.0)
    wood, iron, white = F.timber('tool wood', (0.20, 0.115, 0.052), grey=0.2, mud=0.2), F.iron('tool iron', rust=0.35), F.decal('white paint', (0.62, 0.60, 0.54))
    glass = F.flat('glass', (0.05, 0.055, 0.05), 0.15)
    canvas = F.canvas('tarpaulin', (0.125, 0.115, 0.062))

    # --- Hull: a wedge at both ends, sides that lean in by 40 degrees over the tracks
    A, B, D, N, TOP, LOW = 1.40, 0.90, 0.86, 1.02, 1.585, 0.42
    p = {'n': (D, -2.96, N), 'nw': (A, -2.96, N), 'gl': (B, -1.93, TOP), 'dr': (B, 1.72, TOP), 'rt': (0.98, 2.30, 1.50), 'rw': (A, 2.96, N), 'r': (D, 2.96, N), 'lf': (D, -2.22, LOW), 'lr': (D, 2.56, LOW), 'sf': (A, -2.96, N), 'sr': (A, 2.96, N)}
    pts = {}
    for k, (x, y, z) in p.items():
        pts[k + 'L'], pts[k + 'R'] = (x, y, z), (-x, y, z)
    f = [('glL', 'glR', 'nwR', 'nwL'), ('nL', 'nR', 'lfR', 'lfL'), ('glL', 'glR', 'drR', 'drL'), ('drL', 'drR', 'rtR', 'rtL'), ('rtL', 'rtR', 'rwR', 'rwL'), ('rL', 'rR', 'lrR', 'lrL'), ('lfL', 'lfR', 'lrR', 'lrL')]
    for s in 'LR':
        f += [('nw' + s, 'gl' + s, 'dr' + s, 'rt' + s, 'rw' + s), ('nw' + s, 'n' + s, 'r' + s, 'rw' + s), ('n' + s, 'lf' + s, 'lr' + s, 'r' + s)]
    welds = [('glL', 'nwL'), ('glR', 'nwR'), ('glL', 'glR'), ('glL', 'drL'), ('glR', 'drR'), ('drL', 'rtL', 'rwL'), ('drR', 'rtR', 'rwR')]
    hull = box_of(pts, f, green, bevel=0.014, rough=0.004, welds=welds, bead=0.020, name='hull')
    # The nose is a bar into which both plates run
    nose = rod([(-A, -2.955, N - 0.005), (A, -2.955, N - 0.005)], 0.062, green, 'armour', 6, 4, name='nose bar')
    w.add('hull', hull)
    w.add('hull', nose)
    def on_hull(*things):
        """Painted or bolted on: only baked"""
        hull[0].tall += things
    def glacis(x, t): return Vector((x, -2.96 + 1.03 * t, N + (TOP - N) * t))  # t: 0 at the nose, 1 at the deck
    slope = (glacis(0, 1) - glacis(0, 0)).normalized()
    def lying(at, turn=0): return T(at) @ Matrix((Vector((1, 0, 0)), slope, Vector((1, 0, 0)).cross(slope))).transposed().to_4x4() @ R(turn, 'Z')
    # The driver's hatch with its two periscopes, the ball of the machine gun
    door = sheet([(-0.29, -0.28), (0.29, -0.28), (0.29, 0.30), (-0.29, 0.30)], 0.065, green, name='driver hatch', bevel=0.02)
    door[0].tall += [*put_all(hinge(0.44, green), T((0, 0.33, 0.04)))]
    w.add('hull', door, lying(glacis(0.43, 0.56)))
    for x in (0.28, 0.58):
        b = beam(0.15, 0.13, 0.10, cast, 'armour', name='periscope', bevel=0.015, rough=0.002, far=None)
        w.add('hull', b, lying(glacis(x, 0.72)) @ T((0, 0, 0.05)))
    ball = turned([(0.26, -0.03), (0.245, 0.035), (0.20, 0.105), (0.115, 0.15), (0.095, 0.145), (0.09, 0.10), (0.0, 0.11)], cast, 'armour', 12, 7, 0.01, 0.03, name='ball mount', rough=0.006)
    w.add('hull', ball, lying(glacis(-0.43, 0.56)))
    w.add('hull', rod([(0, 0, 0.08), (0, -0.05, 0.36)], 0.017, iron, 'forged', 5, far=False, name='bow gun'), lying(glacis(-0.43, 0.56)))
    # Spare links on the glacis, hooks at the nose
    for x in (-0.42, 0.42):
        for s in (1,):
            w.add('hull', hook(green, 0.17), lying(glacis(x * 1.35, 0.10)) @ R(180, 'Z'), far=None)
    for i, x in enumerate((-0.25, 0.27)):
        bits = [cast_link(steel, GEAR, horn=i == 1)]
        w.add('hull', bits, lying(glacis(x * 0.98, 0.20)) @ T((0, 0, 0.045)) @ R(180, 'X'), far=None)
    for s in (-1, 1): on_hull(*heads([tuple(glacis(s * (1.16 - 0.10 * t), t)) for t in (0.15, 0.4, 0.65, 0.9)], tuple(Vector((1, 0, 0)).cross(slope)), 0.04, green, 'dome'))

    # Mudguards: flat shelves along the sides, turned down at the ends
    guard = strip([(1.245, -3.02, N - 0.14), (1.245, -2.90, N + 0.005), (1.245, 2.72, N + 0.005), (1.245, 3.04, N - 0.11)], 0.53, green, name='mudguard', thick=0.006)
    w.mirrored('hull', guard)

    # Fuel drums on the sides, a tool box, a saw, rails to hold on to
    drum = turned([(0, -0.45), (0.155, -0.45), (0.178, -0.43), (0.185, -0.42), (0.178, -0.40), (0.178, -0.02), (0.187, 0.0), (0.178, 0.02), (0.178, 0.40), (0.185, 0.42), (0.178, 0.43), (0.155, 0.45), (0, 0.45)], green, 'armour', 12, 7, 0.009, 0.03, name='fuel drum', rough=0.006)
    w.mirrored('hull', drum, along((1.27, 1.36, 1.30), (1.27, 2.0, 1.30)) @ T((0, 0, 0)))
    w.parts[-1].copies += [(T((0, -0.98, 0)), 'hull'), (T((0, -0.98, 0)) @ Matrix.Diagonal((-1, 1, 1, 1)), 'hull')]
    for y in (1.06, 1.66, 0.08, 0.68):
        on_hull(*put_all(beam(0.035, 0.010, 0.44, iron, rough=0)[0].tall, along((1.44, y, 1.21), (1.12, y, 1.47))))
    chest = beam(0.24, 0.17, 0.78, green, 'armour', name='tool box', bevel=0.010, rough=0.004)
    chest[0].tall += put_all(beam(0.05, 0.012, 0.09, iron, rough=0)[0].tall, T((0, 0.088, 0.35)))
    w.add('hull', chest, along((1.26, -2.02, 1.125), (1.26, -1.2, 1.125)))
    w.add('hull', chest_twin(green, iron), along((-1.25, -0.95, 1.125), (-1.25, 0.4, 1.125)))
    def flank(y, t, off=0.0): return Vector((A - 0.50 * t, y, N + (TOP - N) * t)) + Vector((0.565, 0, 0.5)).normalized() * off
    for s in (1, -1):
        for y in (-1.45, -0.75):
            a, b = flank(y, 0.80), flank(y + 0.42, 0.80)
            w.add('hull', handle((a.x * s, a.y, a.z), (b.x * s, b.y, b.z), (0.565 * s, 0, 0.5), green, 0.012))
    # Tow rope along the left side
    w.add('hull', cord([tuple(flank(-1.55, 0.34, 0.03)), tuple(flank(-0.4, 0.42, 0.03)), tuple(flank(0.6, 0.30, 0.03)), tuple(flank(1.0, 0.25, 0.03))], 0.018, iron, 'forged', 4, strands=6, far=False, name='tow rope', lay=9))
    saw = sheet([(-0.72, -0.05), (0.72, -0.05), (0.72, 0.03), (0.0, 0.095), (-0.72, 0.03)], 0.006, iron, 'forged', name='saw', far=None)
    w.add('hull', saw, T(Vector((-1, 1, 1)) * flank(-0.2, 0.55, 0.012)) @ Matrix((Vector((0, 1, 0)), Vector((0.5, 0, 0.565)).normalized(), Vector((-0.565, 0, 0.5)).normalized())).transposed().to_4x4())

    # Engine deck: doors with a grille over the fan, raised plates over the radiators
    deck = sheet([(-0.60, -0.32), (0.60, -0.32), (0.60, 0.42), (-0.60, 0.42)], 0.035, green, name='engine hatch', bevel=0.008)
    deck[0].tall += put_all(hinge(0.9, green), T((0, -0.34, 0.03))) + put_all(grille(0.62, 0.40, 9, green, black)[0].tall, T((0, 0.05, 0.035)))
    w.add('hull', deck, T((0, 0.94, TOP)))
    fan = grille(1.20, 0.66, 11, green, black)
    w.add('hull', fan, T((0, 2.02, 1.545)) @ R(-8.3, 'X'), far='low')
    for s in (-1, 1): on_hull(*put_all(grille(0.18, 0.9, 12, green, black)[0].tall, T((s * 0.77, 0.95, TOP + 0.004))))
    # Behind: the round hatch of the gearbox, two exhausts under cowls
    back = (Vector((0, 2.96, N)) - Vector((0, 2.30, 1.50))).normalized()
    def tail(x, t): return T(Vector((x, 2.96, N)).lerp(Vector((x, 2.30, 1.50)), t)) @ Matrix((Vector((-1, 0, 0)), -back, Vector((-1, 0, 0)).cross(-back))).transposed().to_4x4()
    round_ = turned([(0.315, 0.0), (0.315, 0.022), (0.30, 0.03), (0.0, 0.036)], green, steps=16, far=False, name='gearbox hatch')
    round_[0].tall += heads([(0.27 * math.cos(a), 0.27 * math.sin(a), 0.03) for a in (math.pi * k / 6 for k in range(12))], (0, 0, 1), 0.045, green, 'hex')
    round_[0].tall += put_all(hinge(0.26, green), T((0, -0.33, 0.01)))
    w.add('hull', round_, tail(0, 0.52))
    cowl = turned([(0.135, 0.0), (0.135, 0.10), (0.115, 0.17), (0.07, 0.205), (0.0, 0.21)], cast, steps=10, far_steps=6, name='exhaust cowl', rough=0.004)
    w.mirrored('hull', cowl, tail(0.52, 0.56) @ Matrix.Diagonal((0.95, 1.45, 1, 1)))
    pipe = turned([(0.066, 0.0), (0.066, 0.20), (0.055, 0.20), (0.055, 0.10), (0, 0.10)], iron, 'forged', 8, far=False, name='exhaust')
    w.mirrored('hull', pipe, T(tail(0.52, 0.34).translation) @ R(-118, 'X'))
    for s in (-1, 1): on_hull(*heads([tuple(tail(s * x, t).translation) for x in (0.86, 1.10) for t in (0.10, 0.35, 0.62, 0.88)], tuple(Vector((-1, 0, 0)).cross(-back)), 0.05, green, 'hex'))
    w.mirrored('hull', hook(green, 0.17), T((0.55, 2.79, 0.80)) @ R(-105, 'X') @ R(180, 'Z'), far=None)
    final = turned([(0.0, -0.10), (0.24, -0.10), (0.27, -0.06), (0.27, 0.04), (0.20, 0.10), (0.0, 0.12)], cast, steps=12, far=False, name='final drive')
    w.mirrored('hull', final, T((0.90, GEAR.rear[0], GEAR.rear[1])) @ LYING)

    # --- The turret, cast: outline narrow in front, widest behind the gun, a belly over the ring
    def line(k, back=1.0, front=1.0, dy=0.0): return [(x * k * 1.075, RING.y + dy + y * (front if y < 0 else back)) for x, y in ((0.0, -1.17), (0.44, -1.17), (0.56, -1.08), (0.87, -0.50), (0.965, -0.06), (0.965, 0.46), (0.87, 0.98), (0.62, 1.32), (0.50, 1.39), (0.0, 1.41))]
    turret = loft([(1.60, line(0.80, 0.70, 0.78)), (1.68, line(0.91, 0.86, 0.92)), (1.78, line(1.0)), (1.84, line(0.995, 0.997, 0.997)), (2.36, line(0.885, 0.935, 0.90)), (2.425, line(0.865, 0.92, 0.88)), (2.455, line(0.45, 0.50, 0.45))], cast, smooth=3, low_smooth=1, rough=0.010, grain=0.035, seed=7,
                  creases=((2, 0.65), (4, 0.35), (5, 0.95)), name='turret', bottom=False)
    # The seam of the two halves of the mould, and the join of the roof
    w.add('turret', turret)
    seam = []
    hull_tree = craft.tree_of(turret[0].tall[0])
    for i in range(61):
        a = 2 * math.pi * i / 60
        d = Vector((math.sin(a), -math.cos(a), 0))
        hit, n, _, _ = hull_tree.ray_cast(Vector((0, RING.y + 0.1, 1.90)) + d * 2, -d)
        if hit: seam.append(hit)
    turret[0].tall.append(mesh(Tube(seam, 0.009, 6), 'casting seam', cast, sharp=180))
    # Mantlet: a collar on trunnions, and a sleeve around the gun
    G = BONES['gun'][1]
    fwd = along((0, G[1], GUN_Z), (0, G[1] - 1, GUN_Z))
    collar = turned([(0.0, -0.10), (0.34, -0.10), (0.375, 0.02), (0.36, 0.14), (0.285, 0.245), (0.205, 0.33), (0.165, 0.47), (0.135, 0.62), (0.118, 0.66), (0.0, 0.66)], cast, steps=14, far_steps=8, rough=0.008, name='mantlet', tolerance=0.012)
    w.add('gun', collar, fwd @ Matrix.Diagonal((1.16, 0.90, 1, 1)))
    cheeks = turned([(0.0, -0.44), (0.24, -0.44), (0.285, -0.36), (0.285, 0.36), (0.24, 0.44), (0.0, 0.44)], cast, steps=12, far=False, name='trunnion housing', rough=0.006)
    w.add('turret', cheeks, along((0, G[1] + 0.02, GUN_Z), (1, G[1] + 0.02, GUN_Z)))
    w.add('gun', turned([(0.030, 0), (0.030, 0.07), (0.0, 0.07)], black, 'black', 6, far=False, name='coaxial gun'), fwd @ T((-0.235, 0.02, 0.22)))
    gun = barrel([(0.088, 0.30), (0.088, 0.95), (0.076, 0.98), (0.070, 1.9), (0.0625, 3.30), (0.065, 3.50), (0.060, 3.505), (0.0425, 3.505), (0.0425, 3.42)], green, black, 12)
    w.add('recoil', gun, fwd)

    # Cupola with its slits and a hatch in two halves, of which one is open
    cup = turned([(0.415, -0.05), (0.415, 0.235), (0.395, 0.262), (0.330, 0.268), (0.305, 0.262), (0.300, 0.18), (0.0, 0.18)], cast, steps=16, far_steps=9, name='cupola', rough=0.004, tolerance=0.008)
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.3
        slit = beam(0.17, 0.016, 0.030, black, rough=0, bevel=0.002)[0].tall
        cup[0].tall += put_all(slit, R(math.degrees(a), 'Z') @ T((0, -0.417, 0.105)))
        cup[0].tall += put_all(beam(0.24, 0.030, 0.10, cast, rough=0, bevel=0.01)[0].tall, R(math.degrees(a), 'Z') @ T((0, -0.408, 0.07)))
    w.add('turret', cup, T(CUPOLA))
    lid = turned([(0.31, 0.0), (0.315, 0.022), (0.29, 0.032), (0.0, 0.040)], green, steps=14, far_steps=7, name='cupola lid')
    lid[0].tall += put_all(hinge(0.30, green), T((0, 0.28, 0.02)))
    w.add('hatch', lid, T(CUPOLA + Vector((0, 0.30, 0.27))) @ R(-96, 'X') @ T((0, -0.30, 0)))
    # Loader's hatch, two mushrooms over the fans, periscopes, hooks, rails
    lid2 = turned([(0.29, 0.0), (0.295, 0.028), (0.27, 0.040), (0.0, 0.048)], green, steps=14, far=False, name='loader hatch')
    lid2[0].tall += put_all(hinge(0.26, green), T((0, 0.28, 0.02)))
    w.add('turret', lid2, T((-0.40, RING.y + 0.12, 2.435)) @ R(-5, 'Y'))
    dome = turned([(0.19, -0.03), (0.195, 0.045), (0.16, 0.105), (0.08, 0.13), (0.0, 0.135)], cast, steps=10, far_steps=6, name='fan cover', rough=0.004)
    w.add('turret', dome, T((0.21, RING.y + 0.90, 2.40)), copies=[(T((-0.42, 0, 0)), 'turret')])
    scope = turned([(0.075, -0.03), (0.075, 0.06), (0.055, 0.14), (0.0, 0.155)], cast, steps=8, far=False, name='turret periscope')
    w.add('turret', scope, T((0.40, RING.y - 0.50, 2.395)), copies=[(T((-0.82, 0.0, 0)), 'turret')])
    for s in (1, -1):
        for a, b in (((0.89, 0.34, 2.30), (0.855, 0.90, 2.30)), ((0.78, 1.10, 2.12), (0.63, 1.28, 2.12)), ((0.80, -0.56, 2.28), (0.875, -0.16, 2.28))):
            w.add('turret', handle((a[0] * 1.075 * s, RING.y + a[1], a[2]), (b[0] * 1.075 * s, RING.y + b[1], b[2]), (s, 0.1, 0.25), green, 0.012, 0.07))
    for s, y, z in ((1, -0.62, 2.34), (-1, -0.62, 2.34), (1, 1.00, 2.36), (-1, 1.00, 2.36)):
        w.add('turret', rod([(s * 0.60, RING.y + y - 0.05, z - 0.02), (s * 0.64, RING.y + y, z + 0.06), (s * 0.60, RING.y + y + 0.05, z - 0.02)], 0.017, green, 'armour', 4, far=False, name='lifting hook'))
    port = turned([(0.055, -0.02), (0.055, 0.03), (0.035, 0.045), (0.0, 0.05)], cast, steps=8, far=False, name='pistol port')
    w.mirrored('turret', port, along((0.975, RING.y + 0.18, 1.97), (2.0, RING.y + 0.18, 2.05)))
    # A rolled tarpaulin with straps on the back, and the aerial
    roll = turned([(0.0, -0.46), (0.085, -0.46), (0.105, -0.42), (0.10, 0.0), (0.105, 0.42), (0.085, 0.46), (0.0, 0.46)], canvas, 'canvas', 9, 6, 0.012, 0.03, bevel=0, rough=0.035, name='tarpaulin')
    for z in (-0.28, 0.28): roll[0].tall += put_all(turned([(0.103, -0.016), (0.112, -0.014), (0.112, 0.014), (0.103, 0.016)], F.iron('strap', (0.07, 0.04, 0.02), rust=0), far=False)[0].tall, T((0, 0, z)))
    w.add('turret', roll, along((0, RING.y + 1.46, 1.97), (1, RING.y + 1.46, 1.97)))
    w.add('turret', rod([(-0.56, RING.y - 0.34, 2.38), (-0.56, RING.y - 0.34, 2.52), (-0.57, RING.y - 0.32, 3.55)], lambda t: 0.014 - 0.006 * t, iron, 'forged', 3, far=False, name='aerial', low_step=0.6))

    # The number, by brush
    for s in (1, -1):
        m = Matrix((Vector((0, s, 0)), Vector((-0.19 * s, 0, 1)).normalized(), Vector((s, 0, 0.19)).normalized())).transposed().to_4x4()
        number = text('36', 0.40, white, bold=0.022)
        number.matrix_world = T((s * 1.10, RING.y + (-0.02 if s > 0 else 0.30), 1.90)) @ R(3 * s, 'Z') @ m
        turret[0].tall += onto([number], turret[0].tall[0], 0.4, 0.003)

    # Lamp and horn in front on the left
    w.add('hull', lamp(green, glass, 0.095), T((1.02, -2.12, 1.50)) @ R(90, 'X'))
    w.add('hull', rod([(1.02, -2.05, 1.30), (1.02, -2.05, 1.46)], 0.02, green, 'armour', 4, far=False, name='lamp post'))

    # --- Running gear
    tracks(w, GEAR, [cast_link(steel, GEAR)])
    def road():
        disc = [(0.0, 0.155), (0.060, 0.155), (0.085, 0.120), (0.090, 0.075), (0.16, 0.060), (0.27, 0.070), (0.318, 0.085), (0.330, 0.165), (0.345, 0.165)]
        bits = turned(disc, green, steps=14, far_steps=8, tolerance=0.012, far_tolerance=0.03, name='wheel disc')
        for k in range(12):  # ribs and holes of the cast wheel
            a = R(30 * k, 'Z')
            bits[0].tall += put_all(beam(0.022, 0.05, 0.19, green, rough=0, bevel=0.005, taper_d=0.6)[0].tall, a @ T((0.10, 0, 0.075)) @ R(90, 'Y'))
            hole = turned([(0.036, 0.0), (0.0, 0.0)], black, far=False, bevel=0)[0].tall
            bits[0].tall += put_all(hole, a @ R(15, 'Z') @ T((0.245, 0, 0.069)))
            bits[0].tall += put_all(turned([(0.040, 0.0), (0.036, 0.012), (0.033, 0.0)], green, far=False, bevel=0)[0].tall, a @ R(15, 'Z') @ T((0.245, 0, 0.068)))
        bits[0].tall += heads([(0.066 * math.cos(a), 0.066 * math.sin(a), 0.13) for a in (math.pi * k / 3 for k in range(6))], (0, 0, 1), 0.022, green, 'hex')
        bits += turned([(0.345, 0.17), (0.400, 0.17), (0.415, 0.15), (0.415, 0.035), (0.36, 0.02)], tyre, 'rubber', 16, 8, 0.008, 0.03, name='tyre', bevel=0.004)
        bits += turned([(0.36, -0.02), (0.415, -0.035), (0.415, -0.15), (0.400, -0.17), (0.20, -0.17)], tyre, 'rubber', 16, far=False, name='inner tyre', bevel=0.004)
        return put(bits, LYING)
    def idler():
        bits = turned([(0.0, 0.16), (0.05, 0.16), (0.075, 0.11), (0.085, 0.07), (0.17, 0.085), (0.20, 0.17), (0.245, 0.17), (0.250, 0.10), (0.235, 0.05), (0.235, -0.05), (0.250, -0.10), (0.250, -0.17)], green, steps=14, far_steps=7, tolerance=0.012, name='idler')
        for k in range(8): bits[0].tall += put_all(beam(0.022, 0.05, 0.13, green, rough=0, bevel=0.005)[0].tall, R(45 * k, 'Z') @ T((0.08, 0, 0.085)) @ R(90, 'Y'))
        return put(bits, LYING)
    def drive():
        bits = turned([(0.0, 0.17), (0.085, 0.17), (0.11, 0.13), (0.13, 0.085), (0.24, 0.10), (0.255, 0.17), (0.300, 0.17), (0.305, 0.07), (0.285, 0.055), (0.20, 0.05), (0.20, -0.05), (0.285, -0.055), (0.305, -0.07), (0.305, -0.17)], green, steps=14, far_steps=7, tolerance=0.012, name='drive')
        for k in range(6):  # rollers between the discs drive the horns of the track
            bits[0].tall += put_all(turned([(0.035, -0.06), (0.035, 0.06)], steel, far=False, bevel=0)[0].tall, R(60 * k, 'Z') @ T((0.245, 0, 0)))
            bits[0].tall += heads([tuple(R(60 * k, 'Z') @ Vector((0.245, 0, 0.105)))], (0, 0, 1), 0.055, green, 'hex')
            bits[0].tall += put_all(turned([(0.045, 0.0), (0.0, 0.0)], black, far=False, bevel=0)[0].tall, R(60 * k + 30, 'Z') @ T((0.19, 0, 0.096)))
        return put(bits, LYING)
    wheels(w, GEAR, road, idler, drive)


# --- Its commander, and what it does

TOUCH = {('turret', 'trunk'): 'he stands in the hatch: below the rim he goes through the dark floor of its opening'}
CREW, RIDE = 1, {0: ('turret', tuple(CUPOLA + Vector((0, 0.03, 0.26 - 1.17 * MAN / SCALE))))}
PICTURE = ((1024, 768), [(0, 0, 768), (768, 0, 256)])
SKIN, FAR_MAN = 1500, 330


def crew(k):
    from crews import commander
    return commander('Russia')


def clips(stage): tank_clips(stage, GEAR, rim=(CUPOLA, 0.345, 0.268, 36))


def chest_twin(green, iron):
    bits = beam(0.24, 0.17, 1.30, green, 'armour', name='long box', bevel=0.010, rough=0.004, far=None)
    for z in (0.35, 0.95): bits[0].tall += put_all(beam(0.05, 0.012, 0.09, iron, rough=0)[0].tall, T((0, 0.088, z)))
    return bits
