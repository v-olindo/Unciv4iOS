"""Builds everything: python build.py [--models] [-v]. --models leaves the atlas alone. Writes android/assets/Models3D/Buildings.png and Buildings.bin. See README.md."""
import functools
import os
import sys
import zlib
import numpy as np

import cultures
import houses
import materials
import citylife
import classical
import first
import from_blender
import square
import strong
import mesh
import modern
import national
import palaces
import roman
import textures
import town
import touches
import wonders
import works

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "android", "assets", "Models3D")
MODELS = {}


def add(name, make): MODELS[name] = make


for plan, make in houses.PLANS.items(): add("Mediterranean/" + plan, functools.partial(make, s=houses.ROMAN))
for name, make in roman.MODELS.items(): add(name, make)
for name, make in cultures.MODELS.items():
    if not name.endswith("/unused"): add(name, make)
for name, make in modern.MODELS.items(): add(name, make)
for name, make in wonders.MODELS.items(): add(name, make)
for name, make in palaces.MODELS.items(): add(name, make)
for name, make in national.MODELS.items(): add(name, make)
# Towns of the first era, instead of what the others have for it
FIRST = {**first.MODELS, **strong.MODELS, **square.MODELS, **town.MODELS, **(classical.MODELS if classical.SHIPPED else {})}
for name, make in FIRST.items(): add(name, make)
# What is built of something else in a later age without being shaped otherwise: the same model again, as materials are told apart by the age in its name
# From era 6 on most of a centre is the blocks of common/, which a house of the culture's own would take the place of: so only some of them.
DWELLINGS = ("cottage", "house", "row", "tenement", "courtyard", "villa")
DEFENCES = ("wall", "tower", "gate")
for culture, since, which in (("Mediterranean", 2, DWELLINGS + DEFENCES), ("Mediterranean", 6, ("row",)), ("NearEast", 2, DWELLINGS + DEFENCES + ("temple",)), ("NearEast", 6, ("row",)),
                              ("Egypt", 2, DWELLINGS + DEFENCES), ("Egypt", 7, ("house", "row"))):
    for what in which:
        name = f"{culture}/{what}@{since}"
        if name not in MODELS: add(name, MODELS[max((n for n in MODELS if n.partition("@")[0] == f"{culture}/{what}" and "@=" not in n and int(n.partition("@")[2] or 1) < since), key=lambda n: int(n.partition("@")[2] or 1))])
# Those of works.py and land.py go into a file of their own: build_works.py
for name, make in touches.MODELS.items(): add(name, make)
for name, make in citylife.MODELS.items():
    if name not in FIRST: add(name, make)


# Wonders modelled in Blender, as far as they have got at each quarter of the work
for name in from_blender.names():
    if "#" in name: add("wonder/" + name, None)


def TINTS_FOR_PREVIEW(name):
    """Wall and roof colours, much like in CityBuilder.kt"""
    if name in FIRST:
        walls = {"NearEast": (1.0, 0.90, 0.74), "Egypt": (1.0, 0.94, 0.82), "EastEurope": (0.94, 0.78, 0.60), "SubSaharan": (1.0, 0.84, 0.68)}
        return (walls.get(name.split("/")[0], (1.0, 0.94, 0.84)), (0.84, 0.71, 0.50))
    return {
        "NearEast": ((1.0, 0.88, 0.68),), "Egypt": ((1.0, 0.90, 0.74),), "NorthEurope": ((1.0, 0.95, 0.84), (0.74, 0.46, 0.36)), "EastEurope": ((0.86, 0.68, 0.48), (0.62, 0.52, 0.44)),
        "EastAsia": ((1.0, 0.96, 0.88), (0.52, 0.56, 0.62)), "SouthAsia": ((1.0, 0.86, 0.66), (0.88, 0.54, 0.36)), "Oceania": ((0.9, 0.78, 0.58), (0.92, 0.78, 0.54)),
        "Steppe": ((1.0, 0.97, 0.90), (0.98, 0.92, 0.80)), "SubSaharan": ((0.98, 0.74, 0.52), (0.90, 0.76, 0.52)), "America": ((0.92, 0.62, 0.50), (0.60, 0.54, 0.50)),
        "NorthAmerica": ((0.80, 0.64, 0.48), (0.74, 0.60, 0.46)), "Mesoamerica": ((1.04, 0.98, 0.88), (0.92, 0.78, 0.54)), "Andes": ((0.92, 0.86, 0.76), (0.88, 0.74, 0.50)),
    }.get(name.split("/")[0], ())


@functools.lru_cache(None)
def strip_heights():
    known = {"curtain": 64, "arcade": 48, "gothic": 48, "ashlar": 48, "rubble": 48, "rock": 48, "flutes": 16, "steel": 16, "metal": 16, "cloth": 16, "awning": 16, "pool": 16}
    for n in ("tiles", "glazed", "slates", "shingles", "thatch", "flat", "cobbles", "paving", "dirt", "road", "rails", "soil", "crops", "wheat", "garden"): known[n] = 48
    return {name: known.get(name, 32) for name, _ in textures.STRIPS}


@functools.lru_cache(None)
def modelled():
    """Those made in Blender, by studio/*.py: they take the place of the older ones of the same name"""
    import studio_meshes
    return studio_meshes.load()


def make(name, far=False, rays=96):
    if name.startswith("wonder/") and name[7:] in from_blender.names():
        a = from_blender.arrays(name[7:])
        materials.assign(name, a)
        return a
    if name in modelled():
        a = {k: v.copy() for k, v in modelled()[name][1 if far else 0].items()}
        if "light" not in a: a["light"] = materials.light_of(a)
        materials.assign(name, a)
        return a
    m = mesh.Model(strip_heights(), far, seed=zlib.crc32(name.encode()) & 0xFFFF)
    MODELS[name](m)
    assert m.tri, f"{name} has nothing to show {'from afar' if far else 'near by'}"
    a = m.arrays()
    if "/palace" in name and name not in FIRST and not name.startswith("touch/"): palaces.crown(a)
    a["ao"] = mesh.occlusion(a, rays)
    if not far and name in FIRST: a = mesh.follow_shade(a, rays)
    if name.startswith("life/part-"): a["ao"][:] = 0.95    # they move, so no side of them is always in the shade
    materials.assign(name, a)
    return a


def pack(arrays, places, atlas_height):
    """One level of detail as bytes, component by component because that packs better: see Prefabs.kt"""
    n = len(arrays["pos"])
    assert n < 32768
    out = [np.array([n, len(arrays["tri"])], ">u2").tobytes()]
    position = np.round(arrays["pos"] * 20000)
    assert np.abs(position).max() < 32767, "too large"
    out += [position[:, k].astype(">i2").tobytes() for k in range(3)]
    normal = arrays["nor"] / np.maximum(np.linalg.norm(arrays["nor"], axis=1), 1e-9)[:, None]
    out += [np.round(normal[:, k] * 127).astype("i1").tobytes() for k in range(3)]
    uv = arrays["uv"]
    # Whole repeats less: only the difference within a triangle matters
    u = uv[:, 0].copy()
    parent = np.arange(n)
    for t in arrays["tri"]:
        low = min(parent[t])
        for k in t: parent[parent == parent[k]] = low if parent[k] != low else low
    for g in np.unique(parent):
        members = parent == g
        u[members] -= np.floor(u[members].min())
    assert u.max() < 16, "texture repeats too often"
    top = np.array([places[s][0] for s in arrays["strip"]], float)
    high = np.array([places[s][1] for s in arrays["strip"]], float)
    # Half a texel away from the neighbouring strips
    v = (top + high - 0.75 - np.clip(uv[:, 1], 0, 1) * (high - 1.5)) / atlas_height
    assert v.max() < 1
    out += [np.round(u / 16 * 65535).astype(">u2").tobytes(), np.round(v * 32767).astype(">u2").tobytes()]
    out += [np.round(np.clip(arrays["col"][:, k], 0, 2) * 127.5).astype("u1").tobytes() for k in range(3)]
    out += [np.round(arrays["ao"] * 255).astype("u1").tobytes(), arrays["slot"].astype("u1").tobytes()]
    # The same once more for the textures of tools/materials3d
    top, high = arrays["place"][:, 0], arrays["place"][:, 1]
    v = (top + high - 0.75 - np.clip(uv[:, 1], 0, 1) * (high - 1.5)) / materials.HEIGHT
    out.append(np.round(v * 32767).astype(">u2").tobytes())
    out += [np.round(np.clip(arrays["col2"][:, k], 0, 2) * 127.5).astype("u1").tobytes() for k in range(3)]
    out += [arrays["slot2"].astype("u1").tobytes(), arrays["matter"].astype("u1").tobytes()]
    # Triangles as differences, which are small
    flat = arrays["tri"].reshape(-1)
    out.append(np.diff(flat, prepend=0).astype(">i2").tobytes())
    return b"".join(out)


def _one(name): return name, make(name), make(name, True, 48)


def main():
    import struct
    import time
    from concurrent.futures import ProcessPoolExecutor
    start = time.time()
    png, bin_ = os.path.join(ASSETS, "Buildings.png"), os.path.join(ASSETS, "Buildings.bin")
    if "--models" in sys.argv:
        top, places = 0, {}
        for name, _ in textures.STRIPS:
            places[name] = (top, strip_heights()[name])
            top += strip_heights()[name]
        height = 2048
    else:
        places, height, _ = textures.build(png)
        assert all(places[n][1] == h for n, h in strip_heights().items())
    with ProcessPoolExecutor(4) as pool: results = list(pool.map(_one, sorted(set(MODELS) | {n for n in modelled() if not n.startswith("works/")}), chunksize=4))
    body = [struct.pack(">HH", len(places), len(results))]
    def text(s): return struct.pack(">H", len(s.encode())) + s.encode()
    for name, (top, h) in places.items(): body.append(text(name) + struct.pack(">ff", (top + 0.75) / height, (top + h - 0.75) / height))
    near_total = far_total = 0
    for name, near, far in results:
        p = near["pos"]
        # Each model is packed by itself: a game needs only a few of them
        # Without corners from afar: the same as from near
        is_same = len(far["pos"]) == len(p) and np.array_equal(far["pos"], p) and np.array_equal(far["tri"], near["tri"])
        shapes = zlib.compress(pack(near, places, height) + (struct.pack(">HH", 0, 0) if is_same else pack(far, places, height)), 9)
        body.append(text(name) + struct.pack(">5fI", p[:, 0].min(), p[:, 0].max(), p[:, 2].min(), p[:, 2].max(), p[:, 1].max(), len(shapes)) + shapes)
        near_total += len(p)
        far_total += len(far["pos"])
        if "-v" in sys.argv: print(f"{name:32} {len(near['tri']):5} triangles near {len(far['tri']):5} far")
    data = b"BLD3" + b"".join(body)
    with open(bin_, "wb") as f: f.write(data)
    print(f"{len(results)} models, {near_total} vertices near, {far_total} far; {len(data) / 1024:.0f} KB models, {os.path.getsize(png) / 1024:.0f} KB atlas; {time.time() - start:.0f} s")


if __name__ == "__main__": main()
