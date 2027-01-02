"""Reads what studio/*.py has modelled in Blender. Needs no Blender itself."""
import glob
import os
import numpy as np

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "studio")


def load():
    """All there is, by name: {name: (near, far)}"""
    out = {}
    for path in sorted(glob.glob(os.path.join(HERE, "meshes", "*.npz"))):
        with np.load(path) as d:
            for key in d.files:
                name, level, what = key.split("|")
                out.setdefault(name, ({}, {}))[0 if level == "near" else 1][what] = d[key]
    for levels in out.values():
        for a in levels:
            a["strip"] = a.pop("strips")[a["strip"]]
            for k, steps in (("pos", 20000), ("nor", 127), ("uv", 4096), ("col", 127.5), ("light", 127.5), ("ao", 255)): a[k] = a[k] / steps
            a["tri"], a["slot"] = a["tri"].astype(np.int64), a["slot"].astype(int)
    return out
