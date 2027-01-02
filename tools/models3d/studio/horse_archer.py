"""
Bowmen of the steppe on small strong horses:
  Hun     Horse Archer, about 370 to 460: kaftan edged with fur, pointed felt cap, saddle with high arches and no stirrups, long bow with a shorter lower limb
  Mongol  Keshik, guard of the khan, 13th century: laced lamellar of iron or hide with skirts, conical helmet with a curtain and a tuft, stirrups, bow in its case, quiver, curved sabre
References: docs/ios-port/units/Mounted.md. `horse_archer:Hun 0`
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import beast
import craft
import horse
import horse_hair
import horseman
import maps
import materials as M
import mounted
import mounted_archer as bows
import saddle
import saddlery
import tack
from horseman import _man, helmet, sword
from mounted import Poser, armature, joints, sampled
from mounted_archer import BONES, rigged
from rider import Rider
from wardrobe import held, smoothly

PEOPLE = 'Hun'
COUNT, MODEL, ALSO = 2, 'Horse Archer', []
FAR, SIDE, PICTURE, RELIEF = 2110, 768, 768, 512
SLOTS, BROADSIDE = [(-0.28, 0, 0.17), (0.28, 0, -0.17)], True
STEPPE, MONGOL = {'caucasian': 0.45, 'asian': 0.55}, {'asian': 1.0}

mounted.install()


def choose(people):
    global PEOPLE, MODEL
    PEOPLE, MODEL = people, {'Hun': 'Horse Archer', 'Mongol': 'Keshik'}[people]
    Poser.opened = {'Hun': 0.010, 'Mongol': 0.014}[people]


MEN = {
    'Hun': (_man('lean', 71, 0.45, STEPPE, skin='middleage_caucasian_male', tint=(0.64, 0.46, 0.34), hair=(0.018, 0.013, 0.011), iris=(0.050, 0.028, 0.015)),
            _man('soldier', 73, 0.35, STEPPE, skin='young_caucasian_male', tint=(0.68, 0.50, 0.38), hair=(0.025, 0.017, 0.012), iris=(0.055, 0.030, 0.016))),
    'Mongol': (_man('soldier', 81, 0.50, MONGOL, skin='middleage_asian_male', tint=(0.78, 0.60, 0.46), hair=(0.014, 0.011, 0.010), iris=(0.045, 0.026, 0.014)),
               _man('lean', 84, 0.35, MONGOL, skin='young_asian_male', tint=(0.82, 0.64, 0.50), hair=(0.015, 0.011, 0.010), iris=(0.045, 0.026, 0.014))),
}
HORSES = {
    'Hun': (dict(coat='dun', build='steppe', mane='long', tail='long', seed=12, rough=0.75), dict(coat='bay', build='steppe', mane='short', tail='long', seed=15, rough=0.75, white=(0, 0, 0, 0.12))),
    'Mongol': (dict(coat='grey', build='steppe', mane='hogged', tail='knotted', forelock='tuft', seed=22, rough=0.5), dict(coat='dark bay', build='steppe', mane='hogged', tail='knotted', forelock='tuft', seed=25, rough=0.5)),
}


class How(bows.How):
    low, aim, jaw = (0.190, 0.190, 0.330), (0.150, 0.500, 0.600), (0.045, 0.545, 0.005)


def furred(r, core, colour, long, kind, count=34000, guides=420, on='head', triangles=150, way=None, weight=0.06, seed=1):
    """A border of fur on a [core]: hairs for pictures, broad locks for the bake, and the core itself, fuller, as the low mesh"""
    lot = beast.groomed(core, kind, lambda m, n: 1.0 * (n[:, 2] > -2), way or (lambda p, n, rnd: Vector(n) + Vector(rnd.normal(0, 0.35, 3))), lambda p: long, count, guides, colour, seed, weight=weight, clear=0.002, thick=1.0e-4, wave=0.003, bunch=0.009, strand=0.0035, steps=8)
    hair = lot.curves()
    hair['picture'] = True
    band = lot.bands(1500, 0.0075, turn=0.3)
    band['bake only'] = True
    r.put('fur', hair, band)
    low = maps.duplicate([core], 'low ' + kind)
    for v, n in [(v, v.normal.copy()) for v in low.data.vertices]: v.co += n * long * 0.45
    under = mounted.backed(low, M.plain(kind + ' within', tuple(0.5 * c for c in colour), 0.9), long * 0.25)
    for t in (low, under): t.hide_render = True
    r.simple([band, under], triangles, 'coat', on, shape=[low], reach=0.030)
    return hair


def _trappings(k, h, hun):
    """Bridle, saddle with its felt and girths, and what hangs from both"""
    dark, brown = saddlery.leather(f'strap leather {k}', ((0.105, 0.052, 0.030), (0.155, 0.068, 0.034))[k]), saddlery.leather('saddle leather', (0.22, 0.095, 0.042), 0.5, 0.4)
    gold, iron = M.metal('gold', (0.72, 0.46, 0.13), 0.30, corroded=0.0, patina=(0.45, 0.27, 0.08)), M.metal('iron', (0.30, 0.29, 0.285), 0.42, patina=(0.115, 0.060, 0.034))
    metal, sewn, s = gold if hun else iron, saddlery.thread(), h.size
    head, tied = tack.bridle(h, dark, metal, 'bars' if hun else 'ring', wide=0.019, sewn=sewn, disc_size=0.015, buckles='d')
    birch = M.wood('birch', (0.42, 0.27, 0.14), 0.5, stretch=(30, 30, 30)) if hun else saddlery.leather('red lacquer', (0.30, 0.030, 0.018), 0.28, 0.2)
    field = (0.80, 0.80, 0.80)
    felt = saddlery.blanket(f'saddle felt {k}', field, 0.35, threads=300, stripes=[(0.020, 0.034, (0.60, 0.52, 0.38)), (0.046, 0.056, (0.10, 0.06, 0.04))])
    kinds, on_back, sheets, hang = saddle.frame(h, birch, brown, felt, metal, pommel=0.165 if hun else 0.150, cantle=0.150 if hun else 0.100, lean=(0.020, -0.030) if hun else (0.035, -0.055), sewn=sewn, leather=dark, flap=0.34 if hun else 0.44, drop=0.46, fringe=0.0)
    front = h.at('foreBladeL').y + 0.05 * s
    strap, p, n = tack.breast(h, front + 0.02, dark, wide=0.026, sewn=sewn)
    hind, p2, n2 = tack.crupper(h, front + 0.44 * s, dark, wide=0.022, sewn=sewn)
    mounts = []
    for line, shares in (((p, n), (0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8)), ((p2, n2), (0.15, 0.28, 0.72, 0.85))):
        for a, o in tack.along(*line, shares):
            mounts.append(tack.disc(a + o * 0.0055, o, 0.0125 * s, metal))
            if hun:  # half moons, with a red stone in each
                mounts.append(tack.disc(a + o * 0.009, o, 0.006 * s, M.plain('garnet', (0.20, 0.008, 0.012), 0.12), 'stone', 0.6, rim=False))
                mounts.append(craft.rope([a + o * 0.007 + Vector((0, 0, -0.018)) + o.cross(Vector((0, 0, 1))) * x - Vector((0, 0, z)) for x, z in ((-0.015, 0.004), (-0.012, 0.018), (0, 0.026), (0.012, 0.018), (0.015, 0.004))], [0.0015, 0.004, 0.0058, 0.004, 0.0015], 'lunula', metal))
    tassels = []
    if not hun:  # a tuft of red hair under the throat
        a, o = tack.along(p, n, (0.5,))[0]
        lot = horse_hair.brush([a + o * 0.010, a + o * 0.020 + Vector((0, 0, -0.05)), a + o * 0.016 + Vector((0, 0, -0.15)), a + o * 0.010 + Vector((0, 0, -0.24))], [0.010, 0.020, 0.026, 0.014], (0.28, 0.022, 0.014), 4000, 7, 0.0016, 0.004, kind='tuft')
        core = craft.rope([tuple(q) for q in (a + o * 0.010, a + o * 0.020 + Vector((0, 0, -0.05)), a + o * 0.016 + Vector((0, 0, -0.15)), a + o * 0.010 + Vector((0, 0, -0.24)))], [0.012, 0.020, 0.025, 0.010], 'tassel core', None, sides=1)
        core.hide_render = True
        band = lot.bands(700, 0.0085, turn=0.25)
        band['bake only'] = True
        tassels = [lot.curves(), band, core]
    kinds.update(head=(head, 'leather', 560, 'poll', 1.0), straps=([*strap, *hind], 'leather', 260, None, 1.0), mounts=(mounts, 'gold' if hun else 'iron', 200, None, 1.0))
    if tassels: kinds['tassels'] = (tassels, 'coat', 70, None, 1.0)
    return kinds, tied, on_back, sheets, hang, dark, iron


def _hun(k, r):
    wool = saddlery.wool
    dye, felt = wool('dyed wool', (0.80, 0.80, 0.80), 900), wool('cap felt', ((0.36, 0.25, 0.135), (0.115, 0.062, 0.035))[k], 400, 1.2, soft=0.7)
    coat, trousers = wool('kaftan wool', ((0.125, 0.068, 0.036), (0.46, 0.38, 0.26))[k], 800, 1.2), wool('trouser wool', ((0.36, 0.28, 0.17), (0.16, 0.095, 0.055))[k], 900)
    leather, boot = saddlery.leather('belt leather', (0.125, 0.060, 0.032)), saddlery.leather('soft boot', (0.255, 0.140, 0.070), 0.66, 0.2)
    gold, iron = M.metal('gold', (0.72, 0.46, 0.13), 0.30, corroded=0.0, patina=(0.45, 0.27, 0.08)), M.metal('iron', (0.30, 0.29, 0.285), 0.42, patina=(0.115, 0.060, 0.034))
    r.trousers(trousers, 0.016, bottom=0.020, triangles=420)
    r.boots(boot, high=0.20, laces=leather, triangles=240, soft=0.014)
    own = coat if k == 0 else dye
    r.shirt(own, sleeve=1.80, slack=0.05, triangles=880, folds=0.010, team=1.0 if k == 0 else 0.5)
    r.lap(own, long=0.50, trim=(0.10, dye if k == 0 else coat), trim_team=0.5 if k == 0 else 1.0, name='lap', triangles=560, steep=0.26, folds=12, slit=True, team=1.0 if k == 0 else 0.5)
    r.band_on(dye if k == 0 else coat, [r.neck + Vector((0.035, -0.05, -0.015)), r.neck + Vector((0.005, -0.05, -0.12)), r.waist + Vector((-0.060, -0.05, 0.02))], 0.055, 'border', team=0.5 if k == 0 else 1.0)
    r.belt(leather, wide=0.036, buckle=gold, knot=True, triangles=200, off=0.010)
    pelt = ((0.155, 0.095, 0.050), (0.050, 0.034, 0.024))[k]
    ring, _ = craft.around(r.over(), r.neck + Vector((0, 0.005, 0.012)), Vector((0, -0.32, 1)), count=36, off=0.014, reach=0.25)
    furred(r, craft.rope(ring, 0.017, 'collar core', None, closed=True), pelt, 0.026, 'collar fur', on='torso', triangles=170, seed=k + 3)
    for s in 'LR': r.turnup(dye, s, near=0.006, far=0.040, off=0.022, triangles=70, team=0.5)
    sword(r.waist + Vector((0.205, 0.010, -0.050)), (30, -8, 0), 0.78, 0.120, 0.024, saddlery.leather('scabbard', (0.26, 0.050, 0.026), 0.5), gold, M.wood('grip wood', (0.30, 0.17, 0.08)), r, lay=True, wide=0.027)
    bows.case(r, r.waist + Vector((-0.210, 0.040, -0.030)), (26, 6, 0), 0.58, 0.120, 0.080, saddlery.leather('quiver', (0.20, 0.085, 0.040), 0.5), leather, arrows=10, name='quiver', decorated=(0.35, 0.65))
    r.cuff(leather, 'L', far=0.090)
    # A tall cap of felt, its point falling a little back, and a brim of fur
    tall = (2.05, 1.55)[k]
    def leaning(p, a):
        up = max(0.0, p.z - 0.8)
        return Vector((p.x, p.y + 0.34 * up ** 1.5, p.z))
    cap, c, wide, deep, top = helmet(r, [(0.0, tall), (0.10, tall - 0.06), (0.26, tall * 0.84), (0.52, tall * 0.62), (0.80, tall * 0.40), (1.0, 0.20), (1.04, -0.10)], felt, name='cap', shape=leaning, thick=0.005, triangles=300, made_of='wool')
    brim = craft.rope([Vector((c.x + wide * 1.07 * math.sin(a), c.y - deep * 1.07 * math.cos(a), c.z + 0.012 + 0.010 * math.cos(2 * a))) for a in [2 * math.pi * i / 36 for i in range(36)]], 0.019, 'brim core', None, closed=True)
    furred(r, brim, pelt, 0.030, 'brim fur', count=42000, guides=520, triangles=190, seed=k + 9)
    r.hair(long=0.090, count=900, triangles=240, few=24, under=c.z - 0.005, curl=0.15)
    r.brows()
    if k == 0: r.beard(0.030)
    horn, wrap = M.plain('horn belly', (0.085, 0.055, 0.035), 0.32), M.hide('grip', (0.17, 0.060, 0.030))
    bows.bow(r, M.wood('bow bark', (0.30, 0.17, 0.080), 0.5), horn, wrap, half=0.64, brace=0.175, head=iron, long=0.76, seed=k + 1)


def _mongol(k, r):
    wool = saddlery.wool
    dye, under = wool('dyed wool', (0.80, 0.80, 0.80), 1000), wool('deel', ((0.045, 0.085, 0.20), (0.27, 0.030, 0.022))[k], 1100)
    iron, steel = M.metal('iron lames', (0.33, 0.325, 0.32), 0.40, patina=(0.110, 0.062, 0.036)), M.metal('steel', (0.42, 0.42, 0.42), 0.30, patina=(0.13, 0.08, 0.05))
    lame = iron if k == 0 else saddlery.leather('lacquered hide', (0.210, 0.030, 0.018), 0.30, 0.5)
    cord, hide = saddlery.leather('lacing', (0.30, 0.17, 0.085) if k == 0 else (0.56, 0.42, 0.22), 0.6), saddlery.leather('lining hide', (0.085, 0.044, 0.026), 0.6)
    leather, boot = saddlery.leather('belt leather', (0.105, 0.050, 0.028)), saddlery.leather('boot leather', (0.052, 0.032, 0.024), 0.5, 0.4)
    brass = M.metal('brass', (0.62, 0.42, 0.15))
    r.trousers(under, 0.014, bottom=0.020, triangles=380)
    r.boots(boot, high=0.24, triangles=260, soft=0.016, toe=0.016)
    r.shirt(dye, sleeve=1.85, slack=0.05, triangles=840, folds=0.010, team=0.5)
    r.lap(dye, long=0.56, trim=(0.05, under), trim_team=1.0, name='lap', triangles=460, steep=0.24, folds=12, slit=True, team=0.5)
    vest = r.vest(hide, gap=0.022, triangles=560, scoop=0.22)
    n = len(r.low) - 1
    high, low = r.neck.z - 0.050, r.waist.z + 0.012
    rows = [high - 0.050 * i for i in range(12) if high - 0.050 * i > low]
    r.extended(n, r.plates(vest, rows, (0.026, 0.064), lame, cord, 'lames', overlap=0.24, side=0.165), 0.018)
    made = 'iron' if k == 0 else 'leather'
    r.lap(hide, long=0.44, name='skirt of lames', made_of=made, slit=True, stiff=5, mass=0.9, steep=0.40, off=0.018, triangles=460, folds=6, lames=(lame, cord, (0.028, 0.070)))
    r.belt(leather, wide=0.044, buckle=brass, knot=True, triangles=200, off=0.018)
    for s in 'LR': _wing(r, s, lame, cord, hide, made)
    for s in 'LR': r.turnup(under, s, near=0.006, far=0.045, off=0.022, triangles=70, team=1.0)
    sword(r.waist + Vector((0.215, 0.020, -0.050)), (28, -8, 0), 0.72, 0.110, 0.022, saddlery.leather('scabbard', (0.040, 0.026, 0.020), 0.45), brass, M.wood('grip wood', (0.20, 0.10, 0.05)), r, lay=True, wide=0.026)
    bows.case(r, r.waist + Vector((-0.215, 0.040, -0.030)), (24, 6, 0), 0.56, 0.135, 0.095, saddlery.leather('quiver', (0.24, 0.070, 0.032), 0.5), leather, arrows=11, name='quiver', decorated=(0.30, 0.55, 0.80))
    # A pointed helmet with a low brim, a spike with a tuft of red hair, and a curtain of lames over ears and neck
    bowl, c, wide, deep, top = helmet(r, [(0.0, 1.62), (0.06, 1.58), (0.16, 1.44), (0.42, 1.18), (0.74, 0.82), (0.96, 0.36), (1.0, 0.14), (1.06, 0.06), (1.13, 0.02)], steel, thick=0.0026, made_of='iron')
    at = Vector((0, c.y, c.z + 1.60 * (top - c.z)))
    spike = craft.lathe([(0.0, 0.085), (0.0035, 0.080), (0.0060, 0.040), (0.0050, 0.016), (0.013, 0.006), (0.017, -0.006), (0.0, -0.010)], 'helmet spike', brass, 16)
    craft.move(spike, at=at)
    r.put('helmet', spike)
    r.simple([spike], 50, 'brass', 'head', reach=0.006, far=False)
    horseman.plume(r, [at + Vector(p) for p in ((0, 0, 0.040), (0, 0.012, 0.055), (0, 0.040, 0.050), (0, 0.062, 0.010), (0, 0.072, -0.050))], [0.006, 0.016, 0.022, 0.020, 0.010], (0.30, 0.022, 0.014), count=6000, seed=k + 5, triangles=90, name='tuft')
    _curtain(r, c, wide, deep, lame, cord, hide, made)
    if k: r.beard(0.028)
    r.brows()
    horn, wrap = M.plain('horn belly', (0.060, 0.045, 0.036), 0.30), M.hide('grip', (0.17, 0.045, 0.030))
    bows.bow(r, saddlery.leather('bow lacquer', (0.125, 0.050, 0.026), 0.35, 0.4), horn, wrap, half=0.58, brace=0.175, head=iron, long=0.78, seed=k + 3)


def _laced(rows, look, cord, name, size, lift=0.004):
    """Lames on a sheet given by [rows] of places and ways out, the first row on top"""
    b, knots = bmesh.new(), bmesh.new()
    w, h = size
    for i, row in enumerate(rows):
        far = [0.0]
        for (a, _), (c, _) in zip(row, row[1:]): far.append(far[-1] + (c - a).length)
        count = max(2, round(far[-1] / (w * 0.94)))
        for j in range(count):
            s = (j + 0.5) / count * far[-1]
            q = next(k for k in range(1, len(far)) if far[k] >= s - 1e-6)
            f = (s - far[q - 1]) / max(1e-6, far[q] - far[q - 1])
            at, o, x = row[q - 1][0].lerp(row[q][0], f), row[q - 1][1].lerp(row[q][1], f).normalized(), (row[q][0] - row[q - 1][0]).normalized()
            up = x.cross(o).normalized()
            if up.z < 0: up, x = -up, -x
            corners = [at + x * u * w + up * v * h * 1.28 + o * (lift + 0.0035 * (0.5 - v)) for u, v in ((-0.5, -0.42), (-0.38, -0.5), (0.38, -0.5), (0.5, -0.42), (0.5, 0.5), (-0.5, 0.5))]
            low, top = [b.verts.new(c) for c in corners], [b.verts.new(c + o * 0.0024) for c in corners]
            mid = b.verts.new(sum(corners, Vector()) / 6 + o * 0.0042)
            for a in range(6): b.faces.new((low[a], low[(a + 1) % 6], top[(a + 1) % 6], top[a])), b.faces.new((top[a], top[(a + 1) % 6], mid))
            for u in (-0.26, 0.26):
                c = at + x * u * w + up * h * 0.24 + o * (lift + 0.0062)
                v = [knots.verts.new(c + x * 0.0022 * e + up * h * 0.13 * r + o * 0.0016 * (1 - abs(r))) for r in (-1, 0, 1) for e in (-1, 1)]
                for r in range(2): knots.faces.new((v[2 * r], v[2 * r + 1], v[2 * r + 3], v[2 * r + 2]))
    for q in (b, knots): bmesh.ops.recalc_face_normals(q, faces=q.faces)
    return [craft.from_bmesh(b, name, look), craft.from_bmesh(knots, name + ' cords', cord)]


def _sheet(rows, name, look, thick=0.005, lift=0.0):
    b = bmesh.new()
    grid = [[b.verts.new(p + o * lift) for p, o in row] for row in rows]
    for p, q in zip(grid, grid[1:]):
        for j in range(len(p) - 1): b.faces.new((p[j], p[j + 1], q[j + 1], q[j]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    middle = rows[len(rows) // 2][len(rows[0]) // 2]
    if sum(f.normal.dot(middle[1]) for f in b.faces) < 0: bmesh.ops.reverse_faces(b, faces=b.faces)
    return craft.from_bmesh(b, name, look)


def _wing(r, side, look, cord, lining, made):
    """A square guard from the shoulder to above the elbow, of five rows, which follows the upper arm"""
    a, e = r.at('upperarm01.' + side), r.at('lowerarm01.' + side)
    way = (e - a).normalized()
    out = Vector((1 if side == 'L' else -1, 0, 0.25))
    out = (out - way * out.dot(way)).normalized()
    across = way.cross(out).normalized()
    tree = craft.tree_of(craft.join([maps.duplicate([t], 'x') for t in (r.body, *[w for w in r.worn if w.name.split('.')[0] in ('shirt', 'mail')])], 'arm'))
    rows = []
    for i in range(5):
        line = []
        for j in range(13):
            ang = math.radians(-78 + 156 * j / 12)
            o = out * math.cos(ang) + across * math.sin(ang)
            c = a + way * (-0.020 + 0.050 * i)
            hit = tree.ray_cast(c + o * 0.35, -o, 0.5)[0]
            d = max(0.052, (hit - c).dot(o) if hit else 0.05) + 0.012 + 0.004 * i
            line.append((c + o * d, o))
        rows.append(line)
    sheet = _sheet([[(p + way * (-0.030), o) for p, o in rows[0]], *rows, [(p + way * 0.030, o) for p, o in rows[-1]]], 'shoulder guard', lining, lift=-0.002)
    things = _laced(rows, look, cord, 'shoulder lames', (0.028, 0.050))
    low = r.sheet(sheet, 0.005)
    craft.modify(sheet, 'SOLIDIFY', thickness=0.004, offset=-1)
    craft.settle(sheet)
    r.put('shirt', sheet, *things)
    r.simple([sheet, *things], 110, made, 'arm' + side, shape=[low], reach=0.016)
    for s in (-1, 1):  # tied at the neck
        p, o = rows[0][6 + 4 * s]
        r.put('shirt', craft.rope([p + o * 0.006 - way * 0.03, p.lerp(r.neck, 0.45) + Vector((0, 0, 0.030)), r.neck + Vector((0.05 if side == 'L' else -0.05, 0.02 * s, -0.005))], 0.0035, 'tie', cord))


def _curtain(r, c, wide, deep, look, cord, lining, made):
    rows = []
    for i in range(4):
        t = i / 3
        line = []
        for j in range(25):
            a = math.radians(62 + 236 * j / 24)
            o = Vector((math.sin(a), -math.cos(a), 0.12)).normalized()
            line.append((Vector((c.x + (wide * 1.03 + 0.022 * t) * math.sin(a), c.y - (deep * 1.03 + 0.026 * t) * math.cos(a), c.z - 0.006 - 0.040 * i)), o))
        rows.append(line)
    sheet = _sheet([[(p + Vector((0, 0, 0.022)), o) for p, o in rows[0]], *rows, [(p - Vector((0, 0, 0.024)), o) for p, o in rows[-1]]], 'neck curtain', lining, lift=-0.002)
    things = _laced(rows, look, cord, 'curtain lames', (0.022, 0.042))
    low = r.sheet(sheet, 0.005)
    craft.modify(sheet, 'SOLIDIFY', thickness=0.0035, offset=-1)
    craft.settle(sheet)
    r.put('helmet', sheet, *things)
    r.worn.append(sheet)
    r.simple([sheet, *things], 140, made, 'head', shape=[low], reach=0.016)


_made = None


def build(k=0):
    global _made
    hun = PEOPLE == 'Hun'
    h = horse.Horse(**HORSES[PEOPLE][k])
    kinds, tied, on_back, sheets, hang, leather, iron = _trappings(k, h, hun)
    under = maps.duplicate([h.body, *on_back], 'mount')
    r = Rider(MEN[PEOPLE][k], k, craft.tree_of(under), [h.body, *on_back], 'pad' if hun else 'short', at=h.at('foreBladeL').y + 0.255 * h.size, sheets=sheets, elbows=14)
    bpy.data.objects.remove(under)
    (_hun if hun else _mongol)(k, r)
    r.finish()
    lines, pull = bows.loose_reins(h, tied, h.at('foreBladeL').y - 0.045 * h.size, kinds['head'][0][0].data.materials[0])
    iron_things = None
    if not hun:
        irons, straps, treads = saddle.stirrups(r, h, hang, iron, leather, sewn=saddlery.thread())
        iron_things = (irons, straps, treads)
        r.put('tack stirrups', *irons, *straps)
    for kind, (things, *_) in kinds.items(): r.put('tack ' + kind, *things)
    r.put('tack reins', *lines)
    for kind, things in r.parts.items():
        for t in things:
            if t.type == 'MESH' and kind not in ('body', 'eyes'): saddlery.boxed(t)
    for kind, things in h.parts.items(): r.put('horse ' + kind, *things)
    worn = maps.duplicate([t for things, *_ in kinds.values() for t in things if t.type == 'MESH'], 'tack')
    h.sweated(craft.tree_of(worn), h.hair['rough'])
    bpy.data.objects.remove(worn)
    _made = (h, r, kinds, lines, pull, iron_things)
    return r.body, r.rig, r.parts


def pieces(body, rig, parts, k):
    from unit import Piece
    h, r, kinds, lines, pull, stirrups = _made
    for o in bpy.data.objects:
        if o.type == 'CURVES': o.hide_render = True
    for kind in parts: parts[kind] = [t for t in parts[kind] if t.type == 'MESH']
    saddlery.coarser([t for things in parts.values() for t in things])
    out = mounted.folded(r.pieces(3500))
    on = mounted.coat_weights(h.body)
    pull.coat = on
    for kind, (things, made_of, triangles, bone, *team) in kinds.items():
        things = [t for t in things if t.type == 'MESH']
        if not triangles: continue
        solid = [t for t in things if not t.name.startswith(('rivet', 'hole', 'keeper', 'buckle tongue', 'stone')) and 'stitches' not in t.name]
        if kind == 'tassels': solid, things = [t for t in things if 'core' in t.name], [t for t in things if 'core' not in t.name]
        out.append(Piece(maps.thin(maps.duplicate(solid, 'low ' + kind), triangles), things, made_of, bone or on, team=team[0] if team else 1.0, reach=0.016 if kind in ('tassels', 'cloth') else 0.010, far=kind != 'mounts'))
    out.append(Piece(maps.thin(maps.duplicate([t for t in lines if 'stitches' not in t.name], 'low reins'), 130), lines, 'leather', pull, alone=True, reach=0.006))
    if stirrups:
        irons, straps, treads = stirrups
        out.append(Piece(maps.thin(maps.duplicate(irons, 'low stirrups'), 150), irons, 'iron', treads, alone=True, reach=0.008))
        out.append(Piece(maps.thin(maps.duplicate([t for t in straps if 'stitches' not in t.name], 'low leathers'), 70), straps, 'leather', treads, alone=True, reach=0.008, far=False))
    out += mounted.pieces(h)
    for p in out:
        if not p.hair and maps.count(p.low) > 40: maps.charts(p.low)
    return out


def actions(rig):
    out, how, stirrups = {}, How, PEOPLE == 'Mongol'
    slow = {'head': -2, 'torso': 1}
    for name, (seconds, keys) in bows.idles(how).items(): out[name] = mounted.action(rig, name, seconds, keys, late=slow)
    arms = bows.arms_of(how)
    for gait, name in (('walk', 'gait0'), ('trot', 'gait1'), ('canter', 'gait2'), ('gallop', 'gait3')): out[name] = mounted.going(rig, gait, arms, stirrups, name=name)
    out['walk'] = mounted.going(rig, 'trot', arms, stirrups, name='walk')
    seconds, keys = bows.shooting(how)
    out['attack'] = mounted.action(rig, 'attack', seconds, keys)
    seconds, keys = bows.flinch(how)
    out['hit'] = mounted.action(rig, 'hit', seconds, keys)
    seconds, keys = bows.fall(how, horseman._fall)
    out['die'] = mounted.action(rig, 'die', seconds, keys, cyclic=False)
    return out


if __name__ == '__main__':
    S, people, k = sys.argv[1], sys.argv[2], int(sys.argv[3])
    choose(people)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build(k)
    _made[0].grow(int(sys.argv[4]) if len(sys.argv) > 4 else 800000)
    for o in bpy.data.objects:
        if o.type == 'MESH' and (o.name.split('.')[0].endswith(('sheet', 'locks', 'core', 'within', 'backing', 'under girth')) or o.get('bake only') or o.name.startswith('low ')): o.hide_render = True
    bpy.ops.wm.save_as_mainfile(filepath=f'{S}/work/hm-{people}{k}.blend')
