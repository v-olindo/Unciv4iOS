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

Curves: see stage 2. On hills routes go through the same place on the flank as before, and the corners are arcs.

**Forks** (`RoadFork.kt`). Arms end at mouths; between two mouths the kerb is a curve towards the place where both edges would meet.

Tests: `ContinuityTest` (all 57 combinations of two to six arms; 720 walled towns).

## Made in Blender, and laid by rule

- **Modelled with bpy**, `tools/tracks3d`: switch stand and motor, two buffer stops, two level crossings, semaphore and colour light. Curves with the profile of a rail, bevel, array, displace and boolean modifiers; occlusion baked by Cycles; decimated for far away. 64 KB, `Tracks.bin`.
- Track, roads and stations: see stage 2. What is seen from farther away is flat: patches baked from Blender models with PBR materials on, else strips of the old atlas.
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

# Stage 2: modelled track, curves, stations, grounds of wonders

| | |
|---|---|
| Films | [over the junctions at zoom 7](screenshots/continuity/stage2-flight.gif) ([before](screenshots/continuity/stage2-flight-before.gif)), [a late game](screenshots/continuity/stage2-late-flight.gif), [a train at a station on the curve](screenshots/continuity/stage2-train.gif) |
| Before and after | [curves](screenshots/continuity/stage2-curves.jpg), [junctions at zoom 7](screenshots/continuity/stage2-junctions-zoom7.jpg), [roads at zoom 7](screenshots/continuity/stage2-roads-zoom7.jpg), [towns with a railway from every side](screenshots/continuity/stage2-towns.jpg) |
| True pixels of an iPhone 16 Pro, zoom 7, in a trial merge with `claude/pbr-foundation` and `claude/unit-models` | [a late game](screenshots/continuity/stage2-zoom7-true-late-materials.jpg), [a junction](screenshots/continuity/stage2-zoom7-true-junction-materials.jpg) |
| New | [stations, rendered in Blender](screenshots/continuity/stage2-stations-blender.jpg), [roads around the ground of a wonder](screenshots/continuity/stage2-wonder-ground.jpg) |

All but the trial merge: this branch, without materials, and with today's camera moved in to zoom 7 by the camera tool.

## Modelled track and roads

`tools/tracks3d/track.py` models each piece with bpy, straight and short: rail with foot, web and head, blade planed to a point, check rail with its blocks, fishplates, frog, three timber sleepers with splits, a concrete one, chairs and clips, two lengths of ballast with a shoulder and single stones, point rods; kerbstones, slabs, a road of earth with ruts, its banks, the edge of asphalt, milestone and posts. Modifiers and bmesh operators make the shapes, Cycles bakes the occlusion. Python draws lots for where a stone lies.

`TrackModel.kt` bends them along what `TrackWork` and `RoadFork` have laid out, so there is still no list of junctions. `CloseWays.kt` keeps them for the few tiles near enough (from zoom 2.3 on, in Balanced and Full), makes them in what time a frame has to spare, and fades them in over the flat ways, which stay below as they were. Two versions: simple ones, and from zoom 4.2 in Full those with bevels and bolts. Before the triangles run out tiles become simpler, never flat beside a modelled one.

In curves of a single line the outer rail lies up to 5 degrees higher.

**Materials.** Each part names its role (`rail_steel`, `rail_sleeper`, `rail_ballast`, `road_plain`), so there is one set for near and far. Slabs and kerbs are of one stone for all cultures, as `road_paved` is another one in each: where a culture's road is darker, as in the east, near and far differ.

## Curves

`Easing.kt`. A curve begins on the tile before and ends on the one behind it. It crosses the edge in its middle as ever, where bridges and gates are, but slanting, by up to 0.55 radians. In between it is the line of the fifth degree that is bent least, so it eases in and out. Radii in gauges:

| | Before | Now |
|---|---|---|
| Between neighbouring sides, straight tracks before and behind | 8.3 | 13.6 |
| Between sides two apart | 25 | 35 |
| Zigzag and S | as above | flatter, as both bends use the same edge |
| Between neighbouring sides at a three-way junction | 8.3 | 7.5 to 8.6 |
| At the worst junctions | 8.3 | 7.2 |
| Two sharp bends in a row to the same side; beside a town, a bridge or a hill | 8.3 | 7.6 to 8.3 |

So lone curves are much wider; junctions flow better but are *not* wider, as there is no room on their neighbours that all arms could use.

## Railways into towns

`TownRails.kt`. Two that come in over sides next to each other are one line through an open town, with a station and a platform on the curve and a footway across. Every other one ends at buffers by the square with its station beside it, also the one from the front; the garrison takes another post. Within walls all end, as the curve would not go through two gates. Wonders are not built over a railway.

Stations (`tools/tracks3d/stations.py`, bpy): brick of the steam age, stucco with an arcade, a timber hall with curled roofs, stone with a dome, steel and glass from era 6. They replace the older ones by name; the buildings session may replace them in turn.

## Grounds of wonders

`Grounds.kt`. Set `TileDecorator.groundOf` to give a tile a `Ground(x, z, radius, doorX, doorZ)`: nothing grows or is sown there, and roads go around it to its door. Radius 0.42 if a railway may pass, else 0.60. Nobody sets it yet.

## Costs of stage 2

The densest railways of a late game on a *Huge* map (4,902 tiles), which is larger than the Large one that was asked for. Before is eac03d7. Sim, without materials.

| View | Draw calls | Triangles before | after |
|---|---|---|---|
| Full, default | 93, 94 | 517,769 | 528,211 |
| Full, zoom 3.5 | 65, 78 | 601,877 | 767,310 |
| Full, zoom 7 | 38, 44 | 285,759 | 397,015 |
| Balanced, default | 93, 94 | 517,769 | 528,211 |
| Balanced, zoom 3.5 | 65, 74 | 500,358 | 613,237 |
| Balanced, zoom 7 | 38, 44 | 285,759 | 364,202 |

Units move, so their part differs by some 40,000 between runs. Modelled ways themselves take 104,000 to 178,000 triangles with the flat ones, and 6 to 8 MB within the same 48 MB for all meshes. 222 KB more in the app. Economy has none of it.

# What is left

- Hills: routes there are as before, and do not lean or ease over their edges.
- Streets within towns, turning places and torn up ways are still flat in close views.
- Forks of earth roads: where ruts cross, one lies over the other.
- Bridges, coasts, cuttings and units on ways: the second part below.

- Five and six railways on one tile are a dense star of switches. It is right, and seldom seen, as the map does not join all neighbours.
- A town's houses move a little when a new road arrives, as its street needs room.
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
| 15 | Cuts and banks are bare earth: no retaining walls, no switchbacks, no snow sheds | **done** for walls: they carry a way on a slope, and hold the slope beside a cut. No switchbacks, no snow sheds |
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

Close up, the modelled slabs, kerbs and rails of the first part go on over decks of masonry and ballast ([before and after](screenshots/continuity-2/decks.jpg)): `Strand.isFirstDeckFirm`. Slabs are 0.0095 higher there, and the road rises to that before the bridge; rails stay as high as trains run, and their sleepers are those in the ballast of the deck. Only where both the road and the deck have the same paving.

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

| Age | Quay | On it |
|---|---|---|
| Ancient | piles and boards | |
| Classical to Industrial | cut stone with steps, rings and bollards | barrels, sacks, amphorae; a treadwheel crane from the Medieval era on |
| Modern and later | concrete with fenders | portal cranes, crates |

Moles and sea walls ([before and after](screenshots/continuity-2/breakwaters.jpg)), `tools/ways3d/breakwaters.py`:

| Who and when | |
|---|---|
| Ancient | loose rock |
| Mediterranean, Classical to Industrial | Roman: concrete faced with cut blocks, on arches that let the sea through; cubes of concrete before the sea wall |
| East Asia, Classical to Industrial | split boulders fitted without mortar, in a wall that curves back |
| Others, Classical | rubble with a paved way and a parapet |
| Others, Medieval to Renaissance | two rows of timber piles with beams, rubble between them, a gangway |
| Others, Industrial | squared granite in courses, iron ladders, bollards and chains |
| Modern and later | concrete caissons with chambers, rusty sheet piles and tyres towards the ships, tetrapods towards the sea; stepped sea walls |

All are wet and dark at the water line, with weed below it. Waves break on them and around the head of the mole: `DecalBuilder.surf`, a ribbon in the mesh of the borders that the shader fills with moving lather.

## Water

[Before and after](screenshots/continuity-2/water-zoom7.jpg), at zoom 7. Foam and the light on the bottom were cells with straight edges, which looked like cracked glass. Now `tools/terrain3d/make_textures.py` follows rays of light through a rippled surface and counts where they arrive, and makes lather as a film with round holes of all sizes. In the shader, two nets of light move over each other and fade with depth; foam belongs to the shore; whitecaps are torn off the crests of waves, only in gusts and over deep water; glints of the sun come in the same patches.

## Units on ways

`Map3DScene.wayAt` is asked by everything that moves: the surface of a road is 0.012 and that of rails 0.018 above the line that `Ways` keeps, and quays have a height of their own. Before walls a garrison takes the first of ten places round the town, each also a little nearer and further out, where all its men have dry ground or a quay below them and nobody is nearer than 0.065 to the wall. Before an open town it stands as near to the front as there is room outside of the last houses, suburbs included, and is placed again once the town has been laid out. Where a large town fills a headland there is no such place, and it stands on the strip before the houses. Pictures: [units](screenshots/continuity-2/units.jpg), before on the left where there are two.

## Works beside ways

Pairs: [works](screenshots/continuity-2/works.jpg). Tracks end at the road, or beside the ballast of a railway. Who has neither on his own land nor beside it gets a lane to the first neighbour who has, whatever chance says about the others. Who has a way himself gets no lane, as it would stop at his edge. A quarry turns by up to 50 degrees until no way runs through its rock. If that is not enough it keeps the rock behind it and on one side, and where lanes come from both sides it has none.

**Rock and walls** ([before and after](screenshots/continuity-2/hills-and-garrisons.jpg)). Bare rock on hills has a second, finer pattern of cracks; its edge follows that less, and there is soil between it and the turf. Beside roads and railways from the Classical era on the land is measured on both sides: where it falls away by more than 0.046 within a step beyond the verge, a wall of dry stone (later concrete with a guard rail) carries the way; where it rises by more than 0.045 one stands at the foot of the slope. Never for less than three pieces of 0.1, nor where another way joins. `Roads.retain`.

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

- **73 pieces modelled with bpy**, `tools/ways3d`: 31 for bridges and the ford, 2 portals, 4 walls for slopes, 34 for the water's edge, 2 of rock round a quarry. 683 KB, `Ways.bin`. They replace 5 generated bridges and 2 generated portals of `Works.bin`, which stay in that file unused.
- `Buildings.bin`, `Works.bin`, `Tracks.bin` and `Ways.bin` have to begin with `BLD3`, all four, or the game refuses the pack. Run their `build.py` again after a merge.
- **Generated models: none.** Kotlin measures, chooses, places, stretches and leans the pieces. Jetties, ships at the quay and lighthouses are older models that were not made here.
- Decks take the paving of the road that leads over them, whatever people and age it is of (`Prefab.resurfaced`).

## Costs of the second part

Full quality, the whole phone. The two maps are the worst case: nothing but harbour towns, or nothing but works.

| | draw calls | triangles | meshes in memory |
|---|---|---|---|
| Harbours, usual zoom (a map of 8 harbours, 8 towns at rivers, 8 at lakes) | 97 → 101 | 224,201 → 248,173 (+11 %) | 30.6 → 38.7 MB (+27 %) |
| Harbours, nearest zoom, with the modelled roads of the first part | 34 → 46 | 140,041 → 210,322 (+50 %) | 34.8 → 46.7 MB (+34 %) |
| Works, usual zoom | 90 → 90 | 298,140 → 301,839 (+1 %) | 41.4 → 42.6 MB (+3 %) |
| Works, nearest zoom | 53 → 53 | 321,212 → 328,817 (+2 %) | the same |

Faces that look down or stand deep in the sea are left out when the pieces are packed, a third of them.

## Sources for the second part

Commons refused almost everything (429), so **only six pictures were seen**. All are of fords and early bridges: [Postbridge](https://commons.wikimedia.org/wiki/File:Postbridge_Clapper_Bridge_2005-07-21.jpg), [Tarr Steps](https://commons.wikimedia.org/wiki/File:Tarr_Steps_02.jpg), [stepping stones at Bolton Abbey](https://commons.wikimedia.org/wiki/File:SteppingStoneBoltonAbbey.jpg), [ford at Aufseß](https://commons.wikimedia.org/wiki/File:Ford_next_to_bridge_Aufsess.jpg) (Chianti, CC BY-SA 3.0), [Rawney Ford](https://commons.wikimedia.org/wiki/File:Rawney_Ford_(geograph_4388083).jpg) (John Walton, CC BY-SA 2.0), [Caesar's bridge, painted in 1814](https://commons.wikimedia.org/wiki/File:Il_ponte_di_Cesare_sul_Reno.jpg) (public domain).

Stone arches, trusses, girders, trestles and portals were modelled from general knowledge and figures in search excerpts (ring 1/10 to 1/20 of a span; trusses 1/5 to 1/10 of it high; wing walls at some 45 degrees; railway cuttings in rock 1/8:1 to 1/2:1), **without a photograph**. Quays, moles, cranes, sea walls and the quarry face likewise: Commons refused again on 2 January 2027. They should be compared with photographs once it answers.

## What is left of the second part

- Switchbacks and snow sheds (15) were not made, nor sidings at works.
- Trestles and trusses keep rails of their own, not those of `tools/tracks3d`.
