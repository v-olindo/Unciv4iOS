"""
Looks at the clips of a finished machine without the game: blender/bin/python studio/film.py onager out.jpg attack 8 [yaw] [pitch] [first second] [last second]
Moments of a clip side by side, the near mesh with the colours of its corners, the nation's colour a dull red. film.py onager out.gif attack 0 makes a film instead.
"""
import math
import os
import subprocess
import sys
import tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

NATION = np.array(((1.0, 1.0, 1.0), (0.55, 0.12, 0.10), (1, 1, 1)))


def posed(d, clip, second, kind='near'):
    times = d['times_' + clip]
    i = int(np.clip(np.searchsorted(times, second), 1, len(times) - 1))
    w = float(np.clip((second - times[i - 1]) / max(1e-6, times[i] - times[i - 1]), 0, 1))
    turns = d['turns_' + clip][i - 1] * (1 - w) + d['turns_' + clip][i] * w
    at = d['at_' + clip][i - 1] * (1 - w) + d['at_' + clip][i] * w
    p, b, k = d[kind + '_places'], d[kind + '_bones'], d[kind + '_weight'][:, None]
    def moved(j): return np.einsum('nij,nj->ni', turns[j], p - d['rest'][j]) + at[j]
    return moved(b[:, 0]) * k + moved(b[:, 1]) * (1 - k)


def dressed(m, picture, team):
    """The near mesh as the game draws it from close up: its picture, its relief (slopes, shade, roughness) and the colour of the nation where it is worn"""
    import bpy
    tree = m.node_tree
    shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    def image(suffix, space):
        n = tree.nodes.new('ShaderNodeTexImage')
        n.image = bpy.data.images.load(f'{picture}-{suffix}.png')
        n.image.colorspace_settings.name = space
        return n.outputs[0]
    def mixed(a, b, k, how='MIX'):
        n = tree.nodes.new('ShaderNodeMix')
        n.data_type, n.blend_type = 'RGBA', how
        tree.links.new(a, n.inputs[6])
        for v, i in ((b, 7), (k, 0)):
            if isinstance(v, (tuple, float)): n.inputs[i].default_value = v
            else: tree.links.new(v, n.inputs[i])
        return n.outputs[2]
    parts = tree.nodes.new('ShaderNodeSeparateColor')
    relief = image('relief', 'Non-Color')
    tree.links.new(relief, parts.inputs[0])
    hollow = tree.nodes.new('ShaderNodeCombineColor')
    for i in range(3): tree.links.new(parts.outputs[2], hollow.inputs[i])
    worn = tree.nodes.new('ShaderNodeVertexColor')
    worn.layer_name = 'worn'
    color = mixed(image('picture', 'sRGB'), worn.outputs[0], 1.0, 'MULTIPLY')
    tree.links.new(mixed(color, hollow.outputs[0], 0.7, 'MULTIPLY'), shader.inputs['Base Color'])
    slopes = tree.nodes.new('ShaderNodeCombineColor')
    for i in range(2): tree.links.new(parts.outputs[i], slopes.inputs[i])
    slopes.inputs[2].default_value = 1.0
    bend = tree.nodes.new('ShaderNodeNormalMap')
    tree.links.new(slopes.outputs[0], bend.inputs['Color'])
    tree.links.new(bend.outputs[0], shader.inputs['Normal'])
    tree.links.new(image('rough', 'Non-Color'), shader.inputs['Roughness'])


def scene(d, kind, picture=None):
    """(mesh object whose points can be set). [picture]: where its pictures are, <work>/<name>, or the colours of its corners are taken"""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    t = d[kind + '_triangles']
    mesh = bpy.data.meshes.new('film')
    flat = d[kind + '_places']
    mesh.from_pydata(np.stack((flat[:, 0], -flat[:, 2], flat[:, 1]), 1).tolist(), [], t.tolist())
    thing = bpy.data.objects.new('film', mesh)
    bpy.context.scene.collection.objects.link(thing)
    team = d[kind + '_team']
    c = d[kind + '_colors'] ** 2
    c = np.where((team == 1)[:, None], c * (0.42, 0.07, 0.06), np.where((team == 0)[:, None], c * (0.75, 0.70, 0.60), c))
    layer = mesh.color_attributes.new('color', 'FLOAT_COLOR', 'POINT')
    layer.data.foreach_set('color', np.concatenate((c, np.ones((len(c), 1))), 1).astype(np.float32).ravel())
    m = bpy.data.materials.new('film')
    m.use_nodes = True
    shader = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Roughness'].default_value = 0.7
    n = m.node_tree.nodes.new('ShaderNodeVertexColor')
    n.layer_name = 'color'
    m.node_tree.links.new(n.outputs[0], shader.inputs['Base Color'])
    mesh.materials.append(m)
    if picture and kind == 'near' and 'near_uv' in d:
        worn = np.where((team == 1)[:, None], (0.42, 0.07, 0.06), np.where((team == 0)[:, None], (0.75, 0.70, 0.60), 1.0))
        layer = mesh.color_attributes.new('worn', 'FLOAT_COLOR', 'POINT')
        layer.data.foreach_set('color', np.concatenate((worn, np.ones((len(c), 1))), 1).astype(np.float32).ravel())
        mesh.uv_layers.new(name='uv').data.foreach_set('uv', d['near_uv'][t.ravel()].astype(np.float32).ravel())
        mesh.shade_smooth()
        dressed(m, picture, team)
    import bmesh
    import craft
    b = bmesh.new()
    bmesh.ops.create_grid(b, x_segments=1, y_segments=1, size=100)
    g = bpy.data.materials.new('ground')
    g.use_nodes = True
    next(n for n in g.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (0.16, 0.19, 0.08, 1)
    craft.from_bmesh(b, 'ground', g)
    return thing


def main(name, out, clip, count, yaw=40, pitch=18, first=None, last=None, kind='near', size=(420, 330), part=None):
    import bpy
    import look
    work = os.environ.get('STUDIO_WORK') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work')
    d = dict(np.load(f'{work}/{name}-film.npz'))
    times = d['times_' + clip]
    first, last = times[0] if first is None else first, times[-1] if last is None else last
    is_film = out.endswith('.gif')
    moments = list(np.arange(first, last, 0.08)) if is_film else list(np.linspace(first, last, count))
    folder = part or tempfile.mkdtemp()
    idle = posed(d, 'idle', 0, kind)
    away = idle[(np.linalg.norm(idle, axis=1) < 3) & (idle[:, 1] > -0.1)]  # not what waits under the ground
    lo, hi = away.min(0), away.max(0)
    thing = scene(d, kind)
    tall = max((hi[1] - lo[1]) * 1.55, np.linalg.norm((hi - lo)[[0, 2]]) * 1.02 * size[1] / size[0])
    which = range(len(moments)) if part is None else range(int(os.environ['PART']), len(moments), 4)
    for i in which:
        p = posed(d, clip, moments[i], kind)
        thing.data.vertices.foreach_set('co', np.stack((p[:, 0], -p[:, 2], p[:, 1]), 1).astype(np.float32).ravel())
        thing.data.update()
        look.shoot(f'{folder}/{i:03}.png', at=((lo[0] + hi[0]) / 2, -(lo[2] + hi[2]) / 2, tall * 0.40), yaw=yaw, pitch=pitch, tall=tall, size=size, samples=5)
    return folder, len(moments), is_film


if __name__ == '__main__':
    name, out, clip, count = sys.argv[1:4] + [int(sys.argv[4])]
    more = [float(v) for v in sys.argv[5:9]]
    if 'PART' in os.environ: main(name, out, clip, count, *more, part=os.environ['FOLDER'])
    else:
        folder = tempfile.mkdtemp()
        runs = [subprocess.Popen([sys.executable, __file__, *sys.argv[1:]], env=dict(os.environ, PART=str(i), FOLDER=folder), stdout=subprocess.DEVNULL) for i in range(4)]
        for r in runs: r.wait()
        if out.endswith('.gif'): subprocess.run(['ffmpeg', '-v', 'error', '-y', '-r', '12.5', '-i', f'{folder}/%03d.png', '-vf', 'split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=none', out])
        else: subprocess.run(f'montage {folder}/*.png -tile {min(4, count)}x -geometry +2+2 {out}', shell=True)
        print(out)
