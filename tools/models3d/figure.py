"""Collects coloured solids on bones and writes them as a packed model."""
import struct
import geometry
import matter
import pack
import share
from geometry import IDENTITY, inverse, moved, multiply, rotation, translation, unit
from rigs import HUMANOID, REALISTIC, STAND, keyframes

METRE = 0.64  # world units; a hexagon's corner radius is 1

PATTERN = 2.6  # repetitions of a material's pattern per metre of a figure
OUTFITS = 3    # versions of each person in a group, see outfits.py; a triangle belongs to those whose bits are set in its mask
ALL = 7
FLAG = 6  # the material of flags
LEATHER = 2  # that of wood, too
STAFF = (29, 21, 13)  # its colour, in 64 shades
PLAIN, NATION1, NATION2 = 1.0, 0.5, 0.0  # vertex alpha: own colour, nation's outer colour, nation's inner colour


_BENDS = {f'{lower}{s}': (f'{upper}{s}', kids) for s in 'RL' for lower, upper, kids in (('fore', 'arm', ()), ('arm', '-', ('fore',)), ('shin', 'leg', ()), ('leg', '-', ('shin',)))}


# Where figures stand on the tile, in world units: three for soldiers, two for scouts, one for civilians
SQUAD = [(0.0, 0, 0.30), (-0.44, 0, -0.14), (0.44, 0, -0.12)]
PAIR = [(-0.24, 0, 0.14), (0.27, 0, -0.12)]
SINGLE = [(0.0, 0, 0.10)]
RIDERS = [(-0.28, 0, 0.17), (0.28, 0, -0.17)]
WHOLE = [(0.0, 0, 0.0)]  # vehicles, elephants and ships fill the tile on their own


# From where a shield is held to where it hangs when it is slung: flat on the back, a little askew
HELD = geometry.add(geometry.point(HUMANOID.posed('foreL', STAND), (0.25, 0.87, 0.02)), (-0.02, 0, 0.075))
ON_THE_BACK = multiply(translation((0.03, 1.19, -0.235)), multiply(rotation(6, 180, 14), multiply(rotation(4, -16, 0), translation(tuple(-c for c in HELD)))))


def _sparse(keys):
    """Leaves out moments that the ones around them already tell"""
    def between(a, b, t):
        k = (t - a[0]) / (b[0] - a[0])
        sign = 1 if sum(x * y for x, y in zip(a[1], b[1])) >= 0 else -1
        q = [x + (sign * y - x) * k for x, y in zip(a[1], b[1])]
        length = sum(x * x for x in q) ** 0.5
        return [x / length for x in q], a[2] and [x + (y - x) * k for x, y in zip(a[2], b[2])]
    kept, i = [keys[0]], 0
    while i < len(keys) - 1:
        j = i + 1
        while j + 1 < len(keys):
            fits = True
            for t, turn, lift in keys[i + 1:j + 1]:
                q, at = between(keys[i], keys[j + 1], t)
                if abs(sum(x * y for x, y in zip(q, turn))) < 0.999994 or (lift and max(abs(x - y) for x, y in zip(at, lift)) > 0.002): fits = False
            if not fits: break
            j += 1
        kept.append(keys[j])
        i = j
    return kept


class Figure:
    def __init__(self, rig, size=1.0):
        """[size] scales the finished model, for things too large to stand on a tile at the size of people"""
        self.rig = rig
        if REALISTIC: size *= 0.97 if 'trunk' in rig.bones else 1.12 if 'foreLegR' in rig.bones else 1.015  # true to each other, as far as a tile allows
        self.metre = METRE * size
        self.broadside = False  # long things rest showing their side instead of their front
        self.bones = list(rig.bones)
        self.vertices, self.index, self.indices = [], {}, []
        self.soft = rig.shape  # people have joints that bend
        self.painted = False  # machines: what is not said to be of another material is painted steel, not cloth. Or the number of the material
        self.fine = False  # whether what is being added is too small to be seen from afar, see lod.py
        self.pending, self.dressed, self.armoured, self.wrapped = [], False, False, False
        self.hidden = set()
        self.flags = []  # of the nation, see flag()
        self.gear = 1.0  # how much larger than life what is held is, on top of the rig's own
        self.tone, self.has_hair, self.has_swapped_colors, self.is_slinging = (0.8, 0.6, 0.5), False, False, False  # see outfits.py

    def without_fine(self):
        out = self.copy_empty()
        out.vertices = self.vertices
        out.indices = [i for t in range(0, len(self.indices), 3) if not self.vertices[self.indices[t]][16] for i in self.indices[t:t + 3]]
        return out

    def copy_empty(self):
        out = Figure(self.rig)
        out.metre, out.broadside, out.flags = self.metre, self.broadside, list(self.flags)
        return out

    def flag(self, bone, hoist, fly, down, staff=None):
        """
        The nation's flag. [hoist]: its upper corner at the pole, [fly], [down]: its two edges from there. The game paints it with the emblem and colours of its owner
        and lets it wave, so its points only say where on the cloth they are. It takes no part in baking and thinning out.
        [staff]: foot, top and radius of one so thin that it would be lost from afar.
        """
        self.flags.append((bone, tuple(hoist), tuple(fly), tuple(down), staff, ALL))

    def _flag_rows(self, unit_, isnear):
        """Vertices and triangles as [pack] takes them. In place of the colour: how far from the pole, how far down, and half the length in tiles above 0.5 in front, below it behind."""
        rows, order = [], []
        across, along = (8, 4) if isnear else (5, 3)
        for bone, hoist, fly, down, staff, mask in self.flags:
            a, b, c = (tuple(k * self.metre for k in self.rig.stylise(bone, p)) for p in (hoist, geometry.add(hoist, fly), geometry.add(hoist, down)))
            fly_, down_ = geometry.sub(b, a), geometry.sub(c, a)
            normal, length = unit(geometry.cross(down_, fly_)), geometry.dot(fly_, fly_) ** 0.5
            here = self.bones.index(bone)
            for side in (1, -1):
                start = len(rows)
                for i in range(across + 1):
                    for k in range(along + 1):
                        u, v = i / across, k / along
                        p = [a[j] + fly_[j] * u + down_[j] * v + side * normal[j] * 0.0015 for j in range(3)]
                        r, g, far = round(u * 63), round(v * 63), round((0.5 + side * min(1.0, length) / 2) * 63)
                        rows.append((*(round(q / unit_) for q in p), *pack.folded(tuple(side * q for q in normal)), g, r - g, far - g, 2, here, here, 15, FLAG + 8 * (mask % ALL), 3))
                for i in range(across):
                    for k in range(along):
                        n = start + i * (along + 1) + k
                        order += [n, n + 1, n + along + 2, n, n + along + 2, n + along + 1]
            if not staff or isnear: continue
            foot, top = (tuple(k * self.metre for k in self.rig.stylise(bone, p)) for p in staff[:2])
            r, g, b = STAFF
            for x, z in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                n, wide = len(rows), staff[2] * self.metre
                for p in (foot, top):
                    for s in (-1, 1): rows.append((*(round(q / unit_) for q in (p[0] + (x - s * z) * wide, p[1], p[2] + (z + s * x) * wide)), *pack.folded((x, 0, z)), g, r - g, b - g, 2, here, here, 15, LEATHER + 8 * (mask % ALL), 1))
                order += [n, n + 2, n + 3, n, n + 3, n + 1]
        return rows, order

    def later(self, order, draw):
        """Puts off drawing something that depends on what else is worn: 0 cloth on the body, 1 belts and wraps, 2 cloaks, 3 straps and loads"""
        self.pending.append((order, draw))

    def finish(self):
        for _, draw in sorted(self.pending, key=lambda entry: entry[0]): draw()
        self.pending = []
        return self

    def put(self, bone, solid, color, team=PLAIN):
        """Adds a solid given at rest. With a team colour, [color] is multiplied with it."""
        k = self.rig.shape.get(bone, (0, (1, 1, 1)))[1]
        self._add(bone, [tuple((self.rig.stylise(bone, p), unit(tuple(n[i] / k[i] for i in range(3)))) for p, n in triangle) for triangle in solid], color, team)

    def back_of(self, draw):
        """
        The bare back of a shield. In the remodelled units (those with [gear]) it is not part of the mesh for afar: points are joined there, and the back came out in front of the paint.
        """
        was, self.fine = self.fine, self.fine or self.gear != 1.0
        try: draw()
        finally: self.fine = was

    def hold(self, bone, solid, color, team=PLAIN, at=IDENTITY):
        """Adds a solid placed by [at] in the idle pose, for things in the hands. They are enlarged around the hand."""
        if self.is_slinging: return self.put('torso', moved(moved(solid, at), ON_THE_BACK), color, team)
        if 'gun' in self.rig.bones and bone in ('foreR', 'flash'):
            import drill
            return self._add('gun' if bone == 'foreR' else bone, [tuple((p, unit(n)) for p, n in triangle) for triangle in moved(solid, drill.placed(at))], color, team)
        target, bone = bone, 'foreR' if bone == 'flash' else bone
        # What is held turns with the wrist
        if target in ('foreR', 'foreL') and 'hand' + target[-1] in self.rig.bones: target = 'hand' + target[-1]
        resting = moved(moved(solid, at), inverse(self.rig.posed(bone, STAND)))
        side = -1 if bone.endswith('R') else 1
        hand = (side * 0.25, 0.87, 0.02)
        new_hand = self.rig.stylise(bone, hand)
        k = self.rig.hand_scale * self.gear
        self._add(target, [tuple((tuple(new_hand[i] + (p[i] - hand[i]) * k for i in range(3)), n) for p, n in triangle) for triangle in resting], color, team)

    def _add(self, bone, solid, color, team):
        """Vertices: position, normal, colour, team, bone, second bone, weight of the first, material, the axis its pattern is seen along (3: none)"""
        if not solid: return
        if self.has_swapped_colors: team = {NATION1: NATION2, NATION2: NATION1}.get(team, team)
        # Painted shading, as on a miniature: light from above, dark towards the bottom and underneath. Up close baked shadows take over.
        low = min(p[1] for triangle in solid for p, _ in triangle)
        high = max(p[1] for triangle in solid for p, _ in triangle)
        depth = min(1.0, (high - low) / 0.12) * (1 if geometry.LEVEL == 0 else 0.45)  # small things stay plain
        material = getattr(color, 'material', 0) or (2 if self.painted is True else int(self.painted))
        made_of = 4 * matter.of(color, material)
        here = self.bones.index(bone)
        for triangle in solid:
            corners = [p for p, _ in triangle]
            if corners[0] == corners[1] or corners[1] == corners[2] or corners[0] == corners[2]: continue
            face = geometry.cross(geometry.sub(corners[1], corners[0]), geometry.sub(corners[2], corners[0]))
            axis = max(range(3), key=lambda k: abs(face[k]))
            for position, normal in triangle:
                tone = 1 + depth * (-0.30 + 0.40 * (position[1] - low) / max(high - low, 1e-6)) - 0.16 * max(0, -normal[1])
                other, weight, spot = here, 1.0, 3
                if geometry.LEVEL:
                    other, weight = self._joint(bone, position)
                    spot = axis
                vertex = tuple(round(c * self.metre, 4) + 0.0 for c in position) + tuple(round(c, 2) + 0.0 for c in normal) \
                    + tuple(round(min(1, c * tone), 2) for c in color) + (team, here, other, round(weight, 2), material, spot + made_of, ALL, self.fine)
                if vertex not in self.index:
                    self.index[vertex] = len(self.vertices)
                    self.vertices.append(vertex)
                self.indices.append(self.index[vertex])

    def sculpt(self, mesh, color, team=PLAIN, bones=None, material=None, on=None):
        """
        Adds an organic mesh of sculpt.py, given at rest. [color]: a colour, or a function from points and normals to colours.
        [bones]: a bone, or a function from points to two lists of bones and the weights of the first.
        """
        on = on or self  # somebody on a mount
        points, count = mesh.points, len(mesh.points)
        first, second, weights = ([bones] * count, [bones] * count, [1.0] * count) if isinstance(bones, str) else bones(points)
        material = getattr(color, 'material', 0) if material is None else material
        colors = color(points, mesh.normals) if callable(color) else [color] * count
        made_of = getattr(color, 'matter', None)
        made_of = 4 * (matter.NAMES.index(made_of) if made_of else matter.of(color if not callable(color) else tuple(sum(float(c[k]) for c in colors) / max(1, count) for k in range(3)), material))
        ready = []
        for p, n, a, b, w, c in zip(points.tolist(), mesh.normals.tolist(), first, second, weights, colors):
            (bone0, p0, n0), (bone1, p1, n1) = on._seat(a, p, n), on._seat(b, p, n)
            at, normal = geometry.lerp(p1, p0, w), unit(geometry.lerp(n1, n0, w))
            ready.append((at, normal, tuple(round(min(1, max(0, float(k))), 3) for k in c), self.bones.index(bone0), self.bones.index(bone1), round(float(w), 2) if bone0 != bone1 else 1.0))
        for triangle in mesh.triangles.tolist():
            corners = [ready[i][0] for i in triangle]
            face = geometry.cross(geometry.sub(corners[1], corners[0]), geometry.sub(corners[2], corners[0]))
            axis = max(range(3), key=lambda k: abs(face[k]))
            for i in triangle:
                at, normal, c, bone0, bone1, w = ready[i]
                vertex = tuple(round(k * self.metre, 4) + 0.0 for k in at) + tuple(round(k, 3) + 0.0 for k in normal) + c + (team, bone0, bone1, w, material, axis + made_of, ALL, on.fine)
                if vertex not in self.index:
                    self.index[vertex] = len(self.vertices)
                    self.vertices.append(vertex)
                self.indices.append(self.index[vertex])

    def _seat(self, bone, p, n):
        """Where a point of the realistic figure at rest goes, and on which bone"""
        k = self.rig.shape.get(bone, (0, (1, 1, 1)))[1]
        return bone, self.rig.stylise(bone, p), unit(tuple(n[i] / k[i] for i in range(3)))

    def _joint(self, bone, p):
        """Bends skin and cloth softly at the joints of people: the other bone, and the weight of its own one"""
        bones, joint = self.rig.bones, None
        side = bone[-1]
        reach = 0.115
        if self.soft and bone in _BENDS:
            for lower, upper in ((bone, _BENDS[bone][0]), *((child + side, bone) for child in _BENDS[bone][1])):
                if lower not in bones or upper not in bones: continue
                at = self.rig.shape.get(lower, (bones[lower][1],))[0]
                away = geometry.sub(p, at)
                distance = geometry.dot(away, away) ** 0.5
                if distance < reach: return self.bones.index(upper if bone == lower else lower), 0.5 + 0.5 * distance / reach
        if self.soft and bone == 'hips' and 'legR' in bones:
            # Skirts follow the thighs
            hip = self.rig.shape['hips'][0][1] if 'hips' in self.rig.shape else bones['hips'][1][1]
            down = min(1.0, max(0.0, (hip - 0.03 - p[1]) / 0.30))
            aside = min(1.0, abs(p[0]) / 0.10)
            if down > 0 and aside > 0.05: return self.bones.index('legR' if p[0] < 0 else 'legL'), 1 - 0.55 * down * aside
        return self.bones.index(bone), 1.0

    def write(self, path, slots, near=None):
        """
        Packed file, big-endian, read by PackedModel.kt. [slots]: where the unit's figures stand, in world units. [near]: the same figure in more detail.
        Two blocks, see share.py for how they are stored: skeleton, clips and the mesh seen from afar; and the detailed mesh.
        """
        rig = self.rig.stylised()
        out = bytearray()

        def pack(form, *values): out.extend(struct.pack('>' + form, *values))

        def text(value): pack('H', len(value)); out.extend(value.encode('ascii'))

        def vector(value): pack('3f', *value)

        def sized(value): vector([c * self.metre for c in value])

        pack('B', len(self.bones))
        for bone in self.bones:
            parent, position = rig.bones[bone]
            text(bone)
            pack('b', self.bones.index(parent) if parent else -1)
            sized(rig.local(bone))
            sized(position)
        pack('B', len(slots))
        for slot in slots: vector(slot)
        pack('?', self.broadside)
        pack('B', len(rig.clips))
        for clip in rig.clips:
            text(clip)
            tracks = keyframes(rig, clip)
            for bone in self.bones:
                keys = _sparse(tracks[bone])
                slides = keys[0][2] is not None
                pack('B?', len(keys), slides)
                for seconds, turn, lift in keys:
                    pack('H4h', round(seconds * 1000), *(round(c * 32767) for c in turn))
                    if slides: sized(lift)
        blocks = [bytes(out) + self._packed_mesh()]
        if near: blocks.append(near._packed_mesh(True))
        with open(path, 'wb') as file: file.write(share.container('', blocks))
        return (len(self.indices) + len(self._flag_rows(1, False)[1])) // 3, len(self.vertices)

    def _packed_mesh(self, isnear=False):
        """See pack.py. Precision is what can be seen: half a millimetre, 64 shades, 1 degree."""
        unit = max(pack.PLACES * self.metre, max(abs(c) for v in self.vertices for c in v[:3]) / 32000)
        rows = []
        for v in self.vertices:
            r, g, b = (min(63, round(c * 63)) for c in v[6:9])
            single = v[11] == v[10] or v[12] > 0.97
            rows.append((*(round(c / unit) for c in v[:3]), *pack.folded(v[3:6]), g, r - g, b - g, round(v[9] * 2), v[10], v[10] if single else v[11], 15 if single else round(v[12] * 15), v[13] + 8 * (v[15] % ALL), v[14]))
        flags, order = self._flag_rows(unit, isnear)
        return pack.packed(rows + flags, list(self.indices) + [len(rows) + i for i in order], unit, PATTERN / self.metre)


def together(figures):
    """One figure out of the outfits of a person: each triangle says in which of them it is there"""
    masks, order = {}, []
    for k, f in enumerate(figures):
        for i in range(0, len(f.indices), 3):
            corners = tuple(f.vertices[j] for j in f.indices[i:i + 3])
            if corners not in masks: order.append(corners)
            masks[corners] = masks.get(corners, 0) | 1 << k
    out = figures[0].copy_empty()
    out.flags = []
    for flag in dict.fromkeys(flag[:5] for f in figures for flag in f.flags):
        mask = sum(1 << k for k, f in enumerate(figures) if any(other[:5] == flag for other in f.flags))
        out.flags.append((*flag, mask if len(figures) > 1 else ALL))
    out.far = getattr(figures[0], 'far', None)  # builds its own version for the mesh that is seen from afar
    for corners in order:
        for v in corners:
            v = v[:15] + (masks[corners] if len(figures) > 1 else ALL,) + v[16:]
            if v not in out.index:
                out.index[v] = len(out.vertices)
                out.vertices.append(v)
            out.indices.append(out.index[v])
    return out


class Person(Figure):
    """
    Somebody on a mount, vehicle or ship, dressed with the same kit as soldiers on foot.
    Bones in [live] are bones of the larger rig; all others are welded to the nearest of those, or to [on], in [pose].
    """
    def __init__(self, whole, on, at, size, live=(), pose=None, prefix='', facing=0, names=None):
        super().__init__(HUMANOID)
        self.whole = whole
        self.pending = whole.pending
        self.waiting = len(self.pending)
        pose = STAND if pose is None else pose
        shape = HUMANOID.stylised()
        base = multiply(translation(at), ((size, 0, 0, 0), (0, size, 0, 0), (0, 0, size, 0)))
        if facing: base = multiply(base, rotation(0, facing, 0))
        self.places = {}
        for bone in shape.bones:
            anchor = bone
            while anchor and anchor not in live: anchor = shape.bones[anchor][0]
            above, fixed = anchor, dict(pose)
            while above:
                fixed.pop(above, None)
                above = shape.bones[above][0]
            self.places[bone] = ((names[anchor] if names else prefix + anchor) if anchor else on, multiply(base, shape.posed(bone, fixed)))
        if 'flash' in live: self.places['flash'] = (prefix + 'flash', self.places['foreR'][1])
        self.size = size

    def finish_now(self):
        """Draws what this person has put off, without waiting for the rest of the model"""
        mine, self.pending[self.waiting:] = self.pending[self.waiting:], []
        for _, draw in sorted(mine, key=lambda entry: entry[0]): draw()

    def sculpt(self, mesh, color, team=PLAIN, bones=None, material=None):
        self.whole.sculpt(mesh, color, team, bones, material, self)

    def _seat(self, bone, p, n):
        _, p, n = super()._seat(bone, p, n)
        target, matrix = self.places[bone]
        return target, geometry.point(matrix, p), geometry.unit(geometry.direction(matrix, n))

    def _add(self, bone, solid, color, team):
        target, matrix = self.places[bone]
        self.whole.fine, painted, self.whole.painted = self.fine, self.whole.painted, False
        self.whole._add(target, [tuple((p, unit(n)) for p, n in triangle) for triangle in moved(solid, matrix)], color, team)
        self.whole.painted = painted
