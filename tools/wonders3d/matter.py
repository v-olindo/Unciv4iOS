"""Materials of the wonders: Principled BSDFs whose colour and roughness follow from their shape, as weathering does.

Base colours are linear. Where they start from an entry of physicallybased.info (CC0), as in tools/materials3d/reference.json of the materials for buildings, it says so.
"""
import bpy

REFERENCE = {   # physicallybased.info, linear
    "Marble": (0.830, 0.791, 0.753), "Concrete": (0.510, 0.510, 0.510), "Sand": (0.440, 0.386, 0.231), "Brick": (0.262, 0.095, 0.061),
    "Gold": (1.059, 0.773, 0.307), "Copper": (0.932, 0.623, 0.522), "Brass": (0.910, 0.778, 0.423),
}


def linear(text):
    """#RRGGBB to linear"""
    c = [int(text[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


class Nodes:
    """Shader nodes as expressions"""

    def __init__(self, tree):
        self.tree = tree

    def new(self, kind, inputs=(), out=0, **settings):
        n = self.tree.nodes.new(kind)
        for k, v in settings.items(): setattr(n, k, v)
        for k, v in (inputs.items() if isinstance(inputs, dict) else enumerate(inputs)):
            if v is None: continue
            if isinstance(v, bpy.types.NodeSocket): self.tree.links.new(v, n.inputs[k])
            else: n.inputs[k].default_value = v
        return n.outputs[out]

    def math(self, op, a, b=None, c=None, clamp=False): return self.new("ShaderNodeMath", [a, b, c], operation=op, use_clamp=clamp)
    def times(self, a, b): return self.math("MULTIPLY", a, b)
    def plus(self, a, b): return self.math("ADD", a, b)

    def ramp(self, x, low, high, a=0.0, b=1.0, soft=True):
        return self.new("ShaderNodeMapRange", {"Value": x, "From Min": low, "From Max": high, "To Min": a, "To Max": b}, interpolation_type="SMOOTHSTEP" if soft else "LINEAR")

    def mix(self, share, a, b, how="MIX"):
        def color(c): return c if isinstance(c, bpy.types.NodeSocket) else (*c[:3], 1)
        n = self.tree.nodes.new("ShaderNodeMix")
        n.data_type, n.blend_type = "RGBA", how
        for i, v in ((0, share), (6, color(a)), (7, color(b))):
            if isinstance(v, bpy.types.NodeSocket): self.tree.links.new(v, n.inputs[i])
            else: n.inputs[i].default_value = v
        return n.outputs[2]

    def place(self): return self.new("ShaderNodeNewGeometry", out=0)
    def split(self, v): return self.tree.nodes[self.new("ShaderNodeSeparateXYZ", [v]).node.name].outputs
    def up(self): return self.split(self.new("ShaderNodeNewGeometry", out=1))[2]
    def height(self): return self.split(self.place())[2]
    def edge(self): return self.new("ShaderNodeNewGeometry", out=7)

    def noise(self, scale, detail=4.0, stretch=(1, 1, 1), rough=0.55, twist=0.0):
        at = self.new("ShaderNodeMapping", {"Vector": self.place(), "Scale": stretch}) if stretch != (1, 1, 1) else self.place()
        return self.new("ShaderNodeTexNoise", {"Vector": at, "Scale": scale, "Detail": detail, "Roughness": rough, "Distortion": twist})

    def hollow(self, reach):
        """1 in corners and hollows, 0 in the open"""
        return self.math("SUBTRACT", 1.0, self.new("ShaderNodeAmbientOcclusion", {"Distance": reach}, out=1, samples=12))


def material(name, base, rough=0.8, metal=0.0, tones=None, dirt=None, hollow=0.0, reach=0.5, worn=None, edge=0.0, streaks=None, top=None, blocks=None, grain=(2.0, 0.10), bump=0.0, more=None):
    """
    base, tones: clean colour, and others it wanders to. dirt with `hollow`: colour and strength in corners within `reach` metres. worn with `edge`: on arrises.
    streaks: (colour, strength), where rain runs down. top: (colour, strength) on what looks up. grain: size (1/m) and strength of fine variation.
    blocks: (width, height, joint, colour of the joint, difference between blocks): courses of masonry on walls, by place.
    more: a function (nodes, colour, roughness) -> (colour, roughness) for anything else.
    """
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    shader = t.nodes["Principled BSDF"]
    n = Nodes(t)
    color = n.mix(0.0, base, base)
    roughness = n.plus(rough, 0.0)
    for i, tone in enumerate(tones or []):
        color = n.mix(n.ramp(n.noise(0.15 * grain[0] * (1 + i * 0.7), 5), 0.45, 0.68), color, tone)
    fine = n.noise(grain[0] * 4, 6)
    color = n.mix(1.0, color, n.mix(n.ramp(fine, 0.3, 0.7, soft=False), (1 - grain[1],) * 3, (1 + grain[1],) * 3), "MULTIPLY")
    if blocks:
        w, h, joint, between, differ = blocks
        x, y, z = n.split(n.place())
        nx, ny, _ = n.split(n.new("ShaderNodeNewGeometry", out=3))
        side = n.math("GREATER_THAN", n.math("ABSOLUTE", nx), n.math("ABSOLUTE", ny))
        along = n.plus(n.times(side, y), n.times(n.math("SUBTRACT", 1.0, side), x))
        at = n.new("ShaderNodeCombineXYZ", [along, z, 0.0])
        brick = t.nodes.new("ShaderNodeTexBrick")
        t.links.new(at, brick.inputs["Vector"])
        for k, v in (("Color1", (1 - differ,) * 3 + (1,)), ("Color2", (1 + differ,) * 3 + (1,)), ("Mortar", (1, 1, 1, 1)), ("Scale", 1.0), ("Mortar Size", joint / 2), ("Brick Width", w), ("Row Height", h)):
            brick.inputs[k].default_value = v
        wall = n.ramp(n.math("ABSOLUTE", n.up()), 0.75, 0.55)
        color = n.mix(wall, color, n.mix(1.0, color, brick.outputs[0], "MULTIPLY"))
        color = n.mix(n.times(wall, brick.outputs[1]), color, between)
    if streaks:
        run = n.ramp(n.noise(1.6 * grain[0], 4, (1, 1, 0.07)), 0.5, 0.72)
        color = n.mix(n.times(n.times(run, streaks[1]), n.ramp(n.math("ABSOLUTE", n.up()), 0.8, 0.3)), color, streaks[0])
    if top: color = n.mix(n.times(n.times(n.ramp(n.up(), 0.55, 0.9), top[1]), n.ramp(n.noise(grain[0], 5), 0.3, 0.6)), color, top[0])
    if dirt and hollow: color = n.mix(n.times(n.ramp(n.hollow(reach), 0.25, 0.85), hollow), color, dirt)
    if worn and edge: color = n.mix(n.times(n.ramp(n.edge(), 0.52, 0.62), edge), color, worn)
    if more: color, roughness = more(n, color, roughness)
    for socket, value in (("Base Color", color), ("Roughness", roughness), ("Metallic", n.plus(metal, 0.0) if not isinstance(metal, bpy.types.NodeSocket) else metal)):
        t.links.new(value, shader.inputs[socket])
    return m


def copper_green(name="verdigris"):
    """Copper sheet after a century by the sea. Patina is no metal."""
    return material(name, linear("#7FAF9B"), 0.62, tones=[linear("#8DBDA8"), linear("#6E9F8E")], dirt=linear("#3F5F55"), hollow=0.75, reach=1.2, worn=linear("#A9CFBD"), edge=0.5,
                    streaks=(linear("#56786B"), 0.45), grain=(0.5, 0.05))


def gilded(name="gold leaf"): return material(name, REFERENCE["Gold"], 0.28, 1.0, dirt=(0.42, 0.26, 0.09), hollow=0.5, reach=0.5, grain=(1.5, 0.05))


def marble(name="marble", **more): return material(name, REFERENCE["Marble"], 0.45, **{**dict(tones=[(0.76, 0.71, 0.63), (0.70, 0.66, 0.60)], dirt=(0.33, 0.28, 0.21), hollow=0.6, reach=0.8, grain=(0.8, 0.05)), **more})


def granite(name="granite", base="#B9A896", **more):
    return material(name, linear(base), 0.78, **{**dict(tones=[linear("#A99683"), linear("#C6B8A8")], dirt=linear("#5B4F44"), hollow=0.7, reach=0.8, streaks=(linear("#6E6257"), 0.35), grain=(1.2, 0.12)), **more})


def grass(name="grass"): return material(name, linear("#5E7A34"), 0.95, tones=[linear("#748A3F"), linear("#4C692E")], dirt=linear("#33461F"), hollow=0.6, reach=0.8, grain=(0.9, 0.25))


def bronze(name="bronze"):
    """Bronze in the open: base after the copper of physicallybased.info, with tin paler and yellower. Bright where wind and rain polish it, brown in hollows, a little green where water stands"""
    return material(name, (0.50, 0.29, 0.13), 0.42, 1.0, tones=[(0.40, 0.22, 0.10), (0.58, 0.36, 0.17)], dirt=(0.085, 0.060, 0.035), hollow=0.9, reach=1.6, worn=(0.80, 0.56, 0.29), edge=0.6, streaks=((0.20, 0.17, 0.09), 0.4), grain=(0.6, 0.06))


def timber(name="timber", base="#A07C50"):
    return material(name, linear(base), 0.85, tones=[linear("#8A683F"), linear("#B59265")], dirt=linear("#4A3722"), hollow=0.5, reach=0.5, grain=(2.5, 0.2))


def foliage(name="foliage"):
    return material(name, linear("#4F6B2C"), 0.9, tones=[linear("#6B8436"), linear("#3B5724"), linear("#7C8A3E")], dirt=linear("#1B2A10"), hollow=0.95, reach=1.3, grain=(0.55, 0.28))


def earth(name="earth"):
    return material(name, linear("#9A7B56"), 0.95, tones=[linear("#87694A"), linear("#AE9068")], dirt=linear("#4E3A27"), hollow=0.7, reach=1.5, grain=(0.8, 0.2))


def raw_concrete(name="raw concrete"):
    return material(name, linear("#A9A59C"), 0.9, tones=[linear("#969289"), linear("#B8B4AA")], dirt=linear("#5E5A52"), hollow=0.6, reach=1.0, streaks=(linear("#77736A"), 0.5), grain=(0.8, 0.12))
