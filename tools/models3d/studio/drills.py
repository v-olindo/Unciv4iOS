"""
Weapons for two hands: pikes, crossbows, guns, long swords. The weapon has a bone of its own, which moves with the trunk, and both hands are solved onto it anew in every frame, so they slide along it
and never leave it. A pose says where the weapon is and where on it the hands are; elbows and wrists follow, and the hand turns around the shaft to where its wrist bends least (see rig.Wrist).

Places in metres: aside (the left of who poses is +), up, ahead. The weapon's own frame: z towards its point or muzzle, -y towards its upper side, x = y cross z.
"""
import math
import bpy
import craft
import human
import rig as rigging
from mathutils import Matrix, Quaternion, Vector
from rig import spot
from wardrobe import held

WEAPON = 'gun'
UNIT = None  # its name, if weapons are to be kept out of its people's bodies


def frame(at, way, top):
    """Of the weapon, in the scene: [at], [way] and [top] as (aside, up, ahead)"""
    z = spot(*way).normalized()
    y = -spot(*top)
    y = (y - z * y.dot(z)).normalized()
    return Matrix.Translation(spot(*at)) @ Matrix((y.cross(z), y, z)).transposed().to_4x4()


# How it lies in the file, where nobody sees it so: level, at the height of the hand, its point ahead: the game measures the height of units by it
def resting(up=0.95): return Matrix.Translation(Vector((-0.30, 0.0, up))) @ Matrix(((-1, 0, 0), (0, 0, -1), (0, -1, 0))).to_4x4()


def bones(drop, more=None):
    """For BONES of a unit: the weapon, and its parts: {name: (place in the weapon's frame, its tail)}, which hang on it"""
    out = {WEAPON: ('torso', lambda f: (resting(drop) @ Vector((0, 0, 0)), resting(drop) @ Vector((0, 0, 0.3))))}
    for name, (a, b) in (more or {}).items(): out[name] = (WEAPON, lambda f, a=a, b=b: (resting(drop) @ Vector(a), resting(drop) @ Vector(b)))
    return out


def curve(times, values, t):
    """Through all values, never beyond them (Fritsch and Carlson): what Blender calls auto clamped"""
    n = len(times)
    if t <= times[0]: return values[0]
    if t >= times[-1]: return values[-1]
    i = max(j for j in range(n - 1) if times[j] <= t)
    slopes = [(values[j + 1] - values[j]) / (times[j + 1] - times[j]) for j in range(n - 1)]
    def tangent(j):
        if j == 0 or j == n - 1:
            return 0.0
        a, b = slopes[j - 1], slopes[j]
        if a * b <= 0: return 0.0
        h0, h1 = times[j] - times[j - 1], times[j + 1] - times[j]
        w0, w1 = 2 * h1 + h0, h1 + 2 * h0
        return (w0 + w1) / (w0 / a + w1 / b)
    h = times[i + 1] - times[i]
    s = (t - times[i]) / h
    return (2 * s ** 3 - 3 * s * s + 1) * values[i] + (s ** 3 - 2 * s * s + s) * h * tangent(i) + (3 * s * s - 2 * s ** 3) * values[i + 1] + (s ** 3 - s * s) * h * tangent(i + 1)


# Out of sight, as an arrow that has been shot
GONE = ((0.0, 0.0, -99.0), (0.0, 0.0, 0.0))


class On:
    """
    A hand on the weapon: [along] metres from its origin towards the point, [off]: of its middle from the axis (x, y of the weapon), [flip]: thumb towards the butt,
    [way]: another axis, as of a pistol grip; [of]: on another part, such as the fork of a musket
    """
    def __init__(self, along, off=(0, 0), flip=False, way=None, pole=None, of=WEAPON, slide=0.14):
        """[slide]: how far it may go along a shaft if the arm is too short; 0 for a grip or a trigger"""
        self.along, self.off, self.flip, self.way, self.pole, self.of, self.slide = along, off, flip, way, pole, of, slide


class Free:
    """A hand elsewhere: where its middle is, and which way what it could hold would point. [fist]: nothing to do with the weapon"""
    def __init__(self, at, shaft=(0.1, 0.35, 1), pole=None, knuckles=None): self.at, self.shaft, self.pole, self.knuckles = at, shaft, pole, knuckles


class Solid:
    """
    Everything of the people of a unit that belongs to one bone, clothes, hats and packs with it, as a shape around that bone: for each step along it and each angle how far it reaches.
    What a weapon must not go into.
    """
    STEP, TURNS = 0.012, 72

    def __init__(self, points, a, b):
        import numpy as np
        self.np = np
        a, b = np.array(a), np.array(b)
        self.axis = (b - a) / np.linalg.norm(b - a)
        side = np.array((1.0, 0, 0)) if abs(self.axis[0]) < 0.9 else np.array((0, 1.0, 0))
        self.x = side - self.axis * side.dot(self.axis)
        self.x /= np.linalg.norm(self.x)
        self.y = np.cross(self.axis, self.x)
        t, r, k = self._seen(points, a)
        self.low = t.min()
        rows = int((t.max() - self.low) / self.STEP) + 2
        self.far = np.zeros((rows, self.TURNS))
        np.maximum.at(self.far, (((t - self.low) / self.STEP).astype(int), k), r)
        for _ in range(2):  # between the places that were looked at
            near = np.max([np.roll(self.far, s, 1) for s in (-1, 1)], 0)
            self.far = np.where(self.far == 0, near * 0.98, self.far)
        self.a = a

    def _seen(self, p, a):
        np = self.np
        d = p - a
        t = d @ self.axis
        flat = d - t[:, None] * self.axis
        u, v = flat @ self.x, flat @ self.y
        return t, np.hypot(u, v), ((np.arctan2(v, u) / (2 * np.pi) + 1) % 1 * self.TURNS).astype(int) % self.TURNS

    def out(self, p, over=True, margin=0.0):
        """For points at rest: the shortest way out of it, and [margin] farther, sidewards or, if [over], past its upper end; zeros outside"""
        np = self.np
        t, r, k = self._seen(p, self.a)
        row = ((t - self.low) / self.STEP).astype(int)
        within = (row >= 0) & (row < len(self.far))
        reach = np.where(within, self.far[np.clip(row, 0, len(self.far) - 1), k], 0)
        if margin: reach = np.where(reach > 0, reach + margin, 0)
        deep = np.maximum(0, reach - r)
        flat = p - self.a - t[:, None] * self.axis
        way = flat / np.maximum(r, 1e-4)[:, None] * deep[:, None]
        if over and deep.max() > 0:
            for i in np.flatnonzero(deep > 0):
                free = np.flatnonzero(self.far[row[i]:, k[i]] < r[i])
                up = (free[0] if len(free) else 99) * self.STEP
                if up < deep[i]: way[i] = self.axis * up
        return way


def solids(name):
    """{clips: {bone: Solid}} and the points of the weapon, from what unit.py wrote of the people of [name]; nothing if they are not built yet"""
    import os
    import numpy as np
    from unit import WORK
    files = [f'{WORK}/{name}{k}.npz' for k in range(3)]
    if not all(os.path.exists(f) for f in files): return None
    people = [np.load(f) for f in files]
    common, names = people[0]['joints'], list(rigging.BONES)
    ends = dict(hips=('hips', 'torso'), torso=('torso', 'head'), head=('head', None), legR=('legR', 'shinR'), legL=('legL', 'shinL'), shinR=('shinR', 'footR'), shinL=('shinL', 'footL'))
    out, weapon = [], None
    for d in people:
        w = d['near_bones'] / d['near_bones'].sum(1, keepdims=True)
        places, main = d['near_places'] + w @ (common - d['joints']), w.argmax(1)
        tri = d['near_triangles']
        of = main[tri]
        mine = {}
        def spread(t, far):
            """Points all over triangles, no further apart than [far]"""
            p = places[t]
            n = np.clip(np.ceil(np.linalg.norm(p - np.roll(p, 1, 1), axis=2).max(1) / far).astype(int), 1, 60)
            rows = []
            for i, c in enumerate(n):
                u, v = np.meshgrid(np.arange(c + 1), np.arange(c + 1))
                keep = u + v <= c
                u, v = u[keep] / c, v[keep] / c
                rows.append(p[i][0] * (1 - u - v)[:, None] + p[i][1] * u[:, None] + p[i][2] * v[:, None])
            return np.concatenate(rows)
        for bone, (a, b) in ends.items():
            t = tri[(of == names.index(bone)).all(1)]
            if not len(t): continue
            points = spread(t, 0.010)
            if bone == 'torso':  # and the shoulders, which hardly move however the arm is turned
                for arm in ('armR', 'armL'):
                    cap = spread(tri[(of == names.index(arm)).all(1)], 0.010)
                    points = np.concatenate((points, cap[np.linalg.norm(cap - common[names.index(arm)], axis=1) < 0.105]))
            start = common[names.index(a)]
            mine[bone] = Solid(points, start, common[names.index(b)] if b else start + np.array((0, 0, 0.2)))
        out.append(mine)
        if weapon is None:
            p = spread(tri[(of == names.index(WEAPON)).all(1)], 0.030)
            _, one = np.unique(np.round(p / 0.022).astype(int), axis=0, return_index=True)
            weapon = p[one]
    return out, weapon


POLES = {'R': (-0.55, -0.45, -0.35), 'L': (0.55, -0.45, -0.25)}


class Pose:
    """
    [feet]: {side: (aside, ahead, out, lift, pitch)}. [parts]: {bone of the weapon: (shift in the weapon's frame, turn in degrees around its x, y, z)}, or for those that are apart from it
    (where its origin is, which way its z points). Everything is mixed number by number.
    """
    def __init__(self, hips=(0, 0, 0), trunk=(0, 0, 0), look=(0, 0, 0), sink=0.03, aside=0.0, ahead=0.0, R=(0.10, 0.0, 14, 0, 0), L=(0.10, 0.0, 14, 0, 0), at=(0, 1, 0.3), way=(0, 1, 0), top=(0, 0, 1), right=None, left=None, parts=None):
        self.hips, self.trunk, self.look, self.sink, self.aside, self.ahead = hips, trunk, look, sink, aside, ahead
        self.R, self.L, self.at, self.way, self.top, self.right, self.left, self.parts = R, L, at, way, top, right, left, parts or {}

    def but(self, **changes):
        out = Pose.__new__(Pose)
        out.__dict__.update(self.__dict__)
        for k, v in changes.items():
            assert k in self.__dict__, k
            setattr(out, k, v)
        return out

    def plus(self, **more):
        """The same, with numbers added to numbers"""
        def add(a, b): return tuple(x + y for x, y in zip(a, b)) if isinstance(a, tuple) else a + b
        return self.but(**{k: add(getattr(self, k), v) for k, v in more.items()})

    NUMBERS = ('hips', 'trunk', 'look', 'sink', 'aside', 'ahead', 'R', 'L', 'at', 'way', 'top')


class Drill:
    """Sets the controls of the armature from poses"""
    def __init__(self, poser, drop, parts=(), apart=(), usual=None):
        """[parts]: bones that move on the weapon, [apart]: those that are held on their own. [usual]: where they are if a pose says nothing"""
        self.p, self.drop, self.parts, self.apart, self.usual = poser, drop, [*parts, *apart], set(apart), usual or {}
        rig = self.rig = poser.rig
        full = next((o for o in bpy.data.objects if o.type == 'ARMATURE' and o is not rig), None)
        if full:
            for s in 'RL': rig['middle ' + s] = list(held(full, s)[0] - human.at(full, 'wrist.' + s))
            for o in list(bpy.data.objects):  # or all of it would be worked out anew thousands of times
                if o.type == 'MESH': bpy.data.objects.remove(o)
        self.middle = {s: Vector(rig['middle ' + s]) for s in 'RL'}
        data = rig.data.bones
        self.upper = {s: (data['fore' + s].head_local - data['arm' + s].head_local) for s in 'RL'}
        self.lower = {s: (data['hand' + s].head_local - data['fore' + s].head_local) for s in 'RL'}
        self.turn, self.first = {}, {}
        self.worst = {}
        self.people, self.heads = (0,), []
        self.fists = False  # whether what is held is moved so that the hands on it stay out of the trunk, too; not for guns, which are held against it
        self.solid = solids(UNIT) if UNIT else None

    def reset(self): self.turn, self.first = {}, {}

    def _bodies(self, bones):
        """[(Solid, its turn, its place)] of those who show the clip in hand, as they stand now"""
        import numpy as np
        if not self.solid: return []
        out = []
        for bone in bones:
            b = self.rig.pose.bones[bone]
            t = np.array(b.matrix @ b.bone.matrix_local.inverted())
            out += [(self.solid[0][k][bone], t[:3, :3], t[:3, 3]) for k in self.people if bone in self.solid[0][k]]
        return out

    def _in_head(self, elbow, wrist, thick=0.040):
        """How deep a forearm, which is [thick], is in anybody's head with its hat or hood, or in a thigh"""
        import numpy as np
        if not self.heads: return 0.0
        points = np.array([elbow.lerp(wrist, x)[:] for x in (0.25, 0.5, 0.75, 1.0)])
        return max(float(np.linalg.norm(s.out((points - at) @ turn, over=False, margin=thick), axis=1).max()) for s, turn, at in self.heads)

    def _off_body(self, point, fist=0.045):
        """A hand that holds nothing lies on clothes and hats, not in them"""
        import numpy as np
        for _ in range(8):
            worst, way = 0.002, None
            for s, turn, at in self._bodies(('head', 'torso', 'hips', 'legR', 'legL')):
                w = s.out((np.array([point[:]]) - at) @ turn, over=False, margin=fist)[0]
                deep = float(np.linalg.norm(w))
                if worst < deep: worst, way = deep, turn @ w if deep < 0.15 else turn @ np.array((0, -0.06, 0))  # from the middle of him out to the front
            if way is None: break
            point = point + Vector(way)
        return point

    def _hand_turn(self, side, shaft, knuckles):
        s0, k0 = self.p.grips[side]
        k = (knuckles - shaft * knuckles.dot(shaft)).normalized()
        return Matrix((shaft, k, shaft.cross(k))).transposed() @ Matrix((s0, k0, s0.cross(k0)))

    def _forearm(self, side, wrist, pole):
        """(how the forearm is turned against its rest, by how much the arm is too short)"""
        bone = self.rig.pose.bones['arm' + side]
        shoulder = bone.parent.matrix @ bone.parent.bone.matrix_local.inverted() @ bone.bone.head_local
        u, l = self.upper[side], self.lower[side]
        way = wrist - shoulder
        far = way.length
        short = max(0.0, far - (u.length + l.length) * 0.985)
        far = min(far, (u.length + l.length) * 0.985)
        d = way.normalized()
        x = (u.length ** 2 - l.length ** 2 + far ** 2) / (2 * far)
        out = pole - shoulder
        out = (out - d * out.dot(d)).normalized()
        elbow = self.elbow_at = shoulder + d * x + out * math.sqrt(max(0.0, u.length ** 2 - x * x))
        fore = (shoulder + d * far - elbow).normalized()
        def axes(f, plane):
            n = (plane - f * plane.dot(f)).normalized()
            return Matrix((f, n, f.cross(n))).transposed()
        before = axes(l.normalized(), u.normalized())
        after = axes(fore, (elbow - shoulder).normalized())
        return after @ before.transposed(), short

    def hand(self, side, point, shaft, pole, knuckles=None):
        """The middle of the fist at [point], what it holds along [shaft]. The elbow is near [pole], as far from it as the wrist needs; the fist turns around the shaft to where its wrist bends least."""
        shaft = shaft.normalized()
        bone = self.rig.pose.bones['arm' + side]
        shoulder = bone.parent.matrix @ bone.parent.bone.matrix_local.inverted() @ bone.bone.head_local
        axis = (point - shoulder).normalized()
        base = Vector((0, -1, 0.2))  # angles are counted from something that does not jump
        base = (base - shaft * base.dot(shaft)).normalized()
        other = shaft.cross(base)
        def solved(roll, swivel):
            k = knuckles if knuckles is not None else base * math.cos(math.radians(roll)) + other * math.sin(math.radians(roll))
            turn = self._hand_turn(side, shaft, k)
            wrist = point - turn @ self.middle[side]
            at = shoulder + Matrix.Rotation(math.radians(swivel), 3, axis) @ (point + pole - shoulder)
            fore, short = self._forearm(side, wrist, at)
            bent, aside, turned = self.p.wrists[side].apart(fore.inverted() @ turn)
            cost = short * 400 + 0.10 * abs(swivel) + 0.004 * max(0, abs(swivel) - 30) ** 2 + 6000 * self._in_head(self.elbow_at, wrist)
            for x, (low, high), w in ((bent, rigging.BENT, 1.0), (aside, rigging.ASIDE, 1.6), (turned, rigging.TURNED, 0.8)):
                cost += 6 * max(0.0, x - high * 0.9, low * 0.9 - x) + w * abs(x - (low + high) / 2 * 0.4) * 0.25
            return cost, turn, wrist, at
        before = self.turn.get(side)
        if before is None: tried = [(r, w) for w in range(-100, 101, 20) for r in range(0, 360, 15)]
        else: tried = [(before[0] + r, before[1] + w) for w in (-8, 0, 8) for r in (-16, -8, 0, 8, 16)]
        found = []
        for r, w in tried:
            cost, turn, wrist, at = solved(r, w)
            if before is not None: cost += 0.20 * (abs(r - before[0]) + abs(w - before[1])) + 0.03 * (abs(r - self.first[side][0]) + abs(w - self.first[side][1]))
            found.append((cost, r, w, turn, wrist, at))
        cost, r, w, turn, wrist, pole_at = min(found, key=lambda f: f[0])
        self.turn[side] = r, w
        if before is None: self.first[side] = r, w
        control = self.p.p['hand.ik.' + side]
        rest = self.rig.data.bones['hand.ik.' + side].matrix_local
        fore_rest = self.rig.data.bones['fore' + side].matrix_local
        for round_ in range(3):
            control.matrix_basis = rest.inverted() @ Matrix.Translation(wrist) @ (turn @ rest.to_3x3()).to_4x4()
            self.p._pole('elbow.' + side, pole_at)
            bpy.context.view_layer.update()
            fore = self.p._whole('fore' + side)
            kept, short = self.p.wrists[side].possible(fore.inverted() @ self._hand_turn_of(turn))
            now = fore @ kept
            there = self.rig.pose.bones['hand' + side].matrix.translation
            miss = (there + now @ self.middle[side] - point).length
            turn_ = now
            if round_ == 2 or short < 0.5 and miss < 0.004: break
            turn, wrist = turn_, point - turn_ @ self.middle[side]
        control.matrix_basis = rest.inverted() @ Matrix.Translation(wrist) @ (turn_ @ rest.to_3x3()).to_4x4()
        return short, miss

    @staticmethod
    def _hand_turn_of(turn): return turn

    def shown(self, a, b, k, name=''):
        """Pose [a] to [b], [k] of the way; both the same for one alone"""
        p = self.p
        p.reset()
        mixed = a if b is None else k
        pose = mixed
        pose['loose'] = {'R': pose.get('loose R', False), 'L': pose.get('loose L', False)}
        p.body(hips=pose['hips'], trunk=pose['trunk'], look=pose['look'], sink=pose['sink'], aside=pose['aside'], ahead=pose['ahead'])
        for s in 'RL':
            x, ahead, out, lift, pitch = pose[s]
            p.foot(s, x, ahead, out=out, lift=lift, pitch=pitch)
        bpy.context.view_layer.update()
        m = frame(pose['at'], pose['way'], pose['top'])
        self._put(WEAPON, m @ resting(self.drop).inverted())
        places = {WEAPON: m}
        own = resting(self.drop)
        for name_ in self.parts:
            shift, turn = pose['parts'][name_]
            if name_ in self.apart:
                places[name_] = frame(shift, turn, (0, 0.05, 1))
                self._put(name_, places[name_] @ own.inverted())
                continue
            if shift[2] < -50:
                self._put(name_, Matrix.Translation(Vector((0, -3.0, -9.0))))
                continue
            at = self.rig.data.bones[name_].head_local
            local = own @ Matrix.Translation(Vector(shift)) @ own.inverted()
            axes = own.to_3x3().to_4x4()
            around = Matrix.Translation(at) @ axes @ Matrix.Rotation(math.radians(turn[2]), 4, 'Z') @ Matrix.Rotation(math.radians(turn[1]), 4, 'Y') @ Matrix.Rotation(math.radians(turn[0]), 4, 'X') @ axes.inverted() @ Matrix.Translation(-at)
            self._put(name_, m @ own.inverted() @ local @ around)
            places[name_] = m
        self.heads = self._bodies(('head', 'legR', 'legL'))
        for s in 'RL':
            point, shaft, pole, knuckles = pose['hand ' + s](places)
            if pose['loose'][s]:  # nothing it has to touch: no further than the arm reaches
                point = self._off_body(point)
                bone = self.rig.pose.bones['arm' + s]
                shoulder = bone.parent.matrix @ bone.parent.bone.matrix_local.inverted() @ bone.bone.head_local
                most = (self.upper[s].length + self.lower[s].length) * 0.93
                if (point - shoulder).length > most: point = shoulder + (point - shoulder).normalized() * most
            elif pose.get('slide ' + s, 0):
                shoulder, most = self._shoulder(s), self._reach(s) - 0.02
                d = point - shoulder
                if d.length > most:  # towards the place on the shaft that is nearest to the shoulder
                    near = -d.dot(shaft)
                    inside = math.sqrt(max(0.0, most ** 2 - (d + shaft * near).length_squared))
                    go = near - math.copysign(min(abs(near), inside), near)
                    point = point + shaft * math.copysign(min(abs(go), pose['slide ' + s]), go)
            self.touching = not pose['loose'][s]
            short, miss = self.hand(s, point, shaft, pole, knuckles)
            if self.touching and (miss > 0.02 or short > 20):
                old = self.worst.get((name, s), (0, 0))
                self.worst[name, s] = max(old[0], miss), max(old[1], short)

    def _body(self, pose):
        self.p.reset()
        self.p.body(hips=pose['hips'], trunk=pose['trunk'], look=pose['look'], sink=pose['sink'], aside=pose['aside'], ahead=pose['ahead'])
        for s in 'RL':
            x, ahead, out, lift, pitch = pose[s]
            self.p.foot(s, x, ahead, out=out, lift=lift, pitch=pitch)
        bpy.context.view_layer.update()

    def _shoulder(self, side):
        bone = self.rig.pose.bones['arm' + side]
        return bone.parent.matrix @ bone.parent.bone.matrix_local.inverted() @ bone.bone.head_local

    def _reach(self, side): return (self.upper[side].length + self.lower[side].length) * 0.975 + 0.015

    def clear(self, pose, people, grips=()):
        """By how much the weapon has to be shifted, so that it lies on body and clothes instead of in them. [grips]: (side, where on the weapon): those hands must still reach it"""
        import numpy as np
        self._body(pose)
        bodies, weapon = self.solid
        m = np.array(frame(pose['at'], pose['way'], pose['top']) @ resting(self.drop).inverted())
        points = weapon @ m[:3, :3].T + m[:3, 3]
        moved = np.zeros(3)
        planted = points[:, 2].min() < 0.06
        turns = {}
        for bone in bodies[0]:
            b = self.rig.pose.bones[bone]
            turns[bone] = np.array(b.matrix @ b.bone.matrix_local.inverted())
        m_ = frame(pose['at'], pose['way'], pose['top'])
        arms = [(np.array(self._shoulder(s)), self._reach(s), np.array(m_ @ Vector(p))) for s, p in grips]
        for turn in range(44):
            for shoulder, most, p in arms if turn < 26 else ():
                d = p + moved - shoulder
                far = np.linalg.norm(d)
                if far > most:
                    pull = -d * (1 - most / far) * 0.7
                    if planted: pull[2] = 0
                    moved += pull
            worst, way = 0.002, None
            for k in people:
                for bone, solid in bodies[k].items():
                    t = turns[bone]
                    ways = solid.out((points + moved - t[:3, 3]) @ t[:3, :3], over=not planted and bone == 'torso')
                    deep = np.linalg.norm(ways, axis=1)
                    i = deep.argmax()
                    if deep[i] > worst:
                        worst, way = deep[i], t[:3, :3] @ ways[i]
                        if worst > 0.18 and bone in ('hips', 'torso'):  # near the middle the shortest way out may be through his back: step by step to the front instead
                            way = t[:3, :3] @ np.array((0.25 * np.sign((points + moved)[:, 0].mean() - t[0, 3]), -1, 0)) * 0.05
            if self.fists and arms:
                fists = np.array([p for _, _, p in arms]) + moved
                for k in people:
                    for bone in ('hips', 'torso'):
                        t = turns[bone]
                        ways = bodies[k][bone].out((fists - t[:3, 3]) @ t[:3, :3], over=False, margin=0.040)
                        deep = np.linalg.norm(ways, axis=1)
                        i = deep.argmax()
                        if deep[i] > worst: worst, way = deep[i], t[:3, :3] @ ways[i]
            if way is None:
                if all(np.linalg.norm(p + moved - a) <= most * 1.004 for a, most, p in arms): break
                continue
            if planted: way[2] = 0
            moved += way * 1.02
        return moved

    def _put(self, bone, whole):
        """[whole]: how the scene at rest is moved"""
        self.rig.pose.bones[bone].matrix = whole @ self.rig.data.bones[bone].matrix_local
        bpy.context.view_layer.update()

    def _at(self, which, side):
        """Function of the weapon's matrix → (point, shaft, pole, knuckles) for a hand of a pose"""
        hand = which or Free((-0.30 if side == 'R' else 0.30, 0.86, 0.06))
        pole = spot(*(hand.pole or POLES[side]))
        if isinstance(hand, Free): return lambda m: (spot(*hand.at), spot(*hand.shaft).normalized(), pole, spot(*hand.knuckles) if hand.knuckles else None)
        def on(places):
            m = places[hand.of]
            axes = m.to_3x3()
            way = axes @ Vector(hand.way) if hand.way else axes.col[2] * (-1 if hand.flip else 1)
            return m @ Vector((*hand.off, hand.along)), way.normalized(), pole, None
        return on

    def action(self, name, seconds, keys, cyclic=True, fps=30, step=2, late=None):
        """One clip from (second, Pose). [late]: {what: seconds} that trail behind the rest, such as the head"""
        self.people = {'2': (1,), '3': (2,)}.get(name[-1], (0,)) if name.startswith(('idle', 'walk')) else (0, 1, 2)
        rig = self.rig
        late = late or {}
        rig.animation_data_create()
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        rig.animation_data.action = act
        self.reset()
        times = [t for t, _ in keys]
        last = round(seconds * fps)
        turns = {}
        frames = [*range(0, last, step), last]
        shifts = self._shifts(name, seconds, keys, cyclic, fps, frames, late) if self.solid else None
        for f in frames:
            t = f / fps
            pose = {}
            for what in Pose.NUMBERS:
                x = t - late.get(what, 0)
                if cyclic: x %= seconds
                elif x < 0: x = 0
                if f == last and cyclic: x = (0 - late.get(what, 0)) % seconds
                values = [getattr(p, what) for _, p in keys]
                if isinstance(values[0], (tuple, list)): pose[what] = tuple(curve(times, [v[i] for v in values], x) for i in range(len(values[0])))
                else: pose[what] = curve(times, values, x)
            pose['parts'] = {}
            for part in self.parts:
                still = self.usual.get(part, ((0, 0, 0), (0, 0, 0)))
                values = [(*p.parts.get(part, still)[0], *p.parts.get(part, still)[1]) for _, p in keys]
                row = tuple(curve(times, [v[i] for v in values], t) for i in range(6))
                if any(v[2] < -50 for v in values) and part not in self.apart: row = values[max(i for i, x in enumerate(times) if x <= t + 1e-6)]  # what goes out of sight is not seen going
                pose['parts'][part] = row[:3], row[3:]
            i = max(j for j in range(len(times) - 1) if times[j] <= t + 1e-9) if t < times[-1] else len(times) - 2
            k = (t - times[i]) / (times[i + 1] - times[i])
            k = k * k * (3 - 2 * k)
            for s, which in (('R', 'right'), ('L', 'left')):
                one, two = (self._at(getattr(keys[j][1], which), s) for j in (i, i + 1))
                def hand(m, one=one, two=two, k=k):
                    a, b = one(m), two(m)
                    n = None if a[3] is None or b[3] is None else a[3].lerp(b[3], k)
                    return a[0].lerp(b[0], k), a[1].lerp(b[1], k).normalized() if a[1].dot(b[1]) > -0.95 else (a if k < 0.5 else b)[1], a[2].lerp(b[2], k), n
                pose['hand ' + s] = hand
                both = [getattr(keys[j][1], which) for j in (i, i + 1)]
                pose['slide ' + s] = min(h.slide for h in both) if all(isinstance(h, On) for h in both) else 0
                pose['loose ' + s] = not isinstance(getattr(keys[i][1], which), On) and not isinstance(getattr(keys[i + 1][1], which), On)
            if shifts is not None:
                by = shifts[frames.index(f)]
                for part in self.apart:  # a fork goes along if the gun lies in it, its spike stays where it is
                    top, way = pose['parts'][part]
                    d = [a - b for a, b in zip(top, pose['at'])]
                    w = [a / math.sqrt(sum(x * x for x in pose['way'])) for a in pose['way']]
                    along = sum(a * b for a, b in zip(d, w))
                    if math.sqrt(max(0.0, sum(x * x for x in d) - along * along)) < 0.08:
                        n = math.sqrt(sum(x * x for x in way))
                        new = tuple(a + b for a, b in zip(top, by))
                        pose['parts'][part] = new, tuple(a - (t - 1.27 * x / n) for a, t, x in zip(new, top, way))
                pose['at'] = tuple(a + b for a, b in zip(pose['at'], by))
            if f == last and cyclic: self.turn = dict(self.first)
            self.shown(pose, None, 0, name)
            for b in rig.pose.bones:
                q = b.rotation_quaternion
                if b.name in turns and turns[b.name].dot(q) < 0: b.rotation_quaternion = -q
                turns[b.name] = b.rotation_quaternion.copy()
            for c in (*self.p.CONTROLS, WEAPON, *self.parts):
                rig.pose.bones[c].keyframe_insert('location', frame=f)
                rig.pose.bones[c].keyframe_insert('rotation_quaternion', frame=f)
        for c in rigging.curves(act):
            for k in c.keyframe_points: k.interpolation = 'LINEAR'
            if cyclic: c.modifiers.new('CYCLES')
            c.update()
        act['seconds'] = seconds
        rigging._key_ride(rig, act, last)
        for (n, s), (miss, short) in self.worst.items():
            if n == name: print(f'{name}: {s} hand misses by {miss * 100:.0f} cm, its wrist falls {short:.0f} degrees short')
        return act


    def _shifts(self, name, seconds, keys, cyclic, fps, frames, late):
        """For each frame, how the weapon is moved out of bodies (aside, up, ahead), without jerks"""
        import numpy as np
        people = {'2': (1,), '3': (2,)}.get(name[-1], (0,)) if name.startswith(('idle', 'walk')) else (0, 1, 2)
        times, out = [t for t, _ in keys], []
        def needed(f, by=(0, 0, 0)):
            pose = {}
            for what in Pose.NUMBERS:
                x = f / fps - late.get(what, 0)
                if cyclic: x %= seconds
                elif x < 0: x = 0
                values = [getattr(p, what) for _, p in keys]
                if isinstance(values[0], (tuple, list)): pose[what] = tuple(curve(times, [v[i] for v in values], x) for i in range(len(values[0])))
                else: pose[what] = curve(times, values, x)
            x = f / fps
            i = max(j for j in range(len(times) - 1) if times[j] <= x + 1e-9) if x < times[-1] else len(times) - 2
            k = (x - times[i]) / (times[i + 1] - times[i])
            k = k * k * (3 - 2 * k)
            grips = []
            for s, which in (('R', 'right'), ('L', 'left')):
                one, two = (getattr(keys[j][1], which) for j in (i, i + 1))
                if isinstance(one, On) and isinstance(two, On) and one.of == two.of == WEAPON:
                    grips.append((s, tuple(a + (b - a) * k for a, b in zip((*one.off, one.along), (*two.off, two.along)))))
            pose['at'] = tuple(a + b for a, b in zip(pose['at'], by))
            d = self.clear(pose, people, grips)
            return d[0], d[2], -d[1]
        out = np.array([needed(f) for f in frames])
        n = len(out)
        def near(i): return i % (n - 1) if cyclic else min(n - 1, max(0, i))
        # What one frame needs its neighbours have in part already
        wide = np.array([[max((out[near(i + d)][a] * k for d, k in ((0, 1), (-1, 0.8), (1, 0.8), (-2, 0.45), (2, 0.45), (-3, 0.15), (3, 0.15))), key=abs) for a in range(3)] for i in range(n)])
        if np.abs(out).max() > 0.004: wide = wide + np.array([needed(f, w) for f, w in zip(frames, wide)])
        if np.abs(out).max() > 0.004: print(f'{name}: weapon moved out of bodies by up to {np.linalg.norm(out, axis=1).max() * 100:.0f} cm')
        return wide


# --- Ways of going that all share

def to_the_eye(pose, plain, aim):
    """[pose] is [plain] with something added, such as breath or a kick: the same added to [aim] = (at, look, trunk), which aims.py found"""
    if not aim: return pose
    return pose.but(**{what: tuple(a + p - q for a, p, q in zip(new, getattr(pose, what), getattr(plain, what))) for what, new in zip(('at', 'look', 'trunk'), aim)})


def stride(t, pose, step=0.50, lift=0.11, sink=0.045, sway=4.0, bob=0.016, lean=3.0, width=0.085, hold=1.0):
    """One moment of a march on the spot: at 0 the right foot comes down ahead, at 0.5 the left. In the game feet are placed anew (Gaits.kt); trunk, arms and weapon are taken from here."""
    a = 2 * math.pi * t
    c = math.cos(a)
    feet = {}
    for side, at in (('R', t % 1), ('L', (t + 0.5) % 1)):
        if at < 0.60: feet[side] = (width, step * (0.5 - at / 0.60), 9, max(0, at - 0.38) * 0.35, -8 * max(0, 1 - at / 0.10) + max(0, at - 0.38) * 150)
        else:
            k = (at - 0.60) / 0.40
            feet[side] = (width, step * (-0.5 + (1 - math.cos(k * math.pi)) / 2), 9, 0.077 * (1 - k) ** 2 + lift * math.sin(math.pi * k), 33 * (1 - k) ** 2 - 8 * k ** 3)
    h, tr, lo = pose.hips, pose.trunk, pose.look
    return pose.but(hips=(h[0] + 1, h[1] + sway * c, h[2] + 1.5 * math.sin(a)), trunk=(tr[0] + lean, tr[1] - 1.6 * sway * c * hold, tr[2] - 2.0 * math.sin(a)), look=(lo[0] - lean * 0.6, lo[1] + 0.6 * sway * c, lo[2]),
                    sink=sink + bob * math.cos(2 * a), aside=-0.012 * math.sin(a), **feet)


def going(pose, seconds=1.04, moments=12, moved=None, **how):
    """Keys of a walk from a way of carrying. [moved](t, pose): what else changes on the way: the free arm, the weapon's nodding"""
    keys = []
    for i in range(moments + 1):
        t = i / moments
        p = stride(t % 1, pose, **how)
        keys.append((seconds * t, moved(t % 1, p) if moved else p))
    return seconds, keys


def going_fast(pose, seconds=0.74, moments=12, moved=None, lean=14.0, **how):
    """A run: lower, longer steps, the trunk works more"""
    return going(pose, seconds, moments, moved, **{**dict(step=0.62, lift=0.20, sink=0.075, sway=7.0, bob=0.020, lean=lean), **how})


def struck(ready, seconds=0.5, **more):
    """Thrown back by a hit, and up again"""
    back = ready.plus(**{**dict(hips=(-10, -6, 4), trunk=(-16, -6, 7), look=(16, 4, -9), sink=0.012, aside=-0.035, ahead=-0.085, at=(-0.02, 0.07, -0.09), way=(0.0, 0.13, 0.0)), **more})
    return seconds, [(0.0, ready), (0.11, back), (0.21, back), (seconds, ready)]


def falling(ready, parts=None, end=((0.06, 0.040, 0.98), (0.24, 0.0, 0.97), (0.3, 1, 0)), reel=((0.02, 1.25, 0.42), (0.25, 0.35, 0.85)), knees=((0.26, 0.55, 0.72), (0.45, -0.05, 0.85))):
    """Hit, a step back that does not hold him, on his knees, over onto his side; what he held slips out of his hands and lies before him. For clips that do not go round"""
    how = dict(parts=parts) if parts else {}
    a = Pose(hips=(-10, -14, 3), trunk=(-15, -14, 8), look=(20, 18, -12), sink=0.10, aside=-0.02, ahead=-0.13, R=(0.150, -0.330, 40, 0, 0), L=(0.120, 0.130, 10, 0.02, -10), at=reel[0], way=reel[1], top=(0, 1, 0),
             right=Free((-0.380, 1.200, 0.140), (0.1, 0.5, 0.8)), left=ready.left, **how)
    b = Pose(hips=(16, 6, 4), trunk=(28, 6, 6), look=(20, 0, -8), sink=0.465, aside=-0.01, ahead=-0.140, R=(0.120, -0.440, 8, 0.055, 62), L=(0.120, -0.380, 10, 0.055, 60), at=knees[0], way=knees[1], top=(0, 1, 0),
             right=Free((-0.330, 0.560, 0.240), (0.1, 0.2, 1)), left=Free((0.340, 0.560, 0.260), (0, 0.3, 1)), **how)
    c = Pose(hips=(64, 22, -46), trunk=(8, 10, -14), look=(12, 14, -16), sink=0.800, aside=-0.10, ahead=0.07, R=(0.140, -0.560, 20, -0.010, 70), L=(-0.020, -0.480, 10, 0.015, 66), at=end[0], way=end[1], top=end[2],
             right=Free((-0.470, 0.090, 0.560), (0.3, 0.1, 1), pole=(-0.4, 0.5, 0.2)), left=Free((0.300, 0.200, 0.600), (0.2, 0.2, 1), pole=(0.5, 0.4, -0.2)), **how)
    return 1.2, [(0.0, ready), (0.16, a), (0.50, b), (0.62, b), (0.90, c), (1.02, c.plus(sink=0.012)), (1.2, c.plus(sink=0.012))]


def sitting(at, way, top, right, left, parts=None, breath=0.0, nod=0.0):
    how = dict(parts=parts) if parts else {}
    return Pose(hips=(-22, 6, 0), trunk=(34 - 3 * breath + 5 * nod, 4, 3), look=(8 + 16 * nod, -6, 4), sink=0.800, aside=0.0, ahead=-0.16, R=(0.170, 0.340, 14, 0, 0), L=(0.190, 0.250, 20, 0, 0), at=at, way=way, top=top, right=right, left=left, **how)


def rested(**how):
    k = lambda **a: sitting(**how, **a)
    return 7.0, [(0.0, k()), (1.5, k(breath=1)), (3.0, k(nod=0.7)), (4.2, k(nod=1, breath=0.6)), (5.0, k(nod=0.1)), (6.0, k(breath=1)), (7.0, k())]


def all_actions(drill, clips):
    """{name: (seconds, keys)} → actions, in the way units want them"""
    out = {}
    for name, (seconds, keys) in clips.items():
        slow = {'trunk': 0.04, 'look': -0.08} if name.startswith('idle') or name in ('guard', 'rest') else {}
        out[name] = drill.action(name, seconds, keys, cyclic=name != 'die', late=slow)
    return out
