"""Pictures of a model for looking at and for the documentation: the fine one, the simple one with its maps, its wires."""
import math
import os

import bpy
from mathutils import Vector


def _stage(strength=2.6):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.use_denoising = False
    scene.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.get("show") or bpy.data.worlds.new("show")
    scene.world = world
    world.use_nodes = True
    back = world.node_tree.nodes.get("Background") or world.node_tree.nodes.new("ShaderNodeBackground")
    back.inputs[0].default_value, back.inputs[1].default_value = (0.50, 0.66, 0.94, 1), 0.55
    lamp = bpy.data.objects.get("show sun")
    if not lamp:
        light = bpy.data.lights.new("show sun", "SUN")
        light.angle = 0.02
        lamp = bpy.data.objects.new("show sun", light)
        scene.collection.objects.link(lamp)
    lamp.data.energy, lamp.data.color = strength, (1, 0.90, 0.74)
    return scene, lamp


def render(objects, path, views, size=700, samples=24, wide=0.8, at=None, radius=None, sun_from=-50.0):
    """views: (degrees around, 0 from the front, degrees up). The sun comes from the left of whoever looks."""
    from PIL import Image
    scene, lamp = _stage()
    hidden = {o: o.hide_render for o in scene.objects}
    for o in scene.objects:
        if o.type == "MESH": o.hide_render = o not in objects
    bpy.context.view_layer.update()
    corners = [o.matrix_world @ Vector(c) for o in objects for c in o.bound_box]
    low, high = (Vector([f(p[i] for p in corners) for i in range(3)]) for f in (min, max))
    middle = Vector(at) if at else (low + high) / 2
    r = radius or (high - low).length / 2
    camera = bpy.data.objects.get("show camera")
    if not camera:
        camera = bpy.data.objects.new("show camera", bpy.data.cameras.new("show camera"))
        scene.collection.objects.link(camera)
    camera.data.type, camera.data.ortho_scale, camera.data.clip_end, camera.data.clip_start = "ORTHO", 2.0 * r, 30 * r, 0.01 * r
    scene.camera = camera
    scene.render.resolution_x, scene.render.resolution_y, scene.cycles.samples = int(size * wide), size, samples
    pictures = []
    for i, (around, up) in enumerate(views):
        a, e = math.radians(around), math.radians(up)
        d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        camera.location, camera.rotation_euler = middle + d * 8 * r, (-d).to_track_quat("-Z", "Y").to_euler()
        s = a + math.radians(sun_from)
        lamp.rotation_euler = (-Vector((math.sin(s) * 0.8, -math.cos(s) * 0.8, 0.75))).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = f"{path}.{i}.png"
        bpy.ops.render.render(write_still=True)
        pictures.append(Image.open(scene.render.filepath).convert("RGB"))
    whole = Image.new("RGB", (sum(p.width for p in pictures), size))
    x = 0
    for i, p in enumerate(pictures):
        whole.paste(p, (x, 0))
        x += p.width
        os.remove(f"{path}.{i}.png")
    whole.save(path, quality=88)
    for o, h in hidden.items(): o.hide_render = h
    return whole


def fine(objects, path, views, size=700, samples=32, **more):
    """The model with its modifiers, before anything is baked"""
    hidden = []
    for o in objects:
        for m in o.modifiers:
            if m.name.startswith("plain") and m.show_render:
                m.show_render = m.show_viewport = False
                hidden.append(m)
    render([o for o in objects if not o.get("plain only")], path, views, size, samples, **more)
    for m in hidden: m.show_render = m.show_viewport = True


def _textured(o, folder):
    m = bpy.data.materials.new("baked")
    m.use_nodes = True
    t = m.node_tree
    shader = t.nodes["Principled BSDF"]
    def picture(name, space):
        n = t.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(os.path.join(folder, name + ".png"))
        n.image.colorspace_settings.name = space
        return n.outputs[0]
    square = t.nodes.new("ShaderNodeGamma")
    square.inputs[1].default_value = 2.0
    t.links.new(picture("color", "Non-Color"), square.inputs[0])
    t.links.new(square.outputs[0], shader.inputs["Base Color"])
    t.links.new(picture("rough", "Non-Color"), shader.inputs["Roughness"])
    o.data.materials.clear()
    o.data.materials.append(m)


def _at(o, stage):
    """A copy with what is there at a stage"""
    import bmesh
    c = o.copy()
    c.data = o.data.copy()
    bpy.context.scene.collection.objects.link(c)
    b = bmesh.new()
    b.from_mesh(c.data)
    first, last = b.faces.layers.float["from"], b.faces.layers.float["to"]
    bmesh.ops.delete(b, geom=[f for f in b.faces if not f[first] - 0.5 < stage < f[last] + 0.5], context="FACES")
    b.to_mesh(c.data)
    b.free()
    return c


def both(fine_, passing, plain, folder, views, name):
    render([fine_], os.path.join(folder, "fine.jpg"), views, 900, 40)
    _textured(plain, folder)
    render([plain], os.path.join(folder, "baked.jpg"), views, 700, 16)
    from PIL import Image
    rows = []
    for stage in range(1, 6):
        c = _at(plain, stage)
        rows.append(render([c], os.path.join(folder, "stage.jpg"), views[1:2], 700, 16, radius=plain.dimensions.length / 2, at=tuple((Vector(plain.bound_box[0]) + Vector(plain.bound_box[6])) / 2)))
        bpy.data.objects.remove(c)
    whole = Image.new("RGB", (sum(r.width for r in rows), rows[0].height))
    for i, r in enumerate(rows): whole.paste(r, (i * r.width, 0))
    whole.save(os.path.join(folder, "stages.jpg"), quality=88)
    wires = _at(plain, 5)
    clay = bpy.data.materials.new("clay")
    clay.use_nodes = True
    t = clay.node_tree
    wire = t.nodes.new("ShaderNodeWireframe")
    wire.use_pixel_size = True
    wire.inputs[0].default_value = 0.8
    mix = t.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value, mix.inputs[7].default_value = (0.75, 0.72, 0.66, 1), (0.02, 0.05, 0.12, 1)
    t.links.new(wire.outputs[0], mix.inputs[0])
    t.links.new(mix.outputs[2], t.nodes["Principled BSDF"].inputs["Base Color"])
    wires.data.materials.clear()
    wires.data.materials.append(clay)
    render([wires], os.path.join(folder, "wires.jpg"), views, 700, 12)
    bpy.data.objects.remove(wires)
