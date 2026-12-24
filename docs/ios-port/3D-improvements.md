# 3D improvements of the land

What farms, mines, pastures and all other works look like on the 3D map, by era and culture, and where that is known from. Pictures: `screenshots/3d-improvements/`, all from the real game in the simulator.

## How it works

- **Plots, not hexagons** (`buildings/Countryside.kt`). The world is divided into blocks about three tiles wide. Within one, all plots are rectangles of one size (about 0.54 by 0.46) and one direction, up to 25 degrees off; the next block has another. A narrow balk is left between blocks. Only on hills and along rivers are corners out of line. A tile works those plots whose middle lies in it, so fields of neighbouring farms run on.
- **Where nothing is built:** a plot is made smaller, or left out, if a corner, the middle of a side or its centre lies in water, within 0.62 of a river, in another kind of works, or in a suburb. Hedges and houses keep off roads.
- **Lookup** (`WorkModels.kt`): `works/Culture/what@era`, then `works/what@era`, then `works/what`. A culture's own model wins until the Modern era; models from era 5 on are the same for everybody. An unknown improvement (from a mod) returns false and keeps its sprite; an unknown resource or culture gets the usual look.
- **Surroundings:** a track to the nearest road, city or neighbour; houses in the style of the owner's cities; gardens, groves, stumps.
- **Scale:** a storey is 0.05 in the models and everything is put down at about 1.4 times that. A farmhouse is about 0.2 wide, a cow or horse 0.10 to 0.13 long (nearly twice what it should be), people 0.035 to 0.05. Units are pieces on a board and far larger.
- **Pastures:** up to four animals walk inside their paddocks (`Herd.paddocks`), the others are part of the scenery.
- **Economy:** smaller patches of bare ground, half the trees, fewer animals, no tint on grazed land.
- **Moving parts** (`Movers.kt`): sails of mills, the wheel of wind pumps and the beams of pump jacks. They turn only in frames that are drawn anyway, never ask for one, and stand still from afar, in Economy and when pillaged. [Mills](screenshots/3d-improvements/gif/mills.gif), [pump jacks](screenshots/3d-improvements/gif/pump-jacks.gif).
- Models: `tools/buildings3d/land.py` (farm, pasture, mine), `ruins.py` (camps, ruins, moai), `life.py` (what moves, building sites) `trades.py` (the rest) `late.py` (what changes again from the Atomic era on), `early.py` (what was too small in the first eras) and `ships.py`, written by `build_works.py` into `Models3D/Works.bin`.

## Life on the land

None of this asks for a frame. It moves with the waves, at most ten times a second, stops 20 seconds after the last touch, and stands still in Economy, from afar and where the player has no view. Models: `tools/buildings3d/life.py`.

| What | How | Film |
|---|---|---|
| **Building sites** | `Works.progress`, from the turns that are left. First third: pegs and cords, timber, stone, a hoist, people digging. Then the real thing of that culture and era, cut off at the height it has reached (`BuildingBatch.rise`), with poles around it. Farms are ploughed plot by plot, plantations start with small plants | [turn by turn](screenshots/3d-improvements/gif/building-site.gif) |
| **Smoke** | `Fumes`: stacks and kilns (`Works.CHIMNEYS`), camp fires. Dark for coal, light for wood | [mines](screenshots/3d-improvements/gif/train-and-mines.gif) |
| **Wheels** | `Mover`: water wheels of saw mills, stamp mills and guild works turn, winding gear goes up and down with a rest | |
| **People at work** | `Walker`: an ox team, tractor or combine goes up and down a field, people walk between yard and field, shaft and heap. Only on tiles that citizens work; on farms where none do, 40 % more of the plots lie fallow. Tiles of others always count as worked, as the player cannot know | [farm](screenshots/3d-improvements/gif/farm-at-work.gif) |
| **Fishing boats** | Go around a ring of floats and roll a little | [boats](screenshots/3d-improvements/gif/fishing.gif) |
| **Traffic** | `Traffic`: between cities that follow each other on a road or railway, up to 14 tiles apart. Ox carts, waggons from the Renaissance, lorries from the Modern era; camels in the Near East, Egypt and on the steppe, llamas in the Andes, porters where there were no draught animals. Trains go to and fro between the ends of the rails, slow down, stand five seconds at the platform and are pushed back; where rails end half way, carts take over. See below | [train, before and after](screenshots/3d-improvements/gif/train-before-after.gif), [arrival](screenshots/3d-improvements/gif/train-arrives.gif), [carts](screenshots/3d-improvements/gif/carts.gif) |
| **Pillaged** | Burns for two turns after we saw it happen, then smoulders. In repair it loses its soot step by step, between poles | [fire](screenshots/3d-improvements/gif/pillaged.gif) |

[Before and after](screenshots/3d-improvements/life-before-after.jpg). Cost: one more draw call for smoke; everything that moves shares the one for mills. Smoke is limited to 60 plumes in a view, vehicles to 90 in a view (`Traffic.MOST`; a train comes whole or not at all, and which ones are left out never changes) and 1,200 on the map. Before, it was 90 on the whole map, and on a Huge one the first cities in the list had them all.

## Roads and railways

`Ways` describes every road and track once: its curve, its height, where it ends. `Roads` draws that and `Traffic` drives on it, so nothing drives where nothing is drawn. Two tests hold them to it on 60 random networks with hills, rivers and the seam of the world.

![Junction with a station, level crossing, railway bridge, rail that ends where a road begins, terminus, timber and stone bridges](screenshots/3d-improvements/ways.jpg)

- **Curves:** every way crosses the edge of a tile straight and in its middle, so parts meet without a bend. At a junction each side is joined by a curve with all that lie across from it. Rails count a whole number of sleepers per tile, and are as wide apart as the wheels.
- **Surface by era** ([all eight](screenshots/3d-improvements/roads-by-era.jpg)): beaten earth (0), stone slabs between kerbs (1 to 3), broken stone (4), asphalt with lines (5 on). It is the era of who owns the land, or on nobody's land of who built the road.
- **Where many lie side by side** ([before and after](screenshots/3d-improvements/junctions-before-after.jpg)) not all neighbours are joined: of every ring of three or four tiles the least useful link is left out (`Ways.isNeedless`). Rails stay before roads, links to a city before others, straight ways before bends. Everything stays connected, rings around other land stay, and it depends on nearby tiles only. In the game all of these tiles are joined still. Three or more roads meet in one place in the middle of the tile.
- **Alone:** a road or track without neighbours is a short piece that points to the nearest city within 12 units, about seven tiles.
- **Ends:** rails lead up to every city and end there at a buffer stop. The last tile before a city has a station (`Ways.station`: the place with most room), and so has a track that ends in the open or is met by a road, which then leads to its forecourt. Brick with an awning; a tiled hall in East Asia; concrete and glass from the Atomic era.
- **Crossings:** boards and gates where a road leads over rails. Over a river: piles and planks, stone arches from the Medieval era, concrete from the Modern era; an iron truss or steel girders for rails. The river itself is unchanged. A deck slopes from bank to bank (`Ways.bridge`), at most 0.55 up per unit; where one bank is lower still, earth is heaped up to it (`Roads.embank`). If a river runs along the edge of a city, the station is on the other bank and a road leads across.
- **Torn up by enemies** ([before and after](screenshots/3d-improvements/bridges-torn-before-after.jpg)): holes in the road or track with craters, bent rails and loose sleepers, or stones and a broken cart, slabs of asphalt from the Modern era. Nothing drives on a route that leads over such a tile.
- **Hills** ([before and after](screenshots/3d-improvements/hills-before-after.jpg), [train in a tunnel](screenshots/3d-improvements/gif/train-tunnel.gif)): `Ways.detours` compares about a hundred ways through a hill tile and takes the one with the least to dig that keeps 0.32 away from the top. Roads rise at most 0.30 per unit, railways 0.16. All meet the edge in its middle; where the top is right beside it, they pass in a cut at least 0.16 below it. Ancient roads have no hairpins: a tile has room for one bend around a hill, not for two above each other. ([Refined, and in desert, snow and with cities on hills](screenshots/3d-improvements/hills-refined.jpg), [tunnel under a ridge](screenshots/3d-improvements/gif/train-ridge-tunnel.gif).)
- **Earthworks:** the ground itself changes. `TerrainField.groundworks` is asked at the end of every sample on tiles near such a way; `Earthworks` levels the bed, cuts at 1.45 and heaps up at 1.0 per unit, and colours what is fresh. Steeper cuts would stand at the angle of the sun and get ragged shadows. `nudge` moves the points of the ground mesh sideways onto the foot and the rim of a cut, so these are clean lines without more points. A tile is planned when its ground is built, and routes of vehicles in slices of 3 ms, so large maps do not stop for it. Planning uses `naturalHeight`, the land before that.
- **Lines** on asphalt fade out where they would be thinner than a pixel (`u_asphalt`): seen in full from 60 pixels per unit, gone at 32.
- **Roads that meet a tunnel:** where the only road into a hill could reach nothing but a railway under the ground, it stops at the edge of the hill (`Ways.goesOn`). Tracks of improvements lead to roads only, not to rails or into a hill.
- **Mountains** ([picture](screenshots/3d-improvements/roads-over-mountains.jpg)), where a ruleset allows it: a road goes around the foot, or through if there is no room; a railway goes through.
- **Tunnels:** a railway goes under a ridge between two hills if it is 0.20 deep there, and through a single hill at 0.32. Roads only through what is twice as deep. The hill is left as it is in between, so trains vanish in it by themselves. Over each portal earth is heaped up as high as its front (`Earthworks.cover`), or it would stand out above a low ridge. Two tunnels less than 0.6 apart are one if the land between is 0.12 deep, across the edge of a tile too (`Ways.join`). Tracks of a junction share one mouth.
- **Clear of everything:** trees do not grow on ways (`Site.ways`), and what an improvement puts down moves aside, or is built smaller, until it stands beside the road (`Works.makeRoom`).

**Where roads end**: a road that just stops (`Ways.endsAlone`: neither at the edge of the tile, nor where other ways begin, nor at a station) ends in full width at a place where carts can turn, and from there a track goes on to whoever works the tile ([before and after](screenshots/3d-improvements/road-end-turning-before-after.jpg)). From the Modern era on that is a round of asphalt with a line around it, a guard rail, a lamp and a sign; before, a trodden yard with a hitching rail, a trough and a milestone. No building and no row of plants stands on it. Only where a tile or its neighbour has been pillaged it narrows and wears out instead ([before above, after below](screenshots/3d-improvements/road-ends-before-after.jpg)). A road of a single tile that leads to no city, or from one tile to the next only, is a farm track from the age of coal on (`Roads.isLeftover`).

**Tracks** (`Tracks`) go to the road through their tile, or else to a city or road next to it and to some neighbours who work the land. They look for a way that is nowhere steeper than 0.45 and never higher than the higher one of its ends by more than 0.05; from a hill only the easiest one is drawn, as two would be a way over the top, and where there is none there is no track ([before and after](screenshots/3d-improvements/tracks-hills-before-after.jpg)). `Map3DTests` checks every road, railway and track of two saves.

**Nothing planted on a road:** rows of plants and greenhouses have gaps where a road, railway or track leads through, also one of the next tile ([before and after](screenshots/3d-improvements/road-greenhouses-before-after.jpg)).

## Sea routes

[Overview](screenshots/3d-improvements/sea-routes.jpg), [film](screenshots/3d-improvements/gif/sea-routes.gif).

- **Where** (`SeaLanes`): from each city with a harbour that connects cities (`ConnectTradeRoutes`) and is not blockaded to the two nearest ones of the same owner, at most 30 tiles away. That is the game's own rule for connections by sea, except that it has no such limit.
- **Trade with other nations** ([film](screenshots/3d-improvements/gif/sea-trade.gif)): while the player sends goods or gold per turn to another nation or gets some (a treaty or open borders alone do not count), two ships go between the two capitals, one of theirs and one of ours, each as its nation builds them in its era. A capital needs the sea and no blockade, not a harbour building; if it lies inland, the nation's harbours do. Of our harbours the one with the shortest way is taken, at most some 80 tiles over known sea. What others trade with each other is not shown, as the player cannot know it. These ships are the first to be entered, within the same limit of 90.
- **Flags:** every merchant ship flies the colours of its nation, at the mast ahead of the wind, on steamers and later ships at the stern.
- **How:** the cheapest way over sea we know of, where the three tiles nearest to a shore cost more, and so do fishing grounds and platforms; then straight wherever that is no dearer, with a wide bend around each cape (`SeaLanes.line`). Never over land, ice, atolls or natural wonders. `WorksTest` checks courses and ships on 40 random maps.
- **Ships** (`tools/buildings3d/ships.py`): galley, cog (Medieval), fluyt (Renaissance), clipper (Industrial), steamer (Modern), container ship (Atomic on); dhows and junks up to the Renaissance. One on each course, two on long ones, within the limit of 90 vehicles in a view. No line is drawn: each has a short wake that follows its course and fades (`Fumes.wake`), in the draw call of the smoke.
- **If anything goes wrong** in carts, trains or ships, there are none from then on and the log says why; the map goes on (`Traffic.guarded`, `Movers`). In close views of large cities they are entered before the people in the streets, as the mesh for all that moves has room for 65,000 points: before, they could be missing there.

## What each era shows

Eras: 0 Ancient, 1 Classical, 2 Medieval, 3 Renaissance, 4 Industrial, 5 Modern, 6 Atomic, 7 Information.

| | 0 | 1 | 2 | 3 | 4 | 5 | 6, 7 |
|---|---|---|---|---|---|---|---|
| **Farm** | small plots between wild land, wattle hurdles, round house, store on four posts | regular plots, plank barn | open field: long strips, one in five plots fallow, barn with a porch | hedged fields, brick barn, windmill | larger hedged fields, engine house and stack | tractor, hay barn with bent iron roof, tower silo, rape | fields four times as large, few hedges, wheel tracks, steel hall and grain bins, combine, round bales; irrigators in deserts |
| **Pasture** | hurdles, herder's hut, fold | stone fold, turf byre | rails, byre, cottage | hedges, stone barn, pens | long brick cow house, wind pump | wire, barn with silos, steel pens | open cow sheds, blue silos, wrapped bales |
| **Mine** | pits, short adit, fire at the rock face, baskets | walled adit, washing floor with basins, furnace | bell pits with windlasses, clay furnaces | horse whim, water wheel and stamps, trucks on boards | beam engine house with round stack, wooden headframe, trams | steel headframe, winding house, washery over sidings, tip | open pit with haul trucks; shaft with a tall winding tower; road into the hillside with washery and dome (see below) |
| **Quarry** | rock levered loose, sledge | wedges, treadwheel crane | same | same | derricks, stone trucks on rails | same | deep smooth walls, green water, excavator, blocks under a gantry |
| **Lumber mill** | saw pit, oxen | same | water mill | same | steam mill, stack, sawdust | same | timber works under a curved roof, log gantry, chip heap |
| **Camp** | tents (tipi, bark lodge, ger or leaf hut by culture) | same | log cabin, store on stilts | same | hunting lodge | same | timber lodge with a glass front, cabins, watch tower, jeep |
| **Plantation** | rows on stakes, treading floor | lever press, sunk jars | same | stone press house; sugar windmill | wire trellis, brick works with stack | same | film tunnels, tank hall |
| **Trading post** | goods on mats | portico and stalls; khan, camel market or market street by culture | market hall on posts | trading company's yard | shop fronts, water tower | filling station, diner | market under a wavy roof; retail park with filling station; from 7 also a logistics hall |
| **Fort** | bank and stockade | rectangular camp with towers | stone castle | star fort | polygonal fort | bunkers, trenches | bunkers; from 7 walls of filled baskets |
| **Fishing boats** | dugout, weir | sail (felucca, junk or outrigger by culture) | same | herring buss | steam trawler | side trawler | stern trawler, fish cages |
| **Oil well** | wooden derrick up to 4 | | | | | steel derrick, pump jacks, tanks | field with three large pump jacks, tanks, treater, flare |
| **Platform** | small deck on piles up to 5 | | | | | steel jacket; from 7 twin platform joined by a bridge |

Great people's works change in the same way (school under a tree, stoa, college, campus; kilns, guild works, mill, plant; toll post, counting house, container yard; stone circle, column, arch). Citadels are castles in eras 2 to 4, or the culture's own fort.

**All of them** ([21 improvements in 8 eras](screenshots/3d-improvements/all-improvements-by-era.jpg)). The ten weakest were all of the last two eras and were made again ([before and after](screenshots/3d-improvements/late-era-before-after.jpg)): oil well, offshore platform, quarry, trading post, camp, lumber mill, academy, landmark, holy site, customs house. The ruleset has no solar or wind works; an unknown one from a mod keeps its sprite.

The ten weakest up to the Industrial era ([before and after](screenshots/3d-improvements/early-before-after.jpg)): lumber mill, camp, trading post, academy, manufactory, customs house and holy site of the Ancient era; quarry (Medieval); academy (Renaissance); landmark (Medieval and Industrial). The last three of these are for Europe, Russia and America only, others keep what they had (`tools/buildings3d/early.py`). Camp, trading post and lumber mill also got huts, fences, racks and more trodden ground ([before and after](screenshots/3d-improvements/early-presence-before-after.jpg)).

**Many side by side** ([a Huge map after 300 turns](screenshots/3d-improvements/huge-map-before-after.jpg), [the save of playtest 11](screenshots/3d-improvements/playtest-mines-before-after.jpg)). A late country has mines on every other hill, and all as pits it looked like the moon. From the Atomic era on there are three kinds of mine and of trading post, chosen by the place of the tile so that neighbours differ (`Works.kind`). Coal has the shaft; gems, salt and uranium the hillside; other ores the pit. A pit is dug only where the ground is level enough for its rim (`isTooSteep`); elsewhere an older mine with a red headframe, small enough for a steep top ([picture](screenshots/3d-improvements/steep-hills.jpg)). In the Industrial and Modern era one mine in three still works as in the era before. Pillaged fields are burnt in patches and trampled elsewhere, no longer black squares ([war zone](screenshots/3d-improvements/huge-map-war-zone.jpg)).

**Nobody's works**, whatever the era, vary with the land instead:

| | Grassland, plains | Desert | Tundra, snow | Jungle |
|---|---|---|---|---|
| **Barbarian camp** | hide tents behind a stockade, watch tower | goat hair tents behind thorns | turf huts | leaf huts |
| **Ancient ruins** | temple, stone circle or barrow | fallen colossus | stone circle or barrow | overgrown pyramid |
| **City ruins** | burnt houses inside broken walls and a gate | the same in mud brick, no roofs | | |

A camp by the sea has its boat on the beach. Camps and ruins never take anything from a culture or an era. Moai stand on a stone platform and always face the viewer, not inland; one lies fallen, some with a red topknot.

**Boundaries** are quieter than what grows between them. Dry stone walls are low, dark and broken; they follow groups of plots, and inside those there is mostly only a change of crop or a footpath. Rail fences and hedges on farms do the same to a lesser degree. Pastures stay enclosed. [Before and after](screenshots/3d-improvements/boundaries-before-after.jpg)

**Canals** (`buildings/Irrigation.kt`), before the Modern era in Egypt, the Near East and deserts: from about one in ten inland tiles the way to the next river or coast, up to six tiles long. They follow the edges of plots, turn at right angles, and go from one block to the next along the balk between them. Ways that meet go on as one. The mouth widens into the river; inland, and wherever farms stop, a canal ends in a pond. Crops make room, fences leave a gap. [Before, after and from close by](screenshots/3d-improvements/canals-before-after.jpg)

**Hamlets** (`Fields.hamlet`): tiles are grouped in threes around a shared corner, and farms, pastures and plantations of a group put their buildings there. Of the farms, one has the large yard, the others a cottage or barn. Each still stands inside its own tile. On steep or wet corners, or at a road, a farm stands alone.

[Thebes](screenshots/3d-improvements/plain-thebes-before-after.jpg) and [an English plain](screenshots/3d-improvements/plain-england-before-after.jpg), before and after. Nearly half of the farm plots before the Atomic era take the crop of their block of four.

**Steep land** (`Fields.fitting`): a plot is used only as far as it is level enough for a plough: rise per length below 0.78 and no edge inside. Otherwise the largest level part of it, or nothing. Fences and ditches leave out what goes over an edge, tracks fade out before it, farmyards look for the flattest place. [Before and after](screenshots/3d-improvements/cliffs-before-after.jpg)

**Whose tile it is:** fields merge, so the buildings tell. Every improved land tile has buildings of its own improvement inside its edge, however rough the land; crops reach at most 0.12 into a tile where nothing is worked. Both are tested in `WorksTest`. [Unworked tiles between farms, a farm and a pasture among farms](screenshots/3d-improvements/whose-tile.jpg)

**Mines from far away** are told apart by one large thing each: rings of pale spoil (0), white washing floor (1), a row of straw cones over shafts (2), whim and wheel (3), pale engine house with its stack (4), red headframe and black tip (5), open pit (6).

**By culture:** East and South Asia and Oceania grow rice or taro in flooded plots with banks unless there is wheat; Egypt, the Near East and deserts have canals with a shaduf, later an ox wheel, later a pump; Mediterranean, Near East and Andes have dry stone walls; north-western Europe has hedges; America zigzag rail fences and gambrel barns; Africa thorn fences, thorn kraals and clay granaries; the steppe gers, tethered horses and no fences. Barns and stores are also different for each of the 14 cultures except north-western Europe, which has the general ones.

## Sources

Found by web search in December 2026. The pages themselves could not be opened from this machine: what is said here rests on the search service's summary of each page. Open the link before quoting a date.

| What | Known from |
|---|---|
| Prehistoric shafts | [Grime's Graves, English Heritage](https://www.english-heritage.org.uk/visit/places/grimes-graves-prehistoric-flint-mine/history/) |
| Laurion: washing tables, cisterns, furnaces; ore carried in containers | [Lavrion ancient silver mines](https://ancient-greece.org/archaeology/lavrion-ancient-silver-mines/) |
| Bell pits, medieval and later; horse gins, typical of the 18th century | [Historic England 1018461](https://historicengland.org.uk/listing/the-list/list-entry/1018461) |
| Horse whim, water wheels, stamps in 1556 | [Mine pumping in Agricola's time](https://www.gutenberg.org/ebooks/31024.html.images) |
| Trucks on two planks | [Early wagonways](https://rd.springer.com/chapter/10.1007/978-3-642-36051-0_2) |
| Beam engine house, round stack at a corner | [Cornish Mining World Heritage](https://www.cornishmining.org.uk/about/mining-in-cornwall-and-west-devon/infrastructure-to-support-mining/engine-houses) |
| Steel headframes, common from the 1870s | [Historic England 1430590](https://historicengland.org.uk/listing/the-list/list-entry/1430590) |
| Open pit from 1906 with trains; trucks for the upper two thirds by 1966 | [Utah Geological Survey](https://geology.utah.gov/map-pub/survey-notes/open-pit-copper-mining), [Trucks and shovels at Bingham](https://utahrails.net/bingham/trucks-shovels.html) |
| Sichuan brine wells: wooden derrick, bamboo pipes, oxen | [Heritage Science 2024](https://heritagesciencejournal.springeropen.com/articles/10.1186/s40494-024-01290-6) |
| Small early fields | [Field systems, Historic England](https://historicengland.org.uk/images-books/publications/iha-field-systems/heag204-field-systems) |
| Round houses and four-post stores | [Butser Ancient Farm](https://butser.org.uk/iastructures.html) |
| Open fields in strips | [Gresham lecture](https://www.gresham.ac.uk/sites/default/files/transcript/2023-03-23-1800_HAMEROW-T.pdf) |
| Great barns | [Great Coxwell, National Trust](https://www.nationaltrust.org.uk/visit/oxfordshire-buckinghamshire-berkshire/great-coxwell-barn/history-of-great-coxwell-barn) |
| Steam on farms, 1840s to 1870s | [Historic farmsteads, South East](https://historicengland.org.uk/images-books/publications/historic-farmsteads-preliminary-character-statement-south-east/historic-farmsteads-south-east-part2) |
| Tower silo 1873 | [Farm Collector](https://www.farmcollector.com/farm-life/fred-hatchs-american-silo/) |
| Irrigators on wheels, since 1948 | [CropWatch, Nebraska](https://cropwatch.unl.edu/2024/center-pivots-innovation-grew-crops-and-acres-nebraska/) |
| Threshing floors | [The Threshing, Harvard CHS](https://www-current.chs.harvard.edu/chapter/3-the-threshing) |
| Egyptian mud silos | [Bats and Licitra 2023](https://halshs.archives-ouvertes.fr/hal-04544285v1/file/09_The%20Egyptian%20mud-brick%20silo.%20Technical%20and%20functional%20analysis%20of%20a%20grain%20storage%20device.pdf) |
| Ox wheel from Ptolemaic times | [Saqiyah](https://en.wikipedia.org/wiki/Saqiyah) |
| Inca stores, round and square in rows | [Qullqa](https://en.wikipedia.org/wiki/Qullqa) |
| Mexican maize jar | [Cuexcomate, Morelos](https://mmapo.morelos.gob.mx/2021/11/06/cuexcomate/) |
| Granaries on clay feet | [Koutammakou, UNESCO](https://webarchive.unesco.org/web/20190902062816/http://whc.unesco.org/uploads/nominations/1140.pdf) |
| Raised store of the Maori | [Te Ara](https://teara.govt.nz/node/224284) |
| Byre-houses | [Hound Tor, English Heritage](https://www.english-heritage.org.uk/visit/places/hound-tor-deserted-medieval-village/history) |
| Wind pump 1854, steel 1888 | [National Park Service](https://www.nps.gov/articles/windmills.htm) |
| Cubicle sheds, 1950s; blue steel silos, 1949 | [Free stall review](https://www.mdpi.com/2673-933X/1/1/1/xml), [CST Industries](https://www.cstindustries.com/?p=330) |
| Thorn kraal | [Sadr](https://www.ascleiden.nl/pdf/papersadr.pdf) |
| Zigzag rail fence | [Harpers Ferry, National Park Service](https://www.nps.gov/hafe/learn/news/2022-04-22-murphy-farm-lanscape-improvements.htm) |
| Saw pit; steam sawmills after 1810 | [BRANZ Build](https://www.buildmagazine.org.nz/assets/PDF/B114-98-Building-History.pdf), [Sawmills](https://www.encyclopedia.com/history/dictionaries-thesauruses-pictures-and-press-releases/sawmills) |
| Egyptian quarrying without iron wedges | [Harrell and Storemyr](https://www.ngu.no/upload/Publikasjoner/Special%20publication/SP12_s7-50.pdf) |
| Wire sawing | [Carrara Marble Tour](https://www.carraramarbletour.it/en/culture/il-marmo-le-tecniche-di-escavazione/) |
| Steam trawlers from 1877; stern trawler 1954 | [Northern Mariner](https://tnm.journals.yorku.ca/index.php/default/article/download/219/494), [Aberdeen Museums](https://emuseum.aberdeencity.gov.uk/people/26775/fairtry) |
| Pump jack 1925; platform 1947 | [American Oil and Gas Historical Society](https://aoghs.org/technology/oil-well-pump), [offshore](https://aoghs.org/offshore/offshore-oil-history) |
| Concrete platforms from 1973 | [Statfjord, Industriminne](https://statfjord.industriminne.no/en/2019/12/04/concrete-platform-for-statfjord) |
| Vines on single stakes, lever press | [Pompeii, The Conversation](https://theconversation.com/pompeii-is-famous-for-its-ruins-and-bodies-but-what-about-its-wine-147011) |
| Sugar windmills | [Mills Archive](https://new.millsarchive.org/plus2/uploads/libraryattachments/103.pdf) |
| Film tunnels from the 1950s | [University of Arizona](https://ceac.arizona.edu/sites/default/files/Evolution%20of%20Plastic.pdf) |
| Caravanserai; shopping mall 1956 | [UNESCO 1668](https://whc.unesco.org/en/list/1668), [MNopedia](https://www.mnhs.org/mnopedia/search/index/structure/southdale-center) |
| Polygonal forts after 1859; filled wire baskets from 1989 | [Plymouth](https://www.plymouth.gov.uk/palmerston-forts), [Army Technology](https://www.army-technology.com/features/featurehesco-gabion-barrier-future-fortifications/) |

Read in full text on Wikipedia, December 2026:

| What | Known from |
|---|---|
| Fire at the rock face, prehistory to Middle Ages | [Fire-setting](https://en.wikipedia.org/wiki/Fire-setting) |
| Bell pits wound with a winch and bucket | [Bell pit](https://en.wikipedia.org/wiki/Bell_pit) |
| Conical tips; washing plants beside collieries | [Spoil tip](https://en.wikipedia.org/wiki/Spoil_tip), [Coal preparation plant](https://en.wikipedia.org/wiki/Coal_preparation_plant) |
| Hedges planted at the enclosures, removed in modern times | [Hedge](https://en.wikipedia.org/wiki/Hedge) |
| Grain bins of corrugated iron | [Grain bin](https://en.wikipedia.org/wiki/Grain_bin) |
| Raised stores in East Asia, from the Yangshao culture on; maize cribs of Native Americans | [Granary](https://en.wikipedia.org/wiki/Granary), [Corn crib](https://en.wikipedia.org/wiki/Corn_crib) |
| Wattle hurdles; dry stone folds | [Hurdle](https://en.wikipedia.org/wiki/Hurdle), [Pen](https://en.wikipedia.org/wiki/Pen_(enclosure)) |
| Herders' huts of dry stone | [Mitato](https://en.wikipedia.org/wiki/Mitato), [Dry stone hut](https://en.wikipedia.org/wiki/Dry_stone_hut) |
| Derricks in granite quarries | [Derrick](https://en.wikipedia.org/wiki/Derrick) |
| Weirs, V-shaped, of stakes | [Fishing weir](https://en.wikipedia.org/wiki/Fishing_weir) |
| Herring buss, 15th to early 19th century: two or three masts, square sails, gaff on the mizzen | [Herring buss](https://en.wikipedia.org/wiki/Herring_buss) |
| Tipis on the plains; log buildings since the Bronze Age; fire lookouts | [Tipi](https://en.wikipedia.org/wiki/Tipi), [Log cabin](https://en.wikipedia.org/wiki/Log_cabin), [Fire lookout tower](https://en.wikipedia.org/wiki/Fire_lookout_tower) |
| Trading companies' fortified yards | [Factory](https://en.wikipedia.org/wiki/Factory_(trading_post)) |
| False fronts, American West; filling stations, early 20th century | [Western false front architecture](https://en.wikipedia.org/wiki/Western_false_front_architecture), [Filling station](https://en.wikipedia.org/wiki/Filling_station) |
| Roman camps: ditch, bank, palisade, later stone | [Castra](https://en.wikipedia.org/wiki/Castra) |
| Moai: 1250 to 1500, looking inland from platforms near the coast, topknots of red scoria, toppled later | [Moai](https://en.wikipedia.org/wiki/Moai), [Pukao](https://en.wikipedia.org/wiki/Pukao) |

**Changed after reading them:** the Renaissance boat was a smack, which belongs to the 19th century, and is now a herring buss; the Iroquois camped in tipis, which belong to the peoples of the plains, and now have short bark lodges.

**Not confirmed, still from general knowledge:** a roof over the whim of a mine (the article shows roofed horse engines on farms), treadwheel cranes in quarries (known from Roman and medieval building sites), a market hall as early as the Middle Ages (the oldest one shown is of the 1620s), the date of washeries, wheel tracks in fields, long brick cow houses, a rope for tethering horses (tethering itself is confirmed), wire trellises, and what barbarian camps looked like: they are invented.

**Known liberties:** a well is shown in the Ancient era if a mod or a scenario puts it there; tower silo and iron hay barn begin in the Modern era although the first are from the 1870s; a platform before 1947 has no model of its own; Africa shows one kind of granary for the whole continent.

## Cost

Triangles for one tile, lowest and highest over all cultures and eras. From `WorksTest`, which fails above 8,000 near or 2,000 far; `WORKS_TABLE=/path/out.txt` makes it write this table.

```
Farm               near   314 to  2617, far    50 to   531, ground up to  358
Lumber mill        near  1039 to  1496, far   242 to   424, ground up to  121
Mine               near   852 to  1597, far   313 to   567, ground up to  256
Trading post       near   490 to  2264, far   193 to   522, ground up to  158
Camp               near   441 to   866, far   164 to   337, ground up to   88
Oil well           near   442 to   693, far   277 to   353, ground up to  156
Offshore Platform  near   400 to   858, far   201 to   306, ground up to    0
Pasture            near  1587 to  5304, far   212 to   822, ground up to  133
Plantation         near  4672 to  6748, far   566 to   674, ground up to  156
Quarry             near   604 to  1035, far   152 to   509, ground up to  223
Fishing Boats      near   356 to   788, far   124 to   416, ground up to    0
Fort               near   759 to  2691, far   273 to  1084, ground up to   53
Academy            near   568 to  2893, far   101 to  1071, ground up to  235
Landmark           near   147 to  1683, far   135 to   792, ground up to  151
Manufactory        near   611 to  2202, far   351 to  1051, ground up to  285
Customs house      near   729 to  1325, far   348 to   801, ground up to  253
Holy site          near    62 to  1057, far    36 to   517, ground up to  100
Citadel            near   759 to  2956, far   273 to   819, ground up to   53
Moai               near  2062 to  2062, far   592 to   592, ground up to    0
Terrace farm       near   504 to   914, far   210 to   525, ground up to  160
Polder             near   332 to   802, far   186 to   552, ground up to  325
Barbarian camp     near  3359 to  4393, far   900 to  1286, ground up to  218
Ancient ruins      near   239 to  1857, far    93 to   513, ground up to  189
City ruins         near  1606 to  1809, far   917 to  1333, ground up to  470
```

Before, a plantation took 11,300 near.

A view full of improvements (six cities of eras 0 to 7, `scripts/map3d-camera.sh`), against `claude/3d-world` at 619be9d3. Simulator, software renderer, mean of two runs each taken in turns; runs of the same build differ by up to 8 ms. It ranks options and says nothing about a phone.

| Quality, zoom | Before | After | Triangles before | after | Draw calls |
|---|---|---|---|---|---|
| Balanced, 0.6 | 131 ms | 137 ms | 393,000 | 424,000 | 90, 90 |
| Balanced, 1.0 | 154 ms | 150 ms | 634,000 | 636,000 | 93, 93 |
| Balanced, 2.0 | 153 ms | 149 ms | 1,081,000 | 978,000 | 75, 73 |
| Balanced, 3.5 | 121 ms | 118 ms | 692,000 | 644,000 | 42, 41 |
| Economy, 0.6 | 80 ms | 81 ms | 336,000 | 346,000 | 89, 89 |
| Economy, 1.0 | 86 ms | 87 ms | 381,000 | 390,000 | 80, 80 |

The version with camps, ruins, moving parts and new mines against the one before it (c40eb604), same scene, mean of three runs each taken in turns. Runs of the same build differ by up to 20 ms, so nothing here is a real difference:

| Quality, zoom | Before | After | Triangles before | after |
|---|---|---|---|---|
| Full, 0.6 | 149 ms | 146 ms | 365,000 | 351,000 |
| Full, 1.0 | 167 ms | 166 ms | 598,000 | 584,000 |
| Full, 2.0 | 166 ms | 160 ms | 978,000 | 977,000 |
| Full, 3.5 | 130 ms | 128 ms | 644,000 | 643,000 |
| Balanced, 0.6 | 140 ms | 137 ms | 365,000 | 351,000 |
| Balanced, 1.0 | 151 ms | 156 ms | 598,000 | 584,000 |
| Balanced, 2.0 | 152 ms | 155 ms | 978,000 | 977,000 |
| Balanced, 3.5 | 117 ms | 123 ms | 644,000 | 643,000 |
| Economy, 0.6 | 77 ms | 77 ms | 307,000 | 293,000 |
| Economy, 1.0 | 78 ms | 79 ms | 333,000 | 319,000 |
| Economy, 2.0 | 68 ms | 68 ms | 363,000 | 352,000 |

The quieter boundaries came after that; Full measured again, two runs each: 142 to 140, 152 to 153, 155 to 149 and 122 to 113 ms.

- **Moving parts:** one draw call for all of them, 2 to 4 microseconds of processor time for each tile that has some (on this machine), and no frame that would not have been drawn.
- **Texture memory:** unchanged. Two materials (flooded field, broken rock) went into free rows of `Buildings.png`.
- **Download:** 0.7 MB more: `Works.bin` is 0.89 MB, `Buildings.bin` lost the 0.23 MB of the old improvements, `Buildings.png` grew by 0.07 MB.
- **Blended ground is what costs**, not triangles: keep bare patches small and do not stack them.

### A Huge map late in the game

20 nations, 24 city-states, turn 300, 130 cities, 464 tiles with roads or rails, 1,741 improvements, 1,288 units. Made by `LateGameMaker`, which `scripts/map3d-camera.sh` accepts in place of a description. Balanced, everything explored; to know what something costs, it was taken out of the save.

| | Farthest out, 27 chunks | Default zoom, 13 chunks |
|---|---|---|
| All | 492 draw calls, 1,837,000 triangles | 226 draw calls, 1,014,000 triangles |
| of these roads and rails | 14,000 triangles, no draw call | 35,000 triangles, no draw call |
| of these improvements | 326,000 triangles, 6 draw calls | 68,000 triangles more than the wild plants that would grow there, no draw call |
| Vehicles | none (too far away) | 61, before 14 |
| Meshes in memory | 51.0 MB, of these roads 0.3 and improvements 2.8 | the same |

Against the version before (85a9149f): 1.1 to 1.4 % more triangles, 1.5 MB more, 0 to 1 draw calls more. Three runs each in turns: 352 to 358 ms farthest out, 302 to 292 ms at the default zoom, with up to 80 ms between runs of the same build, so no difference that could be measured. The atlas `Buildings.png` now is full: another material needs a larger one, which would double its memory.

This table is from before the far view below; the default zoom has hardly changed since.

### The five weakest things at the default zoom

Seen in the save of playtest 11, zoom 1, portrait and landscape, and changed ([landscape](screenshots/3d-improvements/review-landscape.jpg), before above and after below; [portrait](screenshots/3d-improvements/review-portrait.jpg), before on the left):

1. **Barns that looked like parked lorries.** Every farm of the last three eras had the same white shed beside a white bin. Now with pitched roofs in the colours usual in five parts of the world, and a row of trees against the wind.
2. **Fields like stitched cloth.** The lines that wheels leave were narrower than a pixel and broke up into dashes; now one softer line for both wheels. Less lemon yellow: ripe wheat is golden, and half of the modern crops are green.
3. **Tracks that ended in the grass** at the edge of their tile. Now neighbours who work the land agree on whether there is a track between them (`Tracks.isLane`), and those to a road reach it.
4. **Asphalt cut off in the middle of a field**, where a road ends or stops before a hill with a tunnel. It now ends where a track goes on, see above.
5. **Terraced hills all alike**, half circles open to the south. Now each follows a slope of its own, open in another direction, with beds of different length and crops.

### From high above

Below zoom 0.6 ([before and after](screenshots/3d-improvements/far-view-before-after.jpg)):

- **Third level of models** (`Prefab.distant`): the 6 to 34 faces that make up most of what is seen from above, chosen when a model is first used. Nothing is stored for it.
- **Fields, roads, borders, pavements:** a second index list over the same points with one or two large strips (`GroundBatch.farStrip`, `MeshWriter.farTriangle`).
- **Blocks** (`FarMeshes`): what is drawn from there of 2 x 2 chunks is copied into meshes of its own, once all four are built. Until then, and where something changes, they are drawn one by one. Their size counts for the memory limit, and those out of view are the first to go.

| Zoom 0.33 or less, Balanced | Before, 45 chunks | After | Playtest 11, turn 281, 51 chunks, after |
|---|---|---|---|
| Draw calls | 313 | 109 | 103 |
| Triangles | 1,552,000 | 444,000 | 498,000 |
| Buildings and improvements | 736,000 in 43 | 152,000 in 15 | 123,000 in 10 |
| Fields and roads | 323,000 in 39 | 67,000 in 15 | 52,000 in 9 |
| Borders and marks | 187,000 in 44 | 40,000 in 16 | 74,000 in 12 |
| Ground (by the 3D world session) | 253,000 in 142 | 132,000 in 46 | 146,000 in 52 |
| Simulator | 355 ms | 234 ms | 230 ms |

[Out and back](screenshots/3d-improvements/gif/zoom-out-and-back.gif), zoom 1 to 0.3: compared frame by frame, the only step is at 0.6, and it is the tint of the countries and the names; fields, roads and buildings do not visibly change.

At zoom 1 it is 227 calls and 1,029,000 triangles, before 226 and 1,014,000: ships at sea.

## Only a device can tell

Frame time and heat, whether thin things (wire, rails, ropes) flicker, and whether field edges fight with the ground in a 16 bit depth buffer: fields have fewer points on flat land than the ground under them.
