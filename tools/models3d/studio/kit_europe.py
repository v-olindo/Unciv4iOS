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
        p.sheet_on(lie, 'plackart', look, high=top, low=lambda a: bottom(a) + 0.01, span=(-96, 96), off=off + 0.004, form=lambda a, t, s: globe * 0.96 * math.sin(math.pi * min(1, max(0, (t - up) / (low - up) * 0.92 + 0.06)) ** 1.25) * cos(a * 0.85) + keel * bell(a, 11) - 0.016 * smoothly(0.55, 0.92, (t - up) / (low - up)) + 0.010 * smoothly(0.9, 1, s),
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


# --- Helmets

def kettle_hat(p, look, brim=0.062, fall=0.020, **how):
    """A bowl with a comb and a broad brim that slopes down, one piece; rivets hold the lining"""
    return p.helmet('kettle hat', look, high=0.030, pad=0.014, drop=lambda a: 0.006 + fall + 0.010 * (1 - cos(a * 2)) / 2, flare=lambda a, s: brim * s ** 0.8 * (1.0 - 0.10 * cos(a * 2)), ridge=0.006, ridge_wide=9, bowl=0.66, top=0.90, rolled='bottom', roll=0.0042,
                    rivets=[(a, 0.645) for a in range(-165, 181, 30)], few=(18, 8), **how)


def sallet(p, look, tail=0.105, visor=None, keel=0.006, drop=0.015, **how):
    """Deep behind, drawn out to a tail over the neck; its edge runs low over the ears"""
    def low(a): return drop + 0.060 * smoothly(35, 100, abs(a)) + 0.020 * smoothly(120, 180, abs(a))
    def out(a, s): return tail * smoothly(112, 180, abs(a)) * s ** 1.5 + 0.006 * s
    return p.helmet('sallet', look, high=0.026, pad=0.013, drop=low, flare=out, ridge=keel, ridge_wide=8, bowl=0.58, top=0.92, rolled='bottom', roll=0.0045, rivets=[(a, 0.60) for a in range(-170, 181, 34) if abs(a) > 20], few=(18, 9), **how)


def bevor(p, look, high=0.055, chest=0.12):
    """Guards chin and throat, pointed in front, strapped behind the neck"""
    neck = p.neck
    lie = Around(p.under_neck(), neck + Vector((0, -0.030, 0.13)), neck + Vector((0, -0.020, -0.03)), reach=0.24, rows=16, bridge=60, smooth=26)
    Z = lie.height
    p.sheet_on(lie, 'bevor', look, high=lambda a: Z(neck.z + high - 0.045 * (1 - cos(a))), low=Z(neck.z - 0.035), span=(-104, 104), off=0.016, form=lambda a, t, s: 0.018 * bell(a, 22) + 0.008 * math.sin(math.pi * s), few=(10, 4), rolled='top', roll=0.0035, on='torso', lining=True)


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


def jack(p, look, team=1.0, sleeve=1.90, collar=0.030, wide=0.040, skirt=0.16, off=0.020, slit=True):
    """Layers of linen quilted down in channels: the armour of those who had no plate. Short skirt, standing collar"""
    d = p.quilted(wide)
    p.bodice(look, bottom=-0.045, off=off, smooth=14, detail=d, team=team, sleeve=0.16, made_of='linen', thick=0.006, name='jack', triangles=800)
    if sleeve: p.fitted_sleeves(look, to=sleeve, off=0.016, detail=d, team=team)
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
