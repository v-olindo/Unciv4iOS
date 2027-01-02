# Continuity: where things meet on the 3D map

Town edges, roads into towns, forks, railway junctions. The owner's report: a field running under a wall ([picture](screenshots/continuity/owner-field-under-wall.jpg)), roads that do not line up with cities, and railways of which one "disappears" where two should join.

| | |
|---|---|
| Films | [along a road into a town](screenshots/continuity/road-into-town.gif) ([before](screenshots/continuity/road-into-town-before.gif)), [along a railway through its junctions](screenshots/continuity/rail-through-junctions.gif) ([before](screenshots/continuity/rail-through-junctions-before.gif)) |
| Every shape of junction | [railways](screenshots/continuity/all-rail-junctions.jpg), [roads](screenshots/continuity/all-road-junctions.jpg) |
| Magnified | [switches](screenshots/continuity/switches-close.jpg), [crossing](screenshots/continuity/crossing-close.jpg) |

## What was wrong, and why

Pictures are pairs, before on the left. "Close" is zoom 4, magnified; [four towns at the default zoom](screenshots/continuity/towns-default.jpg).

| # | Found | Cause | Now | Pictures |
|---|---|---|---|---|
| 1 | Fields, woods, tufts and farmhouses under and against walls and towers | Only the city's own tile knew where its walls are; they reach up to the next tiles | One `Clearing` that all tiles ask | [1](screenshots/continuity/town-walls.jpg), [2](screenshots/continuity/town-walls-2.jpg) |
| 2 | Roads ran into the wall or a tower, beside the gate | Roads aim at the middle of the city, the gate stood where the town's own avenue ends | A gate for every road; the wall turns to face it | the same |
| 3 | The road stopped at the wall, and no street went on inside | No house kept clear of it | A street from each gate to the square, kept free of houses | the same |
| 4 | The road is wider than the gate and ended square before it | | A worn or paved forecourt | the same |
| 5 | The town's ground ended at the wall; farm tracks died in the grass before it | Tracks aimed at the edge of the tile | A trodden path around the walls joins gates and tracks | the same |
| 6 | Railways stopped at the edge of the city's tile, with the station on the tile before it and a bit of road from there | | Through the wall to a station by the square | [towns with railways](screenshots/continuity/rail-into-town.jpg) |
| 7 | A bridge ran through a town wall above the gate | | The gate stands as high as the deck | [close](screenshots/continuity/bridge-gate.jpg), [pairs](screenshots/continuity/land.jpg) |
| 8 | Two railways "joined" by one fading under the other | Each route was an opaque strip with its own ballast, laid over the one before | Track laid by rule: switches, frogs, shared sleepers | [near](screenshots/continuity/rail-junctions-near.jpg), [late game](screenshots/continuity/late-game.jpg) |
| 9 | From some arms of a junction one could not get to the next one | Neighbouring sides were not joined if there was another way | Every arm with every other | the same |
| 10 | Forks of roads were strips lying on each other | | One surface with round corners, ruts along every way through it | [near](screenshots/continuity/road-forks-near.jpg) |
| 11 | Slabs turned into gravel in one line at a border | Each tile takes the age of its owner | The older surface runs out over the newer one | [close](screenshots/continuity/road-at-border.jpg) |
| 12 | Roads lay on ploughed fields | Fields did not ask where roads are | Fields are cut in line with the road | [films](screenshots/continuity/road-into-town.gif) |
| 13 | Reeds grew through the decks of bridges | They were planted without asking anybody | They ask the `Clearing` | |
| 14 | Carts and cars drove on the railway within towns | The railway counted as one of the town's lanes | Left out | |
| 15 | Hair-thin gaps between tiles in roads | Both ended exactly at the edge | They overlap by a hair | |
| 16 | Buffer stops, level crossings | Rough shapes | Modelled anew, with switch stands and signals | [pieces](screenshots/continuity/blender-pieces.jpg), [crossing](screenshots/continuity/land-2.jpg) |

Left to the second part below: walls at the coast, bridges, tunnels and cuttings, improvements beside each other, units on roads. The garrison stands on the road before the gate ([picture](screenshots/continuity/garrison.jpg)).

## Rules

**Clear of walls and ways** (`buildings/Clearing.kt`, `TownRing.kt`). `CityPlan.ring` is the wall with its gates, as data. `TileDecorator.townOn` lays out a city once, whoever asks first, the city or a tile next to it, and keeps the last 24. Every tile makes a `Clearing` of the walls next to it and all ways on it and around it:
- `Site.at` asks it for everything wild, with the room it needs to its sides; `Works` for buildings, fences and trees of farms; a city's gardens likewise.
- Fields are not only refused but cut (`fit`), so they end in line with the wall or the road. Too small a rest is left to the grass.
- From the line of a wall 0.12 to a field and 0.13 to what grows wild. Banks and towers reach out by 0.08.

**Gates.** For each side with a road the wall gets a stretch across it, as far out as needed, and the gate stands there. The avenue bends to a road from the front, or away from a railway there. Where a railway comes in, the wall is open between two towers, as at York in 1841.

**Track** (`TrackWork.kt`). There is no list of junctions. All routes lie on top of each other, and:
1. A rail that runs where one lies already is the same rail. Where it leaves that one, it does so as the blade of a switch.
2. Where a rail crosses the groove in which flanges run, it has a gap. That makes frogs and diamond crossings.
3. Opposite each flat frog lies a check rail; sleepers under a switch are as long as both tracks are wide, until the tracks are far enough apart for two sets.

Curves are arcs, as wide as the tile allows: radius 25 gauges between sides two apart, 8.3 between neighbours. Real branch lines have some 60 and trams 7 to 10, so this is as tight as a toy, but even. On hills routes go through the same place on the flank as before, and the corners are arcs.

**Forks** (`RoadFork.kt`). Arms end at mouths; between two mouths the kerb is a curve towards the place where both edges would meet.

Tests: `ContinuityTest` (all 57 combinations of two to six arms; 720 walled towns).

## Made in Blender, and laid by rule

- **Modelled with bpy**, `tools/tracks3d`: switch stand and motor, two buffer stops, two level crossings, semaphore and colour light. Curves with the profile of a rail, bevel, array, displace and boolean modifiers; occlusion baked by Cycles; decimated for far away. 64 KB, `Tracks.bin`.
- **Assembled while the game runs, in Kotlin:** rails, sleepers, ballast, kerbs, forecourts, paths. They have to follow hills, rivers and 57 shapes. They are flat strips with textures of the existing atlas, which is *not* made in Blender.
- With PBR materials on, track, ballast and roads are patches baked from Blender models. Sleepers and rails of a junction are cut out of the patch of the track itself, so that both have one colour; where they are in it is in `Roads.trackWork`. Whoever changes the pattern `rail_track` has to keep sleepers 0.65 m apart and the rails where they are.

## Sources

Read directly unless marked. Nothing was copied; the pictures were only looked at and are not in the repository.

- Anatomy of a switch: [Turnout drawing](https://commons.wikimedia.org/wiki/File:Turnout_drawing_with_US_terminology.png) (SCHolar44, CC0), [Railroad switch](https://en.wikipedia.org/wiki/Railroad_switch). LMS turnouts of 1 in 8, 10, 12 have radii of 130, 208, 293 gauges.
- [Lever stand at Oulu](https://commons.wikimedia.org/wiki/File:Railway_turnout_-_Oulu_Finland.jpg) (public domain): lantern, weight half red and half white, two long timbers.
- [Wye at Lüderitz from the air](https://commons.wikimedia.org/wiki/File:Gleisdreieck_L%C3%BCderitz_Namibia_(2019).jpg) (Hp.Baumeler, CC BY-SA 4.0): a triangle with hollow sides and needle-sharp tips. [Newark wyes](https://commons.wikimedia.org/wiki/File:Aerial_view_of_Newark_wyes,_December_2018.JPG) (Pi.1415926535, CC BY-SA 3.0). [Double slip at Munich](https://commons.wikimedia.org/wiki/File:Double_slip_at_Munich_central.jpg) (Björn Laczay, CC BY 2.0). [Buffer stop at Scarborough](https://commons.wikimedia.org/wiki/File:Scarborough_Buffer_Stop.jpg) (CC BY-SA 4.0). [Frog and check rails](https://commons.wikimedia.org/wiki/File:Eisenbahnweiche_detail.jpg) (CC BY-SA 3.0).
- Sleepers 1.8 gauges long, 0.34 to 0.55 apart: [Railroad tie](https://en.wikipedia.org/wiki/Railroad_tie). Curves: [Minimum radius](https://en.wikipedia.org/wiki/Minimum_railway_curve_radius).
- Open ground before walls: [Pomerium](https://en.wikipedia.org/wiki/Pomerium). Seen only as search excerpts: widths of berms and ditches (17 to 36 m together), [York's station of 1841](https://en.wikipedia.org/wiki/York_railway_station_(1841)) within the walls.
- Not found: a source for how wide forks are rounded, and a picture of a road before a gate. Both are by eye.

## Costs

Before is `claude/nifty-feynman-tzh6tc` at 65126d1.

Benchmark, Balanced, landscape, the highest value of each scene:

| Scene | Draw calls | Triangles before | after | Meshes MB before | after |
|---|---|---|---|---|---|
| early | 111, 111 | 314,076 | 313,865 | 14.9 | 14.9 |
| late-open | 149, 149 | 890,570 | 888,715 | 43.6 | 43.7 |
| late-far | 195, 195 | 755,378 | 754,826 | 47.9 | 48.0 |
| late-middle | 168, 168 | 1,107,141 | 1,104,148 | 47.8 | 48.0 |
| late-near | 136, 137 | 806,142 | 805,425 | 47.1 | 47.8 |
| late-zoom | 196, 195 | 884,529 | 882,972 | 47.6 | 47.6 |

Made to be hard, Full quality: 26 junctions side by side, and seven walled towns with roads and fields.

| View | Draw calls | Triangles before | after | Meshes KB before | after |
|---|---|---|---|---|---|
| junctions, zoom 2 | 38, 38 | 309,189 | 318,225 | 19,127 | 21,276 |
| junctions, zoom 1 | 59, 59 | 235,654 | 250,624 | 23,947 | 26,881 |
| towns, zoom 2 | 43, 43 | 366,327 | 366,873 | 41,546 | 41,876 |
| towns, zoom 1 | 68, 68 | 331,682 | 332,688 | 48,178 | 48,442 |

No new texture or shader, and no new draw call. 64 KB more in the app. All within the budgets; `turn-281` and `turn-282` in Full are over the warning level for Java's heap (189 MB), and it was not measured in Full before. Times on a phone are not known.

## What is left

- Five and six railways on one tile are a dense star of switches. It is right, and seldom seen, as the map does not join all neighbours.
- A town's houses move a little when a new road arrives, as its street needs room.
- A railway that comes in only from the front still has its station there, and the garrison stands beside or on its platform.
- Signals and switch stands do not move.
- Not run on a phone.

# Second part: water, hills, units and works

Four maps made for it (rivers, coasts, hills, improvements; eight nations and ages on each), one with units, and the America save of 281 turns on a Large map.

## Audit

![Numbered](screenshots/continuity-2/audit.jpg)

| # | Found | Now |
|---|---|---|
| 1 | The quay is one short straight block on a round shore; ships lie over the beach | **done**: a quay follows the shore as it runs, a mole shelters the ships, they lie alongside |
| 2 | The main gate opens into the sea, and its forecourt hangs over the water | **done**: the ground before the gate is filled up and paved to the quay |
| 3 | Walls stand in the surf without a footing, the path around them runs into the water | **done**: sea walls with a footing of stone, and room for the path |
| 4 | Where a river passes a town the wall stands on the bare bank: no embankment, no steps | **done** for walled towns: embankments. Towns without walls keep a natural bank |
| 5 | A harbour for the high seas on a lake of one tile | **done**: on a lake a quay and rowing boats, no mole, no sea ships |
| 6 | Fences of fields go on over the beach into the water | **done**: fences end above the beach |
| 7 | One slab 0.72 long for every river, however wide: piers on land, no abutments | **done**: put together over the water that is there |
| 8 | The roadway of the bridge is not that of the road | **done**: the deck is the road, in one piece |
| 9 | "Arches" that were posts; a hard wedge of earth over the water beside them | **done** |
| 10 | Bridges before anybody could build them | **done**: fords |
| 11 | Black tears in mountains beside a cut | **done**: two tiles did not agree about their edge |
| 12 | A road lies up the face of a cliff, far above the tunnel it belongs to | **done**: where two ages of road meet at a border, one was spread over the other on top of the mountain |
| 13 | Ways in the hills have kinks where tiles meet | open; curves are the first session's |
| 14 | Portals stand free on low ridges like gallows | **done**: modelled anew with wing walls and the rock they are in |
| 15 | Cuts and banks are bare earth: no retaining walls, no switchbacks, no snow sheds | open; deep cuts are steep rock faces now |
| 16 | Units on roads in the hills stand right; on bridges their feet were a little below the boards | **done**: feet stand on the surface of roads, rails, bridges and quays; garrisons keep out of the surf and the town wall |
| 17 | No track leads from works to a railway, no siding | **done** for tracks: they end beside the ballast. No sidings |
| 18 | Works in the second row from a road often have no track | **done**: a lane leads over the land of a neighbour who has a way |
| 19 | Fishing boats belong to no landing place | **done**: a landing stage on the nearest shore, with boats and nets by age |
| 20 | Quarries are pale steps on a meadow, without a rock face around them | **done**: a horseshoe of living rock in benches round the pit, or half of one. Where lanes come in on both sides there is no room for it |

Found by a test, not seen: the game would stop with an error where two ways of unequal length leave a mountain by one tunnel. Fixed.

## Bridges

Before on the left: [roads, nearest zoom](screenshots/continuity-2/bridges-road-close.jpg), [railways, nearest zoom](screenshots/continuity-2/bridges-rail-close.jpg), [usual zoom](screenshots/continuity-2/bridges-default.jpg); [roads](screenshots/continuity-2/bridges-road-lens2.jpg) and [railways](screenshots/continuity-2/bridges-rail-lens2.jpg) through a lens of 2. At [zoom 7](screenshots/continuity-2/zoom7.jpg), in a trial merge with `claude/unit-models`. A late game: [pairs](screenshots/continuity-2/late-game.jpg).

| Age | Road | Railway |
|---|---|---|
| Ancient | ford: a gravel bed seen through the water, stepping stones, a pole on each bank | |
| Classical | timber on piles; stone arches in the Mediterranean and East Asia | |
| Medieval to Industrial | stone arches, with balustrades in East Asia | arches where there were masons, else a timber trestle |
| Modern | pony truss on stone abutments | through truss on stone abutments |
| Atomic and later | concrete girders on columns | plate girders with a ballast trough |

**Rules** (`buildings/Bridges.kt`, `Ways.Bridge`)
1. River and banks are measured along the way, over its whole width. Abutments stand 0.012 beside the water, spans are as many as come closest to their usual length, and a pier stands wherever two of them meet.
2. Walls lead from there up the bank, and end where that is as high as the deck. So do parapets.
3. What is below the deck is stretched to the height above the water, what is above it is not. Plinths and arches always begin at the water line.
4. The deck is one piece with the texture of the road or track, curved as the heights in `Ways` are, and dips under the road at both ends.
5. Roads go through the river if neither of the two tiles belongs to somebody beyond the Ancient era, and no hills are beside it. Who can build bridges builds them from his side.

## Hills

Pairs: [tunnels and cuts](screenshots/continuity-2/hills.jpg). `Earthworks`: a cut is as steep as before up to 0.22 beside the track, and a rock face from there on. So it ends within 0.64, and each tile looks that far beyond its corners. A way with more than 0.10 of land above it is inside of the mountain, and is not drawn on top of it; nor do roads of two ages run out over each other inside of a tunnel.

## Coasts, harbours and river banks

Before on the left: [harbours, nearest zoom](screenshots/continuity-2/harbours-close.jpg), [usual zoom](screenshots/continuity-2/harbours-default.jpg), [towns on rivers](screenshots/continuity-2/river-towns.jpg), [towns on lakes](screenshots/continuity-2/lake-towns.jpg); at [zoom 7](screenshots/continuity-2/coast-zoom7.jpg), in a trial merge with `claude/unit-models`.

**Rules** (`buildings/Waterfront.kt`, `CityBuilder.harbour`)
1. On 120 rays from the middle of the town its edge (the wall, or the last houses) and the water are measured. Where they are closer than 0.17 (sea), 0.30 (river) or 0.42 (harbour), there is a waterfront.
2. It is never nearer than 0.115 to a wall, and otherwise just off the water's edge. It is smoothed, and then divided into pieces of 0.10, each stretched by what is missing.
3. The ground between wall and quay is filled up and paved as the roads of that people and age are. Its ends taper, and a return wall leads back into the land.
4. Ships are moored where the harbour looks at the sea; elsewhere there is a sea wall with stone at its foot, and along rivers an embankment. Nothing goes across a bridge or a ford.
5. The mole begins at the end of the harbour that is further from the viewer, curves around the ships, and carries the lighthouse. It needs five pieces of open water, or there is none.
6. Towns without walls get a promenade of even width at the sea, and leave their rivers as they are.

| Age | Quay | Mole | On it |
|---|---|---|---|
| Ancient | piles and boards | loose rock | |
| Classical to Industrial | cut stone with steps, rings and bollards | stone with a parapet on the sea side | barrels, sacks, amphorae; a treadwheel crane from the Medieval era on |
| Modern and later | concrete with fenders | concrete and tetrapods | portal cranes, crates |

## Units on ways

`Map3DScene.wayAt` is asked by everything that moves: the surface of a road is 0.012 and that of rails 0.018 above the line that `Ways` keeps, and quays have a height of their own. A garrison takes the first of ten places round the town, each also a little nearer and further out, where all its men have dry ground or a quay below them and nobody is nearer than 0.065 to the wall. Pictures: [units](screenshots/continuity-2/units.jpg), before on the left where there are two.

## Works beside ways

Pairs: [works](screenshots/continuity-2/works.jpg). Tracks end at the road, or beside the ballast of a railway. Who has neither on his own land nor beside it gets a lane to the first neighbour who has, whatever chance says about the others. Who has a way himself gets no lane, as it would stop at his edge. A quarry turns by up to 50 degrees until no way runs through its rock. If that is not enough it keeps the rock behind it and on one side, and where lanes come from both sides it has none.

## Films

| | |
|---|---|
| Roads | [ford](screenshots/continuity-2/ford.gif), [timber](screenshots/continuity-2/timber.gif), [East Asian arches](screenshots/continuity-2/asian-arches.gif), [stone arches](screenshots/continuity-2/stone-arches.gif), [truss](screenshots/continuity-2/road-truss.gif), [concrete](screenshots/continuity-2/concrete.gif) |
| Railways | [arches](screenshots/continuity-2/viaduct.gif), [trestle](screenshots/continuity-2/trestle.gif), [truss](screenshots/continuity-2/rail-truss.gif), [plate girder](screenshots/continuity-2/plate-girder.gif) |
| Hills | [cutting and tunnel](screenshots/continuity-2/cutting-and-tunnel.gif), [before](screenshots/continuity-2/before-cutting-and-tunnel.gif) |
| Coasts | [walled town](screenshots/continuity-2/coast-walled.gif), [before](screenshots/continuity-2/before-coast-walled.gif); [modern town](screenshots/continuity-2/coast-modern.gif), [before](screenshots/continuity-2/before-coast-modern.gif) |
| Units | [riders over a bridge](screenshots/continuity-2/march-bridge.gif) |

Tests: `CoastsTest` (quays between wall and water, without gaps, sharp corners or hard ends; feet on them; none across a bridge; every people and age has every piece; tracks from all who work beside a way or behind one, and no lane that ends at an edge). `BridgesTest` (bridges of all types from bank to bank, without gaps or steps, the same from both tiles; fords; mountains without cracks).

## Blender, and laid by rule

- **58 pieces modelled with bpy**, `tools/ways3d`: 31 for bridges and the ford, 2 portals, 23 for the water's edge, 2 of rock round a quarry. 491 KB, `Ways.bin`. They replace 5 generated bridges and 2 generated portals of `Works.bin`, which stay in that file unused.
- **Generated models: none.** Kotlin measures, chooses, places, stretches and leans the pieces. Jetties, ships at the quay and lighthouses are older models that were not made here.
- Decks take the paving of the road that leads over them, whatever people and age it is of (`BuildingBatch.Cover`).

## Costs of the second part

Full quality, the whole phone. The two maps are the worst case: nothing but harbour towns, or nothing but works.

| | draw calls | triangles | meshes in memory |
|---|---|---|---|
| Harbours, usual zoom (a map of 8 harbours, 8 towns at rivers, 8 at lakes) | 97 → 97 | 224,201 → 244,202 (+9 %) | 30.6 → 37.2 MB (+22 %) |
| Harbours, nearest zoom | 34 → 35 | 140,041 → 168,974 (+21 %) | 34.8 → 43.0 MB (+24 %) |
| Works, usual zoom | 90 → 90 | 298,140 → 301,839 (+1 %) | 41.4 → 42.6 MB (+3 %) |
| Works, nearest zoom | 53 → 53 | 321,212 → 328,817 (+2 %) | the same |

Faces that look down or stand deep in the sea are left out when the pieces are packed, a third of them.

## Sources for the second part

Commons refused almost everything (429), so **only six pictures were seen**. All are of fords and early bridges: [Postbridge](https://commons.wikimedia.org/wiki/File:Postbridge_Clapper_Bridge_2005-07-21.jpg), [Tarr Steps](https://commons.wikimedia.org/wiki/File:Tarr_Steps_02.jpg), [stepping stones at Bolton Abbey](https://commons.wikimedia.org/wiki/File:SteppingStoneBoltonAbbey.jpg), [ford at Aufseß](https://commons.wikimedia.org/wiki/File:Ford_next_to_bridge_Aufsess.jpg) (Chianti, CC BY-SA 3.0), [Rawney Ford](https://commons.wikimedia.org/wiki/File:Rawney_Ford_(geograph_4388083).jpg) (John Walton, CC BY-SA 2.0), [Caesar's bridge, painted in 1814](https://commons.wikimedia.org/wiki/File:Il_ponte_di_Cesare_sul_Reno.jpg) (public domain).

Stone arches, trusses, girders, trestles and portals were modelled from general knowledge and figures in search excerpts (ring 1/10 to 1/20 of a span; trusses 1/5 to 1/10 of it high; wing walls at some 45 degrees; railway cuttings in rock 1/8:1 to 1/2:1), **without a photograph**. Quays, moles, cranes, sea walls and the quarry face likewise: Commons refused again on 2 January 2027. They should be compared with photographs once it answers.

## What is left of the second part

- Curves in the hills still bend where tiles meet (13). Retaining walls beside cuts, switchbacks and snow sheds (15) were not made, nor sidings at works.
- Bridge rails are not yet the pieces of `tools/tracks3d`.
- A garrison's place takes the walls into account only once the town has been built, so it may change once after a game is loaded.
