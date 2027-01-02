"""
People of a gun's or an engine's crew: wardrobe.Somebody with fewer triangles, as several of them make one unit, and with clothes the wardrobe does not have yet: trousers, breeches,
coats with tails and facings, caps, hats and helmets.
"""
import math
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import craft
import human
import maps
import materials as M
from groom import Groomed
from wardrobe import Somebody, cut, part_of, smoothly

EUROPE = {'caucasian': 1.0}


def cloth(name, color, deep=0.88): return M.woven(name, color, threads=700, deep=deep)


def dye(name='dyed wool'): return cloth(name, (0.80, 0.80, 0.80))


def gunner(build, seed, scowl, k, people=EUROPE, skin='young_caucasian_male', tint=(0.86, 0.69, 0.56), hair=(0.10, 0.06, 0.035), iris=(0.12, 0.08, 0.04), **more):
    body, details = human.somebody(build, people, seed, scowl)
    return Crewman(dict(body=body, details=details, skin=skin, tint=tint, hair=hair, iris=iris, **more), k)


class Crewman(Groomed, Somebody):
    upper = False  # only what looks out of a hatch: from the belt up

    def pieces(self, triangles=2300):
        """As in the wardrobe, with a face and hands for somebody who is seen from a little farther away"""
        from unit import Piece
        head, hands = self.head, [self.at('finger3-1.' + s) for s in 'RL']
        low = part_of(self.body, lambda i, c: not self.hidden(i, c), 'low body')
        low.data.uv_layers[0].name = 'atlas'
        if hasattr(self, 'hem'):
            for v, n in [(v, v.normal.copy()) for v in low.data.vertices]:
                if v.co.z < self.waist.z and min((v.co - h).length for h in hands) > 0.13: v.co -= n * 0.022 * smoothly(self.hem - 0.07, self.hem + 0.03, v.co.z)
        regions = [(lambda p: p.z > head.z + 0.0 and p.y < head.y - 0.01, 0.42), (lambda p: p.z > head.z + 0.02, 0.06), (lambda p: min((p - h).length for h in hands) < 0.11, 0.30), (lambda p: True, 0.22)]
        eyes = maps.duplicate(self.balls, 'low eyes')
        brows = [t for t in self.parts.get('hair', []) if t.name.split('.')[0] in ('brow', 'moustache', 'beard')]
        out = [Piece(maps.thin(low, triangles, regions), [self.body, *brows], 'skin', reach=0.012), Piece(maps.thin(eyes, 72), list(self.balls), 'skin', 'head', far=False, reach=0.004)]
        return out + [make() for make in self.low]

    def trousers(self, look, bottom=0.03, wide=0.020, made_of='wool', triangles=520, team=1.0, blouse=0.0, folds=0.010, name='trousers', knee=None):
        """Cut from hips and legs, wider than they are, creased at knee and crotch. [bottom]: above the ankle, [knee]: or how far below the knee breeches end, [blouse]: how much they bulge over boots"""
        b = bmesh.new()
        b.from_mesh(self.body.data)
        b.faces.ensure_lookup_table()
        keep = {'hips', 'legR', 'legL', 'shinR', 'shinL', 'torso'}
        bmesh.ops.delete(b, geom=[f for f in b.faces if self.bone_of[f.index] not in keep], context='FACES')
        cut(b, self.waist + Vector((0, 0, 0.055)), (0, 0, 1))
        for s in 'RL':
            k = 1 if s == 'L' else -1
            z = self.at('foot.' + s).z + bottom if knee is None else self.at('lowerleg01.' + s).z - knee
            cut(b, Vector((0, 0, z)), (0, 0, -1), lambda c, k=k: c.x * k > 0)
        bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context='VERTS')
        b.normal_update()
        top, ankle, mid = self.waist.z, self.at('foot.L').z + bottom, self.at('lowerleg01.L').z
        for v, n in [(v, v.normal.copy()) for v in b.verts]:
            t = smoothly(top, top - 0.25, v.co.z)
            low = smoothly(ankle + 0.16, ankle + 0.03, v.co.z)
            v.co += n * (0.010 + wide * t * (1 - 0.35 * low) + blouse * low * 0.8)
        thing = craft.from_bmesh(b, name)
        thing.data.materials.clear()
        thing.data.materials.append(look)
        craft.modify(thing, 'SMOOTH', factor=0.6, iterations=6)
        craft.modify(thing, 'SUBSURF', levels=2)
        craft.settle(thing)
        from mathutils import noise
        for v, n in [(v, v.normal.copy()) for v in thing.data.vertices]:
            p, s = v.co, 1 if v.co.x > 0 else -1
            k = self.at('lowerleg01.' + ('L' if s > 0 else 'R'))
            near_knee, near_hip = math.exp(-((p.z - k.z) / 0.11) ** 2), math.exp(-((p.z - top + 0.14) / 0.09) ** 2)
            low = math.exp(-((p.z - ankle - 0.05) / 0.07) ** 2)
            turn = math.atan2(p.x - k.x, -(p.y - k.y))
            rings = noise.noise(Vector((turn * 0.8 + self.seed, p.z * 26, 3.1 * s)))
            long = noise.noise(Vector((turn * 2.2, p.z * 4, self.seed + 5.0 * s)))
            v.co += n * folds * ((near_knee * 1.3 + low * 1.5 + 0.35) * rings + (0.6 + near_hip) * long * 0.9)
        sheet = self.sheet(thing, 0.004)
        craft.modify(thing, 'SOLIDIFY', thickness=0.004, offset=1)
        craft.settle(thing)
        self.put('trousers', thing)
        self.worn.append(thing)
        self.covers.append(({'legR', 'legL'}, -9.0))
        self.covers.append(({'hips'}, -9.0))
        if knee is None: self.covers.append(({'shinR', 'shinL'}, (-0.05, bottom)))
        self.simple([thing], triangles, made_of, self.legged(), team=team, shape=[sheet])
        return thing

    def legged(self):
        """As the body beneath, without the trunk's share, or a waistband would tear when he bends"""
        def on(p, w):
            if p.z > self.waist.z - 0.03: return {'hips': 1.0} if p.z < self.waist.z + 0.02 else w
            return {b: x for b, x in w.items() if b != 'torso' and not b.startswith(('hand', 'fore', 'arm', 'skirt'))} or {'hips': 1.0}
        return on

    def hidden(self, i, c):
        if self.upper and c.z < self.waist.z + 0.02 and not self.bone_of[i].startswith(('hand', 'fore', 'arm')): return True
        for bones, how in self.covers:
            if how == -9.0 and self.bone_of[i] in bones: return True
        kept, self.covers = self.covers, [x for x in self.covers if x[1] != -9.0]
        try: return super().hidden(i, c)
        finally: self.covers = kept

    def tails(self, look, long=0.42, open_=34, flare=0.16, team=1.0, made_of='wool', triangles=300, lining=None, lining_team=1.0, name='tails', back=0.05):
        """The skirts of a coat: open in front by [open_] degrees to either side, hanging from the waist"""
        tree = self.over()
        b = bmesh.new()
        count, rows, w = 60, 14, self.waist + Vector((0, 0, 0.01))
        ring, _ = craft.around(tree, (0, w.y, w.z), (0, 0, 1), count=count, off=0.016)
        ring = [p for p in ring if abs(math.degrees(math.atan2(p.x, -(p.y - w.y)))) > open_]
        # Begins at the opening
        ring.sort(key=lambda p: math.atan2(p.x, -(p.y - w.y)) % (2 * math.pi))
        grid = []
        for r in range(rows + 1):
            t, line = r / rows, []
            for p in ring:
                out = Vector((p.x, p.y - w.y, 0))
                a = math.atan2(p.x, -(p.y - w.y))
                wide = 1 + flare * t + 0.045 * t * math.sin(a * 7 + self.seed)
                line.append(b.verts.new((out.x * wide, w.y + out.y * wide + back * t * max(0, -math.cos(a)), p.z - long * t)))
            grid.append(line)
        for r in range(rows):
            for i in range(len(ring) - 1): b.faces.new((grid[r][i], grid[r + 1][i], grid[r + 1][i + 1], grid[r][i + 1]))
        b.normal_update()
        if sum(f.normal.dot(f.calc_center_median() - Vector((0, w.y, f.calc_center_median().z))) for f in b.faces) < 0: bmesh.ops.reverse_faces(b, faces=b.faces)
        thing = craft.from_bmesh(b, name, look)
        craft.modify(thing, 'SUBSURF', levels=1)
        craft.settle(thing)
        sheet = self.sheet(thing, 0.006)
        craft.modify(thing, 'SOLIDIFY', thickness=0.006, offset=1)
        craft.settle(thing)
        self.put('skirt', thing)
        self.worn.append(thing)
        from wardrobe import hanging
        on = hanging(self.waist, w.z - 0.03)
        self.simple([thing], triangles, made_of, on, team=team, shape=[sheet])

    def facing(self, look, wide=0.085, top=None, bottom=0.02, team=1.0, triangles=110, made_of='wool', open_=0.030):
        """Lapels: two strips down the chest, from collar to belt"""
        lie, things = self.over(), []
        for s in (-1, 1):
            path, normals = [], []
            for i in range(9):
                t = i / 8
                z = (self.neck.z - 0.02 if top is None else top) * (1 - t) + (self.waist.z + bottom) * t
                x = s * (open_ + wide / 2 + 0.020 * (1 - t))
                hit, n, _, _ = lie.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0)))
                if hit is None: continue
                path.append(hit + n * 0.005)
                normals.append(n if n.y < 0 else -n)
            things.append(craft.strap(path, normals, wide, 0.006, 'facing', look))
        self.put('facings', *things)
        self.simple(things, triangles, made_of, 'torso', team=team, reach=0.010)

    def buttons(self, look, count=7, aside=0.0, top=-0.05, bottom=0.03, size=0.009):
        """On the picture only"""
        lie, things = self.over(), []
        for i in range(count):
            z = (self.neck.z + top) + (self.waist.z + bottom - self.neck.z - top) * i / max(1, count - 1)
            for s in ((-1, 1) if aside else (1,)):
                hit, n, _, _ = lie.ray_cast(Vector((s * aside, -1, z)), Vector((0, 1, 0)))
                if hit is None: continue
                b = bmesh.new()
                bmesh.ops.create_uvsphere(b, u_segments=10, v_segments=6, radius=size)
                things.append(craft.move(craft.from_bmesh(b, 'button', look), at=hit - Vector((0, 0.002, 0))))
        return things

    def collar(self, look, high=0.040, team=1.0, triangles=90, off=0.012, made_of='wool'):
        points, normals = craft.around(self.tree, self.neck + Vector((0, 0.002, 0.036)), Vector((0, -0.36, 1)), count=36, off=off, reach=0.15)
        thing = craft.strap(points, normals, high, 0.006, 'collar', look, closed=True)
        self.put('collar', thing)
        self.simple([thing], triangles, made_of, self.calm, team=team, reach=0.008)

    # --- On the head. All sit on the skull: [crown] is the middle of it, above the ears.

    def crown(self): return Vector((0, self.head.y - 0.012, self.at('eye.L').z + 0.035))

    def skull(self, angle, up):
        """How far the head goes out there, hair included"""
        c = self.crown() + Vector((0, 0, up))
        out = Vector((math.sin(angle), -math.cos(angle), 0))
        hit, _, _, _ = self.tree.ray_cast(c + out * 0.5, -out)
        return (hit - c).dot(out) if hit else 0.08

    def hat(self, rings, look, made_of='wool', triangles=260, team=1.0, tilt=0, steps=40, bevel=0.0, name='hat', close=True, thick=0.004, lift=0.0, far=True):
        """
        Anything worn on the head: rings from below to the top, each (height above the crown, how far outside of the skull, how much like a circle, ahead, squashed).
        How far: metres, or a function of the angle (0 ahead, +- pi behind).
        """
        b, grid = bmesh.new(), []
        c = self.crown() + Vector((0, 0, lift))
        for up, far_, round_, ahead, *flat in rings:
            line = []
            for i in range(steps):
                a = 2 * math.pi * i / steps - math.pi
                r = self.skull(a, min(up, 0.055)) * (1 - round_) + 0.098 * round_
                r = max(0.0005, r + (far_(a) if callable(far_) else far_))
                z = up + (flat[0](a) if flat else 0)
                line.append(b.verts.new(c + Vector((math.sin(a) * r, -math.cos(a) * r - ahead, z))))
            grid.append(line)
        for p, q in zip(grid, grid[1:]):
            for i in range(steps): b.faces.new((p[i], p[(i + 1) % steps], q[(i + 1) % steps], q[i]))
        if close: b.faces.new(grid[-1])
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=0.0008)
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        thing = craft.from_bmesh(b, name, look)
        if tilt: thing.data.transform(Matrix.Translation(c) @ Matrix.Rotation(math.radians(tilt), 4, 'X') @ Matrix.Translation(-c))
        craft.modify(thing, 'SUBSURF', levels=1)
        craft.settle(thing)
        sheet = self.sheet(thing, thick * 0.5)
        craft.modify(thing, 'SOLIDIFY', thickness=thick, offset=0)
        craft.settle(thing)
        self.put('hat', thing)
        self.simple([thing], triangles, made_of, 'head', team=team, shape=[sheet], reach=0.016, far=far)
        return thing

    def extra(self, things, triangles, made_of, on, **how):
        self.put('gear', *things)
        self.simple(things, triangles, made_of, on, **how)


    # --- Boots

    def boots(self, look, high=0.24, triangles=330, made_of='leather', sole=0.014, off=0.010, laces=None, cap=True):
        """
        Made over a last, not over toes: a box for them in front, an instep, a heel, and the shaft up to [high] above the ankle; a welted sole with its heel, a seam around the cap, laces if it ends below the calf.
        [laces]: the material, or None: dark cord on low boots
        """
        ground = self.ground
        for s in 'LR':
            c, side = self.at('foot.' + s), 1 if s == 'L' else -1
            foot = [v.co.copy() for v in self.body.data.vertices if v.co.z < c.z + 0.02 and v.co.x * side > 0]
            tip, heel = min(foot, key=lambda p: p.y), max((p for p in foot if p.z < ground + 0.05), key=lambda p: p.y)
            ball = [p for p in foot if p.z < ground + 0.05 and abs(p.y - (tip.y + 0.060)) < 0.02]
            ahead = Vector(((min(p.x for p in ball) + max(p.x for p in ball)) / 2 - heel.x, tip.y + 0.060 - heel.y, 0)).normalized()
            across = Vector((-ahead.y, ahead.x, 0))
            start = Vector((heel.x, heel.y, 0)) - ahead * 0.006
            long = max((p - start).dot(ahead) for p in foot) + 0.010
            def spread(t):
                """(how far it goes to either side, how high the foot is) at a share of its length"""
                here = [p for p in foot if abs((p - start).dot(ahead) - t * long) < 0.018]
                near = [p for p in here if p.z < ground + 0.07] or here
                x = [(p - start).dot(across) for p in near]
                return min(x), max(x), max(p.z for p in here) - ground
            marks = [0.0, 0.05, 0.14, 0.28, 0.42, 0.55, 0.68, 0.80, 0.90, 0.965, 1.0]
            shape = [spread(min(0.90, max(0.05, t))) for t in marks]
            rows, b = [], bmesh.new()
            for t, (x0, x1, top) in zip(marks, shape):
                end = min(1.0, max(0.0, (1 - t) / 0.16))
                back = min(1.0, t / 0.10)
                full = (1 - (1 - end) ** 2.4) ** 0.5 * (1 - (1 - back) ** 2.2) ** 0.5
                mid, half = (x0 + x1) / 2, (x1 - x0) / 2 + 0.006
                wide = max(0.012, half * max(0.34, full))
                crown = min(top + 0.010, 0.100) if t < 0.42 else (0.056 + 0.050 * max(0.0, (0.80 - t) / 0.38) ** 1.3)  # the instep falls to the toe box
                crown *= 0.62 + 0.38 * min(1.0, end * 1.5) if t > 0.8 else 1.0
                row = []
                for k in range(20):
                    a = 2 * math.pi * k / 20
                    u, v = math.cos(a), math.sin(a)
                    u, v = math.copysign(abs(u) ** 0.80, u), math.copysign(abs(v) ** (0.55 if v < 0 else 0.95), v)
                    z = 0.016 + (crown - 0.016) * (0.5 + 0.5 * v)
                    row.append(b.verts.new(start + ahead * (t * long) + across * (mid + wide * u * (1.0 if v < 0 else 1 - 0.30 * v ** 2)) + Vector((0, 0, ground + z))))
                rows.append(row)
            for r, q in zip(rows, rows[1:]):
                for k in range(20): b.faces.new((r[k], r[(k + 1) % 20], q[(k + 1) % 20], q[k]))
            b.faces.new(list(reversed(rows[0])))
            b.faces.new(rows[-1])
            bmesh.ops.recalc_face_normals(b, faces=b.faces)
            last = craft.from_bmesh(b, 'last')
            # The shaft, cut from the leg, goes into it
            b = bmesh.new()
            b.from_mesh(self.body.data)
            bmesh.ops.delete(b, geom=[f for f in b.faces if self.bone_of[f.index] not in ('foot' + s, 'shin' + s)], context='FACES')
            cut(b, c + Vector((0, 0, high)), (0, 0, 1))
            cut(b, Vector((c.x, c.y, ground + 0.052)), (0, 0, -1))
            bmesh.ops.delete(b, geom=[v for v in b.verts if (v.co - c).dot(ahead) > 0.075 and v.co.z < c.z], context='VERTS')
            b.normal_update()
            for v, n in [(v, v.normal.copy()) for v in b.verts]: v.co += n * (off + 0.006 * smoothly(c.z + 0.02, c.z + high, v.co.z))
            edges = [e for e in b.edges if len(e.link_faces) == 1]
            bmesh.ops.holes_fill(b, edges=edges, sides=0)
            shaft = craft.from_bmesh(b, 'shaft')
            boot = craft.join([last, shaft], 'boot')
            boot.data.materials.clear()
            craft.modify(boot, 'REMESH', mode='VOXEL', voxel_size=0.0042)
            craft.modify(boot, 'SMOOTH', factor=0.6, iterations=9)
            craft.settle(boot)
            boot.data.materials.append(look)
            for f in boot.data.polygons: f.use_smooth = True
            craft.lumps(boot, 0.0045, 0.035, self.seed + (3 if s == 'L' else 0))
            lie = craft.tree_of(boot)
            creases = [v for v in boot.data.vertices if ground + 0.045 < v.co.z < ground + 0.115 and 0.45 < (v.co - start).dot(ahead) / long < 0.72]
            for v in creases:  # where the foot bends at every step
                v.co += v.normal * 0.0017 * math.sin((v.co - start).dot(ahead) * 430 + 1.3 * math.sin(v.co.x * 90))
            things = [boot]
            welt = M.hide('sole', (0.050, 0.032, 0.022), rough=0.7)
            rim = []
            for k in range(56):
                a = 2 * math.pi * k / 56
                t = 0.5 - 0.5 * math.cos(a)
                i = max(0, min(len(marks) - 2, sum(1 for m in marks if m <= t) - 1))
                w = (t - marks[i]) / (marks[i + 1] - marks[i])
                x0, x1 = (shape[i][q] + (shape[i + 1][q] - shape[i][q]) * w for q in (0, 1))
                end, back = min(1.0, max(0.0, (1 - t) / 0.16)), min(1.0, t / 0.10)
                full = max(0.0, 1 - (1 - end) ** 2.4) ** 0.5 * max(0.0, 1 - (1 - back) ** 2.2) ** 0.5
                half = ((x1 - x0) / 2 + 0.010) * full
                rim.append(start + ahead * (t * (long + 0.010) - 0.005) + across * ((x0 + x1) / 2 + (half if a < math.pi else -half)))
            def slab_(points, z0, z1):
                b = bmesh.new()
                low_, high_ = ([b.verts.new((p.x, p.y, ground + z)) for p in points] for z in (z0, z1))
                n = len(points)
                for k in range(n): b.faces.new((low_[k], low_[(k + 1) % n], high_[(k + 1) % n], high_[k]))
                b.faces.new(high_)
                b.faces.new(list(reversed(low_)))
                bmesh.ops.recalc_face_normals(b, faces=b.faces)
                return craft.from_bmesh(b, 'sole', welt)
            things.append(slab_(rim, 0.006, 0.021))
            part = [p for p in rim if (p - start).dot(ahead) < 0.072]
            part.sort(key=lambda p: math.atan2((p - start).dot(across), (p - start - ahead * 0.072).dot(ahead)))
            things.append(slab_([start + ahead * 0.036 + (p - start - ahead * 0.036) * 0.98 for p in part], -0.006, 0.008))
            thread = M.plain('boot thread', (0.055, 0.032, 0.020), 0.8)
            if cap:  # the seam across the toe cap
                line = []
                for k in range(15):
                    a = math.pi * (0.04 + 0.92 * k / 14)
                    way = across * math.cos(a) + Vector((0, 0, math.sin(a)))
                    hit = lie.ray_cast(start + ahead * (0.745 * long) + across * ((shape[7][0] + shape[7][1]) / 2) + Vector((0, 0, ground + 0.022)) + way * 0.14, -way, 0.14)
                    if hit[0]: line.append(hit[0] + hit[1] * 0.0006)
                if len(line) > 4: things.append(craft.rope(line, 0.0017, 'cap seam', thread))
            if high < 0.15 or laces:
                cord = laces or M.plain('boot lace', (0.030, 0.020, 0.015), 0.8)
                front = []
                for k in range(8):  # up the instep and the front of the shaft
                    t = k / 7
                    at = c + ahead * (0.085 - 0.085 * t) + Vector((0, 0, -0.030 + (min(high, 0.12) + 0.018) * t))
                    out = (ahead * (0.35 + 0.65 * t) + Vector((0, 0, 1 - 0.8 * t))).normalized()
                    pair = []
                    for d in (-0.013, 0.013):
                        hit = lie.ray_cast(at + across * d + out * 0.12, -out, 0.16)
                        pair.append(hit[0] + hit[1] * 0.0016 if hit[0] else None)
                    front.append(pair)
                for p, q in zip(front, front[1:]):
                    for a, e in ((p[0], q[1]), (p[1], q[0]), (p[0], p[1])):
                        if a and e: things.append(craft.rope([a, (a + e) / 2 + ahead * 0.0016, e], 0.0017, 'boot lace', cord))
            self.put('shoes', *things)
            self.simple(things, triangles, made_of, self._ankle(s), shape=[self.sheet(boot, 0.0015)], margin=0.006)
        self.covers.append(({'footR', 'footL'}, None))
        self.covers.append(({'shinR', 'shinL'}, (self.at('lowerleg01.L').z - c.z - high - 0.02, 0.0)))
