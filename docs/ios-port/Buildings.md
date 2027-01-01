# Buildings, city by city and field by field

The owner, about the remodelled Mount Fuji: "That's the kind of quality I'm looking for across the board with our 3D models, and I don't just mean for wonders. I mean this for all models in the game including buildings, troops, etc."

Made by `tools/buildings3d` (see its README). Pictures: `screenshots/buildings/`, taken in the simulator on Linux in Balanced at 2622 x 1206, which are the pixels of an iPhone 16 Pro. **None of it has been seen on a phone.**

## What there is, and in which order it is done

897 models before this began, most of them boxes with a pitched roof. Worst first, weighted by how often they are on the screen. [How some of them look: four cultures, thirteen kinds](screenshots/buildings/later-eras-before.jpg).

| | Models | Triangles near by, before | State |
|---|---|---|---|
| Houses, 6 plans in each of 14 cultures | 181 | 42 to 448 | **first and Classical era done**; later eras not |
| Walls, towers, gates | 51 | 76 to 954 | **first and Classical era done** |
| Palaces | 23 | 250 to 3,002 | **first and Classical era done** |
| Farms, pastures, camps, mines, quarries | part of 384 | 10 to 2,396 | **first and Classical era done**, also forts and building sites; the fields themselves not |
| Plantations, lumber mills, trading posts, fishing boats | part of 384 | 10 to 2,143 | of the first era only boats, weirs, carts, logs; rows of plants and the stalls of the trading post are old |
| Squares, wells, shrines, stalls, towers in the town | 56 | 24 to 2,289 | **first era done** |
| Scaffold and supplies | 20 (all that moves or comes and goes in a city) | 20 to 286 | **done for eras 0 to 4** |
| Temples, markets, libraries, granaries, monuments | 73 | 24 to 1,057 | granary and monument of the first era; market, library, granary and temple of the Classical era; **the rest not** |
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
| Triangles of all models, near by / far away | 424,860 / 172,599 | 867,226 / 203,628 |
| `Buildings.bin` and `Works.bin`, in the app | 3.8 MB | 7.6 MB |
| Textures | 1.65 MB in the app | **the same file**: not one byte of texture more |
| Draw calls | | none more: everything is in the same meshes as before |
| Scene `early`, triangles, Economy / Balanced / Full | 151,000 / 297,000 / 422,000 (detail pass 2) | 166,000 / 314,000 / 447,000 |

Most of these models are drawn in the first era only. Two things reach further: the scaffold, and the houses of the Steppe, of Africa south of the Sahara, of Oceania and of the Haudenosaunee, who keep their tents and huts in later eras. Their later towns are heavier by that, and no scene of the benchmark was checked for having one. No pass over the screen was added. An improvement stays below the limit of 8,000 triangles that the tests demand (most: camp 7,530, pasture 7,045, farm 7,036); the first drafts of camp, fort, pasture and trading post did not and were made lighter.

**Memory.** With the larger files the Java heap went over its warning line of 188 MB (189 in Balanced, 194 in Full, end of turn 282). All models used to be held in memory, packed. Now each stays in its file until it is needed (`Prefabs.kt`): 186 and 187 MB, and 63 instead of 68 in an early game. From a jar, where there is no file to go back to, they are held as before.

What it costs on the phone in time is not known: nothing of this has run there.

Triangles of each model, near by / far away:

| | cottage | house | courtyard | villa | row | tenement | wall | tower | gate | palace |
|---|---|---|---|---|---|---|---|---|---|---|
| Mediterranean | 1,519 / 52 | 2,079 / 104 | 1,412 / 118 | 659 / 50 | 672 / 52 | 816 / 48 | 587 / 20 | 884 / 42 | 2,216 / 138 | 4,406 / 753 |
| NorthEurope | 1,110 / 53 | 1,122 / 53 | 2,177 / 163 | 1,105 / 65 | 2,194 / 192 | 1,101 / 53 | 1,278 / 36 | 1,107 / 100 | 2,862 / 336 | 4,839 / 166 |
| EastEurope | 1,325 / 26 | 1,913 / 84 | 3,358 / 170 | 1,767 / 120 | 2,885 / 78 | 1,491 / 40 | 1,847 / 54 | 2,074 / 84 | 4,257 / 190 | 6,717 / 260 |
| Egypt | 1,009 / 44 | 1,686 / 70 | 2,656 / 188 | 2,012 / 250 | 2,654 / 104 | 1,783 / 70 | 385 / 16 | 938 / 24 | 2,108 / 128 | 7,554 / 714 |
| NearEast | 975 / 56 | 2,115 / 100 | 2,252 / 136 | 2,354 / 118 | 2,112 / 78 | 1,670 / 52 | 543 / 16 | 1,494 / 24 | 3,318 / 106 | 5,538 / 174 |
| EastAsia | 1,047 / 60 | 1,151 / 84 | 2,869 / 268 | 1,190 / 84 | 1,243 / 84 | 1,136 / 84 | 1,441 / 16 | 682 / 130 | 986 / 160 | 4,718 / 610 |
| SouthAsia | 945 / 85 | 1,676 / 163 | 2,223 / 228 | 974 / 78 | 1,576 / 156 | 991 / 78 | 1,522 / 32 | 1,304 / 148 | 3,201 / 424 | 5,521 / 799 |
| Steppe | 1,092 / 64 | 1,718 / 128 | 2,500 / 192 | 1,374 / 64 | 1,604 / 128 | 1,444 / 64 | 1,293 / 32 | 1,107 / 100 | 2,862 / 336 | 6,676 / 462 |
| SubSaharan | 1,365 / 113 | 2,270 / 136 | 3,636 / 306 | 1,512 / 229 | 2,136 / 169 | 1,382 / 52 | 472 / 16 | 382 / 24 | 1,136 / 72 | 7,107 / 763 |
| America | 1,455 / 52 | 2,496 / 108 | 2,902 / 132 | 1,923 / 146 | 2,282 / 130 | 1,699 / 92 | 1,278 / 36 | 1,107 / 100 | 2,862 / 336 | 5,804 / 254 |
| NorthAmerica | 802 / 16 | 1,186 / 16 | 1,925 / 107 | 1,202 / 16 | 1,696 / 32 | 1,157 / 16 | 2,891 / 40 | 1,107 / 100 | 2,862 / 336 | 4,791 / 84 |
| Mesoamerica | 1,034 / 130 | 2,040 / 260 | 3,113 / 400 | 1,065 / 130 | 1,885 / 115 | 1,485 / 52 | 1,345 / 36 | 502 / 96 | 1,134 / 226 | 4,449 / 492 |
| Andes | 773 / 24 | 1,149 / 61 | 2,504 / 82 | 1,033 / 52 | 1,263 / 48 | 696 / 26 | 342 / 10 | 1,034 / 34 | 1,595 / 72 | 4,443 / 148 |
| Oceania | 1,291 / 164 | 2,447 / 326 | 2,636 / 326 | 1,310 / 162 | 2,367 / 326 | 1,532 / 164 | 1,491 / 32 | 1,107 / 100 | 2,862 / 336 | 7,107 / 738 |

<details><summary>Improvements of the land, squares, building sites</summary>

America/barn@0 2,110 / 81; America/byre@0 1,839 / 101; America/fold@0 1,317 / 97; America/lodge@0 4,268 / 141; Andes/barn@0 2,439 / 103; Andes/byre@0 1,595 / 107; Andes/fold@0 1,122 / 109; EastAsia/barn@0 1,805 / 192; EastAsia/byre@0 1,545 / 107; EastAsia/fold@0 1,349 / 95; EastEurope/barn@0 2,518 / 165; EastEurope/byre@0 1,822 / 101; EastEurope/fold@0 1,348 / 97; Egypt/barn@0 2,109 / 95; Egypt/byre@0 1,524 / 107; Egypt/fold@0 1,069 / 109; Mediterranean/barn@0 2,303 / 158; Mediterranean/byre@0 1,562 / 107; Mediterranean/fold@0 1,122 / 109; Mesoamerica/barn@0 1,933 / 213; Mesoamerica/byre@0 1,449 / 101; Mesoamerica/fold@0 1,724 / 133; Mesoamerica/lodge@0 2,752 / 129; NearEast/barn@0 2,094 / 94; NearEast/byre@0 1,556 / 107; NearEast/fold@0 1,069 / 109; NorthAmerica/barn@0 1,234 / 73; NorthAmerica/byre@0 1,399 / 101; NorthAmerica/fold@0 1,348 / 97; NorthAmerica/lodge@0 3,287 / 105; NorthEurope/barn@0 2,062 / 242; NorthEurope/byre@0 1,409 / 101; NorthEurope/fold@0 1,331 / 95; Oceania/barn@0 2,022 / 233; Oceania/byre@0 1,438 / 101; Oceania/fold@0 1,721 / 133; Oceania/lodge@0 2,789 / 129; SouthAsia/barn@0 2,237 / 282; SouthAsia/byre@0 1,581 / 107; SouthAsia/fold@0 1,336 / 95; SouthAsia/lodge@0 2,795 / 129; Steppe/barn@0 1,328 / 97; Steppe/fold@0 1,403 / 97; Steppe/lodge@0 3,499 / 185; SubSaharan/barn@0 2,122 / 265; SubSaharan/byre@0 1,563 / 107; SubSaharan/fold@0 1,879 / 133; SubSaharan/lodge@0 2,761 / 129; barn@0 2,062 / 242; byre@0 1,425 / 101; catch@0 822 / 76; diggings@0 1,860 / 200; fisher@0 600 / 96; fold@0 1,332 / 95; fort@0 4,758 / 365; haystack@0 196 / 50; lodge@0 4,344 / 141; logs@0 467 / 112; material@0 814 / 243; mine@0 3,486 / 248; quarry@0 4,302 / 348; racks@0 405 / 2; shaft@0 773 / 36; stooks@0 657 / 100; threshing@0 1,017 / 20; trough@0 99 / 18; wagon@0 298 / 10; well@0 683 / 220.

America/monument@0 1,149 / 489; Andes/monument@0 779 / 65; EastAsia/monument@0 779 / 65; Egypt/monument@0 960 / 73; Mesoamerica/monument@0 779 / 65; NearEast/monument@0 779 / 65; NorthAmerica/monument@0 1,851 / 80; Oceania/monument@0 1,851 / 80; SouthAsia/monument@0 779 / 65; SubSaharan/monument@0 1,851 / 80; common/granary@0 3,240 / 244; common/monument@0 1,327 / 199; touch/bazaar@0 1,663 / 113; touch/fountain@0 1,198 / 225; touch/garden@0 1,812 / 261; touch/graveyard@0 957 / 177; touch/park@0 1,788 / 261; touch/shrine@0 957 / 177; touch/stage@0 1,327 / 199; touch/stalls@0 1,663 / 113; touch/watchtower@0 1,113 / 100; touch/well@0 1,198 / 225; life/scaffold 494 / 24; life/pile 739 / 167; life/pegs 291 / 84.

</details>

## Modelled in Blender, from now on

The owner asked for models made in Blender, not for generated ones. Everything in this document up to here was written as vertices in Python; it is replaced family by family. How it works: `tools/buildings3d/README.md`, "Modelled in Blender".

| | All models | Made in Blender | Still generated |
|---|---|---|---|
| First era (`@0`) | 230 | **55** | 175 |
| Classical era (`@=1`) | 219 | 0 | 219 |
| Everything else, older than this work | 877 | 0 | 877 |

Done: houses, walls, tower, gate, platform and palace of the first era of northern Europe, Rome, Egypt, China and eastern Europe. To do next: the other nine cultures of that era, the yards, squares and the land, then the Classical era.

| | |
|---|---|
| The five towns, closest zoom, generated and in Blender | [pairs](screenshots/buildings/blender/five-towns.jpg) |
| From the usual distance; "before" is the version merged on 1 January | [pairs](screenshots/buildings/blender/five-towns-usual.jpg) |
| High-poly, game model, its wires, and from afar | [ten models](screenshots/buildings/blender/high-near-wire-far.jpg) |
| Next to Mount Fuji | [four](screenshots/buildings/blender/next-to-fuji.jpg) |

**How they are made.** Bevels, booleans for doors and windows, solidified roof edges, lathes, crooked trunks, displacement; thatch in courses with cut edges, and single stalks on the high-poly. Corners are painted: rain splashes at the foot of walls, moss, streaks, each board and trunk in its own tone. Cycles bakes the sky that each corner of the game's model sees, from the high-poly.

**What is not done, and why**

- **No normal maps, curvature or colour maps of their own.** Nothing stops Blender from baking them; the game has no place for them. All buildings share one texture, which is full, and a map for each of 1,326 models is out of reach for memory. What Cycles bakes goes into the corners. The relief of thatch, stone and tiles has to come from the shared patches of `claude/pbr-foundation`, which are modelled and baked in Blender; these models keep the names of strips and slots it goes by, and have not been seen together with it yet.
- **Single stalks are for pictures only.** Baked from, they made roofs nearly black: between stalks it is dark.
- **The far models** are built by the same functions with fewer parts, not by decimation: at 100 to 700 triangles a decimated roof lost its corners first.

**Next to Fuji.** The outlines now bear comparison: thatch has thickness and courses, walls have soft corners, trunks are single trunks. Three things do not: surfaces close up are as soft as before (48 pixels for a roof); the same six houses come back in every town; the yards, wells and fields between the new houses are old and look it.

**Cost.** Near by, these 55 have about as many triangles as those they replace: a house 1,100 to 5,300, a palace 6,200 to 11,100. All models together now 1,356,947 near and 254,710 far; `Buildings.bin` 9.3 MB, `Works.bin` 3.6 MB, which makes the app larger by 5 MB than before the Classical era. Textures: none added.

## The second era: Classical

| | |
|---|---|
| Capitals with walls, 14 cultures, closest zoom | [1](screenshots/buildings/classical-1.jpg), [2](screenshots/buildings/classical-2.jpg), [3](screenshots/buildings/classical-3.jpg) |
| From the usual distance (zoom 1) | [pairs](screenshots/buildings/classical-usual-view.jpg) |
| Towns without walls or palace, with market, library, granary and temple | [eight](screenshots/buildings/classical-towns.jpg) |
| The land | [pairs](screenshots/buildings/classical-land.jpg) |
| Turntables | [palaces](screenshots/buildings/classical-palaces.gif), [houses](screenshots/buildings/classical-houses.gif), [temples](screenshots/buildings/classical-temples.gif) |

`tools/buildings3d/classical.py`. A `Kit` says how a culture builds (walls, roof, trim, bands, beams, what stands in a yard); plans, walls, halls, farms and forts are made from it, and what makes a culture known is modelled for it alone: atrium house and insula, long house and round house, white tower houses of the Nile, iwan court, watchtower of the Han, town houses with horseshoe gables, houses on stepped feet, compounds around patios, kancha. Palaces and temples are composed one by one. The Steppe, the Haudenosaunee and Oceania keep the houses of the first era and get walls, palace, temple and market.

**Names.** `what@=1` is for era 1 alone, so the Middle Ages and everything later look as they did. Looked up first (`CulturalModels`, `WorkModels`).

**What goes with it in `CityBuilder`** (`isEarly`, eras 0 and 1): houses closer together, yards, palaces on a ground of their own in place of white podium and carpets. Stones in the streets only in the Mediterranean; grass between the houses where it rains (`GREEN_TOWNS`); no paved avenue and no marble fountain in `SIMPLE_TOWNS`. Ground by culture in `CLASSICAL_GROUND`.

**The land.** Farmstead, stable, fort and trading post for eleven cultures. Mine, quarry, camp, folds, stacks and wells of the first era stay in use for one era more (`WorkModels.KEPT`): the work was still done by hand, and the older models that stood there were much poorer.

### Can it be read

The rule of `PBR-materials.md` ("Towns that can be read"): roof at least L* 38, street 42, and the two apart by 10 in L* or 15 in CIE76. One patch of 20 x 16 pixels each, closest zoom, Balanced, in the simulator:

| | Roof L* | Street L* | Apart, L* | CIE76 |
|---|---|---|---|---|
| Rome | 40 | 69 | 29 | 40 |
| Beijing | 48 (22 in the first draft) | 58 | 11 | 36 |
| London | 62 | 44 | 18 | 19 |
| Moscow | 67 | 47 | 21 | 26 |
| Persepolis | 64 | 54 | 10 | 17 |
| Thebes | 69 | 58 | 11 | 14 |

A patch says little about a whole town, and the patches were chosen by hand on open ground and on a large roof. The other eight were only looked at.

### Next to Mount Fuji

| | Strong | Weak |
|---|---|---|
| Towns | Full; each of the 14 known by its plan, roofs, walls and ground, also from afar | Streets still wander: no grid in a Roman or a Chinese town |
| Houses | Galleries, shops with awnings, atrium with its pool, things lying on flat roofs | Cottage, house and villa share three plans across the cultures with a kit; only materials, roofs and details differ there |
| Palaces | The best of it: each a place with courts, people and banners | From the usual distance less of the nation's colour than before, when whole roofs and carpets were painted in it: now only banners and hangings. The hall in Beijing is grey as the houses around it, known by size and terraces |
| Walls | Stones, beams in the stone, putlogs, bands of paint | Towers at equal distance, all of one culture alike |
| Temples | Thirteen in place of a chapel for four peoples and a mosque in the Classical era | The Mediterranean one is the old model |
| The land | Forts and trading posts can be told apart by culture | Fields, plantations and the lumber mill are the old ones and now clearly the weakest thing beside a town |

### What they are modelled after

Form, size and colour only, as above. *In italics what no source was found for.*

- **Rome.** Insulae with shops below and flats above, balconies at Ostia, at most some 70 Roman feet; atrium with the roofs sloping inwards to a pool, peristyle with a garden behind it. *Measures and look of the walls.* [Insula](https://en.wikipedia.org/wiki/Insula_(Roman)), [Smarthistory, insula](https://smarthistory.org/roman-domestic-architecture-insula), [Smarthistory, domus](https://smarthistory.org/roman-domestic-architecture-domus), [Pompeii](https://pompeiisites.org/en/pompeii-map/analysis/roman-housing/)
- **Northern Europe.** Wall of beams and stone (murus gallicus) at Bibracte and Manching, houses of posts of 40 to 100 m2 and long houses, thatch. Temple: a square room with a walk around it, in Gaul and Britain. *The gate.* [Penn Museum](https://www.penn.museum/sites/expedition/?p=6907), [Oppidum of Manching](https://en.wikipedia.org/wiki/Oppidum_of_Manching), [Romano-Celtic temple](https://en.wikipedia.org/wiki/Romano-Celtic_temple)
- **Eastern Europe.** Fortified and open settlements of the Zarubintsy culture with houses on and in the ground. Sanctuary: Peryn, a post in the middle of a round ditch with fires; *it is of the 10th century, far later, and that it was a sanctuary is disputed. White walls and blue trim, the smaller idols around.* [Zarubintsy](https://en.wikipedia.org/wiki/Zarubintsy_culture), [Peryn](https://en.wikipedia.org/wiki/Peryn)
- **Egypt.** Tower houses of mud brick at Karanis, with beams between the courses and small high windows. *Palace and chapel after temples with pylons, from general knowledge.* [UCL](https://www.ucl.ac.uk/museums-static/digitalegypt/karanis/house.html), [Kelsey Museum](https://exhibitions.kelsey.lsa.umich.edu/galleries/Exhibits/Karanis83/KaranisExcavation/domesticlife2.html)
- **Persia.** The Apadana: a square hall of six by six columns, porches on three sides, towers at the corners, a double stair up the terrace. Houses with a vaulted hall open to a court (iwan), as at Ashur and Hatra, and a main room under a barrel vault, as at Seleucia. Temple: a dome on four arches; *those known are Sasanian, later than this era. Battlements in steps and glazed bands.* [Apadana](https://en.wikipedia.org/wiki/Apadana), [Iwan](https://en.wikipedia.org/wiki/Iwan), [Parthian art](https://www.worldhistory.org/Parthian_Art/), [Iranica on the čahārṭāq](https://www.iranicaonline.org/articles/cahartaq/cahartaq-i-in-pre-islamic-iran/)
- **China.** Models from Han tombs: towers in storeys with eaves on brackets, galleries, lattice, walled courts. Weiyang palace on platforms of beaten earth; free-standing gate towers (que). *Grey tiles, white walls, and the round upper room of the temple, after later tales of a bright hall.* [The Met](https://www.metmuseum.org/art/collection/search/49517), [UMMA](https://umma.umich.edu/objects/model-of-a-four-storied-pavilion-1993-1-71-4/), [Weiyang Palace](https://en.wikipedia.org/wiki/Weiyang_Palace), [Que](https://en.wikipedia.org/wiki/Que_(tower))
- **India.** Towns with walls and large gates, houses of several storeys, horseshoe arches on the reliefs of Sanchi and Bharhut. Temple: the stupa of Sanchi with terrace, railing, four gates of three beams, and three parasols. [Ancient Indian architecture](https://en.wikipedia.org/wiki/Ancient_Indian_architecture), [Rhys Davids](https://www.ibiblio.org/britishraj/RhysDavids/chapter05.html), [Sanchi](https://en.wikipedia.org/wiki/Sanchi)
- **Steppe.** Ivolga, a walled town of the Xiongnu; the hall of mud walls with Chinese tiles near Abakan. *Cairn with streamers and standing stones.* [Ivolga](https://www.ancient-history-sites.com/?p=169879), [the hall](https://historicmysteries.com/?p=33626)
- **Aksum.** Walls of stone and mud with beams between, set back in turns, rounded beam ends at the openings, stepped feet of stone, palaces of at most two storeys; round or plain houses with thatch around them. Temple: Yeha, dressed stone without mortar behind six square pillars. [The Met](https://www.metmuseum.org/en/essays/monumental-architecture-and-stelae-of-the-aksumite-empire), [Dungur](https://en.wikipedia.org/wiki/Dungur), [Yeha, UNESCO](https://whc.unesco.org/en/tentativelists/6477)
- **Mesoamerica.** Teotihuacan: compounds for many families around patios behind one thick wall, paintings, platforms of slope and panel. *That the roofs were flat and the stucco red.* [The Met](https://www.metmuseum.org/essays/teotihuacan), [Talud-tablero](https://en.wikipedia.org/wiki/Talud-tablero)
- **Andes.** Moche: platforms of adobe with painted reliefs. *Their order of colours; the houses follow the Inca yard of several one-room houses, which is later.* [Huaca de la Luna](https://en.wikipedia.org/wiki/Huaca_de_la_Luna), [Archaeology Magazine](https://archaeology.org/issues/september-october-2017/features/peru-panamarca-moche/)
- **Oceania.** Hawaiian temples: terraces of stone, tower of poles under white cloth, images of wood, altar. *The row of stone figures before the palace follows Rapa Nui, from general knowledge.* [National Park Service](https://www.nps.gov/parkhistory/online_books/kona/history7q.htm), [Heiau](https://en.wikipedia.org/wiki/Heiau)
- **America, Haudenosaunee.** *From general knowledge: a colonial town of boards and brick; for the Haudenosaunee a house on a mound and a daubed palisade, which belong to the Mississippi and not to them.* This one is a liberty and should go if it disturbs.

### Triangles, near by / far away

| | cottage | house | courtyard | villa | row | tenement | wall | tower | gate | palace | temple | market | library | granary |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Mediterranean | 418 / 32 | 731 / 72 | 1,266 / 146 | 852 / 136 | 1,336 / 138 | 1,057 / 84 | 1,042 / 20 | 910 / 44 | 2,302 / 142 | 5,534 / 622 | as before | 2,512 / 116 | 932 / 108 | 1,131 / 84 |
| NorthEurope | 1,083 / 53 | 2,159 / 72 | 2,955 / 145 | 2,340 / 148 | 2,248 / 179 | 1,707 / 42 | 1,422 / 20 | 1,562 / 94 | 3,345 / 246 | 12,325 / 384 | 1,461 / 169 | 3,404 / 124 | 2,038 / 108 | 2,422 / 84 |
| EastEurope | 686 / 32 | 1,232 / 72 | 2,378 / 410 | 1,489 / 148 | 1,704 / 120 | 834 / 72 | 788 / 24 | 1,606 / 94 | 3,406 / 246 | 5,176 / 666 | 2,899 / 577 | 2,859 / 124 | 1,181 / 116 | 1,700 / 84 |
| Egypt | 676 / 44 | 954 / 96 | 2,105 / 264 | 1,225 / 166 | 1,618 / 174 | 1,466 / 114 | 330 / 24 | 502 / 52 | 1,411 / 166 | 3,779 / 448 | 939 / 214 | 2,909 / 136 | 1,203 / 120 | 1,562 / 108 |
| NearEast | 711 / 44 | 998 / 96 | 1,885 / 278 | 769 / 94 | 1,590 / 174 | 1,354 / 106 | 440 / 24 | 640 / 52 | 1,567 / 166 | 7,401 / 988 | 1,402 / 315 | 2,932 / 136 | 1,191 / 128 | 1,627 / 108 |
| EastAsia | 545 / 32 | 956 / 72 | 1,892 / 239 | 1,185 / 148 | 1,787 / 138 | 1,955 / 161 | 538 / 24 | 639 / 66 | 1,656 / 190 | 4,074 / 406 | 1,817 / 196 | 2,701 / 124 | 1,059 / 108 | 1,389 / 84 |
| SouthAsia | 779 / 78 | 1,198 / 68 | 2,259 / 233 | 1,380 / 138 | 3,272 / 352 | 1,753 / 174 | 452 / 24 | 871 / 70 | 2,021 / 198 | 7,637 / 699 | 2,613 / 448 | 2,920 / 122 | 1,192 / 114 | 1,634 / 80 |
| Steppe | as before | as before | as before | as before | as before | as before | 324 / 24 | 545 / 86 | 1,440 / 230 | 6,157 / 579 | 2,383 / 289 | 3,184 / 144 | as before | as before |
| SubSaharan | 1,721 / 100 | 1,572 / 96 | 2,849 / 275 | 1,031 / 82 | 2,347 / 197 | 2,119 / 106 | 1,041 / 20 | 1,039 / 44 | 2,503 / 142 | 9,202 / 557 | 592 / 140 | 3,187 / 136 | 1,516 / 120 | 2,130 / 108 |
| America | 564 / 32 | 959 / 72 | 2,042 / 231 | 1,202 / 148 | 1,923 / 130 | 992 / 60 | 1,054 / 20 | 895 / 50 | 2,097 / 154 | 4,149 / 467 | 991 / 123 | 2,711 / 116 | 1,319 / 116 | 1,328 / 84 |
| NorthAmerica | as before | as before | as before | as before | as before | as before | 1,355 / 54 | 1,122 / 100 | 2,862 / 336 | 4,335 / 430 | 1,127 / 201 | 2,559 / 32 | as before | as before |
| Mesoamerica | 594 / 62 | 921 / 132 | 2,424 / 480 | 1,010 / 166 | 1,583 / 256 | 1,095 / 126 | 413 / 28 | 428 / 52 | 1,152 / 162 | 4,860 / 610 | 892 / 188 | 2,709 / 154 | 1,093 / 138 | 1,530 / 144 |
| Andes | 710 / 32 | 1,260 / 72 | 2,612 / 158 | 1,423 / 106 | 2,105 / 130 | 736 / 58 | 409 / 28 | 481 / 52 | 1,265 / 162 | 3,996 / 240 | 1,072 / 108 | 2,881 / 124 | 1,155 / 108 | 1,754 / 84 |
| Oceania | as before | as before | as before | as before | as before | as before | 1,414 / 46 | 1,131 / 100 | 2,862 / 336 | 7,942 / 1078 | 1,063 / 455 | 2,363 / 72 | as before | as before |

<details><summary>The land</summary>

America/barn@=1 1,450 / 64; America/byre@=1 1,311 / 96; America/fort@=1 3,411 / 416; America/post@=1 2,711 / 116; Andes/barn@=1 1,593 / 64; Andes/byre@=1 1,474 / 96; Andes/fort@=1 4,311 / 364; Andes/post@=1 2,881 / 124; EastAsia/barn@=1 1,377 / 64; EastAsia/byre@=1 1,294 / 96; EastAsia/fort@=1 3,465 / 452; EastAsia/post@=1 2,701 / 124; EastEurope/barn@=1 1,627 / 64; EastEurope/byre@=1 1,473 / 96; EastEurope/fort@=1 5,352 / 564; EastEurope/post@=1 2,859 / 124; Egypt/barn@=1 1,495 / 88; Egypt/byre@=1 1,455 / 108; Egypt/fort@=1 3,426 / 392; Egypt/post@=1 2,909 / 136; Mediterranean/barn@=1 1,121 / 64; Mediterranean/byre@=1 1,133 / 96; Mediterranean/fort@=1 3,071 / 320; Mediterranean/post@=1 2,512 / 116; Mesoamerica/barn@=1 1,314 / 124; Mesoamerica/byre@=1 1,326 / 126; Mesoamerica/fort@=1 3,152 / 454; Mesoamerica/post@=1 2,709 / 154; NearEast/barn@=1 1,534 / 88; NearEast/byre@=1 1,457 / 108; NearEast/fort@=1 3,374 / 392; NearEast/post@=1 2,932 / 136; NorthAmerica/post@=1 2,559 / 32; NorthEurope/barn@=1 2,313 / 64; NorthEurope/byre@=1 1,880 / 96; NorthEurope/fort@=1 4,595 / 428; NorthEurope/post@=1 3,404 / 124; Oceania/post@=1 2,363 / 72; SouthAsia/barn@=1 1,608 / 60; SouthAsia/byre@=1 1,442 / 94; SouthAsia/fort@=1 4,712 / 462; SouthAsia/post@=1 2,920 / 122; Steppe/fort@=1 4,603 / 564; Steppe/post@=1 3,184 / 144; SubSaharan/barn@=1 2,011 / 88; SubSaharan/byre@=1 1,734 / 108; SubSaharan/fort@=1 3,650 / 356; SubSaharan/post@=1 3,187 / 136.

</details>

## What changed in code others work on

- `CityBuilder.kt`: what depends on `isFirst` (scale of houses, podium, precinct, paving), `touch()` for what stands in a town, walls in the tints of straw.
- `CityDetails.buildingSite`, `CityCondition.of`: see above. `CityLifeTest` was changed with it: it had demanded that nothing is shown before work has begun.
- `Prefabs.kt`: models are read from the file when they are first needed.
- `Works.kt`: `firstMine`, camps, forts and hamlets of the first era; straw on whatever is named `@0`. `WorkModels.kt`: `what@0` for the first era alone. `Fields.kt`: yards of the first era larger by a quarter.

- Second era: `CulturalModels.kt` and `WorkModels.kt` look for `@=1` first; `CulturalModels.isOfOneEra` is what asks for straw tints. `CityBuilder.kt`: `isEarly`, `isTrack`, `areLanesTrodden`, `isGreen`, `touch(…, culture)`. `Works.kt`, `Fields.kt`: what was for era 0 and is now for eras 0 and 1 (mine, yards, trading post).

### Joining it with `claude/pbr-foundation`

Tried with `git merge-tree` against ae75eb6. Besides both `.bin` files (run its three last steps again) three places in `CityBuilder.kt` conflict, and one line in Python breaks without a conflict:

| Where | What to take |
|---|---|
| `precinct(...)` | the call of the foundation, under `if (!isEarly)` |
| `put(...)` | the foundation's lines, with `CulturalModels.isOfOneEra(prefab)` in place of `prefab.name.endsWith("@0")` |
| the two `ground.lane(...)` in `pave` | the foundation's `strip(role, old)`, with `isTrack` for the avenue and `areLanesTrodden` for the lanes in place of `era == 0` |
| `tools/buildings3d/materials.py`, `assign` | `era = int(since.lstrip("="))`: it reads `@=1` as a number and stops. In `first_era()` add `classical` to the modules, and its `WORKS` |

Roofs of tiles in `classical.py` have a fixed colour (`TILE`, `GREYTILE`, strip `tiles`, slot PLAIN), not that of the city, as straw and tiles stand side by side in one town.

## Checked

`scripts/preflight.sh` on commit 21215d4 (Classical era, generated), in a clean checkout, 1 January 2027: READY, exit code 0. 1,844 unit tests, none failed but `LocalModTransferServerTest`; benchmark in landscape and portrait without a warning; 67 of 67 shaders. Early game in Balanced 314,076 triangles (limit 475,000), late game at most 1,104,799; heap 183.4 MB at the end of turn 282 (warning at 188). **No scene of the benchmark is known to show many Classical towns.** The models made in Blender came after it: unit tests only so far.

Before that, `scripts/preflight.sh` on commit e628d72, in a clean checkout, 1 January 2027: READY, exit code 0. 1,843 unit tests, none failed but `LocalModTransferServerTest`, which depends on the machine; RoboVM knows all that is used; benchmark in landscape and portrait without a warning; nothing left behind after four rounds; 67 of 67 shaders. Not checked: the native build, MetalANGLE, and speed, memory and heat of a phone.
