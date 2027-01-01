# PBR materials for buildings, streets and rails

**State: stage 0.** Fixed from here on: the material format, folders, patterns' names and parameters, `validate.py`. Not there yet: patches, baker, preview, shader. This line changes when they are.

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

- **A**: base colour (stored as its square root, which is what the game's shaders expect), and a **mask**: 1 where the surface is the material itself, 0 where it is something else with a colour of its own (mortar, glass, ballast, rust). Only where it is 1 does the house's colour apply, and only there is a metal a metal.
- **B**: normal x and y, roughness, occlusion of the small hollows.

The mask is why there is no separate channel for metal: one number does for both.

Each corner of a mesh says how rough and whether metallic its material is, in the byte of the normal that was free. So many materials share a pattern and cost nothing. The vertex stays at 24 bytes.

## Memory

Today: one atlas of 512 x 2048, RGBA, 5.6 MB with mipmaps, full to the last row.

| | MB with mipmaps |
|---|---|
| A and B at 512 x 2048, uncompressed | 11.2 (+5.6) |
| A and B at 512 x 4096, uncompressed | 22.4 (+16.8): over the limit of Balanced (39) and Full (69) |
| **A and B at 512 x 4096, ASTC 4 x 4** | **5.6 (+0)** |

So: ASTC. MetalANGLE in the app contains `GL_KHR_texture_compression_astc_ldr` (found in its strings; not yet seen working on the phone), and so does the Mesa of the sim. Where it is missing the game keeps the old shading.

**Room for patches:** 4096 rows, of which the strips of today (fronts with windows, fields, cloth) keep 1,150 or so. A patch takes 32 or 48 rows across the full 512 columns, which leaves room for **about 60 patches for all groups together**: plan with 15 to 18 each, shared ones included. Each takes 64 KB on the phone at 48 rows (both maps, with mipmaps).

## Sites that the network refused

None so far. physicallybased.info, api.physicallybased.info and en.wikipedia.org answer.
