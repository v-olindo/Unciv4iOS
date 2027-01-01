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

Looked at and left as it was: walls at the coast, bridges between two banks, tunnels and cuttings, resources and improvements beside each other, units on roads. The garrison stands on the road before the gate ([picture](screenshots/continuity/garrison.jpg)).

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
- Track, roads and stations: see stage 2. Only the flat strips that are seen from farther away are not Blender's here; `claude/pbr-foundation` replaces them by baked ones.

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

**Materials.** Each part names its role (`rail_steel`, `rail_sleeper`, `rail_ballast`, `road_plain`), so there is one set for near and far. To do when `claude/pbr-foundation` is merged:
1. run `tools/tracks3d/build.py` again (it then writes the new format and the roles by itself);
2. `WayPieces.copy`: the fourth byte of the normal is `(shape.matter[i].toInt() and 0xFF) / 255f` instead of 0;
3. `Map3DScene.drawCloseWays`: `shader.set("u_relief", 7)` after `u_atlas`.

Tried in a worktree: conflicts in `CityBuilder.precinct`, `MapCamera` and `build.py`, a few lines each. Slabs and kerbs are of one stone for all cultures, as `road_paved` is another one in each.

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
- Bridges, coasts, cuttings and units on ways: `claude/continuity-2`. Until its decks are in, trains hover over today's bridges by 0.013, a fifth of the gauge, as they now run at the height of the modelled rails. Its session says that its open decks have rails at that height, and that a trial merge with ee928cc gave three conflicts, all "keep both".

- Five and six railways on one tile are a dense star of switches. It is right, and seldom seen, as the map does not join all neighbours.
- A town's houses move a little when a new road arrives, as its street needs room.
- Signals and switch stands do not move.
- Not run on a phone.
