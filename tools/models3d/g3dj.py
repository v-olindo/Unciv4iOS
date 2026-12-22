"""Collects coloured solids on bones and writes them as a libGDX G3DJ model."""
import json
from geometry import IDENTITY, inverse, moved
from rigs import STAND, keyframes

METRE = 0.46  # world units; a hexagon's corner radius is 1

PLAIN, NATION1, NATION2 = 1.0, 0.5, 0.0  # vertex alpha: own colour, nation's outer colour, nation's inner colour


class Figure:
    def __init__(self, rig):
        self.rig = rig
        self.bones = list(rig.bones)
        self.vertices, self.index, self.indices = [], {}, []

    def put(self, bone, solid, color, team=PLAIN):
        """Adds a solid given at rest. With a team colour, [color] is multiplied with it."""
        for triangle in solid:
            for position, normal in triangle:
                vertex = tuple(round(c * METRE, 4) + 0.0 for c in position) + tuple(round(c, 2) + 0.0 for c in normal) \
                    + tuple(round(c, 3) for c in color) + (team, self.bones.index(bone), 1)
                if vertex not in self.index:
                    self.index[vertex] = len(self.vertices)
                    self.vertices.append(vertex)
                self.indices.append(self.index[vertex])

    def hold(self, bone, solid, color, team=PLAIN, at=IDENTITY):
        """Adds a solid placed by [at] in the idle pose"""
        self.put(bone, moved(moved(solid, at), inverse(self.rig.posed(bone, STAND))), color, team)

    def write(self, path, slots):
        """[slots]: where the unit's figures stand, in world units"""
        def node(bone):
            children = [node(b) for b in self.bones if self.rig.bones[b][0] == bone]
            out = {'id': bone, 'translation': [round(c * METRE, 5) for c in self.rig.local(bone)]}
            if children: out['children'] = children
            return out

        roots = [node(b) for b in self.bones if self.rig.bones[b][0] is None]
        bind = [{'node': b, 'translation': [round(c * METRE, 5) for c in self.rig.bones[b][1]]} for b in self.bones]
        figure = {'id': 'figure', 'parts': [{'meshpartid': 'body', 'materialid': 'plain', 'bones': bind}]}
        animations = []
        for clip in self.rig.clips:
            bones = []
            for bone, keys in keyframes(self.rig, clip).items():
                frames = []
                for seconds, turn, lift in keys:
                    frame = {'keytime': round(seconds * 1000), 'rotation': [round(c, 4) for c in turn]}
                    if lift: frame['translation'] = [round(c * METRE, 5) for c in lift]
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
            'nodes': roots + [figure] + [{'id': f'slot{i}', 'translation': list(slot)} for i, slot in enumerate(slots)],
            'animations': animations,
        }
        with open(path, 'w') as file:
            json.dump(model, file, separators=(',', ':'))
            file.write('\n')
        return len(self.indices) // 3, len(self.vertices)
