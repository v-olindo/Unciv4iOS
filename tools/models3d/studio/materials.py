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
    b = _node(tree, 'ShaderNodeBump', Distance=far)
    if isinstance(strength, (int, float)): b.inputs['Strength'].default_value = strength
    else: tree.links.new(strength, b.inputs['Strength'])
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


def _edges(tree):
    """(where things stand out and are rubbed bright, where they are hollow and dirt stays), 0 to 1: Blender's pointiness, which needs the tall mesh"""
    p = tree.nodes.new('ShaderNodeNewGeometry').outputs['Pointiness']
    return _grey(tree, p, 0.512, 0.560), _grey(tree, p, 0.492, 0.440)


def _rough(tree, shader, value, *changes):
    """Gloss, uneven as it is in life. [changes]: (where, how rough it is there)"""
    for where, there in changes:
        n = tree.nodes.new('ShaderNodeMix')
        n.clamp_factor = True
        tree.links.new(where, n.inputs[0])
        if isinstance(value, (int, float)): n.inputs[2].default_value = value
        else: tree.links.new(value, n.inputs[2])
        n.inputs[3].default_value = there
        value = n.outputs[0]
    tree.links.new(value, shader.inputs['Roughness'])


def _mud(tree, color, earth=(0.155, 0.110, 0.068), high=0.62, low=0.12, most=0.85):
    """Splashes from the way: thick at the foot, none above the knee. (colour, where)"""
    at = tree.nodes.new('ShaderNodeTexCoord')
    split = tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(at.outputs['Object'], split.inputs[0])
    below = _grey(tree, split.outputs[2], high, low)
    splash = _noise(tree, _place(tree), 20, 8, 0.72)
    # The lower, the more of the noise counts as mud
    n = tree.nodes.new('ShaderNodeMath')
    n.operation = 'MULTIPLY_ADD'
    tree.links.new(below, n.inputs[0])
    n.inputs[1].default_value = 0.30
    tree.links.new(splash, n.inputs[2])
    where = _times(tree, _grey(tree, n.outputs[0], 0.62, 0.95), _grey(tree, split.outputs[2], high, high - 0.20), most)
    return _blend(tree, color, earth, where), where


def _painted(tree, name):
    """How much of something there is at a place: painted onto the body by human.complexion"""
    return _node(tree, 'ShaderNodeAttribute', attribute_name=name).outputs['Fac']


def _times(tree, *sources):
    """A product of numbers"""
    out = sources[0]
    for s in sources[1:]:
        n = tree.nodes.new('ShaderNodeMath')
        n.operation = 'MULTIPLY'
        for i, x in enumerate((out, s)):
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: tree.links.new(x, n.inputs[i])
        out = n.outputs[0]
    return out


def _grey(tree, source, low, high, a=0.0, b=1.0):
    """A number stretched from low..high to a..b"""
    n = tree.nodes.new('ShaderNodeMapRange')
    for i, x in enumerate((low, high, a, b)): n.inputs[i + 1].default_value = x
    tree.links.new(source, n.inputs[0])
    return n.outputs[0]


def _veiled(tree, color, over, amount):
    """[color] multiplied by another where there is [amount]"""
    n = tree.nodes.new('ShaderNodeMix')
    n.data_type, n.blend_type = 'RGBA', 'MULTIPLY'
    n.clamp_factor = True
    tree.links.new(amount, n.inputs[0])
    tree.links.new(color, n.inputs[6])
    n.inputs[7].default_value = (*over, 1)
    return n.outputs[2]


def skin(name, photo, tint=(1, 1, 1), sunburn=0.35):
    """
    [photo]: one of the CC0 skins of MakeHuman, which is evenly lit and clean. What makes it alive is painted over it: blood near the surface in cheeks, nose, ears and joints,
    sun on what is not covered, the shadow of a beard, hair on limbs, veins of colour, grime. One even tone would look like wax.
    """
    m, tree, shader = _new(name, 0.62)
    if not tree: return m
    picture = tree.nodes.new('ShaderNodeTexImage')
    picture.image = bpy.data.images.load(f'{human.DATA}/web/textures/skin_{photo}_bare.jpg', check_existing=True)
    paler = tree.nodes.new('ShaderNodeHueSaturation')
    paler.inputs['Saturation'].default_value, paler.inputs['Value'].default_value = 0.74, 1.04
    tree.links.new(picture.outputs[0], paler.inputs['Color'])
    grey = 0.30 * tint[0] + 0.59 * tint[1] + 0.11 * tint[2]
    color = _mixed(tree, paler.outputs[0], tuple(min(1.0, (c * 0.84 + grey * 0.16) * 1.16) for c in tint))
    place = _place(tree)
    # Uneven at every size: patches as wide as a hand, a finger, and freckles
    color = _veiled(tree, color, (1.0, 0.89, 0.82), _grey(tree, _noise(tree, place, 13, 3), 0.42, 0.66))
    color = _veiled(tree, color, (0.84, 0.82, 0.73), _grey(tree, _noise(tree, _place(tree, (1.1, 0.9, 1)), 31, 4), 0.46, 0.68))
    color = _veiled(tree, color, (0.66, 0.55, 0.47), _grey(tree, _noise(tree, place, 150, 3), 0.56, 0.72, 0, 0.8))
    # Sun: what is always covered stays pale
    sun = _painted(tree, 'tan')
    color = _veiled(tree, color, (0.84, 0.76, 0.61), sun)
    color = _veiled(tree, color, (1.0, 0.72, 0.64), _times(tree, _painted(tree, 'red'), _grey(tree, _noise(tree, place, 45, 4), 0.25, 0.60, 0.45, 1.0)))
    # Stubble, dark and a little blue under the skin, and hair on arms, shins and chest in short strokes
    color = _veiled(tree, color, (0.40, 0.40, 0.43), _times(tree, _painted(tree, 'beard'), _grey(tree, _noise(tree, place, 210, 3), 0.30, 0.62, 0.35, 1.0)))
    color = _veiled(tree, color, (0.56, 0.48, 0.42), _times(tree, _painted(tree, 'hairy'), _grey(tree, _noise(tree, _place(tree, (1, 1, 0.20)), 190, 3), 0.50, 0.66)))
    # Grime gathers below, on hands and knees, in streaks and where it is hollow
    color = _veiled(tree, color, (0.50, 0.42, 0.34), _times(tree, _painted(tree, 'dirt'), _grey(tree, _noise(tree, _place(tree, (1, 1, 0.6)), 24, 7), 0.44, 0.66)))
    tree.links.new(color, shader.inputs['Base Color'])
    shader.inputs['Subsurface Weight'].default_value, shader.inputs['Subsurface Scale'].default_value = 0.08, 0.01
    # Creases and tendons as wide as a pixel of the finished picture; finer pores would be lost
    _bump(tree, shader, _noise(tree, _place(tree, (1, 1, 0.7)), 85, 5, 0.7), 0.0030, 0.55)
    _bump(tree, shader, _noise(tree, place, 260, 2), 0.0008, 0.5)
    # Oily where sweat stands: nose, brow, shoulders
    _rough(tree, shader, 0.74, (_grey(tree, _noise(tree, place, 60, 4), 0.50, 0.30), 0.86), (_painted(tree, 'red'), 0.62), (_painted(tree, 'dirt'), 0.90))
    return m


def hide(name, color=(0.30, 0.17, 0.085), dark=0.45, rough=0.78):
    """Tanned hide: creases and scars, edges rubbed pale and smooth, dark with grease where it is touched, mud below"""
    m, tree, shader = _new(name, rough)
    if not tree: return m
    place = _place(tree)
    out, hollow = _edges(tree)
    patches = _noise(tree, place, 7)
    base = _ramp(tree, patches, (0.30, tuple(c * dark for c in color)), (0.55, color), (0.75, tuple(min(1, c * 1.55) for c in color)))
    # Creases where it was bent, long and of every size, not the plates of a dry field
    bent = _ramp(tree, _noise(tree, _place(tree, (1, 1, 0.55)), 17, 4, 0.55), (0.455, (1, 1, 1)), (0.492, (0.55, 0.55, 0.55)), (0.508, (0.55, 0.55, 0.55)), (0.545, (1, 1, 1)))
    fine = _ramp(tree, _noise(tree, place, 48, 3, 0.5), (0.44, (1, 1, 1)), (0.495, (0.72, 0.72, 0.72)), (0.505, (0.72, 0.72, 0.72)), (0.56, (1, 1, 1)))
    grain = _mixed(tree, bent, fine)
    base = _mixed(tree, base, grain, k=0.38)
    scars = _grey(tree, _noise(tree, _place(tree, (1, 0.16, 1)), 75, 2), 0.63, 0.70)
    base = _blend(tree, base, tuple(min(1, c * 1.9 + 0.03) for c in color), _times(tree, scars, 0.55))
    base = _veiled(tree, base, (0.40, 0.36, 0.32), hollow)
    base = _blend(tree, base, tuple(min(1, c * 2.1 + 0.02) for c in color), _times(tree, out, 0.70))
    base, mud = _mud(tree, base)
    tree.links.new(base, shader.inputs['Base Color'])
    _rough(tree, shader, rough, (_grey(tree, patches, 0.45, 0.70), rough - 0.18), (out, 0.52), (hollow, 0.95), (mud, 0.98))
    _bump(tree, shader, grain, 0.0011, 0.6)
    _bump(tree, shader, _noise(tree, place, 22), 0.006, 0.6)
    return m


def coat_of(name, color, points=None, rough=0.60, dapples=0.0):
    """A short coat: lighter below, and with [points] legs, muzzle and the edges of the ears in another colour. [dapples]: how much paler the rings are that greys have. Metres of horse.py."""
    m, tree, shader = _new(name, rough)
    if not tree: return m
    at = tree.nodes.new('ShaderNodeTexCoord')
    split = tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(at.outputs['Object'], split.inputs[0])
    place = _place(tree)
    base = _ramp(tree, _noise(tree, place, 3.0, 3), (0.35, tuple(c * 0.72 for c in color)), (0.65, tuple(min(1, c * 1.18) for c in color)))
    belly = _ramp(tree, split.outputs[2], (0.0, (1.25, 1.2, 1.1)), (1.0, (0.92, 0.9, 0.9)))
    base = _mixed(tree, base, belly)
    if dapples:
        cells = _node(tree, 'ShaderNodeTexVoronoi', Scale=13.0, feature='SMOOTH_F1', Smoothness=0.35)
        tree.links.new(_place(tree), cells.inputs['Vector'])
        ring = _times(tree, _grey(tree, cells.outputs['Distance'], 0.52, 0.22), _grey(tree, split.outputs[2], 0.72, 0.95), dapples)
        base = _blend(tree, base, tuple(min(1, c * 1.75) for c in color), ring)
    # Hairs lie along the body; between the muscles it is darker, and over bones and veins worn to a shine
    lie = _noise(tree, _place(tree, (70, 9, 22)), 3, 4, 0.7)
    base = _mixed(tree, base, _ramp(tree, lie, (0.30, (0.80, 0.80, 0.80)), (0.70, (1.12, 1.12, 1.12))))
    out, hollow = _edges(tree)
    base = _veiled(tree, base, (0.66, 0.62, 0.60), hollow)
    if points:
        low = _ramp(tree, split.outputs[2], (0.42, (1, 1, 1)), (0.66, (0, 0, 0)))
        base = _blend(tree, base, points, low)
        nose = tree.nodes.new('ShaderNodeMath')
        nose.operation = 'MULTIPLY_ADD'
        tree.links.new(split.outputs[1], nose.inputs[0])
        nose.inputs[1].default_value, nose.inputs[2].default_value = -4.5, -5.95  # from y -1.32 on
        base = _blend(tree, base, points, nose.outputs[0])
    base, mud = _mud(tree, base, high=0.50, most=0.70)
    tree.links.new(base, shader.inputs['Base Color'])
    _rough(tree, shader, rough, (_grey(tree, _noise(tree, place, 5), 0.42, 0.66), rough - 0.14), (out, rough - 0.16), (hollow, 0.85), (mud, 0.98))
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


def wood(name, color=(0.27, 0.15, 0.07), rough=0.70, stretch=(14, 14, 1.2)):
    """Grain that runs along z of the object, polished by hands on its edges, dry and grey in its cracks"""
    m, tree, shader = _new(name, rough)
    if not tree: return m
    out, hollow = _edges(tree)
    place = _place(tree, stretch)
    grain = _noise(tree, place, 5, 10, 0.68)
    base = _ramp(tree, grain, (0.33, tuple(c * 0.30 for c in color)), (0.5, color), (0.68, tuple(min(1, c * 1.7) for c in color)))
    base = _veiled(tree, base, (0.62, 0.58, 0.55), _grey(tree, _noise(tree, _place(tree), 6, 4), 0.48, 0.70))
    base = _veiled(tree, base, (0.38, 0.35, 0.33), hollow)
    base = _blend(tree, base, tuple(min(1, c * 1.8 + 0.03) for c in color), _times(tree, out, 0.55))
    tree.links.new(base, shader.inputs['Base Color'])
    _rough(tree, shader, rough, (_grey(tree, grain, 0.52, 0.36), 0.92), (out, 0.50), (hollow, 0.95))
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
    out, hollow = _edges(tree)
    base = _ramp(tree, spots, (0.3, tuple(c * 0.62 for c in color)), (0.65, tuple(min(1, c * 1.15) for c in color)))
    base = _blend(tree, _veiled(tree, base, (0.42, 0.38, 0.34), hollow), tuple(min(1, c * 1.35) for c in color), _times(tree, out, 0.5))
    tree.links.new(base, shader.inputs['Base Color'])
    _rough(tree, shader, rough, (_grey(tree, spots, 0.50, 0.30), min(0.97, rough + 0.14)), (out, max(0.2, rough - 0.16)), (hollow, 0.94))
    _bump(tree, shader, spots, deep, 0.6)
    return m


def woven(name, color=(0.80, 0.80, 0.80), rough=0.9, threads=150, deep=0.55):
    """Coarse homespun: threads over and under, in the nation's colour if it is white"""
    m, tree, shader = _new(name, rough)
    if not tree: return m
    place = _place(tree)
    if threads >= 200:  # threads finer than a pixel of the finished picture would only make waves with it: what is seen of them are thick and thin places in the yarn. Short ones: long streaks look like planed wood
        warp, weft = _noise(tree, _place(tree, (9, 9, 3)), 26, 3, 0.55), _noise(tree, _place(tree, (3, 3, 9)), 26, 3, 0.55)
        both = tree.nodes.new('ShaderNodeMath')
        both.operation = 'MULTIPLY'
        for i, w in enumerate((warp, weft)): tree.links.new(w, both.inputs[i])
        tint = _ramp(tree, both.outputs[0], (0.12, tuple(c * 0.93 for c in color)), (0.38, tuple(min(1, c * 1.03) for c in color)))
    waves = []
    for way in ('X', 'Z') if threads < 200 else ():
        w = _node(tree, 'ShaderNodeTexWave', bands_direction=way, Scale=threads / 6.0, Distortion=0.6)
        tree.links.new(place, w.inputs['Vector'])
        waves.append(w.outputs[1])
    if waves:
        both = tree.nodes.new('ShaderNodeMath')
        both.operation = 'MAXIMUM'
        for i, w in enumerate(waves): tree.links.new(w, both.inputs[i])
        tint = _ramp(tree, both.outputs[0], (0.0, tuple(c * deep for c in color)), (0.8, color))
    if deep > 0.6: tint = _mixed(tree, tint, _ramp(tree, _noise(tree, place, 5, 6), (0.30, (0.80, 0.77, 0.72)), (0.62, (1, 1, 1))))  # worn and washed unevenly
    tree.links.new(tint, shader.inputs['Base Color'])
    out, hollow = _edges(tree)
    # Folds are paler on their backs, where sun and rubbing take the dye, and keep the dust between them
    tint = _veiled(tree, tint, (0.55, 0.51, 0.46), hollow)
    tint = _blend(tree, tint, tuple(min(1, c * 1.22 + 0.02) for c in color), _times(tree, out, 0.55))
    stain = _grey(tree, _noise(tree, _place(tree), 8, 7, 0.7), 0.60, 0.72)
    tint = _veiled(tree, tint, (0.74, 0.67, 0.57), stain)
    tint, mud = _mud(tree, tint, most=0.60)
    tree.links.new(tint, shader.inputs['Base Color'])
    _rough(tree, shader, rough, (stain, 0.80), (mud, 0.99))
    _bump(tree, shader, both.outputs[0], 0.002 if threads < 200 else 0.0004, 0.8)  # finer ones than a pixel of the finished picture would only make spots
    return m


def dyed(name, rough=0.62):
    """Paint in the nation's colour: white here, the game multiplies. Thin over the grain of hide or wood, scratched, chipped along the edges"""
    m, tree, shader = _new(name, rough)
    if not tree: return m
    place = _place(tree)
    out, hollow = _edges(tree)
    brush = _noise(tree, _place(tree, (1, 0.12, 1)), 34, 5, 0.6)
    base = _ramp(tree, brush, (0.28, (0.56, 0.55, 0.53)), (0.60, (0.80, 0.80, 0.80)))
    base = _veiled(tree, base, (0.66, 0.60, 0.52), _grey(tree, _noise(tree, place, 7, 6, 0.7), 0.52, 0.72))
    # Blows from everywhere: long thin scratches in three ways
    cuts = None
    for scale in ((0.10, 1, 1), (1, 0.10, 1), (0.55, 0.07, 1)):
        one = _grey(tree, _noise(tree, _place(tree, scale), 62, 2, 0.5), 0.665, 0.705)
        if cuts is None: cuts = one
        else:
            n = tree.nodes.new('ShaderNodeMath')
            n.operation = 'MAXIMUM'
            tree.links.new(cuts, n.inputs[0]), tree.links.new(one, n.inputs[1])
            cuts = n.outputs[0]
    chips = _times(tree, out, _grey(tree, _noise(tree, place, 48, 5), 0.42, 0.56))
    for where in (cuts, chips): base = _blend(tree, base, (0.235, 0.165, 0.105), _times(tree, where, 0.85))
    base = _veiled(tree, base, (0.42, 0.37, 0.32), hollow)
    base, mud = _mud(tree, base, most=0.55)
    tree.links.new(base, shader.inputs['Base Color'])
    _rough(tree, shader, rough, (_grey(tree, brush, 0.35, 0.60), rough - 0.12), (cuts, 0.92), (chips, 0.92), (hollow, 0.92), (mud, 0.98))
    _bump(tree, shader, _times(tree, cuts, -1.0), 0.0016, 0.9)
    _bump(tree, shader, brush, 0.0012, 0.5)
    return m


def metal(name, color, rough=0.34, dents=0.0030, patina=(0.135, 0.215, 0.155), corroded=0.5, polish=0.17):
    """
    Beaten sheet as it is after a campaign: the marks of the hammer, scratches, edges rubbed bright, brown tarnish where no cloth reaches, and [patina] (verdigris, or rust) in spots.
    Not metallic in Blender, or its colour would be baked as black. The game knows what it is made of, and takes what is rougher than 0.8 for corroded, which does not mirror.
    """
    m, tree, shader = _new(name, rough)
    if not tree: return m
    place = _place(tree)
    out, hollow = _edges(tree)
    cloudy = _noise(tree, place, 10, 6, 0.65)
    base = _ramp(tree, cloudy, (0.30, tuple(c * 0.58 for c in color)), (0.52, color), (0.74, tuple(min(1, c * 1.20) for c in color)))
    scratch = None
    for scale in ((1, 1, 0.09), (0.09, 1, 1), (0.5, 0.5, 0.06)):
        one = _grey(tree, _noise(tree, _place(tree, scale), 95, 2, 0.5), 0.62, 0.68)
        if scratch is None: scratch = one
        else:
            n = tree.nodes.new('ShaderNodeMath')
            n.operation = 'MAXIMUM'
            tree.links.new(scratch, n.inputs[0]), tree.links.new(one, n.inputs[1])
            scratch = n.outputs[0]
    base = _blend(tree, base, tuple(min(1, c * 1.45) for c in color), _times(tree, scratch, 0.45))
    tarnish = _grey(tree, _noise(tree, place, 30, 7, 0.7), 0.50, 0.68)
    base = _veiled(tree, base, (0.52, 0.44, 0.36), tarnish)
    base = _veiled(tree, base, (0.24, 0.20, 0.17), hollow)
    base = _blend(tree, base, tuple(min(1, c * 1.50) for c in color), _times(tree, out, 0.80))
    spots = _grey(tree, _noise(tree, place, 17, 9, 0.75), 0.60 + 0.06 * (1 - corroded), 0.68 + 0.06 * (1 - corroded))
    base = _blend(tree, base, patina, _times(tree, spots, 0.80))
    tree.links.new(base, shader.inputs['Base Color'])
    _rough(tree, shader, rough, (_grey(tree, cloudy, 0.55, 0.34), rough + 0.16), (scratch, polish + 0.05), (tarnish, rough + 0.24), (hollow, 0.74), (out, polish), (spots, 0.94))
    hammer = _node(tree, 'ShaderNodeTexVoronoi', Scale=48.0, feature='SMOOTH_F1')
    tree.links.new(place, hammer.inputs['Vector'])
    _bump(tree, shader, hammer.outputs[0], dents, 0.60)
    _bump(tree, shader, cloudy, 0.004, 0.45)
    _bump(tree, shader, _times(tree, scratch, -1.0), 0.0007, 0.7)
    return m


def mail(name, color=(0.36, 0.355, 0.35), rings=46):
    """Rows of riveted rings, every second row shifted by half a ring. Twice as large as real ones, or the finished picture could not show them as rings."""
    m, tree, shader = _new(name, 0.5)
    if not tree: return m
    at = tree.nodes.new('ShaderNodeTexCoord')
    split = tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(at.outputs['Object'], split.inputs[0])
    def math_(kind, a, b=0.0, c=0.0):
        n = tree.nodes.new('ShaderNodeMath')
        n.operation = kind
        for i, v in enumerate((a, b, c)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: tree.links.new(v, n.inputs[i])
        return n.outputs[0]
    x, y, z = split.outputs
    # Laid on from in front and behind, or from the sides, whichever a place looks to: rings stay round on arms, too
    facing = tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(tree.nodes.new('ShaderNodeNewGeometry').outputs['True Normal'], facing.inputs[0])
    sideways = math_('GREATER_THAN', math_('ABSOLUTE', facing.outputs[0]), math_('MULTIPLY', math_('ABSOLUTE', facing.outputs[1]), 1.15))
    angle = math_('MULTIPLY', math_('ADD', math_('MULTIPLY', x, math_('SUBTRACT', 1.0, sideways)), math_('MULTIPLY', y, sideways)), float(rings))
    row = math_('MULTIPLY', z, rings * 1.25)
    shift = math_('MULTIPLY', math_('PINGPONG', math_('FLOOR', row), 1.0), 0.5)
    u = math_('SUBTRACT', math_('FRACT', math_('ADD', angle, shift)), 0.5)
    v = math_('SUBTRACT', math_('FRACT', row), 0.5)
    r = math_('SQRT', math_('ADD', math_('MULTIPLY', u, u), math_('MULTIPLY', math_('MULTIPLY', v, v), 0.8)))
    ring = math_('SUBTRACT', 1.0, math_('MINIMUM', math_('MULTIPLY', math_('ABSOLUTE', math_('SUBTRACT', r, 0.36)), 5.5), 1.0))
    tree.links.new(_ramp(tree, ring, (0.05, tuple(c * 0.34 for c in color)), (0.7, tuple(min(1, c * 1.25) for c in color))), shader.inputs['Base Color'])
    rust = _grey(tree, _noise(tree, _place(tree), 9, 7, 0.7), 0.56, 0.70)
    now = shader.inputs['Base Color'].links[0].from_socket
    tree.links.new(_blend(tree, now, (0.115, 0.060, 0.034), _times(tree, rust, 0.60)), shader.inputs['Base Color'])
    _rough(tree, shader, 0.72, (ring, 0.34), (rust, 0.78))
    _bump(tree, shader, ring, 0.005, 0.8)
    return m


def feather(name, color=(0.62, 0.58, 0.50), tip=(0.10, 0.08, 0.07)):
    m, tree, shader = _new(name, 0.7)
    if not tree: return m
    place = _place(tree, (40, 40, 260))
    tree.links.new(_ramp(tree, _noise(tree, place, 2, 4), (0.35, tuple(c * 0.6 for c in color)), (0.6, color)), shader.inputs['Base Color'])
    return m
