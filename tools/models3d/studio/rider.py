"""
Who sits on an animal. A Rider is Somebody of wardrobe.py, made in the saddle: pelvis on the back, thighs closed around the barrel as far as it lets them, knees bent, toes hanging or in stirrups.
Clothes are then cut and draped on the seated body, over thighs, saddle and horse, as they lie when one rides.
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import craft
import human
import maps
import materials as M
import rig as rigging
from wardrobe import Somebody, part_of, smoothly

# How one sits: degrees. [thigh]: raised ahead from hanging down, [knee]: bent back, [toes]: down, [lean]: of the trunk ahead, [out]: knees and toes turned outwards
SEATS = {
    'bareback': dict(thigh=40, knee=44, toes=18, lean=3, out=8),       # as Greeks, Persians and Romans sat: on a cloth, gripping with thighs, legs hanging
    'pad': dict(thigh=44, knee=54, toes=12, lean=2, out=8),              # on a stuffed pad without stirrups
    'short': dict(thigh=72, knee=88, toes=-6, lean=8, out=14),           # short stirrups of the steppe and of Spanish jinetes
    'long': dict(thigh=34, knee=26, toes=-10, lean=-2, out=6),           # straight legs in long stirrups, as knights rode
    'cavalry': dict(thigh=44, knee=52, toes=-8, lean=0, out=8),          # balanced, of later cavalry
}


def fall(cloth, under, frames=40, pin='held', stiff=8, gap=0.008, mass=0.35):
    """craft.drape for large cloths over man and animal: fewer steps, which is enough where nothing is pulled tight"""
    craft.modify(under, 'COLLISION')
    under.collision.thickness_outer, under.collision.cloth_friction = gap, 12
    m = craft.modify(cloth, 'CLOTH')
    s = m.settings
    s.quality, s.mass, s.tension_stiffness, s.compression_stiffness, s.shear_stiffness, s.bending_stiffness = 4, mass, stiff, stiff, stiff / 2, stiff / 8
    s.vertex_group_mass = pin
    m.collision_settings.distance_min, m.collision_settings.collision_quality, m.collision_settings.use_self_collision = gap, 2, False
    m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
    for frame in range(1, frames + 1): bpy.context.scene.frame_set(frame)
    craft.settle(cloth)
    bpy.context.scene.frame_set(1)
    return cloth


class Rider(Somebody):
    def __init__(self, who, seed, mount, back, seat='bareback', at=-0.395, above=0.012):
        """[mount]: BVH of the animal and what lies on its back, [back]: what cloth falls onto, [at]: where along the animal he sits, [above]: softness of the seat"""
        self.who, self.seed, self.mount, self.back = who, seed, mount, list(back)
        self.parts, self.low, self.locks, self.covers = {}, [], {}, []
        self.body, self.rig = human.build('man', who['body'], who['details'])
        human.neutral(self.rig, head=who.get('head', 1.06), hands=who.get('hands', 1.08))
        for side in 'RL':
            curl = who.get('grips', {}).get(side)
            if curl: human.grip(self.rig, side, curl=curl, thumb=tuple(c * 0.5 for c in curl))
            else: human.grip(self.rig, side)
        self._sit(SEATS[seat], at, above)
        rows = None
        for m in self.body.modifiers:
            if m.type == 'ARMATURE': m.use_deform_preserve_volume = True
        craft.settle(self.body)
        bpy.context.view_layer.objects.active = self.rig
        bpy.ops.object.mode_set(mode='POSE')
        bpy.ops.pose.armature_apply(selected=False)
        bpy.ops.object.mode_set(mode='OBJECT')
        for thing in (self.body, self.rig): thing.data.transform(Matrix.Translation(self.moved))
        self.body.data.materials.clear()
        self.body.data.materials.append(M.skin(f'skin {seed}', who['skin'], who['tint']))
        self.balls = human.eyes(self.rig, who['iris'])
        self.parts.update(body=[self.body], eyes=self.balls)
        self.rows = rigging.weights(self.body)
        best = [max(w, key=w.get) for w in self.rows]
        self.bone_of = []
        for p in self.body.data.polygons:
            names = [best[v] for v in p.vertices]
            self.bone_of.append(max(set(names), key=names.count))
        self.waist = (self.at('spine05') + self.at('spine04')) / 2
        self.neck, self.head = self.at('neck01'), self.at('head')
        self.top = max(v.co.z for v in self.body.data.vertices)
        self.tree = craft.tree_of(self.body)
        self.worn = []
        self.hair_look = M.strands(f'hair {seed}', who['hair'], 1.3)

    def _sit(self, seat, at, above):
        """Legs first, then the whole man down onto the back; then the knees close until skin meets coat"""
        rig, turn = self.rig, human.turn
        x, y, z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
        turn(rig, 'root', x, seat['lean'])
        for b, k in (('spine05', -0.2), ('spine03', -0.25), ('neck01', -0.3)): turn(rig, b, x, seat['lean'] * k)
        for side, s in (('L', 1), ('R', -1)):
            turn(rig, f'upperleg01.{side}', x, -seat['thigh'] - seat['lean'])
            turn(rig, f'lowerleg01.{side}', x, seat['knee'])
            turn(rig, f'foot.{side}', x, seat['toes'] + (seat['thigh'] - seat['knee']) * 0.55)
        weights = {g.index: g.name for g in self.body.vertex_groups}
        legs = {s: [v.index for v in self.body.data.vertices if sum(g.weight for g in v.groups if weights[g.group].startswith(('upperleg', 'lowerleg', 'foot', 'toe')) and weights[g.group].endswith('.' + s)) > 0.7] for s in 'LR'}
        high = {v.index for v in self.body.data.vertices if sum(g.weight for g in v.groups if weights[g.group].startswith('upperleg')) > 0.7}
        seat_points = [v.index for v in self.body.data.vertices if sum(g.weight for g in v.groups if weights[g.group].startswith(('pelvis', 'spine05', 'root', 'upperleg01'))) > 0.7]
        def places():
            thing = self.body.evaluated_get(bpy.context.evaluated_depsgraph_get())
            return [v.co.copy() for v in thing.data.vertices]
        def onto_back(p):
            """Lowered until the seat, from front to back, touches"""
            hip = (rig.pose.bones['upperleg01.L'].head + rig.pose.bones['upperleg01.R'].head) / 2
            shift = Vector((0, at - hip.y, 0))
            least = 9.0
            for i in seat_points:
                q = p[i] + shift
                if abs(q.x) > 0.10 or q.y < at - 0.03: continue
                hit = self.mount.ray_cast(Vector((q.x, q.y, 3)), Vector((0, 0, -1)))[0]
                if hit: least = min(least, q.z - hit.z)
            return shift + Vector((0, 0, above - least))
        for side, s in (('L', 1), ('R', -1)):
            turn(rig, f'upperleg01.{side}', y, -s * 10)
        # Two joints for each leg: the thigh opens until it lies on the barrel, and from the knee down the leg hangs and closes again until the calf lies on, too
        thigh = [i for i in legs['L'] if i in high]
        calf = [i for i in legs['L'] if i not in high]
        def deepest(chosen):
            p = places()
            shift, deep = onto_back(p), 0.0
            for i in chosen[::3]:
                q = p[i] + shift
                near, normal, _, far = self.mount.find_nearest(q, 0.15)
                if near is not None and (q - near).dot(normal) < 0: deep = max(deep, far)
            return deep
        out = 10.0
        while out < 48 and deepest(thigh) > 0.022:  # as far as flesh gives way
            for side, s in (('L', 1), ('R', -1)): turn(rig, f'upperleg01.{side}', y, -s * 2)
            out += 2
        hang = out + 6.0
        for side, s in (('L', 1), ('R', -1)): turn(rig, f'lowerleg01.{side}', y, s * hang)
        while hang > 0 and deepest(calf) > 0.012:
            for side, s in (('L', 1), ('R', -1)): turn(rig, f'lowerleg01.{side}', y, -s * 2)
            hang -= 2
        for side, s in (('L', 1), ('R', -1)): turn(rig, f'foot.{side}', z, s * seat['out'])
        # Arms as they are most of the time: the left hand before the belly with the reins, the right one out at the side around a shaft
        for side, s, ahead, bend, across in (('L', 1, 24, 62, 30), ('R', -1, 8, 74, -8)):
            turn(rig, f'upperarm01.{side}', x, -ahead)
            turn(rig, f'lowerarm01.{side}', x, -bend)
            turn(rig, f'lowerarm01.{side}', z, -s * across)
        self.moved, self.opened = onto_back(places()), (out, hang)

    # --- Cloth of somebody who sits

    def _under(self):
        """What falls lies on: trunk and legs without arms, and the animal with what it wears. Each is thinned once."""
        if not hasattr(self, '_simple'): self._simple = {}
        trunk = part_of(self.body, lambda i, c: self.bone_of[i] not in ('handR', 'handL', 'armR', 'armL', 'foreR', 'foreL'), 'trunk')
        for t, n in [(t, 4000) for t in self.back] + [(t, 2500) for t in self.worn if t.name.split('.')[0] in ('shirt', 'mail', 'lap', 'coat')]:
            if t.name not in self._simple:
                low = maps.thin(maps.duplicate([t], 'simple'), n)
                low.hide_render = True
                self._simple[t.name] = low
        return craft.join([trunk, *(maps.duplicate([t], 'simple') for t in self._simple.values())], 'under')

    def above(self, thing, gap=0.006, smooth=2):
        """Lifts a garment out of those beneath it, wherever it sank in"""
        for inner in getattr(self, 'sheets', []):
            tree = craft.tree_of(inner)
            for v in thing.data.vertices:
                near, normal, _, far = tree.find_nearest(v.co, 0.05)
                if near is None: continue
                deep = (v.co - near).dot(normal)
                if deep < gap: v.co += normal * (gap - deep)
        if smooth:
            craft.modify(thing, 'SMOOTH', factor=0.35, iterations=smooth)
            craft.settle(thing)
        return thing

    def layer(self, thing):
        """What lies over it from now on has to stay outside"""
        if not hasattr(self, 'sheets'): self.sheets = []
        copy = maps.duplicate([thing], 'layer sheet')
        copy.hide_render = True
        self.sheets.append(copy)

    def crease(self, thing, *how, **more):
        """Called by shirt() when it has fallen and before it gets its thickness: the moment to put it over what is beneath"""
        super().crease(thing, *how, **more)
        self.above(thing)
        self.layer(thing)
        return thing

    def lap(self, look, long=0.42, name='lap', made_of='wool', triangles=620, team=1.0, trim=None, trim_team=0.5, thick=0.006, top=0.0, slit=0.0, folds=11, steep=0.30, frames=46, stiff=8, mass=0.35, off=0.010, edge=None, lining=True):
        """
        What hangs from the belt of somebody in the saddle: a wide round skirt that Blender lets fall over thighs, cloth and horse. [slit]: metres it is open in front and behind, as mail for riders is.
        [edge]: function of (share of the way around, 0 in front) → share of the length, for points and scallops
        """
        w, k = self.waist + Vector((0, 0, top)), self.seed + len(self.low)
        ring, _ = craft.around(self.over(), (0, w.y, w.z), (0, 0, 1), count=112, off=off)
        b = bmesh.new()
        down = b.verts.layers.float.new('down')
        count, rows, grid = len(ring), 20, []
        for r in range(rows + 1):
            t, line = r / rows, []
            for i, p in enumerate(ring):
                out = Vector((p.x, p.y - w.y, 0)).normalized()
                a = math.atan2(out.x, -out.y)
                far = long * t * (edge(a / (2 * math.pi) % 1) if edge else 1.0)
                near = min(far, 0.055)  # close to the body under the belt, then out over the thighs
                far -= near
                v = b.verts.new(p + out * (far * (1 - steep * 0.5) + 0.10 * near) + Vector((0, 0, -near - far * steep + 0.022 * t * math.sin(a * folds + k))))
                v[down] = t
                line.append(v)
            grid.append(line)
        def opened(i): return slit and abs(abs(((ring[i] + ring[(i + 1) % count]) / 2).x)) < 0.010
        for r in range(rows):
            for i in range(count):
                if opened(i) and r > 2: continue
                b.faces.new((grid[r][i], grid[r][(i + 1) % count], grid[r + 1][(i + 1) % count], grid[r + 1][i]))
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        if sum(f.normal.z for f in b.faces) < 0: bmesh.ops.reverse_faces(b, faces=b.faces)
        cloth = craft.from_bmesh(b, name, look)
        pins = cloth.vertex_groups.new(name='held')
        pins.add(range(count * 2), 1.0, 'REPLACE')
        under = self._under()
        fall(cloth, under, frames, 'held', stiff, 0.007, mass)
        bpy.data.objects.remove(under)
        craft.modify(cloth, 'SMOOTH', factor=0.4, iterations=2)
        craft.modify(cloth, 'SUBSURF', levels=1)
        craft.settle(cloth)
        self.above(cloth)
        self.layer(cloth)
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
        self.simple([cloth], triangles, made_of, self.on_lap, team=team, shape=sheets[:1], lining=90 if lining else 0)
        if border: self.simple([border], triangles // 3, made_of, self.on_lap, team=trim_team, reach=0.010, shape=sheets[1:])
        return cloth

    def cloak(self, look, long=0.80, wide=0.62, team=0.5, triangles=560, made_of='wool', trim=None, trim_team=0.0, clasp=None, clasp_at=(-0.085, 0.0), frames=58, bone='cloak'):
        """Around the shoulders, pinned on the right one, falling behind onto the horse's back"""
        b = bmesh.new()
        down = b.verts.layers.float.new('down')
        columns, rows, grid = 34, 26, []
        n = self.neck + Vector((0, 0.01, 0.012))
        for r in range(rows + 1):
            t, line = r / rows, []
            for c in range(columns + 1):
                u = 2 * c / columns - 1
                a = math.radians(146 * u + 16)  # around the neck; open on the right of the chest, where the arm has to be free
                near = Vector((0.080 * math.sin(a), 0.074 * math.cos(a), -0.012 * (1 - math.cos(a)) * 0.4))
                out = Vector((math.sin(a) * (0.60 + 0.25 * abs(u)), 0.45 + 0.55 * math.cos(a), 0))
                far = long * t * (1 - 0.34 * abs(u) ** 2)
                level = min(far, 0.30)  # over the shoulders first, then down
                p = n + near + out * (level * 0.95 + (far - level) * 0.50) + Vector((0, 0, 0.045 * smoothly(0, 0.08, level) - 0.10 * level - (far - level) * 0.85 + 0.016 * t * math.sin(u * 21)))
                v = b.verts.new(p)
                v[down] = max(t, abs(u))
                line.append(v)
            grid.append(line)
        for r in range(rows):
            for c in range(columns): b.faces.new((grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c]))
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        if sum(f.normal.z for f in b.faces) < 0: bmesh.ops.reverse_faces(b, faces=b.faces)
        cloth = craft.from_bmesh(b, 'cloak', look)
        pins = cloth.vertex_groups.new(name='held')
        pins.add(range(columns + 1), 1.0, 'REPLACE')
        under = craft.join([self._under(), part_of(self.body, lambda i, c: self.bone_of[i] in ('armR', 'armL'), 'arms')], 'under')
        fall(cloth, under, frames, 'held', 7, 0.010, 0.35)
        bpy.data.objects.remove(under)
        craft.modify(cloth, 'SMOOTH', factor=0.4, iterations=2)
        craft.modify(cloth, 'SUBSURF', levels=1)
        craft.settle(cloth)
        self.above(cloth, 0.008)
        border = self._by_attribute(cloth, 'down', lambda x: x > 1 - trim[0], 'cloak trim', trim[1]) if trim else None
        if border:
            for v, q in [(v, v.normal.copy()) for v in border.data.vertices]: v.co += q * 0.0045
        sheets = [self.sheet(t, 0.006) for t in (cloth, border) if t]
        for t in (cloth, border):
            if not t: continue
            craft.modify(t, 'SOLIDIFY', thickness=0.006, offset=1)
            craft.settle(t)
            self.put('cloak', t)
        belt, seat = self.neck.z - 0.10, self.waist.z
        def flies(p, w):
            k = smoothly(belt, seat + 0.05, p.z) if p.y > self.neck.y else 0.0
            k = 1 - k if p.y > self.neck.y + 0.02 else 0.0
            if k < 0.02: return w
            return {'torso': 1 - k, bone: k}
        self.simple([cloth], triangles, made_of, flies, team=team, shape=sheets[:1], lining=140)
        if border: self.simple([border], triangles // 3, made_of, flies, team=trim_team, reach=0.010, shape=sheets[1:])
        if clasp:
            import tack
            at = self.neck + Vector((clasp_at[0], -0.085, clasp_at[1] - 0.012))
            hit = craft.tree_of(cloth).find_nearest(at)
            pin = tack.disc(hit[0] + hit[1] * (0.008 if hit[1].y < 0 else -0.008), Vector((clasp_at[0], -0.9, 0.35)).normalized(), 0.022, clasp, 'brooch')
            self.put('cloak', pin)
            self.simple([pin], 60, 'bronze', 'torso', reach=0.006, far=False)
        return cloth

    def on_lap(self, p, w):
        """Weights of what hangs from the belt over a seated lap: the thigh it lies on, and the hips"""
        if p.z > self.waist.z - 0.02: return w if p.z > self.waist.z + 0.02 else {'hips': 1.0}
        side = 'L' if p.x > 0 else 'R'
        hip, knee = self.at('upperleg01.' + side), self.at('lowerleg01.' + side)
        t = (p - hip).dot(knee - hip) / (knee - hip).length_squared
        k = 0.85 * smoothly(0.10, 0.55, t) * smoothly(0.02, 0.09, abs(p.x))
        return {'hips': 1 - k, 'leg' + side: k} if k > 0.01 else {'hips': 1.0}


if __name__ == '__main__':
    S = sys.argv[1]
    sys.path.insert(0, S)
    import lookat
    bpy.ops.wm.open_mainfile(filepath=S + '/work/h-bay.blend')
    horse = bpy.data.objects['horse']
    who = dict(body=dict(human.BUILDS['soldier'], people={'caucasian': 1.0}), details=human.somebody('soldier', {'caucasian': 1.0}, 4)[1], skin='young_caucasian_male', tint=(0.86, 0.72, 0.62), hair=(0.05, 0.03, 0.02), iris=(0.1, 0.06, 0.03))
    r = Rider(who, 0, craft.tree_of(horse), [horse], sys.argv[2])
    print('opened', r.opened, 'moved', r.moved, 'hip', r.at('upperleg01.L'), 'knee', r.at('lowerleg01.L'), 'ankle', r.at('foot.L'), 'head', r.head, 'top', r.top, 'wrist', r.at('wrist.L'))
    cam, sun = lookat.stage(8, 0.75)
    for i, v in enumerate(((0, -.45, 1.15, 90, 2, 2.9), (0, -.45, 1.2, 0, 2, 2.5), (0, -.45, 1.2, 40, 12, 2.6))): lookat.shoot(cam, sun, f'{S}/work/rd-{i}.jpg', *v, res=(640, 640))
