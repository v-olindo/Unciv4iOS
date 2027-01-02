"""Materials of buildings. Each is a Principled BSDF in Blender and, in the game, a named strip of textures.py with a colour and a slot: the names stay, so
that the materials of tools/materials3d can take their place (tools/buildings3d/materials.py goes by strip and slot)."""
import os
import sys
import bpy

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from mesh import PLAIN, WALL, ROOF, NATION1, NATION2, ROYAL, TEXELS, WIDTH      # noqa: E402

ATLAS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "android", "assets", "Models3D", "Buildings.png")
METRE = 0.0185                                  # of a tile's radius
PIXELS = TEXELS * METRE                         # of a strip, for each metre

# What the game multiplies the colour of a slot with. Only for pictures.
TINTS = {PLAIN: (1, 1, 1), WALL: (0.95, 0.88, 0.74), ROOF: (0.80, 0.66, 0.45), NATION1: (0.55, 0.05, 0.05), NATION2: (0.92, 0.90, 0.86), ROYAL: (0.55, 0.05, 0.05)}


def strips():
    import build
    import textures
    places, top, heights = {}, 0, build.strip_heights()
    for name, _ in textures.STRIPS:
        places[name] = (top, heights[name])
        top += heights[name]
    # The grain of single trunks and boards: in the materials it has a picture of its own, the old atlas has none left for it
    places["timber"] = places["planks"]
    return places


def strip_image(strip, top, height):
    """That strip alone, so that it repeats in pictures as it does after the exporter has cut what is higher"""
    known = bpy.data.images.get("strip " + strip)
    if known: return known
    from PIL import Image
    import numpy as np
    if strip == "timber":
        from scipy import ndimage
        rnd = np.random.default_rng(5)
        streaks = sum(a * ndimage.gaussian_filter(rnd.normal(0, 1, (height, WIDTH)), s, mode="wrap") * s[1] ** 0.5 for a, s in ((0.13, (0.5, 14)), (0.10, (1.4, 30))))
        pixels = np.repeat(np.clip(0.77 + streaks, 0.2, 1)[..., None], 3, 2).astype(np.float32)
        image = bpy.data.images.new("strip timber", WIDTH, height)
        image.pixels.foreach_set(np.concatenate([pixels, np.ones((height, WIDTH, 1), np.float32)], 2).ravel()); image.pack()
        return image
    pixels = np.asarray(Image.open(ATLAS).convert("RGB").crop((0, top, WIDTH, top + height)), np.float32)[::-1] / 255
    image = bpy.data.images.new("strip " + strip, WIDTH, height)
    image.pixels.foreach_set(np.concatenate([pixels, np.ones((height, WIDTH, 1), np.float32)], 2).ravel())
    image.pack()
    return image


def slot(name, strip, color, kind=PLAIN, rough=0.9, metal=0.0, scale=1.0, relief=0.0):
    """@param name: what a modeller calls it. @param scale: how large the pattern is, 1 is as on other buildings. @param relief: metres of fine bumps in the high-poly"""
    known = bpy.data.materials.get(name)
    if known: return known
    m = bpy.data.materials.new(name)
    m["strip"], m["color"], m["kind"], m["scale"] = strip, tuple(color), kind, scale
    nodes, links = m.node_tree.nodes, m.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value, shader.inputs["Metallic"].default_value = rough, metal
    top, height = strips()[strip]
    image = strip_image(strip, top, height)
    picture, place, uv, tint, paint = (nodes.new(k) for k in ("ShaderNodeTexImage", "ShaderNodeMapping", "ShaderNodeUVMap", "ShaderNodeMix", "ShaderNodeVertexColor"))
    picture.image, picture.extension, uv.uv_map, paint.layer_name = image, 'MIRROR', "strip", "paint"
    links.new(uv.outputs[0], place.inputs[0]); links.new(place.outputs[0], picture.inputs[0])
    # sockets of the mix by number: 6 and 7 are the two colours, 2 the result
    own = [c / 2 for c in color]
    # What the exporter bakes: the colour as the game stores it, halved, as it may be above 1, times what is painted on the corners
    game = nodes.new("ShaderNodeMix"); game.name = "game"
    game.data_type, game.blend_type = 'RGBA', 'MULTIPLY'; game.inputs[0].default_value = 1
    game.inputs[6].default_value = (*own, 1); links.new(paint.outputs["Color"], game.inputs[7])
    # What is seen in pictures: that on the strip, in the colour of the slot
    full = [(c * t) ** 2.2 for c, t in zip(color, TINTS[kind])]
    tint.name = "picture"; tint.data_type, tint.blend_type = 'RGBA', 'MULTIPLY'; tint.inputs[0].default_value = 1
    tint.inputs[7].default_value = (*full, 1); links.new(picture.outputs["Color"], tint.inputs[6])
    again = nodes.new("ShaderNodeMix"); again.name = "look"
    again.data_type, again.blend_type = 'RGBA', 'MULTIPLY'; again.inputs[0].default_value = 1
    links.new(tint.outputs[2], again.inputs[6]); links.new(paint.outputs["Color"], again.inputs[7])
    links.new(again.outputs[2], shader.inputs["Base Color"])
    m.diffuse_color = (*[min(1, c) for c in full], 1)
    return m


def show(what):
    """Base Color of all materials: "look" for pictures, "game" for the exporter"""
    for m in bpy.data.materials:
        if "strip" in m:
            nodes = m.node_tree.nodes
            m.node_tree.links.new(nodes[what].outputs[2], nodes["Principled BSDF"].inputs["Base Color"])
