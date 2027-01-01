"""Blender's Principled BSDF and the materials of the game, both ways. For every session that models something.

    from principled import material, read, to_json, building_matter, unit_code
    item.data.materials.append(material("ea-tile-glazed-yellow"))       # a Principled material out of tools/materials3d/library
    read(item.data.materials[0])                                        # what the game will make of a material set up by hand

What the game's shader knows is this, and nothing else:

    Principled            material JSON                 in the game
    Base Color (linear)   baseColor.linear              sRGB-like square root in the atlas, or the colour of a vertex
    Metallic              metallic: 0 or 1              a metal from 0.5 on. Paint, rust and patina on metal are 0
    Roughness             roughness, 0.05 to 1          the same number: both square it
    IOR                   ior                           kept, but everything that is no metal mirrors 4%, as IOR 1.5 does
    Normal                the pattern's geometry        baked. A bump or normal map is allowed on patches, not on buildings and units, whose form is in their points
    Coat, Sheen, Subsurface, Transmission, Anisotropic, Emission, Alpha below 1: nothing. `read` warns of them.
    A glaze or lacquer: no Coat, but Metallic 0 and the Roughness of the glaze. Skin and cloth of units: their kind decides, see tools/models3d/matter.py
"""
import glob
import json
import os

LIBRARY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "materials3d", "library")
IGNORED = {"Coat Weight": 0.0, "Sheen Weight": 0.0, "Subsurface Weight": 0.0, "Transmission Weight": 0.0, "Anisotropic": 0.0, "Emission Strength": 0.0, "Alpha": 1.0}


def find(id):
    paths = glob.glob(os.path.join(LIBRARY, "*", id + ".json"))
    if not paths: raise KeyError("no material " + id)
    with open(paths[0], encoding="utf-8") as f: return json.load(f)


def principled(mat): return next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if mat.node_tree else None


def make(name, color, roughness, metallic=0, ior=1.5):
    """A Principled material from plain values. color: linear"""
    import bpy
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    node = principled(mat)
    for key, value in (("Base Color", (*color, 1.0)), ("Roughness", roughness), ("Metallic", float(metallic)), ("IOR", ior)): node.inputs[key].default_value = value
    return mat


def material(id):
    """One of the library, made once for each file"""
    import bpy
    if id in bpy.data.materials: return bpy.data.materials[id]
    m = find(id)
    mat = make(id, m["baseColor"]["linear"], m["roughness"], m.get("metallic", 0), m.get("ior", 1.5))
    mat["material"] = id        # so that what is exported knows where it came from
    return mat


def read(mat):
    """@return color (linear), roughness, metallic, ior, id or None, painted: names of inputs that are not one value but a picture, attribute or node, and warnings"""
    node = principled(mat)
    if node is None: raise ValueError(mat.name + " has no Principled BSDF")
    get = lambda key: node.inputs[key].default_value
    painted = [key for key in ("Base Color", "Roughness", "Metallic", "Normal") if node.inputs[key].is_linked]
    warnings = [f"{mat.name}: the game does not know {key}" for key, usual in IGNORED.items() if key in node.inputs and (node.inputs[key].is_linked or abs(get(key) - usual) > 1e-3 and not (key == "Emission Strength" and max(get("Emission Color")[:3]) == 0))]
    metal = get("Metallic")
    if 0.05 < metal < 0.95 and "Metallic" not in painted: warnings.append(f"{mat.name}: half a metal. It counts as {'metal' if metal >= 0.5 else 'none'}")
    color = tuple(get("Base Color")[:3])
    if metal < 0.5 and "Base Color" not in painted and max(color) > 0.9: warnings.append(f"{mat.name}: brighter than fresh snow")
    return dict(color=color, roughness=min(1.0, max(0.05, get("Roughness"))), metallic=int(metal >= 0.5), ior=get("IOR"), id=mat.get("material"), painted=painted, warnings=warnings)


def srgb(color): return "#" + "".join("%02X" % round(255 * (v * 12.92 if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055)) for v in (min(1.0, max(0.0, v)) for v in color))


def to_json(mat, id, name, cultures, eras, generator, uses, sources, notes, params=None, smallest=1.0):
    """A material set up by hand as an entry for the library. Check it with tools/materials3d/validate.py"""
    r = read(mat)
    color = [round(v, 4) for v in r["color"]]
    return {"id": id, "name": name, "cultures": list(cultures), "eras": list(eras), "baseColor": {"linear": color, "srgb": srgb(color)}, "roughness": round(r["roughness"], 3), "metallic": r["metallic"], "ior": round(r["ior"], 3),
            "pattern": {"generator": generator, "params": params or {}, "enlarge": 1.0, "smallest": smallest}, "weathering": [], "variation": {"hue": 0.01, "saturation": 0.05, "value": 0.08}, "uses": list(uses), "sources": list(sources), "notes": notes}


def building_matter(roughness, metallic):
    """The byte of a corner of Buildings.bin: 64ths of roughness, 128 more for metal. 0 would be the old look"""
    return max(1, min(127, round(roughness * 64))) + (128 if metallic else 0)


def unit_code(roughness, metallic):
    """The 5 bits of a corner of a unit, as in tools/models3d/matter.py"""
    return max(1, min(15, round(roughness * 16))) + (15 if metallic else 0)
