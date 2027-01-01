# Materials of the Mediterranean, the Near East, Egypt and the Sahel

What people in these four culture styles really built with, from real sources, and what the game makes of it. Eras: 0 Ancient, 1 Classical, 2 Medieval, 3 Renaissance, 4 Industrial, 5 Modern, 6 Atomic, 7 Information.

- **Library:** `tools/materials3d/library/classical/*.json`, one file for each material: colour, roughness, build-up in millimetres, weathering, sources.
- **Who uses what:** `tools/materials3d/assign/classical.json`.
- **Patterns in Blender:** `tools/materials3d/patterns/classical.py`; what is still wanted, and what buildings need as real geometry: [NEEDED-PATTERNS.md](../../../tools/materials3d/library/classical/NEEDED-PATTERNS.md).

## Research, by cell

Each page lists materials, who built with them, sizes for real geometry, every photograph with licence and author, facts with their source, and what is uncertain.

| Cell | Eras | Materials | Photographs |
|---|---|---|---|
| [Greece, the Aegean and Carthage, Ancient and Classical](classical/med_greek.md) | 0 to 1 | 33 | 13 |
| [Rome and Byzantium](classical/med_roman.md) | 0 to 2 | 20 | 15 |
| [Italy and Iberia, Medieval and Renaissance](classical/med_later.md) | 2 to 3 | 28 | 18 |
| [The Mediterranean from the Industrial era on](classical/med_modern.md) | 4 to 7 | 34 | 21 |
| [Mesopotamia, Assyria, Persia and the Levant, Ancient and Classical](classical/ne_ancient.md) | 0 to 1 | 24 | 20 |
| [The Near East from the Abbasids to today](classical/ne_islamic.md) | 2 to 7 | 37 | 19 |
| [Egypt, all eras](classical/egypt.md) | 0 to 7 | 34 | 15 |
| [The Sahel, Ethiopia and the Swahili coast, all eras](classical/subsaharan.md) | 0 to 7 | 43 | 26 |

The photographs are not in the repository, only links to them.

## How far to trust it

- **Colours** are measured on photographs from Wikimedia Commons (428 samples; 147 photographs were looked at, not all of them fit to be measured), then corrected by eye for exposure and light. A camera does not give an albedo: the hue is good, the brightness is an estimate, held against physicallybased.info (brick 0.26 / 0.10 / 0.06, marble 0.83 / 0.79 / 0.75, sand 0.44 / 0.39 / 0.23) and known ranges. Each JSON says in `confidence` whether its colour was measured at all: **31 of 186 were not, or were changed on purpose so that a town can be read, and say why**.
- **Sizes** come mostly from search results that quote the literature; the papers themselves could rarely be opened. Anything scaled from a photograph or estimated says so.
- **Roughness** is judged from how the material reflects in photographs. Nobody publishes it for old walls.

## What was found, and what it changes

**Mediterranean**
- Greek streets, the Agora's included, were beaten earth and gravel. Paving with polygonal basalt is Roman.
- Fresh Pentelic marble is nearly neutral white (#DDDAD5); honey and gold (#C4AD92) come with age. A living city is mostly white. The same goes for Rome: walls of tuff and rubble were plastered, so a city should not look like its ruins.
- Byzantine land walls: five courses of brick to seven of stone, counted on a partly restored stretch.
- Old barrel tile is buff to grey-brown (#A98C78), not orange. The even red of Marseille tile (#A9603F) belongs to industry.
- House colours from the Renaissance on are earth pigments: straw, ochre, rose. One plaster, a palette of colours.

**Near East**
- Towns are four fifths mud render, grey-buff (#A9937A). Babylon's baked brick is yellow-buff (#B39A78), never red, with dark lines of bitumen.
- Blue glaze belonged to one gate, one street and the throne room of Babylon. Under Islam it starts as single glazed bricks set on end in plain brickwork, and covers whole walls only with the Safavids.

**Egypt**
- Houses are mud brick under mud render; stone is for gods and kings. Temples were painted: blue, green, red and yellow in sunk relief.
- Tan dust (about #BFA98A) lies on everything, lightens what is dark and dulls what is white. It is the weathering of every material here.
- The red stripes of Mamluk mosques are often a wash of ochre on ordinary limestone.
- Much of Cairo today is red brick in a bare concrete frame.

**South of the Sahara**
- Djenné's render (#957452) is renewed by hand; palm beams stay in the wall as its scaffold. Timbuktu is paler, Ségou red.
- Ethiopia builds round thatched houses of mud and straw, and castles and churches of dark basalt and red tuff.

## In the game

Before and after, cut from pictures at the closest zoom of the game (3.5), from the same place in the same light:

| First era | Classical | Medieval | Industrial | Information | Farms and forts |
|---|---|---|---|---|---|
| [picture](../screenshots/pbr/classical/era0.jpg) | [picture](../screenshots/pbr/classical/era1.jpg) | [picture](../screenshots/pbr/classical/era2.jpg) | [picture](../screenshots/pbr/classical/era4.jpg) | [picture](../screenshots/pbr/classical/era7.jpg) | [picture](../screenshots/pbr/classical/land.jpg) |

At the [usual zoom](../screenshots/pbr/classical/usual.jpg) (1.2, medieval; before is the switch "PBR materials" off).

![Medieval towns, before and after](../screenshots/pbr/classical/era2.jpg)

**What had to change besides the tables**

- `buildings3d/materials.py` has new roles, which only these cultures fill: `dome`, `terrace`, `earth_wall`, `tile_blue`, `tile_turquoise`, `gate_tile`, `obelisk`, `mosque_front`. Before, a dome of glazed tile, a blue gate and a roof of mud were all "roof". Where a culture does not fill them, everything is as it was.
- **A material shows only where the model has a version for that age**, as it is put on when the models are built. So `build.py` registers houses, walls and gates of these cultures again for the ages in which they are built of something else (32 models; `Buildings.bin` grows from 5,434 to 5,555 KB, which includes the new places in the atlas). Their shape is the same.
- From era 6 on, most of a centre is the blocks of `common/`, whatever the culture. Only rows of houses, and two kinds of house in Egypt, have materials of their own there.
- **Farms, mines and forts of all other cultures still have the old paint.** They are called `works/<culture>/...`, and the search for a material took "works" for the culture. It is put right for these four; for the others it takes one line (`LAND` in `materials.py`) and a look at what comes of it.

**Strong:** each of the four has a colour and a grain of its own, and ages differ: mud towns under white palaces in Egypt, buff brick and bitumen in Babylon, turquoise domes only after the Middle Ages have begun, tin roofs in the Sahel with industry. Mud, stone, tile and plaster are told apart by their relief and not only by their colour. Roofs, walls and streets stand apart by the rule of `legibility.py` in all ages.

**Weak**, beside Mount Fuji:

- **At the usual zoom hardly any of it can be seen.** Walls and streets are a little truer in colour, and that is all. The work pays off from close up.
- The shapes are as simple as before. Flat walls with straight edges stay that, whatever is on them: no beams out of the Sahel's mosques, no bays over Cairo's streets, no stepped battlements. Fuji is good because its shape is right.
- House fronts are small and in the shade. Much of what was modelled in them (lattices, brick porches) is lost at the size a phone shows.
- The net of glazed bricks on Persian gates is thin from a distance. The plain blue gate before was wrong, but easier to see.
- Egypt has its ancient temple and palace until the Industrial era, because there is no model of a medieval one. The mosque it gets then (`Egypt/centre@4`) belongs to the Middle Ages.
- Near Eastern towns of the first two eras have small domed shrines, which are not of that time.
- Castles, universities and other buildings of `common/` have the materials of northern Europe everywhere.
- Painted reliefs are on the two Egyptian temples only, which capitals seldom show.

**Checked:** `scripts/preflight.sh --quick` on 29a1c88d0: READY. 1,846 tests, 24 skipped; only `LocalModTransferServerTest` fails, which depends on the machine. Textures at most 32.2 MB in Balanced. Two warnings: heap memory in one replay (188.7 MB), 33 texture bindings in `stress`. `legibility.py`: no row of these cultures fails. 89 patches for 254 materials take 5,584 of the atlas's 8,192 rows; 18 patterns are new, and with other parameters of existing ones this group added some 35 patches, more than the 15 that were planned for each.

**Not seen:** any of it on a phone.

## One style for several nations

`cultures.py` has one Mediterranean for Greece, Rome, Carthage, Byzantium and Spain, and one style for Songhai and Ethiopia. The table has to choose: Greece in era 0, Rome in era 1, Italy in 2 to 5; Mali south of the Sahara. The library has the others ready (`gr-`, `pu-`, `by-`, `ib-`, `af-syenite-aksum`, `af-basalt-gondar`): a table by nation over the one by style would be enough to use them, as units already have (unit and nation, then style, then generic).

## For the other groups

- **europe-modern:** iron, steel, glass, concrete, asphalt, corrugated iron and rails are theirs and are used here as they are.
- **Solar water heaters** on flat roofs (Greece and Turkey, from era 6) are objects, not a material: see the list for geometry.

## Sites the network refused

| Site | Wanted for |
|---|---|
| arqarqt.revistas.csic.es | measured brick thickness and joints of imperial walls in Rome |
| ca.wikipedia.org | panot dimensions |
| commons.wikimedia.org / upload.wikimedia.org | rate limit (HTTP 429) rather than refusal: searches failed and only category listings and about one picture per 7 minutes came through |
| ecampusontario.pressbooks.pub | Greek house construction, brick and socle sizes |
| ecommons.cornell.edu | Sapirstein thesis: early tile dimensions |
| escholarship.org | Emery, Mud-Brick, UCLA Encyclopedia of Egyptology (sizes, temenos walls); not reachable, other scholarly hosts then not tried |
| flore.unifi.it | Palazzo Medici rustication study, block sizes |
| gutenberg.org | Koldewey, The Excavations at Babylon (brick, paving, drains and wall sections) |
| gwern.net | Poehler 2019 on iron and Pompeii paving |
| intarch.ac.uk | tegula and imbrex dimensions, Silchester |
| isprs-archives.copernicus.org | rammed earth lift heights |
| link.springer.com | Sacko 2021, Djenné brick and render sizes |
| mdpi.com | Montjuic sandstone colour and petrography |
| web.ujaen.es | Harrell, building stones, JAEA 1 |
| wiki.openstreetmap.org | calcada sizes and joints |
| worldhistory.org | Seljuk minaret brickwork |
| www.africanhistoryextra.com | Hausa wall and tubali dimensions |
| www.cambridge.org | ALHAMAT: Alhambra wall dimensions |
| www.degruyterbrill.com | brick sizes of Seljuk minarets in Isfahan |
| www.edificacion.upm.es | Catalan roof terrace section |
| www.iranicaonline.org | brick, gac-bori and badgir articles: sizes by period |
| www.mdpi.com | Parthenon cornice pigment study, full text |
