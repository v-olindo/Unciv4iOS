"""
Surfaces of machines as Principled materials: hewn timber, forged and cast iron, bronze, paint that has seen weather, track steel, rubber, rope, canvas and raw hide.
All of it is baked (works.py). Unlike the materials of people, everything here lies in the axes of the piece it is on: grain runs along z of a beam, wherever the beam points.
Dust and mud come from where a place is in the machine: how far above the ground, and whether it looks up. Edges are found by Cycles' bevel node, corners by its occlusion node.
"""
import bpy
import matter_more  # noqa: F401, tells the exporter what these things are
from materials import _blend, _bump, _mixed, _new, _node, _noise, _ramp

MUD, DUST = (0.105, 0.074, 0.047), (0.33, 0.265, 0.185)


_ROUND = [False]


def _own(tree, scale=(1, 1, 1), moved=True):
    """Coordinates of the piece itself, another stretch of the pattern for each. They are attributes (told() in works.py), so that pieces can be joined for baking."""
    at, out = _node(tree, 'ShaderNodeAttribute', attribute_name='own'), 'Vector'
    if _ROUND[0]:  # (from the axis, along it, around it): for what is sawn or bent round z
        apart, whole = tree.nodes.new('ShaderNodeSeparateXYZ'), tree.nodes.new('ShaderNodeCombineXYZ')
        tree.links.new(at.outputs['Vector'], apart.inputs[0])
        x, y, z = apart.outputs
        tree.links.new(_math(tree, 'SQRT', _math(tree, 'ADD', _math(tree, 'MULTIPLY', x, x), _math(tree, 'MULTIPLY', y, y))), whole.inputs[0])
        tree.links.new(z, whole.inputs[1])
        tree.links.new(_math(tree, 'MULTIPLY', _math(tree, 'ARCTAN2', y, x), 0.6), whole.inputs[2])
        at, out = whole, 0
    m = tree.nodes.new('ShaderNodeMapping')
    m.inputs['Scale'].default_value = scale
    tree.links.new(at.outputs[out], m.inputs[0])
    if moved:
        who = _node(tree, 'ShaderNodeAttribute', attribute_name='who')
        far = _node(tree, 'ShaderNodeVectorMath', operation='SCALE')
        far.inputs[0].default_value = (37.0, 91.0, 53.0)
        tree.links.new(who.outputs['Fac'], far.inputs['Scale'])
        tree.links.new(far.outputs[0], m.inputs['Location'])
    return m.outputs[0]


def _math(tree, kind, a, b=None, c=None, clamp=False):
    n = _node(tree, 'ShaderNodeMath', operation=kind, use_clamp=clamp)
    for i, v in enumerate((a, b, c)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: tree.links.new(v, n.inputs[i])
    return n.outputs[0]


def _between(tree, x, low, high):
    """0 at [low], 1 at [high], softly"""
    n = tree.nodes.new('ShaderNodeMapRange')
    n.interpolation_type = 'SMOOTHSTEP'
    tree.links.new(x, n.inputs[0])
    n.inputs[1].default_value, n.inputs[2].default_value = low, high
    return n.outputs[0]


def _edges(tree, size):
    """1 on edges that stick out, 0 on flats"""
    bevel, flat, dot = tree.nodes.new('ShaderNodeBevel'), tree.nodes.new('ShaderNodeNewGeometry'), _node(tree, 'ShaderNodeVectorMath', operation='DOT_PRODUCT')
    bevel.samples = 6
    bevel.inputs[0].default_value = size
    tree.links.new(bevel.outputs[0], dot.inputs[0])
    tree.links.new(flat.outputs['Normal'], dot.inputs[1])
    turned = _between(tree, _math(tree, 'SUBTRACT', 1.0, dot.outputs['Value']), 0.004, 0.10)
    return _math(tree, 'MULTIPLY', turned, _open(tree, size * 2.5, 0.45, 0.75))


def _open(tree, far, low=0.35, high=0.95):
    """0 in corners and under things, 1 where nothing is near"""
    n = _node(tree, 'ShaderNodeAmbientOcclusion', samples=6, only_local=False)
    n.inputs['Distance'].default_value = far
    return _between(tree, n.outputs['AO'], low, high)


def _world(tree):
    g = tree.nodes.new('ShaderNodeNewGeometry')
    place, way = tree.nodes.new('ShaderNodeSeparateXYZ'), tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(g.outputs['Position'], place.inputs[0])
    tree.links.new(g.outputs['Normal'], way.inputs[0])
    return place.outputs, way.outputs


def _as_rough(tree, share, to):
    """Roughness goes to [to] by that share: what is rusty, dusty or muddy is dull, what is rubbed shines. From 0.76 on the game takes metal for rust and mirrors nothing in it."""
    shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    into = shader.inputs['Roughness']
    was = into.links[0].from_socket if into.is_linked else into.default_value
    n = tree.nodes.new('ShaderNodeMix')
    n.data_type, n.clamp_factor = 'FLOAT', True
    tree.links.new(share, n.inputs[0])
    if isinstance(was, float): n.inputs[2].default_value = was
    else: tree.links.new(was, n.inputs[2])
    n.inputs[3].default_value = to
    tree.links.new(n.outputs[0], into)


def _weather(tree, color, dust, mud, height):
    """Dust on what looks up, mud from the ground to [height]"""
    place, way = _world(tree)
    rough = _noise(tree, _own(tree), 5.0, 8, 0.65)
    if dust:
        settled = _math(tree, 'MULTIPLY', _between(tree, way[2], 0.35, 1.0), _between(tree, rough, 0.30, 0.72))
        color = _blend(tree, color, DUST, _math(tree, 'MULTIPLY', settled, dust))
        _as_rough(tree, _math(tree, 'MULTIPLY', settled, min(1, 1.8 * dust)), 0.88)
    if mud:
        line = _math(tree, 'ADD', _math(tree, 'DIVIDE', place[2], -height), _math(tree, 'MULTIPLY', rough, 1.9))
        where = _between(tree, line, 0.15, 0.95)
        color = _blend(tree, color, MUD, _math(tree, 'MULTIPLY', where, mud))
        _as_rough(tree, _math(tree, 'MULTIPLY', where, min(1, 1.3 * mud)), 0.92)
    return color


def _cut_across(tree):
    """(where the wood is cut across its grain, its rings, cracks that run out from the heart)"""
    facing = _node(tree, 'ShaderNodeAttribute', attribute_name='facing')
    way, place = tree.nodes.new('ShaderNodeSeparateXYZ'), tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(facing.outputs['Vector'], way.inputs[0])
    across = _between(tree, _math(tree, 'ABSOLUTE', way.outputs[2]), 0.72, 0.93)
    own, who = _node(tree, 'ShaderNodeAttribute', attribute_name='own'), _node(tree, 'ShaderNodeAttribute', attribute_name='who')
    tree.links.new(own.outputs['Vector'], place.inputs[0])
    # The heart is never quite in the middle of a beam
    x = _math(tree, 'ADD', place.outputs[0], _math(tree, 'MULTIPLY', _math(tree, 'SUBTRACT', who.outputs['Fac'], 0.5), 0.09))
    y = _math(tree, 'ADD', place.outputs[1], _math(tree, 'MULTIPLY', _math(tree, 'SUBTRACT', _math(tree, 'FRACT', _math(tree, 'MULTIPLY', who.outputs['Fac'], 7.3)), 0.5), 0.09))
    wobble = _noise(tree, _own(tree, (9, 9, 9)), 1.5, 3, 0.5)
    r = _math(tree, 'ADD', _math(tree, 'SQRT', _math(tree, 'ADD', _math(tree, 'MULTIPLY', x, x), _math(tree, 'MULTIPLY', y, y))), _math(tree, 'MULTIPLY', wobble, 0.022))
    rings = _math(tree, 'ADD', _math(tree, 'MULTIPLY', _math(tree, 'SINE', _math(tree, 'MULTIPLY', r, 560.0)), 0.30), _math(tree, 'MULTIPLY', _noise(tree, _own(tree, (60, 60, 60)), 2.0, 5, 0.6), 0.9))
    polar = tree.nodes.new('ShaderNodeCombineXYZ')
    tree.links.new(_math(tree, 'ADD', _math(tree, 'MULTIPLY', _math(tree, 'ARCTAN2', y, x), 1.9), _math(tree, 'MULTIPLY', wobble, 0.35)), polar.inputs[0])
    tree.links.new(_math(tree, 'MULTIPLY', r, 2.2), polar.inputs[1])
    tree.links.new(_math(tree, 'MULTIPLY', who.outputs['Fac'], 31.0), polar.inputs[2])
    edge = _node(tree, 'ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE', Scale=1.0)
    tree.links.new(polar.outputs[0], edge.inputs['Vector'])
    # Wide where the wood dried first, at the rim; closed towards the heart
    star = _math(tree, 'MULTIPLY', _between(tree, edge.outputs['Distance'], 0.050, 0.012), _between(tree, r, 0.015, 0.060))
    return across, _between(tree, rings, 0.05, 0.85), star


def timber(name, color=(0.25, 0.145, 0.070), grey=0.30, rough=0.8, hewn=0.006, dirt=0.75, dust=0.25, mud=0.55, height=0.55, cracks=1.0):
    """Oak or ash in heavy sections: long grain, shakes along it, knots, silvered by weather where it lies open, adze marks. Where it is cut across: rings, darker, with cracks that run out from the heart"""
    m, tree, shader = _new(name, rough)
    if not tree: return m
    if not _ROUND[0]: m['grain'] = True  # works.told turns its own axes so that z is the longest
    end = None if _ROUND[0] else _cut_across(tree)
    fine, coarse = _own(tree, (30, 30, 1.9)), _own(tree, (7, 7, 0.45))
    grain = _noise(tree, fine, 3.2, 12, 0.74)
    bands = _noise(tree, coarse, 2.2, 5, 0.6)
    base = _ramp(tree, grain, (0.30, tuple(c * 0.42 for c in color)), (0.50, color), (0.70, tuple(min(1, c * 1.55) for c in color)))
    base = _mixed(tree, base, _ramp(tree, bands, (0.32, (0.62, 0.58, 0.55)), (0.62, (1.12, 1.08, 1.0))))
    # Here it stood wet, there the sun was on it: patches as long as an arm, and pale fibres that stand up between the eroded ones
    patch = _noise(tree, _own(tree, (3.1, 3.1, 1.3)), 1.3, 6, 0.62)
    base = _mixed(tree, base, _ramp(tree, patch, (0.34, (0.50, 0.47, 0.45)), (0.52, (1.0, 1.0, 1.0)), (0.70, (1.34, 1.30, 1.22))))
    fibre = _noise(tree, _own(tree, (120, 120, 7.0)), 2.0, 6, 0.70)
    base = _mixed(tree, base, _ramp(tree, fibre, (0.36, (0.66, 0.64, 0.62)), (0.52, (1.0, 1.0, 1.0)), (0.66, (1.42, 1.38, 1.30))))
    if grey:
        _, way = _world(tree)
        bare = _math(tree, 'MULTIPLY', _between(tree, bands, 0.38, 0.66), _math(tree, 'ADD', _math(tree, 'MULTIPLY', _between(tree, way[2], -0.4, 0.9), 0.7), 0.3))
        silver = _ramp(tree, grain, (0.34, (0.070, 0.061, 0.050)), (0.62, (0.255, 0.230, 0.195)))
        n = tree.nodes.new('ShaderNodeMix')
        n.data_type = 'RGBA'
        tree.links.new(_math(tree, 'MULTIPLY', bare, grey * 1.6, clamp=True), n.inputs[0])
        tree.links.new(base, n.inputs[6])
        tree.links.new(silver, n.inputs[7])
        base = n.outputs[2]
    knots = _node(tree, 'ShaderNodeTexVoronoi', Scale=1.0)
    tree.links.new(_own(tree, (4.2, 4.2, 1.5)), knots.inputs['Vector'])
    eye = _between(tree, knots.outputs['Distance'], 0.16, 0.07)
    base = _blend(tree, base, tuple(c * 0.22 for c in color), _math(tree, 'MULTIPLY', eye, 0.85))
    split = _node(tree, 'ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE', Scale=1.0)
    tree.links.new(_own(tree, (8.5, 8.5, 0.42)), split.inputs['Vector'])
    shake = _math(tree, 'MULTIPLY', _between(tree, split.outputs['Distance'], 0.030, 0.006), _math(tree, 'MULTIPLY', _between(tree, bands, 0.46, 0.60), cracks))
    # Checks as thin as a knife, which open and end again within a hand's breadth; the soft wood between the rings worn into pits; and holes of nails and pegs that are gone
    thin = _node(tree, 'ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE', Scale=1.0)
    wander = _node(tree, 'ShaderNodeVectorMath', operation='ADD')
    tree.links.new(_own(tree, (30, 30, 2.3)), wander.inputs[0])
    sway = _node(tree, 'ShaderNodeVectorMath', operation='SCALE')
    sway.inputs['Scale'].default_value = 0.35
    bent_ = _node(tree, 'ShaderNodeTexNoise', Scale=1.0, Detail=3.0)
    tree.links.new(_own(tree, (9, 9, 5)), bent_.inputs['Vector'])
    tree.links.new(bent_.outputs['Color'], sway.inputs[0])
    tree.links.new(sway.outputs[0], wander.inputs[1])
    tree.links.new(wander.outputs[0], thin.inputs['Vector'])
    check = _math(tree, 'MULTIPLY', _between(tree, thin.outputs['Distance'], 0.075, 0.018), _between(tree, _noise(tree, _own(tree, (6, 6, 3.2)), 1.7, 4, 0.6), 0.50, 0.60))
    pits = _between(tree, _noise(tree, _own(tree, (210, 210, 38)), 1.0, 4, 0.7), 0.56, 0.66)
    shake = _math(tree, 'MAXIMUM', shake, _math(tree, 'MULTIPLY', check, 0.9 * min(1.0, cracks)))
    base = _mixed(tree, base, _ramp(tree, pits, (0.0, (1, 1, 1)), (1.0, (0.52, 0.49, 0.46))))
    if hewn:
        nails = _node(tree, 'ShaderNodeTexVoronoi', Scale=1.0)
        tree.links.new(_own(tree, (5.3, 5.3, 2.6)), nails.inputs['Vector'])
        shake = _math(tree, 'MAXIMUM', shake, _between(tree, nails.outputs['Distance'], 0.040, 0.030))
    if end:
        across, heart, star = end
        ring = _ramp(tree, heart, (0.20, tuple(c * 0.34 for c in color)), (0.75, tuple(c * 0.86 + 0.012 for c in color)))
        n = tree.nodes.new('ShaderNodeMix')
        n.data_type = 'RGBA'
        for i, v in ((0, across), (6, base), (7, ring)): tree.links.new(v, n.inputs[i])
        base = n.outputs[2]
        shake = _math(tree, 'ADD', _math(tree, 'MULTIPLY', shake, _math(tree, 'SUBTRACT', 1.0, across)), _math(tree, 'MULTIPLY', _math(tree, 'MULTIPLY', star, across), min(1.0, cracks)))
    base = _blend(tree, base, (0.018, 0.012, 0.008), _math(tree, 'MULTIPLY', shake, 0.9))
    base = _mixed(tree, base, _ramp(tree, _edges(tree, 0.012), (0.0, (1, 1, 1)), (1.0, (1.45, 1.38, 1.28))))
    base = _mixed(tree, base, _ramp(tree, _open(tree, 0.10), (0.0, (0.34, 0.29, 0.24)), (1.0, (1, 1, 1))), k=dirt)
    tree.links.new(_weather(tree, base, dust, mud, height), shader.inputs['Base Color'])
    _bump(tree, shader, grain, 0.005, 0.8)
    _bump(tree, shader, fibre, 0.0016, 0.8)
    _bump(tree, shader, _math(tree, 'SUBTRACT', 1.0, pits), 0.0012, 0.8)
    _bump(tree, shader, _math(tree, 'SUBTRACT', 1.0, shake), 0.012, 0.9)
    if hewn:
        chips = _node(tree, 'ShaderNodeTexVoronoi', feature='SMOOTH_F1', Scale=1.0)
        tree.links.new(_own(tree, (9, 9, 5)), chips.inputs['Vector'])
        _bump(tree, shader, chips.outputs['Distance'], hewn, 0.6)
    return m


def bent(make, name, *args, **more):
    """The same wood with its grain round z, for felloes"""
    _ROUND[0] = True
    try: return make(name, *args, **more)
    finally: _ROUND[0] = False


def iron(name, color=(0.060, 0.055, 0.052), rough=0.55, rust=0.45, beaten=0.0022, dust=0.10, mud=0.4, height=0.45, worn=(0.30, 0.285, 0.27), scale=1.0):
    """Forged by hand: black scale, rust in patches and corners, bright where it rubs"""
    m, tree, shader = _new(name, rough)
    if not tree: return m
    place = _own(tree)
    spots = _noise(tree, place, 16 * scale, 8, 0.68)
    base = _ramp(tree, spots, (0.30, tuple(c * 0.55 for c in color)), (0.60, color), (0.78, tuple(c * 1.7 for c in color)))
    if rust:
        red = _ramp(tree, _noise(tree, place, 55 * scale, 6, 0.7), (0.35, (0.070, 0.026, 0.011)), (0.65, (0.235, 0.096, 0.034)))
        n = tree.nodes.new('ShaderNodeMix')
        n.data_type = 'RGBA'
        where = _math(tree, 'ADD', _between(tree, _noise(tree, place, 7 * scale, 9, 0.72), 0.50, 0.66), _math(tree, 'MULTIPLY', _math(tree, 'SUBTRACT', 1.0, _open(tree, 0.06)), 0.5), clamp=True)
        tree.links.new(_math(tree, 'MULTIPLY', where, rust), n.inputs[0])
        _as_rough(tree, _math(tree, 'MULTIPLY', where, min(1, 1.6 * rust)), 0.92)
        tree.links.new(base, n.inputs[6])
        tree.links.new(red, n.inputs[7])
        base = n.outputs[2]
    if worn:
        rubbed = _math(tree, 'MULTIPLY', _edges(tree, 0.006), _between(tree, spots, 0.38, 0.60))
        base = _blend(tree, base, worn, rubbed)
        _as_rough(tree, rubbed, 0.34)
    tree.links.new(_weather(tree, base, dust, mud, height), shader.inputs['Base Color'])
    if beaten:
        hammer = _node(tree, 'ShaderNodeTexVoronoi', Scale=26.0 * scale, feature='SMOOTH_F1')
        tree.links.new(place, hammer.inputs['Vector'])
        _bump(tree, shader, hammer.outputs['Distance'], beaten, 0.7)
    _bump(tree, shader, spots, 0.0015, 0.5)
    return m


def bronze(name, color=(0.36, 0.215, 0.085), patina=(0.10, 0.085, 0.048), green=0.25, rough=0.42, polished=(0.66, 0.43, 0.19)):
    """Gun metal: brown where hands do not reach, green in the corners, bright on edges and where it is rubbed"""
    m, tree, shader = _new(name, rough)
    if not tree: return m
    place = _own(tree)
    clouds, spots = _noise(tree, place, 6, 7, 0.62), _noise(tree, place, 38, 7, 0.7)
    base = _ramp(tree, clouds, (0.30, patina), (0.50, tuple((a + b) / 2 for a, b in zip(color, patina))), (0.68, color))
    base = _mixed(tree, base, _ramp(tree, spots, (0.30, (0.74, 0.74, 0.74)), (0.65, (1.08, 1.08, 1.08))))
    if green: base = _blend(tree, base, (0.075, 0.150, 0.095), _math(tree, 'MULTIPLY', _math(tree, 'SUBTRACT', 1.0, _open(tree, 0.05)), _math(tree, 'MULTIPLY', _between(tree, spots, 0.42, 0.62), green * 2.2), clamp=True))
    base = _blend(tree, base, polished, _math(tree, 'MULTIPLY', _edges(tree, 0.008), 0.85))
    tree.links.new(_weather(tree, base, 0.10, 0.0, 1.0), shader.inputs['Base Color'])
    _bump(tree, shader, spots, 0.0008, 0.5)
    return m


def paint(name, color, second=None, third=None, patches=1.6, cover=(0.54, 0.60), rough=0.62, chips=0.55, under=(0.17, 0.060, 0.035), bare=(0.13, 0.122, 0.115), dust=0.32, mud=0.75, height=0.9, streaks=0.45, cast=0.0010, grime=0.7):
    """
    Oil paint on steel or wood that has been outdoors: faded unevenly, chipped along the edges down to primer and metal, dirt in the corners, streaks where rain runs, dust and mud.
    [second], [third]: colours sprayed over it in soft bands, [patches]: how many of them to a metre, [cover]: from where to where in the noise
    """
    m, tree, shader = _new(name, rough)
    if not tree: return m
    place = _own(tree)
    at = tree.nodes.new('ShaderNodeTexCoord')
    fade = _noise(tree, place, 2.6, 6, 0.6)
    def faded(c): return _ramp(tree, fade, (0.30, tuple(x * 0.80 for x in c)), (0.66, tuple(min(1, x * 1.20 + 0.008) for x in c)))
    base = faded(color)
    where = tree.nodes.new('ShaderNodeAttribute')  # the place in the whole machine, or bands would end at every plate
    where.attribute_name = 'whole'
    for i, other in enumerate((second, third)):
        if not other: continue
        move = tree.nodes.new('ShaderNodeMapping')
        move.inputs['Location'].default_value = (11.3 * (i + 1), 4.7, 2.9 * i)
        move.inputs['Scale'].default_value = (1.0, 0.72, 1.35)
        tree.links.new(where.outputs['Vector'], move.inputs[0])
        cloud = _noise(tree, move.outputs[0], patches, 2.5, 0.45)
        n = tree.nodes.new('ShaderNodeMix')
        n.data_type = 'RGBA'
        tree.links.new(_between(tree, cloud, *cover), n.inputs[0])
        tree.links.new(base, n.inputs[6])
        tree.links.new(faded(other), n.inputs[7])
        base = n.outputs[2]
    if streaks:
        run = tree.nodes.new('ShaderNodeMapping')
        run.inputs['Scale'].default_value = (15, 15, 0.8)
        tree.links.new(where.outputs['Vector'], run.inputs[0])
        _, way = _world(tree)
        side = _between(tree, _math(tree, 'ABSOLUTE', way[2]), 0.75, 0.35)
        amount = _math(tree, 'MULTIPLY', _between(tree, _noise(tree, run.outputs[0], 1.0, 5, 0.6), 0.52, 0.72), _math(tree, 'MULTIPLY', side, streaks))
        base = _mixed(tree, base, _ramp(tree, amount, (0.0, (1, 1, 1)), (1.0, (0.42, 0.36, 0.30))))
    if grime: base = _mixed(tree, base, _ramp(tree, _open(tree, 0.09, 0.25, 0.9), (0.0, (0.30, 0.27, 0.23)), (1.0, (1, 1, 1))), k=grime)
    if chips:
        spots = _noise(tree, place, 30, 9, 0.75)
        edge = _edges(tree, 0.014)
        rubbed = _math(tree, 'ADD', _math(tree, 'MULTIPLY', edge, 0.55), _math(tree, 'MULTIPLY', spots, 0.8))
        base = _mixed(tree, base, _ramp(tree, edge, (0.0, (1, 1, 1)), (1.0, (1.35, 1.33, 1.28))))
        base = _blend(tree, base, under, _math(tree, 'MULTIPLY', _between(tree, rubbed, 0.84 - 0.10 * chips, 0.88 - 0.10 * chips), 0.9))
        metal = _between(tree, rubbed, 0.89 - 0.10 * chips, 0.93 - 0.10 * chips)
        base = _blend(tree, base, bare, metal)
        _as_rough(tree, metal, 0.42)
    tree.links.new(_weather(tree, base, dust, mud, height), shader.inputs['Base Color'])
    if cast:
        _bump(tree, shader, _noise(tree, place, 42, 4, 0.6), cast, 0.7)
    _bump(tree, shader, _noise(tree, place, 7, 3, 0.5), 0.0016, 0.4)
    return m


def decal(name, color, rough=0.6, thin=0.35):
    """Stencilled or brushed on: worn through in spots"""
    return paint(name, color, rough=rough, chips=0.2, dust=0.2, mud=0.5, streaks=0.3, cast=0, grime=0.3)


def rubber(name='rubber', color=(0.026, 0.025, 0.024), mud=0.9, height=0.9):
    m, tree, shader = _new(name, 0.9)
    if not tree: return m
    spots = _noise(tree, _own(tree), 24, 8, 0.7)
    base = _ramp(tree, spots, (0.3, tuple(c * 0.6 for c in color)), (0.65, tuple(c * 1.9 for c in color)))
    base = _mixed(tree, base, _ramp(tree, _edges(tree, 0.010), (0.0, (1, 1, 1)), (1.0, (2.3, 2.2, 2.0))))
    tree.links.new(_weather(tree, base, 0.25, mud, height), shader.inputs['Base Color'])
    _bump(tree, shader, spots, 0.0015, 0.6)
    return m


def track(name='track steel', color=(0.088, 0.074, 0.062), mud=0.7):
    """Cast links: brown with rust and earth, polished where they run on the road and on the wheels"""
    m, tree, shader = _new(name, 0.86)
    if not tree: return m
    place = _own(tree)
    spots = _noise(tree, place, 30, 8, 0.7)
    base = _ramp(tree, spots, (0.30, tuple(c * 0.5 for c in color)), (0.55, color), (0.74, (0.150, 0.083, 0.044)))
    base = _blend(tree, base, MUD, _math(tree, 'MULTIPLY', _math(tree, 'SUBTRACT', 1.0, _open(tree, 0.05)), mud))
    run = _math(tree, 'MULTIPLY', _edges(tree, 0.008), 0.85)
    base = _blend(tree, base, (0.38, 0.365, 0.345), run)
    _as_rough(tree, run, 0.45)
    tree.links.new(base, shader.inputs['Base Color'])
    _bump(tree, shader, spots, 0.0022, 0.7)
    return m


def rope(name='rope', color=(0.40, 0.295, 0.165), rough=0.9, dark=0.42):
    """Laid hemp or sinew. The strands are modelled, this gives their fibres."""
    m, tree, shader = _new(name, rough)
    if not tree: return m
    fibres = _noise(tree, _own(tree), 130, 4, 0.7)
    base = _ramp(tree, fibres, (0.3, tuple(c * dark for c in color)), (0.6, color), (0.8, tuple(min(1, c * 1.3) for c in color)))
    base = _mixed(tree, base, _ramp(tree, _open(tree, 0.02, 0.3, 0.9), (0.0, (0.30, 0.26, 0.22)), (1.0, (1, 1, 1))))
    tree.links.new(base, shader.inputs['Base Color'])
    _bump(tree, shader, fibres, 0.002, 0.6)
    return m


def canvas(name, color, rough=0.9, dust=0.3, stains=0.6):
    """Tarpaulin, sacks, cushions"""
    m, tree, shader = _new(name, rough)
    if not tree: return m
    place = _own(tree)
    weave = _noise(tree, place, 320, 2, 0.5)
    spots = _noise(tree, place, 4.5, 8, 0.65)
    base = _mixed(tree, _ramp(tree, weave, (0.35, tuple(c * 0.72 for c in color)), (0.65, tuple(min(1, c * 1.12) for c in color))), _ramp(tree, spots, (0.32, (0.52, 0.48, 0.42)), (0.60, (1, 1, 1))), k=stains)
    base = _mixed(tree, base, _ramp(tree, _open(tree, 0.06, 0.3, 0.95), (0.0, (0.40, 0.36, 0.31)), (1.0, (1, 1, 1))))
    tree.links.new(_weather(tree, base, dust, 0.3, 0.5), shader.inputs['Base Color'])
    _bump(tree, shader, weave, 0.0008, 0.5)
    return m


def pelt(name, color, patch=None, rough=0.92, dust=0.16, long=0.0030):
    """Raw hide with its hair on: fine streaks the way the hair lies (down, along y of the piece), darker towards the back of the beast, [patch]: white or dun spots with sharp edges"""
    m, tree, shader = _new(name, rough)
    if not tree: return m
    hair = _noise(tree, _own(tree, (1.0, 0.085, 1.0)), 150, 3, 0.7)
    locks = _noise(tree, _own(tree, (1.0, 0.22, 1.0)), 26, 4, 0.65)
    clouds = _noise(tree, _own(tree), 2.4, 4, 0.6)
    def coat(c): return _ramp(tree, clouds, (0.30, tuple(x * 0.55 for x in c)), (0.66, tuple(min(1, x * 1.25) for x in c)))
    base = coat(color)
    if patch:
        n = tree.nodes.new('ShaderNodeMix')
        n.data_type = 'RGBA'
        edge = _math(tree, 'ADD', _noise(tree, _own(tree), 2.1, 3, 0.45), _math(tree, 'MULTIPLY', _math(tree, 'SUBTRACT', locks, 0.5), 0.10))
        tree.links.new(_between(tree, edge, 0.515, 0.535), n.inputs[0])
        tree.links.new(base, n.inputs[6])
        tree.links.new(coat(patch), n.inputs[7])
        base = n.outputs[2]
    base = _mixed(tree, base, _ramp(tree, hair, (0.30, (0.45, 0.43, 0.42)), (0.70, (1.30, 1.28, 1.24))))
    base = _mixed(tree, base, _ramp(tree, locks, (0.28, (0.62, 0.60, 0.58)), (0.60, (1.06, 1.06, 1.06))))
    base = _mixed(tree, base, _ramp(tree, _open(tree, 0.09, 0.25, 0.9), (0.0, (0.34, 0.31, 0.28)), (1.0, (1, 1, 1))))
    tree.links.new(_weather(tree, base, dust, 0.35, 0.8), shader.inputs['Base Color'])
    _bump(tree, shader, hair, long, 0.8)
    _bump(tree, shader, locks, long * 2.5, 0.6)
    return m


def stone(name='shot stone', color=(0.33, 0.31, 0.275)):
    """Round shot of limestone, dressed with a point"""
    m, tree, shader = _new(name, 0.9)
    if not tree: return m
    place = _own(tree)
    flecks = _noise(tree, place, 26, 8, 0.7)
    tree.links.new(_mixed(tree, _ramp(tree, flecks, (0.3, tuple(c * 0.55 for c in color)), (0.55, color), (0.72, tuple(min(1, c * 1.45) for c in color))), _ramp(tree, _open(tree, 0.08), (0.0, (0.4, 0.37, 0.33)), (1.0, (1, 1, 1)))), shader.inputs['Base Color'])
    pits = _node(tree, 'ShaderNodeTexVoronoi', Scale=24.0, feature='SMOOTH_F1')
    tree.links.new(place, pits.inputs['Vector'])
    _bump(tree, shader, pits.outputs['Distance'], 0.010, 0.8)
    _bump(tree, shader, flecks, 0.004, 0.6)
    return m


def flat(name, color, rough=0.5):
    """One colour: openings, lenses, the black inside of a barrel"""
    m, tree, shader = _new(name, rough)
    if tree: shader.inputs['Base Color'].default_value = (*color, 1)
    return m


def dyed(name='dyed canvas'):
    """Cloth or paint in the nation's colour: white here, the game multiplies"""
    return canvas(name, (0.80, 0.80, 0.80), dust=0.10, stains=0.35)
