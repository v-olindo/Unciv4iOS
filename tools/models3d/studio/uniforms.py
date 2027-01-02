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
from wardrobe import Somebody, cut, part_of, smoothly

EUROPE = {'caucasian': 1.0}


def cloth(name, color, deep=0.88): return M.woven(name, color, threads=700, deep=deep)


def dye(name='dyed wool'): return cloth(name, (0.80, 0.80, 0.80))


def gunner(build, seed, scowl, k, people=EUROPE, skin='young_caucasian_male', tint=(0.86, 0.69, 0.56), hair=(0.10, 0.06, 0.035), iris=(0.12, 0.08, 0.04), **more):
    body, details = human.somebody(build, people, seed, scowl)
    return Crewman(dict(body=body, details=details, skin=skin, tint=tint, hair=hair, iris=iris, **more), k)


class Crewman(Somebody):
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
        brows = [t for t in self.parts.get('hair', []) if t.name.split('.')[0] == 'brow']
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

    def _shirt_weights(self):
        """The hem goes with the hips, but not a cuff that hangs as low as that"""
        usual = super()._shirt_weights()
        def on(p, w):
            arm = {b: x for b, x in w.items() if b.startswith(('arm', 'fore', 'hand'))}
            return arm if sum(arm.values()) > 0.5 else usual(p, w)
        return on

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
        self.simple([thing], triangles, made_of, on, team=team, shape=[sheet], lining=triangles // 2)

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

    def boots(self, look, high=0.24, triangles=330, made_of='leather', sole=0.014, off=0.010):
        """Of thick leather up the shin"""
        for s in 'LR':
            c = self.at('foot.' + s)
            b = bmesh.new()
            b.from_mesh(self.body.data)
            bmesh.ops.delete(b, geom=[f for f in b.faces if self.bone_of[f.index] not in ('foot' + s, 'shin' + s)], context='FACES')
            cut(b, c + Vector((0, 0, high)), (0, 0, 1))
            b.normal_update()
            for v, n in [(v, v.normal.copy()) for v in b.verts]: v.co += n * (off + 0.006 * smoothly(c.z + 0.02, c.z + high, v.co.z))
            boot = craft.from_bmesh(b, 'boot')
            boot.data.materials.clear()
            boot.data.materials.append(look)
            soft = boot.vertex_groups.new(name='soft')
            soft.add([v.index for v in boot.data.vertices if v.co.z < c.z - 0.012 or v.co.y < c.y - 0.05 or v.co.y > c.y + 0.02 and v.co.z < c.z], 1.0, 'REPLACE')
            craft.modify(boot, 'SMOOTH', factor=0.8, iterations=24, vertex_group='soft')
            craft.modify(boot, 'DISPLACE', strength=sole, mid_level=0.0, vertex_group='soft')
            craft.modify(boot, 'SUBSURF', levels=1)
            craft.settle(boot)
            craft.lumps(boot, 0.008, 0.035, self.seed + (3 if s == 'L' else 0))
            # No toes in a boot: in front it goes around all of them
            hull = bmesh.new()
            for v in self.body.data.vertices:
                if v.co.y < c.y - 0.02 and v.co.z < c.z + 0.03 and v.co.x * (1 if s == 'L' else -1) > 0: hull.verts.new(v.co)
            bmesh.ops.convex_hull(hull, input=hull.verts)
            shell = BVHTree.FromBMesh(hull)
            middle = sum((v.co for v in hull.verts), Vector()) / len(hull.verts)
            hull.free()
            for v in boot.data.vertices:
                w = smoothly(c.y - 0.03, c.y - 0.075, v.co.y) * smoothly(c.z + 0.02, c.z - 0.02, v.co.z)
                if w <= 0: continue
                start = Vector((middle.x, max(v.co.y, middle.y - 0.045), middle.z))
                hit, _, _, far_ = shell.ray_cast(start, (v.co - start).normalized())
                if hit is not None: v.co = v.co.lerp(hit + (v.co - start).normalized() * (off * 0.6 + 0.004), w)
            for v in boot.data.vertices:  # the heel must not come through
                if v.co.y < c.y - 0.01: continue
                spot, n, _, _ = self.tree.find_nearest(v.co)
                if spot is not None and (v.co - spot).dot(n) < 0.007: v.co = spot + n * 0.007
            sheet = self.sheet(boot, 0.005)
            craft.modify(boot, 'SOLIDIFY', thickness=0.004, offset=1)
            craft.settle(boot)
            self.put('shoes', boot)
            shin, foot = 'shin' + s, 'foot' + s
            def on(p, w, c=c, shin=shin, foot=foot):
                t = smoothly(c.z - 0.01, c.z + 0.05, p.z)
                return {shin: t, foot: 1 - t} if 0 < t < 1 else {shin if t >= 1 else foot: 1.0}
            self.simple([boot], triangles, made_of, on, shape=[sheet])
        self.covers.append(({'footR', 'footL'}, None))
        self.covers.append(({'shinR', 'shinL'}, (self.at('lowerleg01.L').z - self.at('foot.L').z - high - 0.02, 0.0)))
