# 3D building generator

Makes everything built on the 3D map: `android/assets/Models3D/Buildings.png` (materials) and `Buildings.bin` (models).

```bash
python3 -m venv venv && venv/bin/pip install numpy scipy pillow trimesh embreex
venv/bin/python tools/buildings3d/build.py            # all, about a minute; --models leaves the materials alone; -v lists triangles
venv/bin/python tools/buildings3d/build_works.py      # improvements of the land, 8 seconds; also after a change to textures.py
venv/bin/python tools/buildings3d/preview.py android/assets/Models3D/Buildings.png out.png 'NorthEurope/*,wonder/Petra'
```

Output is the same every time. Everything is original: textures are computed, models are written by hand after the real buildings.

- `textures.py`: the materials. Horizontal strips that repeat sideways; alpha is gloss. Walls and roofs are pale, because each house tints them.
- `materials.py`: which physical material each face gets, see `docs/ios-port/PBR-materials.md`. After `tools/materials3d/atlas.py` both `build.py --models` and `build_works.py` have to run.
- `mesh.py`: solids with texture coordinates, and ambient occlusion by ray casting.
- `houses.py`: plans of dwellings (cottage, house, row, tenement, courtyard, villa), built in any `Style`.
- `roman.py`: public buildings and walls of the Mediterranean; harbour. `cultures.py`: styles, landmarks, temples and walls of the 13 others.
- `modern.py`: industry and later, for everybody. `wonders.py`: world wonders. `palaces.py`: seats of government by culture. `national.py`: national wonders. `citylife.py`: what goes on in cities: scaffolding, cranes, banners, people, rubble. `land.py`, `trades.py`, `late.py`, `early.py`, `ships.py`, `ruins.py`, `life.py`: improvements of the land by era and culture, camps and ruins, with helpers and older models in `works.py`; `build_works.py` writes them to `Works.bin`. See `docs/ios-port/3D-improvements.md`.
- The first era: `forms.py` (thatch that sags and lifts over doors, mud walls with soft corners, log walls, bark vaults, jars, ladders, fences), `first.py` (houses of 14 cultures), `strong.py` (walls and palaces), `country.py` (the land, in `Works.bin`), `square.py` (what stands in a town, building sites), `town.py` (registered last: what sets the cultures apart, stages of palaces, yards). What each is modelled after: `docs/ios-port/Buildings.md`. The Classical era: `classical.py`, where a `Kit` holds how a culture builds and everything ordinary is made from it; a later era can begin with other kits. New models for later eras should be made of these forms. Near by, `mesh.follow_shade` splits large faces where the light changes across them.
- `build.py`: list of models and file writer. `preview.py`: ray-traced pictures without the game. Magenta means a face is inside out.

Names are `culture/what`, with `@N` for "from era N on" (`@0`: only in era 0, `@=1`: only in era 1). What a culture lacks is taken from `common/`, then `Mediterranean/`.
One unit is a hexagon's corner radius. Fronts face +z. Models reach 0.07 below the ground so that they fit on slopes.
The part of a wall that goes into the ground is a face of its own near by (`Model.storey`), so that doors end at the ground and not below it.
Houses named `@0` have thatch, which the game colours as straw and not as tiles (`CityBuilder.put`).
Whatever is inside `if m.fine:` is left out of the version for far away.


## Modelled in Blender: `studio/`

New buildings are modelled in Blender, not written as vertices. What is there replaces the older model of the same name.

```bash
python3.13 -m venv bl && bl/bin/pip install bpy numpy scipy pillow trimesh embreex     # bpy 5.3.1, 430 MB
cd tools/buildings3d/studio && ../../../bl/bin/python celtic.py                       # builds, bakes, writes meshes/celtic.npz and celtic.blend: two minutes
bl/bin/python celtic.py -p folder -o palace,gate                                      # pictures of some: high-poly, game model, its wires, from afar
python build.py --models && python build_works.py                                     # as before, needs no Blender
```

| File | |
|---|---|
| `craft.py` | operations of a modeller: bevel, boolean, solidify, lathe, crooked poles, displacement, painting of corners, single stalks. `L(high, near, far)` picks by level |
| `timber.py` | parts: thatch in courses, daub, doorways, palisades, stores, hurdles, racks, people, banners |
| `celtic.py`, one for each family | the buildings. A function builds its scene at three levels: HIGH to bake from and to look at, NEAR and FAR for the game |
| `yards.py` | what stands between the houses in all cultures: yards with their animals, well, stalls, garden, shrine |
| `storeys.py`, `masonry.py` | walls in one piece with their openings recessed, tiled, swept and hipped roofs, arcades, galleries, porches, shops, flat roofs with what lies on them, trees, columns; `with Plain():` the same with less carving, for farms and forts |
| `plots.py`, `harbour.py` | rows of crops and fruit trees; ships, lighthouses, stores |
| `plazas.py` | parks, ponds, columns, landmarks and monuments, for every era |
| `slots.py` | Principled materials by name, each bound to a strip, a colour and a slot of the game, which `tools/materials3d` can go on replacing |
| `export.py` | on top of `tools/blender3d/export.py`, which all sessions share: unwraps, cuts at the edges of strips, splits edges where light changes, and has shade and wear baked from the high-poly (`tools/blender3d/highpoly.py`) |
| `look.py`, `family.py` | pictures, of what is baked as well; what every family does when it is run |
| `*.blend` | all models of a family with their parts, to open in Blender. Not in the app |

Single stalks of thatch are for pictures only: baked from, they made roofs nearly black.

**One piece of wood, one grain.** A trunk, beam or board that is modelled by itself must not get the strip `planks`, which has the joints between boards in it. `export.py` (`grained`) sees to it: such a part goes to the strip
`timber`, along its longest way, and `materials.py` gives that the patch `wood-laid`. For a wall of boards that lie, set `thing["turned"] = 1`. Straw has a patch of its own as well: `timber.bands`.

`python density.py` measures in all models whether a picture is stretched.

## How true the wonders are

No photographs were used. 31 of the 40 had their proportions compared with published dimensions (December 2026, secondary sources found by web search, which differ by a few per cent among themselves). Where a model is off by more than about 15%, it says so:

| Wonder | Dimensions used | In the model |
|---|---|---|
| The Pyramids | bases 230, 215 and about 105 m; heights 147, 143.5 and 65 m | |
| Stonehenge | circle of 30 stones, 30 m wide, 4.1 m high, trilithons 6 to 7.3 m | a fifth to a quarter higher |
| The Great Lighthouse | tiers of about 56, 27 and 7 m, square, octagonal, round | looks are a reconstruction |
| Colossus | 33 m on a base of 15 m | base lower; nobody knows the pose |
| Statue of Zeus | temple 64 by 28 m, columns 10.5 m, statue about 12 m | columns a third higher, statue half as large again |
| Temple of Artemis | 55 by 110 m, columns 18 m | columns a third higher |
| Mausoleum of Halicarnassus | base 38 by 32 m, 45 m high, 36 columns, 24 steps | fits if the base includes the steps |
| The Oracle (Delphi) | temple 60 by 24 m, 6 by 15 columns of 11 m | columns a quarter higher |
| Petra (Treasury) | 25 m wide, 39 m high, six columns below | |
| Hagia Sophia | 82 by 73 m, dome 31 m wide and 56 m high, minarets 60 m | dome wider, minarets a little higher |
| Great Mosque of Djenne | hall 50 by 26 m, towers 16 m | towers nearly half as high again |
| Chichen Itza | base 55 m, 24 m high, temple 6 m, nine terraces, four stairs | |
| Angkor Wat | outer gallery 215 by 187 m, middle tower 65 m | square, towers two thirds higher |
| Notre Dame | 128 by 48 m, towers 69 m, spire 96 m | |
| Sistine Chapel | inside 40.2 by 13.4 by 20.7 m | outside estimated |
| Forbidden Palace | main hall 64 by 37 m, 27 m high, on terraces of 8 m | terraces higher; the rest is composed freely |
| Leaning Tower of Pisa | 56 to 58 m, 15.5 m wide, leaning 4 degrees, eight storeys | |
| Himeji Castle | keep 31.5 m on a stone base of 14.9 m | |
| Taj Mahal | plinth 95.5 m, building 57 m, 73 m high, minarets 41 m | dome wider, minarets a little higher |
| Porcelain Tower | 79 m, nine storeys, base 30 m | |
| The Louvre | pyramid 35 m wide, 21.6 m high | pyramid twice as large within its court |
| Big Ben | clock tower 96 m high, 12 m wide, Victoria Tower 98.5 m | Victoria Tower lower |
| Brandenburg Gate | 62.5 by 11 m, 20 m high, 26 with the chariot, 12 columns | about a quarter higher |
| Eiffel Tower | feet 125 m apart, floors at 57 and 115 m, 330 m high | |
| Statue of Liberty | 46 m on a base of 47 m | base a little lower |
| Cristo Redentor | 30 m on a base of 8 m, arms 28 m | |
| Pentagon | sides of 281 m, 23.5 m high, court of 2.1 ha | a third higher |
| Sydney Opera House | 183 by 120 m, 67 m high | |
| CN Tower | 553 m, pods at 346 and 447 m | |
| United Nations | 87 by 22 by 154 m | |
| Hubble Space Telescope | shuttle 56 m on end, tank 46.9 by 8.4 m, boosters 45.5 by 3.7 m, orbiter 37.2 m, wings 23.8 m; telescope 13.2 by 4.2 m, wings 12 by 2.5 m | the launch pad, freely arranged, with a copy of the telescope at nearly twice the shuttle's scale |

Composed freely, not to be measured: Great Firewall (it has no building; a wall of server cabinets before an exchange), Terracotta Army, Great Wall, Machu Picchu, Alhambra, Kremlin, Neuschwanstein. Nothing certain is known about the Hanging Gardens and the Great Library.

## Palaces and national wonders

Capitals have `culture/palace@N`; their roofs have the slot `ROYAL`, given by `palaces.crown` whatever the model painted them with, and are coloured in the game. Where a culture lacks one, its `centre` is a seat of power already and is used under that name (throne hall of East Asia, the khan's ger, the council's longhouse, the mead hall of northern and eastern Europe before the Middle Ages). Counterparts, with dimensions from Wikipedia through web search where given:

| Palace | After |
|---|---|
| Mediterranean, `@3` | Domitian's palace on the Palatine (freely); Palazzo Vecchio in Florence |
| NearEast, `@2` | Apadana of Persepolis (columns of 19 to 24 m; the model has fewer); Ali Qapu in Isfahan (48 m, six floors, porch of 18 columns, 18 in the model) |
| Egypt, `@4` | a royal house of the New Kingdom with its window of appearance (freely); Abdeen Palace in Cairo (freely) |
| NorthEurope `@2`, `@4` | Hampton Court (freely); Buckingham Palace (front 108 m, 24 m high) |
| EastEurope `@2`, `@4` | wooden palace of Kolomenskoye (freely); Grand Kremlin Palace (freely) |
| SouthAsia | City Palace of Udaipur (front 244 m by 30 m, much shortened) |
| SubSaharan | Gidan Rumfa in Kano (freely) |
| America `@0`, `@4` | Governor's Palace of Williamsburg (freely); the Capitol |
| Mesoamerica | palace of Palenque (97 by 73 m, tower of four storeys) |
| Andes, Oceania | court of an Inca ruler, house of a high chief (both freely); Oceania `@4`: Iolani Palace (43 by 30 m, six towers) |

| National wonder | After |
|---|---|
| Circus Maximus | the one in Rome (621 by 118 m), shortened to less than half its length |
| National College | Stoa of Attalos and the Academy in Athens (freely) |
| National Epic | Monument of Lysicrates in Athens |
| Heroic Epic | Trophy of Trajan at Adamclisi (40 m wide; its height is estimated) |
| Grand Temple | the culture's own great temple, church or mosque (its `centre`); else the Pantheon in Rome (43 m inside) |
| National Treasury | Torre del Oro in Seville, with chests |
| Oxford University | Radcliffe Camera in a college court |
| Ironworks | blast furnaces like those of Voelklingen (freely) |
| Hermitage | Winter Palace (215 by 30 m, a third higher here), Alexander Column |
| National Intelligence Agency | The Doughnut in Cheltenham (180 to 200 m wide, 21 m high, twice as high here), radomes |
| Manhattan Project | tower of the Trinity test (30 m), bunkers |
| Apollo Program | Saturn V (111 m), its tower, the Vehicle Assembly Building at half the scale (160 by 218 by 158 m) |
