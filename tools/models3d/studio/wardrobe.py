"""
People and what they wear, for all units. Somebody(who) is a person with their clothes: each garment is modelled as a tall mesh and brings its own low one, so a unit is a list
of garments and its own gear. Hair, hands and how things lie in them are here, too.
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
    top = waist.z - 0.05 if top is None else top
    def on(p, w):
        if p.z > top: return w if p.z > waist.z + 0.035 else {'hips': 1.0}
        turn = math.atan2(p.x / 0.17, -(p.y - waist.y) / 0.13) / (math.pi / 2)  # 0 in front, 1 on the left
        panels = ('skirtF', 'skirtL', 'skirtB', 'skirtR')
        k = math.floor(turn)
        share = smoothly(0.12, 0.88, turn - k)
        out = {}
        for b, x in ((panels[k % 4], 1 - share), (panels[(k + 1) % 4], share)):
            if x > 0.01: out[b] = x
        return out
    on.hangs = True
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
        self.seat()
        human.freeze(self.body, self.rig)
        woman = who['body'].get('sex') == 'female'
        human.complexion(self.body, self.rig, who.get('stubble', 0.0 if woman else 0.75), who.get('grime', 0.8), seed, 0.0 if woman else 0.7)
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
        self.measure()
        self.worn = []      # what later garments lie on
        self.carried = []   # what carries them, if somebody rides
        self._solid = {}    # see collider()
        self.hats = []      # what nothing grows through
        self.later = []     # hair, which comes after all clothes
        self.hair_look = M.strands(f'hair {seed}', who['hair'], 1.3)

    def seat(self):
        """For those who do not stand"""

    def measure(self):
        self.waist = (self.at('spine05') + self.at('spine04')) / 2
        self.neck, self.head = self.at('neck01'), self.at('head')
        self.top = max(v.co.z for v in self.body.data.vertices)
        self.ground = min(v.co.z for v in self.body.data.vertices)
        self.tree = craft.tree_of(self.body)

    def at(self, bone, tail=False): return human.at(self.rig, bone, tail)
    def put(self, kind, *things): self.parts.setdefault(kind, []).extend(things)

    def piece(self, low, tall, made_of, on=None, **how):
        from unit import Piece
        self.low.append(lambda: Piece(low() if callable(low) else low, tall, made_of, on, **how))

    def simple(self, things, triangles, made_of, on=None, shape=None, **how):
        """A low mesh that is the tall one with fewer triangles, or [shape] with fewer: cloth as a single sheet, which the game draws from both sides"""
        things = list(things)
        shape = list(shape) if shape else things
        self.piece(lambda: maps.thin(maps.duplicate(shape, 'low ' + things[0].name), triangles), things, made_of, on, **{'calm': shape is not things, **how})

    @staticmethod
    def sheet(thing, lift=0.004):
        """A copy of cloth before it gets its thickness, a little further out, to make the low mesh from"""
        out = maps.duplicate([thing], thing.name + ' sheet')
        for v, n in [(v, v.normal.copy()) for v in out.data.vertices]: v.co += n * lift
        out.hide_render = True
        return out

    def over(self, head=True, blouse=True):
        """The surface of trunk and legs with all clothes so far, without the arms, which hang beside them. Without [blouse]: nor what bulges over the belt"""
        return self._no_sleeves(blouse=blouse, trunk=part_of(self.body, lambda i, c: self.bone_of[i] not in ('armR', 'armL', 'foreR', 'foreL', 'handR', 'handL', 'head' if not head else ''), 'trunk'))

    def outermost(self):
        """Keeps places out of body and clothes: (place) → itself, or just outside of whatever lies over it there"""
        b = bmesh.new()
        for t in (self.body, *[w for w in self.worn if w not in self.hats]): b.from_mesh(t.data)
        whole = craft.from_bmesh(b, 'whole')
        tree, hat = craft.tree_of(whole), None
        bpy.data.objects.remove(whole)
        if self.hats:
            b = bmesh.new()
            for t in self.hats: b.from_mesh(t.data)
            whole = craft.from_bmesh(b, 'hats')
            hat = craft.tree_of(whole)
            bpy.data.objects.remove(whole)
        skull = self.head + Vector((0, 0.012, (self.top - self.head.z) * 0.45))
        def push(q, gap=0.0045):
            # Seen from the middle of the head, and below the chin from the axis of the neck, the first thing met from outside is what one has to be outside of
            low = self.head.z - 0.02
            c = skull if q.z > skull.z else Vector((0, skull.y + (self.neck.y - skull.y) * min(1.0, (skull.z - q.z) / (skull.z - low)), q.z))
            way = q - c
            far = way.length
            if far < 1e-4: return q
            way /= far
            hit = tree.ray_cast(c + way * 0.45, -way, 0.45)[0]
            if hit:
                least = (hit - c).length + gap
                if least > far and least - far < 0.09: far = least
            if hat:  # and below a hat it stays below it
                hit = hat.ray_cast(c, way, 0.45)[0]
                if hit: far = min(far, (hit - c).length - 0.003 - gap * 0.7)
            return c + way * far
        return push

    def collider(self, *without, triangles=10000, voxel=0.011, hats=True):
        """One closed body of everything there is, for simulations: layers that cross each other would tear the cloth between them. A copy, to be removed after use"""
        key = (len(self.worn), without, triangles, voxel, hats)
        if key in self._solid: return maps.duplicate([self._solid[key]], 'collider')
        gone = {'handR', 'handL'}
        solid = part_of(self.body, lambda i, c: self.bone_of[i] not in gone | set(without), 'solid')
        whole = maps.duplicate([solid, *self.carried, *[w for w in self.worn if hats or w not in self.hats]], 'collider')
        bpy.data.objects.remove(solid)
        craft.modify(whole, 'SOLIDIFY', thickness=voxel * 1.1, offset=-1)
        craft.modify(whole, 'REMESH', mode='VOXEL', voxel_size=voxel)
        craft.modify(whole, 'SMOOTH', factor=0.5, iterations=2)
        craft.settle(whole)
        whole = maps.thin(whole, triangles)
        whole.hide_render = True
        self._solid[key] = whole
        return maps.duplicate([whole], 'collider')

    def finish(self):
        """What has to wait for all clothes: hair, which falls over them and ends under hats"""
        for grow in self.later: grow()
        self.later = []

    # --- Weights

    def against(self, things, way, gap=0.003, most=0.15):
        """Moves what hangs at somebody's side or back along [way] until it lies against the clothes there"""
        way, lie = Vector(way).normalized(), self.over(head=False)
        far = most
        for t in things:
            for v in list(t.data.vertices)[::max(1, len(t.data.vertices) // 400)]:
                hit = lie.ray_cast(v.co - way * 0.10, way, 0.10 + most)
                if hit[0] is not None: far = min(far, hit[3] - 0.10)
        if far < most:
            for t in things: t.data.transform(Matrix.Translation(way * (far - gap)))
        return way * (far - gap) if far < most else Vector()

    def hang(self, top=None):
        """What hangs below the belt, on four panels hinged there, each corner between two of them. Above the belt it goes with the body."""
        return hanging(self.waist, top)

    # --- Clothes

    def shirt(self, look, sleeve=0.45, neck=0.0, slack=0.05, bottom=-0.036, made_of='wool', triangles=1500, team=1.0, thick=0.005, name='shirt', gap=0.010, frames=34, scoop=0.45, stiff=6, folds=0.004, loose=None, belted=0.024):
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
        craft.settle(thing)
        craft.evenly(thing)
        print('shirt:', len(thing.data.vertices), 'points')
        line, self.belted = self.waist.z, belted
        self._loosen(thing, slack * 0.55 if loose is None else loose, belted)
        craft.modify(thing, 'SMOOTH', factor=0.5, iterations=6)
        craft.settle(thing)
        pins = thing.vertex_groups.new(name='held')
        edge = self._edges(thing)
        pins.add([v.index for v in thing.data.vertices if v.co.z < line + belted or v.index in edge and v.co.z > self.neck.z - 0.10 and abs(v.co.x) < 0.13], 1.0, 'REPLACE')
        body = maps.thin(self._without_hands(), 9000)
        craft.drape(thing, body, frames=frames, pin='held', stiff=stiff, gap=gap * 0.6, shrink=-slack, mass=0.25, itself=0.004, bend=0.05 * stiff)
        bpy.data.objects.remove(body)
        # Between trunk and hanging arm cloth is pinched into fins, which would stand out as soon as the arm is lifted
        pit, mark = self.at('upperarm01.R').z - 0.10, thing.data.attributes['sleeve'].data
        sides = thing.vertex_groups.new(name='sides')
        for v in thing.data.vertices:
            k = smoothly(0.085, 0.125, abs(v.co.x)) * smoothly(line + belted, line + belted + 0.03, v.co.z) * (1 - smoothly(pit - 0.02, pit + 0.06, v.co.z)) * (1 - min(1.0, mark[v.index].value * 4))
            if k > 0: sides.add([v.index], k, 'REPLACE')
        craft.modify(thing, 'SMOOTH', factor=0.6, iterations=40, vertex_group='sides')
        craft.modify(thing, 'SMOOTH', factor=0.5, iterations=2)
        craft.modify(thing, 'SUBSURF', levels=2 if folds else 1)
        craft.settle(thing)
        if folds: self.crease(thing, folds, self.seed * 3.1)
        sheet = self.sheet(thing, thick)
        import armour
        hems = [craft.rope(ring, 0.0042, 'hem', look, closed=True) for ring in armour._rims(sheet) if sum(c.z for c in ring) / len(ring) > self.waist.z + 0.05]
        craft.modify(thing, 'SOLIDIFY', thickness=thick, offset=1)
        craft.settle(thing)
        self.put('shirt', thing, *hems)
        self.worn.append(thing)
        self.covers.append((keep - {'hips'}, sleeve))
        self.simple([thing, *hems], triangles, made_of, self._shirt_weights(), team=team, shape=[sheet])
        return thing

    def like_shirt(self):
        """Weights for straps that lie on a shirt: as the shirt has them there, or they would sink into it when an arm is raised"""
        from mathutils.kdtree import KDTree
        shirts, as_shirt = [t for t in self.worn if 'sleeve' in t.data.attributes], self._shirt_weights()
        spots = [(v.co, s.value) for t in shirts for v, s in zip(t.data.vertices, t.data.attributes['sleeve'].data)]
        tree = KDTree(len(spots))
        for i, (c, _) in enumerate(spots): tree.insert(c, i)
        tree.balance()
        return lambda q, w: as_shirt(q, w, spots[tree.find(q)[1]][1]) if spots else self.calm(q, w)

    def _loosen(self, thing, loose, belted):
        """Cloth is cut straight: it spans the hollows of the trunk, and is wider than it everywhere but at belt and shoulders"""
        from mathutils import geometry
        middle = Vector((0, (self.waist.y + self.neck.y) / 2, 0))
        arms = [(self.at('upperarm01.' + s), self.at('lowerarm01.' + s), self.at('wrist.' + s)) for s in 'RL']
        pit = arms[0][0].z - 0.10
        trunk, slices = [], {}
        mark = thing.data.attributes.new('sleeve', 'FLOAT', 'POINT').data
        for v in thing.data.vertices:
            p, sleeve = v.co, False
            # Trunk or sleeve, as what is beneath: nearest to the cloth at the side may be the arm that hangs there
            _, facing, on, _ = self.tree.ray_cast(p + v.normal * 0.003, -v.normal, 0.07)
            if on is None or facing.dot(v.normal) < 0.2: on = self.tree.find_nearest(p)[2]
            for a, e, h in arms if on is not None and self.bone_of[on].startswith(('arm', 'fore', 'hand')) else ():  # trunk or sleeve, as what is beneath
                for c, d in ((a, e), (e, h)):
                    way = (d - c).normalized()
                    t = (p - c).dot(way)
                    if (t > 0.03 if c is a else t > 0) and t < (d - c).length + 0.02 and p.x * a.x > 0:
                        away = p - c - way * t
                        v.co = p + away.normalized() * loose * 0.45 * (smoothly(0.03, 0.10, t) if c is a else 1)
                        sleeve = True
                        mark[v.index].value = smoothly(0.05, 0.08, t) if c is a else 1.0
                        break
                if sleeve: break
            if sleeve or not self.waist.z < p.z < pit + 0.06: continue
            trunk.append(v)
            slices.setdefault(round(p.z / 0.02), []).append(Vector((p.x, p.y - middle.y)))
        hulls = {}
        for k, points in slices.items():
            if len(points) > 5: hulls[k] = [points[i] for i in geometry.convex_hull_2d(points)]
        for v in trunk:
            hull = hulls.get(round(v.co.z / 0.02))
            if not hull: continue
            out = Vector((v.co.x, v.co.y - middle.y))
            r, out = out.length, out.normalized()
            for a, c in zip(hull, hull[1:] + hull[:1]):
                hit = geometry.intersect_line_line_2d(Vector((0, 0)), out * 2, a, c)
                if hit:
                    k = smoothly(self.waist.z + belted, self.waist.z + belted + 0.05, v.co.z) * (1 - smoothly(pit - 0.06, pit + 0.06, v.co.z))
                    far = r + (max(r, hit.length) - r + loose * (1 - 0.5 * abs(out.x))) * k
                    v.co.x, v.co.y = out.x * far, middle.y + out.y * far
                    break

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
        line = self.waist.z + self.belted
        def on(p, w, sleeve=None):
            """
            Held by the belt, which goes with the hips, and from there on with the body. What hangs at the sides is next to the arm, but goes with the trunk, and the sleeve with the arm:
            [sleeve]: 0 to 1, how much of one it is
            """
            if sleeve is not None:
                w = dict(w)
                side = 'R' if p.x < 0 else 'L'
                arm = sum(x for b, x in w.items() if b.startswith(('arm', 'fore', 'hand')))
                total = sum(w.values()) or 1
                if sleeve < 0.5 and arm > 0:
                    most = min(arm, total * (0.02 + 0.98 * sleeve) if p.z < self.at('upperarm01.' + side).z - 0.13 else arm)
                    w = {b: x * most / arm if b.startswith(('arm', 'fore', 'hand')) else x for b, x in w.items()}
                    w['torso'] = w.get('torso', 0) + arm - most
                elif sleeve > 0.8:
                    trunk = w.pop('hips', 0) + w.pop('torso', 0)
                    w['torso'] = min(trunk, total * 0.15)
                    w['arm' + side] = w.get('arm' + side, 0) + trunk - w['torso']
            k = smoothly(line + 0.020, line + 0.110, p.z)
            if k >= 1 or any(b.startswith(('arm', 'fore', 'hand')) and x > 0.3 for b, x in w.items()): return w
            total = sum(w.values()) or 1
            out = {b: x / total * k for b, x in w.items()}
            out['hips'] = out.get('hips', 0) + 1 - k
            return out
        on.sleeves = True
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

    def skirt(self, look, long=0.40, flare=0.50, folds=9, deep=0.13, ragged=0.0, top=-0.014, made_of='wool', triangles=640, team=1.0, thick=0.006, name='skirt', seed=None, back=0.10, stiff=10, trim=None, trim_team=0.5, hide=False):
        """Hangs from the belt by the cloth simulation. [trim]: a border of another cloth, as share of the length"""
        k = self.seed if seed is None else seed
        trunk = self._without_hands(arms=True)
        tree = craft.tree_of(trunk)  # its top is under the shirt, so that the belt lies close
        b = bmesh.new()
        down = b.verts.layers.float.new('down')
        count, rows = 96, 20
        w = self.waist + Vector((0, 0, top))
        ring, _ = craft.around(tree, (0, w.y, w.z), (0, 0, 1), count=count, off=0.002)
        count = len(ring)
        grid = []
        for r in range(rows + 1):
            t = r / rows
            line, around = [], []
            for p in ring:
                way, c = Vector((p.x, p.y - w.y, 0)).normalized(), Vector((0, w.y, p.z - long * t))
                hit = tree.ray_cast(c + way * 0.5, -way, 0.45)[0] if long * t < 0.16 else None
                around.append((hit - c).length if hit else 0.0)
            for _ in range(20): around = [max(x, (around[i - 1] + around[(i + 1) % count]) / 2) for i, x in enumerate(around)]  # cloth spans what is hollow
            for i, p in enumerate(ring):
                out = Vector((p.x, p.y - w.y, 0))
                a = 2 * math.pi * i / count
                long_ = long * (1 + ragged * (0.07 * math.sin(a * 3 + k) + 0.05 * math.sin(a * 7 + 2 * k)))
                free = max(0.0, (t * long - 0.058) / (long - 0.058))  # above that the belt holds it
                wide = 1 + flare * free + deep * free * (math.sin(a * folds + k) + 0.45 * math.sin(a * (folds * 2 - 3) + 2 * k))
                x, y, z = out.x * wide, out.y * wide * (1 + back * free), p.z - long_ * t
                least = around[i] + 0.003 + 0.007 * smoothly(0.025, 0.060, t * long)
                if math.hypot(x, y) < least:  # around the hips, where they are wider than the waist
                    way = Vector((x, y, 0)).normalized()
                    x, y = way.x * least, way.y * least
                v = b.verts.new((x, w.y + y, z))
                v[down] = t
                line.append(v)
            grid.append(line)
        for r in range(rows):
            for i in range(count): b.faces.new((grid[r][i], grid[r][(i + 1) % count], grid[r + 1][(i + 1) % count], grid[r + 1][i]))
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        cloth = craft.from_bmesh(b, name, look)
        pins = cloth.vertex_groups.new(name='held')
        pins.add(range(count * (2 + int(0.040 / (long / rows)))), 1.0, 'REPLACE')
        below = [x for x in self.worn if 'skirt' in x.name]
        if below:  # laid over the one that is there, not draped: two cloths that fall at once tear through each other
            under = maps.duplicate([trunk, *below], 'under')
            lie = craft.tree_of(under)
            bpy.data.objects.remove(under)
            values = [d.value for d in cloth.data.attributes['down'].data]
            for v in cloth.data.vertices:
                out = Vector((v.co.x, v.co.y - w.y, 0)).normalized()
                hit = lie.ray_cast(Vector((0, w.y, v.co.z)) + out * 0.6, -out, 0.6)[0]
                if hit: v.co = Vector((hit.x, hit.y, v.co.z)) + out * (0.006 + 0.010 * values[v.index])
            craft.modify(cloth, 'SMOOTH', factor=0.5, iterations=2)
            craft.settle(cloth)
        else: craft.drape(cloth, trunk, frames=36, pin='held', stiff=stiff, gap=0.008)
        bpy.data.objects.remove(trunk)
        craft.modify(cloth, 'SUBSURF', levels=1)
        craft.settle(cloth)
        if below: self.keep_out(cloth, below, gap=0.009, rounds=1, far=0.05)
        border = None
        if trim:
            border = self._by_attribute(cloth, 'down', lambda x: x > 1 - trim[0], name + ' trim', trim[1])
            for v, n in [(v, v.normal.copy()) for v in border.data.vertices]: v.co += n * 0.0045
        if border:  # the low cloth ends below the border, and does not go on behind it
            upper = self._by_attribute(cloth, 'down', lambda x: x < 1 - trim[0] + 0.012, name, look)
            sheets = [self.sheet(t, thick) for t in (upper, border)]
            bpy.data.objects.remove(upper)
        else: sheets = [self.sheet(cloth, thick)]
        for t in (cloth, border):
            if not t: continue
            craft.modify(t, 'SOLIDIFY', thickness=thick, offset=1)
            craft.settle(t)
            self.put('skirt', t)
        self.worn.append(cloth)
        self.covers.append(({'hips', 'legR', 'legL'}, w.z - (long - 0.08 if hide else min(long - 0.06, 0.28))))
        if hide: self.covers.append(({'shinR', 'shinL'}, (-0.5, w.z - long + 0.05 - self.at('foot.L').z)))  # a long dress: no leg may look through it on the way
        self.hem = min(getattr(self, 'hem', 9), w.z - long)
        self.simple([cloth], triangles, made_of, self.hang(w.z - 0.05), team=team, shape=sheets[:1])
        if border: self.simple([border], triangles // 3, made_of, self.hang(w.z - 0.05), team=trim_team, reach=0.018, shape=sheets[1:], margin=0.007)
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

    def belt(self, look, wide=0.050, down=0.018, knot=True, made_of='leather', triangles=300, team=1.0, buckle=None, off=0.002, thick=0.007, ends=(0.20, 0.15)):
        """Around shirt and skirt. Without [buckle] it is tied, and its [ends] hang from the knot as the simulation lets them fall"""
        lie = self.over(blouse=False)
        thing, points, normals = self._hoop(lie, self.waist.z - down, wide, thick, off, look, 'belt')
        things = [thing]
        front = min(points, key=lambda p: p.y + abs(p.x) * 0.3)
        self.worn.append(things[0])
        hang = []
        if knot and not buckle:
            high, out = wide / 2 + 0.006, thick / 2 + 0.004
            ring = [front + Vector(q) for q in ((0, -out - 0.004, 0), (0, -out - 0.002, high * 0.7), (0, 0, high), (0, out, high * 0.7), (0, out + 0.001, 0), (0, out, -high * 0.7), (0, 0, -high), (0, -out - 0.002, -high * 0.7))]
            fan = [Vector(q) for q in ((0, -1, 0), (0, -1, 0.7), (0, 0, 1), (0, 1, 0.7), (0, 1, 0), (0, 1, -0.7), (0, 0, -1), (0, -1, -0.7))]
            lap = craft.strap(ring, fan, 0.026, thick * 0.8, 'belt lap', look, closed=True)
            craft.modify(lap, 'SUBSURF', levels=1)
            things.append(craft.settle(lap))
            for i, long in enumerate(ends):
                hang.append(self.tail(front + Vector((0.007 * (1 - 2 * i), -out, -high * 0.55)), long, min(wide * 0.55, 0.030), look, thick * 0.7, lean=0.16 * (1 - 2 * i), name='belt end', first=0.004 * i))
        if buckle:
            plate = craft.lathe([(0.0, 0.006), (0.012, 0.0055), (0.026, 0.003), (0.030, 0.0), (0.0, -0.002)], 'buckle', buckle, 28)
            craft.move(plate, turn=(90, 0, 0), size=wide / 0.055)
            craft.move(plate, at=front + Vector((0, -thick / 2 - 0.001, 0)))
            things.append(plate)
        self.put('belt', *things, *hang)
        self.simple(things, triangles, made_of, 'hips', team=team, reach=0.010, margin=0.010)
        if hang: self.simple(hang, 60, made_of, self.hang(), team=team, reach=0.008)
        return front

    def tail(self, start, long, wide, look, thick=0.005, lean=0.0, out=(0, -1, 0), name='tail', first=0.0, steps=14):
        """The end of a belt, a scarf or a kerchief: a strip that hangs from [start] over what is there, by the cloth simulation. [out]: away from the body"""
        out = Vector(out).normalized()
        side = Vector((0, 0, 1)).cross(out).normalized()
        under = self.collider()
        lie, b, rows = craft.tree_of(under), bmesh.new(), []
        least = 0.0
        for i in range(steps + 1):
            t = i / steps
            q = start + Vector((0, 0, -long * t)) + side * lean * long * t
            hit = lie.ray_cast(q + out * 0.5, -out, 0.9)[0]
            least = max(0.0, (hit - q).dot(out) + 0.010 + first) if hit else least
            rows.append([b.verts.new(q + out * least + side * wide * k) for k in (-0.5, 0, 0.5)])
        for r, q in zip(rows, rows[1:]):
            for k in (0, 1): b.faces.new((r[k], r[k + 1], q[k + 1], q[k]))
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        cloth = craft.from_bmesh(b, name, look)
        held = cloth.vertex_groups.new(name='held')
        held.add(range(6), 1.0, 'REPLACE')
        held.add(range(6, 3 * steps + 3), 0.10, 'REPLACE')  # leather and thick wool keep something of their shape
        craft.drape(cloth, under, frames=24, pin='held', stiff=25, gap=0.004, mass=0.3, bend=4.0)
        bpy.data.objects.remove(under)
        craft.modify(cloth, 'SUBSURF', levels=1)
        craft.modify(cloth, 'SOLIDIFY', thickness=thick, offset=0)
        craft.modify(cloth, 'BEVEL', width=thick * 0.3, segments=1)
        return craft.settle(cloth)

    def _hoop(self, lie, z, wide, thick, off, look, name):
        """A band around the waist that is drawn tight: its upper and its lower edge each as wide as what is there"""
        rows = [self._girth(lie, z + k * wide, wide * 0.28, off + thick / 2)[0] for k in (-0.38, 0.0, 0.38)]
        ways = self._girth(lie, z, wide * 0.3, 0)[1]
        b, count, grid = bmesh.new(), len(ways), []
        for i, way in enumerate(ways):
            low, mid, high = (Vector((r[i].x, r[i].y - self.waist.y)).length for r in rows)
            mid = max(mid, (low + high) / 2)
            low, high = min(max(low, mid - 0.008), mid + 0.003), min(max(high, mid - 0.010), mid + 0.003)
            c = Vector((0, self.waist.y, z))
            rows[1][i] = c + way * mid
            grid.append([b.verts.new(c + way * r + Vector((0, 0, k * wide))) for r, k in ((low + (low - mid) * 0.3, -0.5), (low * 0.6 + mid * 0.4, -0.25), (mid, 0), (high * 0.6 + mid * 0.4, 0.25), (high + (high - mid) * 0.3, 0.5))])
        for i in range(count):
            for k in range(4): b.faces.new((grid[i][k], grid[(i + 1) % count][k], grid[(i + 1) % count][k + 1], grid[i][k + 1]))
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        thing = craft.from_bmesh(b, name, look)
        craft.modify(thing, 'SOLIDIFY', thickness=thick, offset=0.0)
        craft.modify(thing, 'BEVEL', width=thick * 0.3, segments=2)
        return craft.settle(thing), rows[1], ways

    def _girth(self, lie, z, wide, off, count=72):
        """A ring around the waist that is as far out as the farthest thing behind a band of that width"""
        middle, far = Vector((0, self.waist.y, 0)), []
        ways = [Vector((math.sin(2 * math.pi * i / count), -math.cos(2 * math.pi * i / count), 0)) for i in range(count)]
        for way in ways:
            hits = [lie.ray_cast(middle + Vector((0, 0, z + dz * wide)) + way * 0.6, -way, 0.6)[0] for dz in (-0.5, -0.25, 0, 0.25, 0.5)]
            far.append(max([Vector((h.x, h.y - self.waist.y)).length for h in hits if h] or [0.15]))
        for _ in range(2): far = [max(far[i], (far[i - 1] + far[(i + 1) % count]) / 2) for i in range(count)]
        return [middle + Vector((0, 0, z)) + w * (f + off) for w, f in zip(ways, far)], ways

    def panel(self, look, wide=0.14, long=0.34, aside=0.0, down=0.060, team=0.5, triangles=240, girdle=0.05):
        """A sash: once around under the belt, and a broad end in front"""
        lie, k = self.over(), self.seed
        things = []
        sash, points, normals = self._hoop(self.over(blouse=False), self.waist.z - down - 0.006, girdle or 0.02, 0.006, 0.001, look, 'sash')
        front = min(points, key=lambda p: p.y)
        if girdle: things.append(sash)
        else: bpy.data.objects.remove(sash)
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
        for _ in range(5):  # under tension it spans what is hollow
            for i in range(len(points)):
                middle = (points[i - 1] + points[(i + 1) % len(points)]) / 2
                behind = (middle - points[i]).dot(normals[i])
                if behind > 0: points[i] = points[i] + normals[i] * behind * 0.9
        thing = craft.strap(points, normals, wide, 0.006, name, look, closed=True)
        self.put('belt', thing)
        self.worn.append(thing)
        self.simple([thing], triangles, made_of, on, team=team, reach=0.008)
        return points

    def _no_sleeves(self, trunk, blouse=True):
        """Body and clothes without arms"""
        ways = [(self.at(a + s), self.at(e + s), r) for s in 'RL' for a, e, r in (('upperarm01.', 'lowerarm01.', 0.085), ('lowerarm01.', 'wrist.', 0.075))]
        def far(c):
            for a, e, r in ways:
                t = (c - a).dot(e - a) / (e - a).length_squared
                if (0.25 if r > 0.08 else 0) < t < 1.1 and (c - a - (e - a) * t).length < r: return False
            return True
        b = bmesh.new()
        for t in (trunk, *self.worn):
            known = len(b.faces)
            b.from_mesh(t.data)
            if 'sleeve' in t.data.attributes:
                sleeve = b.verts.layers.float['sleeve']
                b.faces.ensure_lookup_table()
                bmesh.ops.delete(b, geom=[f for f in b.faces[known:] if sum(v[sleeve] for v in f.verts) > 0.5 * len(f.verts)], context='FACES')
            elif t is not trunk:  # what lies over an arm; but not the flank beside it, where straps and belts go around
                b.faces.ensure_lookup_table()
                bmesh.ops.delete(b, geom=[f for f in b.faces[known:] if not far(f.calc_center_median())], context='FACES')
            if not blouse and 'shirt' in t.name:
                b.faces.ensure_lookup_table()
                line = self.waist.z + getattr(self, 'belted', 0.024)
                bmesh.ops.delete(b, geom=[f for f in b.faces[known:] if line < f.calc_center_median().z < line + 0.10], context='FACES')
        whole = craft.from_bmesh(b, 'whole')
        tree = craft.tree_of(whole)
        for t in (trunk, whole): bpy.data.objects.remove(t)
        return tree

    def mantle(self, look, reach=0.30, open_at=None, made_of='wool', triangles=820, team=0.5, trim=None, trim_team=1.0, thick=0.007, name='mantle', fold=0.040, frames=22, neck=0.080, lift=0.0, clasp=None, stiff=8):
        """A round cape, cut so that it lies on the shoulders and falls in folds from there. [open_at]: degrees from the front, to the left, where it is open and pinned; None for one that is pulled over the head"""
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
                if hit: r = max(r, (Vector((hit.x, hit.y, 0)) - Vector((at.x, at.y, 0))).length + 0.016)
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
                spot = spot + out * fold * t ** 1.5 * (0.5 + 0.5 * math.sin(a * 11 + self.seed + 1.1 * math.sin(a * 4 + self.seed))) * (0.55 + 0.45 * math.sin(a * 3 + 2 * self.seed))
                v = b.verts.new(spot)
                v[down] = t
                grid[r_].append(v)
        for r in range(rows):
            for i in range(count if open_at is None else count - 1): b.faces.new((grid[r][i], grid[r + 1][i], grid[r + 1][(i + 1) % count], grid[r][(i + 1) % count]))
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        cloth = craft.from_bmesh(b, name, look)
        if sum(p.normal.dot(p.center - at) for p in cloth.data.polygons) < 0: cloth.data.flip_normals()
        pins = cloth.vertex_groups.new(name='held')
        pins.add([i * (rows + 1) + r for i in range(count) for r in range(3)], 1.0, 'REPLACE')  # around the neck
        craft.modify(cloth, 'SMOOTH', factor=0.5, iterations=4)
        craft.settle(cloth)
        bpy.data.objects.remove(under)
        if frames:
            under = self.collider('head')
            craft.drape(cloth, under, frames=frames, pin='held', stiff=stiff, gap=0.007, mass=0.35)
            bpy.data.objects.remove(under)
        craft.modify(cloth, 'SUBSURF', levels=1)
        craft.settle(cloth)
        self.keep_out(cloth, [trunk, *self.worn], gap=0.008, rounds=2, far=0.03)
        bpy.data.objects.remove(trunk)
        for v in cloth.data.vertices:  # around the neck, not in it
            if v.co.z < self.neck.z - 0.05: continue
            out = Vector((v.co.x, v.co.y - self.neck.y, 0))
            far, out = out.length, out.normalized()
            o = Vector((0, self.neck.y, v.co.z))
            hit = self.tree.ray_cast(o + out * 0.12, -out, 0.12)[0]
            if hit and far < (hit - o).length + 0.008 and far < 0.12: v.co = o + out * ((hit - o).length + 0.008)
        border = None
        if trim:
            border = self._by_attribute(cloth, 'down', lambda x: x > 1 - trim[0], name + ' trim', trim[1])
            for v, n in [(v, v.normal.copy()) for v in border.data.vertices]: v.co += n * 0.0045
        if border:  # the low cloth ends below the border, and does not go on behind it
            upper = self._by_attribute(cloth, 'down', lambda x: x < 1 - trim[0] + 0.012, name, look)
            sheets = [self.sheet(t, thick) for t in (upper, border)]
            bpy.data.objects.remove(upper)
        else: sheets = [self.sheet(cloth, thick)]
        for t in (cloth, border):
            if not t: continue
            craft.modify(t, 'SOLIDIFY', thickness=thick, offset=1)
            craft.settle(t)
            self.put('mantle', t)
        self.worn.append(cloth)
        self.simple([cloth], triangles, made_of, self.calm, team=team, shape=sheets[:1], margin=0.085)  # its hem swings over the arms
        if border: self.simple([border], triangles // 3, made_of, self.calm, team=trim_team, reach=0.018, shape=sheets[1:], margin=0.007)
        if clasp:
            pin = craft.lathe([(0.0, 0.008), (0.010, 0.007), (0.019, 0.003), (0.021, 0.0), (0.0, -0.003)], 'clasp', clasp, 24)
            lie, edges = craft.tree_of(cloth), []
            for d in (-9, 9, -14, 14):
                a = math.radians((open_at or 0) + d)
                out = Vector((math.sin(a), -math.cos(a), 0))
                hit = lie.ray_cast(Vector((at.x, at.y, at.z - 0.045)) + out * 0.5, -out, 0.5 - neck * 0.3)[0]
                if hit: edges.append(hit)
            a = math.radians(open_at or 0)
            out = Vector((math.sin(a), -math.cos(a), 0.25)).normalized()
            spot = sum(edges, Vector()) / max(1, len(edges)) + out * 0.010
            pin.data.transform(Matrix.Translation(spot) @ out.to_track_quat('Z', 'Y').to_matrix().to_4x4())
            bar = craft.rope([spot + Vector((-0.034, 0.004, 0.004)), spot + Vector((0, -0.004, 0.0)), spot + Vector((0.034, 0.004, -0.004))], [0.0022, 0.0034, 0.0016], 'clasp', clasp)
            pin = craft.join([pin, bar], 'clasp')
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
                out['arm' + b[-1]] = out.get('arm' + b[-1], 0) + x * 0.78
                out['torso'] = out.get('torso', 0) + x * 0.22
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
            lie = craft.tree_of(shoe)
            middle = (min(v.co.y for v in shoe.data.vertices) + max(v.co.y for v in shoe.data.vertices)) / 2
            points, _ = craft.around(lie, (c.x, middle, self.ground + 0.017), (0, 0, 1), count=44, off=-0.001, reach=0.25)
            welt = craft.rope(points, 0.0070, 'sole', M.hide('sole', (0.10, 0.060, 0.035)), closed=True)
            for v in welt.data.vertices: v.co.z = self.ground + 0.012 + (v.co.z - self.ground - 0.017) * 1.5
            things.append(welt)
            if cord:
                for z, t in ((c.z + high - 0.010, 1), (c.z + high - 0.022, 1)):
                    points, _ = craft.around(lie, (c.x, c.y, z), (0, 0, 1), t, 0, 30, 0.003)
                    things.append(craft.rope(points, 0.0034, 'lace', cord, closed=True))
                top = c + Vector((0, -0.045, -0.005))
                for i in range(4):
                    y = -0.050 - 0.022 * i
                    a, e = (lie.ray_cast(Vector((c.x + d, c.y + y - 0.012 * (d > 0), c.z + 0.12)), Vector((0, 0, -1)))[0] for d in (-0.016, 0.016))
                    if a and e: things.append(craft.rope([a + Vector((0, 0, 0.001)), (a + e) / 2 + Vector((0, 0, 0.005)), e + Vector((0, 0, 0.001))], 0.0030, 'lace', cord))
            self.put('shoes', *things)
            self.simple(things, triangles, made_of, self._ankle(s), shape=[sheet], margin=0.008)
        self.covers.append(({'footR', 'footL'}, None))

    def _ankle(self, s):
        """Shoe and wrap bend where the skin beneath does, both the same way"""
        c = self.at('foot.' + s)
        def on(p, w):
            k = smoothly(c.z - 0.020, c.z + 0.050, p.z - 0.25 * (p.y - c.y))
            return {'shin' + s: k + 1e-6, 'foot' + s: 1 - k + 1e-6}
        return on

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
            for v, n in [(v, v.normal.copy()) for v in b.verts]: v.co += n * (0.002 + 0.005 * smoothly(0.0, 0.03, a.z - top - v.co.z))  # ends close to the leg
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
            things.append(craft.strap(points, normals, long / turns * 1.22, 0.004, 'winding', look, lie=lie, off=0.0, over=0.004))
            if cord:
                points, normals = craft.around(lie, c + way * (bottom + long - 0.022), way, 1, 0, 30, 0.010, 0.2)
                things.append(craft.strap(points, normals, 0.012, 0.004, 'garter', cord, closed=True, lie=craft.tree_of(things[-1]), off=0.0005))
            self.put('wraps', *things)
            self.simple(things, triangles, made_of, self._ankle(s), team=team, reach=0.014, shape=[sheet])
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
        self.hats.append(things[0])  # hair goes below it
        self.simple(things, 300, made_of, 'head', team=team, reach=0.007)

    def scarf(self, look, team=0.0, thick=0.026, triangles=420, end=0.16, made_of='wool'):
        """Wound twice around the neck, one end on the chest"""
        lie, things = self.over(), []
        for i, (z, r) in enumerate(((0.000, thick), (0.026, thick * 0.85))):
            points, _ = craft.around(self.tree, self.neck + Vector((0, 0.004, 0.018 + z)), Vector((0.10 * (1 - 2 * i), -0.42, 1)), count=40, off=r * 0.62, reach=0.16)
            things.append(craft.rope(points, [r * (1 + 0.16 * math.sin(j * 1.3 + i)) for j in range(len(points))], 'scarf', look, closed=True))
        front = min(things[0].data.vertices, key=lambda v: v.co.y + abs(v.co.x - 0.03) * 0.5).co.copy()
        self.worn += things
        ribbon = self.tail(front + Vector((0, 0.008, 0.002)), end, 0.070, look, 0.008, lean=0.2, name='scarf')
        things.append(craft.lumps(ribbon, 0.006, 0.04, self.seed))
        for t in things[:2]: craft.lumps(t, 0.014, 0.035, self.seed + 2)
        self.put('scarf', *things)
        self.simple(things, triangles, made_of, self.calm, team=team, reach=0.012, margin=0.012)

    # --- Hair

    def grow(self, kind, thing, count, few, length, name, material, steps=5, thick=0.003, clump=0.0, **how):
        """Strands for the tall mesh, and a few broad locks that grow the same way for the low one"""
        strands = craft.coat(thing, count, length, name, material, steps=steps, thick=thick, clump=clump, **how)
        self.put(kind, strands)
        how['seed'] = how.get('seed', 0) + 7
        if 'push' in how:  # broad locks have to keep farther away
            near = how['push']
            how['push'] = lambda q: near(q, 0.011)
        low = craft.coat(thing, few, (lambda p: length(p) * 1.12) if callable(length) else length * 1.12, 'locks', None, steps=3, thick=0.0125, flat=0.55, **how)
        low.hide_render = True
        return strands, low

    def fur(self, things, strands, low, look, triangles, center, on=None, **how):
        self.piece(lambda: maps.tufts([*things, strands], low, 'low ' + strands.name, triangles, center), [*things, strands], 'fur', on, hair=look, **how)

    def _bare(self, where):
        """[where], but not below a hat: nothing grows there"""
        if not self.hats: return where
        b = bmesh.new()
        for h in self.hats: b.from_mesh(h.data)
        whole = craft.from_bmesh(b, 'hats')
        tree = craft.tree_of(whole)
        bpy.data.objects.remove(whole)
        skull = self.head + Vector((0, 0.012, (self.top - self.head.z) * 0.45))
        def under(p):
            way = (p - skull).normalized()
            return tree.ray_cast(p, way, 0.10)[0] is not None
        # Close to the rim a little still shows
        return lambda p: where(p) and not (under(p) and under(p - Vector((0, 0, 0.016))) and under(p + Vector((0, -0.016, 0))))

    def _locks(self, name, where, length, flow, lift, curl, count, few, triangles, on, thick, clump, steps, seed, guides=110, hold=0.25):
        push, where = self.outermost(), self._bare(where)
        mesh = self.body.data
        if not any(where(f.center) for f in mesh.polygons): return
        under = self.collider(hats=False)
        fallen = craft.fallen(self.body, guides, length, flow, where, [under], push, lift, seed, hold=hold)
        bpy.data.objects.remove(under)
        strands, low = self.grow('hair', self.body, count, few, length, name, self.hair_look, flow=flow, lift=lift, curl=curl, thick=thick, seed=seed, where=where, steps=steps, clump=clump, guides=fallen, push=push)
        from unit import Piece
        def shell():
            low_ = maps.tufts([strands], low, 'low ' + name, triangles, self.head + Vector((0, 0, 0.11)))
            for v in low_.data.vertices: v.co = push(v.co, 0.0065)
            return low_
        self.piece(shell, [strands], 'fur', on, hair=self.hair_look, margin=0.03)

    def hair(self, long=0.055, lift=0.34, curl=0.35, count=3000, triangles=1300, few=70, swings=False, line=0.066, under=None, front=0.40):
        """All over the scalp, combed from a whorl, and then let fall over what is worn. Grows after everything else, see finish()."""
        head, eye, top = self.head, self.at('eye.L'), self.top
        middle = head + Vector((0, 0, (top - head.z) * 0.55))
        def scalp(p):
            """Above the brow in front, down to the nape behind, around the ears"""
            if p.z < head.z - 0.02: return False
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
        def loose(p, w):
            """What hangs free below the ears swings; what reaches the shoulders lies on them, and stays there when the head turns"""
            if long > 0.10:
                k = 0.9 * smoothly(head.z + 0.03, self.neck.z - 0.02, p.z)
                below = {b: x for b, x in w.items() if b != 'head'} or {'torso': 1.0}  # a shoulder that rises takes what lies on it along
                whole = sum(below.values())
                return {'head': 1 - k, **{b: (k + 1e-6) * x / whole for b, x in below.items()}}
            free = min(1.0, max(0.0, (head.z + 0.045 - p.z) / 0.09)) * min(1.0, max(0.0, (p.y - head.y + 0.03) / 0.05))
            if swings: return {'head': 1 - free, 'hair': free}
            k = 0.6 * smoothly(-0.02, 0.05, head.z - p.z)
            return {'head': 1 - k, 'torso': k + 1e-6}
        self.later.append(lambda: self._locks('hair', scalp, lambda p: long * (front + (1 - front) * min(1, max(0, (p.y - eye.y) / 0.13))), comb, lift, curl, count, few, triangles, loose, 0.0032, 0.80, 7, self.seed + 60))

    def beard(self, long=0.05, triangles=800, count=2200):
        head, eye, jaw = self.head, self.at('eye.L'), self.at('jaw')
        mouth = (self.at('oris05') + self.at('oris01')) / 2
        def chin(p):
            if p.y > eye.y + 0.075 or p.z < jaw.z - 0.13: return False
            side = abs(p.x)
            if p.z > mouth.z + 0.022 + max(0, side - 0.045) * 0.9: return False
            lips = side < 0.030 and abs(p.z - mouth.z) < 0.011
            return not lips and (p - head).length < 0.24 and p.z > mouth.z - 0.075 and not (side < 0.02 and p.z > mouth.z + 0.016)
        def length(p): return long * (1.0 if p.z < mouth.z - 0.012 else 0.28) * (1 - min(0.7, abs(p.x) * 7)) + 0.014
        def on(p, w):
            """What lies on the chest stays there by half when the head turns"""
            k = 0.5 * smoothly(0.045, 0.115, jaw.z - p.z)
            return {'head': 1 - k, 'torso': k + 1e-6}
        self.later.append(lambda: self._locks('beard', chin, length, lambda p, n: (p.x * 2.0, -0.28, -1), 0.5, 0.3, count, 46, triangles, on, 0.0028, 0.72, 6, self.seed + 80, guides=90, hold=0.45))

    def brows(self, thick=0.0012, count=300):
        for s in (-1, 1):
            e = self.at('eye.L' if s > 0 else 'eye.R')
            self.put('hair', craft.coat(self.body, count, 0.0075, 'brow', self.hair_look, flow=(s * 1.0, 0, 0.15), lift=0.34, curl=0.10, thick=thick, seed=self.seed + 90 + s, steps=3, hits=self.tree,
                                        where=lambda p, e=e: 0.018 < p.z - e.z < 0.026 and abs(p.x - e.x) < 0.026 and p.y < e.y + 0.02))

    def stubble(self): pass

    # --- The low meshes of it all

    def hidden(self, i, c):
        """Whether clothes cover a face of the body for good"""
        bone = self.bone_of[i]
        for bones, how in self.covers:
            if bone not in bones: continue
            if bone in ('footR', 'footL'): return True
            if bone == 'head':
                if c.z > how: return True
                continue
            if bone.startswith('shin'):
                if how[1] + self.at('foot.' + bone[-1]).z + 0.01 < c.z < self.at('lowerleg01.' + bone[-1]).z - how[0] - 0.03: return True
            elif bone.startswith('arm'):
                a, e = self.at('upperarm01.' + bone[-1]), self.at('lowerarm01.' + bone[-1])
                t = (c - a).dot(e - a) / (e - a).length_squared
                if t < how - 0.34: return True
            elif bone.startswith('fore'):
                a, e = self.at('lowerarm01.' + bone[-1]), self.at('wrist.' + bone[-1])
                if (c - a).dot(e - a) / (e - a).length_squared < how - 1 - 0.34: return True
            elif bone == 'torso':
                if c.z < self.neck.z - 0.075 - max(0, 0.03 - c.y) * 0.25 and (how > 0 or abs(c.x) < abs(self.at('upperarm01.L').x) - 0.07): return True
            elif isinstance(how, float) and how < c.z < self.waist.z - 0.02: return True
        return False

    def pieces(self, triangles=4100):
        assert not self.later, 'finish() first'
        from unit import Piece
        head, hands = self.head, [self.at('finger3-1.' + s) for s in 'RL']
        low = part_of(self.body, lambda i, c: not self.hidden(i, c), 'low body')
        low.data.uv_layers[0].name = 'atlas'
        if hasattr(self, 'hem'):  # thighs give way to the cloth over them
            for v, n in [(v, v.normal.copy()) for v in low.data.vertices]:
                if v.co.z < self.waist.z and min((v.co - h).length for h in hands) > 0.13: v.co -= n * 0.022 * smoothly(self.hem - 0.07, self.hem + 0.03, v.co.z)
        regions = [(lambda p: p.z > head.z + 0.0 and p.y < head.y - 0.01, 2000), (lambda p: p.z > head.z + 0.02, 350), (lambda p: min((p - h).length for h in hands) < 0.11, 1100), (lambda p: True, max(1500, triangles - 3100))]  # shares of it
        eyes = maps.duplicate(self.balls, 'low eyes')
        b = bmesh.new()  # what can be seen of them, each in one piece on the picture: an iris is a few pixels wide
        b.from_mesh(eyes.data)
        bmesh.ops.delete(b, geom=[f for f in b.faces if f.normal.y > -0.05], context='FACES')
        b.to_mesh(eyes.data)
        b.free()
        eyes = maps.thin(eyes, 130)
        flat = eyes.data.uv_layers.get('atlas') or eyes.data.uv_layers.new(name='atlas')
        for l in eyes.data.loops: flat.data[l.index].uv = eyes.data.vertices[l.vertex_index].co.xz
        brows = [t for t in self.parts.get('hair', []) if t.name.split('.')[0] == 'brow']
        out = [Piece(maps.thin(low, triangles, regions), [self.body, *brows], 'skin', reach=0.012), Piece(eyes, list(self.balls), 'skin', 'head', far=False, reach=0.004, small=3.0)]
        return out + [make() for make in self.low]
