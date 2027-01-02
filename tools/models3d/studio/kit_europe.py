"""
What foot soldiers of Europe wore and carried between 1400 and 1500, each piece after surviving ones: docs/ios-port/units/refs. Used by pikeman.py, crossbowman.py, longswordsman.py.
"""
import math
import bpy
from mathutils import Matrix, Vector, noise
import armoury as A
import craft
import materials as M
import stuffs as S
from armoury import Around, edge_of, grid, value
from wardrobe import grasp, held, placed, smoothly


def cos(a): return math.cos(math.radians(a))
def sin(a): return math.sin(math.radians(a))
def bell(x, wide): return math.exp(-(x / wide) ** 2)


# --- Body armour

def breastplate(p, look, waist=0.030, plackart=False, off=0.010, globe=0.034, keel=0.010, fine=None, rolled='top', few=(12, 7), name='breastplate', neck=0.055):
    """One plate, or with a second one over its belly that comes to a point. Narrow at the waist, widest under the arms, cut out for them"""
    lie = p.trunk(bridge=44, smooth=20)
    Z = lie.height
    up, arm = Z(p.neck.z - neck), Z(p.at('upperarm01.L').z - 0.085)
    low = Z(p.waist.z + waist)
    def span(v):
        t = up + (low - up) * v
        k = smoothly(arm + 0.10, up + 0.02, t)
        side = 97 - 45 * k ** 0.8
        return -side, side
    def form(a, t, s): return globe * math.sin(math.pi * min(1, max(0, s * 0.92 + 0.06)) ** 1.25) * cos(a * 0.85) + keel * bell(a, 11) * smoothly(0, 0.25, s) - 0.016 * smoothly(0.55, 0.92, s) + 0.010 * smoothly(0.92, 1.0, s)
    def high(a): return up + 0.020 * cos(a * 3.2)
    def bottom(a): return low + 0.05 * cos(a) ** 2 - 0.02
    p.sheet_on(lie, name, look, high=high, low=bottom, span=span, off=off, form=form, fine=fine, few=few, rolled='top left right', roll=0.0042, on='torso', layer='trunk')
    if plackart:
        def top(a): return Z(p.waist.z + 0.115 + 0.13 * max(0, 1 - abs(a) / 62) ** 1.15)
        flutes = lambda a, t, s: 0.0028 * abs(math.sin(a * 0.16)) ** 0.5 * smoothly(0.0, 0.4, s)
        p.sheet_on(lie, 'plackart', look, high=top, low=lambda a: bottom(a) + 0.01, span=(-96, 96), off=off + 0.0085, form=lambda a, t, s: globe * 0.96 * math.sin(math.pi * min(1, max(0, (t - up) / (low - up) * 0.92 + 0.06)) ** 1.25) * cos(a * 0.85) + keel * bell(a, 11) - 0.016 * smoothly(0.55, 0.92, (t - up) / (low - up)) + 0.010 * smoothly(0.9, 1, s),
                   fine=flutes, few=(12, 4), rolled='top', roll=0.003, on='torso', layer='trunk')
    return lie


def backplate(p, look, waist=0.030, off=0.008, few=(9, 6)):
    lie = p.trunk(bridge=40, smooth=20)
    Z = lie.height
    up, arm, low = Z(p.neck.z - 0.045), Z(p.at('upperarm01.L').z - 0.085), Z(p.waist.z + waist)
    def span(v):
        t = up + (low - up) * v
        side = 84 - 34 * smoothly(arm + 0.10, up + 0.02, t) ** 0.8
        return 180 - side, 180 + side
    p.sheet_on(lie, 'backplate', look, high=lambda a: up + 0.016 * cos((a - 180) * 3), low=low, span=span, off=off, form=lambda a, t, s: 0.008 * smoothly(0.88, 1, s) + 0.006 * (1 - bell(a - 180, 16)) * math.sin(math.pi * s), few=few, rolled='top left right', roll=0.004, on='torso', layer='trunk')
    # Shoulder straps with their buckles
    hide = S.leather('strap', (0.085, 0.045, 0.025))
    for s in (-1, 1):
        tree = p.under('trunk')
        x = s * abs(p.at('upperarm01.L').x) * 0.56
        points, normals = [], []
        for i in range(9):
            a = math.radians(-62 + 124 * i / 8)
            way = Vector((0, math.sin(a), math.cos(a)))
            c = Vector((x, p.neck.y + 0.02, p.neck.z - 0.10))
            hit = tree.ray_cast(c + way * 0.35, -way)[0]
            if hit: points.append(hit + way * 0.006), normals.append(way)
        band = craft.strap(points, normals, 0.030, 0.004, 'shoulder strap', hide)
        p.put('armour', band)
        p.simple([band], 30, 'leather', 'torso', reach=0.008)


def fauld(p, look, lames=3, high=0.042, start=0.025, flare=0.16, span=(-180, 180), few=14, tassets=None, edge=None):
    """Hoops that overlap upwards and hang on straps inside, below the waist; [tassets]: length of the two plates buckled to the last one"""
    z = p.waist.z + start
    for i in range(lames):
        lie = p.trunk(top=p.waist.z + 0.05, bottom=p.waist.z - 0.20, seat=True, bridge=50, smooth=26)
        Z = lie.height
        a, e = z - i * high * 0.82, z - i * high * 0.82 - high
        p.sheet_on(lie, f'lame {i}', look, high=Z(a), low=lambda x, e=e: Z(e - 0.012 * (1 - cos(x * 2)) * 0.0 + 0.010 * (i == lames - 1) * cos(x) ** 8), span=span, off=0.012 + 0.003 * i, form=lambda x, t, s, i=i: flare * high * (i + s), columns=64, rows=8, few=(few, 1), rolled='bottom', roll=0.003,
                   rivets=[(x, Z(a - 0.010)) for x in (-130, -90, -50, 50, 90, 130)], on='hips', layer='trunk' if i == lames - 1 else None, lining=i == lames - 1, small=0.8, roll_look=edge)
    low = z - (lames - 1) * high * 0.82 - high
    if tassets:
        lie = p.trunk(top=low + 0.03, bottom=low - tassets, seat=True, bridge=50, smooth=24)
        for s in (-1, 1):
            def span_(v, s=s):
                half = 27 - 13 * smoothly(0.45, 1.0, v)
                return (s * 40 - half, s * 40 + half)
            p.sheet_on(lie, 'tasset', look, high=lie.height(low + 0.018), low=lie.height(low - tassets), span=span_, off=0.018 + flare * high * lames * 0.9, form=lambda a, t, v, s=s: 0.010 * bell(a - s * 40, 7) + 0.012 * v, columns=24, rows=20, few=(4, 4), rolled='all', roll=0.003,
                       on=lambda q, w, s=s: {'leg' + ('L' if s > 0 else 'R'): 0.55, 'hips': 0.45}, lining=True, rivets=[(s * 40 - 14, lie.height(low + 0.006)), (s * 40 + 14, lie.height(low + 0.006))])


def brigandine(p, cloth, nail, team=1.0, bottom=-0.13, off=0.013, sleeve=0.02, rows=0.046, across=0.030, skirt=True):
    """A jacket of cloth or velvet with small plates riveted inside: what is seen are the heads of the rivets, in threes, in rows that overlap like tiles. Closed down the front"""
    def scales(c, n): return 0.0035 * (1 - ((c.z / rows) % 1.0)) ** 2
    thing = p.bodice(cloth, bottom=-0.03, off=off, smooth=16, detail=scales, team=team, made_of='silk', sleeve=sleeve, neck=-0.012, name='brigandine', triangles=760, lid=True)
    lie = p.trunk(bridge=6, smooth=3)
    spots = []
    z = p.waist.z - 0.015
    while z < p.neck.z - 0.055:
        for k in range(-12, 12):
            for d, h in ((-1, 0), (1, 0), (0, -0.0095)):
                x = (k + 0.5 * (round(z / rows) % 2)) * 15 + d * 2.0
                t = lie.height(z + h)
                hit = p_tree_hit(lie, x, t)
                if hit and abs(hit[0].x) < abs(p.at('upperarm01.L').x) - 0.015: spots.append(hit)
        z += rows
    studs = A.many(A.dome(0.0052, 0.005, 'stud', nail, 6), spots, 'studs')
    p.put('armour', studs)
    p.parts_of_last(studs)
    if skirt: p.tails(cloth, long=-bottom, top=-0.012, flare=0.18, folds=9, deep=0.02, team=team, made_of='silk', few=(16, 2), span=(-176, 176), stiff=14, trim=[(0.86, 1.0, S.leather('hem', (0.10, 0.05, 0.03)), 1.0)])
    return thing


def p_tree_hit(lie, angle, t):
    c, out = lie.middle(t), lie.out(angle, t)
    hit = lie.tree.ray_cast(c + out * 0.35, -out, 0.35)
    return (hit[0] + out * 0.001, out) if hit[0] is not None else None


def pauldrons(p, look, lames=3, size=1.0, flute=0.0, rondel=False, edge=None):
    """A bowl over each shoulder and strips that slide over one another down the arm"""
    for s, k in (('R', -1), ('L', 1)):
        a, e = p.at('upperarm01.' + s), p.at('lowerarm01.' + s)
        down = (e - a).normalized()
        def spread(x): return size * (76 + 14 * cos(x) + 10 * max(0, -cos(x)))
        lie = p.limb('upperarm01', 'lowerarm01', s, front=(k, 0, 0), bridge=40, smooth=20)
        p.knob('pauldron ' + s, look, a + Vector((-k * 0.012, 0, 0.0)), Vector((k * 0.72, -0.04, 0.70)), down, 'arm' + s, spread=spread, off=0.014, form=lambda x, t: 0.008 * t + flute * abs(math.sin(x * 0.10)) * smoothly(0.2, 0.6, t), few=(10, 3), on=lambda q, w, s=s: {'torso': 0.55, 'arm' + s: 0.45}, over='arm' + s, least=0.060)
        for i in range(lames):
            t0 = 0.20 + 0.115 * i * size
            p.sheet_on(lie, f'arm lame {i}', look, high=t0, low=t0 + 0.155, span=(-118, 118), off=0.019 - 0.0035 * i, form=lambda x, t, v: 0.006 * v, columns=36, rows=6, few=(7, 1), rolled='bottom', roll=0.0026, on='arm' + s, small=0.7, rivets=[(-80, t0 + 0.03), (80, t0 + 0.03)], over='arm' + s)
        if rondel:  # a disc that hangs before the armpit
            c = Vector((k * 0.150, p.trunk().at(k * 38, 0.24).y - 0.020, p.at('upperarm01.' + s).z - 0.040))
            disc = craft.lathe([(0.0, 0.016), (0.010, 0.012), (0.036, 0.006), (0.046, 0.004), (0.046, 0.0), (0.0, 0.0)], 'rondel', look, 28)
            disc.data.transform(Matrix.Translation(c) @ Vector((k * 0.25, -1, 0.05)).to_track_quat('Z', 'Y').to_matrix().to_4x4())
            p.put('armour', disc)
            p.simple([disc], 40, 'steel', 'torso', reach=0.008)


def arm_harness(p, look, upper=True, wing=0.030):
    """Rerebrace, couter with its wing, vambrace"""
    for s, k in (('R', -1), ('L', 1)):
        out = Vector((k, 0.15, 0))
        if upper:
            lie = p.limb('upperarm01', 'lowerarm01', s, front=out, bridge=50, smooth=26)
            p.sheet_on(lie, 'rerebrace', look, high=0.46, low=0.84, off=0.009, form=lambda x, t, v: 0.003 * bell(x, 10) + 0.004 * smoothly(0.8, 1, v), columns=40, rows=14, few=(8, 1), rolled='bottom', on='arm' + s, over='arm' + s, small=0.8)
        a, e, w = p.at('upperarm01.' + s), p.at('lowerarm01.' + s), p.at('wrist.' + s)
        lie = p.limb('lowerarm01', 'wrist', s, front=out, bridge=50, smooth=26)
        p.sheet_on(lie, 'vambrace', look, high=0.16, low=0.93, off=0.008, form=lambda x, t, v: 0.006 * smoothly(0.25, 0.0, v) + 0.005 * smoothly(0.85, 1, v) + 0.0025 * bell(x, 9), columns=40, rows=20, few=(9, 3), rolled='top bottom', on='fore' + s, over='arm' + s, small=0.9)
        back = ((e - a).normalized() - (w - e).normalized()).normalized()  # where the point of the elbow looks
        side = Vector((k, 0, 0))
        p.knob('couter ' + s, look, e, back * 0.85 + side * 0.45, side, 'arm' + s, spread=lambda x: 62 + 22 * bell(x, 42), off=0.012, form=lambda x, t: 0.016 * (1 - t) ** 1.5 + wing * bell(x, 46) * smoothly(0.55, 1.0, t), few=(9, 3), on=lambda q, w_, s=s: {'arm' + s: 0.5, 'fore' + s: 0.5}, least=0.036, most=0.075)


def gauntlets(p, look, cuff=0.115, flare=0.030, hide=None):
    """A bell-shaped cuff, plates over the back of the hand and scales over the fingers"""
    ways = {s: (p.at('wrist.' + s), (p.at('finger3-1.' + s) - p.at('wrist.' + s)).normalized()) for s in 'RL'}
    def scales(c, n):
        w, d = ways['L' if c.x > 0 else 'R']
        far = (c - w).dot(d)
        return 0.0028 * (1 - (far / 0.019) % 1.0)
    p.gloves(look, cuff=cuff, made_of='steel', detail=scales, flare=flare, off=0.005, name='gauntlet')


def leg_harness(p, look, greaves=True, sabatons=True, wing=0.028, point=0.6):
    """Cuisse on the front of the thigh, poleyn with its fan, greave around the shin, sabaton"""
    for s, k in (('R', -1), ('L', 1)):
        h, n, f = p.at('upperleg01.' + s), p.at('lowerleg01.' + s), p.at('foot.' + s)
        lie = p.limb('upperleg01', 'lowerleg01', s, front=(k * 0.25, -1, 0), bridge=50, smooth=26, rows=40)
        p.sheet_on(lie, 'cuisse', look, high=lambda x: 0.27 + 0.05 * (1 - cos(x)) - 0.03 * bell(x - k * 40, 40), low=0.865, span=(-112, 112), off=0.011, form=lambda x, t, v: 0.007 * bell(x, 9) + 0.006 * smoothly(0.15, 0.0, v), columns=44, rows=26, few=(9, 4), rolled='top', roll=0.004, on='leg' + s, over='leg' + s, layer='leg' + s)
        if greaves:
            lie = p.limb('lowerleg01', 'foot', s, bridge=40, smooth=18, rows=40)
            p.sheet_on(lie, 'greave', look, high=lambda x: 0.15 + 0.035 * (1 - cos(x)) / 2, low=0.945, off=0.007, form=lambda x, t, v: 0.005 * bell(x, 11) + 0.004 * smoothly(0.1, 0.0, v), columns=44, rows=30, few=(9, 5), rolled='top bottom', on='shin' + s, over='leg' + s, layer='leg' + s)
        p.knob('poleyn ' + s, look, n + Vector((0, 0.006, 0.0)), (0, -1, 0.10), (k, 0, 0), 'leg' + s, spread=lambda x: 64 + 20 * bell(x, 40), off=0.013, form=lambda x, t: 0.016 * (1 - t) ** 1.3 + wing * bell(x, 42) * smoothly(0.6, 1.0, t), few=(9, 3), on=lambda q, w, s=s: {'leg' + s: 0.5, 'shin' + s: 0.5}, least=0.050, most=0.105)
        for i, (t, up) in enumerate(((0.80, 1), (0.12, 0))):  # a strip above and one below
            lie = p.limb('upperleg01', 'lowerleg01', s, bridge=50, smooth=20) if up else p.limb('lowerleg01', 'foot', s, bridge=50, smooth=20)
            p.sheet_on(lie, 'knee lame', look, high=t, low=t + 0.085, span=(-92, 92), off=0.014, columns=30, rows=5, few=(6, 1), rolled='bottom' if up else 'top', roll=0.0026, on=('leg' if up else 'shin') + s, over='leg' + s, small=0.7)
    if sabatons: p.footwear(look, high=0.030, lames=11, point=point, toe=0.03, made_of='steel', wrinkles=0, sole_look=S.leather('sole', (0.05, 0.03, 0.02)), off=0.007)


# --- Helmets

def aventail(p, look, reach=0.175, lift=0.055):
    """Mail that hangs from the edge of a bascinet, over chin, neck and shoulders"""
    lie = Around(p.under_head(), p.neck + Vector((0, -0.016, 0.150)), p.neck + Vector((0, 0.004, -0.045)), reach=0.24, rows=20, bridge=60, smooth=26)
    Z = lie.height
    def high(a): return Z(p.neck.z + 0.052 + 0.060 * smoothly(30, 75, abs(a)))
    p.sheet_on(lie, 'aventail', look, high=high, low=Z(p.neck.z - 0.030), off=0.012, form=lambda a, t, s: 0.012 * s, columns=48, rows=14, few=(14, 2), made_of='mail', thick=0.004, on=lambda q, w: {'head': max(0.1, smoothly(p.neck.z, p.neck.z + 0.11, q.z)), 'torso': 1.0 - smoothly(p.neck.z, p.neck.z + 0.11, q.z) + 1e-3}, kind='mail', lining=True)
    p.cape(look, reach=reach, neck=0.090, made_of='mail', few=(16, 3), rows=12, fold=0.006, name='aventail', lining=False, start=0.020, thick=0.005)


def bascinet(p, look, visor='hounskull', up=0.0, trim=None, pointed=0.040):
    """Drawn up to a point behind the crown, close around cheeks and neck; its visor turns on two bolts at the temples: a snout, or a round one with holes. [up]: degrees it is raised"""
    def drop(a): return 0.002 + 0.135 * smoothly(40, 62, abs(a))
    p.helmet('bascinet', look, high=0.024, pad=0.013, drop=drop, flare=lambda a, s: -0.012 * s * (1 - s) + 0.004 * s, peak=pointed, ridge=0.004, ridge_wide=6, bowl=0.55, few=(18, 9), rolled='bottom', roll=0.004, roll_look=trim, rivets=[(a, 0.90) for a in range(-165, 180, 22) if abs(a) > 66], rivet_look=trim)
    if not visor: return
    c, wide, long_, crown = p.skull()
    pivot = c + Vector((0, 0.010, -0.010))
    turn = Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(up), 4, 'X') @ Matrix.Translation(-pivot)
    snout = 0.100 if visor == 'hounskull' else 0.030
    def at(u, v, more=0.0):
        a = math.radians(-84 + 168 * u)
        z = 0.030 - 0.165 * v  # from the brow to the chin
        front = cos(-84 + 168 * u)
        nose = math.exp(-((v - 0.56) / (0.30 if visor == 'hounskull' else 0.45)) ** 2)
        taper = 1 - 0.25 * smoothly(0.5, 1.0, v)
        r = 0.022 + more
        x = math.sin(a) * (wide + r) * taper
        y = -math.cos(a) * (long_ + r) * (1 - 0.06 * v) - snout * nose * max(0.0, front) ** (2.6 if visor == 'hounskull' else 1.1)
        return turn @ (c + Vector((x, y, z)))
    plate = grid(at, 48, 30, 'visor', look)
    rim = craft.rope(edge_of(plate, 48, 30, False, 'all')[0], 0.0035, 'visor edge', trim or look, closed=True, sides=1)
    dark = S.leather('dark', (0.004, 0.004, 0.004))
    slits = [craft.rope([at(0.5 + s * (0.07 + 0.19 * i / 6), 0.235, 0.0022) for i in range(7)], [0.002, 0.0036, 0.0040, 0.0040, 0.0040, 0.0036, 0.002], 'sight', dark, sides=1) for s in (-1, 1)]
    lips = [craft.rope([at(0.5 + s * (0.06 + 0.21 * i / 6), v, 0.003) for i in range(7)], 0.0022, 'lip', look, sides=1) for s in (-1, 1) for v in (0.20, 0.27)]
    holes = A.many(craft.lathe([(0.0, 0.0012), (0.0032, 0.0010), (0.0034, -0.002)], 'hole', dark, 8), [(at(0.5 + (0.055 + 0.030 * i), 0.55 + 0.055 * j + 0.027 * (i % 2), 0.0015), at(0.5 + (0.055 + 0.030 * i), 0.55 + 0.055 * j, 0.02) - at(0.5 + (0.055 + 0.030 * i), 0.55 + 0.055 * j)) for i in range(6) for j in range(6)], 'breaths')
    bolts = A.many(A.dome(0.012, 0.008, 'bolt', trim or look, 12), [(at(u, 0.25, 0.002), at(u, 0.25, 0.02) - at(u, 0.25)) for u in (0.03, 0.97)], 'bolts')
    p._solid(plate, 0.0022)
    things = [plate, rim, *slits, *lips, holes, bolts]
    p.put('helmet', *things)
    p.piece(lambda: grid(lambda u, v: at(u, v, 0.003), 14, 8, 'low visor'), things, 'steel', 'head', reach=0.014)
    if up > 5: p.piece(lambda: A.flipped(grid(lambda u, v: at(u, v, 0.001), 10, 4, 'low visor inside')), [plate], 'steel', 'head', far=False, reach=0.014, small=0.5)


def armet(p, look, plume=None, trim=None):
    """Closed all around the head: cheek plates that meet at the chin, a visor like the bow of a ship over the sight, a keel from brow to neck"""
    def drop(a): return 0.135 - 0.010 * cos(a)
    def shape(a, v):
        low = smoothly(0.62, 1.0, v)
        return 0.034 * bell(a, 34) * smoothly(0.50, 0.72, v) * (1 - 0.35 * low) - 0.016 * low
    def steps(a, v): return 0.003 * smoothly(0.800, 0.806, v) * (1 - smoothly(70, 74, abs(a)))
    at = p.helmet('armet', look, high=0.024, pad=0.013, drop=drop, form=shape, fine=steps, ridge=0.011, ridge_wide=5, bowl=0.52, top=0.94, few=(18, 11), rolled='bottom', roll=0.0055, rivets=[(a, 0.97) for a in range(-170, 180, 24)], rows=52)
    dark = S.leather('dark', (0.004, 0.004, 0.004))
    slit = craft.rope([at(-62 + 124 * i / 20, 0.640, 0.0030) for i in range(21)], [0.0022] + [0.0042] * 19 + [0.0022], 'sight', dark, sides=1)
    lip = [craft.rope([at(-66 + 132 * i / 20, v, 0.003) for i in range(21)], 0.0026, 'lip', look, sides=1) for v in (0.612, 0.668)]
    bolts = A.many(A.dome(0.011, 0.007, 'bolt', trim or look, 12), [(at(a, 0.60, 0.002), at(a, 0.60, 0.02) - at(a, 0.60)) for a in (-74, 74)], 'bolts')
    last = p.parts['helmet']
    last += [slit, *lip, bolts]
    p.tall_of_helmet().extend([slit, *lip, bolts])
    if plume: feathers(p, plume, at(180, 0.20), (0, 0.5, 1.0), team=0.5)


def feathers(p, look, root, way, team=0.5, count=3, long=0.30, on='head', bend=0.9):
    """Ostrich feathers that rise and fall over backwards"""
    things, lows = [], []
    for i in range(count):
        side = (i - (count - 1) / 2) * 0.30
        d = Vector(way).normalized()
        path, q, v = [], Vector(root), (d + Vector((side, 0, 0))).normalized()
        steps = 14
        for j in range(steps + 1):
            path.append(q.copy())
            q = q + v * long * (1 - 0.10 * i) / steps
            v = (v + Vector((side * 0.10, 0.16 * bend, -0.15 * bend * (j / steps) * 2.0))).normalized()
        spine = craft.rope(path, [0.0035 * (1 - 0.7 * j / steps) for j in range(steps + 1)], 'quill', look, sides=1)
        def face(u, t, path=path, side=side, more=0.0):
            j = min(len(path) - 2, int(t * (len(path) - 1)))
            k = t * (len(path) - 1) - j
            c = path[j].lerp(path[j + 1], k)
            along = (path[j + 1] - path[j]).normalized()
            across = along.cross(Vector((0, -0.5, 1)) if abs(along.z) < 0.9 else Vector((0, 1, 0))).normalized()
            w = 0.040 * math.sin(math.pi * min(1, 0.10 + 0.86 * t)) ** 0.5
            x = 2 * u - 1
            return c + across * w * x + along.cross(across) * (0.016 * (1 - x * x) + more)
        vane = grid(face, 10, 40, 'vane', look)
        for q_ in vane.data.vertices:  # its barbs part into locks
            j = q_.index // 11
            if q_.index % 11 in (0, 10): q_.co += (path[min(len(path) - 1, j * (len(path) - 1) // 40)] - q_.co) * (0.30 if j % 3 == 0 else 0.0)
        p._solid(vane, 0.004, 0)
        things += [spine, vane]
        lows.append(face)
    p.put('plume', *things)
    for k, face in enumerate(lows): p.piece(lambda face=face: grid(lambda u, t: face(u, t, more=0.002), 2, 6, 'low plume'), things, 'fur', on, team=team, reach=0.020, small=0.7, far=k == 0)
    for k, face in enumerate(lows): p.piece(lambda face=face: A.flipped(grid(lambda u, t: face(u, t, more=-0.002), 2, 6, 'low plume')), things, 'fur', on, team=team, reach=0.020, small=0.5, far=False)


def kettle_hat(p, look, brim=0.062, fall=0.020, **how):
    """A bowl with a comb and a broad brim that slopes down, one piece; rivets hold the lining"""
    return p.helmet('kettle hat', look, high=0.030, pad=0.014, drop=lambda a: 0.006 + fall + 0.010 * (1 - cos(a * 2)) / 2, flare=lambda a, s: brim * s ** 0.8 * (1.0 - 0.10 * cos(a * 2)), ridge=0.006, ridge_wide=9, bowl=0.66, top=0.90, rolled='bottom', roll=0.0042,
                    rivets=[(a, 0.645) for a in range(-165, 181, 30)], few=(18, 8), **how)


def sallet(p, look, tail=0.105, visor=False, keel=0.006, drop=0.015, **how):
    """Deep behind, drawn out to a tail over the neck; its edge runs low over the ears. [visor]: pushed up on the brow"""
    def low(a): return drop + 0.060 * smoothly(35, 100, abs(a)) + 0.020 * smoothly(120, 180, abs(a))
    def out(a, s): return tail * smoothly(112, 180, abs(a)) * s ** 1.5 + 0.006 * s
    extra = []
    if visor:
        c, wide, long_, crown = p.skull()
        def at(u, v):
            a = math.radians(-78 + 156 * u)
            phi = math.radians(40 + 46 * v)
            r = 0.022 + 0.010 * v + 0.006 * math.sin(math.pi * v)
            return c + Vector((math.sin(a) * (wide + r) * math.sin(phi) ** 0.9, -math.cos(a) * (long_ + r + 0.004) * math.sin(phi) ** 0.9, (crown + 0.030 + r * 0.6) * math.cos(phi)))
        plate = grid(at, 36, 14, 'visor', look)
        edge = craft.rope(edge_of(plate, 36, 14, False, 'all')[0], 0.0035, 'visor edge', look, closed=True, sides=1)
        slit = craft.rope([at(0.16 + 0.68 * i / 12, 0.42) + Vector((0, -0.001, 0.001)) for i in range(13)], 0.0030, 'sight', S.leather('dark', (0.006, 0.006, 0.006)), sides=1)
        p._solid(plate, 0.0025)
        p.put('helmet', plate, edge, slit)
        p.piece(lambda: grid(lambda u, v: at(u, v) + (at(u, v) - c).normalized() * 0.003, 9, 2, 'low visor'), [plate, edge, slit], 'steel', 'head', reach=0.012)
    return p.helmet('sallet', look, high=0.026, pad=0.013, drop=low, flare=out, ridge=keel, ridge_wide=8, bowl=0.58, top=0.92, rolled='bottom', roll=0.0045, rivets=[(a, 0.60) for a in range(-170, 181, 34) if abs(a) > 20], few=(18, 9), **how)


def bevor(p, look, high=0.055, chest=0.12):
    """Guards chin and throat, pointed in front, strapped behind the neck"""
    neck = p.neck
    lie = Around(p.under_neck(), neck + Vector((0, -0.030, 0.13)), neck + Vector((0, -0.020, -0.03)), reach=0.24, rows=16, bridge=60, smooth=26)
    Z = lie.height
    p.sheet_on(lie, 'bevor', look, high=lambda a: Z(neck.z + high - 0.045 * (1 - cos(a))), low=Z(neck.z - 0.035), span=(-104, 104), off=0.016, form=lambda a, t, s: 0.018 * bell(a, 22) + 0.008 * math.sin(math.pi * s), few=(10, 4), rolled='top', roll=0.0035, on='torso', lining=True)


def hood(p, look, up=True, team=1.0, reach=0.155, edge=None, lining=None, made_of='wool'):
    """Of thick wool: a collar over the shoulders, and the hood itself on the head or thrown back in folds around the neck"""
    if up:
        def drop(a): return 0.004 + 0.150 * smoothly(38, 66, abs(a))
        p.helmet('hood', look, high=0.014, pad=0.011, drop=drop, flare=lambda a, s: -0.020 * s + 0.018 * smoothly(140, 180, abs(a)) * (1 - s), bowl=0.52, team=team, made_of=made_of, rolled='bottom', roll=0.005, few=(16, 9), thick=0.004, kind='hood',
                 on=lambda q, w: {'head': max(0.05, smoothly(p.neck.z + 0.01, p.neck.z + 0.09, q.z)), 'torso': 1.0 - smoothly(p.neck.z + 0.01, p.neck.z + 0.09, q.z) + 1e-4})
    else:
        ring = []
        for i in range(28):
            a = 2 * math.pi * i / 28
            ring.append(p.neck + Vector((math.sin(a) * 0.088, 0.018 - math.cos(a) * 0.088, 0.022 - 0.020 * math.cos(a) * 1.0 + 0.010 * (1 - math.cos(a)))))
        roll = craft.rope(ring, [0.022 + 0.012 * (1 - math.cos(2 * math.pi * i / 28)) / 2 + 0.003 * math.sin(i * 2.7) for i in range(28)], 'hood', look, closed=True, sides=3)
        bag = grid(lambda u, v: p.neck + Vector(((u - 0.5) * (0.20 - 0.10 * v), 0.118 + 0.040 * math.sin(math.pi * min(1, v * 1.2)) * math.cos(math.pi * (u - 0.5)), 0.045 - 0.17 * v)), 16, 14, 'hood bag', look)
        craft.lumps(roll, 0.012, 0.045, p.seed)
        p._solid(bag, 0.006)
        p.put('mantle', roll, bag)
        p.simple([roll, bag], 300, made_of, p.calm, team=team, reach=0.014)
    p.cape(look, reach=reach, team=team, made_of=made_of, few=(16, 3), rows=12, fold=0.020, folds=9, name='hood collar', trim=[(0.90, 1.0, edge, 1.0)] if edge else None, lining=False, thick=0.005)


def pavise(p, face, high=0.86, wide=0.50, team=0.5, cross=None, at=(0.0, 0.0), lean=7):
    """The great shield of crossbowmen, slung on the back while he works: of boards covered with painted hide, a hollow ridge down its middle for the prop"""
    trunk = p.trunk(bridge=40)
    y = trunk.at(180, 0.45).y + 0.055
    middle = Vector((at[0], y, p.waist.z + 0.25 + at[1]))
    turn = Matrix.Rotation(math.radians(-lean), 4, 'X')
    def place(u, v, out=0.0):
        x = (0.5 - u) * wide * (1 - 0.06 * (2 * v - 1) ** 2)  # it looks backwards
        ridge = 0.042 * smoothly(0.085, 0.040, abs(x))
        top = 0.030 * math.cos(x / wide * 6.2) * (1 - v) ** 6
        bulge = 0.040 * (1 - (2 * u - 1) ** 2)
        return middle + turn @ Vector((x, ridge + bulge * 0.5 + out, high * (0.5 - v) + top))
    board = grid(place, 40, 44, 'pavise', face)
    p._solid(board, 0.010, -1)
    rim = craft.rope(edge_of(grid(place, 40, 44, 'edge'), 40, 44, False, 'all')[0], 0.0075, 'pavise rim', S.leather('rawhide', (0.34, 0.25, 0.15)), closed=True, sides=1)
    bpy.data.objects.remove(next(o for o in bpy.data.objects if o.name.startswith('edge')))
    things = [board, rim]
    if cross:  # painted: a slanting cross of ragged staves, or a straight one, in the second colour
        for path in cross:
            ribbon = craft.strap([place(u, v, 0.004) for u, v in path], [Vector((0, 1, 0))] * len(path), 0.060, 0.003, 'device', M.plain('paint', (0.92, 0.90, 0.84), 0.5))
            things.append(ribbon)
    planks = A.flipped(grid(lambda u, v: place(u, v, -0.012), 30, 20, 'pavise boards', M.wood('poplar', (0.36, 0.25, 0.14), 0.7, stretch=(10, 10, 0.8))))
    p.put('shield', *things, planks)
    p.piece(lambda: grid(lambda u, v: place(u, v, 0.004), 10, 4, 'low pavise'), things, 'paint', 'torso', team=team, reach=0.018)
    p.piece(lambda: A.flipped(grid(lambda u, v: place(u, v, -0.014), 6, 3, 'low pavise back')), [planks, rim], 'wood', 'torso', reach=0.010, small=0.5)
    p.taut(S.leather('belt', (0.085, 0.045, 0.025)), 'R', wide=0.030)


# --- Mail

def standard(p, look, edge=None, high=0.034, reach=0.045):
    """A collar of mail that lies on the shoulders"""
    p.collar(look, high=high, off=0.008, flare=0.006, made_of='mail', thick=0.004, few=(12, 2), name='mail collar', front=0.008)
    p.cape(look, reach=reach, made_of='mail', few=(14, 2), rows=10, fold=0.004, name='mail', trim=[(0.86, 1.0, edge, 1.0)] if edge else None, lining=False, start=0.012, thick=0.005)


def mail_sleeves(p, look, to=1.25, ease=0.014):
    p.sleeves(look, to=to, ease=ease, slack=0.05, made_of='mail', gathered=False, thick=0.004, triangles=330)


def mail_skirt(p, look, long=0.22, **how): p.tails(look, **{**dict(long=long, top=0.0, flare=0.10, folds=6, deep=0.02, made_of='mail', few=(16, 3), stiff=5, uneven=None), **how})


# --- Cloth

def doublet(p, look, team=1.0, sleeve=1.95, collar=0.028, looks=None, teams=None, skirt=0.0, laced=True, ease=0.014, body=True):
    """Padded at the chest, tight at the waist, standing collar, laced in front"""
    if body: p.bodice(look, bottom=-0.045, off=0.013, smooth=13, team=team, sleeve=0.12, triangles=640)
    p.sleeves(look, to=sleeve, ease=ease, slack=0.10, looks=looks, teams=teams, team=team)
    p.collar(look, high=collar, team=team)
    if skirt: p.tails(look, long=skirt, top=-0.02, flare=0.30, folds=10, deep=0.05, team=team, few=(18, 2))


def jack(p, look, team=1.0, sleeve=1.90, collar=0.030, wide=0.040, skirt=0.16, off=0.020, slit=True, puffed=0.0):
    """Layers of linen quilted down in channels: the armour of those who had no plate. Short skirt, standing collar. [puffed]: how far the sleeves stand out at the shoulder"""
    d = p.quilted(wide)
    p.bodice(look, bottom=-0.045, off=off, smooth=14, detail=d, team=team, sleeve=0.16, made_of='linen', thick=0.006, name='jack', triangles=800)
    def sleeve_off(c):
        s = 'L' if c.x > 0 else 'R'
        a, e = p.at('upperarm01.' + s), p.at('lowerarm01.' + s)
        t = (c - a).dot(e - a) / (e - a).length_squared
        return 0.016 + puffed * smoothly(-0.10, 0.25, t) * smoothly(0.85, 0.50, t)
    if sleeve: p.fitted_sleeves(look, to=sleeve, off=sleeve_off, detail=d, team=team)
    p.collar(look, high=collar, off=0.010, team=team, thick=0.008, fine=lambda a, t, s: 0.003 * abs(math.sin(a * 0.12)))
    if skirt: p.tails(look, long=skirt, top=0.0, flare=0.20, folds=16, deep=0.02, team=team, made_of='linen', few=(20, 2), span=(-172, 172) if slit else (-180, 180), stiff=18, thick=0.008)


def livery(p, look, long=0.24, team=0.5, badge=None, open_sides=False, sleeve=0.30, folds=8, belted=True):
    """A loose coat of two colours over the armour, belted"""
    p.bodice(look, bottom=-0.03, off=0.020, smooth=14, team=team, sleeve=sleeve, neck=-0.010, name='livery', hide=True, lid=True, falls=dict(pins=lambda c: 1.0 if c.z > p.neck.z - 0.05 or c.z < p.waist.z + 0.0 else 0, slack=0.05, frames=18))
    if long: p.tails(look, long=long, flare=0.26, folds=folds, deep=0.07, team=team, few=(20, 3))


# --- Arms at the belt

def sword(p, look, hilt, side='L', long=0.62, angle=(38, 8), chape=None, at=None, on='hips', guard=0.10, grip=0.10, name='sword', scabbard=None):
    """A short sword in its scabbard, hanging at the hip"""
    s = 1 if side == 'L' else -1
    case = scabbard or S.leather('scabbard', (0.055, 0.030, 0.020))
    body = grid(lambda u, v: Vector((0.020 * sin(360 * u) * (1 - 0.35 * v), 0.0085 * cos(360 * u), -long * v)), 12, 10, 'scabbard', case, True)
    things = [body]
    tip = craft.lathe([(0.0, -0.03), (0.009, -0.022), (0.0145, 0.0), (0.0145, 0.045), (0.013, 0.047)], 'chape', chape or hilt, 12)
    for v in tip.data.vertices: v.co.y *= 0.62
    things.append(craft.move(tip, at=(0, 0, -long + 0.012)))
    cross = craft.rope([(-guard, 0, 0.012), (-guard * 0.5, 0, 0.018), (0, 0, 0.020), (guard * 0.5, 0, 0.018), (guard, 0, 0.012)], [0.0055, 0.006, 0.008, 0.006, 0.0055], 'guard', hilt, sides=2)
    things += [cross, craft.lathe([(0.0, 0.022), (0.0135, 0.024), (0.0125, 0.06), (0.0115, 0.02 + grip), (0.0, 0.024 + grip)], 'grip', S.leather('grip', (0.07, 0.03, 0.02)), 12),
               craft.move(craft.lathe([(0.0, 0.014), (0.012, 0.012), (0.021, 0.004), (0.021, -0.004), (0.012, -0.012), (0.0, -0.014)], 'pommel', hilt, 16), turn=(90, 0, 0), at=(0, 0, 0.036 + grip))]
    # Hilt in front, point behind and a little outwards; its flat side lies against the thigh
    place = Vector(at) if at else p.waist + Vector((s * 0.190, -0.030, -0.045))
    blade = Vector((s * sin(angle[1]), sin(angle[0]) * 1.0, -cos(angle[0]))).normalized()
    flat = (Vector((s, 0, 0)) - blade * blade.x * s).normalized()
    m = Matrix.Translation(place) @ Matrix((flat.cross(-blade), flat, -blade)).transposed().to_4x4()
    for t in things: t.data.transform(m)
    p.put('sword', *things)
    p.simple(things, 190, 'leather', on, reach=0.008)


def purse(p, look, at=(-0.13, -0.10), size=0.085, on='hips'):
    """A bag of soft leather with a flap, on the belt"""
    lie = p.over()
    z = p.waist.z - 0.045
    hit = lie.ray_cast(Vector((at[0], -1, z)), Vector((0, 1, 0)))[0] or Vector((at[0], at[1], z))
    import bmesh
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1)
    bmesh.ops.subdivide_edges(b, edges=b.edges, cuts=3, use_grid_fill=True)
    for v in b.verts:
        x, y, h = v.co
        bulge = 1 - 0.35 * (h + 0.5) ** 2
        v.co = Vector((x * size * (0.85 + 0.3 * (0.5 - h)), y * size * 0.45 * bulge, h * size * 1.15 - size * 0.45))
    bag = craft.from_bmesh(b, 'purse', look)
    craft.modify(bag, 'SUBSURF', levels=2)
    craft.settle(bag)
    flap = grid(lambda u, v: Vector(((u - 0.5) * size * 1.02 * (1 - 0.25 * v ** 3), -size * 0.27 * math.sin(min(1, v * 1.5) * math.pi / 2) - 0.002, size * (0.16 - 0.62 * v ** 1.6))), 10, 10, 'flap', look)
    craft.modify(flap, 'SOLIDIFY', thickness=0.004, offset=1)
    craft.settle(flap)
    for t in (bag, flap): craft.move(t, at=hit + Vector((0, -0.016, 0)))
    p.put('belt', bag, flap)
    p.simple([bag, flap], 110, 'leather', on, reach=0.008)
