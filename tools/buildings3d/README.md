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

## How true the wonders are

No photographs were used. These ten had their proportions compared with published dimensions (December 2026, secondary sources found by web search, which differ by a few per cent among themselves):

| Wonder | Dimensions used | In the model |
|---|---|---|
| The Pyramids | bases 230, 215 and about 105 m; heights 147, 143.5 and 65 m | to scale, Khafre's steeper |
| Stonehenge | circle of 30 stones, 30 m wide, 4.1 m high, trilithons 6 to 7.3 m | a fifth to a quarter higher |
| The Great Lighthouse | tiers of about 56, 27 and 7 m, square, octagonal, round | to scale; its looks are a reconstruction |
| Colossus | 33 m on a base of 15 m | base a little lower; the pose is a guess, nobody knows it |
| Temple of Artemis | 55 by 110 m, columns 18 m | columns a third higher |
| Mausoleum of Halicarnassus | base 38 by 32 m, 45 m high, 36 columns, 24 steps | to scale if the base includes the steps; its looks are a reconstruction |
| The Oracle (Delphi) | temple 60 by 24 m, 6 by 15 columns of 11 m | columns a quarter higher |
| Petra (Treasury) | 25 m wide, 39 m high, six columns below | nearly to scale |
| Hagia Sophia | 82 by 73 m, dome 31 m wide and 56 m high, minarets 60 m | dome wider, minarets slightly higher |
| Chichen Itza | base 55 m, 24 m high, temple 6 m, nine terraces, four stairs | to scale |

Notre Dame (128 by 48 m, towers 69 m, spire 96 m) was compared too: it is about a quarter wider than life. The other 27 come from general knowledge and are unchecked. Nothing certain is known about the Hanging Gardens and the Great Library.
