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


def sun(yaw, side=48, high=42, strength=2.6):
    """The clouds of the picture have taken most of its sun away: this one stands beside the camera"""
    a, b = math.radians(yaw + side), math.radians(high)
    lamp = bpy.data.lights.new('sun', 'SUN')
    lamp.energy, lamp.angle, lamp.color = strength, math.radians(0.6), (1.0, 0.93, 0.82)
    thing = bpy.data.objects.new('sun', lamp)
    bpy.context.scene.collection.objects.link(thing)
    thing.rotation_euler = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b))).to_track_quat('Z', 'Y').to_euler()


def foam():
    """White water where the sea touches her, and the rings that the last strokes have left"""
    def material(name, edge):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        t = m.node_tree
        shader = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
        shader.inputs['Base Color'].default_value, shader.inputs['Roughness'].default_value = (0.80, 0.85, 0.86, 1), 0.7
        at, uv, split = t.nodes.new('ShaderNodeTexCoord'), t.nodes.new('ShaderNodeUVMap'), t.nodes.new('ShaderNodeSeparateXYZ')
        t.links.new(uv.outputs[0], split.inputs[0])
        lace = t.nodes.new('ShaderNodeTexVoronoi')
        lace.feature, lace.inputs['Scale'].default_value = 'DISTANCE_TO_EDGE', 3.4
        bent, big = t.nodes.new('ShaderNodeTexNoise'), t.nodes.new('ShaderNodeTexNoise')
        bent.inputs['Scale'].default_value, big.inputs['Scale'].default_value = 2.1, 0.9
        for n in (bent, big): t.links.new(at.outputs['Object'], n.inputs['Vector'])
        where = t.nodes.new('ShaderNodeVectorMath')
        where.operation = 'MULTIPLY_ADD'
        t.links.new(bent.outputs[1], where.inputs[0])
        where.inputs[1].default_value = (0.8, 0.8, 0)
        t.links.new(at.outputs['Object'], where.inputs[2])
        t.links.new(where.outputs[0], lace.inputs['Vector'])
        def calc(kind, a, b=0.0, c=0.0):
            n = t.nodes.new('ShaderNodeMath')
            n.operation, n.use_clamp = kind, True
            for i, x in enumerate((a, b, c)):
                if isinstance(x, (int, float)): n.inputs[i].default_value = x
                else: t.links.new(x, n.inputs[i])
            return n.outputs[0]
        near = calc('SUBTRACT', 1.0, split.outputs[0]) if edge else calc('SUBTRACT', 1.0, calc('MULTIPLY', calc('ABSOLUTE', calc('SUBTRACT', split.outputs[0], 0.62)), 2.6))
        web = calc('SUBTRACT', 1.0, calc('MULTIPLY', lace.outputs[0], 9.0))
        solid = calc('MULTIPLY_ADD', near, 1.5, -0.75)
        full = calc('MULTIPLY', calc('ADD', calc('MULTIPLY', web, near), solid), calc('MULTIPLY_ADD', big.outputs[0], 2.6, -0.75 if edge else -1.0))
        t.links.new(full, shader.inputs['Alpha'])
        return m
    import bmesh
    from mathutils.geometry import convex_hull_2d
    bpy.context.view_layer.update()
    shown = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render and o.name != 'sea']
    hull = [o.matrix_world @ v.co for o in shown if o.name.startswith(('hull', 'ram', 'sternpost')) for v in o.data.vertices]
    near = [(p.x, p.y) for p in hull if -0.15 < p.z < 0.15]
    b = bmesh.new()
    uv = b.loops.layers.uv.new('uv')
    if near:
        rim = [Vector((*near[i], 0)) for i in convex_hull_2d(near)]
        ring = [a.lerp(c, k / max(1, int((c - a).length / 0.5))) for a, c in zip(rim, rim[1:] + rim[:1]) for k in range(max(1, int((c - a).length / 0.5)))]
        middle = sum(ring, Vector()) / len(ring)
        stern = max(p.y for p in ring)
        rows = []
        for p in ring:
            out = Vector((p.x - middle.x * 1.0, 0, 0)).normalized() if abs(p.x) > 0.3 else (p - middle).normalized()
            wide = 0.5 + 0.9 * max(0.0, (p.y - middle.y) / (stern - middle.y))
            rows.append([b.verts.new((p.x - out.x * 0.15, p.y, 0.025)), b.verts.new((p.x + out.x * wide, p.y + out.y * wide * 2.5 + 0.3, 0.025))])
        for r, q in zip(rows, rows[1:] + rows[:1]):
            for l, u in zip(b.faces.new((r[0], r[1], q[1], q[0])).loops, (0, 1, 1, 0)): l[uv].uv = (u, 0)
        # What she leaves behind
        back = [[b.verts.new((x * (0.35 + 0.07 * k), stern + 0.8 * k - 1.2, 0.02)) for x in (-1, 0, 1)] for k in range(14)]
        for k, (r, q) in enumerate(zip(back, back[1:])):
            for j in range(2):
                for l, v in zip(b.faces.new((r[j], r[j + 1], q[j + 1], q[j])).loops, ((j, k), (j + 1, k), (j + 1, k + 1), (j, k + 1))): l[uv].uv = (0.15 + 0.5 * abs(v[0] - 1) + 0.03 * v[1], 0)
    mesh = bpy.data.meshes.new('foam')
    b.to_mesh(mesh)
    mesh.materials.append(material('foam', True))
    bpy.context.scene.collection.objects.link(bpy.data.objects.new('foam', mesh))
    b = bmesh.new()
    uv = b.loops.layers.uv.new('uv')
    for n, o in enumerate(o for o in shown if o.name.split('.')[0] == 'oar'):
        spots = [o.matrix_world @ v.co for v in o.data.vertices]
        tip = min(spots, key=lambda p: p.z)
        if tip.z > 0.15: continue
        if n % 3 == 2: continue
        for age in (0, 1):
            size, at = 0.20 + 0.15 * age + 0.04 * (n % 4), Vector((tip.x + 0.10 * (n % 5 - 2), tip.y + 2.3 * age + 0.1 * (n % 4), 0.03 + 0.001 * age))
            heart = b.verts.new(at)
            ring = [b.verts.new(at + Vector((math.cos(a), math.sin(a), 0)) * size) for a in [2 * math.pi * i / 16 for i in range(16)]]
            for i in range(16):
                for l, u in zip(b.faces.new((heart, ring[i], ring[(i + 1) % 16])).loops, (0, 1, 1)): l[uv].uv = (u, 0)
    mesh = bpy.data.meshes.new('puddles')
    b.to_mesh(mesh)
    mesh.materials.append(material('puddles', False))
    bpy.context.scene.collection.objects.link(bpy.data.objects.new('puddles', mesh))


def thin_cloth():
    """The sun shines through sails"""
    for m in bpy.data.materials:
        if 'canvas' not in m.name or not m.node_tree: continue
        t = m.node_tree
        shader = next((n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        out = next((n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'), None)
        if not shader or not out: continue
        through, mix = t.nodes.new('ShaderNodeBsdfTranslucent'), t.nodes.new('ShaderNodeMixShader')
        color = shader.inputs['Base Color']
        if color.links: t.links.new(color.links[0].from_socket, through.inputs[0])
        mix.inputs[0].default_value = 0.42
        t.links.new(shader.outputs[0], mix.inputs[1])
        t.links.new(through.outputs[0], mix.inputs[2])
        t.links.new(mix.outputs[0], out.inputs[0])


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
    if kind == 'high': thin_cloth()
    if os.environ.get('FOAM', '1') == '1': foam()
    shiplook.water()
    light(0.75)
    yaw, pitch, tall, x, y, z, *lens = (float(v) for v in view.split(':'))
    lens = lens[0] if lens else 50
    camera = bpy.data.objects.new('proof', bpy.data.cameras.new('proof'))
    scene.collection.objects.link(camera)
    scene.camera = camera
    sun(yaw, float(os.environ.get('SIDE', 48)))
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
