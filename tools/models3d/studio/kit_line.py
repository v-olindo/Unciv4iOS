"""
Uniforms and marching order of the infantry of the line between 1850 and 1900: coats, trousers, caps and helmets, belts, pouches, packs. Each piece after photographs of the time and pieces that survive:
docs/ios-port/units/refs/Rifleman.md. Used by rifleman.py.
"""
import math
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import armoury as A
import craft
import materials as M
import stuffs as S
from armoury import Around, edge_of, grid
from kit_europe import bell, cos, sin
from wardrobe import smoothly


def chest(p):
    """at(angle, height, further out) gives a place on what he wears, and the way out from it"""
    lie = p.trunk(top=p.waist.z + 0.45, bottom=p.waist.z - 0.20, seat=True, bridge=3, smooth=1)
    def at(angle, z, more=0.0):
        t = lie.height(z)
        c, out = lie.middle(t), lie.out(angle, t)
        far = 0.16
        for down in range(9):  # above the chest there is only neck, which is not asked: as far out as a little lower
            m = lie.middle(lie.height(z - 0.01 * down))
            hit = lie.tree.ray_cast(m + out * 0.40, -out, 0.40)[0]
            if hit is not None:
                far = (hit - m).length
                break
        return c + out * (far + more), out
    return at


def facing_out(out, at):
    """What was made with y away from the body, x across and z up, at a place on him"""
    flat = Vector((out.x, out.y, 0)).normalized()
    return Matrix.Translation(at) @ Matrix((Vector((0, 0, 1)).cross(flat) * -1, flat, Vector((0, 0, 1)))).transposed().to_4x4()


def coat(p, look, team=1.0, skirt=0.20, buttons=9, button=None, rows=1, apart=9.0, collar=0.036, facing=None, facing_team=0.0, cuffs=0.085, piping=None, piping_team=1.0, loose=0.0, open_=False, fold=False, flare=0.16, sleeve=1.96, straps=True, span=(-178, 178), cuff_points=True, made_of='wool', triangles=820, hem=False):
    """
    A soldier's coat. [facing]: the cloth of collar and cuffs, if it is another one, [rows], [apart]: of buttons, and how many degrees from the middle; [loose]: of a fatigue blouse, [fold]: its collar lies down;
    [piping]: a cord along front and cuffs; [straps]: on the shoulders
    """
    def seams(c, n):
        a = math.degrees(math.atan2(c.x, -(c.y - p.waist.y)))
        edge = apart * 1.5 if rows > 1 else 3.0
        return -0.0035 * bell(a - edge, 1.3) + 0.0022 * (bell(a - edge + 4, 4))
    low = p.waist.z
    fall = dict(pins=lambda c: 1.0 if c.z > p.neck.z - 0.06 or c.z < low - 0.02 else 0, slack=0.05 + loose, frames=18) if loose else None
    p.bodice(look, bottom=-0.04, off=0.015 + loose * 0.25, smooth=14, detail=seams, team=team, sleeve=0.085, triangles=triangles, name='coat', falls=fall, made_of=made_of)
    at = chest(p)
    extras = []
    brass = button or M.metal('button brass', (0.68, 0.50, 0.22))
    spots = []
    for side in ((-1, 1) if rows > 1 else (0,)):
        for i in range(buttons):
            z = p.neck.z - 0.040 - i * (p.neck.z - 0.040 - low + 0.005) / max(1, buttons - 1 + (0.0 if skirt else 0.4))
            a = side * (apart + 5 * smoothly(0.0, 1.0, 1 - i / max(1, buttons - 1))) if side else -0.5
            spots.append(at(a, z))
    studs = A.many(A.dome(0.0088, 0.006, 'button', brass, 10), spots, 'buttons')
    extras.append(studs)
    if piping:
        a = apart * 1.5 if rows > 1 else 3.5
        line = [at(a, p.neck.z - 0.03 - 0.045 * i, 0.001) for i in range(12)]
        cord = craft.strap([q for q, _ in line], [n for _, n in line], 0.0075, 0.005, 'piping', piping)
        p.put('cloth', cord)
        p.simple([cord], 24, 'wool', 'torso', team=piping_team, reach=0.006, far=False)
    p.put('cloth', *extras)
    p.parts_of_last(*extras)
    if skirt: p.tails(look, long=skirt, top=-0.016, flare=flare, folds=6, deep=0.025, team=team, few=(20, 3), span=span, stiff=12, thick=0.005, made_of=made_of, trim=[(0.94, 1.0, piping, 1.0)] if piping and hem else None)
    p.sleeves(look, to=sleeve if not (cuffs and facing) else min(sleeve, 1.84), ease=0.021 + loose * 0.12, slack=0.09, team=team, gathered=False, made_of=made_of, triangles=470, near=0.020 + loose * 0.25, start=0.062)
    if fold:
        p.cape(look, reach=0.0, open_at=0, gap=16, neck=0.092, team=team, made_of=made_of, few=(14, 1), rows=6, name='fold collar', thick=0.005, start=0.012, falls=False, uneven=lambda a, v: 1.0)
        p.collar(look, high=0.026, off=0.008, team=team, made_of=made_of)
    elif collar: p.collar(facing or look, high=collar, off=0.004, flare=0.003, team=facing_team if facing else team, made_of=made_of, front=0.012, rolled='top' if piping else '')
    if cuffs and facing:
        for s, k in (('R', -1), ('L', 1)):
            lie = p.limb('lowerarm01', 'wrist', s, front=(k, 0, 0.2), bridge=40, smooth=16)
            top = lambda a, lie=lie: 1.0 - cuffs / lie.long - (0.13 * max(0, 1 - abs(a) / 55) if cuff_points else 0)
            p.sheet_on(lie, 'cuff', facing, high=top, low=1.0 + 0.02, off=0.013, columns=40, rows=10, few=(10, 1), thick=0.003, made_of=made_of, on='fore' + s, over='arm' + s, team=facing_team, kind='cloth', rolled='top' if piping else '', roll_look=piping, roll=0.0028)
    if straps:
        for s, k in (('R', -1), ('L', 1)):
            tree = p.under('trunk')
            a = p.at('upperarm01.' + s)
            pts = []
            for i in range(7):
                x = a.x * (0.50 + 0.52 * i / 6)
                hit = tree.ray_cast(Vector((x, p.neck.y + 0.022, p.neck.z + 0.2)), Vector((0, 0, -1)))
                if hit[0]: pts.append((hit[0] + Vector((0, 0, 0.002)), hit[1]))
            if len(pts) > 3:
                band = craft.strap([q for q, _ in pts], [n for _, n in pts], 0.046, 0.005, 'shoulder strap', facing if facing and straps == 'facing' else look)
                p.put('cloth', band)
                p.simple([band], 24, made_of, 'torso', team=facing_team if facing and straps == 'facing' else team, reach=0.010)


def jacket(p, look, braid=None, team=1.0, waistcoat=None, under_team=1.0, braid_team=1.0, loose_sleeve=0.030):
    """Zouave cut: short, open, rounded in front over a closed waistcoat, no collar, braided edges"""
    p.bodice(waistcoat or look, bottom=-0.03, off=0.012, smooth=14, team=under_team, sleeve=0.12, triangles=520, name='waistcoat')
    lie = p.trunk(bridge=30, smooth=14)
    Z = lie.height
    up, low = Z(p.neck.z - 0.006), Z(p.waist.z + 0.045)
    def side(v):
        t = up + (low - up) * v
        return 10 + 30 * smoothly(0.15, 1.0, v) ** 1.6
    arm = Z(p.at('upperarm01.L').z - 0.10)
    p.bodice(look, bottom=0.045, off=0.022, smooth=14, team=team, sleeve=0.085, triangles=700, name='jacket', lid=True)
    # Cut away in front: what lies between the two edges is taken out
    cutter = p.parts['cloth'][-1]
    def gone(c): return c.y < 0.03 and abs(math.degrees(math.atan2(c.x, -(c.y - p.waist.y)))) < side((Z(c.z) - up) / (low - up)) if c.z > p.waist.z else False
    for t in (cutter,): _without(t, gone)
    make = p.low[-1]
    def opened():
        piece = make()
        _without(piece.low, gone)
        return piece
    p.low[-1] = opened
    if braid:
        at = chest(p)
        for k in (-1, 1):
            path = []
            for i in range(20):
                v = i / 19
                z = p.neck.z - 0.02 - (p.neck.z - 0.02 - p.waist.z - 0.05) * v
                path.append(at(k * (side(v) + 2.0), z, 0.002))
            cord = craft.strap([q for q, _ in path], [n for _, n in path], 0.016, 0.004, 'braid', braid)
            loop = [at(k * (side(0.55) + 16 + 9 * math.cos(b)), p.waist.z + 0.20 + 0.055 * math.sin(b), 0.002)[0] for b in [2 * math.pi * i / 16 for i in range(16)]]
            p.put('cloth', cord, craft.rope(loop, 0.0035, 'tombo', braid, closed=True, sides=1))
            p.simple([p.parts['cloth'][-1]], 40, 'silk', None, reach=0.006, team=braid_team, far=False, small=0.7)
            p.simple([cord], 60, 'silk', None, reach=0.008, team=braid_team)
    p.sleeves(look, to=1.94, ease=loose_sleeve, slack=0.10, team=team, gathered=False, near=0.027, start=0.062)


def _without(thing, gone):
    b = bmesh.new()
    b.from_mesh(thing.data)
    bmesh.ops.delete(b, geom=[f for f in b.faces if gone(f.calc_center_median())], context='FACES')
    b.to_mesh(thing.data)
    b.free()


def trousers(p, look, team=1.0, stripe=None, ease=(0.014, 0.030), bottom=0.035, slack=0.08, stripe_wide=0.014, **how):
    p.trousers(look, ease=ease, bottom=bottom, slack=slack, team=team, **how)
    if not how.get('gathered'): hems(p, look, team, how.get('made_of', 'wool'))
    if stripe:
        things = []
        for s, k in (('R', -1), ('L', 1)):
            lie = p.whole_limb('leg', s, front=(k, 0.05, 0), bridge=3, smooth=1)
            pts = []
            for i in range(26):
                t = 0.02 + 0.95 * i / 25
                c, out = lie.middle(t), lie.out(0, t)
                hit = lie.tree.ray_cast(c + out * 0.25, -out, 0.25)[0]
                if hit: pts.append((hit + out * 0.001, out))
            things.append(craft.strap([q for q, _ in pts], [n for _, n in pts], stripe_wide, 0.003, 'stripe', stripe))
        p.put('cloth', *things)
        p.parts_of_last(*things)


def hems(p, look, team=1.0, made_of='wool', long=0.085, wide=0.012):
    """The ends of trousers over the shoe: they break on the instep and nearly touch the ground behind"""
    def end(s):
        f = p.at('foot.' + s)
        lie = Around(p.under('leg' + s), f + Vector((0, 0.004, 0.075)), f + Vector((0, 0.008, 0.075 - long - 0.045)), reach=0.20, columns=48, rows=24, over=0.02, bridge=50, smooth=12)
        top = lambda a: lie.reach(a, 0.02)
        low = lambda a: 0.62 + 0.36 * (1 - cos(a)) / 2
        def place(u, v, more=0.0):
            a = -180 + 360 * u
            t = low(a) * v
            fold = 0.004 * math.sin(v * 9 + 2 * math.sin(math.radians(a) + p.seed)) * smoothly(0.1, 0.5, v)
            return lie.middle(t) + lie.out(a, t) * (top(a) + 0.001 + wide * v + 0.016 * smoothly(0.35, 1.0, v) * max(0, cos(a)) ** 2 + fold + more)
        sheet = grid(place, 48, 14, 'hem', look, True)
        p._thicken(sheet, 0.002, -1)
        p.put('cloth', sheet)
        p.layers['leg' + s].append(sheet)
        def on(q, w, s=s, f=f):
            k = smoothly(f.z - 0.035, f.z + 0.03, q.z)
            return {'shin' + s: k + 1e-3, 'foot' + s: 1 - k + 1e-3}
        p.piece(lambda: grid(lambda u, v: place(u, v, 0.003), 10, 2, 'low hem', None, True), [sheet], made_of, on, team=team, reach=0.012)
    for s in 'RL': end(s)


def gaiters(p, look, high=0.28, buttons=True, team=1.0, made_of='linen', strap=None, button=None, off=0.016):
    """Of canvas or leather, buttoned on the outside, over shoe and trousers"""
    for s, k in (('R', -1), ('L', 1)):
        a, f = p.at('lowerleg01.' + s), p.at('foot.' + s)
        bare = A.part_of(p.body, lambda i, c: p.bone_of[i] in ('shin' + s, 'foot' + s), 'bare')
        lie = Around(craft.tree_of(bare), f + (a - f) * (high / (a - f).length), f + Vector((0, 0.002, -0.020)), front=(k, 0, 0), reach=0.18, rows=20, bridge=40, smooth=14)
        bpy.data.objects.remove(bare)
        extra = []
        if buttons: extra.append(A.many(A.dome(0.0060, 0.005, 'gaiter button', button or M.plain('dark button', (0.05, 0.045, 0.04), 0.4), 8), [(lie.at(6, 0.06 + 0.11 * i, off + 0.004), lie.out(6, 0.06 + 0.11 * i)) for i in range(8)], 'gaiter buttons'))
        slim = lambda x, t, v: -0.012 * smoothly(0.86, 1.0, v) * max(0, -cos(x + 90 * k) * 0) + 0.012 * smoothly(0.82, 1.0, v)
        p.sheet_on(lie, 'gaiter', look, high=0.0, low=1.0, off=off, form=slim, fine=lambda x, t, v: 0.002 * bell(x - 2, 3), columns=44, rows=24, few=(10, 4), thick=0.004, made_of=made_of, on=lambda q, w, s=s, f=f: {'shin' + s: smoothly(f.z - 0.02, f.z + 0.04, q.z) + 1e-3, 'foot' + s: 1 - smoothly(f.z - 0.02, f.z + 0.04, q.z) + 1e-3}, team=team, extra=extra, kind='belt', over='leg' + s, rolled='top', roll=0.003)


# --- On the head

def cap(p, look, style='forage', team=1.0, band=None, band_team=1.0, top_look=None, peak=None, badge=None, strap=True):
    """Forage cap: a high soft crown that falls forwards; kepi: lower and stiff, its flat top sunk in. Both with a leather peak"""
    c, wide, long_, crown = p.skull()
    high, lean, small, up = {'forage': (0.120, -0.062, 0.74, 0.030), 'kepi': (crown + 0.022, -0.030, 0.80, 0.018)}[style]
    base = c + Vector((0, 0.004, -0.006))
    def place(u, v, more=0.0):
        a = 2 * math.pi * u - math.pi
        x, y = math.sin(a), -math.cos(a)
        if v < 0.78:
            k = v / 0.78
            sag = 0.012 * math.sin(math.pi * k) * (1 if style == 'forage' else 0.3)
            r = 1 - (1 - small) * k ** 1.2
            tall = high * k * (1 - 0.34 * y * -1 * (1 if style == 'forage' else 0.5) * 0 + 0.30 * y * (1 if style == 'forage' else 0.55))
            wob = 0.004 * math.sin(a * 3 + 1) * k if style == 'forage' else 0
            return base + Vector((x * ((wide + 0.012) * r + sag + more + wob), y * ((long_ + 0.012) * r + sag + more + wob) + lean * k ** 1.4, tall))
        k = (v - 0.78) / 0.22
        r = small * (1 - k)
        tall = high * (1 + 0.30 * y * (1 if style == 'forage' else 0.55) * (1 - k)) - 0.008 * math.sin(math.pi * min(1, k * 1.2)) + more
        return base + Vector((x * ((wide + 0.012) * r), y * ((long_ + 0.012) * r) + lean, tall))
    body = grid(lambda u, v: place(u, v), 48, 34, 'cap', look, True)
    A.flipped(body)
    b = bmesh.new()
    b.from_mesh(body.data)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=0.0008)
    b.to_mesh(body.data)
    b.free()
    hide = peak or S.leather('peak', (0.022, 0.020, 0.020), rough=0.3)
    def visor(u, v, more=0.0):
        a = math.radians(-66 + 132 * u)
        out = 0.050 * v * cos(-66 + 132 * u) ** 0.6
        return base + Vector((math.sin(a) * (wide + 0.014 + out * 0.35), -math.cos(a) * (long_ + 0.014) - out, 0.008 - 0.022 * v - 0.010 * v * (1 - math.cos(a)) + more))
    shade = grid(visor, 28, 8, 'peak', hide)
    p._thicken(shade, 0.003)
    things = [body, shade]
    ring = [place(i / 40, 0.05, 0.003) for i in range(40)]
    if strap: things.append(craft.strap([place(0.30 + 0.40 * i / 16, 0.045, 0.004) for i in range(17)], [Vector((place(0.30 + 0.40 * i / 16, 0.045) - base).xy.to_3d()).normalized() for i in range(17)], 0.012, 0.003, 'chin strap', hide))
    if band: things.append(craft.strap(ring, [Vector(((q - base).x, (q - base).y, 0)).normalized() for q in ring], 0.034, 0.002, 'cap band', band, closed=True))
    things.append(craft.rope([place(i / 40, 0.79, 0.001) for i in range(40)], 0.0026, 'welt', top_look or look, closed=True, sides=1))
    if badge: things += badge(lambda u, v, m=0.0: place(u, v, m))
    p.put('hat', *things)
    def low_cap():
        out = A.flipped(grid(lambda u, v: place(u, v, 0.003), 14, 7, 'low cap', None, True))
        craft.modify(out, 'WELD', merge_threshold=0.004)
        return craft.settle(out)
    p.piece(low_cap, things, 'wool', 'head', team=team, reach=0.014)
    p.piece(lambda: grid(lambda u, v: visor(u, v, 0.003), 7, 2, 'low peak'), things, 'boots', 'head', reach=0.008)
    p.piece(lambda: A.lining(A.flipped(grid(lambda u, v: visor(u, v, -0.001), 5, 1, 'low peak below'))), [shade], 'boots', 'head', far=False, reach=0.008, small=0.5)
    return place


def helmet_tropical(p, look, cloth=None, cloth_team=0.5, spike=None, chain=None):
    """The foreign service helmet: cork under cotton, a long fall behind, a round button or spike on top"""
    at = p.helmet('sun helmet', look, high=0.052, pad=0.020, shift=(0, 0.004, 0.006), drop=lambda a: 0.018 + 0.034 * smoothly(60, 180, abs(a)) + 0.008 * cos(a) ** 8, flare=lambda a, s: s ** 0.8 * (0.034 + 0.018 * bell(a, 40) + 0.040 * smoothly(90, 180, abs(a))), fine=lambda a, v: -0.0018 * bell((a % 60) - 30, 2.0) * (v < 0.55), top=0.96, bowl=0.60, few=(18, 9), made_of='linen', thick=0.005, rolled='bottom', roll=0.004, kind='hat')
    things = []
    top = at(0, 0.0)
    things.append(craft.move(craft.lathe([(0.0, 0.020), (0.010, 0.018), (0.014, 0.010), (0.020, 0.004), (0.022, -0.004), (0.0, -0.004)] if not spike else [(0.0, 0.070), (0.003, 0.050), (0.007, 0.022), (0.018, 0.010), (0.024, 0.0), (0.0, -0.004)], 'ventilator', spike or look, 16), at=top))
    fold = [(at(a, 0.50, 0.005), (at(a, 0.50, 0.02) - at(a, 0.50)).normalized()) for a in range(-180, 180, 9)]
    things.append(craft.strap([q for q, _ in fold], [n for _, n in fold], 0.040, 0.008, 'pagri', cloth or look, closed=True))
    hide = S.leather('chin strap', (0.20, 0.11, 0.05))
    things.append(craft.strap([at(a, 0.66, 0.006) for a in range(-72, 73, 12)], [(at(a, 0.66, 0.02) - at(a, 0.66)).normalized() for a in range(-72, 73, 12)], 0.012, 0.003, 'chin strap', chain or hide))
    p.put('hat', *things)
    p.tall_of_helmet().extend([things[0], things[2]])
    p.piece(lambda: grid(lambda u, v: at(-180 + 360 * u, 0.455 + 0.09 * v, 0.010), 16, 1, 'low pagri', None, True), [things[1]], 'linen', 'head', team=cloth_team if cloth else 1.0, reach=0.010, small=0.8)
    p.simple([things[0]], 36, 'linen' if not spike else 'brass', 'head', reach=0.008)


def fez(p, look, tassel=None, team=1.0, tassel_team=0.0, high=0.115, lean=0.010, plate=None):
    """Of red felt, narrower above, its tassel of silk hanging from a cord behind"""
    c, wide, long_, crown = p.skull()
    base = c + Vector((0, 0.004, -0.004))
    def place(u, v, more=0.0):
        a = 2 * math.pi * u - math.pi
        x, y = math.sin(a), -math.cos(a)
        k = min(1.0, v / 0.80)
        r = (1 - 0.20 * k) if v < 0.80 else 0.80 * (1 - (v - 0.80) / 0.20)
        z = high * k - (0.0 if v < 0.80 else 0.004 * (1 - r))
        return base + Vector((x * ((wide + 0.011) * r + (more if v < 0.80 else 0)), y * ((long_ + 0.011) * r + (more if v < 0.80 else 0)) + lean * k, z + (more if v >= 0.80 else 0)))
    body = A.flipped(grid(place, 44, 30, 'fez', look, True))
    b = bmesh.new()
    b.from_mesh(body.data)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=0.0008)
    b.to_mesh(body.data)
    b.free()
    things = [body]
    silk = tassel or M.strands('tassel', (0.030, 0.035, 0.07), 1.3)
    top = place(0, 1.0)
    edge = place(0.06, 0.80)
    fall = edge + Vector((0.006, 0.016, -0.035))
    cords = [craft.rope([top, (top + edge) / 2 + Vector((0, 0, 0.005)), edge + Vector((0, 0.005, 0.002)), fall], 0.0030, 'cord', silk, sides=1)]
    for i in range(16):
        a = 2 * math.pi * i / 16
        cords.append(craft.rope([fall, fall + Vector((0.008 * math.cos(a), 0.008 * math.sin(a), -0.02)), fall + Vector((0.013 * math.cos(a), 0.013 * math.sin(a), -0.095))], 0.0030, 'thread', silk, sides=0))
    p.put('hat', *things, *cords)
    def low_fez():
        out = A.flipped(grid(lambda u, v: place(u, v if v < 0.5 else 0.80 if v < 0.9 else 1.0, 0.003), 14, 3, 'low fez', None, True))
        craft.modify(out, 'WELD', merge_threshold=0.004)
        return craft.settle(out)
    p.piece(low_fez, things, 'wool', 'head', team=team, reach=0.012)
    p.simple(cords, 130, 'silk', lambda q, w: {'head': 0.7, 'hair': 0.3} if q.z < edge.z - 0.03 else {'head': 1.0}, team=tassel_team, reach=0.012)
    return place


# --- Equipment

def pouch(p, look, angle, z, size=(0.13, 0.085, 0.040), flap=0.62, mark=None, name='pouch', made_of='leather', triangles=36, turn=0.0, on='hips', tuft=None, off=0.0):
    """A box of leather on the belt at [angle], with its flap"""
    at = chest(p)
    q, out = at(angle, z, size[2] * 0.52 + 0.004 + off)
    m = facing_out(out, q) @ Matrix.Rotation(math.radians(turn), 4, 'Y')
    def brick(dx, dy, dz, at_, name_, look_, round_=0.18):
        b = bmesh.new()
        bmesh.ops.create_cube(b, size=1)
        for v in b.verts: v.co = Vector((v.co.x * dx, v.co.y * dy, v.co.z * dz)) + Vector(at_)
        bmesh.ops.bevel(b, geom=b.edges, offset=min(dx, dy, dz) * round_, segments=2, affect='EDGES')
        out_ = craft.from_bmesh(b, name_, look_)
        out_.data.transform(m)
        return out_
    w, h, d = size
    things = [brick(w, d, h, (0, 0, 0), name, look), brick(w * 1.04, 0.006, h * flap, (0, d * 0.5 + 0.002, h * (0.5 - flap / 2) + 0.004), 'flap', look, 0.3), brick(w * 1.04, d * 1.06, 0.007, (0, 0, h * 0.5 + 0.002), 'lid', look, 0.3)]
    if mark: things.append(craft.move(craft.lathe([(0.0, 0.004), (0.014, 0.0035), (0.020, 0.0), (0.0, -0.001)], 'plate', mark, 16), turn=(-90, 0, 0), at=(0, d * 0.5 + 0.005, h * (0.5 - flap * 0.55))))
    if mark: things[-1].data.transform(m)
    p.put('pouch', *things)
    def low():
        b = bmesh.new()
        bmesh.ops.create_cube(b, size=1)
        for v in b.verts: v.co = Vector((v.co.x * w * 1.06, v.co.y * (d + 0.012) + 0.004, v.co.z * (h + 0.010)))
        t = craft.from_bmesh(b, 'low ' + name)
        t.data.transform(m)
        return t
    p.piece(low, things, made_of, on, reach=0.014, small=0.9)


def haversack(p, look, angle=78, z=None, size=(0.26, 0.24), strap_side='R', wide=0.032, made_of='linen', team=1.0, button=None):
    """A flat bag with a long flap, full below, on a strap over the other shoulder"""
    at = chest(p)
    z = p.waist.z - 0.13 if z is None else z
    q, out = at(angle, z, 0.040)
    flat = Vector((out.x, out.y, 0)).normalized()
    m = facing_out(out, q)
    w, h = size
    def face(u, v, side=1, more=0.0):
        x, y = 2 * u - 1, 1 - 2 * v
        full = (1 - abs(x) ** 3) * (1 - abs(y) ** 4) * (0.6 + 0.5 * v)
        return m @ Vector((x * w / 2 * (1 - 0.04 * y), side * (0.040 * full ** 0.7 + more * (full > 0.01 or more > 0.0055)), y * h / 2))
    def round_bag(columns, rows, name, look_, more=0.0):
        b = bmesh.new()
        layer = b.loops.layers.uv.new('atlas')
        for side in (1, -1):
            v_ = [[b.verts.new(face(i / columns, j / rows, side, more)) for i in range(columns + 1)] for j in range(rows + 1)]
            for j in range(rows):
                for i in range(columns):
                    f = b.faces.new((v_[j][i], v_[j + 1][i], v_[j + 1][i + 1], v_[j][i + 1]) if side < 0 else (v_[j][i + 1], v_[j + 1][i + 1], v_[j + 1][i], v_[j][i]))
                    for l in f.loops:
                        loc = m.inverted() @ l.vert.co
                        l[layer].uv = (loc.x + (w * 1.1 if side < 0 else 0), loc.z)
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=0.0115 if more else 0.001)
        return craft.from_bmesh(b, name, look_)
    bag = craft.lumps(round_bag(20, 18, 'haversack', look), 0.008, 0.06, p.seed)
    flap = grid(lambda u, v: face(1 - u, v * 0.66, 1, 0.006 + 0.002 * math.sin(u * 11)), 16, 12, 'haversack flap', look)
    p._thicken(flap, 0.003)
    things = [bag, flap]
    if button: things += [craft.move(A.dome(0.009, 0.005, 'button', button, 10), turn=(0, 0, 0))]
    if button: things[-1].data.transform(Matrix.Translation(face(0.5, 0.60, 1, 0.010)) @ flat.to_track_quat('Z', 'Y').to_matrix().to_4x4())
    p.put('bag', *things)
    p.piece(lambda: round_bag(5, 4, 'low haversack', None, 0.005), things, made_of, 'hips', team=team, reach=0.014)
    p.taut(look, strap_side, wide=wide, made_of=made_of, team=team, low=-0.05, name='haversack strap', hip=0.18)


def canteen(p, cover, angle=-80, z=None, radius=0.085, strap_side='L', metal=None, team=1.0, strap=None):
    """Two round shells soldered together, covered with cloth, a spout and a cork"""
    at = chest(p)
    z = p.waist.z - 0.10 if z is None else z
    q, out = at(angle, z, 0.040)
    flat = Vector((out.x, out.y, 0)).normalized()
    m = Matrix.Translation(q) @ flat.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    body = craft.lathe([(0.0, 0.032), (radius * 0.45, 0.028), (radius * 0.85, 0.014), (radius, 0.0), (radius * 0.85, -0.014), (radius * 0.45, -0.028), (0.0, -0.032)], 'canteen', cover, 32)
    tin = metal or S.plate('tin', (0.52, 0.52, 0.50), rough=0.35)
    body.data.transform(m)
    spout = craft.rope([q + Vector((0, 0, radius - 0.004)), q + Vector((0, 0, radius + 0.020)), q + Vector((0, 0, radius + 0.030))], [0.011, 0.010, 0.008], 'spout', tin, sides=2)
    p.put('bag', body, spout)
    p.simple([body, spout], 84, 'wool', 'hips', team=team, reach=0.010)
    p.taut(strap or S.cloth('canteen strap', (0.50, 0.44, 0.34)), strap_side, wide=0.022, made_of='linen', low=-0.05, name='canteen strap', hip=0.18, few=18)


def knapsack(p, look, size=(0.32, 0.34, 0.11), roll=None, roll_team=1.0, straps=None, at_z=0.235, made_of='leather', roll_long=0.20, braces=True, mess=None):
    """A square pack high on the back, the greatcoat or blanket rolled on top, straps over both shoulders and under the arms"""
    lie = p.trunk(bridge=40, smooth=14)
    y = lie.at(180, lie.height(p.waist.z + at_z)).y
    w, h, d = size
    c = Vector((0, y + d * 0.5 + 0.004, p.waist.z + at_z))
    tilt = Matrix.Translation(c) @ Matrix.Rotation(math.radians(-5), 4, 'X')
    def brick(dims, place, name, look_, round_=0.20, soft=0.0):
        b = bmesh.new()
        bmesh.ops.create_cube(b, size=1)
        bmesh.ops.subdivide_edges(b, edges=b.edges, cuts=2, use_grid_fill=True)
        for v in b.verts:
            bulge = 1 + soft * (1 - (2 * v.co.x) ** 2) * (1 - (2 * v.co.z) ** 2)
            v.co = Vector((v.co.x * dims[0], v.co.y * dims[1] * bulge, v.co.z * dims[2])) + Vector(place)
        out = craft.from_bmesh(b, name, look_)
        craft.modify(out, 'BEVEL', width=min(dims) * round_, segments=3, limit_method='ANGLE')
        craft.settle(out)
        out.data.transform(tilt)
        return out
    hide = straps or S.leather('pack strap', (0.045, 0.032, 0.026))
    things = [brick((w, d, h), (0, 0, 0), 'knapsack', look, 0.14, 0.12), brick((w * 1.02, 0.010, h * 0.80), (0, d * 0.5 + 0.007, h * 0.10), 'pack flap', look, 0.3)]
    for x in (-0.27, 0.27): things.append(craft.strap([tilt @ Vector((x * w, d * 0.5 + 0.016, h * (0.5 - t))) for t in (0.0, 0.3, 0.6, 0.95)], [Vector((0, 1, 0.1))] * 4, 0.022, 0.004, 'pack strap', hide))
    if mess: things.append(craft.lathe([(0.0, 0.0), (0.060, 0.0), (0.062, 0.07), (0.0, 0.07)], 'mess tin', mess, 20)), things[-1].data.transform(tilt @ Matrix.Translation((0, d * 0.5 + 0.02, 0.02)) @ Matrix.Rotation(math.radians(-90), 4, 'X'))
    p.put('pack', *things)
    p.simple(things, 120, made_of, 'torso', reach=0.014)
    if roll:
        r = 0.058
        ends = [tilt @ Vector((x * (w * 0.5 + roll_long * 0.18), 0, h * 0.5 + r)) for x in (-1, -0.5, 0, 0.5, 1)]
        bed = craft.lumps(craft.rope(ends, [r, r, r, r, r], 'bedroll', roll, sides=5), 0.008, 0.06, p.seed)
        spiral = [craft.rope([ends[i] + Vector(((-1 if i == 0 else 1) * 0.002, math.cos(t) * r * (1 - t / 15), math.sin(t) * r * (1 - t / 15))) for t in [j * 0.6 for j in range(22)]], 0.0035, 'turns', roll, sides=0) for i in (0, 4)]
        ties = [craft.rope([tilt @ Vector((x * w, math.cos(t) * (r + 0.003), h * 0.5 + r + math.sin(t) * (r + 0.003))) for t in [2 * math.pi * j / 16 for j in range(16)]], 0.006, 'tie', hide, closed=True, sides=1) for x in (-0.30, 0.30)]
        p.put('pack', bed, *spiral, *ties)
        def low_roll():
            out = craft.rope([ends[0] + (ends[0] - ends[1]).normalized() * 0.001, ends[2], ends[4]], r + 0.004, 'low roll', None, sides=1)
            return maps_thin(out, 60)
        p.piece(low_roll, [bed, *spiral, *ties], 'wool', 'torso', team=roll_team, reach=0.018)
    if braces:
        # Over the shoulder, down before it and back under the arm
        at = chest(p)
        for s, k in (('R', -1), ('L', 1)):
            top = p.at('upperarm01.L').z
            pts = over_shoulder(p, k, (-70, 88), steps=12)
            low = [at(k * (34 + 104 * (i / 9) ** 1.3), top - 0.135 - 0.150 * smoothly(0, 9, i), 0.006) for i in range(10)]
            q, ways = lying(p, [e[0] for e in pts + low], [e[1] for e in pts + low], 0.034)
            band = craft.strap(q, ways, 0.034, 0.005, 'pack brace', hide)
            p.put('pack', band)
            p.simple([band], 56, 'leather', 'torso', reach=0.012)


def maps_thin(thing, triangles):
    import maps
    return maps.thin(thing, triangles)


def blanket_roll(p, look, team=1.0, shoulder='L', radius=0.045, tie=None):
    """All he owns in a blanket, rolled lengthwise, over one shoulder and tied at the other hip"""
    at = p.taut(look, shoulder, wide=0.05, off=radius * 0.9, low=-0.10, name='roll path', hip=0.15)
    p.low.pop(), p.parts['belt'].pop(), p.worn.pop()
    for o in [o for o in bpy.data.objects if o.name.startswith('roll path')]: bpy.data.objects.remove(o)
    p.lids = [l for l in p.lids if l[0] < len(p.low)]
    path = [at(i / 40) for i in range(40)]
    roll = craft.lumps(craft.rope(path, [radius * (1 + 0.05 * math.sin(i * 1.9)) for i in range(40)], 'blanket roll', look, closed=True, sides=4), 0.010, 0.05, p.seed)
    low_u = min(range(40), key=lambda i: path[i].z)
    strings = []
    for k in (-3, 3, 14, 24):
        i = (low_u + k) % 40
        c, along = path[i], (path[(i + 1) % 40] - path[i - 1]).normalized()
        x = along.orthogonal().normalized()
        y = along.cross(x)
        strings.append(craft.rope([c + (x * math.cos(t) + y * math.sin(t)) * (radius + 0.002) for t in [2 * math.pi * j / 14 for j in range(14)]], 0.0055, 'string', tie or S.leather('tie', (0.05, 0.035, 0.03)), closed=True, sides=1))
    p.put('pack', roll, *strings)
    p.piece(lambda: maps_thin(craft.rope([path[i] for i in range(0, 40, 2)], radius + 0.003, 'low blanket roll', None, closed=True, sides=1), 230), [roll, *strings], 'wool', 'torso', team=team, reach=0.018)


def plate_buckle(p, metal, size=(0.050, 0.034), z=0.0, oval=True, mark=None):
    """In front on the belt"""
    at = chest(p)
    q, out = at(0, p.waist.z + 0.002 + z, 0.003)
    disc = craft.lathe([(0.0, 0.006), (0.55, 0.0055), (0.9, 0.003), (1.0, 0.0), (0.0, -0.001)], 'belt plate', metal, 24)
    for v in disc.data.vertices: v.co = Vector((v.co.x * size[0] * 0.75, v.co.y * size[1] * 0.75, v.co.z))
    disc.data.transform(Matrix.Translation(q) @ out.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(math.radians(0), 4, 'Z'))
    p.put('belt', disc)
    p.simple([disc], 28, 'brass', 'hips', reach=0.006)


def bayonet_sheath(p, look, metal, angle=100, long=0.46, lean=(18, 4)):
    """Empty, as the bayonet is on the rifle"""
    at = chest(p)
    q, out = at(angle, p.waist.z - 0.045, 0.016)
    k = 1 if angle > 0 else -1
    way = Vector((k * sin(lean[1]), sin(lean[0]), -cos(lean[0]))).normalized()
    sheath = craft.rope([q, q + way * long * 0.5, q + way * long * 0.94], [0.0125, 0.0105, 0.0070], 'sheath', look, sides=1)
    tip = craft.rope([q + way * long * 0.93, q + way * long], [0.0078, 0.0045], 'tip', metal, sides=1)
    frog = craft.rope([q + Vector((0, 0, 0.030)), q, q + way * 0.05], [0.018, 0.020, 0.015], 'frog', look, sides=1)
    p.put('belt', sheath, tip, frog)
    p.simple([sheath, tip, frog], 56, 'leather', 'hips', reach=0.008)


def lying(p, points, outs, wide, off=0.003, rounds=3, part='trunk'):
    """A strap's path, evenly spaced, laid on what he wears: nowhere below it, over its whole width"""
    tree = p.under(part)
    steps = [0.0]
    for a, b in zip(points, points[1:]): steps.append(steps[-1] + (b - a).length)
    n = max(6, int(steps[-1] / 0.022))
    def even(values):
        out = []
        for i in range(n + 1):
            want, j = steps[-1] * i / n, 1
            while j < len(steps) - 1 and steps[j] < want: j += 1
            out.append(values[j - 1].lerp(values[j], min(1, max(0, (want - steps[j - 1]) / max(1e-6, steps[j] - steps[j - 1])))))
        return out
    q, outs = even(points), [o.normalized() for o in even(outs)]
    for _ in range(rounds):
        q = [q[0]] + [(q[i - 1] + q[i] * 2 + q[i + 1]) / 4 for i in range(1, len(q) - 1)] + [q[-1]]
        for i in range(len(q)):
            along = (q[min(i + 1, n)] - q[max(i - 1, 0)]).normalized()
            side = along.cross(outs[i]).normalized()
            high = -1.0
            for k in (-0.5, -0.25, 0, 0.25, 0.5):
                start = q[i] + side * wide * k + outs[i] * 0.12
                hit = tree.ray_cast(start, -outs[i], 0.20)[0]
                if hit: high = max(high, 0.12 - (start - hit).length)
            if high > -0.06: q[i] = q[i] + outs[i] * (high + off)
    return q, outs


def over_shoulder(p, k, turn, back=(0.66, 0.76), steps=17, off=0.004):
    """A path over the shoulder of side [k], down before it and back under the arm or straight down behind: points and the ways out. [turn]: degrees from the front lower end over the top"""
    tree = p.under('trunk')
    a = p.at('upperarm01.L')
    out = []
    for i in range(steps):
        t = math.radians(turn[0] + (turn[1] - turn[0]) * i / (steps - 1))
        centre = Vector((k * a.x * (back[0] + (back[1] - back[0]) * smoothly(steps * 0.35, steps * 0.85, i)), p.neck.y + 0.015, a.z - 0.045))
        way = Vector((0, -math.sin(t), math.cos(t)))
        hit = tree.ray_cast(centre + way * 0.32, -way, 0.32)[0]
        if hit: out.append((hit + way * off, way))
    return out


def braces(p, look, wide=0.040, cross=True):
    """Shoulder braces of the valise equipment: from the pouches in front over the shoulders, crossed on the back, down to the belt"""
    at = chest(p)
    top = p.at('upperarm01.L').z
    for k in (-1, 1):
        front = [at(k * (36 - 8 * smoothly(0, 6, i)), p.waist.z + 0.01 + (top - 0.06 - p.waist.z) * i / 6, 0.004) for i in range(6)]
        over = [e for e in over_shoulder(p, k, (52, -52), steps=9)]
        behind = [at(180 - k * (30 - 52 * i / 7), top - 0.09 - (top - 0.09 - p.waist.z - 0.01) * i / 7, 0.004 + 0.002 * (k > 0)) for i in range(8)]
        path = front + over + behind
        q, ways = lying(p, [e[0] for e in path], [e[1] for e in path], wide, off=0.003 + 0.003 * (k > 0))
        band = craft.strap(q, ways, wide, 0.005, 'brace', look)
        p.put('belt', band)
        p.simple([band], 66, 'leather', 'torso', reach=0.012)


def coat_roll(p, look, ties=None, z=0.30, wide=0.42, r=0.062):
    """The greatcoat rolled across the shoulder blades"""
    at = chest(p)
    q, out = at(180, p.waist.z + z, r + 0.004)
    ends = [q + Vector((x * wide / 2, 0.010 * (1 - x * x) - 0.012 * abs(x), 0)) for x in (-1, -0.5, 0, 0.5, 1)]
    bed = craft.lumps(craft.rope(ends, [r] * 5, 'coat roll', look, sides=5), 0.008, 0.06, p.seed)
    hide = ties or S.leather('tie', (0.05, 0.035, 0.03))
    spiral = [craft.rope([ends[i] + Vector(((-1 if i == 0 else 1) * 0.002, math.cos(t) * r * (1 - t / 15), math.sin(t) * r * (1 - t / 15))) for t in [j * 0.6 for j in range(22)]], 0.0035, 'turns', look, sides=0) for i in (0, 4)]
    bands = [craft.strap([ends[2] + Vector((x * wide / 2, math.cos(t) * (r + 0.005), math.sin(t) * (r + 0.005))) for t in [2 * math.pi * j / 20 for j in range(20)]], [Vector((0, math.cos(t), math.sin(t))) for t in [2 * math.pi * j / 20 for j in range(20)]], 0.022, 0.004, 'tie', hide, closed=True) for x in (-0.55, 0.55)]
    p.put('pack', bed, *spiral, *bands)
    p.piece(lambda: maps_thin(craft.rope([ends[0], ends[2], ends[4]], r + 0.005, 'low roll', None, sides=1), 64), [bed, *spiral, *bands], 'wool', 'torso', reach=0.018)


def glengarry(p, look, border=None, border_team=1.0, badge=None, team=1.0):
    """A folded cap, higher in front than behind, creased along its top, with a border and two ribbons"""
    c, wide, long_, crown = p.skull()
    base = c + Vector((0, 0.006, -0.006))
    def place(u, v, more=0.0):
        a = 2 * math.pi * u - math.pi
        x, y = math.sin(a), -math.cos(a)
        pinch = (1 - v ** 3.2 * 0.97)
        high = crown + 0.030 + 0.020 * -y
        return base + Vector((x * ((wide + 0.010) * pinch + more), y * ((long_ + 0.012) * (1 - 0.10 * v) + more) - 0.004 * v, high * v - 0.016 * v ** 4 * (1 - abs(y)) + 0.0))
    body = grid(place, 48, 24, 'glengarry', look, True)
    A.flipped(body)
    b = bmesh.new()
    b.from_mesh(body.data)
    bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary and e.verts[0].co.z > base.z + 0.04], sides=0)
    b.to_mesh(body.data)
    b.free()
    things = [body]
    rim = [place(i / 48, 0.13, 0.002) for i in range(48)]
    strip = craft.strap(rim, [Vector(((q - base).x, (q - base).y, 0)).normalized() for q in rim], 0.032, 0.0025, 'glengarry border', border or look, closed=True)
    if badge:
        q = place(0.5 + 0.17, 0.42, 0.003)
        disc = craft.lathe([(0.0, 0.004), (0.014, 0.003), (0.018, 0.0), (0.0, -0.001)], 'badge', badge, 16)
        disc.data.transform(facing_out(Vector((1, -0.4, 0)), q) @ Matrix.Rotation(math.radians(-90), 4, 'X'))
        things.append(disc)
    tail = place(0.0, 0.10)
    ribbons = [craft.strap([tail + Vector((x * 0.012, 0.004 + 0.008 * i / 5, -0.105 * i / 5)) for i in range(6)], [Vector((0, 1, 0))] * 6, 0.020, 0.0025, 'ribbon', look) for x in (-1, 1)]
    p.put('hat', *things, strip, *ribbons)
    def low():
        out = A.flipped(grid(lambda u, v: place(u, v, 0.003), 14, 4, 'low glengarry', None, True))
        craft.modify(out, 'WELD', merge_threshold=0.008)
        return craft.settle(out)
    p.piece(low, things, 'wool', 'head', team=team, reach=0.012)
    p.piece(lambda: grid(lambda u, v: place(1 - u, 0.04 + 0.19 * v, 0.0065), 14, 1, 'low border', None, True), [strip], 'wool', 'head', team=border_team, reach=0.008, small=0.8)
    p.simple(ribbons, 20, 'silk', 'head', reach=0.006, far=False)


def turban_cloth(p, look, team=1.0, turns=5):
    """A long cloth wound around cap or fez"""
    c, wide, long_, crown = p.skull()
    base = c + Vector((0, 0.004, 0.012))
    coils = []
    for i in range(turns):
        lean, z = (0.05, -0.07, 0.02, -0.05, 0.06)[i % 5], 0.002 + 0.0125 * i
        ring = []
        for j in range(40):
            a = 2 * math.pi * j / 40
            r = 0.024 - 0.0035 * i + 0.004 * math.sin(a * 2 + i * 2)
            ring.append(base + Vector((math.sin(a) * (wide + r), -math.cos(a) * (long_ + r), z + lean * math.cos(a + i) * 0.35 + 0.004 * math.sin(3 * a + i))))
        coils.append(craft.lumps(craft.rope(ring, [0.0150 + 0.0030 * math.sin(j * 0.9 + i) for j in range(40)], 'coil', look, closed=True, sides=3), 0.006, 0.03, p.seed + i))
    p.put('hat', *coils)
    def low():
        rows = (-0.018, 0.002, 0.030, 0.062)
        fat = (0.026, 0.044, 0.042, 0.010)
        return grid(lambda u, v: base + Vector((math.sin(2 * math.pi * u) * (wide + fat[3 - round(v * 3)]), -math.cos(2 * math.pi * u) * (long_ + fat[3 - round(v * 3)]), rows[3 - round(v * 3)])), 14, 3, 'low turban', None, True)
    p.piece(low, coils, 'linen', 'head', team=team, reach=0.022)
