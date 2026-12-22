# 3D building generator

Makes everything built on the 3D map: `android/assets/Models3D/Buildings.png` (materials) and `Buildings.bin` (models).

```bash
python3 -m venv venv && venv/bin/pip install numpy scipy pillow trimesh embreex
venv/bin/python tools/buildings3d/build.py            # all, about a minute; --models leaves the materials alone; -v lists triangles
venv/bin/python tools/buildings3d/preview.py android/assets/Models3D/Buildings.png out.png 'NorthEurope/*,wonder/Petra'
```

Output is the same every time. Everything is original: textures are computed, models are written by hand after the real buildings.

- `textures.py`: the materials. Horizontal strips that repeat sideways; alpha is gloss. Walls and roofs are pale, because each house tints them.
- `mesh.py`: solids with texture coordinates, and ambient occlusion by ray casting.
- `houses.py`: plans of dwellings (cottage, house, row, tenement, courtyard, villa), built in any `Style`.
- `roman.py`: public buildings and walls of the Mediterranean; harbour. `cultures.py`: styles, landmarks, temples and walls of the 13 others.
- `modern.py`: industry and later, for everybody. `wonders.py`: world wonders. `works.py`: improvements of the land.
- `build.py`: list of models and file writer. `preview.py`: ray-traced pictures without the game. Magenta means a face is inside out.

Names are `culture/what`, with `@N` for "from era N on" (`@0`: only in era 0). What a culture lacks is taken from `common/`, then `Mediterranean/`.
One unit is a hexagon's corner radius. Fronts face +z. Models reach 0.07 below the ground so that they fit on slopes.
Whatever is inside `if m.fine:` is left out of the version for far away.
