"""Models the pieces in Blender and writes Models3D/Ways.bin: venv/bin/python tools/ways3d/build.py [--preview out.png] [names...]

venv: pip install bpy numpy pillow scipy trimesh. Modelling helpers and the way from Blender to arrays are those of tools/tracks3d, the file format that of tools/buildings3d."""
import importlib.util
import math
import os
import struct
import sys
import zlib

import bpy
import bmesh       # bpy first: it brings this one
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TRACKS = os.path.join(HERE, "..", "tracks3d")
sys.path.insert(0, TRACKS)
sys.path.insert(0, HERE)
_spec = importlib.util.spec_from_file_location("tracks_build", os.path.join(TRACKS, "build.py"))
tracks = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tracks)
import textures   # noqa: E402: found by tracks3d/build.py
import bridges    # noqa: E402
import hills      # noqa: E402
import coast      # noqa: E402
import breakwaters   # noqa: E402

MODULES = [bridges, hills, coast, breakwaters]
SEA = {**coast.PIECES, **breakwaters.PIECES}
# One strip of the atlas covers so much, across and along. It is repeated by mirroring.
TALL, ALONG = 0.15, 0.80


def pieces(): return {name: (module, make) for module in MODULES for name, make in module.PIECES.items()}


def cut_for_strips(whole):
    """A strip cannot repeat upwards within the atlas, so faces are cut where it ends"""
    b = bmesh.new()
    b.from_mesh(whole.data)
    low = min(v.co.z for v in b.verts)
    places = [(-TALL / 2 - TALL * n, "z") for n in range(8) if -TALL / 2 - TALL * n > low] + [(s * TALL / 2, "y") for s in (-1, 1)]
    for at, axis in places:
        normal = (0, 0, 1) if axis == "z" else (0, 1, 0)
        faces = [f for f in b.faces if (abs(f.normal.z) < 0.7) == (axis == "z") and not whole.data.materials[f.material_index].name.split("|")[0] in KEEPS]
        geom = list({v for f in faces for v in f.verts}) + list({e for f in faces for e in f.edges}) + faces
        bmesh.ops.bisect_plane(b, geom=geom, dist=1e-6, plane_co=tuple(at * n for n in normal), plane_no=normal)
    bmesh.ops.triangulate(b, faces=b.faces)
    b.to_mesh(whole.data)
    b.free()


# With texture coordinates of their own, or so plain that it does not matter
KEEPS = ("stoneroad", "road", "asphalt", "rails", "metal", "plaster", "planks", "planks^", "spoil", "cloth", "rock", "thatch", "shingles")



# Nobody looks at the map from below, and deeper than this the sea hides what stands in it
UNDERSIDE, DEEPEST = -0.30, -0.115


def is_unseen(face, mesh, name):
    """Of heaps of stone almost half"""
    if name not in SEA and not name.startswith("quarry"): return False
    return face.normal.z < UNDERSIDE or max(mesh.vertices[v].co.z for v in face.vertices) < DEEPEST


def tide(color, kind, z, name):
    """Stones are dark where the sea wets them, and green with weed below that"""
    if name not in SEA or kind != "rock": return color
    wet = min(1.0, max(0.0, (-coast.WATER + 0.020 - z) / 0.012))
    weed = min(1.0, max(0.0, (-coast.WATER + 0.004 - z) / 0.008))
    return tuple(c * (1 - wet * (1 - w)) * (1 - weed * (1 - g)) for c, w, g in zip(color, (0.55, 0.53, 0.48), (0.62, 0.80, 0.42)))


def arrays(whole, light, name):
    mesh = whole.data
    way = mesh.uv_layers.get("way")
    pos, nor, uv, col, strip, ao, tri, known = [], [], [], [], [], [], [], {}
    for face in mesh.polygons:
        if is_unseen(face, mesh, name): continue
        kind, color = mesh.materials[face.material_index].name.split("|")
        color = tuple(float(c) for c in color.split(".001")[0].split(",")[:3])
        isAcross = kind.endswith("^")
        kind = kind.rstrip("^")
        n = face.normal
        middle = face.center
        corners = []
        for loop in face.loop_indices:
            p = mesh.vertices[mesh.loops[loop].vertex_index].co
            m = mesh.corner_normals[loop].vector
            if abs(n.z) >= max(abs(n.x), abs(n.y)): u, v, c = p.x, p.y, middle.y
            elif abs(n.y) >= abs(n.x): u, v, c = p.x, p.z, middle.z
            else: u, v, c = p.y, p.z, middle.z
            if isAcross and abs(n.z) >= max(abs(n.x), abs(n.y)): u, v, c = p.y, p.x, 0
            if way and (kind in ("stoneroad", "road", "asphalt", "rails") or name.startswith("deck") and kind == "spoil"): u, v = way.data[loop].uv
            else:
                band = math.floor(c / TALL + 0.5)
                v = (v - band * TALL) * (-1 if band % 2 else 1)
                u, v = u * ALONG + 1, min(1, max(0, 0.5 + v / TALL))
            key = (mesh.loops[loop].vertex_index, face.material_index, round(m.x, 2), round(m.y, 2), round(m.z, 2), round(u, 5), round(v, 5))
            if key not in known:
                known[key] = len(pos)
                pos.append((p.x, p.z, -p.y)); nor.append((m.x, m.z, -m.y)); uv.append((u, v)); col.append(tide(color, kind, p.z, name)); strip.append(kind); ao.append([])
            ao[known[key]].append(light[loop])
            corners.append(known[key])
        tri.append(corners)
    return dict(pos=np.array(pos, float), nor=np.array(nor, float), uv=np.array(uv, float), col=np.array(col, float), slot=np.zeros(len(pos), np.int32), strip=strip, tri=np.array(tri, np.int64),
                ao=np.clip(0.30 + 0.70 * np.array([np.mean(a) for a in ao]), 0, 1))


def occlusion(whole, name):
    """Baked by Cycles, over the water, and under its deck for what stands below one"""
    helpers = []
    # The ground before a portal, or the bed of the river
    bpy.ops.mesh.primitive_plane_add(size=2, location=(0, 0, -0.0004 if name in hills.PIECES else -coast.WATER if name in SEA else -bridges.DEEP))
    helpers.append(bpy.context.object)
    if name.split("@")[0].endswith(("bent", "pier", "abutment")):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.004))
        bpy.context.object.scale = (0.3, 0.17, 0.008)
        helpers.append(bpy.context.object)
    layer = whole.data.color_attributes.new("ao", "FLOAT_COLOR", "CORNER")
    whole.data.color_attributes.active_color = layer
    bpy.ops.object.select_all(action="DESELECT")
    whole.select_set(True)
    bpy.context.view_layer.objects.active = whole
    bpy.context.scene.world.light_settings.distance = 0.12
    bpy.ops.object.bake(type="AO")
    found = np.zeros(len(layer.data) * 4)
    layer.data.foreach_get("color", found)
    for it in helpers: bpy.data.objects.remove(it)
    return found.reshape(-1, 4)[:, 0]


def model(name, far):
    tracks.clear()
    module, piece = pieces()[name]
    bridges.state["far"] = far
    piece()
    whole = tracks.joined()
    return whole


def make(name, far):
    whole = model(name, far)
    if far and len(whole.data.polygons) > 60 and not name.startswith("deck"):
        m = whole.modifiers.new("fewer", "DECIMATE")
        m.ratio = 0.7
        bpy.ops.object.modifier_apply(modifier="fewer")
    cut_for_strips(whole)
    if name.startswith("deck"): return arrays(whole, np.ones(len(whole.data.loops)), name)
    return arrays(whole, occlusion(whole, name), name)


def preview(names, path):
    """Each in Blender's own light, over a plane of water, to be looked at before it goes into the game"""
    from PIL import Image
    pictures = []
    for name in names:
        whole = model(name, False)
        scene = bpy.context.scene
        level = -coast.WATER if name in SEA and not name.startswith(("goods", "quaycrane")) else 0 if name in coast.PIECES or name in hills.PIECES else -bridges.WATER
        bpy.ops.mesh.primitive_plane_add(size=4, location=(0, 0, level))
        bpy.context.object.data.materials.append(tracks.pieces.paint("x", (0.20, 0.42, 0.50) if level else (0.72, 0.68, 0.58), 0.4))
        bpy.ops.object.light_add(type="SUN", rotation=(0.75, -0.35, 0.2))
        bpy.context.object.data.energy = 3.4
        scene.world.use_nodes = True
        scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.62, 0.74, 0.95, 1)
        scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.6
        corners = [whole.matrix_world @ v.co for v in whole.data.vertices]
        middle = sum(corners, corners[0] * 0) / len(corners)
        size = max((c - middle).length for c in corners if c.z > level - 0.01) * 1.15
        bpy.ops.object.camera_add(rotation=(0.98, 0, 0.42))
        camera = bpy.context.object
        camera.data.type = "ORTHO"
        camera.data.ortho_scale = size * 2
        camera.location = middle + camera.matrix_world.to_quaternion() @ type(middle)((0, 0, 1)) * 1.0
        bpy.context.view_layer.update()
        camera.location = middle + camera.matrix_world.to_quaternion() @ type(middle)((0, 0, 1)) * 1.0
        scene.camera = camera
        scene.cycles.samples = 24
        scene.render.resolution_x = scene.render.resolution_y = 380
        scene.render.filepath = path + ".part.png"
        bpy.ops.render.render(write_still=True)
        pictures.append(Image.open(path + ".part.png").convert("RGB").copy())
    os.remove(path + ".part.png")
    sheet = Image.new("RGB", (380 * 6, 380 * ((len(pictures) + 5) // 6)))
    for i, it in enumerate(pictures): sheet.paste(it, (i % 6 * 380, i // 6 * 380))
    sheet.save(path)


def main():
    names = sorted(pieces())
    wanted = [a for a in sys.argv[1:] if a in names]
    if "--preview" in sys.argv: return preview(wanted or names, os.path.abspath(sys.argv[sys.argv.index("--preview") + 1]))
    places, top, heights = {}, 0, tracks.buildings.strip_heights()
    for name, _ in textures.STRIPS:
        places[name] = (top, heights[name])
        top += heights[name]
    height = 2048
    def text(s): return struct.pack(">H", len(s.encode())) + s.encode()
    body = [struct.pack(">HH", len(places), len(names))]
    for name, (y, h) in places.items(): body.append(text(name) + struct.pack(">ff", (y + 0.75) / height, (y + h - 0.75) / height))
    for name in wanted or names:
        near, far = make(name, False), make(name, True)
        for it in (near, far):
            # Where the packer knows the materials of tools/materials3d
            if hasattr(tracks.buildings, "materials"):
                if hasattr(tracks.buildings.materials, "light_of"): it.setdefault("light", tracks.buildings.materials.light_of(it))
                tracks.buildings.materials.assign("works/" + name, it)
        p = near["pos"]
        shapes = zlib.compress(tracks.buildings.pack(near, places, height) + tracks.buildings.pack(far, places, height), 9)
        body.append(text("works/" + name) + struct.pack(">5fI", p[:, 0].min(), p[:, 0].max(), p[:, 2].min(), p[:, 2].max(), p[:, 1].max(), len(shapes)) + shapes)
        print(f"{name:28} {len(near['tri']):5} triangles near {len(far['tri']):5} far", flush=True)
    if wanted: return
    data = (b"BLD3" if hasattr(tracks.buildings, "materials") else b"BLD2") + b"".join(body)
    with open(os.path.join(tracks.buildings.ASSETS, "Ways.bin"), "wb") as f: f.write(data)
    print(f"{len(names)} pieces, {len(data) / 1024:.0f} KB")


if __name__ == "__main__": main()
