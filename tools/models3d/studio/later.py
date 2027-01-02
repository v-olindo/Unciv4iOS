"""
Units with versions for several peoples. Like unit.py, which does the work, with the version behind a dot:
  blender/bin/python studio/later.py pikeman.Europe 0|1|2|join|edited
A family file (pikeman.py) has version(name) → what unit.py expects of a module: MODEL, ALSO, COUNT, SLOTS, BONES, LARGER, build, pieces, held, rigged, actions.
"""
import os
import sys
import types
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib


def load(name):
    """Puts the version where unit.py looks for a module of that name"""
    family, people = name.split('.')
    module = types.ModuleType(name)
    module.__dict__.update(importlib.import_module(family).version(people))
    sys.modules[name] = module
    return module


def cleanly():
    """
    Pieces are baked one after the other into one atlas, and the margin that each bake adds around its islands goes over the edges of those that are there already: dark slits along
    seams. So nothing gets a margin until all is baked; then whatever no piece has written to takes the colour next to it.
    """
    import numpy as np
    import bpy
    import maps
    NOBODY = (1.0, 0.0, 1.0)
    pictures, pixels, bake = maps.pictures, maps.pixels, maps.bake
    free = {}
    def marked(size, name):
        out = pictures(size, name)
        out['colour'].generated_color = (*NOBODY, 1)
        return out
    def filled(image):
        a = pixels(image)
        if image.name.endswith('colour'): free['mask'] = (abs(a - np.array(NOBODY)) < 0.004).all(2) | (a < 0.006).all(2)  # black: a ray that met nothing
        empty = free['mask'].copy()
        a = a.copy()
        for _ in range(12):
            total, count = np.zeros_like(a), np.zeros(empty.shape)
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                near, its = np.roll(a, (dy, dx), (0, 1)), ~np.roll(empty, (dy, dx), (0, 1))
                total += near * its[:, :, None]
                count += its
            new = empty & (count > 0)
            a[new] = total[new] / count[new][:, None]
            empty &= ~new
        a[empty] = (0.2, 0.15, 0.1) if image.name.endswith('colour') else (0.5, 0.5, 1) if image.name.endswith('normal') else (1, 1, 1)
        return a
    def exact(*args, **how):
        real = bpy.ops.object.bake
        class Bare:
            def __getattr__(self, n): return (lambda **k: real(**{**k, 'margin': 0})) if n == 'bake' else getattr(bpy.ops.object, n)
        class Ops:
            object = Bare()
            def __getattr__(self, n): return getattr(bpy.ops, n)
        class Blender:
            ops = Ops()
            def __getattr__(self, n): return getattr(bpy, n)
        maps.bpy = Blender()
        try: bake(*args, **how)
        finally: maps.bpy = bpy
    maps.pictures, maps.pixels, maps.bake = marked, filled, exact


def main(name, what):
    load(name)
    cleanly()
    import unit, export
    # Kinds of matter.py that nobody needed before
    export.SORTS.update(silk=0, boots=2, varnish=2, blued=3, paint=5, enamel=5)
    plain = unit.open_file
    def open_file(name, armature, people, common):
        """With what takes the nation's colours, for film.py"""
        plain(name, armature, people, common)
        for k, d in enumerate(people):
            mesh = unit.bpy.data.meshes[f'{name} {k + 1}']
            mesh.attributes.new('team', 'FLOAT', 'FACE').data.foreach_set('value', d['near_team'][d['near_faces']].astype('f4'))
        unit.bpy.ops.wm.save_as_mainfile(filepath=f'{unit.BLENDS}/{name}.blend', compress=True)
    unit.open_file = open_file
    if what in ('join', 'edited'): unit.join(name, what == 'edited')
    else: unit.person(name, int(what))


if __name__ == '__main__': main(sys.argv[1], sys.argv[2])
