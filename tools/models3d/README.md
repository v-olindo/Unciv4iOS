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

Each model can hold two meshes: the plain one for afar and for Economy quality, and a detailed one for close up. Both come from the same description.
`build.py [level] [parts of names]`:

- 0: the plain mesh only. Needs nothing but Python.
- 1, 2: adds a mesh of the same shapes, rounder and finer, with faces, hands, folds and bevels (`geometry.LEVEL`).
- 3: realistic. True proportions (`rigs.REALISTIC`), and a mesh of bodies, clothes, horses and elephants sculpted as volumes that melt into each other
  (`sculpt.py`, `real.py`). Triangles that are never seen are dropped (`bake.trim`). `real.install()` puts its parts in the place of those of the same name in `kit.py`,
  `armour.py`, `props.py` and `mounts.py`; kit without a sculpted version yet is drawn as in level 2.

Colours can carry a material (`Metal`, `Leather`, `Skin`, `Fur`; plain tuples are cloth or paint), which the shader lights differently. `texture.py` writes the pattern of the materials.
Levels 1 to 3 bake soft shadows into the detailed mesh. They use Blender's module and numpy, which are build-time tools only; nothing of them ships:

    python3 -m venv blender && blender/bin/pip install bpy     # about 1 GB, Python 3.13
    blender/bin/python tools/models3d/build.py 3 Legion

`MODELS_OUT=folder` writes elsewhere, `NO_BAKE=1` skips shadows and trimming. What was studied for each model is in `REFERENCES.md`.
