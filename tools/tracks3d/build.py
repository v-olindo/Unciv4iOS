"""Models the pieces in Blender and writes Models3D/Tracks.bin: venv/bin/python tools/tracks3d/build.py [-v] [--preview out.png]

venv: pip install bpy numpy pillow scipy. The same file format and packing as tools/buildings3d, whose textures the pieces use."""
import math
import os
import struct
import sys
import zlib

import bpy
import bmesh
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "buildings3d"))
import build as buildings      # noqa: E402: its packer
import textures                # noqa: E402: names of the strips
import pieces                  # noqa: E402
import track                   # noqa: E402,F401: adds its own to them, as does
import stations                # noqa: E402,F401

# So many repeats of the atlas, and heights of a strip of 48 pixels, to a unit: as on buildings
ALONG, ACROSS = 1.25, 13.3


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 48
    scene.cycles.seed = 1
    scene.world = bpy.data.worlds.new("sky")
    scene.world.light_settings.distance = 0.05
    scene.render.bake.target = "VERTEX_COLORS"


def joined():
    """All parts of a piece as one mesh, with what its modifiers make of them"""
    before = list(bpy.data.objects)
    parts = [it for it in before if it.type in ("MESH", "CURVE") and not it.get("is_helper")]
    graph = bpy.context.evaluated_depsgraph_get()
    made = []
    for part in parts:
        mesh = bpy.data.meshes.new_from_object(part.evaluated_get(graph), preserve_all_data_layers=True, depsgraph=graph)
        mesh.transform(part.matrix_world)
        new = bpy.data.objects.new(part.name + " made", mesh)
        made.append(new)
    for it in before: bpy.data.objects.remove(it)
    for it in made: bpy.context.collection.objects.link(it)
    bpy.ops.object.select_all(action="DESELECT")
    for it in made: it.select_set(True)
    bpy.context.view_layer.objects.active = made[0]
    bpy.ops.object.join()
    whole = bpy.context.object
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.quads_convert_to_tris()
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(42))
    return whole


def occlusion(whole):
    """Baked by Cycles against the ground it stands on"""
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, -0.0004))
    ground = bpy.context.object
    layer = whole.data.color_attributes.new("ao", "FLOAT_COLOR", "CORNER")
    whole.data.color_attributes.active_color = layer
    bpy.ops.object.select_all(action="DESELECT")
    whole.select_set(True)
    bpy.context.view_layer.objects.active = whole
    bpy.ops.object.bake(type="AO")
    found = np.zeros(len(layer.data) * 4)
    layer.data.foreach_get("color", found)
    bpy.data.objects.remove(ground)
    return found.reshape(-1, 4)[:, 0]


def arrays(whole, light):
    mesh = whole.data
    pos, nor, uv, col, strip, roles, ao, tri, known = [], [], [], [], [], [], [], [], {}
    for face in mesh.polygons:
        kind, color, *lay = mesh.materials[face.material_index].name.split("|")
        lay, use = lay or ("", "")
        lay = [float(x) for x in lay.split(",")] if lay else None
        color = tuple(float(c) for c in color.split(",")[:3])
        n = face.normal
        corners = []
        for loop in face.loop_indices:
            p = mesh.vertices[mesh.loops[loop].vertex_index].co
            m = mesh.corner_normals[loop].vector
            # Seen from the side it looks to, the strip runs along the longer way
            if lay: u, v = p.x * lay[0] / ALONG, (p.y * lay[1] + lay[2] - 0.5) / ACROSS * 2
            elif abs(n.z) >= max(abs(n.x), abs(n.y)): u, v = p.x, p.y
            elif abs(n.y) >= abs(n.x): u, v = p.x, p.z
            else: u, v = p.y, p.z
            key = (mesh.loops[loop].vertex_index, face.material_index, round(m.x, 2), round(m.y, 2), round(m.z, 2), round(u, 5), round(v, 5))
            if key not in known:
                known[key] = len(pos)
                # Blender's (x, y, z) is the game's (x, z up, -y)
                pos.append((p.x, p.z, -p.y)); nor.append((m.x, m.z, -m.y)); uv.append((u * ALONG + 1, min(1, max(0, 0.5 + v * ACROSS * 0.5)))); col.append(color); strip.append(kind); roles.append(use or None); ao.append([])
            ao[known[key]].append(light[loop])
            corners.append(known[key])
        tri.append(corners)
    return dict(pos=np.array(pos, float), nor=np.array(nor, float), uv=np.array(uv, float), col=np.array(col, float), slot=np.zeros(len(pos), np.int32), strip=strip, role=roles, tri=np.array(tri, np.int64),
                ao=np.clip(0.25 + 0.75 * np.array([np.mean(a) for a in ao]), 0, 1))


# How much of a piece is left from farther away, where that is not as usual. What goes on from one piece to the next has to keep its ends.
FEWER = {"halt": 0.22, "halt@6": 0.35, "Mediterranean/halt": 0.22, "EastAsia/halt": 0.2, "NearEast/halt": 0.22,
         "track/rail": 1, "track/blade": 1, "track/guard": 1, "track/rods": 1, "track/chair": 0.30, "track/chair@6": 0.5, "track/joint": 0.25, "track/sleeper0": 0.35, "track/sleeper1": 0.35, "track/sleeper2": 0.35,
         "track/sleeper0@6": 0.5, "track/bed0": 0.3, "track/bed1": 0.3, "road/kerb": 0.5, "road/verge": 0.4, "road/earth": 1, "road/edge@5": 0.6}


def undersides(whole):
    """Of what lies on the ground nobody ever sees them"""
    bpy.ops.object.mode_set(mode="OBJECT")
    form = bmesh.new()
    form.from_mesh(whole.data)
    form.faces.ensure_lookup_table()
    bmesh.ops.delete(form, geom=[f for f in form.faces if f.normal.z < -0.6], context="FACES")
    form.to_mesh(whole.data)
    form.free()


def make(name, far):
    clear()
    pieces.PIECES[name]()
    if far:
        # From afar without bevels, and then only what makes up its shape
        for it in bpy.data.objects:
            for m in [m for m in it.modifiers if m.type == "BEVEL"]: it.modifiers.remove(m)
    whole = joined()
    if "/" in name: undersides(whole)
    if far and FEWER.get(name, 0.45) < 1:
        m = whole.modifiers.new("fewer", "DECIMATE")
        m.ratio = FEWER.get(name, 0.45)
        bpy.ops.object.modifier_apply(modifier="fewer")
    return arrays(whole, occlusion(whole))


def preview(names, path):
    """Each in Blender's own light, side by side"""
    from PIL import Image
    pictures = []
    for name in names:
        clear()
        pieces.PIECES[name]()
        scene = bpy.context.scene
        for s in (-1, 1): pieces.box("rail", (0.30, 0.0030, 0.0040), (0.15 if name.startswith("buffer") else 0, s * pieces.RAIL, 0.0015), pieces.STEEL())
        bpy.ops.mesh.primitive_plane_add(size=2, location=(0, 0, -0.0006))
        bpy.context.object.data.materials.append(pieces.paint("x", (0.55, 0.56, 0.44)))
        bpy.ops.object.light_add(type="SUN", rotation=(0.7, 0.35, 0.3))
        bpy.context.object.data.energy = 3.2
        scene.world.use_nodes = True
        scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.62, 0.74, 0.95, 1)
        scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.5
        high = name.startswith("signal") or "halt" in name
        bpy.ops.object.camera_add(location=(0.12, -0.24, 0.20 if high else 0.17), rotation=(0.98 if high else 0.95, 0, 0.47))
        scene.camera = bpy.context.object
        scene.camera.data.lens = 62
        scene.render.resolution_x = scene.render.resolution_y = 480
        scene.render.filepath = path + ".part.png"
        bpy.ops.render.render(write_still=True)
        pictures.append(Image.open(path + ".part.png").convert("RGB").copy())
    os.remove(path + ".part.png")
    sheet = Image.new("RGB", (480 * 4, 480 * ((len(pictures) + 3) // 4)))
    for i, it in enumerate(pictures): sheet.paste(it, (i % 4 * 480, i // 4 * 480))
    sheet.save(path)


def title(name): return name if name.startswith(("track/", "road/")) else "works/" + name


def main():
    names = sorted(pieces.PIECES)
    if "--only" in sys.argv: names = [n for n in names if sys.argv[sys.argv.index("--only") + 1] in n]
    if "--preview" in sys.argv: return preview(names, os.path.abspath(sys.argv[sys.argv.index("--preview") + 1]))
    places, top, heights = {}, 0, buildings.strip_heights()
    for name, _ in textures.STRIPS:
        places[name] = (top, heights[name])
        top += heights[name]
    height = 2048
    def text(s): return struct.pack(">H", len(s.encode())) + s.encode()
    body = [struct.pack(">HH", len(places), len(names))]
    for name, (y, h) in places.items(): body.append(text(name) + struct.pack(">ff", (y + 0.75) / height, (y + h - 0.75) / height))
    for name in names:
        near, far = make(name, False), make(name, True)
        for it in (near, far):
            # Where a session's packer wants to know the materials of tools/materials3d
            # the age is part of the name it asks for
            if hasattr(buildings, "materials"):
                it["light"] = buildings.materials.light_of(it)
                buildings.materials.assign(title(name) + ("" if "@" in name else "@1" if name.startswith("road/") else "@4"), it)
        p = near["pos"]
        shapes = zlib.compress(buildings.pack(near, places, height) + buildings.pack(far, places, height), 9)
        body.append(text(title(name)) + struct.pack(">5fI", p[:, 0].min(), p[:, 0].max(), p[:, 2].min(), p[:, 2].max(), p[:, 1].max(), len(shapes)) + shapes)
        print(f"{name:14} {len(near['tri']):5} triangles near {len(far['tri']):5} far")
    data = (b"BLD3" if hasattr(buildings, "materials") else b"BLD2") + b"".join(body)
    with open(os.path.join(buildings.ASSETS, "Tracks.bin"), "wb") as f: f.write(data)
    print(f"{len(names)} pieces, {len(data) / 1024:.0f} KB")


if __name__ == "__main__": main()
