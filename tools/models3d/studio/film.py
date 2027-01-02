"""
Clips of a finished unit, drawn by Blender from its file in blend/ as it goes into the game: for checking poses frame by frame.
  film.py pikeman.Europe sheet out.jpg idle:0:0 idle2:1:0 attack:0:0,0.16,0.42 [yaw=35] [tall=2.6]     clip:person:seconds
  film.py pikeman.Europe gif out.gif attack:0 [yaw=35] [fps=15]
Colours of a nation: outer and inner, as the game mixes them (blue and ochre here).
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import look
from unit import BLENDS

OUTER, INNER = (0.045, 0.09, 0.30), (0.62, 0.42, 0.09)


def main(name, kind, out, *what):
    options = dict(w.split('=') for w in what if '=' in w)
    clips = [w.split(':') for w in what if '=' not in w]
    bpy.ops.wm.open_mainfile(filepath=f'{BLENDS}/{name}.blend')
    rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    people = sorted((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: o.name)
    for o in people:
        o.hide_set(False)
        if 'team' in o.data.attributes:
            m = o.data.materials[0]
            t = m.node_tree
            shader = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
            link = shader.inputs['Base Color'].links[0]
            a = t.nodes.new('ShaderNodeVertexColor')
            a.layer_name = 'dye'
            mix = t.nodes.new('ShaderNodeMix')
            mix.data_type, mix.blend_type = 'RGBA', 'MULTIPLY'
            mix.inputs[0].default_value = 1
            t.links.new(link.from_socket, mix.inputs[6])
            t.links.new(a.outputs[0], mix.inputs[7])
            t.links.new(mix.outputs[2], shader.inputs['Base Color'])
            dye = o.data.color_attributes.new('dye', 'FLOAT_COLOR', 'CORNER')
            team = [d.value for d in o.data.attributes['team'].data]
            for f in o.data.polygons:
                c = (1, 1, 1) if team[f.index] > 0.75 else OUTER if team[f.index] > 0.25 else INNER
                for i in f.loop_indices: dye.data[i].color = (*c, 1)
    from PIL import Image
    size = (int(options.get('wide', 300)), int(options.get('high', 400)))
    yaw, tall = float(options.get('yaw', 35)), float(options.get('tall', 2.5))
    up = float(options.get('up', tall / 2 - 0.12))
    frames = []
    for clip, k, *seconds in clips:
        act = bpy.data.actions[clip]
        rig.animation_data.action = act
        if act.slots: rig.animation_data.action_slot = act.slots[0]
        for i, o in enumerate(people): o.hide_render = i != int(k)
        fps = float(options.get('fps', 15))
        times = [float(x) for x in seconds[0].split(',')] if seconds else [i / fps for i in range(round(act['seconds'] * fps))]
        for t in times:
            bpy.context.scene.frame_set(round(t * 30))
            look.shoot(out + '.png', at=(0, -0.1, up), yaw=yaw, pitch=float(options.get('pitch', 20)), tall=tall, size=size, samples=int(options.get('samples', 6)))
            frames.append(Image.open(out + '.png').convert('RGB'))
    os.remove(out + '.png')
    if kind == 'gif': frames[0].save(out, save_all=True, append_images=frames[1:], duration=int(1000 / float(options.get('fps', 15))), loop=0)
    else:
        n = int(options.get('columns', 8))
        sheet = Image.new('RGB', (size[0] * min(n, len(frames)), size[1] * -(-len(frames) // n)))
        for i, f in enumerate(frames): sheet.paste(f, (size[0] * (i % n), size[1] * (i // n)))
        sheet.save(out, quality=90)


main(*sys.argv[1:])
