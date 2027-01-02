"""
Gaits beside the plates of Muybridge: the horse from its right side, every hair of it, as many moments as the plate has, the ground going by.
    blender/bin/python studio/horse_proof.py <folder> gallop 16 [part] [parts]      then, when all parts are there:   ... <folder> gallop 16 join <plate.jpg> columns rows first
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import daylight
import horse
import horse_gaits
import horse_rig


def frames(folder, gait, count, part=0, parts=1, coat='bay', build='remount'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    h = horse.Horse(coat, build, mane='short', tail='long', white=(0, 0, 0.2, 0), blaze=0.3, rough=0.25)
    camera = daylight.stage(10)
    plane = next(o for o in bpy.data.objects if o.name.startswith('Plane'))
    m = plane.data.materials[0]
    tree = m.node_tree
    place, marks = tree.nodes.new('ShaderNodeTexCoord'), tree.nodes.new('ShaderNodeTexChecker')
    marks.inputs['Scale'].default_value, marks.inputs['Color1'].default_value, marks.inputs['Color2'].default_value = 2.0, (0.26, 0.22, 0.165, 1), (0.215, 0.18, 0.135, 1)
    tree.links.new(place.outputs['Object'], marks.inputs['Vector'])
    tree.links.new(marks.outputs[0], tree.nodes['Principled BSDF'].inputs['Base Color'])
    poser = horse_rig.Poser(h.rig)
    for i in range(part, count, parts):
        picture = os.path.join(folder, f'{gait}-{i:02d}.jpg')
        if os.path.exists(picture): continue
        for c in list(bpy.data.hair_curves): bpy.data.hair_curves.remove(c)  # and what shows them, or memory fills with the hair of every frame
        horse_gaits.pose(poser, gait, i / count)
        h.posed(450000)
        plane.location.y = (i / count * horse_gaits.GAITS[gait]['stride'] * h.size) % 1.0
        daylight.shoot(camera, picture, 0, -0.42, 0.92, -90, 2, 3.1, (620, 460))


def join(folder, gait, count, plate, columns, rows, first):
    """A GIF: above the plate's frame, below the same moment here. [first]: the plate's frame, from 1, in which the first hoof lands"""
    from PIL import Image
    sheet = Image.open(plate).convert('RGB')
    w, h = sheet.size
    out = []
    for i in range(count):
        k = (first - 1 + i) % (columns * rows)
        box = (w * (k % columns) / columns, h * (k // columns) / rows, w * (k % columns + 1) / columns, h * (k // columns + 1) / rows)
        above = sheet.crop([round(x) for x in box])
        above = above.resize((620, round(620 * above.size[1] / above.size[0])), Image.LANCZOS)
        mine = Image.open(os.path.join(folder, f'{gait}-{i:02d}.jpg'))
        both = Image.new('RGB', (620, above.size[1] + mine.size[1]))
        both.paste(above, (0, 0))
        both.paste(mine, (0, above.size[1]))
        out.append(both.convert('P', palette=Image.ADAPTIVE, colors=128))
    out[0].save(os.path.join(folder, f'gait-{gait}.gif'), save_all=True, append_images=out[1:], duration=90, loop=0, optimize=True)


if __name__ == '__main__':
    folder, gait, count = sys.argv[1], sys.argv[2], int(sys.argv[3])
    if len(sys.argv) > 4 and sys.argv[4] == 'join': join(folder, gait, count, sys.argv[5], *(int(a) for a in sys.argv[6:9]))
    else: frames(folder, gait, count, *(int(a) for a in sys.argv[4:6]))
