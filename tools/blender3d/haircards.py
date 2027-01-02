"""Pictures for cards of hair, beards, manes and fur: real strands, groomed by Blender's own hair nodes and seen by Cycles. What the game does with them: docs/ios-port/PBR-materials.md, "Hair".

    import haircards
    sheet = haircards.sheet([dict(strands=900, width=0.03, length=0.20, clump=0.6, curl=0.0),      # a dense lock
                             dict(strands=25, width=0.03, length=0.20, frizz=0.004)],               # a few that stand out
                            size=(512, 256), melanin=0.55, redness=0.3)
    sheet["colour"], sheet["relief"]       # arrays, rows from the top, 0 to 1, RGBA: to be put into the two pictures of a unit as they are
    sheet["places"]                        # of each card: left, top, right, bottom as shares of the sheet

    venv/bin/python tools/blender3d/haircards.py out.png      # a sheet to look at

Cards lie side by side with the root on top. In metres: a strand is 0.09 mm thick, as real ones are, and what a pixel shows is the share of it that they cover.
For the hairstyle itself use the same node groups on the scalp (they come with Blender: procedural_hair_node_assets.blend), and lay cards along what grows there.
"""
import math
import os
import sys
import tempfile

import bpy
import numpy as np

ASSETS = os.path.join(bpy.utils.resource_path('LOCAL'), "datafiles", "assets", "nodes", "procedural_hair_node_assets.blend")
THICK = 0.00009
POINTS = 24
USUAL = dict(strands=1800, width=0.03, length=0.15, guides=9, clump=0.5, curl=0.0, turns=3.0, wave=0.0015, frizz=0.0006, uneven=0.25, ragged=0.10, narrow=0.55, thick=THICK, seed=1)


def nodes(name):
    """A node group of Blender's hair assets"""
    if name not in bpy.data.node_groups:
        with bpy.data.libraries.load(ASSETS) as (there, wanted): wanted.node_groups = [name]
    return bpy.data.node_groups[name]


def add(thing, name, **values):
    """One more step of the groom. Values by the names of the sockets, with _ for blanks"""
    m = thing.modifiers.new(name, 'NODES')
    m.node_group = nodes(name)
    left = dict(values)
    for s in m.node_group.interface.items_tree:
        key = s.name.replace(" ", "_") if s.item_type == 'SOCKET' else None
        if key in left and s.in_out == 'INPUT': getattr(m.properties.inputs, s.identifier).value = type(s.default_value)(left.pop(key))
    assert not left, f"{name} has no {list(left)}"
    return m


def lock(card, at):
    """Guides across the width of the card, and what grows between them"""
    c = {**USUAL, **card}
    assert not set(card) - set(USUAL), set(card) - set(USUAL)
    rng = np.random.default_rng(c["seed"])
    data = bpy.data.hair_curves.new("lock")
    data.add_curves([POINTS] * c["guides"])
    half = c["width"] * c["narrow"] / 2
    place = np.zeros((c["guides"], POINTS, 3))
    along = np.linspace(0, 1, POINTS)
    for g in range(c["guides"]):
        x = (g + 0.5) / c["guides"] * 2 - 1 + rng.normal(0, 0.10)
        place[g, :, 0] = at + half * (x * (1 - 0.35 * along ** 2) + rng.normal(0, 0.15) * along ** 2)
        place[g, :, 1] = -along * c["length"] * (1 - c["uneven"] * 0.3 * rng.random())
        place[g, :, 2] = rng.normal(0, 0.0015) + 0.002 * np.sin(along * 3 + g)
    data.points.foreach_set("position", place.reshape(-1).astype(np.float32))
    thing = bpy.data.objects.new("lock", data)
    bpy.context.scene.collection.objects.link(thing)
    add(thing, "Duplicate Hair Curves", Amount=max(1, round(c["strands"] / c["guides"])), Radius=half / c["guides"] * 2.6, Seed=c["seed"])
    if c["clump"]: add(thing, "Clump Hair Curves", Factor=c["clump"], Shape=0.35, Guide_Distance=half / 3.5, Existing_Guide_Map=False, Tip_Spread=0.0025)
    if c["curl"]: add(thing, "Curl Hair Curves", Radius=c["curl"], Frequency=c["turns"] / c["length"] * 0.1, Curl_Start=0.05, Subdivision=3, Guide_Distance=half / 2.5, Random_Offset=0.1, Existing_Guide_Map=False)
    if c["wave"]: add(thing, "Hair Curves Noise", Distance=c["wave"], Scale=1.5 / c["length"], Shape=0.4, Seed=c["seed"] + 1)
    if c["frizz"]: add(thing, "Frizz Hair Curves", Distance=c["frizz"], Shape=0.4, Seed=c["seed"] + 2)
    if c["uneven"]: add(thing, "Trim Hair Curves", Replace_Length=False, Length_Factor=1.0, Random_Offset=c["uneven"], Seed=c["seed"] + 3)
    # Hairs do not all begin on one line, or a card would be seen to begin there
    if c["ragged"]: add(thing, "Trim Hair Curves", Replace_Length=False, Length_Factor=1.0, Random_Offset=c["ragged"], Pin_at_Parameter=1.0, Seed=c["seed"] + 4)
    add(thing, "Set Hair Curve Profile", Radius=c["thick"] / 2, Shape=0.5, Factor_Min=0.25)
    return thing


def _material(name, build):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    tree = m.node_tree
    tree.nodes.clear()
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    tree.links.new(build(tree), out.inputs["Surface"])
    return m


def _glowing(tree, socket):
    glow = tree.nodes.new("ShaderNodeEmission")
    tree.links.new(socket, glow.inputs["Color"])
    return glow.outputs[0]


def _hair(melanin, redness, grey):
    def build(tree):
        h = tree.nodes.new("ShaderNodeBsdfHairPrincipled")
        h.model, h.parametrization = 'CHIANG', 'MELANIN'
        for name, value in (("Melanin", melanin), ("Melanin Redness", redness), ("Random Color", 0.25 + grey), ("Random Roughness", 0.2), ("Roughness", 0.3), ("Radial Roughness", 0.35)): h.inputs[name].default_value = value
        tree.links.new(tree.nodes.new("ShaderNodeHairInfo").outputs["Random"], h.inputs["Random"])
        return h.outputs[0]
    return build


def _way(tree):
    """The direction of the strand, as seen from the front"""
    split, join = tree.nodes.new("ShaderNodeVectorMath"), tree.nodes.new("ShaderNodeVectorMath")
    split.operation, join.operation = 'SCALE', 'ADD'
    split.inputs["Scale"].default_value = -0.5      # from the tip to the root, which is on top
    join.inputs[1].default_value = (0.5, 0.5, 0.5)
    tree.links.new(tree.nodes.new("ShaderNodeNewGeometry").outputs["Tangent"], split.inputs[0])
    tree.links.new(split.outputs[0], join.inputs[0])
    return _glowing(tree, join.outputs[0])


def _hollow(tree):
    ao = tree.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.inputs["Distance"].default_value = 8, 0.004
    return _glowing(tree, ao.outputs["AO"])


def _seen(path, samples):
    """What the camera sees: (height, width, 4), the first row on top, colours not multiplied by what is covered"""
    scene = bpy.context.scene
    scene.cycles.samples = samples
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(path)
    image.colorspace_settings.name = 'Non-Color'
    a = np.empty(len(image.pixels), np.float32)
    image.pixels.foreach_get(a)
    a = a.reshape(image.size[1], image.size[0], 4)[::-1].astype(np.float64)
    bpy.data.images.remove(image)
    a[..., :3] /= np.maximum(a[..., 3:], 1e-4)
    return a


def spread(a, covered, far=24):
    """Colours go on beyond the strands, or smaller copies of the picture would get a dark fringe"""
    from scipy import ndimage
    weight = np.clip(covered, 0, 1) ** 2
    out, known = a * weight[..., None], weight.copy()
    for size in (1, 2, 4, 8, far):
        more = np.stack([ndimage.gaussian_filter(a[..., k] * weight, size) for k in range(a.shape[2])], 2)
        share = ndimage.gaussian_filter(weight, size)
        open_ = np.clip(1 - known, 0, 1) * (share > 1e-5)
        out += (more / np.maximum(share, 1e-5)[..., None]) * open_[..., None]
        known += open_
    # Where there is nothing far and wide: as most of it is
    usual = (a * weight[..., None]).sum((0, 1)) / max(weight.sum(), 1e-6)
    return (out + usual * np.clip(1 - known, 0, 1)[..., None]) / np.maximum(known, 1)[..., None]


def sheet(cards, size=(512, 256), melanin=0.6, redness=0.3, grey=0.0, samples=24):
    """
    melanin: 0 white, 0.3 fair, 0.6 brown, 1 black; redness: 0 to 1; grey: how much strands differ.
    Colours are square roots, as in the other pictures of units. The game multiplies them by what sets one person's hair apart (Individual.hairTone), so one sheet of each kind is enough.
    """
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    widths = [c.get("width", USUAL["width"]) for c in cards]
    longest = max(c.get("length", USUAL["length"]) for c in cards)
    total, x, places, locks = sum(widths), 0.0, [], []
    for c, w in zip(cards, widths):
        locks.append(lock(c, x + w / 2))
        places.append((x / total, 0.0, (x + w) / total, min(1.0, c.get("length", USUAL["length"]) / longest)))
        x += w
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    scene.collection.objects.link(camera)
    camera.data.type, camera.data.ortho_scale = 'ORTHO', max(total, longest)
    camera.data.sensor_fit = 'HORIZONTAL' if total >= longest else 'VERTICAL'
    camera.location = (total / 2, -longest / 2, 1)
    scene.camera = camera
    scene.render.resolution_x, scene.render.resolution_y = size
    # Cards may be narrower in the picture than they are
    wide, high = total / size[0], longest / size[1]
    scene.render.pixel_aspect_x, scene.render.pixel_aspect_y = (1.0, high / wide) if high >= wide else (wide / high, 1.0)
    scene.render.engine, scene.cycles.device, scene.cycles.use_denoising = 'CYCLES', 'CPU', False
    scene.cycles_curves.shape = 'THICK'
    scene.render.film_transparent = True
    scene.view_settings.view_transform = 'Raw'
    scene.render.image_settings.file_format, scene.render.image_settings.color_depth = 'OPEN_EXR', '32'
    scene.render.image_settings.color_mode = 'RGBA'
    world = bpy.data.worlds.new("sky")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    world.light_settings.distance = 0.004
    passes = dict(colour=_hair(melanin, redness, grey), way=_way, number=lambda t: _glowing(t, t.nodes.new("ShaderNodeHairInfo").outputs["Random"]), hollow=_hollow)
    got = {}
    with tempfile.TemporaryDirectory() as folder:
        scene.render.use_border = scene.render.use_crop_to_border = True
        for name, build in passes.items():
            m = _material(name, build)
            got[name] = np.zeros((size[1], size[0], 4))
            # One by one, as strands that leave their card must not be seen on the one beside it
            for thing, (left, _, right, _) in zip(locks, places):
                thing.data.materials.clear()
                thing.data.materials.append(m)
                for other in locks: other.hide_render = other is not thing
                scene.render.border_min_x, scene.render.border_max_x, scene.render.border_min_y, scene.render.border_max_y = left, right, 0, 1
                part = _seen(os.path.join(folder, name + ".exr"), samples)
                at = round(left * size[0])
                got[name][:, at:at + part.shape[1]] = part[:, :size[0] - at]
    covered = np.clip(got["colour"][..., 3], 0, 1)
    color = spread(np.clip(got["colour"][..., :3], 0, None), covered)
    shown = np.sqrt(np.clip(color, 0, None))
    rest = spread(np.concatenate([got["way"][..., :2], got["hollow"][..., :1], got["number"][..., :1]], 2), covered)
    return dict(colour=np.clip(np.concatenate([shown, covered[..., None]], 2), 0, 1), relief=np.clip(rest, 0, 1), places=places)


# Hairline, base, volume, breakup, curls, flyaways
SAMPLES = [dict(strands=70, width=0.03, length=0.10, clump=0, narrow=0.9, uneven=0.7, seed=4), dict(strands=4200, width=0.03, length=0.16, clump=0.25, narrow=0.85, seed=1), dict(strands=2400, width=0.03, length=0.16, clump=0.55, narrow=0.75, wave=0.002, seed=2),
           dict(strands=800, width=0.03, length=0.16, clump=0.5, narrow=0.7, wave=0.003, uneven=0.5, seed=3), dict(strands=2000, width=0.03, length=0.14, curl=0.0035, turns=5, clump=0.3, narrow=0.5, seed=5),
           dict(strands=40, width=0.03, length=0.16, clump=0, narrow=0.5, frizz=0.002, wave=0.003, uneven=0.5, seed=6)]


def main():
    from PIL import Image
    s = sheet(SAMPLES, (768, 512))
    a, covered = s["colour"][..., :3], s["colour"][..., 3:]
    shown = a * covered + np.array((0.78, 0.72, 0.62)) * (1 - covered)
    numbers = np.repeat(s["relief"][..., 3:], 3, 2)
    Image.fromarray((np.concatenate([np.concatenate([shown, np.repeat(covered, 3, 2)], 1), np.concatenate([s["relief"][..., :3], numbers], 1)], 0) * 255 + 0.5).astype(np.uint8)).save(sys.argv[1])
    print("covered on average:", [round(float(s["colour"][:, int(p[0] * 768):int(p[2] * 768), 3].mean()), 2) for p in s["places"]])


if __name__ == "__main__": main()
