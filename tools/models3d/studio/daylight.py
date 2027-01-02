"""
Pictures in real daylight, to stand beside photographs: a sky of Poly Haven (CC0, fetched once) as the only light, a plain ground of colour behind, a long lens, strands as strands and metal as metal.
    import daylight; cam = daylight.stage(); daylight.shoot(cam, path, x, y, z, around, above, wide, (1200, 900))
"""
import math
import os
import urllib.request
import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
SKY = 'kloofendal_48d_partly_cloudy_puresky'  # by Greg Zaal and Jarod Guest
SUN = -34  # where its sun stands in the picture, degrees


def _sky(name=SKY, size='1k'):
    path = os.path.join(HERE, 'data', f'{name}_{size}.hdr')
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        ask = urllib.request.Request(f'https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/{size}/{name}_{size}.hdr', headers={'User-Agent': 'asset-fetch/1.0'})
        with urllib.request.urlopen(ask) as answer, open(path, 'wb') as out: out.write(answer.read())
    return path


def outdoors(name, size='4k', strength=1.0):
    """Another place of Poly Haven, seen behind as well"""
    global SUN
    tree = bpy.context.scene.world.node_tree
    sky = next(n for n in tree.nodes if n.type == 'TEX_ENVIRONMENT')
    sky.image = bpy.data.images.load(_sky(name, size))
    w, h = sky.image.size
    light = np.empty(w * h * 4, np.float32)
    sky.image.pixels.foreach_get(light)
    SUN = -(int(light.reshape(h, w, 4)[:, :, :3].sum(2).argmax()) % w / w - 0.5) * 360
    tree.nodes['Background'].inputs[1].default_value = strength
    tree.links.new(tree.nodes['Background'].outputs[0], next(n for n in tree.nodes if n.type == 'OUTPUT_WORLD').inputs[0])


def sun(angle):
    """Where it comes from, on the plan: -90 from ahead of what looks along -y, 0 from its left, 180 from its right"""
    bpy.context.scene.world.node_tree.nodes['Mapping'].inputs['Rotation'].default_value = (0, 0, math.radians(SUN - angle))


def stage(samples=48, strength=1.25, behind=(0.36, 0.40, 0.44), ground=True):
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new('sky')
    scene.world.use_nodes = True
    tree = scene.world.node_tree
    new, link = tree.nodes.new, tree.links.new
    light, plain = tree.nodes['Background'], new('ShaderNodeBackground')
    place, turn, sky, ray, mix = (new('ShaderNode' + n) for n in ('TexCoord', 'Mapping', 'TexEnvironment', 'LightPath', 'MixShader'))
    sky.image = bpy.data.images.load(_sky())
    light.inputs[1].default_value = strength
    plain.inputs[0].default_value = (*behind, 1)
    for a, b in ((place.outputs['Generated'], turn.inputs[0]), (turn.outputs[0], sky.inputs[0]), (sky.outputs[0], light.inputs[0]), (ray.outputs['Is Camera Ray'], mix.inputs[0]), (light.outputs[0], mix.inputs[1]),
                 (plain.outputs[0], mix.inputs[2]), (mix.outputs[0], next(n for n in tree.nodes if n.type == 'OUTPUT_WORLD').inputs[0])): link(a, b)
    if ground:  # light comes back from trodden earth, and shadow falls on it
        bpy.ops.mesh.primitive_plane_add(size=14)
        m = bpy.data.materials.new('earth')
        m.use_nodes = True
        m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value, m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = (0.24, 0.20, 0.15, 1), 1.0
        bpy.context.object.data.materials.append(m)
    camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
    camera.data.lens, camera.data.clip_start, camera.data.clip_end = 85, 0.01, 100
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.engine, scene.cycles.samples, scene.cycles.use_denoising = 'CYCLES', samples, True
    scene.cycles.max_bounces, scene.cycles.transparent_max_bounces, scene.cycles_curves.shape = 6, 16, 'RIBBONS'
    scene.view_settings.view_transform, scene.view_settings.look = 'AgX', 'AgX - Medium High Contrast'
    scene.render.image_settings.file_format, scene.render.image_settings.quality, scene.render.use_persistent_data = 'JPEG', 93, True
    import saddlery
    saddlery.gleam()
    for o in bpy.data.objects:
        if o.get('bake only'): o.hide_render = True
    return camera


def shoot(camera, path, x, y, z, around, above, wide, size=(1000, 800), light=None):
    """Of [wide] metres around a place, from [around] (0: from ahead, 90: from its left, -90: from its right) and [above], degrees; [light]: as sun(), or over the shoulder of whoever looks"""
    a, e = math.radians(around), math.radians(above)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    sun(light if light is not None else around - 90 - math.copysign(38, around) if abs(around) > 110 else -50 if around >= 0 else -130)
    camera.location = Vector((x, y, z)) + d * (wide * camera.data.lens / 36)
    camera.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    render = bpy.context.scene.render
    render.resolution_x, render.resolution_y = size
    render.filepath = path
    bpy.ops.render.render(write_still=True)
