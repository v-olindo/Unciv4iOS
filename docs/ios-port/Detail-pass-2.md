# Detail pass 2

What [pass 1](Detail-pass-1.md) had left weak, worst first by what is seen in the first minutes of a game. And the owner, on the mountains: they "look like copy and pasted peaks, instead of mountain ranges with prominent peaks"; neighbouring ones "should blend together".

Pictures: `screenshots/detail-pass/`, before above and after below, same camera, 2622 x 1206, Balanced. "Before" is the game before pass 1, except for the two of ranges, where only the shape of the mountains differs. All judged in the simulator on Linux. **None of it has been seen on a phone.**

## What was wrong and what changed

| | Before | Now |
|---|---|---|
| Mountains ([range](screenshots/detail-pass/mountain-range.jpg), [massif](screenshots/detail-pass/mountain-massif.jpg), [small group](screenshots/detail-pass/mountains-hills.jpg)) | A cone in the middle of every tile, all about as high. Each faded out towards the edge of its own hexagon, so that linked ones sank to a third half way | One crest across all tiles of a range, a great summit every few tiles, lower shoulders, valleys between crests, ribs down the sides. Snow starts a little lower |
| Ground floors, of all cultures and eras ([eight towns now](screenshots/detail-pass/towns-of-eight-nations.jpg)) | The picture of the wall was drawn out down to the foundations: doors, shops and windows stood more than half in the ground | They end at the ground |
| Oldest houses ([picture](screenshots/detail-pass/first-town.jpg)) | Thatch in the colours of roof tiles, thin eaves, walls whose rain streaks looked like boards, two of three sides without door or window | Straw with thick eaves, plaster that has come off in places, doors under lintels, shutters, wood and jars by the wall |
| House fronts | Always away from the sun, and nearly black | Some light from the ground in front |
| Palace | Neon roofs and carpets | The nation's colours, bleached |
| Smoke | Grey flowers | Soft puffs |
| Grass, reeds, flowers | Single stems, diamonds on sticks | Clumps, as pictures. They [grow in](screenshots/detail-pass/zoom-to-first-town.gif) while the player comes nearer; from above they would be specks |
| Vines, cotton, dyes, spices | Bushes with balls | Leaves with small bunches |
| Hill rims, rock on slopes | Blurred | The pattern of cliffs, twice as fine |
| Animals ([picture](screenshots/detail-pass/animals.jpg)) | Tubes on sticks | Chest, belly and rump, legs with a joint, muzzles, cattle with patches. The least of these gains |

Going out to the [strategic view](screenshots/detail-pass/out-to-strategic-view.gif), which pass 1 had not filmed: woods and mountains stay as they are while names, borders and territory change over.

<!-- numbers -->

## What still looks weak, worst first

1. **Balanced has no real shadows.** See above.
2. **Animals** are better shaped but still smooth and small. More would need pictures of them, from several sides and in several poses.
3. **Fields and paddocks** at the edge of a town are flat patches with straight edges.
4. **Mountains close up**: ribs are only as fine as the mesh, 8 steps from the middle of a tile to its corner. No summit can be higher than 2 units, or the search for the tile under a finger would have to change; so great summits stand out by their snow more than by their height.
5. **Later houses** got their doors back, but still have the shapes they had.
6. **Trees repeat**, one shape less than after pass 1.
7. **Economy** has the new shapes, but not the ragged edges between kinds of land.

## For the merge

- `TerrainField.kt`: mountains (`Massif`), the blend in `sampleNature`; hills and everything roads depend on are as they were
- `Map3DShaders.kt`: `PROP_VERTEX` (`v_fruit`, `u_meadow`), rock and snow line in the land part of `TERRAIN_FRAGMENT`; `BuildingShader.kt`: the last lines
- `Map3DScene.kt`: one uniform and two constants. `Fauna.kt`: `draw`. `CityBuilder.kt`: `put`, `precinct`. `Map3DTextures.kt`: `drawPuff`
- Made again: `Trees.png`, `TreePictures.kt`, `Buildings.png`, `Buildings.bin`
- Not touched: outlines, units and how they move, frame pacing, buffers, interface
