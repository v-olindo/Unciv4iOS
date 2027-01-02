"""Pictures of what is in the scene, by Cycles"""
import math
import bpy
from mathutils import Vector


def stage():
    scene = bpy.context.scene
    if not scene.world: scene.world = bpy.data.worlds.new("sky")
    back = scene.world.node_tree.nodes.get("Background") or scene.world.node_tree.nodes.new("ShaderNodeBackground")
    back.inputs[0].default_value, back.inputs[1].default_value = (0.55, 0.66, 0.85, 1), 0.85
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", 'SUN'))
    sun.data.energy, sun.data.angle, sun.data.color = 4.2, 0.02, (1.0, 0.91, 0.78)
    sun.rotation_euler = (math.radians(44), 0, math.radians(-113))          # from the left and a little from behind, as in the game
    scene.collection.objects.link(sun)
    data = bpy.data.meshes.new("lawn"); data.from_pydata([(-80, -80, 0), (80, -80, 0), (80, 80, 0), (-80, 80, 0)], [], [(0, 1, 2, 3)])
    lawn = bpy.data.objects.new("lawn", data); scene.collection.objects.link(lawn)
    m = bpy.data.materials.get("lawn") or bpy.data.materials.new("lawn")
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.13, 0.19, 0.05, 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1
    data.materials.append(m)
    return [sun, lawn]


def shoot(path, things, yaw=18, pitch=46, size=(900, 720), samples=48, wires=False, zoom=1.0):
    """The camera of the game: from the front and above"""
    props = stage()
    scene = bpy.context.scene
    points = [Vector(c) for t in things if not t.get('fuzz') for c in t.bound_box]
    low, high = Vector([min(p[i] for p in points) for i in range(3)]), Vector([max(p[i] for p in points) for i in range(3)])
    low.z = max(low.z, 0)
    middle, wide = (low + high) / 2, (high - low).length
    extra = []
    if wires:
        for t in things:
            w = t.copy(); w.data = t.data.copy(); scene.collection.objects.link(w)
            m = w.modifiers.new("wire", 'WIREFRAME'); m.thickness, m.use_replace, m.use_even_offset = wide * 0.0016, True, False
            black = bpy.data.materials.get("black wire") or bpy.data.materials.new("black wire")
            black.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0, 0, 0, 1)
            w.data.materials.clear(); w.data.materials.append(black); extra.append(w)
            clay = bpy.data.materials.get("grey clay") or bpy.data.materials.new("grey clay")
            clay.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.72, 0.72, 0.72, 1)
            scene.view_layers[0].material_override = None
            t["old"] = 1
            for i in range(len(t.data.materials)): t.data.materials[i] = clay
    camera = scene.camera or bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    if not scene.camera: scene.collection.objects.link(camera); scene.camera = camera
    camera.data.type, camera.data.ortho_scale, camera.data.clip_end = 'ORTHO', wide * 1.02 / zoom, 1000
    a, b = math.radians(yaw), math.radians(pitch)
    away = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))
    camera.location = middle + away * 200
    camera.rotation_euler = away.to_track_quat('Z', 'Y').to_euler()
    shown = set(things) | set(extra) | set(props) | {camera}
    hidden = [o for o in scene.objects if o not in shown and not o.hide_render]
    for o in hidden: o.hide_render = True
    r = scene.render
    r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath = 'CYCLES', *size, 100, path
    r.image_settings.file_format = 'JPEG' if path.endswith("jpg") else 'PNG'
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.device = samples, True, 'CPU'
    scene.view_settings.view_transform = 'Standard'
    bpy.ops.render.render(write_still=True)
    for o in hidden: o.hide_render = False
    for o in extra + props + [camera]: bpy.data.objects.remove(o)


def bakes(path, last):
    """What Cycles has put into the corners, side by side: shade, edges, and both on the colour. As light that is given off, so nothing else is mixed in"""
    import numpy as np
    n = len(last["place"]) * 3
    m = bpy.data.materials.get("bakes") or bpy.data.materials.new("bakes")
    nodes, links = m.node_tree.nodes, m.node_tree.links
    if "glow" not in nodes:
        glow, attribute = nodes.new("ShaderNodeEmission"), nodes.new("ShaderNodeVertexColor")
        glow.name, attribute.layer_name = "glow", "bake"
        links.new(attribute.outputs[0], glow.inputs[0]); links.new(glow.outputs[0], next(x for x in nodes if x.type == "OUTPUT_MATERIAL").inputs["Surface"])
    grey = lambda a: np.repeat(a.reshape(n, 1), 3, 1)
    sets = [grey(last["shade"]) ** 2.2, np.clip(grey(last["wear"]) * 1.0, 0, 1) ** 2.2, (np.clip(last["colour"].reshape(n, 3), 0, 1) * grey(last["shade"])) ** 2.2]
    wide = np.ptp(last["place"][:, :, 0]) * 1.25
    things = []
    for k, values in enumerate(sets):
        mesh = bpy.data.meshes.new("bakes")
        mesh.from_pydata((last["place"].reshape(n, 3) + (k * wide, 0, 0)).tolist(), [], np.arange(n).reshape(-1, 3).tolist())
        layer = mesh.color_attributes.new("bake", 'FLOAT_COLOR', 'CORNER')
        layer.data.foreach_set("color", np.column_stack([values, np.ones(n)]).astype(np.float32).ravel())
        mesh.materials.append(m)
        thing = bpy.data.objects.new("bakes", mesh); bpy.context.scene.collection.objects.link(thing); things.append(thing)
    bpy.context.view_layer.update()
    shoot(path, things, size=(1500, 620), samples=8, yaw=8, zoom=0.86)
    for t in things: bpy.data.objects.remove(t)
