"""Collects coloured solids on bones and writes them as a libGDX G3DJ model."""
import json
from geometry import IDENTITY, inverse, moved, multiply, rotation, translation, unit
from rigs import HUMANOID, STAND, keyframes

METRE = 0.64  # world units; a hexagon's corner radius is 1

PLAIN, NATION1, NATION2 = 1.0, 0.5, 0.0  # vertex alpha: own colour, nation's outer colour, nation's inner colour


class Figure:
    def __init__(self, rig, size=1.0):
        """[size] scales the finished model, for things too large to stand on a tile at the size of people"""
        self.rig = rig
        self.metre = METRE * size
        self.broadside = False  # long things rest showing their side instead of their front
        self.bones = list(rig.bones)
        self.vertices, self.index, self.indices = [], {}, []

    def put(self, bone, solid, color, team=PLAIN):
        """Adds a solid given at rest. With a team colour, [color] is multiplied with it."""
        k = self.rig.shape.get(bone, (0, (1, 1, 1)))[1]
        self._add(bone, [tuple((self.rig.stylise(bone, p), unit(tuple(n[i] / k[i] for i in range(3)))) for p, n in triangle) for triangle in solid], color, team)

    def hold(self, bone, solid, color, team=PLAIN, at=IDENTITY):
        """Adds a solid placed by [at] in the idle pose, for things in the hands. They are enlarged around the hand."""
        resting = moved(moved(solid, at), inverse(self.rig.posed(bone, STAND)))
        side = -1 if bone.endswith('R') else 1
        hand = (side * 0.25, 0.87, 0.02)
        new_hand = self.rig.stylise(bone, hand)
        k = self.rig.hand_scale
        self._add(bone, [tuple((tuple(new_hand[i] + (p[i] - hand[i]) * k for i in range(3)), n) for p, n in triangle) for triangle in resting], color, team)

    def _add(self, bone, solid, color, team):
        # Painted shading, as on a miniature: light from above, dark towards the bottom and underneath
        low = min(p[1] for triangle in solid for p, _ in triangle)
        high = max(p[1] for triangle in solid for p, _ in triangle)
        depth = min(1.0, (high - low) / 0.12)  # small things stay plain
        for triangle in solid:
            corners = [p for p, _ in triangle]
            if corners[0] == corners[1] or corners[1] == corners[2] or corners[0] == corners[2]: continue
            for position, normal in triangle:
                tone = 1 + depth * (-0.30 + 0.40 * (position[1] - low) / max(high - low, 1e-6)) - 0.16 * max(0, -normal[1])
                vertex = tuple(round(c * self.metre, 4) + 0.0 for c in position) + tuple(round(c, 2) + 0.0 for c in normal) \
                    + tuple(round(min(1, c * tone), 2) for c in color) + (team, self.bones.index(bone), 1)
                if vertex not in self.index:
                    self.index[vertex] = len(self.vertices)
                    self.vertices.append(vertex)
                self.indices.append(self.index[vertex])

    def write(self, path, slots):
        """[slots]: where the unit's figures stand, in world units"""
        rig = self.rig.stylised()

        def node(bone):
            children = [node(b) for b in self.bones if rig.bones[b][0] == bone]
            out = {'id': bone, 'translation': [round(c * self.metre, 5) for c in rig.local(bone)]}
            if children: out['children'] = children
            return out

        roots = [node(b) for b in self.bones if rig.bones[b][0] is None]
        bind = [{'node': b, 'translation': [round(c * self.metre, 5) for c in rig.bones[b][1]]} for b in self.bones]
        figure = {'id': 'figure', 'parts': [{'meshpartid': 'body', 'materialid': 'plain', 'bones': bind}]}
        animations = []
        for clip in rig.clips:
            bones = []
            for bone, keys in keyframes(rig, clip).items():
                frames = []
                for seconds, turn, lift in keys:
                    frame = {'keytime': round(seconds * 1000), 'rotation': [round(c, 4) for c in turn]}
                    if lift: frame['translation'] = [round(c * self.metre, 5) for c in lift]
                    frames.append(frame)
                bones.append({'boneId': bone, 'keyframes': frames})
            animations.append({'id': clip, 'bones': bones})
        model = {
            'version': [0, 1], 'id': '',
            'meshes': [{
                'attributes': ['POSITION', 'NORMAL', 'COLOR', 'BLENDWEIGHT0'],
                'vertices': [c for vertex in self.vertices for c in vertex],
                'parts': [{'id': 'body', 'type': 'TRIANGLES', 'indices': self.indices}],
            }],
            'materials': [{'id': 'plain', 'diffuse': [1, 1, 1]}],
            'nodes': roots + [figure] + [{'id': f'slot{i}', 'translation': list(slot)} for i, slot in enumerate(slots)] + ([{'id': 'broadside'}] if self.broadside else []),
            'animations': animations,
        }
        with open(path, 'w') as file:
            json.dump(model, file, separators=(',', ':'))
            file.write('\n')
        return len(self.indices) // 3, len(self.vertices)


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
        self.size = size

    def _add(self, bone, solid, color, team):
        target, matrix = self.places[bone]
        self.whole._add(target, [tuple((p, unit(n)) for p, n in triangle) for triangle in moved(solid, matrix)], color, team)
