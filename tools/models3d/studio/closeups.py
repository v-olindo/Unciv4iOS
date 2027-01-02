"""
Large pictures of a finished machine, and details of it beside the same details in photographs: the grey test and the highlight test of the playbook ("Surfaces that read as real, not wax").

    blender/bin/python studio/closeups.py onager studio out-folder              five views of the tall mesh: three-quarter, side, front, rear, above
    blender/bin/python studio/closeups.py onager details out-folder references  rows of photograph, render, photograph in grey, render in grey; what to look at is in DETAILS below

    blender/bin/python studio/closeups.py onager people out-folder              the head of everybody in the crew, as modelled, from two sides, in colour and in grey

Needs <work>/<name>-tall.blend (works.py <name> build), for the people <work>/<name>_crew<k>.blend (works.py <name> man <k>). Runs one picture at a time. Hands at work: contact.py.
"""
import json
import math
import os
import subprocess
import sys
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from works import WORK

# unit: {what: (photograph, its crop as shares (left, top, right, bottom), yaw and pitch of the camera, the place it looks at in metres of the machine, metres across, from where the sun comes)}
DETAILS = {
    'onager': {
        'washer and bundle': ('catapult/hjemsted_1.jpg', (0.42, 0.52, 0.60, 0.78), 108, 6, (0.90, -0.15, 0.72), 1.15, -50),
        'windlass': ('catapult/hjemsted_3.jpg', (0.55, 0.68, 0.84, 0.98), 158, 20, (0.10, 1.42, 0.78), 2.05, -55),
        'head frame': ('catapult/hjemsted_4.jpg', (0.50, 0.20, 0.76, 0.60), -152, 4, (0.0, -0.60, 1.62), 2.30, 45),
        'frame and bundle from above': ('catapult/siglo4_rear_above.jpg', (0.10, 0.48, 0.95, 0.75), 180, 32, (0.0, 0.55, 0.75), 2.90, -50),
        'timber': ('catapult/hjemsted_1.jpg', (0.42, 0.16, 0.56, 0.56), 112, 4, (0.74, -0.66, 1.62), 1.30, -55),
    },
    'trebuchet': {
        'treadwheel': ('trebuchet/warwick_treadwheel.jpg', (0.0, 0.0, 1.0, 1.0), 142, -2, (0.45, 0.60, 1.75), 4.3, -50),
        'legs and box': ('trebuchet/warwick_portrait.jpg', (0.15, 0.36, 0.85, 0.82), 150, 2, (0.0, 0.2, 2.3), 5.2, -50),
    },
    'cannon_france': {
        'tube and cheeks': ('cannon/gribeauval/Gribeauval_cannon_de_12_An_2_de_la_Republique.jpg', (0.0, 0.05, 1.0, 1.0), -38, 14, (0.0, -0.30, 0.95), 2.35, 45),
        'trail': ('cannon/gribeauval/NOLA_4_pounder_Gribeauval.jpg', (0.22, 0.10, 0.96, 0.88), 142, 22, (0.0, 0.75, 0.70), 3.0, -50),
    },
    'cannon_england': {
        'breech from above': ('cannon/british/British_6_pdr_gun_breech_Yorktown.jpg', (0.0, 0.12, 1.0, 0.88), -90, 72, (0.0, 0.62, 1.15), 1.05, -40),
        'wheels and trail': ('cannon/british/British_6_pdr_gun_rear_Yorktown.jpg', (0.05, 0.15, 0.86, 0.92), 145, 22, (0.0, 0.75, 0.70), 3.1, -50),
    },
    'fieldgun': {'from behind': ('artillery/krupp/German_75_mm_Royal_Danish_Arsenal_pic3_rear.jpg', (0.30, 0.08, 0.92, 0.92), 214, 16, (0.0, 0.55, 0.80), 2.6, 45)},
    'fieldgun_france': {
        'breech': ('artillery/m1897/Canon_de_75_breech_mechanism.jpg', (0.0, 0.0, 1.0, 0.85), 196, 34, (0.0, 0.58, 0.97), 0.85, 40),
        'from behind': ('artillery/m1897/Canon_de_75_back.jpg', (0.0, 0.0, 1.0, 1.0), 203, 18, (0.0, 0.40, 0.85), 2.5, 40),
    },
    'fieldgun_russia': {
        'from behind': ('artillery/m1902/76_1902_02.jpg', (0.05, 0.0, 1.0, 1.0), 168, 33, (0.0, 0.25, 0.85), 2.1, -45),
        'barrel and cylinder': ('artillery/m1902/76_mm_m1902_sotamuseo_helsinki_3.jpg', (0.10, 0.10, 0.85, 0.95), -36, 12, (0.0, -0.45, 0.85), 2.6, 40),
    },
    'fieldgun_germany': {'from behind': ('artillery/fk96/FK96nArear.jpg', (0.0, 0.0, 1.0, 1.0), 205, 18, (0.0, 0.75, 0.75), 2.9, 45)},
    'fieldgun_england': {'from before': ('artillery/18pdr/QF_18_pounder_CWM_Ottawa_1.jpg', (0.0, 0.0, 0.95, 0.95), 22, 10, (0.0, -0.45, 0.85), 2.1, -45)},
    'machine_gun': {
        'the whole gun': ('machine-gun/MG_08_machine_gun.jpg', (0.07, 0.0, 0.93, 0.90), -52, 17, (-0.02, 0.02, 0.44), 1.95, 45),
        'receiver and crank': ('machine-gun/Maxim_maching_gun_IMG_6374.jpg', (0.0, 0.0, 1.0, 1.0), -90, 3, (0.0, 0.40, 0.745), 0.42, 40),
        'from the right': ('machine-gun/Maxim_maching_gun_IMG_6372_6379.jpg', (0.0, 0.0, 1.0, 0.50), -90, 0, (0.0, -0.08, 0.70), 1.30, 40),
    },
    'atgun': {
        'the whole gun': ('anti-tank-gun/Ordnance_QF_6_pounder_Anti_Tank_Gun_Marysville_New_Brunswick.jpg', (0.0, 0.05, 1.0, 1.0), 40, 12, (0.10, 0.15, 0.62), 4.4, -45),
        'from behind': ('anti-tank-gun/57_mm_Gun_M1_back.jpg', (0.22, 0.05, 0.82, 1.0), 196, 26, (0.0, 0.45, 0.75), 2.2, 45),
    },
    'aagun': {'the whole gun': ('anti-aircraft-gun/40mm_M1_Automatic_Gun_A_A_M2_A1_Carriage_FRONT_TM9_252_fig00.jpg', (0.0, 0.0, 0.90, 1.0), 132, 9, (0.0, 0.0, 1.05), 5.0, -45)},
    'siege_tower': {
        'the whole engine': ('siege-tower/Assyrian_battering_ram.jpg', (0.06, 0.04, 0.92, 1.0), -90, 0, (0.0, -1.0, 3.10), 7.6, 40),
        'mats and turret': ('siege-tower/Assyrian_battering_ram.jpg', (0.34, 0.14, 0.66, 0.62), -72, 4, (-0.5, -1.0, 3.85), 2.9, 45),
    },
    't34': {
        'hull gun and hatch': ('t34/Panzermuseum_Munster_2010_0516.jpg', (0.0, 0.0, 1.0, 1.0), -32, 12, (-0.02, -2.40, 1.40), 1.45, 45),
        'root of the gun': ('t34/Panzermuseum_Munster_2010_0517.jpg', (0.0, 0.05, 0.95, 1.0), -72, -6, (-0.15, -1.85, 2.02), 1.55, 45),
        'wheels and track': ('t34/Panzermuseum_Munster_2010_0518.jpg', (0.0, 0.30, 1.0, 1.0), -58, 12, (-1.2, -1.20, 0.70), 4.0, 45),
    },
    'm4': {
        'bogie': ('m4/M4_Sherman_VVS_Mid_bogie_DSC_0977_13420293065_.jpg', (0.0, 0.0, 1.0, 1.0), 68, 2, (1.10, 0.05, 0.55), 1.95, 40),
        'from before': ('m4/Char_Cherbourg_Tank_Cherbourg_Strasbourg_photo2.jpg', (0.12, 0.12, 0.86, 0.92), 14, 6, (0.0, -1.80, 1.35), 3.3, -45),
    },
    'cromwell': {
        'turret and front': ('cromwell/Cromwell_A27M_pic2.jpg', (0.10, 0.08, 0.98, 0.88), -20, 8, (0.0, -1.60, 1.40), 3.5, 45),
        'wheels from behind': ('cromwell/Cromwell_A27M_rear_right_2017_Bovington.jpg', (0.0, 0.10, 1.0, 1.0), -128, 12, (-0.8, 0.90, 1.05), 4.9, -45),
    },
    'panzer4': {
        'muzzle brake': ('panzer4/Panzermuseum_Munster_2010_0133.jpg', (0.10, 0.15, 1.0, 0.85), 88, 0, (0.0, -4.10, 1.98), 0.62, -45),
        'sprocket and track': ('panzer4/Panzermuseum_Munster_2010_0136.jpg', (0.10, 0.0, 1.0, 1.0), 66, 14, (1.25, -1.85, 0.65), 1.95, -40),
        'turret and superstructure': ('panzer4/Panzermuseum_Munster_2010_0131.jpg', (0.0, 0.20, 1.0, 1.0), 58, 4, (0.45, -1.35, 1.62), 2.5, -40),
    },
}


def earth(plain):
    """Trodden earth with small stones, or a studio floor that is a little worn"""
    import finish as F
    m, tree, shader = F._new('ground', 0.93)
    at = tree.nodes.new('ShaderNodeTexCoord').outputs['Object']
    def noise(scale, detail=8, rough=0.65):
        n = F._node(tree, 'ShaderNodeTexNoise', Scale=scale, Detail=detail, Roughness=rough)
        tree.links.new(at, n.inputs['Vector'])
        return n.outputs['Fac']
    broad, crumbs = noise(0.9), noise(34, 10, 0.75)
    a, b = ((0.145, 0.108, 0.068), (0.075, 0.078, 0.032)) if not plain else ((0.20, 0.195, 0.185), (0.165, 0.160, 0.150))
    base = F._ramp(tree, broad, (0.42, a), (0.58, b))
    base = F._mixed(tree, base, F._ramp(tree, crumbs, (0.32, (0.45, 0.43, 0.40)), (0.52, (1, 1, 1)), (0.68, (1.6, 1.55, 1.45))), k=0.9 if not plain else 0.25)
    tree.links.new(base, shader.inputs['Base Color'])
    if not plain:
        F._bump(tree, shader, crumbs, 0.030, 1.0)
        F._bump(tree, shader, noise(4), 0.10, 0.9)
    return m


def scene(yaw, pitch, at, across, size, sun=45.0, lens=70, samples=40, ground=True, plain=False):
    s = bpy.context.scene
    camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
    s.collection.objects.link(camera)
    a, e = math.radians(yaw), math.radians(pitch)
    way = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    camera.data.lens = lens
    camera.location = Vector(at) + way * across * lens / camera.data.sensor_width
    camera.rotation_euler = way.to_track_quat('Z', 'Y').to_euler()
    camera.data.clip_start = 0.02
    light = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    light.data.energy, light.data.angle, light.data.color = 4.2, 0.012, (1.0, 0.94, 0.84)
    light.rotation_euler = (math.radians(50), 0, math.radians(yaw + sun))
    s.collection.objects.link(light)
    world = bpy.data.worlds.new('sky')
    s.world = world
    world.use_nodes = True
    tree = world.node_tree
    # Blue above, pale at the horizon, and the brown of the ground below: metal has something to mirror
    where, ramp = tree.nodes.new('ShaderNodeTexCoord'), tree.nodes.new('ShaderNodeValToRGB')
    split = tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(where.outputs['Generated'], split.inputs[0])
    shift = tree.nodes.new('ShaderNodeMapRange')
    shift.inputs['From Min'].default_value, shift.inputs['From Max'].default_value = -1, 1
    tree.links.new(split.outputs['Z'], shift.inputs['Value'])
    tree.links.new(shift.outputs[0], ramp.inputs[0])
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.0, (0.10, 0.09, 0.05, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 1.0, (0.16, 0.32, 0.72, 1)
    for at_, color in ((0.485, (0.14, 0.13, 0.07, 1)), (0.505, (0.80, 0.84, 0.88, 1)), (0.62, (0.42, 0.58, 0.86, 1))): ramp.color_ramp.elements.new(at_).color = color
    tree.links.new(ramp.outputs[0], tree.nodes['Background'].inputs[0])
    tree.nodes['Background'].inputs[1].default_value = 1.15
    if ground:
        bpy.ops.mesh.primitive_plane_add(size=60)
        bpy.context.object.data.materials.append(earth(plain))
    s.camera = camera
    s.render.engine, s.cycles.samples, s.cycles.use_denoising, s.cycles.device = 'CYCLES', samples, True, 'CPU'
    s.render.resolution_x, s.render.resolution_y = size
    s.view_settings.view_transform, s.view_settings.look, s.view_settings.exposure = 'AgX', 'AgX - Medium High Contrast', 0.0
    s.render.image_settings.file_format, s.render.image_settings.quality = 'JPEG', 93


def load(name):
    bpy.ops.wm.open_mainfile(filepath=f'{WORK}/{name}-tall.blend')
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        # The low pieces, and what waits under the ground for its moment
        away = ' high' not in o.name and not any(m.material and m.material.use_nodes and len(m.material.node_tree.nodes) > 3 for m in o.material_slots)
        if away or (o.matrix_world @ Vector(o.bound_box[0])).z < -1.0: o.hide_render = True


def bounds():
    points = [o.matrix_world @ Vector(c) for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render for c in o.bound_box]
    return [Vector(f(p[i] for p in points) for i in range(3)) for f in (min, max)]


def shoot(out):
    bpy.context.scene.render.filepath = out
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    name, what, out = sys.argv[1:4]
    if what != 'head': os.makedirs(out, exist_ok=True)
    if what == 'studio' and len(sys.argv) == 4:
        for view in ('quarter', 'side', 'front', 'rear', 'above'): subprocess.run([sys.executable, __file__, name, 'studio', out, view], check=True, stdout=subprocess.DEVNULL)
    elif what == 'studio':
        yaw, pitch = {'quarter': (38, 16), 'side': (90, 5), 'front': (4, 7), 'rear': (184, 12), 'above': (90, 89)}[sys.argv[4]]
        load(name)
        a, b = bounds()
        long = (b - a).length if sys.argv[4] == 'quarter' else max(b.x - a.x, (b.z - a.z) * 1.45) if sys.argv[4] in ('front', 'rear') else max(b.y - a.y, (b.z - a.z if sys.argv[4] == 'side' else b.x - a.x) * 1.45)
        scene(yaw, pitch, (a + b) / 2, long * (1.12 if sys.argv[4] != 'quarter' else 0.86), (1600, 1100), plain=True)
        shoot(f'{out}/{name}-{sys.argv[4]}.jpg')
    elif what == 'details' and len(sys.argv) == 5:
        cells = []
        for i, (label, (photo, crop, *_)) in enumerate(DETAILS[name].items()):
            subprocess.run([sys.executable, __file__, name, 'detail', out, label, sys.argv[4]], check=True, stdout=subprocess.DEVNULL)
            by = json.load(open(os.path.join(sys.argv[4], photo.rsplit('.', 1)[0] + '.json')))
            a, b = f'{out}/{name}-{i}-photo.jpg', f'{out}/{name}-{i}-render.jpg'
            for file, text in ((a, f"{label}: {by.get('author', '')[:40]}, {by.get('licence', '')}"), (b, f'{label}: modelled in Blender')): cells += ['-label', text, file]
            for file in (a, b): cells += ['(', '-label', 'in grey', file, '-colorspace', 'Gray', ')']
        subprocess.run(['montage', *cells, '-pointsize', '16', '-tile', '4x', '-geometry', '640x480+3+3', '-quality', '90', f'{out}/{name}-details.jpg'], check=True)
    elif what == 'people':
        from glob import glob
        cells = []
        for file in sorted(f for f in glob(f'{WORK}/{name}_crew?.blend')):
            k = file[-7]
            for side, yaw in (('from before', 24), ('from the side', -78)):
                made = f'{out}/{name}-crew{k}-{side.split()[-1]}.jpg'
                subprocess.run([sys.executable, __file__, name, 'head', made, k, str(yaw)], check=True, stdout=subprocess.DEVNULL)
                cells += ['-label', f'crewman {int(k) + 1}, {side}', made, '(', '-label', 'in grey', made, '-colorspace', 'Gray', ')']
        subprocess.run(['montage', *cells, '-pointsize', '16', '-tile', '4x', '-geometry', '560x560+3+3', '-quality', '91', f'{out}/{name}-heads.jpg'], check=True)
    elif what == 'head':
        k, yaw = sys.argv[4], float(sys.argv[5])
        bpy.ops.wm.open_mainfile(filepath=f'{WORK}/{name}_crew{k}.blend')
        eyes = [o.matrix_world @ (sum((Vector(c) for c in o.bound_box), Vector()) / 8) for o in bpy.data.objects if o.name.startswith('eye ')]
        scene(yaw, 3, (eyes[0] + eyes[1]) / 2 + Vector((0, 0.05, -0.035)), 0.42, (900, 900), -48, lens=85, samples=64, ground=False)
        shoot(out)
    elif what == 'detail':
        label, references = sys.argv[4:6]
        i = list(DETAILS[name]).index(label)
        photo, crop, yaw, pitch, at, across, sun = DETAILS[name][label]
        from PIL import Image
        im = Image.open(os.path.join(references, photo)).convert('RGB')
        im = im.crop(tuple(round(c * s) for c, s in zip(crop, im.size * 2)))
        k = min(960 / im.width, 720 / im.height)
        size = (round(im.width * k), round(im.height * k))
        im.resize(size, Image.LANCZOS).save(f'{out}/{name}-{i}-photo.jpg', quality=93)
        load(name)
        scene(yaw, pitch, at, across, size, sun)
        shoot(f'{out}/{name}-{i}-render.jpg')
