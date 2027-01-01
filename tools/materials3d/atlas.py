"""Builds the two textures of the PBR buildings from the baked patches, and the table that says where each is.

    venv/bin/python tools/materials3d/atlas.py

Writes android/assets/Models3D/MaterialsA.ktx and MaterialsB.ktx (ASTC, all mipmaps made here) and Materials.txt, which
the game and tools/buildings3d/materials.py read. Strips of textures.py that no material replaces are in there too: their colours as they are, relief from their heights.
"""
import json
import os
import struct
import sys

import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "buildings3d")]
import bake  # noqa: E402
import format as fmt  # noqa: E402
import maps  # noqa: E402
import patterns  # noqa: E402

ASSETS = os.path.join(HERE, "..", "..", "android", "assets", "Models3D")
# Texels for each of those of the old atlas, which has 10.7 to the metre. 2 was tried and cannot be told from 1, see PBR-materials.md
DENSITY = int(os.environ.get("ATLAS_DENSITY", 1))
BLOCK = int(os.environ.get("ATLAS_BLOCK", 6))       # ASTC of so many pixels each way in 16 bytes
WIDTH, HEIGHT = 512 * DENSITY, int(os.environ.get("ATLAS_ROWS", 8192)) * DENSITY
LEVELS = HEIGHT.bit_length()        # down to a single pixel, or GL takes the texture for incomplete and shows black


def used():
    """Ids of the materials somebody is assigned to, in the order of their patches"""
    import glob
    out = []
    for path in sorted(glob.glob(os.path.join(fmt.ASSIGN, "*.json"))):
        for culture, eras in json.load(open(path, encoding="utf-8")).items():
            if culture.startswith("_"): continue
            for roles in eras.values():
                for wanted in roles.values():
                    for w in wanted if isinstance(wanted, list) else [wanted]: out.append(w["id"] if isinstance(w, dict) else w)
    return sorted(set(out))


def legacy(i):
    """A strip of the old atlas. Its shading is in its colours already, so its relief only adds to that"""
    import textures
    taken = {}
    finish = textures.Strip.finish
    def watched(s, *a, **k):
        taken["z"], taken["gloss"] = s.z.copy(), s.gloss.copy()
        return finish(s, *a, **k)
    textures.Strip.finish = watched
    image = textures.STRIPS[i][1]()
    textures.Strip.finish = finish
    h, w = image.shape[0] * DENSITY, image.shape[1] * DENSITY
    k = taken["z"].shape[1] // w
    z = ndimage.gaussian_filter(taken["z"], 0.4 * k, mode=("nearest", "wrap"))
    # Rows run downwards here, heights are in texels
    gy, gx = np.gradient(z)
    gx, gy = np.clip(gx * k * 0.10 / DENSITY, -0.3, 0.3), np.clip(gy * k * 0.10 / DENSITY, -0.3, 0.3)
    n = np.stack([-gx, gy, np.ones_like(gx)], 2)
    n /= np.linalg.norm(n, axis=2)[..., None]
    gloss = taken["gloss"]
    c = dict(color=np.repeat(np.repeat(image[..., :3].astype(float) ** 2, k * DENSITY, 0), k * DENSITY, 1), mask=np.ones(z.shape), normal=n, rough=0.90 - 0.75 * np.sqrt(np.clip(gloss, 0, 1)), ao=np.ones(z.shape))
    return levels(c, h, w, np.ones(3), 1.0, 0.0)


def levels(c, rows, columns, tint, scale, edges=0.5):
    """The strip at each size down to one row, top row first"""
    out = []
    while rows >= 1 and columns >= 1:
        a, b = maps.pack(maps.shrink(c, rows, columns, edges), tint, scale)
        out.append((a, b))
        if rows % 2: break
        rows, columns = rows // 2, columns // 2
    return out


def patch(name):
    m = fmt.load()[name]
    b = patterns.BUILDERS[m["pattern"]["generator"]]
    c = maps.compose(m, bake.load(m), b.tiles_up, bake.OVERSAMPLE)
    c = {k: v[::-1] for k, v in c.items()}
    n = WIDTH // (b.columns * DENSITY)
    out = levels(c, b.rows * DENSITY, b.columns * DENSITY, maps.tint_of(m["baseColor"]["linear"]), 1.0)
    return [(np.tile(a, (1, n, 1)), np.tile(q, (1, n, 1))) for a, q in out]


def encode(image):
    """ASTC. image: 0 to 1, RGBA"""
    from astc_encoder import ASTCConfig, ASTCContext, ASTCImage, ASTCProfile, ASTCSwizzle, ASTCType
    h, w = image.shape[:2]
    config = ASTCConfig(ASTCProfile.LDR, BLOCK, BLOCK, quality=60)
    data = (np.clip(image, 0, 1) * 255 + 0.5).astype(np.uint8)
    return ASTCContext(config).compress(ASTCImage(ASTCType.U8, w, h, 1, data.tobytes()), ASTCSwizzle.from_str("RGBA"))


def ktx(path, images):
    """KTX 1, as libGDX's KTXTextureData reads it"""
    COMPRESSED_RGBA_ASTC, RGBA = {4: 0x93B0, 5: 0x93B2, 6: 0x93B4, 8: 0x93B7}[BLOCK], 0x1908
    h, w = images[0].shape[:2]
    out = [b"\xabKTX 11\xbb\r\n\x1a\n", struct.pack("<13I", 0x04030201, 0, 1, 0, COMPRESSED_RGBA_ASTC, RGBA, w, h, 0, 0, 1, len(images), 0)]
    for image in images:
        data = encode(image)
        assert len(data) == ((image.shape[1] + BLOCK - 1) // BLOCK) * ((image.shape[0] + BLOCK - 1) // BLOCK) * 16
        out += [struct.pack("<I", len(data)), data]
    with open(path, "wb") as f: f.write(b"".join(out))


def matter(metallic, rough):
    """One byte for each corner of a mesh: 0 is a strip of the old atlas; up to 127 a factor on the roughness, in 64ths; 128 more for a metal"""
    return 128 * metallic + int(np.clip(round(rough * 64), 1, 127))


def ownership(m):
    """The lower, the better a patch can be baked with this material for all that share it. Where its colour is mixed with that of dirt or joints some of it stays
    in the map, and would tint the others: so grey ones first. And the others can be at most twice as rough: so the rough ones first."""
    c = m["baseColor"]["linear"]
    return (max(c) - min(c)) / max(c) - m["roughness"]


def write_table(every, names, owners, places):
    """What the game and tools/buildings3d need to know, as lines of words"""
    lines = ["# Written by tools/materials3d/atlas.py: where strips and materials are in MaterialsA.ktx and B (top, rows), and who uses what from which era on", "height %d" % HEIGHT]
    for n, p in places.items():
        if n.startswith("old/"): lines.append("strip %s %d %d" % (n[4:], p["top"], p["rows"]))
    for n in names:
        m, owner = every[n], every[owners[bake.share_id(every[n])]]
        p = places[bake.share_id(m)]
        t = maps.tint_of(m["baseColor"]["linear"])
        lines.append("material %s %d %d %.4f %.4f %.4f %d %d %d" % (n, p["top"], p["rows"], *t, matter(m["metallic"], m["roughness"] / owner["roughness"]), *m["eras"]))
        # Other colours of it, of which each house takes one: factors on its own
        others = m.get("variation", {}).get("palette", [])
        if others: lines.append("palette %s %s" % (n, " ".join("%.3f" % v for c in others for v in (np.array(c["linear"]) / m["baseColor"]["linear"]) ** 0.5)))
    places_of = set(names)
    import glob
    for path in sorted(glob.glob(os.path.join(fmt.ASSIGN, "*.json"))):
        for culture, eras in json.load(open(path, encoding="utf-8")).items():
            if culture.startswith("_"): continue
            for era, roles in eras.items():
                for role, wanted in roles.items():
                    for w in wanted if isinstance(wanted, list) else [wanted]: lines.append("use %s %s %s %s" % (culture, era, role, w["id"] if isinstance(w, dict) else w))
    # Streets once more, for each age, as bright as they have to be for roofs to stand out from them
    import legibility
    for culture, era, names in legibility.rows(every):
        if names["street"] in places_of: lines.append("use %s %d street %s %.3f" % (culture, era, names["street"], legibility.street_factor(every, names)))
    with open(os.path.join(ASSETS, "Materials.txt"), "w", encoding="utf-8") as f: f.write("\n".join(lines) + "\n")


def main():
    import textures
    from concurrent.futures import ProcessPoolExecutor
    every = fmt.load()
    names = used()
    owners = {}         # patch -> the material whose colours and weathering it was baked with
    for n in sorted(names, key=lambda n: (ownership(every[n]), n)): owners.setdefault(bake.share_id(every[n]), n)
    # What is missing, by processes of its own, as Blender needs much memory
    import subprocess
    subprocess.run([sys.executable, os.path.join(HERE, "bake.py"), *owners.values()], check=True, stdout=subprocess.DEVNULL)
    with ProcessPoolExecutor(4) as pool:
        old = list(pool.map(legacy, range(len(textures.STRIPS))))
        new = list(pool.map(patch, owners.values()))
    strips = [("old/" + textures.STRIPS[i][0], s) for i, s in enumerate(old)] + [(key, s) for key, s in zip(owners, new)]
    chain = [[np.zeros((max(1, HEIGHT >> l), max(1, WIDTH >> l), 4)) for l in range(LEVELS)] for _ in range(2)]
    top, places = 0, {}
    for name, pictures in strips:
        rows = pictures[0][0].shape[0]
        assert top % 16 == 0 and rows % 16 == 0 and top + rows <= HEIGHT, "The atlas is full: %s" % name
        for l, pair in enumerate(pictures):
            if top % (1 << l): break
            for k in range(2): chain[k][l][top >> l:(top >> l) + pair[k].shape[0]] = pair[k]
        places[name] = dict(top=top, rows=rows)
        top += rows
    for k in range(2):
        chain[k][0][top:] = chain[k][0][top - 1]
        # Where a strip is less than a row, neighbours run into each other
        for l in range(1, LEVELS):
            upper = chain[k][l - 1]
            if upper.shape[1] == 1: upper = np.repeat(upper, 2, 1)
            half = upper.reshape(upper.shape[0] // 2, 2, upper.shape[1] // 2, 2, 4).mean((1, 3))
            if l <= 4: chain[k][l][top >> l:] = half[top >> l:]
            else: chain[k][l] = half
    ktx(os.path.join(ASSETS, "MaterialsA.ktx"), chain[0])
    ktx(os.path.join(ASSETS, "MaterialsB.ktx"), chain[1])
    write_table(every, names, owners, places)
    from PIL import Image
    for k in range(2): Image.fromarray((chain[k][0] * 255).astype(np.uint8), "RGBA").save(os.path.join(bake.CACHE, "atlas%s.png" % "AB"[k]))
    print("%d strips of old, %d patches for %d materials, %d of %d rows; %d KB each" % (len(old), len(new), len(names), top, HEIGHT, os.path.getsize(os.path.join(ASSETS, "MaterialsA.ktx")) / 1024))


if __name__ == "__main__": main()
