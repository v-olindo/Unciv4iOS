"""Collects coloured solids on bones and writes them as a packed model."""
import gzip
import struct
import geometry
from geometry import IDENTITY, inverse, moved, multiply, rotation, translation, unit
from rigs import HUMANOID, REALISTIC, STAND, keyframes

METRE = 0.64  # world units; a hexagon's corner radius is 1

PLAIN, NATION1, NATION2 = 1.0, 0.5, 0.0  # vertex alpha: own colour, nation's outer colour, nation's inner colour


_BENDS = {f'{lower}{s}': (f'{upper}{s}', kids) for s in 'RL' for lower, upper, kids in (('fore', 'arm', ()), ('arm', '-', ('fore',)), ('shin', 'leg', ()), ('leg', '-', ('shin',)))}


# Where figures stand on the tile, in world units: three for soldiers, two for scouts, one for civilians
SQUAD = [(0.0, 0, 0.30), (-0.44, 0, -0.14), (0.44, 0, -0.12)]
PAIR = [(-0.24, 0, 0.14), (0.27, 0, -0.12)]
SINGLE = [(0.0, 0, 0.10)]
RIDERS = [(-0.28, 0, 0.17), (0.28, 0, -0.17)]
WHOLE = [(0.0, 0, 0.0)]  # vehicles, elephants and ships fill the tile on their own


class Figure:
    def __init__(self, rig, size=1.0):
        """[size] scales the finished model, for things too large to stand on a tile at the size of people"""
        self.rig = rig
        if REALISTIC: size *= 1.08 if 'trunk' in rig.bones else 1.22 if 'foreLegR' in rig.bones else 1.10  # true to each other, as far as a tile allows
        self.metre = METRE * size
        self.broadside = False  # long things rest showing their side instead of their front
        self.bones = list(rig.bones)
        self.vertices, self.index, self.indices = [], {}, []
        self.soft = rig.shape  # people have joints that bend

    def put(self, bone, solid, color, team=PLAIN):
        """Adds a solid given at rest. With a team colour, [color] is multiplied with it."""
        k = self.rig.shape.get(bone, (0, (1, 1, 1)))[1]
        self._add(bone, [tuple((self.rig.stylise(bone, p), unit(tuple(n[i] / k[i] for i in range(3)))) for p, n in triangle) for triangle in solid], color, team)

    def hold(self, bone, solid, color, team=PLAIN, at=IDENTITY):
        """Adds a solid placed by [at] in the idle pose, for things in the hands. They are enlarged around the hand."""
        target, bone = bone, 'foreR' if bone == 'flash' else bone
        resting = moved(moved(solid, at), inverse(self.rig.posed(bone, STAND)))
        side = -1 if bone.endswith('R') else 1
        hand = (side * 0.25, 0.87, 0.02)
        new_hand = self.rig.stylise(bone, hand)
        k = self.rig.hand_scale
        self._add(target, [tuple((tuple(new_hand[i] + (p[i] - hand[i]) * k for i in range(3)), n) for p, n in triangle) for triangle in resting], color, team)

    def _add(self, bone, solid, color, team):
        """Vertices: position, normal, colour, team, bone, second bone, weight of the first, material, texture coordinates"""
        if not solid: return
        # Painted shading, as on a miniature: light from above, dark towards the bottom and underneath. Up close baked shadows take over.
        low = min(p[1] for triangle in solid for p, _ in triangle)
        high = max(p[1] for triangle in solid for p, _ in triangle)
        depth = min(1.0, (high - low) / 0.12) * (1 if geometry.LEVEL == 0 else 0.45)  # small things stay plain
        material = getattr(color, 'material', 0)
        here = self.bones.index(bone)
        for triangle in solid:
            corners = [p for p, _ in triangle]
            if corners[0] == corners[1] or corners[1] == corners[2] or corners[0] == corners[2]: continue
            face = geometry.cross(geometry.sub(corners[1], corners[0]), geometry.sub(corners[2], corners[0]))
            axis = max(range(3), key=lambda k: abs(face[k]))
            for position, normal in triangle:
                tone = 1 + depth * (-0.30 + 0.40 * (position[1] - low) / max(high - low, 1e-6)) - 0.16 * max(0, -normal[1])
                other, weight, spot = here, 1.0, (0.0, 0.0)
                if geometry.LEVEL:
                    other, weight = self._joint(bone, position)
                    spot = tuple(round(position[k] * 2.6, 3) for k in range(3) if k != axis)
                vertex = tuple(round(c * self.metre, 4) + 0.0 for c in position) + tuple(round(c, 2) + 0.0 for c in normal) \
                    + tuple(round(min(1, c * tone), 2) for c in color) + (team, here, other, round(weight, 2), material) + spot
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
                vertex = tuple(round(k * self.metre, 4) + 0.0 for k in at) + tuple(round(k, 3) + 0.0 for k in normal) + c + (team, bone0, bone1, w, material) \
                    + tuple(round(at[k] * 2.6, 3) for k in range(3) if k != axis)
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
        "U3D3", the length of the first block, then one or two blocks compressed with gzip: skeleton, clips and the mesh seen from afar; and the detailed mesh.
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
                keys = tracks[bone]
                slides = keys[0][2] is not None
                pack('B?', len(keys), slides)
                for seconds, turn, lift in keys:
                    pack('H4h', round(seconds * 1000), *(round(c * 32767) for c in turn))
                    if slides: sized(lift)
        blocks = [gzip.compress(bytes(out) + self._packed_mesh(), 9, mtime=0)]
        if near: blocks.append(gzip.compress(near._packed_mesh(), 9, mtime=0))
        with open(path, 'wb') as file: file.write(b'U3D3' + struct.pack('>I', len(blocks[0])) + b''.join(blocks))
        return len(self.indices) // 3, len(self.vertices)

    def _packed_mesh(self):
        """
        Column by column, each value as the difference from the one before it, which compresses well: 3 positions and 2 texture coordinates of 16 bits
        (first all high bytes, then all low ones), then 3 for the normal, 4 colours, 2 bones, weight, material of 8 bits. Indices count back from the next new vertex.
        """
        unit = max(abs(c) for v in self.vertices for c in v[:3]) / 32767
        rich = len(self.vertices[0]) > 11
        rows, number, order = [], {}, []
        for i in self.indices:
            v = self.vertices[i]
            u = [round(c * 256) for c in v[14:16]]
            row = (*(round(c / unit) for c in v[:3]), *u, *(round(max(-1, min(1, c)) * 127) for c in v[3:6]), *(round(c * 255) for c in v[6:9]), (0, 126, 254)[round(v[9] * 2)],
                   v[10], v[11], round(v[12] * 255) if v[11] != v[10] else 255, v[13])
            if row not in number:
                number[row] = len(rows)
                rows.append(row)
            order.append(number[row])
        assert len(rows) < 65536, len(rows)
        # The pattern repeats every 256, so texture coordinates can be moved to where they are never negative
        low = [min(r[k] for r in rows) // 256 * 256 for k in (3, 4)]
        rows = [r[:3] + (r[3] - low[0], r[4] - low[1]) + r[5:] for r in rows]
        assert max(max(r[3:5]) for r in rows) < 32000
        out = bytearray(struct.pack('>fHI', unit, len(rows), len(order)))
        def wide(values):
            steps = [(b - a) & 0xFFFF for a, b in zip([0] + values, values)]
            out.extend(s >> 8 for s in steps)
            out.extend(s & 255 for s in steps)
        for k in range(5): wide([r[k] for r in rows])
        for k in range(5, 16):
            values = [r[k] for r in rows]
            out.extend((b - a) & 255 for a, b in zip([0] + values, values))
        back, new = [], 0
        for i in order:
            back.append(new - i)
            if i == new: new += 1
        out.extend(b >> 8 for b in back)
        out.extend(b & 255 for b in back)
        return bytes(out)


class Person(Figure):
    """
    Somebody on a mount, vehicle or ship, dressed with the same kit as soldiers on foot.
    Bones in [live] are bones of the larger rig; all others are welded to the nearest of those, or to [on], in [pose].
    """
    def __init__(self, whole, on, at, size, live=(), pose=None, prefix='', facing=0):
        super().__init__(HUMANOID)
        self.whole = whole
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
            self.places[bone] = (prefix + anchor if anchor else on, multiply(base, shape.posed(bone, fixed)))
        if 'flash' in live: self.places['flash'] = (prefix + 'flash', self.places['foreR'][1])
        self.size = size

    def sculpt(self, mesh, color, team=PLAIN, bones=None, material=None):
        self.whole.sculpt(mesh, color, team, bones, material, self)

    def _seat(self, bone, p, n):
        _, p, n = super()._seat(bone, p, n)
        target, matrix = self.places[bone]
        return target, geometry.point(matrix, p), geometry.unit(geometry.direction(matrix, n))

    def _add(self, bone, solid, color, team):
        target, matrix = self.places[bone]
        self.whole._add(target, [tuple((p, unit(n)) for p, n in triangle) for triangle in moved(solid, matrix)], color, team)
