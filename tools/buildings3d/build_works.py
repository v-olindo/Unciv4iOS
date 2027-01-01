"""Writes the improvements of the land to Models3D/Works.bin: python build_works.py [-v]. The materials come from build.py, which has to run first after a change to them."""
import os
import struct
import sys
import time
import zlib
from concurrent.futures import ProcessPoolExecutor

import build
import land          # noqa: F401: adds its models to those of works.py
import life          # noqa: F401: likewise
import ruins         # noqa: F401: likewise
import textures
import trades        # noqa: F401: likewise
import late          # noqa: F401: replaces some of them
import ships         # noqa: F401
import early         # noqa: F401: replaces some of them
import classical
import country
import works

works.MODELS.update(country.MODELS)
if classical.SHIPPED: works.MODELS.update(classical.WORKS)
build.MODELS.update(works.MODELS)
build.FIRST.update(country.MODELS)
if classical.SHIPPED: build.FIRST.update(classical.WORKS)


def _one(name):
    name, near, far = build._one(name)
    if name.startswith("works/part-"):      # they turn, so no side of them is always in the shade
        for a in (near, far): a["ao"][:] = 0.95
    return name, near, far


def main():
    start = time.time()
    places, top, heights = {}, 0, build.strip_heights()
    for name, _ in textures.STRIPS:
        places[name] = (top, heights[name])
        top += heights[name]
    height = 2048
    names = sorted(set(works.MODELS) | {n for n in build.modelled() if n.startswith("works/")})
    with ProcessPoolExecutor(4) as pool: results = list(pool.map(_one, names, chunksize=2))
    def text(s): return struct.pack(">H", len(s.encode())) + s.encode()
    body = [struct.pack(">HH", len(places), len(results))]
    for name, (y, h) in places.items(): body.append(text(name) + struct.pack(">ff", (y + 0.75) / height, (y + h - 0.75) / height))
    for name, near, far in results:
        p = near["pos"]
        shapes = zlib.compress(build.pack(near, places, height) + build.pack(far, places, height), 9)
        body.append(text(name) + struct.pack(">5fI", p[:, 0].min(), p[:, 0].max(), p[:, 2].min(), p[:, 2].max(), p[:, 1].max(), len(shapes)) + shapes)
        if "-v" in sys.argv: print(f"{name:32} {len(near['tri']):5} triangles near {len(far['tri']):5} far")
    data = b"BLD2" + b"".join(body)
    with open(os.path.join(build.ASSETS, "Works.bin"), "wb") as f: f.write(data)
    print(f"{len(results)} models of improvements, {len(data) / 1024:.0f} KB; {time.time() - start:.0f} s")


if __name__ == "__main__": main()
