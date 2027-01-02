"""From objects modelled in Blender to what the packs of buildings and units hold: triangles whose corners know colour, shade, roughness and metal. One way for all sessions.

    import export
    near = export.bake(objects)                       # a dict of numpy arrays, one row for each corner
    far = export.bake(objects, triangles=800)         # thinned out by Blender's Decimate
    near = export.bake(objects, source=high_poly)     # shade baked from a finer model of the same thing, and where that has edges and hollows
    export.save(near, "house.npz")

    venv/bin/python tools/blender3d/export.py model.blend out.npz [--collection NAME] [--triangles N]

Base Color, Roughness and Metallic are baked by Cycles, so they may be pictures, attributes or any nodes that lead into a Principled BSDF; shade is Cycles' ambient occlusion.
Modifiers are applied, Blender's z becomes the game's y. Patches of the atlas are not made here but by tools/materials3d/bake.py.

Keys: pos, nor (n, 3), color (n, 3; linear), ao, rough, metal (n), uv (n, 2; zeros without a UV map), material (n; number in `names`), names, tri (m, 3)
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import principled  # noqa: E402


def joined(objects, triangles=None):
    """One triangulated mesh object of them all, modifiers applied. The originals stay as they are"""
    import bmesh
    import bpy
    graph = bpy.context.evaluated_depsgraph_get()
    whole, slots = bmesh.new(), []
    for item in objects:
        if item.type not in ("MESH", "CURVE", "SURFACE", "FONT", "META"): continue
        mesh = bpy.data.meshes.new_from_object(item.evaluated_get(graph), preserve_all_data_layers=True, depsgraph=graph)
        mesh.transform(item.matrix_world)
        if item.matrix_world.determinant() < 0: mesh.flip_normals()
        numbers = []
        for mat in list(mesh.materials) or [None]:
            if mat is None: mat = bpy.data.materials.get("no material") or principled.make("no material", (0.5, 0.5, 0.5), 0.9)
            if mat not in slots: slots.append(mat)
            numbers.append(slots.index(mat))
        for p in mesh.polygons: p.material_index = numbers[min(p.material_index, len(numbers) - 1)]
        whole.from_mesh(mesh)
        bpy.data.meshes.remove(mesh)
    bmesh.ops.triangulate(whole, faces=whole.faces[:])
    mesh = bpy.data.meshes.new("joined")
    whole.to_mesh(mesh); whole.free()
    for mat in slots: mesh.materials.append(mat)
    out = bpy.data.objects.new("joined", mesh)
    bpy.context.scene.collection.objects.link(out)
    if triangles and len(mesh.polygons) > triangles:
        thin = out.modifiers.new("thin", "DECIMATE")
        thin.ratio, thin.use_collapse_triangulate = triangles / len(mesh.polygons), True
        out.data = bpy.data.meshes.new_from_object(out.evaluated_get(bpy.context.evaluated_depsgraph_get()), preserve_all_data_layers=True, depsgraph=bpy.context.evaluated_depsgraph_get())
        out.modifiers.clear()
    return out


def bake(objects, triangles=None, samples=64, reach=None, ground=True, source=None, unit=1.0):
    """source: objects of a high-poly in the same place, from which shade is baked and, as one key more, `wear`: a half where its surface is flat, more on edges, less in hollows (highpoly.py).
    unit: how long a metre is, for the distance between both. reach: how far away something may be and still shade, in Blender's units; a fifth of the model's size if left out. ground: whether it stands on something"""
    import bpy
    warnings = [w for o in objects for s in o.material_slots if s.material for w in principled.read(s.material)["warnings"]]
    for w in dict.fromkeys(warnings): print("warning:", w, file=sys.stderr)
    scene = bpy.context.scene
    hidden = [(o, o.hide_render) for o in scene.objects]
    item = joined(objects, triangles)
    mesh = item.data
    for o, _ in hidden: o.hide_render = True
    size = max(item.dimensions) or 1.0
    floor = None
    if ground:
        low = min(v.co.z for v in mesh.vertices)
        plane = bpy.data.meshes.new("floor")
        plane.from_pydata([(x * 20 * size, y * 20 * size, low - 0.002 * size) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(0, 1, 2, 3)])
        floor = bpy.data.objects.new("floor", plane)
        scene.collection.objects.link(floor)
    scene.render.engine, scene.cycles.device, scene.cycles.samples, scene.cycles.seed = "CYCLES", "CPU", samples, 1
    for o in bpy.context.view_layer.objects: o.select_set(False)
    item.select_set(True)
    bpy.context.view_layer.objects.active = item
    n = len(mesh.loops)
    def take(socket_of):
        """Bakes one value of each material into the corners, as light it gives off"""
        name = "baked"
        layer = mesh.color_attributes.new(name, "FLOAT_COLOR", "CORNER")
        mesh.color_attributes.active_color = layer
        undo = []
        for mat in mesh.materials:
            tree = mat.node_tree
            out = next(x for x in tree.nodes if x.type == "OUTPUT_MATERIAL" and x.is_active_output)
            before = out.inputs["Surface"].links[0].from_socket if out.inputs["Surface"].links else None
            glow = tree.nodes.new("ShaderNodeEmission")
            socket_of(tree, principled.principled(mat), glow)
            tree.links.new(glow.outputs[0], out.inputs["Surface"])
            undo.append((tree, glow, out, before))
        bpy.ops.object.bake(type="EMIT", target="VERTEX_COLORS")
        values = np.empty(n * 4, np.float32)
        mesh.color_attributes[name].data.foreach_get("color", values)
        mesh.color_attributes.remove(mesh.color_attributes[name])
        for tree, glow, out, before in undo:
            extra = [l.from_node for l in glow.inputs[0].links if l.from_node.label == "for export"]
            for x in (glow, *extra): tree.nodes.remove(x)
            if before: tree.links.new(before, out.inputs["Surface"])
        return values.reshape(-1, 4)[:, :3].astype(np.float64)
    def of(key):
        def connect(tree, node, glow):
            source = node.inputs[key]
            if source.is_linked: tree.links.new(source.links[0].from_socket, glow.inputs[0])
            else:
                v = source.default_value
                glow.inputs[0].default_value = tuple(v) if hasattr(v, "__len__") else (v, v, v, 1)
        return connect
    def shade(tree, node, glow):
        ao = tree.nodes.new("ShaderNodeAmbientOcclusion")
        ao.label, ao.samples = "for export", 16
        ao.inputs["Distance"].default_value = reach or 0.2 * size
        tree.links.new(ao.outputs["AO"], glow.inputs[0])
    color, rough, metal = take(of("Base Color")), take(of("Roughness"))[:, 0], take(of("Metallic"))[:, 0]
    ao = take(shade)[:, 0]
    index, corner = np.empty(n, np.int64), np.empty(n * 3, np.float32)
    mesh.loops.foreach_get("vertex_index", index)
    mesh.corner_normals.foreach_get("vector", corner)
    place = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get("co", place)
    number = np.empty(len(mesh.polygons), np.int32)
    mesh.polygons.foreach_get("material_index", number)
    uv = np.zeros(n * 2, np.float32)
    if mesh.uv_layers.active: mesh.uv_layers.active.data.foreach_get("uv", uv)
    turned = lambda a: np.column_stack([a[:, 0], a[:, 2], -a[:, 1]]).astype(np.float64)
    names = [m.get("material", m.name) for m in mesh.materials]
    rows = dict(pos=turned(place.reshape(-1, 3)[index]), nor=turned(corner.reshape(-1, 3)), color=np.clip(color, 0, 1), ao=np.clip(ao, 0, 1), rough=np.clip(rough, 0.05, 1), metal=(metal >= 0.5).astype(np.int32),
                uv=uv.reshape(-1, 2).astype(np.float64), material=np.repeat(number, 3))
    if floor: bpy.data.objects.remove(floor)
    if source:
        import highpoly
        high = joined(source)
        corners = np.concatenate([place.reshape(-1, 3)[index], corner.reshape(-1, 3)], 1).reshape(-1, 3, 6).astype(np.float64)
        seen = highpoly.light(*highpoly.spots(corners, 5, unit=unit), item, high, reach or 0.2 * size, place.reshape(-1, 3)[:, 2].min() - 0.002 * size if ground else None, unit)
        ao, wear = highpoly.evened(corners, *(v.mean(1) for v in seen), unit=unit)
        rows["ao"], rows["wear"] = np.clip(ao, 0, 1).reshape(-1), np.clip(wear, 0, 1).reshape(-1)
        bpy.data.objects.remove(high)
    bpy.data.objects.remove(item)
    for o, was in hidden: o.hide_render = was
    return shared(rows, names)


def shared(rows, names):
    """Corners that are alike become one"""
    steps = dict(pos=1e-5, nor=1 / 127, color=1 / 255, ao=1 / 127, rough=1 / 64, metal=1, uv=1e-4, material=1)
    if "wear" in rows: steps["wear"] = 1 / 64
    key = np.column_stack([np.round(rows[k] / s).reshape(len(rows["pos"]), -1) for k, s in steps.items()])
    _, first, where = np.unique(key, axis=0, return_index=True, return_inverse=True)
    out = {k: v[first] for k, v in rows.items()}
    tri = where.reshape(-1, 3)
    out["tri"] = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])]
    out["names"] = np.array(names)
    return out


def matter(baked, unit=False):
    """The byte or code of each corner, see principled.py"""
    of = principled.unit_code if unit else principled.building_matter
    return np.array([of(r, m) for r, m in zip(baked["rough"], baked["metal"])], np.int32)


def save(baked, path): np.savez_compressed(path, **baked)


def main():
    import argparse
    import bpy
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("model"); p.add_argument("out"); p.add_argument("--collection"); p.add_argument("--triangles", type=int)
    a = p.parse_args()
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a.model))
    of = bpy.data.collections[a.collection].all_objects if a.collection else bpy.context.scene.objects
    baked = bake([o for o in of if not o.hide_render], a.triangles)
    save(baked, a.out)
    print(f"{len(baked['tri'])} triangles, {len(baked['pos'])} corners, materials: {', '.join(baked['names'])}")


if __name__ == "__main__": main()
