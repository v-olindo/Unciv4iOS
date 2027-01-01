"""Whether a town can be read from the usual distance: how bright roof, wall and street of each culture come out on the screen, and whether they stand apart.

    venv/bin/python tools/materials3d/legibility.py [culture ...]       exit code 1 if one fails

Brightness is CIE L*, 0 to 100, of the average colour under the game's light, through its tone curve: a wall that faces the player, a roof that leans towards
the player, a level street. The rules, for a phone outdoors:
  - a roof at least 38, a street at least 42, a wall at least 38, which is brick in the shade
  - roof and wall, and roof and street, differ by 10 in L*, or by 15 in colour and brightness together (CIE76)
"""
import functools
import sys

import numpy as np

import bake
import format as fmt
import maps
import patterns
import shade

LEAST = {"roof": 38, "street": 42, "wall": 38}
APART, APART_IN_ALL = 10, 15
FACES = {"wall": (0, 0, 1), "roof": (0, 0.80, 0.60), "street": (0, 1, 0)}


def lab(rgb):
    v = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    xyz = np.array(((0.4124, 0.3576, 0.1805), (0.2126, 0.7152, 0.0722), (0.0193, 0.1192, 0.9505))) @ v / np.array((0.9505, 1, 1.089))
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.array((116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])))


@functools.lru_cache(None)
def owners():
    import atlas
    every, out = fmt.load(), {}
    for n in sorted(atlas.used(), key=lambda n: (atlas.ownership(every[n]), n)): out.setdefault(bake.share_id(every[n]), every[n])
    return out


@functools.lru_cache(None)
def sizes_of(patch):
    """The patch as the atlas has it, and the colour it was made for"""
    o = owners()[patch]
    b = patterns.BUILDERS[o["pattern"]["generator"]]
    s = maps.shrink(maps.compose(o, bake.load(o), b.tiles_up, bake.OVERSAMPLE), b.rows, b.columns)
    return s, maps.pack(s, maps.tint_of(o["baseColor"]["linear"]))[0]


def shown(m, place, factor=1.0):
    """factor: on the colour as vertices have it, the square root"""
    if place != "wall" and not m["metallic"] and bake.share_id(m) in owners():
        # With its joints and its own shade. Of fronts only the wall itself counts, without doors and windows
        s, a = sizes_of(bake.share_id(m))
        color = (a[..., :3] * (a[..., 3:] * maps.tint_of(m["baseColor"]["linear"]) + 1 - a[..., 3:]) * factor) ** 2
        n0 = shade.norm(FACES[place])
        n = s["normal"][..., :1] * np.array((1, 0, 0)) + s["normal"][..., 1:2] * np.array((0, n0[2], -n0[1])) + s["normal"][..., 2:3] * n0
        return lab(shade.toned(shade.light(color, n, s["rough"], 0, np.ones(s["ao"].shape), s["ao"], np.broadcast_to(shade.norm((0, 0.72, 0.69)), n.shape), "day")).mean((0, 1)))
    c = np.array(m["baseColor"]["linear"]) * factor ** 2
    n, v = shade.norm(FACES[place]), shade.norm((0, 0.72, 0.69))
    light = shade.light(c[None], n[None], np.array([m["roughness"]]), m["metallic"], np.full(1, 0.85 if place == "wall" else 1.0), np.full(1, 0.92), v[None], "day")
    return lab(shade.toned(light)[0])


def apart(a, b): return abs(a[0] - b[0]) >= APART or np.linalg.norm(a - b) >= APART_IN_ALL


def rows(every):
    """culture, era, and the names of what roof, wall and street are made of then"""
    import glob, json, os
    uses = {}
    for path in sorted(glob.glob(os.path.join(fmt.ASSIGN, "*.json"))):
        for culture, eras in json.load(open(path, encoding="utf-8")).items():
            if culture.startswith("_"): continue
            for era, roles in eras.items():
                for role, w in roles.items():
                    w = w[0] if isinstance(w, list) else w
                    uses.setdefault(culture, {}).setdefault(role, {})[int(era)] = w["id"] if isinstance(w, dict) else w
    for culture in sorted(uses):
        for era in range(0, 8):
            def find(role):
                for who in (culture, "common"):
                    found = [(e, n) for e, n in uses.get(who, {}).get(role, {}).items() if e <= era]
                    if found:
                        name = max(found)[1]
                        low, high = every[name]["eras"]
                        return name if low <= era <= high else None
            names = {"roof": find("roof"), "wall": find("wall"), "street": find("street")}
            if names["roof"] and names["wall"]: yield culture, era, names


def street_factor(every, names):
    """How much darker, or else brighter, streets have to be for the roofs to stand out from them. Roofs and walls keep their colours."""
    roof = shown(every[names["roof"]], "roof")
    for step in range(0, 16):
        for f in (1 - 0.02 * step, 1 + 0.01 * step):
            street = shown(every[names["street"]], "street", f)
            if street[0] >= LEAST["street"] and apart(roof, street): return round(f, 3)
    return 1.0


def main():
    every = fmt.load()
    bad = 0
    print("%-14s %-3s %-26s %-26s %-26s  L* roof/wall/street" % ("culture", "era", "roof", "wall", "street"))
    for culture, era, names in rows(every):
        if sys.argv[1:] and culture not in sys.argv[1:]: continue
        f = street_factor(every, names) if names["street"] else 1.0
        seen = {k: shown(every[n], k, f if k == "street" else 1.0) for k, n in names.items() if n}
        wrong = ["%s too dark" % k for k, v in seen.items() if v[0] < LEAST[k] - 0.5]
        for a, b in (("roof", "wall"), ("roof", "street")):
            if b in seen and not apart(seen[a], seen[b]): wrong.append("%s like %s" % (a, b))
        bad += bool(wrong)
        print("%-14s %d   %-26s %-26s %-26s  %s  %s" % (culture, era, names["roof"], names["wall"], names["street"] or "-", "/".join("%2.0f" % seen[k][0] if k in seen else "--" for k in ("roof", "wall", "street")), ", ".join(wrong) or "ok, street x %.2f" % f))
    print("%d fail" % bad)
    return bad


if __name__ == "__main__": sys.exit(1 if main() else 0)
