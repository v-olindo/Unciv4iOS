# Detail pass 2

What [pass 1](Detail-pass-1.md) had left weak, worst first by what is seen in the first minutes of a game. And the owner, on the mountains: they "look like copy and pasted peaks, instead of mountain ranges with prominent peaks"; neighbouring ones "should blend together".

Pictures: `screenshots/detail-pass/`, before above and after below, same camera, 2622 x 1206, Balanced. "Before" is the game before pass 1, except for ranges, massif and the lone mountain, where only the mountains differ. Those with three parts show the first attempt of this pass in the middle. All judged in the simulator on Linux. **None of it has been seen on a phone.**

## What was wrong and what changed

| | Before | Now |
|---|---|---|
| Mountains ([range](screenshots/detail-pass/mountain-range.jpg), [close](screenshots/detail-pass/mountain-range-close.jpg), [alone and by hills](screenshots/detail-pass/mountain-alone-and-by-hills.jpg), [massif](screenshots/detail-pass/mountain-massif.jpg), [small group](screenshots/detail-pass/mountains-hills.jpg), [in Full](screenshots/detail-pass/mountains-full-shadows.jpg)) | A cone in the middle of every tile, all about as high. Each faded out towards the edge of its own hexagon, so that linked ones sank to a third half way | One range with a crest across all its tiles. On every tile a sharp summit at least as high as before, every few tiles a great one a fifth higher, saddles and side valleys between them, dark gullies, snow on all |
| Ground floors, of all cultures and eras ([eight towns now](screenshots/detail-pass/towns-of-eight-nations.jpg)) | The picture of the wall was drawn out down to the foundations: doors, shops and windows stood more than half in the ground | They end at the ground |
| Oldest houses ([picture](screenshots/detail-pass/first-town.jpg)) | Thatch in the colours of roof tiles, thin eaves, walls whose rain streaks looked like boards, two of three sides without door or window | Straw with thick eaves, plaster that has come off in places, doors under lintels, shutters, wood and jars by the wall |
| House fronts | Always away from the sun, and nearly black | Some light from the ground in front |
| Fields and gardens around towns ([picture](screenshots/detail-pass/fields-of-a-town.jpg)) | Rectangles cut with a ruler | Crooked, and run out into the grass |
| Palace | Neon roofs and carpets | The nation's colours, bleached |
| Smoke | Grey flowers | Soft puffs |
| Grass, reeds, flowers | Single stems, diamonds on sticks | Clumps, as pictures. They [grow in](screenshots/detail-pass/zoom-to-first-town.gif) while the player comes nearer; from above they would be specks |
| Vines, cotton, dyes, spices | Bushes with balls | Leaves with small bunches |
| Rock, on mountains and hill rims | Soft contour lines and blotches that looked smeared | Broken faces and layers with sharp edges, grey |
| Animals ([picture](screenshots/detail-pass/animals.jpg)) | Tubes on sticks, orange, all alike; deer and horses with the necks of giraffes | Chest, belly and rump, legs with a joint, muzzles; natural coats, cattle with patches, dark, brown and pale ones in a herd |

Going out to the [strategic view](screenshots/detail-pass/out-to-strategic-view.gif), which pass 1 had not filmed: woods and mountains stay as they are while names, borders and territory change over.

## The mountains took two attempts

The first joined them into ranges, but made most of them low and round, with little snow, in the old smeared rock. They no longer looked impassable at a glance. The orchestrator's review said so, and it was right: the picture in the middle is worse than the one above it. What helped: a summit for each tile, faces with edges instead of cones, more room above (2.7 units instead of 2.2), and new rock. They were judged by eye; no photographs were compared.

Natural wonders among them were raised as well, or Fuji would have been a dwarf. They keep their old smooth surface.

## What it costs

`scripts/benchmark.sh landscape all`, from before pass 1 (aa82cccb) to now (78d454f, with the work of the other branches merged). Budgets were not changed.

| Scene | Triangles, thousands: Economy | Balanced | Full |
|---|---|---|---|
| `early` | 184 → 151 (-18%) | 372 → 297 (-20%) | 484 → 422 (-13%) |
| `late-open` | 784 → 769 (-2%) | 941 → 890 (-5%) | 1404 → 1337 (-5%) |
| `late-far` | 724 → 685 (-5%) | 797 → 752 (-6%) | 1394 → 1303 (-7%) |
| `late-middle` | 930 → 910 (-2%) | 1183 → 1097 (-7%) | 1726 → 1619 (-6%) |
| `late-near` | 726 → 703 (-3%) | 932 → 892 (-4%) | 1740 → 1682 (-3%) |
| `late-zoom` | 794 → 766 (-4%) | 937 → 884 (-6%) | 1446 → 1385 (-4%) |
| `turn-281` | 771 → 757 (-2%) | 929 → 879 (-5%) | 1381 → 1315 (-5%) |
| `turn-282` | 815 → 802 (-2%) | 977 → 927 (-5%) | 1457 → 1392 (-4%) |
| `strike` | 797 → 793 (-1%) | 993 → 958 (-3%) | 1486 → 1448 (-3%) |
| `stress` | 407 → 337 (-17%) | 790 → 552 (-30%) | 1114 → 872 (-22%) |

Most in any scene, before and after: textures 23.4 and 26.1 MB in Economy, 30.1 and 32.8 in Balanced (warning at 35), 54.1 and 56.8 in Full; draw calls 186 and 200, 186 and 198, 312 and 315; meshes 48 MB, the same. Pass 2 adds no texture. Animals take 5% more triangles than before (7,332 instead of 6,980 with all kinds in view), a detailed house 14 to 64 more.

`scripts/preflight.sh` of 78d454f, all qualities, after `clean`: READY, no warnings. 1,802 unit tests, none failed but one in `LocalModTransferServerTest`, which depends on the machine; RoboVM check; both orientations; no leaks; all 64 shaders.

The higher mountains first raised the draw calls of `late-zoom` to 225 (warning at 203): chunks below the edge of the view were kept in case a peak reaches into it, with a margin as if the camera looked down at 45 degrees. It follows the real angle now (`Map3DCamera.peakReach`), and there are 198. That is still 16 more than before all of this (182). 6 of them were there in the run before the new mountains; the other 10 came with those or with the branches merged at the same time, and were not traced.

**Not known:** time per frame on the phone.

## Can Balanced afford real shadows?

**No, not as they are.** The path of Full was measured, no default was changed.

- One more pass of 2048 x 1536, as many pixels as the whole screen of an iPhone 16 Pro (3.1 million), and 4 more readings of a texture for each lit pixel.
- 24 MB for the map and its depth. Balanced would hold 41.8 MB in an early game, 48.6 in a late one and 56.8 at most. Its budget fails at 39.
- In the worst frames Full, which also has more detailed units, draws 422,000 triangles in an early game and 1,303,000 to 1,678,000 in late ones. Balanced fails at 475,000 and at 1,006,250 to 1,488,750. All five late scenes would fail by triangles, and `early`, four of the late scenes and `stress` by draw calls.

Software rendering, milliseconds per frame, mean of two runs. On a phone pixels cost far less and passes and memory more, so this ranks the parts and does not predict anything:

| View | Balanced | Full, at rest | Full, shadows drawn anew |
|---|---|---|---|
| Early city, zoom 1.6 | 246 | 250 (+2%) | 301 (+23%) |
| Woods, zoom 1.6 | 197 | 223 (+13%) | 259 (+31%) |
| Late city, zoom 1.3 | 408 | 426 (+4%) | 490 (+20%) |
| Late, zoom 0.7 | 318 | 332 (+4%) | 411 (+29%) |

They are drawn anew every other frame while a unit moves, and whenever the view has moved by more than the margin of 9% or something is built. So the cost comes just when the map has to be smooth.

What could fit, not built or measured: a map of 1024 x 1024 with 16 bits of depth, about 6 MB, only when zoomed in, with buildings, trees and mountains but not the ground and units. That needs a budget of its own, and first the times of Full on the phone.

## What still looks weak, worst first

1. **Balanced has no real shadows.** See above.
2. **Animals** are better shaped but still smooth and small. More would need pictures of them, from several sides and in several poses.
3. **Orchards and paddocks** at the edge of a town stand in stiff rows and frames.
4. **Natural wonders** look smooth and plain beside the new rock. On mountains, the pattern is drawn out a little where a slope is neither steep nor level.
5. **Later houses** got their doors back, but still have the shapes they had.
6. **Trees repeat**, one shape less than after pass 1.
7. **Economy** has the new shapes, but not the ragged edges between kinds of land.

## For the merge

- `TerrainField.kt`: mountains (`Massif`), the blend in `sampleNature`; hills and everything roads depend on are as they were
- `Map3DShaders.kt`: `PROP_VERTEX` (`v_fruit`, `u_meadow`), rock and snow line in the land part of `TERRAIN_FRAGMENT`; `BuildingShader.kt`: the last lines
- `Map3DScene.kt`: one uniform and two constants. `Fauna.kt`: `draw`. `CityBuilder.kt`: `put`, `precinct`. `Map3DTextures.kt`: `drawPuff`
- Made again: `Trees.png`, `TreePictures.kt`, `Buildings.png`, `Buildings.bin`
- Not touched: outlines, units and how they move, frame pacing, buffers, interface
