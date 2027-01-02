"""Pictures of a person for the records: as modelled, as the phone gets it, its wires, and the baked atlas. proof.py warrior 0 out.jpg"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
import look
import unit
from mathutils import Matrix
from unit import WORK


def main(name, k, out):
    bpy.ops.wm.open_mainfile(filepath=f'{WORK}/{name}{k}-low.blend')
    d = np.load(f'{WORK}/{name}{k}.npz')
    low = bpy.data.objects['low']
    rest = [o for o in bpy.data.objects if o.type == 'MESH']
    away = next(o for o in rest if o.name.startswith('low.'))
    def show(*things):
        for o in rest: o.hide_render = o not in things
    bpy.context.scene.world = None  # with the light of look.py
    frame = dict(getattr(unit.load(name), 'FRAME', {}))  # how look.shoot has to stand
    size = frame.pop('size', (420, 620))  # of a picture
    tall = []
    for o in [o for o in rest if o not in (low, away) and not o.name.startswith('low') and 'sheet' not in o.name and any(o.data.materials)]:  # helpers have no look
        if 'copies' not in o:
            tall.append(o)
            continue
        numbers = list(o['copies'])
        for i in range(0, len(numbers), 16):  # somebody who is modelled once and stands in many places
            twin = bpy.data.objects.new(o.name, o.data)
            twin.matrix_world = Matrix([numbers[i + 4 * r:i + 4 * r + 4] for r in range(4)])
            bpy.context.scene.collection.objects.link(twin)
            tall.append(twin)
    rest += [o for o in tall if o not in rest]
    show(*tall)
    look.shoot(out + '-1.png', **{'yaw': 30, **frame}, size=size, samples=12)
    m = bpy.data.materials.new('game')
    m.use_nodes = True
    t = m.node_tree
    shader = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Roughness'].default_value = 0.7
    for key, space in (('colour', 'sRGB'), ('normal', 'Non-Color')):
        side = d[key].shape[0]
        image = bpy.data.images.new(key + ' proof', side, side)
        image.colorspace_settings.name = space
        image.pixels.foreach_set(np.concatenate((d[key], np.ones((side, side, 1), np.float32)), 2).astype(np.float32).ravel())
        n = t.nodes.new('ShaderNodeTexImage')
        n.image = image
        if key == 'colour': t.links.new(n.outputs[0], shader.inputs['Base Color'])
        else:
            b = t.nodes.new('ShaderNodeNormalMap')
            t.links.new(n.outputs[0], b.inputs['Color'])
            t.links.new(b.outputs[0], shader.inputs['Normal'])
    low.data.materials.clear()
    low.data.materials.append(m)
    low.data.polygons.foreach_set('material_index', [0] * len(low.data.polygons))
    show(low)
    look.shoot(out + '-2.png', **{'yaw': 30, **frame}, size=size, samples=12)
    for thing, n in ((low, 3), (away, 4)):
        clay, line = bpy.data.materials.new('clay'), bpy.data.materials.new('line')
        for x, c in ((clay, 0.62), (line, 0.02)):
            x.use_nodes = True
            next(q for q in x.node_tree.nodes if q.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (c, c, c, 1)
        thing.data.materials.clear()
        thing.data.materials.append(clay)
        thing.data.materials.append(line)
        thing.data.polygons.foreach_set('material_index', [0] * len(thing.data.polygons))
        w = thing.modifiers.new('wire', 'WIREFRAME')
        w.thickness, w.use_replace, w.material_offset, w.offset = 0.0016 if n == 3 else 0.003, False, 1, 1
        show(thing)
        look.shoot(f'{out}-{n}.png', **{'yaw': 30, **frame}, size=size, samples=12)
    from PIL import Image
    sheet = Image.new('RGB', (4 * size[0] + 620, size[1]))
    for i in range(4): sheet.paste(Image.open(f'{out}-{i + 1}.png').convert('RGB'), (i * size[0], 0))
    for i, key in enumerate(('colour', 'normal', 'hollow')):
        sheet.paste(Image.fromarray((np.clip(d[key][::-1], 0, 1) * 255).astype(np.uint8)).resize((310, 310)), (4 * size[0] + 310 * (i % 2), 310 * (i // 2)))
        os.remove(f'{out}-{i + 1}.png')
    os.remove(f'{out}-4.png')
    sheet.save(out)


main(sys.argv[1], int(sys.argv[2]), sys.argv[3])
