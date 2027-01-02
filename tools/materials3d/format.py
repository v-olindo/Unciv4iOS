"""The material format: what may stand in tools/materials3d/library/<group>/*.json. Explained in docs/ios-port/PBR-materials.md.

Standard library only, so that it runs anywhere:  python3 tools/materials3d/validate.py
"""
import glob
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
LIBRARY = os.path.join(HERE, "library")
ASSIGN = os.path.join(HERE, "assign")

CULTURES = {"Mediterranean", "NearEast", "Egypt", "NorthEurope", "EastEurope", "EastAsia", "SouthAsia", "SubSaharan", "America", "NorthAmerica",
            "Mesoamerica", "Andes", "Oceania", "Steppe", "common"}
ERAS = ("Ancient", "Classical", "Medieval", "Renaissance", "Industrial", "Modern", "Atomic", "Information", "Future")
USES = {"wall", "wall_ground", "plinth", "roof", "ridge", "trim", "column", "beam", "door", "shutter", "window", "paving", "street", "road", "rail", "bridge",
        "fortification", "metalwork", "ornament", "floor", "field_wall", "harbour", "cladding"}
# What a place on an object can be, for tools/materials3d/assign/*.json
ROLES = {"wall", "wall_ground", "wall_rich", "plinth", "roof", "roof_rich", "ridge", "trim", "column", "beam", "door", "shutter", "street", "plaza", "fortification",
         "fortification_trim", "palace_wall", "palace_roof", "temple_wall", "temple_roof", "market_wall", "market_roof", "harbour", "farm_wall", "farm_roof",
         "field_wall", "hall_front", "wall_mat", "fortification_brick", "road", "road_paved", "road_asphalt", "road_edge", "bridge", "road_plain", "rail", "rail_ballast", "rail_sleeper", "rail_steel", "sleeper", "ballast", "chimney", "ornament",
         "dome", "terrace", "earth_wall", "tile_blue", "tile_turquoise", "gate_tile", "obelisk", "mosque_front", "thatch_laid", "wood_laid"}      # only where a culture has them: what they fall back to is in buildings3d/materials.py

# name: (params with their defaults, lengths in metres; what it is). "modelled" are patches of real geometry in Blender, "code" are noise only.
PATTERNS = {
    "ashlar": ("modelled", {"course": 0.45, "length": 0.90, "lengthJitter": 0.15, "courseJitter": 0.0, "joint": 0.006, "jointDepth": 0.02, "chamfer": 0.012, "tooling": 0.4, "margin": 0.0, "bond": "running"}),
    "rubble": ("modelled", {"size": 0.28, "sizeJitter": 0.5, "roundness": 0.5, "joint": 0.03, "jointDepth": 0.04, "courses": 0.3}),
    "polygonal": ("modelled", {"size": 0.9, "sizeJitter": 0.35, "joint": 0.002, "bulge": 0.05}),
    "inca_masonry": ("modelled", {"course": 0.45, "length": 0.65, "joint": 0.002, "bulge": 0.05, "fitted": 0.5}),
    "woven_mat": ("modelled", {"strip": 0.10, "batten": 1.5}),
    "brick": ("modelled", {"length": 0.215, "height": 0.065, "joint": 0.010, "jointDepth": 0.005, "bond": "flemish", "chipping": 0.3, "warp": 0.2}),
    "mudbrick": ("modelled", {"length": 0.36, "height": 0.12, "joint": 0.02, "jointDepth": 0.01, "coat": 0.55, "straw": 0.5}),
    "rammed_earth": ("modelled", {"lift": 0.12, "formHeight": 0.75, "formLength": 2.4, "putlogs": True}),
    "timber_frame": ("modelled", {"post": 1.2, "width": 0.18, "proud": 0.02, "infill": "plaster"}),
    "planks": ("modelled", {"width": 0.20, "gap": 0.006, "thickness": 0.025, "direction": "vertical", "overlap": 0.0, "grain": 0.5, "nails": True}),
    "logs": ("modelled", {"diameter": 0.26, "chinking": 0.03, "taper": 0.1, "adzed": 0.0}),
    "wattle": ("modelled", {"stake": 0.35, "stakeDiameter": 0.04, "withy": 0.018, "daub": 0.0}),
    "thatch": ("modelled", {"course": 0.35, "bundle": 0.14, "stalk": 0.006, "thickness": 0.05, "raggedness": 0.5}),
    "thatch_coat": ("modelled", {"course": 0.45, "step": 0.03, "stem": 0.008, "raggedness": 0.5}),
    "thatch_straw": ("modelled", {"bundle": 0.22, "thickness": 0.045, "raggedness": 0.5}),      # patterns/straw.py: for roofs whose courses are modelled
    "wood_grain": ("modelled", {"knots": 0.5, "relief": 0.010}),      # patterns/grain.py: for trunks, beams and boards that are modelled one by one
    "shingles": ("modelled", {"width": 0.12, "exposure": 0.20, "thickness": 0.012, "widthJitter": 0.35, "butt": "square", "curl": 0.4}),
    "slates": ("modelled", {"width": 0.30, "exposure": 0.22, "thickness": 0.007, "widthJitter": 0.1, "butt": "square"}),
    "stone_slabs": ("modelled", {"width": 0.5, "exposure": 0.35, "thickness": 0.04, "widthJitter": 0.4}),
    "tile_imbrex_tegula": ("modelled", {"width": 0.46, "exposure": 0.55, "flange": 0.04, "imbrex": 0.16, "slip": 0.3}),
    "tile_mission": ("modelled", {"width": 0.24, "exposure": 0.33, "rise": 0.07, "slip": 0.4}),
    "tile_pantile": ("modelled", {"width": 0.21, "exposure": 0.30, "rise": 0.05, "slip": 0.2}),
    "tile_plain": ("modelled", {"width": 0.165, "exposure": 0.10, "thickness": 0.012, "slip": 0.3, "butt": "square"}),
    "tile_tube_pan": ("modelled", {"width": 0.26, "exposure": 0.28, "tube": 0.14, "rise": 0.07, "slip": 0.05}),
    "glazed_tile_wall": ("modelled", {"width": 0.15, "height": 0.15, "joint": 0.002, "relief": 0.0, "motif": "plain"}),
    "sheet_seamed": ("modelled", {"bay": 0.6, "seam": 0.03, "length": 2.0, "roll": False, "dents": 0.3}),
    "corrugated": ("modelled", {"pitch": 0.076, "depth": 0.018, "sheet": 0.66, "length": 2.4, "rust": 0.3}),
    "riveted_plate": ("modelled", {"width": 1.2, "height": 0.8, "rivet": 0.03, "spacing": 0.10, "lap": 0.06}),
    "cobbles": ("modelled", {"size": 0.12, "sizeJitter": 0.3, "roundness": 0.8, "joint": 0.015, "bedding": 0.03}),
    "setts": ("modelled", {"length": 0.18, "width": 0.10, "joint": 0.010, "crown": 0.012, "wear": 0.4}),
    "flagstones": ("modelled", {"size": 0.7, "sizeJitter": 0.35, "joint": 0.015, "wear": 0.4, "polygonal": False}),
    "brick_paving": ("modelled", {"length": 0.215, "width": 0.105, "joint": 0.006, "laying": "herringbone", "wear": 0.4}),
    "rail_track": ("modelled", {"gauge": 1.435, "sleeperSpacing": 0.65, "sleeperLength": 2.6, "sleeperWidth": 0.25, "ballast": 0.045, "railHead": 0.07, "sleeper": "timber", "dust": 0.8}),
    "gravel": ("modelled", {"size": 0.04, "sizeJitter": 0.5, "packing": 0.8}),
    "dirt_road": ("modelled", {"ruts": 1.45, "rutDepth": 0.06, "stones": 0.3, "verge": 0.5}),
    "asphalt_road": ("modelled", {"width": 3.3, "lineWidth": 0.14, "lines": True, "patches": 0.5, "cracks": 0.5}),
    "front_roman_upper": ("modelled", {}),      # storeys of houses with their windows and doors: for uses "wall" and "wall_ground" only
    "front_roman_ground": ("modelled", {}),
    "front_mud_upper": ("modelled", {}),
    "front_mud_ground": ("modelled", {}),
    "front_timbered_upper": ("modelled", {}),   # the front_ ones from here on: patterns/europe_modern.py
    "front_timbered_ground": ("modelled", {}),
    "front_logs": ("modelled", {"diameter": 0.28, "chinking": 0.03, "painted": True}),
    "front_brick_upper": ("modelled", {"length": 0.215, "height": 0.065, "joint": 0.010, "larger": 2.7}),
    "front_brick_ground": ("modelled", {"length": 0.215, "height": 0.065, "joint": 0.010, "larger": 2.7}),
    "front_render_upper": ("modelled", {}),
    "front_render_ground": ("modelled", {}),
    "coursed_rubble": ("modelled", {"height": 0.20, "length": 0.34, "joint": 0.02, "jointDepth": 0.03}),
    "bark_sheets": ("modelled", {"width": 1.6, "height": 1.4, "overlap": 0.14, "pole": 0.07}),
    "felt_cover": ("modelled", {"lattice": 0.35, "belts": 2, "rope": 0.025, "dark": True}),
    "front_asian_upper": ("modelled", {}),
    "front_asian_ground": ("modelled", {}),
    "front_india_upper": ("modelled", {}),
    "front_india_ground": ("modelled", {}),
    "front_inca": ("modelled", {}),
    "front_asian_hall": ("modelled", {}),       # columns, doors and painted beams of palaces and temples: role "hall_front"
    "front_italian_upper": ("modelled", {}),    # from here on: patterns/classical.py
    "front_italian_ground": ("modelled", {}),
    "front_persian_upper": ("modelled", {}),
    "front_persian_ground": ("modelled", {}),
    "front_cairo_upper": ("modelled", {}),
    "front_cairo_ground": ("modelled", {}),
    "front_iwan": ("modelled", {"glazed": True}),       # arcades of mosques: role "hall_front"
    "front_sahel_upper": ("modelled", {}),
    "front_sahel_ground": ("modelled", {}),
    "front_framed_upper": ("modelled", {"length": 0.215, "height": 0.065, "joint": 0.010, "larger": 2.7}),
    "front_framed_ground": ("modelled", {"length": 0.215, "height": 0.065, "joint": 0.010, "larger": 2.7}),
    "banded": ("modelled", {"stones": 7, "course": 0.185, "length": 0.33, "bricks": 5, "brick": 0.08, "brickLength": 0.35, "joint": 0.015, "clay": "rose"}),
    "striped_ashlar": ("modelled", {"course": 0.39, "length": 0.60, "joint": 0.004, "jointDepth": 0.006}),
    "reticulate": ("modelled", {"size": 0.085, "joint": 0.012, "jointDepth": 0.008}),
    "hand_render": ("modelled", {"stroke": 0.12, "cracks": 0.2}),
    "bannai": ("modelled", {"module": 0.062, "joint": 0.012, "jointDepth": 0.004}),
    "ishtar": ("modelled", {"length": 0.33, "height": 0.09, "joint": 0.010}),
    "egyptian_relief": ("modelled", {"course": 0.69, "length": 1.40, "sunk": 0.03, "worn": 0.35}),
    "plaster": ("code", {"trowel": 0.5, "cracks": 0.1, "patches": 0.2, "scale": 0.6}),
    "packed_earth": ("code", {"stones": 0.2, "scale": 0.5}),
    "asphalt": ("code", {"aggregate": 0.012, "patches": 0.1, "cracks": 0.1}),
    "concrete": ("code", {"board": 0.0, "panel": 2.4, "tieHoles": False, "stains": 0.3}),
    "marble_polished": ("code", {"veins": 0.3, "scale": 0.8}),
    "metal_plain": ("code", {"brushing": 0.2, "dents": 0.1}),
    "glass": ("code", {"pane": 0.5, "waviness": 0.3}),
    "textile": ("code", {"fold": 0.3}),
    "tile_roof_flat_earth": ("code", {"scale": 0.8, "cracks": 0.2}),
}
WEATHERING = {"dirt", "moss", "lichen", "soot", "patina", "rust", "limewashWear", "wetness", "bleaching", "salt"}
RULES = {"foot", "top", "up", "down", "north", "cavity", "edge", "streaks", "patches", "everywhere"}
# The smallest unit that is meant to be seen, a course of bricks or a tile, is drawn at least this large: 2.5 pixels at the closest zoom, where a pixel is 1.7 texels
LEAST_TEXELS = 4.3
TEXELS_PER_METRE = 32 / 3.0


def linear_to_hex(c):
    def channel(v):
        v = min(1.0, max(0.0, v))
        v = v * 12.92 if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055
        return int(v * 255 + 0.5)
    return "#%02X%02X%02X" % tuple(channel(v) for v in c)


def hex_to_linear(text):
    def channel(v): return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return [channel(int(text[i:i + 2], 16) / 255) for i in (1, 3, 5)]


def files(group=None): return sorted(glob.glob(os.path.join(LIBRARY, group or "*", "*.json")))


def load():
    """All materials by id, with what was left out filled in"""
    out = {}
    for path in files():
        with open(path, encoding="utf-8") as f: m = json.load(f)
        m["group"] = os.path.basename(os.path.dirname(path))
        m.setdefault("metallic", 0)
        m.setdefault("ior", 1.5)
        m["pattern"] = {**m["pattern"], "params": {**PATTERNS[m["pattern"]["generator"]][1], **m["pattern"].get("params", {})}}
        m["pattern"].setdefault("enlarge", 1.0)
        enlarge_to_be_seen(m["pattern"])
        if not m["metallic"]:
            m["measured"] = m["baseColor"]["linear"]
            first = m["uses"][0] if m["uses"] else ""       # what it is for before all
            knee = 0.42 if first in ("street", "paving", "road", "floor") else 1.0 if first in ("roof", "ridge") else None
            # Grey thatch is what most photographs show, and last year's straw what everybody takes for thatch: half way between
            if m["pattern"]["generator"].startswith("thatch"): m["measured"] = [(v + w) / 2 for v, w in zip(m["measured"], STRAW)]
            m["baseColor"] = {"linear": readable(m["measured"], knee)}
            m["baseColor"]["srgb"] = linear_to_hex(m["baseColor"]["linear"])
            # Other colours of it go the same way
            for c in m.get("variation", {}).get("palette", []): c["linear"] = readable(c["linear"], knee)
        out[m["id"]] = m
    return out


DARKEST = 0.060         # brightness that the darkest roofs, streets and timber come near to
PURER = 1.15
STRAW = 0.46, 0.33, 0.15        # a year old


def readable(c, knee=None):
    """For a small picture outdoors: what is nearly black is lifted so that its relief can be seen, and colours are a little purer than measured. 
    knee: for streets and roofs, on which the sun shines two or three times as strongly as on the walls one sees: bright ones are taken back, or they all end up as
    the same pale grey and houses do not stand out from the ground. Dust, damp and dirt do that in reality."""
    light = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    lifted = (light ** 3 + DARKEST ** 3) ** (1 / 3)
    if knee: lifted = lifted / (1 + lifted / knee)
    return [min(0.92, max(0.004, (light + (v - light) * PURER) * lifted / light)) for v in c]


def enlarge_to_be_seen(p):
    """Materials say how large they are. How large they are drawn is decided here, for all of them by the same rule"""
    if p.get("smallest") and not p["generator"].startswith("front_") and PATTERNS[p["generator"]][0] == "modelled" and p["generator"] not in ("rail_track", "dirt_road", "asphalt_road"):
        p["enlarge"] = round(min(8.0, max(p["enlarge"], LEAST_TEXELS / (p["smallest"] * TEXELS_PER_METRE))), 2)
    if "larger" in p["params"]: p["params"]["larger"] = max(p["params"]["larger"], round(LEAST_TEXELS / ((p["params"]["height"] + p["params"]["joint"]) * TEXELS_PER_METRE), 2))


def check(path):
    """@return (errors, warnings)"""
    errors, warnings = [], []
    try:
        with open(path, encoding="utf-8") as f: m = json.load(f)
    except ValueError as ex: return ["not JSON: %s" % ex], []
    def need(ok, text):
        if not ok: errors.append(text)
        return ok
    for key in ("id", "name", "cultures", "eras", "baseColor", "roughness", "pattern", "uses", "sources"): need(key in m, "lacks " + key)
    if errors: return errors, warnings
    need(re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", m["id"]) is not None, "id: small letters, digits and single hyphens")
    need(m["id"] + ".json" == os.path.basename(path), "the file has to be called like the id")
    for c in m["cultures"]: need(c in CULTURES, "unknown culture " + str(c))
    e = m["eras"]
    need(isinstance(e, list) and len(e) == 2 and all(isinstance(x, int) and 0 <= x < len(ERAS) for x in e) and e[0] <= e[1], "eras: [from, to], numbers 0 to 8")
    def color(value, where):
        if not need(isinstance(value, dict) and "linear" in value and "srgb" in value, where + ': {"linear": [r, g, b], "srgb": "#RRGGBB"}'): return
        if not need(len(value["linear"]) == 3 and re.fullmatch(r"#[0-9A-Fa-f]{6}", value["srgb"]) is not None, where + ": three numbers, and #RRGGBB"): return
        expected = hex_to_linear(linear_to_hex(value["linear"]))
        need(all(abs(a - b) < 0.02 for a, b in zip(expected, hex_to_linear(value["srgb"]))), "%s: linear is %s, not %s" % (where, linear_to_hex(value["linear"]), value["srgb"]))
        return value["linear"]
    base = color(m["baseColor"], "baseColor")
    metallic = m.get("metallic", 0)
    need(metallic in (0, 1), "metallic: 0 or 1. Rust, paint and dirt on metal are weathering or the second colour")
    if base:
        light = 0.2126 * base[0] + 0.7152 * base[1] + 0.0722 * base[2]
        if not metallic and not 0.02 <= light <= 0.90: errors.append("nothing in nature is as %s as %.2f" % ("dark" if light < 0.02 else "bright", light))
        elif not metallic and light > 0.80: warnings.append("brighter than white marble (%.2f)" % light)
        if metallic and light < 0.35: warnings.append("a dark metal (%.2f): is this its clean reflectance? Oxide is weathering" % light)
        if not metallic and max(base) > 0 and min(base) / max(base) < 0.04: warnings.append("purer than any natural pigment")
    r = m["roughness"]
    need(isinstance(r, (int, float)) and 0.05 <= r <= 1, "roughness: 0.05 to 1")
    if "ior" in m: need(1.0 <= m["ior"] <= 2.5, "ior: 1 to 2.5; for metals leave it out")
    if "secondColor" in m: color(m["secondColor"], "secondColor")
    p = m["pattern"]
    if need(p.get("generator") in PATTERNS, "unknown pattern %s: describe it in NEEDED-PATTERNS.md and use the nearest one until then" % p.get("generator")):
        known = PATTERNS[p["generator"]][1]
        for k, v in p.get("params", {}).items():
            if need(k in known, "%s has no parameter %s" % (p["generator"], k)):
                need(type(v) is type(known[k]) or isinstance(v, (int, float)) and isinstance(known[k], (int, float)), "%s: wrong kind of value" % k)
    need(1 <= p.get("enlarge", 1) <= 8, "pattern.enlarge: 1 to 8")
    for w in m.get("weathering", []):
        need(w.get("kind") in WEATHERING, "weathering: unknown kind %s" % w.get("kind"))
        need(w.get("where") in RULES, "weathering: unknown place %s" % w.get("where"))
        need(0 <= w.get("amount", -1) <= 1, "weathering: amount 0 to 1")
        if "color" in w: color(w["color"], "weathering " + str(w.get("kind")))
    v = m.get("variation", {})
    for k in v: need(k in ("hue", "saturation", "value", "roughness", "palette"), "variation: unknown " + k)
    for i, c in enumerate(v.get("palette", [])): color(c, "variation.palette[%d]" % i)
    for u in m["uses"]: need(u in USES, "unknown use " + str(u))
    need(len(m["sources"]) > 0, "sources: at least one")
    with open(os.path.join(HERE, "reference.json"), encoding="utf-8") as f: entries = json.load(f)["entries"]
    if m.get("reference"): need(m["reference"] in entries, "reference: no such entry of physicallybased.info in reference.json")
    elif not metallic: warnings.append("no reference entry: say in notes where the value comes from") if not m.get("notes") else None
    return errors, warnings


def check_assignment(path, ids):
    errors = []
    try:
        with open(path, encoding="utf-8") as f: table = json.load(f)
    except ValueError as ex: return ["not JSON: %s" % ex]
    for culture, eras in table.items():
        if culture.startswith("_"): continue
        if culture not in CULTURES: errors.append("unknown culture " + culture)
        for era, roles in eras.items():
            if not re.fullmatch(r"[0-8]", era): errors.append("%s: an era is a number, 0 to 8, from which on the row holds, not %s" % (culture, era))
            for role, wanted in roles.items():
                if role not in ROLES: errors.append("%s %s: unknown role %s" % (culture, era, role))
                for one in wanted if isinstance(wanted, list) else [wanted]:
                    name = one["id"] if isinstance(one, dict) else one
                    if name not in ids: errors.append("%s %s %s: no material %s" % (culture, era, role, name))
    return errors
