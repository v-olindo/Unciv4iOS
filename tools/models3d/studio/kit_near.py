"""
Dress and armour of soldiers of Egypt, Syria, Persia and the Ottoman lands between 1180 and 1650: turbans, quilted caps, helmets with mail, coats with crossed fronts, quilted coats with mail inside, sashes, wide trousers,
bound legs, soft boots, standing and round shields. Each piece after miniatures, metalwork and armour that survives: docs/ios-port/units/refs/. Used by the Near Eastern versions of the later foot units.
"""
import math
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import armoury as A
import craft
import kit_east
import materials as M
import stuffs as S
from armoury import Around, edge_of, grid
from kit_europe import bell, cos, sin
from kit_line import chest, lying
from wardrobe import smoothly


# --- On the head

def cap(p, look, high=0.075, point=0.5, team=1.0, seams=8, ridge=0.004, pad=0.011):
    """A cap of quilted wedges, round or drawn up to a blunt point"""
    c, wide, long_, crown = p.skull()
    base = c + Vector((0, 0.004, -0.004))
    tall = crown + high
    def place(u, v, more=0.0, fine=True):
        a = 2 * math.pi * u - math.pi
        x, y = math.sin(a), -math.cos(a)
        r = (1 - v ** (2.6 - 1.4 * point)) ** (0.62 + 0.3 * point) if v < 1 else 0.0
        sew = -ridge * bell(((math.degrees(a) + 180) % (360 / seams)) - 180 / seams, 3.5) if fine and seams else 0.0
        return base + Vector((x * ((wide + pad) * r + more + sew), y * ((long_ + pad) * r + more + sew), tall * v))
    body = A.flipped(grid(place, 64, 26, 'cap', look, True))
    craft.modify(body, 'WELD', merge_threshold=0.0008)
    craft.settle(body)
    p.put('hat', body)
    def low():
        out = A.flipped(grid(lambda u, v: place(u, v, 0.003, False), 12, 5, 'low cap', None, True))
        craft.modify(out, 'WELD', merge_threshold=0.006)
        return craft.settle(out)
    p.piece(low, [body], 'wool', 'head', team=team, reach=0.012)
    return place


def turban(p, look, team=1.0, turns=7, fat=0.040, high=0.085, tail=0.22, tail_team=None, low=0.0, lean=0.12, tight=1.0):
    """Many turns of thin cloth, each crossing the one before, in front and behind; its end hangs on the back. [fat]: how far it stands off the head, [high]: of the roll"""
    c, wide, long_, crown = p.skull()
    base = c + Vector((0, 0.004, 0.004 + low))
    def body(a, v, more=0.0):
        """The roll as a whole: v from its lower to its upper edge"""
        out = fat * math.sin(math.pi * (0.10 + 0.86 * v)) ** 0.75 * (1 + 0.10 * math.cos(a * 2)) + more
        return base + Vector((math.sin(a) * (wide + 0.006 + out), -math.cos(a) * (long_ + 0.006 + out), high * v + 0.010 * math.cos(a) * (1 if lean else 0)))
    coils = []
    for i in range(turns):
        mid = (i + 0.5) / turns
        phase, swing = i * 2.3, lean * (1 if i % 2 else -1)
        ring, outs = [], []
        for j in range(56):
            a = 2 * math.pi * j / 56
            v = min(0.97, max(0.03, mid + swing * math.cos(a + 0.3 * i) * (1.3 if i % 3 == 0 else 1.0)))
            q = body(a, v, 0.0012 * (i % 3))
            ring.append(q)
            outs.append((body(a, v, 0.02) - body(a, v)).normalized())
        wide_ = high / turns * 2.3
        n = len(ring)
        def place(u, v, ring=ring, outs=outs, wide_=wide_, i=i, n=n):
            x = u * n
            k, f = int(x) % n, x - int(x)
            q, o = ring[k].lerp(ring[(k + 1) % n], f), outs[k].lerp(outs[(k + 1) % n], f).normalized()
            along = (ring[(k + 1) % n] - ring[k]).normalized()
            side = o.cross(along)
            pleat = 0.0026 * math.sin(v * 21 + 2.2 * math.sin(u * 2 * math.pi * 2 + i)) + 0.0014 * math.sin(v * 47 + i)
            return q + side * wide_ * (v - 0.5) + o * (0.0085 * tight * math.sin(math.pi * v) + pleat * math.sin(math.pi * v) ** 0.5)
        coils.append(p._thicken(grid(place, 112, 12, 'turn', look, True), 0.0025, 1))
    core = A.flipped(grid(lambda u, v: body(2 * math.pi * u, min(1, v * 1.25), -0.002) if v < 0.8 else body(2 * math.pi * u, 1.0, -0.002).lerp(base + Vector((0, 0, high * 0.95)), (v - 0.8) * 2.5), 48, 20, 'turban core', look, True))
    coils.append(core)
    things = list(coils)
    if tail:
        q = body(math.pi * 0.94, 0.25)
        def end(u, v):
            z = -tail * v
            back = 0.010 + 0.020 * smoothly(0.0, 0.3, v) + 0.012 * v
            return q + Vector(((u - 0.5) * (0.035 + 0.045 * smoothly(0, 0.4, v)) - 0.02 * v, back + 0.005 * math.sin(u * 9 + v * 2), z))
        cloth = p._thicken(grid(end, 10, 16, 'turban end', look), 0.003, 0)
        things.append(cloth)
        p.simple([cloth], 30, 'linen', lambda q_, w: {'head': max(0.05, 1 - (q.z - q_.z) / tail * 0.9), 'hair': max(0.0, (q.z - q_.z) / tail * 0.9) + 1e-3}, team=team if tail_team is None else tail_team, reach=0.012)
    p.put('hat', *things)
    def low_turban():
        rows = (0.0, 0.10, 0.5, 0.90, 1.0)
        return A.flipped(grid(lambda u, v: body(2 * math.pi * u, rows[round(v * 4)], 0.0085 if 0 < v < 1 else -0.006), 14, 4, 'low turban', None, True))
    p.piece(low_turban, coils, 'linen', 'head', team=team, reach=0.022)
    return body


def mail_helmet(p, look, mail, tall=0.055, trim=None, nose=True, fluted=0, form='cone', high=0.022, pad=0.014, open_=34):
    """An iron bowl drawn up to a point, a brow band, a nasal, mail from ear to ear. [fluted]: so many ribs, as Ottoman ones have"""
    ribs = (lambda a, v: 0.0035 * abs(math.sin(math.radians(a * fluted / 2))) * smoothly(0.06, 0.2, v) * smoothly(0.52, 0.42, v)) if fluted else None
    at = p.helmet('helmet', look, high=high, pad=pad, drop=0.016, flare=lambda a, s: 0.002, peak=tall, top=0.86 if form == 'cone' else 1.0, fine=ribs, columns=max(72, fluted * 6), bowl=0.62, few=(16, 8), rolled='bottom', roll=0.0032)
    brass = trim or M.metal('brass', (0.62, 0.45, 0.20))
    things = [craft.strap([at(a, 0.66, 0.003) for a in range(-180, 180, 8)], [Vector((sin(a), -cos(a), 0)) for a in range(-180, 180, 8)], 0.026, 0.003, 'brow band', brass, closed=True)]
    top = at(0, 0.0)
    tip = craft.move(craft.lathe([(0.0, 0.052), (0.0028, 0.046), (0.0045, 0.022), (0.0100, 0.014), (0.0075, 0.006), (0.0150, -0.006), (0.0, -0.008)], 'finial', brass, 14), at=top)
    things.append(tip)
    p.tall_of_helmet().append(things[0])
    p.simple([tip], 30, 'brass', 'head', reach=0.008, far=False)
    if nose:
        q = at(0, 0.66, 0.004)
        bar = craft.strap([q + Vector((0, -0.003, 0.030)), q + Vector((0, -0.006, 0.0)), q + Vector((0, -0.012, -0.030)), q + Vector((0, -0.014, -0.056))], [Vector((0, -1, 0.15))] * 4, 0.014, 0.003, 'nasal', look)
        things.append(bar)
        p.simple([bar], 18, 'steel', 'head', reach=0.006, far=False)
    p.put('helmet', *things)
    if mail:
        lie = Around(p.under_head(), p.neck + Vector((0, 0.0, 0.170)), p.neck + Vector((0, 0.012, -0.045)), reach=0.26, rows=20, bridge=70, smooth=24)
        Z = lie.height
        on = lambda q, w: {'head': max(0.1, smoothly(p.neck.z - 0.01, p.neck.z + 0.10, q.z)), 'torso': 1.0 - smoothly(p.neck.z - 0.01, p.neck.z + 0.10, q.z) + 1e-3}
        brow = at(0, 1.0).z
        def high(a): return Z(brow - 0.004)
        p.sheet_on(lie, 'aventail', mail, high=high, low=lambda a: Z(p.neck.z - 0.030 - 0.02 * abs(sin(a))), span=(open_, 360 - open_), off=0.010, form=lambda a, t, v: -0.012 * (1 - smoothly(0.0, 0.25, v)) + 0.012 * v + (0.030 * v ** 2) * abs(sin(a)) ** 2, fine=lambda a, t, v: 0.005 * v * math.sin(math.radians(a * 9)), columns=54, rows=16, few=(12, 3), made_of='mail', thick=0.004, on=on, kind='mail')
    return at


# --- Coats

def quilted_coat(p, look, team=0.5, long=0.44, sleeve=1.05, wide=0.040, edge=None, edge_team=1.0, mail=None, frogs=None, collar=0.045, off=0.026, on_body=None):
    """The kazaghand: cloth or brocade outside, mail and padding within, quilted in vertical channels, a standing collar, closed with frogs; mail shows at the hem. [on_body]: the cloth of bodice and sleeves, if its figures have to be told their size"""
    body_cloth = on_body or look
    d = p.quilted(wide, 0.006)
    p.bodice(body_cloth, bottom=-0.045, off=off, smooth=16, detail=d, team=team, sleeve=0.25, made_of='silk', thick=0.007, name='quilted coat', triangles=800, lid=True)
    body = p.parts['cloth'][-1]
    if sleeve: p.fitted_sleeves(body_cloth, to=sleeve, off=0.032, detail=d, team=team, made_of='silk', thick=0.006)
    if collar: p.collar(look, high=collar, off=0.012, team=team, thick=0.009, made_of='silk', fine=lambda a, t, s: 0.003 * abs(math.sin(a * 0.12)), rolled='top' if edge else '', front=0.014)
    if frogs: globals()['frogs'](p, frogs, count=7, half=16, start=0.035, step=0.052)
    if long:
        if mail: p.tails(mail, long=long + 0.045, top=-0.014, flare=0.30, folds=8, deep=0.02, made_of='mail', few=(18, 2), stiff=6, span=(-176, 176), name='mail hem', small=0.6)
        skirt = p.tails(look, long=long, top=-0.006, flare=0.42, folds=9, deep=0.018, team=team, made_of='silk', few=(20, 4), span=(-174, 174), stiff=22, thick=0.008, off=0.018, trim=[(0.91, 1.0, edge, edge_team)] if edge else None)
    return body


def tiraz(p, look, letters=None, at_=0.42, team=1.0):
    """Bands with writing around both upper arms"""
    for s, k in (('R', -1), ('L', 1)):
        lie = p.limb('upperarm01', 'lowerarm01', s, front=(k, 0, 0), bridge=30, smooth=10)
        half = 0.030 / lie.long
        marks = []
        if letters:
            for i in range(16):
                a = -180 + 360 * i / 16
                h = (0.012, 0.018, 0.009, 0.016, 0.020)[i * 3 % 5]
                c, out = lie.at(a, at_, 0.0095), lie.out(a, at_)
                up = lie.up(at_)
                marks.append(craft.strap([c - up * 0.010, c - up * 0.010 + up * h], [out, out], 0.0042, 0.0015, 'letter', letters))
                marks.append(craft.strap([c - up * 0.010, lie.at(a + 16, at_, 0.0095) - up * 0.010], [out, lie.out(a + 16, at_)], 0.0040, 0.0015, 'letter', letters))
        p.sheet_on(lie, 'tiraz', look, high=at_ - half, low=at_ + half, off=0.006, columns=40, rows=6, few=(9, 1), thick=0.002, made_of='silk', on='arm' + s, team=team, extra=marks, kind='cloth', over=None)


def sirwal(p, look, team=1.0, full=0.050, end=0.10, slack=0.14, made_of='linen', under=0.50):
    """Wide trousers gathered above the ankle or into the bindings of the legs. [end]: above the ankle, [under]: how far down a coat covers them"""
    p.trousers(look, ease=(0.012, full), widen=(p.waist.z - under + 0.08, p.waist.z - under - 0.06), bottom=end, slack=slack, gathered=True, team=team, made_of=made_of, triangles=1000)


def bindings(p, look, high=0.34, turns=13, top=0.06): p.legwraps(look, top=top, turns=turns, bottom=-0.01)


def slippers(p, look, high=0.02, point=0.55, toe=0.030): p.footwear(look, high=high, shaft=0.004, toe=toe, point=point, sole=0.006)


def soft_boots(p, look, high=0.30, turned=None, toe=0.018): p.footwear(look, high=high, shaft=0.006, flare=0.012, slouch=0.007, toe=toe, point=0.45, sole=0.007, turned=turned)


def belt_of_plates(p, hide, metal, wide=0.030, count=16, down=0.0, off=0.012):
    """Round mounts on a strap, as officers and guards had"""
    lie = p.trunk(top=p.waist.z + 0.06, bottom=p.waist.z - 0.10, seat=True, bridge=40, smooth=10)
    t = lie.height(p.waist.z - down)
    spots = [(lie.at(360 * i / count, t, off + 0.005), lie.out(360 * i / count, t)) for i in range(count)]
    discs = A.many(A.dome(wide * 0.36, 0.005, 'mount', metal, 12), spots, 'mounts')
    p.girdle(hide, wide=wide, down=down, off=off)
    p.put('belt', discs)
    p.parts_of_last()
    for name in ('girdle',): p.bake_with(next(o for o in reversed(p.parts['belt']) if o.name.startswith(name)), discs)


# --- Shields

def standing_shield(p, face, high=1.05, wide=0.48, team=0.5, squares=None, lean=7, at=(0.0, 0.02), edge=None, out=0.050):
    """The januwiyya: tall, pointed above, flat below so that it stands on the ground; on his back while he shoots. [squares]: so many across and down, in both colours of the nation"""
    trunk = p.trunk(bridge=40)
    y = trunk.at(180, 0.45).y + out
    middle = Vector((at[0], y, p.waist.z + 0.20 + at[1]))
    turn = Matrix.Rotation(math.radians(-lean), 4, 'X')
    def place(u, v, out=0.0):
        k = 2 * u - 1
        arch = 0.16 * abs(k) ** 1.7 * (1 - v) ** 2
        x = -k * wide / 2 * (1 - 0.10 * (1 - v) ** 3)
        return middle + turn @ Vector((x, 0.045 * (1 - k * k) + out, high * (0.5 - v) - arch * high * 0.5))
    board = p._thicken(grid(place, 36, 44, 'standing shield', face), 0.009, -1)
    rim = craft.rope(edge_of(grid(place, 36, 44, 'edge'), 36, 44, False, 'all')[0], 0.0075, 'shield rim', edge or S.leather('rawhide', (0.34, 0.25, 0.15)), closed=True, sides=1)
    bpy.data.objects.remove(next(o for o in bpy.data.objects if o.name.startswith('edge')))
    things = [board, rim]
    back = A.flipped(grid(lambda u, v: place(u, v, -0.011), 24, 20, 'shield boards', M.wood('boards', (0.34, 0.23, 0.13), 0.7, stretch=(10, 10, 0.8))))
    p.put('shield', *things, back)
    p.piece(lambda: grid(lambda u, v: place(u, v, 0.004), *(squares or (8, 5)), 'low shield'), things, 'paint', 'torso', team=(lambda f: 0.0 if (f.index // squares[0] + f.index % squares[0]) % 2 else team) if squares else team, reach=0.018)
    p.piece(lambda: A.lining(A.flipped(grid(lambda u, v: place(u, v, -0.013), 5, 3, 'low shield back'))), [back, rim], 'wood', 'torso', reach=0.010, small=0.5)
    p.taut(S.leather('belt', (0.085, 0.045, 0.025)), 'R', wide=0.030)


def round_shield(p, look, boss, radius=0.27, team=0.5, where='back', angle=180, z=0.12, rings=None, cane=True, on='torso'):
    """The kalkan: cane coiled around and wrapped with silk, an iron boss; slung on the back or at the hip"""
    trunk = p.trunk(bridge=50, seat=where != 'back')
    q, out = chest(p)(angle, p.waist.z + z, 0.0)
    flat = Vector((out.x, out.y, 0)).normalized()
    c = q + flat * 0.060
    m = Matrix.Translation(c) @ flat.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(math.radians(-8 if where == 'back' else 0), 4, 'X')
    def place(u, v, more=0.0):
        a = 2 * math.pi * u
        r = radius * v
        h = 0.055 * (1 - v * v)
        rib = 0.0032 * abs(math.sin(v * radius / 0.0065 * math.pi / 2)) if cane else 0.0
        return m @ Vector((r * math.sin(a), r * math.cos(a), h + more + rib))
    disc = A.flipped(grid(lambda u, v: place(u, 0.004 + 0.996 * v), 64, 60, 'round shield', look, True))
    dome_ = craft.lathe([(0.0, 0.118), (0.020, 0.114), (0.050, 0.098), (0.072, 0.070), (0.080, 0.055), (0.098, 0.050), (0.0, 0.046)], 'boss', boss, 32)
    dome_.data.transform(m)
    rim = craft.rope([place(i / 48, 1.0) for i in range(48)], 0.0065, 'shield rim', S.leather('rim', (0.12, 0.05, 0.03)), closed=True, sides=1)
    things = [disc, dome_, rim]
    for v, strip in rings or (): things.append(craft.strap([place(i / 48, v, 0.004) for i in range(48)], [(place(i / 48, v, 0.03) - place(i / 48, v)).normalized() for i in range(48)], 0.024, 0.003, 'ring', strip, closed=True))
    back = A.lining(grid(lambda u, v: place(u, v, -0.010), 24, 8, 'shield back', S.cloth('shield lining', (0.30, 0.09, 0.06)), True))
    p.put('shield', *things, back)
    def low(more=0.004, sides=16, rows=(0.0, 0.28, 0.30, 0.65, 1.0)):
        hs = {0.0: 0.066, 0.28: 0.034}
        t = A.flipped(grid(lambda u, v: place(u, max(0.002, rows[round(v * 4)]), more + hs.get(rows[round(v * 4)], 0)), sides, 4, 'low shield', None, True))
        craft.modify(t, 'WELD', merge_threshold=0.003)
        return craft.settle(t)
    p.piece(low, things, 'silk', on, team=team, reach=0.016)
    p.piece(lambda: A.lining(grid(lambda u, v: place(u, max(0.01, v), -0.012), 10, 1, 'low shield back', None, True)), [back, rim], 'leather', on, reach=0.012, small=0.5)
    if where == 'back': p.taut(S.leather('belt', (0.085, 0.045, 0.025)), 'R', wide=0.026)


def mail_and_plates(p, mail, steel, trim=None, long=0.36, sleeve=1.05, columns=4, rows=7, disc=False, body_mail=None, disc_behind=True):
    """A shirt of mail in which columns of small oblong plates are linked before breast, belly and back; or a great [disc] there with smaller plates around it, as Ottoman horse and guards wore"""
    inner = body_mail or S.mail('mail on body', (0.40, 0.39, 0.38), scale=S.BODY)
    p.bodice(inner, bottom=-0.04, off=0.018, smooth=14, sleeve=0.22, made_of='mail', triangles=640, name='mail shirt', thick=0.005)
    p.fitted_sleeves(inner, to=sleeve, off=0.029, made_of='mail', thick=0.005)
    p.tails(mail, long=long, top=-0.012, flare=0.42, folds=6, deep=0.02, made_of='mail', few=(20, 3), stiff=9, span=(-176, 176), off=0.026, gap=0.022)
    lie = p.trunk(bridge=40, smooth=16)
    Z = lie.height
    brass = trim or M.metal('brass', (0.62, 0.45, 0.20))
    for middle, wide in ((0, 58), (180, 62)):
        round_ = disc and (middle == 0 or disc_behind)
        up, low = Z(p.neck.z - 0.075), Z(p.waist.z + 0.030)
        span = (middle - wide, middle + wide)
        def place(u, v, more=0.0, up=up, low=low, span=span): return lie.at(span[0] + (span[1] - span[0]) * u, up + (low - up) * v, 0.008 + more)
        things = [laced_plates(place, rows, columns, steel)]
        if round_:
            c = lie.at(middle, Z(p.neck.z - 0.235), 0.014)
            out = lie.out(middle, 0.5)
            shape = [(0.0, 0.020), (0.018, 0.019), (0.024, 0.014), (0.060, 0.012), (0.066, 0.015), (0.092, 0.007), (0.098, 0.009), (0.103, 0.004), (0.103, 0.0), (0.0, 0.0)]
            plate = craft.lathe(shape, 'great disc', steel, 48)
            for v in plate.data.vertices:  # rays around its boss
                r = math.hypot(v.co.x, v.co.y)
                if 0.026 < r < 0.060: v.co.z += 0.0035 * abs(math.sin(math.atan2(v.co.x, v.co.y) * 12))
            m = Matrix.Translation(c) @ out.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((1.40, 1.40, 1.15, 1.0))
            plate.data.transform(m)
            ring = craft.rope([m @ Vector((0.063 * math.sin(a), 0.063 * math.cos(a), 0.0155)) for a in [2 * math.pi * i / 32 for i in range(32)]], 0.0026, 'ring', brass, closed=True, sides=1)
            things += [plate, ring]
        p.put('armour', *things)
        low_columns = 6
        def coarse(place=place, disc=disc, middle=middle, n=low_columns):
            t = grid(lambda u, v: place(u, v, 0.004), n, 4, 'low plates')
            return t
        p.piece(coarse, things[:1], 'steel', 'torso', reach=0.014)
        if round_: p.piece(lambda m=m: _disc(m), things[1:], 'steel', 'torso', reach=0.012)


def laced_plates(place, rows, columns, steel):
    """Oblong plates side by side, each a little over the next one below"""
    return kit_east.laced(place, rows, columns, steel, None, 'mail plates', cover=1.10, wide=0.90, up=True, round_=0.10, thick=0.0020, bulge=0.0018)


def _disc(m):
    t = craft.lathe([(0.0, 0.021), (0.026, 0.015), (0.066, 0.015), (0.104, 0.006)], 'low disc', None, 12)
    t.data.transform(m)
    return t


def kaftan(p, look, short_sleeves=None, long=0.56, team=0.5, front=None, front_team=0.0, buttons=None, button_team=1.0, **how):
    """Opens down the front; [front]: the lining that shows at its edges, [short_sleeves]: cloth of an outer coat with sleeves to the elbow over this one"""
    kit_east.robe(p, look, long=long, team=team, cross=False, **{'folds': 9, 'sleeve': 1.93, 'ease': 0.040, 'outer': True, **how})
    body = [t for t in p.parts['cloth'] if t.name.startswith('robe')][-1]
    at = chest(p)
    if buttons: frogs(p, buttons, team=button_team)
    if front:
        for k in (-1, 1):
            line = [at(k * (30 - 24 * smoothly(0, 5, i)), p.neck.z + 0.002 - 0.036 * i, 0.003) for i in range(11)]
            q, outs = lying(p, [e[0] for e in line], [e[1] for e in line], 0.030)
            band = craft.strap(q, outs, 0.030, 0.004, 'facing', front)
            p.put('cloth', band)
            p.simple([band], 30, 'silk', 'torso', team=front_team, reach=0.010)


def fur_cap(p, look, brim=None, crown=0.040, up=0.120, team=1.0, brim_team=1.0, plume=None, plume_team=0.0):
    """The Persian hat of 1640 to 1690: a crown of felt or brocade, a brim lined with fur, turned up in front and behind to two points"""
    at = p.helmet('persian hat', look, high=crown, pad=0.012, drop=lambda a: 0.020, flare=0.002, top=0.55, square=0.5, bowl=0.62, few=(16, 8), made_of='wool', thick=0.004, kind='hat', team=team, rolled='')
    def flap(u, v, more=0.0):
        a = -180 + 360 * u
        tall = up * (0.34 + 0.66 * abs(cos(a)) ** 2.2)
        q = at(a, 0.94, 0.006 + more + (0.016 + 0.052 * abs(cos(a)) ** 2) * v)
        return q + Vector((0, 0, tall * v + 0.008 * math.sin(math.pi * v)))
    edge = brim or look
    cloth = p._thicken(grid(flap, 64, 10, 'turned brim', edge, True), 0.007, 1)
    p.put('hat', cloth)
    p.piece(lambda: grid(lambda u, v: flap(u, v, 0.006), 16, 2, 'low brim', None, True), [cloth], 'wool', 'head', team=brim_team, reach=0.014)
    p.piece(lambda: A.lining(A.flipped(grid(lambda u, v: flap(u, v, -0.002), 12, 1, 'low brim within', None, True))), [cloth], 'wool', 'head', team=brim_team, reach=0.012, small=0.5, far=False)
    if plume:
        from kit_europe import feathers
        feathers(p, plume, flap(0.60, 0.8), (0.25, 0.25, 0.95), team=plume_team, count=2, long=0.16, bend=1.3)
    return at


def striped_wraps(p, look, cord, turns=9, top=0.05):
    """Cloth wound tightly around the shins, bound with cord that winds the same way"""
    p.legwraps(look, top=top, turns=3, bottom=-0.01)
    for s in 'LR':
        sock = [t for t in p.parts['wraps'] if t.name.startswith('wrap')][-2 if s == 'L' else -1]
        a, c = p.at('lowerleg01.' + s), p.at('foot.' + s)
        way = (a - c).normalized()
        long = a.z - top - c.z - 0.02
        points, _ = craft.around(craft.tree_of(sock), c + way * 0.02, way, turns, long, turns * 24, 0.010, 0.2, 0.4)
        line = craft.rope(points, 0.0045, 'binding cord', cord, sides=1)
        p.put('wraps', line)
        p.bake_with(sock, line)


def arm_guards(p, steel, hide=None, trim=None, sides='RL'):
    """The kolluk: a tube of steel from the wrist to a point over the elbow, closed on the inside by straps"""
    for s, k in (('R', -1), ('L', 1)):
        if s not in sides: continue
        a, e, w = p.at('upperarm01.' + s), p.at('lowerarm01.' + s), p.at('wrist.' + s)
        back = ((e - a).normalized() - (w - e).normalized()).normalized()
        lie = p.limb('lowerarm01', 'wrist', s, front=back * 0.7 + Vector((k * 0.7, 0, 0)), bridge=50, smooth=24)
        straps_ = [craft.strap([lie.at(x, t, 0.014) for x in range(105, 256, 15)], [lie.out(x, t) for x in range(105, 256, 15)], 0.018, 0.003, 'strap', hide) for t in (0.30, 0.78)] if hide else []
        p.sheet_on(lie, 'arm guard', steel, high=lambda x: 0.10 - 0.40 * max(0, cos(x)) ** 2.2, low=0.98, span=(-125, 125), off=0.012, form=lambda x, t, v: 0.0025 * bell(x, 8) + 0.010 * smoothly(0.15, -0.25, t), columns=44, rows=30, few=(8, 4), rolled='top bottom left right', roll=0.003, roll_look=trim, on=lambda q, w_, s=s: {'fore' + s: 1.0}, over='arm' + s, extra=straps_)


def knees_and_shins(p, steel, mail, trim=None):
    """Dizcek and budluk: a round cup over the knee with small plates in mail above it, a long shell over the shin"""
    for s, k in (('R', -1), ('L', 1)):
        n = p.at('lowerleg01.' + s)
        lie = p.limb('upperleg01', 'lowerleg01', s, front=(k * 0.25, -1, 0), bridge=50, smooth=26, rows=40)
        place = lambda u, v, more=0.0, lie=lie: lie.at(-78 + 156 * u, 0.42 + 0.44 * v, 0.014 + more)
        plates = kit_east.laced(place, 11, 7, steel, None, 'thigh plates', cover=1.05, wide=0.92, up=True, round_=0.08, thick=0.0016, bulge=0.0015)
        p.sheet_on(lie, 'thigh mail', mail, high=0.36, low=0.90, span=(-100, 100), off=0.010, columns=40, rows=24, few=(8, 3), thick=0.004, made_of='mail', on='leg' + s, over='leg' + s, layer='leg' + s, extra=[plates], lift=0.004)
        p.knob('knee cup ' + s, steel, n + Vector((0, 0.006, 0.0)), (0, -1, 0.06), (k, 0, 0), 'leg' + s, spread=58, off=0.015, form=lambda x, t: 0.020 * (1 - t) ** 1.2, few=(9, 3), on=lambda q, w, s=s: {'leg' + s: 0.5, 'shin' + s: 0.5}, least=0.052, most=0.100)
        lie = p.limb('lowerleg01', 'foot', s, bridge=40, smooth=18, rows=40)
        p.sheet_on(lie, 'shin guard', steel, high=lambda x: 0.14 + 0.05 * (1 - cos(x)) / 2, low=0.90, span=(-108, 108), off=0.012, form=lambda x, t, v: 0.006 * bell(x, 10), columns=44, rows=30, few=(8, 4), rolled='top bottom left right', roll=0.003, roll_look=trim, on='shin' + s, over='leg' + s, layer='leg' + s)


def mace(p, steel, side='R'):
    """Six flanges on a short staff, in the belt"""
    k = -1 if side == 'R' else 1
    top = p.waist + Vector((k * 0.195, -0.045, 0.085))
    m = Matrix.Translation(top) @ Matrix.Rotation(math.radians(16), 4, 'X') @ Matrix.Rotation(math.radians(-k * 6), 4, 'Y')
    staff = craft.lathe([(0.0, -0.46), (0.010, -0.455), (0.0095, -0.30), (0.0085, -0.02), (0.011, 0.0), (0.011, 0.075), (0.005, 0.086), (0.0, 0.092)], 'staff', steel, 12)
    vanes = []
    for i in range(7):
        a = 2 * math.pi * i / 7
        out = Vector((math.cos(a), math.sin(a), 0))
        vanes.append(p._thicken(grid(lambda u, v: out * (0.008 + 0.034 * u * math.sin(math.pi * v) ** 0.7) + Vector((0, 0, 0.004 + 0.070 * v)), 4, 8, 'flange', steel), 0.004, 0))
    for t in (staff, *vanes): t.data.transform(m)
    p.put('belt', staff, *vanes)
    p.simple([staff, *vanes], 110, 'steel', 'hips', reach=0.008)


def lapels(p, look, shirt=None, low=0.20):
    """A coat worn open at the breast, its dark lining turned out on both sides; the shirt shows between"""
    at = chest(p)
    for k in (-1, 1):
        def place(u, v, more=0.0, k=k):
            z = p.neck.z - 0.036 - (low - 0.01) * v  # higher, the shoulder begins and it would stand out sideways
            inner = 24 * (1 - v) ** 1.1 + 2
            wide = 20 * math.sin(math.pi * min(1, 0.22 + 0.78 * (1 - v))) ** 0.6 + 2
            q, out = at(k * (inner + wide * u), z, 0.005 + 0.006 * math.sin(math.pi * u))
            return q + out * more
        t = p._thicken(grid(place, 10, 16, 'lapel', look), 0.004, 1)
        p.put('cloth', t)
        def low_one(place=place, k=k):
            g = grid(lambda u, v: place(u, v, 0.005), 2, 4, 'low lapel')
            return g if k < 0 else A.flipped(g)
        p.piece(low_one, [t], 'silk', 'torso', reach=0.014)
    if shirt:
        t = p._thicken(grid(lambda u, v: at(-24 * (1 - v) + 48 * (1 - v) * u, p.neck.z + 0.004 - low * v, 0.002)[0], 12, 10, 'shirt front', shirt), 0.002, 1)
        p.put('cloth', t)
        p.piece(lambda: grid(lambda u, v: at(-24 * (1 - v) + 48 * (1 - v) * u, p.neck.z + 0.004 - low * min(0.98, v), 0.0055)[0], 3, 3, 'low shirt'), [t], 'linen', 'torso', reach=0.010, small=0.7)


def braids(p, paths, look, thick=0.0032, knot=0.0055, team=1.0, made_of='silk'):
    """Cords sewn across breast or coat with a knot in the middle: a colour of their own, so a piece of their own. [paths]: lists of (place, way out)"""
    tall = []
    for path in paths:
        n = len(path)
        tall.append(craft.rope([e[0] + e[1] * 0.002 for e in path], [knot if i == n // 2 and n % 2 else thick for i in range(n)], 'braid', look, sides=1))
    p.put('cloth', *tall)
    def low():
        b = bmesh.new()
        uv = b.loops.layers.uv.new('atlas')
        for i, path in enumerate(paths):
            for (q, o), (r, u), k in ((path[0], path[len(path) // 2], 0), (path[len(path) // 2], path[-1], 1)):
                h = Vector((0, 0, thick * 1.5))
                f = b.faces.new([b.verts.new(c) for c in (q + o * 0.0055 + h, q + o * 0.0055 - h, r + u * 0.0055 - h, r + u * 0.0055 + h)])
                if f.normal.dot(o) == 0: f.normal_update()
                l = (r - q).length
                flip = f.normal.dot(o) < 0
                if flip: f.normal_flip()
                for loop in f.loops:
                    c = loop.vert.co
                    loop[uv].uv = (k * 0.06 + (c - q).dot((r - q).normalized()), i * 0.014 + (c.z - q.z) * 1.0)
        return craft.from_bmesh(b, 'low braids')
    p.piece(low, tall, made_of, 'torso', team=team, reach=0.010, far=False)


def frogs(p, look, team=1.0, count=8, half=9, start=0.030, step=0.050, pair=0.0):
    at = chest(p)
    paths = []
    for i in range(count):
        for dz in ((0.0, pair) if pair else (0.0,)): paths.append([at(a * half, p.neck.z - start - i * step - dz, 0.002) for a in (-1, -0.5, 0, 0.5, 1)])
    braids(p, paths, look, team=team)
