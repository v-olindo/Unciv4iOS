"""
Who sits on an animal. A Rider is Somebody of wardrobe.py, made in the saddle: pelvis on the back, thighs closed around the barrel as far as it lets them, knees bent, toes hanging or in stirrups.
Clothes are then cut and draped on the seated body, over thighs, saddle and horse, as they lie when one rides.
"""
import math
import os
import random
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # before bmesh, which it brings along
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree
import craft
import human
import maps
import materials as M
import rig as rigging
import saddlery
from wardrobe import Somebody, cut, part_of, smoothly

# How one sits: degrees. [thigh]: raised ahead from hanging down, [knee]: bent back, [toes]: down, [lean]: of the trunk ahead, [out]: knees and toes turned outwards
SEATS = {
    'bareback': dict(thigh=40, knee=44, toes=18, lean=3, out=8),       # as Greeks, Persians and Romans sat: on a cloth, gripping with thighs, legs hanging
    'pad': dict(thigh=44, knee=54, toes=12, lean=2, out=8),              # on a stuffed pad without stirrups
    'short': dict(thigh=72, knee=88, toes=-6, lean=8, out=14),           # short stirrups of the steppe and of Spanish jinetes
    'long': dict(thigh=34, knee=26, toes=-10, lean=-2, out=6),           # straight legs in long stirrups, as knights rode
    'camel': dict(thigh=58, knee=64, toes=10, lean=2, out=12),           # on the cushions of a frame over the hump, the legs ahead on both sides of its front knob
    'kneel': dict(thigh=56, knee=147, toes=62, lean=2, out=-4, apart=20),  # back on the heels, on a pad too broad to sit astride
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


def _rims(b):
    """All rims of a sheet, as closed lines of corners"""
    left, out = {e for e in b.edges if e.is_boundary}, []
    while left:
        e = left.pop()
        line, v = [e.verts[0]], e.verts[1]
        while v is not line[0]:
            line.append(v)
            following = next((q for q in v.link_edges if q in left), None)
            if following is None: break
            left.discard(following)
            v = following.other_vert(v)
        out.append(line)
    return out


class Rider(Somebody):
    def __init__(self, who, seed, mount, back, seat='bareback', at=-0.395, above=0.012, sheets=(), elbows=0):
        """[mount]: BVH of the animal and what lies on its back, [back]: what cloth falls onto, [at]: where along the animal he sits, [above]: softness of the seat; [sheets]: upper sides of what lies on the animal;
        [elbows]: degrees they stand off the sides while clothes are made: with long wide sleeves 12 or more, or sleeve and trunk become one piece of cloth"""
        self.who, self.seed, self.mount, self.back, self.elbows = who, seed, mount, list(back), elbows
        self.parts, self.low, self.locks, self.covers, self.sheets = {}, [], {}, [], list(sheets)
        self.worn, self.carried, self._solid, self.hats, self.later = [], self.back, {}, [], []  # see Somebody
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
        human.complexion(self.body, self.rig, who.get('stubble', 0.75), who.get('grime', 0.8), seed, 0.7)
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
        self.measure()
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
            turn(rig, f'foot.{side}', x, seat['toes'] + (0 if 'apart' in seat else (seat['thigh'] - seat['knee']) * 0.55))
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
                near, normal, _, far = self.mount.find_nearest(q, seat.get('deep', 0.15))
                if near is not None and (q - near).dot(normal) < 0: deep = max(deep, far)
            return deep
        out = 10.0
        if 'apart' in seat: return self._kneel(seat, at, places)
        while out < 48 and deepest(thigh) > 0.022:  # as far as flesh gives way
            for side, s in (('L', 1), ('R', -1)): turn(rig, f'upperleg01.{side}', y, -s * 2)
            out += 2
        hang = out + 6.0
        for side, s in (('L', 1), ('R', -1)): turn(rig, f'lowerleg01.{side}', y, s * hang)
        while hang > 0 and deepest(calf) > 0.012:
            for side, s in (('L', 1), ('R', -1)): turn(rig, f'lowerleg01.{side}', y, -s * 2)
            hang -= 2
        for side, s in (('L', 1), ('R', -1)): turn(rig, f'foot.{side}', z, s * seat['out'])
        self._arms()
        self.moved, self.opened = onto_back(places()), (out, hang)

    def _arms(self):
        # Arms as they are most of the time: the left hand before the belly with the reins, the right one out at the side around a shaft
        for side, s, ahead, bend, across in (('L', 1, 24, 62, 30), ('R', -1, 8, 74, -8)):
            human.turn(self.rig, f'upperarm01.{side}', (1, 0, 0), -ahead)
            human.turn(self.rig, f'upperarm01.{side}', (0, 1, 0), -s * self.elbows)
            human.turn(self.rig, f'lowerarm01.{side}', (1, 0, 0), -bend)
            human.turn(self.rig, f'lowerarm01.{side}', (0, 0, 1), -s * across)

    def _kneel(self, seat, at, places):
        """Down until shins and insteps lie on what is beneath, a little into it"""
        rig = self.rig
        for side, s in (('L', 1), ('R', -1)): human.turn(rig, f'upperleg01.{side}', (0, 0, 1), s * seat['apart'])
        self._arms()
        hip = (rig.pose.bones['upperleg01.L'].head + rig.pose.bones['upperleg01.R'].head) / 2
        shift, far = Vector((0, at - hip.y, 0)), []
        for p in places()[::2]:
            hit = self.mount.ray_cast(Vector((p.x, p.y + shift.y, 9)), Vector((0, 0, -1)))[0]
            if hit: far.append(p.z - hit.z)
        far.sort()
        self.moved, self.opened = shift - Vector((0, 0, far[len(far) // 60])), (seat['apart'], 0)

    # --- Cloth of somebody who sits

    def _under(self):
        """What falls lies on: trunk and legs without arms, and the animal with what it wears. Each is thinned once."""
        if not hasattr(self, '_simple'): self._simple = {}
        trunk = part_of(self.body, lambda i, c: self.bone_of[i] not in ('handR', 'handL', 'armR', 'armL', 'foreR', 'foreL'), 'trunk')
        for t, n in [(t, 4000) for t in self.back] + [(t, 2500) for t in self.worn if t.name.split('.')[0] in ('shirt', 'mail', 'lap', 'coat', 'belt')]:
            if t.name not in self._simple:
                low = maps.thin(maps.duplicate([t], 'simple'), n)
                low.hide_render = True
                self._simple[t.name] = low
        return craft.join([trunk, *(maps.duplicate([t], 'simple') for t in self._simple.values())], 'under')

    def above(self, thing, gap=0.006, smooth=2, only=None):
        """Lifts a garment out of those beneath it, wherever it sank in: again and again while it is smoothed, and a last time after"""
        for t in only or self.sheets:
            tree, near_ = craft.tree_of(t), None
            def lifted(by, which):
                points = thing.data.vertices  # anew: settling replaces the mesh
                p = np.empty(len(points) * 3, np.float32)
                points.foreach_get('co', p)
                p, close = p.reshape(-1, 3), []
                for i in range(len(p)) if which is None else which:
                    q = Vector(p[i])
                    near, normal, _, far = tree.find_nearest(q, 0.045)
                    if near is None: continue
                    deep = (q - near).dot(normal)
                    if deep < 0.020: close.append(i)
                    if deep < by: p[i] = q + normal * (by - deep)
                points.foreach_set('co', p.ravel())
                thing.data.update()
                return close
            for _ in range(2 if smooth else 0):
                near_ = lifted(gap * 1.2, near_)
                if not near_: break
                craft.modify(thing, 'SMOOTH', factor=0.45, iterations=smooth)
                craft.settle(thing)
            if near_ is None or near_: lifted(gap, near_)
        return thing

    def layer(self, thing, lift=0.0055):
        """What lies over it from now on has to stay outside; [lift]: the thickness it will have"""
        copy = maps.duplicate([thing], 'layer sheet')
        for v, n in [(v, v.normal.copy()) for v in copy.data.vertices]: v.co += n * lift
        copy.hide_render = True
        self.sheets.append(copy)

    def simple(self, things, triangles, made_of, on=None, shape=None, lining=0, **how):
        """The game draws both sides of a sheet, so there is no [lining] any more"""
        super().simple(things, triangles, made_of, on, shape, **how)

    def finish(self):
        before = set(self.parts.get('hair', []))
        super().finish()
        for t in self.parts.get('hair', []):
            if t not in before and t.type == 'MESH': t['bake only'] = True  # broad strands stand for the real ones, see groomed()

    def belt(self, *how, **more):
        front = super().belt(*how, **more)
        self.layer(self.worn[-1], 0.0)
        return front

    def hang(self, top=None):
        """Ends of a tied belt lie on the lap"""
        return self.on_lap

    def hung(self, things, way, gap=0.006, step=0.004, far=0.22):
        """Moves something stiff that hangs at the belt aside, along [way], until it lies outside of everything worn so far and of the animal; and lets it lean, as it would, to where it has to move least"""
        way, trees = Vector(way).normalized(), [self.mount, *(craft.tree_of(t) for t in self.sheets)]
        points = [v.co.copy() for t in things for v in list(t.data.vertices)[::3]]
        high = max(points, key=lambda p: p.z)
        axis = Vector((0, 0, 1)).cross(way).normalized()
        def sunk(turned, shift):
            for tree in trees:
                for p in turned:
                    q = p + shift
                    near, normal, _, d = tree.find_nearest(q, 0.12)
                    if near is not None and (q - near).dot(normal) < gap: return True
            return False
        best = None
        for lean in range(-4, 17, 4):
            m = Matrix.Translation(high) @ Matrix.Rotation(math.radians(-lean), 4, axis) @ Matrix.Translation(-high)
            turned, gone = [m @ p for p in points], 0.0
            while gone < far and sunk(turned, way * gone) and (best is None or gone + 0.0015 * abs(lean) < best[0]): gone += step
            cost = gone + 0.0015 * abs(lean)
            if best is None or cost < best[0]: best = (cost, gone, m)
        for t in things: t.data.transform(Matrix.Translation(way * best[1]) @ best[2])
        return best[1]

    def boots(self, look, high=0.13, sole=None, laces=None, open_=None, triangles=240, soft=0.010, made_of='leather', toe=0.0, cuff=0.0):
        """
        Footwear with a shape of its own, not a painted foot: a shell around the foot, closed over the toes, a sole stitched beneath, a seam up the back; [laces]: thongs crossing over the instep, [toe]: metres its tip
        turns up, [cuff]: how much wider the shaft is at its upper edge
        """
        for s in 'LR':
            c = self.at('foot.' + s)
            b = bmesh.new()
            b.from_mesh(self.body.data)
            bmesh.ops.delete(b, geom=[f for f in b.faces if self.bone_of[f.index] not in ('foot' + s, 'shin' + s)], context='FACES')
            bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0)
            last = craft.from_bmesh(b, 'last')
            last.data.materials.clear()
            # The way of the foot, heel to toes, and its sole
            tip = self.at('toe1-1.' + s, True) if 'toe1-1.' + s in self.rig.data.bones else c + Vector((0, -0.16, -0.06))
            ahead = Vector((tip.x - c.x, tip.y - c.y, tip.z - c.z))
            shin = (self.at('lowerleg01.' + s) - c).normalized()
            craft.modify(last, 'DISPLACE', strength=0.007, mid_level=0.0)
            craft.modify(last, 'REMESH', mode='VOXEL', voxel_size=0.0042)
            craft.settle(last)
            far = ahead.normalized()
            front = last.vertex_groups.new(name='front')
            for v in last.data.vertices:
                k = smoothly(0.03, 0.10, (v.co - c).dot(far))
                if k > 0: front.add((v.index,), k, 'REPLACE')
            craft.modify(last, 'SMOOTH', factor=0.8, iterations=26, vertex_group='front')
            craft.modify(last, 'SMOOTH', factor=0.5, iterations=5)
            craft.settle(last)
            across = far.cross(shin).normalized()
            points = [v.co - c for v in list(last.data.vertices)[::4] if (v.co - c).dot(shin) < 0.02]
            def lying(angle):
                d = Matrix.Rotation(math.radians(angle), 3, across) @ -shin
                deep = [p.dot(d) for p in points]
                most = max(deep)
                return sum(1 for x in deep if x > most - 0.007), d
            down = max((lying(a) for a in range(-60, 61, 4)), key=lambda q: q[0])[1]
            far = (far - down * far.dot(down)).normalized()
            low = max((v.co - c).dot(down) for v in last.data.vertices if (v.co - c).dot(shin) < 0.03)
            for v in last.data.vertices:
                d, t = (v.co - c).dot(down), (v.co - c).dot(far)
                if d > low - 0.010 and (v.co - c).dot(shin) < 0.05: v.co += down * ((low - 0.004 - d) * 0.75)  # a flat tread
                if toe: v.co -= down * toe * smoothly(0.10, 0.19, t) ** 2
                up = (v.co - c).dot(shin)
                if cuff and up > 0: v.co += (v.co - c - shin * up).normalized() * cuff * smoothly(0.0, max(high, 0.02), up)
            b = bmesh.new()
            b.from_mesh(last.data)
            cut(b, c + shin * high, shin)
            shoe = craft.from_bmesh(b, 'boot', look)
            edge = [v.co.copy() for v in shoe.data.vertices]
            sheet = self.sheet(shoe, 0.003)
            ring = [p for p, _ in saddlery.border(shoe)]
            craft.modify(shoe, 'SOLIDIFY', thickness=0.004, offset=1)
            craft.settle(shoe)
            things = [shoe]
            if ring: things.append(craft.rope(ring[::4], 0.0030, 'boot edge', look, closed=True))
            # Sole: the outline of what touches the ground, a little wider
            tread = craft.tree_of(shoe)
            b = bmesh.new()
            heel, outline = -0.07, []
            for i in range(25):
                t = heel + (0.215 - heel) * i / 24
                hits = [tread.ray_cast(c + far * t + down * (low - 0.014) + across * k * 0.15, -across * k, 0.3)[0] for k in (-1, 1)]
                if all(hits): outline.append((hits[0], hits[1]))
            if len(outline) > 4:
                loop = [a for a, _ in outline] + [e for _, e in reversed(outline)]
                mid = sum(loop, Vector()) / len(loop)
                base = [p + (p - mid).normalized() * 0.0035 + down * (low - 0.006 - (p - c).dot(down)) for p in loop]
                b.faces.new([b.verts.new(p) for p in base])
                grown = bmesh.ops.extrude_face_region(b, geom=list(b.faces))
                for v in grown['geom']:
                    if isinstance(v, bmesh.types.BMVert): v.co += down * 0.011
                bmesh.ops.recalc_face_normals(b, faces=b.faces)
                plate = craft.from_bmesh(b, 'sole', sole or look)
                craft.modify(plate, 'BEVEL', width=0.0022, segments=2)
                craft.settle(plate)
                things.append(plate)
            else: b.free()
            if laces:
                rows = 5
                for i in range(rows):
                    for way in (1, -1):
                        pts = []
                        for j in range(7):
                            u = j / 6 * 2 - 1
                            t = 0.095 - 0.024 * (i + (0.5 + 0.5 * u * way))
                            hit, n, _, _ = tread.ray_cast(c + far * t + shin * (0.16 if t > 0.03 else 0.05) + across * u * 0.026 + far * (0.10 if t < 0.02 else 0), (-shin if t > 0.03 else (-far - shin * 0.3).normalized()))
                            if hit: pts.append(hit + n * 0.0015)
                        if len(pts) > 3: things.append(craft.rope(pts, 0.0019, 'lace', laces, flat=1.6))
                for up in (0.045, 0.062):
                    pts, _ = craft.around(tread, c + shin * up, shin, 1, 0, 30, 0.002, 0.2)
                    if len(pts) > 20: things.append(craft.rope(pts, 0.0024, 'lace', laces, closed=True))
            bpy.data.objects.remove(last)
            self.put('shoes', *things)
            self.simple(things, triangles, made_of, 'foot' + s, shape=[sheet])
        self.covers.append(({'footR', 'footL'}, None))

    def crease(self, thing, *how, **more):
        """Called by shirt() when it has fallen and before it gets its thickness: the moment to put it over what is beneath"""
        super().crease(thing, *how, **more)
        self.above(thing)
        self.layer(thing)
        return thing

    def lap(self, look, long=0.42, name='lap', made_of='wool', triangles=620, team=1.0, trim=None, trim_team=0.5, thick=0.006, top=0.0, slit=0.0, folds=11, steep=0.30, frames=46, stiff=8, mass=0.35, off=0.010, edge=None, lining=True, strips=0, shift=0, gap=0.006, lames=None):
        """
        What hangs from the belt of somebody in the saddle: a wide round skirt that Blender lets fall over thighs, cloth and horse. [slit]: metres it is open in front and behind, as mail for riders is.
        [edge]: function of (share of the way around, 0 in front) → share of the length, for points and scallops; [strips]: cut into that many, as pteryges are, [shift]: by how many of 112 parts they are turned against others
        [lames]: (look, its cords, (width, height)): rows of small plates laced onto it
        """
        w, k = self.waist + Vector((0, 0, top)), self.seed + len(self.low)
        ring, _ = craft.around(self.over(), (0, w.y, w.z), (0, 0, 1), count=112, off=off)
        b = bmesh.new()
        down, about = b.verts.layers.float.new('down'), b.verts.layers.float.new('about')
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
                v[down], v[about] = t, i / count
                line.append(v)
            grid.append(line)
        def opened(i): return slit and abs(abs(((ring[i] + ring[(i + 1) % count]) / 2).x)) < 0.010
        for r in range(rows):
            for i in range(count):
                if opened(i) and r > 2: continue
                b.faces.new((grid[r][i], grid[r][(i + 1) % count], grid[r + 1][(i + 1) % count], grid[r + 1][i]))
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        if sum(f.normal.z for f in b.faces) < 0: bmesh.ops.reverse_faces(b, faces=b.faces)
        if strips:
            cuts = [(round(n * count / strips) + shift) % count for n in range(strips)]
            bmesh.ops.split_edges(b, edges=[e for e in (b.edges.get((grid[r][i], grid[r + 1][i])) for i in cuts for r in range(3, rows)) if e])
        cloth = craft.from_bmesh(b, name, look)
        pins = cloth.vertex_groups.new(name='held')
        pins.add(range(count * 2), 1.0, 'REPLACE')
        under = self._under()
        fall(cloth, under, frames, 'held', stiff, 0.007, mass)
        bpy.data.objects.remove(under)
        craft.modify(cloth, 'SMOOTH', factor=0.4, iterations=2)
        craft.modify(cloth, 'SUBSURF', levels=1)
        craft.settle(cloth)
        self.above(cloth, gap)
        plates = self._laced(cloth, *lames, long, thick) if lames else []
        self.layer(cloth, 0.0055 if not lames else 0.009)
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
        if plates: self.put('skirt', *plates)
        self.simple([cloth, *plates], triangles, made_of, self.on_lap, team=team, shape=sheets[:1], lining=90 if lining else 0, **(dict(reach=0.014) if plates else {}))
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
                p = n + near + out * (level * 0.95 + (far - level) * 0.50) + Vector((0, 0, 0.045 * smoothly(0, 0.08, level) - 0.10 * level - (far - level) * 0.85 + 0.030 * t * math.sin(u * 19 + 1.3 * math.sin(u * 5 + self.seed))))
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
        # It falls over one smooth form of all there is beneath: belt, hilt and hems neither catch it nor cut through
        under = craft.join([self._under(), part_of(self.body, lambda i, c: self.bone_of[i] in ('armR', 'armL'), 'arms')], 'under')
        craft.modify(under, 'REMESH', mode='VOXEL', voxel_size=0.014)
        craft.modify(under, 'DISPLACE', strength=0.008, mid_level=0.0)
        craft.modify(under, 'SMOOTH', factor=0.6, iterations=8)
        craft.settle(under)
        under = maps.thin(under, 14000)
        fall(cloth, under, frames, 'held', 7, 0.010, 0.35)
        craft.modify(cloth, 'SMOOTH', factor=0.4, iterations=2)
        craft.modify(cloth, 'SUBSURF', levels=1)
        craft.settle(cloth)
        self.above(cloth, 0.004, only=[under])
        bpy.data.objects.remove(under)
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

    def extended(self, n, things, reach=None):
        """More that is baked onto the low mesh of the garment that came as number [n]: plates, cords and seams on it"""
        make = self.low[n]
        def with_them():
            piece = make()
            piece.tall = [*piece.tall, *things]
            if reach: piece.reach = reach
            return piece
        self.low[n] = with_them

    # --- Hair as it grows, for pictures; what wardrobe.py makes of broad strands is for the bake

    def groomed(self, kind, where, way, long, count, guides, weight=0.10, clear=0.003, thick=3.8e-5, wave=0.0012, bunch=0.0036, strand=0.0016, fly=0.05, tip=(1.25, 1.18, 1.1), pale=0.01, steps=12, short=0.10):
        """[where]: (place, normal) → whether hair grows, [way], [long]: the same → which way it leaves and how long it is"""
        import horse_hair as hh
        rnd = np.random.default_rng(self.seed * 7 + len(kind))
        skin = hh._Skin(self.body)
        keep = np.array([bool(where(p, n)) for p, n in zip(skin.middle.tolist(), skin.face.tolist())], float)
        if keep.sum() < 3: return None
        p, n, _ = skin.roots(keep, count, rnd)
        lines, outs = [], []
        for i in hh._spread(p, min(guides, count), rnd):
            g, o = hh._fallen(self.tree, p[i], way(p[i], n[i], rnd), long(p[i]) * rnd.uniform(0.8, 1.15), steps, weight, clear * rnd.uniform(0.5, 1.6), rnd.normal(0, 0.05, 3))
            lines.append(g)
            outs.append(o)
        pts, outward, s, lock, lone = hh._locks(p, lines, outs, count, rnd, n, bunch, strand, clear, wave, fly, short, fray=0.4)
        lot = hh.Lot(kind, pts, np.linspace(1, 0.3, steps)[None] * thick * rnd.uniform(0.75, 1.25, (count, 1)), hh._tinted(self.who['hair'], s, lock, rnd, tip, pale), (np.array(lines), np.array(outs)), outward)
        curves = lot.curves()
        curves['picture'] = True
        self.put('hair', curves)
        return lot

    def hair(self, long=0.055, count=3000, line=0.066, under=None, front=0.40, curl=0.35, lift=0.34, groom=None, **more):
        super().hair(long=long, count=count, line=line, under=under, front=front, curl=curl, lift=lift, **more)
        head, eye, top = self.head, self.at('eye.L'), self.top
        groom = groom or (16000 if under else 75000)  # a whole head of it needs more than what looks out below a helmet
        whorl = Vector((0, head.y + 0.03, top))
        def scalp(p, n):
            if p[2] < head.z - 0.02 or under and p[2] > under + 0.01: return False
            back = (p[1] - eye.y) / 0.19
            edge = eye.z + line - max(0, back - 0.18) * 0.30
            if back > 0.42 and abs(p[0]) > 0.060: edge = min(edge, eye.z + 0.02)
            return p[2] > edge and back > -0.02
        def way(p, n, rnd):
            n, away = Vector(n), Vector(p) - whorl
            out = (away - n * away.dot(n)).normalized() + Vector((0, 0.15, -0.8 if p[2] < head.z + 0.08 else -0.2)) + n * lift
            return out + Vector(rnd.normal(0, 0.12 + 0.5 * curl, 3))
        self.later.append(lambda: self.groomed('hair', scalp, way, lambda p: long * (front + (1 - front) * min(1, max(0, (p[1] - eye.y) / 0.13))), groom, 220 if under else 700, 0.05 + 0.10 * (1 - curl), 0.0045, thick=3.8e-5 if under else 6.0e-5, wave=0.0006 + 0.006 * curl))

    def mass(self, triangles=300, locks=18, size=0.62, lift=0.007):
        """The hair that was asked for last becomes one closed form with locks that stand out of it, as the mane of a horse is made: single broad locks, once thinned, leave bald patches and thorns.
        Where a band goes around the head it lies flat below it."""
        import maps
        import mounted
        from unit import Piece
        as_locks, strands = self.later[-2:]
        def both():
            first = len(self.low)
            as_locks()
            lot = strands()
            if lot is None or len(self.low) == first: return
            usual = self.low[first]
            tall = lot.bands(3000, 0.0075, turn=0.20)  # as wide as two dots of the picture: narrower ones come out as grains
            tall['bake only'] = tall.hide_render = True
            within = M.plain('between the hair', tuple(0.55 * c for c in self.who['hair'][:3]), 0.9)
            bands = [craft.tree_of(h) for h in self.hats]
            roots = lot.points[:, 0]
            def form():
                piece = usual()
                bpy.data.objects.remove(piece.low)
                near = KDTree(len(roots))
                for i, p in enumerate(roots): near.insert(p, i)
                near.balance()
                scalp = part_of(self.body, lambda i, c: near.find(c)[2] < 0.008, 'scalp')
                for v, n in [(v, v.normal.copy()) for v in scalp.data.vertices]: v.co += n * lift
                loose = mounted.ends(lot, locks, 0.020)
                shape = mounted._closed(lot, triangles - maps.count(loose), lot.kind, size, scalp)
                whole = craft.join([shape, loose], 'low ' + lot.kind)
                for v in whole.data.vertices:
                    spot, n, _, far = self.tree.find_nearest(v.co)
                    inside = (v.co - spot).dot(n) < 0
                    most = min([0.0085 + 0.8 * max(0.0, t.find_nearest(v.co)[3] - 0.022) for t in bands], default=9.0)
                    if inside or far < 0.0045: v.co = spot + n * 0.0045
                    elif far > most: v.co = spot + n * most
                backing = mounted.backed(whole, within, 0.006)
                for t in (tall, backing): t.hide_render = True
                return Piece(whole, [tall, backing], 'coat', piece.on, reach=0.022, margin=0.03)
            self.low[first] = form
        self.later[-2:] = [both]

    def beard(self, long=0.05, triangles=800, count=2200, groom=None, moustache=True):
        super().beard(long, triangles, count)
        groom = groom or (9000 if long < 0.035 else 30000)
        eye, jaw, mouth = self.at('eye.L'), self.at('jaw'), (self.at('oris05') + self.at('oris01')) / 2
        def chin(p, n):
            x, y, z = p
            if y > eye.y + 0.070 or z < jaw.z - 0.10 or n[2] > 0.6: return False
            side = abs(x)
            if z > mouth.z + 0.020 + max(0, side - 0.045) * 0.9: return False
            if side < 0.027 and abs(z - mouth.z) < 0.0085: return False
            if z > mouth.z and side < 0.032: return moustache and z < mouth.z + 0.019 and side > 0.002
            return z > mouth.z - 0.075
        self.later.append(lambda: self.groomed('beard', chin, lambda p, n, rnd: Vector(n) * 0.5 + Vector((p[0] * 7, -0.25, -0.9)) + Vector(rnd.normal(0, 0.15, 3)), lambda p: 0.006 + long * (1.0 if p[2] < mouth.z - 0.012 else 0.35), groom, 110 if long < 0.035 else 260, 0.10, 0.003, thick=3.8e-5 if long < 0.035 else 5.5e-5, wave=0.002 if long < 0.035 else 0.004, bunch=0.0028))

    def brows(self, thick=4.2e-5, count=620):
        for s, e in ((1, self.at('eye.L')), (-1, self.at('eye.R'))):
            def where(p, n, s=s, e=e):
                d = (p[0] - e.x) * s
                if not -0.021 < d < 0.027 or p[1] > e.y + 0.025: return False
                line = 0.0185 + 0.0052 * smoothly(-0.021, 0.008, d) - 0.0060 * smoothly(0.010, 0.027, d)
                return abs(p[2] - e.z - line) < 0.0042 * (1 - 0.6 * smoothly(0.004, 0.027, d))
            lot = self.groomed('brow strands', where, lambda p, n, rnd, s=s, e=e: Vector((s * 1.0, -0.15, 0.55 - 1.0 * smoothly(-0.02, 0.02, (p[0] - e.x) * s))) + Vector(n) * 0.12 + Vector(rnd.normal(0, 0.12, 3)), lambda p: 0.0085, count, 24, 0.0, 0.0006, thick, 0.0003, 0.0011, 0.0005, 0.02, steps=6)
            if lot:
                band = lot.bands(150, 0.0011)
                band.name = 'brow'
                band['bake only'] = True
                self.put('hair', band)

    def turnup(self, look, side, near=0.012, far=0.075, off=0.027, team=1.0, triangles=90):
        """A sleeve turned back at the wrist, in the colour of its lining"""
        a, c = self.at('lowerarm01.' + side), self.at('wrist.' + side)
        d = (c - a).normalized()
        b = bmesh.new()
        b.from_mesh(self.body.data)
        bmesh.ops.delete(b, geom=[f for f in b.faces if self.bone_of[f.index] not in ('hand' + side, 'fore' + side)], context='FACES')
        cut(b, c - d * near, d)
        cut(b, c - d * far, -d)
        b.normal_update()
        for v, n in [(v, v.normal.copy()) for v in b.verts]: v.co += n * (off + 0.003 * math.sin(v.co.z * 90 + v.co.x * 70))
        thing = craft.from_bmesh(b, 'turned cuff')
        thing.data.materials.clear()
        thing.data.materials.append(look)
        craft.modify(thing, 'SMOOTH', factor=0.6, iterations=4)
        craft.modify(thing, 'SUBSURF', levels=1)
        craft.settle(thing)
        sheet = self.sheet(thing, 0.004)
        craft.modify(thing, 'SOLIDIFY', thickness=0.006, offset=0)
        craft.modify(thing, 'BEVEL', width=0.002, segments=2)
        craft.settle(thing)
        self.put('cuffs', thing)
        self.simple([thing], triangles, 'wool', 'fore' + side, team=team, reach=0.010, shape=[sheet])

    def vest(self, look, gap=0.025, thick=0.005, triangles=560, made_of='leather', bottom=-0.045, scoop=0.30, neck=-0.012, name='mail', lining=0):
        """Stiff armour for the trunk, without sleeves: from the shoulders to below the waist, closed at the sides, holes for the arms"""
        b = bmesh.new()
        b.from_mesh(self.body.data)
        b.faces.ensure_lookup_table()
        joints = [self.at('upperarm01.' + s) for s in 'LR']
        def free(f):
            if self.bone_of[f.index] not in ('torso', 'hips'): return False
            c = f.calc_center_median()
            return all((c - j).length > 0.072 for j in joints)
        bmesh.ops.delete(b, geom=[f for f in b.faces if not free(f)], context='FACES')
        cut(b, self.waist + Vector((0, 0, bottom)), (0, 0, -1))
        cut(b, self.neck + Vector((0, 0, 0.022 + neck)), Vector((0, -scoop, 1)).normalized(), lambda c: abs(c.x) < 0.16)
        bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context='VERTS')
        b.normal_update()
        for v, n in [(v, v.normal.copy()) for v in b.verts]: v.co += n * gap
        thing = craft.from_bmesh(b, name)
        thing.data.materials.clear()
        thing.data.materials.append(look)
        craft.modify(thing, 'SMOOTH', factor=0.6, iterations=14)
        craft.modify(thing, 'SUBSURF', levels=1)
        craft.settle(thing)
        self.above(thing, 0.005)
        self.layer(thing, thick)
        sheet = self.sheet(thing, thick)
        rim = [p for p, _ in saddlery.border(thing)]
        craft.modify(thing, 'SOLIDIFY', thickness=thick, offset=1)
        craft.modify(thing, 'BEVEL', width=thick * 0.3, segments=2)
        craft.settle(thing)
        self.put('shirt', thing)
        self.worn.append(thing)
        self.covers.append((('torso',), 0))
        self.simple([thing], triangles, made_of, self._shirt_weights(), shape=[sheet])
        return thing

    def pteryges(self, look, long, count, wide, off=0.006, team=1.0, triangles=None, hem=None, turned=0.0, thick=0.0038, name='strips'):
        """Strips of hide or linen that hang from under the belt, one beside the other, each lying as it can over coat and thighs; [hem]: look of a fringe at their ends"""
        from horse_hair import _fallen
        things, ribbons = [], bmesh.new()
        tree = craft.tree_of(craft.join([craft.from_bmesh(saddlery._copy(t, 0), 'pteryges under') for t in self.sheets], 'pteryges under'))
        bpy.data.objects.remove(bpy.data.objects['pteryges under'])
        w = self.waist - Vector((0, 0, 0.030))
        ring, out = craft.around(self.over(), (0, w.y, w.z), (0, 0, 1), count=160, off=off)
        p, n, at, full = saddlery._even(ring, out, 0.004, True)
        for i in range(count):
            j = int((i + turned) / count * len(p)) % len(p)
            way = Vector(n[j]) * 0.55 + Vector((0, 0, -1))
            ahead = max(0.0, 1 - Vector((n[j][0], n[j][1] + 1, 0)).length / 0.75)  # before the pommel there is no room for long ones
            g, o = _fallen(tree, Vector(p[j]), way, long * (1 - 0.42 * ahead), 12, 0.16, off)
            things += saddlery.strap(g, o, wide, thick, name, look, seed=i)
            rows = []
            for q in (0, 4, 8, 11):
                x = (g[min(q + 1, 11)] - g[max(q - 1, 0)]).cross(o[q]).normalized() * wide * 0.5
                rows.append([ribbons.verts.new(g[q] + o[q] * thick * 1.2 + x * k) for k in (-1, 1)])
            for a, e in zip(rows, rows[1:]):
                f = ribbons.faces.new((a[0], a[1], e[1], e[0]))
                f.normal_update()
                if f.normal.dot(o[5]) < 0: f.normal_flip()
            if hem:
                import horse_fur
                d, x = (g[11] - g[9]).normalized(), (g[11] - g[9]).cross(o[11]).normalized()
                rnd = np.random.default_rng(i)
                m = 46
                roots = np.array(g[11]) + np.outer(rnd.uniform(-0.48, 0.48, m) * wide, x) + np.outer(rnd.uniform(0.1, 0.9, m) * thick, o[11])
                pts = roots[:, None] + np.linspace(0, 1, 5)[None, :, None] * (np.array(d)[None, None] + rnd.normal(0, 0.10, (m, 1, 3))) * rnd.uniform(0.010, 0.016, (m, 1, 1))
                self.put('fringe', horse_fur.strands('fringe', pts, np.full((m, 5), 0.0005), np.tile(np.array(hem), (m, 1)) * rnd.uniform(0.7, 1.2, (m, 1)), horse_fur.hair_look('yarn', 0.6, 0.6)))
        low = craft.from_bmesh(ribbons, 'pteryges low')
        low.hide_render = True
        self.put('skirt', *things)
        self.layer(low, 0.002)
        self.simple(things, triangles or count * 6, 'leather', self.on_lap, team=team, shape=[low], reach=0.010)
        return things

    def trousers(self, look, loose=0.008, bottom=0.035, triangles=620, made_of='wool', team=1.0, folds=0.006, cuff=None):
        """Close trousers of riders, cut from the legs themselves: a little wider than they are, in rings of small folds behind the knee and over the boot"""
        from mathutils import noise
        b = bmesh.new()
        b.from_mesh(self.body.data)
        bmesh.ops.delete(b, geom=[f for f in b.faces if self.bone_of[f.index] not in ('legR', 'legL', 'shinR', 'shinL', 'hips')], context='FACES')
        cut(b, self.waist + Vector((0, 0, -0.01)), (0, 0, 1))
        for s, k in (('L', 1), ('R', -1)):
            a, e = self.at('foot.' + s), self.at('lowerleg01.' + s)
            way = (a - e).normalized()
            cut(b, a - way * bottom, way, lambda c, k=k, e=e: c.x * k > 0.02 and c.z < e.z)
        bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context='VERTS')
        b.normal_update()
        for v, n in [(v, v.normal.copy()) for v in b.verts]: v.co += n * (loose + 0.003)
        thing = craft.from_bmesh(b, 'trousers')
        thing.data.materials.clear()
        thing.data.materials.append(look)
        craft.modify(thing, 'SMOOTH', factor=0.6, iterations=7)
        craft.modify(thing, 'SUBSURF', levels=2)
        craft.settle(thing)
        joints = {s: [self.at(b + s) for b in ('upperleg01.', 'lowerleg01.', 'foot.')] for s in 'LR'}
        for v, n in [(v, v.normal.copy()) for v in thing.data.vertices]:
            h, k, a = joints['L' if v.co.x > 0 else 'R']
            if (v.co - k).dot(a - k) > 0: o, way, t0 = k, (a - k), 1
            else: o, way, t0 = h, (k - h), 0
            t = (v.co - o).dot(way) / way.length_squared
            away = v.co - o - way * t
            turn = math.atan2(away.x, -away.y)
            near = max(math.exp(-((t0 + t - 1) / 0.16) ** 2), smoothly(1.75, 1.95, t0 + t), 0.35)
            f = noise.noise(Vector((turn * 0.8, (t0 + t) * 11 + 0.8 * math.sin(turn + self.seed), self.seed * 2.3)))
            f += 0.5 * noise.noise(Vector((turn * 1.7, (t0 + t) * 23 + math.sin(2 * turn), self.seed + 5.1)))
            v.co += n * folds * near * (0.5 - 1.3 * max(0.0, 1 - 3.0 * abs(f)) ** 1.3)
        self.above(thing, 0.003, smooth=0)
        names = {v for p in self.body.data.polygons if self.bone_of[p.index] in ('legR', 'legL', 'shinR', 'shinL', 'hips') for v in p.vertices}
        lowest = max(self.at('foot.' + s).z for s in 'LR') + 0.06
        for v, n in [(v, v.normal.copy()) for v in self.body.data.vertices if v.index in names and v.co.z > lowest]: v.co -= n * 0.006
        sheet = self.sheet(thing, 0.003)
        craft.modify(thing, 'SOLIDIFY', thickness=0.0035, offset=1)
        craft.settle(thing)
        self.layer(sheet, 0.002)
        self.put('trousers', thing)
        self.simple([thing], triangles, made_of, None, team=team, shape=[sheet])
        self.covers += [({'legR', 'legL', 'hips'}, 0.0), ({'shinR', 'shinL'}, (-0.06, bottom + 0.01))]
        return thing

    def hood(self, look, peak, low, high=0.014, half=0.050, off=0.009, triangles=640, team=1.0, edge=None, reach=0.03, made_of='wool'):
        """
        A soft cap that also covers neck, ears and chin. [peak]: [(place against the crown, radius)] of what stands up and slumps over; the face is free from [low] metres under the eyes to [high] above them,
        [half] metres to both sides; [edge]: look of its hem
        """
        eye, c = self.at('eye.L'), self.head
        part = part_of(self.body, lambda i, q: self.bone_of[i] == 'head' or (self.bone_of[i] == 'torso' and q.z > self.neck.z - 0.055), 'head form')
        b = bmesh.new()
        b.from_mesh(part.data)
        bpy.data.objects.remove(part)
        bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0)
        form = craft.from_bmesh(b, 'hood form')
        form.data.materials.clear()
        craft.modify(form, 'DISPLACE', strength=off, mid_level=0.0)
        craft.settle(form)
        crown = Vector((0, c.y + 0.02, self.top))
        form = craft.join([form, craft.rope([crown + Vector(p) for p, _ in peak], [q for _, q in peak], 'peak', None, sides=6)], 'hood')
        craft.modify(form, 'REMESH', mode='VOXEL', voxel_size=0.0055)
        craft.modify(form, 'SMOOTH', factor=0.6, iterations=14)
        craft.modify(form, 'DISPLACE', strength=0.004, mid_level=0.0)
        craft.settle(form)
        craft.lumps(form, 0.007, 0.045, self.seed + 3)
        craft.lumps(form, 0.003, 0.016, self.seed + 9)
        b = bmesh.new()
        b.from_mesh(form.data)
        middle, tall = (eye.z + high + eye.z - low) / 2, (high + low) / 2
        bmesh.ops.delete(b, geom=[f for f in b.faces if (q := f.calc_center_median()).z < self.neck.z - 0.035 or (q.y < eye.y + 0.040 and (abs(q.x) / half) ** 2.6 + (abs(q.z - middle) / tall) ** 2.6 < 1)], context='FACES')
        parts, seen = [], set()
        for f in b.faces:
            if f in seen: continue
            stack, island = [f], []
            seen.add(f)
            while stack:
                g = stack.pop()
                island.append(g)
                for e in g.edges:
                    for o in e.link_faces:
                        if o not in seen:
                            seen.add(o)
                            stack.append(o)
            parts.append(island)
        parts.sort(key=len)
        bmesh.ops.delete(b, geom=[f for i in parts[:-1] for f in i], context='FACES')
        bpy.data.objects.remove(form)
        hood = craft.from_bmesh(b, 'hood', look)
        craft.modify(hood, 'SMOOTH', factor=0.5, iterations=3)
        craft.settle(hood)
        sheet = self.sheet(hood, 0.004)
        b = bmesh.new()
        b.from_mesh(hood.data)
        loops = [[v.co.copy() for v in loop] for loop in _rims(b)]
        b.free()
        craft.modify(hood, 'SOLIDIFY', thickness=0.0045, offset=1)
        craft.settle(hood)
        things = [hood, *(craft.rope(line[::4], 0.0036, 'hood hem', edge or look, closed=True) for line in loops if len(line) > 30)]
        self.put('hood', *things)
        self.worn.append(hood)
        self.hats.append(hood)
        self.simple(things, triangles, made_of, self.calm, team=team, shape=[sheet], reach=reach)
        return hood

    def neckguard(self, look, trim, top=-0.02, wide=0.150, deep=0.125, around=112, triangles=240, made_of='leather'):
        """A stiff wall behind head and neck, standing on the shoulders, as armoured riders of Asia Minor wore it"""
        c, low, high = self.neck + Vector((0, 0.020, 0)), self.neck.z - 0.030, self.top + top
        b = bmesh.new()
        grid, columns, rows = [], 30, 10
        for r in range(rows + 1):
            z, line = low + (high - low) * r / rows, []
            for i in range(columns + 1):
                a = math.radians(around * (2 * i / columns - 1))
                x, y = math.copysign(abs(math.sin(a)) ** 0.55, math.sin(a)), math.copysign(abs(math.cos(a)) ** 0.55, math.cos(a))
                flare = 1 + 0.10 * (1 - r / rows) ** 2
                line.append(b.verts.new((c.x + x * wide * flare, c.y + y * deep * flare, z - (0.05 * (r / rows) * max(0.0, -math.cos(a))))))
            grid.append(line)
        for r in range(rows):
            for i in range(columns): b.faces.new((grid[r][i], grid[r][i + 1], grid[r + 1][i + 1], grid[r + 1][i]))
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        wall = craft.from_bmesh(b, 'neck guard', look)
        craft.modify(wall, 'SUBSURF', levels=1)
        craft.settle(wall)
        sheet = self.sheet(wall, 0.0)
        rim = [p for p, _ in saddlery.border(wall)]
        craft.modify(wall, 'SOLIDIFY', thickness=0.010, offset=0)
        craft.modify(wall, 'BEVEL', width=0.002, segments=2)
        craft.settle(wall)
        things = [wall, craft.rope(rim[::3], 0.0052, 'neck guard rim', trim, closed=True)]
        self.put('neck guard', *things)
        self.simple(things, triangles // 2, made_of, 'torso', shape=[sheet], reach=0.016, lining=triangles // 2)
        return wall

    def plates(self, onto, rows, size, look, cord, name='plates', overlap=0.28, side=0.155, thick=0.0026, armpit=-0.13, dome=0.0016):
        """
        Lames of hide or metal sewn in rows onto a garment, each row over the next one, with the knots of their [cord]s. [rows]: heights, from the top; [size]: (width, height); [side]: how far out from the middle
        they reach above the [armpit]s
        """
        tree, rnd = craft.tree_of(onto), random.Random(self.seed)
        lames, knots = bmesh.new(), bmesh.new()
        w, h = size
        for i, z in enumerate(rows):
            ring, out = craft.around(tree, (0, self.waist.y * 0.5 + self.neck.y * 0.5, z), (0, 0, 1), count=220, off=0.0015, reach=0.35)
            p, n, _, long = saddlery._even(ring, out, 0.004, True)
            count = max(8, round(long / (w * 0.94)))
            for j in range(count):
                k = int((j + 0.5 * (i % 2)) / count * len(p)) % len(p)
                at, o = Vector(p[k]), Vector(n[k])
                if z > self.neck.z + armpit and abs(at.x) > side: continue
                x = o.cross(Vector((0, 0, 1))).normalized()
                up = x.cross(o).normalized()
                if up.z < 0: up.negate()
                lean = rnd.uniform(-0.025, 0.025)
                corners = []
                for u, v in ((-0.5, -0.42), (-0.38, -0.5), (0.38, -0.5), (0.5, -0.42), (0.5, 0.5), (-0.5, 0.5)):
                    corners.append(at + x * (u * w + lean * v * h) + up * v * h * (1 + overlap) + o * (0.0035 * (0.5 - v) + rnd.uniform(0, 0.0005)))
                low = [lames.verts.new(c) for c in corners]
                top = [lames.verts.new(c + o * thick) for c in corners]
                mid = lames.verts.new(sum(corners, Vector()) / 6 + o * (thick + dome))
                for a in range(6):
                    lames.faces.new((low[a], low[(a + 1) % 6], top[(a + 1) % 6], top[a]))
                    lames.faces.new((top[a], top[(a + 1) % 6], mid))
                for u in (-0.26, 0.26):
                    c = at + x * u * w + up * h * 0.20 + o * (thick + 0.0026)
                    for a, e, d in ((x * 0.0021, up * h * 0.13, o * 0.0015),):
                        v = [knots.verts.new(c + a * q + e * r + d * (1 - 0.7 * abs(r)) * t) for t in (0, 1) for r in (-1, 0, 1) for q in (-1, 1)]
                        for r in range(2):
                            knots.faces.new((v[6 + 2 * r], v[7 + 2 * r], v[9 + 2 * r], v[8 + 2 * r]))
                            knots.faces.new((v[2 * r], v[6 + 2 * r], v[8 + 2 * r], v[2 + 2 * r]))
                            knots.faces.new((v[1 + 2 * r], v[3 + 2 * r], v[9 + 2 * r], v[7 + 2 * r]))
        for b in (lames, knots): bmesh.ops.recalc_face_normals(b, faces=b.faces)
        things = [craft.from_bmesh(lames, name, look), craft.from_bmesh(knots, name + ' cords', cord)]
        craft.modify(things[0], 'BEVEL', width=0.0005, segments=1)
        craft.settle(things[0])
        for t in things: t.data.polygons.foreach_set('use_smooth', [False] * len(t.data.polygons))
        self.put('shirt', *things)
        self.layer(things[0], 0.001)
        return things

    def _laced(self, cloth, look, cord, size, long, lift):
        """Rows of plates on a hanging cloth, each row over the one below, with the knots that hold them"""
        mesh, (w, h) = cloth.data, size
        down, about = (np.array([d.value for d in mesh.attributes[k].data]) for k in ('down', 'about'))
        places = np.array([v.co[:] for v in mesh.vertices])
        normals = np.array([v.normal[:] for v in mesh.vertices])
        tree = craft.tree_of(cloth)
        lames, knots = bmesh.new(), bmesh.new()
        rows = max(2, round(long / h))
        for i in range(rows):
            t = (i + 0.5) / rows
            ring = np.flatnonzero(np.abs(down - t) < 0.5 / 20 + 0.004)
            order = ring[np.argsort(about[ring])]
            line = []
            for k in range(0, 112):  # the same place around, as near to the row as there is one
                near = order[np.abs(about[order] - k / 112) < 0.006]
                if len(near): line.append(int(near[np.argmin(np.abs(down[near] - t))]))
            p = places[line]
            far = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))))
            count = max(6, round(far[-1] / (w * 0.94)))
            for j in range(count):
                s = (j + 0.5 * (i % 2) + 0.25) / count * far[-1]
                at = Vector([np.interp(s, far, p[:, a]) for a in range(3)])
                spot, o, _, _ = tree.find_nearest(at)
                if o.dot(Vector(normals[line[min(len(line) - 1, int(np.searchsorted(far, s)))]])) < 0: o = -o
                k = min(len(line) - 2, max(0, int(np.searchsorted(far, s)) - 1))
                x = Vector(p[k + 1] - p[k])
                x = (x - o * x.dot(o)).normalized()
                up = o.cross(x).normalized()
                if up.dot(Vector(places[line[k]]) - self.waist) > 0: up, x = -up, -x   # towards the belt
                corners = [spot + x * u * w + up * v * h * 1.30 + o * (lift + 0.0035 * (0.5 - v)) for u, v in ((-0.5, -0.42), (-0.38, -0.5), (0.38, -0.5), (0.5, -0.42), (0.5, 0.5), (-0.5, 0.5))]
                low, top = [lames.verts.new(c) for c in corners], [lames.verts.new(c + o * 0.0024) for c in corners]
                mid = lames.verts.new(sum(corners, Vector()) / 6 + o * 0.0042)
                for a in range(6):
                    lames.faces.new((low[a], low[(a + 1) % 6], top[(a + 1) % 6], top[a])), lames.faces.new((top[a], top[(a + 1) % 6], mid))
                for u in (-0.26, 0.26):
                    c = spot + x * u * w + up * h * 0.24 + o * (lift + 0.0062)
                    v = [knots.verts.new(c + x * 0.0022 * q + up * h * 0.13 * r + o * 0.0016 * (1 - abs(r))) for r in (-1, 0, 1) for q in (-1, 1)]
                    for r in range(2): knots.faces.new((v[2 * r], v[2 * r + 1], v[2 * r + 3], v[2 * r + 2]))
        for b in (lames, knots): bmesh.ops.recalc_face_normals(b, faces=b.faces)
        return [craft.from_bmesh(lames, 'skirt lames', look), craft.from_bmesh(knots, 'skirt cords', cord)]

    def band_on(self, look, line, wide, name='border', made_of='wool', team=1.0, triangles=90, thick=0.0035, on=None, lie=None):
        """A sewn border that follows [line] over the clothes: each of its places is cast onto them from ahead"""
        tree, ps, ns = lie or self.over(), [], []
        for a, b in zip(line, line[1:]):
            for i in range(8):
                q = Vector(a).lerp(Vector(b), i / 8)
                hit, n, _, _ = tree.ray_cast(q + Vector((0, -0.6, 0)), Vector((0, 1, 0)))
                if hit:
                    ps.append(hit + (n if n.y < 0 else -n) * 0.0055)
                    ns.append(n if n.y < 0 else -n)
        if len(ps) < 4: return []
        things = saddlery.strap(ps, ns, wide, thick, name, look, seed=self.seed)
        self.put('border', *things)
        self.simple(things, triangles, made_of, on or self._shirt_weights(), team=team, reach=0.008)
        return things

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
