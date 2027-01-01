# PBR materials for buildings, streets and rails

**State:** the whole way works, from a JSON file to a building in the game: format, patches, baker, atlas, preview, shader, switch. Proven on one culture (Mediterranean, eras 0 to 3), earth roads and railways. What is weak is in "What is strong, what is weak".

![Rome at the closest zoom, drawn three times as large. Above before, below with materials](screenshots/pbr/rome.jpg)

Also: [the early town](screenshots/pbr/early-town.jpg), [earth road](screenshots/pbr/road.jpg), [rails](screenshots/pbr/rails.jpg), the closest [zoom](screenshots/pbr/rome-close.jpg) and the [usual one](screenshots/pbr/rome-default.jpg) as they are, [going around Rome](screenshots/pbr/rome-turning.gif), [all materials at three times of day](screenshots/pbr/materials.jpg).

What baking loses, modelled on the left, in the game's atlas on the right:

![Modelled and baked](screenshots/pbr/patches.jpg)

## From a JSON file to the game

```bash
python3 -m venv venv && venv/bin/pip install bpy numpy scipy pillow trimesh embreex astc-encoder-py
python3 tools/materials3d/validate.py [group]                  # the format, a second
venv/bin/python tools/materials3d/bake.py [id ...]             # models the patches in Blender and bakes them, some 10 s each; kept in build/materials3d
venv/bin/python tools/materials3d/preview.py sheet.jpg [id ...]            # sphere, wall, house, at three times of day
venv/bin/python tools/materials3d/preview.py --patch patch.jpg [id ...]    # the modelled patch beside what is left of it in the game
venv/bin/python tools/materials3d/atlas.py                     # MaterialsA.ktx, MaterialsB.ktx, Materials.txt: only materials that assign/*.json uses
venv/bin/python tools/buildings3d/build.py --models && venv/bin/python tools/buildings3d/build_works.py      # always after atlas.py: places may have moved
scripts/map3d-camera.sh spec.txt orders.txt                    # with the orders "materials on" and "materials off"
```

Merge conflicts in `.ktx`, `.bin` and `Materials.txt`: take either side and run the last three steps again.

| File | |
|---|---|
| `tools/materials3d/format.py` | format, names and parameters of patterns, validator |
| `patch.py`, `patterns/*.py` | geometry: stones, tiles, stalks, boards, laid as they are laid |
| `bake.py` | Blender: projects a patch onto a plane with Cycles, straight along its depth, at 4 times the atlas's size |
| `maps.py` | weathering from the baked height, slope and occlusion; packing; smaller copies |
| `atlas.py` | both textures and the table |
| `shade.py` | the game's shader in numpy, for previews |
| `tools/buildings3d/materials.py` | which face of a building gets which material: strip of `textures.py` -> role -> `assign/*.json` |
| `MaterialShader.kt`, `buildings/Materials.kt` | the game's side |

**A new pattern** is a function with `@pattern("name", rows, columns)` in `patterns/`, and a line in `PATTERNS`. It gets a `Patch` (`bed`, `stone`, `block`, `curved`, `strand`, and the layouts `courses` and `cells`) and measures in metres. Whatever reaches over an edge comes in again on the other side by itself.

**Another culture**: fill in its roles in `assign/<group>.json`. Fronts of houses (`wall`, `wall_ground`) need a pattern `front_...` (`patterns/fronts.py`), as windows and doors are part of them; without one they stay as they are. What has no material keeps its old look, also in the new shader.

## For the three material sessions: what differs from the format you were given

Write to `tools/materials3d/library/<group>/<id>.json` as planned. Then `python3 tools/materials3d/validate.py <group>` (no packages needed). Twelve examples that pass: `tools/materials3d/library/foundation/`.

| Changed | Why |
|---|---|
| `baseColor` is `{"linear": [r, g, b], "srgb": "#RRGGBB"}`; the validator checks that both say the same | most mistakes with colours are made here |
| new `secondColor` | what lies between the units: mortar, earth, ballast. It does not change with the colour of the house |
| `pattern.generator` names a **patch modelled in Blender**, `params` are its real measures in metres (table below) | the owner asked for modelled, not painted |
| `scaleMetres` is replaced by `pattern.enlarge` and `pattern.smallest` | see "How large things are": real bricks are smaller than a pixel |
| `weathering` is a list of `{kind, where, amount, color}` | rules the baker can carry out |
| `variation` may have a `palette` of other base colours | houses in one street differ: limewash in white, ochre, red |
| new `reference`: the entry of physicallybased.info it starts from | its values are in `tools/materials3d/reference.json` (CC0) |
| `eras` are numbers, 0 Ancient to 8 Future | as in `cultures.py` and the game |
| who uses what: `tools/materials3d/assign/<group>.json` | example: `assign/foundation.json` |

**`NEEDED-PATTERNS.md` entries describe the physical build-up**: unit sizes, laying pattern, joint width and depth, profiles, what overlaps what, how it is fixed, what breaks first. Each becomes a modelled patch. Copy `tools/materials3d/library/NEEDED-PATTERNS-template.md`. Before asking for a new one, see whether an existing one with other parameters does it: a patch costs memory, a material with other colours costs none.

## The format

```json
{
 "id": "med-tuff-ashlar",                     same as the file's name
 "name": "Tuff blocks in courses, opus quadratum (Servian wall)",
 "cultures": ["Mediterranean"],               ids of cultures.py, or "common"
 "eras": [0, 3],
 "baseColor": {"linear": [0.34, 0.245, 0.14], "srgb": "#9E8869"},
 "secondColor": {...},                        optional: joints, bedding
 "roughness": 0.92,                           0.05 to 1, perceptual (squared in the shader, as in glTF, Filament, Unreal)
 "metallic": 0,                               0 or 1, for what the base colour describes
 "reference": "Sand",                         optional
 "pattern": {"generator": "ashlar", "params": {"course": 0.59, ...}, "enlarge": 1.0, "smallest": 0.59},
 "weathering": [{"kind": "dirt", "where": "foot", "amount": 0.5, "color": {...}}],
 "variation": {"hue": 0.01, "saturation": 0.08, "value": 0.08, "roughness": 0.05, "palette": [{...}]},
 "uses": ["fortification", "wall"],
 "sources": ["https://..."],
 "notes": "where the numbers come from, and which are estimates"
}
```

**Colours** are those of a clean, dry surface without light or shade in it: no darkened joints, no sunny edges. Known anchors, linear: charcoal 0.02, basalt about 0.1, brick 0.26 / 0.10 / 0.06, grey card 0.18, sand 0.44 / 0.39 / 0.23, concrete 0.51, marble 0.83 / 0.79 / 0.75, snow 0.85. A photograph's sunny wall is usually brighter than its base colour.

**Metals**: the base colour is the clean metal's reflectance (`reference.json`). Rust, verdigris and paint are not metal: give them as `weathering` with their own colour. A roof of copper that has been green for a century is not a metal at all: `metallic: 0` with the colour of the patina.

**Dielectrics** reflect 4% head-on, whatever they are (index 1.5). `ior` is recorded; the shader does not tell 1.5 from 1.33.

**Weathering**, `kind`: dirt, moss, lichen, soot, patina, rust, limewashWear, wetness, bleaching, salt. `where`:

| `where` | is | done by |
|---|---|---|
| `foot` | the lowest metre of a wall | colour of the building's corners |
| `top` | below eaves and copings | the same |
| `north` | faces away from the sun | the same |
| `up`, `down` | surfaces that look up or down, in the small (top of a stone) and in the large | the patch and the corners |
| `cavity`, `edge` | joints and hollows; worn arrises | the patch, from its real geometry |
| `streaks`, `patches`, `everywhere` | rain marks; blots | the patch |

## How large things are

- A map unit is about 60 m, a storey (3 m) is 0.05 units and 32 texels of the atlas, so **1 m is 10.7 texels**.
- At the closest zoom of the game (3.5, iPhone 16 Pro) 1 m of a house is about **6 pixels** (computed: 281 pixels per map unit at the middle of the view, and houses are drawn 1.34 times as large). At the usual zoom it is 2.
- So a real course of bricks (7.5 cm) is half a pixel. What is smaller than some 30 cm can only be seen if it is drawn larger than it is. Today's textures do that already: their bricks are 30 cm high.

**The patch is modelled at real size. `enlarge` says how much larger it is laid onto the building.** `smallest` is the real size of what should be seen, in metres (height of a course, width of a tile), and the validator warns if it ends up below 2.5 texels. Keep it as low as that allows:

| | real | `enlarge` |
|---|---|---|
| ashlar, flagstones, large slabs | 0.4 to 1 m | 1 to 1.5 |
| tegula, sheet metal bays, logs, planks | 0.2 to 0.6 m | 1 to 2 |
| mudbrick, tube-and-pan tiles, pantiles, thatch layers, cobbles | 0.12 to 0.3 m | 1.5 to 2.5 |
| brick, plain tiles, shingles, setts | 0.07 to 0.15 m | 3 to 4 |

## Patterns

Names and defaults are in `PATTERNS` in `tools/materials3d/format.py`; lengths in metres.

**Modelled in Blender**: ashlar, rubble, polygonal, brick, mudbrick, rammed_earth, timber_frame, planks, logs, wattle, thatch, shingles, slates, stone_slabs, tile_imbrex_tegula, tile_mission, tile_pantile, tile_plain, tile_tube_pan, glazed_tile_wall, sheet_seamed, corrugated, riveted_plate, cobbles, setts, flagstones, brick_paving, rail_track, gravel, dirt_road.

**Code only**, as there is nothing to lay, only fine noise: plaster, packed_earth, asphalt, concrete, marble_polished, metal_plain, glass, textile, tile_roof_flat_earth (beaten earth roofs).

Two materials with the same pattern **and the same parameters** share a patch and its memory. If yours could live with the parameters somebody has already, use those.

## Modelled on the building, or baked into the map

For the graphics session (`claude/graphics-detail`). The limit is what shows in the outline at the closest zoom: 2 pixels, some 30 cm as drawn.

| Real geometry, close level only | Baked into the maps |
|---|---|
| ridge and hip tiles as a raised row; verges | courses of tiles, slates, shingles on the slope |
| thickness of the eaves: a fascia of 15 to 30 cm, for thatch 40 cm | single tile ends at the eaves (a wavy edge only for tube tiles, where a building is worth it) |
| quoins that stand proud, string courses, cornices, plinths | joints, tooling, chipped edges |
| lintels, sills, door frames, posts and beams that stand proud by 10 cm or more | grain, nails, pegs |
| battlements, copings of walls, buttresses | wear on top of them |
| kerbs of paved streets, rails and the ends of sleepers, where the road is seen from near | setts, slabs, ballast, ruts |
| ends of roof beams (vigas), brackets | wattle, thatch stalks, straw |

Farther away the maps alone remain, and from high above one colour for each material, which the baker works out from the lit map so that nothing changes at the switch.

## What the maps hold

Two textures with one layout, RGBA each:

- **A**: base colour (stored as its square root), and a **mask**: 1 where the surface is the material itself, 0 where it is something else with a colour of its own (mortar, glass, ballast, rust). Only where it is 1 does the house's colour apply, and only there is a metal a metal.
- **B**: normal x and y, roughness, occlusion of the small hollows.

The mask is why there is no separate channel for metal: one number does for both.

Each corner of a mesh says how rough and whether metallic its material is, in the byte of the normal that was free. So many materials share a pattern and cost nothing. The vertex stays at 24 bytes, and the packs of models have both looks: 2,386 KB -> 2,538 (`Buildings.bin`), 1,424 -> 1,531 (`Works.bin`).

**What is drawn larger than it is**, as most of it would be lost between two texels: joints at least 0.55 texels wide and deep, rail heads 1.5, slopes of the relief 1.5 times as steep (`legible` in `bake.py`, `RELIEF` in `maps.py`).

**Smaller copies** are made here, not by the GPU: each strip by itself down to the fifth, so that neighbours do not bleed into each other; edges are sharpened again; and bumps that have become too small to be seen make the surface rougher (Toksvig's idea). So from afar there is one colour for each material that is the average of what was there, and nothing changes at a switch.

## Light

`MaterialShader.physical`. For each pixel:

- **Diffuse**, less what is mirrored, so that no more light leaves than arrives.
- **The sun's highlight:** GGX in the cheap form that folds Fresnel and shadowing into the divisor (Zioma, "Optimizing PBR for Mobile", in [Moving Mobile Graphics](https://developer.arm.com/community/arm-community-blogs/b/mobile-graphics-and-gaming-blog/posts/moving-mobile-graphics), SIGGRAPH 2015). One sun and one direction of view for the whole picture, so the half vector is the same for all pixels.
- **What is mirrored otherwise:** sky, horizon and ground as a formula, blurred by roughness, weighted by Karis's fit ([Physically Based Shading on Mobile](https://www.unrealengine.com/en-US/blog/physically-based-shading-on-mobile), 2014). No cube map: it would be one more texture, and there is only one sky.
- **Hollows** keep light from the sky away, and the sun too unless it looks straight into them (known as micro shadowing).
- **Relief** by derivatives (`GL_OES_standard_derivatives`, in the strings of the app's library), as the vertex has no room for a tangent. Without the extension everything stays flat.

Karis's fit was compared with his article. The formulas for the highlight and the hollows are written from memory: the slides they are in could not be opened from here, see below.

**Colours from end to end, as the pipeline is:** all shaders of the 3D map take colours "as on the screen", square them (gamma 2.0, not the sRGB curve: at most 2% of brightness apart), add up light, and go back through a tone curve and a square root. That is consistent, and the materials fit in by storing square roots. Two things are not right, and were left, as they decide the look of everything else: textures are averaged by the GPU as square roots, which makes fine contrast a little too dark from afar (not for these two, whose copies are made from linear colours), and the light is that of a bright hazy day by eye, not in physical units. The old light takes some purity from every building's colour (0.76); materials are spared that.

**Times of day:** the game has one, and the sun never moves (shadows are baked on that). Morning and evening exist in the previews only.

## Memory

| Textures of the 3D map, MB | before | now |
|---|---|---|
| Economy | the old atlas, 5.6 | the same |
| Balanced, Full | the old atlas, 5.6 | **A and B, 512 x 4096, ASTC 4 x 4: 5.6 together; the old one is not loaded** |

Uncompressed they would take 22.4, beyond the limits of Balanced (39) and Full (69). Against the uncompressed maps the compression is off by 2 to 4 of 255 (root mean square). The app grows by 5.5 MB on disk.

MetalANGLE in the app contains `GL_KHR_texture_compression_astc_ldr` (found in its strings; **not yet seen working on a phone**), and the sim's Mesa has it. Where it is missing, or the textures are refused, the game keeps the old shading and the old atlas.

**Room for patches:** 4,096 rows. The 56 strips of the old atlas take 2,048 as long as some culture is not converted, the 16 patches of now 608, so **1,440 are free: 30 patches of 48 rows**. When all cultures are converted some 900 of the old rows can go: then about 48. That is for all three groups together: **plan with 10 new patches each**, and with 15 at most. Bake size: 4 times the atlas's, so 1,024 x 192 for most. On the phone a patch of 48 rows takes 64 KB in both maps.

## Cost

Steps of arithmetic and textures read for each pixel, counted by `scripts/shader-cost.py` from cleaned-up SPIR-V, all branches included. These are **not** the steps of [Device-pass-1-performance.md](Device-pass-1-performance.md), which came from a compiler for Apple's GPU: compare them only with each other.

| Balanced | before | now | now, from high above |
|---|---|---|---|
| Buildings | 230 steps, 1 texture | 384, 2 | 194, 1 |
| Streets, roads, rails, fields | 393, 6 | 595, 7 | 402, 6 |
| For comparison, the ground (land) | 769, 12 | the same | the same |

So a pixel of a building costs two thirds more than before, and half as much as one of the meadow beside it. With Rome in the middle of the view, 9% of the pixels differ from before at the closest zoom and 1.6% at the usual one. By arithmetic alone that is some 2% and 0.3% more than what the ground costs in such a view; a large late city covers more. **What that is in milliseconds on the phone is not known.**

**To find out:** Options > Display > "Run benchmark". Under `What it costs` there is a new line, "buildings without physical materials": the same picture without relief, roughness and reflections. Its difference to "all of it", divided by four, is the cost of one picture. For the old look as a whole, switch off "PBR materials" and run it again.

Economy keeps the old shading and the old atlas.

## Checks

`scripts/preflight.sh`, all of it, on a2b938cde: **READY**.

- 1,844 unit tests, 24 skipped; only `LocalModTransferServerTest` fails, which depends on the machine. RoboVM knows all that is used.
- Benchmark in both orientations and all three qualities within the limits. Textures at most 26.1 / 32.7 / 56.7 MB (Economy / Balanced / Full; warning at 27 / 35 / 61). Three warnings, all in `stress`: 32 to 35 texture bindings, as the relief is bound twice for each picture. Not yet saved.
- 115 of 115 shaders compile and link as GLSL ES 1.00. ANGLE is asked for derivatives now, or it would have checked the flat version only.
- In Full, with the shadow map: buildings 450 steps (296 before), streets 664 (460), land 966.

## Sites that the network refused

physicallybased.info, api.physicallybased.info and en.wikipedia.org answer. Refused, and wanted for the originals of two formulas of the shader: `community.arm.com`, `www.advances.realtimerendering.com`, `realtimerendering.com`.

## What is strong, what is weak

Beside Mount Fuji, the yardstick:

- **Strong:** roofs of tegula and imbrex, laid stone and basalt streets have relief that answers to the light, at the size a phone shows. Stone, tile, thatch and steel no longer look alike. Everything comes from modelled geometry and can be made again.
- **Weak:** the buildings under the materials are as simple as before: flat walls, straight eaves, no thickness in door and window openings. Fuji is good because its *shape* is right; here only the surface is. That needs the graphics session.
- **Weak:** fronts of houses are small and mostly in the shade, as the sun stands behind them. Their new modelling hardly shows.
- **Weak:** the palace, its podium (`common/podium`), touches, wonders and everything from era 4 on still have the old look and now stand beside converted things.
- **Weak:** roofs repeat their pattern every 16 m, which shows on long ones. Two or three variants of the most used roofs would help.
- **Weak:** only colours of physicallybased.info's entries are measured ones. The stones are estimates until the classical group has measured them from photographs.
- **Not seen:** any of it on a phone.
