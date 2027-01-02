"""
People and what they wear, for all units. Somebody(who) is a person with their clothes: each garment is modelled as a tall mesh and brings its own low one, so a unit is a list
of garments and its own gear. Hair, hands and how things lie in them are here, too. The Warrior keeps the cut of its hides in warrior.py.
"""
import math
import random
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import craft
import human
import maps
import materials as M
import rig as rigging


def held(rig, side):
    """Where a shaft lies in the closed hand: the middle, the way out on the thumb's side, and away from the palm"""
    def p(b, tail=False): return human.at(rig, f'{b}.{side}', tail)
    out = (p('finger2-1') - p('finger5-1')).normalized()
    middle = (p('finger3-1') + p('finger3-3', True) + p('finger3-2') + p('finger3-3')) / 4
    back = (p('finger3-1') + p('finger3-2')) / 2 - middle
    return middle, out, (back - out * back.dot(out)).normalized()


def grasp(middle, out, back):
    """From z up, front -y to where a hand holds it"""
    turn = Matrix((out.cross(back).normalized(), -back, out)).transposed()
    assert turn.determinant() > 0  # or everything would be inside out
    return Matrix.Translation(middle) @ turn.to_4x4()


def placed(things, middle, out, back):
    m = grasp(middle, out, back)
    for thing in things: thing.data.transform(m)
    return things


def shield_place(rig, side='L'):
    """The hand closes around the grip; the face, which is z, looks away from the knuckles, y is up along the thumb"""
    middle, out, back = held(rig, side)
    turn = Matrix((out.cross(back).normalized() * -1, out, back)).transposed()
    if turn.determinant() < 0: turn = Matrix((out.cross(back).normalized(), out, back)).transposed()
    return Matrix.Translation(middle + back * 0.006) @ turn.to_4x4()


def part_of(body, keep, name):
    """The faces whose number and middle are [keep]"""
    b = bmesh.new()
    b.from_mesh(body.data)
    bmesh.ops.delete(b, geom=[f for f in b.faces if not keep(f.index, f.calc_center_median())], context='FACES')
    out = craft.from_bmesh(b, name)
    out.data.materials.clear()
    return out


def cut(b, place, normal, faces=None):
    """Cuts with scissors: what lies beyond a plane is gone, with a clean edge"""
    faces = [f for f in b.faces if faces is None or faces(f.calc_center_median())]
    geom = list({*faces, *(e for f in faces for e in f.edges), *(v for f in faces for v in f.verts)})
    bmesh.ops.bisect_plane(b, geom=geom, plane_co=place, plane_no=normal, clear_outer=True)


def smoothly(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def hanging(waist, top=None):
    top = waist.z - 0.03 if top is None else top
    def on(p, w):
        if p.z > top: return w if p.z > top + 0.03 else {'hips': 1.0}
        turn = math.atan2(p.x / 0.17, -(p.y - waist.y) / 0.13) / (math.pi / 2)  # 0 in front, 1 on the left
        panels = ('skirtF', 'skirtL', 'skirtB', 'skirtR')
        k = math.floor(turn)
        share = smoothly(0.12, 0.88, turn - k)
        out = {}
        for b, x in ((panels[k % 4], 1 - share), (panels[(k + 1) % 4], share)):
            if x > 0.01: out[b] = x
        return out
    return on


class Somebody:
    """
    who: body, details, skin (photo), tint, hair, iris; optional head and hands (sizes), grips {side: curl}.
    [parts]: tall things by kind, as unit.py takes them. [low]: what makes the low meshes, called once everything is there.
    """
    def __init__(self, who, seed=0):
        self.who, self.seed = who, seed
        self.parts, self.low, self.locks, self.covers = {}, [], {}, []
        self.body, self.rig = human.build('man', who['body'], who['details'])
        human.neutral(self.rig, head=who.get('head', 1.10), hands=who.get('hands', 1.14))
        for side in 'RL':
            curl = who.get('grips', {}).get(side)
            if curl: human.grip(self.rig, side, curl=curl, thumb=tuple(c * 0.5 for c in curl))
            else: human.grip(self.rig, side)
        human.freeze(self.body, self.rig)
        self.body.data.materials.clear()
        self.body.data.materials.append(M.skin(f'skin {seed}', who['skin'], who['tint']))
        self.balls = human.eyes(self.rig, who['iris'])
        self.parts.update(body=[self.body], eyes=self.balls)
        self.rows = rigging.weights(self.body)
        best = [max(w, key=w.get) for w in self.rows]
        self.bone_of = []  # of each face
        for p in self.body.data.polygons:
            names = [best[v] for v in p.vertices]
            self.bone_of.append(max(set(names), key=names.count))
        self.waist = (self.at('spine05') + self.at('spine04')) / 2
        self.neck, self.head = self.at('neck01'), self.at('head')
        self.top = max(v.co.z for v in self.body.data.vertices)
        self.tree = craft.tree_of(self.body)
        self.worn = []      # what later garments lie on
        self.hair_look = M.strands(f'hair {seed}', who['hair'], 1.3)

    def at(self, bone, tail=False): return human.at(self.rig, bone, tail)
    def put(self, kind, *things): self.parts.setdefault(kind, []).extend(things)

    def piece(self, low, tall, made_of, on=None, **how):
        from unit import Piece
        self.low.append(lambda: Piece(low() if callable(low) else low, tall, made_of, on, **how))

    def simple(self, things, triangles, made_of, on=None, shape=None, lining=0, **how):
        """A low mesh that is the tall one with fewer triangles, or [shape] with fewer: cloth as a single sheet. [lining]: triangles of its inner side, where one may look up it."""
        things = list(things)
        shape = list(shape) if shape else things
        self.piece(lambda: maps.thin(maps.duplicate(shape, 'low ' + things[0].name), triangles), things, made_of, on, **{'calm': shape is not things, **how})
        if lining:
            def inside():
                low = maps.thin(maps.duplicate(shape, 'lining'), lining)
                low.data.flip_normals()
                return low
            self.piece(inside, things, made_of, on, **{**how, 'far': False, 'small': 0.45})

    @staticmethod
    def sheet(thing, lift=0.004):
        """A copy of cloth before it gets its thickness, a little further out, to make the low mesh from"""
        out = maps.duplicate([thing], thing.name + ' sheet')
        for v, n in [(v, v.normal.copy()) for v in out.data.vertices]: v.co += n * lift
        out.hide_render = True
        return out

    def over(self):
        """The surface of trunk and legs with all clothes so far, without the arms, which hang beside them"""
        return self._no_sleeves(part_of(self.body, lambda i, c: self.bone_of[i] not in ('armR', 'armL', 'foreR', 'foreL', 'handR', 'handL'), 'trunk'))

    # --- Weights

    def hang(self, top=None):
        """What hangs below the belt, on four panels hinged there, each corner between two of them. Above the belt it goes with the body."""
        return hanging(self.waist, top)

    # --- Clothes

    def shirt(self, look, sleeve=0.45, neck=0.0, slack=0.05, bottom=-0.05, made_of='wool', triangles=1500, team=1.0, thick=0.005, name='shirt', gap=0.010, frames=26, scoop=0.45, stiff=6, folds=0.013):
        """Cut from the body's own surface, sewn a little too wide and let fall: the folds are those of Blender's cloth. [sleeve]: share of the upper arm, 0 for none, over 1 down the forearm"""
        keep = {'torso', 'hips'} | ({'armR', 'armL'} if sleeve > 0 else set()) | ({'foreR', 'foreL'} if sleeve > 1 else set())
        b = bmesh.new()
        b.from_mesh(self.body.data)
        b.faces.ensure_lookup_table()
        bmesh.ops.delete(b, geom=[f for f in b.faces if self.bone_of[f.index] not in keep and not (sleeve <= 0 and self.bone_of[f.index] in ('armR', 'armL'))], context='FACES')
        cut(b, self.waist + Vector((0, 0, bottom)), (0, 0, -1))
        cut(b, self.neck + Vector((0, 0, 0.022 + neck)), Vector((0, -scoop, 1)).normalized(), lambda c: abs(c.x) < 0.16)
        for s in 'RL':
            a, e, h = self.at('upperarm01.' + s), self.at('lowerarm01.' + s), self.at('wrist.' + s)
            if sleeve <= 0:
                out = (e - a).normalized()
                cut(b, a + out * (0.02 + 0.10 * sleeve), (out * 0.5 + Vector((0.9 if s == 'L' else -0.9, 0, 0))).normalized(), lambda c, k=(1 if s == 'L' else -1): c.x * k > 0.09)
            elif sleeve <= 1: cut(b, a + (e - a) * sleeve, (e - a).normalized(), lambda c, k=(1 if s == 'L' else -1), a=a: c.x * k > a.x * k - 0.005)
            else: cut(b, e + (h - e) * (sleeve - 1), (h - e).normalized(), lambda c, k=(1 if s == 'L' else -1), e=e: c.x * k > e.x * k - 0.06 and c.z < e.z + 0.06)
        bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context='VERTS')
        b.normal_update()
        for v, n in [(v, v.normal.copy()) for v in b.verts]: v.co += n * (gap + 0.004)
        thing = craft.from_bmesh(b, name)
        thing.data.materials.clear()
        thing.data.materials.append(look)
        craft.modify(thing, 'SMOOTH', factor=0.6, iterations=5)
        craft.modify(thing, 'SUBSURF', levels=1)
        craft.settle(thing)
        line = self.waist.z
        pins = thing.vertex_groups.new(name='held')
        edge = self._edges(thing)
        pins.add([v.index for v in thing.data.vertices if v.co.z < line + 0.005 or v.index in edge and v.co.z > self.neck.z - 0.10 and abs(v.co.x) < 0.13], 1.0, 'REPLACE')
        body = maps.thin(self._without_hands(), 9000)
        craft.drape(thing, body, frames=frames, pin='held', stiff=stiff, gap=gap * 0.6, shrink=-slack, mass=0.25)
        bpy.data.objects.remove(body)
        craft.modify(thing, 'SMOOTH', factor=0.5, iterations=2)
        craft.modify(thing, 'SUBSURF', levels=2 if folds else 1)
        craft.settle(thing)
        if folds: self.crease(thing, folds, self.seed * 3.1)
        sheet = self.sheet(thing, thick)
        craft.modify(thing, 'SOLIDIFY', thickness=thick, offset=1)
        craft.settle(thing)
        self.put('shirt', thing)
        self.worn.append(thing)
        self.covers.append((keep - {'hips'}, sleeve))
        self.simple([thing], triangles, made_of, self._shirt_weights(), team=team, shape=[sheet])
        return thing

    def crease(self, thing, deep=0.010, seed=0, towards=None):
        """Folds as a sculptor lays them: long and soft, drawn from the belt upwards and around the arms. Finer ones across them."""
        cloud = bpy.data.textures.new('folds', 'CLOUDS')
        cloud.noise_scale, cloud.noise_depth, cloud.noise_basis, cloud.contrast = 0.42, 1, 'BLENDER_ORIGINAL', 1.6
        b = thing.data
        waist, mid = self.waist, (self.waist + self.neck) / 2
        normals = [v.normal.copy() for v in b.vertices]
        from mathutils import noise
        for v, n in zip(b.vertices, normals):
            p = v.co
            arm = 0.0
            for s in 'RL':
                a, e = self.at('upperarm01.' + s), self.at('lowerarm01.' + s)
                t = (p - a).dot((e - a).normalized())
                if t > 0.02 and abs(p.x) > abs(a.x) - 0.03: arm, along, away = 1.0, t, (p - a - (e - a).normalized() * t)
            if arm:
                turn = math.atan2(away.y, away.x)
                f = noise.noise(Vector((turn * 0.7, along * 15 + turn * 0.9, seed + 7.3)))  # rings that lean, as on a bent arm
                k = smoothly(0.0, 0.05, along) * 0.8
            else:
                turn = math.atan2(p.x, -(p.y - waist.y))
                up = (p.z - waist.z) / 0.45
                lean = turn * 3.4 + math.copysign(up * 1.6, p.x)
                f = noise.noise(Vector((lean, up * 1.5, seed + 1.7))) + 0.45 * noise.noise(Vector((lean * 2.1, up * 2.6, seed + 4.1)))
                k = 0.55 + 0.75 * max(0, 1 - abs(up - 0.1) * 1.8)
                k *= 1 - 0.6 * smoothly(0.75, 1.05, up)
            ridge = 1 - 2 * abs(f) * 1.35  # sharp valleys, round backs
            v.co += n * deep * k * (0.55 - 0.85 * max(0.0, ridge) ** 1.4)
        return thing

    def _shirt_weights(self):
        def on(p, w):
            if p.z < self.waist.z - 0.02: return {'hips': 1.0}
            return w
        return on

    def _edges(self, thing):
        b = bmesh.new()
        b.from_mesh(thing.data)
        out = {v.index for e in b.edges if e.is_boundary for v in e.verts}
        b.free()
        return out

    def _without_hands(self, arms=False):
        gone = {'handR', 'handL'} | ({'armR', 'armL', 'foreR', 'foreL'} if arms else set())
        return part_of(self.body, lambda i, c: self.bone_of[i] not in gone, 'trunk')

    def skirt(self, look, long=0.40, flare=0.50, folds=9, deep=0.13, ragged=0.0, top=0.0, made_of='wool', triangles=640, team=1.0, thick=0.006, name='skirt', seed=None, back=0.10, stiff=10, trim=None, trim_team=0.5, slit=None):
        """Hangs from the belt by the cloth simulation. [trim]: a border of another cloth, as share of the length"""
        k = self.seed if seed is None else seed
        trunk = self._without_hands(arms=True)
        tree = self.over()
        b = bmesh.new()
        down = b.verts.layers.float.new('down')
        count, rows = 96, 20
        w = self.waist + Vector((0, 0, top))
        ring, _ = craft.around(tree, (0, w.y, w.z), (0, 0, 1), count=count, off=0.010)
        count = len(ring)
        grid = []
        for r in range(rows + 1):
            t = r / rows
            line = []
            for i, p in enumerate(ring):
                out = Vector((p.x, p.y - w.y, 0))
                a = 2 * math.pi * i / count
                long_ = long * (1 + ragged * (0.07 * math.sin(a * 3 + k) + 0.05 * math.sin(a * 7 + 2 * k)))
                wide = 1 + flare * t + deep * t * (math.sin(a * folds + k) + 0.45 * math.sin(a * (folds * 2 - 3) + 2 * k))
                v = b.verts.new((out.x * wide, w.y + out.y * wide * (1 + back * t), p.z - long_ * t))
                v[down] = t
                line.append(v)
            grid.append(line)
        for r in range(rows):
            for i in range(count): b.faces.new((grid[r][i], grid[r][(i + 1) % count], grid[r + 1][(i + 1) % count], grid[r + 1][i]))
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        cloth = craft.from_bmesh(b, name, look)
        pins = cloth.vertex_groups.new(name='held')
        pins.add(range(count * 2), 1.0, 'REPLACE')
        craft.drape(cloth, trunk, frames=36, pin='held', stiff=stiff, gap=0.008)
        bpy.data.objects.remove(trunk)
        craft.modify(cloth, 'SUBSURF', levels=1)
        craft.settle(cloth)
        border = None
        if trim:
            border = self._by_attribute(cloth, 'down', lambda x: x > 1 - trim[0], name + ' trim', trim[1])
            for v, n in [(v, v.normal.copy()) for v in border.data.vertices]: v.co += n * 0.0045
        sheets = [self.sheet(t, thick) for t in (cloth, border) if t]
        for t in (cloth, border):
            if not t: continue
            craft.modify(t, 'SOLIDIFY', thickness=thick, offset=1)
            craft.settle(t)
            self.put('skirt', t)
        self.worn.append(cloth)
        self.covers.append(({'hips', 'legR', 'legL'}, w.z - min(long - 0.06, 0.28)))
        self.hem = min(getattr(self, 'hem', 9), w.z - long)
        self.simple([cloth], triangles, made_of, self.hang(w.z - 0.03), team=team, shape=sheets[:1], lining=110)
        if border: self.simple([border], triangles // 3, made_of, self.hang(w.z - 0.03), team=trim_team, reach=0.010, shape=sheets[1:])
        return cloth

    @staticmethod
    def _by_attribute(thing, name, where, new, look):
        """The faces of a thing at whose corners an attribute is as wanted, as a thing of its own"""
        values = [d.value for d in thing.data.attributes[name].data]
        b = bmesh.new()
        b.from_mesh(thing.data)
        bmesh.ops.delete(b, geom=[f for f in b.faces if not where(sum(values[v.index] for v in f.verts) / len(f.verts))], context='FACES')
        out = craft.from_bmesh(b, new)
        out.data.materials.clear()
        out.data.materials.append(look)
        return out

    def belt(self, look, wide=0.050, down=0.018, knot=True, made_of='leather', triangles=300, team=1.0, buckle=None, off=0.007, thick=0.008):
        lie = self.over()
        points, normals = craft.around(lie, self.waist - Vector((0, 0, down)), (0, 0, 1), count=64, off=off)
        things = [craft.strap(points, normals, wide, thick, 'belt', look, closed=True)]
        front = min(points, key=lambda p: p.y + abs(p.x) * 0.3)
        if knot:
            for s in (-1, 1):
                things.append(craft.rope([front + Vector((0, -0.012, 0)), front + Vector((s * 0.022, -0.030, 0.014)), front + Vector((s * 0.040, -0.014, -0.006)), front + Vector((s * 0.028, -0.020, -0.07)), front + Vector((s * 0.034, -0.026, -0.17))],
                                         [0.008, 0.008, 0.008, 0.007, 0.006], 'knot', look, flat=1))
        if buckle:
            plate = craft.lathe([(0.0, 0.006), (0.012, 0.0055), (0.026, 0.003), (0.030, 0.0), (0.0, -0.002)], 'buckle', buckle, 28)
            craft.move(plate, turn=(90, 0, 0), size=wide / 0.055)
            craft.move(plate, at=front + Vector((0, -0.008, 0)))
            things.append(plate)
        self.put('belt', *things)
        self.worn.append(things[0])
        self.simple(things, triangles, made_of, 'hips', team=team, reach=0.010)
        return front

    def panel(self, look, wide=0.14, long=0.34, aside=0.0, down=0.060, team=0.5, triangles=240, girdle=0.05):
        """A sash: once around under the belt, and a broad end in front"""
        lie, k = self.over(), self.seed
        things = []
        points, normals = craft.around(lie, self.waist - Vector((0, 0, down + 0.006)), (0, 0, 1), count=64, off=0.006)
        front = min(points, key=lambda p: p.y)
        if girdle: things.append(craft.strap(points, normals, girdle, 0.006, 'sash', look, closed=True))
        b = bmesh.new()
        rows, columns, grid = 16, 8, []
        for i in range(rows + 1):
            t = i / rows
            line = []
            for j in range(columns + 1):
                x = (j / columns - 0.5) * wide * (1 + 0.12 * t) + aside
                z = self.waist.z - down - long * t
                hit = lie.ray_cast(Vector((x, -1, max(z, self.waist.z - 0.34))), Vector((0, 1, 0)))[0]
                line.append(b.verts.new((x, (hit.y if hit else front.y) - 0.010 - 0.006 * math.sin(j * 1.9 + k) * t, z)))
            grid.append(line)
        for i in range(rows):
            for j in range(columns): b.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        cloth = craft.from_bmesh(b, 'sash', look)
        craft.modify(cloth, 'SUBSURF', levels=1)
        craft.modify(cloth, 'SOLIDIFY', thickness=0.005, offset=0)
        things.append(craft.settle(cloth))
        self.put('sash', *things)
        self.simple(things, triangles, 'wool', self.hang(), team=team, reach=0.007)

    def strap(self, look, shoulder='R', wide=0.040, made_of='leather', triangles=200, team=1.0, low=-0.02, on=None, name='baldric', off=0.008):
        """Over one shoulder, across the chest and down to the other hip"""
        lie = self.over()
        s = -1 if shoulder == 'R' else 1
        up = self.at('upperarm01.' + shoulder)
        a = Vector((up.x * 0.52, self.neck.y, up.z + 0.07))
        b = Vector((-s * 0.17, self.waist.y, self.waist.z + low))
        axis = (a - b).cross(Vector((0, 1, 0))).normalized()
        # Rays that start between the arm and the trunk would catch on the arm
        trunk = part_of(self.body, lambda i, c: self.bone_of[i] in ('torso', 'hips'), 'trunk')
        tree = self._no_sleeves(trunk)
        points, normals = craft.around(tree, (a + b) / 2, axis, count=72, off=off, reach=0.6)
        thing = craft.strap(points, normals, wide, 0.006, name, look, closed=True)
        self.put('belt', thing)
        self.worn.append(thing)
        self.simple([thing], triangles, made_of, on, team=team, reach=0.008)
        return points

    def _no_sleeves(self, trunk):
        """Body and clothes without arms"""
        ways = [(self.at(a + s), self.at(e + s), r) for s in 'RL' for a, e, r in (('upperarm01.', 'lowerarm01.', 0.085), ('lowerarm01.', 'wrist.', 0.075))]
        def far(c):
            for a, e, r in ways:
                t = (c - a).dot(e - a) / (e - a).length_squared
                if (0.25 if r > 0.08 else 0) < t < 1.1 and (c - a - (e - a) * t).length < r: return False
            return True
        b = bmesh.new()
        for t in (trunk, *self.worn): b.from_mesh(t.data)
        bmesh.ops.delete(b, geom=[f for f in b.faces if not far(f.calc_center_median())], context='FACES')
        whole = craft.from_bmesh(b, 'whole')
        tree = craft.tree_of(whole)
        for t in (trunk, whole): bpy.data.objects.remove(t)
        return tree

    def mantle(self, look, reach=0.30, open_at=None, made_of='wool', triangles=820, team=0.5, trim=None, trim_team=1.0, thick=0.007, name='mantle', fold=0.035, frames=18, neck=0.080, lift=0.0, clasp=None, stiff=8):
        """A round cape that Blender lets fall onto the shoulders. [open_at]: degrees from the front, to the left, where it is open and pinned; None for one that is pulled over the head"""
        # Cut as it will hang: from the neck outwards over shoulders and arms, straight down where nothing holds it up, everywhere as long as it is
        trunk = part_of(self.body, lambda i, c: self.bone_of[i] != 'head', 'trunk')
        under = maps.duplicate([trunk, *self.worn], 'under')
        tree = craft.tree_of(under)
        b = bmesh.new()
        down = b.verts.layers.float.new('down')
        count, rows = 120, 18
        at = self.neck + Vector((0, 0.020, 0.030 + lift))
        long = reach + 0.10
        grid = [[] for _ in range(rows + 1)]
        for i in range(count):
            a = math.radians(360 * i / count if open_at is None else open_at + 4 + 352 * i / (count - 1))
            out = Vector((math.sin(a), -math.cos(a), 0))
            line, r = [], neck * 0.72
            for j in range(90):
                h = at.z - j * 0.008
                hit = tree.ray_cast(Vector((at.x, at.y, h)) + out * 0.5, -out, 0.5)[0]
                if hit: r = max(r, (Vector((hit.x, hit.y, 0)) - Vector((at.x, at.y, 0))).length + 0.012)
                line.append(Vector((at.x, at.y, h)) + out * r)
            walked, steps, far = 0.0, [(0.0, line[0])], 1
            for p, q in zip(line, line[1:]):
                walked += (q - p).length
                steps.append((walked, q))
            end = long * (1 + 0.03 * math.sin(a * 5 + self.seed))
            for r_ in range(rows + 1):
                want = end * r_ / rows
                j = next((j for j, (w, _) in enumerate(steps) if w >= want), len(steps) - 1)
                w0, p0 = steps[max(0, j - 1)]
                w1, p1 = steps[j]
                spot = p0.lerp(p1, (want - w0) / (w1 - w0)) if w1 > w0 else p1
                t = r_ / rows
                spot = spot + out * fold * t * (0.5 + 0.5 * math.sin(a * 13 + self.seed + 0.6 * math.sin(a * 4)))
                v = b.verts.new(spot)
                v[down] = t
                grid[r_].append(v)
        for r in range(rows):
            for i in range(count if open_at is None else count - 1): b.faces.new((grid[r][i], grid[r + 1][i], grid[r + 1][(i + 1) % count], grid[r][(i + 1) % count]))
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        cloth = craft.from_bmesh(b, name, look)
        if sum(p.normal.dot(p.center - at) for p in cloth.data.polygons) < 0: cloth.data.flip_normals()
        pins = cloth.vertex_groups.new(name='held')
        pins.add(range(count * 2), 1.0, 'REPLACE')
        craft.modify(cloth, 'SMOOTH', factor=0.5, iterations=4)
        craft.settle(cloth)
        bpy.data.objects.remove(under)
        under = maps.thin(maps.duplicate([trunk, *self.worn], 'under'), 7000)
        craft.drape(cloth, under, frames=frames, pin='held', stiff=stiff, gap=0.010, mass=0.35)
        bpy.data.objects.remove(under)
        craft.modify(cloth, 'SUBSURF', levels=1)
        craft.settle(cloth)
        self.keep_out(cloth, [trunk, *self.worn], far=0.05)
        bpy.data.objects.remove(trunk)
        border = None
        if trim:
            border = self._by_attribute(cloth, 'down', lambda x: x > 1 - trim[0], name + ' trim', trim[1])
            for v, n in [(v, v.normal.copy()) for v in border.data.vertices]: v.co += n * 0.0045
        sheets = [self.sheet(t, thick) for t in (cloth, border) if t]
        for t in (cloth, border):
            if not t: continue
            craft.modify(t, 'SOLIDIFY', thickness=thick, offset=1)
            craft.settle(t)
            self.put('mantle', t)
        self.worn.append(cloth)
        self.simple([cloth], triangles, made_of, self.calm, team=team, shape=sheets[:1], lining=90)
        if border: self.simple([border], triangles // 3, made_of, self.calm, team=trim_team, reach=0.010, shape=sheets[1:])
        if clasp:
            pin = craft.lathe([(0.0, 0.008), (0.010, 0.007), (0.019, 0.003), (0.021, 0.0), (0.0, -0.003)], 'clasp', clasp, 24)
            a = math.radians(open_at or 0)
            hit = craft.tree_of(cloth).ray_cast(Vector((at.x + math.sin(a) * 0.5, at.y - math.cos(a) * 0.5, at.z - 0.035)), Vector((-math.sin(a), math.cos(a), 0)))
            spot = hit[0] if hit[0] else at + Vector((math.sin(a) * neck, -math.cos(a) * neck, -0.02))
            pin.data.transform(Matrix.Translation(spot) @ Vector((math.sin(a), -math.cos(a), 0.3)).to_track_quat('Z', 'Y').to_matrix().to_4x4())
            self.put('mantle', pin)
            self.simple([pin], 60, 'bronze', 'torso', reach=0.006)
        return cloth

    def keep_out(self, cloth, things, gap=0.011, rounds=3, far=0.10):
        """Nothing of what is under cloth may look through it: wherever something does, the cloth is lifted over it"""
        under = maps.duplicate(things, 'under')
        tree = craft.tree_of(under)
        bpy.data.objects.remove(under)
        for turn in range(rounds):
            craft.modify(cloth, 'SMOOTH', factor=0.5, iterations=2)
            craft.settle(cloth)
            for v, n in [(v, v.normal.copy()) for v in cloth.data.vertices]:
                hit = tree.ray_cast(v.co + n * far, -n, far + gap)[0]
                if hit: v.co = hit + n * gap

    def calm(self, p, w):
        """Cloth over a shoulder follows the arm less than the skin does, and the head not at all"""
        out = {}
        for b, x in w.items():
            if b == 'head' or b == 'hair': out['torso'] = out.get('torso', 0) + x
            elif b.startswith(('arm', 'fore', 'hand')):
                out['arm' + b[-1]] = out.get('arm' + b[-1], 0) + x * 0.55
                out['torso'] = out.get('torso', 0) + x * 0.45
            elif b.startswith(('leg', 'skirt')): out['hips'] = out.get('hips', 0) + x
            else: out[b] = out.get(b, 0) + x
        return out

    def shoes(self, look, high=0.02, cord=None, made_of='leather', triangles=260, sole=0.011):
        """Of one piece of hide, laced. [high]: how far above the ankle"""
        for s in 'LR':
            c = self.at('foot.' + s)
            b = bmesh.new()
            b.from_mesh(self.body.data)
            bmesh.ops.delete(b, geom=[f for f in b.faces if self.bone_of[f.index] not in ('foot' + s, 'shin' + s)], context='FACES')
            cut(b, c + Vector((0, 0, high)), (0, 0, 1))
            b.normal_update()
            for v, n in [(v, v.normal.copy()) for v in b.verts]: v.co += n * 0.006
            shoe = craft.from_bmesh(b, 'shoe')
            shoe.data.materials.clear()
            shoe.data.materials.append(look)
            edge = shoe.vertex_groups.new(name='soft')
            edge.add([v.index for v in shoe.data.vertices if v.co.z < c.z - 0.012 or v.co.y < c.y - 0.05 or v.co.y > c.y + 0.02 and v.co.z < c.z], 1.0, 'REPLACE')
            craft.modify(shoe, 'SMOOTH', factor=0.8, iterations=22, vertex_group='soft')  # no toes
            craft.modify(shoe, 'DISPLACE', strength=sole, mid_level=0.0, vertex_group='soft')
            craft.modify(shoe, 'SUBSURF', levels=1)
            craft.settle(shoe)
            sheet = self.sheet(shoe, 0.006)
            craft.modify(shoe, 'SOLIDIFY', thickness=0.005, offset=1)
            craft.settle(shoe)
            things = [shoe]
            if cord:
                lie = craft.tree_of(shoe)
                for z, t in ((c.z + high - 0.010, 1), (c.z + high - 0.022, 1)):
                    points, _ = craft.around(lie, (c.x, c.y, z), (0, 0, 1), t, 0, 30, 0.003)
                    things.append(craft.rope(points, 0.0034, 'lace', cord, closed=True))
                top = c + Vector((0, -0.045, -0.005))
                for i in range(4):
                    y = -0.050 - 0.022 * i
                    a, e = (lie.ray_cast(Vector((c.x + d, c.y + y - 0.012 * (d > 0), c.z + 0.12)), Vector((0, 0, -1)))[0] for d in (-0.016, 0.016))
                    if a and e: things.append(craft.rope([a + Vector((0, 0, 0.001)), (a + e) / 2 + Vector((0, 0, 0.005)), e + Vector((0, 0, 0.001))], 0.0030, 'lace', cord))
            self.put('shoes', *things)
            self.simple(things, triangles, made_of, 'foot' + s, shape=[sheet])
        self.covers.append(({'footR', 'footL'}, None))

    def legwraps(self, look, top=0.10, turns=7, cord=None, made_of='wool', triangles=240, team=1.0, seed=0, bottom=0.0):
        """Strips of cloth wound around the shins. [top]: below the knee"""
        for s in 'LR':
            a, c = self.at('lowerleg01.' + s), self.at('foot.' + s)
            b = bmesh.new()
            b.from_mesh(self.body.data)
            bmesh.ops.delete(b, geom=[f for f in b.faces if self.bone_of[f.index] not in ('foot' + s, 'shin' + s)], context='FACES')
            cut(b, Vector((a.x, a.y, a.z - top)), (0, 0, 1))
            cut(b, Vector((c.x, c.y, c.z + bottom)), (0, 0, -1))
            b.normal_update()
            for v, n in [(v, v.normal.copy()) for v in b.verts]: v.co += n * 0.007
            sock = craft.from_bmesh(b, 'wrap')
            sock.data.materials.clear()
            sock.data.materials.append(look)
            craft.modify(sock, 'SMOOTH', factor=0.6, iterations=4)
            craft.modify(sock, 'SUBSURF', levels=1)
            craft.settle(sock)
            lie, things = craft.tree_of(sock), [sock]
            sheet = self.sheet(sock, 0.006)
            long = a.z - top - c.z - bottom
            way = (a - c).normalized()
            points, normals = craft.around(lie, c + way * (bottom + 0.016), way, turns, long - 0.036, int(turns * 26), 0.004, 0.2, 0.3 if s == 'L' else 2.0)
            things.append(craft.strap(points, normals, long / turns * 1.22, 0.006, 'winding', look))
            if cord:
                points, normals = craft.around(lie, c + way * (bottom + long - 0.022), way, 1, 0, 30, 0.010, 0.2)
                things.append(craft.strap(points, normals, 0.012, 0.005, 'garter', cord, closed=True))
            self.put('wraps', *things)
            self.simple(things, triangles, made_of, 'shin' + s, team=team, reach=0.014, shape=[sheet])
        self.covers.append(({'shinR', 'shinL'}, (top, bottom)))

    def cuff(self, look, side='L', near=0.025, far=0.115, cord=None, made_of='leather', triangles=170, team=1.0, turns=4):
        """A bracer of leather, laced"""
        a, c = self.at('lowerarm01.' + side), self.at('wrist.' + side)
        d = (c - a).normalized()
        b = bmesh.new()
        b.from_mesh(self.body.data)
        bmesh.ops.delete(b, geom=[f for f in b.faces if self.bone_of[f.index] not in ('hand' + side, 'fore' + side)], context='FACES')
        cut(b, c - d * near, d)
        cut(b, c - d * far, -d)
        b.normal_update()
        for v, n in [(v, v.normal.copy()) for v in b.verts]: v.co += n * 0.004
        thing = craft.from_bmesh(b, 'cuff')
        thing.data.materials.clear()
        thing.data.materials.append(look)
        craft.modify(thing, 'SUBSURF', levels=1)
        craft.settle(thing)
        sheet = self.sheet(thing, 0.006)
        craft.modify(thing, 'SOLIDIFY', thickness=0.005, offset=1)
        craft.settle(thing)
        things = [thing]
        if cord:
            points, _ = craft.around(craft.tree_of(thing), c - d * (far - 0.014), d, turns, far - near - 0.028, 60, 0.004, 0.12)
            if len(points) > 3: things.append(craft.rope(points, 0.0030, 'lace', cord))
        self.put('cuffs', *things)
        self.simple(things, triangles, made_of, 'fore' + side, team=team, reach=0.010, shape=[sheet])

    def band(self, look, wide=0.030, off=0.012, team=0.0, high=0.050, tilt=0.16, knot=True, made_of='wool'):
        """Around the forehead"""
        brow = self.at('eye.L').z + high
        points, normals = craft.around(self.tree, (0, self.head.y - 0.01, brow), Vector((0, tilt, 1)), count=56, off=off, reach=0.4)
        things = [craft.strap(points, normals, wide, 0.006, 'band', look, closed=True)]
        if knot:
            back = max(points, key=lambda p: p.y)
            for s in (-1, 1): things.append(craft.rope([back, back + Vector((s * 0.02, 0.014, -0.02)), back + Vector((s * 0.026, 0.020, -0.085))], [0.008, 0.008, 0.006], 'band', look))
        self.put('band', *things)
        self.simple(things, 150, made_of, 'head', team=team, reach=0.007)

    def scarf(self, look, team=0.0, thick=0.026, triangles=420, end=0.16, made_of='wool'):
        """Wound twice around the neck, one end on the chest"""
        lie, things = self.over(), []
        for i, (z, r) in enumerate(((0.000, thick), (0.026, thick * 0.85))):
            points, _ = craft.around(self.tree, self.neck + Vector((0, 0.004, 0.018 + z)), Vector((0.10 * (1 - 2 * i), -0.42, 1)), count=40, off=r * 0.62, reach=0.16)
            things.append(craft.rope(points, [r * (1 + 0.16 * math.sin(j * 1.3 + i)) for j in range(len(points))], 'scarf', look, closed=True))
        front = min(things[0].data.vertices, key=lambda v: v.co.y + abs(v.co.x - 0.03) * 0.5).co
        path = [front + Vector((0, 0.010, 0.004))]
        for j in range(1, 6):
            x, z = front.x + 0.012 * j, front.z - end * j / 5
            hit = lie.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0)))[0]
            path.append(Vector((x, (hit.y if hit else front.y) - 0.012, z)))
        ribbon = craft.strap(path, [Vector((0, -1, 0.15))] * 6, 0.070, 0.009, 'scarf', look)
        things.append(craft.lumps(ribbon, 0.010, 0.04, self.seed))
        for t in things[:2]: craft.lumps(t, 0.014, 0.035, self.seed + 2)
        self.put('scarf', *things)
        self.simple(things, triangles, made_of, self.calm, team=team, reach=0.012)

    # --- Hair

    def grow(self, kind, thing, count, few, length, name, material, steps=5, thick=0.003, clump=0.0, **how):
        """Strands for the tall mesh, and a few broad locks that grow the same way for the low one"""
        strands = craft.coat(thing, count, length, name, material, steps=steps, thick=thick, clump=clump, **how)
        self.put(kind, strands)
        how['seed'] = how.get('seed', 0) + 7
        low = craft.coat(thing, few, (lambda p: length(p) * 1.12) if callable(length) else length * 1.12, 'locks', None, steps=3, thick=0.0125, flat=0.55, **how)
        low.hide_render = True
        return strands, low

    def fur(self, things, strands, low, look, triangles, center, on=None, **how):
        self.piece(lambda: maps.tufts([*things, strands], low, 'low ' + strands.name, triangles, center), [*things, strands], 'fur', on, hair=look, **how)

    def hair(self, long=0.055, lift=0.34, curl=0.35, count=3000, triangles=1300, few=70, swings=False, line=0.066, under=None, front=0.40):
        """All over the scalp, combed from a whorl. [under]: nothing grows above that height, where a hat sits"""
        head, eye, top = self.head, self.at('eye.L'), self.top
        middle = head + Vector((0, 0, (top - head.z) * 0.55))
        def scalp(p):
            """Above the brow in front, down to the nape behind, around the ears"""
            if p.z < head.z - 0.02 or under and p.z > under: return False
            back = (p.y - eye.y) / 0.19  # 0 at the eyes, 1 at the back of the head
            edge = eye.z + line - max(0, back - 0.18) * 0.30
            if back > 0.42 and abs(p.x) > 0.060: edge = min(edge, eye.z + 0.02)
            return p.z > edge and back > -0.02
        whorl = Vector((0, middle.y + 0.045, top))
        def comb(p, n):
            """Along the skull, away from the whorl at the back of the crown, and down where there is no skull any more"""
            away = p - whorl
            along = away - n * away.dot(n)
            return along.normalized() + Vector((0, 0.15, -1.1 if p.z < middle.z + 0.06 else -0.45))
        strands, low = self.grow('hair', self.body, count, few, lambda p: long * (front + (1 - front) * min(1, max(0, (p.y - eye.y) / 0.13))), 'hair', self.hair_look, flow=comb, lift=lift, curl=curl,
                                 thick=0.0032, seed=self.seed + 60, where=scalp, steps=7, hits=self.tree, clump=0.80)
        def loose(p, w):
            """What hangs below the ears swings"""
            free = min(1.0, max(0.0, (head.z + 0.045 - p.z) / 0.09)) * min(1.0, max(0.0, (p.y - head.y + 0.03) / 0.05))
            return {'head': 1 - free, 'hair': free} if swings else {'head': 1.0}
        self.fur([], strands, low, self.hair_look, triangles, head + Vector((0, 0, 0.11)), loose)

    def beard(self, long=0.05, triangles=800, count=2200):
        head, eye, jaw = self.head, self.at('eye.L'), self.at('jaw')
        mouth = (self.at('oris05') + self.at('oris01')) / 2
        def chin(p):
            if p.y > eye.y + 0.075 or p.z < jaw.z - 0.13: return False
            side = abs(p.x)
            if p.z > mouth.z + 0.022 + max(0, side - 0.045) * 0.9: return False
            lips = side < 0.030 and abs(p.z - mouth.z) < 0.011
            return not lips and (p - head).length < 0.24 and p.z > mouth.z - 0.075 and not (side < 0.02 and p.z > mouth.z + 0.016)
        strands, low = self.grow('hair', self.body, count, 46, lambda p: long * (1.0 if p.z < mouth.z - 0.012 else 0.28) * (1 - min(0.7, abs(p.x) * 7)) + 0.014, 'beard', self.hair_look,
                                 flow=lambda p, n: (p.x * 2.0, -0.28, -1), lift=0.5, curl=0.3, thick=0.0028, seed=self.seed + 80, where=chin, steps=6, hits=self.tree, clump=0.72)
        self.fur([], strands, low, self.hair_look, triangles, head + Vector((0, 0, 0.11)), 'head')

    def brows(self, thick=0.0006, count=170):
        for s in (-1, 1):
            e = self.at('eye.L' if s > 0 else 'eye.R')
            self.put('hair', craft.coat(self.body, count, 0.0075, 'brow', self.hair_look, flow=(s * 1.0, 0, 0.15), lift=0.10, curl=0.12, thick=thick, seed=self.seed + 90 + s, steps=3, hits=self.tree,
                                        where=lambda p, e=e: 0.018 < p.z - e.z < 0.026 and abs(p.x - e.x) < 0.026 and p.y < e.y + 0.02))

    def stubble(self): pass

    # --- The low meshes of it all

    def hidden(self, i, c):
        """Whether clothes cover a face of the body for good"""
        bone = self.bone_of[i]
        for bones, how in self.covers:
            if bone not in bones: continue
            if bone in ('footR', 'footL'): return True
            if bone.startswith('shin'):
                if how[1] + self.at('foot.' + bone[-1]).z + 0.01 < c.z < self.at('lowerleg01.' + bone[-1]).z - how[0] - 0.03: return True
            elif bone.startswith('arm'):
                a, e = self.at('upperarm01.' + bone[-1]), self.at('lowerarm01.' + bone[-1])
                t = (c - a).dot(e - a) / (e - a).length_squared
                if t < how - 0.16: return True
            elif bone.startswith('fore'):
                a, e = self.at('lowerarm01.' + bone[-1]), self.at('wrist.' + bone[-1])
                if (c - a).dot(e - a) / (e - a).length_squared < how - 1 - 0.16: return True
            elif bone == 'torso':
                if c.z < self.neck.z - 0.075 - max(0, 0.03 - c.y) * 0.25 and (how > 0 or abs(c.x) < abs(self.at('upperarm01.L').x) - 0.07): return True
            elif isinstance(how, float) and how < c.z < self.waist.z - 0.02: return True
        return False

    def pieces(self, triangles=4100):
        from unit import Piece
        head, hands = self.head, [self.at('finger3-1.' + s) for s in 'RL']
        low = part_of(self.body, lambda i, c: not self.hidden(i, c), 'low body')
        low.data.uv_layers[0].name = 'atlas'
        if hasattr(self, 'hem'):  # thighs give way to the cloth over them
            for v, n in [(v, v.normal.copy()) for v in low.data.vertices]:
                if v.co.z < self.waist.z and min((v.co - h).length for h in hands) > 0.13: v.co -= n * 0.022 * smoothly(self.hem - 0.07, self.hem + 0.03, v.co.z)
        regions = [(lambda p: p.z > head.z + 0.0 and p.y < head.y - 0.01, 2000), (lambda p: p.z > head.z + 0.02, 350), (lambda p: min((p - h).length for h in hands) < 0.11, 1100), (lambda p: True, triangles - 3100)]
        eyes = maps.duplicate(self.balls, 'low eyes')
        brows = [t for t in self.parts.get('hair', []) if t.name.split('.')[0] == 'brow']
        out = [Piece(maps.thin(low, triangles, regions), [self.body, *brows], 'skin', reach=0.012), Piece(maps.thin(eyes, 160), list(self.balls), 'skin', 'head', far=False, reach=0.004)]
        return out + [make() for make in self.low]
