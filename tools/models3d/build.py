#!/usr/bin/env python3
"""
Writes all generated unit models. Run from anywhere: python3 tools/models3d/build.py [detail level, default 1] [parts of names, comma separated]
0: plain. 1, 2: rounder and finer. 3: realistic, with true proportions and sculpted bodies.
Level 0 needs nothing but Python; the others use Blender's module, see README.md. Uses every processor.
"""
import os
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
LEVEL = int(sys.argv[1]) if len(sys.argv) > 1 else 1
if LEVEL == 3:
    os.environ['MODELS_STYLE'] = 'realistic'
    import real
    real.install()
import geometry
from units import UNITS

MAX_TRIANGLES = 3600  # for all figures of a unit together
OUTPUT = os.environ.get('MODELS_OUT') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'android', 'assets', 'Models3D', 'Units')



def write(job):
    name, level = job
    geometry.set_level(0)
    figure, slots = UNITS[name]()
    near = None
    if level:
        geometry.set_level(min(level, 2))
        near = UNITS[name]()[0]
        if not os.environ.get('NO_BAKE'):
            import bake
            if level == 3: bake.trim(near)
            bake.bake(near)
    path = os.path.join(OUTPUT, name + '.u3d')
    triangles, vertices = figure.write(path, slots, near)
    return name, triangles, triangles * len(slots), len(near.indices) // 3 if near else 0, os.path.getsize(path)


if __name__ == '__main__':
    level = LEVEL
    wanted = sys.argv[2].split(',') if len(sys.argv) > 2 else ['']
    os.makedirs(OUTPUT, exist_ok=True)
    total = count = 0
    with Pool() as pool:
        for name, triangles, all_figures, detailed, size in pool.imap(write, [(n, level) for n in UNITS if any(w in n for w in wanted)]):
            print(f'{name}: {triangles} triangles, {detailed} in detail, {size // 1024} KB')
            total += size
            count += 1
            if all_figures > MAX_TRIANGLES: sys.exit(f'{name} is over the budget of {MAX_TRIANGLES} triangles')
    print(f'{count} models, {total // 1024} KB')
