"""Makes a small scene, exports it, and compares: venv/bin/python tools/blender3d/check.py. Also the example of how to use it."""
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import export  # noqa: E402
import principled  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
# A box of brick-red plaster with a bevel, a gilded ball on it, and a slab whose colour is an attribute
bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 0, 1))
box = bpy.context.object
box.modifiers.new("bevel", "BEVEL").width = 0.1
box.data.materials.append(principled.make("plaster", (0.30, 0.12, 0.08), 0.9))
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.8, location=(0, 0, 2.7), segments=24, ring_count=12)
ball = bpy.context.object
ball.data.materials.append(principled.material("med-gilded-bronze"))
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0.01))
slab = bpy.context.object
mat = principled.make("painted", (0, 0, 0), 0.5)
node = mat.node_tree.nodes.new("ShaderNodeAttribute"); node.attribute_name = "dye"
mat.node_tree.links.new(node.outputs["Color"], principled.principled(mat).inputs["Base Color"])
slab.data.attributes.new("dye", "FLOAT_COLOR", "POINT").data.foreach_set("color", [0.1, 0.4, 0.2, 1] * 4)
slab.data.materials.append(mat)

objects = [box, ball, slab]
b = export.bake(objects)
names = list(b["names"])
of = lambda name: b["material"] == names.index(name)
gold = principled.find("med-gilded-bronze")
assert set(names) == {"plaster", "med-gilded-bronze", "painted"}, names
assert np.allclose(b["color"][of("plaster")], (0.30, 0.12, 0.08), atol=0.01) and not b["metal"][of("plaster")].any()
assert np.allclose(b["color"][of("med-gilded-bronze")], gold["baseColor"]["linear"], atol=0.01) and b["metal"][of("med-gilded-bronze")].all()
assert np.allclose(b["rough"][of("med-gilded-bronze")], gold["roughness"], atol=0.01)
assert np.allclose(b["color"][of("painted")], (0.1, 0.4, 0.2), atol=0.01), b["color"][of("painted")][:3]
top = b["pos"][:, 1] > 3.3
assert abs(b["pos"][:, 1].max() - 3.5) < 0.01, "z has become y"
foot = of("plaster") & (b["pos"][:, 1] < 0.15)
assert b["ao"][top].min() > 0.95 and b["ao"][foot].mean() < 0.8, (b["ao"][top].min(), b["ao"][foot].mean())
assert (b["nor"][top][:, 1] > 0.5).all()
few = export.bake(objects, triangles=200)
assert len(few["tri"]) < 260 < len(b["tri"])
assert set(export.matter(b)[of("med-gilded-bronze")]) == {principled.building_matter(gold["roughness"], 1)}
for name, mat_ in (("plaster", box.data.materials[0]), ("ok", ball.data.materials[0])): assert not principled.read(mat_)["warnings"]
assert principled.principled(mat).outputs[0].links, "materials are as they were"
principled.principled(mat).inputs["Coat Weight"].default_value = 1
assert principled.read(mat)["warnings"]
draft = principled.to_json(box.data.materials[0], "x", "X", ["common"], [0, 8], "plaster", ["wall"], ["https://example.org"], "-")
assert draft["baseColor"]["srgb"] == principled.srgb((0.30, 0.12, 0.08))
print("all well:", len(b["tri"]), "triangles,", len(b["pos"]), "corners; thinned out:", len(few["tri"]))
