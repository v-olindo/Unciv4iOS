"""Which PBR material each face of a building gets, from tools/materials3d/assign/*.json as written into android/assets/Models3D/Materials.txt.

Generators go on painting with the strips of textures.py. Here each strip becomes a role (roof, wall, fortification ...), and the culture and era say what
that is made of. What has no material keeps its strip and its colour, in the new textures as well.
"""
import functools
import os

import numpy as np

import mesh

TABLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "android", "assets", "Models3D", "Materials.txt")
with open(TABLE, encoding="utf-8") as _f: HEIGHT = next(int(line.split()[1]) for line in _f if line.startswith("height "))
# Of houses in one street: the game multiplies with how this one differs from the usual one. After those of mesh.py, in the order of Tints in BuildingBatch.kt
WALL_VARIED, ROOF_VARIED = 6, 7

ROOFS = {"tiles", "slates", "shingles", "thatch", "glazed", "sheet", "felt", "corrugated", "flat"}
HALLS = ("centre", "palace", "temple")
FORTS = ("wall", "tower", "gate", "citywall", "keep", "castle", "bastion")
LAND = ("Mediterranean/", "NearEast/", "Egypt/", "SubSaharan/")
DIRT = np.array((0.15, 0.11, 0.07)) / 0.60


@functools.lru_cache(None)
def table():
    strips, found, uses = {}, {}, {}
    with open(TABLE, encoding="utf-8") as f:
        for line in f:
            w = line.split()
            if not w or w[0] == "#": continue
            if w[0] == "strip": strips[w[1]] = (int(w[2]), int(w[3]))
            elif w[0] == "material": found[w[1]] = ((int(w[2]), int(w[3])), np.array([float(x) for x in w[4:7]]), int(w[7]))
            elif w[0] == "use": uses.setdefault((w[1], w[3]), {}).setdefault(int(w[2]), w[4])
    return strips, found, uses


@functools.lru_cache(None)
def first_era():
    import classical, country, first, square, strong, town
    return {n.rpartition("/")[2] for d in (first.MODELS, strong.MODELS, square.MODELS, country.MODELS, town.MODELS, classical.MODELS, classical.WORKS) for n in d}


@functools.lru_cache(None)
def library():
    import sys
    sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "materials3d"))
    import format as fmt
    return fmt.load()


def wanted(culture, era, role):
    """@return the id of a material, or None"""
    rows = table()[2].get((culture, role), {})
    eras = [e for e in rows if e <= era]
    if not eras: return None
    name = rows[max(eras)]
    low, high = library()[name]["eras"]
    return name if low <= era <= high else None


def earthen(c):
    """Painted in the colour of mud or sand: neither white nor a pigment"""
    return c[0] > c[1] > c[2] and 0.38 < c[2] / c[0] < 0.80 and c.max() > 0.55


def particular(strip, slot, what, c, early):
    """Roles that only some cultures fill, such as domes of glazed tile over roofs of mud. Where they do not, roles_of decides as ever"""
    if slot == mesh.PLAIN:
        if strip == "marble" and c[2] < 0.7 * c[0]: return ["obelisk"]
        if strip == "glazed" and what.startswith(FORTS): return ["gate_tile", "tile_blue"]
        if strip == "glazed": return ["tile_turquoise" if c[1] > 0.8 * c[2] else "tile_blue"] if c[2] > c[0] else ["dome"]
        if strip == "sheet" and what.startswith(HALLS): return ["dome"]
        if strip == "flat" or strip == "dirt" and early: return ["terrace"]
        if strip in mesh.STOREYS and what.startswith(("centre", "temple")): return ["mosque_front"]
        if strip in ("plaster", "mudbrick") and what.startswith(FORTS + HALLS) and earthen(c): return ["earth_wall"]
    elif strip == "dirt" and early: return ["terrace"]
    return []


def roles_of(strip, slot, what, era):
    """The most particular first: a culture that has no material of its own for its halls builds them like its houses"""
    if slot == mesh.PLAIN and what.startswith(HALLS):
        if strip in mesh.STOREYS: return ["hall_front", role_of(strip, slot, what, era)]
        if strip in ROOFS: return ["temple_roof" if what.startswith("temple") else "palace_roof", role_of(strip, slot, what, era)]
    if strip == "brick" and what.startswith(FORTS): return ["fortification_brick"]
    return [role_of(strip, slot, what, era)]


def role_of(strip, slot, what, era):
    if slot == mesh.ROYAL: return "palace_roof"
    if strip in ROOFS: return "roof_rich" if era == 0 and strip != "thatch" else "roof"
    if strip in mesh.STOREYS: return "wall_ground" if strip.endswith("_ground") else "wall"
    if strip in ("ashlar", "rubble"):
        return "fortification" if what.startswith(FORTS) else "palace_wall" if what.startswith("palace") else "temple_wall" if what.startswith(("temple", "centre")) else "plinth"
    return {"marble": "trim", "flutes": "column", "plaster": "wall_rich", "mudbrick": "wall_rich", "planks": "beam", "metal": "ornament", "wattle": "wall_mat", "paving": "plaza", "cobbles": "street"}.get(strip)


# Palaces, and what stands in every culture, keep to what they are painted as: a brick palace is brick, whatever its people live in
FRONTS = {"brick": "common-front-brick-", "stucco": "common-front-render-", "timbered": "eu-front-timbered-", "logs": "eu-front-logs"}


def front_of(strip):
    family, _, floor = strip.partition("_")
    name = FRONTS.get(family, "") + ("" if family == "logs" else floor)
    return name if name in table()[1] else None


def light_of(a):
    """Models made in Blender say how each corner is painted, but not what of that is the paint and what wear or shade from one part to the next, which materials keep:
    that is how much brighter or darker a corner is than most of the same kind"""
    bright = a["col"] @ np.array((0.3, 0.6, 0.1))
    kind = np.array([f"{s} {k}" for s, k in zip(a["strip"], a["slot"])])
    usual = np.ones(len(bright))
    for k in np.unique(kind): usual[kind == k] = np.median(bright[kind == k])
    return np.repeat(np.clip(bright / np.maximum(usual, 1e-3), 0.7, 1.3)[:, None], 3, 1)


def assign(name, a, laid=False):
    """Adds place (top and rows in the atlas), col2, slot2 and matter for each vertex. [laid]: courses of thatch are modelled, so its picture has to be of stalks only"""
    strips, found, _ = table()
    culture, _, what = name.partition("/")
    # Farms, mines and forts: "works/Egypt/barn". The other cultures' keep the old look until somebody has looked at what becomes of them
    if culture == "works" and what.startswith(LAND): culture, _, what = what.partition("/")
    what, _, since = what.partition("@")
    era = int(since.lstrip("=")) if since else 1      # "@=1": in that one alone
    n = len(a["pos"])
    # Trunks, beams and boards that are modelled one by one: wood like any other, but with a picture that is nothing but grain
    single = np.array(a["strip"]) == "timber"
    if single.any(): a["strip"] = np.where(single, "planks", a["strip"])
    place, color, slot, matter = np.zeros((n, 2)), a["col"].copy(), a["slot"].copy(), np.zeros(n, np.int32)
    upright = np.abs(a["nor"][:, 1]) < 0.3
    for i in range(n):
        strip, s = a["strip"][i], int(a["slot"][i])
        place[i] = strips[strip]
        # A model may say itself what it is made of: a["role"], for each vertex a role or None. Then its strip and colour are only for the look without materials
        named = a["role"][i] if "role" in a else None
        if named:
            material = wanted("common", era, named)
            assert material, f"{name}: nobody has a material for {named} in era {era}"
            place[i], tint, matter[i] = found[material]
            color[i] = tint * a["light"][i]
            continue
        # Metal is metal wherever it is, in the colour it was painted with: gilding, bronze, iron
        if strip == "metal" and s == mesh.PLAIN: matter[i] = 128 + 80
        roles = [r for r in roles_of(strip, s, what, era) if r]
        if not roles and strip != "dirt" or s in (mesh.NATION1, mesh.NATION2): continue
        c = a["col"][i]
        special = next((w for w in (wanted(culture, era, r) for r in particular(strip, s, what, c, what + "@" + since in first_era())) if w), None)
        if c.max() < 0.22: continue         # the dark of a door or a shaft is not made of anything
        # In the finely modelled first era plaster stands for bones, ashes, hides and heaps of earth as well, but what has the colour of walls is a wall
        if what + "@" + since in first_era() and strip == "rock" and s != mesh.WALL: continue
        # but what is pale, as walls are, gets their relief under its own colour
        painted = special is None and what + "@" + since in first_era() and strip == "plaster" and s != mesh.WALL
        if painted and (c.max() < 0.45 or not what.startswith(FORTS + HALLS)): continue
        # Painted in a colour on purpose, or another metal than the culture's ornaments
        if special is None and not painted and s == mesh.PLAIN and strip in ("plaster", "marble", "ashlar") and c.max() - c.min() > 0.45 * c.max(): continue
        if strip == "metal" and c[0] - c[2] < 0.3: continue
        keeps = strip in mesh.STOREYS and (what.startswith("palace") or culture == "common") and strip.partition("_")[0] in FRONTS
        if special: material = special
        elif keeps: material = wanted(culture, era, "hall_front") or front_of(strip)
        else: material = next((w for w in (wanted(culture, era, r) for r in roles) if w), None)
        # Roofs that are modelled as thatch stay thatch, also where later houses are shingled
        if strip == "thatch" and material and not library()[material]["pattern"]["generator"].startswith("thatch"): material = "eu-thatch"
        if material is None: continue
        m = library()[material]
        # Figures and patterns are for walls: what lies level on them is plain stone
        if m["pattern"]["generator"] in ("egyptian_relief", "bannai", "ishtar") and not upright[i]:
            material = wanted(culture, era, "plinth") or material
            m = library()[material]
        if (strip in mesh.STOREYS) != m["pattern"]["generator"].startswith("front_"): continue
        where, tint, kind = found[material]
        light = a["light"][i].copy()
        if strip == "planks": light *= np.clip(c @ np.array((0.3, 0.6, 0.1)) / 0.55, 0.6, 1.6) ** 0.6        # fresh boards and old beams
        if strip == "flutes":       # keeps its relief, takes the stone's colour
            tint, kind = tint * np.sqrt(0.60) / 0.90, max(1, min(127, round(64 * m["roughness"] / 0.90)))
        else: place[i] = found["straw-laid"][0] if laid and strip == "thatch" and "straw-laid" in found else where
        matter[i] = kind
        slot[i] = {mesh.WALL: WALL_VARIED, mesh.ROOF: ROOF_VARIED, mesh.ROYAL: mesh.ROYAL}.get(s, mesh.PLAIN)
        color[i] = (1.0 if s == mesh.ROYAL else tint) * light
        # Timber is new, old, painted or of another tree from one beam to the next: half of that is what the model was painted with
        if strip == "planks" and s == mesh.PLAIN: color[i] = 0.45 * color[i] + 0.55 * c
        if painted: color[i] = c
        if upright[i]:
            for w in m.get("weathering", []):
                dirt = np.array(w["color"]["linear"]) / 0.60 if "color" in w else DIRT
                share = 0.0
                if w["where"] == "foot" and a["pos"][i][1] < 0.004: share = 0.8 * w["amount"]
                elif w["where"] == "north" and a["nor"][i] @ np.array((-0.735, 0.640, -0.224)) < 0: share = 0.5 * w["amount"]
                color[i] = np.sqrt(color[i] ** 2 * (1 - share) + dirt * share)
    if single.any():
        place[single] = found["wood-laid"][0]
        matter[single & (matter == 0)] = found["wood-laid"][2]
    a.update(place=place, col2=color, slot2=slot, matter=matter)
