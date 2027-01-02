"""
Dress and armour of soldiers of China and Korea between 1050 and 1650: robes with a crossed or round collar, coats of laced plates, studded coats, iron hats with a brim, felt hats, gauze caps, cloth boots.
Each piece after reliefs, scrolls and manuals of the time: docs/ios-port/units/refs/. Used by the East Asian versions of the later foot units.
"""
import math
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import armoury as A
import craft
import materials as M
import stuffs as S
from armoury import Around, grid
from kit_europe import bell, cos, sin
from kit_line import chest, lying
from wardrobe import smoothly


# --- Laced plates

def plate_of(wide, tall, look, lace=None, round_=0.35, thick=0.0016, bulge=0.0022):
    """One of many: a strip with a rounded head, a little hollow behind, two stitches of lacing. x across, y up, z out"""
    b = bmesh.new()
    rows, cols = 5, 4
    verts = []
    for j in range(rows + 1):
        t = j / rows
        narrow = 1.0 if t < 1 - round_ * 0.5 else math.sqrt(max(0.05, 1 - ((t - (1 - round_ * 0.5)) / (round_ * 0.5)) ** 2 * 0.80))
        verts.append([b.verts.new((wide * (i / cols - 0.5) * narrow, tall * (t - 0.5), bulge * (1 - (2 * i / cols - 1) ** 2) + thick)) for i in range(cols + 1)])
    for j in range(rows):
        for i in range(cols): b.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
    # Edges turned down, so that each has a border that shows
    rim = [verts[0][i] for i in range(cols + 1)] + [verts[j][cols] for j in range(1, rows + 1)] + [verts[rows][i] for i in range(cols - 1, -1, -1)] + [verts[j][0] for j in range(rows - 1, 0, -1)]
    low = [b.verts.new((v.co.x * 1.02, v.co.y * 1.01, -0.0005)) for v in rim]
    for i in range(len(rim)): b.faces.new((rim[i], low[i], low[(i + 1) % len(rim)], rim[(i + 1) % len(rim)]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    if lace:
        for y in (0.24, -0.30):
            for x in (-0.22, 0.22):
                z = bulge * (1 - (2 * x) ** 2) + thick
                s = [b.verts.new((wide * x + dx, tall * y + dy, z + dz)) for dx, dy, dz in ((-0.0016, -0.007, 0), (0.0016, -0.007, 0), (0.0016, 0.007, 0), (-0.0016, 0.007, 0), (0, 0, 0.0022))]
                for i in range(4): b.faces.new((s[i], s[(i + 1) % 4], s[4])).material_index = 1
    out = craft.from_bmesh(b, 'plate', look)
    if lace: out.data.materials.append(lace)
    return out


def laced(place, rows, columns, look, lace=None, name='plates', cover=1.45, wide=1.12, up=True, closed=False, lean=0.0035, **how):
    """
    Rows of plates on a sheet: place(u, v, further out). Each lies over its neighbour and, [up], each row over the lower edge of the one above it, as in lamellar; or else like tiles, as scales.
    """
    b = bmesh.new()
    one = {}
    for j in range(rows):
        v = (j + 0.5) / rows
        for i in range(columns):
            u = (i + 0.5) / columns
            du, dv = 0.5 / columns, 0.5 / rows
            c = place(u, v, 0.0)
            x = (place(u - du, v, 0.0) - place(u + du, v, 0.0)) * -1
            y = place(u, v - dv, 0.0) - place(u, v + dv, 0.0)
            z = x.cross(y).normalized()
            w, h = x.length, y.length
            if w < 0.002 or h < 0.002: continue
            key = (round(w, 3), round(h, 3))
            if key not in one: one[key] = plate_of(key[0] * wide, key[1] * cover, look, lace, **how)
            m = Matrix((x.normalized(), y.normalized(), z)).transposed().to_4x4()
            tilt = Matrix.Rotation((lean if up else -lean) / h * (1 if up else 1), 4, 'X') @ Matrix.Rotation(0.05, 4, 'Y')
            m = Matrix.Translation(c + z * (0.0015 + 0.0012 * (i % 2))) @ m @ (Matrix.Rotation(-lean * 2 / h, 4, 'X') if up else Matrix.Rotation(lean * 2 / h, 4, 'X')) @ Matrix.Rotation(0.05, 4, 'Y')
            start = len(b.verts)
            b.from_mesh(one[key].data)
            b.verts.ensure_lookup_table()
            for q in b.verts[start:]: q.co = m @ q.co
    out = craft.from_bmesh(b, name, look)
    if lace: out.data.materials.append(lace)
    for t in one.values(): bpy.data.objects.remove(t)
    return out


def plated(p, lie, name, look, backing, high, low, rows, across=0.024, span=(-180, 180), off=0.012, form=None, lace=None, edge=None, edge_team=1.0, edges='all', few=(12, 4), on=None, team=1.0, layer=None, up=True, made_of='steel', kind='armour', **how):
    """Armour of laced plates around a part of the body: [lie] as for sheet_on(); bound at its border with cloth"""
    closed = span[1] - span[0] >= 359.9
    def place(u, v, more=0.0):
        angle = span[0] + (span[1] - span[0]) * u
        a, e = A.value(high, angle), A.value(low, angle)
        t = a + (e - a) * v
        return lie.at(angle, t, off + more + (form(angle, t, v) if form else 0))
    around = sum((place((i + 1) / 24, 0.5) - place(i / 24, 0.5)).length for i in range(24))
    plates = laced(place, rows, max(4, round(around / across)), look, lace, name + ' plates', up=up, closed=closed, **how)
    extra = [plates]
    if edge:
        which = ('left', 'right', 'bottom', 'top') if edges == 'all' else edges
        n = 30
        for w in which:
            if closed and w in ('left', 'right'): continue
            line = {'top': [(i / n, 0) for i in range(n + 1)], 'bottom': [(i / n, 1) for i in range(n + 1)], 'left': [(0.004, i / n) for i in range(n + 1)], 'right': [(0.996, i / n) for i in range(n + 1)]}[w]
            pts = [place(u, v, 0.005) for u, v in line]
            outs = [(place(u, v, 0.02) - place(u, v)).normalized() for u, v in line]
            extra.append(craft.strap(pts, outs, 0.020, 0.005, 'binding', edge))
    return p.sheet_on(lie, name, backing, high=high, low=low, span=span, off=off - 0.003, form=form, columns=48, rows=20, few=few, thick=0.003, made_of=made_of, on=on, team=team, layer=layer, extra=extra, kind=kind, lift=0.007, reach=0.018)


def lamellar(p, iron, lace, edge, skirts=0.52, shoulders=True, team=1.0, rows=7):
    """The suit of a foot soldier: breast and back of laced plates on two shoulder straps, guards to the elbow, two long panels over the thighs, open before and behind"""
    back = S.leather('backing', (0.05, 0.035, 0.03))
    lie = p.trunk(bridge=30, smooth=14)
    Z = lie.height
    def high(a): return Z(p.neck.z - 0.075 + 0.030 * smoothly(60, 20, abs(abs(a) - 42)) - 0.115 * bell(abs(a) - 90, 34))
    plated(p, lie, 'lamellar', iron, back, high, Z(p.waist.z + 0.004), rows, off=0.014, lace=lace, edge=edge, edges=('top',), few=(14, 4), layer='trunk')
    for k in (-1, 1):
        at = chest(p)
        pts = [at(k * 34, p.neck.z - 0.085 + 0.02 * i, 0.004) for i in range(4)]
        from kit_line import over_shoulder
        path = pts + over_shoulder(p, k, (30, -50), back=(0.60, 0.60), steps=7) + [at(180 - k * 34, p.neck.z - 0.03 - 0.02 * i, 0.004) for i in range(3)]
        q, outs = lying(p, [e[0] for e in path], [e[1] for e in path], 0.040)
        band = craft.strap(q, outs, 0.044, 0.006, 'shoulder strap', edge)
        p.put('armour', band)
        p.simple([band], 36, 'leather', 'torso', team=team, reach=0.014)
    if shoulders:
        for s, k in (('R', -1), ('L', 1)):
            arm = p.limb('upperarm01', 'lowerarm01', s, front=(k, 0, 0.1), bridge=40, smooth=16)
            plated(p, arm, 'shoulder plates', iron, back, lambda a: -0.06 + 0.16 * (1 - cos(a)) / 2, lambda a: 0.84 - 0.10 * (1 - cos(a)) / 2, 5, span=(-118, 118), off=0.016, form=lambda a, t, v: 0.016 * v, lace=lace, edge=edge, few=(6, 3), on='arm' + s, layer='arm' + s)
    if skirts: thigh_plates(p, iron, lace, edge, back, skirts)


def thigh_plates(p, iron, lace, edge, back, long=0.52, rows=9, off=0.018, flare=0.20, gap=(14, 24), top=0.004, team=1.0, name='thigh plates', up=True):
    """Two panels that hang from the belt, open in front and behind"""
    z = p.waist.z - top
    lie = p.trunk(top=p.waist.z + 0.10, bottom=p.waist.z - 0.34, seat=True, bridge=60, smooth=18)
    for s, k in (('R', -1), ('L', 1)):
        reach = lambda a: max(lie.reach(a, lie.height(z - 0.08 * i)) for i in range(4))
        def place(u, v, more=0.0, k=k):  # the low meshes are made when this loop is long over
            a = k * (gap[0] + (180 - gap[0] - gap[1]) * (u if k > 0 else 1 - u))
            t = lie.height(z)
            q = lie.middle(t) + lie.out(a, t) * (reach(a) + off + more + flare * v * long * (0.55 + 0.45 * abs(sin(a))))
            q.z = z - long * v
            return q
        around = sum((place((i + 1) / 24, 0.5) - place(i / 24, 0.5)).length for i in range(24))
        plates = laced(place, rows, round(around / 0.026), iron, lace, name, up=up)
        sheet = grid(lambda u, v: place(u, v, -0.003), 30, 24, 'panel', back)
        p._thicken(sheet, 0.003)
        binds = []
        for line in ([(i / 24, 1) for i in range(25)], [(0.006, i / 24) for i in range(25)], [(0.994, i / 24) for i in range(25)]):
            pts = [place(u, v, 0.005) for u, v in line]
            binds.append(craft.strap(pts, [(place(u, v, 0.02) - place(u, v)).normalized() for u, v in line], 0.024, 0.005, 'binding', edge))
        p.put('armour', sheet, plates, *binds)
        p.worn.append(sheet)
        coarse = lambda place=place: grid(lambda u, v: place(u, v, 0.005), 8, 4, 'low panel')
        on = p.hang(z - 0.02)
        p.piece(coarse, [sheet, plates, *binds], 'steel', on, team=team, reach=0.018)
        inner = lambda place=place: grid(lambda u, v: place(u, v, -0.004), 8, 4, 'low panel')
        p.piece(lambda inner=inner: A.lining(A.flipped(inner())), [sheet], 'leather', on, far=False, reach=0.014, small=0.4)
    p.hem = min(getattr(p, 'hem', 9), z - long)


def neck_plates(p, iron, lace, edge, rows=4, reach=0.13, top=0.055, open_=28, wide=0.030):
    """Falls from the rim of the helmet over neck and shoulders, open before the face"""
    lie = Around(p.under_head(), p.neck + Vector((0, 0.000, 0.150)), p.neck + Vector((0, 0.012, -0.050)), reach=0.26, rows=20, bridge=70, smooth=26)
    Z = lie.height
    flare = lambda a, t, v: 0.030 * v + 0.055 * v * abs(sin(a)) ** 2
    on = lambda q, w: {'head': max(0.1, smoothly(p.neck.z - 0.01, p.neck.z + 0.09, q.z)), 'torso': 1.0 - smoothly(p.neck.z - 0.01, p.neck.z + 0.09, q.z) + 1e-3}
    plated(p, lie, 'neck guard', iron, S.leather('backing', (0.05, 0.035, 0.03)), Z(p.neck.z + top), Z(p.neck.z - 0.035), rows, across=wide, span=(open_, 360 - open_), off=0.016, form=flare, lace=lace, edge=edge, few=(12, 2), on=on)


# --- Cloth

def robe(p, look, long=0.50, team=0.5, sleeve=1.93, collar=None, collar_team=1.0, cross=True, loose=0.03, ease=0.030, hem=None, hem_team=1.0, folds=9, slit=True, wide_cuff=None, flare=0.30, stiff=8, made_of='wool', neck=0.004, top=True, off=0.014, few=(20, 4), gathered=True, stiff_top=False, outer=False):
    """
    A coat that closes on the right side of the chest, its skirt open at the sides. [collar]: cloth of the band that runs around the neck and crosses the breast, [cross]: or else a round collar with a seam to the right shoulder;
    [hem]: a border below; [top]: False if armour hides the upper part
    """
    def seam(c, n):
        a = math.degrees(math.atan2(c.x, -(c.y - p.waist.y)))
        line = -8 - 46 * smoothly(p.neck.z - 0.05, p.waist.z + 0.10, c.z)
        return -0.003 * bell(a - line, 2.0) if cross else 0.0
    if top:
        p.bodice(look, bottom=-0.04, off=off, smooth=12, detail=seam, team=team, sleeve=0.085, neck=neck, triangles=760, name='robe', falls=None if stiff_top else dict(pins=lambda c: 1.0 if c.z > p.neck.z - 0.05 or c.z < p.waist.z + 0.0 else 0, slack=0.03 + loose, frames=18), made_of=made_of)
    if long: p.tails(look, long=long, top=-0.014, flare=flare, folds=folds, deep=0.045, team=team, few=few, stiff=stiff, span=(-176, 176) if slit else (-180, 180), made_of=made_of, off=0.026 if outer else 0.010, gap=0.021 if outer else 0.011, trim=[(0.90, 1.0, hem, hem_team)] if hem else None)
    if sleeve: p.sleeves(look, to=sleeve, ease=ease, slack=0.12 if top else 0.05, team=team, gathered=gathered, made_of=made_of, near=off + 0.006 if top else 0.006, start=0.062)
    if collar and top: collar_band(p, collar, team=collar_team) if cross else round_collar(p, collar, collar_team)


def collar_band(p, look, wide=0.036, team=1.0, end=(-64, 0.07), both=True):
    """The band around the neck: the left side goes over the right one, down to his right hip"""
    at = chest(p)
    def path(k, stop):
        """From the nape over shoulder [k] to the other side of the breast"""
        out = []
        for i in range(9):
            a = math.radians(180 - i * 15)
            c = p.neck + Vector((k * math.sin(a) * 0.070, -math.cos(a) * 0.072 + 0.010, 0.030 - 0.034 * (1 - math.cos(a)) * 0.0 - 0.016 * i / 8))
            out.append((c, Vector((k * math.sin(a), -math.cos(a), 0.45)).normalized()))
        for i in range(1, 12):
            t = i / 11
            a = k * (44 - (44 + abs(stop[0])) * t ** 0.9) if k > 0 else k * (44 - (44 + stop[0]) * t)
            z = p.neck.z + 0.010 - (p.neck.z + 0.010 - (p.waist.z + stop[1] if stop[1] > 0 else p.neck.z + stop[1])) * t
            out.append(at(a, z, 0.003))
        return out
    for k, stop in ((-1, (1, -0.155)), (1, end)) if both else ((1, end),):
        line = path(k, stop)
        q, outs = lying(p, [e[0] for e in line], [e[1] for e in line], wide, off=0.003 if k < 0 else 0.005, rounds=2)
        band = craft.strap(q, outs, wide, 0.005, 'collar band', look)
        p.put('cloth', band)
        p.simple([band], 60, 'wool', p._collar_weights, team=team, reach=0.014)


def round_collar(p, look, team=1.0):
    p.collar(look, high=0.020, off=0.006, flare=0.003, team=team, front=0.006)
    at = chest(p)
    line = [at(-4 - 9 * i, p.neck.z - 0.020 - 0.006 * i - 0.0006 * i * i, 0.003) for i in range(7)]
    band = craft.strap([e[0] for e in line], [e[1] for e in line], 0.016, 0.003, 'seam', look)
    p.put('cloth', band)
    p.parts_of_last(band)


def sash(p, look, team=1.0, wide=0.060, ends=0.34, side=10, made_of='silk', z=0.0, off=0.010):
    """Wound around the waist, tied in front, its two ends hanging"""
    lie = p.trunk(top=p.waist.z + 0.10, bottom=p.waist.z - 0.10, seat=True, bridge=40)
    t, half = lie.height(p.waist.z + z), wide / 2 / lie.long
    p.sheet_on(lie, 'sash', look, high=t - half, low=t + half, off=off, form=lambda a, tt, v: 0.006 * math.sin(math.pi * v), fine=lambda a, tt, v: 0.0022 * math.sin(v * 14 + 2 * math.sin(math.radians(a * 2))), columns=72, rows=12, few=(16, 1), thick=0.004, made_of=made_of, on='hips', team=team, kind='belt')
    p.worn.append(p.parts['belt'][-1])
    if not ends: return
    knot, out = lie.at(side, t, off + 0.012), lie.out(side, t)
    across = out.cross(Vector((0, 0, 1))).normalized()
    lump = craft.lumps(craft.rope([knot + across * 0.022, knot + out * 0.006, knot - across * 0.022], [0.010, 0.019, 0.010], 'knot', look, sides=2), 0.008, 0.02, p.seed)
    tails_ = []
    for k in (-1, 1):
        tail = grid(lambda u, v, k=k: knot + Vector((0, 0, -0.008 - (ends + 0.03 * k) * v)) + across * (k * 0.020 + 0.010 * k * v + (u - 0.5) * (0.022 + 0.030 * min(1, v * 2))) + out * (0.006 + 0.016 * v + 0.006 * math.sin(u * 8 + k + v * 3) * min(1, v * 2)), 8, 16, 'end', look)
        p._thicken(tail, 0.003, 0)
        tails_.append(tail)
    p.put('belt', lump, *tails_)
    p.simple([lump, *tails_], 110, made_of, p.hang(), team=team, reach=0.012)


def studs_on(p, thing, nail, across=0.050, down=0.050, size=(0.0060, 0.0045), low=None, high=None, limb=None, skip=None, stagger=True):
    """Rivets with round heads in rows on a garment: the plates are inside"""
    tree = craft.tree_of(thing)
    spots = []
    if limb:
        lie, t0, t1 = limb
        rows = max(2, round((t1 - t0) * lie.long / down))
        for j in range(rows + 1):
            t = t0 + (t1 - t0) * j / rows
            n = max(5, round(2 * math.pi * (lie.reach(0, t) + 0.01) / across))
            for i in range(n):
                a = 360 * (i + 0.5 * (j % 2) * stagger) / n
                c, out = lie.middle(t), lie.out(a, t)
                hit = tree.ray_cast(c + out * 0.25, -out, 0.24)[0]
                if hit: spots.append((hit, out))
    else:
        box = [v.co for v in thing.data.vertices]
        z = (high if high is not None else max(v.z for v in box) - 0.03)
        low = low if low is not None else min(v.z for v in box) + 0.02
        j = 0
        while z > low:
            c = Vector((0, p.waist.y * 0.5, z))
            n = round(2 * math.pi * 0.17 / across)
            for i in range(n):
                a = -180 + 360 * (i + 0.5 * (j % 2) * stagger) / n
                out = Vector((sin(a), -cos(a), 0))
                if skip and skip(a, z): continue
                hit, normal = tree.ray_cast(c + out * 0.6, -out, 0.58)[:2]
                if hit: spots.append((hit, out if normal is None else (normal if normal.dot(out) > 0 else -normal)))
            z -= down
            j += 1
    heads = A.many(A.dome(*size, 'stud', nail, 6), spots, 'studs')
    p.put('armour', heads)
    return heads


def studded_coat(p, look, nail, long=0.44, team=0.5, sleeve=1.30, edge=None, edge_team=1.0, collar=True, across=0.052, button=None, off=0.020, flare=0.26):
    """A coat of cloth with iron plates riveted inside: China's dingjia, Korea's dujeonggap. Opens down the front, its skirt slit before and behind"""
    def front(c, n): return -0.0035 * bell(math.degrees(math.atan2(c.x, -(c.y - p.waist.y))), 2.0)
    body = p.bodice(look, bottom=-0.04, off=off, smooth=16, detail=front, team=team, sleeve=0.24 if sleeve else 0.085, neck=-0.004, triangles=780, name='studded coat', lid=True, thick=0.006)
    heads = studs_on(p, body, nail, across, high=p.neck.z - 0.055, low=p.waist.z + 0.03)
    p.bake_with(body, heads)
    if sleeve:
        p.fitted_sleeves(look, to=sleeve, off=0.024, team=team, made_of='wool', thick=0.006)
        for s, thing in zip('RL', p.parts['cloth'][-2:]):
            lie = p.whole_limb('arm', s, bridge=30, smooth=14)
            heads = studs_on(p, thing, nail, across, across, limb=(lie, 0.10, (sleeve - 1) * 0.5 + 0.42 if sleeve > 1 else sleeve * 0.5))
            p.bake_with(thing, heads)
    skirt = p.tails(look, long=long, top=-0.012, flare=flare, folds=5, deep=0.018, team=team, few=(20, 4), span=(-177, 177), stiff=24, thick=0.007, off=off - 0.008, trim=[(0.90, 1.0, edge, edge_team)] if edge else None)
    heads = studs_on(p, skirt, nail, across * 1.1, across, high=p.waist.z - 0.055, low=p.waist.z - long + 0.055)
    p.bake_with(skirt, heads)
    if collar: p.collar(look, high=0.034, off=0.012, flare=0.006, team=team, thick=0.006)


# --- On the head

def brim_hat(p, iron, edge=None, brim=0.072, droop=0.026, **how):
    """A bowl of iron with a flat brim that droops a little: the relief of Pengshan; or with a small one, lacquered red, as the spearmen of the Departure Herald wear it"""
    return p.helmet('brimmed hat', iron, high=0.022, pad=0.016, drop=droop, shift=(0, 0.006, 0.012), flare=lambda a, s: brim * s ** 0.7, fine=lambda a, v: 0.0035 * bell(v - 0.585, 0.02), top=0.92, bowl=0.60, few=(18, 9), rolled='bottom', roll=0.0042, rivets=[(a, 0.56) for a in range(-172, 181, 20)], roll_look=edge, **how)


def spired_helmet(p, iron, trim, plume=None, plume_team=0.5, peak=True, segments=8, tall=0.030, feather=None, feather_team=0.5):
    """A bowl of segments under ribs, a brow band with a small peak, a spike with a tassel on top"""
    at = p.helmet('helmet', iron, high=0.030, pad=0.016, drop=0.024, shift=(0, 0.004, 0.008), flare=lambda a, s: 0.004 * s, fine=lambda a, v: 0.0045 * sum(bell((a + 180) % (360 / segments) - x, 3.0) for x in (0, 360 / segments)) * (v < 0.58), top=0.90, peak=tall, bowl=0.60, few=(16, 8), rolled='bottom', roll=0.0035)
    things = []
    ring = lambda v, m: [at(a, v, m) for a in range(-180, 180, 8)]
    things.append(craft.strap(ring(0.62, 0.003), [Vector((sin(a), -cos(a), 0)) for a in range(-180, 180, 8)], 0.034, 0.004, 'brow band', trim, closed=True))
    if peak:
        def visor(u, v): return at(-62 + 124 * u, 0.64, 0.004 + 0.040 * v * cos(-62 + 124 * u) ** 0.7) + Vector((0, 0, -0.012 * v))
        brim = grid(visor, 24, 6, 'peak', iron)
        p._thicken(brim, 0.003)
        things.append(brim)
        p.piece(lambda: grid(visor, 6, 1, 'low peak'), [brim], 'steel', 'head', reach=0.008, small=0.6)
        p.piece(lambda: A.lining(A.flipped(grid(visor, 4, 1, 'low peak below'))), [brim], 'steel', 'head', reach=0.008, far=False, small=0.4)
    top = at(0, 0.0)
    spike = craft.move(craft.lathe([(0.0, 0.085), (0.004, 0.080), (0.0055, 0.040), (0.0140, 0.030), (0.0150, 0.020), (0.0080, 0.012), (0.0170, 0.0), (0.0, -0.006)], 'spike', trim, 16), at=top)
    p.put('helmet', *things, spike)
    p.tall_of_helmet().extend(things[:1])
    p.simple([spike], 44, 'brass', 'head', reach=0.008, far=False)
    if plume: tassel(p, plume, top + Vector((0, 0, 0.036)), team=plume_team)
    if feather:
        from kit_europe import feathers
        feathers(p, feather, top + Vector((0, 0.0, 0.07)), (0.0, 0.25, 0.97), team=feather_team, count=2, long=0.16, bend=0.35)
    return at


def tassel(p, look, top, team=0.5, long=0.085, wide=0.042, count=60):
    """Dyed hair or silk that falls over the crown of a helmet or hat"""
    threads = []
    for i in range(count):
        a = i * 2.39996
        r = wide * math.sqrt((i + 0.5) / count)
        out = Vector((math.cos(a), math.sin(a), 0))
        drop = long * (0.82 + 0.18 * math.sin(i * 1.7))
        threads.append(craft.rope([top + out * r * 0.18, top + out * r * 0.75 + Vector((0, 0, -drop * 0.25)), top + out * r * 1.05 + Vector((0, 0, -drop * 0.65)), top + out * r * 1.10 + Vector((0, 0, -drop))], [0.0030, 0.0040, 0.0038, 0.0016], 'thread', look, sides=0))
    p.put('hat', *threads)
    def low():
        rings = ((0.006, 0.006), (wide * 0.80, -long * 0.25), (wide * 1.12, -long * 0.65), (wide * 1.16, -long * 0.95))
        return grid(lambda u, v: top + Vector((math.sin(2 * math.pi * u) * rings[round(v * 3)][0], -math.cos(2 * math.pi * u) * rings[round(v * 3)][0], rings[round(v * 3)][1])), 9, 3, 'low tassel', None, True)
    p.piece(low, threads, 'silk', 'head', team=team, reach=0.020)


def felt_hat(p, look, brim=0.115, crown=0.050, band=None, plume=None, plume_team=0.5, cord=None, flat=0.95):
    """A round crown on a wide flat brim, a tassel on its top, a string under the chin"""
    import kit_shot
    at = kit_shot.hat(p, look, crown=crown, brim=brim, flat=flat, ribbon=band, droop=0.012, shift=(0, 0.006, 0.014))
    if plume: tassel_on(p, plume, at, plume_team)
    if cord:
        c = p.skull()[0]
        strings = [craft.rope([at(k * 88, 0.60, 0.0), p.head + Vector((k * 0.074, -0.020, 0.020)), p.at('jaw') + Vector((k * 0.022, -0.085, -0.045))], 0.0024, 'chin cord', cord, sides=0) for k in (-1, 1)]
        p.put('hat', *strings)
        p.simple(strings, 24, 'linen', 'head', reach=0.005, far=False)
    return at


def head_cloth(p, look, team=1.0, ends=True):
    """Of stiffened gauze, tied behind: a close front, a high soft back part, two short ends"""
    c, wide, long_, crown = p.skull()
    base = c + Vector((0, 0.004, -0.010))
    def place(u, v, more=0.0):
        a = 2 * math.pi * u - math.pi
        x, y = math.sin(a), -math.cos(a)
        back = smoothly(-0.1, 0.9, y)
        high = crown + 0.022 + 0.045 * back
        phi = (1 - v) * math.pi / 2 if v > 0 else math.pi / 2
        r = math.cos(math.pi / 2 * v ** 1.0) ** 0.62 if v < 1 else 0.0
        fold = 0.004 * math.sin(a * 5 + 2) * math.sin(math.pi * v)
        return base + Vector((x * ((wide + 0.010) * r + more + fold), y * ((long_ + 0.012) * r + more + fold) + 0.020 * v * back, high * math.sin(math.pi / 2 * v) ** 0.9 if v > 0 else 0.0))
    body = A.flipped(grid(place, 44, 22, 'head cloth', look, True))
    craft.modify(body, 'WELD', merge_threshold=0.0008)
    craft.settle(body)
    things = [body]
    ring = [place(i / 40, 0.09, 0.003) for i in range(40)]
    things.append(craft.strap(ring, [Vector(((q - base).x, (q - base).y, 0)).normalized() for q in ring], 0.020, 0.003, 'tie', look, closed=True))
    p.put('hat', *things)
    def low():
        out = A.flipped(grid(lambda u, v: place(u, v, 0.003), 12, 5, 'low cloth', None, True))
        craft.modify(out, 'WELD', merge_threshold=0.006)
        return craft.settle(out)
    p.piece(low, things, 'silk', 'head', team=team, reach=0.014)
    if ends:
        knot = place(0.0, 0.10, 0.008)
        tails_ = [craft.strap([knot + Vector((k * (0.008 + 0.030 * i / 5), 0.004 + 0.018 * i / 5, 0.006 - 0.060 * (i / 5) ** 1.5)) for i in range(6)], [Vector((0, 1, 0.2))] * 6, 0.022, 0.0025, 'end', look) for k in (-1, 1)]
        lump = craft.lumps(craft.rope([knot + Vector((-0.016, 0, 0)), knot + Vector((0, 0.006, 0)), knot + Vector((0.016, 0, 0))], [0.007, 0.011, 0.007], 'knot', look, sides=1), 0.004, 0.02, p.seed)
        p.put('hat', lump, *tails_)
        p.simple([lump, *tails_], 46, 'silk', 'head', team=team, reach=0.008, far=False)


# --- Below

def cloth_boots(p, look=None, high=0.24, sole=True):
    """Black cloth on a thick sole of pressed paper and white cotton, its toe turned up a little"""
    white = S.cloth('white sole', (0.55, 0.52, 0.46))
    p.footwear(look or S.cloth('black cloth', (0.035, 0.033, 0.035), rough=0.8), high=high, toe=0.010, sole=0.018, sole_look=white if sole else None, point=0.35, flare=0.014, slouch=0.003, shaft=0.008)


def leg_cloths(p, look, cord=None, turns=9, top=0.07): p.legwraps(look, top=top, turns=turns, cord=cord, bottom=-0.01)


def straw_shoes(p): p.footwear(M.wood('straw', (0.42, 0.33, 0.18), 0.85, stretch=(30, 30, 2)), high=0.0, toe=0.004, sole=0.008, shaft=0.002, off=0.003)


def banded_arms(p, look, edge=None, top=0.16, end=0.97, rows=15, team=1.0):
    """Ming arm guards: strips of iron or hide riveted to leathers, each over the one below, from shoulder to wrist"""
    for s, k in (('R', -1), ('L', 1)):
        lie = p.whole_limb('arm', s, front=(k, -0.2, 0.1), bridge=40, smooth=16)
        saw = lambda a, t, v: 0.0045 * (1 - (v * rows) % 1.0) + 0.0015
        p.sheet_on(lie, 'arm strips', look, high=top, low=end, span=(-128, 128), off=0.010, fine=saw, columns=36, rows=rows * 6, few=(7, 8), thick=0.002, made_of='steel', on=lambda q, w: w, team=team, layer='arm' + s, rolled='left right' if edge else '', roll_look=edge, roll=0.004)


def breast_plates(p, steel, hide, brass=None):
    """Two plates on a red leather, over the breast and below it, hung from the shoulders: worn over cloth"""
    lie = p.trunk(bridge=50, smooth=18)
    Z = lie.height
    base = lambda a: 0.0
    up, low = Z(p.neck.z - 0.080), Z(p.waist.z + 0.055)
    mid = Z(p.neck.z - 0.245)
    span = lambda v: (-60 + 14 * smoothly(0.25, 0.0, v), 60 - 14 * smoothly(0.25, 0.0, v))
    plates = []
    for a, e, wide in ((up + 0.055, mid, 50), (mid + 0.075, low - 0.045, 48)):
        swell = lambda x, t, a=a, e=e: 0.010 * math.sin(math.pi * min(1, max(0, (t - a) / (e - a)))) * cos(x) - (0.006 * bell(x, 7) if e == mid else 0)
        t = grid(lambda u, v, a=a, e=e, wide=wide, swell=swell: lie.at(-wide + 2 * wide * u, a + (e - a) * v, 0.018 + swell(-wide + 2 * wide * u, a + (e - a) * v)), 40, 18, 'breast plate', steel)
        plates.append(p._thicken(t, 0.0025))
        rim = edge_loop(t, 40, 18)
        plates.append(craft.rope(rim, 0.0034, 'plate rim', brass or steel, closed=True, sides=1))
    p.sheet_on(lie, 'breast leather', hide, high=lambda a: up + 0.030 * bell(a, 26), low=low, span=span, off=0.012, columns=48, rows=24, few=(10, 5), thick=0.004, made_of='steel', on='torso', layer='trunk', extra=plates, rolled='all', roll=0.004, reach=0.022, lift=0.006)
    from kit_line import over_shoulder
    for k in (-1, 1):
        at = chest(p)
        path = [at(k * 34, p.neck.z - 0.078 + 0.020 * i, 0.005) for i in range(3)] + over_shoulder(p, k, (34, -60), back=(0.62, 0.40), steps=8) + [at(180 - k * (26 - 60 * i / 7), p.neck.z - 0.08 - 0.045 * i, 0.004) for i in range(8)]
        q, outs = lying(p, [e[0] for e in path], [e[1] for e in path], 0.032)
        band = craft.strap(q, outs, 0.032, 0.005, 'breast strap', hide)
        p.put('armour', band)
        p.simple([band], 60, 'leather', 'torso', reach=0.012)


def edge_loop(sheet, columns, rows):
    return [q for q in A.edge_of(sheet, columns, rows, False, 'all')[0]]


def head_band(p, look, team=1.0, ends=0.16):
    """A band of white cloth around a cap, its ends hanging behind"""
    c, wide, long_, crown = p.skull()
    base = c + Vector((0, 0.004, 0.010))
    ring = [base + Vector((math.sin(a) * (wide + 0.017), -math.cos(a) * (long_ + 0.018), 0.004 * math.cos(a))) for a in [2 * math.pi * i / 40 for i in range(40)]]
    band = craft.strap(ring, [Vector(((q - base).x, (q - base).y, 0)).normalized() for q in ring], 0.036, 0.003, 'head band', look, closed=True)
    knot = base + Vector((0, long_ + 0.022, 0))
    tails_ = [craft.strap([knot + Vector((k * (0.006 + 0.022 * i / 6), 0.006 + 0.020 * i / 6, -ends * i / 6)) for i in range(7)], [Vector((0, 1, 0.1))] * 7, 0.026, 0.0025, 'end', look) for k in (-1, 1)]
    p.put('hat', band, *tails_)
    p.piece(lambda: grid(lambda u, v: base + Vector((math.sin(2 * math.pi * u) * (wide + 0.022), -math.cos(2 * math.pi * u) * (long_ + 0.023), 0.019 - 0.038 * v)), 14, 1, 'low band', None, True), [band], 'linen', 'head', team=team, reach=0.010, small=0.8)
    p.simple(tails_, 40, 'linen', lambda q, w: {'head': 0.6, 'hair': 0.4} if q.z < knot.z - 0.04 else {'head': 1.0}, team=team, reach=0.008)


def cheek_cloth(p, look, nail=None, team=0.5, edge=None, open_=36, reach=0.05):
    """Flaps of studded cloth that hang from a helmet over ears and nape"""
    lie = Around(p.under_head(), p.neck + Vector((0, 0.0, 0.170)), p.neck + Vector((0, 0.012, -0.045)), reach=0.26, rows=20, bridge=70, smooth=24)
    Z = lie.height
    on = lambda q, w: {'head': max(0.1, smoothly(p.neck.z - 0.01, p.neck.z + 0.10, q.z)), 'torso': 1.0 - smoothly(p.neck.z - 0.01, p.neck.z + 0.10, q.z) + 1e-3}
    c = p.skull()[0].z
    spots = []
    form = lambda a, t, v: 0.006 + 0.026 * v ** 1.6 * (0.5 + 0.5 * abs(sin(a)))
    high, low = Z(c - 0.012), lambda a: Z(p.neck.z + 0.020 - reach * bell((a % 360) - 180, 60))
    rivets = [(a, high + (A.value(low, a) - high) * v) for v in (0.30, 0.62, 0.90) for a in range(open_ + 10, 360 - open_ - 5, 22)] if nail else None
    p.sheet_on(lie, 'neck cloth', look, high=high, low=low, span=(open_, 360 - open_), off=0.008, form=form, columns=54, rows=18, few=(12, 2), made_of='wool', thick=0.005, on=on, kind='mail', team=team, rivets=rivets, rivet_look=nail, rolled='bottom left right', roll_look=edge, roll=0.0035)


def belly_cloth(p, look, edge=None, team=1.0, edge_team=1.0, deep=0.15):
    """Felt or silk around hips and belly under the belt, with two round lobes at the sides"""
    lie = p.trunk(top=p.waist.z + 0.14, bottom=p.waist.z - 0.24, seat=True, bridge=60, smooth=18)
    Z = lie.height
    low = lambda a: Z(p.waist.z - 0.035 - deep * bell(abs(a) - 78, 46))
    p.sheet_on(lie, 'belly cloth', look, high=lambda a: Z(p.waist.z + 0.055 + 0.02 * bell(abs(a) - 90, 50)), low=low, off=0.020, form=lambda a, t, v: 0.030 * max(0, v - 0.4), columns=72, rows=16, few=(18, 2), thick=0.006, made_of='silk', on=p.hang(), team=team, kind='belt', rolled='bottom top', roll_look=edge, roll=0.006)


def ear_wings(p, at, metal):
    """Beaten metal at the ears of an officer's helmet: three feathers fanned out and back"""
    things = []
    for k in (-1, 1):
        root = at(k * 88, 0.66, 0.006)
        for j, (lift, long) in enumerate(((68, 0.135), (42, 0.115), (16, 0.090))):
            up = Vector((k * 0.30, cos(lift), sin(lift))).normalized()
            side = up.cross(Vector((k, 0, 0))).normalized()
            vane = grid(lambda u, v: root + up * long * v + side * (u - 0.5) * 0.036 * math.sin(math.pi * min(1, 0.18 + 0.80 * v)) ** 0.7 + Vector((k * (0.010 * math.sin(math.pi * v) + 0.003 * j), 0, 0)), 8, 14, 'wing', metal)
            things.append(p._thicken(vane, 0.0025, 0))
    p.put('helmet', *things)
    p.simple(things, 120, 'brass', 'head', reach=0.008, far=False)


def helmet_on_back(p, iron, trim, plume=None):
    """Hung by its cords behind the neck"""
    at = chest(p)
    q, out = at(180, p.neck.z - 0.10, 0.075)
    m = Matrix.Translation(q) @ out.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(math.radians(-22), 4, 'X')
    bowl = craft.lathe([(0.0, 0.150), (0.022, 0.148), (0.055, 0.135), (0.082, 0.112), (0.100, 0.080), (0.110, 0.040), (0.112, 0.0), (0.118, -0.004), (0.110, -0.006), (0.104, 0.002), (0.0, 0.010)], 'bowl', iron, 32)
    knob_ = craft.lathe([(0.0, 0.205), (0.010, 0.200), (0.020, 0.180), (0.010, 0.160), (0.014, 0.148), (0.0, 0.146)], 'knob', trim, 14)
    band = craft.lathe([(0.1135, 0.030), (0.1155, 0.028), (0.1160, 0.006), (0.1135, 0.004)], 'band', trim, 32)
    for t in (bowl, knob_, band): t.data.transform(Matrix.Translation((0, 0, -0.06)) @ Matrix.Identity(4))
    for t in (bowl, knob_, band): t.data.transform(m)
    p.put('pack', bowl, knob_, band)
    def low():
        t = craft.lathe([(0.0, 0.150), (0.060, 0.135), (0.104, 0.080), (0.118, -0.004), (0.0, 0.004)], 'low bowl', None, 12)
        t.data.transform(m @ Matrix.Translation((0, 0, -0.06)))
        return t
    p.piece(low, [bowl, band], 'steel', 'torso', reach=0.014)
    cords = []
    for k in (-1, 1):
        cords.append(craft.rope([q + Vector((k * 0.10, -0.02, 0.05)), p.neck + Vector((k * 0.080, 0.03, 0.020)), p.neck + Vector((k * 0.050, -0.065, -0.010)), p.neck + Vector((0, -0.100, -0.050))], 0.0045, 'cord', S.cloth('cord', (0.34, 0.055, 0.035)), sides=1))
    p.put('pack', *cords)
    p.simple(cords, 40, 'linen', 'torso', reach=0.008, far=False)


def powder_tubes(p, wood, hide, count=12, shoulder='L'):
    """Bamboo measures of powder on a belt over the shoulder"""
    import kit_shot
    kit_shot.bandolier(p, hide, wood, shoulder=shoulder, count=count, wide=0.030)


def horse_plume(p, look, top, team=0.5, rise=0.055, long=0.20, count=70):
    """Dyed horsehair in a tube: it stands up a little and falls backwards"""
    hairs = []
    for i in range(count):
        a = i * 2.39996
        r = math.sqrt((i + 0.5) / count)
        out = Vector((math.cos(a) * r, math.sin(a) * r, 0))
        l = long * (0.78 + 0.22 * math.sin(i * 1.7))
        pts = [top + out * 0.006]
        for t in (0.25, 0.5, 0.75, 1.0):
            pts.append(top + Vector((out.x * (0.016 + 0.030 * t), out.y * (0.014 + 0.020 * t) + 0.010 + 0.085 * t ** 1.3, rise * math.sin(math.pi * min(1, t * 1.25)) * (1.0 + 0.3 * r) - l * max(0, t - 0.28) ** 1.25)))
        hairs.append(craft.rope(pts, [0.0026, 0.0034, 0.0034, 0.0030, 0.0012], 'plume hair', look, sides=0))
    p.put('helmet', *hairs)
    def low():
        b = []
        rings = [(0.0, 0.010, 0.0, 0.010), (0.25, 0.030, 0.026, 0.024), (0.5, 0.040, 0.032, 0.030), (0.75, 0.046, 0.034, 0.032), (1.0, 0.040, 0.026, 0.020)]
        def place(u, v):
            t, wide, _, deep = rings[round(v * 4)]
            a = 2 * math.pi * u
            c = top + Vector((0, 0.010 * (t > 0) + 0.085 * t ** 1.3, rise * math.sin(math.pi * min(1, t * 1.25)) * 1.1 - long * 0.9 * max(0, t - 0.28) ** 1.25))
            return c + Vector((math.sin(a) * wide, -math.cos(a) * deep * 0.6, math.cos(a) * deep * 0.7))
        return grid(place, 7, 4, 'low plume', None, True)
    p.piece(low, hairs, 'silk', lambda q, w: {'head': 1.0} if q.y < top.y + 0.045 else {'head': 0.55, 'hair': 0.45}, team=team, reach=0.022)


def tassel_on(p, look, at, team=0.5, reach=0.40, count=72):
    """Dyed hair tied at the crown of a hat and lying on it. [at]: place(angle, v, further out) of the hat"""
    threads = []
    for i in range(count):
        a = i * 137.508
        end = reach * (0.75 + 0.25 * math.sin(i * 2.3))
        pts = [at(a, 0.012, 0.014)] + [at(a + 6 * math.sin(i + 3 * t), end * t, 0.010 + 0.006 * math.sin(i * 1.3) * t) for t in (0.3, 0.6, 1.0)]
        threads.append(craft.rope(pts, [0.0036, 0.0042, 0.0040, 0.0014], 'thread', look, sides=0))
    knot_ = craft.move(craft.lathe([(0.0, 0.016), (0.010, 0.012), (0.012, 0.004), (0.006, -0.004), (0.0, -0.004)], 'knot', look, 12), at=at(0, 0.0, 0.010))
    p.put('hat', *threads, knot_)
    p.piece(lambda: craft_weld(grid(lambda u, v: at(-180 + 360 * u, max(0.004, reach * 0.95 * v), 0.017 - 0.006 * v), 12, 3, 'low tassel', None, True)), [*threads, knot_], 'silk', 'head', team=team, reach=0.020)


def craft_weld(thing, near=0.004):
    craft.modify(thing, 'WELD', merge_threshold=near)
    return craft.settle(thing)
