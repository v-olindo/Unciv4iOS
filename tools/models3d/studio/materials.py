"""
What things are made of, as Principled materials of Blender. Roughness and metals after physicallybased.info, as in tools/models3d/matter.py.
All relief and colour here is baked into the pictures of the finished model, see maps.py.
"""
import bpy
import human


def _new(name, rough, metal=0.0):
    m = bpy.data.materials.get(name)
    if m: return m, None, None
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    tree = m.node_tree
    shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Roughness'].default_value, shader.inputs['Metallic'].default_value = rough, metal
    return m, tree, shader


def _node(tree, kind, **inputs):
    n = tree.nodes.new(kind)
    for name, value in inputs.items():
        if name in n.inputs: n.inputs[name].default_value = value
        else: setattr(n, name, value)
    return n


def _ramp(tree, source, *stops):
    n = tree.nodes.new('ShaderNodeValToRGB')
    while len(n.color_ramp.elements) < len(stops): n.color_ramp.elements.new(0.5)
    for e, (at, color) in zip(n.color_ramp.elements, stops): e.position, e.color = at, (*color, 1)
    tree.links.new(source, n.inputs[0])
    return n.outputs[0]


def _place(tree, scale=(1, 1, 1)):
    at = tree.nodes.new('ShaderNodeTexCoord')
    m = tree.nodes.new('ShaderNodeMapping')
    m.inputs['Scale'].default_value = scale
    tree.links.new(at.outputs['Object'], m.inputs[0])
    return m.outputs[0]


def _bump(tree, shader, height, far, strength=1.0):
    b = _node(tree, 'ShaderNodeBump', Distance=far, Strength=strength)
    tree.links.new(height, b.inputs['Height'])
    before = shader.inputs['Normal'].links
    if before: tree.links.new(before[0].from_socket, b.inputs['Normal'])
    tree.links.new(b.outputs[0], shader.inputs['Normal'])


def _noise(tree, place, scale, detail=6.0, rough=0.6):
    n = _node(tree, 'ShaderNodeTexNoise', Scale=scale, Detail=detail, Roughness=rough)
    tree.links.new(place, n.inputs['Vector'])
    return n.outputs[0]


def _mixed(tree, a, b, kind='MULTIPLY', k=1.0):
    n = tree.nodes.new('ShaderNodeMix')
    n.data_type, n.blend_type = 'RGBA', kind
    n.inputs[0].default_value = k
    for value, socket in ((a, n.inputs[6]), (b, n.inputs[7])):
        if isinstance(value, tuple): socket.default_value = (*value, 1)
        else: tree.links.new(value, socket)
    return n.outputs[2]


def skin(name, photo, tint=(1, 1, 1), sunburn=0.35):
    """[photo]: one of the CC0 skins of MakeHuman. Pores and veins in relief, hands and face weathered, dirt where it gathers."""
    m, tree, shader = _new(name, 0.48)
    if not tree: return m
    picture = tree.nodes.new('ShaderNodeTexImage')
    picture.image = bpy.data.images.load(f'{human.DATA}/web/textures/skin_{photo}_bare.jpg', check_existing=True)
    place = _place(tree)
    blotches = _ramp(tree, _noise(tree, place, 9), (0.35, (0.72, 0.58, 0.50)), (0.62, (1, 1, 1)))
    color = _mixed(tree, _mixed(tree, picture.outputs[0], tint), blotches, k=sunburn)
    tree.links.new(color, shader.inputs['Base Color'])
    shader.inputs['Subsurface Weight'].default_value, shader.inputs['Subsurface Scale'].default_value = 0.12, 0.02
    _bump(tree, shader, _noise(tree, place, 260, 2), 0.0006, 0.5)
    return m


def hide(name, color=(0.30, 0.17, 0.085), dark=0.45, rough=0.78):
    """Tanned hide: creases, scars and lighter worn ridges"""
    m, tree, shader = _new(name, rough)
    if not tree: return m
    place = _place(tree)
    patches = _noise(tree, place, 7)
    base = _ramp(tree, patches, (0.30, tuple(c * dark for c in color)), (0.55, color), (0.75, tuple(min(1, c * 1.55) for c in color)))
    cells = _node(tree, 'ShaderNodeTexVoronoi', Scale=95.0, feature='DISTANCE_TO_EDGE')
    tree.links.new(place, cells.inputs['Vector'])
    grain = _ramp(tree, cells.outputs[0], (0.0, (0.62, 0.62, 0.62)), (0.10, (1, 1, 1)))
    tree.links.new(_mixed(tree, base, grain, k=0.7), shader.inputs['Base Color'])
    _bump(tree, shader, grain, 0.0015, 0.5)
    _bump(tree, shader, _noise(tree, place, 22), 0.008, 0.6)
    return m


def coat_of(name, color, points=None, rough=0.60):
    """A short coat: lighter below, and with [points] legs, muzzle and the edges of the ears in another colour. Metres of horse.py."""
    m, tree, shader = _new(name, rough)
    if not tree: return m
    at = tree.nodes.new('ShaderNodeTexCoord')
    split = tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(at.outputs['Object'], split.inputs[0])
    place = _place(tree)
    base = _ramp(tree, _noise(tree, place, 3.0, 3), (0.35, tuple(c * 0.72 for c in color)), (0.65, tuple(min(1, c * 1.18) for c in color)))
    belly = _ramp(tree, split.outputs[2], (0.0, (1.25, 1.2, 1.1)), (1.0, (0.92, 0.9, 0.9)))
    base = _mixed(tree, base, belly)
    if points:
        low = _ramp(tree, split.outputs[2], (0.42, (1, 1, 1)), (0.66, (0, 0, 0)))
        base = _blend(tree, base, points, low)
        nose = tree.nodes.new('ShaderNodeMath')
        nose.operation = 'MULTIPLY_ADD'
        tree.links.new(split.outputs[1], nose.inputs[0])
        nose.inputs[1].default_value, nose.inputs[2].default_value = -4.5, -5.95  # from y -1.32 on
        base = _blend(tree, base, points, nose.outputs[0])
    tree.links.new(base, shader.inputs['Base Color'])
    short = _noise(tree, _place(tree, (160, 30, 30)), 4, 3)
    _bump(tree, shader, short, 0.0012, 0.4)
    return m


def _blend(tree, a, color, amount):
    n = tree.nodes.new('ShaderNodeMix')
    n.data_type = 'RGBA'
    n.clamp_factor = True
    tree.links.new(amount, n.inputs[0])
    tree.links.new(a, n.inputs[6])
    n.inputs[7].default_value = (*color, 1)
    return n.outputs[2]


def strands(name, color, tips=1.5, rough=0.55, change=0.5):
    """Hair and fur: every strand a little different, roots darker than tips"""
    m, tree, shader = _new(name, rough)
    if not tree: return m
    info = tree.nodes.new('ShaderNodeNewGeometry')
    each = _ramp(tree, info.outputs['Random Per Island'], (0.0, tuple(c * (1 - change) for c in color)), (1.0, tuple(min(1, c * (1 + change)) for c in color)))
    at = tree.nodes.new('ShaderNodeUVMap')
    split = tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(at.outputs[0], split.inputs[0])
    along = _ramp(tree, split.outputs[0], (0.0, (0.45, 0.42, 0.40)), (0.6, (1, 1, 1)), (1.0, (min(tips, 2),) * 3))
    tree.links.new(_mixed(tree, each, along), shader.inputs['Base Color'])
    return m


def wood(name, color=(0.27, 0.15, 0.07), rough=0.62, stretch=(14, 14, 1.2)):
    """Grain that runs along z of the object"""
    m, tree, shader = _new(name, rough)
    if not tree: return m
    place = _place(tree, stretch)
    grain = _noise(tree, place, 5, 10, 0.68)
    tree.links.new(_ramp(tree, grain, (0.33, tuple(c * 0.35 for c in color)), (0.5, color), (0.68, tuple(min(1, c * 1.7) for c in color))), shader.inputs['Base Color'])
    _bump(tree, shader, grain, 0.006, 0.7)
    return m


def stone(name, color=(0.24, 0.235, 0.22), rough=0.72):
    m, tree, shader = _new(name, rough)
    if not tree: return m
    place = _place(tree)
    flecks = _noise(tree, place, 60, 8, 0.7)
    tree.links.new(_ramp(tree, flecks, (0.3, tuple(c * 0.5 for c in color)), (0.55, color), (0.7, tuple(min(1, c * 1.7) for c in color))), shader.inputs['Base Color'])
    _bump(tree, shader, _noise(tree, place, 30), 0.006, 0.7)
    return m


def plain(name, color, rough=0.7, metal=0.0, bumps=40, deep=0.002):
    m, tree, shader = _new(name, rough, metal)
    if not tree: return m
    place = _place(tree)
    spots = _noise(tree, place, bumps)
    tree.links.new(_ramp(tree, spots, (0.3, tuple(c * 0.62 for c in color)), (0.65, tuple(min(1, c * 1.15) for c in color))), shader.inputs['Base Color'])
    _bump(tree, shader, spots, deep, 0.6)
    return m


def woven(name, color=(0.80, 0.80, 0.80), rough=0.9, threads=150):
    """Coarse homespun: threads over and under, in the nation's colour if it is white"""
    m, tree, shader = _new(name, rough)
    if not tree: return m
    place = _place(tree)
    waves = []
    for way in ('X', 'Z'):
        w = _node(tree, 'ShaderNodeTexWave', bands_direction=way, Scale=threads / 6.0, Distortion=0.6)
        tree.links.new(place, w.inputs['Vector'])
        waves.append(w.outputs[1])
    both = tree.nodes.new('ShaderNodeMath')
    both.operation = 'MAXIMUM'
    for i, w in enumerate(waves): tree.links.new(w, both.inputs[i])
    tint = _ramp(tree, both.outputs[0], (0.0, tuple(c * 0.55 for c in color)), (0.8, color))
    tree.links.new(tint, shader.inputs['Base Color'])
    _bump(tree, shader, both.outputs[0], 0.002, 0.8)
    return m


def dyed(name, rough=0.85):
    """Paint and cloth in the nation's colour: white here, the game multiplies"""
    return plain(name, (0.80, 0.80, 0.80), rough, bumps=30)
