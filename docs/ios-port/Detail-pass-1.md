# Detail pass 1

The owner, after the first run on an iPhone 16 Pro: "Everything looks a bit too blocky and without detail." Halfway through: the trees "look a bit blocky and N64 graphic-like".

Pictures: `screenshots/detail-pass/`, each pair before above and after below, same camera, 2622 x 1206, Balanced. Everything here was judged in the simulator on Linux. **None of it has been seen on a phone.**

## What the phone was showing

The default is *Balanced*. It has textures of the ground, baked soft shadows, tone curve and smoothed edges, but no shadow map: real shadows are in *Full* only. So the shadows seen were discs and soft stripes. That is still so.

## What was wrong and what changed

| | Before | Now |
|---|---|---|
| Trees, palms, bushes ([one to one](screenshots/detail-pass/trees-one-to-one.jpg), [woods](screenshots/detail-pass/forest-jungle-palms.jpg)) | Lumps of 30 to 170 triangles with a streaky pattern, palms of six flat paddles, firs of three cones | 32 trees modelled leaf by leaf in Blender and photographed as the player sees them, in the game's sun; two triangles each. Tints and sizes vary. They bend in the [wind](screenshots/detail-pass/wind-in-trees.gif), sink out of the way of units and carry snow, as before |
| A camera that goes around a city, and shadows in Full | | The pictures turn to whoever looks, also to the sun, so [both](screenshots/detail-pass/camera-around-a-city.jpg) [work](screenshots/detail-pass/full-shadows.jpg), and shadows have gaps between the leaves |
| Edges between grass, plains, desert and snow ([picture](screenshots/detail-pass/plains-desert.jpg)) | Wide blurred gradients | Tongues and patches, decided for each pixel from noise that was read anyway |
| Sand ([picture](screenshots/detail-pass/oasis.jpg)) | Looked like the grain of wood | Fine ripples that come and go on low dunes |
| Rock and mountains ([picture](screenshots/detail-pass/mountains-hills.jpg)) | A net of round cells, cones with round tops | Ribs, layers and cracks. (The picture is of pass 2, where mountains became ranges.) |
| Hills | A brown ring around each | Grass climbs the sides, rock comes out where it is steep. Their shape is the same: roads and railways depend on it (`WorksTest`) |
| Loose stones | Plain grey lumps of five sides | Broken shapes with a pattern of stone, dark at the foot |
| Vines and other shrubs | Bushes with six balls | Leafy bushes with small fruit half hidden in them |
| Colours | Neon grass, wheat and nation colours | Paler meadows and fields; roofs and banners of nations look dyed |
| Land not yet explored | A plain wash | Faint ink lines, as on an old map |
| Picture of the main menu | Old look | Taken again |

## What it costs

`scripts/benchmark.sh landscape all`, before (aa82cccb) and after (1a6025df). Draw calls, shader switches and texture bindings changed by 1% at most.

<!-- bench -->
| Scene | Triangles, thousands: Economy | Balanced | Full |
|---|---|---|---|
| `early` | 184 → 142 (-23%) | 372 → 285 (-24%) | 484 → 373 (-23%) |
| `late-open` | 784 → 770 (-2%) | 941 → 893 (-5%) | 1404 → 1342 (-4%) |
| `late-far` | 724 → 663 (-8%) | 797 → 725 (-9%) | 1394 → 1250 (-10%) |
| `late-middle` | 930 → 906 (-3%) | 1183 → 1086 (-8%) | 1726 → 1600 (-7%) |
| `late-near` | 726 → 696 (-4%) | 932 → 900 (-3%) | 1740 → 1673 (-4%) |
| `late-zoom` | 794 → 758 (-5%) | 937 → 890 (-5%) | 1446 → 1385 (-4%) |
| `turn-281` | 771 → 757 (-2%) | 929 → 881 (-5%) | 1381 → 1318 (-5%) |
| `turn-282` | 815 → 801 (-2%) | 977 → 930 (-5%) | 1457 → 1394 (-4%) |
| `strike` | 797 → 786 (-1%) | 993 → 950 (-4%) | 1486 → 1433 (-4%) |
| `stress` | 407 → 278 (-32%) | 790 → 492 (-38%) | 1114 → 733 (-34%) |
<!-- /bench -->

Most in any scene, before and after: textures 23.4 and 26.1 MB in Economy, 30.1 and 32.8 in Balanced (warning at 35), 54.1 and 56.8 in Full; draw calls 186, 186 and 312, the same as before; meshes 48 MB, the same.

`scripts/preflight.sh` of 1a6025df: 1,768 unit tests, none failed but one in `LocalModTransferServerTest`, which depends on the machine; RoboVM check, both orientations in all qualities without a warning, and the check for leaks passed. The shader check failed for want of `glslangValidator`; once that was installed, all 64 shaders passed both compilers. Budgets were not changed.

Meshes stay below their own limit of 48 MB. Where few chunks are in view they take more or less the same: a vertex of scenery has 24 bytes instead of 20, but there are fewer of them.

**Paid for by**

- two triangles for a tree instead of 30 or more, near and far;
- triangles of still scenery that face away from the player, which are drawn only when the camera goes around something;
- level land, most of what is on the screen, whose shader no longer works out beaches, river banks, cliffs and the snow line.

**Not known:** time per frame on the phone. In software rendering five views took 255.6 ms on average before and 239.8 after (two runs each; single views differ by up to 15% between runs, so this only says that it is not slower there). Pictures of trees have empty places that are discarded pixel by pixel, about half of each sheet, and a phone cannot skip what lies hidden behind them. The solid crowns did that too, over a smaller area. If the frame rate in a jungle close up is lower than elsewhere, look here first.

## What still looks weak, worst first

As of this pass. Most of it was taken up in [Detail-pass-2.md](Detail-pass-2.md).

1. **Animals** are small shapes of few polygons, and there was no time for them. In early views they take 20,000 triangles, so better ones need not cost more.
2. **Balanced has no real shadows**, only baked discs and stripes. The pictures of trees hide it well, buildings less so.
3. **Buildings** have only changed in colour. Close up, small houses are still boxes with a texture, and palaces look like toys on their platforms.
4. **Rock in close views** gets blurred where a slope is neither steep nor level, as on the rims of hills. Mountains show some vertical folds.
5. **Grass close up** is a texture with a few tufts. The triangles saved would pay for more of them.
6. **Trees repeat**: 11 broad-leaved shapes, two to four of the other kinds. At the closest zoom the largest get a little soft.
7. When the camera goes around a city, the light on the trees stays on their left as seen from there, for the seconds that takes.
8. **Economy** has the trees, but not the edges between kinds of land.

## For the merge

Files others may be working on:

- `Map3DShaders.kt`: `PROP_VERTEX`, `PROP_FRAGMENT`, `PROP_DEPTH_*`, the land part of `TERRAIN_FRAGMENT`, `paper`, `terrain()` (the define `IS_LEVEL`)
- `Map3DScene.kt`: the texture `trees` (unit 7 once the ground is drawn), `turnSheets`, drawing of `props` and `details`
- `PropBuilder.kt`: trees, stones, a vertex of 6 floats (`a_sheet`); `MeshWriter.kt`: `outerTriangle`, `triangleFacing`
- `BuildingShader.kt`: one line, paler fields. `TerrainField.kt`: rock and height of mountains only
- Not touched: outlines, `HexGrid3D`, movement of units, frame pacing, buffers, interface

New: `Terrain3D/Trees.png`, `TreePictures.kt` (generated), `tools/terrain3d/make_trees.py`.
