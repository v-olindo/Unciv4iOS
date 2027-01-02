"""
Dress of soldiers in Europe between 1590 and 1650: hats, falling bands, doublets, buff coats, breeches, stockings, latchet shoes, bandoliers. Each piece after surviving ones and de Gheyn's plates:
docs/ios-port/units/refs/Musketman.md. Used by musketman.py.
"""
import math
import bpy  # before bmesh, which it brings along
from mathutils import Matrix, Vector, noise
import armoury as A
import craft
import materials as M
import stuffs as S
from armoury import Around, grid
from kit_europe import bell, cos, feathers, sin
from wardrobe import smoothly


def breeches(p, look, full=0.040, team=1.0, below=0.060, slack=0.16, made_of='wool'):
    """Wide, pleated into the waistband, gathered below the knee"""
    knee, foot = p.at('lowerleg01.L').z, p.at('foot.L').z
    def off(c): return 0.016 + full * smoothly(p.waist.z - 0.02, p.waist.z - 0.22, c.z) * smoothly(knee - below - 0.01, knee + 0.02, c.z)
    end = knee - below
    p.fitted('breeches', look, lambda b, c: b in ('hips', 'legR', 'legL', 'shinR', 'shinL'), cuts=[(p.waist + Vector((0, 0, 0.01)), (0, 0, 1)), ((0, 0, end), (0, 0, -1))], off=off, smooth=6,
             falls=dict(pins=lambda c: 1.0 if c.z > p.waist.z - 0.03 or c.z < end + 0.018 else 0, slack=slack, frames=26, uneven=0.008, bend=0.12), triangles=900, thick=0.004, team=team, made_of=made_of, layers=('legR', 'legL'))
    p.covers.append(({'hips', 'legR', 'legL'}, 'all'))


def stockings(p, look, team=1.0):
    """Knitted, sagging a little"""
    p.hose((look, look), teams=(team, team), top=p.at('lowerleg01.L').z + 0.02 - p.waist.z, triangles=300, wrinkles=1.5)


def garters(p, look, team=1.0, bow=True):
    """A ribbon below the knee, tied in a bow on the outside"""
    for s, k in (('R', -1), ('L', 1)):
        bare = A.part_of(p.body, lambda i, c: p.bone_of[i] in ('leg' + s, 'shin' + s), 'bare')
        lie = Around(craft.tree_of(bare), p.at('lowerleg01.' + s), p.at('foot.' + s), front=(k, -0.3, 0), reach=0.20, bridge=30)
        bpy.data.objects.remove(bare)
        t, half = 0.150, 0.032
        extra = []
        if bow:
            c = lie.at(0, t, 0.028)
            out = lie.out(0, t)
            side = out.cross(Vector((0, 0, 1))).normalized()
            for d in (-1, 1):
                extra.append(craft.rope([c, c + side * d * 0.030 + Vector((0, 0, 0.016)) + out * 0.010, c + side * d * 0.044 + out * 0.006, c + side * d * 0.028 + Vector((0, 0, -0.012)) + out * 0.010, c], [0.005, 0.010, 0.011, 0.010, 0.005], 'bow', look, sides=1))
                extra.append(craft.rope([c, c + side * d * 0.016 + Vector((0, 0, -0.03)) + out * 0.006, c + side * d * 0.026 + Vector((0, 0, -0.085))], [0.006, 0.010, 0.012], 'end', look, sides=1))
        p.sheet_on(lie, 'garter', look, high=t - half, low=t + half, off=0.018, form=lambda a, tt, v: 0.004 * math.sin(math.pi * v), columns=32, rows=6, few=(9, 1), thick=0.003, made_of='silk', on='shin' + s, team=team, extra=extra, kind='belt')
        if bow: p.simple(extra, 60, 'silk', 'shin' + s, team=team, reach=0.010, far=False)


def doublet(p, look, team=1.0, teams=None, looks=None, skirt=0.125, collar=True, body=True, wings=True, buttons=None, sleeve=1.93, trim=None):
    """Belly pointed in front, tabs below the waist, wings over the shoulders, many buttons"""
    def seams(c, n):
        a = math.degrees(math.atan2(c.x, -(c.y - p.waist.y)))
        return -0.003 * bell(a, 2.2) + 0.0012 * abs(math.sin(a * 0.21))
    if body:
        p.bodice(look, bottom=-0.035, off=0.014, smooth=14, detail=seams, team=team, sleeve=0.14, triangles=700, name='doublet')
        if buttons:
            lie = p.trunk(bridge=4, smooth=2)
            spots = []
            for i in range(13):
                t = lie.height(p.neck.z - 0.035 - i * 0.036)
                hit = lie.tree.ray_cast(lie.middle(t) + lie.out(1.2, t) * 0.35, -lie.out(1.2, t), 0.35)[0]
                if hit: spots.append((hit, lie.out(0, t)))
            p.put('cloth', A.many(A.dome(0.0075, 0.007, 'button', buttons, 8), spots, 'buttons'))
            p.parts_of_last(p.parts['cloth'][-1])
    if skirt: p.tails(look, long=skirt, top=-0.005, flare=0.42, folds=8, deep=0.012, team=team, few=(20, 2), stiff=22, thick=0.005, trim=trim)
    p.sleeves(look, to=sleeve, ease=0.020, slack=0.12, team=team, teams=teams, looks=looks)
    if wings:
        for s, k in (('R', -1), ('L', 1)):
            lie = p.limb('upperarm01', 'lowerarm01', s, front=(k, 0, 0), bridge=30)
            p.sheet_on(lie, 'wing', look, high=lambda a: -0.02 + 0.10 * (1 - cos(a)) * 0.5, low=lambda a: 0.10 + 0.07 * (1 - cos(a)) * 0.5, span=(-120, 120), off=0.012, form=lambda a, t, v: 0.020 * v, columns=32, rows=6, few=(8, 1), thick=0.006, made_of='wool', on=lambda q, w, s=s: {'torso': 0.5, 'arm' + s: 0.5}, team=team, kind='cloth', lining=True, small=0.7)
    if collar: p.collar(look, high=0.030, team=team)


def buff_coat(p, look, long=0.26, belt=True, sleeveless=True, lace=None):
    """Of thick oiled hide, hooked down the front, its skirts in four pieces"""
    def front(c, n):
        a = math.degrees(math.atan2(c.x, -(c.y - p.waist.y)))
        return -0.004 * bell(a, 1.8) + 0.003 * bell(abs(a) - 4.5, 1.6)
    p.bodice(look, bottom=-0.03, off=0.022, smooth=18, detail=front, sleeve=0.10, neck=-0.004, made_of='leather', thick=0.007, name='buff coat', lid=True, triangles=640)
    if lace:
        lie = p.trunk(bridge=4, smooth=2)
        rows = []
        for i in range(9):
            t = lie.height(p.neck.z - 0.050 - i * 0.050)
            path = [lie.at(a, t, 0.003) for a in (-13, -7, 0, 7, 13)]
            rows.append(craft.strap(path, [lie.out(a, t) for a in (-13, -7, 0, 7, 13)], 0.010, 0.0025, 'lace', lace))
        p.put('cloth', *rows)
        p.parts_of_last(*rows)
    p.tails(look, long=long, top=0.0, flare=0.30, folds=5, deep=0.03, span=(-175, 175), made_of='leather', few=(18, 3), stiff=22, thick=0.007, off=0.014)


def band(p, look=None, reach=0.040, lace=True):
    """The falling band: a wide flat collar of white linen over the shoulders"""
    white = look or S.cloth('linen band', (0.70, 0.67, 0.60), worn=0.12)
    p.cape(white, reach=reach, open_at=0, gap=14, neck=0.088, made_of='linen', few=(16, 2), rows=10, fold=0.0, name='band', thick=0.003, start=0.012, lining=False, falls=False, uneven=lambda a, v: 1 + 0.15 * bell(((a + 180) % 360 - 180) - 40, 30) + 0.15 * bell(((a + 180) % 360 - 180) + 40, 30))
    p.collar(white, high=0.030, off=0.009, flare=0.004, made_of='linen', thick=0.003, name='band collar', front=0.018)


def hat(p, look, crown=0.085, brim=0.105, cock=None, ribbon=None, plume=None, flat=0.42, plume_team=0.5, dent=0.0, pinch=0.0, droop=0.012, ribbon_team=1.0, tilt=0, shift=(0, 0, 0)):
    """Broad felt hat. [cock]: (angle, how far its brim is turned up there); [flat]: below 1 the crown is a cylinder, [dent]: pushed in on top, [pinch]: in front on both sides"""
    def drop(a):
        d = droop + 0.008 * math.sin(math.radians(a * 2 + 40)) + 0.006 * math.sin(math.radians(a * 3))
        if cock: d -= cock[1] * bell((a - cock[0] + 180) % 360 - 180, 48)
        return d + 0.0001
    def flare(a, s):
        out = brim * s ** 0.9 * (1 + 0.08 * math.sin(math.radians(a * 2)))
        if cock: out -= 0.45 * cock[1] * bell((a - cock[0] + 180) % 360 - 180, 48) * s ** 2
        return out
    at = p.helmet('hat', look, high=crown, pad=0.010, drop=drop, flare=flare, peak=-dent, form=(lambda a, v: -pinch * bell(abs((a + 180) % 360 - 180) - 38, 20) * bell(v - 0.30, 0.16)) if pinch else None, top=flat, square=flat * 0.8, bowl=0.62, few=(18, 9), made_of='wool', thick=0.004, rolled='bottom', roll=0.0032, kind='hat', tilt=tilt, shift=shift)
    if ribbon:
        strip = craft.strap([at(a, 0.575, 0.0035) for a in range(-180, 180, 10)], [(at(a, 0.575, 0.02) - at(a, 0.575)).normalized() for a in range(-180, 180, 10)], 0.030, 0.003, 'hat band', ribbon, closed=True)
        p.put('hat', strip)
        p.piece(lambda: grid(lambda u, v: at(-180 + 360 * u, 0.540 + 0.070 * v, 0.0085), 18, 1, 'low hat band', None, True), [strip], 'silk', 'head', team=ribbon_team, reach=0.008, small=0.8)
    if plume: feathers(p, plume, at(112, 0.58, 0.010), (0.35, 0.55, 0.75), team=plume_team, count=2, long=0.30, bend=1.1)
    return at


def montero(p, look, flaps=True, team=1.0, edge=None):
    """A cap with a round crown of four pieces and a flap that is buttoned up all around"""
    at = p.helmet('montero', look, high=0.030, pad=0.014, drop=0.022, form=lambda a, v: 0.0, fine=lambda a, v: -0.003 * bell((a % 90) - 45, 4) * (v < 0.5), top=0.85, bowl=0.62, few=(14, 6), made_of='wool', thick=0.005, kind='hat', team=team)
    up = lambda a, v: at(a, 0.96 - 0.46 * v * (1 - 0.35 * bell((a + 180) % 360 - 180, 26)), 0.008 + 0.004 * math.sin(math.pi * v))
    flap = grid(lambda u, v: up(-180 + 360 * u, 1 - v), 48, 8, 'flap', edge or look, True)
    p._solid(flap, 0.006)
    p.put('hat', flap)
    p.piece(lambda: grid(lambda u, v: up(-180 + 360 * u, 1 - v) + (up(-180 + 360 * u, 0.5) - p.skull()[0]).normalized() * 0.005, 14, 1, 'low flap', None, True), [flap], 'wool', 'head', team=team, reach=0.010)


def morion(p, look, trim=None):
    """High comb from front to back, a brim that rises to points before and behind"""
    def drop(a): return 0.014 - 0.050 * cos(a) ** 6 + 0.016 * sin(a) ** 2
    def flare(a, s): return s * (0.030 + 0.050 * cos(a) ** 4)
    return p.helmet('morion', look, high=0.030, pad=0.014, drop=drop, flare=flare, form=lambda a, v: 0.0, ridge=0.040, ridge_wide=5, bowl=0.66, top=0.95, few=(24, 9), columns=96, rolled='bottom', roll=0.0045, rivets=[(a, 0.645) for a in range(-168, 181, 24)], rivet_look=trim or M.metal('brass', (0.62, 0.45, 0.20)))


def latchet_shoes(p, look, rose=None, team=1.0):
    """Open at the sides, tied over the instep, with a low heel"""
    p.footwear(look, high=0.018, shaft=0.004, off=0.005, toe=0.014)
    for s in 'RL':
        c = p.at('foot.' + s)
        top = Vector((c.x, c.y - 0.062, c.z + 0.018))
        things = [craft.rope([top + Vector((-0.022, 0.006, -0.006)), top + Vector((0, 0, 0.004)), top + Vector((0.022, 0.006, -0.006))], 0.004, 'latchet', rose or look, sides=1)]
        for k in (-1, 1): things.append(craft.rope([top, top + Vector((k * 0.022, -0.006, 0.008)), top + Vector((k * 0.030, -0.010, -0.004)), top], [0.004, 0.009, 0.008, 0.004], 'bow', rose or look, sides=1))
        p.put('shoes', *things)
        p.simple(things, 50, 'silk' if rose else 'leather', 'foot' + s, team=team, reach=0.008, far=False)


def bandolier(p, hide, box, shoulder='L', wide=0.042, count=13, off=0.006, cord=None):
    """A belt over the shoulder with a wooden measure of powder for every shot, each on two cords, and a bag for bullets at its lowest point"""
    at = p.taut(hide, shoulder, wide=wide, off=off, low=-0.06, name='bandolier', few=24)
    string = cord or M.plain('hemp', (0.50, 0.40, 0.25), 0.85)
    points = [(u, at(u)) for u in [i / 200 for i in range(200)]]
    side = -1 if shoulder == 'L' else 1
    low = min(points, key=lambda e: e[1].z)[0]
    # On the front half only the lower two thirds, on the back a few
    good = sorted((u for u, q in points if q.z < p.neck.z - 0.10), key=lambda u: ((u - low + 0.5) % 1.0))
    spots = [good[round(i * (len(good) - 1) / (count - 1))] for i in range(count)]
    tall, lows = [], []
    trunk = p.over()
    for i, u in enumerate(spots):
        q = at(u, 0.85)
        out = (at(u, 0.5, 0.05) - at(u, 0.5)).normalized()
        flat = Vector((out.x, out.y, 0)).normalized()
        long_ = 0.050 + 0.008 * (i % 3)
        c = q + flat * 0.018 + Vector((0, 0, -long_ - 0.040))
        hit = trunk.ray_cast(c + flat * 0.25, -flat, 0.27)[0]
        if hit: c = hit + flat * 0.019 + Vector((0, 0, 0))
        for k in (-1, 1):
            way = flat.cross(Vector((0, 0, 1))) * k * 0.011
            tall.append(craft.rope([q + way * 0.6, (q + c) / 2 + way + Vector((0, 0, 0.02)) + flat * 0.006, c + way + Vector((0, 0, 0.030))], 0.0021, 'cord', string, sides=0))
        pot = craft.lathe([(0.0, -0.040), (0.0125, -0.040), (0.0138, -0.034), (0.0132, 0.018), (0.0148, 0.020), (0.0148, 0.034), (0.008, 0.041), (0.0, 0.042)], 'measure', box, 12)
        tall.append(craft.move(pot, at=c))
        lows.append((c, q))
    p.put('bandolier', *tall)
    def low_pots():
        import bmesh
        b = bmesh.new()
        for c, q in lows:
            for r, z0, z1, n in ((0.0152, -0.041, 0.036, 5), (0.0060, 0.036, (q - c).z, 3)):
                ring = [[b.verts.new(c + (q - c) * (0 if n == 5 else max(0, z / max(1e-3, (q - c).z))) * (0 if n == 5 else 1) + Vector((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z if n == 5 else z))) for i in range(n)] for z in (z0, z1)]
                if n == 3:
                    for v, z in zip(ring[1], [0] * 3): v.co = q + (v.co - ((q - c) + c)) * 0 + Vector((0.004 * math.cos(ring[1].index(v) * 2.1), 0.004 * math.sin(ring[1].index(v) * 2.1), 0))
                for i in range(n): b.faces.new((ring[0][i], ring[0][(i + 1) % n], ring[1][(i + 1) % n], ring[1][i]))
                if n == 5: b.faces.new(ring[1]), b.faces.new(ring[0][::-1])
        return craft.from_bmesh(b, 'low measures')
    p.piece(low_pots, tall, 'wood', 'torso', reach=0.010, small=0.8)
    return at


def flask(p, look, mount, side='R'):
    """A horn flattened to a triangle, for the fine powder of the pan"""
    k = -1 if side == 'R' else 1
    c = p.waist + Vector((k * 0.185, -0.055, -0.115))
    def place(u, v):
        a = 2 * math.pi * u
        w = 0.016 + 0.042 * v
        return c + Vector((k * 0.014 * math.cos(a), w * math.sin(a) + 0.01, 0.050 - 0.095 * v))
    body = grid(place, 20, 12, 'flask', look, True)
    import bmesh
    b = bmesh.new()
    b.from_mesh(body.data)
    bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0)
    b.to_mesh(body.data)
    b.free()
    neck = craft.rope([c + Vector((0, 0.01, 0.045)), c + Vector((0, 0.008, 0.085))], [0.008, 0.004], 'nozzle', mount, sides=1)
    p.put('belt', body, neck)
    p.simple([body, neck], 60, 'horn', 'hips', reach=0.008, far=False)


def scarf(p, look, around='waist', team=0.5, wide=0.10):
    """The field sign of an army: a silk scarf around the waist with a knot at the left side, or over the shoulder"""
    if around != 'waist':
        p.taut(look, 'R', wide=wide, made_of='silk', team=team, name='scarf', off=0.006, low=0.0, fine=lambda u, v: 0.006 * math.sin(v * 13 + 5 * math.sin(u * 20)))
        return
    lie = p.trunk(top=p.waist.z + 0.10, bottom=p.waist.z - 0.10, seat=True, bridge=40)
    z = p.waist.z
    half = wide / 2 / lie.long
    t = lie.height(z)
    p.sheet_on(lie, 'scarf', look, high=t - half, low=t + half, off=0.008, form=lambda a, tt, v: 0.010 * math.sin(math.pi * v), fine=lambda a, tt, v: 0.004 * math.sin(v * 15 + 2.5 * math.sin(math.radians(a * 2))), columns=72, rows=14, few=(18, 1), thick=0.004, made_of='silk', on='hips', team=team, kind='belt')
    p.worn.append(p.parts['belt'][-1])
    knot = lie.at(72, t, 0.030)
    out = lie.out(72, t)
    lump = craft.lumps(craft.rope([knot + Vector((0, 0, 0.022)), knot + out * 0.006, knot + Vector((0, 0, -0.022))], [0.016, 0.026, 0.016], 'knot', look, sides=2), 0.010, 0.02, p.seed)
    ends = []
    for k in (-1, 1):
        across = out.cross(Vector((0, 0, 1))).normalized()
        ends.append(grid(lambda u, v, k=k: knot + Vector((0, 0, -0.01 - (0.20 + 0.03 * k) * v)) + across * (k * 0.030 * v + (u - 0.5) * (0.030 + 0.075 * v)) + out * (0.006 + 0.010 * math.sin(u * 9 + k) * v), 10, 14, 'end', look))
    for e in ends: p._solid(e, 0.004, 0)
    p.put('belt', lump, *ends)
    p.simple([lump, *ends], 150, 'silk', p.hang(), team=team, reach=0.010)
