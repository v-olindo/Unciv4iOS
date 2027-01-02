"""Pictures of what is in the scene, drawn by Cycles on the processor"""
import math
import bpy
from mathutils import Vector


def sky():
    scene = bpy.context.scene
    if scene.world: return
    scene.world = bpy.data.worlds.new('sky')
    scene.world.use_nodes = True
    back = scene.world.node_tree.nodes.get('Background') or scene.world.node_tree.nodes.new('ShaderNodeBackground')
    back.inputs[0].default_value, back.inputs[1].default_value = (0.50, 0.60, 0.75, 1), 0.7
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy, sun.data.angle, sun.data.color = 3.6, 0.03, (1.0, 0.90, 0.76)
    sun.rotation_euler = (math.radians(48), 0, math.radians(38))
    scene.collection.objects.link(sun)


def shoot(path, at=(0, 0, 0.95), yaw=25, pitch=8, tall=2.1, size=(500, 800), samples=24, flat=False):
    """[at]: middle of the picture, [tall]: metres from its bottom to its top, [yaw]: 0 from the front"""
    sky()
    scene = bpy.context.scene
    camera = scene.camera or bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
    if not scene.camera:
        scene.collection.objects.link(camera)
        scene.camera = camera
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = tall * max(1.0, size[0] / size[1])
    a, b = math.radians(yaw), math.radians(pitch)
    away = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))
    camera.location = Vector(at) + away * 10
    camera.rotation_euler = away.to_track_quat('Z', 'Y').to_euler()
    r = scene.render
    r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath = 'CYCLES', *size, 100, path
    r.image_settings.file_format = 'JPEG' if path.endswith('jpg') else 'PNG'
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.device = samples, True, 'CPU'
    scene.view_settings.view_transform = 'Standard'
    bpy.ops.render.render(write_still=True)
