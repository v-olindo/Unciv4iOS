# 3D unit model generator

`python3 tools/models3d/build.py` writes `android/assets/Models3D/Units/*.u3d`. Standard library only; output is deterministic.

- `geometry.py`: vectors, matrices and the solids models are made of
- `rigs.py`: skeletons and their animation clips, shared by all units of a kind
- `kit.py`: bodies, clothes, simple weapons and shields
- `armour.py`: armour, helmets, shields and weapons of particular armies
- `mounts.py`: horses, chariots, elephant, battering ram, and the people on them
- `props.py`: what great people and clergy carry
- `ships.py`: hulls, sails, oars, steel warships and crews
- `guns.py`: firearms, uniforms, helmets, field guns, muzzle flashes
- `vehicles.py`, `planes.py`: tanks and other tracked vehicles; aircraft and missiles
- `cultures.py`: everyday dress, tools and arms of each culture
- `classical.py` and so on: units of the later eras
- `units.py`: one short function per model, named like the file it produces: `Unit`, `Unit-Culture` or `Unit-Nation`
- `figure.py`: file writer
- `preview.py`: contact sheet of all models without starting the game: `preview.py out.ppm [parts of names, comma separated] [clip] [seconds]`

Early units are a **role** (settler, worker, scout, warrior, archer, spearman) over a **culture's dress**. Adding a culture to `CULTURES` dresses all of them.
Soldiers with their own look (`warrior_egypt`) are written out in full.

Authored in metres, facing +z. Kit held in the hands is placed where it should be **in the idle pose**; `Figure.hold` works back to the rest pose.
Everything here is original work. Take real equipment as reference, never another game's models.

Rules for the output (one mesh, vertex colours, team colour in alpha, bone and triangle budgets) are in `docs/ios-port/3D-architecture.md`.

## Detail

Each model can hold two meshes: the plain one for afar and for Economy quality, and a detailed one for close up. Both come from the same description:
`geometry.LEVEL` makes solids rounder, bevels edges, lays cloth in folds, and gives people faces, hands and muscles. Colours can carry a material
(`Metal`, `Leather`, `Skin`, `Fur`; plain tuples are cloth or paint), which the shader lights differently. `texture.py` writes the pattern of the materials.

`build.py [level] [parts of names]`: level 0 is the plain mesh only and needs nothing but Python. Levels 1 (medium) and 2 (fine) add the detailed mesh and bake
soft shadows into it with Blender's ray caster. Blender is a build-time tool only; nothing of it ships:

    python3 -m venv blender && blender/bin/pip install bpy     # about 1 GB, Python 3.13
    blender/bin/python tools/models3d/build.py 1
