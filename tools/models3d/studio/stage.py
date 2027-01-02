"""
Machine and crew on one stage. Everybody has an armature in one Blender scene; hands reach for places on the machine wherever it has moved, feet stay where they were put until they step.

A file of a machine has, besides what works.py needs:
    CREW            [Who] how many there are, and crew(k), which returns a wardrobe.Somebody
    MAN             units of the map for a metre of its people (soldiers on foot: 0.65)
    PICTURE         ((width, height) of the finished picture, [(x, y, side) for the machine and for each of the crew])
    clips(stage)    adds the clips: stage.clip(name, seconds, machine=function of time, men=[script of each], fps=15)

A script is a list of (second, Pose). In between everything goes over softly. Poses are written in the metres of a man, seen from where he stands:
    Pose(at=(x, y, heading), hips, trunk, look, sink, aside, ahead, feet=((x, ahead, out), (x, ahead, out)), R=hand, L=hand, even)   even: on his way, does not halt at this one
    hand: Free((x, up, ahead), pole, wrist) or At((x, up, ahead), shaft, knuckles, pole) in his own axes, or On('arm', place, shaft, knuckles, pole) in the metres and axes of the machine, from behind it: x left, y back, z up;
          or a function of the second that returns one of these, for hands that go along with something
"""
import importlib
import json
import math
import os
import sys
import types
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
import craft
import human
import works
import matter_more
import rig as rigging
import unit as people
from works import GAME, WORK

HERE = os.path.dirname(os.path.abspath(__file__))
MAN_BONES = ('hips', 'torso', 'head', *(b + s for s in 'RL' for b in ('arm', 'fore', 'hand', 'leg', 'shin', 'foot')))
PREFIX = ('', 'b_', 'c_', 'd_')
# What swings on soldiers goes with the body here: fifteen bones have to do for each
MERGE = {'skirtF': (('hips', 0.5), ('legR', 0.25), ('legL', 0.25)), 'skirtB': (('hips', 0.7), ('legR', 0.15), ('legL', 0.15)), 'skirtR': (('hips', 0.45), ('legR', 0.55)), 'skirtL': (('hips', 0.45), ('legL', 0.55)),
         'hair': (('head', 1.0),)}


# --- One of the crew, made as unit.py makes soldiers

def man(name, k):
    unit = importlib.import_module(name)
    who = types.ModuleType(name + '_crew')
    someone = []
    def build(k):
        p = unit.crew(k)
        p.finish()  # hair grows over and under what is worn
        someone.append(p)
        return p.body, p.rig, p.parts
    who.build = build
    who.pieces = lambda body, rig, parts, k: someone[0].pieces(getattr(unit, 'SKIN', 2600))
    from wardrobe import held
    who.held = held
    who.LARGER = getattr(unit, 'LARGER', {})
    sys.modules[who.__name__] = who
    people.FAR = getattr(unit, 'FAR_MAN', 720)
    people.person(who.__name__, k)


# --- Poses

def smooth(t): return t * t * (3 - 2 * t)


class At:
    """A hand in the axes of who it belongs to: x to the left, up, ahead"""
    def __init__(self, at, shaft=None, knuckles=None, pole=None): self.at, self.shaft, self.knuckles, self.pole = at, shaft, knuckles, pole

    def now(self, stage, man):
        s = -1 if man.side == 'R' else 1
        return (Vector(self.at), Vector(self.shaft or (0.1 * s, 0.2, 1)).normalized(), Vector(self.knuckles or (0.3 * s, 0.2, 1)).normalized(), Vector(self.pole or (0.5 * s, -0.35, -0.3)))


class On:
    """A hand on the machine: the place, in its metres, goes along with the bone. [pole]: of the man"""
    def __init__(self, bone, at, shaft=None, knuckles=None, pole=None, firm=False): self.bone, self.at, self.shaft, self.knuckles, self.pole, self.firm = bone, at, shaft, knuckles, pole, firm

    def now(self, stage, man):
        m = man.place_now.inverted() @ stage.whole(self.bone)
        def own(v): return Vector((v.x, v.z, -v.y))  # as At has it
        at = own(m @ Vector(self.at))
        s = -1 if man.side == 'R' else 1
        # Of the wrist: the shaft lies in the fist
        shaft = own((m.to_3x3() @ Vector(self.shaft or (1, 0, 0))).normalized())
        knuckles = own((m.to_3x3() @ Vector(self.knuckles or (0, 0, 1))).normalized())
        return (at + man.wrist_from_fist(shaft, knuckles), shaft, knuckles, Vector(self.pole or (0.5 * s, -0.35, -0.3)))


class Free:
    """A hand that holds nothing: [wrist] as anatomy has it, (bent, aside, turned) against the forearm"""
    def __init__(self, at, pole=None, wrist=(0, 0, 0)): self.at, self.pole, self.wrist = at, pole, wrist

    def now(self, stage, man):
        s = -1 if man.side == 'R' else 1
        pole = Vector(self.pole or (0.5 * s, -0.35, -0.3))
        man.hand(man.side, self.at, pole=tuple(pole), wrist=self.wrist)
        bpy.context.view_layer.update()
        rest = man.rig.data.bones['hand.ik.' + man.side].matrix_local.to_3x3()
        turn = (man.p['hand.ik.' + man.side].matrix.to_3x3() @ rest.inverted()).normalized()
        own = lambda v: Vector((v.x, v.z, -v.y))
        return Vector(self.at), own(turn @ man.grips[man.side][0]), own(turn @ man.grips[man.side][1]), pole


class Pose:
    """[up]: how much higher than his base he stands, as [at] in units of the map: on a platform"""
    USUAL = dict(at=(0, 0, 0), up=0.0, hips=(0, 0, 0), trunk=(0, 0, 0), look=(0, 0, 0), sink=0.02, aside=0.0, ahead=0.0, feet=((0.10, 0.02, 12), (0.10, -0.02, 12)), lift=(0.0, 0.0), pitch=(0.0, 0.0), R=None, L=None, even=False)

    def __init__(self, **given):
        for key, value in self.USUAL.items(): setattr(self, key, given.pop(key, value))
        assert not given, given

    def but(self, **given): return Pose(**{**{k: getattr(self, k) for k in self.USUAL}, **given})

    def place(self, k):
        x, y, turn = self.at
        return Matrix.Translation((x, y, self.up)) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Scale(k, 4)

    def prints(self, k):
        """Where the feet are on the stage: (place, direction in degrees)"""
        out = []
        for (x, ahead, turned), s in zip(self.feet, (-1, 1)): out.append((self.place(k) @ Vector((x * s, -ahead, 0)), self.at[2] + turned * s))
        return out


HANG = dict(R=Free((-0.290, 0.880, 0.050), (-0.35, 0.10, -0.60), (4, 8, 6)), L=Free((0.290, 0.880, 0.050), (0.35, 0.10, -0.60), (4, 8, 6)))


def where(script, t):
    """The pose of a script at that second, as far as place and heading go: for things that somebody carries"""
    i = max(0, min(len(script) - 2, sum(1 for s, _ in script if s <= t) - 1)) if len(script) > 1 else 0
    (t0, a), (t1, b) = script[i], script[min(i + 1, len(script) - 1)]
    u = 0.0 if t1 <= t0 else min(1.0, max(0.0, (t - t0) / (t1 - t0)))
    g = u if a.even and b.even else smooth(u)
    turn = (b.at[2] - a.at[2] + 180) % 360 - 180
    return Pose(at=(a.at[0] + (b.at[0] - a.at[0]) * g, a.at[1] + (b.at[1] - a.at[1]) * g, a.at[2] + turn * g), up=a.up + (b.up - a.up) * g)


class Man(rigging.Poser):
    def __init__(self, stage, k, rig, grips, scale):
        super().__init__(rig, grips)
        self.stage, self.k, self.scale = stage, k, scale
        self.home = bpy.data.objects.new(f'place {k}', None)
        bpy.context.scene.collection.objects.link(self.home)
        rig.parent = self.home
        self.place_now, self.side = Matrix.Identity(4), 'R'
        self.held = {}  # how each hand was turned a moment ago
        self.ride = getattr(stage.unit, 'RIDE', {}).get(k)  # (bone, place): stands in the machine and goes along with that
        # From the wrist to the middle of the fist, with the shaft and the knuckles as at rest
        self.fist = {}
        self.home.rotation_mode = 'XYZ'

    def base(self):
        """What he stands on: the stage, or a place in the machine"""
        if not self.ride: return Matrix.Identity(4)
        bone, at = self.ride
        m = self.stage.whole(bone)
        return Matrix.Translation(m @ Vector(at)) @ m.to_3x3().normalized().to_4x4()

    def measure_fists(self, full):
        from wardrobe import held
        for s in 'RL':
            middle, _, _ = held(full, s)
            self.fist[s] = middle - human.at(full, 'wrist.' + s)

    def hand(self, side, at, *rest, **more):
        """As everybody's, but what is farther than an arm is long is not reached for with a stiff arm: a bend of 15 degrees stays in the elbow, for which the hand gives way by half a centimetre"""
        bones = self.rig.data.bones
        long_ = sum((bones[b + side].head_local - bones[a + side].head_local).length for a, b in (('arm', 'fore'), ('fore', 'hand')))
        shoulder = self.p['arm' + side].matrix.translation
        way = rigging.spot(*at) - shoulder
        if way.length > 0.991 * long_:
            v = shoulder + way * (0.991 * long_ / way.length)
            at = (v.x, v.z, -v.y)
        super().hand(side, at, *rest, **more)

    def wrist_from_fist(self, shaft, knuckles):
        """In At's axes"""
        s0, k0 = self.grips[self.side]
        s, k = rigging.spot(*shaft).normalized(), rigging.spot(*knuckles)
        k = (k - s * k.dot(s)).normalized()
        turn = Matrix((s, k, s.cross(k))).transposed() @ Matrix((s0, k0, s0.cross(k0)))
        v = turn @ self.fist[self.side]
        return -Vector((v.x, v.z, -v.y))

    def easiest(self, side, shaft, knuckles, hold):
        """
        Whoever takes hold of a pole turns the hand around it until the wrist is at ease. As near as that allows to the way the script asks for, and to how he held it a moment before.
        Which end the thumb points to is changed only if there is no other way, and never for a hold that says so ([On.firm]).
        """
        fore = self._whole('fore' + side).inverted()
        s0, k0 = self.grips[side]
        back = Matrix((s0, k0, s0.cross(k0)))
        k = (knuckles - shaft * knuckles.dot(shaft)).normalized()
        other, best = shaft.cross(k), None
        last = self.held.get(side)
        for flip in ((1,) if hold.firm else (1, -1)):
            for i in range(24):
                a = math.radians(15 * i)
                way = k * math.cos(a) + other * math.sin(a)
                s, w = rigging.spot(*(shaft * flip)), rigging.spot(*way)
                turn = Matrix((s, w, s.cross(w))).transposed() @ back
                _, short = self.wrists[side].possible(fore @ turn)
                cost = short + 0.12 * math.degrees(min(a, 2 * math.pi - a)) + (22 if flip < 0 else 0)
                if last: cost += 0.25 * math.degrees(way.angle(last[1], 0)) + (18 if last[0].dot(shaft * flip) < 0 else 0)
                if best is None or cost < best[0]: best = (cost, shaft * flip, way)
        self.held[side] = best[1:]
        return best[1], best[2]

    def act(self, script, t):
        """Poses him as the script has it at that second"""
        i = max(0, min(len(script) - 2, sum(1 for s, _ in script if s <= t) - 1)) if len(script) > 1 else 0
        (t0, a), (t1, b) = script[i], script[min(i + 1, len(script) - 1)]
        u = 0.0 if t1 <= t0 else min(1.0, max(0.0, (t - t0) / (t1 - t0)))
        w = smooth(u)
        def mix(p, q): return tuple(x + (y - x) * w for x, y in zip(p, q))
        pa, pb = a.at, b.at
        turn = (pb[2] - pa[2] + 180) % 360 - 180
        # Whoever is walking goes on at one speed from step to step
        g = u if a.even and b.even else w
        here = Pose(at=(pa[0] + (pb[0] - pa[0]) * g, pa[1] + (pb[1] - pa[1]) * g, pa[2] + turn * g), up=a.up + (b.up - a.up) * w)
        base = self.base()
        self.place_now = base @ here.place(self.scale)
        self.home.matrix_world = self.place_now
        self.reset()
        moved = [(q - p).length / self.scale for (p, _), (q, _) in zip(a.prints(self.scale), b.prints(self.scale))]
        steps = max(moved) > 0.03
        bounce = 0.018 * math.sin(math.pi * 2 * u) ** 2 if steps else 0.0
        self.body(mix(a.hips, b.hips), mix(a.trunk, b.trunk), mix(a.look, b.look), a.sink + (b.sink - a.sink) * w + bounce, a.aside + (b.aside - a.aside) * w, a.ahead + (b.ahead - a.ahead) * w)
        back = self.place_now.inverted()
        for j, side in enumerate('RL'):
            (p, h0), (q, h1) = a.prints(self.scale)[j], b.prints(self.scale)[j]
            far = moved[j]
            # One foot after the other: the right one first, unless the left one has farther to go
            first = (moved[0] >= moved[1]) == (j == 0)
            v = smooth(min(1, u * 2) if first else max(0, u * 2 - 1)) if far > 0.03 else w
            at = back @ (base @ p.lerp(q, v))
            s = 1 if side == 'L' else -1
            heading = h0 + ((h1 - h0 + 180) % 360 - 180) * v - here.at[2]
            air = math.sin(math.pi * v)
            self.foot(side, at.x * s, -at.y, heading * s, a.lift[j] + (b.lift[j] - a.lift[j]) * w + (0.05 + 0.10 * min(1, far)) * air * (far > 0.03), a.pitch[j] + (b.pitch[j] - a.pitch[j]) * w + (22 * math.sin(math.pi * v * 1.6) if far > 0.15 and v < 0.62 else 0))
        bpy.context.view_layer.update()
        grips, self.misses = {}, {}  # hands that are on something, and how far each stays from it: the grip test
        for side in 'RL':
            self.side = side
            def held_by(p):
                hold = getattr(p, side) or HANG[side]
                return (hold(t) if callable(hold) else hold).now(self.stage, self)
            one = held_by(a)
            two = one if b is a or u <= 0 else held_by(b)
            at, shaft, knuckles, pole = (x.lerp(y, w) for x, y in zip(one, two))
            self.hand(side, at, tuple(shaft), tuple(knuckles), tuple(pole))
            held = [getattr(p, side) for p in (a, b)]
            held = [h(t) if callable(h) else h for h in held]
            if not all(isinstance(h, On) for h in held): continue
            # A wrist cannot always turn as far as the grip asks. Then the forearm gives way, not the grip: the fist stays where it holds.
            place = rigging.spot(*(at - self.wrist_from_fist(shaft, knuckles)))
            bpy.context.view_layer.update()
            shaft, knuckles = self.easiest(side, shaft.normalized(), knuckles, held[0])
            for _ in range(3):
                bpy.context.view_layer.update()
                v = place - self._whole('hand' + side) @ self.fist[side]
                self.hand(side, (v.x, v.z, -v.y), tuple(shaft), tuple(knuckles), tuple(pole))
            grips[side] = (place, held[0].bone)
        if grips:
            bpy.context.view_layer.update()
            for side, (place, bone) in grips.items():
                fist = self.p['hand' + side].matrix.translation + self._whole('hand' + side) @ self.fist[side]
                self.misses[side] = ((fist - place).length, bone)

    def whole(self):
        """{bone: (turn, place of its joint)} on the stage"""
        out = {}
        turns = {b: self._whole(b) for b in MAN_BONES}
        for s, w in self.wrists.items():
            turns['hand' + s] = turns['fore' + s] @ w.possible(turns['fore' + s].inverted() @ turns['hand' + s])[0]
            twist = w.apart(turns['fore' + s].inverted() @ turns['hand' + s])[2]
            turns['fore' + s] = turns['fore' + s] @ Matrix.Rotation(math.radians(twist * rigging.FOREARM), 3, w.along)
        m = self.place_now.to_3x3().normalized()
        for b in MAN_BONES: out[b] = (m @ turns[b], self.place_now @ self.p[b].matrix.translation)
        return out

    def key(self, frame):
        super().key(frame)
        self.home.keyframe_insert('location', frame=frame)
        self.home.keyframe_insert('rotation_euler', frame=frame)
        self.home.keyframe_insert('scale', frame=frame)


class Stage:
    """The scene with all armatures. Of the machine: turn(), shift() in clips."""
    def __init__(self, unit, name):
        self.unit, self.name, self.clips, self.men = unit, name, {}, []
        self.only, self.lengths = None, {}  # names of the clips that are wanted; how long all of them are
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.k = unit.SCALE / GAME
        self.ahead = Vector((0, -getattr(unit, 'AHEAD', 0.0) * self.k, 0))  # so that a machine modelled around its axle stands in the middle of its tile
        self.rig = self._machine()
        self.p = self.rig.pose.bones
        for k in range(getattr(unit, 'CREW', 0)):
            d = np.load(f'{WORK}/{name}_crew{k}.npz')
            before = set(bpy.data.objects)
            with bpy.data.libraries.load(f'{WORK}/{name}_crew{k}.blend') as (source, into): into.objects = [n for n in source.objects if n == 'man skeleton']
            full = next(o for o in bpy.data.objects if o not in before)
            bpy.context.scene.collection.objects.link(full)
            bpy.context.view_layer.update()
            rig = rigging.build(full, f'crew {k}')
            grips = {s: tuple(Vector(v) for v in d['grips'][i]) for i, s in enumerate('RL')}
            someone = Man(self, k, rig, grips, unit.MAN / GAME)
            someone.measure_fists(full)
            someone.rest = {b: rig.data.bones[b].head_local.copy() for b in MAN_BONES}
            bpy.data.objects.remove(full)
            self.men.append(someone)

    def _machine(self):
        data = bpy.data.armatures.new('machine')
        rig = bpy.data.objects.new('machine', data)
        bpy.context.scene.collection.objects.link(rig)
        rig.scale = (self.k,) * 3
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.mode_set(mode='EDIT')
        for b, (parent, at) in self.unit.BONES.items():
            e = data.edit_bones.new(b)
            e.head, e.tail = at, Vector(at) + Vector((0, 0, 0.3))
            if parent: e.parent = data.edit_bones[parent]
        bpy.ops.object.mode_set(mode='OBJECT')
        for b in rig.pose.bones: b.rotation_mode = 'QUATERNION'
        return rig

    # What clips do with the machine

    def reset(self):
        for b in self.p: b.matrix_basis = Matrix.Identity(4)

    def turn(self, bone, x=0.0, y=0.0, z=0.0):
        """Degrees around the axes of the scene, as it lies at rest: x above 0 tips it forward: its nose, at -y, goes down and its tail up"""
        rest = self.rig.data.bones[bone].matrix_local.to_3x3()
        r = Matrix.Rotation(math.radians(z), 3, 'Z') @ Matrix.Rotation(math.radians(y), 3, 'Y') @ Matrix.Rotation(math.radians(x), 3, 'X')
        self.p[bone].rotation_quaternion = (rest.inverted() @ r @ rest).to_quaternion()

    def shift(self, bone, x=0.0, y=0.0, z=0.0):
        """Metres of the machine, in the axes of its parent"""
        self.p[bone].location = self.rig.data.bones[bone].matrix_local.to_3x3().inverted() @ Vector((x, y, z))

    def carry(self, bone, foot, to, way, rest=(0, 0, 1)):
        """Something that is carried about, on a bone without a parent: its [foot] at rest goes [to] a place in the metres of the machine, what was [rest] up points along [way]"""
        b = self.rig.data.bones[bone]
        own = b.matrix_local.to_3x3()
        turn = Vector(rest).rotation_difference(Vector(way).normalized()).to_matrix()
        head = Vector(self.unit.BONES[bone][1])
        self.p[bone].rotation_quaternion = (own.inverted() @ turn @ own).to_quaternion()
        self.p[bone].location = own.inverted() @ (Vector(to) + turn @ (head - Vector(foot)) - head)

    def lay(self, bone, to, turn=None):
        """A bone without a parent: its joint [to] a place in the metres of the machine, turned by a matrix in the axes of the scene"""
        own = self.rig.data.bones[bone].matrix_local.to_3x3()
        self.p[bone].rotation_quaternion = (own.inverted() @ (turn or Matrix.Identity(3)) @ own).to_quaternion()
        self.p[bone].location = own.inverted() @ (Vector(to) - Vector(self.unit.BONES[bone][1]))

    def put(self, bone, to, turn=None):
        """The same for a bone that has a parent, whatever that does at the moment"""
        bpy.context.view_layer.update()
        own = self.rig.data.bones[bone].matrix_local.to_3x3()
        self.p[bone].matrix = Matrix.Translation(to) @ ((turn or Matrix.Identity(3)) @ own).to_4x4()

    def whole(self, bone):
        """From the machine at rest, in its metres, to where that is on the stage now"""
        return self.rig.matrix_world @ self.p[bone].matrix @ self.rig.data.bones[bone].matrix_local.inverted()

    def place(self, bone, at): return self.whole(bone) @ Vector(at)

    def clip(self, name, seconds, machine=None, men=(), fps=15, cyclic=True):
        """[machine]: function of the stage and the second. [men]: a script for each"""
        self.lengths[name] = seconds
        if self.only is not None and name not in self.only: return
        scene = bpy.context.scene
        scene.render.fps = 30
        things = [self.rig, *(o for m in self.men for o in (m.rig, m.home))]
        for o in things:
            o.animation_data_create()
            act = bpy.data.actions.new(f'{name} {o.name}')
            act.use_fake_user = True
            o.animation_data.action = act
        for m in self.men: m.held = {}
        samples, count = [], max(1, round(seconds * fps))
        short, missed, holds = {}, {}, {}
        for i in range(count + 1):
            t = seconds * i / count
            self.reset()
            # What goes around ends where it began, but for the march: how far its wheels and tracks have come at the end is the way the game covers with one round of it
            if machine: machine(self, 0.0 if cyclic and i == count and name != 'walk' else t)
            bpy.context.view_layer.update()
            row = {b: (self.whole(b).to_3x3().normalized(), self.place(b, self.unit.BONES[b][1])) for b in self.unit.BONES}
            frame = t * 30
            for b in self.p:
                b.keyframe_insert('location', frame=frame)
                b.keyframe_insert('rotation_quaternion', frame=frame)
            for m, script in zip(self.men, men):
                m.short = {}
                m.act(script, t)
                for side, degrees in m.short.items():
                    if degrees > 15: short[m.k, side] = max(short.get((m.k, side), (0, 0)), (round(degrees), round(t, 2)))
                for side, (far, what) in m.misses.items():
                    holds.setdefault((m.k, side), []).append(round(t, 3))
                    if far > missed.get((m.k, side), (0,))[0]: missed[m.k, side] = (far, round(t, 2), what)
                    if far > 0.04 and os.environ.get('STUDIO_MISSES'): print(f'   {name} {t:.2f}: {m.k} {side} {far * 100:.0f} cm')
                for b, v in m.whole().items(): row[PREFIX[m.k] + b] = v
                m.key(frame)
            samples.append((t, row))
        for (k, side), (degrees, t) in short.items(): print(f'{name}: the {side} wrist of {k} falls {degrees} degrees short at {t}')
        for (k, side), (far, t, what) in missed.items():
            if far > 0.02: print(f'{name}: GRIP the {side} hand of {k} misses the {what} by {far * 100:.0f} cm at {t}')
        self.clips[name] = samples
        with open(f'{WORK}/{self.name}-grips-{name}.json', 'w') as f: json.dump({f'{k} {side}': (len(n), *missed.get((k, side), (0.0, 0.0, '')), n) for (k, side), n in holds.items()}, f)  # for mtest.py
        print(name, len(samples), 'moments,', sum(map(len, holds.values())), 'grips')

    def stand(self, *poses):
        """Where each is in the model at rest: as the first clip finds them"""
        self.reset()
        bpy.context.view_layer.update()
        for m, pose in zip(self.men, poses): m.stands = m.base() @ pose.place(m.scale)

    # What the game takes

    def bones(self):
        out = {b: (parent, None) for b, (parent, _) in self.unit.BONES.items()}
        for m in self.men: out.update({PREFIX[m.k] + b: (PREFIX[m.k] + rigging.BONES[b][0] if rigging.BONES[b][0] else m.ride and m.ride[0], None) for b in MAN_BONES})
        return out

    def rest_places(self):
        """Where each joint is in the finished model, in metres of the game: of the machine at rest, and of people as they stand at rest where their first clip begins"""
        out = {b: Vector(at) * self.k for b, (_, at) in self.unit.BONES.items()}
        for m in self.men:
            for b in MAN_BONES: out[PREFIX[m.k] + b] = m.stands @ m.rest[b]
        return {b: at + self.ahead for b, at in out.items()}

    def samples(self, name, bones, rest):
        """As export.skeleton takes them: turns and shifts against the parent, in axes of the game"""
        axes = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))
        out = []
        back = {PREFIX[m.k] + b: m.stands.to_3x3().normalized().inverted() for m in self.men for b in MAN_BONES}
        for t, row in self.clips[name]:
            whole = {b: (turn @ back[b] if b in back else turn, at) for b, (turn, at) in row.items()}
            line = {}
            for b, (parent, _) in bones.items():
                turn, at = whole[b]
                if parent:
                    up, from_ = whole[parent]
                    local, moved = up.inverted() @ turn, up.inverted() @ (at - from_) - (rest[b] - rest[parent])
                else: local, moved = turn, at + self.ahead - rest[b]
                q = (axes @ local @ axes.transposed()).to_quaternion()
                line[b] = ((q.x, q.y, q.z, q.w), tuple(axes @ moved))
            out.append((t, line))
        # Only what moves needs places of its own
        for b in bones:
            if all(sum(c * c for c in line[b][1]) < 1e-6 for _, line in out):
                for _, line in out: line[b] = (line[b][0], None)
        return out


# --- The finished model

def act(name, *wanted):
    """Some of the clips, in a process of their own"""
    import pickle
    unit = importlib.import_module(name)
    stage = Stage(unit, name)
    stage.only = wanted
    unit.clips(stage)
    for n in wanted:
        with open(f'{WORK}/{name}-clip-{n}.pickle', 'wb') as file: pickle.dump([(t, {b: ([list(r) for r in turn], list(at)) for b, (turn, at) in row.items()}) for t, row in stage.clips[n]], file)


def acted(stage, unit, name, wanted):
    """All clips, several at a time, unless Blender's own actions are to be kept in one file"""
    import pickle
    import subprocess
    stage.only = ()
    unit.clips(stage)
    wanted = [n for n in wanted if n != 'film']
    names = [] if 'none' in wanted else sorted(wanted or stage.lengths, key=lambda n: -stage.lengths[n])
    waiting, running = list(names), []
    while waiting or running:
        while waiting and len(running) < 4:
            n = waiting.pop(0)
            running.append((n, subprocess.Popen([sys.executable, os.path.join(HERE, 'works.py'), name, 'act', n])))
        n, process = running.pop(0)
        if process.wait(): raise SystemExit(f'{n} failed')
    for n in stage.lengths:
        with open(f'{WORK}/{name}-clip-{n}.pickle', 'rb') as file: stage.clips[n] = [(t, {b: (Matrix(turn), Vector(at)) for b, (turn, at) in row.items()}) for t, row in pickle.load(file)]


def _unspiked(d, kind, names):
    """A shirt takes its weights from the nearest skin. At the waist that is often the arm that hangs beside it, and its side went with the elbow and stood out in thorns. What belongs to a sleeve
    looks away from the bone in it; the side of the trunk looks towards it, and gets the weights of what is around it. Corners of the trunk that were drawn into the sleeve come back to their neighbours."""
    triangles, weights, places = d[kind + '_triangles'], np.array(d[kind + '_bones']), d[kind + '_places']
    d[kind + '_bones'] = weights
    looks = np.zeros_like(places)
    for c in range(3): np.add.at(looks, triangles[:, c], d[kind + '_normals'][d[kind + '_loops'][:, c]])
    looks /= np.maximum(1e-6, np.linalg.norm(looks, axis=1))[:, None]
    wrong, inside = np.zeros(len(places), bool), np.zeros(len(places), bool)
    of = {b: i for i, b in enumerate(names)}
    for s in 'RL':
        share = weights[:, [of['arm' + s], of['fore' + s]]].sum(1)
        best, away = np.full(len(places), np.inf), np.zeros_like(places)
        for a, b in (('arm' + s, 'fore' + s), ('fore' + s, 'hand' + s)):
            a, b = d['joints'][of[a]], d['joints'][of[b]]
            t = np.clip((places - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
            off = places - (a + t[:, None] * (b - a))
            far = np.linalg.norm(off, axis=1)
            nearer = far < best
            best[nearer], away[nearer] = far[nearer], (off / np.maximum(1e-6, far)[:, None])[nearer]
        under = places[:, 2] < d['joints'][of['arm' + s]][2] - 0.05
        inside |= under & (best < 0.078)
        wrong |= under & (share > 0.15) & (weights[:, of['hand' + s]] < 0.1) & ((looks * away).sum(1) < -0.25)
    arms = [i for b, i in of.items() if b.startswith(('arm', 'fore', 'hand'))]
    around = {}
    for t in triangles.tolist():
        for v in t: around.setdefault(v, set()).update(t)
    left = set(np.nonzero(wrong)[0].tolist())
    count = len(left)
    while left:
        known = {v: w for v in left if (w := [weights[o] for o in around.get(v, ()) if o not in left and weights[o, arms].sum() < 0.3])}
        if not known: break
        for v, w in known.items(): weights[v] = np.mean(w, 0) / np.mean(w, 0).sum()
        left -= set(known)
    for v in left:  # a whole panel of it: then the trunk has it
        weights[v, arms] = 0
        if weights[v].sum() < 1e-3: weights[v, of['torso']] = 1
        weights[v] /= weights[v].sum()
    thorns = set(np.nonzero(inside & (weights[:, arms].sum(1) < 0.3))[0].tolist())
    print(kind, count, 'corners of clothes taken off the arms,', len(thorns), 'pulled out of the sleeves')
    if thorns: d[kind + '_places'] = places = places.copy()
    while thorns:
        known = {v: w for v in thorns if (w := [places[o] for o in around.get(v, ()) if o not in thorns and weights[o, arms].sum() < 0.3])}
        if not known: break
        for v, w in known.items(): places[v] = np.mean(w, 0)
        thorns -= set(known)


def join(name, *wanted):
    """[wanted]: clips to work out anew, the others as they were last time; nothing said: all of them; `none`: none; `open`: all in one go, and blend/<name>.blend with everybody's actions"""
    import export
    import share
    from PIL import Image
    unit = importlib.import_module(name)
    stage = Stage(unit, name)
    if 'open' in wanted: unit.clips(stage)
    else: acted(stage, unit, name, wanted)
    bones = stage.bones()
    for m in stage.men: assert hasattr(m, 'stands'), 'clips() has to say where everybody stands: stage.stand(k, pose)'
    rest = stage.rest_places()
    clips = {n: stage.samples(n, bones, rest) for n in sorted(stage.clips)}
    names = list(bones)
    own = list(unit.BONES)
    of_men = list(rigging.BONES)
    rigging.BONES.clear()
    rigging.BONES.update(bones)
    (width, height), cells = unit.PICTURE
    near, far = ([], []), ([], [])
    picture, relief = np.zeros((height, width, 3)), np.zeros((height // 2, width // 2, 4))
    def paste(d, cell):
        x, y, side = cell
        for target, source, k in ((picture, d['colour'], 1), (relief, np.concatenate((d['normal'][:, :, :2], d['hollow'][:, :, :1], d['rough']), 2), 2)):
            # Channel by channel: with an alpha of its own Pillow would weigh the others by it
            for c in range(source.shape[2]):
                image = Image.fromarray((np.clip(source[::-1, :, c], 0, 1) * 255 + 0.5).astype(np.uint8)).resize((side // k, side // k), Image.LANCZOS)
                target[y // k:(y + side) // k, x // k:(x + side) // k, c] = np.asarray(image) / 255
    def rows(into, d, kind, places, kinds, weights, colors, uv):
        r, o = export.rows_of(people._Mesh(d, kind), places, kinds, d[kind + '_team'], weights, 0, colors, uv)
        taken, moved = {row[:3] for row in into[0]}, {}
        for row in r:  # people and machine do not share corners, or the strip that the packer makes would jump
            spot = row[:3]
            while spot in taken: spot = (spot[0] + 1, *spot[1:])
            moved[row[:3]] = spot
        into[1].extend(len(into[0]) + i for i in o)
        into[0].extend((*moved[row[:3]], *row[3:]) for row in r)
    def on_picture(uv, cell):
        x, y, side = cell
        return np.stack(((x + uv[:, 0] * side) / width, 1 - (y + (1 - uv[:, 1]) * side) / height), 1)
    d = dict(np.load(f'{WORK}/{name}-body.npz', allow_pickle=True))  # all at once: read from the file corner by corner, joining took two minutes
    paste(d, cells[0])
    for kind, into in (('near', near), ('far', far)):
        weights = [{b: x for b, x in zip(own, row) if x > 0} for row in d[kind + '_bones']]
        rows(into, d, kind, d[kind + '_places'] * stage.k + np.array(stage.ahead), d[kind + '_kinds'], weights, people.corner_colors(d) if kind == 'near' else d['far_colors'], on_picture(d['near_uv'], cells[0]) if kind == 'near' else None)
    print('machine', len(near[1]) // 3, len(far[1]) // 3)
    for m in stage.men:
        d = dict(np.load(f'{WORK}/{name}_crew{m.k}.npz', allow_pickle=True))
        for kind in ('near', 'far'): _unspiked(d, kind, of_men)
        paste(d, cells[1 + m.k])
        stands = np.array(m.stands)
        for kind, into in (('near', near), ('far', far)):
            weights = []
            for row in d[kind + '_bones']:
                w = {}
                for b, x in zip(of_men, row):
                    if x > 0:
                        for to, share_ in MERGE.get(b, ((b, 1.0),)): w[PREFIX[m.k] + to] = w.get(PREFIX[m.k] + to, 0) + x * share_
                weights.append(w)
            e = dict(d)
            e[kind + '_normals'] = d[kind + '_normals'] @ np.array(m.stands.to_3x3().normalized()).T
            places = d[kind + '_places'] @ stands[:3, :3].T + stands[:3, 3] + np.array(stage.ahead)
            keep = getattr(unit, 'KEEP', None)  # of who is half inside of the machine
            rows(into, e, kind, places, d[kind + '_kinds'], weights, people.corner_colors(d) if kind == 'near' else d['far_colors'], on_picture(d['near_uv'], cells[1 + m.k]) if kind == 'near' else None)
    if hasattr(unit, 'flags'): _flags(unit.flags(stage), near, far, names, rest)
    if 'film' not in wanted:  # only for film.py and the tests, in a quarter of the time
        head = export.skeleton({b: rest[b] for b in bones}, getattr(unit, 'SLOTS', [(0, 0, 0)]), clips, broadside=True)
        try: path = export.write(unit.MODEL, head, far, near, True)
        except Exception:  # an empty file left behind would keep every other model from being written
            left = os.path.join(export.OUTPUT, unit.MODEL + '.u3d')
            if os.path.exists(left) and not os.path.getsize(left): os.remove(left)
            raise
        export.same(unit.MODEL, getattr(unit, 'ALSO', []))
        for data, suffix in ((picture, ''), (relief, '-relief')): export.ktx(path[:-4] + suffix + '.ktx', Image.fromarray((np.clip(data, 0, 1) * 255 + 0.5).astype(np.uint8)))
        print(unit.MODEL, len(bones), 'bones,', 'near', len(near[1]) // 3, 'far', len(far[1]) // 3, 'triangles;', {n: f'{s[-1][0]:.1f} s' for n, s in stage.clips.items()},
              *(f'{os.path.getsize(path[:-4] + s) // 1024} KB' for s in ('.u3d', '.ktx', '-relief.ktx')))
    film = {}
    for data, suffix in ((picture, 'picture'), (relief[:, :, :3], 'relief'), (relief[:, :, 3], 'rough')): Image.fromarray((np.clip(data, 0, 1) * 255 + 0.5).astype(np.uint8)).save(f'{WORK}/{name}-{suffix}.png')
    for kind, (r, o) in (('near', near), ('far', far)):
        a = np.array([row[:16] for row in r], int)
        if kind == 'near': film['near_uv'] = np.array([row[-2:] for row in r]) / export.UV_STEPS * (1, -1) + (0, 1)
        g = a[:, 5]
        film.update({f'{kind}_places': a[:, :3] * export.UNIT, f'{kind}_colors': np.stack((g + a[:, 6], g, g + a[:, 7]), 1) / 63, f'{kind}_team': a[:, 8], f'{kind}_bones': a[:, 9:11], f'{kind}_weight': a[:, 11] / 15, f'{kind}_triangles': np.array(o).reshape(-1, 3), f'{kind}_sort': a[:, 12] % 8})
    film['rest'] = np.array([export.axes(rest[b]) for b in names]) * export.METRE
    film['names'] = np.array(names)
    axes = np.array(((1, 0, 0), (0, 0, 1), (0, -1, 0)), float)
    back = {PREFIX[m.k] + b: np.array(m.stands.to_3x3().normalized()).T for m in stage.men for b in MAN_BONES}
    for n, moments in stage.clips.items():
        film['times_' + n] = np.array([t for t, _ in moments])
        film['turns_' + n] = np.array([[axes @ np.array(row[b][0]) @ back.get(b, np.eye(3)) @ axes.T for b in names] for _, row in moments])
        film['at_' + n] = np.array([[axes @ np.array(row[b][1] + stage.ahead) for b in names] for _, row in moments]) * export.METRE
    np.savez_compressed(f'{WORK}/{name}-film.npz', **film)
    if 'open' in wanted: keep_open(stage, unit, name)


def _flags(flags, near, far, names, rest):
    """Flags of the owner: (bone, upper corner at the pole, the way out, the way down), in metres of the game. As figure.py writes them."""
    import export
    import pack
    for into, across, along in ((near, 8, 4), (far, 5, 3)):
        for bone, hoist, fly, down in flags:
            a, f, d = (np.array(export.axes(v)) * export.METRE for v in (hoist, fly, down))
            n = np.cross(d, f)
            n /= np.linalg.norm(n)
            long, here = min(1.0, np.linalg.norm(f)), names.index(bone)
            for side in (1, -1):
                start = len(into[0])
                for i in range(across + 1):
                    for k in range(along + 1):
                        u, v = i / across, k / along
                        p = a + f * u + d * v + side * n * 0.0015
                        r, g, size = round(u * 63), round(v * 63), round((0.5 + side * long / 2) * 63)
                        row = (*(round(c / export.UNIT) for c in p), *pack.folded(tuple(side * n)), g, r - g, size - g, 2, here, here, 15, 6, 3)
                        into[0].append(row + ((0, 0) if into is near else ()))
                for i in range(across):
                    for k in range(along):
                        at = start + i * (along + 1) + k
                        into[1].extend((at, at + 1, at + along + 2, at, at + along + 2, at + along + 1))


def keep_open(stage, unit, name):
    """
    blend/<name>.blend, to open in Blender: the machine as the game has it, without its pictures, on its bones; the armatures of machine and crew with the actions of all clips; and apart from them, in the collection `tall`, the
    tall machine with its materials. The people themselves are made by unit.py, from what the crew's file says.
    """
    d = np.load(f'{WORK}/{name}-body.npz')
    mesh = bpy.data.meshes.new('near')
    mesh.from_pydata([tuple(v) for v in d['near_places']], [], [tuple(int(k) for k in t) for t in d['near_triangles']])
    near = bpy.data.objects.new('near', mesh)
    bpy.context.scene.collection.objects.link(near)
    for b, weights in zip(unit.BONES, d['near_bones'].T):
        group = near.vertex_groups.new(name=b)
        for v in np.flatnonzero(weights > 0): group.add([int(v)], float(weights[v]), 'REPLACE')
    near.modifiers.new('rig', 'ARMATURE').object = stage.rig
    with bpy.data.libraries.load(f'{WORK}/{name}-tall.blend') as (source, into): into.objects = [n for n in source.objects if ' high' in n]
    tall = bpy.data.collections.new('tall')
    bpy.context.scene.collection.children.link(tall)
    for o in into.objects: tall.objects.link(o)
    bpy.context.view_layer.layer_collection.children['tall'].hide_viewport = True
    os.makedirs(people.BLENDS, exist_ok=True)
    first = 'idle'
    for o in bpy.data.objects:
        act = bpy.data.actions.get(f'{first} {o.name}')
        if act and o.animation_data:
            o.animation_data.action = act
            if act.slots: o.animation_data.action_slot = act.slots[0]
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=f'{people.BLENDS}/{name}.blend', compress=True)
