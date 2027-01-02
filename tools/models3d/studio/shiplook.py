"""
Pictures of a ship: shiplook.py <name> <out.jpg> [high|low|wire|check] [views: side,bow,stern,top,quarter,front,astern or yaw:pitch:metres:x:y:z] [pose: clip:second]
high: as modelled (work folder, after `shipyard.py <name> look`); low: what the phone draws, from blend/; wire: its triangles. Water is a flat dark plane, as in the game.
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import look
from shipyard import BLENDS, WORK

VIEWS = {'side': (90, 3), 'bow': (38, 14), 'stern': (142, 16), 'top': (90, 78), 'quarter': (52, 30), 'front': (0, 6), 'astern': (180, 8), 'game': (60, 44)}


def water(size=300):
    import bmesh
    b = bmesh.new()
    bmesh.ops.create_grid(b, x_segments=1, y_segments=1, size=size)
    mesh = bpy.data.meshes.new('sea')
    b.to_mesh(mesh)
    sea = bpy.data.objects.new('sea', mesh)
    bpy.context.scene.collection.objects.link(sea)
    m = bpy.data.materials.new('sea')
    m.use_nodes = True
    t = m.node_tree
    shader = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Base Color'].default_value, shader.inputs['Roughness'].default_value = (0.005, 0.034, 0.040, 1), 0.07
    noise, bump = t.nodes.new('ShaderNodeTexNoise'), t.nodes.new('ShaderNodeBump')
    noise.inputs['Scale'].default_value, noise.inputs['Detail'].default_value = 0.35, 6
    place = t.nodes.new('ShaderNodeTexCoord')
    t.links.new(place.outputs['Object'], noise.inputs['Vector'])
    t.links.new(noise.outputs[0], bump.inputs['Height'])
    bump.inputs['Distance'].default_value = 0.35
    # Ripples on the swell, so that what is mirrored is broken
    fine, over = t.nodes.new('ShaderNodeTexNoise'), t.nodes.new('ShaderNodeBump')
    fine.inputs['Scale'].default_value, fine.inputs['Detail'].default_value = 2.4, 5
    t.links.new(place.outputs['Object'], fine.inputs['Vector'])
    t.links.new(fine.outputs[0], over.inputs['Height'])
    over.inputs['Distance'].default_value = 0.055
    t.links.new(bump.outputs[0], over.inputs['Normal'])
    t.links.new(over.outputs[0], shader.inputs['Normal'])
    mesh.materials.append(m)
    return sea


def shoot(path, at, yaw, pitch, tall, size, samples):
    """As look.shoot, from far enough away for a ship"""
    look.sky()
    scene = bpy.context.scene
    camera = scene.camera or bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
    if not scene.camera:
        scene.collection.objects.link(camera)
        scene.camera = camera
    camera.data.type, camera.data.ortho_scale, camera.data.clip_end = 'ORTHO', tall * max(1.0, size[0] / size[1]), 1000
    a, b = math.radians(yaw), math.radians(pitch)
    away = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))
    camera.location, camera.rotation_euler = Vector(at) + away * 120, away.to_track_quat('Z', 'Y').to_euler()
    r = scene.render
    r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath = 'CYCLES', *size, 100, path
    r.image_settings.file_format = 'PNG'
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.device = samples, True, 'CPU'
    scene.view_settings.view_transform = 'Standard'
    bpy.ops.render.render(write_still=True)


def main(name, out, kind='low', views='quarter,side', pose=None, size=(1000, 620), samples=8, sea=True):
    bpy.ops.wm.open_mainfile(filepath=f'{WORK}/{name}.blend' if kind == 'high' else f'{WORK}/check/{name}.blend' if kind == 'check' else f'{BLENDS}/{name}.blend')
    scene = bpy.context.scene
    if kind == 'high':
        for o in bpy.data.objects:
            if o.type == 'MESH': o.hide_render = not o.get('whole')
        shown = [o for o in bpy.data.objects if o.get('whole')]
    else: shown = [o for o in bpy.data.objects if o.type == 'MESH']
    if kind == 'check':
        # No pictures yet: each thing in a colour of its own
        import random
        for o in shown:
            rnd = random.Random(1)
            o.data.materials.clear()
            for i in range(24):
                m = bpy.data.materials.new(f'thing {i}')
                m.use_nodes = True
                next(q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (rnd.uniform(0.1, 0.9), rnd.uniform(0.1, 0.9), rnd.uniform(0.1, 0.9), 1)
                o.data.materials.append(m)
            o.data.polygons.foreach_set('material_index', [d.value % 24 for d in o.data.attributes['instance'].data])
    if kind == 'wire':
        for o in shown:
            clay, line = bpy.data.materials.new('clay'), bpy.data.materials.new('line')
            for m, c in ((clay, 0.62), (line, 0.03)):
                m.use_nodes = True
                next(q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (c, c, c, 1)
            o.data.materials.clear()
            o.data.materials.append(clay)
            o.data.materials.append(line)
            w = o.modifiers.new('wire', 'WIREFRAME')
            w.thickness, w.use_replace, w.material_offset, w.offset, w.use_even_offset = 0.03, False, 1, 0, False
    if pose and kind != 'high':
        clip, second = pose.split(':')
        rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
        rig.animation_data.action = bpy.data.actions[clip]
        if bpy.data.actions[clip].slots: rig.animation_data.action_slot = bpy.data.actions[clip].slots[0]
        scene.frame_set(round(float(second) * 30))
    low, high = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in shown:
        for c in o.bound_box:
            p = o.matrix_world @ Vector(c)
            for i in range(3): low[i], high[i] = min(low[i], p[i]), max(high[i], p[i])
    middle, span = (low + high) / 2, high - low
    if sea and kind != 'wire': water()
    scene.world = None
    paths = []
    for i, view in enumerate(views.split(',')):
        at, tall = Vector((0, middle.y, max(0, high.z * 0.42))), None
        if ':' in view:
            yaw, pitch, tall, *where = (float(v) for v in view.split(':'))
            if where: at = Vector(where)
        else: yaw, pitch = VIEWS[view]
        if not tall:
            a, b = math.radians(yaw), math.radians(pitch)
            wide = abs(span.y * math.sin(a)) + abs(span.x * math.cos(a))
            high_ = high.z * math.cos(b) + (abs(span.y * math.cos(a)) + abs(span.x * math.sin(a))) * math.sin(b)
            tall = max(wide * size[1] / size[0], high_) * 1.08
        path = f'{out}-{i}.png'
        shoot(path, at, yaw, pitch, tall, size, samples)
        paths.append(path)
    from PIL import Image
    across = 2 if len(paths) > 1 else 1
    sheet = Image.new('RGB', (size[0] * across, size[1] * math.ceil(len(paths) / across)))
    for i, p in enumerate(paths):
        sheet.paste(Image.open(p).convert('RGB'), (size[0] * (i % across), size[1] * (i // across)))
        os.remove(p)
    sheet.save(out, quality=90)


if __name__ == '__main__': main(*sys.argv[1:])
