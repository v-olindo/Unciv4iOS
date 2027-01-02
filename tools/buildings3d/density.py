"""Is a picture stretched anywhere? Measures, for every face of every model seen from nearby, how many pixels of its texture lie on a metre, along and across.

    venv/bin/python tools/buildings3d/density.py [-v] [part of a name]

The atlas has 10.7 pixels to the metre. Less than COARSE in one direction looks like a smear beside the rest; more than UNEVEN times as many in one direction as in the other
turns grains into streaks. Plain coats (plaster, metal, cloth) have nothing in them that could be seen to be stretched and are listed apart. -v: the worst models.
"""
import collections
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402
import build_works  # noqa: E402,F401  (adds the models of improvements)
import materials  # noqa: E402

COARSE, UNEVEN = 6.0, 3.5
METRE = 0.0185
PLAIN = {"plaster", "metal", "cloth", "awning", "flat", "pool", "glass", "marble", "sheet", "steel", "concrete"}


def measure(name):
    """{(strip, material or -): [area, area too coarse, area uneven, sum of area times density]}"""
    a = build.make(name)
    names = {tuple(v[0]): k for k, v in materials.table()[1].items()}
    p, t = a["pos"] / METRE, a["tri"]
    uv = np.column_stack([a["uv"][:, 0] * 512, np.clip(a["uv"][:, 1], 0, 1) * (a["place"][:, 1] - 1.5)])
    e1, e2, w1, w2 = p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]], uv[t[:, 1]] - uv[t[:, 0]], uv[t[:, 2]] - uv[t[:, 0]]
    n = np.cross(e1, e2); area = np.linalg.norm(n, axis=1) / 2
    keep = area > 1e-4
    x = e1 / np.maximum(np.linalg.norm(e1, axis=1), 1e-9)[:, None]; y = np.cross(n / np.maximum(area * 2, 1e-9)[:, None], x)
    E = np.stack([np.stack([(e1 * x).sum(1), (e2 * x).sum(1)], 1), np.stack([(e1 * y).sum(1), (e2 * y).sum(1)], 1)], 1)
    U = np.stack([np.stack([w1[:, 0], w2[:, 0]], 1), np.stack([w1[:, 1], w2[:, 1]], 1)], 1)
    out = collections.defaultdict(lambda: np.zeros(4))
    upright = p[t][:, :, 1].max(1) > 0.05            # not what is in the ground
    for i in np.flatnonzero(keep & upright):
        s = np.linalg.svd(U[i] @ np.linalg.inv(E[i]), compute_uv=False)
        v = t[i, 0]
        mat = names.get(tuple(int(q) for q in a["place"][v]), "-") if a["matter"][v] not in (0,) else "-"
        out[a["strip"][v], mat.split("-")[0] if mat != "-" else "-"] += area[i] * np.array((1, s[1] < COARSE, s[0] > UNEVEN * max(s[1], 1e-6) and s[1] < 10, s[1]))
    return name, {k: v for k, v in out.items()}


def main():
    wanted = [a for a in sys.argv[1:] if a != "-v"]
    names = [n for n in sorted(set(build.MODELS) | set(build.modelled())) if all(w in n for w in wanted)]
    with ProcessPoolExecutor(4) as pool: found = dict(pool.map(measure, names, chunksize=4))
    for title, of in (("modelled in Blender", lambda n: n in build.modelled()), ("generated", lambda n: n not in build.modelled())):
        total, worst = collections.defaultdict(lambda: np.zeros(4)), collections.defaultdict(list)
        for n, rows in found.items():
            if of(n):
                for (strip, _), v in rows.items(): total[strip] += v; worst[strip].append((v[1] + v[2], n))
        print(f"\n{title}: picture, square metres, share too coarse, share uneven, pixels to the metre on average")
        for strip, v in sorted(total.items(), key=lambda k: (k[0] in PLAIN, -(k[1][1] + k[1][2]))):
            print(f"  {strip:16}{'plain' if strip in PLAIN else '':7}{v[0]:9.0f} {100 * v[1] / v[0]:5.0f}% {100 * v[2] / v[0]:5.0f}% {v[3] / v[0]:6.1f}", *(f"  {n} {a:.0f} m2" for a, n in sorted(worst[strip], reverse=True)[:4] if "-v" in sys.argv and a > 0.5))


if __name__ == "__main__": main()
