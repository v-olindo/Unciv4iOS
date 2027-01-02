# Buildings, city by city and field by field

The owner, about the remodelled Mount Fuji: "That's the kind of quality I'm looking for across the board with our 3D models, and I don't just mean for wonders. I mean this for all models in the game including buildings, troops, etc."

Made by `tools/buildings3d` (see its README). Pictures: `screenshots/buildings/`, taken in the simulator on Linux in Balanced at 2622 x 1206, which are the pixels of an iPhone 16 Pro. **None of it has been seen on a phone.**

## What there is, and in which order it is done

897 models before this began, most of them boxes with a pitched roof. Worst first, weighted by how often they are on the screen. [How some of them look: four cultures, thirteen kinds](screenshots/buildings/later-eras-before.jpg).

| | Models | Triangles near by, before | State |
|---|---|---|---|
| Houses, 6 plans in each of 14 cultures | 181 | 42 to 448 | **first era done**, eight cultures of it in Blender; **Classical done**, in Blender; later eras not |
| Walls, towers, gates | 51 | 76 to 954 | **first and Classical era done**, in Blender but for six cultures of the first |
| Palaces | 23 | 250 to 3,002 | **first and Classical era done**, in Blender but for six cultures of the first |
| Farms, pastures, camps, mines, quarries | part of 384 | 10 to 2,396 | **first era done**, generated, also forts and building sites; the fields themselves not |
| Plantations, lumber mills, trading posts, fishing boats | part of 384 | 10 to 2,143 | of the first era only boats, weirs, carts, logs; rows of plants and the stalls of the trading post are old |
| Squares, wells, shrines, stalls, towers in the town | 56 | 24 to 2,289 | **first era done**, in Blender |
| Scaffold and supplies | 20 (all that moves or comes and goes in a city) | 20 to 286 | **done for eras 0 to 4** |
| Temples, markets, libraries, granaries, monuments | 73 | 24 to 1,057 | Classical: all of them for every culture, in Blender; **later eras not** |
| World and national wonders | 40 | 649 to 5,690 | another session |

The first era is what every game begins with, and most of what the owner has seen close up.

## Before and after

| | |
|---|---|
| Towns with walls, 14 cultures | [1](screenshots/buildings/towns-1.jpg), [2](screenshots/buildings/towns-2.jpg), [3](screenshots/buildings/towns-3.jpg) |
| At a shore | [three towns](screenshots/buildings/shore.jpg) |
| Something being built | [pairs](screenshots/buildings/building-sites.jpg) |
| Improvements | [1](screenshots/buildings/land-1.jpg), [2](screenshots/buildings/land-2.jpg) |
| From the usual distance | [pairs](screenshots/buildings/usual-view.jpg) |
| London and Moscow made lighter since | [pairs](screenshots/buildings/first-era-lighter.jpg) |
| Turntables | [palaces](screenshots/buildings/palaces.gif), [houses](screenshots/buildings/houses.gif), [gates](screenshots/buildings/gates.gif), [yards](screenshots/buildings/yards.gif), [the land](screenshots/buildings/countryside.gif) |

Turntables are ray-traced by `preview.py` with the game's textures and light. They show the models, not the game: it has its own shadows and haze.

## Next to Mount Fuji

| | Strong | Weak |
|---|---|---|
| Houses | Every culture is known by its outline and colour. Thatch is thick, sags, has moss and lifts over doors; walls lean and bulge | Six plans each, so neighbours repeat in a large town. Close up the texture of thatch is soft: 48 pixels high |
| Walls and gates | Thickness, a walk behind the breastwork, a bank or a battered foot; stones of different size | Towers stand like beads on a string at equal distance. Mud walls are large plain faces |
| Palaces | On a stage, half as large again as the houses around allow for, banners at the corners and a high one on the roof: what one sees first in a capital | From the usual distance less of the nation's colour is left than before, when roofs and carpets were painted in it |
| Towns | Full, with work going on between the houses; 14 peoples, no two alike in plan, roofs, walls and ground | The same eleven yards for everybody, only chosen and mixed by culture. Beijing and Delhi have bare ground on the way to the gate, where the garrison stands |
| Mines, quarries, camps | The best of the lot: real work going on, and each tells its story without an icon | On a steep hill the mine loses its rock face and is only a heap with a shed, and where the face stands there is room for fewer shafts than before. The fort is smaller than the old one |
| Farms, pastures | Stores, threshing floor, well and pens are right for each culture | The fields themselves are as they were: flat stripes with sharp corners beside finely made huts. This is now the weakest part of the picture |
| Animals, ox teams | | Not touched, and plainly of an older kind next to the new pens |
| Building sites | Seen at once, in any era | The same scaffold for everybody, whether China or Rome |

Measured by Fuji, the forms are as rich. The surfaces are not: Fuji has a texture of its own at 1024 x 1024, all buildings together share one of 512 x 2048, which is full, and memory for textures is near its limit. So detail here is geometry, and what is smaller than a beam is missing.

## From the usual distance

Near by means from zoom 2.6 on (42 points per unit). Below that, and so at the usual zoom of 1, the far models are drawn: 16 to 400 triangles for a house. They keep the outline, the colours and the doors, so cultures can still be told apart, but of the work above hardly more than that is seen. What changes most there is the setting: earth instead of white paving.

## For the sessions that make materials

The materials of these models are the constants at the top of `forms.py`, `first.py` and `country.py`, and `STAKE`, `GREYSTONE`, `POLYGON`, `HANGTU`, `STUCCOED`, `CUT`, `CRUST` further down in `strong.py` and `country.py`. All use strips of today's atlas. Most in need of better ones, by how much of the picture they fill:

1. thatch: reed, straw, palm, pandanus and ichu are one strip in five tints
2. mud plaster, daub, rammed earth: nearly smooth, here carried by colour per vertex
3. logs, bark and split planks: one strip, with rings that look like bamboo where a trunk is thin
4. trodden earth, which converges to a point in the middle of round yards

Geometry already there, so not to be baked in as well: thickness and ragged edge of thatch, ridge poles, door posts, beam ends, single stones of the walls at Mycenae and Cuzco, layers of rammed earth, single stakes.

## What they are modelled after

Read for form, size and colour only. No photograph is in this repository, nothing was traced, and nothing comes from any game. In the models of houses 1 unit, the radius of a tile, is 54 m; people, doors and wells are larger than that, as everywhere on the map.

- **Mediterranean.** Huts of the Latial culture, oval, posts with wattle and daub, thatch held down by poles, seldom longer than 6 m, known from urns in their shape; among them the first houses with tiles, as at Acquarossa (about 700 to 500 BC): footings of tuff, walls of mud brick, a portico in front, some around a court, painted terracotta. Palace: a hall of that kind on a stage of tuff with a deep porch, columns that widen upwards as in the megaron. *That stage, the walls of tuff and the porch of the first temples in Rome are from general knowledge; the search found no text on them.* [Acquarossa](https://www.worldhistory.org/Acquarossa/), [excavation](https://brewminate.com/excavating-etruscan-acquarossa/), [Museum of Fine Arts, Boston](https://collections.mfa.org/objects/262859/oval-hut-urn), [Walters](https://art.thewalters.org/detail/9465), [Dartmouth, lesson 20](https://sites.dartmouth.edu/aegean-prehistory/lessons/lesson-20-narrative), [Megaron](https://en.wikipedia.org/wiki/Megaron)
- **Northern Europe.** Danebury: 73 round houses found, rows of them, some 500 rectangular buildings (stores on four and six posts along streets), thousands of pits for grain, so there are pits and stores between the houses here. [Danebury](https://en.wikipedia.org/wiki/Danebury), [interim report](https://cambridge.org/core/journals/antiquaries-journal/article/danebury-hampshire-second-interim-report-on-the-excavations-19715/58157A7F17A942534891001751F6E769). Round houses as rebuilt at Butser and Castell Henllys, in photographs with thatch almost to the ground. Palace: the halls of Lejre, 48 by 11.5 m, walls that bow outwards, raking posts outside. Stores on four posts and stacks around a pole, as excavated and rebuilt at Butser. *No source gave the pitch of the roofs.* [Butser](https://en.wikipedia.org/wiki/Butser_Ancient_Farm), [its structures](https://butser.org.uk/iastructures.html), [Commons, Castell Henllys](https://commons.wikimedia.org/wiki/File:Castell_Henllys_-_geograph.org.uk_-_1881661.jpg), [Lejre, plan](https://www.viking.ucla.edu/hrolf/hallarc.html), [Lejre, section](https://viking.ucla.edu/hrolf/hallsect.html)
- **Eastern Europe.** Biskupin: some hundred houses of logs, 8 by 10 m, a rampart of timber boxes filled with earth, 3 m wide. *It belongs to the Lusatian culture and is older than the Slavs; it stands for the region.* Novgorod: streets of logs, renewed again and again, houses of notched logs in yards within fences. *Nothing was found on their roofs: split boards are a guess.* [Novgorod, houses](https://www.oocities.org/medievalnovgorod/nov04.html), [Staraya Ladoga](https://www.encyclopedia.com/humanities/encyclopedias-almanacs-transcripts-and-maps/staraya-ladoga), [Biskupin](https://en.wikipedia.org/wiki/Biskupin), [Commons](https://commons.wikimedia.org/wiki/File:2026-07_Biskupin_(10).jpg)
- **Egypt.** The workmen's village at Amarna, houses of 5 by 10 m with roofs of beams, palm ribs and mud; "soul houses" of clay with porch, roof terrace and stair. Quarry: trenches cut at the back and sides of a block, which was then undercut, so that the face is left in steps (Gebel el-Silsila). *The palace with its niches and window of appearance is from general knowledge, no source was read for it.* [Workmen's village](https://en.wikipedia.org/wiki/Workmen%27s_Village,_Amarna), [Amarna Project](https://www.amarnaproject.com/amarna-the-place/workmens-village/), [Commons, soul house](https://commons.wikimedia.org/wiki/File:Soul_house_fitzwilliam.JPG), [Storemyr on quarrying](https://per-storemyr.net/2015/05/20/new-ways-of-looking-at-highly-organised-stone-quarrying-in-ancient-egypt/)
- **Near East.** Houses of mud brick around a court, blank to the street. Palace: Uruk, walls in deep niches, half columns set with cones of clay with painted heads. [Penn Museum](https://www.penn.museum/sites/journal/1356/), [White Temple](https://smarthistory.org/?p=1040), [Art of Uruk](https://en.wikipedia.com/wiki/Art_of_Uruk)
- **East Asia.** Zhengzhou: a wall of beaten earth some 20 m wide at its foot (other figures go up to 36 m) and 8 to 9 m high. Palace: Erlitou, a hall of eight by three bays at the north side of a court with galleries all around and a gate in the south; its roof has been tentatively restored with two eaves, and so it is here. Houses of the later Shang: rectangular, on beds of beaten earth, walls of earth, roofs of poles with matting and mud; workshops for bronze, bone and pots and many pits in the town. *Red posts, white walls and hipped roofs on ordinary houses are not from a source.* [Yinxu](https://WWW.wikipedia.org/wiki/Yinxu), [Yellow River Bronze Age](https://ehrafarchaeology.yale.edu/traditions/af52/summary), [Zhengzhou](https://en.wikipedia.org/wiki/Zhengzhou_Shang_City), [Erlitou](https://www.ancient-history-sites.com/?p=133350)
- **South Asia.** Round and long huts under bent bamboo, a village fence with a gate: only weak sources. Wall: the timber defences of Pataliputra, described by Megasthenes, and palisades found at Bulandi Bagh that probably belong to them. *The gate after the later ones of stone at Sanchi and the horseshoe front of the hall are from general knowledge.* [Bulandi Bagh](https://en.wikipedia.org/wiki/Bulandi_Bagh), [Pataliputra](https://en.wikipedia.org/wiki/Pataliputra)
- **Steppe.** Felt tents and carts that carry them, after William of Rubruck. *He is said to have measured a tent of thirty feet; the search did not show that passage. The standards of horsetail are from general knowledge.* [Rubruck](https://depts.washington.edu/silkroad/texts/rubruck.html)
- **South of the Sahara.** Round houses of the Gurage; mud brick with rows of stakes of the Songhai. [African round hut](https://wikipedia.com/wiki/African_round_hut), [Gurage house](https://msuweb.montclair.edu/~lebelp/GurageHouseConstruction.pdf), [Songhai](https://EN.wikipedia.com/wiki/Songhai_architecture)
- **Haudenosaunee.** Longhouses of elm bark over bent poles, 55 to 67 m long; palisades of 4 to 6 m. Much shorter here, or one would fill the town. [New York State Museum](https://exhibitions.nysm.nysed.gov/iroquoisvillage/constructiontwo.html)
- **Mesoamerica.** Houses with rounded ends on low platforms, walls of poles and daub. *That Aztec houses had flat roofs was not confirmed.* [Maya households](https://en.wikipedia.org/wiki/Maya_households), [Commons](https://commons.wikimedia.org/wiki/File:MayaHouse.JPG)
- **Andes.** Field stone, walls that lean in by about 5 degrees, trapezoid openings, roofs of often 60 degrees tied to pegs of stone. [Inca architecture](https://en.wikipedia.org/wiki/Inca_architecture), [World History Encyclopedia](https://www.worldhistory.org/Inca_Architecture)
- **Oceania.** The Samoan fale, oval, open on posts; Hawaiian thatch. [UNESCO on the fale](https://unesdoc.unesco.org/ark:/48223/pf0000139897), [Hale](https://en.wikipedia.org/wiki/Hale_(architecture))
- **America** has no first era of its own. Log cabins and a blockhouse stand for it, from general knowledge.
- **Mines.** Grime's Graves: shafts up to 13 or 14 m deep and up to 12 m wide at the top, worked with picks of antler. *Ladders, and heaps of spoil around the shafts, are in no text that was found.* [English Heritage](https://www.english-heritage.org.uk/visit/places/grimes-graves-prehistoric-flint-mine/history/), [Wikipedia](https://en.wikipedia.org/wiki/Grime%27s_Graves)
- **Boats.** The Pesse canoe, 2.98 by 0.44 m, out of one trunk. *Nothing was found on weirs.* [Wikipedia](https://en.wikipedia.org/wiki/Pesse_canoe)
- **Scaffolds.** Lashed poles, as painted in the tomb of Rekhmire. [Ancient Egypt Magazine](https://ancientegyptarchive.co.uk/permesut47.htm)

**Refused or empty:** the search of Wikimedia Commons answered "too busy" each time, and many of its categories returned nothing. Of most web pages only what the search quoted was read.

## When something is being built

The owner had said that it is not clear when something is being built. Two reasons: nothing was shown before the first production had gone into a building, and then it was a thin dark scaffold.

- **As soon as a building is chosen** its place is pegged out: turned earth, pegs with a cord, and in front of it timber, stone, sand and people at work.
- With the first production the scaffold stands, of pale new timber with ladders and people, and the building grows in four steps as before. This scaffold is for all eras.
- Buildings that have no model of their own (barracks, for instance) are still shown as a house with a scaffold around it. Units in production are not shown.
- As before only in one's own cities and those a spy is in.

A city is therefore built anew once more than before: when another building is chosen.

## How a town of the first era is filled

The first version was judged too empty, its cultures too much alike, its palaces too small and its nations without colour. Since then:

- **Houses:** `CityPlan(crowding = 1.75)`: that many more along the streets, then two of every kind in the gaps, then small ones wherever there is room.
- **Yards** (`touch/yard-...@0`, listed by culture in `CityBuilder.FIRST_YARDS`): pits, kiln, loom with cloth in the nation's colours, smith, pigs, goats, stacks, drying racks, carpenters, ovens, carts. One for each citizen and five more. They are placed after the large houses and before the last small ones.
- **By culture:** the colour of thatch (`THATCHES`), of the ground (`FIRST_GROUND`), streets of logs in eastern Europe; tiled houses in Italy, only round houses in Britain, halls on earth beds in China, only logs under boards in Russia (`town.py`).
- **Palaces:** scale 1.5 instead of 1.3, 30% higher, on a stage of what the culture builds with (`podium@0`), unless the palace has its own; banners as in later eras.

London and Moscow were brown on brown. Ground, thatch and boards of northern and eastern Europe and of North America are lighter since (`FIRST_GROUND`, `THATCHES`): mean L* of the town at zoom 1 from 42 to 54 in London and from 40 to 55 in Moscow.

**A mistake, and its repair.** Between ff00b0f and bb22a71 every later era showed the palace of the first era, stretched: `CulturalModels.own` took `@0` for any era. `CityCharacterTest` now asks for the palace of every culture in every era.

## What a town of the first era no longer has

Paved squares, carpets in the nation's colours, a white podium, marble arches, domes and obelisks of later times. The ground is trodden earth. In `CityBuilder` all of this hangs on `era == 0`.

## Cost

| | Before | After |
|---|---|---|
| Triangles of all models, near by / far away | 424,860 / 172,599 | 1,868,030 / 339,359 |
| `Buildings.bin` and `Works.bin`, in the app | 3.8 MB | **31.1 MB**: 24.6 and 6.4 |
| Textures | 1.65 MB in the app | **the same file**: not one byte of texture more |
| Draw calls | | none more: everything is in the same meshes as before |
| Scene `early`, triangles, Economy / Balanced / Full | 151,000 / 297,000 / 422,000 (detail pass 2) | 166,000 / 314,000 / 447,000 |

Most of these models are drawn in the first era only. Two things reach further: the scaffold, and the houses of the Steppe, of Africa south of the Sahara, of Oceania and of the Haudenosaunee, who keep their tents and huts in later eras. Their later towns are heavier by that, and no scene of the benchmark was checked for having one. No pass over the screen was added. An improvement stays below the limit of 8,000 triangles that the tests demand (most: camp 7,530, pasture 7,045, farm 7,036); the first drafts of camp, fort, pasture and trading post did not and were made lighter.

**The Classical era** (2 January). The two files: 9.9 MB with five first-era cultures in Blender, 14.2 MB with the merge of the materials, 31.0 MB now. Since the first of these there are 2.15 times as many corners (1.25 to 2.70 million), and each takes 12 instead of 8 bytes when packed: it carries a second place, colour and slot for the atlas of materials (18 to 25 bytes before packing). Why the rest packs worse than before was not looked into. The files are read model by model, so this is space in the app, not in memory. What has been unpacked used to stay so until the end, and all of it would be 71 MB; now it is at most 12 MB, and what has not been needed for longest is packed away (`Prefabs.hasUnpacked`, `PrefabsTest`). The buildings of one people in one age take about 2 MB. Looking at a town of size 9 from close by, with others seven tiles away, draws 155,000 to 287,000 triangles of buildings (seven towns, Balanced). The limits of the renderer hold: 39 to 47.7 MB of meshes of 48, and 250,000 triangles of detail, or one town if that alone has more.

**Memory.** With the larger files the Java heap went over its warning line of 188 MB (189 in Balanced, 194 in Full, end of turn 282). All models used to be held in memory, packed. Now each stays in its file until it is needed (`Prefabs.kt`): 186 and 187 MB, and 63 instead of 68 in an early game. From a jar, where there is no file to go back to, they are held as before.

What it costs on the phone in time is not known: nothing of this has run there.

Triangles of each model, near by / far away:

| | cottage | house | courtyard | villa | row | tenement | wall | tower | gate | palace |
|---|---|---|---|---|---|---|---|---|---|---|
| Mediterranean | 1,562 / 112 | 1,017 / 120 | 2,498 / 401 | 1,939 / 253 | 1,628 / 198 | 1,089 / 154 | 763 / 52 | 1,620 / 112 | 3,923 / 352 | 6,522 / 919 |
| NorthEurope | 1,611 / 110 | 2,411 / 229 | 4,709 / 361 | 1,742 / 53 | 2,980 / 222 | 1,764 / 124 | 635 / 72 | 992 / 203 | 2,785 / 532 | 7,968 / 624 |
| EastEurope | 1,234 / 48 | 1,462 / 100 | 4,301 / 303 | 2,375 / 132 | 2,239 / 140 | 1,751 / 120 | 1,372 / 110 | 972 / 124 | 2,582 / 426 | 7,896 / 1027 |
| Egypt | 948 / 74 | 1,626 / 164 | 2,320 / 376 | 2,126 / 250 | 2,599 / 200 | 1,698 / 133 | 585 / 27 | 1,156 / 88 | 812 / 320 | 8,077 / 1343 |
| NearEast | 975 / 56 | 2,115 / 100 | 2,252 / 136 | 2,354 / 118 | 2,112 / 78 | 1,670 / 52 | 543 / 16 | 1,494 / 24 | 3,318 / 106 | 5,538 / 174 |
| EastAsia | 1,239 / 160 | 1,687 / 128 | 6,103 / 525 | 2,035 / 180 | 2,378 / 154 | 2,020 / 170 | 840 / 38 | 800 / 186 | 1,548 / 370 | 6,308 / 984 |
| SouthAsia | 945 / 85 | 1,676 / 163 | 2,223 / 228 | 974 / 78 | 1,576 / 156 | 991 / 78 | 1,522 / 32 | 1,304 / 148 | 3,201 / 424 | 5,521 / 799 |
| Steppe | 897 / 84 | 977 / 78 | 4,029 / 306 | 1,850 / 104 | 2,695 / 172 | 1,752 / 138 | 976 / 76 | 474 / 188 | 1,657 / 584 | 8,955 / 970 |
| SubSaharan | 1,365 / 113 | 2,270 / 136 | 3,636 / 306 | 1,512 / 229 | 2,136 / 169 | 1,382 / 52 | 472 / 16 | 382 / 24 | 1,136 / 72 | 7,107 / 763 |
| America | 1,455 / 52 | 2,496 / 108 | 2,902 / 132 | 1,923 / 146 | 2,282 / 130 | 1,699 / 92 | 1,278 / 36 | 1,107 / 100 | 2,862 / 336 | 5,804 / 254 |
| NorthAmerica | 1,056 / 98 | 1,430 / 68 | 3,278 / 280 | 1,451 / 170 | 2,279 / 178 | 2,290 / 82 | 648 / 72 | 644 / 224 | 1,543 / 540 | 6,281 / 460 |
| Mesoamerica | 1,034 / 130 | 2,040 / 260 | 3,113 / 400 | 1,065 / 130 | 1,885 / 115 | 1,485 / 52 | 1,345 / 36 | 502 / 96 | 1,134 / 226 | 4,449 / 492 |
| Andes | 773 / 24 | 1,149 / 61 | 2,504 / 82 | 1,033 / 52 | 1,263 / 48 | 696 / 26 | 342 / 10 | 1,034 / 34 | 1,595 / 72 | 4,443 / 148 |
| Oceania | 717 / 68 | 1,250 / 202 | 4,346 / 675 | 1,694 / 218 | 2,037 / 138 | 1,739 / 200 | 836 / 72 | 899 / 204 | 2,867 / 704 | 8,008 / 1500 |

<details><summary>Improvements of the land, squares, building sites</summary>

America/barn@0 2,110 / 81; America/byre@0 1,839 / 101; America/fold@0 1,317 / 97; America/lodge@0 4,268 / 141; Andes/barn@0 2,439 / 103; Andes/byre@0 1,595 / 107; Andes/fold@0 1,122 / 109; EastAsia/barn@0 1,805 / 192; EastAsia/byre@0 1,545 / 107; EastAsia/fold@0 1,349 / 95; EastEurope/barn@0 2,518 / 165; EastEurope/byre@0 1,822 / 101; EastEurope/fold@0 1,348 / 97; Egypt/barn@0 2,109 / 95; Egypt/byre@0 1,524 / 107; Egypt/fold@0 1,069 / 109; Mediterranean/barn@0 2,303 / 158; Mediterranean/byre@0 1,562 / 107; Mediterranean/fold@0 1,122 / 109; Mesoamerica/barn@0 1,933 / 213; Mesoamerica/byre@0 1,449 / 101; Mesoamerica/fold@0 1,724 / 133; Mesoamerica/lodge@0 2,752 / 129; NearEast/barn@0 2,094 / 94; NearEast/byre@0 1,556 / 107; NearEast/fold@0 1,069 / 109; NorthAmerica/barn@0 1,234 / 73; NorthAmerica/byre@0 1,399 / 101; NorthAmerica/fold@0 1,348 / 97; NorthAmerica/lodge@0 3,287 / 105; NorthEurope/barn@0 2,062 / 242; NorthEurope/byre@0 1,409 / 101; NorthEurope/fold@0 1,331 / 95; Oceania/barn@0 2,022 / 233; Oceania/byre@0 1,438 / 101; Oceania/fold@0 1,721 / 133; Oceania/lodge@0 2,789 / 129; SouthAsia/barn@0 2,237 / 282; SouthAsia/byre@0 1,581 / 107; SouthAsia/fold@0 1,336 / 95; SouthAsia/lodge@0 2,795 / 129; Steppe/barn@0 1,328 / 97; Steppe/fold@0 1,403 / 97; Steppe/lodge@0 3,499 / 185; SubSaharan/barn@0 2,122 / 265; SubSaharan/byre@0 1,563 / 107; SubSaharan/fold@0 1,879 / 133; SubSaharan/lodge@0 2,761 / 129; barn@0 2,062 / 242; byre@0 1,425 / 101; catch@0 822 / 76; diggings@0 1,860 / 200; fisher@0 600 / 96; fold@0 1,332 / 95; fort@0 4,758 / 365; haystack@0 196 / 50; lodge@0 4,344 / 141; logs@0 467 / 112; material@0 814 / 243; mine@0 3,486 / 248; quarry@0 4,302 / 348; racks@0 405 / 2; shaft@0 773 / 36; stooks@0 657 / 100; threshing@0 1,017 / 20; trough@0 99 / 18; wagon@0 298 / 10; well@0 683 / 220.

America/monument@0 1,149 / 489; Andes/monument@0 779 / 65; EastAsia/monument@0 779 / 65; Egypt/monument@0 960 / 73; Mesoamerica/monument@0 779 / 65; NearEast/monument@0 779 / 65; NorthAmerica/monument@0 1,851 / 80; Oceania/monument@0 1,851 / 80; SouthAsia/monument@0 779 / 65; SubSaharan/monument@0 1,851 / 80; common/granary@0 3,240 / 244; common/monument@0 1,460 / 221; touch/bazaar@0 2,489 / 230; touch/fountain@0 1,661 / 205; touch/garden@0 2,037 / 407; touch/graveyard@0 794 / 205; touch/park@0 2,037 / 407; touch/shrine@0 794 / 205; touch/stage@0 1,460 / 221; touch/stalls@0 2,489 / 230; touch/watchtower@0 986 / 203; touch/well@0 1,661 / 205; life/scaffold 494 / 24; life/pile 739 / 167; life/pegs 291 / 84.

</details>

## Modelled in Blender, from now on

The owner asked for models made in Blender, not for generated ones. Everything in this document up to here was written as vertices in Python; it is replaced family by family. How it works: `tools/buildings3d/README.md`, "Modelled in Blender".

Models by the era they are for ("`what@4`" is used from era 4 on, `@0` in the first alone):

| | All | Made in Blender | Still generated |
|---|---|---|---|
| First era alone (`@0`) | 231 | **92** | 139 |
| Classical era alone (`@=1`) | 253 | **253** | 0 |
| From the first era on, and without an era | 599 | **104** | 495 |
| From era 1 | 36 | 0 | 36 |
| From era 2 / 3 / 4 | 71 / 29 / 119 | **1 / 2 / 2** | 70 / 27 / 117 |
| From era 5 / 6 / 7 / 8 | 25 / 58 / 5 / 2 | **0 / 1 / 0 / 0** | 25 / 57 / 5 / 2 |
| **Together** | **1,428** | **455** | **973** |

Done: the Classical era whole. Of the first era, houses, wall, tower, gate, platform and palace of eight cultures (Rome, northern Europe, Egypt, China, eastern Europe, the steppe, the Haudenosaunee, Oceania), and what stands between the houses. Of every age: parks, ponds, fountains, monuments, shrines and watchtowers, rows of crops, orchard, ships, landing stage, lighthouses, stores. Generated: the first era of Persia, India, Aksum, America, Mesoamerica and the Andes, which look plain next to the others; on the land all of the first era, and mines, quarries, camps and lumber mills of every era (barns, byres, farmhouses, forts and trading posts of the Classical era are of Blender); the civic buildings that no culture has of its own; all houses from the medieval era on.

### Rome, the proof

| | |
|---|---|
| High-poly, game model, its wires, from afar | [ten models](screenshots/buildings/blender/rome-models.jpg) |
| What Cycles has baked: shade, wear, both on the colour | [ten models](screenshots/buildings/blender/rome-bakes.jpg) |
| In the game, generated and in Blender, zoom 3.5 and 1 | [pairs](screenshots/buildings/blender/rome-in-game.jpg) |
| Next to Mount Fuji, and with the materials at zoom 7 | [four](screenshots/buildings/blender/rome-next-to-fuji.jpg) |
| The other four towns at zoom 7, with the materials | [six](screenshots/buildings/blender/towns-zoom-7.jpg) |

| Triangles, near / far | hut | house | tuff wall | tower | gate | temple | palace | platform | smith | fold | well |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Rome | 1,872 / 177 | 1,405 / 224 | 861 / 82 | 1,646 / 134 | 4,244 / 528 | 4,904 / 709 | 7,870 / 1,273 | 2,260 / 263 | 1,885 / 341 | 2,744 / 654 | 2,227 / 324 |

**How they are made.** Bevels, booleans for doors and windows, solidified roof edges, lathes, crooked trunks, displacement; thatch in courses with cut edges, and single stalks on the high-poly; animals from a skeleton with Blender's Skin, remeshed and thinned out. Corners are painted: rain splashes at the foot of walls, moss, streaks, each board and trunk in its own tone.

**What is baked.** From the high-poly to the game model, "selected to active": the sky each corner sees, and Pointiness, which makes edges paler and hollows darker. Where light changes within a large face, as on a roof under a ridge, an edge is cut in two, for at most a fifth more triangles.

**What is not, and why.** No normal or colour maps of their own. Blender bakes them without trouble; the game has no place for them. Buildings share their textures, and a map for each of 1,428 models is out of reach for memory. The relief of tiles, stone and thatch comes from the patches of `claude/pbr-foundation`, themselves modelled and baked in Blender.

**With those materials.** Tried in a checkout with `claude/pbr-foundation` and `claude/unit-models` merged in: strips and slots are understood as they are, nothing had to be changed in `materials.py`. This is what the towns lacked most: roofs get real pan tiles, walls real stones.

**At zoom 7** (`claude/unit-models` lets one pinch in that far). In those pictures the corners of the near models hardly show, so there is no third, finer level: with one town on the screen it would cost memory and show nothing. What does not hold at 7 are things that are still generated: blurred patches of fields before the walls, and where a wall is squeezed into a short gap beside a gate its stones are narrow.

**Next to Fuji.** With the materials, houses and walls bear comparison, in outline and in surface. What does not: six houses come back in every town; people and animals in the yards are simple; the fields around the town.

**Cost.** All models together 964,608 triangles near and 228,285 far; `Buildings.bin` 7.8 MB, `Works.bin` 2.6 MB. The five families have 18% more triangles than at 9f8b6394, for the cuts where light changes. Textures: none added. In the benchmark, landscape and Balanced, the early game draws 318,837 triangles (limit 475,000; 314,076 with the generated Classical era, before the yards were modelled in Blender), the late game at most 1,102,199 (1,104,799).

**Single stalks are for pictures only.** Baked from, they made roofs nearly black: between stalks it is dark. **The far models** are built by the same functions with fewer parts, not by decimation: at 100 to 700 triangles a decimated roof lost its corners first.

## The second era: Classical, in Blender

![Rome, England, Russia, Egypt, Persia, China, India, Mongolia](screenshots/buildings/blender/classical-towns-1.jpg)
![Ethiopia, Aztecs, Inca, Haudenosaunee, Polynesia, America](screenshots/buildings/blender/classical-towns-2.jpg)

*In the game at zoom 7, twice as close as a player comes today; `claude/unit-models` will allow it.*

The generated one was taken out. Its place was taken culture by culture by models made in Blender, and all fourteen have it now: `Culture/palace@=1` switches it on (`CulturalModels.hasClassical`), and with it houses closer together, yards, ground by culture (`CLASSICAL_GROUND`), stones in the streets only around the Mediterranean. Names with `@=1` are for that era alone. `tools/buildings3d/classical.py` stays as a plan with measures, `SHIPPED = False`.

| File in `studio/` | Town | What it is recognised by |
|---|---|---|
| `urbs.py` | Rome | red tiles, white walls with a red foot, courts, flats over shops |
| `oppidum.py` | northern Europe | white panels between oak, thatch, walls of stone with beam ends |
| `gelon.py` | eastern Europe | a city all of wood: logs below, white rooms above, roofs of split boards, a wooden Greek temple, felt wagons, gold stags |
| `ptolemy.py` | Egypt | tall houses of mud brick, pylons |
| `parthia.py` | Persia | vaults open to a court, blue bands |
| `han.py` | China | grey swept roofs, red posts, towers in storeys |
| `sanchi.py` | India | barrel roofs with horseshoe ends, railed galleries, white walls with stepped battlements, the stupa |
| `aksum.py` | Africa south of the Sahara | stone and timber in turns, round beam ends, stelae, round houses |
| `teotihuacan.py` | Mesoamerica | white stucco with a red foot, slope and panel, steps on the roofs |
| `moche.py` | Andes | painted friezes on adobe, ramps, clubs along the ridge |
| `ordu.py` | the steppe | white and grey felt, carts, a hall with Chinese tiles |
| `ganondagan.py` | Haudenosaunee | longhouses under sheets of bark, leaning palisades, the tree of peace |
| `marae.py` | Oceania | oval roofs on posts, platforms of lava, carved posts, canoes with a sail |
| `williamsburg.py` | America | clapboard and brick, chimneys, pales, a state house |

The tents, longhouses and oval houses are used in later eras as well, as the generated ones were, and the palaces, walls, towers and gates of those three peoples serve the first era too.

`plazas.py` has what stands between the houses in every age: park, garden, pond, fountain, graveyard, shrine, palms, theatre, watchtower, column, arch, colonnade, obelisks, and the landmarks and monuments of each people.

`places.py` has a shrine of its own for 13 cultures and a watchtower for 12, stelae for Mesoamerica, and library and granary for the steppe, the Haudenosaunee and Oceania. `touch/<Culture>/<name>` goes before `touch/<name>`. Until then a Roman shrine and a tower with red tiles stood everywhere.

`plots.py` has rows of grain, cabbages and beans, turned earth and fruit trees. `CityBuilder.field` lays them over tilled earth before the walls, each row at the height of the ground under it; before, these were blurred strips of a texture. From afar a row is 8 triangles, in the colour of what grows there. Where the ground is uneven the strip stays, which bends with it.

`harbour.py` has the merchant ships of five ages (a round ship for grain, a cog, a fluyt, a paddle steamer, a freighter), the landing stage, two lighthouses and two stores. Stores stand behind the quay since then, where houses, walls and roads leave room. Quays, moles and cranes are of `tools/ways3d`, stations of `tools/tracks3d`.

Triangles of the Classical era, near by / far away:

| | cottage | house | courtyard | villa | row | tenement | wall | tower | gate | palace | temple |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Mediterranean | 1,420 / 166 | 1,708 / 211 | 4,300 / 523 | 2,743 / 400 | 3,834 / 374 | 4,341 / 259 | 938 / 76 | 1,507 / 106 | 4,319 / 456 | 10,877 / 1604 | 4,472 / 751 |
| NorthEurope | 1,559 / 110 | 1,625 / 130 | 4,759 / 358 | 2,880 / 250 | 4,425 / 366 | 2,198 / 120 | 1,957 / 62 | 2,354 / 190 | 5,515 / 512 | 13,954 / 1022 | 3,134 / 576 |
| EastEurope | 1,501 / 66 | 2,111 / 75 | 5,066 / 310 | 3,331 / 296 | 4,980 / 263 | 2,428 / 128 | 1,288 / 120 | 1,174 / 154 | 3,155 / 494 | 13,293 / 1347 | 4,201 / 651 |
| Egypt | 1,271 / 154 | 1,819 / 198 | 4,256 / 639 | 2,973 / 503 | 3,405 / 391 | 3,205 / 324 | 532 / 55 | 744 / 164 | 1,018 / 256 | 8,015 / 1395 | 2,907 / 774 |
| NearEast | 1,300 / 156 | 1,759 / 248 | 3,140 / 554 | 1,513 / 201 | 2,427 / 381 | 2,943 / 300 | 594 / 44 | 930 / 184 | 3,152 / 464 | 14,700 / 2175 | 2,570 / 889 |
| EastAsia | 1,650 / 84 | 3,048 / 176 | 7,102 / 490 | 3,803 / 258 | 4,906 / 324 | 4,502 / 269 | 1,504 / 56 | 3,710 / 172 | 4,046 / 326 | 11,078 / 1715 | 3,691 / 683 |
| SouthAsia | 1,326 / 124 | 1,719 / 164 | 5,410 / 573 | 2,807 / 242 | 3,098 / 351 | 3,839 / 304 | 661 / 95 | 810 / 232 | 5,486 / 495 | 17,126 / 1848 | 5,829 / 1009 |
| Steppe | 897 / 84 | 977 / 78 | 4,029 / 306 | 1,850 / 104 | 2,695 / 172 | 1,752 / 138 | 976 / 76 | 474 / 188 | 1,657 / 584 | 11,545 / 1190 | 2,963 / 319 |
| SubSaharan | 1,175 / 154 | 1,393 / 148 | 3,897 / 471 | 2,779 / 383 | 4,168 / 485 | 3,548 / 415 | 1,470 / 132 | 1,787 / 208 | 4,247 / 548 | 16,454 / 2120 | 3,547 / 310 |
| America | 1,107 / 101 | 1,646 / 125 | 4,019 / 492 | 3,161 / 200 | 4,191 / 359 | 4,037 / 281 | 690 / 84 | 1,116 / 60 | 2,718 / 320 | 15,795 / 1524 | 3,076 / 405 |
| NorthAmerica | 1,056 / 98 | 1,430 / 68 | 3,278 / 280 | 1,451 / 170 | 2,279 / 178 | 2,290 / 82 | 676 / 68 | 644 / 224 | 1,543 / 540 | 7,086 / 656 | 2,574 / 329 |
| Mesoamerica | 1,256 / 104 | 1,700 / 242 | 3,887 / 720 | 2,288 / 320 | 4,223 / 610 | 2,820 / 453 | 723 / 90 | 1,553 / 208 | 3,882 / 512 | 12,610 / 1694 | 4,923 / 633 |
| Andes | 994 / 98 | 1,108 / 135 | 3,444 / 370 | 1,855 / 168 | 3,015 / 242 | 2,239 / 116 | 602 / 93 | 1,368 / 196 | 3,461 / 514 | 11,684 / 1022 | 3,552 / 330 |
| Oceania | 717 / 68 | 1,250 / 202 | 4,346 / 675 | 1,694 / 218 | 2,037 / 138 | 1,739 / 200 | 836 / 72 | 899 / 204 | 2,867 / 704 | 8,008 / 1500 | 3,160 / 747 |

### What they are modelled after

Form, size and colour only, as above. *In italics what no source was found for.*

- **Rome.** Insulae with shops below and flats above, balconies at Ostia, at most some 70 Roman feet; atrium with the roofs sloping inwards to a pool, peristyle with a garden behind it. *Measures and look of the walls.* [Insula](https://en.wikipedia.org/wiki/Insula_(Roman)), [Smarthistory, insula](https://smarthistory.org/roman-domestic-architecture-insula), [Smarthistory, domus](https://smarthistory.org/roman-domestic-architecture-domus), [Pompeii](https://pompeiisites.org/en/pompeii-map/analysis/roman-housing/)
- **Northern Europe.** Wall of beams and stone (murus gallicus) at Bibracte and Manching, houses of posts of 40 to 100 m2 and long houses, thatch. Temple: a square room with a walk around it, in Gaul and Britain. *The gate.* [Penn Museum](https://www.penn.museum/sites/expedition/?p=6907), [Oppidum of Manching](https://en.wikipedia.org/wiki/Oppidum_of_Manching), [Romano-Celtic temple](https://en.wikipedia.org/wiki/Romano-Celtic_temple)
- **Eastern Europe.** Gelonus, which Herodotus describes (4.108): a city of wood, its wall "high and all of wood", wooden houses, and "shrines adorned in the Greek way with statues, altars and wooden shrines", for its people were Greeks who had settled among the Budini. Perhaps it is the hillfort of Bilsk on the Vorskla, with three strongholds and ramparts of 33 km. *No building of it is known: forms, blue and red trim, white upper floors, the gold stags on gates (after Scythian goldwork) and the shape of the temple are made up. Felt wagons after Hippocrates, from general knowledge.* [Gelonus](https://en.wikipedia.org/wiki/Gelonus), [Budini](https://en.wikipedia.org/wiki/Budini), [Bilsk](https://en.wikipedia.org/wiki/Bilsk_hillfort)
- **Egypt.** Tower houses of mud brick at Karanis, with beams between the courses and small high windows. *Palace and chapel after temples with pylons, from general knowledge.* [UCL](https://www.ucl.ac.uk/museums-static/digitalegypt/karanis/house.html), [Kelsey Museum](https://exhibitions.kelsey.lsa.umich.edu/galleries/Exhibits/Karanis83/KaranisExcavation/domesticlife2.html)
- **Persia.** The Apadana: a square hall of six by six columns, porches on three sides, towers at the corners, a double stair up the terrace. Houses with a vaulted hall open to a court (iwan), as at Ashur and Hatra, and a main room under a barrel vault, as at Seleucia. Temple: a dome on four arches; *those known are Sasanian, later than this era. Battlements in steps and glazed bands.* [Apadana](https://en.wikipedia.org/wiki/Apadana), [Iwan](https://en.wikipedia.org/wiki/Iwan), [Parthian art](https://www.worldhistory.org/Parthian_Art/), [Iranica on the čahārṭāq](https://www.iranicaonline.org/articles/cahartaq/cahartaq-i-in-pre-islamic-iran/)
- **China.** Models from Han tombs: towers in storeys with eaves on brackets, galleries, lattice, walled courts. Weiyang palace on platforms of beaten earth; free-standing gate towers (que). *Grey tiles, white walls, and the round upper room of the temple, after later tales of a bright hall.* [The Met](https://www.metmuseum.org/art/collection/search/49517), [UMMA](https://umma.umich.edu/objects/model-of-a-four-storied-pavilion-1993-1-71-4/), [Weiyang Palace](https://en.wikipedia.org/wiki/Weiyang_Palace), [Que](https://en.wikipedia.org/wiki/Que_(tower))
- **India.** Towns with walls and large gates, houses of several storeys, horseshoe arches on the reliefs of Sanchi and Bharhut. Temple: the stupa of Sanchi with terrace, railing, four gates of three beams, and three parasols. Gate, galleries, barrel roofs, eight-sided bastions and stepped battlements follow the relief of the siege of Kushinagara on the southern gate of Sanchi (1st century BC) and the reconstruction Percy Brown drew from it, which is in the public domain; both were looked at, not copied. *The hall of pillars after the one found at Pataliputra, the lion pillar after those of Ashoka: general knowledge.* [relief](https://commons.wikimedia.org/wiki/File:City_of_Kushinagar_in_the_5th_century_BCE_according_to_a_1st_century_BCE_frieze_in_Sanchi_Stupa_1_Southern_Gate.jpg), [Percy Brown](https://commons.wikimedia.org/wiki/File:Conjectural_reconstruction_of_the_main_gate_of_Kusinagara_circa_500_BCE_adapted_from_a_relief_at_Sanchi.jpg), [Ancient Indian architecture](https://en.wikipedia.org/wiki/Ancient_Indian_architecture), [Rhys Davids](https://www.ibiblio.org/britishraj/RhysDavids/chapter05.html), [Sanchi](https://en.wikipedia.org/wiki/Sanchi)
- **Steppe.** Ivolga, a walled town of the Xiongnu; the hall of mud walls with Chinese tiles near Abakan. *Cairn with streamers and standing stones.* [Ivolga](https://www.ancient-history-sites.com/?p=169879), [the hall](https://historicmysteries.com/?p=33626)
- **Aksum.** Walls of stone and mud with beams between, set back in turns, rounded beam ends at the openings, stepped feet of stone, palaces of at most two storeys; round or plain houses with thatch around them. Temple: Yeha, dressed stone without mortar behind six square pillars. [The Met](https://www.metmuseum.org/en/essays/monumental-architecture-and-stelae-of-the-aksumite-empire), [Dungur](https://en.wikipedia.org/wiki/Dungur), [Yeha, UNESCO](https://whc.unesco.org/en/tentativelists/6477)
- **Mesoamerica.** Teotihuacan: compounds for many families around patios behind one thick wall, paintings, platforms of slope and panel. *That the roofs were flat and the stucco red.* [The Met](https://www.metmuseum.org/essays/teotihuacan), [Talud-tablero](https://en.wikipedia.org/wiki/Talud-tablero)
- **Andes.** Moche: platforms of adobe with painted reliefs. *Their order of colours; the houses follow the Inca yard of several one-room houses, which is later.* [Huaca de la Luna](https://en.wikipedia.org/wiki/Huaca_de_la_Luna), [Archaeology Magazine](https://archaeology.org/issues/september-october-2017/features/peru-panamarca-moche/)
- **Oceania.** Hawaiian temples: terraces of stone, tower of poles under white cloth, images of wood, altar. *The row of stone figures before the palace follows Rapa Nui, from general knowledge.* [National Park Service](https://www.nps.gov/parkhistory/online_books/kona/history7q.htm), [Heiau](https://en.wikipedia.org/wiki/Heiau)
- **America, Haudenosaunee.** *From general knowledge: a colonial town of boards and brick; for the Haudenosaunee a house on a mound and a daubed palisade, which belong to the Mississippi and not to them.* This one is a liberty and should go if it disturbs.

## What changed in code others work on

- `CityBuilder.kt`: what depends on `isFirst` (scale of houses, podium, precinct, paving), `touch()` for what stands in a town, walls in the tints of straw.
- `CityDetails.buildingSite`, `CityCondition.of`: see above. `CityLifeTest` was changed with it: it had demanded that nothing is shown before work has begun.
- `Prefabs.kt`: models are read from the file when they are first needed, and no more than 12 MB of them are kept unpacked.
- `Works.kt`: `firstMine`, camps, forts and hamlets of the first era; straw on whatever is named `@0`. `WorkModels.kt`: `what@0` for the first era alone. `Fields.kt`: yards of the first era larger by a quarter.

- Town edges (`claude/continuity`), two small things: pieces of wall overlap at corners without a tower (`walls`), and the place before a gate without a road is of earth in the first era (`Roads.forecourt`).
- `Map3DScene.chooseDetailed`: how near a part of the map is goes by its cities, not by its edge. A town at the border of two parts was drawn in its simple form while the player looked straight at it, because the part next to it, with a town seven tiles away, had been given all the triangles there are for details. Seen with Persia.
- `tools/buildings3d/materials.py` and the atlas of materials: patches `straw-laid` and `wood-laid`, for straw and for single beams and boards. Before, planks were drawn across every log.
- Second era: `CulturalModels.hasClassical` decides, for each culture, in `CityBuilder`, `Works`, `Fields` and `WorkModels`. All have one now.

## Checked

`scripts/preflight.sh` on commit 4a094072b (Classical era, plots, harbours and squares in Blender, `claude/nifty-feynman-tzh6tc` at bf34cd3b3 merged), in a clean checkout, 2 January 2027: READY, exit code 0. 1,872 unit tests, none failed but `LocalModTransferServerTest`, which depends on the machine; RoboVM knows all that is used; nothing grows with every round; 115 of 115 shaders. The benchmark is within all limits, with warnings in four scenes:

- `strike` in Economy, landscape: 896,268 triangles, warning at 881,700, limit 1,006,250. Without these models 870,841.
- `stress` in Balanced and Full, landscape, and in Full, portrait: 34, 37 and 35 changes of texture, each a little over its warning level, none over its limit. In landscape the merged branch had the same without these models (33 and 37).

Heap in turn 282: 183.8 MB in Balanced and 182.2 in Full (warning at 188). The run before, on 2d921e003, had 12 scenes with warnings, and 188.8 MB; the leaner distant forms and the limit for unpacked models came of it. Not checked: the native build, MetalANGLE, and speed, memory and heat of a phone.

`scripts/preflight.sh` on commit 1b4d6b8a (Rome and four more towns in Blender, no Classical era, `claude/continuity` merged), in a clean checkout, 1 January 2027: READY, exit code 0. 1,854 unit tests, none failed but `LocalModTransferServerTest`, which depends on the machine; RoboVM knows all that is used; benchmark in landscape and portrait without a warning; nothing grows with every round; 67 of 67 shaders. Heap at most 181.5 MB in Balanced and 182.2 MB in Full, both in turn 282 (warning at 188). Only documents were changed after that commit. Not checked: the native build, MetalANGLE, and speed, memory and heat of a phone; and the merge with the materials, which was compiled and looked at, not tested.

Before that, `scripts/preflight.sh` on commit e628d72, in a clean checkout, 1 January 2027: READY, exit code 0. 1,843 unit tests, none failed but `LocalModTransferServerTest`, which depends on the machine; RoboVM knows all that is used; benchmark in landscape and portrait without a warning; nothing left behind after four rounds; 67 of 67 shaders. Not checked: the native build, MetalANGLE, and speed, memory and heat of a phone.
