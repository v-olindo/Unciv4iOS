"""
What machines are made of, added to the lists the exporter and the shader know (matter.py, export.py), without changing those.
The game paints a worn pattern on wood and leather of its own, which would grey what was baked. So things with pictures are of the kind `paint`, which has none, with a roughness of their own.
"""
import os
import sys
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import export
import matter

# Scale, rust and paint on iron do not mirror as bare metal does; only bronze is left bare.
# name: (roughness, metal, kind of the shader for the mesh with pictures, kind for afar)
MORE = {
    'timber': (0.81, False, 5, 2), 'forged': (0.50, False, 5, 5), 'gunmetal': (0.38, True, 3, 3), 'armour': (0.62, False, 5, 5), 'tracks': (0.44, False, 5, 5),
    'rubber': (0.88, False, 5, 2), 'hemp': (0.92, False, 5, 2), 'canvas': (0.92, False, 5, 0), 'rock': (0.88, False, 5, 5), 'black': (0.94, False, 5, 5), 'glass': (0.13, False, 5, 5),
    'coachwork': (0.50, False, 5, 2), 'rawhide': (0.75, False, 5, 2), 'dyed': (0.90, False, 5, 0),
}
for _name, (_rough, _metal, _near, _far) in MORE.items():
    matter.KINDS[_name] = (_rough, _metal, None)
    export.SORTS[_name] = _near
    matter.KINDS[_name + ' afar'] = (_rough, _metal, None)
    export.SORTS[_name + ' afar'] = _far


def afar(kind): return kind + ' afar' if kind in MORE else kind
