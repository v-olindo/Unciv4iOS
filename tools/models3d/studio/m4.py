"""
M4A3(75)W Sherman of 1944, the Tank of America: welded hull with one plate sloping at 47 degrees in front, cast turret, six small wheels a side in three bogies with upright volute springs,
rubber blocks on the tracks, a .50 on the turret roof, and the crew's belongings tied on wherever they hold. Sheet: docs/ios-port/units/refs/Tank-America.md.
"""
import math
import bpy  # before bmesh, which it brings along
from mathutils import Matrix, Vector
import craft
import finish as F
from hard import *
from tank import *

MODEL, SCALE, MAN = 'Tank-America', 0.275, 0.330
RING, GUN_Z = Vector((0, -0.25, 1.88)), 2.235
BOGIES = (-1.41, 0.05, 1.505)
ROAD = [(y + d, 0.314, 0.254) for y in BOGIES for d in (-0.415, 0.415)]
ROLLERS = [(y + 0.36, 0.895, 0.075) for y in BOGIES]
GEAR = Gear(1.055, ROAD, (-2.305, 0.740, 0.300), (2.54, 0.715, 0.280), ROLLERS, pitch=0.152, thick=0.060, sag=0.018, wide=0.42)
CUPOLA = Vector((-0.43, RING.y + 0.26, 2.605))
BONES = {'hull': (None, (0, 0, 0.7)), 'turret': ('hull', tuple(RING)), 'gun': ('turret', (0, RING.y - 0.86, GUN_Z)), 'recoil': ('gun', (0, RING.y - 1.1, GUN_Z)), 'hatch': ('turret', tuple(CUPOLA + Vector((-0.05, 0.31, 0.19)))), **GEAR.bones()}


def build(w, star_on=True, color=(0.088, 0.083, 0.036), serial='3081457'):
    olive = F.paint('olive drab', color, chips=0.5, dust=0.26, mud=0.9, height=0.95, streaks=0.45)
    cast = F.paint('olive drab, cast', color, chips=0.45, dust=0.24, mud=0.9, height=0.95, streaks=0.5, cast=0.0030)
    steel, black, tyre = F.track(), F.flat('black', (0.006, 0.006, 0.006)), F.rubber(height=1.0)
    block = F.rubber(height=1.3)
    wood, iron, crate_wood = F.timber('tool wood', (0.20, 0.115, 0.052), grey=0.2, mud=0.2), F.iron('tool iron', rust=0.35), F.timber('crate', (0.30, 0.19, 0.09), grey=0.3, mud=0.1)
    white, glass = F.decal('white paint', (0.62, 0.61, 0.56)), F.flat('glass', (0.05, 0.055, 0.05), 0.15)
    tarp, blanket, band = F.canvas('tarpaulin', (0.145, 0.125, 0.065)), F.canvas('blanket', (0.105, 0.072, 0.040)), F.iron('strap', (0.16, 0.125, 0.060), rust=0)
    gun_black = F.gunmetal('gun black') if hasattr(F, 'gunmetal') else F.iron('gun black', (0.022, 0.022, 0.024), rust=0.1)

    # --- Hull between the tracks, and the cast nose that is bolted on
    H, pts = 0.815, {}
    def both(store, k, x, y, z): store[k + 'L'], store[k + 'R'] = (x, y, z), (-x, y, z)
    for k, *at in (('a', H, -2.05, 0.445), ('b', H, -2.05, 1.12), ('c', H, 2.52, 1.12), ('d', H, 2.58, 0.80), ('e', H, 2.20, 0.445)): both(pts, k, *at)
    f = [(p + 'L', p + 'R', q + 'R', q + 'L') for p, q in ('ab', 'bc', 'cd', 'de', 'ea')] + [tuple(k + s for k in 'abcde') for s in 'LR']
    lower = box_of(pts, f, olive, bevel=0.010, name='hull', drop=(0, 1))
    for y in BOGIES: lower[0].tall += heads([(H, y + dy, z) for dy in (-0.16, 0.16) for z in (0.56, 0.68, 0.80, 0.92)], (1, 0, 0), 0.04, olive, 'hex') + heads([(-H, y + dy, z) for dy in (-0.16, 0.16) for z in (0.56, 0.68, 0.80, 0.92)], (-1, 0, 0), 0.04, olive, 'hex')
    w.add('hull', lower)
    def beak(front, wide=0.83): return [(0.0, front), (0.42, front), (0.62, front + 0.015), (wide, front + 0.10), (wide, -2.02), (0.0, -2.02)]
    nose = loft([(0.445, beak(-2.20)), (0.56, beak(-2.52)), (0.74, beak(-2.76)), (0.90, beak(-2.84)), (1.05, beak(-2.78)), (1.14, beak(-2.66))], cast, smooth=2, low_smooth=1, rough=0.006, grain=0.04, seed=3, creases=((0, 0.6), (5, 0.9)), name='nose')
    w.add('hull', nose)
    nose[0].tall += heads([(-0.72 + 0.16 * i, -2.69, 1.143) for i in range(10)], (0, 0, 1), 0.050, olive, 'hex') + put_all(beam(1.62, 0.055, 0.035, olive, rough=0, bevel=0.008)[0].tall, T((0, -2.66, 1.128)))
    final = turned([(0.0, -0.16), (0.27, -0.16), (0.285, -0.08), (0.25, 0.02), (0.12, 0.06), (0.0, 0.07)], cast, steps=12, far=False, name='final drive', rough=0.004)
    w.mirrored('hull', final, T((0.93, *GEAR.front[:2])) @ LYING)
    for s in (-1, 1):
        w.add('hull', hook(olive, 0.19), T((s * 0.62, -2.80, 0.74)) @ R(110, 'X'), far=None)

    # --- The wide box on top: glacis, sponsons over the tracks, a deck that falls towards the tail
    W, up = 1.310, {}
    for k, *at in (('a', W, -2.66, 1.130), ('b', W, -1.86, 1.880), ('c', W, 0.92, 1.880), ('d', W, 2.60, 1.600), ('e', W, 2.76, 1.12)): both(up, k, *at)
    f = [(p + 'L', p + 'R', q + 'R', q + 'L') for p, q in ('ab', 'bc', 'cd', 'de', 'ea')] + [tuple(k + s for k in 'abcde') for s in 'LR']
    upper = box_of(up, f, olive, bevel=0.012, welds=[('aL', 'bL'), ('aR', 'bR'), ('bL', 'bR'), ('bL', 'cL'), ('bR', 'cR'), ('cL', 'cR'), ('dL', 'dR')], bead=0.020, name='body')
    w.add('hull', upper)
    FALL = math.degrees(math.atan2(0.280, 1.68))  # the deck over the engine falls towards the tail
    def deck(x, y, up=0.0): return T((x, y, 1.880 - (y - 0.92) * 0.280 / 1.68)) @ R(-FALL, 'X') @ T((0, 0, up))
    on = lambda *things: upper[0].tall.extend(things)
    lie = leaning((0, -2.66, 1.130), (0, -1.86, 1.880))
    glacis = lambda x, y, z=0.0: lie @ T((x, y, z))
    # Ball mount of the hull gun in its cast swelling, lamps in their cages, lock of the gun, links as extra armour, a number
    ball = turned([(0.20, -0.02), (0.19, 0.035), (0.150, 0.075), (0.115, 0.085), (0.105, 0.125), (0.055, 0.155), (0.0, 0.16)], cast, steps=12, far_steps=7, name='ball mount', tolerance=0.01, rough=0.003)
    w.add('hull', ball, glacis(-0.60, 0.62))
    tip = glacis(-0.60, 0.62, 0.12).translation
    w.add('hull', rod([tuple(tip), tuple(tip + Vector((0, -0.34, 0.02)))], 0.021, gun_black, 'forged', 6, far=False, name='hull gun'))
    for s in (-1, 1):
        at = glacis(s * 0.96, 0.34, 0.10).translation
        w.add('hull', lamp(olive, glass, 0.080), T(at) @ R(90, 'X'))
        for dx in (-0.12, 0.0, 0.12):
            loop = [glacis(s * 0.96 + dx, 0.16).translation, glacis(s * 0.96 + dx, 0.20, 0.20).translation, glacis(s * 0.96 + dx, 0.42, 0.24).translation, glacis(s * 0.96 + dx, 0.56, 0.0).translation]
            w.add('hull', rod([tuple(p) for p in loop], 0.009, olive, 'armour', 3, far=False, name='lamp guard', low_step=0.20))
        w.add('hull', hook(olive, 0.15), glacis(s * 0.36, 0.06, 0.0), far=None)
    for i in range(5): w.add('hull', [cast_link(steel, GEAR, pad=(block, 0.045), horns=(), pins=2, chevron=True)], glacis(-0.02 + 0.16 * i - 0.06, 0.34, 0.03) @ R(180, 'X') @ R(90, 'Z'), far=None)
    w.add('hull', beam(1.00, 0.03, 0.03, olive, name='bar', bevel=0.004, rough=0, far=None), glacis(0.24, 0.10, 0.045))
    lock = rod([(-0.17, 0.0, 0.0), (-0.055, 0.0, 0.30), (0.055, 0.0, 0.30), (0.17, 0.0, 0.0)], 0.018, olive, 'armour', 4, far=False, name='gun lock', low_step=0.3)
    w.add('hull', lock, glacis(0.0, 0.94, 0.0) @ R(-50, 'X'))
    if star_on:
        number = text('USA ' + serial, 0.085, white, bold=0.002)
        for s in (1, -1):
            m = T((s * W, -1.02, 1.33)) @ flank(s)
            o = number if s > 0 else number.copy()
            if s < 0:
                o.data = number.data.copy()
                bpy.context.collection.objects.link(o)
            o.matrix_world = m @ T((0, 0, 0.003))
            on(o)
            mark = decal([star(0.235)], white, lift=0.003)
            mark.matrix_world = T((s * W, -0.02, 1.50)) @ flank(s)
            on(mark)
        # The star within a broken ring, for aircraft
        for shape in ([star(0.34)], ring_of(0.435, 0.050, 5)):
            o = decal(shape, white, lift=0.003)
            o.matrix_world = deck(0, 1.62) @ R(180, 'Z')
            on(o)
    # Two large hatches in front with their periscopes, caps of the fuel tanks, a fan between them
    for s in (-1, 1):
        lid = sheet([(s * x, y) for x, y in ((-0.27, -0.20), (0.20, -0.22), (0.27, 0.0), (0.22, 0.24), (-0.20, 0.26), (-0.27, 0.10))], 0.036, olive, name='hull hatch', bevel=0.010, far=None)
        lid[0].tall += put_all(hinge(0.26, olive), T((-0.05, 0.25, 0.02))) + put_all(beam(0.15, 0.11, 0.055, olive, rough=0, bevel=0.012)[0].tall, T((0.02, -0.02, 0.034)))
        w.add('hull', lid, T((s * 0.72, -1.55, 1.880)))
        cap = turned([(0.085, 0.0), (0.085, 0.030), (0.065, 0.045), (0.0, 0.048)], olive, steps=8, far=False, name='cap')
        w.add('hull', cap, T((s * 1.05, 0.80, 1.877)))
    fan = turned([(0.155, -0.01), (0.16, 0.045), (0.13, 0.080), (0.0, 0.095)], cast, steps=10, far=False, name='fan cover')
    w.add('hull', fan, T((0.0, -1.58, 1.88)))
    # Engine deck: two doors of grating side by side, and a plate behind
    for s in (-1, 1):
        door = grille(0.60, 0.86, 13, olive, black)
        w.add('hull', door, deck(s * 0.335, 1.58, -0.005) if not star_on else deck(s * 0.80, 1.58, -0.005) @ Matrix.Diagonal((0.72, 1, 1, 1)))
    # Tail: grille for the exhaust under the overhang, tow coupling, rack with belongings
    vent = grille(1.10, 0.34, 7, olive, black)
    w.add('hull', vent, T((0, 2.60, 0.88)) @ R(-80, 'X'))
    for s in (-1, 1): w.add('hull', hook(olive, 0.17), T((s * 0.62, 2.52, 0.70)) @ R(-90, 'X') @ R(180, 'Z'), far=None)
    idler_arm = turned([(0.0, -0.16), (0.10, -0.16), (0.12, -0.02), (0.09, 0.04), (0.0, 0.05)], cast, steps=9, far=False, name='idler mount')
    w.mirrored('hull', idler_arm, T((0.94, *GEAR.rear[:2])) @ LYING)
    for s in (-1, 1):  # tail lamps behind their guards
        on(*put_all(turned([(0.0, 0.0), (0.045, 0.0), (0.045, 0.06), (0.0, 0.065)], olive, far=False)[0].tall, T((s * 1.12, 2.70, 1.47)) @ R(-90, 'X')))

    # Fenders over the tracks in front and behind
    fender = strip([(1.065, -2.80, 0.94), (1.065, -2.74, 1.075), (1.065, -2.62, 1.135), (1.065, -2.40, 1.145)], 0.49, olive, name='fender', thick=0.006)
    w.mirrored('hull', fender)
    skirt = sheet([(-2.80, 0.94), (-2.74, 1.075), (-2.62, 1.135), (-2.34, 1.14), (-2.34, 1.02), (-2.62, 0.96)], 0.008, olive, name='fender cheek', bevel=0.002, far=None)
    w.mirrored('hull', skirt, T((W - 0.012, 0, 0)) @ Matrix((Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0)))).transposed().to_4x4())
    rail = beam(0.014, 0.05, 4.95, olive, 'armour', name='skirt rail', rough=0, bevel=0.003, far=None)
    rail[0].tall += heads([(0.010, 0.0, 0.10 + 0.24 * i) for i in range(21)], (1, 0, 0), 0.026, olive, 'hex')
    w.mirrored('hull', rail, along((W + 0.006, -2.30, 1.135), (W + 0.006, 2.7, 1.135), up=(0, 0, 1)) @ R(0, 'Z'))

    # --- What they carry: tools, a cable, bedrolls, cans, crates, a tarpaulin on the tail
    w.add('hull', tools('shovel', wood, iron), T((W + 0.03, 0.9, 1.68)) @ R(90, 'Y'))
    w.add('hull', tools('axe', wood, iron), T((-W - 0.03, 1.05, 1.66)) @ R(-90, 'Y'))
    w.add('hull', tools('bar', wood, iron), deck(-1.22, 1.65, 0.02))
    w.add('hull', cord([(-W - 0.025, -1.50, 1.68), (-W - 0.035, -0.9, 1.80), (-W - 0.03, 0.0, 1.82), (-W - 0.035, 1.0, 1.78), (-W - 0.03, 2.3, 1.56), (-W + 0.02, 2.70, 1.47)], 0.016, iron, 'forged', 4, strands=6, far=False, name='tow cable', lay=9, low_step=0.8))
    w.add('hull', bedroll(tarp, band, 1.60, 0.145, 3, far=True), along((0.05, 2.40, 1.775), (1, 2.40, 1.775)))
    w.add('hull', bedroll(blanket, band, 0.86, 0.110, 6), along((-0.62, 2.14, 1.785), (1, 2.18, 1.785)))
    box = beam(0.52, 0.34, 0.24, crate_wood, 'timber', name='ration crate', bevel=0.006, rough=0.002, far='low')
    for z in (0.08, 0.16): box[0].tall += put_all(beam(0.53, 0.35, 0.004, black, rough=0, bevel=0.0005)[0].tall, T((0, 0, z)))
    w.add('hull', box, deck(0.98, 2.28) @ R(6, 'Z'))
    for x, a in ((-0.58, 2), (-0.18, -3)): w.add('hull', jerrycan(olive), T((x, 2.835, 1.14)) @ R(a, 'Z'))
    w.add('hull', beam(1.30, 0.20, 0.022, olive, 'armour', name='rack', rough=0, bevel=0.004, far=None), T((-0.2, 2.83, 1.115)))
    w.add('hull', beam(0.50, 0.19, 0.30, tarp, 'canvas', name='musette bag', rough=0.03, bevel=0.05, far=None), T((0.30, 2.835, 1.14)))

    # --- Turret, cast: a round front, flat cheeks, the long bustle with the wireless in it
    def line(k, back=1.0, front=1.0): return [(x * k, RING.y + y * (front if y < 0 else back)) for x, y in ((0.0, -0.97), (0.44, -0.965), (0.66, -0.84), (0.90, -0.42), (0.985, 0.05), (0.965, 0.50), (0.80, 0.98), (0.52, 1.25), (0.0, 1.28))]
    turret = loft([(1.875, line(0.88, 0.72, 0.90)), (1.94, line(0.955, 0.78, 0.97)), (2.03, line(0.975, 0.985, 1.0)), (2.34, line(0.960, 0.995, 0.985)), (2.52, line(0.915, 0.965, 0.935)), (2.600, line(0.82, 0.89, 0.82)), (2.622, line(0.45, 0.50, 0.45))], cast, smooth=3, low_smooth=1, rough=0.008, grain=0.035, seed=11,
                  creases=((2, 0.30), (4, 0.38), (5, 0.30)), name='turret')
    w.add('turret', turret)
    skin = craft.tree_of(turret[0].tall[0])
    seam = []
    for i in range(61):
        a = 2 * math.pi * i / 60
        d = Vector((math.sin(a), -math.cos(a), 0))
        hit, *_ = skin.ray_cast(Vector((0, RING.y + 0.1, 2.14)) + d * 2, -d)
        if hit: seam.append(hit)
    turret[0].tall.append(mesh(Tube(seam, 0.007, 6), 'casting seam', cast, sharp=180))
    port = turned([(0.095, -0.03), (0.095, 0.025), (0.070, 0.045), (0.0, 0.05)], cast, steps=8, far=False, name='pistol port')
    hit, n, *_ = skin.ray_cast(Vector((2, RING.y + 0.55, 2.24)), Vector((-1, 0, 0)))
    w.add('turret', port, T(hit) @ n.to_track_quat('Z', 'Y').to_matrix().to_4x4())
    for s, y, z in ((1, -0.52, 2.50), (-1, -0.52, 2.50), (1, 0.92, 2.52), (-1, 0.92, 2.52)):
        x = s * (0.70 if y < 0 else 0.68)
        w.add('turret', rod([(x, RING.y + y - 0.05, z - 0.02), (x + s * 0.04, RING.y + y, z + 0.06), (x, RING.y + y + 0.05, z - 0.02)], 0.016, olive, 'armour', 4, far=False, name='lifting eye'))

    # Gun: the flat plate of the turret front, a wide curved shield that moves with the gun, the sleeve and a plain tube
    G = BONES['gun'][1]
    fwd = along((0, G[1], GUN_Z), (0, G[1] - 1, GUN_Z))
    plate = loft([(0.02, [(0.0, -0.285), (0.46, -0.285), (0.60, -0.19), (0.60, 0.20), (0.46, 0.27), (0.0, 0.27)]), (0.155, [(0.0, -0.27), (0.44, -0.27), (0.575, -0.18), (0.575, 0.19), (0.44, 0.255), (0.0, 0.255)])], cast, smooth=2, low_smooth=0, rough=0.003, creases=((1, 0.8), (0, 1)), name='gun plate')
    plate[0].tall += heads([(x, y, 0.155) for x, y in ((-0.50, -0.14), (-0.50, 0.02), (-0.50, 0.17), (0.50, -0.14), (0.50, 0.02), (0.50, 0.17))], (0, 0, 1), 0.045, olive, 'hex')
    w.add('turret', plate, fwd)
    shield = loft([(0.155, [(0.0, -0.225), (0.40, -0.225), (0.46, -0.13), (0.46, 0.13), (0.40, 0.215), (0.0, 0.215)]), (0.235, [(0.0, -0.215), (0.34, -0.21), (0.42, -0.12), (0.42, 0.12), (0.34, 0.205), (0.0, 0.205)]), (0.315, [(0.0, -0.15), (0.13, -0.15), (0.18, -0.08), (0.18, 0.08), (0.13, 0.15), (0.0, 0.15)]), (0.39, [(0.0, -0.118), (0.06, -0.110), (0.112, -0.05), (0.112, 0.05), (0.06, 0.110), (0.0, 0.118)])], cast, smooth=2, low_smooth=1, rough=0.004, creases=((0, 0.9), (3, 0.9)), name='gun shield', seed=4)
    w.add('gun', shield, fwd)
    for x, r in ((-0.27, 0.021), (0.29, 0.028)): w.add('gun', turned([(r * 1.6, 0.0), (r * 1.6, 0.03), (r, 0.035), (r, 0.10 if x < 0 else 0.032), (0.0, 0.10 if x < 0 else 0.030)], black, 'black', 6, far=False, name='coaxial gun'), fwd @ T((x, 0.02, 0.225)))
    tube = barrel([(0.082, 0.36), (0.082, 0.74), (0.074, 0.76), (0.066, 1.20), (0.056, 2.02), (0.060, 2.03), (0.060, 2.15), (0.054, 2.155), (0.038, 2.155), (0.038, 2.08)], olive, black, 12)
    w.add('recoil', tube, fwd)

    # Cupola with six blocks of glass, its lid stands open behind; the oval hatch of the loader; the .50 on its post between them
    cup = turned([(0.395, -0.04), (0.395, 0.03), (0.365, 0.055), (0.350, 0.155), (0.325, 0.190), (0.285, 0.195), (0.275, 0.12), (0.0, 0.12)], cast, steps=16, far_steps=9, name='cupola', tolerance=0.008, rough=0.002)
    for k in range(6):
        a = R(60 * k, 'Z')
        cup[0].tall += put_all(beam(0.215, 0.05, 0.095, cast, rough=0, bevel=0.018)[0].tall, a @ T((0, -0.350, 0.055))) + put_all(beam(0.165, 0.016, 0.050, glass, rough=0, bevel=0.002)[0].tall, a @ T((0, -0.374, 0.080)))
    w.add('turret', cup, T(CUPOLA))
    lid = turned([(0.275, 0.0), (0.285, 0.022), (0.265, 0.036), (0.0, 0.048)], olive, steps=14, far_steps=7, name='cupola lid')
    lid[0].tall += put_all(hinge(0.2, olive), T((0, 0.26, 0.02))) + put_all(turned([(0.085, 0.045), (0.085, 0.075), (0.0, 0.080)], olive, far=False)[0].tall, Matrix.Identity(4))
    w.add('hatch', lid, T(CUPOLA + Vector((-0.05, 0.31, 0.19))) @ R(9, 'Z') @ R(-104, 'X') @ T((0, -0.285, 0)))
    hatch = loft([(0.0, [(0.0, -0.30), (0.15, -0.28), (0.235, -0.14), (0.235, 0.14), (0.15, 0.28), (0.0, 0.30)]), (0.040, [(0.0, -0.29), (0.145, -0.27), (0.225, -0.135), (0.225, 0.135), (0.145, 0.27), (0.0, 0.29)])], olive, smooth=2, low_smooth=0, rough=0, creases=((0, 1), (1, 0.9)), name='loader hatch', far_smooth=None)
    hatch[0].tall += put_all(hinge(0.24, olive), T((0.23, 0, 0.03)) @ R(90, 'Z'))
    w.add('turret', hatch, T((0.44, RING.y + 0.28, 2.598)) @ R(3, 'Y'))
    scope = beam(0.14, 0.13, 0.10, olive, 'armour', name='roof periscope', rough=0, bevel=0.018, far=None)
    w.add('turret', scope, T((-0.44, RING.y - 0.38, 2.582)) @ R(3, 'X'), copies=[(T((0.90, 0.02, 0)), 'turret')])
    fan2 = turned([(0.135, -0.02), (0.14, 0.035), (0.11, 0.070), (0.0, 0.080)], cast, steps=10, far=False, name='turret fan')
    w.add('turret', fan2, T((0.18, RING.y + 1.02, 2.592)))
    w.add('turret', rod([(0.0, RING.y + 0.58, 2.59), (0.0, RING.y + 0.58, 2.89)], lambda t: 0.050 - 0.022 * t, olive, 'armour', 6, far=False, name='post'))
    w.add('turret', browning(gun_black, black, olive), T((0.0, RING.y + 0.58, 2.93)) @ R(14, 'Z') @ R(-3, 'X'))
    w.add('turret', rod([(0.56, RING.y + 0.98, 2.56), (0.56, RING.y + 0.98, 2.70), (0.58, RING.y + 1.05, 3.85)], lambda t: 0.015 - 0.007 * t, iron, 'forged', 3, far=False, name='aerial', low_step=0.7))
    w.add('turret', bedroll(blanket, band, 0.80, 0.115, 9), along((0.02, RING.y + 1.36, 2.31), (1, RING.y + 1.36, 2.31)))
    w.add('turret', bundle(tarp, (0.46, 0.24, 0.30), 4, 0.05), T((-0.36, RING.y + 1.33, 2.12)) @ R(10, 'Z'))

    # --- Running gear
    edge = GEAR.wide / 2 + 0.014
    tracks(w, GEAR, [cast_link(steel, GEAR, pad=(block, 0.050), horns=((-edge, 0.032, 0.10, 0.10), (edge, 0.032, 0.10, 0.10)), pins=2, chevron=True)])
    def road():
        bits = turned([(0.0, 0.140), (0.036, 0.140), (0.048, 0.125), (0.055, 0.085), (0.100, 0.060), (0.150, 0.050), (0.185, 0.062), (0.196, 0.105)], olive, steps=12, far_steps=7, tolerance=0.010, far_tolerance=0.03, name='wheel disc')
        for k in range(6):
            a = R(60 * k, 'Z')
            bits[0].tall += put_all(turned([(0.019, 0.0), (0.0, 0.0)], black, far=False, bevel=0)[0].tall, a @ T((0.145, 0, 0.0525))) + put_all(beam(0.030, 0.012, 0.085, olive, rough=0, bevel=0.005)[0].tall, a @ R(30, 'Z') @ T((0.065, 0, 0.066)) @ R(90, 'Y') @ R(90, 'Z'))
        bits += turned([(0.194, 0.108), (0.240, 0.110), (0.254, 0.096), (0.254, -0.096), (0.240, -0.110), (0.10, -0.110)], tyre, 'rubber', 13, 7, 0.008, 0.03, name='tyre', bevel=0.006)
        return put(bits, LYING)
    def drive():
        bits = turned([(0.0, 0.215), (0.070, 0.215), (0.085, 0.200), (0.095, 0.175), (0.150, 0.170), (0.165, 0.160), (0.235, 0.162), (0.235, 0.140), (0.160, 0.130)], olive, steps=13, far_steps=8, tolerance=0.010, name='sprocket disc')
        for k in range(13):
            a = R(360 / 13 * k, 'Z')
            bits[0].tall += heads([tuple(a @ Vector((0.200, 0, 0.162)))], (0, 0, 1), 0.030, olive, 'hex')
        bits[0].tall += heads([(0.122 * math.cos(a), 0.122 * math.sin(a), 0.172) for a in (math.pi * k / 4 for k in range(8))], (0, 0, 1), 0.030, olive, 'hex')
        bits = put(bits, LYING)
        for s in (1, -1): bits += put(toothed(0.345, 0.270, 13, 0.026, steel), T((s * 0.148, 0, 0)))
        bits += put(turned([(0.185, -0.135), (0.185, 0.135)], olive, steps=10, far=False, name='drum', bevel=0), LYING)
        return bits
    def idler():
        bits = turned([(0.0, 0.130), (0.045, 0.130), (0.062, 0.110), (0.070, 0.070), (0.130, 0.055), (0.210, 0.060), (0.225, 0.105), (0.272, 0.110), (0.280, 0.100), (0.280, -0.100), (0.272, -0.110), (0.10, -0.110)], olive, steps=13, far_steps=8, tolerance=0.008, name='idler')
        for k in range(6):
            a = R(60 * k, 'Z')
            bits[0].tall += put_all(turned([(0.036, 0.0), (0.0, 0.0)], black, far=False, bevel=0)[0].tall, a @ T((0.150, 0, 0.0585))) + put_all(turned([(0.042, 0.0), (0.038, 0.008), (0.034, 0.0)], olive, far=False, bevel=0)[0].tall, a @ T((0.150, 0, 0.0575)))
        return put(bits, LYING)
    wheels(w, GEAR, road, drive, idler)
    # Bogies: the bracket between two wheels, arms that reach to their hubs, a pair of volute springs, a roller on an arm behind and a skid on top
    side = Matrix((Vector((0, 0, 1)), Vector((0, 1, 0)), Vector((-1, 0, 0)))).transposed().to_4x4()  # outline (along z, across y), thick along x
    bracket = slab([(-0.16, -0.085), (-0.16, 0.085), (0.02, 0.120), (0.10, 0.205), (0.30, 0.215), (0.34, 0.16), (0.34, -0.16), (0.30, -0.215), (0.10, -0.205), (0.02, -0.120)], 0.36, cast, 'armour', bevel=0.022, name='bogie', rough=0.004)
    for y in (-0.075, -0.025, 0.025, 0.075): bracket[0].tall += put_all(beam(0.018, 0.020, 0.30, cast, rough=0, bevel=0.006)[0].tall, T((y, -0.186, -0.02)))
    bracket[0].tall += heads([(y, -0.182, z) for y in (-0.165, 0.165) for z in (0.14, 0.27)] + [(y, -0.182, -0.13) for y in (-0.05, 0.05)], (0, -1, 0), 0.035, olive, 'hex')
    turn = Matrix((Vector((0, 1, 0)), Vector((-1, 0, 0)), Vector((0, 0, 1)))).transposed().to_4x4()  # x of the slab along the tank, its front outwards
    at0 = T((1.035, BOGIES[0], 0.590)) @ turn
    others = lambda: [(T((0, y - BOGIES[0], 0)) @ Matrix.Diagonal((s, 1, 1, 1)), 'hull') for y in BOGIES for s in (1, -1) if (y, s) != (BOGIES[0], 1)]
    w.add('hull', bracket, at0, copies=others())
    for q in (-1, 1):
        arm = slab([(0.0, -0.045), (0.05, -0.055), (0.34, -0.030), (0.41, -0.045), (0.455, 0.0), (0.41, 0.045), (0.34, 0.045), (0.05, 0.075), (0.0, 0.06)], 0.055, cast, 'armour', bevel=0.014, name='arm', rough=0.002, far=None)
        arm[0].tall += heads([(0.0, 0.028, 0.415), (0.0, -0.028, 0.415)], (0, 1, 0), 0.06, olive, 'hex')
        lay = Matrix((Vector((0, 0, 1)), Vector((1, 0, 0)), Vector((0, q, 0)))).transposed().to_4x4()
        w.add('hull', arm, T((1.205, BOGIES[0], 0.345)) @ lay, copies=others())
        spring = turned([(0.062, 0.0), (0.080, 0.010), (0.080, 0.030), (0.066, 0.040), (0.074, 0.050), (0.074, 0.075), (0.058, 0.085), (0.066, 0.095), (0.066, 0.14)], steel, 'forged', 8, far=False, name='volute spring', tolerance=0.02)
        w.add('hull', spring, T((1.13, BOGIES[0] + q * 0.155, 0.545)), copies=others())
    roller = turned([(0.0, 0.115), (0.03, 0.115), (0.045, 0.100), (0.075, 0.098), (0.075, -0.098), (0.0, -0.10)], steel, 'forged', 9, far=False, name='return roller', tolerance=0.008)
    w.add('hull', put(roller, LYING), T((1.055, ROLLERS[0][0], ROLLERS[0][1])), copies=others())
    w.add('hull', rod([(1.19, BOGIES[0] + 0.12, 0.90), (1.20, BOGIES[0] + 0.24, 0.885), (1.19, ROLLERS[0][0], ROLLERS[0][1])], 0.030, cast, 'armour', 5, far=False, name='roller arm'), copies=others())


# --- Its commander, and what it does

TOUCH = {('turret', 'trunk'): 'he stands in the hatch: below the rim he goes through the dark floor of its opening', ('turret', 'arms'): 'his left elbow leans against the machine gun beside him'}
CREW, RIDE = 1, {0: ('turret', tuple(CUPOLA + Vector((0, 0.03, 0.20 - 1.17 * MAN / SCALE))))}
PICTURE = ((1024, 768), [(0, 0, 768), (768, 0, 256)])
SKIN, FAR_MAN = 1500, 330


def crew(k):
    from crews import commander
    return commander('America')


def clips(stage): tank_clips(stage, GEAR, recoil=0.30, rim=(CUPOLA, 0.306, 0.194))
