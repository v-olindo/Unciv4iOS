"""
Pictures of a machine as it was built and as the game gets it: blender/bin/python studio/mproof.py catapult out-folder [views, such as 35,90,215] [kinds: tall,near,corners,far,wires]
Draws each in a process of its own if called without kinds: quicker on several cores.
"""
import math
import os
import subprocess
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

KINDS = ('tall', 'near', 'corners', 'far', 'wires')


def colored(name, places, triangles, loops, normals, colors=None, uv=None, picture=None, relief=None, wire=False):
    import bpy
    import numpy as np
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(places.tolist(), [], triangles.tolist())
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(thing)
    flat = loops.ravel()
    mesh.polygons.foreach_set('use_smooth', [True] * len(mesh.polygons))
    mesh.normals_split_custom_set(normals[flat].tolist())
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    tree = m.node_tree
    shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Roughness'].default_value = 0.62
    if picture is not None:
        mesh.uv_layers.new(name='atlas').data.foreach_set('uv', uv[flat].astype(np.float32).ravel())
        for data, space, to in ((picture, 'sRGB', 'Base Color'), (relief, 'Non-Color', 'Normal')):
            side = data.shape[0]
            image = bpy.data.images.new(f'{name} {to}', data.shape[1], side)
            image.colorspace_settings.name = space
            image.pixels.foreach_set(np.concatenate((data, np.ones((*data.shape[:2], 1))), 2).astype(np.float32).ravel())
            n = tree.nodes.new('ShaderNodeTexImage')
            n.image = image
            if to == 'Normal':
                b = tree.nodes.new('ShaderNodeNormalMap')
                tree.links.new(n.outputs[0], b.inputs['Color'])
                tree.links.new(b.outputs[0], shader.inputs['Normal'])
            else: tree.links.new(n.outputs[0], shader.inputs['Base Color'])
    elif colors is not None:
        layer = mesh.color_attributes.new('color', 'FLOAT_COLOR', 'CORNER')
        c = np.ones((len(flat), 4), np.float32)
        c[:, :3] = colors[flat] ** 2  # stored as square roots of light
        layer.data.foreach_set('color', c.ravel())
        n = tree.nodes.new('ShaderNodeVertexColor')
        n.layer_name = 'color'
        tree.links.new(n.outputs[0], shader.inputs['Base Color'])
    if wire:
        shader.inputs['Base Color'].default_value = (0.55, 0.57, 0.60, 1)
        w = tree.nodes.new('ShaderNodeWireframe')
        w.use_pixel_size = True
        w.inputs[0].default_value = 1.1
        mix = tree.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.inputs[6].default_value, mix.inputs[7].default_value = (0.55, 0.57, 0.60, 1), (0.02, 0.03, 0.05, 1)
        tree.links.new(w.outputs[0], mix.inputs[0])
        tree.links.new(mix.outputs[2], shader.inputs['Base Color'])
    mesh.materials.append(m)
    return thing


def draw(name, out, views, kind, size=(int(os.environ.get('PROOF', 760)), int(os.environ.get('PROOF', 760)) * 18 // 25), samples=10, pitch=14):
    import bpy
    import numpy as np
    import bmesh
    import craft
    import look
    from mathutils import Vector
    work = os.environ.get('STUDIO_WORK') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work')
    d = None if kind == 'tall' else np.load(f'{work}/{name}-body.npz')
    if kind == 'tall':
        bpy.ops.wm.open_mainfile(filepath=f'{work}/{name}-tall.blend')
        for o in bpy.data.objects:
            # Neither the low ones nor what waits under the ground, such as ropes for hauling
            if o.type == 'MESH' and (not o.data.materials or all((o.matrix_world @ Vector(c)).z < -0.3 for c in o.bound_box)): o.hide_render = True
        places = [o.matrix_world @ v.co for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render for v in list(o.data.vertices)[::7]]
        lo, hi = np.min([p[:] for p in places], 0), np.max([p[:] for p in places], 0)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        import unit
        k = 'far' if kind == 'far' else 'near'
        above = d['near_places'][d['near_places'][:, 2] > -0.1]
        lo, hi = above.min(0), above.max(0)
        common = (d[k + '_places'], d[k + '_triangles'], d[k + '_loops'], d[k + '_normals'])
        if kind == 'near': colored(name, *common, uv=d['near_uv'], picture=d['colour'] * np.sqrt(0.3 + 0.7 * d['hollow']), relief=d['normal'])
        elif kind == 'wires': colored(name, *common, wire=True)
        else: colored(name, *common, colors=d['far_colors'] if kind == 'far' else unit.corner_colors(d))
    b = bmesh.new()
    bmesh.ops.create_grid(b, x_segments=1, y_segments=1, size=200)
    ground = craft.from_bmesh(b, 'ground', None)
    m = bpy.data.materials.new('ground')
    m.use_nodes = True
    next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (0.20, 0.21, 0.17, 1)
    ground.data.materials.append(m)
    long = float(np.linalg.norm(hi[:2] - lo[:2]))
    for v in views:
        up = pitch if v < 360 else 88
        look.shoot(f'{out}/{name}-{kind}-{v}.png', at=tuple((lo + hi) / 2), yaw=v % 360, pitch=up, tall=max(long * size[1] / size[0] * 1.02, (hi[2] - lo[2]) * 1.25), size=size, samples=samples)


if __name__ == '__main__':
    name, out = sys.argv[1:3]
    os.makedirs(out, exist_ok=True)
    views = [int(v) for v in (sys.argv[3] if len(sys.argv) > 3 else '35,90,215').split(',')]
    kinds = sys.argv[4].split(',') if len(sys.argv) > 4 else KINDS
    if len(kinds) == 1: draw(name, out, views, kinds[0])
    else:
        runs = [subprocess.Popen([sys.executable, __file__, name, out, ','.join(map(str, views)), k], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE) for k in kinds]
        for k, r in zip(kinds, runs):
            e = r.communicate()[1].decode()
            if r.returncode: print(k, e[-1500:])
        subprocess.run(['montage', *[f'{out}/{name}-{k}-{v}.png' for k in kinds for v in views], '-tile', f'{len(views)}x', '-geometry', '+4+4', f'{out}/{name}-sheet.jpg'])
        print(f'{out}/{name}-sheet.jpg')
