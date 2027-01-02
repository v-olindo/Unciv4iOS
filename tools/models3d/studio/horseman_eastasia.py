"""
The horsemen of East Asia: riders of Qin and early Han, about 210 to 150 BC, after the cavalrymen of pit 2 of the Terracotta Army and the painted riders of Yangjiawan. A round cap tied under the chin, a sleeveless
vest of lacquered lames laced with red, no guards on the shoulders, beneath it a flared coat, white collar, cuffs and trousers, low boots. A low quilted pad on a scalloped cloth, with leaves at its sides, girth,
second cinch and crupper, neither tree nor stirrups. The horse: small and deep, its mane cut, the forelock parted in two curls, the tail in a long thin plait. Sources: docs/ios-port/units/Mounted.md
"""
import math
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import craft
import materials as M
import saddlery
import tack
from horseman import _man, held, helmet, in_hand, spear, sword
from wardrobe import smoothly

MEN = (_man('soldier', 7, 0.35, {'asian': 1.0}, skin='young_asian_male', tint=(0.86, 0.72, 0.60), hair=(0.016, 0.012, 0.011), iris=(0.050, 0.028, 0.016)),
       _man('veteran', 23, 0.50, {'asian': 1.0}, skin='old_asian_male', tint=(1.05, 0.92, 0.80), hair=(0.020, 0.016, 0.014), iris=(0.045, 0.025, 0.015)))
HORSES = (dict(coat='dun', build='steppe', blaze=0.0, mane='hogged', tail='plaited', forelock='parted', seed=3, rough=0.55),
          dict(coat='dark bay', build='steppe', white=(0, 0, 0, 0.16), blaze=0.12, mane='hogged', tail='plaited', forelock='parted', seed=8, rough=0.5))


def tack_of(k, h):
    s = h.size
    leather, bronze = saddlery.leather(f'harness {k}', ((0.100, 0.042, 0.022), (0.070, 0.036, 0.024))[k]), M.metal('bronze', (0.56, 0.34, 0.13), patina=(0.15, 0.22, 0.15))
    sewn, red = saddlery.thread('red thread', (0.42, 0.075, 0.035)), saddlery.wool('red cord', (0.42, 0.075, 0.035))
    head, tied = tack.bridle(h, leather, bronze, 's', wide=0.019, sewn=None, disc_size=0.017, buckles='toggle')
    front, rear = h.at('foreBladeL').y + 0.045 * s, h.at('body').y - 0.015 * s
    under = tack.spread(h, front - 0.015, rear + 0.02, 0.43 * s, saddlery.blanket(f'saddle felt {k}', (0.80, 0.80, 0.80), 0.35), off=0.008, edge=lambda t: 0.030 * s * abs(math.sin(5 * math.pi * t)) ** 0.7 - 0.020 * s)
    edges, sheet = saddlery.finished(under, saddlery.blanket(f'felt border {k}', (0.42, 0.075, 0.035), 0.3), 0.006, 0.0045, seed=k + 1)
    # The pad: stuffed rolls side by side, higher before and behind the seat, sewn through in rows
    def stuffing(t, down):
        ends = 0.020 * (smoothly(0.26, 0.05, t) + smoothly(0.74, 0.95, t))
        rows = 0.62 + 0.38 * abs(math.sin(9 * math.pi * t)) ** 0.6
        rim = smoothly(0.0, 0.05, t) * smoothly(1.0, 0.95, t) * smoothly(0.235 * s, 0.205 * s, down) * (0.35 + 0.65 * smoothly(0.0, 0.035, down))
        return (0.020 + ends) * rows * rim
    hide = saddlery.leather(f'pad {k}', ((0.235, 0.105, 0.050), (0.150, 0.070, 0.040))[k], 0.5)
    pad = tack.spread(h, front + 0.010, rear - 0.005, 0.235 * s, hide, 'saddle pad', off=0.016, columns=121, rows=61, folds=0.0, pad=stuffing)
    rim, upper = saddlery.finished(pad, hide, 0.005, 0.0060, seed=k + 3, lift=0.008)
    knots = []
    tree = craft.tree_of(pad)
    for i in range(1, 9):
        for down in (0.060, 0.120, 0.180):
            for side in (1, -1):
                line = tack._across(h, front + 0.010 + (rear - front - 0.015) * i / 9, off=0.03)
                p, n = min(line, key=lambda q: abs(q[0] - side * down * s))[1:]
                hit = tree.ray_cast(p + n * 0.10, -n)
                if hit[0]: knots.append(saddlery.rivet(hit[0], hit[1] if hit[1].dot(n) > 0 else -hit[1], red, 0.0046))
    over = craft.tree_of(craft.join([craft.from_bmesh(saddlery._copy(t, 0), 'over') for t in (under, pad)], 'over'))
    for t in [o for o in bpy.data.objects if o.name.startswith('over')]: bpy.data.objects.remove(t)
    belt = tack.girth(h, h.at('foreBladeL').y + 0.15 * s, leather, wide=0.040, over=over, sewn=sewn)
    second = tack.girth(h, rear - 0.085 * s, leather, wide=0.030, over=over)
    hind, p, n = tack.crupper(h, rear - 0.03, leather, wide=0.022, low=0.13)
    metal = [*knots, *(tack.disc(a + o * 0.006, o, 0.015 * s, bronze) for a, o in tack.along(p, n, (0.30, 0.70)))]
    leaves = []
    for side in (1, -1):
        row = [min(tack._across(h, front + 0.03 + (rear - front - 0.06) * i / 4, off=0.012), key=lambda q: abs(q[0] - side * 0.222 * s))[1:] for i in range(5)]
        leaves += tack.tabs([q[0] for q in row], [q[1] for q in row], (0.0, 0.25, 0.75, 1.0), 0.105 * s, 0.034 * s, leather, bronze)
    import horse_hair
    skin = horse_hair._Skin(h.body)
    ties = [tack.binding(h, skin.now((0, 0.600, 1.16))[0] + (0, 0.012 * s, 0), (0, 0.1, -1), 0.017 * s, red, 3, 0.0030, rest=False)]
    return dict(head=(head, 'leather', 560, 'poll'), cloth=([under, edges[0]], 'wool', 300, None, 0.0 if k == 0 else 0.5), pad=([pad, *rim], 'leather', 420, None), straps=([*belt, *second, *hind, *leaves], 'leather', 560, None),
                metal=(metal, 'bronze', 120, None), ties=(ties, 'wool', 40, 'tail')), tied, [under, pad], [sheet, upper, *(t for t in leaves if t.name.startswith('leaf'))]


def _halberd(long, look, bronze, cord):
    """A ji: a thrusting point and a dagger blade across the shaft, lashed on through slots. The edge looks along -x"""
    things = spear(long, look, bronze, bronze, behind=0.44, blade=0.17, wide=0.015, thick=0.0125)
    top = long * 0.56
    b = bmesh.new()
    rows = []
    for i in range(15):
        t = i / 14
        x = -0.014 - 0.185 * t
        drop = 0.030 * t * t
        w = 0.0145 * (1 - t ** 3) + 0.0008
        rows.append([b.verts.new((x, y, top - 0.020 - drop + z)) for y, z in ((0, w), (0.0032 * (1 - t), 0), (0, -w), (-0.0032 * (1 - t), 0))])
    for p, q in zip(rows, rows[1:]):
        for j in range(4): b.faces.new((p[j], p[(j + 1) % 4], q[(j + 1) % 4], q[j]))
    b.faces.new(rows[0])
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    things.append(craft.from_bmesh(b, 'halberd blade', bronze))
    beard = craft.rope([(-0.016, 0, top - 0.030), (-0.022, 0, top - 0.085), (-0.018, 0, top - 0.140)], [0.008, 0.007, 0.005], 'halberd beard', bronze, flat=1)
    for v in beard.data.vertices: v.co.y *= 0.30
    things.append(beard)
    for z in (-0.045, -0.090, -0.128):
        things.append(craft.rope([(math.cos(a) * 0.0165 - 0.004, math.sin(a) * 0.0150, top + z + 0.0022 * (i / 6 - 1.5)) for i, a in enumerate([2 * math.pi * j / 9 for j in range(28)])], 0.0017, 'lashing', cord))
    return things


def dress(k, h, r, tied):
    wool = saddlery.wool
    dye, white = wool('dyed wool', (0.80, 0.80, 0.80), 1000), wool('white hemp', (0.66, 0.62, 0.54), 1100, 0.8)
    lacquer, hide = saddlery.leather('black lacquer', ((0.045, 0.028, 0.022), (0.085, 0.030, 0.020))[k], 0.30, 0.6), saddlery.leather('vest hide', (0.060, 0.032, 0.022), 0.6)
    leather, boot = saddlery.leather('belt leather', (0.090, 0.042, 0.024)), saddlery.leather('boot leather', (0.075, 0.046, 0.032), 0.6)
    bronze, iron = M.metal('bronze', (0.56, 0.34, 0.13)), M.metal('iron', (0.30, 0.29, 0.285), 0.42, patina=(0.115, 0.060, 0.034))
    red, lac = wool('red lacing', (0.52, 0.095, 0.040), 600, 0.2), M.plain('red lacquer', (0.115, 0.014, 0.010), 0.32, bumps=12, deep=0.0012)
    r.trousers(white, 0.007, bottom=0.020, triangles=430)
    r.boots(boot, high=0.055, triangles=220, toe=0.006)
    r.shirt(dye, sleeve=1.84, slack=0.03, triangles=900, folds=0.007, team=0.5, loose=0.0, belted=0.0)
    r.lap(dye, long=0.47, trim=(0.075, white), trim_team=1.0, name='lap', triangles=560, team=0.5, folds=15, steep=0.26, mass=0.30, gap=0.013)
    # White turned cuffs
    for s in 'LR': r.turnup(white, s)
    n = len(r.low)
    vest = r.vest(hide, triangles=560)
    low, high = r.waist.z - 0.030, r.neck.z - 0.055
    chest = [high - 0.050 * i for i in range(5)]
    belly = [z for z in [chest[-1] - 0.040 * (i + 1) for i in range(9)] if z > low]
    things = [*r.plates(vest, chest, (0.052, 0.050), lacquer, red, 'lames'), *r.plates(vest, belly, (0.046, 0.040), lacquer, red, 'lames')]
    r.extended(n, things, 0.020)
    r.belt(leather, wide=0.036, buckle=bronze, knot=False, triangles=170, off=0.014, down=0.010)
    r.scarf(white, team=1.0, thick=0.019, triangles=240, end=0.012)
    sword(r.waist + Vector((0.185, 0.015, -0.040)), (38, -8, 0), 0.80, 0.120, 0.024, lac, bronze, wool('grip cord', (0.05, 0.035, 0.03)), r, lay=True, triangles=150, wide=0.022)
    bowl, c, wide, deep, top = helmet(r, [(0.0, 1.05), (0.30, 1.03), (0.62, 0.92), (0.86, 0.66), (0.97, 0.34), (1.0, 0.20)], lacquer, name='cap', thick=0.004, triangles=240, made_of='leather',
                                      shape=lambda p, a: Vector((p.x, p.y + 0.06, p.z + 0.10 * max(0, -math.cos(a)) * math.hypot(p.x, p.y))))
    chin = craft.rope([Vector((s * wide * 1.00, c.y + 0.000, c.z + 0.016)) if abs(s) == 1 else Vector((s * 0.088, c.y - 0.016, c.z - 0.075)) if s else Vector((0, r.at('jaw').y - 0.040, r.at('jaw').z - 0.045)) for s in (1, 0.85, 0, -0.85, -1)], 0.0040, 'chin strap', leather)
    bow = [craft.rope([chin_front(r) + Vector((s * 0.002, -0.006, 0)), chin_front(r) + Vector((s * 0.020, -0.014, 0.004)), chin_front(r) + Vector((s * 0.024, -0.012, -0.030))], 0.0032, 'chin knot', leather) for s in (1, -1)]
    r.put('helmet', chin, *bow)
    r.simple([chin, *bow], 60, 'leather', 'head', reach=0.006, far=False)
    r.hair(long=0.050, count=1500, triangles=300, few=24, under=c.z + 0.020, curl=0.04, lift=0.10)
    if k: r.beard(0.022, triangles=160, count=420)
    r.brows()
    ash = M.wood('lacquered shaft', (0.20, 0.060, 0.030), 0.40)
    shaft = in_hand(r, _halberd(2.45, ash, bronze, red) if k else spear(2.55, ash, bronze, bronze, behind=0.44, blade=0.24, wide=0.019, thick=0.0130))
    tuft = []
    if not k:  # a red tassel under the point keeps rain and blood from the hand
        import horse_hair
        from wardrobe import grasp
        m, top = grasp(*held(r.rig, 'R')), 2.55 * 0.56 - 0.11
        lot = horse_hair.brush([m @ Vector((0, 0, top)), m @ Vector((0, 0.006, top - 0.03)), m @ Vector((0, 0.010, top - 0.09)), m @ Vector((0, 0.012, top - 0.15))], [0.015, 0.024, 0.030, 0.022], (0.36, 0.035, 0.018), 7000, 9, kind='tassel')
        r.put('spear', lot.curves())
        core = craft.rope([m @ Vector((0, 0, z)) for z in (top, top - 0.05, top - 0.12)], [0.018, 0.026, 0.022], 'tassel core', None, sides=1)
        core.hide_render = True
        r.simple([_baked(lot.bands(900, 0.0035)), *shaft[:1]], 50, 'fur', 'handR', shape=[core], alone=True, reach=0.02, far=False)
    r.put('spear', *shaft)
    r.simple(shaft, 210, 'wood', 'handR', alone=True, reach=0.008)


def _baked(t):
    t['bake only'] = True
    return t


def chin_front(r): return Vector((0, r.at('jaw').y - 0.046, r.at('jaw').z - 0.046))
