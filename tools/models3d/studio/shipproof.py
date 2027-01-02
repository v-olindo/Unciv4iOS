"""
Large studio pictures of a ship, to be put beside photographs: shipproof.py <name> <out.jpg> <yaw:pitch:metres:x:y:z[:millimetres]> [high|low] [width height samples]
[yaw] 0 looks at the bow, 90 at the port side; [metres]: how much of her is seen from top to bottom at the place x, y, z; [millimetres]: of the lens, 50 if nothing is said, 0 for no perspective.
high: as modelled (after `shipyard.py <name> look`), with the nation's colours and metal as metal; low: what the phone draws. Light and mirrored sky come from $SKY, an HDRI of Poly Haven (CC0), which is not kept here.
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import shiplook
from shipyard import BLENDS, WORK

SKY = os.environ.get('SKY') or os.path.expanduser('~/refs/hdri/sky.hdr')


def light(strength=1.0, turn=float(os.environ.get("SUN", 205))):
    scene = bpy.context.scene
    world = scene.world = bpy.data.worlds.new('proof')
    world.use_nodes = True
    t = world.node_tree
    back = next(n for n in t.nodes if n.type == 'BACKGROUND')
    image, place, turned = t.nodes.new('ShaderNodeTexEnvironment'), t.nodes.new('ShaderNodeTexCoord'), t.nodes.new('ShaderNodeMapping')
    image.image = bpy.data.images.load(SKY)
    turned.inputs['Rotation'].default_value = (0, 0, math.radians(turn))
    t.links.new(place.outputs['Generated'], turned.inputs[0])
    t.links.new(turned.outputs[0], image.inputs[0])
    t.links.new(image.outputs[0], back.inputs[0])
    back.inputs[1].default_value = strength


def main(name, out, view, kind='high', width=1600, height=1000, samples=64):
    width, height = int(width), int(height)
    bpy.ops.wm.open_mainfile(filepath=f'{WORK}/{name}.blend' if kind == 'high' else f'{BLENDS}/{name}.blend')
    scene = bpy.context.scene
    if kind == 'high':
        for o in bpy.data.objects:
            if o.type == 'MESH': o.hide_render = not o.get('whole')
        for m in bpy.data.materials:
            if any(w in m.name for w in ('bronze', 'iron', 'gold', 'steel')) and m.node_tree:
                for n in m.node_tree.nodes:
                    if n.type == 'BSDF_PRINCIPLED': n.inputs['Metallic'].default_value = 1.0
    for o in list(bpy.data.objects):
        if o.type == 'LIGHT': bpy.data.objects.remove(o)
    shiplook.water()
    light()
    yaw, pitch, tall, x, y, z, *lens = (float(v) for v in view.split(':'))
    lens = lens[0] if lens else 50
    camera = bpy.data.objects.new('proof', bpy.data.cameras.new('proof'))
    scene.collection.objects.link(camera)
    scene.camera = camera
    a, b = math.radians(yaw), math.radians(pitch)
    away = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))
    camera.data.clip_end = 2000
    if lens:
        camera.data.lens, camera.data.sensor_width = lens, 36
        far = tall * (width / height) / 36 * lens
    else:
        camera.data.type, camera.data.ortho_scale, far = 'ORTHO', tall * max(1, width / height), 150
    camera.location, camera.rotation_euler = Vector((x, y, z)) + away * far, away.to_track_quat('Z', 'Y').to_euler()
    if camera.location.z < 0.4: camera.location.z = 0.4
    r = scene.render
    r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath = 'CYCLES', int(width), int(height), 100, out
    r.image_settings.file_format = 'JPEG'
    r.image_settings.quality = 90
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.device = int(samples), True, 'CPU'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__': main(*sys.argv[1:])
