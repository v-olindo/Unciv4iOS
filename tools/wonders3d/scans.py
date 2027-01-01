"""Openly licensed scans and models of the real thing, for the parts of a wonder that somebody has measured better than one can model them.

Each is listed in scans.json with author, licence and page, and has its credit in docs/Credits.md. Files are fetched from Objaverse (Hugging Face), which holds
them under their Sketchfab numbers, into $SCANS or build/scans. They are not in the repository; what was made of them is in blend/.
"""
import gzip
import json
import math
import os
import urllib.request

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.environ.get("SCANS", os.path.join(HERE, "..", "..", "build", "scans"))
HOST = "https://huggingface.co/datasets/allenai/objaverse/resolve/main/"
LIST = json.load(open(os.path.join(HERE, "scans.json")))


def _fetch(path, to):
    os.makedirs(os.path.dirname(to), exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(HOST + path, headers={"User-Agent": "Mozilla/5.0"}), timeout=300) as r, open(to + ".part", "wb") as f:
        while block := r.read(1 << 20): f.write(block)
    os.replace(to + ".part", to)


def file_of(name):
    uid = LIST[name]["uid"]
    file = os.path.join(FOLDER, uid + ".glb")
    if not os.path.exists(file):
        index = os.path.join(FOLDER, "object-paths.json.gz")
        if not os.path.exists(index): _fetch("object-paths.json.gz", index)
        _fetch(json.load(gzip.open(index))[uid], file)
    return file


def load(name, turn=0.0, only=None, faces=None, weld=2e-6):
    """As one mesh in its own units, standing upright and turned about z by `turn` degrees. `only`: a test on the names of its parts.
    `weld`: how far apart corners may lie that are the same, as part of its size"""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=file_of(name))
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    parts = [o for o in new if o.type == "MESH" and (only is None or only(o.name))]
    for o in parts:
        world = o.matrix_world.copy()
        o.parent = None
        o.data = o.data.copy()
        o.data.transform(Matrix.Rotation(math.radians(turn), 4, "Z") @ world)
        o.matrix_world = Matrix.Identity(4)
    for o in new:
        if o not in parts: bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1: bpy.ops.object.join()
    o = parts[0]
    o.name = name
    # Such files have every corner once for each piece of the picture: put together again, or nothing hangs together
    with_size = max(o.dimensions) or 1
    b = bmesh.new()
    b.from_mesh(o.data)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=with_size * weld)
    b.to_mesh(o.data)
    b.free()
    if o.data.has_custom_normals:
        bpy.context.view_layer.objects.active = o
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    for p in o.data.polygons: p.use_smooth = True
    count = len(o.data.polygons)
    if faces and count > faces * 1.05:
        m = o.modifiers.new("lighter", "DECIMATE")
        m.ratio = faces / count
        mesh = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        o.modifiers.clear()
        o.data = mesh
    return o


def bounds(o):
    low, high = (Vector([f(v.co[i] for v in o.data.vertices) for i in range(3)]) for f in (min, max))
    return low, high


def fit(o, height, at=(0, 0, 0), middle=None):
    """Scaled to `height` metres, its foot on `at`, its middle (or the point `middle` of its own) above it"""
    low, high = bounds(o)
    c = middle or ((low.x + high.x) / 2, (low.y + high.y) / 2)
    o.data.transform(Matrix.Translation(at) @ Matrix.Scale(height / (high.z - low.z), 4) @ Matrix.Translation((-c[0], -c[1], -low.z)))
    o.data.update()
    return o


def keep(o, test):
    """Leaves out all faces whose middle does not pass"""
    b = bmesh.new()
    b.from_mesh(o.data)
    bmesh.ops.delete(b, geom=[f for f in b.faces if not test(f.calc_center_median())], context="FACES")
    b.to_mesh(o.data)
    b.free()
    return o


def largest(o, least=0.02):
    """Without crumbs: parts with fewer than this share of its faces"""
    b = bmesh.new()
    b.from_mesh(o.data)
    b.faces.ensure_lookup_table()
    seen, groups = set(), []
    for f in b.faces:
        if f in seen: continue
        group, rest = [f], [f]
        seen.add(f)
        while rest:
            for e in rest.pop().edges:
                for g in e.link_faces:
                    if g not in seen:
                        seen.add(g)
                        group.append(g)
                        rest.append(g)
        groups.append(group)
    small = [f for g in groups if len(g) < least * len(b.faces) for f in g]
    bmesh.ops.delete(b, geom=small, context="FACES")
    b.to_mesh(o.data)
    b.free()
    return o


def surface(o, rough=0.8, metal=0.0, change=None):
    """Its own colours, with one roughness. `change`: a function (nodes, colour) -> colour"""
    import matter
    for m in o.data.materials:
        t = m.node_tree
        shader = next((n for n in t.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not shader:
            # Meant to be shown without light: only a picture
            picture = next(n for n in t.nodes if n.type in ("TEX_IMAGE", "ATTRIBUTE", "VERTEX_COLOR"))
            shader = t.nodes.new("ShaderNodeBsdfPrincipled")
            t.links.new(picture.outputs[0], shader.inputs["Base Color"])
            t.links.new(shader.outputs[0], next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL").inputs[0])
        shader.name = "Principled BSDF"
        for socket, value in (("Roughness", rough), ("Metallic", metal)):
            for l in list(shader.inputs[socket].links): t.links.remove(l)
            shader.inputs[socket].default_value = value
        if change:
            n = matter.Nodes(t)
            links = shader.inputs["Base Color"].links
            color = links[0].from_socket if links else n.mix(0.0, shader.inputs["Base Color"].default_value[:3], (0, 0, 0))
            t.links.new(change(n, color), shader.inputs["Base Color"])
    return o


def plain_share(o, faces):
    """How many faces the simple version keeps"""
    m = o.modifiers.new("plain shape", "DECIMATE")
    m.ratio = min(1.0, faces / max(1, len(o.data.polygons)))
    return o
