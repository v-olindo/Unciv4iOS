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
        self.moved, self.opened = onto_back(places()), (out, hang)

    # --- Cloth of somebody who sits

    def _under(self):
        """What falls lies on: his own body without arms, and the animal"""
        trunk = part_of(self.body, lambda i, c: self.bone_of[i] not in ('handR', 'handL', 'armR', 'armL', 'foreR', 'foreL'), 'trunk')
        return trunk

    def lap(self, p, w):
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
