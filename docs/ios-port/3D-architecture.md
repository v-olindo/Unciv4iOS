# 3D world map: architecture

Status: playable and **on by default** (`GameSettings.map3d`), but not yet run on a device by us. Where it does not work the flat map takes over by itself, see [When something fails](#when-something-fails); it can also be chosen under Options > Display > "3D map". What the first run on a phone has to show: [checklist](#first-device-run-checklist). Screenshots: `screenshots/3d/`, and before/after pairs of the environment in `screenshots/3d-world/`.

## Principle

The 3D map is an alternative *view* of the world screen, not a second game UI.
`WorldMapHolder` stays the owner of scroll, zoom, selection, move/attack logic and overlay buttons. When the setting is on,
it creates a `Map3DView`, hides its Scene2D tile tree, and asks the view to draw and to answer "what is under this finger?".

| Concern | 2D | 3D (default) |
|---|---|---|
| Camera position and zoom | `ZoomableScrollPane` scrollX/scrollY/scaleX | **same values**, converted to a perspective camera each frame |
| Pan, pinch, wheel, keyboard, minimap, "next unit" centring, state restore | `ZoomableScrollPane` | same code; finger deltas are corrected for the tilt |
| Tile under the finger | `TileGroupMap.hit` | unit flags, then unit figures, then a ray against the land with its trees and houses; then the **same** `onTileClicked` |
| What a tap or long press means (stack cycling, city banner, inspection) | `WorldMapHolder.addClickListener` | **same listener**; only `findTarget` differs |
| Selection, move, attack, swap, roads, spies | `WorldMapHolder` | unchanged |
| Lenses | `LensMapLayer` draws `LensOverlay` | same `LensOverlay`; grid and range areas read from `LensMapLayer` |
| Which tiles are highlighted, and why | `WorldMapTileUpdater` writes to `TileLayerOverlay` / `TileLayerMisc` | unchanged; 3D reads the resulting colours |
| Unit flags, city buttons | Scene2D tile layers | **the same actors**, moved each frame to the projected tile position |
| Resource and improvement icons, yields | Scene2D tile layers | signs and numbers in the scene (`MapMarkers`, `MapYields`); the actors are hidden |
| Terrain, water, fog, borders, trees, roads, unit art | tileset sprites | `map3d` package |

What this buys: one set of game rules, no fork of the overlay logic, mods and the 2D renderer untouched.
What it costs: the hidden `TileGroup`s still exist and still update, so 3D mode uses the 2D mode's memory plus its own.
Making `TileGroup` art lazy is the obvious later saving.

## Files

All new code is in `core/src/com/unciv/ui/screens/worldscreen/worldmap/map3d/`.

| File | Job |
|---|---|
| `Map3DView` | Per-`WorldScreen` glue: camera sync, projected Scene2D overlay, picking, unit animation, ambient redraw timer |
| `Map3DScene` | GPU resources that outlive a `WorldScreen` (a new one is built every turn): chunks, fog and highlight textures, shaders |
| `Map3DCamera` | Scroll/zoom to camera, projection, picking ray. Pure maths, unit tested |
| `HexGrid3D` | Tile index to world position, neighbours, world-wrap width, world position to tile |
| `TerrainField` | Pure function: world (x, z) to height, colour, material. Unit tested for seams |
| `TerrainChunkBuilder` | Ground mesh of a chunk |
| `TileDecorator` | What stands on a tile: hands over to the files below, builds resources itself |
| `FarView` | From afar: badges for armies, names of cities and nations |
| `MapMarkers` | Signs beside resources and burnt improvements |
| `Atmosphere` | Mist, snow, dust, birds, fish, whales |
| `Borders` | Borders as a slim painted line on the ground |
| `Site` | The tile being decorated: finds places on it, the same ones every time |
| `Flora`, `Fauna` | Plants by terrain and latitude; animals that graze and wander |
| `CityBuilder`, `Wonders` | Cities by culture, era, population and buildings; world wonders inside them |
| `buildings/` | `CityPlan`: streets, lots and walls of a city (pure, unit tested). `Works`, `Fields`, `Countryside`: improvements, see [3D-improvements.md](3D-improvements.md). `Ways`: where roads and rails run; `Roads` draws them, `Traffic` drives on them. `TrackWork`, `RoadFork`: junctions. `TownRing`, `Clearing`: walls with their gates, and what has to stay clear of them, see [Continuity.md](Continuity.md). `Prefabs`: models made by `tools/buildings3d`. `BuildingBatch`, `GroundBatch`: meshes |
| `NaturalWonders` | Landmarks |
| `RangeRings` | How far aircraft reach |
| `MapYields` | What tiles yield |
| `PropBuilder` | Solids all of these are made of, collected into one mesh per chunk |
| `ShadowMask` | Shadows of all scenery, baked into one texture |
| `Fight3D` | Timeline of one attack |
| `FlagCrowd` | Whether so many flags are in view that all are drawn smaller. Laid out twice a frame at most: asking until size and number agree never ended where they could not |
| `LossMark` | Marks where the player lost a unit that land hides |
| `Sinking` | How ships go down, and what the sea shows of it |
| `Map3DTextures` | Fog and highlight textures, generated ground patterns |
| `Map3DShaders` | All GLSL |
| `BillboardBatch` | Sprites from the existing atlases as camera-facing quads |
| `benchmark/` | The benchmark in the options: `BenchmarkWorld` (a fixed small world), `BenchmarkScreen` (flies over it and takes the time), `BenchmarkResults` (pure, unit tested) |
| `models/UnitModels` | Model lookup, loading, rigid-skinned drawing |

Coordinates: x right, y up, z towards the viewer. One unit is a hex's corner radius, i.e. `HexMath.hex2WorldCoords` with y negated into z.

## Rendering

**Terrain.** Each tile is a hexagonal patch of a triangular lattice. Heights and colours come from one continuous function of world position:
a smooth, noise-warped blend of the tile and its six neighbours. Two tiles therefore compute identical values on their shared
edge, so there are no cracks, no outlines and no edge art. Tiles are grouped in 8x8 chunks: one mesh, one draw call each, culled to the view.
A coarser index buffer over the same vertices is used when zoomed out.

**Water** is part of the terrain mesh. Vertices below sea level are drawn flat at sea level and keep their depth, which the fragment
shader turns into colour, ripples and shoreline foam. No second pass and no blending. Rivers use the same path: each vertex carries its distance to the nearest river edge. The shader makes a bed of it that gets deeper towards the middle, with a muddy bottom and banks of earth and gravel; the land slopes down to it. Rivers have pools and narrows and widen towards the sea; reeds, shingle and bushes grow along them (`Flora.riverBanks`). [Before and after](screenshots/3d-world/rivers-before-after.jpg).

**Fog of war** is a small texture over the world (red: explored, green: currently visible), blurred across tile borders.

Land explored before but not in view now is the same land in the dusk: darker and with little colour left (`dusky` in the shaders), so that relief, coasts and woods stay readable. Nothing moves there: the sea is still, trees do not sway, cloud shadows end at its edge, and animals and mills stand still. Unexplored land is blank paper. [Before and after](screenshots/3d-world/fog-of-war-before-after.jpg), which also shows the rock described below.

**Borders** (`Borders`) are one slim line with a faint wash of its colour inwards. It follows the edges between the tiles, smoothed over three of them to either side (`Borders.follow`, `smooth`), as hexagons in a row would give it one lobe each; and it wanders a little with a noise. All of that depends only on the place and on who owns what there, so what neighbouring tiles and nations draw fits together. Where three owners meet, or at the edge of what is known, the corner stays put. It strays up to about 0.35 units from the hexagon; a tile's middle is 0.87 away. [Smoothing before and after](screenshots/3d-world/borders-smoother-before-after.jpg). A dark line reads as a ditch, so where a nation's first colour is nearly black (most city-states) its second colour is the line and the black one a hairline outside; deep colours are brightened. A blue line on land would pass for a stream, so blues become a pale line with the blue beside it. Before and after: [zoom 1 and 2](screenshots/3d-world/borders-before-after.jpg), [at sea](screenshots/3d-world/borders-sea-before-after.jpg).

**Flat land is flat.** Without the Hill feature it only has a swell of 0.055 units, longer than a tile (`Relief.Flat`; it was 0.19 within a tile, which read as hill country). Flood plains, and tiles where the player knows of a farm, plantation, pasture or polder, have 0.012 and lower foothills (`isLevel`). The ground goes by what the player knows, or it would give away what others build. [A farmed plain](screenshots/3d-world/level-plains-before-after.jpg), [plains and hills](screenshots/3d-world/plains-and-hills-before-after.jpg), before and after.

**Marks on tiles** (highlight, movement range, grid, lens; `Map3DShaders.PAINT`) are painted on the ground and again on fields, roads and pavements, which would hide them otherwise.

**Why the old selection was blurry** (lines as of `aa82ccc`). Around a city, and around a tile with woods or a slope, the ring was the 64-texel soft dot of the effects texture (`Map3DTextures.kt:446`, alpha fading from 0.15 of its radius to its edge) stretched across two bands 0.20 and 0.11 world units wide (`Map3DView.kt:3306-3307`), so its soft edge grew with the zoom and the screen; on open ground it was a band of fixed width in tile radii painted by the terrain shader (`Map3DShaders.kt:327-328`). The scene's buffer was not the cause: it has the screen's full resolution except in Economy (`Map3DView.drawScene`).

**Sharpness of lines** ([selected unit](screenshots/outlines/selected-unit-pixels.jpg), [city](screenshots/outlines/selected-city-enlarged.jpg)). Nothing that marks a tile or unit is a picture or a band of fixed width on the land: widths are in points on the screen (the camera's points, 393 across a phone's short side) and every edge is one pixel of analytic antialiasing, so lines are as sharp on a phone with three pixels to a point, and as wide at any zoom.
- What `PAINT` draws measures each pixel's distance to the side of its tile (`pointsFromSide`). The size of a pixel on the land comes from `gl_FragCoord.w` and the camera's tilt (`u_pixel`), so no derivatives extension is needed. White highlights, which are where a unit can go, show in a cool blue; white is for what is chosen.
- The chosen tile, the ring around the chosen unit, the brackets at targets and the way about to be taken are `Outlines`: one mesh, refilled with the sprites, widened in the vertex shader, one draw call plus one more that shows faintly what houses, trees and hills hide. A chosen unit's tile has a glint going round, a chosen city a line with a fine companion in its colour that breathes; both move only with the ambient frames and ask for none of their own. A target's brackets replace the tileset's crosshair picture, in 3D only.
- Straight stretches are merged before widening (`keepBends`), or a wide glow folds over itself at the corners of a small tile.

**In motion** (true speed): [sea and coast](screenshots/3d-world/gif/sea-and-coast.gif), [river](screenshots/3d-world/gif/river.gif), [cloud shadows](screenshots/3d-world/gif/cloud-shadows.gif) (slow on purpose), [from far to close](screenshots/3d-world/gif/far-to-close.gif).

**Pictures for other screens** (`StillView`) show one city from low down or, with `looksDown`, a set of tiles from high up, as large as they fit into an area (`centerIn`; never nearer than about four tiles). `project` says where a place on a tile is seen and `tileAt` which tile is at a place, so a screen can put its own marks on top ([example](screenshots/3d-world/city-work-area.jpg), with dots at the middles and corners of a city's tiles). All of them share one buffer, which the world screen uses too: they only work on other screens, and one that becomes visible after another needs `invalidate`.

**Steep faces** take their rock pattern from the side they lean to the most (`cliff`), blended where a slope lies askew. The pattern seen from above fades out there, or it would be drawn out into stripes. Only ground with hills or mountains near pays for all of this; flat land does not read the side view at all. The rock in `Ground.png` is no height as the other three channels are, but the light on broken faces (`make_textures.rock`): the sun never moves, so edges come out crisp without reading it again for the slope. Snow lies over the same faces.

**Signs beside resources** (`MapMarkers`) take the place of the flat map's round icons: original pictures on a seal, on a post in the ground. The seal says the kind by colour and shape: bonus a wooden disc, luxury a teal flower with a gold rim, strategic a steel hexagon, and a red square on its corner where an improvement has to be repaired. They only stand where they say something new: at luxury and strategic resources nobody uses yet, at bonus resources when seen from afar, at the selected tile, and everywhere in the resources lens (with a star where the resource is being used). Improvements have none, as they can be seen. For resources of mods the mod's own picture goes on the seal, or a sack. `tools/markers3d/tokens.py` draws them into `android/Images.MapMarkers`. [The designs tried](screenshots/3d-world/marker-options.jpg). Signs make way: there is none in a city, none beside a unit unless its tile is selected or the lens is on, and beside a city it stands on the side away from the houses. [Before and after](screenshots/3d-world/signs-make-way-before-after.jpg).

**Yields of tiles** (`MapYields`) use pictures of the same family (`MapMarkers/Yield ...` and `Digit ...` from `tools/markers3d`), without grey discs. In the yields lens the numbers have an outline of their own, as any plate behind them hides the land once it is on every tile ([what was tried](screenshots/3d-world/yield-numbers-options.jpg)). They are not actors, which cost up to 30% of a frame: all of a stretch of 24 x 24 world units is one mesh and one draw call, worked out when it first comes into view. Below zoom 0.8 only the tiles that the player's cities can work show something, and only what they give most of, if it is 2 or more ([before and after](screenshots/3d-world/yields-far-before-after.jpg)); without a city, all tiles do. The flat map and the city screen keep the icons of the rest of the game. [Icons before and after](screenshots/3d-world/yields-before-after.jpg).

**Fallout** (`TerrainField.burnt`, `Flora.burntLand`, `TileDecorator.ashes`): ash and soot instead of grass, charred trunks (`PropBuilder.snag`), a sickly haze and falling ash; what grew there is charred, herds are gone. Nobody records where a bomb came down, so the crater (`Relief.Blast`) is on the tile with the most fallout around it, unless that is a city. A city with fallout on two sides stands on burnt ground and keeps at least the second stage of damage until the land is cleaned, whatever its health. Gardens, crops and trees of such a city are dead too (`GroundBatch.scorch`, [before and after](screenshots/3d-world/fallout-gardens-before-after.jpg)). [Before and after](screenshots/3d-world/fallout-before-after.jpg), [moving](screenshots/3d-world/gif/fallout.gif).

**In the cold** live a few reindeer (tundra), foxes (snow) and seals (ice), on tiles with nothing else on them (`TileDecorator.coldLife`). [Picture](screenshots/3d-world/cold-life.jpg).

**Small life** (`Atmosphere`, all of it a function of tile and time): [mist](screenshots/3d-world/gif/life-mist.gif) in jungle and marsh, [gusts of snow](screenshots/3d-world/gif/life-snow.gif), [dust devils](screenshots/3d-world/gif/life-dust-devil.gif), [gulls](screenshots/3d-world/gif/life-gulls.gif) along the coast, songbirds over woods, [leaping fish and spouting whales](screenshots/3d-world/gif/life-fish-and-whale.gif). In the shaders: [gusts](screenshots/3d-world/gif/life-wind.gif) that run through grass, crops and trees (`GUST`), and [waves that run up the beach](screenshots/3d-world/gif/life-surf.gif). It only goes on in frames that ambient animation draws anyway, where somebody is there to see it, and not in Economy or from far away. `TileDecorator.stir` says where. A marsh tells the shader that it is not the sea by a river value just below 1.

**Reach of aircraft** (`RangeRings`): a line of dashes around where they can strike (orange-red with a light rim) and one around where they can move to (pale blue), instead of a colour on every tile, which hid half the world once a bomber was selected. Borders may have any colour, so the form tells them apart: dashes, each with a dark outline, marching on while the map is alive. The mesh holds only the middle of the line; its width and dashes are made in the shader (`RANGE_FRAGMENT`), so zooming costs nothing. They are not dimmed in the fog of war, hidden while weapons fly, and end at the edge of the world. Cities and carriers it can move to are marked. The blast of a nuclear weapon is filled and has a line of its own, yellow. Such a weapon may be aimed at any tile, so only seen enemies and the chosen tile are marked as targets ([with marks on every tile, and now](screenshots/3d/life/gif/big-battles/nuke-aim-before-after.jpg)). Filled too are the few tiles a land or sea unit can reach. [Before and after](screenshots/3d-world/range-dashes-before-after.jpg), [marching](screenshots/3d-world/gif/range-dashes.gif), [with a strike, still with plain lines](screenshots/3d-world/gif/bomber-range.gif).

**Bombs and sweeps** can go to any tile, so not every tile has a target mark: the line shows the reach, a yellow one what a bomb would destroy, and marked are only enemies the player can see, enemy cities, and the tile that was chosen. [Before and after](screenshots/3d-world/nuke-sweep-targets-before-after.jpg).

**Opening a game:** the first frame lays the bare land of all that is in view (`isOpening`), while the loading screen can still be seen. Then the rest is built, see "A huge map late in the game". [Before and after](screenshots/3d-world/load-before-after.jpg).

**The camera on its way** to a unit or city [rises a little and comes down there](screenshots/3d-world/gif/camera-jump.gif) (`advanceJump`). Fingers move the map as it is.

**City banners** rest on the roofs. While a tile is out of view all its labels are kept far off the screen, also those of layers that have nothing to show yet: a city discovered there used to get its banner at the place it has on the flat map, in the middle of the screen, until its tile came into view ([before and after](screenshots/3d-world/banner-discovered-before-after.jpg)). Where a unit stands behind the city, the banner moves down until its feet can be seen, by half its height at most (`coveredFeet`), and aircraft are counted beside the strength instead of above it. [Before and after](screenshots/3d-world/banner-before-after.jpg).

**Oil** seeps out in tarry pools with stones around them, or as a film on the sea; **salt** is one crusted pan with heaps. Both are irregular patches (`DecalBuilder.blot`), as round ones look like holes or frost. [Before and after](screenshots/3d-world/crops-oil-salt-before-after.jpg).

**Wild crops** (resources without an improvement) are dense clumps of ears on stems, thickets of canes, and bushes with flowers, bolls or berries, fewer of them in Economy. Corn and canes sink out of the way of units, like trees (`PropBuilder.stem`, `TileDecorator.shrubs`). [Before and after](screenshots/3d-world/wild-crops-before-after.jpg). What grows on farms and plantations is in `buildings/Works`.

**Trees and ores** differ in size, girth, lean and colour, and trees of a kind stand together (`Flora.wood`). Minerals are broken rock with flat faces and veins (`PropBuilder.rock`), gems are clusters of crystals. [Before and after](screenshots/3d-world/trees-and-ores-before-after.jpg).
Every shader samples it. Unexplored land is flattened in the vertex shader and drawn as parchment; explored-but-unseen land fades to a sepia map.

**Light** (`LIGHT` in the shaders). `lit` takes a colour as seen on screen, squares it to get an amount of light reflected, and adds up a warm sun from the left and slightly behind, blue sky from above, brown light from the ground, a weak light from the player's side, and a highlight for what is glossy. `finished` turns the result back into a colour with a tone curve, so bright things fade out softly, then applies remembered land, haze and vignette. Every shader ends that way. The sun stands 40° above the horizon, low enough to model hills and give everything a shadow about as long as it is high. Large soft shadows of clouds drift over the land (`clouds`, not in Economy), and plains roll gently so that they catch the light. [Before and after](screenshots/3d-world/light-proposal-before-after.jpg). In two paired runs this cost about 2%, the clouds alone 6 to 13% in Economy, which is why it has none. The direction of the sun is written down twice: in `ShadowCasters` and in the shaders.

**Shadow map** (`ShadowMap`, Full quality). The view as the sun sees it, 2048 x 1536, fitted to the visible ground and moved in whole texels so that edges do not crawl. Depth is packed into RGBA; no depth textures or extensions. Ground, scenery, buildings and units are drawn into it, but only when something in it changed. `sunlitAt` reads it four times for a soft edge. It covers 9% more than the view on each side, so scrolling redraws it only now and then; while units move, every other frame does. If the frame buffer cannot be made, and in Economy, the baked shadows below are used. With the map, `ShadowMask` only holds the dark rim around the foot of things (`isContactOnly`).

**Ground and water textures** (Full quality) come from `tools/terrain3d/make_textures.py`. `Ground.png` holds the height of grass, soil, sand and rock, one per channel. The shader reads it at a point and a step to either side: that gives brightness and slope of all four. `Water.png` holds the slope of waves, foam and the net of light on the bottom.

**Mountains** next to each other are one range (`TerrainField.Massif`). Every tile has a summit of its own, a horn of five flat faces that meet in edges; the highest of a neighbourhood, by a number that never changes for a tile, is a great one. Summits stand off the middle of their tiles. Nothing may be higher than `Map3DCamera.MAX_TERRAIN_HEIGHT`, which picking, culling and the near plane rely on. From each a crest leads to a place on the edge shared with the next mountain, which has the same height seen from both sides. Where three meet, the weakest link of the three is a valley. Ribs run down across the crest (`spurs`), and the gullies between them are darker (`cleft`). The blend with other land counts the mountains among the tiles around as one, so a range keeps its height across its tiles and runs out only at its foot. [Before and after](screenshots/detail-pass/mountain-range.jpg). When a tile becomes a mountain or is none any more, those next to it change too and are built again. (`MountainFaceTest`: a range is not broken, and has no cracks.) Ground has 8 steps from centre to corner of a tile in Full and 6 in Economy; Economy has 55% of the trees. The colours of the land around a mountain end at its foot: where the ground is high and mostly the mountain's, `TerrainField.sample` turns it into bare rock. Without that, any ledge half way up that is flat enough was a meadow (`MountainFaceTest`).

**Three kinds of ground.** Tiles without water, open water and everything in between (`TerrainField.groundOf`) are drawn with their own version of the shader, so that each pixel reads only the textures it needs. Open water uses the coarse mesh. Each kind has a second version for views from afar (`nearness` 0, from about the default zoom outwards), without the fine slope of the ground and the second layer of waves. Versions are compiled when first needed. Below zoom 0.6 one more version (`farTerrain`) draws all kinds at once: with 49 chunks in view that is 49 calls instead of 131, and looks the same (Balanced, zoom 0.33: 277 -> 195 calls in all). No difference in time could be measured: 256 ms before, 248 and 288 in two runs after. What fewer calls are worth has to be seen on a phone. Animals are not drawn from there either. In far chunks only peaks, rivers and shores have all their points (`needsAllPointsFromAfar`), everything else 36 triangles instead of 96: 298,000 -> 196,000 for the ground at zoom 0.33.

**Quality:** *Full*. *Balanced* (default until a device has been measured): the same without shadow map, with the baked shadows. *Economy*: below.

What Full adds over Balanced: real shadows, long and moving, of mountains, ships, buildings and units; detailed models for up to 120,000 triangles of units instead of 60,000; more plants and small things. It is a subtle difference ([Balanced above, Full below](screenshots/3d-world/pt19_balanced_full.jpg)). T281, Belgrade, zoom 1.4, landscape, in the sim, where only the counts and the memory can be carried over to a phone:

| | Triangles | Meshes | Textures | ms a frame |
|---|---|---|---|---|
| Economy | 364,000 | 35.0 MB | 29.0 MB | 134 to 153 |
| Balanced | 466,000 | 45.9 MB | 33.7 MB | 311 to 344 |
| Full | 543,000 | 48.9 MB | 58.9 MB | 340 to 362 |

**Snow** lies on the top third of mountains, and lower the nearer they are to the poles (`u_latitude`). Steep rock stays bare. Snow and ice tiles have drifts, stones that stick out, and cracks.

**Scale.** One world unit is the corner radius of a tile. Houses are 0.15 to 0.20 wide, trees 0.2 to 0.35 high. People are symbols first and larger than that, or nobody could tell them apart on a phone. `unitScale` is 0.80 at the usual distance (zoom 1), x zoom^-0.35 further out and x zoom^-0.95 further in, from zoom 2 on only x zoom^-0.30, so that going closer shows more of them ([Unit-models.md](Unit-models.md)): a foot soldier (1.15 in his model) is about 0.9 high at zoom 1, 0.5 at zoom 2 and 0.4 at 3.5. On the way in he stays about as large on the screen while the world around him grows, so that he does not stand beside a city as tall as its blocks. The figures give way and not the houses, as these fill their tile already. [Close to a city, before and after](screenshots/3d-world/figures-close-before-after.jpg). Garrisons are at 0.58 of that. [Before and after](screenshots/3d-world/world-scale-before-after.jpg), zoom 1, 2 and 3.5.

**Edges between kinds of land** are broken up in the shader (`tongue`): the mesh only knows a soft change from one to the next, and the pattern of grass and larger noise decides for each pixel which of the two it is. The colours of level land are therefore written down twice, in `TerrainField.LOOKS` and in `TERRAIN_FRAGMENT`. Not in Economy. Level land has a version without beaches, river banks, cliffs and snow (`IS_LEVEL`).

**Where kinds of land meet,** each has its own noise that lets it get farther into the other in places (`TerrainField.spread`), so that borders do not follow the hexagons. The sea near the coast has sandbanks, channels and meadows of seagrass. [Before and after](screenshots/3d-world/land-and-sea-before-after.jpg).

**How finely the ground is drawn.** In full, a hexagon has 384 triangles (216 in Economy). Unless it is close, only hills, mountains, rivers and shores get them (`needsAllPoints`). The rest has every other point inside and all points along the edge, so that there are no gaps: 120 triangles (72). That took the ground of the benchmark's default view from 187,000 to 132,000. Open water and views from afar use every other point throughout. Economy also leaves out grass and other small things from the default zoom outwards, and always draws the simpler buildings.

**Trees are pictures** (`PropBuilder.picture`, `Trees.png`). `tools/terrain3d/make_trees.py` models 32 trees, palms, bushes, tufts of grass and flowers leaf by leaf in Blender and photographs them from where the player looks, in the game's sun. Each tree on the map is one of them on a sheet cut out along its outline (`TreePictures`, also made there; fewer empty pixels than a square), tinted by its `Paint`, near and far alike. That works because the camera always looks north and the sun never moves. All four corners of a sheet carry the place of the tree's foot, and `a_sheet` how far each is from it along the sheet; the shader spreads it out towards whoever looks: the player, a camera that goes around a city, or the sun, for the shadow map. The last two pictures have flowers or fruit in one of four colours (`FRUIT_COLOURS`, repeated in the shader). Single tufts of grass and flowers would be specks from above: `u_meadow` lets them grow between zooms 1.4 and 2.1. Light is worked out per vertex. A new kind of tree is a function there and a constant in `PropBuilder`. [Before and after](screenshots/detail-pass/trees-one-to-one.jpg), more in [Detail-pass-1.md](Detail-pass-1.md).

**Sides nobody sees.** A mesh of scenery (`PropMesh`) keeps triangles that face away from the player (`Map3DCamera.canSee`) in a list of their own, drawn only when the camera goes around something, and has a third list for the view from afar.

**Ambient motion** runs at the rate of the display, at 60 a second when for 3 seconds nothing else has moved (`FramePacing.rate`), and stops 20 seconds after the last touch. (Until the first run on a phone it was 10 frames a second, which looked broken beside a map that glides; see [Device-pass-1-performance.md](Device-pass-1-performance.md).) Every such frame costs as much power as any other, waves and leaves are slow, and a player who reads or thinks is better served by a cool phone. After each touch that is at most 1,380 frames; why so many is in the same document under 10.

**Plants** (`Flora`). Woods are many simple trees. Trees standing alone are seen better, so they have a forked trunk and several crowns (`loneTree`), or flat layers in hot dry country (`acacia`). Grass tufts and flowers on open land are among the `details`, left out from afar. Loose stones lie around mountains. (Since the detail pass these are kinds of pictures, not solids.)

**Smooth edges.** Full and Balanced draw into a buffer of the size of the map view, and `present` copies it to the screen with a shader that blurs along edges only (`SMOOTHING_FRAGMENT`). It needs no multisampling from the system. The buffer takes 8 bytes per pixel with its depth, about 24 MB on an iPhone 16. Labels are drawn afterwards and stay sharp.

**Texture units:** 0 sprites, 1 fog, 2 detail, 3 tile paint, 4 shadow mask, 5 buildings (water while the ground is drawn), 6 shadow map, 7 ground. GLES guarantees no more.

**Memory** of what this added in Full: shadow map 12.6 MB and its depth buffer 6 to 12 MB, `Ground.png` 5.6 MB, `Water.png` 1.4 MB with mipmaps. About 26 to 32 MB. Nothing in Economy.

**Memory of chunks.** A chunk takes about 0.8 MB on the GPU, more with a city, and as much again for libGDX's own copy. Those in view are always kept; beyond 48 MB on the GPU the longest unseen are freed (`makeRoom`) and built again when needed. Zoomed out below 0.6, chunks are built **for the view from afar** (`isFar`): a quarter of the ground's points, only the simple buildings, no undergrowth, nothing that moves; none of that would be drawn from there anyway. They take about 0.7 MB instead of 2.1 on a crowded map. Coming closer, they are replaced one after the other, nearest first. Chunks built in full stay on the way out as long as there is room. Beyond the budget they first lose their detailed buildings and undergrowth, then their ground is made anew as simple as that of the others.

**Building in small steps.** All building goes through one queue, `Map3DScene.works` (`BuildQueue`): comparing a chunk with the game, its ground, its scenery. Each is a job of small steps, with a quarter of a frame for all of them, 2 ms at 120 a second and up to 10 where drawing is slow (while a game opens more, see `isSettling`); what is drawn stays until its successor is complete. `TerrainChunkBuilder.work`, `TileDecorator.work`, `CityBuilder.build` and `ShadowMask.set` stop often (`yield`), a large city about ten times. Whatever is nearest to the middle of the view comes first; while the map moves and all in view is there, the chunk ahead is built before it is needed (`nextAhead`), if there is room. A change in the game abandons what is half done. While the others play (`isBuildingPaused`) only what is still blank is built. All of it runs on the render thread, as it reads the live game. New steps longer than 2 or 3 ms need a `yield` of their own. Measured at the end of nine turns late in the game: the longest step takes 4.3 ms of its own (fields beside a city), 7.7 before those were split. Frames in which building takes 15 to 50 ms still occur on desktop Java, about one every other turn: each time the garbage collector stopped everything for 12 to 42 ms in the middle of a step of 1 to 3 ms. No split helps against that, and the collector of iOS is another one, so only a device can tell.

Longest time spent building in one frame, in the sim, garbage collector without pauses (ZGC), Huge map of 121 cities and 20 civilizations, over a crowded part:

| | before | with the queue |
|---|---|---|
| End of turn, Full | 133 to 162 ms, 12 frames | 14 to 19 ms, about 100 frames; about 200 where the camera goes on to a city that was lost |
| End of turn, Economy | 92 to 113 ms, 12 frames | 15 to 21 ms, 77 to 204 frames |
| Zooming in to 3 from far away, 180 cities, Full | 47 to 60 ms, 5 frames | 14 to 17 ms, 31 to 35 frames |

The sim draws slowly, so it always gets the full 10 ms; the last step begun in time and what follows it come on top. A phone that draws in 16 ms gets 4, in 8 ms 2. The limit is in `BuildBudget`, which has a test: the time since the last frame may include a long rest or the turn of the others, and without a limit the next frame took over 100 ms. The sum is much the same at the end of a turn, and about half as much again when zooming in. With Java's usual collector single frames of 26 to 53 ms remain after a turn; those are its pauses for what the computer players left behind. The save was made with `HugeSaveMaker` (see there). A map of 128 x 80 tiles seen all over takes 46 MB instead of 142. In the main menu and while a game is loaded or set up, `trimMemory` frees all chunks, the shadow map and the picture buffer.

**Little garbage from building.** Arrays of meshes under construction come from `ArrayPool` and go back with `MeshWriter.release`, which `toMesh` and `toMeshes` of all builders call: a builder is empty after that. Functions called for every vertex or place are `AmountAt`, `TestAt` or `Recoloring` instead of Kotlin's own function types, which box each number. Building the land and cities of 11 chunks with 32 cities made 163 MB of garbage before (5.1 per city with its land) and 20 now (0.6), and the ground 15.8 and 0.3. Measured without the JVM's escape analysis, which hides part of it once warm; RoboVM is not known to do the same. After a turn on the Huge map a pause of Java's usual collector fell into the building in 2 of 5 turns instead of 4, at most 28 ms instead of 37. The total of all pauses hardly changed (1.06 s and 1.18 s in a whole run): most of the garbage is what the computer players leave behind.

What a load of the late game (T281, Balanced, 3x, second load in one process) hands to the garbage collector, measured on desktop with Java's flight recorder: 280 MB before, 236 MB now. The 3D map's share went from 105 to 59 MB, that in arrays of more than 256 KB from 24 to 7 MB. These were the largest:

| What | Before | Now |
|---|---|---|
| Vertices and indices of buildings and plants, up to 2 MB each (`MeshWriter`) | 20 MB | 8 MB: the pool is kept in the main menu, large arrays are no longer lent to those with little to write, and what is abandoned half way gives its arrays back |
| Finding blocks of fields (`Countryside.block`) | 15 MB | 0: the keys all had the same hash, so `HashMap` compared them one by one |
| Room for buildings (`CityPlan.placeNear`) | 13 MB | 0: ranges within ranges |
| Names of models of improvements (`WorkModels`) | 5 MB | 0: remembered |

There is no other array over 1 MB: heights of the land are not kept, and pictures for textures (`Pixmap`) and the copies libGDX keeps of meshes are native memory, freed by whoever made them. Of the rest of a load, 128 MB are reading the save (`UncivFiles`, among them the largest single arrays, 4 and 5 MB), and going back to the menu makes 95 MB, most of it for writing the autosave. Neither is part of the map.

**No garbage per frame.** Units' shadows, markers, arrows and animals change in nearly every frame. Their arrays and meshes are kept and filled again (`MeshWriter.refill`, `BillboardBatch(isRefilled = true)`). An ambient frame with animals in view made 1,246 KB of garbage before and 6 KB now; with all sprites renewed 1,370 and 19. Keep it that way: nothing in the drawing path may allocate per unit or animal.

**When the game changes,** only tiles in view are compared with what is shown; other chunks are marked `isUnchecked` and compared when they come into view. The fog texture is mixed anew only around changed tiles. On the 128 x 80 map an update takes 10 ms instead of 17 in the sim, or about 3 once the JVM has warmed up.

**Baked shadows** cost one texture read per pixel of ground and no second pass:

- Scenery is entered in `ShadowMask` as posts (place, radius, height) when a chunk is built. The mask keeps the darkest shadow at each place, so a wood is not darker than a tree.
- Relief: each vertex knows how much sun gets past the hills and mountains towards the sun (alpha of `a_color`; under water it is how ruffled the sea is).
- Units and animals have soft spots under them, as they move: a round one at the feet and a long one away from the sun.
- Scenery is darkened by the shadow of other scenery when its chunk is built, in the colours of its vertices: no cost per frame. For this the mask also knows, on the CPU only, how far the thing that casts each shadow is away (`shadeAt`). Units are looked up in the same way each frame.
- The foot of everything has a dark rim on all sides, for the light of the sky that does not get there.
- Limits: a chunk built later does not darken its neighbours' scenery, only their ground. Units cast shadows on the ground but not on scenery.

**Grain.** The prop shader reads `Trees.png` once per pixel. Its alpha is a pattern of broken stone that repeats over all of it: strong on rocks (`Paint.STONE`), faint on everything else, or scenery looks like plastic. It is laid over things as seen by the player, so nothing is drawn out on steep sides. On pictures of trees the same reading gives light, outline and bark or leaves.

**Air.** `aired` in the shaders mixes a little sky into the upper half of the view, which is always the far one. It replaces plain `vignette()` in every shader.

**Woods part for units.** Plants near a tile's middle carry their height above ground (`a_normal.w`). While a unit stands there, the vertex shader sinks them, by a value per tile in `TilePaintTexture`.

**From afar** (zoom below 0.75) undergrowth, crops and other small things are not drawn; they are a mesh of their own.

**The map's edge.** One more ring of hexagons repeats the nearest land or sea, and the fog texture ends it in one wavering line along the edge of the map.

**Icons** of resources and improvements shrink and fade as the player zooms out, and are shown in full under the Resources lens. Flags, banners and icons are separate layers with their own scale (`LabelLayer`).
To keep a late game readable, below zoom 1.45 the icon of a resource is left out where its improvement or a unit already stands (`isMarkerSpare`), and flags of foreign civilians fade as the player zooms out, to 35%. [Before and after](screenshots/3d-world/markers-before-after.jpg).

**Highlights, lens tints and the hex grid** are a texture with a few texels per tile (`TilePaintTexture`). They follow the relief and cost no draw calls.
An area of one colour gets a single outline, not one per tile. The grid is shown where the lens or the movement range asks for it, as in 2D.

**Moves** of other players and of automated units are noticed by comparing where each visible unit was last seen, and walked along the unit's movement history,
but only the last stretch that lies in view. Units that walk out of sight just disappear, as in 2D.

**World wrap** works: noise and textures are periodic, and chunks are drawn again at an offset near the edge.

**Quality** (Options > Display > "3D map quality"). *Full* reads the ground pattern 6 times per pixel, *Economy* 3 times, plus fog, shadows and tile paint.
*Economy* has simpler water (two layers of waves from the texture it has loaded anyway, tint of the sky, flecks of sun, torn foam; [before and after](screenshots/3d-world/pt19_economy_water_before_after.jpg), no measurable cost: 141 to 152 ms a frame with either, on a view of a coast; open sea alone was not measured), drops the grain on scenery, keeps animals and aircraft still, and draws the scene at 0.75 of the resolution (56% of the pixels) into a frame buffer that is then
enlarged. Text, flags and buttons are drawn afterwards at native resolution. It can be switched while playing. In both, tiles with nothing painted on them skip
the lens, grid and outline work. The pattern is mipmapped, so it is never read inside an `if`: the mip level would be undefined on Metal. Parchment reuses the reads made for the ground.

**On-demand rendering** is preserved. The view asks for another frame only while a unit moves, chunks are still being built, or ambient
animation is on (`map3dAmbientFps`, 0 turns it off; it pauses under popups and after a period without input). On iOS frames also follow each other while the screen is touched and half a second longer (`FramePacing`).

**Updates.** `Map3DView.update` looks at the whole world again and follows everything that changes the game (`WorldScreen.shouldUpdate`). `Map3DView.updateSelection` only renews marks, outlines and flags, and follows `WorldScreen.selectionChanged`. Use that one only if nothing in the game has changed.

**Uniforms** are only set through `ShaderProgram.set` in `Map3DShaders`, which skips those the compiler has dropped. Compilers differ in which ones they drop, and libGDX throws for a missing one.

**iOS rules.** Shaders are GLSL ES 1.00 with no extensions, valid on GLES 2 and 3 and on desktop GL. No reflection, no post-Java-8 APIs.

### Seen from afar: a strategic view

Below zoom 0.62 (`farness` 0 to 1, complete at 0.56) the map is about nations and armies. Everything is in `FarView.kt` and the parts of `Map3DView` that use `farness`. However quick the fingers, the change takes at least a quarter of a second. A new turn has a new view, which begins at once as far as the map is (`isFarnessKnown`; [new turn from afar](screenshots/3d-world/pt19_far_new_turn_after.gif)). Banners go while plates come (`NameChange`), so that every city has a name all the time. [Both ways, slowed down](screenshots/3d-world/gif/names-cross-fade.gif).

- **People and machines** dissolve (`Figure.presence`). Only who marches, fights or cheers is still drawn. On a huge map they were 40 to 45% of all triangles, each a few points tall.
- **Badges for armies.** `Armies.leaders` puts units of one nation near each other into a group; the strongest shows its badge with their number. Groups go by places on the map, not on the screen, and by steps of the zoom, so they do not change while the map moves. The chosen unit has its own. Workers of others are left out. A disc behind each badge keeps it visible on land of its own colour.
- **Names of cities** on small plates replace the banners, one after the other within a quarter of a second (`nameChange`), so that a map resting halfway always has one of them. None covers another: capitals come first, then the player's own cities, then large ones; the rest are dots. Hurt cities show their health. A tap on a name finds the city even where a badge lies below it, as names are drawn over badges; beside them the nearest badge comes first, then a dot.
- **Colours of nations** lie over their land as a glaze (`TilePaintTexture.isPolitical`), brightness kept, so hills and woods show through. A lens takes precedence.
- **Names of nations** are written across the largest piece of their land from zoom 0.46 outwards (`Realm.find`).
- Large and huge maps can be seen from as far as zoom 1/3 whatever "Max zoom out" says. Beyond 1/4 the whole world would be in view more than once, so that is the end in 3D.

**Layers of the flat map** that the 3D map does not show (terrain, roads, borders, resources, improvements, yields, unit pictures) are no longer updated while it is on (`TileGroup.isLandDrawnElsewhere`). When it fails, the flat map is made anew with all of them. Checked on a huge save: after switching 3D off in the options every tile, unit, improvement, road and border has its picture, as many as in a game that never was in 3D, and a farm removed while 3D was on is gone; the same after the startup guard has gone from Balanced to Economy and to the flat map, with the game really killed four times ([pictures](screenshots/3d-world/flat-map-after-3d.jpg): switched off, never in 3D; Economy; flat).

**Minimap** (`MinimapPicture`, used with the flat map too): one picture with the pixels of the screen instead of an image for every tile, border and city. A tile of a huge map is little more than a point wide, and thousands of hexagons that small left seams that hid the colours. It is painted anew only when an owner, a city or what is explored has changed.

## Buildings

Cities, wonders, improvements, roads and fields are textured. They have a vertex format and a shader (`BuildingShader`) of their own; light and shadows are the shared ones.

- **Models** are copied into one mesh per chunk, so a city costs one draw call, and one more for the ground under it. 24 bytes per vertex: position, normal, texture coordinates, tint with ambient occlusion in alpha.
- **Two levels of detail.** The simpler one is used below 62 pixels per world unit, which includes the default zoom of the sim, and then also in the shadow map: columns and battlements smaller than a pixel only flicker.
- **One atlas**, 512 x 2048 (5.6 MB with mipmaps), on texture unit 5. Strips repeat sideways and never downwards, so no fract() and no seams.
- **Physical materials** (Balanced and Full, switch "PBR materials"): another atlas and another shader, `MaterialShader`, in place of these, on units 5 and 7. See [PBR-materials.md](PBR-materials.md).
- **`Buildings.bin`** holds each model compressed by itself; it is unpacked when first shown.
- **Names** are `culture/what@era`. Lookup: this culture from this era back to 1, then everybody (`common/`), then the plain name, then the Mediterranean.
- **City plan:** landmark and avenue first, then public buildings and wonders, then houses along streets from the middle outwards, then small ones in the gaps. Everybody wants to live near the centre and near water, and nobody on a steep slope (`costOfLiving`). Walls, if the city has any, are the convex outline of all of it.
- **Character:** `CityCharacter` makes each city differ from the next; see [City-character.md](City-character.md).
- **Without walls** a town frays: lanes run out into the country with a few houses and gardens. The paving follows the houses, trodden earth outside and stones in the middle.
- **Suburbs:** from era 4 and 13 people on, houses also stand on tiles next to the city that it owns, improved ones first (`TileDecorator.suburbOf`). Fields keep out of their way. This goes by what the viewer can see, not by which tiles are worked, which would give away another player's plans.
- **Economy:** the same models without gloss. There and in Balanced, shadows between buildings are baked into their colours (`BuildingBatch.shade`).
- **Zoom:** the 3D map goes up to 3.5 (`Map3DView.MAX_ZOOM`), the 2D map stays at its limit.

## Fights

The game settles a fight before anything is drawn. So `BattleTableHelpers.prepareBattleAnimation` is called before each attack and `battleAnimationDeferred` after it, as before:

1. `Map3DView.prepareFight` keeps both figures and their flags as they are. From then on the real units are hidden.
2. `showFight` plays the timeline of `Fight3D` with them: approach, blow or shot, reaction with damage number and new health bar, answer, death, return or advance.
3. `endFight` hands over to the units as the game has them now.

**Ships go down** (`Sinking.kt`). Whatever is afloat and dies, ships of every kind and land units aboard their transport, is moved by the code rather than by the `die` clip of its model: it leans over where it was hit, one end floods (`Way.Stern`, or `Way.Bow` for one in three) and drags it under, and the other end rises and is the last to be seen. Submarines tip forward and glide into the deep (`Way.Dive`). That takes 2.4 s, or 1.8 s if the victor wants the place, a little more in fights that are played faster. The hit is put at the end that goes first and is smaller and shorter than others (`Hit.haste`), so that its smoke does not hide the rest. `Foundering` draws what the sea shows of it: foam along the hull, spray, a dark shape under water, bubbles, then planks, or oil and rafts for ships of the 20th century. [Destroyer](screenshots/3d/life/gif/sinking/destroyer.gif), [carrier](screenshots/3d/life/gif/sinking/carrier.gif), [trireme](screenshots/3d/life/gif/sinking/trireme.gif), [submarine](screenshots/3d/life/gif/sinking/submarine.gif), [transport](screenshots/3d/life/gif/sinking/transport.gif).

**At a shore** land units get into a boat, or out of it, where the water ends, not when the move is ordered (`Map3DView.changeAtShores`): `Figure.isAboard` follows the place on the way (`tileOnWay`, then the height of the ground), also in replays and on the way to an attack. [Into the boat](screenshots/3d/life/gif/shore/embark.gif), [ashore](screenshots/3d/life/gif/shore/land.gif); others in their turn [embark](screenshots/3d/life/gif/shore/others-embark.gif) (filmed with the fog lifted) and [land](screenshots/3d/life/gif/shore/others-land.gif).

**An attack over the water's edge** (`Landing`). A boat stays afloat: it stops with its bow at the sand (`Map3DView.landingOf` finds the shore between the two tiles). Those with firearms strike from it, others get out, fight on the beach and go back; until then the boat waits there as a figure of its own without a flag (`Fight3D.boat`, `Figure.isEmptyBoat`). Where there is no room on the beach they fight from the boat too, and nobody walks onto the water to get at a ship. Damage numbers go above the names of cities (`DamageNumbers.above`). [Swordsmen](screenshots/3d/life/gif/shore/swordsmen-attack-from-boat.gif), [riflemen](screenshots/3d/life/gif/shore/riflemen-fire-from-boat.gif), [marines at a city](screenshots/3d/life/gif/shore/marines-attack-a-city.gif), [pikemen of another player](screenshots/3d/life/gif/shore/others-attack-from-boat.gif).

**Lost out of sight.** When a unit of the player's falls or goes down where land hides it (`Hidden.isBehindLand`, a line from the unit to the eye over the heights of `TerrainField`), its badge appears over the place for 2.8 s with a skull, above red rings that spread, all of it drawn over the land (`LossMark`, a part of `DamageNumbers`). Two fifths of its length hidden are enough, as smoke covers the rest. Losses that can be seen, those of others, aircraft and garrisons have none. [Transport sunk behind a mountain, in the replay](screenshots/3d/life/gif/sinking/lost-behind-a-mountain.gif), [a land unit, portrait](screenshots/3d/life/gif/sinking/land-unit-lost-portrait.gif).

**Whoever withdraws** (caravels, destroyers, scouts and slingers with the ability) is seen to do so: the attacker comes on and strikes, but the defender has put the helm over and makes off to its new tile, ships behind a smoke screen, others in a cloud of dust, and the shells raise water where it was (`Fight3D.Outcome.isWithdrawal`, `Fight3D.refuge`, `Splash`). "Withdrew" goes up as the blow misses. If the same unit gets away twice in a turn, the replay takes the place of the second attack for where it went first (`ReplayOrder.refugeOf`). [A caravel gets away](screenshots/3d/life/gif/sinking/withdraws.gif), [two ships lost and one that gets away, in the replay](screenshots/3d/life/gif/sinking/replay-by-others.gif).

Aircraft fly to the target, strike, turn and fly home; missiles do not return. If someone struck at them on the way (`AttackLog.Interception`), that comes first: the interceptor leaves its base, dives on them from behind and fires, its damage is told there and they trail smoke from then on; what the target itself did to them is told on the way home. Interceptors on the ground fire from where they are. One that the player cannot see is not shown, only its damage. In an air sweep (`Fight3D.Sweep`) the two circle each other over the chosen tile, hit one after the other, and fly home; if nobody comes, the fighter goes there and back. Up to two of the aircraft based in a city or on a carrier circle over it.

Attacks by other players are shown at the start of the player's turn. `Battle` writes those the player could see to `GameInfo.attackLog` (not saved). `Map3DView` puts everyone in them back to where they were, then plays up to 8 fights in a row at 1.5 times the speed (up to 2.7 times when there are many, `Fight3D.speedOfOthers`), waiting for popups and for the view to come to rest. Their air sweeps are among them if they met someone (`AttackLog.Entry.isSweep`). Where a button or a panel lies over one of the two, the view goes there first (`isCovered`). Fights off screen are skipped, except those that cost the player a city: these are always written down and staged, and the view goes there unless the city is well inside it ([before and there](screenshots/3d/life/playtest11/view-goes-to-lost-city.jpg)). Its banner is hidden until the city has fallen, as it has its new owner's colours already. Then the card about it comes, and only after that the view goes on to the next unit (a capital falls, [landscape](screenshots/3d/life/gif/capital-falls/landscape.gif) and [portrait](screenshots/3d/life/gif/capital-falls/portrait.gif)). Cards and messages wait for as long as there is a new fight at least every 30 or 10 seconds (`ReplayHold`), however slow the device. Any move or attack by the player ends the show. In hotseat games, only what happened since the previous human player's turn is known.

The player's nuclear strikes are shown by `Blast3D`, the missile or bomber on its way, and `Mushroom`: a flash, a bright shock wave with dust behind it, and a fireball that rises on its stem and rolls itself up into a cap, cools from white over orange to smoke, drifts off and comes apart. Its up to 134 billows are one texture, sorted from back to front, half as many in Economy, and nothing is allocated while it is shown. It lasts some 7 seconds. The replay goes on after 4.4 (`Mushroom.SECONDS_TO_LOOK`), when it begins to come apart. Weapons of strength 2 (Nuclear Missile) have a cap about 1.4 times as wide on a thicker stem (`girth`), also where the screen has no room for more height: [atomic bomb above, missile below](screenshots/3d-world/pt20_bomb_and_missile.jpg). The camera looks down at 44 to 62 degrees, so an upright cloud would hide its own stem, and near the ground its cap would be above the screen. So it leans back (`LEAN`), all of its shape goes by its height, which is chosen to fit below the top bar (`cloudHeight`), and the camera looks up the screen for about four seconds, no further than the cloud needs, and comes back to exactly where it was (`lookUpAt`, `Glide`). It never brings the place behind a panel. If one is in the way, or the place is not in the middle third of the screen, the replay first brings it to the middle (`isCloudCramped`). [In portrait](screenshots/3d-world/pt20_strike_portrait_after.gif), [two in one turn](screenshots/3d-world/pt20_two_strikes_portrait_after.gif). It is back before the next fight begins; between two strikes it stays up. The view itself stays at the last place that was gone to. From afar the cloud is larger than life, at least 0.42 of the shorter side of the screen (`SMALLEST_CLOUD`), or about 0.25 where there are only names and badges (`SMALLEST_CLOUD_AFAR`), where the difference between the weapons is larger and the stronger one glows for longer ([far](screenshots/3d-world/pt21_far_clouds_after.gif)).  Mostly upright it need not move at all. If the player moves the map meanwhile, it stays with what they see and does not come back. Smoke that is nearer than the near plane is drawn over all else instead of being cut off (`BILLBOARD_VERTEX`). [Near](screenshots/3d-world/gif/mushroom-near.gif), [near, upright](screenshots/3d-world/gif/mushroom-near-portrait.gif), [middle](screenshots/3d-world/gif/mushroom-middle.gif), [portrait](screenshots/3d-world/gif/mushroom-portrait.gif). The map is not updated before it goes off. An intercepted strike is shown as if it had hit, as in 2D. Strikes by other players are replayed at the start of the turn (`AttackLog.Strike`).

Strikes of the others are played back after their turn (`stagedStrikes`), when the game knows of the damage already. Until a bomb has gone off, the tiles in its reach stay as they were (`HeldLand`: fallout, pillaged improvements and roads; `conditions` for the look of the city, `AttackLog.Strike.cities` for its health bar and smoke). Units it has killed stand there until then (`Strike.fallen`, `doomed`). Where the game no longer knows how it was, as an improvement or a whole city is gone, nothing is built anew in the chunks concerned (`Strike.razed`, `Chunk.isHeld`); if such a chunk was not built before, it shows the land as it is now. Each bomb reveals its own tiles, and those are built at once, so the change is hidden by the flash. The flags of units that survived show their old health (`Strike.wounded`, `holdWounds`). A city that was wiped out keeps its plate, which cannot be tapped (`Strike.lostCities`, `TileLayerCityButton.heldCity`). The names of cities in reach go with the flash, not before; from afar their places stay theirs, so that no other name moves in. They come back 1.6 s after the flash (`PLATES_BACK_SECONDS`), in real time: the strike runs by the clock, however long the frames are. [A city wiped out](screenshots/3d-world/city-wiped-out.jpg), [two strikes in one turn](screenshots/3d-world/strike-held.jpg).

**Submarines** fire two torpedoes at ships (`Fight3D.isTorpedo`): foam on the water that lasts for a moment, no gun smoke, and a column of water where they hit (`addTorpedoes`). [Film](screenshots/3d-world/pt21_torpedo_after.gif).

**A Guided Missile** is small and comes only once, so it is drawn larger, takes 1.4 to 2.4 seconds, and has a flame and smoke all along its way (`addMissileTrail`, `Fight3D.isMissile`); its explosion is larger, with a ring of dust. [Film](screenshots/3d-world/pt20_guided_missile_after.gif). Nothing of it is kept: the smoke is a function of the time.

**Nothing tells the end before it is seen.** `CityBefore` keeps what a city was like before each attack: owner, health, population, strength, land. Until the player sees the blow, the plate shows that (`TileLayerCityButton.heldHealth`, `heldPopulation`, `heldStrength`), and so does the card at the bottom (`CityPresenter`). A city that is conquered or wiped out later in the replay keeps the plate, the borders and the place on the minimap of its former owner (`FormerCityView`, `Map3DView.heldLand`) up to the blow that takes it. [The fall of New York](screenshots/3d-world/pt19_replay_after.gif). The numbers in the top bar wait too (`isCostUnseen`). So does the fog: each attack keeps what the losers could see (`AttackLog.Entry.lostSight`, `Strike.lostSight`), and those tiles stay clear until the blow is seen (`sightUnseen`, `Map3DScene.holdSight`). Units of others that stood there and have not moved since stay as well (`lingering`); whoever moved is not shown, as the player could not know. [Before](screenshots/3d-world/pt19_fog_before.gif), [after](screenshots/3d-world/pt19_fog_after.gif): a missile wipes out Philadelphia, then a lone warrior falls. The player's own attacks are held in the same way. The game settles them at once, so until the blow lands the tile keeps its camp (`razedUnseen`), whoever else stood there stays in the old colours (`holdBystanders`, `Figure.heldCiv`), and a city its former plate. Civilians taken without a fight stay until the soldiers are there (`awaitArrival`). Land that comes into sight as the attacker moves in, its cities and whoever stands there, waits as well (`Map3DScene.isRevealHeld`, `holdDiscoveries`; [film](screenshots/3d-world/pt20_reveal_after.gif)), on the minimap too (`isUnrevealed`). [In landscape](screenshots/3d-world/pt21_reveal_landscape_after.gif).

Whoever has moved to a tile during the turn of the others where somebody is yet to fall in the replay is not shown there before (`tilesNotTakenYet`): they stay where they were last seen, or out of sight (`waitOutside`). [Film](screenshots/3d-world/pt21_newcomer_waits_after.gif). [Before](screenshots/3d-world/pt20_camp_before.gif), [after](screenshots/3d-world/pt20_camp_after.gif). Not held back: land seen only through an ally or a spy that is lost in the same turn.

2D is unchanged. Clips used: `attack` (blow lands at 0.42 s, arrow leaves at 0.5 s), `hit`, `die`. Fights of other players during their turn are not shown, and a city's health bar still drops at once.

**Big battles.** Measured on a Huge map (4902 tiles, 32 civilizations), 18 French against 18 German units around Paris, 29 of them in view at the default zoom, 9 attacks in one turn, at the full resolution of an iPhone 16 with software rendering. So the times of the processor are those of the machine used, and nothing is known about the frame rate on a phone:

| | Draw calls at rest / most in fights | Triangles at rest / most in fights | Moving, colours, sprites, labels together (sum of the medians) |
|---|---|---|---|
| Balanced, landscape | 118 / 126 | 485,000 / 526,000 | 1.1 ms |
| Balanced, portrait | 113 / 117 | 475,000 / 491,000 | 1.2 ms |
| Economy, landscape | 105 / 113 | 249,000 / 275,000 | 1.3 ms |

A world war on the same map, eight nations, 80 units in view, 67 to 71 in the fights:

| | Draw calls at rest / most in fights | Triangles at rest / most in fights | Moving, colours, sprites, labels together (sum of the medians in fights) |
|---|---|---|---|
| Balanced, landscape | 221 / 193 | 712,000 / 659,000 | 1.8 ms |
| Economy, landscape | 208 / 184 | 472,000 / 420,000 | 1.8 ms |

Flags stay readable and the cap on puffs is reached. The first battle measured again after the merge: 118 / 124 draw calls, 486,000 / 512,000 triangles, 1.6 ms. The machine was slower at the time, drawing took about a fifth longer even at rest.

Only one fight is shown at a time, with at most 8 a turn (the player's own first), 90 puffs and 160 traces; at most 15 effects were alive at once. Single steps of the work above peaked at 4 to 8 ms, rarely. What suffers first is not the frame rate but the player's patience: the replay took 14 s before `speedOfOthers`, 8 s now. Next, the view goes to the next idle unit while it runs, so some fights happen at the edge or behind the panels. [In motion](screenshots/3d/life/gif/big-battles/big-battle.gif), [sweep by another player](screenshots/3d/life/gif/big-battles/sweep-by-others.gif).

## Adding scenery

- **A world wonder, a house, an improvement:** a function in `tools/buildings3d`, see the README there, then run its `build.py`. World wonders are found by their name in the ruleset, city buildings through `CityBuilder.CIVIC`, improvements through `Works.build`.
- **A building style:** `STYLES` in `tools/buildings3d/cultures.py` for shapes and `CityBuilder.STYLES` for colours, streets and trees, under the culture's name in `Cultures.json`. The founder's culture decides, so conquered cities keep their look. City-states are listed at the end of `CityBuilder`.
- **Natural wonders**: 14 can occur in the base rulesets, 3 more are commented out there and only come with mods. All are models; those made by `tools/landmarks3d` are sculpted, have three levels of detail and are drawn by `Landmarks`, see [Natural-wonders.md](Natural-wonders.md). What moves in them (`Stirring.Kind.Geyser`, `Volcano`, `Spring`) belongs to `Atmosphere`, and stands still in Economy. The Great Barrier Reef is a shape of the sea's bed (`Relief.Reef`), so the water colours and breaks over it by itself; corals are patches on it, and small shoals circle the lagoon ([before and after](screenshots/3d-world/reef-before-after.jpg)). [Four of them before and after](screenshots/3d-world/four-wonders-before-after.jpg).
- **A natural wonder:** a function in `tools/landmarks3d/places.py` (see the README there), or the older way a case in `NaturalWonders.build`, and its ground in `TerrainField.WONDER_GROUNDS`. Unknown ones (from mods) keep their sprite.
- **An animal:** an entry in `Species`, named like the resource.
- Whatever is tall calls `cast`, or it has no shadow.

## Unit models

### Lookup

Same idea as `TileSetStrings.getUnitImageLocation`. For unit `U` of nation `N`:

1. `Models3D/Units/U-N` (nation)
2. `Models3D/Units/U-S` (culture style: `Nation.style` when the ruleset or mod sets it, otherwise the group in `Models3D/Cultures.json`)
3. `Models3D/Units/U` (generic)
4. Steps 1-3 for the unit it replaces
5. No model: the 2D sprite as a billboard

So every unit is playable from day one, and each model added is a pure asset drop. The base rulesets leave `style` empty, hence `Cultures.json`.

**Dress of the time.** Civilians, generals and admirals serve in every era, so from some point on they have other models (`UnitModelLookup.LATER_DRESS`, `tools/models3d/commanders.py`, `later_life.py`, `later_people.py`), looked up by nation, then culture, then
generic, as for all units. Before that they wear the dress of their culture. Medieval and Renaissance dress is that of Europe: who comes from elsewhere wears it only if there is a version of their own, and else keeps what they had
([the generals of three nations in each era](screenshots/3d/life/generals-by-era.jpg)):

| | Medieval | From the Renaissance | From the Industrial era | From the Modern era |
|---|---|---|---|---|
| Worker | | | flat cap, waistcoat, pickaxe | hard hat, safety vest, shovel |
| Settler | | | hat, overcoat, suitcase | |
| Great General: 13 versions in the Ancient and Classical eras, four of them on foot, as there were no horses | crowned helmet, surcoat, horse in his colours; prince of the Rus; six more, Japan its own | breastplate, sash, plumed hat, baton; hetman; five more | tunic, epaulettes, sabre; hat by army, 13 versions | on foot, service dress in the cloth of the nation's army, field glasses, maps |
| Great Admiral | galleass | ship of the line | turret ship with two funnels | battleship, each under a large banner in the nation's colours |
| Great Artist | short gown, rolled hood | doublet, short cloak, beret | smock, beret, palette | dungarees with paint on them, glasses, beret, palette |
| Great Scientist | doctor's gown, hood | black gown, square cap | frock coat, spectacles, armillary sphere | white laboratory coat, flask, notes |
| Great Merchant | long gown, golden belt | doublet, fur, golden chain | frock coat, top hat, cane, money bag | suit, tie, case, portable telephone |
| Great Engineer | tunic, leather apron, felt hat | doublet, sash, beret | bowler, waistcoat, set square, plans | jacket, tie, hard hat, set square, plans |
| Great Prophet | | | | white linen, shawl in the nation's colour, staff |
| Missionary | | | long black coat, broad hat, satchel, book | shirt, tie, rucksack, book |
| Inquisitor | | | long coat and cape, broad hat, lantern, book | |
| Work Boats | | | steam drifter | stern trawler |

People are made for six groups of cultures (the prophet and the inquisitor for one), generals of the Modern era for seven nations as well; `UnitModelLookup.SIMILAR` says who shares. The era is that of the owner. The rulesets have no caravans or cargo ships. Pictures: `gif/playtest10-fixes/`, `gif/big-battles/`.

### Format

Generated models use **`.u3d`**, a small packed file written by `tools/models3d/figure.py` and read by `PackedModel.kt` into libGDX's `ModelData` (no reflection, so safe
under RoboVM). A file is two gzip blocks (skeleton, clips and plain mesh; detailed mesh) of delta-coded columns, about a third of the size of plain binary. Most are stored as what sets them apart from a base of their family (see Files below). On the GPU a vertex takes 28 bytes. A model is
loaded when its unit first comes into view. glTF was rejected: libGDX core has no loader, so it needs a third-party library for no gain here.

Rules for every model:

- One draw call per figure up close, one or two for all of them from farther away (see Crowds). Vertex colours; no textures of its own.
- Proportions are stylised: about 4.5 heads tall with big hands, thick limbs and enlarged gear. Kit is authored for a realistic body; the rig's `_SHAPE` table
  exaggerates it per bone, so proportions of every unit are changed in one place.
- Shading is painted into the vertex colours: lighter on top, darker below.
- Rigid skinning: each vertex belongs to one bone. At most 24 bones (96 of the 128 uniform vectors GLES 2 guarantees).
- Vertex alpha marks team colour: 1 = plain, 0.5 = nation's outer colour, 0 = nation's inner colour.
- Budget: 4,500 triangles per unit, all its figures together: three soldiers of up to 1,500, of which each shows about 1,200, or one chariot.
- A node called `broadside` makes a long model (ship, chariot, horse) rest with its side to the player.
- Shared rigs with the clips `idle`, `walk`, `attack` (0.9 s), `hit` (0.5 s, back to idle) and `die` (1.2 s, stays down: hold the last moment, do not loop). Now: on foot (three attacks: swing, spear thrust, bow), horse and rider, two-horse chariot, elephant,
  camel, battering ram, catapult, ballista, trebuchet, rocket cart, oared ship. On foot there is also a rig for weapons aimed from the shoulder.
  Since the Renaissance: field guns, ships with guns, tanks, aircraft and helicopters, missiles. Fire, smoke and shots are part of the model: their bones wait under the ground until needed.
- People on a mount, vehicle or ship (`figure.Person`) wear the same kit as those on foot. Only what moves has bones; the rest is welded on in a fixed pose.
- Limbs that only turn around the sideways axis are shared by everyone side by side: both horses of a team, both men at a ram, all oars of a side.
- Embarked units use `EmbarkedUnit-Civilian` and `EmbarkedUnit-Military`, with the same nation and culture variants, up to the Medieval era, then `...-Sail` (Renaissance) and `...-Steam` (later).

### Realistic units

All 730 unit models are built in the realistic style: true proportions, sculpted bodies and kit. People, tanks, aircraft and steel ships are done piece by piece
(`real*.py`, `planes.py`). The twelve battle tanks (`real_tanks.py`) are volumes between planes with rounded edges, to the scale of the real ones,
and build a simple version of their own for afar, as thinning out the detailed one tore tracks and guns apart. Pictures: `screenshots/3d/life/` (`nations.jpg`: the same unit for six nations) and, for the three looks the owner chose from,
`screenshots/3d/detail/`. All of them, as the game reads them: `screenshots/3d/sheets/` (what is made for one nation in its colours and under its flag, the rest in grey-blue and cream). How they are made: `tools/models3d/README.md`.

**Two meshes.** One for afar, at most 4,500 triangles for all figures of a unit together (counting outfits that are not drawn), always loaded, also used for shadows and in Economy. One in detail, 5,000 to 29,000 a
figure, drawn from zoom 0.9 for the units nearest to the middle of the view: up to 120,000 triangles in Full and 60,000 in Balanced, times the zoom (at most 2.5).
Economy shows it only close up, from zoom 1.8, up to 25,000 triangles times the zoom.
`UnitModels` loads details for about 6 ms a frame and drops those out of view above 48 MB.

**Crowds** (`models/Crowd`). Below zoom 0.9, and up to zoom 1.3 when more than 28 units or 32 people are in view (it was 60: just below that each took one or more draw calls, and as many again for the shadow map, 311 in all in portrait), all units that are not drawn in detail go into one mesh, posed by the processor: one or two draw calls for all of them. Each has a
shape of about half the triangles for it (`FarShape`), made when first needed (1 ms) by joining points that lie within 0.066 of each other, face the same way and belong to the same bone and material. One for each outfit, so nothing is posed that is not
drawn. Thin things like aerials and bayonets keep their points, or they would vanish. The shader is that of single models, so the change cannot be made out ([one by one and as a crowd, zoom 1](screenshots/3d/life/crowd-before-after.jpg)). Everybody keeps their place in the mesh, so in each frame only those who
move, fight or have changed are posed again. Those who stand about take turns while the map moves or units fight, 24 of them at most every 30 ms. When the map rests there are only about ten frames a second, and then all are posed in each: with a part of them it could be seen to jerk ([before](screenshots/3d/life/gif/crowd-idle/before.gif), [now](screenshots/3d/life/gif/crowd-idle/now.gif)). In Economy they stand still and cost nothing. Not more than 18 people and about one new shape join it per frame, the others are drawn one by one until then; whoever leaves leaves a hole, and only when a fifth of the mesh is holes does everybody move up. From about zoom 0.6 on there are badges instead. 80 units in view on a Huge map (a world war), Balanced, units alone:

| Zoom | Draw calls before / now | Triangles before / now |
|---|---|---|
| 1 | 148 / 6 | 347,000 / 207,000 |
| 0.82 | 148 / 3 | 314,000 / 174,000 |
| 0.67 | 148 / 3 | 314,000 / 174,000 |
| 0.55 and farther, to 0.33 | 0 (badges) | 0 |

In Full, a frame that renews the shadow map draws all of them twice: at zoom 0.82 296 calls and 628,000 triangles before; now 12 and 391,000 at zoom 1, 6 and 356,000 at 0.67, while the map moves. In a fight at zoom 1 up to 26 calls, as some units are then drawn in detail.

Milliseconds of the processor per frame for posing and handing over the crowd, median (95% stay below), on the machine used:

| | Posing everybody | Only who has changed |
|---|---|---|
| Zoom 1: at rest / map moving / fights | 5.7 (8.2) / 5.5 (6.5) / 4.3 (6.2) | 4.6 (5.3) / 1.1 (1.9) / 1.1 (1.9) |
| Zoom 0.67: at rest / map moving / fights | 5.9 (8.7) / 6.5 (8.5) / 4.6 (6.9) | 4.8 (5.7) / 1.2 (1.5) / 1.0 (1.9) |

At rest that is ten times a second, so about as much per second as 1.1 ms at 60 frames. Longer frames, up to 26 ms, come one or two at a time when a turn begins; 1 to 9 ms of them is work of this thread, the rest garbage collection and waiting for other threads.

**Fewer triangles in the crowd.** Faces that point down (within 37 degrees) are left out, as the camera never sees them. Below zoom 0.70 everybody changes to a simpler shape whose points were joined within 0.088 instead of 0.066, which is as many pixels
as the other at zoom 0.9; nobody disappears while changing. The crowd reaches 0.7 instead of 1.5 tiles beyond the view, and whoever has left it is no longer drawn once the map rests. Playtest 11, everything visible, zoom 0.67, Balanced, the same
seven views: at most 466,000 before, 316,000 now ([side by side](screenshots/3d/life/crowd-farther-before-after.jpg)). Milliseconds stayed as in the table above.

**Surfaces.** Built into the vertex colours: shade in folds and under edges, wear on ridges, dust up to the knees (`bake.py`). The fragment shader starts from the light shared by
all scenery and adds, by material: weave and stains on cloth, sheen on leather, a mirrored sky on metal, soft reddish light in skin, bright fibres along the edge of cloth and fur.
Two reads of one 256 x 256 texture (`Surface.png`, texture unit 5, about 0.35 MB on the GPU). Nation colours are toned down to dye and paint. Economy does without all this.

**People.** `Individual` derives from the unit's id how each figure differs: skin, hair, depth and fading of the dye, height, build, place, direction, stance, pace.
Neighbours never share a stance, and with the stance goes an outfit (`outfits.py`): as described; bareheaded with the shield in swapped colours; or with the shield slung over the back,
no cloak and a hand free. One mesh holds all three. A triangle that belongs to some outfits only carries a mask (material byte, times 8), and the vertex shaders, also the one for
shadows, move it out of sight unless `u_outfit` has its bit. Riders wear outfits too; single figures and machines have one.

**Clips.** `idle`, `walk`, `attack`, `hit`, `die`; most also have `idle2`, `idle3` (`life.py`: other stances, each a loop of 11 to 14 s with small habits), and people on foot `guard`
(kneeling, when fortified or guarding) and `rest` (sitting, when asleep; one in three keeps watch). Each figure starts at another point and runs up to 10% faster or slower.
Missing clips fall back to `idle`.

**Riflemen** (`drill.py`). The rifle has a bone of its own and both arms reach for it, so hands stay on it in every pose. Each man of a group has his own stance, face and creases in his
uniform. Field guns, anti-tank and anti-aircraft guns and machine guns (`real_guns.py`) have a gunner and a loader who serve them.

**Ships** (`real_navy.py`: Iowa, Bismarck, Yamato, King George V, Fletcher, Essex, Type VII, Burke, Ohio; destroyers also Type 1936A, Akizuki, Tribal, Gnevny and Le Fantasque, carriers Shokaku and
Illustrious, submarines Gato, B1, T class and the Soviet S class). Length and beam follow the real ones, with the beam a fifth and heights half as
much again. Wires, railings and halyards thinner than a pixel come out as a row of dots, so railings are covered with canvas and the rest is left out. Material 5 is smooth paint, because the
stains of tanks would be as large as a gun turret here. Foam lies round every ship and a wake behind her when she is under way (`addFoam`). `warships-in-game.jpg`, `machines-in-game.jpg`.

**Ships from Blender** ([units/naval](units/naval/README.md)) say more about themselves, and the sea goes by that:
- `Waterline` (`SeaFoam.kt`) is measured from the mesh when a model is made: where triangles of the hull (bones `hull…`, wood or paint) cross the surface. Bow, stern, beam and how far she lies aside all follow from it. `SeaFoam.around` lays a torn white
  line along the hull, a bow wave that grows with her speed and churned water under the counter; `Froth` is what stays behind: patches along the way of her *stern*, which swings out as she turns, each of another size, turn and age, and two crests that run off
  the bow at 19.5 degrees. Oars leave a swirl for every other stroke. All of it goes into the batch of ground shadows, with no draw call of its own. Three pictures of foam were added to the effects texture, which is 512 x 512 now (0.67 MB more).
- Sails have two shapes that were simulated as cloth, blown and hanging; clip `slack` holds the second, and `ShipGait` blends by the way she makes, with a flutter in between. The shader knows sailcloth by its roughness (`canvas`): light comes through it, the
  shade that one sail throws on another is soft.
- Sails are drawn up to their yards (`Furling.kt`) in port and when a ship closes in to ram: bones `belly…` and `yard…` of a sail are squeezed along the line from the one to the other, whichever way the sail is set, and the cloth is gathered at the yard with
  the sheets that hang on it. `Map3DScene.furled` says how far each ship has got. The frigate keeps hers set, as four sails share a bone there.
- In port she has a berth (`buildings/Berths.kt`): stern to the quay that the harbour built (`TileDecorator.waterfrontOf`), at the end that the mole leaves free, with water all around her, which `BerthsProbe` and `ShipsTest` look at for every ship. She leaves it in a
  straight line; coming in, she turns before the quay and goes astern for the last half tile (`BACKING` in `Map3DView`).
- Guns hang on bones `gunL0`… or, if they stand in the rail, `swivelL0`…, and `UnitModel.battery` says where they are. `Map3DView.fireBroadside` lets them go off from the bow to the stern; flash, smoke, ball and recoil of each come from the same moment and place
  (`forEachGun`; `ShipsTest` compares it with the mesh). Until the Industrial era ships fire solid shot (`hasSolidShot`): dark balls, one in four short of the target, and where they strike splinters and water (`SolidShotHit`) instead of fire. Ships of that
  time without such bones yet get three guns a side where theirs would be.
- Ships without guns ram (`Ramming.kt`): the target turns its side and makes off, the attacker gathers way and stops where the bow of the one meets the waterline of the other. It used to be the distance at which swordsmen meet, and ships sailed half
  through each other.
- In the crowd, where a vertex has no room for its roughness, sailcloth is a material of its own (`FarShape.CANVAS`), or sails would be grey cards on their shaded side ([before and now](screenshots/units-naval/crowd-sails.jpg)).

**Flags** (`models/FlagTexture`, material 6). Every ship from the galley to the submarine, every admiral and general and one man of each company from the Great War to the marines carries the flag of its owner: the emblem of the
nation's icon in the inner colour on a field of the outer one, with a border, as on the plates of its cities. The flags of all nations in the game are drawn side by side into one texture (1024 wide, 128 high for up to
ten nations, texture unit 7, with mipmaps) when the first units appear, by the lookup the rest of the game uses, so nations of mods have theirs as well. The points of a flag say in their colour how far from the pole and how far down they
are, and how long it is; the shaders let it wave and darken its folds from that, for single models and crowds alike. They cost no draw calls of their own.
Flags do not trail straight behind but turn into a wind across the picture (`windOf`), as they would be seen edge-on otherwise, and grow by up to 40% from zoom 3.2 to 1.8 (`FlagTexture.sizeAt`). Very dark fields are lightened in their own hue, or they would look black ([before and now](screenshots/3d/life/flags-dark-fields.jpg)); black ones take on a little of the emblem's. Emblem and field are moved apart where their contrast is below 4.5 (`FlagColors`), and the emblem is drawn a little thicker than the icon. A nation without an icon gets a disc. In a group the flag bearer stands on the right, clear of the unit's badge.
[Before and now, four nations at the default zoom](screenshots/3d/life/flags.jpg), [waving](screenshots/3d/life/gif/flags.gif), [companies and generals](screenshots/3d/life/flags-land.jpg), [portrait](screenshots/3d/life/flags-portrait.jpg). Frame times of the crowd stayed as in the table above.
In portrait at the usual zoom a ship's flag is about 11 points wide and a company's 8 ([three zooms, in real pixels](screenshots/3d/life/flags-three-zooms.jpg)): the colour can be told at a glance, simple emblems (cross, lily, column) on ships and generals when one looks for them, detailed ones and those of companies not. Coming closer does not help, as units keep their size on the screen.

**Moving.** Gaits, wheels, slopes, pace: [Unit-locomotion.md](Unit-locomotion.md). The `walk` clip now only says how things are carried.

**Turning.** Units turn at 200 (ships), 280 (vehicles) or 560 (people) degrees a second (`steerFigures`), faster in a fight. They used to snap round in one frame.

**Stormed cities.** Whoever attacks a city at close quarters stops at its edge. A garrison that fights hand to hand runs there from its post, strikes back and returns; one with bows or guns
shoots from its post. If the city falls the garrison falls with it. What the game asks afterwards (annex, puppet) waits until the fight has been seen. `gif/city-defended.gif`, `gif/city-conquered.gif`.

**Hits** (`Hits3D.kt`). `Weapon` says what strikes: blade, arrow, stone, bullet, shell or bomb. Shells and bombs burst in fire, black smoke and flying rubble, several times over a city, stones and
arrows raise dust. A city that has lost more than a quarter of its health smokes, with fires from 45%, until it recovers. All of it is camera-facing images made of one generated billow of smoke
(`GeneratedTextures.createPuff`), fewer in Economy. Damage numbers have a dark outline and stand over whoever took the damage. When the attacker moves in, the dead are
gone first (1.35 s) and so is their flag. Aircraft circle their base 1.75 tiles out and well above the roofs, leave for a raid from there and rejoin the circle; what a raid cost them is told on the way
home. Before and after, side by side: `gif/fights/`.
Big guns belch fire and a rolling cloud (`MuzzleBlast`; those of a broadside have a seed each, or the smoke would look like a wall of bricks); a battleship fires three of them in a ripple; a machine gun fires eight rounds. Numbers for a city stand above its banner, clear of the smoke.

**Fire** (`Hit.flames`) is two painted sets of tongues (`GeneratedTextures.drawFlame`), shown in turns and mirrored, three to a fire, with sparks and a faint glow. Shelled, razed and rebelling cities
and damaged machines share it.

**Flags keep clear of each other** (`Map3DView.keepFlagsApart`, `FlagLayout`; signs in `MapMarkers.update`). In this order: the name of a city, the flag of the chosen unit, other flags, signs of resources. `FlagLayout` finds the places. Every part
of a city's plate (name, strength, influence, state) is in the way, as plates are drawn over flags. A flag that touches one leaves by the shortest way. Flags closer than their width push each other aside, by about half
a width at most, and leaving the plates always comes last. Measured with a crowd in and around two cities at zoom 0.5 to 3.5, both ways up: no flag under any part of a plate in 379 frames; before, up to three at once, by up to 27% of
a flag. 40 flags and 12 cities take 0.03 ms on the machine used. A flag or plate without a finite place is left out and takes nobody along: in playtest 11 a unit that went nine tiles by rail was asked for the height of the ground there from the tile it had left (`groundAt`), had none, and all flags and some names vanished until the map was opened again. [Before and after](screenshots/3d/life/gif/big-battles/flags-clear-of-names-before-after.jpg). In close
combat the flags of the two sides, and their damage numbers, lean out to either side of the fight (`leanInFight`), as flags stay as large as they are when people get smaller. Signs of resources
make room for units by themselves. Before and after: `gif/playtest9-fixes/`.

**Damage numbers** (`DamageNumbers.kt`) belong to a point in the world and are projected in every frame, so they move with the map. They are part of the map's overlay, so all of the user interface is
drawn over them. Out of view they are dropped, and when the view moves on by itself (next unit, not a drag or flick) they fade within 0.16 seconds. One rule for the colour, in 2D too: red is what the
player has lost, pale is what anyone else has. It goes by who owned the unit or city before the attack, not by what the player can see of it.

**Seen from afar.** `Map3DView.effectScale` enlarges shots, muzzle fire, explosions and smoke below zoom 3.2, up to 2.1 times at the usual zoom of 1. The name of a city covers its whole tile there, so
its smoke rises to well above the name, wherever that ends on the screen (`heightOfBanner`). Smoke begins at a quarter of the health lost, open fire and black smoke at 45%. A shell is one dark body with
its tracer behind it and an unbroken trail that stays in the air for a moment (`BillboardBatch.addBand`: a band between two places that always faces the camera). When the camera goes close to a city the
effects shrink back to their true proportions. Ships and tanks that attack at close quarters fire them too, and ships turn their sides to each other; the other side answers in kind. Aircraft fly from one
base to another with vapour behind them. `gif/readable/` (before on the left or on top) and `half-health.jpg`.

What the larger effects cost, in the sim at 2556×1179 with the processor doing the GPU's work, so only the comparison counts (artillery on a city at the usual zoom, Balanced, median time per frame of two
runs each): with explosions on the screen 197 and 196 ms before, 211 and 213 ms now (8% more); while the city burns afterwards 208 and 197 before, 211 and 200 now, within what one run differs from
the next. Drawing stops completely 20 seconds after the fight, as before. Not measured on a phone.

**What a burning city costs.** It asks for no frames of its own. Smoke moves with the waves and people (at most 10 frames a second) and stops with them after 20 seconds without input; in Economy the
plume stands still. Measured in the sim, a city at 40 of 200 health in view, seconds 4 to 19 after the last touch, then 25 to 40:

| | Frames per second | Sprites rebuilt | After 20 s |
|---|---|---|---|
| Balanced, healthy city | 7.7 | never | 0 |
| Balanced, burning | 7.3 before, 8.5 after | every frame, 0.2 ms | 0 |
| Economy, burning, before | 5.7 | every frame, 0.3 ms | 0 |
| Economy, burning, now | 5.8 | never | 0 |

**Signs of life** (`Traces.kt`, `FieldWorks.kt`, and "Small things that make them look alive" in `Map3DView.kt`). `gif/touches/`.

- *Chosen unit*: a ring closes in on it, and dots on the ground follow the way it is about to take.
- *On the march*: dust in the colour of the ground, exhaust and track marks of vehicles (gone next turn), spray at a ship's bow. Placed by distance, not by frame.
- *Losses*: a group shows as many people as its health is worth (rounded, one at least). Those lost in a fight fall and are gone; they come back as it heals. Machines below 55 health smoke, ships
  below 60 list, up to 15 degrees.
- *Fortified*: stakes up to the Medieval era, baskets of earth up to the Industrial, sandbags after that. *Asleep or healing* (own units only): tents of hide, canvas or olive cloth and a fire.
- *After a fight*: powder smoke of muskets and rifles, arrows in the ground for two turns, craters for three. Not saved: they are gone after loading.
- *Workers* swing their tools while an improvement is being built. Winners cheer, also when promoted; what the game asks after a conquest waits for that. A new city appears out of dust.

What it costs: tents, stakes, bags, arrows and rims of craters are one mesh, made anew only when one of them changes. Smoke, dust, ring, dots and tracks are sprites, all in one texture
(`GeneratedTextures.Effects`), so they add no draw calls to those of shadows and flags. A scene with eleven busy units, Balanced: 120 draw calls at zoom 1 and 66 at 3.5, both as before; triangles
the same within 1%. Fires, tools and smoke move with the waves, at most 10 frames a second, and stop with them 20 seconds after the last change (measured: no frame after that). They do make the
sprites be rebuilt in each of those frames, 0.3 ms in the sim. In Economy all of it stands still, and there is no dust.

**What twelve units cost.** Balanced, all in view, software renderer of the sim, unit triangles only. The budget for detail (see above) is what keeps machines in line, so nothing had to be trimmed.

| Twelve of | Zoom 1.0 | Zoom 3.5 | Frame |
|---|---|---|---|
| Warriors, legions, elephants, horsemen | 84,000 | 177,000 | 112 / 108 ms |
| Tanks of four nations | 100,000 (+18%) | 167,000 (-6%) | 105 / 107 ms |
| Infantry of four nations | 91,000 (+7%) | 187,000 (+6%) | 98 / 101 ms |
| Artillery, launchers, machine and anti-tank guns | 81,000 (-5%) | 164,000 (-8%) | 97 / 102 ms |

Until December 2026 the count left out what the detailed meshes add, so earlier tables show fewer triangles than were drawn whenever units were close.

**In a city.** The garrison stands before the gate, 0.82 from the middle of the tile, as a full group at 82% of its size, with its badge over its heads. Where the front is a shore or
a river the post moves round the edge of the town (`GARRISON_POSTS` in `Map3DView`); ships look for water, and before a city wall it stands 15% further out. A civilian stands beside it, along the edge of the town. Aircraft circle above the roofs, flatter
towards the back, where the name of the city would hide them. `garrison.jpg`.

**Seen moving.** `screenshots/3d/life/gif/`, recorded with `scripts/ui-sim.sh record <file.gif> <seconds> [x y w h] [width]`. While it records, every frame lasts 0.04 s for the game, so the GIF
runs at the right speed on a slow machine; it shows 12.5 frames a second where waiting units in the game get 10. In a fight the target ring and the arrow of the attack are hidden, and
fighters close in to a distance that follows their size (`Fight3D.unitScale`), while those with firearms keep theirs (`FIRE_DISTANCE`).

**Battery.** Waiting units move only in the frames drawn for waves and trees: 10 a second for 20 seconds after the last touch, then none, whatever the pose.
In Economy units hold still in their different poses.

Costs with 32 units in view, sim (the CPU draws), waiting for the GPU. Nothing has been measured on a phone.

| | Full | Balanced | Economy | Balanced, no units |
|---|---|---|---|---|
| Zoom 1.0 | 141 ms, 607,000 triangles | 121 ms, 557,000 | 62 ms, 292,000 | not measured again |
| Zoom 3.5 | 129 ms, 570,000 triangles | 123 ms, 450,000 | 41 ms, 225,000 | not measured again |

Measured again later with refined machines and details in Economy, on a container that had become about 1.8 times slower, next to the previous version on the same machine: Balanced 210 and
209 ms against 213 and 233 before (repeated runs differ by up to 30%); Economy 127 against 116 ms at zoom 1.0, where it draws the same, and 110 against 72 ms at zoom 3.5, the price of its details.

Triangles count the outfits that are stored but not shown. Before outfits and the stronger materials the same scene took 148, 123 and 67 ms at zoom 1.0. `idle-strip.jpg` shows the
waiting group second by second: it moves for 20 seconds after the last touch.

**Files.** `U3D6`, written by `figure.py`, `pack.py` and `share.py`, read by `PackedModel`. The soldiers of all nations and the people of all cultures share bodies, gear, skeletons and clips. So `share.py` keeps
one to six models of each family whole, as bases, and stores each of the others as stretches copied from one of those and the bytes that are new. This is lossless, which `share.py` checks for each file it writes. The
687 models take 30.9 MB instead of 46.6 MB, `Models3D` 36.1 MB instead of 51.8 MB. It costs reading a second file: on the machine used, a model takes 1.9 ms instead of 0.7 ms, its details 2.6 ms instead of 2.2 ms, once each.
Models are read when first seen. Beyond 24 MB of plain meshes, some 300 models, those unused for longest are freed (`UnitModels.leastRecent`) and read again when next drawn; what the last frame showed stays. Details go beyond 48 MB in the
same way. With all 687 models loaded at once, more than any game shows, the heap went from 125 to 94 MB by that and the vertices from 52 to 24 MB; the same game with 36 models took 70 and 3 MB. libGDX keeps a copy of the vertices outside of the heap, which comes on top.

**Cloth.** How wraps, tunics, sleeves and trousers fall is one of seven ways (`geometry.set_wear`), the same for all models of a family, so that these still share most of their data. [Older eras before and after](screenshots/3d/life/playtest11/older-cloth-before-after.jpg),
[later eras in the game, six groups of cultures](screenshots/3d/life/playtest11/later-dress-six-groups-in-game.jpg).

What counted before that were vertices:
places are now stored once however many looks they have, triangles follow each other like a strip, and each corner is stored as the difference from a guess. That halved the files
without any visible loss. All 564 models with their outfits take 36 MB.

### Authoring

Models are generated by Python scripts in `tools/models3d/` (standard library only), so they are original, diffable and reproducible.
A unit is a short description: a rig, a body, and a list of kit pieces. A national variant swaps kit pieces. Civilians and simple soldiers are a role over a
culture's dress, so dress is modelled once per culture and not once per unit. `Cultures.json` is the only place that says which nation belongs to which culture;
a culture without models of its own falls back to the generic one.
All 14 cultures have their own Settler, Worker, Scout, Warrior, Archer and Spearman (`cultures.py`). Chariots and ships are the same for every culture so far.

`python3 tools/models3d/build.py` writes every model. Hand-made models can be dropped in beside them if they follow the rules above.

## Measured

Desktop sim, 1704x786, software OpenGL (llvmpipe, 4 cores), 44x29 map with everything explored. "Frame" is the 3D scene only, including waiting for the
rasterizer. It says little about a phone's GPU; draw calls and vertex counts carry over.

Turn 90, 14 civilizations, view with several cities and about 25 units (zoom 1.0), whole map visible. "Before" is the same save without shadows, new scenery and animals:

| View | Draw calls | Triangles | Vertices in drawn meshes | Chunks | Full before | Full | Economy before | Economy |
|---|---|---|---|---|---|---|---|---|
| Closest zoom (2.0) | 66 (59) | 159,000 (130,000) | 124,000 (108,000) | 6 | 66 ms | 80 ms | 42 ms | 47 ms |
| Default zoom (1.0) | 117 (104) | 342,000 (273,000) | 275,000 (237,000) | 12 (11) | 101 ms | 113 ms | 67 ms | 68 ms |
| Farthest zoom (0.5, half detail) | 177 (174) | 315,000 (289,000) | 414,000 (398,000) | 21 (20) | 97 ms | 101 ms | 67 ms | 70 ms |

Mean of two runs each; runs differ by up to 7 ms. In brackets: before. Most draw calls are unit figures.

- Later additions (grain on scenery, denser cities, finer landmarks, 358,000 triangles at zoom 1.0) measured against the build just before them, two runs each:
  Full 69 -> 74, 93 -> 101 and 88 -> 93 ms at zoom 2.0, 1.0 and 0.5; Economy 41 -> 47, 61 -> 63 and 61 -> 59 ms. The machine was faster that day, so do not compare with the table.
- Foliage, haze, fields, roads, rock layers and hedges, against the build before shadows on scenery, two runs each, taken in turns:
  Full 71 -> 70, 94 -> 94, 90 -> 90 ms at zoom 2.0, 1.0 and 0.5; Economy 41 -> 44, 63 -> 62, 58 -> 61 ms. Triangles 358,000 -> 349,000 at zoom 1.0: trees have fewer sides, which the ragged outline hides.
- Light, shadow map and ground textures, on the hero scene (`docs/ios-port/screenshots/3d-world/hero-*`), median of 7 x 10 frames, wall clock with `glFinish`, two runs of each build taken in turns. Older figures here were taken without `glFinish` and are not comparable.

  | zoom | Full before | Full | Balanced | Economy before | Economy |
  |---|---|---|---|---|---|
  | 2.0 | 72 | 100 | 92 | 42 | 37 |
  | 1.0 | 91 | 114 | 107 | 57 | 48 |
  | 0.5 | 68 | 94 | 89 | 42 | 37 |

  At rest; includes the smoothing pass. Frames that redraw the shadow map cost more, 133 / 162 at zoom 2.0 / 1.0 in an earlier run. This is a software renderer, where every pixel costs far more than on a GPU. A device has to tell what it means there. Building the ground of a chunk takes 12.3 ms instead of 8.
- Then the ground got shaders of its own for views from afar, and snow, ice and strata were added. Two paired runs, before -> after, ms at zoom 2.0 / 1.0 / 0.5: Full 97 -> 97, 109 -> 94, 86 -> 75; Balanced 89 -> 91, 104 -> 87, 84 -> 71; Economy 37 -> 35, 47 -> 48, 37 -> 38 (unchanged, within the noise).
- Building a chunk takes 12.5 ms on average (7 ms before): 8.4 for the ground, 3.7 for scenery including the shadows on it, 0.4 for its shadows on the ground. Limited to about 12 ms per frame.
- New textures: the shadow mask, one byte per texel, 0.5 MB for this map and at most 4 MB.
- Frames drop to 0 some seconds after the last touch, and to 0 under a popup.
- Unit models: 660-960 triangles per figure, one draw call each. Three figures for soldiers, two for scouts, one for civilians.

With the debug option "Show FPS", the game logs these numbers, waiting for the GPU each time.

Without any option, `PerformanceReport` logs one line per session and quality level, after 90 frames of panning or unit movement (about 3 seconds on a phone):
`[3D map] quality Full: 56.9 ms between frames on average, ...`

Full against Economy in the sim, same view of a later save (not comparable to the table above): 33 / 25 ms at zoom 2.0, 57 / 40 ms at 1.0, 56 / 43 ms at 0.5.
That was with water reads inside an `if`. Reading them for every pixel, as is now done for Metal's sake, gives 70 / 51 ms at 1.0 in the sim, where the CPU does the shading.

**Many large units:** 30 elephants, chariots, cataphracts, trebuchets and knights in view, against the same view without them, both waiting for the GPU
(sim, Full, where the CPU does the drawing):

| Zoom | Without | With 30 | Added |
|---|---|---|---|
| 1.0 | 75-82 ms, 43 draw calls, 233,000 triangles | 83-96 ms, 85 draw calls, 320,000 triangles | 42 draw calls, 87,000 triangles |
| 2.0 | 55 ms, 25 draw calls, 132,000 triangles | 79 ms, 67 draw calls, 219,000 triangles | same |

### A huge map late in the game

87 x 57 tiles (4,902), 14 nations and 14 city-states played by the AI until turn 280, 585 figures, everything revealed; Balanced, 852 x 393, software renderer. Before -> after the strategic view and the lighter chunks:

| View | ms per frame | draw calls | triangles | chunks on the GPU |
| --- | --- | --- | --- | --- |
| zoom 2.5 | 175 -> 166 | 83 -> 83 | 627,000 -> 617,000 | |
| zoom 1 | 245 -> 208 | 187 -> 187 | 1,000,000 -> 980,000 | |
| zoom 0.5 | 300 -> 226 | 357 -> 152 | 1,220,000 -> 678,000 | 61 -> 47 MB |
| zoom 0.33 (before only with "Max zoom out" 3) | 435 -> 254 | 562 -> 245 | 1,930,000 -> 1,087,000 | 103 MB -> not measured |
| zoom 0.25 ("Max zoom out" 4) | 599 -> 332 | 764 -> 342 | 2,630,000 -> 1,495,000 | 137 -> 66, later 42 MB |
| zoom 0.17 ("Max zoom out" 6), now ends at 0.25 | 757 | 1117 | 3,780,000 | 161 MB |

- The differences at zoom 1 and 2.5 are within the noise. What broke first was the view from afar: everything in view has to be kept, whatever the budget says, and libGDX holds a second copy.
- Dragging across the whole map, one tile per frame, second pass, median / 95% / worst: zoom 1 167 / 394 / 660 ms -> 144 / 313 / 365. First pass at zoom 0.5: 201 / 605 / 1413 -> 124 / 249 / 1213. The frames above a second are not the map: the first banner with new letters makes the software renderer wait in the interface's text. Whether a phone does that is not known.
- Nothing piles up: after crossing the whole map twice the Java heap was at 130 MB (126 before) and chunks at 47 MB (47 before).
- Everything that happens on a tap (`updateTiles`): 65 -> 44 ms once warm, about 125 -> 72 when cold. 
- **Opening this map**, cold / warm: the screen is there after 1.1 / 0.5 s; first picture with names and units 7.0 / 4.1 to 4.7 s -> 2.7 / 1.4 to 1.5 s; all built 7.3 / 4.5 to 5.1 -> 7.3 / 5.3 to 5.4 s. The first frame only lays the land in view, as simple as from afar (`isOpening`). Everything else follows, nearest first, in as much time per frame as drawing takes (`isSettling`, until the view has come to rest). What is seen for the first time grows out of the ground within half a second (`Chunk.rise`, `u_rise`) instead of popping up. [Opening it](screenshots/3d-world/gif/opening-huge.gif), in the time it takes here.
- **From the tap on Resume**, the same map, reading the save included. Old and new measured in turns, as the machine is not always equally fast:

  | | read | first picture | all built |
  | --- | --- | --- | --- |
  | cold, before | 1.3 to 1.7 s | 4.0 to 5.0 s | 10.0 to 11.6 s |
  | cold, now | 1.4 to 1.7 s | 3.6 to 4.2 s | 7.9 to 8.7 s |
  | warm, before | 0.3 to 0.9 s | 1.8 to 2.7 s | 6.0 to 7.7 s |
  | warm, now | 0.4 to 0.7 s | 1.1 to 1.5 s | 4.3 to 5.1 s |

  "Cold" is right after the start of the desktop build, where Java still has to compile what it runs. The iOS build is compiled beforehand, so "warm" (world and textures freed, code known) should be closer to it. Not measured on a device. The aims, 3 and 7 s cold, are not reached in the sim.

  Where the time went, and what was done:
  1. Reading the save: `GameInfo.updateCivilizationState` summed up the whole civilization once for each of its cities. Now once before and once after; happiness and yields of all cities and nations of six saves are the same.
  2. The models of all units in the world: now those near the start only, read by two threads while the screen is made (`MapPreloader.startModels`). The others when they come near (`Figure.isUnread`).
  3. The first ground: without shade and without what roads and works do to it (`isRough`, `finishGround`), a third of the time. The signs of resources far away stand where the land would be without any works until the view gets there (`MapMarkers.isRoughNear`).
  4. Large pictures and the shapes of buildings: read by another thread while the save is being read (`MapPreloader`); the tables of the fog by four.
  5. Scenery no longer starts in the first frame.
  6. The view begins at the first unit without orders instead of moving there, so one view is built, not two. While nothing moves, building gets twice the time that drawing takes.

- **While the computer plays** (Next Turn on this save, four turns in a row, two runs, seconds): 14.0 / 7.9 / 6.3 / 6.4 -> 10.4 / 7.6 / 6.0 / 5.9. The progress bar asks for a frame per city; each redrew the whole scene. Now such frames show the last picture again when nothing on the map has changed (`isSame` in `Map3DView.drawFrame`), waves stand still, and nothing is rebuilt except land the player moves into view (`isBuildingPaused`). Replays of fights not yet seen are dropped when the turn is ended.
- **After a turn** the ground of 0 to 3 chunks is built again instead of 10 or 11 of 15 to 18: roads in the hills used to follow every change of land anywhere in the world, now only those within two tiles (`TerrainField.versionAt`).
- **Labels** cost 6.1 / 5.5 / 2.3 ms of each frame at zoom 0.5 / 1 / 2.5, now 2.3 / 0.7 / 0.2: only tiles near the view are looked at, and flags out of view no longer take part in making room for each other.
- Very wide maps: the shadows of things on the ground get softer beyond 137 columns (`ShadowMask` ends at 2048 pixels: 15.7 per world unit on a huge map, 10.7 at 128 columns, less than 10 from there on), the edge of the fog only beyond 239 (`FogTexture` ends at 1024). `BillboardBatch` starts another mesh when one is full; what else could run out of room says so in the log (`MeshWriter.noteDropped`).

[Before and after](screenshots/3d-world/far-view-before-after.jpg), [on the way out](screenshots/3d-world/far-view.gif), [the minimap](screenshots/3d-world/minimap-huge-before-after.png).

### Budgets for each part

For the most crowded view of the save above, a huge map late in the game, Balanced, 852 x 393. In thousands of triangles, the measured number in brackets, with the crowds of the units session and the shared far meshes of the improvements session in place. "Show FPS" in the debug options and `Map3DScene.Stats.describe` tell them for any view.

Measured on two saves, playtest 11 (turn 281, 20 nations, the whole map revealed; the first number in brackets) and the one above (the second). At zoom 0.8 only on the first.

| Part | zoom 1 | zoom 0.8 | zoom 0.63 | zoom 0.33 | Who |
| --- | --- | --- | --- | --- | --- |
| ground | 210 (205, 202) | 275 (274) | 155 (149, 134) | 175 (172, 146) | renderer |
| trees, wonders, small things | 200 (160, 212) | 165 (163) | 70 (68, 60) | 110 (109, 109) | renderer |
| animals | 25 | 25 | 25 | 0 | renderer |
| roads and fields | 130 (130, 114) | 120 (119) | 45 (44, 28) | 60 (57, 43) | improvements |
| borders and other marks on the ground | 130 (128, 120) | 115 (114) | 55 (53, 36) | 80 (79, 62) | improvements, renderer |
| buildings, improvements | 300 (256; second save before the cut 269) | 300 (277) | 250 (230; second save before the cut 313) | 120 (116; second save before the cut 114) | buildings, improvements |
| units | 320 (310, 303) | 320 (322) | 400 (394, 339) | 0 | units |
| **all** | **1,300 (1,088, 1,245)** | **1,320 (1,294)** | **990 (941, 932)** | **545 (534, 474)** | |
| draw calls | 150 (130) | 180 (157) | 180 (173) | 130 (124) | |

The parts are the most of any view measured, so they do not always add up. (For a while the table had 755,000 for playtest 11 at zoom 0.63: that was without the whole map revealed.) Before, playtest 11 had 1,425,000 at zoom 1 and 1,697,000 at zoom 0.8. What brought it down: whether the simple shapes of roads, fields, borders and trees will do is decided for each chunk by how large it looks (`Chunk.isSmall`, and `isBare` for what grows on the ground), not for the whole view. The far rows of a tilted view are as small as everything is farther out. Buildings came down from 326,000 at zoom 1 and 351,000 at 0.8, [with no difference to be seen](screenshots/3d-buildings/fewer-faces-zoom-1-and-0.8.jpg) (before on the left). Their simple shapes are now made without faces that cannot be seen (`BuildingBatch.isEverSeen`): those that look away from wherever the camera may be, as it always looks north and down except in close views, which have the detailed shapes; and those smaller than about a pixel. Economy, which draws the simple shapes from near as well, keeps all of them.

Just above zoom 0.6 was the hardest place (1,209,000), as everything there is still made for a closer look, and much is in view. Below zoom 0.75 roads, fields and borders are now drawn from the simple shapes that their meshes have anyway for the far view: nothing to build, no memory, and no difference to be seen side by side. One step further out (0.59) it is 677,000 triangles in 76 calls. Starting all of that step earlier, at 0.70, was tried: mines and camps turn into lumps that can be seen. What works is to start it where it is far away: chunks so far behind the centre that they look as small as all does at 0.60 have their buildings drawn as from high above (`Chunk.isDistant`, `Map3DCamera.sizeAt`), and no difference could be seen.

These budgets are agreed between the sessions; at zoom 0.63, 50,000 have since moved from buildings to units.

Meshes on the GPU: **at most 48 MB, in every view** (`MESH_BUDGET_BYTES`, 48 x 1024 x 1024 bytes; so are the MB in this table). Beyond it, whatever is not needed goes. Nothing measured on the merged code is above it, so the 50 and 56 MB once allowed close to large cities are no longer needed. Two reservations: from near, what is in view always stays, so a place denser than those below could exceed it; and a number just below the limit says that the rule works, not how much room is left, as no more is given up than needed. It holds until a device says otherwise.

Measured with `memory <column> <row> <zoom>` of `scripts/map3d-camera.sh`, landscape, Balanced, one place after the other in one run, as what was seen before is kept while there is room.

| One after another | Playtest 11, turn 281 | Turn 300, 20 nations | What takes the room |
| --- | --- | --- | --- |
| zoom 0.33, just opened | 43.0 | 29.8 | shared far meshes 12 |
| zoom 0.61 | 41.3 | 45.9 | buildings from afar 20, roads and fields 5 |
| zoom 1 | 45.7 | 42.8 | buildings from afar 15, ground 9 |
| zoom 0.33 again | 47.4 | 46.6 | shared far meshes 12 |
| zoom 0.33 elsewhere | 47.0 | 47.6 | shared far meshes 13 to 18 |
| zoom 2, large cities | 47.6 | 47.9 | their buildings from near, 27 and 29 |
| zoom 2, seven cities in another run (zoom 3 is the same) | Beijing 48.0, Cuzco 47.0, Karakorum 46.5, Persepolis 46.4, Washington 45.2, Mecca 44.9, Medina 42.2 | not measured | their buildings from near, 27 to 30 |
| zoom 0.8, whole map revealed, on its own | 47.7, before the simple shapes of buildings lost their hidden faces 50.0 | not measured | buildings from afar 13 |
| zoom 0.61 after these | 47.0 | not measured | buildings from afar 18, ground 12 |

**When memory is short** this goes, in this order and only as long as it is needed: shared far meshes out of view (all of them nearer than zoom 0.6), from near the simple buildings for farther away, which nothing draws there and which are a quarter of a large city's meshes (`ChunkScenery.giveUpSimpleBuildings`; on the way out the detailed ones stand in until they are built again), chunks out of view, and seen from afar also buildings from near, undergrowth, buildings from afar in chunks far behind the centre, the farthest first, and beyond zoom 0.6 those of all chunks. If that is not enough there, what is left of such chunks is replaced by what is built for the far view (`isLeftover`), as they have to be built again on the way in anyway. Below zoom 0.75 the ground then keeps only the points drawn there, as it always does below 0.6.

**Coming back** goes through the same queue as all building (`BuildQueue`), nearest first; until then the simpler models stand there. Measured with `return <column> <row> <from zoom> <to zoom>` of `scripts/map3d-camera.sh`, playtest 11, landscape, on the build machine, whose software renderer takes 240 to 280 ms for a frame anyway:

| From, to | Building in all | Frames | Longest frame | The most of it for building |
| --- | --- | --- | --- | --- |
| 0.61 to 1 | 1.7 s | 159 | 346 ms | 16 ms |
| 0.33 to 1 | 1.8 s | 176 | 304 ms | 15 ms |
| 0.33 to 0.61 | 0.4 s | 39 | 244 ms | 12 ms |

That many frames are 1 to 3 seconds at 60 a second, if a phone's processor is as fast as this one. A frame gives about 10 ms to building and finishes the step it has begun. The longest step of scenery used to be 36 ms, the shading of a large city in one go; now that is done in pieces, and meshes are handed over one by one. Only a device can tell whether the rest is felt.

Chunks built for the far view keep only the points that are drawn from there (`MeshWriter.keepFarOnly`): 51 to 45 MB in the crowded view.

At the start of this work the same view took 1,414 / 1,514 / 1,253 thousand triangles in 281 / 413 / 197 calls.

### Land that is not built yet

Whatever the player has explored is never blank. The paper under the map (`BACKDROP_FRAGMENT`) shows the whole land as a small picture, `LandPicture`: one colour for each tile, blended like the fog, with the light, the dusk of land out of view, and everything that is painted on tiles, so also the nations' colours and the chosen tile. The ground of a chunk covers it as soon as it is there. It costs half a megabyte, 5 to 13 ms when it is needed after the land has changed, and few pixels once all is built. While anything in view is missing (`isMissing`: no ground or scenery, made for the far view only, or details given up for want of memory) and nothing moves, building gets as much time as at the start (`isFilling`). What is only out of date is built with the small everyday budget. On its way to somewhere else the map builds what will be seen there first (`flight`, `nextAt`).

Measured on T281wonder, some time after opening it and looking around, landscape / portrait, in the sim, which draws two or three pictures a second. Measurements right after opening do not show these: building still has all the time then.

| | before | now |
| --- | --- | --- |
| all the way out, complete | 4.6 / 2.0 s | 4.6 to 5.3 / 2.2 to 2.5 s |
| in again, complete | **86 / 26 s** | 5.8 to 6.2 / 6.4 to 7.3 s |
| a jump of 14 tiles, complete after arriving | 2.7 / 1.8 s | 0.8 / 0.6 to 0.8 s |
| a jump of 19 tiles | 6.2 / **34 s** | 3.6 to 3.7 / 4.4 to 5.0 s |
 Zooming all the way out right after opening a huge save (T281air), landscape / portrait: all ground after 2.3 s, complete after 3.5 to 4.1 s in the sim, counted from the last step of the zoom; playtest 13 saw blank paper for 30 / 7 s. After looking around near the ground first it takes 4.8 / 4.1 s (6 frames each). Landscape takes longer as it shows more land, 51 chunks against 40, and more often runs into the memory limit. It took 6.0 / 4.4 s in 10 / 8 frames while the shared far meshes were copied only a few a frame, and while scenery still grew out of the ground where nobody can see it. [Zooming out for the first time](screenshots/3d-world/gif/zoom-out-new-land.gif), [a long pan](screenshots/3d-world/gif/pan-new-land.gif).

**Jumps by themselves** (a card, a notification, the next unit, the replay). If at least a fifth of the view there is still to be built (`Map3DScene.bareness`, the middle counts most), the last picture stays while it is (`Map3DView.isPictureHeld`): first the ground of all of it, then what stands on it, both as simple as from afar, which takes about half the time (`buildAhead`). Then the map is there at once, without the rest of the flight, and the details follow. It waits 0.5 s at most, 0.9 s while more than a fifth is still missing (`HeldPicture`), and not at all while a finger is on the map. Where the time is not enough, the edges are bare for a moment. When a card about a place far away is closed, the camera is back at once instead of racing low over the land between. In the sim (landscape), whose frames take far longer than those of a phone, the new view came 1 to 2.5 s after the jump, with nothing bare in five of six jumps and a fifth missing at the edges in the other. [A wonder far away](screenshots/3d-world/card-picture-held.jpg).

The chosen tile has a bright ring with dark edges. In woods and cities it lies over the tops too (`addRingOnTop`). [On nine kinds of land](screenshots/3d-world/chosen-tile-lands.jpg), [jungle and cities](screenshots/3d-world/chosen-city.jpg).

**The first picture** after loading waits, behind the loading picture, for the land and for what stands on it as simple as from afar, 3 s at most (`FIRST_SCENERY_NANOS`). On T281wonder in the sim it comes 3 s later than the bare land did (10.6 s after the tap instead of 7.6), and all details are there when they were before, after some 19 to 21 s. [Before and after](screenshots/3d-world/first-picture.jpg).

**The still picture of the city screen** shows the fires and the smoke of cities that have lost a quarter of their health, as on the map but without moving (`StillView.kindle`). It is built with as much time as the first picture, as nothing else is shown until it is there (`isAwaited`). [Picture](screenshots/3d-world/city-screen-burning.jpg).

### Names that stay

- **Near:** see "City name plates" below.
- **From afar:** a name goes above its city, below or beside it (`NamePlaces`), and moves only if it must. The player's own cities come first, then capitals, then large ones. A name is there whole or not at all, also at the edges of the screen. Names of nations make way for everything: buttons, names and health bars of cities, badges. They move aside, then get smaller, and are left out where there is no room (`NationPlaces`). [Picture](screenshots/3d-world/far-names.jpg).

### City name plates

The rule for the near view, on the 3D map (`PlateLayout.arrangePlates`, applied each frame by `WorldScreen.placePlates`). It belongs to the ui-layout-sweep session; ask there before changing it.

1. A plate sits directly above its city, always. No sliding, no lines, no arrows, no lowering for units behind it, no raising for the label of a building (which lies over it, the plate dimmed). A capital's plate sits at the same height as any other, so it can cover the roof of its palace. It never moves because of a card, a popup or another plate.
2. No plate for a city whose spot is off the screen.
3. Plates take their places one after the other: capitals, then the player's own cities, then larger ones.
4. A plate which would reach over the edge of the screen, under the top bar or another part of the HUD, or into a plate already placed, is shown as a chip (emblem and name only) in the same place. If the chip does not fit either, it is hidden.
5. Cards that come for a moment (attack, tile) do not count as HUD: they may lie over plates.
6. A plate over the selected unit is dimmed, in the same place.
7. A tap on a plate selects the city, also with a unit selected. The exception is a tile under the plate that the unit can attack this turn (`PlateTap`). The count of aircraft on a plate lists them.

So a city near the edge of the screen or under a button can have no name until the map is moved. A test draws 500 random views of a late game in each orientation (`PlateLayoutTest`).

How much of the tiles a plate hides, as measured in the sim on T281wonder (Washington and Sigtuna, portrait and landscape, by asking which tile each point of the screen shows): a full plate hides 11 to 19% of its city's tile on average and 78 to 87% of the most covered tile behind it; a chip 0 to 5% and 24 to 45%. Flags of units keep clear of plates and take taps there.

### What to expect on the first run on a phone

The save T281air (huge map, turn 281), view of Washington, at the resolution of an iPhone 16 (2556 x 1179), Balanced / Economy / Full. Only counts and memory can be carried over to a phone. The times are those of a software renderer, far longer than on any phone, and only good for comparing with each other.

| Zoom | Draw calls | Triangles, thousands | Meshes on the GPU, MB | Textures and buffers of the 3D map, MB | Frame in the sim, ms |
| --- | --- | --- | --- | --- | --- |
| 1 | 108 / 98 / 108 | 961 / 803 / 970 | 45 / 43 / 34 | 45 / 35 / 69 | 1,272 / 579 / 1,435 |
| 0.8 | 103 / 100 / 103 | 799 / 723 / 798 | 45 / 42 / 34 | 45 / 35 / 69 | 1,277 / 587 / 1,423 |
| 0.63 | 117 / 124 / 122 | 635 / 621 / 628 | 43 / 44 / 46 | 45 / 35 / 69 | 1,130 / 577 / 1,283 |
| 0.33 | 102 / 101 / 102 | 546 / 473 / 489 | 47 / 47 / 45 | 45 / 35 / 69 | 1,181 / 578 / 1,395 |

libGDX keeps a second copy of the meshes outside of the GPU. In the sim the time hardly depends on the triangles but on the pixels; a phone's GPU may be limited by either, and "Run benchmark" tells.

If it is slow, in this order:
1. **3D map quality: Economy.** Less than half the time per frame in the sim (it draws fewer pixels with simpler shaders and enlarges them), 10 MB less, up to 16% fewer triangles. The first thing to try if moving the map stutters.
2. **Animate waves and trees: off.** Then nothing is drawn while nothing happens, instead of up to 120 pictures a second for 20 seconds after each touch. That does not make moving the map any smoother by itself, but saves battery and heat, and a hot phone slows down.
3. **Show pixel improvements: off** (counts for the 3D map too). 17% fewer triangles, 11% less time in Balanced, but farms and mines cannot be seen. Not measured in Economy.

Last resort: the flat map. In the sim about 500 ms, little less than Economy; it frees all the memory above.

## Checking touches

`scripts/map3d-camera.sh <save or showcase> <orders>` with an order like `taps 0 -10 0.59` (column, row, zoom) opens the real game, touches the map at 63 places and the name of every city in view, and prints which tile was selected where it was not the right one. The touches go through the stage as those of a player do. That matters: asking `pickTile` directly missed that a layer of names took every touch. `CAMERA_WIDTH=402 CAMERA_HEIGHT=874` for portrait, `CAMERA_SCALE=1` to be quicker. Last run, on a huge save, landscape and portrait, zoom 1.4, 0.6, 0.59 and 0.33: all right.

## Benchmark

This one recommends a quality. The one with a real late game, turns and screens, which is also run before every release: [Benchmark.md](Benchmark.md).

Options > Display > "Run benchmark", about three minutes. Since the first figures from a phone it also measures as in a game and says what each part costs, see [Device-pass-1-performance.md](Device-pass-1-performance.md#what-the-benchmark-tells-now). [Results in the sim](screenshots/3d-world/benchmark-results.jpg).

- The world is built in code (`BenchmarkWorld`), the same every time. It needs no network and no save.
- A real `WorldScreen` is drawn, user interface included, in Economy, Balanced and Full: close, default, zoomed out, panning, a fight, a wonder close-up. Each view is first drawn until all is built, then measured for 3 seconds (at least 40 frames, at most 6 seconds).
- A frame's time runs from its start to after `glFinish`. Without that, a phone's GPU would still be busy when the clock stops. Processor and GPU cannot overlap then, so the times are slightly pessimistic.
- A quality is recommended if in every view the usual frame takes at most 25 ms and 95% take at most 33 ms: a warm phone runs slower.
- "Copy results" gives a text with draw calls, triangles, memory (computed, 3D map only, with libGDX's copy of the meshes), the device, its GL version and limits. If a quality fails, the others are still shown, and the text says why.
- At the end it counts the frames drawn in 10 seconds without a touch, with ambient motion on and off (as many as the display shows, and about 2).
- The text also says what the triangles are spent on. In the default view, before and after the cuts of the ground and small things: Economy 451,000 and 245,000, Full 508,000 and 483,000, plus about as much again whenever the shadow map is drawn.
- The player's game stays in memory and comes back afterwards, with zoom and place. The benchmark's game is never saved (`Autosaves.neverSaved`), does not count for achievements, and leaves settings, tutorial progress and the last new game setup alone.
- Going to the background repeats the current view. Turning the device ends the run.

## When something fails

As 3D is the default, this decides whether the game can be played at all on a device that cannot do it.

Whatever is thrown while the 3D map is made, updated or drawn (`Throwable`, so also Java running out of memory) ends in `Map3DView.fail` or `createOrNull`: the reason is logged, everything on the GPU is freed, the map is made anew in 2D in the same place (`WorldMapHolder.replaceFailed3DMap`), and the player is told once that the flat map is shown instead. The city screen then shows its flat map too, and the reward cards have their dark background and "Show" button (they ask `mapHolder.map3d`, not the setting). The setting stays on: 3D is tried again with the next game that is loaded or begun (`Map3DView.forgetFailure`, not every turn), after a restart, or when it is switched off and on. Where the device cannot do it at all (`UnsupportedOperationException`) loading a game does not help. The log has the whole story of a failure once, and a line when the same happens again. [The notice](screenshots/3d-world/fallback-notice-before-after.jpg), which was an empty box on phones with a notch until this was tried.

**What cannot be caught** is a crash inside the graphics driver, or the system ending the game because it uses too much memory. `StartGuard` deals with those by writing a note (`Map3DStart.txt`) *before* anything happens and taking it back afterwards ([in the sim](screenshots/3d-world/start-guard.jpg)):

- Ended between "3D is starting" and the first complete picture: the next start shows the flat map and says so. It stays flat until the player taps "Try 3D again" under Options > Display, or switches the 3D setting off and on.
- Ended while playing in 3D, twice in a row: the quality is set to Economy, which needs less memory. Twice more in Economy: the flat map, as above.
- A session that is left properly in between starts the count anew. Going to the background counts as that, as the system ends games there as a matter of course. The benchmark does not count.

It cannot tell why the game ended: a crash elsewhere in the game's native code, an empty battery or stopping it from Xcode while it is in front count as well. Errors in the game's own code do not, they lead to the crash screen. It is active on iOS and Android; on a computer only with `-Dunciv.guard3D=true`. The rules are tested in `StartGuardTest`.

`NoveltyGuard` does the same for single new things that only exist on iOS, see [Device-pass-1-performance.md](Device-pass-1-performance.md). If one of them ended the game, nothing is held against 3D.

Before anything is made, `DeviceNeeds` compares the device's limits with what the map needs beyond the promises of GLES 2 (vertex textures above all). If something is missing, the message names it. The benchmark's text lists each as met or not.
Frame buffers are always left with `finally`. New GPU objects are made before old ones are freed. `Map3DScene.owned` lists what to free, also if the constructor fails halfway.

Automation (AutoPlay) changes the game on a thread of its own. Meanwhile the map keeps its last state (`isUpdateDue`), and an exception from reading while something changes is tried again up to 30 times.

To test: Options > Debug > "Break the 3D map" before loading a game (shaders do not compile, also when the quality changes) and "Break the 3D map while it runs" (in the middle of a frame).

## First device run: checklist

Nothing has to be switched on. Start with a small map, then a large one. Keep the device log.

1. **Shaders under MetalANGLE.** If a message says that the 3D map does not work, a shader did not compile or the device lacks something. Look in the log for
   `Cannot start the 3D map, falling back to 2D`; the shader's name and the compiler's message follow. Send that text. If the game closes instead, send the crash log. The next start must show the flat map and say why; then try Options > Display > "Try 3D again".
2. **Terrain:** hills and mountains stand up (vertex texture reads work). If everything is flat or all parchment, they do not.
3. **Opening a game:** time it from the tap on Resume until the map appears, and until nothing grows any more, on a small and a huge map. The sim has about 4 and 8 s for the huge one just after starting, 1.5 and 5 s later on.
4. **Frame rate:** Options > Advanced > "Full benchmark", then send the file ([Benchmark.md](Benchmark.md)); or, shorter, Options > Display > "Run benchmark", then "Copy results", and send the text. iOS is set to 120 frames a second (`IOSLauncher`), so a frame may take 8.3 ms on an iPhone Pro and 16.7 on others. All figures in this document come from a software renderer and say nothing about a phone's speed.
5. **Edge to edge:** the map is drawn under the notch and the home bar by default ("Extend to fullscreen"), which was 10 to 35% more work per frame in the software renderer. Run the benchmark with it on and off. Nothing to be read or tapped may be under the notch or the home bar, in both orientations.
6. **Heat and battery** after 15 minutes of play, once in Balanced and once in Economy. Untouched, the map must come to rest after about 20 seconds; a phone that stays warm then points to something that keeps drawing.
7. **Memory:** stopping the game from Xcode twice while it is in front sets the quality to Economy (`StartGuard`), so check the quality before measuring. End 20 turns on a large map, visit a few cities, go to the background and back; watch for slowdowns, restarts or a return to the flat map. Xcode's memory gauge tells more than the benchmark, whose figure is computed.
8. **Flicker** where borders, roads or shorelines meet the ground, mainly zoomed out: the 16 bit depth buffer is too coarse.
9. **Touch:** the ground stays under the finger while dragging; pinch zooms smoothly; a tap picks the tile under the finger, also near the top of the screen and on hills.
10. **Shadows and woods:** trees and houses have soft shadows to their right (an alpha-only texture works), and trees make way when a unit enters a wood.
11. **Lines and numbers:** the dashes around a bomber's reach are smooth, and the numbers of the yields lens can be read, also in Economy, which draws them at 0.75 of the resolution.

**If 3D misbehaves:** untick Options > Display > "3D map", also from the main menu. If the game cannot be reached to do so, set `"map3d": false` in `GameSettings.json` (deleting that file resets all settings, and so switches 3D on again).

To rehearse the fall-back anywhere: Options > Debug > "Break the 3D map", then load a game, or switch 3D off and on. The map must stay 2D and playable, and the message must appear.

**The ring around the chosen tile** is painted on the ground (`PAINT`), unless something would hide it (houses, woods) or the ground is steep, where a painted line is drawn out into broad white shards. Then it is a line on top of everything instead, never both (`Map3DView.needsRaisedRing`, `BillboardBatch.addLoop`). It follows the ground in 36 steps, smoothed. It is a sign for the player and not a thing in the world, so neither dusk nor blank paper covers it: whatever is put into the batch with `BillboardBatch.SIGN` added to `towardsEye` is drawn that way.

**Hatching** of the settler lens ("not allowed") stays on level ground (`g_level` in `PAINT`) and off mountains, where nobody expects a city. On steep faces it was drawn out into long dark streaks. Top: before, bottom: now.

![Settler lens beside mountains](screenshots/3d-world/settler-lens-mountain.jpg)

**Blank paper** (`paper` in the shaders) has one small pattern, which from afar was seen to repeat. Two channels of it now come, go and turn from light to dark in waves much longer than the pattern (`u_lap`: whole waves around the world, so there is no seam). It costs no further texture reads.

Top: before, bottom: after, 1179x2556. None of these depended on density or on `mediump`; they show in the sim too. Fragment shaders calculate in `highp` wherever the GPU has it, and ask for `mediump` only for what is read from 8-bit textures.

![Ring, rock and paper](screenshots/3d-world/ring-rock-paper.jpg)

## A phone has three pixels to a point

The sim usually has one or two. Whatever decides by real pixels then does something on a phone that nobody has looked at or measured. That was so for the details of buildings (found by the first benchmark in the iOS simulator): they were shown from 62 real pixels per unit on, which is zoom 1.2 on an iPhone 16 and never in a sim with one pixel to a point.

**Now** (`Map3DScene.chooseDetailed`) points decide (`Map3DCamera.pointsPerUnit`, for a screen whose shorter side has 393): from 42 a unit in Balanced, about zoom 2.5 in landscape and 2.3 upright, and from 37 in Full, about zoom 2.25 and 1.9. Only the chunks nearest to the middle get them, up to 250,000 triangles in Balanced and 360,000 in Full; the first one in any case. Economy never has them. Pictures that are taken once (city screen) have no limit.

**One comes through the other.** Houses do not change all at once: for 0.35 s both kinds are drawn, each only in the pixels where the other is not (`Chunk.detail`, `buildingFading`). That is a shader of its own, as leaving out pixels makes a shader slower for all of them on a phone. While it lasts it costs about 3 draw calls and 6% more triangles. Pictures that are taken once, and chunks that were not in view the frame before, change at once. Economy has only the simple kind. Left as it was, right as it is now:

![Houses get their details](screenshots/3d-world/house-details.gif)

**When can it be seen?** [Simple on the left, detailed on the right](screenshots/3d-world/detail-simple-and-full-3x.jpg), at 3x, zoom 1.4, 2.0, 2.6 and 3.5; a house is 10, 13, 17 and 23 points wide, or 29, 40, 52 and 70 pixels. At 10 points there is no difference to be seen, at 13 a hint of windows, at 17 houses without them look plain. [Where detailed chunks meet simple ones](screenshots/3d-world/detail-balanced-3x.jpg) nothing gives it away. That is one person's judgement on enlarged screenshots, not on a phone.

New York, T281, landscape, thousands of triangles, buildings / all:

| Zoom | 1x before | 3x before | now, both |
|---|---|---|---|
| Balanced 1.4 | 228 / 1,059 | 851 / 1,682 | 228 / 1,059 |
| Balanced 2.0 | 177 / 844 | 668 / 1,335 | 177 / 844 |
| Balanced 2.6 | 146 / 737 | 550 / 1,141 | 337 / 928 |
| Balanced 3.5 | 125 / 594 | 473 / 942 | 309 / 778 |
| Full 2.0 | 177 / 942 | 668 / 1,433 | 177 / 942 |
| Full 2.4 | | | 420 / 1,131 |
| Full 3.5 | | | 390 / 971 |

The benchmark at the size of an iPhone 16 Pro, 3x, Balanced, thousands of triangles, before (measured by the benchmark session) and after: `late-near` 1,339 -> 847 in landscape, 1,115 -> 861 upright; `late-zoom` 1,475 -> 937 and 1,144 -> 743; `late-middle` upright 1,602 -> 1,042. Full after: `late-near` 974 and 1,066, `late-zoom` 997 and 788. All within the limits that were set at 1x.

**All else that reads real pixels:**

| What | On a phone with 3x |
|---|---|
| Buffer the scene is drawn into (`obtainSmallBuffer`), also for the still picture of a city, which takes the place of the other | 9 times the pixels of 1x. On an iPhone 16 Pro (2622 x 1206), 8 bytes a pixel: 24.1 MB, 13.6 MB in Economy (0.75 of each side) |
| Lines on roads (`LINES_FROM`) | shown from farther away. Intended: they are left out only where they would flicker. Costs nothing |
| Smoothing of edges (`u_pixel`), vignette and haze (`u_view`) | by the size of the buffer, look the same |
| Picture of the minimap | sharper, up to `MAX_PIXELS` a side |
| Textures | the graphics chip picks finer mipmaps. No more memory, as all are loaded |

**The same everywhere:** shadow map (2048 x 1536, 24.0 MB, Full only), fog and paint (by the size of the world), chunks in view, distant chunks, coarse view, crowds, detailed units and names (by zoom), plates, badges, flags and signs (units of the stage), borders, arrows, smoke and sparks (units of the world). There is no line or point width given in pixels.

Textures and buffers of the 3D map on an iPhone 16 Pro: Economy 35.5, Balanced 46.1, Full 70.1 MB. What iOS keeps for showing the picture comes on top and was not measured: 12.1 MB for each of its buffers, if they have 4 bytes a pixel.

## Memory outside of Java

Checked on 25 December 2026 because the simulator's footprint grew by some 90 MB with every benchmark run. How: in the sim, `Gdx.gl20` and `Gdx2DPixmap` replaced by ones that write down where each object was made, then loading games, going to the menu, turns, city screens, other qualities, 3D off and on, other window sizes, each several times.

**Everything of the 3D map belongs to the scene** (`Map3DScene.own`), of which there is one at a time. It stays while its game does, also in the main menu, where `trimMemory` gives back what can be made again. `obtain` for another game, turning 3D off and a failure call `release`, and then nothing was left: no texture, buffer, frame buffer, program, shader or pixmap. A `Map3DView` is made anew each turn and has nothing of that kind.

| Made where | How much | Freed where |
|---|---|---|
| Meshes of the chunks: `MeshWriter.toMesh` for ground, plants, small things, buildings, roads, borders | up to 48 MB on the GPU, and libGDX's copies | `Chunk.free`, `ChunkScenery.dispose`, the jobs in `Map3DScene`; unfinished ones in `TileDecorator.abandon` |
| `FarMeshes`, `Mesh` for each block | within the 48 MB | `freeUnseen`, `clear`, from `dispose` too |
| `MeshWriter.refill`: sprites, shadows, signs, yields, animals, field works, movers, atmosphere, fumes, arrows; `RangeRings` | small | the old one when it has to grow, the last one with its owner |
| `Crowd`, `UnitModels` and their `PackedModel`s | a few MB | with the scene; close-up models also when unused |
| `FogTexture`, `TilePaintTexture`, `LandPicture`, `ShadowMask`: texture and pixmap | 1.0, 0.1, 0.3 and 8 MB of pixmaps on a huge map | with the scene |
| Ground, water, buildings, unit surface, detail, effects | 22 MB with mipmaps (Balanced) | with the scene; pixmaps after the upload |
| `obtainSmallBuffer` | see above | when its size changes, in `trim`, with the scene |
| `ShadowMap` (Full) | 24 MB | when the quality changes, with the scene |
| `FlagTexture`: buffer and a batch for a moment | small | when nations change, with the scene; the batch at once |
| `Map3DShaders`, 10 to 25 programs | small | when the quality changes, with the scene |
| `StillView`: fires and soot | small | with the city screen; the picture is the scene's buffer |
| `MapPreloader`: pictures read ahead | 22 MB for a moment | when made into textures, the others in `forget` |
| `MinimapPicture`, `MapVeilLayer` (flat map) | 0.1 to 1 MB | with the world screen |

`NothingLeftTest` makes a scene in each quality and fails if anything is left after `release`.

**What did leak was the font**, since upstream: `Fonts.resetFont` runs whenever a game is loaded or the menu opens, and dropped the old font without freeing it. A page takes 4 MB of native memory and 5.3 MB on the GPU, and there were 5 pages more after each menu and load. They are now freed as soon as no screen writes with them any more (`FontPages`), which the garbage collector tells. With the menu and four loads, textures now stay at 25. Whether RoboVM's collector is as quick has to be seen there.

**Kept on purpose:** one pixmap of 16 MB, the atlas from which symbols are copied into the font (`TextureData.getReadonlyPixmap`, upstream).

## Close-ups

`Map3DView.startCloseUp` takes the camera low and near to a tile, or to one wonder in a city, and slowly part of the way around it for 9 seconds; `endCloseUp` brings it back. A new wonder is aimed at once its city has been built anew, as nobody knows before where it will stand. For a wonder the direction is also chosen so that nothing high stands right behind or before it, above all where the camera comes to rest (`inLine`). That reckons with the slant from above, by which what is further back appears higher up, and with the angle at which a wonder beside the middle of the view is seen. In landscape the place stands in the middle of what the card leaves free (`aside`), whatever the height of its hill.
Units, borders, highlights, target marks and arrows are hidden meanwhile. The camera comes from the south if it can, else from the direction where the least mountain and wood is in the way (`clearestDirection`). [Example](screenshots/3d-world/wonder-close-up.jpg): a mountain south of the city, seen from the usual view and in the close-up.
The reward cards for wonders, natural wonders and new or captured cities use it on screens wider than high, with the card at the right. Labels are hidden meanwhile.
Only then does the camera turn (`yaw`). Picking and dragging assume it does not, so a popup must be in front.

World wonders are models named `wonder/...` in `Buildings.bin`. `Map3DTests` checks that the list is complete.

## Known gaps

- **Not run by us on a device or the iOS simulator**, although it is the default. Only the static RoboVM gate was run. See the checklist above.
- Sprites do not play attack frames in 3D; models do.
- Every unit of the base ruleset has a model; `Map3DTests` checks it. Units of mods fall back to the unit they replace, then to sprites.
- Aircraft over their base cannot be tapped, only their city or carrier.
- **Capitals** (`CityBuilder.precinct`): the palace stands on a podium in a place of its own, free to all sides, with a pale forecourt edged in the nation's colours, which also run along the main street, and a high banner on the roof. Its roofs are painted in a colour of the nation, or in gold if both are grey or much like the roofs of the people (`CityBuilder.royalColour`; imperial yellow in China). Towers before it stay low, those beside it below its roof, and the name of the city hangs higher than over other cities.
- **Names of buildings** (`BuildingNames`): a tap on a wonder, palace or public building tells its name, on the map (from zoom 0.9) and in the city screen, whose list of buildings points at them too. `CityLife.places` knows where they stand. What a finger meets is found by the faces of the models as they are drawn, the nearest to the viewer first (`BuildingPlace.touch`); only beside everything the closest within about 9 pt. Houses without a name count too (`CityLife.solids`): a finger on one of them names nothing, and never what is behind it. The name stands above the roof on a short stem, which grows as far as is needed to keep other buildings with a name clear, or below, right or left of the building where it would cover the buttons of the map, or the chips or the switch of the city screen (`BuildingTag.findRoom`). On the map it may lie over the name of its city, which is dimmed to 30% for as long (`CityButton.isDimmed`) and never moved for it. More than one name means that one model stands for several buildings of a kind, the oldest first: "Library + Public School" (`CityBuilder.CIVIC`). The flags of units keep clear of a palace. Of others' cities only wonders and the palace are named. A city shows its last four wonders, all of up to four national wonders, and up to 8 other public buildings as far as there is room; the list in the city screen marks those with the sign of the city view. Whatever else is chosen there gets a place at the cost of another one (`Map3DScene.wish`), until the game is loaded again; for a wonder the oldest of those shown makes room.
- **Mods** (`ModCitiesTest`, with two small mods of our own in `tests/ruleset-mods`; no others have been tried): a building in place of another one has its model and its own name; buildings nobody has a model for are left out, and choosing them only opens their card. Nations have the style their mod gives them if it is known here, else Mediterranean cities; grey or black ones get gilded palaces.
- **Wonders at the water** (`CityPlan.wonderSites`): one whose usual place is in a river or the sea moves to the nearest dry one, else to any behind the palace, if need be a little smaller, or stands on a quay if there is none.
- **Memory of cities:** about 0.9 MB of meshes for a large one, three quarters of it for the view from nearby. Economy does not build that part. If all that is in view exceeds `MESH_BUDGET_BYTES` from high above, it is given up (`ChunkScenery.giveUpDetails`) until the map is seen from nearby again.
- **Wonders stand out** ([all 40 among towers](screenshots/3d-buildings/wonders-in-modern-cities.jpg)): they are drawn larger and higher than modelled (`Wonders.SCALE`, `loft`), with open ground before them, and the town steps down around each (`CityBuilder.skyline`): no house is higher than three quarters of the highest wonder, and near one hardly half as high as it is. Low ones, such as Stonehenge, are not the highest of a modern city; its towers stand further off then.
- World wonders: all 40 have a model, and so have the 12 national wonders (`CityBuilder.NATIONAL`, at most four more public buildings per city). A city shows the last four built.
- Models and sprites are loaded from the base game only; mods cannot add 3D models yet.
- The city screen shows a still picture of the city in 3D (`StillView`, see [City-screen.md](City-screen.md)), the main menu a photograph of the 3D world made beforehand (`ExtraImages/Menu3D-*.jpg`). Only the map editor is all 2D.
- After Android loses its GL context, generated textures would be blank until the world is reloaded. iOS keeps its context.

## Phases

1. **Terrain** (done): terrain, water, fog, camera, picking, sprites and flags so the game is playable.
2. **Billboards to props** (done for the base rulesets): replace the remaining sprite improvements, resources and natural wonders with low-poly props.
3. **Models**: early units first (Warrior, Settler, Scout, Worker, Archer), then by era.
4. **Animation**: attack, hit, death and animals are done; so are smoke, birds and small life.
5. **Lighting polish**: cheap shadows, colour grading and the shadows of clouds are done.
