"""Formulas for a surface, turned into Blender's nodes.

A pattern says `height = lambda x, y: 0.02 * p.noise(x, y, 0.5) - 0.1 * (y < 0.2)`. Nothing is computed here: x and y are [Field]s, each step makes another one, and
[Graph] builds Geometry Nodes of them, Noise Texture and Math nodes, which Blender applies to a grid. numpy's functions of the same names are understood.
"""
import numpy as np

MATH = {"add": "ADD", "subtract": "SUBTRACT", "multiply": "MULTIPLY", "true_divide": "DIVIDE", "divide": "DIVIDE", "power": "POWER", "exp": "EXPONENT", "absolute": "ABSOLUTE", "fabs": "ABSOLUTE",
        "minimum": "MINIMUM", "maximum": "MAXIMUM", "sin": "SINE", "cos": "COSINE", "floor": "FLOOR", "remainder": "FLOORED_MODULO", "sqrt": "SQRT", "sign": "SIGN", "rint": "ROUND", "arctan2": "ARCTAN2", "equal": "COMPARE",
        "less": "LESS_THAN", "greater": "GREATER_THAN", "less_equal": "LESS_THAN", "greater_equal": "GREATER_THAN", "logical_and": "MULTIPLY", "logical_or": "MAXIMUM", "bitwise_and": "MULTIPLY", "bitwise_or": "MAXIMUM"}


def is_number(a): return isinstance(a, (int, float, np.number, bool, np.bool_)) or isinstance(a, np.ndarray) and a.ndim == 0


def math(name, *args):
    """One step, for numbers and fields, or for each channel of colours"""
    args = [tuple(a) if isinstance(a, (np.ndarray, list)) and np.ndim(a) == 1 else a for a in args]
    if any(isinstance(a, (tuple, Color)) for a in args):
        return Color(*(math(name, *(a[k] if isinstance(a, (tuple, Color)) else a for a in args)) for k in range(3)))
    if name == "negative": return math("multiply", args[0], -1.0)
    if name == "square": return math("multiply", args[0], args[0])
    if name == "hypot": return math("sqrt", args[0] * args[0] + args[1] * args[1])
    if all(is_number(a) for a in args): return float(getattr(np, name)(*args))
    if name == "power" and is_number(args[1]) and args[1] == 2: return math("multiply", args[0], args[0])
    if name == "multiply":
        for a, b in (args, args[::-1]):
            if is_number(a) and a == 1: return b
            if is_number(a) and a == 0: return 0.0
    if name == "add":
        for a, b in (args, args[::-1]):
            if is_number(a) and a == 0: return b
    if name == "equal": args.append(0.01)
    return made(MATH[name], *args)


_made = {}


def made(kind, *args):
    """A field, the same one for the same formula: patterns ask for one thing over and over"""
    key = kind, *((id(a),) if isinstance(a, Field) else a for a in args)
    if key not in _made: _made[key] = Field(kind, *args)
    return _made[key]


def most(*fields):
    """The largest of several"""
    out = fields[0]
    for f in fields[1:]: out = math("maximum", out, f)
    return out


def pick(number, values):
    """The value with that number, where the number is a field. Values: numbers or colours"""
    out = values[0]
    for k in range(1, len(values)): out = np.where(number > k - 0.5, values[k], out)
    return out


class Sums:
    """What fields and colours have in common"""
    def __array_ufunc__(self, ufunc, method, *args, **more): return math(ufunc.__name__, *args)

    def __array_function__(self, function, types, args, more):
        name = function.__name__
        if name == "clip": return math("minimum", math("maximum", args[0], args[1]), args[2])
        if name == "where":
            share, a, b = args
            return math("add", math("multiply", a, share), math("multiply", b, math("subtract", 1.0, share)))
        if name == "round": return math("rint", args[0])
        if name == "select":
            out = args[2] if len(args) > 2 else more.get("default", 0.0)
            for share, a in zip(args[0][::-1], args[1][::-1]): out = np.where(share, a, out)
            return out
        if name == "repeat": return Color(args[0], args[0], args[0])
        if name == "column_stack": return Color(*args[0])
        raise TypeError("no nodes for numpy." + name)

    def __add__(self, o): return math("add", self, o)
    def __radd__(self, o): return math("add", o, self)
    def __sub__(self, o): return math("subtract", self, o)
    def __rsub__(self, o): return math("subtract", o, self)
    def __mul__(self, o): return math("multiply", self, o)
    def __rmul__(self, o): return math("multiply", o, self)
    def __truediv__(self, o): return math("divide", self, o)
    def __rtruediv__(self, o): return math("divide", o, self)
    def __pow__(self, o): return math("power", self, o)
    def __mod__(self, o): return math("remainder", self, o)
    def __neg__(self): return math("negative", self)
    def __abs__(self): return math("absolute", self)
    def __lt__(self, o): return math("less", self, o)
    def __le__(self, o): return math("less_equal", self, o)
    def __gt__(self, o): return math("greater", self, o)
    def __ge__(self, o): return math("greater_equal", self, o)
    def __eq__(self, o): return math("equal", self, o)
    def __ne__(self, o): return math("subtract", 1.0, math("equal", self, o))
    def __invert__(self): return math("subtract", 1.0, self)
    __hash__ = object.__hash__
    def astype(self, kind): return self
    def __and__(self, o): return math("logical_and", self, o)
    def __rand__(self, o): return math("logical_and", o, self)
    def __or__(self, o): return math("logical_or", self, o)
    def __ror__(self, o): return math("logical_or", o, self)


class Field(Sums):
    """One number at each point. kind: a math operation, "x", "y", or "noise" """
    def __init__(self, kind, *args): self.kind, self.args = kind, args
    def __getitem__(self, key): return self         # [:, None]


class Color(Sums):
    def __init__(self, r, g, b): self.parts = r, g, b
    def __getitem__(self, key): return self.parts[key] if isinstance(key, int) else self


X, Y = Field("x"), Field("y")


class Graph:
    """Nodes for fields, in one geometry node tree. What is used twice is built once."""
    # By how much Blender's noise, from 0 to 1, has to be stretched to be about as strong as ours was, -1 to 1
    NOISE = 5.6

    def __init__(self, tree, x=None, y=None):
        self.tree, self.known, self.keep = tree, {}, []
        if x is None:
            split = tree.nodes.new("ShaderNodeSeparateXYZ")
            tree.links.new(tree.nodes.new("GeometryNodeInputPosition").outputs[0], split.inputs[0])
            x, y = split.outputs[0], split.outputs[1]
        self.known[id(X)], self.known[id(Y)] = x, y

    def plug(self, value, socket):
        if is_number(value): socket.default_value = float(value)
        else: self.tree.links.new(self.output(value), socket)

    def math(self, operation, *values):
        node = self.tree.nodes.new("ShaderNodeMath")
        node.operation = operation
        for value, socket in zip(values, node.inputs):
            if is_number(value): socket.default_value = float(value)
            else: self.tree.links.new(value if not isinstance(value, Field) else self.output(value), socket)
        return node.outputs[0]

    def output(self, field):
        if id(field) not in self.known:
            self.keep.append(field)
            self.known[id(field)] = self.noise(*field.args) if field.kind == "noise" else self.math(field.kind, *field.args)
        return self.known[id(field)]

    def noise(self, x, y, width, height, cell, cell_y, seed, octaves):
        """Walks around two circles at once, in four dimensions: so it comes back to where it was at the other edge of the patch"""
        node = self.tree.nodes.new("ShaderNodeTexNoise")
        node.noise_dimensions = "4D"
        at = self.tree.nodes.new("ShaderNodeCombineXYZ")
        shift = seed * 7.31
        for k, (value, whole, size) in enumerate(((x, width, cell), (y, height, cell_y))):
            around, radius = math("multiply", value, 2 * np.pi / whole), whole / (2 * np.pi * size)
            for j, turn in enumerate(("cos", "sin")):
                out = math("add", math("multiply", math(turn, around), radius), shift + 3.7 * (2 * k + j))
                self.plug(out, at.inputs[2 * k + j] if 2 * k + j < 3 else node.inputs["W"])
        self.tree.links.new(at.outputs[0], node.inputs["Vector"])
        for name, value in (("Scale", 1.0), ("Detail", octaves - 1.0), ("Roughness", 0.55), ("Lacunarity", 2.0)): node.inputs[name].default_value = value
        return self.math("MULTIPLY", self.math("SUBTRACT", node.outputs[0], 0.5), self.NOISE)

    def color(self, value, scale=1.0):
        """A socket with the three parts of a colour, or of a number three times"""
        parts = tuple(value.parts) if isinstance(value, Color) else (value,) * 3 if is_number(value) or isinstance(value, Field) else tuple(float(v) for v in value)
        node = self.tree.nodes.new("FunctionNodeCombineColor")
        for k in range(3): self.plug(math("multiply", parts[k], scale), node.inputs[k])
        return node.outputs[0]

    def paint(self, geometry, color, mask, rough):
        """Writes the three attributes that bake.py reads, see patch.py"""
        rest = math("subtract", 1.0, mask)
        for name, value in (("own", self.color(color, mask)), ("other", self.color(color, rest)), ("wear", self.color(Color(math("multiply", rough, mask), math("multiply", rough, rest), mask)))):
            node = self.tree.nodes.new("GeometryNodeStoreNamedAttribute")
            node.data_type, node.domain = "FLOAT_COLOR", "POINT"
            node.inputs["Name"].default_value = name
            self.tree.links.new(geometry, node.inputs[0])
            self.tree.links.new(value, node.inputs["Value"])
            geometry = node.outputs[0]
        return geometry

    def move(self, geometry, x=0.0, y=0.0, z=0.0):
        node, by = self.tree.nodes.new("GeometryNodeSetPosition"), self.tree.nodes.new("ShaderNodeCombineXYZ")
        for k, value in enumerate((x, y, z)): self.plug(value, by.inputs[k])
        self.tree.links.new(geometry, node.inputs["Geometry"])
        self.tree.links.new(by.outputs[0], node.inputs["Offset"])
        return node.outputs[0]
