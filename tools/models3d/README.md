# 3D unit model generator

**Being replaced by [studio/](studio/README.md), where units are modelled in Blender. Nothing new is made here.** What the studio has made is skipped by `build.py` (`STUDIO`).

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
- `early.py`: what tells the ten most-seen early units apart, drawn large enough to be seen on a phone; who carries what in a group
- `classical.py` and so on: units of the later eras
- `later_life.py`: workers and settlers from the Industrial era on, staff officers from the Modern era on
- `commanders.py`: Great Generals of each era before that, by part of the world
- `later_people.py`: great people, clergy, admirals and work boats from the Renaissance or the Industrial era on
- `modern_dress.py`: what tells the great people of the Modern era apart by region: tarbush, headcloth, cotton cap, round cap, closed jackets
- `civil_cloth.py`: their coats, sleeves and trousers. Each garment has a cut and a seed, so no two have the same folds
- `share.py`: stores the models of a family as what sets them apart from one of them; `build.py` does it at the end. Lossless
- `units.py`: one short function per model, named like the file it produces: `Unit`, `Unit-Culture` or `Unit-Nation`
- `figure.py`: file writer
- `preview.py`: contact sheet of all models without starting the game: `preview.py out.ppm [parts of names, comma separated] [clip] [seconds]`
- `ModelSheetMaker` (among the tests, not one of them): draws every shipped model as the game reads it onto sheets by era, all outfits, in a minute and without the game. To be looked at after every full build: `SHEETS_OUT=/folder ./gradlew :tests:test --tests '*ModelSheetMaker*' --rerun`. The last ones are in `docs/ios-port/screenshots/3d/sheets/`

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
- 3: realistic. True proportions (`rigs.REALISTIC`) and sculpted bodies, clothes, animals and ships. The mesh for afar is a thinned version of the same figure (`lod.py`),
  so units look alike at every zoom.

How level 3 works:

- `sculpt.py`: volumes that melt into each other (distance fields), turned into meshes and thinned by Blender. `sculpt.KEEP` lowers the budget for tiny people.
- `outfits.py`: what the people of a group do not have in common. `pack.py`: the mesh coder.
- `real_tanks.py`, `real_navy.py`, `real_air.py`, `real_guns.py`: machines of the realistic style, each with a simple version of its own for afar where thinning would tear it
- `drill.py`: how riflemen and gun crews hold and serve their weapons; `real_cloth.py`: creased uniforms, boots, faces that differ
- `real.py`, `real_dress.py`, `real_medieval.py`, `real_powder.py` (coats, muskets), `real_modern.py` (uniforms, helmets, rifles), `real_ships.py`: sculpted versions of functions in `kit.py`, `armour.py`, `props.py`, `mounts.py` and `ships.py`, under the same names.
  `real.install()` puts them in place before `units.py` is imported. A piece without a sculpted version is drawn as in level 2, on the true proportions, so units can be converted piece by piece.
- Belts, wraps, cloaks, straps and loads are drawn last (`Figure.later`), because they lie on whatever else is worn: `real.outside(f)` tells how far out that is.
- `f.fine = True` marks what is too small for afar, such as single scales. Put a plain surface under it.
- `bake.trim` drops triangles that are never seen, `bake.bake` adds soft shadows.

Colours can carry a material (`Metal`, `Leather`, `Skin`, `Fur`; plain tuples are cloth or paint), which the shader lights differently. `texture.py` writes the pattern of the materials.
Flags are drawn with `f.flag(bone, hoist, fly, down)` (or `props.standard`, with a pole): from the top of the pole, the way to the end of the cloth and the way down. The game puts the owner's emblem on them and lets them wave.
Levels 1 to 3 bake soft shadows into the detailed mesh. They use Blender's module and numpy, which are build-time tools only; nothing of them ships:

    python3 -m venv blender && blender/bin/pip install bpy     # about 1 GB, Python 3.13
    blender/bin/python tools/models3d/build.py 3 Legion

`MODELS_OUT=folder` writes elsewhere, `NO_BAKE=1` skips shadows and trimming. What was studied for each model is in `REFERENCES.md`.
