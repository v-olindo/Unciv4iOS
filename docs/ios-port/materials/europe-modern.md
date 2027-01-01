# Materials of northern and eastern Europe, the steppe, America, and of modern times

Group `europe-modern`: culture styles NorthEurope, EastEurope, Steppe, America, NorthAmerica, and what every culture shares from the Industrial era on.
Format and pipeline: [PBR-materials.md](../PBR-materials.md).

## Where things are

| | |
|---|---|
| Research, one note for each cell, with sources | [europe-modern/](europe-modern/): `north-europe-early`, `north-europe-late`, `east-europe`, `steppe`, `america`, `north-america`, `streets`, `rails-metal`, `modern-fabric` |
| Measured records of the same cells: 156 materials, 460 measurements in 319 photographs, each with page, licence and author | the `.json` beside each note |
| The library: 119 materials | `tools/materials3d/library/europe-modern/` |
| Who uses what | `tools/materials3d/assign/europe-modern.json` |
| Modelled patterns of this group: eight fronts of houses, bark, felt | `tools/materials3d/patterns/europe_modern.py`; asphalt road and dust on ballast in `patterns/ground.py` |
| Patterns still wanted | `tools/materials3d/library/europe-modern/NEEDED-PATTERNS.md` |
| Finds photographs on Commons, measures colours | `tools/materials3d/library/europe-modern/commons.py` |

No photograph is in the repository or in a texture. They were looked at and measured; the records link to them.

## How a colour came about

Photographs do not know how bright a wall is, only its hue and how much its stones differ. So: hue and spread from two to eight photographs in even light; brightness
from physicallybased.info, where it has an entry (brick, concrete, sand, iron, zinc, lead, copper), else from the known range of the stuff. Each record says which
(`basis`), and how sure it is (`confidence`). **Hue is measured, brightness is mostly judged.** Where a number is an estimate, the record says "estimate".

Of the 156 records 69 are of high confidence, 77 medium, 10 low; 8 have no photograph of their own; nearly all contain an estimate somewhere, often a depth or a length.

**The middle of a measured patch is too dark for a base colour.** It contains the shade in joints, gaps and grain, and the modelled patch makes that shade again. The
first towns in the game looked sooty for that reason. Materials of small units (cobbles, slates, logs, planks, thatch, field stone) are therefore set
about midway between the median and the brightest fifth of what was measured (`baseColor` and `light` in the records), and say so in `notes`.

Much was read only as summaries of a web search, as the network lets through Wikipedia, Commons and physicallybased.info and little else. Such facts are marked
"(s)", "(ss)" or "(search summary)" in the notes.

## What research changed

| Commonly believed | Found | So |
|---|---|---|
| Half-timber is black and white | Oak was left grey or limed over together with the panels; black paint is a fashion of the 19th century | `eu-front-timbered-*`: grey oak; panels white, ochre, some pink |
| Thatch is golden | In its first year or two; then grey-brown | `eu-thatch` |
| Old sandstone is red | Strasbourg measures brown-grey with a pink cast | `eu-sandstone-red` |
| The Kremlin has always been red | Limed white from about 1680 to the late 19th century | `ee-kremlin-brick` and `eu-limewash` |
| Old logs are brown | Only under the eaves; in rain and sun nearly neutral grey | palette of `eu-front-logs` |
| Gers are white | White cotton is of the 20th century; before that felt, sometimes whitened with chalk or bone | `steppe-felt` to era 4, `steppe-canvas` after |
| Settlers built log cabins from the first day | Jamestown was mud and stud under thatch | noted; the game's models are log houses |
| White wooden New England | About 1800 to 1842. Before: Spanish brown, ochre, bare wood | palette of `am-weatherboard` |
| Rusty iron and green copper are metals | What one sees is oxide or salt | `metallic: 0` for rust, paint, patina; 1 for the heads of rails, gilding, aluminium |
| Ballast is grey | Outside the rails. Between them, dust of brakes makes it brown and half as bright | `dust` in the pattern `rail_track` |
| New asphalt is the lighter one | Fresh 0.05, aged 0.10 to 0.15: patches are darker | `common-asphalt-road` |
| London was yellow brick | Clean. Under soot 0.05 to 0.08, nearly black | `eu-brick-stock-sooty` for eras 4 and 5 |

## Assignment

The table the builders read is the JSON. In short, from the era named on:

| | 0 | 1 | 2 | 4 |
|---|---|---|---|---|
| NorthEurope | daub, thatch, oak, field stone; earth streets | half-timber, plain tiles; pale limestone for temple and palace | cobbled streets | red brick, slate, Portland stone; granite setts; macadam between towns |
| EastEurope | logs, shingles, white limestone, gilding; earth | brick walls of cities | planked roads; cobbled squares | render with white mouldings, painted iron roofs; setts |
| Steppe | felt, larch, rammed earth; lime and red wash on temples; earth | | | brick, painted iron; setts, macadam |
| America | log cabins, grey shingles, palisade, field stone | walls of field stone | brick beside logs; cobbles | slate, white stone; setts |
| NorthAmerica | elm bark under poles, palisade, trodden clay | | | brick, shingles, boards |

Everybody: rails on tarred sleepers from era 4, on concrete ones from 6; asphalt roads between towns from 5. Streets inside towns stay setts after that.

**Eras are stretched in places.** The game has models for eras 0, 1, 2, 4 and some others, and each stands until the next one. What is right for the Middle Ages therefore
shows from era 1 in northern Europe. Materials that had to be allowed earlier than they were in use say so in `notes`. To set it right, northern Europe needs
houses of its own for era 2, and era 1 should keep those of era 0.

**In the library but in no table yet**, as there is no role or no room for them: everything of eras 5 to 8 that stands on `common/*` models (concrete, glass, panels, cladding, flat roofs), brick
Gothic in the north, pantiles, falu red, pastel render, brownstone, weatherboards, barns, glazed tiles of the steppe, buildings of the first nations after 1800.

## In the game

Left before, right with materials, at the closest zoom and drawn 2.6 times as large:
[York, Aarhus, Hamburg](../screenshots/pbr/europe-modern/north.jpg) (eras 2, 0, 4), [Novgorod, Budapest, Karakorum](../screenshots/pbr/europe-modern/east-steppe.jpg) (2, 4, 2),
[Boston, Onondaga, Stockholm](../screenshots/pbr/europe-modern/america.jpg) (2, 1, 6). [As they are on the phone](../screenshots/pbr/europe-modern/as-on-the-phone.jpg), at the usual and the closest zoom.

**Strong:** half-timber, longhouses under their poles, render and iron roofs of Budapest, field stone walls, rails. Each culture has a ground, a wall and a roof of its own.

**Weak**, beside Mount Fuji, worst first:

1. Log walls and slate roofs are too dark on the side that faces the player, as the sun stands behind it. Their base colours are at the upper end of what was measured;
   more would be made up. The light of shaded sides belongs to the foundation session.
2. The shapes are as simple as before: flat walls, straight eaves, no overhang of storeys.
3. Chapels, towers, market stalls and the palace's podium (`touch/*`, `common/podium`) keep the old look and stand out by it, too pale and too clean. So do all modern blocks.
4. Cobbles cover whole towns as one even carpet: no gutters, no worn lanes.
5. Not seen on a phone.

`scripts/preflight.sh --quick` passes: 1,844 tests, the check for iOS, the benchmark in Balanced within its limits, memory, 46 shader programs.
`LocalModTransferServerTest` fails here, as it does without these changes.

**Room:** 37 patches, 3,488 of 4,096 rows. This group added 22, more than its share of 10 to 15; 608 rows are left for the other two. What could go first: log cabins (`am-front-logs`),
concrete sleepers, the front of daub. When the other cultures are converted, rows of the old atlas become free.

**In the game's code:** a house takes one colour of its material's palette (`Materials.colorOf`, lines `palette` in `Materials.txt`). Palaces and `common/*` models keep to
what they are painted as: brick, render, logs or half-timber (`front_of` in `tools/buildings3d/materials.py`), in every culture.

## Needed as real geometry (for the graphics session)

1. Ridges and eaves: a raised row on tile, slate and shingle; rounded edges 40 cm thick on thatch.
2. Half-timber: each storey juts out by 30 to 50 cm on the ends of its joists. The front shows the joists, but the wall is flat.
3. Log houses: trunks crossing at the corners by 25 cm.
4. Brick houses: chimney stacks, stepped gables (Netherlands, Baltic), cornices.
5. Longhouse: ends of poles over the ridge, smoke holes, a porch.
6. Palisades of round trunks with uneven tops; now flat boards stand in for them.
7. Streets: kerbs 12 cm high from era 4. Zinc roofs: battens every 65 cm.
8. Ger: a door of its own colour, the crown ring, ropes crossing over the roof.

## Handed to the other groups

- Roman provinces, mudbrick, brick of Rome: `classical`. Glazed barrel tiles of Karakorum and the monasteries share `tile_tube_pan` with `asia-americas`: whoever bakes it first, the steppe materials should take the same parameters.
- From era 4 every culture can use `common-front-brick-*`, `common-front-render-*`, `common-corrugated`, `common-setts-granite`, `common-asphalt*`, `common-rails-*`.

## Hosts that were refused, and what they would give

| Host | For |
|---|---|
| www.nps.gov | Preservation Briefs: sizes and paints of American building materials |
| buildingconservation.com | Tudor joints and red wash, colours of stucco |
| www.gobrick.com, emuseum.history.org | brick sizes, colonial Williamsburg |
| berkeleyprize.org, exhibitions.nysm.nysed.gov | council house of the Six Nations; bark longhouses |
| depts.washington.edu, dainst.blog | Karabalgasun and Karakorum |

Wanted but not tried: gutenberg.org (Morgan on longhouses), historicplaces.ca, archaeologydataservice.ac.uk, journals.ub.uni-heidelberg.de, pressto.amu.edu.pl, meganorm.ru, windows.lbl.gov, coolroofs.org.
The API of Commons allows this address only a few calls a minute; `commons.py` reads its pages instead.
