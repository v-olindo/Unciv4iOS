"""
Pictures by which a unit is judged, drawn from its file in blend/ as it goes into the game, or from the tall meshes it is baked from.
  evidence.py clips  pikeman.Europe folder [clip,clip]   every action at eight moments, from the front, the side and above: one picture a clip
  evidence.py hands  pikeman.Europe folder [clip,clip]   both hands from near at four moments of every action
  evidence.py studio pikeman.Europe 0 folder             the tall meshes in a nation's colours: whole from three sides, head, chest
  evidence.py mesh   pikeman.Europe folder               the triangles of the game's mesh
  evidence.py holes  pikeman.Europe 1 out.jpg attack,0.4,armR,-60,.8 ...   before baking: a draft (STUDIO_DRAFT=1 later.py pikeman.Europe 1) in poses, each garment in a colour of its own, what is seen
                                                         from inside in red. For each view: clip, second, bone in the middle, yaw, height in metres
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Vector
import look

OUTER, INNER = (0.045, 0.09, 0.30), (0.62, 0.42, 0.09)
WEARS = {'2': 1, '3': 2}  # idle2 and walk2 are the second man's


def dyed(o):
    """Gives a mesh from blend/ the two colours of a nation, as the game mixes them"""
    if 'team' not in o.data.attributes: return
    t = o.data.materials[0].node_tree
    shader = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
    link = shader.inputs['Base Color'].links[0]
    a, mix = t.nodes.new('ShaderNodeVertexColor'), t.nodes.new('ShaderNodeMix')
    a.layer_name, mix.data_type, mix.blend_type = 'dye', 'RGBA', 'MULTIPLY'
    mix.inputs[0].default_value = 1
    if 'own' in t.nodes:  # what keeps its own colour there
        rest = t.nodes.new('ShaderNodeMath')
        rest.operation, rest.inputs[0].default_value = 'SUBTRACT', 1
        t.links.new(t.nodes['own'].outputs[0], rest.inputs[1])
        t.links.new(rest.outputs[0], mix.inputs[0])
    t.links.new(link.from_socket, mix.inputs[6])
    t.links.new(a.outputs[0], mix.inputs[7])
    t.links.new(mix.outputs[2], shader.inputs['Base Color'])
    dye = o.data.color_attributes.new('dye', 'FLOAT_COLOR', 'CORNER')
    team = [d.value for d in o.data.attributes['team'].data]
    for f in o.data.polygons:
        c = (1, 1, 1) if team[f.index] > 0.75 else OUTER if team[f.index] > 0.25 else INNER
        for i in f.loop_indices: dye.data[i].color = (*c, 1)


def opened(name):
    from unit import BLENDS
    bpy.ops.wm.open_mainfile(filepath=f'{BLENDS}/{name}.blend')
    rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    people = sorted((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: o.name)
    for o in people:
        o.hide_set(False)
        dyed(o)
    return rig, people


def posed(rig, people, clip, second, man=None):
    act = bpy.data.actions[clip]
    rig.animation_data.action = act
    if act.slots: rig.animation_data.action_slot = act.slots[0]
    man = man if man is not None else WEARS.get(clip[-1], 0) if clip.startswith(('idle', 'walk')) else 0
    for i, o in enumerate(people): o.hide_render = i != man
    bpy.context.scene.frame_set(round(second * 30))
    bpy.context.view_layer.update()
    return man


def moments(rig, clip, n):
    """Where the drill has its keys if they are known, else evenly"""
    act = bpy.data.actions[clip]
    s = act['seconds']
    if clip == 'attack': return [0.0, 0.16, 0.30, 0.40, 0.4667, 0.5333, 0.66, 0.80][:n]
    if clip == 'die': return [0.0, 0.16, 0.34, 0.50, 0.66, 0.80, 0.92, 1.2][:n]
    return [s * (i + (0.5 if clip.startswith('walk') else 0.3)) / n for i in range(n)]


def sheet(rows, path, labels=None, quality=82, title=''):
    from PIL import Image, ImageDraw
    w, h = rows[0][0].size
    top = 18
    out = Image.new('RGB', (w * max(map(len, rows)), (h + 0) * len(rows) + top), (24, 26, 30))
    d = ImageDraw.Draw(out)
    d.text((6, 3), title, fill=(255, 255, 255))
    for j, row in enumerate(rows):
        for i, cell in enumerate(row):
            out.paste(cell, (w * i, top + h * j))
            if labels: d.text((w * i + 5, top + h * j + 4), labels[j][i], fill=(255, 255, 255))
    out.save(path, quality=quality)


def shot(tmp, **how):
    from PIL import Image
    look.shoot(tmp, **how)
    return Image.open(tmp).convert('RGB').copy()


def clips(name, folder, which=None):
    rig, people = opened(name)
    tmp = f'{folder}/.{name}-{os.getpid()}.png'
    for clip in which.split(',') if which else [a.name for a in bpy.data.actions]:
        times = moments(rig, clip, 8)
        rows, labels = [], []
        for view, yaw, pitch in (('front', 0, 6), ('side', -90, 6), ('above', 0, 86)):
            row = []
            for t in times:
                man = posed(rig, people, clip, t)
                at = (0, -0.15, 1.02) if view != 'above' else (0, -0.20, 1.0)
                if clip == 'die': at = (at[0], at[1] - 0.15, 0.85 if view != 'above' else 1.0)
                row.append(shot(tmp, at=at, yaw=yaw, pitch=pitch, tall=2.10, size=(400, 480), samples=6))
            rows.append(row)
            labels.append([f'{view} {t:.2f} s' for t in times])
        sheet(rows, f'{folder}/{clip}.webp', labels, 72, title=f'{name}: {clip}, man {man + 1}, {bpy.data.actions[clip]["seconds"]:.1f} s')
    if os.path.exists(tmp): os.remove(tmp)


def overview(name, path):
    """All clips on one picture, three quarters from the front, to look through"""
    rig, people = opened(name)
    tmp = f'{path}.{os.getpid()}.png'
    rows, labels = [], []
    for a in list(bpy.data.actions):
        times = moments(rig, a.name, 8)
        row = []
        for t in times:
            posed(rig, people, a.name, t)
            row.append(shot(tmp, at=(0, -0.15, 1.0), yaw=-38, pitch=12, tall=2.4, size=(150, 185), samples=4))
        rows.append(row)
        labels.append([f'{a.name} {t:.1f}' for t in times])
    half = (len(rows) + 1) // 2
    sheet([rows[i] + (rows[i + half] if i + half < len(rows) else []) for i in range(half)], path, [labels[i] + (labels[i + half] if i + half < len(rows) else []) for i in range(half)], title=name)
    os.remove(tmp)


def hands(name, folder, which=None):
    rig, people = opened(name)
    tmp = f'{folder}/.{name}-{os.getpid()}.png'
    rows, labels = [], []
    for clip in which.split(',') if which else [a.name for a in bpy.data.actions]:
        times = moments(rig, clip, 8)[1::2] if clip != 'idle3' else moments(rig, clip, 8)
        for side, yaw in (('R', -50), ('L', 50)):
            row, lab = [], []
            for t in times:
                posed(rig, people, clip, t)
                bone = rig.pose.bones['hand' + side]
                at = (bone.head + bone.tail) / 2
                row.append(shot(tmp, at=tuple(at), yaw=yaw, pitch=14, tall=0.34, size=(320, 320), samples=8))
                lab.append(f'{clip} {side} {t:.2f}')
            for i in range(0, len(row), 4): rows.append(row[i:i + 4]), labels.append(lab[i:i + 4])
    # Two columns of four
    half = (len(rows) + 1) // 2
    wide = [rows[i] + (rows[i + half] if i + half < len(rows) else []) for i in range(half)]
    words = [labels[i] + (labels[i + half] if i + half < len(rows) else []) for i in range(half)]
    sheet(wide, f'{folder}/hands.webp', words, title=f'{name}: both hands, 34 cm high')
    os.remove(tmp)


def stage():
    """Sky above, dark ground below, as metal mirrors them; a floor with the shadow of who stands on it. The camera sees a plain wall"""
    scene = bpy.context.scene
    world = scene.world = bpy.data.worlds.new('stage')
    world.use_nodes = True
    t = world.node_tree
    t.nodes.clear()
    def node(kind, **sets):
        n = t.nodes.new(kind)
        for key, v in sets.items(): setattr(n, key, v)
        return n
    out, mix, sky, wall = node('ShaderNodeOutputWorld'), node('ShaderNodeMixShader'), node('ShaderNodeBackground'), node('ShaderNodeBackground')
    path, coord, split, ramp = node('ShaderNodeLightPath'), node('ShaderNodeTexCoord'), node('ShaderNodeSeparateXYZ'), node('ShaderNodeValToRGB')
    t.links.new(coord.outputs['Generated'], split.inputs[0])
    shift = node('ShaderNodeMath', operation='MULTIPLY_ADD')
    shift.inputs[1].default_value, shift.inputs[2].default_value = 0.5, 0.5
    t.links.new(split.outputs[2], shift.inputs[0])
    t.links.new(shift.outputs[0], ramp.inputs[0])
    r = ramp.color_ramp
    r.elements[0].position, r.elements[0].color = 0.44, (0.055, 0.047, 0.038, 1)
    r.elements[1].position, r.elements[1].color = 1.0, (0.20, 0.32, 0.58, 1)
    for at, color in ((0.495, (0.13, 0.115, 0.09, 1)), (0.51, (0.80, 0.84, 0.86, 1)), (0.64, (0.50, 0.62, 0.80, 1))):
        r.elements.new(at).color = color
    sky.inputs[1].default_value, wall.inputs[0].default_value, wall.inputs[1].default_value = 0.95, (0.42, 0.44, 0.46, 1), 1.0
    t.links.new(ramp.outputs[0], sky.inputs[0])
    t.links.new(path.outputs['Is Camera Ray'], mix.inputs[0])
    t.links.new(sky.outputs[0], mix.inputs[1])
    t.links.new(wall.outputs[0], mix.inputs[2])
    t.links.new(mix.outputs[0], out.inputs[0])
    import math
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy, sun.data.angle, sun.data.color = 3.4, 0.05, (1.0, 0.91, 0.78)
    sun.rotation_euler = (math.radians(50), 0, math.radians(38))
    scene.collection.objects.link(sun)
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, -0.012))
    floor = bpy.context.object
    floor.name, floor.is_shadow_catcher = 'floor', True


def metals(things, keeps=None):
    """What is made of metal shines like it, unevenly; in the bakes it is only a colour, as the game does the shining"""
    import wear
    done = set()
    for thing in things:
        for m in thing.data.materials:
            name = m.name.split('|')[0].lower() if m else ''
            if not m or m.name in done or not any(n in name for n in wear.METAL) or any(n in name for n in ('wood', 'cloth', 'leather')): continue
            done.add(m.name)
            shader = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if not shader: continue
            shader.inputs['Metallic'].default_value = 1.0
            if shader.inputs['Roughness'].links: continue  # uneven already, see wear.py
            rough = shader.inputs['Roughness'].default_value
            noise, ramp = m.node_tree.nodes.new('ShaderNodeTexNoise'), m.node_tree.nodes.new('ShaderNodeMapRange')
            noise.inputs['Scale'].default_value, noise.inputs['Detail'].default_value = 24, 7
            place = m.node_tree.nodes.new('ShaderNodeNewGeometry')
            m.node_tree.links.new(place.outputs['Position'], noise.inputs['Vector'])
            m.node_tree.links.new(noise.outputs[0], ramp.inputs['Value'])
            for key, v in (('From Min', 0.3), ('From Max', 0.7), ('To Min', max(0.12, rough - 0.10)), ('To Max', rough + 0.18)): ramp.inputs[key].default_value = v
            m.node_tree.links.new(ramp.outputs[0], shader.inputs['Roughness'])


def details(name, folder, k, hold):
    """The mesh of the game in the views of studio(): head, chest, and how the weapon is held: clip,second,yaw,pitch,height,tall"""
    rig, people = opened(name)
    stage()
    k = int(k)
    posed(rig, people, 'idle' if k == 0 else f'idle{k + 1}', 0.5, k)
    head, neck = rig.pose.bones['head'], rig.pose.bones['torso']
    look.shoot(f'{folder}/{name}-game-head.png', at=(head.head.x, head.head.y - 0.02, head.head.z + 0.09), yaw=-38, pitch=4, tall=0.40, size=(620, 620), samples=28)
    look.shoot(f'{folder}/{name}-game-surface.png', at=(0.0, neck.tail.y, neck.tail.z - 0.20), yaw=-25, pitch=6, tall=0.52, size=(620, 620), samples=28)
    clip, second, yaw, pitch, up, tall = hold.split(',')
    posed(rig, people, clip, float(second), k if clip[:4] not in ('idle', 'walk') else None)
    look.shoot(f'{folder}/{name}-game-hold.png', at=(0, -0.25, float(up)), yaw=float(yaw), pitch=float(pitch), tall=float(tall), size=(760, 620), samples=28)


def studio(name, k, folder, brief='', views=(0, -35, 90, 180)):
    """Tall meshes, built anew"""
    import human
    import later
    import rig
    import wear
    bpy.ops.wm.read_factory_settings(use_empty=True)
    u = later.load(name)
    rig.extend(u.BONES)
    body, full, parts = u.build(int(k))
    pieces = u.pieces(body, full, parts, int(k))
    for p in pieces:
        p.low.hide_render = True
        team = p.team if not callable(p.team) else p.team(p.low.data.polygons[0])
        if team > 0.75: continue
        for thing in p.tall:
            for i, m in enumerate(thing.data.materials):
                if not m or '|' in m.name or 'trim' in thing.name or wear.keeps(m): continue
                key = f'{m.name}|{team}'
                n = bpy.data.materials.get(key)
                if not n:
                    n = m.copy()
                    n.name = key
                    shader = next(x for x in n.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
                    socket = shader.inputs['Base Color']
                    mix = n.node_tree.nodes.new('ShaderNodeMix')
                    mix.data_type, mix.blend_type = 'RGBA', 'MULTIPLY'
                    mix.inputs[0].default_value, mix.inputs[7].default_value = 1, (*(OUTER if team > 0.25 else INNER), 1)
                    if socket.links: n.node_tree.links.new(socket.links[0].from_socket, mix.inputs[6])
                    else: mix.inputs[6].default_value = socket.default_value
                    n.node_tree.links.new(mix.outputs[2], socket)
                thing.data.materials[i] = n
    # What closes armholes is made for the low meshes only (armoury._closed_at_joint)
    joints = [human.at(full, 'upperarm01.' + side) for side in 'RL']
    for p in pieces:
        middle = {v.index for v in p.low.data.vertices if any((v.co - j).length < 0.004 for j in joints)}
        cones = [f for f in p.low.data.polygons if middle & set(f.vertices)]
        if len(cones) < 8 or not p.tall: continue
        m = bpy.data.meshes.new('closing')
        m.from_pydata([v.co[:] for v in p.low.data.vertices], [], [tuple(f.vertices) for f in cones])
        m.materials.append(p.tall[0].data.materials[0])
        bpy.context.collection.objects.link(bpy.data.objects.new('closing', m))
    for o in bpy.data.objects:
        if o.name.startswith(('low', 'under')) or 'sheet' in o.name or any(s in o.name for s in ('tongue', 'core', 'pan fire')): o.hide_render = True
    metals([t for p in pieces for t in p.tall])
    stage()
    eye, neck = human.at(full, 'eye.L'), human.at(full, 'neck01')
    base = f'{folder}/{name}-{k}'
    if brief:  # for those beside the man who is looked at closely
        views = (-35,)
    for yaw in views: look.shoot(f'{base}-whole{yaw}.jpg', at=(0, 0, 0.96), yaw=yaw, pitch=6, tall=2.12, size=(620, 1000), samples=20)
    for yaw in (0,) if brief else (0, -42, 90): look.shoot(f'{base}-head{yaw}.jpg', at=(0, eye.y + 0.07, eye.z + 0.01), yaw=yaw, pitch=4, tall=0.40, size=(620, 620), samples=28)
    if brief: return
    look.shoot(f'{base}-chest.jpg', at=(0.0, neck.y, neck.z - 0.24), yaw=-25, pitch=6, tall=0.46, size=(620, 620), samples=28)


def faces(path, *units):
    """The clay test: every face of the units named, bald, in one grey and one light, from the front and three quarters"""
    import importlib
    import armoury
    import later
    class Enough(Exception): pass
    def enough(self, *a, **k): raise Enough
    armoury.Soldier.brows = enough  # the first thing that is done with a body
    rows, labels, cells, words = [], [], [], []
    for name in units:
        u = later.load(name)
        for k in range(3):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            try: u.build(k)
            except Enough: pass
            p = armoury.Soldier.last
            clay = bpy.data.materials.new('clay')
            clay.use_nodes = True
            shader = next(n for n in clay.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            shader.inputs['Base Color'].default_value, shader.inputs['Roughness'].default_value = (0.36, 0.35, 0.34, 1), 0.75
            for o in bpy.data.objects:
                if o.type != 'MESH': continue
                o.hide_render = o is not p.body and o not in p.balls
                o.data.materials.clear()
                o.data.materials.append(clay)
            eye = p.at('eye.L')
            pair = [shot(path + '.png', at=(0, eye.y + 0.08, eye.z - 0.015), yaw=yaw, pitch=2, tall=0.31, size=(210, 250), samples=12) for yaw in (0, -50)]
            cells += pair
            words += [f'{name} {k + 1}', '']
    for i in range(0, len(cells), 12): rows.append(cells[i:i + 12]), labels.append(words[i:i + 12])
    sheet(rows, path, labels, 84, title='Every face in clay: same light, no hair, no colour')
    os.remove(path + '.png')


def mesh(name, folder):
    """Solid, and as the triangles it is made of"""
    rig, people = opened(name)
    tmp = f'{folder}/.{name}-{os.getpid()}.png'
    row, lab = [], []
    counts = [len(o.data.polygons) for o in people]
    for man, o in enumerate(people):
        posed(rig, people, 'idle', 0, man)
        row.append(shot(tmp, at=(0, -0.1, 0.98), yaw=-30, pitch=6, tall=2.15, size=(520, 860), samples=12))
        lab.append(f'man {man + 1}')
        wire = bpy.data.materials.new('wire')
        wire.use_nodes = True
        t = wire.node_tree
        shader = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
        w, mix = t.nodes.new('ShaderNodeWireframe'), t.nodes.new('ShaderNodeMix')
        w.use_pixel_size, w.inputs[0].default_value, mix.data_type = True, 0.8, 'RGBA'
        mix.inputs[6].default_value, mix.inputs[7].default_value = (0.62, 0.62, 0.60, 1), (0.02, 0.05, 0.12, 1)
        t.links.new(w.outputs[0], mix.inputs[0])
        t.links.new(mix.outputs[2], shader.inputs['Base Color'])
        old = o.data.materials[0]
        o.data.materials[0] = wire
        row.append(shot(tmp, at=(0, -0.1, 0.98), yaw=-30, pitch=6, tall=2.15, size=(520, 860), samples=16))
        lab.append(f'{counts[man]:,} triangles')
        o.data.materials[0] = old
    sheet([row], f'{folder}/mesh.webp', [lab], title=f'{name}: the mesh of the game from near, {sum(counts):,} triangles for three men, {len(rig.data.bones)} bones with those that only move others')
    os.remove(tmp)


def holes(name, man, path, *views):
    """Thirty seconds a person instead of five minutes, and no texture hides anything"""
    import colorsys
    import rig as rigging
    from unit import finished
    man = int(man)
    rig, people = opened(name)
    stage()
    d = np.load(finished(name, man, True))
    mesh = bpy.data.meshes.new('draft')
    mesh.from_pydata(d['near_places'].tolist(), [], d['near_triangles'].tolist())
    o = bpy.data.objects.new('draft', mesh)
    bpy.context.collection.objects.link(o)
    for i, b in enumerate(rigging.BONES):
        group = o.vertex_groups.new(name=b)
        for v in np.nonzero(d['near_bones'][:, i] > 0)[0]: group.add([int(v)], float(d['near_bones'][v, i]), 'REPLACE')
    o.parent, o.matrix_parent_inverse = rig, people[man].matrix_parent_inverse
    o.modifiers.new('rig', 'ARMATURE').object = rig
    for i, n in enumerate(str(n) for n in d['names']):
        m = bpy.data.materials.new(n)
        m.use_nodes = True
        t = m.node_tree
        side, mix = t.nodes.new('ShaderNodeNewGeometry'), t.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.inputs[6].default_value = (0.75, 0.5, 0.38, 1) if 'body' in n or 'eyes' in n else (*colorsys.hsv_to_rgb((i * 0.137 + 0.15) % 0.75 + 0.08, 0.35, 0.7), 1)
        mix.inputs[7].default_value = (0.75, 0, 0, 1)
        t.links.new(side.outputs['Backfacing'], mix.inputs[0])
        t.links.new(mix.outputs[2], next(x for x in t.nodes if x.type == 'BSDF_PRINCIPLED').inputs['Base Color'])
        mesh.materials.append(m)
    mesh.polygons.foreach_set('material_index', d['near_owner'][d['near_faces']].astype('i4'))
    mesh.polygons.foreach_set('use_smooth', [True] * len(mesh.polygons))
    row = []
    for v in views:
        clip, second, bone, yaw, tall = v.split(',')
        posed(rig, people, clip, float(second), man)
        for p in people: p.hide_render = True
        o.hide_render = False
        row.append(shot(path + '.png', at=tuple(rig.matrix_world @ rig.pose.bones[bone].head), yaw=float(yaw), pitch=6, tall=float(tall), size=(560, 560), samples=8))
    sheet([row], path, [list(views)], title=f'{name} {man}: garments in clay, inner sides red')
    os.remove(path + '.png')


if __name__ == '__main__': globals()[sys.argv[1]](*sys.argv[2:])
