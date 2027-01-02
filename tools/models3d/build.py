#!/usr/bin/env python3
"""
Writes all generated unit models. Run from anywhere: python3 tools/models3d/build.py [detail level, default 1] [parts of names, or =whole names, comma separated]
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
import outfits
import share
from figure import OUTFITS, together
from units import UNITS

# Modelled in Blender, see studio/README.md
STUDIO = {f'{unit}{of}' for unit, peoples in {
    'Settler': ('-NorthEurope', '-Mediterranean', '-EastEurope'), 'Worker': ('-NorthEurope', '-Mediterranean', '-EastEurope'),
    'Warrior': ('-NorthEurope', '-Mediterranean', '-EastEurope'), 'Archer': ('-NorthEurope', '-Mediterranean', '-EastEurope'), 'Scout': ('-NorthEurope', '-Mediterranean', '-EastEurope'), 'Spearman': ('-Mediterranean',), 'Swordsman': ('-Mediterranean',), 'Horseman': ('-Mediterranean',), 'Trireme': (),
    # Machines, see studio/works.py
    'Catapult': (), 'Trebuchet': (), 'Cannon': ('-France', '-England'), 'Artillery': ('-France', '-America', '-Germany', '-England', '-Russia', '-EastAsia', '-NearEast', '-SouthAsia'),
    'Tank': ('-America', '-Russia', '-England'), 'Panzer': (),
    'Ballista': (), 'Battering Ram': (), "Hwach'a": (), 'Gatling Gun': (), 'Machine Gun': ('-Germany',), 'Landship': (), 'Anti-Tank Gun': ('-America', '-England'), 'Anti-Aircraft Gun': (),
}.items() for of in ('', *peoples)}
for made in STUDIO: UNITS.pop(made, None)  # [Artillery of Asia and the Near East] was the gun of Krupp that is the one for everybody now: there are no files of it

FLAG_TRIANGLES = 68  # of one flag from afar, both sides, and its staff, see Figure._flag_rows
MAX_TRIANGLES = 4500  # for all figures of a unit together, in what they wear
MAX_STORED = 7200  # the same with the outfits they do not wear. Only units whose people have little in common come near it
OUTPUT = os.environ.get('MODELS_OUT') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'android', 'assets', 'Models3D', 'Units')



def outfit(name, k):
    outfits.CURRENT = k
    try: return UNITS[name]()[0].finish()
    finally: outfits.CURRENT = 0


def shown(f):
    """Triangles that are there in each of the outfits"""
    masks = [f.vertices[i][15] for i in f.indices[::3]]
    return [sum(mask >> k & 1 for mask in masks) for k in range(OUTFITS)]


def write(job):
    try: return written(job)
    except Exception as error: raise RuntimeError(job[0]) from error  # says which of the many


def written(job):
    name, level = job
    geometry.set_wear(name)
    geometry.set_level(0)
    figure, slots = UNITS[name]()
    figure.finish()
    count = OUTFITS if level == 3 and len(slots) > 1 else 1
    near = None
    if level:
        geometry.set_level(min(level, 2))
        near = together([outfit(name, k) for k in range(count)])
        far = getattr(near, 'far', None) if level == 3 else None
        if not os.environ.get('NO_BAKE'):
            import bake
            coarse = far() if far else near.without_fine() if level == 3 and any(v[16] for v in near.vertices) else None
            for f in (near, coarse):
                if not f: continue
                if level == 3: bake.trim(f)
                bake.bake(f)
    if level == 3:
        import lod
        plain = coarse or near
        most = (MAX_TRIANGLES if far else min(MAX_TRIANGLES // len(slots), 3000)) - len(plain.flags) * FLAG_TRIANGLES
        # How much of it one of them shows: with little in common, each would be left with next to nothing
        share = max(shown(plain)) / max(1, len(plain.indices) // 3)
        if share > 0.76 or far: figure = lod.thinned(plain, most)
        else:
            aim = min(round(most / share), MAX_STORED // len(slots))
            figure = lod.thinned(plain, aim)
            while max(shown(figure)) > most:
                aim = round(aim * 0.95)
                figure = lod.thinned(plain, aim)
    path = os.path.join(OUTPUT, name + '.u3d')
    triangles, vertices = figure.write(path, slots, near)
    return name, triangles, (max(shown(figure)) if count > 1 else triangles) * len(slots), len(near.indices) // 3 if near else 0, os.path.getsize(path)


if __name__ == '__main__':
    level = LEVEL
    wanted = sys.argv[2].split(',') if len(sys.argv) > 2 else ['']
    os.makedirs(OUTPUT, exist_ok=True)
    total = count = 0
    built = []
    share.stand_alone(OUTPUT, [n for n in UNITS if any(w[1:] == n if w.startswith('=') else w in n for w in wanted)])
    with Pool() as pool:
        for name, triangles, all_figures, detailed, size in pool.imap(write, [(n, level) for n in UNITS if any(w[1:] == n if w.startswith('=') else w in n for w in wanted)]):
            print(f'{name}: {triangles} triangles, {detailed} in detail, {size // 1024} KB')
            built.append(name)
            total += size
            count += 1
            if all_figures > MAX_TRIANGLES: sys.exit(f'{name} is over the budget of {MAX_TRIANGLES} triangles')
    print(f'{count} models, {total // 1024} KB')
    share.share(OUTPUT, built)
