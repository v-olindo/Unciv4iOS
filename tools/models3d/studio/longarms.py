"""
Weapons for two hands with a stock: crossbows, matchlocks, flintlocks, rifles. In the frame of drills.py: z to the muzzle, x to the right of who aims, up is -y; the origin is where the trigger is.
Sizes from surviving pieces: docs/ios-port/units/refs. They are drawn a tenth larger than life, like hands.
"""
import math
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import craft
import drills
import maps
import materials as M
import stuffs as S
from armoury import grid
from wardrobe import smoothly

LARGER = 1.10


def at(x, up, z): return Vector((x, -up, z))


def section(sections, v, smooth=True):
    """Between the given sections (place along the barrel, half width, height of the middle, half height, ...), by their own places"""
    z = sections[0][0] + (sections[-1][0] - sections[0][0]) * v
    for a, b in zip(sections, sections[1:]):
        if z <= b[0] + 1e-9:
            k = (z - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 0
            if smooth: k = k * k * (3 - 2 * k)
            return [p + (q - p) * k for p, q in zip(a, b)]
    return list(sections[-1])


def loft(sections, name, look, sides=16, rows=48, square=2.6, rows_at=None):
    """Wood shaped along its length: rounded boxes, [square] 2 for round. [rows_at]: only at these places, for the low mesh"""
    places = rows_at or [sections[0][0] + (sections[-1][0] - sections[0][0]) * j / rows for j in range(rows + 1)]
    full = sections[-1][0] - sections[0][0]
    def place(u, v):
        j = round(v * (len(places) - 1))
        z, w, mid, h = section(sections, (places[j] - sections[0][0]) / full)[:4]
        a = 2 * math.pi * u + math.pi / sides
        c, s = math.cos(a), math.sin(a)
        return at(w * math.copysign(abs(s) ** (2 / square), s), mid + h * math.copysign(abs(c) ** (2 / square), c), z)
    out = grid(place, sides, len(places) - 1, name, look, True)
    b = bmesh.new()
    b.from_mesh(out.data)
    layer = b.loops.layers.uv['atlas']
    for f in bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0)['faces']:
        c = f.calc_center_median()
        for l in f.loops: l[layer].uv = (-0.05 + l.vert.co.x, 0.05 + l.vert.co.y - c.y + (0.10 if c.z > 0 else 0))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(out.data)
    b.free()
    return out


def tube(z0, z1, r0, r1, name, look, sides=20, up=0.0, rings=()):
    """A barrel along z; [rings]: (place, radius, width)"""
    points = [(0.0, z0), (r0, z0)]
    for z, r, w in sorted(rings): points += [(r0 + (r1 - r0) * (z - w - z0) / (z1 - z0), z - w), (r, z - w * 0.8), (r, z + w * 0.8), (r0 + (r1 - r0) * (z + w - z0) / (z1 - z0), z + w)]
    points += [(r1, z1), (r1 * 0.55, z1), (r1 * 0.5, z1 - 0.03), (0.0, z1 - 0.03)]
    return craft.move(craft.lathe(points, name, look, sides), at=(0, -up, 0))


def box(x, up, z, size, name, look, round_=0.3, turn=(0, 0, 0)):
    """[size]: whole width, height, length"""
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1)
    for v in b.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bmesh.ops.bevel(b, geom=b.edges, offset=min(size) * round_, segments=2, affect='EDGES')
    return craft.move(craft.from_bmesh(b, name, look), turn=turn, at=at(x, up, z))


class Weapon:
    """What is modelled on it, with its own low pieces; then put where it rests"""
    def __init__(self, p, larger=LARGER):
        self.p, self.all, self.m = p, [], drills.resting() @ Matrix.Scale(larger, 4)

    def tall(self, *things):
        for t in things:
            t.data.transform(self.m)
            self.all.append(t)
        return list(things)

    def low(self, make):
        """A low mesh that is made when it is wanted, already in its place"""
        def done():
            t = make()
            t.data.transform(self.m)
            return t
        return done

    def piece(self, make, things, made_of, on=drills.WEAPON, away=None, far=True, small=1.0, reach=0.008, team=1.0, lining=False):
        """[away]: what makes a simpler one for afar"""
        other = None
        if away:
            other = self.low(away)()
            other.hide_render = True
            other.data.attributes.new('team', 'FLOAT', 'FACE').data.foreach_set('value', [team] * len(other.data.polygons))
        self.p.piece(self.low(make), things, made_of, on, alone=True, reach=reach * LARGER, away=other, far=far, small=small, team=team)

    def thinned(self, things, triangles, made_of, on=drills.WEAPON, far=False, small=1.0, reach=0.008, team=1.0):
        self.p.simple(things, triangles, made_of, on, alone=True, reach=reach, far=far, small=small, team=team)

    def done(self): self.p.put('weapon', *self.all)


# --- Crossbows

DRAW = 0.19  # metres the string goes forward when it is let go


def crossbow(p, style='europe', wood=(0.20, 0.10, 0.045)):
    """
    Europe: a straight tiller, a thick bow of horn and sinew under painted parchment or of steel, bound on with cords, a stirrup, a nut of antler and a long bar under the tiller for a trigger.
    East: a long stock with a hook-shaped grip behind the bronze lock, a composite bow on top in a saddle, a wide stirrup. Near East: a slender one like the European, a longer bow.
    """
    w = Weapon(p)
    east = style == 'east'
    oak, iron = M.wood('tiller ' + style, wood, 0.5, stretch=(20, 20, 1.6)), S.plate('bow iron', (0.30, 0.295, 0.29), rough=0.45, rust=0.3)
    horn, cord = M.plain('antler', (0.62, 0.52, 0.36), 0.4), M.plain('hemp', (0.50, 0.40, 0.25), 0.85)
    back, front = (-0.50, 0.335) if not east else (-0.42, 0.36)
    half, thick = {'europe': (0.345, 0.0165), 'east': (0.42, 0.0145), 'near': (0.40, 0.0145)}[style]
    if not east: shape = [(back, 0.018, -0.030, 0.026), (back + 0.08, 0.019, -0.026, 0.026), (-0.12, 0.022, -0.024, 0.026), (0.0, 0.025, -0.024, 0.029), (0.10, 0.021, -0.022, 0.025), (front - 0.05, 0.020, -0.020, 0.024), (front, 0.023, -0.020, 0.027)]
    else: shape = [(back, 0.014, -0.032, 0.014), (back + 0.06, 0.016, -0.030, 0.020), (-0.09, 0.018, -0.026, 0.022), (0.0, 0.021, -0.026, 0.026), (0.12, 0.018, -0.022, 0.021), (front, 0.020, -0.020, 0.022)]
    tiller = loft(shape, 'tiller', oak, 16, 50, 3.0)
    lock = []
    if not east:
        nut = craft.move(craft.lathe([(0.0, 0.016), (0.019, 0.016), (0.019, -0.016), (0.0, -0.016)], 'nut', horn, 20), turn=(0, 90, 0), at=at(0, 0.004, 0.0))
        bar = craft.rope([at(0, -0.050, 0.02), at(0, -0.064, -0.04), at(0, -0.072, -0.18), at(0, -0.080, -0.34)], [0.005, 0.0055, 0.0052, 0.0065], 'trigger bar', iron, sides=2)
        lock = [nut, bar, *(box(s * 0.0255, -0.022, 0.0, (0.003, 0.034, 0.085), 'lock plate', horn) for s in (-1, 1))]
    else:
        bronze = M.metal('bronze', (0.50, 0.34, 0.17))
        grip = craft.rope([at(0, -0.046, -0.075), at(0, -0.090, -0.100), at(0, -0.140, -0.105), at(0, -0.170, -0.088)], [0.015, 0.015, 0.014, 0.011], 'grip', oak, sides=3)
        lock = [grip, box(0, 0.010, -0.010, (0.022, 0.030, 0.075), 'lock', bronze), box(0, 0.036, -0.028, (0.006, 0.034, 0.012), 'sight', bronze), craft.rope([at(0, -0.040, -0.030), at(0, -0.072, -0.034), at(0, -0.092, -0.022)], 0.0045, 'trigger', bronze, sides=2)]
    z_bow = front - 0.040
    up_bow = -0.012 if not east else 0.010
    def prod(t):
        """Along the spanned bow, -1 to 1: it bends most near its ends"""
        k = abs(t)
        recurve = 0.035 * smoothly(0.78, 1.0, k) if style != 'europe' else 0.0
        return at(half * (0.94 if style == 'europe' else 0.86) * t, up_bow, z_bow - 0.155 * k ** 1.8 + recurve)
    steps = [i / 20 - 1 for i in range(41)]
    paint = M.wood('bow back', (0.33, 0.22, 0.13), 0.45) if style == 'europe' else M.wood('bow lacquer', (0.10, 0.035, 0.02) if east else (0.30, 0.13, 0.06), 0.35)
    bow = craft.rope([prod(t) for t in steps], [thick * (1 - 0.48 * abs(t) ** 1.5) for t in steps], 'prod', paint, sides=3)
    for v in bow.data.vertices: v.co.y = -up_bow + (v.co.y + up_bow) * 1.25  # broad limbs
    ties = []
    for s in (-1, 1):
        for k in range(4): ties.append(craft.rope([at(s * 0.006, 0.008 + 0.003 * k, z_bow - 0.052 + 0.006 * k), at(s * (0.030 + 0.005 * k), up_bow + 0.016, z_bow - 0.008), at(s * (0.034 + 0.005 * k), up_bow - 0.020, z_bow + 0.004), at(s * 0.006, -0.050, z_bow - 0.050 + 0.006 * k)], 0.0032, 'bridle', cord, sides=1))
    wide = 0.048 if not east else 0.062
    stirrup = craft.rope([at(-wide * 0.55, -0.018, front - 0.010), at(-wide, -0.020, front + 0.045), at(-wide * 0.96, -0.024, front + 0.100), at(-wide * 0.5, -0.026, front + 0.118), at(wide * 0.5, -0.026, front + 0.118), at(wide * 0.96, -0.024, front + 0.100), at(wide, -0.020, front + 0.045), at(wide * 0.55, -0.018, front - 0.010)], 0.0052, 'stirrup', iron, sides=2)
    ends = [prod(-0.975), prod(0.975)]
    hold = at(0, 0.010, 0.012)
    line = [ends[0].lerp(hold, k / 5) for k in range(6)] + [hold.lerp(ends[1], k / 5) for k in range(1, 6)]
    string = craft.rope(line, [0.0038] * 4 + [0.0050] * 3 + [0.0038] * 4, 'string', cord, sides=2)
    # The bolt: short and thick, two vanes of leather or wood
    ash, tip = M.wood('bolt', (0.46, 0.33, 0.18), 0.6), S.plate('bolt head', (0.34, 0.33, 0.32), rough=0.4)
    long_ = 0.36 if not east else 0.42
    shaft = craft.move(craft.lathe([(0.0, 0.0), (0.0058, 0.0), (0.0068, long_ * 0.5), (0.0060, long_ - 0.02), (0.0, long_ - 0.02)], 'bolt', ash, 10), at=at(0, 0.014, 0.020))
    head = craft.move(craft.lathe([(0.0055, long_ - 0.035), (0.0095, long_ - 0.01), (0.0090, long_ + 0.01), (0.0, long_ + 0.045)], 'bolt head', tip, 4), at=at(0, 0.014, 0.020))
    vanes = []
    for s in (-1, 1):
        b = bmesh.new()
        b.faces.new([b.verts.new(at(s * x, 0.014, 0.020 + z)) for x, z in ((0.004, 0.02), (0.019, 0.03), (0.016, 0.09), (0.004, 0.125))])
        v = craft.from_bmesh(b, 'vane', M.feather('bolt vane', (0.62, 0.55, 0.42)))
        craft.modify(v, 'SOLIDIFY', thickness=0.0022, offset=0)
        vanes.append(craft.settle(v))
    w.tall(tiller, *lock, bow, *ties, stirrup, string, shaft, head, *vanes)

    inverse = w.m.inverted()
    def bends(q, weights):
        t = min(1.0, abs((inverse @ q).x) / half)
        give = 0.50 * t ** 1.8
        return {drills.WEAPON: 1 - give, 'string': give + 1e-4}
    def follows(q, weights):
        t = min(1.0, abs((inverse @ q).x) / (half * 0.94))
        return {drills.WEAPON: 0.52 * t + 1e-4, 'string': 1 - 0.52 * t}
    rows = [back, back + 0.10, -0.12, 0.0, 0.10, front - 0.06, front]
    w.piece(lambda: loft(shape, 'low tiller', None, 8, square=3.0, rows_at=rows), [tiller, *lock[2:], *lock[:1], *ties], 'wood', away=lambda: loft([(z, x * 1.25, m, h * 1.25) for z, x, m, h in shape], 'far tiller', None, 4, square=2, rows_at=[back, front]), reach=0.012)
    far = w.low(lambda: maps.thin(craft.rope([prod(i / 4 - 1) for i in range(9)], [thick * 1.35 * (1 - 0.48 * abs(i / 4 - 1) ** 1.5) for i in range(9)], 'far prod', None, sides=0), 60))()
    far.hide_render = True
    far.data.attributes.new('team', 'FLOAT', 'FACE').data.foreach_set('value', [1.0] * len(far.data.polygons))
    p.simple([bow], 130, 'varnish', bends, alone=True, reach=0.008, away=far)
    w.thinned([stirrup, *([lock[1]] if not east else lock[:1])], 130, 'iron' if not east else 'wood', reach=0.008)
    w.thinned([string], 70, 'linen', follows, reach=0.006)
    w.thinned([shaft, head, *vanes], 90, 'wood', 'bolt', reach=0.006)
    w.done()
    return w


CROSSBOW_BONES = {'string': ((0, -0.011, 0.013), (0, -0.011, 0.113)), 'bolt': ((0, -0.015, 0.022), (0, -0.015, 0.122))}


# --- Guns

def aims(name):
    """How the people of a unit hold this weapon to the eye, standing and kneeling, as aims.py found it for their clothes and faces"""
    import json
    import os
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'aims.json')
    return json.load(open(path)).get(name, {}) if os.path.exists(path) else {}


class Gun:
    """What the drills have to know of one: where its muzzle is, where the left hand and the fork are"""
    def __init__(self, muzzle, fork=0.34, hand=0.30, butt=-0.40, aim=None, kneel=None):
        """[aim], [kneel]: (at, look, trunk) of the drills, found so that the butt lies on the shoulder, the cheek on the comb and the eye behind the sights, see aim.py"""
        self.muzzle, self.fork, self.hand, self.butt, self.aim, self.kneel = muzzle, fork, hand, butt, aim, kneel

    def like(self, more):
        """The same with its aims"""
        return Gun(self.muzzle, self.fork, self.hand, self.butt, **more)


STOCKS = {
    # (place, half width, middle, half height): the butt first
    'fishtail': [(-0.405, 0.021, -0.070, 0.066), (-0.38, 0.022, -0.066, 0.056), (-0.27, 0.021, -0.050, 0.038), (-0.13, 0.019, -0.030, 0.0235), (-0.03, 0.023, -0.022, 0.030), (0.10, 0.024, -0.020, 0.027), (0.45, 0.020, -0.017, 0.021), (1.02, 0.0165, -0.012, 0.016)],
    'bird': [(-0.235, 0.013, -0.135, 0.024), (-0.20, 0.0165, -0.110, 0.030), (-0.13, 0.017, -0.062, 0.027), (-0.05, 0.019, -0.030, 0.024), (0.06, 0.021, -0.019, 0.026), (0.40, 0.018, -0.015, 0.020), (0.86, 0.0155, -0.011, 0.015)],
    'faceted': [(-0.42, 0.030, -0.052, 0.044), (-0.39, 0.030, -0.050, 0.043), (-0.25, 0.024, -0.038, 0.033), (-0.12, 0.019, -0.026, 0.022), (-0.02, 0.022, -0.021, 0.027), (0.10, 0.022, -0.019, 0.025), (0.45, 0.018, -0.015, 0.019), (1.00, 0.015, -0.011, 0.0145)],
    'rifle': [(-0.345, 0.0225, -0.088, 0.060), (-0.32, 0.0225, -0.084, 0.058), (-0.20, 0.0205, -0.060, 0.038), (-0.08, 0.018, -0.028, 0.0205), (0.00, 0.022, -0.019, 0.027), (0.10, 0.0225, -0.017, 0.025), (0.40, 0.019, -0.014, 0.0185), (0.84, 0.0155, -0.010, 0.0145)],
}


def flash(w, muzzle, pan=None, big=1.0):
    """Fire at the muzzle, seen for two frames of a film: tongues around a core. Waits out of sight, see GONE"""
    fire = M.plain('fire', (1.0, 0.78, 0.36), 1.0, deep=0.0)
    things = []
    for i in range(5):
        a = 2 * math.pi * i / 5
        out = Vector((math.sin(a), math.cos(a), 0)) * 0.075 * big
        tip = Vector((0, 0, muzzle)) + out + Vector((0, 0, 0.16 * big))
        things.append(craft.rope([at(0, 0.010, muzzle + 0.01), (at(0, 0.010, muzzle) + tip) / 2 + Vector((0, 0, 0.04)), tip], [0.022 * big, 0.030 * big, 0.002], 'tongue', fire, sides=0))
    things.append(craft.rope([at(0, 0.010, muzzle), at(0, 0.010, muzzle + 0.16 * big), at(0, 0.012, muzzle + 0.36 * big)], [0.024 * big, 0.050 * big, 0.003], 'core', fire, sides=1))
    if pan: things.append(craft.rope([pan, pan + Vector((0.01, -0.07, 0)), pan + Vector((0.02, -0.16, -0.01))], [0.014, 0.028, 0.002], 'pan fire', fire, sides=0))
    w.tall(*things)
    w.thinned(things, 90, 'paint', 'flash', far=True, small=0.3, reach=0.02)


def musket(p, style='europe', wood=(0.20, 0.10, 0.045), fork=True, trim=None, larger=1.05):
    """A matchlock. Europe: four to five kilogrammes, a butt like a fish's tail, a lock plate with its serpentine, fired from a fork. East: the light bird gun with a small curled butt, held to the cheek. Near East: a faceted butt, bands of brass or silver around barrel and stock"""
    w = Weapon(p, larger)
    shape = STOCKS[{'europe': 'fishtail', 'east': 'bird', 'near': 'faceted'}[style]]
    muzzle = {'europe': 1.14, 'east': 0.96, 'near': 1.16}[style]
    walnut = M.wood('stock ' + style, wood, 0.5, stretch=(18, 18, 1.5))
    iron, dark = S.plate('barrel', (0.235, 0.235, 0.24), rough=0.38, rust=0.25), S.plate('lock', (0.33, 0.325, 0.32), rough=0.4)
    brass = trim or M.metal('brass', (0.62, 0.45, 0.20))
    square = {'europe': 2.6, 'east': 2.3, 'near': 6.0}[style]
    stock = loft(shape, 'stock', walnut, 16, 60, square)
    r0, r1 = {'europe': (0.0172, 0.0130), 'east': (0.0140, 0.0112), 'near': (0.0165, 0.0125)}[style]
    barrel = tube(0.015, muzzle, r0, r1, 'barrel', iron, 8 if style != 'europe' else 16, 0.012, rings=[(0.32, r0 + 0.0015, 0.006), (muzzle - 0.02, r1 + 0.0035, 0.012)])
    rod = craft.move(craft.lathe([(0.0, 0.30), (0.0048, 0.30), (0.0048, muzzle - 0.05), (0.0075, muzzle - 0.04), (0.0075, muzzle - 0.01), (0.0, muzzle - 0.01)], 'rod', M.wood('rod', (0.34, 0.22, 0.11), 0.6), 8), at=at(0, -0.033, 0))
    plate = box(0.0245, -0.018, 0.005, (0.004, 0.036, 0.19 if style == 'europe' else 0.12), 'lock plate', dark if style != 'east' else brass)
    pan = box(0.030, 0.006, 0.052, (0.016, 0.014, 0.030), 'pan', dark)
    hemp = M.plain('match', (0.52, 0.45, 0.33), 0.9)
    # Europe: in front of the pan, its head bent back, it sinks towards who shoots. East: behind the pan, a tall hook of brass that snaps forward. Near East: the same out of a slot in the stock, without a lock plate
    hook = {'europe': [(0.030, -0.030, 0.128), (0.036, 0.004, 0.142), (0.036, 0.040, 0.124), (0.034, 0.047, 0.094), (0.033, 0.031, 0.082)],
            'east': [(0.030, -0.030, -0.035), (0.036, 0.010, -0.052), (0.037, 0.052, -0.034), (0.035, 0.056, 0.002), (0.033, 0.034, 0.016)],
            'near': [(0.006, 0.000, -0.045), (0.010, 0.034, -0.056), (0.018, 0.058, -0.034), (0.026, 0.056, 0.000), (0.031, 0.034, 0.016)]}[style]
    cock = craft.rope([at(*q) for q in hook], [0.0042, 0.0042, 0.0040, 0.0040, 0.0052], 'serpentine', dark if style != 'east' else brass, sides=2)
    back = -1 if style == 'europe' else 1
    x, y, z = hook[3]
    ember = craft.rope([at(0.033, y - 0.006, z), at(0.033, 0.016, z + back * 0.022)], 0.0045, 'match', hemp, sides=1)
    glow = craft.rope([at(0.033, 0.017, z + back * 0.021), at(0.033, 0.010, z + back * 0.027)], 0.0050, 'ember', M.plain('ember', (0.95, 0.25, 0.04), 1.0), sides=1)
    # The rest of the cord hangs in a loop to the left hand, its other end alight too
    loop = craft.rope([at(0.034, y - 0.002, z - back * 0.006), at(0.050, -0.05, z - back * 0.03), at(0.062, -0.17, z + 0.01), at(0.055, -0.235, 0.16), at(0.045, -0.190, 0.245), at(0.036, -0.075, 0.285), at(0.045, -0.045, 0.335)], 0.0042, 'match cord', hemp, sides=1)
    tip = craft.rope([at(0.045, -0.045, 0.335), at(0.046, -0.042, 0.345)], 0.0046, 'ember', M.plain('ember', (0.95, 0.25, 0.04), 1.0), sides=1)
    trigger = craft.rope([at(0, -0.046, 0.02), at(0, -0.066, -0.03), at(0, -0.072, -0.11), at(0, -0.068, -0.17)], 0.0045, 'trigger', dark, sides=1) if style == 'europe' else craft.rope([at(0, -0.045, 0.0), at(0, -0.070, -0.006), at(0, -0.082, 0.006)], 0.0040, 'trigger', dark, sides=1)
    sight = box(0, 0.032, 0.05, (0.005, 0.012, 0.018), 'sight', iron)
    bands = []
    for z in {'europe': (0.55, 1.00), 'east': (0.30, 0.58, 0.84), 'near': (0.22, 0.38, 0.54, 0.70, 0.86, 0.98)}[style]:
        _, x, m, h = section(shape, (z - shape[0][0]) / (shape[-1][0] - shape[0][0]))[:4]
        ring = [at((x + 0.0022) * math.copysign(abs(math.sin(a)) ** 0.8, math.sin(a)), (m + 0.008) + (h + 0.011) * math.cos(a), z) for a in [2 * math.pi * i / 20 for i in range(20)]]
        bands.append(craft.strap(ring, [Vector((q.x, q.y + m, 0)).normalized() for q in ring], 0.012, 0.0022, 'band', brass, closed=True))
    if style == 'near':  # plates of bone let into the butt
        bone = M.plain('bone', (0.66, 0.58, 0.44), 0.4)
        bands += [box(s * 0.0305, -0.050, -0.36, (0.002, 0.050, 0.07), 'inlay', bone) for s in (-1, 1)] + [box(s * 0.027, -0.043, -0.27, (0.002, 0.030, 0.05), 'inlay', brass) for s in (-1, 1)]
    w.tall(stock, barrel, rod, pan, cock, ember, glow, loop, tip, trigger, sight, *([plate] if style != 'near' else []), *bands)
    if style == 'near': bpy.data.objects.remove(plate)
    small = [pan, cock, ember, glow, trigger, sight, *([plate] if style != 'near' else [])]
    w.thinned([loop, tip], 30, 'linen', reach=0.006, small=0.6)
    places = [shape[0][0], shape[2][0], shape[3][0], shape[4][0], shape[5][0], shape[6][0], shape[7][0] if len(shape) > 7 else shape[6][0]]
    places = sorted(set(places))
    w.piece(lambda: loft(shape, 'low stock', None, 8, square=square, rows_at=places), [stock, *bands, trigger, *([plate] if style != 'near' else [])], 'wood', away=lambda: loft([(z, x * 1.3, m, h * 1.2) for z, x, m, h in shape] + [(muzzle, 0.015, 0.004, 0.015)], 'far stock', None, 4, square=2, rows_at=[shape[0][0], shape[3][0], shape[6][0], muzzle]), reach=0.010)
    def low_barrel():
        out = grid(lambda u, v: at((r1 + (r0 - r1) * v) * 1.06 * math.sin(2 * math.pi * u), 0.012 + (r1 + (r0 - r1) * v) * 1.06 * math.cos(2 * math.pi * u), muzzle + (0.015 - muzzle) * v), 7, 1, 'low barrel', None, True)
        return out
    w.piece(low_barrel, [barrel, *bands], 'blued', far=False, reach=0.008)
    w.thinned(small, 150, 'steel', reach=0.006)
    w.thinned([rod], 24, 'wood', 'rod', reach=0.006, small=0.5)
    flash(w, muzzle, at(0.032, 0.014, 0.052))
    gun = Gun(muzzle * larger, butt=shape[0][0] * larger)
    if fork: _fork(w, gun)
    w.done()
    return gun


def _fork(w, gun, long=1.27):
    """The rest: a staff with a fork of iron and a spike, a loop of cord for the wrist. Its origin is where the gun lies"""
    ash, iron = M.wood('ash staff', (0.38, 0.25, 0.13), 0.6, stretch=(16, 16, 0.9)), S.plate('fork iron', (0.33, 0.325, 0.32), rough=0.45, rust=0.2)
    staff = craft.lathe([(0.0, -long + 0.10), (0.0125, -long + 0.10), (0.0135, -0.5), (0.0120, -0.06), (0.0, -0.06)], 'staff', ash, 12)
    spike = craft.lathe([(0.0, -long), (0.006, -long + 0.03), (0.0155, -long + 0.09), (0.0155, -long + 0.14), (0.013, -long + 0.145)], 'spike', iron, 10)
    horns = craft.rope([(-0.040, 0, 0.040), (-0.030, 0, 0.0), (-0.012, 0, -0.020), (0.012, 0, -0.020), (0.030, 0, 0.0), (0.040, 0, 0.040)], [0.0040, 0.0055, 0.0068, 0.0068, 0.0055, 0.0040], 'horns', iron, sides=2)
    neck = craft.lathe([(0.0, -0.016), (0.008, -0.018), (0.0135, -0.05), (0.0135, -0.08), (0.012, -0.082)], 'neck', iron, 10)
    things = w.tall(staff, spike, horns, neck)
    w.thinned(things, 110, 'wood', 'fork', far=True, small=0.5, reach=0.008)


def musket_bones(fork=True):
    out = {'rod': ((0, 0.035, 0.30), (0, 0.035, 0.60)), 'flash': ((0, 0, 1.0), (0, 0, 1.2))}
    if fork: out['fork'] = ((0, 0, 0), (0, 0, 0.3))
    return out


RIFLES = {
    # (muzzle, barrel radius at the breech and at the muzzle, places of the bands, lock, colour of the stock, bright barrel, length of the bayonet)
    'springfield': (1.065, 0.0150, 0.0105, (0.34, 0.62, 0.90), 'hammer', (0.17, 0.080, 0.035), True, 0.46),
    'martini': (0.885, 0.0160, 0.0110, (0.36, 0.70), 'lever', (0.15, 0.065, 0.030), False, 0.50),
    'chassepot': (0.955, 0.0150, 0.0105, (0.40, 0.76), 'bolt', (0.19, 0.10, 0.045), True, 0.50),
    'mauser': (0.945, 0.0150, 0.0105, (0.40, 0.76), 'bolt', (0.19, 0.095, 0.04), False, 0.40),
}


def rifle(p, style='springfield', bayonet=True, larger=1.05, sling=None, mounts=None):
    """Full-stocked, with bands, lock or breech as the real one has it, and its bayonet fixed"""
    w = Weapon(p, larger)
    muzzle, r0, r1, bands_at, lock, wood, bright, long_ = RIFLES[style]
    shape = [(z if z < 0.5 else muzzle - 0.10, x, m, h) for z, x, m, h in STOCKS['rifle']]
    walnut = M.wood('stock ' + style, wood, 0.45, stretch=(18, 18, 1.5))
    iron = S.plate('barrel ' + style, (0.46, 0.455, 0.45) if bright else (0.10, 0.105, 0.125), rough=0.30)
    dark, brass = S.plate('lock', (0.33, 0.325, 0.32), rough=0.4), mounts or S.plate('mounts', (0.46, 0.455, 0.45), rough=0.3)
    stock = loft(shape, 'stock', walnut, 16, 60, 2.3)
    barrel = tube(0.03, muzzle, r0, r1, 'barrel', iron, 16, 0.014)
    plate = box(0, -0.088, -0.349, (0.045, 0.118, 0.005), 'butt plate', brass, turn=(-3, 0, 0))
    rod = craft.move(craft.lathe([(0.0, 0.30), (0.0040, 0.30), (0.0040, muzzle - 0.02), (0.0060, muzzle - 0.015), (0.0060, muzzle + 0.004), (0.0, muzzle + 0.005)], 'rod', S.plate('rod steel', (0.46, 0.455, 0.45), rough=0.3), 8), at=at(0, -0.022, 0))
    guard = craft.rope([at(0, -0.044, 0.060), at(0, -0.074, 0.035), at(0, -0.076, 0.0), at(0, -0.050, -0.030)], 0.0036, 'trigger guard', dark, sides=1)
    trigger = craft.rope([at(0, -0.040, 0.008), at(0, -0.060, 0.004), at(0, -0.066, 0.012)], 0.0032, 'trigger', dark, sides=1)
    sights = [box(0, 0.033, 0.16, (0.012, 0.012, 0.030), 'rear sight', dark), box(0, 0.029, muzzle - 0.045, (0.003, 0.010, 0.012), 'front sight', dark)]
    small = [plate, guard, trigger, *sights]
    if lock == 'hammer': small += [box(0.0235, -0.015, 0.02, (0.004, 0.032, 0.13), 'lock plate', dark), craft.rope([at(0.027, -0.018, 0.0), at(0.032, 0.018, -0.022), at(0.028, 0.040, -0.008), at(0.019, 0.034, 0.020)], [0.007, 0.0062, 0.0058, 0.0070], 'hammer', dark, sides=2), box(0.016, 0.020, 0.034, (0.014, 0.014, 0.014), 'nipple', dark)]
    elif lock == 'lever':
        small += [box(0, -0.008, 0.0, (0.040, 0.066, 0.150), 'breech', dark, 0.15), craft.rope([at(0, -0.050, 0.045), at(0, -0.082, 0.010), at(0, -0.086, -0.050), at(0, -0.072, -0.150), at(0, -0.080, -0.195), at(0, -0.092, -0.190)], [0.0055, 0.0052, 0.0050, 0.0050, 0.0055, 0.0055], 'lever', dark, sides=2)]
    else: small += [tube(-0.085, 0.060, 0.0135, 0.0135, 'receiver', dark, 12, 0.014), craft.rope([at(0.006, 0.018, -0.030), at(0.034, 0.014, -0.032), at(0.058, 0.004, -0.034)], [0.0050, 0.0046, 0.0095], 'bolt handle', dark, sides=2)]
    bands = []
    for z in bands_at:
        _, x, m, h = section(shape, (z - shape[0][0]) / (shape[-1][0] - shape[0][0]))[:4]
        ring = [at((x + 0.0018) * math.copysign(abs(math.sin(a)) ** 0.85, math.sin(a)), (m + 0.008) + (h + 0.0105) * math.cos(a), z) for a in [2 * math.pi * i / 20 for i in range(20)]]
        bands.append(craft.strap(ring, [Vector((q.x, q.y + m, 0)).normalized() for q in ring], 0.014, 0.0022, 'band', brass, closed=True))
    straps = []
    if sling:
        a, b = section(shape, (bands_at[0] - shape[0][0]) / (shape[-1][0] - shape[0][0])), section(shape, 0.13)
        path = [at(0, a[2] - a[3] - 0.004 - 0.016 * math.sin(math.pi * i / 10), bands_at[0] - 0.01 + (-0.20 - bands_at[0]) * i / 10) for i in range(11)]
        path = [Vector((0, max(q.y, 0.040 if -0.06 < q.z < 0.1 else q.y) + (0.030 if -0.10 < q.z < 0.08 else 0), q.z)) for q in path]
        straps.append(craft.strap(path, [Vector((0, 1, 0))] * 11, 0.026, 0.0028, 'sling', sling))
    knife = []
    if bayonet:
        bright_steel = S.plate('bayonet', (0.60, 0.595, 0.585), rough=0.22, age=0.10)
        knife = [tube(muzzle - 0.075, muzzle + 0.004, 0.0125, 0.0125, 'socket', bright_steel, 14, 0.014), craft.rope([at(0.0, 0.002, muzzle - 0.015), at(0.014, -0.014, muzzle + 0.004), at(0.016, -0.020, muzzle + 0.030)], [0.0055, 0.0060, 0.0065], 'elbow', bright_steel, sides=2),
                 craft.rope([at(0.016, -0.020, muzzle + 0.022), at(0.015, -0.019, muzzle + long_ * 0.5), at(0.014, -0.018, muzzle + long_)], [0.0092, 0.0068, 0.0008], 'bayonet', bright_steel, sides=0)]
    w.tall(stock, barrel, rod, *small, *bands, *straps, *knife)
    places = [shape[i][0] for i in (0, 2, 3, 4, 5, 6, 7)]
    w.piece(lambda: loft(shape, 'low stock', None, 8, square=2.3, rows_at=places), [stock, *bands, plate, *(small[5:6] if lock == 'hammer' else [])], 'varnish',
            away=lambda: loft([(z, x * 1.3, m, h * 1.15) for z, x, m, h in shape], 'far stock', None, 4, square=2, rows_at=[shape[0][0], shape[3][0], shape[7][0]]), reach=0.010)
    def low_barrel(more=1.06, sides=7): return grid(lambda u, v: at((r1 + (r0 - r1) * v) * more * math.sin(2 * math.pi * u), 0.014 + (r1 + (r0 - r1) * v) * more * math.cos(2 * math.pi * u), muzzle + (0.03 - muzzle) * v), sides, 1, 'low barrel', None, True)
    w.piece(low_barrel, [barrel, *bands], 'steel' if bright else 'blued', away=lambda: low_barrel(1.7, 3), reach=0.008)
    w.thinned(small, 190, 'steel', reach=0.006)
    w.thinned([rod], 20, 'steel', 'rod' if lock == 'hammer' else drills.WEAPON, reach=0.006, small=0.5)
    if straps: w.thinned(straps, 44, 'leather', reach=0.008)
    if knife: w.piece(lambda: maps.thin(w_copy(knife), 70), knife, 'steel', away=lambda: craft.rope([at(0.012, -0.012, muzzle - 0.03), at(0.014, -0.018, muzzle + long_)], [0.013, 0.004], 'far bayonet', None, sides=0), reach=0.006)
    flash(w, muzzle, at(0.018, 0.030, 0.034) if lock == 'hammer' else None, big=0.8)
    w.done()
    return Gun(muzzle * larger, hand=0.32, butt=shape[0][0] * larger)


def w_copy(things):
    """Copies of what was put in its place already, brought back, as Weapon.low() puts it there again"""
    out = maps.duplicate(things, 'copy')
    out.data.transform((drills.resting() @ Matrix.Scale(1.05, 4)).inverted())
    return out
