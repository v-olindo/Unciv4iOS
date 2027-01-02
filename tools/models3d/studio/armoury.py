"""
Armour and the dress of later eras, on the people of wardrobe.py. A Soldier is a Somebody who also wears plate, mail, quilted cloth, hose, coats and boots.

Everything here is modelled as a sheet that is laid around the body, as an armourer or a tailor does it: Around() measures with rays how far body and clothes reach around an axis,
a plate gets its outline and its form on top of that, loose cloth falls by Blender's simulation. The low mesh of a sheet is the same sheet with fewer rows and columns, so each
garment is one flat piece on the atlas. Metres, z up, everybody looks along -y. Angles: 0 in front, 90 on the left of who wears it. Along an axis 0 is the upper end and 1 the lower.
"""
import math
import random
import bpy  # before bmesh, which it brings along
import bmesh
import numpy as np
from mathutils import Matrix, Vector
import craft
import human
import maps
import materials as M
from wardrobe import Somebody, cut, part_of, smoothly

FRONT = Vector((0, -1, 0))


# --- Sheets

def grid(place, columns, rows, name, look=None, closed=False, attributes=()):
    """A sheet: place(u, v) for u and v from 0 to 1; [closed]: its last column is its first. Unwrapped as the flat piece it is, in metres."""
    b = bmesh.new()
    count = columns if closed else columns + 1
    spots = [[Vector(place(i / columns, j / rows)) for i in range(count)] for j in range(rows + 1)]
    verts = [[b.verts.new(p) for p in row] for row in spots]
    for j in range(rows):
        for i in range(columns): b.faces.new((verts[j][i], verts[j + 1][i], verts[j + 1][(i + 1) % count], verts[j][(i + 1) % count]))
    wide = max(sum((row[(i + 1) % count] - row[i]).length for i in range(columns)) for row in spots)
    high = sum((spots[j + 1][i] - spots[j][i]).length for i in range(count) for j in range(rows)) / count
    layer = b.loops.layers.uv.new('atlas')
    b.faces.ensure_lookup_table()
    for n, f in enumerate(b.faces):
        j, i = divmod(n, columns)
        for l, (x, y) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))): l[layer].uv = (x / columns * wide, (1 - y / rows) * high)
    return craft.from_bmesh(b, name, look)


def flipped(thing):
    thing.data.flip_normals()
    return thing


def lining(thing):
    """The inner side of something thin, made to look inwards: `_outwards` leaves it alone, or it would lie over the outer side and nobody would see that"""
    thing['lining'] = True
    return thing


class Around:
    """
    How far a surface reaches around a line that runs down through [points] (trunk, thigh and shin, a bent arm), by rays from outside, once.
    [bridge]: degrees over which cloth or plate spans a hollow, [smooth]: degrees, [round_]: metres over which a bend of the line is rounded.
    """
    def __init__(self, tree, *points, front=FRONT, reach=0.40, columns=72, rows=36, over=0.12, bridge=12, smooth=8, least=0.02, round_=0.05):
        self.tree = tree
        points = [Vector(p) for p in points]
        self.points, self.round = points, round_
        self.lengths = [0.0]
        for p, q in zip(points, points[1:]): self.lengths.append(self.lengths[-1] + (q - p).length)
        self.long = self.lengths[-1]
        self.a, self.b = points[0], points[-1]
        self.start = Vector(front)
        self.columns, self.rows, self.over = columns, rows, over
        far = np.full((rows + 1, columns), np.nan)
        for j in range(rows + 1):
            t = self._t(j)
            c = self.middle(t)
            for i in range(columns):
                out = self.out(360 * i / columns, t)
                hit = tree.ray_cast(c + out * reach, -out, reach)[0]
                if hit is not None: far[j, i] = (hit - c).length
        for row in far:
            known = np.flatnonzero(~np.isnan(row))
            if len(known): row[:] = np.interp(np.arange(columns), np.concatenate((known - columns, known, known + columns)), np.tile(row[known], 3))
        known = [j for j in range(rows + 1) if not np.isnan(far[j, 0])]
        for j in range(rows + 1):
            if j not in known: far[j] = far[min(known, key=lambda k: abs(k - j))] if known else least
        n = round(bridge / 360 * columns / 2)
        if n: far = np.max([np.roll(far, k, 1) for k in range(-n, n + 1)], 0)
        s = smooth / 360 * columns
        if s > 0.2:
            k = np.arange(-int(3 * s) - 1, int(3 * s) + 2)
            w = np.exp(-0.5 * (k / s) ** 2)
            far = sum(np.roll(far, int(i), 1) * x for i, x in zip(k, w)) / w.sum()
            padded = np.concatenate((far[:1].repeat(3, 0), far, far[-1:].repeat(3, 0)))
            far = sum(padded[3 + i:len(padded) - 3 + i] * x for i, x in ((-3, 0.05), (-2, 0.12), (-1, 0.2), (0, 0.26), (1, 0.2), (2, 0.12), (3, 0.05)))
        self.far = np.maximum(far, least)

    def _t(self, j): return -self.over + (1 + 2 * self.over) * j / self.rows

    def _sharp(self, x):
        """The place [x] metres along the line, which goes on straight beyond its ends"""
        n = next((i for i in range(1, len(self.points) - 1) if x < self.lengths[i]), len(self.points) - 1)
        p, q = self.points[n - 1], self.points[n]
        return p + (q - p) * ((x - self.lengths[n - 1]) / (self.lengths[n] - self.lengths[n - 1]))

    def middle(self, t):
        x = t * self.long
        if len(self.points) == 2: return self._sharp(x)
        return sum((self._sharp(x + self.round * k) for k in (-1, -0.6, -0.2, 0.2, 0.6, 1)), Vector()) / 6

    def up(self, t): return (self.middle(t - 0.01) - self.middle(t + 0.01)).normalized()

    def out(self, angle, t=0.5):
        up = self.up(t)
        front = (self.start - up * self.start.dot(up)).normalized()
        return front * math.cos(math.radians(angle)) + up.cross(front) * math.sin(math.radians(angle))

    def reach(self, angle, t):
        y = min(self.rows - 1e-6, max(0, (t + self.over) / (1 + 2 * self.over) * self.rows))
        x = (angle % 360) / 360 * self.columns
        j, i = int(y), int(x)
        y, x = y - j, x - i
        i %= self.columns
        f, k = self.far, (i + 1) % self.columns
        return float((f[j, i] * (1 - x) + f[j, k] * x) * (1 - y) + (f[j + 1, i] * (1 - x) + f[j + 1, k] * x) * y)

    def at(self, angle, t, off=0.0): return self.middle(t) + self.out(angle, t) * (self.reach(angle, t) + off)
    def height(self, z):
        """Which t is at that height, for a line that goes straight down"""
        return (z - self.a.z) / (self.b.z - self.a.z)


def drape(cloth, *bodies, frames=24, pin='held', slack=0.06, gap=0.004, stretch=15.0, bend=0.08, mass=0.2, seed=0, uneven=0.004, steps=6):
    """
    Blender's cloth, cut [slack] too long and too wide: hard to stretch and easy to bend, so that what is too much lies in folds, where limbs bend most of all. A flat start would
    stay flat, so the cloth begins [uneven].
    """
    from mathutils import noise
    group = cloth.vertex_groups[pin].index
    for v, n in [(v, v.normal.copy()) for v in cloth.data.vertices]:
        if not any(g.group == group and g.weight > 0.5 for g in v.groups): v.co += n * uneven * (1 + noise.noise(v.co * 24 + Vector((seed * 3.7, 0, 0))) * 1.6)
    for body in bodies:
        craft.modify(body, 'COLLISION')
        body.collision.thickness_outer, body.collision.cloth_friction = gap, 14
    m = craft.modify(cloth, 'CLOTH')
    s = m.settings
    s.quality, s.mass, s.tension_stiffness, s.compression_stiffness, s.shear_stiffness, s.bending_stiffness = steps, mass, stretch, stretch, stretch / 4, bend
    s.bending_damping, s.shrink_min, s.vertex_group_mass = 0.3, -slack, pin
    m.collision_settings.distance_min, m.collision_settings.collision_quality, m.collision_settings.use_self_collision = gap, 3, False
    m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
    scene = bpy.context.scene
    for frame in range(1, frames + 1): scene.frame_set(frame)
    craft.settle(cloth)
    for body in bodies: body.modifiers.remove(body.modifiers['collision'])
    scene.frame_set(1)
    return cloth


def value(x, *args): return x(*args) if callable(x) else x


def dome(radius, high, name, look, sides=8):
    """The head of a rivet"""
    return craft.lathe([(0.0, high), (radius * 0.6, high * 0.82), (radius * 0.95, high * 0.3), (radius, -high * 0.4)], name, look, sides)


def many(one, places, name):
    """Copies of a small thing at (place, direction of its z)"""
    b = bmesh.new()
    for p, n in places:
        mesh = one.data.copy()
        mesh.transform(Matrix.Translation(p) @ Vector(n).to_track_quat('Z', 'Y').to_matrix().to_4x4())
        b.from_mesh(mesh)
        bpy.data.meshes.remove(mesh)
    out = craft.from_bmesh(b, name)
    out.data.materials.clear()
    for m in one.data.materials: out.data.materials.append(m)
    bpy.data.objects.remove(one)
    return out


def edge_of(thing, columns, rows, closed, which='all'):
    """Corners of the border of a grid, as rows of places: [which]: top, bottom, left, right or all"""
    v, count = thing.data.vertices, columns if closed else columns + 1
    at = lambda i, j: v[j * count + i].co.copy()
    sides = {'top': [at(i, 0) for i in range(count)], 'bottom': [at(i, rows) for i in range(count)], 'left': [at(0, j) for j in range(rows + 1)], 'right': [at(count - 1, j) for j in range(rows + 1)]}
    if which == 'all' and not closed: return [sides['top'] + sides['right'][1:] + sides['bottom'][::-1][1:] + sides['left'][::-1][1:-1]]
    return [sides[w] for w in (('top', 'bottom') if which == 'all' else which.split())]


class Soldier(Somebody):
    belted = 0.024  # how high above the waist a coat is held

    def __init__(self, who, seed=0):
        # Skin in materials.py is tanned, reddened and dirtied on top of the tint, which was mixed for skin without all that: so it is drawn towards grey
        super().__init__({**who, 'tint': tuple(c ** 0.60 for c in who['tint'])}, seed)
        Soldier.last = self
        self.layers = {'trunk': [], 'legR': [], 'legL': [], 'armR': [], 'armL': [], 'head': []}
        self.lids = []  # (number of the piece, on which part, what covers others there)
        self.part_of_piece, self.on_head = {}, []
        self.share_of = {}  # number of a piece: how much of each place of it goes with the arm
        self.baked_by = {}  # name of a tall mesh: the lists of what is baked with it

    def piece(self, low, tall, made_of, on=None, **how):
        tall = tall if isinstance(tall, list) else list(tall)
        for t in tall: self.baked_by.setdefault(t.name, []).append(tall)
        # Only what is broad lets cloth beneath it be cut away: one looks in beside a strap that stands off the chest
        how.setdefault('margin', 0.035 if made_of in ('wool', 'linen', 'silk') else 0.060)
        if made_of != 'fur' and (on == 'head' or tall and 'hood' in tall[0].name): self.on_head += tall
        super().piece(low, tall, made_of, on, **how)
        make, first = self.low[-1], tall[0].name.split('.')[0] if tall else ''
        def made():
            p = make()
            name = p.low.name
            p.narrow = made_of in ('leather', 'wood', 'brass') and first not in ('bodice', 'buff coat', 'shaft', 'shoe', 'boot') or any(
                n in name or n in first for n in ('lapel', 'frog', 'strap', 'belt', 'girdle', 'sash', 'braid', 'cross', 'knot', 'collar', 'facing', 'sling', 'band', 'visor'))
            return p
        self.low[-1] = made

    def finish(self):
        """Hair comes after all clothes, and nothing of it grows under a hat"""
        names = {o.name for o in bpy.data.objects}
        self.hats += [t for t in self.on_head if t.name in names and len(t.data.polygons) > 60 and max(t.dimensions) > 0.12 and not any(n in t.name for n in ('plume', 'tassel', 'hair', 'strand', 'feather'))]
        super().finish()

    def bake_with(self, thing, *more):
        """Studs, badges, borders modelled on a garment that is made already: they are baked onto its low mesh"""
        for tall in self.baked_by.get(thing.name, ()): tall.extend(more)

    def _on_arm(self, c): return self.bone_of[self.tree.find_nearest(c)[2]].startswith(('arm', 'fore')) and not self._ribs(c)

    def _ribs(self, c):
        """Skin under the pit that goes more with the arm than with the chest, but belongs to its side: it looks outwards and lies on the inner side of the arm"""
        side, k = ('R', -1) if c.x < 0 else ('L', 1)
        a, e = self.at('upperarm01.' + side), self.at('lowerarm01.' + side)
        if not e.z < c.z < a.z - 0.04: return False
        axis = a.lerp(e, (a.z - c.z) / (a.z - e.z))
        return self.tree.find_nearest(c)[1].x * k > 0.15 and c.x * k < axis.x * k - 0.015

    def _pit(self, c):
        """The arm's side of the pit: skin that goes with the chest as much as with the arm, but looks at the ribs"""
        side, k = ('R', -1) if c.x < 0 else ('L', 1)
        a = self.at('upperarm01.' + side)
        return a.z - 0.20 < c.z < a.z and c.x * k > a.x * k - 0.07 and self.tree.find_nearest(c)[1].x * k < -0.25

    def _over_shoulders(self, low, gap=0.009):
        """What lies over the shoulders has few corners there, and what is beneath would come through between them: lifted until it does not. Returns how far at most, as the rays of the bake have to reach back"""
        mine = low.name.split('.')[0][4:]
        below = [t for part in ('trunk', 'armR', 'armL') for t in self.layers[part] if t.name.split('.')[0] != mine]
        if not below: return 0.0
        whole = maps.duplicate(below, 'below')
        tree = craft.tree_of(whole)
        bpy.data.objects.remove(whole)
        mesh, moved = low.data, {}
        for _ in range(4):
            push = {}
            for f in mesh.polygons:
                corners = [mesh.vertices[i].co for i in f.vertices]
                spots = [f.center, *corners, *((p + q) / 2 for p, q in zip(corners, corners[1:] + corners[:1]))]
                for c in spots:
                    skin, out, _, far = self.tree.find_nearest(c)
                    if skin is None or far > 0.10: continue
                    hit = tree.ray_cast(c + out * 0.06, -out, 0.085)[0]
                    if hit is None: continue
                    short = gap - (c - hit).dot(out)
                    if short > 0:
                        for i in f.vertices: push[i] = max(push.get(i, (0,))[0], short), out.copy()
            if not push: break
            for i, (far, out) in push.items():
                mesh.vertices[i].co += out * min(far, 0.02)
                moved[i] = moved.get(i, 0) + min(far, 0.02)
        return max(moved.values(), default=0.0)

    def _outwards(self, thing, made_of):
        """Turns a mesh that is inside out. Most things bulge away from their middle, or from the line through it if they are long; of the rest the skin beneath says where out is."""
        mesh = thing.data
        if not mesh.polygons or thing.get('lining'): return
        middle = sum((v.co for v in mesh.vertices), Vector()) / len(mesh.vertices)
        spread = np.array([v.co[:] for v in mesh.vertices]) - np.array(middle[:])
        size, ways = np.linalg.eigh(spread.T @ spread)
        axis = Vector(ways[:, 2]) if size[2] > 16 * size[1] else None
        if made_of == 'wood' and not axis: return  # boards have two sides
        def ratio(way):
            good = total = 0.0
            for f in mesh.polygons:
                w = way(f.center)
                if w: good, total = good + f.area * f.normal.dot(w), total + f.area
            return good / total if total else 0.0
        def from_middle(c): return (c - middle - axis * (c - middle).dot(axis)).normalized() if axis else (c - middle).normalized()
        def from_skin(c):
            near, way, _, far = self.tree.find_nearest(c)
            return way if near is not None and far < 0.12 else None
        out = ratio(from_middle)
        if abs(out) < 0.30: out = ratio(from_skin)
        if out < -0.20:
            print('turned outside in:', thing.name, round(out, 2))
            mesh.flip_normals()

    # --- Hair that lies close

    SHORT = 0.036  # metres: below that hair is no body of its own on a phone, but a shade and a roughness on the skin

    def _paint(self, density):
        """Skin turns into hair where there is [density]: its colour, uneven in streaks along the strands, and a rough relief"""
        data = self.body.data
        mark = data.attributes.get('cropped')
        if not mark:
            mark = data.attributes.new('cropped', 'FLOAT', 'POINT')
            m = data.materials[0]
            tree = m.node_tree
            shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
            base, rough = shader.inputs['Base Color'], shader.inputs['Roughness']
            place = M._place(tree, (1, 1, 0.45))
            streaks = M._noise(tree, place, 130, 4, 0.65)
            share = M._times(tree, M._painted(tree, 'cropped'), M._grey(tree, streaks, 0.30, 0.55, 0.78, 1.0))
            hair = tuple(self.who['hair'])
            strands = M._ramp(tree, M._noise(tree, M._place(tree, (1, 1, 0.35)), 75, 5, 0.7), (0.32, tuple(c * 0.30 for c in hair)), (0.62, tuple(c * 0.95 for c in hair)))
            mix = M._blend(tree, base.links[0].from_socket, hair, share)
            tree.links.new(strands, mix.node.inputs[7])
            tree.links.new(mix, base)
            M._rough(tree, shader, rough.links[0].from_socket if rough.links else rough.default_value, (share, 0.80))
            M._bump(tree, shader, M._times(tree, streaks, share), 0.0045, 0.9)
        for v in data.vertices:
            d = density(v.co)
            if d > 0: mark.data[v.index].value = max(mark.data[v.index].value, d)

    def cropped(self, density, long, count, flow, lift=0.20, curl=0.12, thick=0.00035, seed=0, name='stubble'):
        """
        Painted onto the skin in the colour of hair, with the thickness of many strands in the relief: one strand is a tenth of a pixel on a phone. Large renders get thousands of real ones on top.
        [density]: 0 to 1 for a place; where it falls, both thin out, so there is no line at which hair begins.
        """
        rnd = random.Random(seed + self.seed * 7)
        self._paint(density)
        def length(p):
            d = density(p)
            return long * (0.45 + 0.55 * d) * rnd.uniform(0.75, 1.1) if rnd.random() < d else 0.0
        self.put('hair', craft.coat(self.body, count, length, name, self.hair_look, flow=flow, lift=lift, curl=curl, thick=thick, seed=seed + self.seed, steps=3, where=lambda p: density(p) > 0.02))

    def brows(self, thick=0.007):
        """Painted like the rest, with strands on top for large renders"""
        eye, size = self.at('eye.L'), self.who.get('head', 1.10)
        def density(p):
            if p.y > eye.y + 0.02: return 0.0
            u = (abs(p.x) - 0.012 * size) / (0.041 * size)
            if not -0.1 < u < 1.1: return 0.0
            line = eye.z + (0.0195 + 0.0045 * math.sin(math.pi * min(1, max(0, u)) * 0.85)) * size
            return smoothly(thick, thick * 0.35, abs(p.z - line) * (1 + 0.8 * max(0, u))) * smoothly(-0.1, 0.1, u) * smoothly(1.1, 0.8, u)
        self.cropped(density, 0.007, 900, lambda p, n: (math.copysign(1, p.x), 0, 0.25), lift=0.06, curl=0.10, thick=0.00022, seed=90)

    def hair(self, long=0.055, under=None, line=0.066, **how):
        """Cropped, or all that shows below a hat: lies on the skull. Longer hair is that of Somebody."""
        if long > (self.SHORT if under is None else 0.080): return super().hair(long=long, line=line, **how)
        eye, head, top = self.at('eye.L'), self.head, self.top
        whorl = Vector((0, head.y + 0.045, top))
        def density(p):
            if p.z < head.z - 0.035: return 0.0
            back = (p.y - eye.y) / 0.19
            edge = eye.z + line - max(0, back - 0.18) * 0.30
            if back > 0.42 and abs(p.x) > 0.060: edge = min(edge, eye.z + 0.01)
            if back > 0.75: edge = min(edge, head.z - 0.015)
            return smoothly(-0.004, 0.016, p.z - edge) * smoothly(-0.03, 0.06, back)
        def comb(p, n):
            away = p - whorl
            return (away - n * away.dot(n)).normalized() + Vector((0, 0.1, -0.8))
        self.cropped(density, min(long, 0.030), 9000, comb, seed=60)

    def beard(self, long=0.05, style='full', **how):
        """[style]: full, chin, moustache, whiskers, or several with a + between. Shorter than SHORT it lies on the skin, longer ones stand out of such a one, which makes their edge soft"""
        eye, jaw = self.at('eye.L'), self.at('jaw')
        mouth = (self.at('oris05') + self.at('oris01')) / 2
        def full(p, side):
            over = mouth.z + 0.020 + max(0, side - 0.040) * 0.95
            return smoothly(0.004, -0.014, p.z - over) * smoothly(eye.y + 0.088, eye.y + 0.070, p.y) * smoothly(jaw.z - 0.120, jaw.z - 0.085, p.z)
        def moustache(p, side): return smoothly(0.005, 0.010, p.z - mouth.z) * smoothly(0.026, 0.019, p.z - mouth.z + side * 0.25) * smoothly(0.040, 0.028, side) * (p.y < eye.y + 0.03)
        def chin(p, side): return smoothly(-0.006, -0.015, p.z - mouth.z) * smoothly(0.034, 0.018, side) * (p.y < eye.y + 0.05) * smoothly(mouth.z - 0.085, mouth.z - 0.060, p.z)
        def whiskers(p, side): return full(p, side) * smoothly(0.038, 0.056, side)
        kinds = [dict(full=full, moustache=moustache, chin=chin, whiskers=whiskers)[s] for s in style.split('+')]
        def density(p):
            side = abs(p.x)
            lips = math.exp(-(side / 0.027) ** 4 - ((p.z - mouth.z) / 0.0075) ** 2)
            return max(k(p, side) for k in kinds) * (1 - lips)
        def grows(p, n):
            above = p.z > mouth.z + 0.004 and abs(p.x) < 0.045
            return (math.copysign(1.0, p.x), -0.15, -0.55) if above else (p.x * 2.5, -0.25, -1)
        self.cropped(density, min(long, 0.014), 7000, grows, lift=0.30, curl=0.18, seed=80)
        if long > self.SHORT: super().beard(long, **how)

    # --- What lies under the next thing

    def under(self, part):
        """Tree of the body and of what is worn there already"""
        bones = {'trunk': ('torso', 'hips'), 'seat': ('torso', 'hips', 'legR', 'legL'), 'legs': ('hips', 'legR', 'legL', 'shinR', 'shinL', 'footR', 'footL'), 'head': ('head',)}.get(part) or \
            {'leg': ('leg', 'shin', 'foot'), 'arm': ('arm', 'fore', 'hand')}[part[:3]]
        if part[:3] in ('leg', 'arm') and part != 'legs': bones = tuple(b + part[-1] for b in bones)
        worn = {'seat': ('trunk', 'legR', 'legL'), 'legs': ('legR', 'legL')}.get(part, (part,))
        b = bmesh.new()
        skin = part_of(self.body, lambda i, c: self.bone_of[i] in bones, 'skin')
        for t in (skin, *(t for w in worn for t in self.layers[w])): b.from_mesh(t.data)
        if part in ('trunk', 'seat'):  # not the heads of the sleeves, which would hold a plate off the shoulder blades
            bmesh.ops.delete(b, geom=[f for f in b.faces if self._on_arm(f.calc_center_median())], context='FACES')
        if part in ('legR', 'legL'):  # trousers are one piece: only the half around this leg
            side = 1 if part == 'legL' else -1
            bmesh.ops.delete(b, geom=[f for f in b.faces if f.calc_center_median().x * side < -0.004], context='FACES')
        whole = craft.from_bmesh(b, 'under')
        tree = craft.tree_of(whole)
        for t in (skin, whole): bpy.data.objects.remove(t)
        return tree

    def trunk(self, top=None, bottom=None, seat=False, **how):
        """Around chest and belly, or with [seat] down over the thighs"""
        top = self.at('clavicle.L').z if top is None else top
        bottom = self.waist.z if bottom is None else bottom
        y = self.waist.y * 0.5
        return Around(self.under('seat' if seat else 'trunk'), (0, y, top), (0, y, bottom), **how)

    def limb(self, upper, lower, side, start=0.0, end=1.0, front=FRONT, **how):
        """Around a part of a limb between two joints of the full skeleton"""
        a, b = self.at(f'{upper}.{side}'), self.at(f'{lower}.{side}')
        part = ('leg' if 'leg' in upper or 'foot' in upper else 'arm') + side
        return Around(self.under(part), a.lerp(b, start), a.lerp(b, end), front=front, reach=0.16 if part[:3] == 'arm' else 0.20, **how)

    def whole_limb(self, kind, side, front=FRONT, **how):
        """Around all of an arm or a leg, with its bend"""
        names = ('upperarm01', 'lowerarm01', 'wrist') if kind == 'arm' else ('upperleg01', 'lowerleg01', 'foot')
        return Around(self.under(kind + side), *(self.at(f'{n}.{side}') for n in names), front=front, reach=0.16 if kind == 'arm' else 0.20, **{'rows': 60, 'over': 0.05, **how})

    # --- Sheets

    def sheet_on(self, lie, name, look, high=0.0, low=1.0, span=(-180, 180), off=0.008, form=None, fine=None, columns=64, rows=36, few=(8, 4), thick=0.0022, made_of='steel', on=None, team=1.0,
                 rolled='', roll=0.0035, rivets=None, rivet=(0.006, 0.004), rivet_look=None, layer=None, extra=(), kind='armour', far=True, reach=0.014, small=1.0, lift=0.0, roll_look=None, over=None):
        """
        A plate or stiff cloth. [lie]: an Around. [span]: angles from where to where, or a function of 0 above to 1 below. [high], [low]: where it ends above and below, for each angle. [form](angle, t, s): what it stands off further, s from 0 above to 1 below;
        [fine]: the same for what only the tall mesh has. [rolled]: which borders are turned over. [rivets]: [(angle, t)]. [few]: columns and rows of the low mesh. [layer]: what it is part of for the next one.
        """
        closed = not callable(span) and span[1] - span[0] >= 359.9
        def place(u, v, detail=True, more=0.0):
            left, right = value(span, v)
            angle = left + (right - left) * u
            up, down = value(high, angle), value(low, angle)
            t = up + (down - up) * v
            far = off + more + (form(angle, t, v) if form else 0) + (fine(angle, t, v) if fine and detail else 0)
            return lie.at(angle, t, far)
        sheet = grid(place, columns, rows, name, look, closed)
        things = [sheet]
        edges = [e for w in ([rolled] if rolled else []) for e in edge_of(sheet, columns, rows, closed, w)]
        for e in edges: things.append(craft.rope(e, roll, name + ' edge', roll_look or look, closed=closed or rolled == 'all', sides=2))
        if rivets:
            spots = []
            for angle, t in rivets:
                up, down = value(high, angle), value(low, angle)
                v = (t - up) / (down - up) if down != up else 0
                p = lie.at(angle, t, off + (form(angle, t, v) if form else 0) + (fine(angle, t, v) if fine else 0) + thick)
                spots.append((p, lie.out(angle, t)))
            things.append(many(dome(*rivet, 'rivet', rivet_look or look), spots, name + ' rivets'))
        craft.modify(sheet, 'SOLIDIFY', thickness=thick, offset=1)
        craft.settle(sheet)
        things += list(extra)
        self.put(kind, *things)
        if layer: self.layers[layer].append(sheet)
        if layer == 'trunk': self.worn.append(sheet)
        if over or layer: self.lids.append((len(self.low), over or layer, sheet))
        coarse = lambda: grid(lambda u, v: place(u, v, False, thick + lift), *few, 'low ' + name, None, closed)
        if layer == 'trunk' and on is None:  # no plate of the chest goes with an arm
            belt, bare = self._shirt_weights(), lambda w: {b: x for b, x in w.items() if not b.startswith(('arm', 'fore', 'hand'))} or {'torso': 1.0}
            on = lambda p, w: belt(p, bare(w))
        self.piece(coarse, things, made_of, on, team=team, far=far, reach=reach, small=small)
        return sheet

    def fitted(self, name, look, keep, cuts=(), off=0.008, smooth=8, detail=None, triangles=700, made_of='wool', on=None, team=1.0, thick=0.004, layers=(), levels=2, kind='cloth', covers=None, far=True, small=1.0, reach=0.018, falls=None, lid=False):
        """
        Cut from the body's own surface along [cuts] (place, normal of what goes, which faces), smoothed until no muscle shows, and lifted off. [detail](place, normal) moves the tall mesh along its normal:
        quilting, creases. [keep]: bones, or a function of (bone, middle of the face). [falls]: lets it fall by the cloth simulation: dict(pins=function of the place, and what drape() takes).
        """
        b = bmesh.new()
        b.from_mesh(self.body.data)
        b.faces.ensure_lookup_table()
        both = layers and layers[0] in ('trunk', 'armR', 'armL')
        if both:  # how much of each spot goes with the arm, as the skin it is cut from
            arm_of = b.verts.layers.float.new('arm')
            for v, w in zip(b.verts, self.rows): v[arm_of] = sum(x for bone, x in w.items() if bone.startswith(('arm', 'fore', 'hand'))) / (sum(w.values()) or 1)
        mine = keep if callable(keep) else lambda bone, c: bone in keep
        bmesh.ops.delete(b, geom=[f for f in b.faces if not mine(self.bone_of[f.index], f.calc_center_median())], context='FACES')
        for place, normal, *which in cuts: cut(b, Vector(place), Vector(normal), which[0] if which else None)
        bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context='VERTS')
        b.normal_update()
        for v, n in [(v, v.normal.copy()) for v in b.verts]: v.co += n * value(off, v.co)
        thing = craft.from_bmesh(b, name)
        thing.data.materials.clear()
        thing.data.materials.append(look)
        craft.modify(thing, 'SMOOTH', factor=0.5, iterations=smooth)
        craft.settle(thing)
        tree = self.tree
        for v in thing.data.vertices:  # smoothing draws it in where the body is round
            p, n, _, far_ = tree.find_nearest(v.co)
            least = value(off, v.co)
            if (v.co - p).dot(n) < least: v.co = p + n * least
        craft.modify(thing, 'SMOOTH', factor=0.4, iterations=2)
        craft.settle(thing)
        if falls:
            count = len(thing.data.vertices)
            craft.modify(thing, 'SUBSURF', levels=falls.get('levels', 1))
            craft.settle(thing)
            held = thing.vertex_groups.new(name='held')
            for v in thing.data.vertices:
                k = falls['pins'](v.co)
                if k > 0: held.add([v.index], min(1.0, k), 'REPLACE')
            bare = maps.thin(part_of(self.body, lambda i, c: self.bone_of[i] not in ('handR', 'handL', 'head'), 'bare'), 9000)
            drape(thing, bare, seed=self.seed, **{k: falls[k] for k in ('frames', 'slack', 'gap', 'stretch', 'bend', 'mass', 'uneven', 'steps') if k in falls})
            bpy.data.objects.remove(bare)
            thing.vertex_groups.remove(thing.vertex_groups['held'])
            craft.modify(thing, 'SMOOTH', factor=0.5, iterations=falls.get('calm', 1))
            craft.settle(thing)
        low = self.sheet(thing, thick * 0.8)
        low.data.uv_layers[0].name = 'atlas'
        if both: on = self._by_origin(thing, layers[0], on)
        craft.modify(thing, 'SUBSURF', levels=levels - (falls.get('levels', 1) if falls else 0))
        craft.settle(thing)
        if detail:
            for v, n in [(v, v.normal.copy()) for v in thing.data.vertices]: v.co += n * detail(v.co, n)
        craft.modify(thing, 'SOLIDIFY', thickness=thick, offset=1)
        craft.settle(thing)
        self.put(kind, thing)
        for l in layers: self.layers[l].append(thing)
        self.worn.append(thing)
        if covers: self.covers.append(covers)
        self.last = [thing]
        if layers: self.part_of_piece[len(self.low)] = layers
        if lid: self.lids.append((len(self.low), layers[0], thing))
        gusset = '' if not both else layers[0][-1] if layers[0] != 'trunk' and name.startswith('sleeve') else 'RL' if layers[0] == 'trunk' else ''
        self.piece(lambda: self._closed_at_joint(maps.thin(low, triangles), gusset), self.last, made_of, on, team=team, far=far, small=small, reach=reach)
        return thing

    def _closed_at_joint(self, low, sides):
        """
        A gusset: from where a sleeve begins, or from an armhole, to the joint of the shoulder, which stays where it is however the arm is lifted. Else one looks into the coat under a lifted arm.
        """
        if not sides: return low
        b = bmesh.new()
        b.from_mesh(low.data)
        layer = b.loops.layers.uv.get('atlas')
        rest, rims = {e for e in b.edges if e.is_boundary}, []
        while rest:
            rim, edge = set(), [rest.pop()]
            while edge:
                e = edge.pop()
                rim.add(e)
                for v in e.verts:
                    for f in v.link_edges:
                        if f in rest: rest.discard(f), edge.append(f)
            rims.append(rim)
        for side in sides:
            joint = self.at('upperarm01.' + side)
            for rim in rims:
                places = [v.co for e in rim for v in e.verts]
                middle = sum(places, Vector()) / len(places)
                if (middle - joint).length > 0.16 or abs(middle.x) < abs(joint.x) * 0.5 or len(rim) < 5: continue
                apex = b.verts.new(joint)
                for e in rim:
                    l = e.link_loops[0]
                    one, two = l.vert, l.link_loop_next.vert
                    uv = (l[layer].uv.copy(), l.link_loop_next[layer].uv.copy()) if layer else None
                    f = b.faces.new((two, one, apex))
                    f.material_index = l.face.material_index
                    if uv:
                        for c, at in zip(f.loops, (uv[1], uv[0], (uv[0] + uv[1]) / 2)): c[layer].uv = at
        b.normal_update()
        b.to_mesh(low.data)
        b.free()
        return low

    def _by_origin(self, thing, part, on):
        """
        Weights of a garment by the skin that it was cut from. What is nearest to the side of a coat is the arm that hangs there, which would drag it along when it is lifted.
        A sleeve goes with its arm from the pit on, where skin is shared with the chest.
        """
        from mathutils.kdtree import KDTree
        if 'arm' not in thing.data.attributes: return on
        shares, kd = [d.value for d in thing.data.attributes['arm'].data], KDTree(len(thing.data.vertices))
        for v in thing.data.vertices: kd.insert(v.co, v.index)
        kd.balance()
        def from_skin(p):
            near = kd.find_n(p, 3)
            return sum(shares[i] / (d + 0.002) for _, i, d in near) / sum(1 / (d + 0.002) for _, i, d in near)
        self.share_of[len(self.low)] = from_skin
        def own(p, w):
            share = from_skin(p)
            side = 'R' if p.x < 0 else 'L'
            pit = self.at('upperarm01.' + side)
            if part != 'trunk' and self.tree.find_nearest(p)[1].x * (1 if side == 'L' else -1) < -0.15: share = max(share, smoothly(pit.z - 0.02, pit.z - 0.07, p.z))
            arms = {b: x for b, x in w.items() if b.startswith(('arm', 'fore', 'hand'))}
            rest = {b: x for b, x in w.items() if b not in arms}
            if part == 'trunk' and share < 0.02: arms = {}
            a, r = sum(arms.values()), sum(rest.values())
            out = {b: x / r * (1 - share) for b, x in rest.items()} if r else {'torso': 1 - share}
            for b, x in (arms.items() if a else (('arm' + side, 1.0),)): out[b] = out.get(b, 0) + share * (x / a if a else 1)
            return {b: x for b, x in out.items() if x > 0}
        if on is None: return own
        if not callable(on): return on
        return lambda p, w, sleeve=None: on(p, own(p, w))

    def _coarse(self, thing, columns, rows, few, closed, name, lift):
        """The same sheet after it has fallen, with fewer rows and columns: each corner in the middle of what it stands for"""
        count = columns if closed else columns + 1
        n = np.empty(len(thing.data.vertices) * 3, np.float32)
        thing.data.vertices.foreach_get('co', n)
        p = n.reshape(rows + 1, count, 3)
        thing.data.vertices.foreach_get('normal', n2 := np.empty(len(n), np.float32))
        q = n2.reshape(rows + 1, count, 3)
        wide = max(1, columns // few[0] // 3)
        def place(u, v):
            j, i = round(v * rows), round(u * columns)
            ring = [(i + k) % count if closed else min(count - 1, max(0, i + k)) for k in range(-wide, wide + 1)]
            rows_ = [min(rows, max(0, j + k)) for k in ((-1, 0, 1) if 0 < j < rows else (0,))]
            part = p[np.ix_(rows_, ring)].reshape(-1, 3).mean(0) if closed or 0 < i < count - 1 else p[rows_, i].mean(0)
            return Vector(part) + Vector(q[j, i % count]) * lift
        return grid(place, *few, name, None, closed)

    def fallen(self, name, look, place, columns, rows, few, closed=False, pins=None, bodies=None, frames=30, stiff=8, gap=0.006, shrink=0.0, thick=0.004, made_of='wool', on=None, team=1.0, kind='cloth',
               layers=(), smooth=1, levels=1, trim=None, far=True, mass=0.3, small=1.0, reach=0.020, detail=None, over=None):
        """Cloth that Blender lets fall. [place](u, v): as it is cut and held, [pins](u, v): share with which it is held. [trim]: [(from v, to v, look, team)] borders of other cloth. [over]: what must not look through it"""
        cloth = grid(place, columns, rows, name, look, closed)
        count = columns if closed else columns + 1
        held = cloth.vertex_groups.new(name='held')
        for j in range(rows + 1):
            for i in range(count):
                k = (1.0 if j == 0 else 0.0) if pins is None else pins(i / columns, j / rows)
                if k > 0: held.add([j * count + i], k, 'REPLACE')
        if frames: craft.drape(cloth, *bodies, frames=frames, pin='held', stiff=stiff, gap=gap, shrink=shrink, mass=mass)
        if smooth:
            craft.modify(cloth, 'SMOOTH', factor=0.5, iterations=smooth)
            craft.settle(cloth)
        if over:  # nothing of it may look through
            under = maps.duplicate(over, 'under')
            tree = craft.tree_of(under)
            bpy.data.objects.remove(under)
            for turn in range(3):
                cloth.data.update()
                for v, n in [(v, v.normal.copy()) for v in cloth.data.vertices]:
                    hit = tree.ray_cast(v.co + n * 0.060, -n, 0.067)[0]
                    if hit: v.co = hit + n * 0.0075
                if turn < 2:
                    craft.modify(cloth, 'SMOOTH', factor=0.5, iterations=1)
                    craft.settle(cloth)
        low = self._coarse(cloth, columns, rows, few, closed, 'low ' + name, thick)
        low.hide_render = True
        borders = []
        for a, e, border_look, border_team in trim or ():
            b = bmesh.new()
            b.from_mesh(cloth.data)
            b.faces.ensure_lookup_table()
            bmesh.ops.delete(b, geom=[f for f in b.faces if not a <= (f.index // columns + 0.5) / rows <= e], context='FACES')
            b.normal_update()
            for v, n in [(v, v.normal.copy()) for v in b.verts]: v.co += n * 0.0035
            border = craft.from_bmesh(b, name + ' trim')
            border.data.materials.clear()
            border.data.materials.append(border_look)
            borders.append(border)
        for t in (cloth, *borders):
            craft.modify(t, 'SUBSURF', levels=levels)
            craft.settle(t)
            if detail:
                for v, n in [(v, v.normal.copy()) for v in t.data.vertices]: v.co += n * detail(v.co, n)
            craft.modify(t, 'SOLIDIFY', thickness=thick, offset=1)
            craft.settle(t)
        things = [cloth, *borders]
        self.put(kind, *things)
        for l in layers: self.layers[l].append(cloth)
        self.worn.append(cloth)
        # unit.py writes the team of a piece from a number or from a function of the face
        teams = [next((m for a, e, _, m in trim or () if a <= (i // few[0] + 0.5) / few[1] <= e), value(team, (i % few[0] + 0.5) / few[0], (i // few[0] + 0.5) / few[1])) for i in range(few[0] * few[1])]
        by = lambda f: teams[f.index]
        self.piece(lambda: low, things, made_of, on, team=by, far=far, reach=reach, small=small)
        return cloth

    def pieces(self, triangles=4100):
        """Without what lies wholly under something else, which would only shine through where low meshes cut across corners. What is half covered is drawn in."""
        out = super().pieces(triangles)
        first = len(out) - len(self.low)
        for i, parts in self.part_of_piece.items():
            if parts[0].startswith('leg'): out[first + i].legs = True
            if parts[0].startswith('arm'): out[first + i].arm = True
            elif i in self.share_of: out[first + i].on_arm, out[first + i].sides = (lambda c, share=self.share_of[i]: share(c) > 0.5), parts[0] == 'trunk'
            else: out[first + i].on_arm = self._on_arm
        for p in out[first:]:
            self._outwards(p.low, p.made_of)
            for t in p.tall:
                if p.made_of != 'fur' and 60 < len(t.data.polygons) < 60000: self._outwards(t, p.made_of)
        for p in out[first:]:
            if p.low.name.split('.')[0] in ('low hood collar', 'low cape', 'low aventail', 'low mail', 'low livery collar', 'low band', 'low fold collar'): p.reach = max(p.reach, self._over_shoulders(p.low) / 1.1 + 0.008)
        # Thinned skin spans the hollow between chin and chest, and would come through a collar there
        skin = craft.tree_of(out[0].low)
        for p in out[first:]:
            if p.low.name.split('.')[0] not in ('low collar', 'low mail collar', 'low band collar'): continue
            for v in p.low.data.vertices:
                axis = Vector((0, self.neck.y + 0.004, v.co.z))
                way = v.co - axis
                far = way.length
                if far < 0.02: continue
                way /= far
                hit = skin.ray_cast(axis + way * 0.20, -way, 0.20)[0]
                if hit is not None and (hit - axis).length + 0.006 > far and (hit - axis).length < far + 0.05: v.co = axis + way * ((hit - axis).length + 0.006)
        # For pictures: skin only where it is seen, or feet look through shoes
        shown = part_of(self.body, lambda i, c: not self.hidden(i, c), 'skin shown')
        shown.data.materials.append(self.body.data.materials[0])
        self.body.name = 'low skin whole'
        self.put('body', shown)
        first = len(out) - len(self.low)
        for i, parts in self.part_of_piece.items():
            if hasattr(self, 'hem') and parts[0].startswith('leg'):  # trousers give way to the skirt of a coat, as thighs do
                low = out[first + i].low
                for v, n in [(v, v.normal.copy()) for v in low.data.vertices]: v.co -= n * 0.024 * smoothly(self.hem - 0.05, self.hem + 0.04, v.co.z) * smoothly(self.waist.z + 0.02, self.waist.z - 0.05, v.co.z)
            lids = [t for j, part, t in self.lids if j > i and part in parts]
            # Where a sleeve begins, under the body of the coat: only what nearly touches, as an arm is lifted from the side it hangs at
            near = [t for j, part, t in self.lids if part == 'trunk' and j > i] + self.layers['trunk'][:1] if parts[0].startswith('arm') else []
            if not lids and not near: continue
            low = out[first + i].low
            trees = []
            for things, far in ((lids, 0.060), (near, 0.016)):
                if not things: continue
                over = maps.duplicate(things, 'over')
                trees.append((craft.tree_of(over), far))
                bpy.data.objects.remove(over)
            b = bmesh.new()
            b.from_mesh(low.data)
            b.normal_update()
            under = {}
            def beside(hit, way):
                """Behind what was met is the chest: the arm hangs next to it and does not begin beneath it"""
                q = hit + way * 0.030
                skin, out_ = self.tree.find_nearest(q)[:2]
                return skin is not None and (q - skin).dot(out_) < 0
            for v in b.verts:
                hits = [tree.ray_cast(v.co - v.normal * 0.012, v.normal, far)[0] for tree, far in trees]
                under[v] = any(h is not None and not (parts[0].startswith('arm') and beside(h, v.normal)) for h in hits)
            gone = [f for f in b.faces if all(under[v] for v in f.verts) and all(under[v] for w in f.verts for e in w.link_edges for v in e.verts)]
            for v, yes in under.items():
                if yes: v.co -= v.normal * 0.012
            bmesh.ops.delete(b, geom=gone, context='FACES')
            b.to_mesh(low.data)
            b.free()
        return out

    def girdle(self, look, wide=0.032, down=0.018, buckle=None, off=0.006, team=1.0, made_of='leather', thick=0.005, strap=None, tilt=0.0, few=18, name='girdle'):
        """A belt over everything worn so far. [strap]: its end hangs down by so much; [tilt]: lower on one side"""
        lie = self.trunk(top=self.waist.z + 0.06, bottom=self.waist.z - 0.10, seat=True, bridge=40, smooth=10)
        z = self.waist.z - down
        mid = lambda a: lie.height(z - tilt * math.sin(math.radians(a)))
        half = wide / 2 / lie.long
        extra = []
        front = lie.at(0, mid(0), off + thick)
        if buckle:
            ring = craft.rope([front + Vector((x * wide * 0.62, -0.003, y * wide * 0.72)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 0.0035, 'buckle', buckle, closed=True, sides=2)
            extra += [ring, craft.rope([front + Vector((-wide * 0.6, -0.005, 0)), front + Vector((wide * 0.6, -0.006, 0))], 0.0025, 'tongue', buckle, sides=1)]
        if strap:
            path = [front + Vector((0.020 + 0.012 * min(1, t * 3), -0.008 - 0.004 * t, -strap * t)) for t in (0, 0.2, 0.45, 0.7, 1.0)]
            extra.append(craft.strap(path, [Vector((0, -1, 0.1))] * 5, wide * 0.8, 0.004, 'strap end', look))
        self.sheet_on(lie, name, look, high=lambda a: mid(a) - half, low=lambda a: mid(a) + half, off=off, columns=72, rows=4, few=(few, 1), thick=thick, made_of=made_of, on='hips', team=team, extra=extra, kind='belt', reach=0.012)
        self.worn.append(self.parts['belt'][-1 - len(extra)])
        return front

    def knob(self, name, look, center, pole, front, part, spread=70.0, off=0.008, form=None, columns=40, rows=22, few=(8, 3), thick=0.0024, made_of='steel', on=None, team=1.0, rolled=True, roll=0.0035, rivets=None, reach=0.20, smooth=1.0,
             least=0.04, extra=(), small=1.0, kind='armour', over=None, most=0.16, bake=0.014):
        """
        A plate like a bowl over a shoulder, an elbow or a knee: [pole]: which way its middle looks, [front]: where angle 0 is, [spread](angle): how many degrees from the middle to its edge,
        [form](angle, s): what it stands off further, s from 0 in the middle to 1 at the edge
        """
        tree, c = self.under(part), Vector(center)
        z = Vector(pole).normalized()
        x = (Vector(front) - z * Vector(front).dot(z)).normalized()
        y = z.cross(x)
        N, K = 36, 12
        table = np.zeros((K + 1, N))
        for k in range(K + 1):
            for i in range(N):
                a, b = 2 * math.pi * i / N, math.radians(110 * k / K)
                way = z * math.cos(b) + (x * math.cos(a) + y * math.sin(a)) * math.sin(b)
                hit = tree.ray_cast(c + way * reach, -way, reach)[0]
                table[k, i] = min(most, (hit - c).length) if hit else np.nan
        mean = np.nanmean(table)
        table = np.maximum(np.where(np.isnan(table), mean, table), least)
        for _ in range(round(6 * smooth)):
            table = (np.roll(table, 1, 1) + np.roll(table, -1, 1) + 2 * table) / 4
            table[1:-1] = (table[:-2] + table[2:] + 2 * table[1:-1]) / 4
            table[0] = table[0].mean()
        def far(angle, degrees):
            k, i = min(K - 1e-6, degrees / 110 * K), (angle % 360) / 360 * N
            k0, i0 = int(k), int(i)
            dk, di = k - k0, i - i0
            at = lambda kk, ii: table[kk, ii % N]
            return float((at(k0, i0) * (1 - di) + at(k0, i0 + 1) * di) * (1 - dk) + (at(k0 + 1, i0) * (1 - di) + at(k0 + 1, i0 + 1) * di) * dk)
        def place(u, v, more=0.0):
            angle = -180 + 360 * u
            s = 0.04 + 0.96 * v
            degrees = value(spread, angle) * s
            a, b = math.radians(angle), math.radians(degrees)
            way = z * math.cos(b) + (x * math.cos(a) + y * math.sin(a)) * math.sin(b)
            return c + way * (far(angle, min(109, degrees)) + off + more + (form(angle, s) if form else 0))
        plate = grid(place, columns, rows, name, look, True)
        b = bmesh.new()
        b.from_mesh(plate.data)
        bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary and (e.verts[0].co - place(0.5, 0)).length < 0.03], sides=0)
        b.to_mesh(plate.data)
        b.free()
        things = [plate]
        if rolled: things.append(craft.rope([place(i / columns, 1) for i in range(columns)], roll, name + ' edge', look, closed=True, sides=2))
        if rivets: things.append(many(dome(0.0055, 0.004, 'rivet', look), [(place(a / 360 + 0.5, s, thick), place(a / 360 + 0.5, s, 0.02) - place(a / 360 + 0.5, s)) for a, s in rivets], name + ' rivets'))
        self._thicken(plate, thick)
        things += list(extra)
        self.put(kind, *things)
        if over: self.lids.append((len(self.low), over, plate))
        def coarse():
            out = grid(lambda u, v: place(u, v if v else -0.041, thick), *few, 'low ' + name, None, True)
            craft.modify(out, 'WELD', merge_threshold=0.004)
            return craft.settle(out)
        self.piece(coarse, things, made_of, on, team=team, reach=bake, small=small)
        return place

    def taut(self, look, shoulder='R', wide=0.040, made_of='leather', team=1.0, low=-0.03, on='torso', name='sling', off=0.006, few=22, thick=0.005, arms=False, aside=0.52, hip=0.165, kind='belt', fine=None):
        """Over one shoulder and down to the other hip, drawn tight: across every hollow it goes the short way"""
        s = -1 if shoulder == 'R' else 1
        up = self.at('upperarm01.' + shoulder)
        a = Vector((up.x * aside, self.neck.y + 0.01, up.z + 0.06))
        b = Vector((-s * hip, self.waist.y, self.waist.z + low))
        axis = (a - b).cross(Vector((0, 1, 0))).normalized()
        trees = [self.under('trunk')] + ([self.under('arm' + shoulder)] if arms else [])
        c = (a + b) / 2
        x = (a - b).normalized()
        y = axis.cross(x)
        flat = []
        for shift in (-wide * 0.45, 0, wide * 0.45):
            for i in range(96):
                t = 2 * math.pi * i / 96
                way = x * math.cos(t) + y * math.sin(t)
                for tree in trees:
                    hit = tree.ray_cast(c + axis * shift + way * 0.6, -way, 0.6)[0]
                    if hit: flat.append(((hit - c).dot(x), (hit - c).dot(y)))
        flat = sorted(set((round(p, 5), round(q, 5)) for p, q in flat))
        def half(points):
            out = []
            for p in points:
                while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0: out.pop()
                out.append(p)
            return out[:-1]
        hull = half(flat) + half(flat[::-1])
        steps = [0.0]
        for p, q in zip(hull, hull[1:] + hull[:1]): steps.append(steps[-1] + math.dist(p, q))
        def around(u):
            want = (u % 1.0) * steps[-1]
            j = min(len(hull) - 1, int(np.searchsorted(steps, want, 'right')) - 1)
            k = (want - steps[j]) / max(1e-9, steps[j + 1] - steps[j])
            p, q = hull[j], hull[(j + 1) % len(hull)]
            return Vector((p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k))
        def place(u, v, more=0.0):
            p = sum((around(u + d) for d in (-0.012, 0, 0.012)), Vector((0, 0))) / 3
            way = (around(u + 0.01) - around(u - 0.01)).normalized()
            out = Vector((way.y, -way.x))
            p = p + out * (off + more)
            return c + x * p.x + y * p.y + axis * wide * (0.5 - v)
        # Looks outwards whichever shoulder it is
        probe = (place(0.01, 0.5) - place(0, 0.5)).cross(place(0, 0.6) - place(0, 0.4))
        turn = 1 if probe.dot(place(0, 0.5) - c) < 0 else -1
        band = grid(lambda u, v: place(u if turn > 0 else 1 - u, v, fine(u, v) if fine else 0), 96, 4, name, look, True)
        self._thicken(band, thick)
        self.put(kind, band)
        self.worn.append(band)
        if made_of != 'leather' or wide > 0.05: self.lids.append((len(self.low), 'trunk', band))
        self.piece(lambda: grid(lambda u, v: place(u if turn > 0 else 1 - u, v, thick), few, 1, 'low ' + name, None, True), [band], made_of, on, team=team, reach=0.014)
        return lambda u, v=0.5, more=0.0: place(u, v, more)

    # --- Garments that many wear

    def arm_cuts(self, share, collar=None):
        """Where a sleeve ends: a share of the way, 0 at the shoulder, 1 at the elbow, 2 at the wrist. For the cuts of fitted()"""
        out = []
        for s in 'RL':
            a, e, w = (self.at(n + s) for n in ('upperarm01.', 'lowerarm01.', 'wrist.'))
            sign = 1 if s == 'L' else -1
            if share <= 1: out.append((a.lerp(e, share), (e - a).normalized(), lambda c, k=sign, a=a, e=e: c.x * k > a.x * k - 0.03 and c.z > e.z - 0.02
                                 and (c.z > a.z - 0.05 or self._on_arm(c))))  # not the side of the chest
            else: out.append((e.lerp(w, share - 1), (w - e).normalized(), lambda c, k=sign, e=e: c.x * k > e.x * k - 0.07 and c.z < e.z + 0.07))
        return out

    def neck_cut(self, up=0.012, lean=0.35): return (self.neck + Vector((0, 0, up)), Vector((0, -lean, 1)).normalized(), lambda c: abs(c.x) < 0.17)

    def hose(self, looks, teams=(1.0, 1.0), top=0.0, made_of='wool', triangles=620, wrinkles=1.0, bottom=-0.012):
        """Close-fitting, each leg a piece of its own, with creases under the knee and above the ankle. [looks], [teams]: right, left"""
        from mathutils import noise
        for s, look, team in zip('RL', looks, teams):
            k, f, sign = self.at('lowerleg01.' + s), self.at('foot.' + s), 1 if s == 'L' else -1
            def crease(c, n, k=k, f=f):
                out = 0.0
                for z, wide, deep in ((k.z - 0.045, 0.05, 0.0065), (f.z + 0.065, 0.055, 0.0085), (k.z + 0.34, 0.07, 0.006)):
                    e = math.exp(-((c.z - z) / wide) ** 2)
                    if e > 0.03: out += wrinkles * e * deep * (noise.noise(Vector((c.x * 9, c.y * 9, c.z * 52 + c.x * 14 * sign))) * 1.5 - 0.1)
                return out
            self.fitted('hose ' + s, look, lambda b, c, s=s, sign=sign: b in ('hips', 'leg' + s, 'shin' + s, 'foot' + s) and c.x * sign > -0.004,
                        cuts=[(self.waist + Vector((0, 0, top)), (0, 0, 1)), ((0, 0, 0), (-sign, 0, 0)), ((0, 0, f.z + bottom), (0, 0, -1))], off=0.005, smooth=6, detail=crease, triangles=triangles, thick=0.002,
                        team=team, made_of=made_of, layers=('leg' + s,))
        self.covers.append(({'hips', 'legR', 'legL', 'shinR', 'shinL'}, 'all'))

    def trousers(self, look, ease=(0.012, 0.028), bottom=0.005, slack=0.08, top=0.0, team=1.0, triangles=1150, made_of='wool', gathered=False, look_of=None, widen=(0.88, 0.42)):
        """Loose, as Blender's cloth falls. [ease]: how far off at the hip and at the shin; [bottom]: above the ankle; [gathered]: bound at their lower end; [widen]: between which heights they get wide, as what lies under the skirt of a coat must not push it apart"""
        f = min(self.at('foot.R').z, self.at('foot.L').z)
        end = f + bottom
        def off(c): return ease[0] + (ease[1] - ease[0]) * smoothly(*widen, c.z)
        def pins(c): return 1.0 if c.z > self.waist.z - 0.05 + top else (1.0 if gathered else 0.5) if c.z < end + 0.018 else 0
        thing = self.fitted('trousers', look, lambda b, c: b in ('hips', 'legR', 'legL', 'shinR', 'shinL', 'footR', 'footL'), cuts=[(self.waist + Vector((0, 0, top)), (0, 0, 1)), ((0, 0, end), (0, 0, -1))],
                            off=(lambda c: off(c) if c.z > end + 0.05 else 0.010 + (off(c) - 0.010) * (c.z - end) / 0.05) if gathered else off, smooth=5, falls=dict(pins=pins, slack=slack, frames=26), triangles=triangles, thick=0.003,
                            team=team, made_of=made_of, layers=('legR', 'legL'))
        self.covers.append(({'hips', 'legR', 'legL', 'shinR', 'shinL'}, 'above', end + 0.03))
        return thing

    def sleeves(self, look, to=1.92, ease=0.016, slack=0.10, team=1.0, triangles=430, made_of='wool', cuff=0.04, detail=None, start=0.085, looks=None, teams=None, thick=0.003, gathered=True, near=0.005):
        """Loose ones. [near]: how far off at the shoulder; the body of the garment covers where they begin, or they lie over its edge if it is more than that"""
        for i, s in enumerate('RL'):
            a, e, w = (self.at(n + s) for n in ('upperarm01.', 'lowerarm01.', 'wrist.'))
            sign = 1 if s == 'L' else -1
            end = e.lerp(w, to - 1)
            def pins(c): return 1.0 if c.x * sign < a.x * sign - 0.005 else (1.0 if gathered else 0.4) * (1 - smoothly(cuff * 0.8, cuff * 1.5, (c - end).dot((e - w).normalized()))) if c.z < e.z + 0.03 else 0
            def off(c):
                here = near + (ease - near) * smoothly(0.02, 0.12, (c - a).dot((e - a).normalized()))
                return here if not gathered else min(here, 0.007 + (ease - 0.007) * smoothly(0.0, 0.06, (c - end).dot((e - w).normalized())))
            self.fitted('sleeve ' + s, looks[i] if looks else look, lambda b, c: b in ('arm' + s, 'fore' + s, 'hand' + s) and not self._ribs(c) or b == 'torso' and (c.x * sign > a.x * sign - start and c.z > a.z - 0.03 or self._pit(c)),
                        cuts=[(end, (w - e).normalized(), lambda c: c.z < e.z + 0.05 and c.x * sign > e.x * sign - 0.07)], off=off, smooth=5, falls=dict(pins=pins, slack=slack, frames=24), triangles=triangles, thick=thick,
                        layers=('arm' + s,), team=teams[i] if teams else team, made_of=made_of, detail=detail)
        self.covers.append(({'armR', 'armL', 'foreR', 'foreL'}, to))
        if near < 0.010: self._tuck(self.parts['cloth'][-2:])

    def _tuck(self, sleeves):
        """What of a sleeve lies over chest and shoulder goes under the body of the garment"""
        if not self.layers['trunk']: return
        over = maps.duplicate([self.layers['trunk'][-1]], 'over')
        tree = craft.tree_of(over)
        bpy.data.objects.remove(over)
        both = [(s, t) for s, sleeve in zip('RL', sleeves) for t in (sleeve, bpy.data.objects.get(sleeve.name + ' sheet')) if t]  # the low mesh is made from the second
        for s, sleeve in both:
            a, e = self.at('upperarm01.' + s), self.at('lowerarm01.' + s)
            sleeve.data.update()
            for v, n in [(v, v.normal.copy()) for v in sleeve.data.vertices]:
                along = (v.co - a).dot(e - a) / (e - a).length_squared
                skin, way, face = self.tree.find_nearest(v.co)[:3]
                if along > 0.07 and self.bone_of[face] != 'torso': continue
                hit, normal, _, far = tree.find_nearest(v.co, 0.05)
                if hit is None: continue
                normal = normal if normal.dot(way) > 0 else -normal  # cloth has an inner side too
                if (v.co - hit).dot(normal) > -0.009: v.co = skin + way * min(0.006 if n.dot(way) > 0 else 0.003, max(0.002, (hit - skin).dot(way) - 0.006))
            sleeve.data.update()

    def bodice(self, look, bottom=-0.02, off=0.012, smooth=12, detail=None, team=1.0, made_of='wool', triangles=760, sleeve=0.10, neck=0.010, thick=0.004, lean=0.35, name='bodice', hide=True, falls=None, lid=False):
        """What covers the trunk, from the neck to below the belt"""
        out = self.fitted(name, look, ('torso', 'hips', 'legR', 'legL', 'armR', 'armL') if sleeve <= 1 else ('torso', 'hips', 'legR', 'legL', 'armR', 'armL', 'foreR', 'foreL', 'handR', 'handL'),
                          cuts=[(self.waist + Vector((0, 0, bottom)), (0, 0, -1)), self.neck_cut(neck, lean), *self.arm_cuts(sleeve)], off=off, smooth=smooth, detail=detail, triangles=triangles, thick=thick,
                          layers=('trunk',), team=team, made_of=made_of, on=self._shirt_weights(), falls=falls, lid=lid)
        if hide: self.covers.append(({'torso'}, sleeve))
        return out

    def parts_of_last(self, *things):
        """Baked onto the low mesh that was made last: studs, stitches, buttons"""
        self.last.extend(things)

    def fitted_sleeves(self, look, to=1.92, off=0.014, detail=None, team=1.0, teams=None, looks=None, made_of='linen', triangles=430, thick=0.005, smooth=8, start=0.035):
        """Stiff ones that do not fall: quilted, or of leather. The bodice has to reach a quarter down the upper arm, as they begin at the shoulder"""
        for i, s in enumerate('RL'):
            a, e, w = (self.at(n + s) for n in ('upperarm01.', 'lowerarm01.', 'wrist.'))
            sign = 1 if s == 'L' else -1
            end = e.lerp(w, to - 1)
            self.fitted('sleeve ' + s, looks[i] if looks else look, lambda b, c: b in ('arm' + s, 'fore' + s, 'hand' + s) and not self._ribs(c) or b == 'torso' and (c.x * sign > a.x * sign - start and c.z > a.z - 0.02 or self._pit(c)),
                        cuts=[(end, (w - e).normalized(), lambda c: c.z < e.z + 0.05 and c.x * sign > e.x * sign - 0.07)], off=off, smooth=smooth, detail=detail, triangles=triangles, thick=thick, layers=('arm' + s,),
                        team=teams[i] if teams else team, made_of=made_of)
        self.covers.append(({'armR', 'armL', 'foreR', 'foreL'}, to))

    def quilted(self, wide=0.042, deep=0.007, axis='down'):
        """For detail: channels stuffed with wool or cotton, down the trunk and along the arms"""
        ways = [(self.at('upperarm01.' + s), self.at('lowerarm01.' + s), self.at('wrist.' + s), 1 if s == 'L' else -1) for s in 'RL']
        def d(c, n):
            for a, e, w, sign in ways:
                if c.x * sign > a.x * sign - 0.01 and (c - a).dot((e - a).normalized()) > 0.03:
                    p, q = (a, e) if (c - e).dot((w - e).normalized()) < 0 else (e, w)
                    far = (c - p).dot((q - p).normalized()) + (0 if p is a else (e - a).length)
                    return deep * (abs(math.sin(math.pi * far / wide)) ** 0.6 - 0.6)
            x = math.atan2(c.x, -(c.y - self.waist.y)) * 0.155 if axis == 'down' else c.z
            return deep * (abs(math.sin(math.pi * x / wide)) ** 0.6 - 0.6)
        return d

    def tails(self, look, long=0.30, top=-0.01, flare=0.25, folds=7, deep=0.05, span=(-180, 180), columns=84, rows=18, few=(18, 4), team=1.0, made_of='wool', trim=None, thick=0.004, seat=True,
              name='tails', stiff=8, back=0.05, off=0.010, on='hang', frames=28, small=1.0, kind='skirt', hem=True, uneven=None, gap=0.011):
        """Skirts of a coat, doublet or mail shirt, from the belt down. [span]: angles; open in front if it does not go all around. [folds]: how many, [deep]: how deep they begin"""
        closed = span[1] - span[0] >= 359.9
        z = self.waist.z + top
        lie = self.trunk(top=self.waist.z + 0.10, bottom=min(self.waist.z - 0.10, z - long), seat=seat, bridge=30)
        t = lie.height(z)
        k = self.seed * 1.7
        def place(u, v):
            angle = span[0] + (span[1] - span[0]) * u
            a = math.radians(angle)
            r = max(lie.reach(angle, x) for x in (t, *(lie.height(z - long * v * k / 4) for k in range(1, 5)))) + off
            wave = math.sin(a * folds + k) + 0.5 * math.sin(a * (folds * 2 - 3) + 2 * k)
            p = lie.middle(t) + lie.out(angle, t) * (r * (1 + flare * v + deep * v ** 0.7 * wave) + back * v * max(0, -math.cos(a)) * 0.5)
            p.z = z - long * v * (uneven(angle) if uneven else 1)
            return p
        # One skin to fall on: two that lie close together would throw cloth back and forth
        trunk = maps.thin(part_of(self.body, lambda i, c: self.bone_of[i] in ('hips', 'legR', 'legL', 'torso') and c.z > z - long - 0.10, 'legs'), 3500)
        cloth = self.fallen(name, look, place, columns, rows, few, closed, bodies=[trunk], gap=gap, frames=frames, stiff=stiff, thick=thick, made_of=made_of, on=self.hang(z - 0.02) if on == 'hang' else on, team=team, kind=kind,
                            pins=lambda u, v: 1.0 if v <= 1.5 / rows else 0, trim=trim, small=small)
        bpy.data.objects.remove(trunk)
        if hem: self.hem = min(getattr(self, 'hem', 9), z - long)
        return cloth

    def collar(self, look, high=0.030, off=0.003, flare=0.003, span=(-180, 180), team=1.0, made_of='wool', thick=0.004, few=(12, 2), low=-0.006, fine=None, name='collar', on=None, rolled='', front=0.020, lean=0.0, deep=0.022):
        """Stands up around the neck, and begins [deep] below it, under the edge of the coat. [front]: how much lower it is there, and never higher than a finger below the chin"""
        z0 = self.neck.z + low
        lie = Around(self.under_neck(), self.neck + Vector((0, 0.012 + lean, high + low + 0.02)), self.neck + Vector((0, 0.004, low - 0.02 - deep)), reach=0.20, rows=14, bridge=40, smooth=16)
        eye = self.at('eye.L')
        chin = min(v.co.z for p, b in zip(self.body.data.polygons, self.bone_of) if b == 'head' for v in (self.body.data.vertices[p.vertices[0]],) if abs(v.co.x) < 0.02 and v.co.y < eye.y + 0.03)
        def top(angle):
            before = (1 + math.cos(math.radians(angle))) / 2
            return lie.height(min(z0 + high - front * before, chin - 0.008 + 0.10 * (1 - before)))
        bottom = lambda angle: lie.height(z0 - deep - 0.016 * (1 + math.cos(math.radians(angle))) / 2)
        return self.sheet_on(lie, name, look, high=top, low=bottom, span=span, off=off, form=lambda a, t, s: flare * (1 - s), fine=fine, columns=48, rows=8, few=few, thick=thick, made_of=made_of, on=on or self._collar_weights,
                             team=team, rolled=rolled, roll=0.003, kind='cloth', small=0.9)

    def _collar_weights(self, p, w): return {'torso': 0.72, 'head': 0.28} if p.z > self.neck.z + 0.01 else {'torso': 1.0}

    def under_neck(self):
        skin = part_of(self.body, lambda i, c: self.bone_of[i] in ('torso', 'head') and c.z < self.head.z + 0.05 and abs(c.x) < 0.12, 'neck')
        tree = craft.tree_of(skin)
        bpy.data.objects.remove(skin)
        return tree

    def cape(self, look, reach=0.16, open_at=None, gap=10, neck=0.072, lift=0.0, team=1.0, made_of='wool', few=(16, 4), columns=96, rows=16, trim=None, thick=0.005, name='cape', fold=0.02, folds=11, on=None, frames=22, stiff=10,
             uneven=None, back=0.0, small=1.0, kind='mantle', start=0.030, falls=True):
        """Lies over neck and shoulders and falls: hood, aventail, gorget of mail, short cloak. [open_at]: degrees where it opens, [gap] degrees wide. [back]: how much longer behind. [falls]: or else it is stiff, as starched linen"""
        trunk = part_of(self.body, lambda i, c: self.bone_of[i] != 'head', 'trunk')
        worn = [t for l in ('trunk', 'armR', 'armL') for t in self.layers[l]]
        under = maps.duplicate([trunk, *worn], 'under')
        tree = craft.tree_of(under)
        bpy.data.objects.remove(trunk)
        at = self.neck + Vector((0, 0.016, start + lift))
        ways = {}
        def way(angle):
            """Out from the neck over the shoulder, and straight down where nothing holds it up"""
            if angle not in ways:
                a = math.radians(angle)
                out, r, line = Vector((math.sin(a), -math.cos(a), 0)), neck * (0.80 + 0.16 * abs(math.cos(a))), []
                for j in range(110):
                    h = at.z - j * 0.008
                    hit = tree.ray_cast(Vector((at.x, at.y, h)) + out * 0.5, -out, 0.5)[0]
                    if hit: r = max(r, (Vector((hit.x, hit.y, 0)) - Vector((at.x, at.y, 0))).length + 0.010)
                    line.append(Vector((at.x, at.y, h)) + out * r)
                steps = [0.0]
                for p, q in zip(line, line[1:]): steps.append(steps[-1] + (q - p).length)
                ways[angle] = line, steps, out
            return ways[angle]
        span = (-180, 180) if open_at is None else (open_at + gap / 2, open_at + 360 - gap / 2)
        def place(u, v):
            angle = span[0] + (span[1] - span[0]) * u
            line, steps, out = way(round(angle, 3))
            want = (reach + 0.06 + back * max(0, -math.cos(math.radians(angle)))) * v * (uneven(angle, v) if uneven else 1)
            j = min(len(steps) - 1, int(np.searchsorted(steps, want)))
            k = (want - steps[j - 1]) / max(1e-6, steps[j] - steps[j - 1]) if j else 0
            return (line[j - 1].lerp(line[j], k) if j else line[0]) + out * fold * v * (0.5 + 0.5 * math.sin(math.radians(angle) * folds + self.seed))
        solid = maps.thin(under, 8000)
        cloth = self.fallen(name, look, place, columns, rows, few, open_at is None, bodies=[solid], frames=frames if falls else 0, stiff=stiff, thick=thick, made_of=made_of, on=on or self.calm, team=team, kind=kind, trim=trim,
                            pins=lambda u, v: 1.0 if v <= 1.5 / rows else 0, small=small, over=[self.body, *worn])
        bpy.data.objects.remove(solid)
        self.layers['trunk'].append(cloth)
        return cloth

    def gloves(self, look, cuff=None, sides='RL', made_of='leather', triangles=430, off=0.0035, detail=None, team=1.0, flare=0.022, cuff_look=None, name='glove', cuff_made_of=None, cuff_high=0.10, plates=False):
        """Over closed hands. [cuff]: metres up the forearm, flared"""
        for s in sides:
            w, e = self.at('wrist.' + s), self.at('lowerarm01.' + s)
            d = (e - w).normalized()
            thing = self.fitted(f'{name} {s}', look, lambda b, c: b == 'hand' + s or b == 'fore' + s and (c - w).length < 0.06, cuts=[(w + d * 0.025, d)], off=off, smooth=1, detail=detail, triangles=triangles, thick=0.002,
                                layers=('arm' + s,), made_of=made_of, team=team, levels=1)
            if cuff:
                lie = Around(self.under('arm' + s), w + d * (cuff + 0.01), w - d * 0.015, front=(1 if s == 'L' else -1, 0, 0), reach=0.12, rows=10, bridge=60, smooth=30)
                self.sheet_on(lie, 'cuff ' + s, cuff_look or look, high=0.08, low=1.0, off=0.005, form=lambda a, t, v: flare * (1 - v) ** 1.2, columns=32, rows=12, few=(9, 2), thick=0.0025, made_of=cuff_made_of or made_of, on='fore' + s,
                              rolled='top', roll=0.003, team=team, small=0.8)
        self.covers.append(({f'hand{s}' for s in sides}, None))

    def hidden(self, i, c):
        """Whether clothes cover a face of the body for good. Beside what Somebody knows: hands, and legs without a gap"""
        bone = self.bone_of[i]
        for bones, how, *more in self.covers:
            if bone not in bones: continue
            if bone.startswith('hand') or how == 'all': return True
            if how == 'above' and c.z > more[0]: return True
            if how == 'below' and c.z < self.at('foot.' + bone[-1]).z + more[0] - 0.02: return True
        was, self.covers = self.covers, [x for x in self.covers if len(x) == 2 and x[1] not in ('all', 'above', 'below', None) or 'footR' in x[0]]
        try: return super().hidden(i, c)
        finally: self.covers = was

    # --- Feet

    def footwear(self, look, high=0.03, toe=0.012, sole=0.010, off=0.0045, point=0.0, heel=0.0, team=1.0, made_of='leather', shaft=0.006, flare=0.0, turned=None, laces=None, sole_look=None, few=(8, 7), wrinkles=0.004, slouch=0.0,
                 shaft_few=None, lames=0, sides='RL'):
        """
        Made over a last, not over toes: the foot is measured around a line from heel to toe and bridged. [high]: how far the shaft goes above the ankle; [toe]: how much longer than the foot, [point]: how pointed;
        [heel]: height of a stacked heel; [turned]: (width, look) of a cuff; [laces]: their material; [slouch]: how much the shaft sags into folds; [lames]: of steel, in so many strips
        """
        from mathutils import noise
        def shoe(s):
            ankle = self.at('foot.' + s)
            p = [v.co for v, w in zip(self.body.data.vertices, self.rows) if max(w, key=w.get) == 'foot' + s]
            back, front, middle = max(v.y for v in p), min(v.y for v in p), sum(v.x for v in p) / len(p)
            wide_ = max(abs(v.x - middle) for v in p)
            ahead = Vector(((max(v.x for v in p if v.y < front + 0.05) + min(v.x for v in p if v.y < front + 0.05)) / 2 - middle, front - ankle.y, 0))
            heel_at = Vector((middle, back + 0.006, 0)) - Vector((ahead.x, 0, 0)) * 0.35
            tip = Vector((middle + ahead.x, front - 0.008 - toe, 0))
            long_ = (tip - heel_at).length
            along = (tip - heel_at) / long_
            across = Vector((-along.y, along.x, 0)) * -1
            inner = 1 if s == 'R' else -1  # the big toe is on this side
            def curve(t, *points):
                """Through (t, value), smoothly"""
                for (t0, v0), (t1, v1) in zip(points, points[1:]):
                    if t <= t1: return v0 + (v1 - v0) * smoothly(t0, t1, t)
                return points[-1][1]
            def last(angle, t, more=0.0):
                """Of a shoe: a round heel, a waist, widest at the ball, a low box for the toes; flat below"""
                end = math.sqrt(max(0.0, 1 - max(0.0, 1 - t / 0.09) ** 2)) * math.sqrt(max(0.0, 1 - max(0.0, (t - (0.84 - 0.20 * point)) / (0.16 + 0.20 * point)) ** (2.3 - 1.1 * point)))
                w = (curve(t, (0, 0.70), (0.16, 0.74), (0.42, 0.70), (0.70, 1.0), (0.90, 0.86), (1, 0.80)) * wide_ * 0.96 + off * 0.8 + more) * max(0.02, end)
                h = (curve(t, (0, 0.050), (0.20, 0.075), (0.40, 0.078), (0.56, 0.062), (0.76, 0.044), (1, 0.036)) + off + more) * (0.35 + 0.65 * max(0.02, end) ** 0.7)
                th = min(1.0, abs(angle) / 112) * math.pi / 2
                side = math.copysign(1, angle)
                if abs(angle) <= 112: x, z = math.sin(th) ** 0.72 * w, math.cos(th) ** 0.85 * h
                else: x, z = (180 - abs(angle)) / 68 * w, -0.001
                if lames: h_ = 0.0026 * (1 - (t * lames) % 1.0) * smoothly(0.0, 0.05, t); x, z = x * (1 + h_ * 14), z + h_
                if side * inner > 0: z *= 1 + 0.10 * smoothly(0.45, 0.60, t) * (1 - smoothly(0.9, 1.0, t))
                x += side * 0.0  # both sides alike but for the curve of the sole
                return heel_at + along * (long_ * t) + across * (side * x + inner * (0.008 * math.sin(math.pi * t) - 0.004)) + Vector((0, 0, z))
            upper = grid(lambda u, v: last(-180 + 360 * u, v), 40, 34 if not lames else 70, 'shoe', look, True)
            b = bmesh.new()
            b.from_mesh(upper.data)
            bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0)
            b.to_mesh(upper.data)
            b.free()
            things = [upper]
            rim = []
            for j in range(40):
                t = 0.5 - 0.5 * math.cos(math.pi * (j % 20) / 20) if j < 20 else 0.5 + 0.5 * math.cos(math.pi * (j % 20) / 20)
                q = last(111 if j < 20 else -111, min(0.992, max(0.012, t)), 0.0025)
                rim.append(Vector((q.x, q.y, 0.001)))
            b = bmesh.new()
            top = [b.verts.new(q + Vector((0, 0, 0.003))) for q in rim]
            low = [b.verts.new(q - Vector((0, 0, sole))) for q in rim]
            n = len(rim)
            for j in range(n): b.faces.new((top[j], low[j], low[(j + 1) % n], top[(j + 1) % n]))
            b.faces.new(low)
            bmesh.ops.recalc_face_normals(b, faces=b.faces)
            things.append(craft.from_bmesh(b, 'sole', sole_look or look))
            # The shaft: from the ankle upwards, sagging
            knee = self.at('lowerleg01.' + s)
            foot_top = ankle + Vector((0, 0, high))
            way = (knee - ankle).normalized()
            up = ankle + way * (high / max(0.3, way.z))
            leg = Around(self.under('leg' + s), up, ankle + Vector((0, 0.006, -0.018)), reach=0.20, columns=48, rows=24, over=0.02, bridge=50, smooth=16)
            def sag(angle, t, v): return wrinkles * noise.noise(Vector((math.radians(angle) * 0.9, leg.long * t * 42, self.seed + (5 if s == 'L' else 0)))) * smoothly(0.15, 0.5, t) + slouch * abs(math.sin(leg.long * t * 62 + math.radians(angle) * 0.6)) * smoothly(0.1, 0.35, t)
            def wide(angle, t, v): return flare * (1 - v) ** 1.5 + slouch * 0.5
            slim = leg.height(ankle.z + 0.012)
            def shin(angle, v, more):
                """Not as wide below the ankle as the foot is long"""
                return leg.middle(v) + leg.out(angle, v) * (min(leg.reach(angle, v), leg.reach(angle, min(v, slim)) + 0.010 - 0.020 * smoothly(slim, 1.0, v)) + more)
            tube = grid(lambda u, v: shin(-180 + 360 * u, v, shaft + wide(0, v, v) + sag(-180 + 360 * u, v, v)), 40, max(8, int(leg.long / 0.008)), 'shaft', look, True)
            things.append(tube)
            if turned:
                cuff_wide, cuff_look = turned
                things.append(self._thicken(grid(lambda u, v: leg.at(-180 + 360 * u, v * cuff_wide / leg.long, shaft + 0.005 + wide(0, 0, 0) + 0.006 * v), 40, 5, 'turned cuff', cuff_look, True), 0.004))
            if laces:
                tree = craft.tree_of(upper)
                for j in range(4):
                    y = ankle.y - 0.045 - 0.020 * j
                    ends = [tree.ray_cast(Vector((ankle.x + d, y - d * 0.3, 0.3)), Vector((0, 0, -1)))[0] for d in (-0.016, 0.0, 0.016)]
                    if all(ends): things.append(craft.rope([ends[0] + Vector((0, 0, 0.001)), ends[1] + Vector((0, 0, 0.004)), ends[2] + Vector((0, 0, 0.001))], 0.0028, 'lace', laces))
            self._thicken(tube, 0.003)
            self.put('shoes', *things)
            for t in (upper, tube): self.layers['leg' + s].append(t)
            long_shaft = high > 0.10
            rows = shaft_few or (max(2, round(high / 0.07)) if long_shaft else 1)
            def low_foot(last=last):
                out = grid(lambda u, v: last(-180 + 360 * u, 0.02 + 0.965 * v, 0.001), few[0], few[1], 'low shoe', None, True)
                ends = [[i * few[0] + k for k in range(few[0])] for i in (0, few[1])]
                b = bmesh.new()
                b.from_mesh(out.data)
                b.verts.ensure_lookup_table()
                layer = b.loops.layers.uv['atlas']
                for ring, turn in zip(ends, (1, -1)):
                    f = b.faces.new([b.verts[i] for i in ring][::turn])
                    c = f.calc_center_median()
                    for l in f.loops: l[layer].uv = (-0.10 + (l.vert.co.x - c.x), (0.05 if turn > 0 else 0.15) + (l.vert.co.z - c.z))
                b.normal_update()
                b.to_mesh(out.data)
                b.free()
                return out
            foot_things, shaft_things = [t for t in things if t is not tube and 'cuff' not in t.name], [t for t in things if t is tube or 'cuff' in t.name]
            self.piece(low_foot, things, made_of, 'foot' + s, team=team, reach=0.014)
            def on(q, w, s=s, ankle=ankle):
                k = smoothly(ankle.z - 0.02, ankle.z + 0.05, q.z)
                return {'shin' + s: k + 1e-4, 'foot' + s: 1 - k + 1e-4}
            self.piece(lambda leg=leg, wide=wide, shin=shin: grid(lambda u, v: shin(-180 + 360 * u, v, shaft + 0.003 + wide(0, v, v) + slouch * 0.6 * smoothly(0.1, 0.35, v) + (0.006 if turned and v * leg.long < turned[0] else 0)), 9, rows + 1, 'low shaft', None, True), things, made_of, on, team=team, reach=0.014)
        for s in sides: shoe(s)
        self.covers.append(({'footR', 'footL'}, None))
        if high > 0.10: self.covers.append(({'shinR', 'shinL'}, 'below', high))

    @staticmethod
    def _thicken(thing, thick, offset=1):
        craft.modify(thing, 'SOLIDIFY', thickness=thick, offset=offset)
        return craft.settle(thing)

    # --- Heads

    def skull(self):
        """(middle of the skull at the height of the brow, half width, half length, height of the crown above it)"""
        if not hasattr(self, '_skull'):
            z = self.at('eye.L').z + 0.030
            skin = part_of(self.body, lambda i, c: self.bone_of[i] == 'head' and c.z > z - 0.005, 'skull')
            p = [v.co.copy() for v in skin.data.vertices]
            bpy.data.objects.remove(skin)
            front, back, wide = min(v.y for v in p), max(v.y for v in p), max(abs(v.x) for v in p)
            self._skull = Vector((0, (front + back) / 2, z)), wide, (back - front) / 2, self.top - z
        return self._skull

    def helmet(self, name, look, high=0.03, pad=0.012, drop=0.02, flare=0.0, top=1.0, ridge=0.0, ridge_wide=8, peak=0.0, form=None, fine=None, bowl=0.60, tilt=0.0, columns=72, rows=40, few=(16, 8), made_of='steel', team=1.0, thick=0.0022,
               rolled='bottom', roll=0.004, rivets=None, roll_look=None, shift=(0, 0, 0), extra=(), on='head', square=1.0, rivet_look=None, kind='helmet', small=1.0, rivet=(0.0055, 0.004)):
        """
        A skull with what hangs from it. [high]: above the crown, [pad]: around the head; [drop](angle): how far it reaches below the brow, [flare](angle, s): how far that part stands out, s from 0 at the brow to 1 at its edge;
        [ridge]: of the keel from front to back; [peak]: how far the top is drawn up to a point; [tilt]: degrees, forwards; [top]: roundness, below 1 flatter. Returns place(angle, v), by which to hang on more.
        """
        c, wide, long_, crown = self.skull()
        c = c + Vector(shift)
        wide, long_, tall = wide + pad, long_ + pad, crown + high
        turn = Matrix.Rotation(math.radians(tilt), 4, 'X')
        def place(u, v, detail=True, more=0.0):
            angle = -180 + 360 * u
            a = math.radians(angle)
            if v < bowl:
                phi = (0.03 + 0.97 * v / bowl) * math.pi / 2
                r, z, s = math.sin(phi) ** top if v > 0 else 0.0, tall * math.cos(phi) ** square + peak * max(0, 1 - v / bowl * 1.6) ** 2, 0.0
            else:
                s = (v - bowl) / (1 - bowl)
                r, z = 1.0, -value(drop, angle) * s
            stand = (value(flare, angle, s) if s > 0 else 0) + more + (form(angle, v) if form else 0) + (fine(angle, v) if fine and detail else 0)
            keel = ridge * (math.exp(-(((angle + 90) % 180 - 90) / ridge_wide) ** 2)) * min(1, r * 1.5 + 0.3)
            out = Vector((math.sin(a) * (wide * r + stand), -math.cos(a) * (long_ * r + stand + keel), z + keel * (1 - r)))
            return c + turn @ out
        cap = grid(place, columns, rows, name, look, True)
        things = [cap]
        if rolled: things.append(craft.rope(edge_of(cap, columns, rows, True, 'bottom')[0], roll, name + ' edge', roll_look or look, closed=True, sides=2))
        if rivets:
            spots = [(place(a / 360 + 0.5, v, more=thick), (place(a / 360 + 0.5, v, more=0.02) - place(a / 360 + 0.5, v))) for a, v in rivets]
            things.append(many(dome(*rivet, 'rivet', rivet_look or look), spots, name + ' rivets'))
        craft.modify(cap, 'WELD', merge_threshold=0.0006)
        craft.modify(cap, 'SOLIDIFY', thickness=thick, offset=1)
        craft.settle(cap)
        things += list(extra)
        self.put(kind, *things)
        self.layers['head'].append(cap)
        # A row of the low mesh lies where bowl and brim meet
        edge = min(max(1, round(bowl * few[1])), few[1] - 1)
        def row(v): return bowl * (v * few[1]) / edge if v * few[1] <= edge else bowl + (1 - bowl) * (v * few[1] - edge) / (few[1] - edge)
        def coarse():
            out = grid(lambda u, v: place(u, row(v), False, thick), *few, 'low ' + name, None, True)
            craft.modify(out, 'WELD', merge_threshold=0.006)
            return craft.settle(out)
        self._helmet_things = things
        self.piece(coarse, things, made_of, on, team=team, reach=0.014, small=small)
        return lambda angle, v, more=0.0: place(angle / 360 + 0.5, v, more=more)

    def tall_of_helmet(self):
        """What is baked onto the last one, to add to"""
        return self._helmet_things

    def under_head(self):
        """Neck, head and the helmet on it"""
        skin = part_of(self.body, lambda i, c: self.bone_of[i] in ('torso', 'head') and abs(c.x) < 0.14, 'neck')
        whole = maps.duplicate([skin, *self.layers['head']], 'under')
        tree = craft.tree_of(whole)
        for t in (skin, whole): bpy.data.objects.remove(t)
        return tree
