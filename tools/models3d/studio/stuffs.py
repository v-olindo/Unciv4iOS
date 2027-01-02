"""
Materials of armour and of later dress, beside those of materials.py. Patterns that must be seen on a phone (rings of mail, scales, brocade) are drawn larger than life: what is
smaller than two pixels at the closest zoom only makes noise. Patterns of cloth and mail lie in the UV of the garment, in metres, so they follow sleeves and folds.
"""
import bpy
import materials as M
from materials import _blend, _bump, _mixed, _new, _node, _noise, _place, _ramp


def _maths(tree):
    def do(kind, a, b=0.0, c=0.0):
        n = tree.nodes.new('ShaderNodeMath')
        n.operation = kind
        for i, v in enumerate((a, b, c)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: tree.links.new(v, n.inputs[i])
        return n.outputs[0]
    return do


def _uv(tree, scale=1.0):
    n = tree.nodes.new('ShaderNodeUVMap')
    split = tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(n.outputs[0], split.inputs[0])
    do = _maths(tree)
    return do('MULTIPLY', split.outputs[0], scale), do('MULTIPLY', split.outputs[1], scale)


# What a garment's own UV measures: sheets of armoury.py are in metres, what is cut from the body lies on the picture of MakeHuman's skin
SHEET, BODY = 1.0, 2.5


def plate(name, color=(0.56, 0.55, 0.53), rough=0.28, age=0.22, rust=0.0):
    """Polished by hand and worn: cloudy only a little, fine scratches, brown in places if [rust]. Flat colour matters: the game mirrors the sky in it."""
    m, tree, shader = _new(name, rough)
    if not tree: return m
    place = _place(tree)
    clouds = _noise(tree, place, 9, 4, 0.5)
    base = _ramp(tree, clouds, (0.30, tuple(c * (1 - age) for c in color)), (0.62, color))
    scratches = _noise(tree, _place(tree, (30, 30, 260)), 3, 5, 0.7)
    base = _mixed(tree, base, _ramp(tree, scratches, (0.36, (0.80, 0.80, 0.80)), (0.50, (1, 1, 1))))
    if rust: base = _blend(tree, base, (0.16, 0.085, 0.045), _ramp(tree, _noise(tree, place, 17, 8, 0.7), (0.62 - 0.1 * rust, (0, 0, 0)), (0.78 - 0.1 * rust, (0.8 * rust,) * 3)))
    tree.links.new(base, shader.inputs['Base Color'])
    _bump(tree, shader, clouds, 0.002, 0.35)
    m['tone'] = [float(c) for c in color]
    return m


def mail(name, color=(0.42, 0.41, 0.40), ring=0.019, scale=SHEET):
    """Rows of rings that hang in one another, every second row shifted by half a ring"""
    m, tree, shader = _new(name, 0.5)
    if not tree: return m
    do = _maths(tree)
    x, y = _uv(tree, scale / ring)
    row = do('MULTIPLY', y, 1.30)
    odd = do('PINGPONG', do('FLOOR', row), 1.0)
    u = do('SUBTRACT', do('FRACT', do('ADD', x, do('MULTIPLY', odd, 0.5))), 0.5)
    v = do('SUBTRACT', do('FRACT', row), 0.5)
    r = do('SQRT', do('ADD', do('MULTIPLY', u, u), do('MULTIPLY', do('MULTIPLY', v, v), 0.75)))
    ring_ = do('SUBTRACT', 1.0, do('MINIMUM', do('MULTIPLY', do('ABSOLUTE', do('SUBTRACT', r, 0.36)), 5.0), 1.0))
    tree.links.new(_ramp(tree, ring_, (0.05, tuple(c * 0.26 for c in color)), (0.75, tuple(min(1, c * 1.20) for c in color))), shader.inputs['Base Color'])
    _bump(tree, shader, ring_, 0.004, 1.0)
    m['tone'] = [float(c) for c in color]
    return m


def cloth(name, color=(0.80, 0.80, 0.80), rough=0.9, worn=0.25, threads=700):
    """Fulled wool or close linen: no threads to be seen, faded and dirty by patches, in the nation's colour if it is white"""
    m, tree, shader = _new(name, rough)
    if not tree: return m
    place = _place(tree)
    patches = _ramp(tree, _noise(tree, place, 4.5, 6), (0.28, (1 - worn, 1 - worn * 1.05, 1 - worn * 1.15)), (0.60, (1, 1, 1)))
    fine = _noise(tree, place, threads / 4, 3, 0.7)
    tint = _mixed(tree, patches, _ramp(tree, fine, (0.30, (0.86, 0.86, 0.86)), (0.62, (1, 1, 1))))
    tree.links.new(_mixed(tree, tint, tuple(color)), shader.inputs['Base Color'])
    _bump(tree, shader, _noise(tree, place, 30, 4), 0.0025, 0.35)
    m['tone'] = [float(c) for c in color]
    return m


def striped(name, one, two, wide=0.030, across=False, scale=SHEET, rough=0.85):
    """Woven in stripes of two colours"""
    m, tree, shader = _new(name, rough)
    if not tree: return m
    do = _maths(tree)
    x, y = _uv(tree, scale / wide)
    k = do('GREATER_THAN', do('FRACT', y if across else x), 0.5)
    base = _blend(tree, _mixed(tree, (1, 1, 1), tuple(one)), two, k)
    tree.links.new(_mixed(tree, base, _ramp(tree, _noise(tree, _place(tree), 5, 6), (0.30, (0.80, 0.78, 0.74)), (0.60, (1, 1, 1)))), shader.inputs['Base Color'])
    m['tone'] = [float(c) for c in one]
    return m


def brocade(name, ground=(0.80, 0.80, 0.80), figure=(0.55, 0.40, 0.14), size=0.085, scale=SHEET, rough=0.5, thick=0.17):
    """Silk with a woven figure: roundels of petals, every second row shifted"""
    m, tree, shader = _new(name, rough)
    if not tree: return m
    do = _maths(tree)
    x, y = _uv(tree, scale / size)
    odd = do('PINGPONG', do('FLOOR', y), 1.0)
    u = do('SUBTRACT', do('FRACT', do('ADD', x, do('MULTIPLY', odd, 0.5))), 0.5)
    v = do('SUBTRACT', do('FRACT', y), 0.5)
    r = do('SQRT', do('ADD', do('MULTIPLY', u, u), do('MULTIPLY', v, v)))
    petals = do('MULTIPLY', do('ABSOLUTE', do('COSINE', do('MULTIPLY', do('ARCTAN2', v, u), 3.0))), 0.14)
    inside = do('LESS_THAN', do('ABSOLUTE', do('SUBTRACT', r, do('ADD', 0.20, petals))), thick * 0.30)
    dot = do('LESS_THAN', r, 0.09)
    base = _blend(tree, _mixed(tree, (1, 1, 1), tuple(ground)), figure, do('MAXIMUM', inside, dot))
    tree.links.new(_mixed(tree, base, _ramp(tree, _noise(tree, _place(tree), 5, 6), (0.30, (0.82, 0.80, 0.78)), (0.60, (1, 1, 1)))), shader.inputs['Base Color'])
    m['tone'] = [float(c) for c in ground]
    return m


def leather(name, color=(0.10, 0.055, 0.03), rough=0.5, worn=0.35):
    """Smooth, waxed or blackened: lighter where it is rubbed, cracks where it bends"""
    m, tree, shader = _new(name, rough)
    if not tree: return m
    place = _place(tree)
    base = _ramp(tree, _noise(tree, place, 10, 6), (0.30, tuple(c * (1 - worn) for c in color)), (0.62, color), (0.80, tuple(min(1, c * (1 + worn)) for c in color)))
    tree.links.new(base, shader.inputs['Base Color'])
    _bump(tree, shader, _noise(tree, place, 55, 5), 0.0025, 0.45)
    m['tone'] = [float(c) for c in color]
    return m


def felt(name, color, rough=0.95):
    """Of hats"""
    m, tree, shader = _new(name, rough)
    if not tree: return m
    place = _place(tree)
    tree.links.new(_ramp(tree, _noise(tree, place, 14, 8, 0.7), (0.30, tuple(c * 0.72 for c in color)), (0.66, tuple(min(1, c * 1.10) for c in color))), shader.inputs['Base Color'])
    _bump(tree, shader, _noise(tree, place, 120, 4, 0.8), 0.0012, 0.5)
    m['tone'] = [float(c) for c in color]
    return m
