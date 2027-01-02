"""
Panzer IV Ausf. H of 1943, the Panzer of Germany: long 7.5 cm KwK 40 L/48 with its double muzzle brake, eight small road wheels a side in four bogies on leaf springs, four return rollers,
skirts around the turret. Those along the hull are left off, as crews often lost them, so that the running gear is seen. Sheet: docs/ios-port/units/refs/Panzer.md.
"""
import math
import bpy  # before bmesh, which it brings along
from mathutils import Matrix, Vector
import finish as F
from hard import *
from tank import *

MODEL, SCALE, MAN = 'Panzer', 0.275, 0.330
RING, GUN_Z = Vector((0, -0.10, 1.67)), 1.975
YELLOW, GREENISH, BROWN = (0.245, 0.185, 0.078), (0.070, 0.082, 0.034), (0.092, 0.038, 0.020)
ROAD = [(-1.76 + 0.503 * i, 0.290, 0.235) for i in range(8)]
ROLLERS = [(-1.39, 0.935, 0.125), (-0.47, 0.945, 0.125), (0.52, 0.945, 0.125), (1.53, 0.935, 0.125)]
GEAR = Gear(1.235, ROAD, (-2.36, 0.690, 0.345), (2.46, 0.600, 0.305), ROLLERS, pitch=0.120, thick=0.050, sag=0.022, wide=0.40)
CUPOLA = Vector((0, RING.y + 0.74, 2.285))
BONES = {'hull': (None, (0, 0, 0.7)), 'turret': ('hull', tuple(RING)), 'gun': ('turret', (0, RING.y - 0.88, GUN_Z)), 'recoil': ('gun', (0, RING.y - 1.1, GUN_Z)), 'hatch': ('turret', tuple(CUPOLA + Vector((0, 0.27, 0.33)))), **GEAR.bones()}


def build(w):
    camo = F.paint('dark yellow', YELLOW, GREENISH, BROWN, patches=1.35, cover=(0.545, 0.585), chips=0.55, dust=0.28, mud=0.85, height=0.95, streaks=0.45)
    bare = F.paint('dark yellow, plain', YELLOW, chips=0.6, dust=0.3, mud=0.9, height=0.95)
    steel, black, tyre = F.track(), F.flat('black', (0.006, 0.006, 0.006)), F.rubber(height=1.0)
    wood, iron = F.timber('tool wood', (0.20, 0.115, 0.052), grey=0.2, mud=0.2), F.iron('tool iron', rust=0.35)
    white, dark, red = F.decal('white paint', (0.60, 0.59, 0.54)), F.decal('black paint', (0.018, 0.018, 0.020)), F.decal('red paint', (0.30, 0.030, 0.022))
    glass, rusty = F.flat('glass', (0.05, 0.055, 0.05), 0.15), F.iron('burnt steel', (0.075, 0.040, 0.026), rust=0.95)

    # --- Hull: a box between the tracks, and a wider one on top of them
    pts, H = {}, 0.93
    def both(k, x, y, z): pts[k + 'L'], pts[k + 'R'] = (x, y, z), (-x, y, z)
    for k, *at in (('a', H, -2.30, 0.50), ('b', H, -2.62, 0.72), ('c', H, -2.58, 1.10), ('d', H, -1.50, 1.235), ('e', H, 2.42, 1.235), ('f', H, 2.50, 0.75), ('g', H, 2.20, 0.42), ('h', H, -2.05, 0.42)): both(k, *at)
    f = [(p + 'L', p + 'R', q + 'R', q + 'L') for p, q in ('ab', 'bc', 'cd', 'de', 'ef', 'fg', 'gh', 'ha')] + [tuple(k + s for k in 'abcdefgh') for s in 'LR']
    lower = box_of(pts, f, camo, bevel=0.010, welds=[('bL', 'bR'), ('cL', 'cR'), ('dL', 'dR')], bead=0.018, name='hull', drop=(3,))
    w.add('hull', lower)
    pts2, W = {}, 1.28
    def both2(k, x, y, z): pts2[k + 'L'], pts2[k + 'R'] = (x, y, z), (-x, y, z)
    F_ = 0.955  # the front is narrower: its corners are cut off
    for k, *at in (('a', F_, -1.42, 1.115), ('b', F_, -1.50, 1.64), ('c', F_ - 0.01, -1.38, 1.665), ('m', W, -1.00, 1.115), ('n', W, -1.04, 1.645), ('o', W - 0.02, -1.00, 1.665), ('d', W - 0.02, 0.98, 1.665), ('e', W - 0.06, 2.34, 1.585), ('f', W - 0.06, 2.42, 1.42), ('g', W - 0.16, 2.44, 1.115)): both2(k, *at)
    f = [(p + 'L', p + 'R', q + 'R', q + 'L') for p, q in ('ab', 'bc', 'de', 'ef', 'fg')] + [('cL', 'cR', 'oR', 'dR', 'dL', 'oL'), ('gL', 'gR', 'mR', 'aR', 'aL', 'mL')]
    for s in 'LR': f += [tuple(k + s for k in 'abnm'), tuple(k + s for k in 'bcon'), tuple(k + s for k in 'mnodefg')]
    upper = box_of(pts2, f, camo, bevel=0.010, welds=[('aL', 'bL'), ('aR', 'bR'), ('mL', 'nL'), ('mR', 'nR'), ('bL', 'bR'), ('dL', 'dR')], bead=0.018, name='superstructure', drop=(6,))
    w.add('hull', upper)
    on = lambda *things: upper[0].tall.extend(things)
    on_low = lambda *things: lower[0].tall.extend(things)
    # Interlocking plates and bolts of the front
    front = lambda x, z: Vector((x, -1.42 - 0.152 * (z - 1.115), z))
    for x in [-0.88 + 0.1257 * i for i in range(15)]: on(head(tuple(front(x, 1.16)), (0, -1, 0.1), 0.045, camo, 'hex'))
    for x in (-0.90, 0.90):
        for z in (1.30, 1.45, 1.58): on(head(tuple(front(x, z)), (0, -1, 0.1), 0.045, camo, 'hex'))
    # Driver's visor, ball mount of the machine gun
    visor = beam(0.44, 0.17, 0.10, camo, 'armour', name='visor', bevel=0.022, rough=0.002)
    visor[0].tall += put_all(beam(0.30, 0.030, 0.012, black, rough=0, bevel=0.002)[0].tall, T((0, -0.01, 0.095)))
    w.add('hull', visor, T(front(0.52, 1.43)) @ R(90 + 8.7, 'X'))
    ball = turned([(0.205, 0.0), (0.205, 0.05), (0.175, 0.07), (0.160, 0.055), (0.145, 0.10), (0.085, 0.155), (0.055, 0.165), (0.0, 0.165)], camo, steps=12, far_steps=7, name='ball mount', tolerance=0.01)
    w.add('hull', ball, T(front(-0.56, 1.42)) @ R(90 + 8.7, 'X'))
    w.add('hull', rod([(0, 0, 0.13), (0, 0.0, 0.40)], 0.020, iron, 'forged', 5, far=False, name='bow gun'), T(front(-0.56, 1.42)) @ R(90 + 8.7, 'X'))
    # Glacis: two hatches over the brakes, a row of spare links with their bar
    lie = (Vector((0, -1.50, 1.235)) - Vector((0, -2.58, 1.10))).normalized()
    plate = lambda x, t: T(Vector((x, -2.58, 1.10)).lerp(Vector((x, -1.50, 1.235)), t)) @ Matrix((Vector((1, 0, 0)), lie, Vector((1, 0, 0)).cross(lie))).transposed().to_4x4()
    for x in (-0.58, 0.58):
        lid = sheet([(-0.24, -0.22), (0.24, -0.22), (0.24, 0.22), (-0.24, 0.22)], 0.028, camo, name='brake hatch', bevel=0.007, far=None)
        lid[0].tall += put_all(hinge(0.14, camo), T((-0.15, 0.22, 0.02))) + put_all(hinge(0.14, camo), T((0.15, 0.22, 0.02))) + put_all(turned([(0.05, 0), (0.05, 0.05), (0.03, 0.065), (0, 0.065)], camo)[0].tall, T((0, 0.0, 0.028)))
        w.add('hull', lid, plate(x, 0.56))
    row = []
    for i in range(7): row.append([cast_link(steel, GEAR, ribs=(-0.32, 0.32), stringers=(-0.48, -0.22, 0.22, 0.48), horns=((0, 0.05, 0.07, 0.075),))])
    for i, bits in enumerate(row): w.add('hull', bits, plate(-0.40 + 0.133 * i, 0.155) @ T((0, 0, 0.05)) @ R(180, 'X') @ R(90, 'Z'), far=None)
    w.add('hull', beam(1.12, 0.035, 0.03, camo, name='bar', bevel=0.004, rough=0, far=None), plate(0, 0.03) @ T((0, 0.13, 0.045)))
    for s in (-1, 1):
        w.add('hull', hook(camo, 0.17), T((s * 0.62, -2.61, 0.92)) @ R(96, 'X'), far=None)
        on_low(*heads([(s * 0.86, -2.62 + 0.11 * (z - 0.72), z) for z in (0.78, 0.90, 1.02)], (0, -1, 0), 0.045, camo, 'hex'))
    # Mudguards: shelves all along, hinged flaps at the ends
    guard = strip([(1.185, -2.80, 1.02), (1.185, -2.56, 1.118), (1.185, -2.28, 1.142), (1.185, 2.32, 1.142), (1.185, 2.62, 1.115), (1.185, 2.84, 0.96)], 0.53, camo, name='mudguard', thick=0.006)
    for y in [-2.0 + 0.42 * i for i in range(10)]: guard[0].tall += put_all(beam(0.50, 0.012, 0.014, camo, rough=0, bevel=0.003)[0].tall, T((1.185, y, 1.146)))
    w.mirrored('hull', guard)
    # Engine deck: two great hatches with louvres, intakes at the sides
    for s in (-1, 1):
        lid = sheet([(-0.42, -0.50), (0.42, -0.50), (0.42, 0.50), (-0.42, 0.50)], 0.030, camo, name='engine hatch', bevel=0.007, far=None)
        for dx in (-0.19, 0.19): lid[0].tall += put_all(grille(0.26, 0.40, 5, camo, black)[0].tall, T((dx, 0.12, 0.03)))
        lid[0].tall += put_all(hinge(0.20, camo), T((-0.2, -0.50, 0.02))) + put_all(hinge(0.20, camo), T((0.2, -0.50, 0.02)))
        w.add('hull', lid, T((s * 0.47, 1.58, 1.632)) @ R(-3.4, 'X'))
        flap = sheet([(-0.60, -0.16), (0.60, -0.16), (0.60, 0.16), (-0.60, 0.16)], 0.030, camo, name='intake flap', bevel=0.006, far=None)
        for dx in (-0.3, 0.3): flap[0].tall += put_all(grille(0.50, 0.22, 4, camo, black)[0].tall, T((dx, 0, 0.028)))
        face = Matrix((Vector((0, s, 0)), Vector((0, 0, 1)), Vector((s, 0, 0)))).transposed().to_4x4()
        w.add('hull', flap, T((s * 1.222, 1.72, 1.36)) @ face)
        # A vision slit for those inside
        on(*put_all(beam(0.24, 0.13, 0.05, camo, rough=0, bevel=0.015)[0].tall, T((s * 1.275, -0.98, 1.46)) @ face), *put_all(beam(0.15, 0.022, 0.012, black, rough=0, bevel=0.002)[0].tall, T((s * 1.325, -0.98, 1.46)) @ face))
    for x in (-0.45, 0.45):  # hatches of driver and wireless operator
        lid = sheet([(-0.27, -0.22), (0.27, -0.22), (0.27, 0.22), (-0.27, 0.22)], 0.026, camo, name='crew hatch', bevel=0.007, far=None)
        lid[0].tall += put_all(hinge(0.3, camo), T((0, 0.22, 0.015))) + put_all(turned([(0.055, 0), (0.055, 0.02), (0.0, 0.025)], camo)[0].tall, T((0, 0, 0.026)))
        w.add('hull', lid, T((x * 1.5, -1.16, 1.665)))
    # Behind: the big silencer across the tail, the small one of the turret's engine, smoke candles
    muffler = turned([(0.0, -0.74), (0.14, -0.73), (0.165, -0.70), (0.165, 0.70), (0.14, 0.73), (0.0, 0.74)], rusty, 'forged', 12, 7, 0.006, 0.03, name='silencer', rough=0.006)
    for z in (-0.45, 0.45): muffler[0].tall += put_all(turned([(0.166, -0.02), (0.175, -0.018), (0.175, 0.018), (0.166, 0.02)], camo, far=False)[0].tall, T((0, 0, z)))
    w.add('hull', muffler, along((0.10, 2.66, 0.98), (1, 2.66, 0.98)))
    w.add('hull', rod([(-0.55, 2.66, 1.05), (-0.55, 2.68, 1.22), (-0.58, 2.76, 1.30)], 0.045, rusty, 'forged', 6, far=False, name='tail pipe'))
    for s in (-1, 1): w.add('hull', hook(camo, 0.16), T((s * 0.62, 2.49, 0.72)) @ R(-90, 'X') @ R(180, 'Z'), far=None)
    idler_mount = turned([(0.0, -0.06), (0.15, -0.06), (0.17, 0.0), (0.11, 0.10), (0.0, 0.12)], bare, steps=10, far=False, name='idler mount')
    w.mirrored('hull', idler_mount, T((0.99, *GEAR.rear[:2])) @ LYING)
    drive_cover = turned([(0.0, -0.12), (0.30, -0.12), (0.31, 0.02), (0.20, 0.12), (0.0, 0.14)], bare, steps=12, far=False, name='final drive')
    drive_cover[0].tall += heads([(0.27 * math.cos(a), 0.27 * math.sin(a), 0.04) for a in (math.pi * k / 7 for k in range(14))], (0, 0, 1), 0.035, bare, 'hex')
    w.mirrored('hull', drive_cover, T((0.98, *GEAR.front[:2])) @ LYING)

    # What lies on the mudguards: air filters as for the south, jack, box, tools, lamp, spare wheels
    can = turned([(0.0, -0.24), (0.10, -0.24), (0.118, -0.22), (0.118, 0.20), (0.10, 0.24), (0.04, 0.26), (0.0, 0.26)], camo, steps=10, far_steps=6, name='air filter')
    w.add('hull', can, along((-1.36, 0.95, 1.245), (-1.36, 1.5, 1.245)), copies=[(T((0, 0, 0.245)), 'hull')])
    w.add('hull', rod([(-1.36, 1.20, 1.30), (-1.36, 1.45, 1.36), (-1.30, 1.62, 1.48), (-1.18, 1.72, 1.50)], 0.045, camo, 'armour', 6, far=False, name='filter hose'))
    crate = beam(0.30, 0.26, 0.86, camo, 'armour', name='tool box', bevel=0.010, rough=0.004)
    crate[0].tall += put_all(beam(0.05, 0.012, 0.09, iron, rough=0)[0].tall, T((0.10, 0.132, 0.25))) + put_all(beam(0.05, 0.012, 0.09, iron, rough=0)[0].tall, T((0.10, 0.132, 0.60)))
    w.add('hull', crate, along((1.350, 0.78, 1.272), (1.350, 2.2, 1.272)))
    jack = beam(0.15, 0.15, 0.62, bare, 'armour', name='jack', bevel=0.02, rough=0.004, far=None)
    w.add('hull', jack, along((-1.36, -0.42, 1.218), (-1.36, 0.2, 1.218)))
    w.add('hull', tools('shovel', wood, iron), T((-1.385, -0.95, 1.16)))
    w.add('hull', tools('axe', wood, iron), T((1.37, -1.05, 1.16)))
    w.add('hull', tools('bar', wood, iron), T((1.43, -1.35, 1.16)))
    spare = turned([(0.0, -0.05), (0.07, -0.05), (0.09, -0.02), (0.18, -0.01), (0.20, -0.05), (0.232, -0.05), (0.235, 0.05), (0.19, 0.055), (0.10, 0.03), (0.07, 0.08), (0.0, 0.08)], tyre, 'rubber', 12, far=False, name='spare wheel')
    w.add('hull', spare, T((1.345, -0.16, 1.385)) @ LYING, copies=[(T((0, 0.485, 0)), 'hull')])
    w.add('hull', beam(0.17, 1.02, 0.10, camo, 'armour', name='wheel rack', bevel=0.008, rough=0.002, far=None), T((1.345, 0.082, 1.145)))
    w.add('hull', lamp(camo, glass, 0.085), T((1.20, -2.14, 1.275)) @ R(90, 'X'))
    w.add('hull', rod([(1.20, -2.07, 1.13), (1.20, -2.07, 1.23)], 0.018, camo, 'armour', 4, far=False, name='lamp post'))
    w.add('hull', rod([(-1.16, 0.55, 1.70), (-1.16, 0.56, 1.80), (-1.17, 0.62, 3.20)], lambda t: 0.015 - 0.007 * t, iron, 'forged', 3, far=False, name='aerial', low_step=0.7))
    w.add('hull', cord([(-1.05, 2.38, 1.60), (-0.60, 2.44, 1.50), (0.0, 2.45, 1.46), (0.60, 2.44, 1.50), (1.05, 2.38, 1.60)], 0.017, iron, 'forged', 4, strands=6, far=False, name='tow rope', lay=9))
    for s in (1, -1):  # crosses of the army on the flanks
        face = Matrix((Vector((0, s, 0)), Vector((0, 0, 1)), Vector((s, 0, 0)))).transposed().to_4x4()
        for look, k in ((white, 1.0), (dark, 0.0)):
            arm, half = 0.150, 0.030 + 0.016 * k
            shape = [[(-arm, -half), (arm, -half), (arm, half), (-arm, half)], [(-half, -arm), (half, -arm), (half, arm), (-half, arm)]]
            o = decal(shape, look, lift=0.0015 + 0.001 * (1 - k))
            o.matrix_world = T((s * W, 0.72 if s < 0 else -0.10, 1.40)) @ face
            on(o)

    # --- Turret: six flat walls that lean in, doors in the sides, a flat roof that falls away in front
    pts3 = {}
    for k, x, y, z in (('a', 0.76, -1.00, 1.69), ('b', 1.02, -0.34, 1.69), ('c', 0.98, 0.50, 1.69), ('d', 0.60, 1.12, 1.69), ('e', 0.62, -0.86, 2.235), ('f', 0.79, -0.30, 2.285), ('g', 0.755, 0.45, 2.300), ('h', 0.46, 0.99, 2.300)):
        pts3[k + 'L'], pts3[k + 'R'] = (x, RING.y + y, z), (-x, RING.y + y, z)
    f = [('aL', 'aR', 'eR', 'eL'), ('dL', 'dR', 'hR', 'hL'), ('eL', 'eR', 'fR', 'fL'), ('fL', 'fR', 'gR', 'gL'), ('gL', 'gR', 'hR', 'hL')]
    for s in 'LR': f += [(p + s, q + s, r + s, t + s) for p, q, r, t in (('a', 'b', 'f', 'e'), ('b', 'c', 'g', 'f'), ('c', 'd', 'h', 'g'))]
    turret = box_of(pts3, f, camo, bevel=0.012, welds=[('aL', 'eL'), ('aR', 'eR'), ('bL', 'fL'), ('bR', 'fR'), ('cL', 'gL'), ('cR', 'gR'), ('dL', 'hL'), ('dR', 'hR'), ('eL', 'eR')], bead=0.020, name='turret')
    w.add('turret', turret)
    collar = turned([(0.93, -0.03), (0.93, 0.05), (0.80, 0.05)], camo, steps=20, far=False, name='turret ring')
    w.add('turret', collar, T(RING - Vector((0, 0, 0.0))))
    for s in (1, -1):
        out = (Vector((s * 1.0, RING.y + 0.1, 1.69)) - Vector((s * 0.77, RING.y + 0.1, 2.29)))
        face = Matrix((Vector((0, s, 0)), -out.normalized(), Vector((0, s, 0)).cross(-out.normalized()))).transposed().to_4x4()
        for dy in (-0.22, 0.22):
            door = sheet([(-0.21, -0.20), (0.21, -0.20), (0.21, 0.20), (-0.21, 0.20)], 0.030, camo, name='side door', bevel=0.008, far=None)
            door[0].tall += put_all(beam(0.20, 0.10, 0.030, camo, rough=0, bevel=0.01)[0].tall, T((0, 0.03, 0.028))) + put_all(beam(0.12, 0.018, 0.010, black, rough=0, bevel=0.002)[0].tall, T((0, 0.03, 0.056)))
            w.add('turret', door, T((s * 0.895, RING.y + 0.06 + dy * s, 1.985)) @ face)
    # Skirts: thin plates on brackets around it, open in front, with their own doors
    S0, S1 = 1.755, 2.345
    way = [(0.93, -0.98), (1.02, -0.90), (1.32, -0.40), (1.34, 0.40), (1.22, 0.98), (0.86, 1.42), (0.40, 1.58), (0.0, 1.60)]
    for s in (1, -1):
        line = [(s * x, RING.y + y) for x, y in way]
        import bmesh
        def wall(solid):
            b = bmesh.new()
            rows = [[b.verts.new((x, y, S0 + (0.10 if i == 0 else 0))), b.verts.new((x, y, S1 - (0.10 if i == 0 else 0)))] for i, (x, y) in enumerate(line)]
            for p, q in zip(rows, rows[1:]): b.faces.new((p[0], q[0], q[1], p[1]))
            bmesh.ops.recalc_face_normals(b, faces=b.faces)
            o = craft.from_bmesh(b, 'skirt high' if solid else 'skirt', camo if solid else None)
            if solid:
                craft.modify(o, 'SUBSURF', subdivision_type='SIMPLE', levels=3)
                craft.settle(o)
                uneven(o, 0.012, 0.4, 5 + s)
            craft.modify(o, 'SOLIDIFY', thickness=0.008 if solid else 0.018, offset=0)
            craft.settle(o)
            o.data.set_sharp_from_angle(angle=math.radians(55))
            return o
        high = wall(True)
        talls = [high]
        for i in (2, 3, 4):  # seams with their bolts
            x, y = line[i]
            talls += heads([(x + s * 0.006, y + 0.03, z) for z in (S0 + 0.06, (S0 + S1) / 2, S1 - 0.06)], (s, 0.2 * (i - 2.5), 0), 0.030, camo, 'dome')
            talls += put_all(beam(0.020, 0.012, S1 - S0 - 0.02, F.flat('seam', (0.03, 0.025, 0.015)), rough=0, bevel=0.002)[0].tall, T((x + s * 0.001, y, S0 + 0.01)))
        face = Matrix((Vector((0, s, 0)), Vector((0, 0, 1)), Vector((s, 0, 0)))).transposed().to_4x4()
        number = text('5 3 1', 0.285, red, bold=0.035)
        edge = text('5 3 1', 0.285, white, bold=0.075)
        for o, lift in ((edge, 0.002), (number, 0.0035)): o.matrix_world = T((s * 1.45, RING.y + 0.02, 2.055)) @ face
        talls += onto([edge], high, 0.3, 0.003) + onto([number], high, 0.3, 0.0045)
        w.add('turret', [Bit(wall(False), talls, 'armour', 'low')])
        for y in (-0.55, 0.30, 0.95):
            x0 = 0.80 if y < 0.9 else 0.60
            x1 = 1.27 if y < 0.9 else 1.22
            w.add('turret', rod([(s * x0, RING.y + y, 2.28), (s * x1, RING.y + y, 2.30)], 0.014, camo, 'armour', 3, far=False, name='bracket'))
    bin_ = beam(0.86, 0.36, 0.40, camo, 'armour', name='stowage bin', bevel=0.03, rough=0.006)
    w.add('turret', bin_, T((0, RING.y + 1.30, 1.80)), far=None)

    # Gun: a flat mantlet, the cradle's jacket, the tube in steps, the brake with two openings
    G = BONES['gun'][1]
    fwd = along((0, G[1], GUN_Z), (0, G[1] - 1, GUN_Z))
    shield = loft([(0.0, [(0.0, -0.235), (0.40, -0.235), (0.46, -0.10), (0.46, 0.10), (0.40, 0.235), (0.0, 0.235)]), (0.10, [(0.0, -0.225), (0.38, -0.225), (0.44, -0.09), (0.44, 0.09), (0.38, 0.225), (0.0, 0.225)]), (0.15, [(0.0, -0.18), (0.30, -0.18), (0.35, -0.07), (0.35, 0.07), (0.30, 0.18), (0.0, 0.18)])], camo, smooth=2, low_smooth=0, rough=0.002, creases=((0, 1), (1, 0.8)), name='mantlet')
    w.add('gun', shield, fwd @ T((0, 0, 0.06)))
    jacket = turned([(0.20, 0.16), (0.20, 0.24), (0.165, 0.30), (0.150, 0.66), (0.135, 0.70), (0.0, 0.70)], camo, steps=12, far_steps=7, name='jacket', tolerance=0.008)
    w.add('gun', jacket, fwd)
    w.add('gun', turned([(0.026, 0), (0.026, 0.10), (0.0, 0.10)], black, 'black', 6, far=False, name='coaxial gun'), fwd @ T((-0.27, 0.02, 0.18)))
    w.add('turret', turned([(0.045, 0), (0.045, 0.03), (0.0, 0.03)], black, 'black', 6, far=False, name='sight'), along((0.36, RING.y - 0.955, 2.0), (0.36, RING.y - 2, 2.0)))
    tube = barrel([(0.090, 0.66), (0.090, 1.30), (0.078, 1.34), (0.066, 2.05), (0.058, 2.98), (0.058, 3.02), (0.075, 3.03), (0.080, 3.06), (0.080, 3.09)], camo, black, 12)
    w.add('recoil', [b for b in tube[:1]], fwd)
    for b in tube[1:]:
        for o in b.things(): bpy.data.objects.remove(o)
    brake = turned([(0.060, 3.06), (0.100, 3.08), (0.104, 3.16), (0.100, 3.17), (0.066, 3.18), (0.066, 3.26), (0.100, 3.27), (0.106, 3.31), (0.100, 3.37), (0.082, 3.385), (0.048, 3.385), (0.048, 3.30)], camo, steps=12, far_steps=7, name='muzzle brake', tolerance=0.006, sharp=40)
    brake += turned([(0.049, 3.33), (0.0, 3.33)], black, 'black', 8, far=False, bevel=0, name='bore')
    w.add('recoil', brake, fwd)

    # Cupola with five blocks of glass under sliding shutters, a round hatch that is open
    cup = turned([(0.385, -0.02), (0.385, 0.03), (0.345, 0.06), (0.350, 0.235), (0.330, 0.275), (0.285, 0.285), (0.275, 0.20), (0.0, 0.20)], camo, steps=16, far_steps=9, name='cupola', tolerance=0.008)
    for k in range(5):
        a = R(72 * k + 36, 'Z')
        cup[0].tall += put_all(beam(0.24, 0.05, 0.13, camo, rough=0, bevel=0.018)[0].tall, a @ T((0, -0.350, 0.085))) + put_all(beam(0.16, 0.016, 0.040, black, rough=0, bevel=0.002)[0].tall, a @ T((0, -0.380, 0.125)))
    w.add('turret', cup, T(CUPOLA))
    lid = turned([(0.27, 0.0), (0.28, 0.02), (0.26, 0.035), (0.0, 0.045)], camo, steps=14, far_steps=7, name='cupola lid')
    lid[0].tall += put_all(hinge(0.2, camo), T((0, 0.25, 0.02)))
    w.add('hatch', lid, T(CUPOLA + Vector((0, 0.27, 0.30))) @ R(-100, 'X') @ T((0, -0.27, 0)))
    vent = turned([(0.16, -0.02), (0.16, 0.05), (0.13, 0.075), (0.0, 0.085)], camo, steps=10, far=False, name='fan cover')
    w.add('turret', vent, T((-0.28, RING.y - 0.12, 2.292)))

    # --- Running gear
    tracks(w, GEAR, [cast_link(steel, GEAR, ribs=(-0.30, 0.30), stringers=(-0.48, -0.22, 0.22, 0.48), horns=((0.0, 0.045, 0.060, 0.080),), thick=0.022, pins=8)])
    def road():
        bits = turned([(0.0, 0.155), (0.045, 0.155), (0.062, 0.135), (0.066, 0.095), (0.085, 0.075), (0.150, 0.070), (0.168, 0.120), (0.178, 0.135)], bare, steps=12, far_steps=7, tolerance=0.010, far_tolerance=0.03, name='wheel disc')
        bits[0].tall += heads([(0.105 * math.cos(a), 0.105 * math.sin(a), 0.072) for a in (math.pi * k / 4 for k in range(8))], (0, 0, 1), 0.022, bare, 'hex')
        bits += turned([(0.178, 0.137), (0.222, 0.137), (0.235, 0.122), (0.235, 0.045), (0.19, 0.035)], tyre, 'rubber', 13, 7, 0.008, 0.03, name='tyre', bevel=0.004)
        bits += turned([(0.19, -0.035), (0.235, -0.045), (0.235, -0.122), (0.222, -0.137), (0.10, -0.137)], tyre, 'rubber', 13, far=False, name='inner tyre', bevel=0.004)
        return put(bits, LYING)
    def drive():
        bits = turned([(0.0, 0.175), (0.06, 0.175), (0.085, 0.15), (0.095, 0.11), (0.20, 0.125), (0.215, 0.13), (0.285, 0.13), (0.285, 0.10), (0.215, 0.09)], bare, steps=14, far_steps=8, tolerance=0.010, name='sprocket disc')
        for k in range(8):
            a = R(45 * k, 'Z')
            hole = turned([(0.040, 0.0), (0.0, 0.0)], black, far=False, bevel=0)[0].tall
            bits[0].tall += put_all(hole, a @ T((0.150, 0, 0.1225))) + put_all(turned([(0.046, 0.0), (0.042, 0.010), (0.038, 0.0)], bare, far=False, bevel=0)[0].tall, a @ T((0.150, 0, 0.121)))
            bits[0].tall += heads([tuple(a @ R(22.5, 'Z') @ Vector((0.245, 0, 0.130)))], (0, 0, 1), 0.026, bare, 'hex')
        bits = put(bits, LYING)
        for s in (1, -1): bits += put(toothed(0.365, 0.315, 20, 0.022, bare), T((s * 0.115, 0, 0)))
        bits += put(turned([(0.20, -0.10), (0.20, 0.10)], bare, steps=10, far=False, name='drum', bevel=0), LYING)
        return bits
    def idler():
        rim = turned([(0.250, 0.085), (0.295, 0.085), (0.300, 0.07), (0.300, -0.07), (0.295, -0.085), (0.250, -0.085), (0.245, 0.0)], bare, steps=14, far_steps=8, closed=True, tolerance=0.006, name='idler rim')
        hub = turned([(0.0, 0.125), (0.05, 0.125), (0.075, 0.10), (0.08, -0.08), (0.0, -0.08)], bare, steps=9, far=False, name='idler hub')
        arm = rod([(0.06, 0, 0.0), (0.26, 0, 0.0)], 0.026, bare, 'armour', 5, far=False, name='idler spoke')
        arm[0].around = [R(360 * k / 7, 'Z') for k in range(1, 7)]
        return put(rim + hub + arm, LYING)
    wheels(w, GEAR, road, drive, idler)
    # Bogies: an arm to either wheel, and the pack of springs between them
    if True:
        y = (ROAD[0][0] + ROAD[1][0]) / 2
        arm = slab([(-0.28, -0.05), (0.28, -0.05), (0.28, 0.035), (0.10, 0.085), (0.07, 0.20), (-0.07, 0.20), (-0.10, 0.085), (-0.28, 0.035)], 0.10, bare, 'armour', bevel=0.014, name='bogie', far=None)
        for k in range(4): arm[0].tall += put_all(beam(0.020, 0.07, 0.50 - 0.09 * k, steel, rough=0, bevel=0.003)[0].tall, T((0.055 + 0.022 * k, 0.045, -0.25 + 0.045 * k)))
        arm[0].tall += put_all(turned([(0.0, 0.0), (0.055, 0.0), (0.06, -0.02), (0.06, -0.05)], bare, far=False)[0].tall, T((0.0, 0.075, 0)) @ R(-90, 'X'))
        m = Matrix((Vector((0, 0, 1)), Vector((1, 0, 0)), Vector((0, 1, 0)))).transposed().to_4x4()
        w.mirrored('hull', arm, T((1.005, y, 0.335)) @ m)
        w.parts[-1].copies += [(T((0, 1.006 * j, 0)) @ Matrix.Diagonal((s, 1, 1, 1)), 'hull') for j in range(1, 4) for s in (1, -1)]
    roller = turned([(0.0, 0.10), (0.04, 0.10), (0.05, 0.085), (0.10, 0.085), (0.125, 0.085), (0.125, 0.015), (0.09, 0.01), (0.09, -0.01), (0.125, -0.015), (0.125, -0.085), (0.0, -0.085)], tyre, 'rubber', 10, far=False, name='return roller', tolerance=0.008)
    w.mirrored('hull', put(roller, LYING), T((1.20, ROLLERS[0][0], ROLLERS[0][1])))
    w.parts[-1].copies += [(T((0, y - ROLLERS[0][0], z - ROLLERS[0][1])) @ Matrix.Diagonal((s, 1, 1, 1)), 'hull') for y, z, _ in ROLLERS[1:] for s in (1, -1)]


# --- Its commander, and what it does

TOUCH = {('turret', 'trunk'): 'he stands in the hatch: below the rim he goes through the dark floor of its opening'}
CREW, RIDE = 1, {0: ('turret', tuple(CUPOLA + Vector((0, 0.03, 0.28 - 1.17 * MAN / SCALE))))}
PICTURE = ((1024, 768), [(0, 0, 768), (768, 0, 256)])
SKIN, FAR_MAN = 1500, 330


def crew(k):
    from crews import commander
    return commander('Germany')


def clips(stage): tank_clips(stage, GEAR, recoil=0.40, rim=(CUPOLA, 0.308, 0.283))
