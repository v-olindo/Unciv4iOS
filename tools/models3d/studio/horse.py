"""
The horse of all riders, chariots and pack trains, whole: body, coat, hair, skeleton and gaits, in the build of its people.
    import horse; h = horse.Horse(coat='bay', build='mediterranean', white=(0, 0, 0.24, 0), blaze=0.35)
Made of: horse_sculpt.py (the body, from an openly licensed sculpt), horse_rig.py (skeleton), horse_coat.py (coats and markings), horse_fur.py (the coat as hair, skin, dust and sweat), horse_hair.py (mane, tail, whiskers), horse_gaits.py (walk, trot, canter, gallop).
Looks along -y, stands at 0, metres.
"""
import hashlib
import inspect
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import craft
import horse_coat
import horse_fur
import horse_hair
import horse_rig
import horse_sculpt

HERE = os.path.dirname(os.path.abspath(__file__))

# What sets horses of different peoples apart, against the warmblood of the sculpt (1.50 m at the withers): [tall]: metres at the withers, [legs]: length of the legs against the trunk,
# [cannon]: length of the cannons, [bone]: thickness of the legs, [trunk]: width and depth, [croup]: width and depth, [neck]: length, width and depth, [head]: size
BUILDS = {
    'mediterranean': dict(tall=1.40, legs=0.97, cannon=0.97, bone=1.04, trunk=(1.02, 1.00), croup=(1.02, 1.00), neck=(0.96, 1.16, 1.10), head=1.02),   # small, short-coupled, thick arched neck: Roman and Greek bronzes
    'steppe': dict(tall=1.34, legs=0.90, cannon=0.90, bone=1.12, trunk=(1.08, 1.04), croup=(1.05, 1.00), neck=(0.88, 1.18, 1.12), head=1.13),          # takhi and Mongolian horses: low, deep, large head, short thick neck
    'nisean': dict(tall=1.50, legs=0.98, cannon=0.96, bone=1.10, trunk=(1.08, 1.03), croup=(1.10, 1.04), neck=(0.98, 1.24, 1.16), head=1.05),           # the tall, heavy horse of the Persian kings on the stairs of Persepolis
    'arabian': dict(tall=1.47, legs=1.02, cannon=1.02, bone=0.92, trunk=(0.95, 0.97), croup=(0.96, 0.98), neck=(1.05, 0.94, 0.94), head=0.92),
    'iberian': dict(tall=1.53, legs=0.99, cannon=0.97, bone=1.02, trunk=(1.05, 1.02), croup=(1.07, 1.04), neck=(0.98, 1.22, 1.16), head=1.02),
    'destrier': dict(tall=1.52, legs=0.95, cannon=0.93, bone=1.22, trunk=(1.14, 1.06), croup=(1.18, 1.08), neck=(0.94, 1.36, 1.22), head=1.08),
    'remount': dict(tall=1.55, legs=1.0, cannon=1.0, bone=1.0, trunk=(1.0, 1.0), croup=(1.0, 1.0), neck=(1.0, 1.0, 1.0), head=1.0),
}


class Horse:
    """
    [parts]: body and eyes, as things in the scene; [rig]: its armature; [tree]: its surface. A horse that was made once is kept in the work folder, under what it was made of.
    Its hair comes last, when it stands as it will stand and wears what it will wear: `grow` for pictures, `to_bake` for the phone.
    [mane], [tail], [forelock], [side]: see horse_hair.grown; [rough]: 0 a groomed parade horse, 1 one that lives outside; [winter]: 1 in its long winter coat
    """
    def __init__(self, coat='bay', build='mediterranean', white=(0, 0, 0, 0), blaze=0.0, mane='long', tail='long', forelock='loose', seed=1, side=-1, rough=0.35, winter=0.0):
        sources = ''.join(open(os.path.join(HERE, f + '.py')).read() for f in ('horse_coat', 'horse_rig', 'horse_sculpt')) + inspect.getsource(horse_fur.paint) + inspect.getsource(horse_fur.under_look) + inspect.getsource(Horse._built) + inspect.getsource(Horse._freed) + inspect.getsource(Horse._opened) + inspect.getsource(Horse._shaped)
        name = hashlib.sha1(repr((coat, BUILDS[build], white, blaze, seed, rough, winter, sources)).encode()).hexdigest()[:12]
        path = os.path.join(os.environ.get('STUDIO_WORK') or os.path.join(HERE, 'work'), f'horse-{coat}-{build}-{name}.blend')
        self.hair, self._groom = dict(hair=horse_coat.COATS[coat]['hair'], mane=mane, tail=tail, forelock=forelock, side=side, seed=seed, rough=rough), None
        if os.path.exists(path): return self._read(path)
        self.body, cage = horse_sculpt.kept()
        self.rig = horse_rig.squared(self.body, cage)
        bpy.data.objects.remove(cage)
        self._freed()
        self._opened()
        self._shaped()
        horse_coat.paint(self.body, horse_coat.COATS[coat], white, blaze, seed)
        horse_fur.paint(self.body, coat, white, blaze, seed, rough, winter)
        self.body.data.materials.clear()
        self.body.data.materials.append(horse_fur.under_look())
        self.parts = {'body': [self.body], 'eyes': horse_coat.eyes()}
        horse_rig.follow(self.parts['eyes'], self.body, self.rig)
        self._built(BUILDS[build])
        self.tree = craft.tree_of(self.body)
        self.rig['size'] = self.size
        for kind, things in self.parts.items():
            for t in things: t['kind'] = kind
        bpy.data.libraries.write(path, {self.rig, *self.things()}, compress=False)

    def _freed(self):
        """At rest the tip of the dock touches the buttocks, and the sculpt has one skin over both: it is cut there, or it would stretch whenever the tail is lifted"""
        b = bmesh.new()
        b.from_mesh(self.body.data)
        layer = b.verts.layers.deform.verify()
        index = {g.name: g.index for g in self.body.vertex_groups}
        def tail(v): return v[layer].get(index['tail2'], 0) + v[layer].get(index['tail'], 0)
        bmesh.ops.delete(b, geom=list({f for e in b.edges if abs(tail(e.verts[0]) - tail(e.verts[1])) > 0.6 and min(v.co.z for v in e.verts) < 1.2 for f in e.link_faces}), context='FACES')
        bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0)
        bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4])
        b.to_mesh(self.body.data)
        b.free()

    def _opened(self):
        """The sculptor's eyes are small and round. Those of a horse are the largest of all animals on land, and longer than they are high"""
        import numpy as np
        mesh, eye = self.body.data, np.array(horse_coat.EYE)
        p = horse_fur._points(mesh).copy()
        side = np.where(p[:, :1] >= 0, 1.0, -1.0)
        r = p * np.concatenate((side, np.ones((len(p), 2))), 1) - eye
        look = np.array((1.0, -0.36, 0.08)) / 1.066
        flat = r - (r @ look)[:, None] * look
        k = np.exp(-(np.linalg.norm(r, axis=1) / 0.044) ** 4)[:, None]
        r = r + flat * k * np.array((0.30, 0.34, -0.02))
        mesh.vertices.foreach_set('co', ((r + eye) * np.concatenate((side, np.ones((len(p), 2))), 1)).astype(np.float32).ravel())
        mesh.update()

    def _shaped(self):
        """The sculptor's hooves are round like bells. A hoof has a straight wall from the coronet to a sharp edge that bears the weight, longer at the toe than at the heels, and a flat sole"""
        import numpy as np
        mesh = self.body.data
        p, n = horse_fur._points(mesh).copy(), horse_fur._points(mesh, 'normal')
        for middle, half in ((-0.710, 0.100), (0.372, 0.105)):
            for s in (1, -1):
                x, y = p[:, 0] - s * half, p[:, 1] - middle
                line = 0.070 - 0.40 * y                       # the coronet, lower at the heels
                chosen = np.flatnonzero((np.abs(x) < 0.085) & (np.abs(y) < 0.150) & (p[:, 2] < line + 0.004))
                t = np.clip((line - p[:, 2]) / np.maximum(line, 0.02), 0, 1)[chosen]
                wall = n[chosen, 2] > -0.45
                x, y, z = x[chosen], y[chosen], p[chosen, 2]
                rim = wall & (t > 0.01) & (t < 0.14)
                cx, cy = (x[rim].min() + x[rim].max()) / 2, (y[rim].min() + y[rim].max()) / 2   # of the coronet
                ahead = 0.030                                     # the hoof leans as the pastern does: its ground lies ahead of the coronet
                dx, dy = x - cx, y - (cy - ahead * t)
                r, way = np.hypot(dx, dy), np.arctan2(dx, -dy)     # 0 at the toe
                at = (way + math.pi) / (2 * math.pi) * 48
                box = np.round(at).astype(int) % 48
                def ring(where, share):
                    out = np.full(48, np.nan)
                    for i in range(48):
                        mine = r[where & (box == i)]
                        if len(mine) > 3: out[i] = np.percentile(mine, share)
                    good = np.flatnonzero(~np.isnan(out))
                    out = np.interp(np.arange(48), good, out[good], period=48)
                    for _ in range(4): out = 0.5 * out + 0.25 * (np.roll(out, 1) + np.roll(out, -1))
                    return out
                ways = (np.arange(48) / 48) * 2 * math.pi - math.pi
                long = np.where(np.cos(ways) > 0, 0.074, 0.060)   # a little wider than long behind, pointed in no direction; 12.5 by 13.5 cm
                low = 1 / np.sqrt((np.sin(ways) / 0.0625) ** 2 + (np.cos(ways) / long) ** 2)
                top, was = ring(rim, 85), ring(t > 0.55, 98)
                def of(values): return np.interp(at, np.arange(48), values, period=48)
                k = np.clip(t / 0.10, 0, 1)
                straight = of(top) + (of(low) - of(top)) * t
                new = np.where(wall, r + (straight - r) * k, np.minimum(r * of(low) / np.maximum(of(was), 1e-3), of(low) * 0.995))
                sole = ~wall & (z < 0.030) | (t > 0.93)
                z = np.where(sole, np.where(new > 0.80 * of(low), 0.0, 0.004), z)
                grown = new / np.maximum(r, 1e-4)
                p[chosen, 0], p[chosen, 1], p[chosen, 2] = s * half + cx + dx * grown, middle + cy - ahead * t + dy * grown, z
        mesh.vertices.foreach_set('co', p.astype(np.float32).ravel())
        mesh.update()

    def groom(self):
        """Mane, forelock and tail as strands; the same each time"""
        if not self._groom: self._groom = horse_hair.grown(self.body, size=self.size, **self.hair)
        return self._groom

    def sweated(self, tack, rough=0.4):
        """[tack]: BVH of all that it wears"""
        horse_fur.worn(self.body, tack, 0.030 * self.size, rough)
        self.tack = tack

    def grow(self, count=1300000, near=None):
        """All its hair, for a picture"""
        self.parts['hair'] = [horse_fur.coat(self.body, count, avoid=getattr(self, 'tack', None), near=near), *self.groom().curves(), *horse_hair.feelers(self.body, self.size).curves()]
        return self.parts['hair']

    def posed(self, count=500000, every=3):
        """All its hair as the animal now stands on its armature: the coat grows from the moved skin, long hair goes along with the bones it hangs on"""
        import numpy as np
        bpy.context.view_layer.update()
        turns = {b.name: np.array(b.matrix @ b.bone.matrix_local.inverted()) for b in self.rig.pose.bones}
        names = {g.index: g.name for g in self.body.vertex_groups}
        made = [horse_fur.coat(self.body, count)]
        bend = self.at('tail2').z + 0.05
        for kind, lot in {**self.groom(), **horse_hair.feelers(self.body, self.size)}.items():
            p = lot.points[::every]
            whole = np.concatenate((p, np.ones((*p.shape[:2], 1), np.float32)), 2)
            if kind == 'tail':
                k = np.clip(0.5 + (bend - p[:, :, 2]) / 0.30, 0, 1)[:, :, None]
                out = (whole @ turns['tail'].T) * (1 - k) + (whole @ turns['tail2'].T) * k
            else:
                out = np.zeros_like(whole)
                for i, root in enumerate(p[:, 0].tolist()):
                    v = self.body.data.polygons[self.tree.find_nearest(Vector(root))[2]].vertices[0]
                    groups = [(names[g.group], g.weight) for g in self.body.data.vertices[v].groups if g.weight > 0.02]
                    total = sum(w for _, w in groups)
                    out[i] = whole[i] @ sum(turns[n] * (w / total) for n, w in groups).T
            made.append(horse_hair.Lot(kind, out[:, :, :3], lot.radius[::every] * every ** 0.4, lot.tint[::every]).curves())
        return made

    def to_bake(self, count=110000):
        """{kind: [things]} that stand for its hair in the pictures of the phone"""
        nodes = horse_fur.under_look().node_tree.nodes  # where a gap is seen between locks, there are more hairs in life
        nodes['between hairs'].inputs[7].default_value, nodes['gloss between hairs'].inputs[6].default_value = (0.84, 0.83, 0.82, 1), (0.68, 0.68, 0.68, 1)
        return {'coat': [self.body, horse_fur.locks(self.body, count, avoid=getattr(self, 'tack', None))], **{k: [lot.bands(1600, 0.016 * self.size, turn=0.16)] for k, lot in self.groom().items()}}

    def _read(self, path):
        with bpy.data.libraries.load(path) as (there, here): here.objects = there.objects
        self.parts = {}
        for o in here.objects:
            bpy.context.collection.objects.link(o)
            if o.type == 'ARMATURE': self.rig = o
            else: self.parts.setdefault(o['kind'], []).append(o)
        self.body, self.size = self.parts['body'][0], self.rig['size']
        bpy.context.view_layer.update()
        self.tree = craft.tree_of(self.body)

    def things(self): return [t for things in self.parts.values() for t in things]

    def at(self, bone, tail=False):
        b = self.rig.data.bones[bone]
        return (b.tail_local if tail else b.head_local).copy()

    def _built(self, b):
        """Lengths and girths of the bones change, the flesh with them; that is its new form at rest"""
        p = self.rig.pose.bones
        for bone in self.rig.data.bones: bone.inherit_scale = 'NONE'
        for bone in p:
            for c in bone.constraints: c.mute = True
        def size(name, along=1.0, wide=1.0, deep=None): p[name].scale = (wide, along, wide if deep is None else deep)
        size('body', 1.0, *b['trunk'])
        size('croup', 1.0, *b['croup'])
        for n in ('neck', 'neck2'): size(n, *b['neck'])
        for n in ('poll', 'ears'): size(n, b['head'], b['head'])
        for s in 'LR':
            size('foreBlade' + s, 1.0, b['trunk'][0], 1.0)
            size('foreLeg' + s, 1.0, (b['trunk'][0] + b['bone']) / 2)
            size('foreArm' + s, b['legs'], b['bone'])
            size('foreShin' + s, b['cannon'] * b['legs'], b['bone'])
            size('hindLeg' + s, 1.0, (b['croup'][0] + b['bone']) / 2)
            size('hindGaskin' + s, b['legs'], b['bone'])
            size('hindShin' + s, b['cannon'] * b['legs'], b['bone'])
            for n in ('Foot', 'Hoof'):
                for leg in ('fore', 'hind'): size(leg + n + s, b['bone'] ** 0.5, b['bone'])
        bpy.context.view_layer.update()
        # Fore and hind hooves end at one height: the cannons behind make up for the difference
        for _ in range(4):
            fore, hind = (min((p[f'{leg}Hoof{s}'].matrix @ Vector((0, 0, 0))).z for s in 'LR') for leg in ('fore', 'hind'))
            rest = self.at('hindHoofL').z - self.at('foreHoofL').z
            for s in 'LR': p['hindShin' + s].scale.y *= 1 + (hind - fore - rest) / self.rig.data.bones['hindShin' + s].length
            bpy.context.view_layer.update()
        ends = {n: (parent, p[n].head.copy(), p[n].tail.copy()) for n, (parent, _, _) in horse_rig.bones().items()}
        for t in self.things(): craft.settle(t)
        low = min(v.co.z for v in self.body.data.vertices)
        withers = max(v.co.z for v in self.body.data.vertices if -0.66 < v.co.y < -0.50 and abs(v.co.x) < 0.03)
        k = b['tall'] / (withers - low)
        fit = Matrix.Scale(k, 4) @ Matrix.Translation((0, 0, -low))
        for t in self.things():
            t.data.transform(fit)
            t.parent = None
        bpy.data.objects.remove(self.rig)
        self.size = k
        self.rig = horse_rig.armature(at={n: (parent, fit @ h, fit @ t) for n, (parent, h, t) in ends.items()})
        for t in self.things():
            t.parent = self.rig
            t.modifiers.new('rig', 'ARMATURE').object = self.rig
