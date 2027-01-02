# PBR materials for buildings, streets and rails

**State:** all 14 cultures build with materials. 456 materials in the library, 257 in use. What is weak is in "What is strong, what is weak".

**For the material sessions, new since stage 1:** how bright and how large a material is *drawn* is now decided by rules for all ("How large things are", "Towns that can be read"). Go on giving measured colours and real sizes. Run `legibility.py` after changing who uses what.

Before and after, at the closest zoom, drawn 2.6 times as large: Rome, England, Russia, China, India, the Maya.

| | before | after |
|---|---|---|
| First era | [before](screenshots/pbr/six-era0-before.jpg) | [after](screenshots/pbr/six-era0-after.jpg) |
| Medieval | [before](screenshots/pbr/six-era2-before.jpg) | [after](screenshots/pbr/six-era2-after.jpg) |
| Modern | [before](screenshots/pbr/six-era5-before.jpg) | [after](screenshots/pbr/six-era5-after.jpg) |

Egypt, Persia and Songhai in the same three ages, each before, then after: [classical](screenshots/pbr/classical-three-eras.jpg). Railway junctions, before above after: [rails](screenshots/pbr/rail-junction.jpg). Bridges over which the road goes on: [bridges](screenshots/pbr/bridges.jpg).

The generated models of the Classical era are out of the game and its packs. Those towns have the buildings of the later age again until theirs are modelled in Blender. The first era of Rome, Egypt, China, and of northern and eastern Europe is modelled there.

At the usual zoom, all six, above before, below after: [first](screenshots/pbr/default-era0.jpg), [medieval](screenshots/pbr/default-era2.jpg), [modern](screenshots/pbr/default-era5.jpg). **What glints**, the camera going all the way around, a modern age: [glazed tiles in China](screenshots/pbr/around-china.gif), [sheet metal and gilding in Russia](screenshots/pbr/around-russia.gif). Also: [eight materials at three times of day](screenshots/pbr/materials.jpg).

![Medieval towns with materials](screenshots/pbr/six-era2-after.jpg)

What baking loses, modelled on the left, in the atlas on the right, **both drawn far larger than the game ever does**:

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
| `patch.py` | the kit of pieces, each made with Blender's tools, see "Modelled in Blender" |
| `fields.py` | formulas of a surface as Geometry Nodes |
| `patterns/*.py` | what is laid where: measures, bonds, openings |
| `tools/blender3d/` | for all sessions: Principled BSDF to materials and back, export of models, see "For everybody who models" |
| `bake.py` | Blender: projects a patch onto a plane with Cycles, straight along its depth, at 4 times the atlas's size |
| `maps.py` | weathering from the baked height, slope and occlusion; packing; smaller copies |
| `atlas.py` | both textures and the table |
| `shade.py` | the game's shader in numpy, for previews |
| `tools/buildings3d/materials.py` | which face of a building gets which material: strip of `textures.py` -> role -> `assign/*.json` |
| `MaterialShader.kt`, `buildings/Materials.kt` | the game's side |

## Modelled in Blender

**Every patch that is shipped takes its shape from Blender and is baked with Cycles.** Until now it was not so: numpy worked out the points, and Blender only got them to bake. That has been replaced, in all patterns, those of the three material sessions included:

| Piece | How it is made now (`patch.py`) |
|---|---|
| stones, bricks, slabs, beams (`stone`, `block`) | outline, `extrude_face_region`, `bevel` on the arrises, chipped points, face drawn in by rings that swell, `rotate` (bmesh operators) |
| tiles, sheets (`curved`) | section, `extrude_edge_only` up the slope, `solidify` |
| boards (`board`) | `create_grid`, edges extruded and eased |
| stalks, withies, poles, ropes, logs (`strand`, `log`) | curve objects with a round bevel |
| gravel, ballast (`pebbles`) | convex hulls with bevelled edges, laid out by Instance on Points |
| rivets, bosses (`dome`) | `create_uvsphere`, `bisect_plane` |
| plaster, earth, roads, felt, bark, sheet metal, daub, whole walls with openings (`bed`, `surface`) | grids shaped and painted by Geometry Nodes: Noise Texture and Math nodes, built from the pattern's formula by `fields.py` |
| unevenness of everything | Geometry Nodes with Noise Texture |
| cells of cobbles and polygonal walls (`cells`) | Blender's Delaunay triangulation |
| repeating at the edges | collection instances |

What numpy still does: it draws lots (which brick is how wide), carries lists into and out of Blender, and works on the **baked pictures** (`maps.py`): dirt in hollows, moss in blots, packing, smaller copies. The strips of the old atlas (`textures.py`, numpy from end to end) are still in the new one for whatever has no material yet; no patch of a material comes from there.

**These are scripts, not files modelled by hand.** They drive Blender's tools; nobody has pushed points about with a mouse. What a hand could add, above all sculpting single stones, is not there.

## For everybody who models

`tools/blender3d/`, for units, buildings, wonders and roads, so that nobody writes their own:

```python
import sys; sys.path.insert(0, "tools/blender3d")
import principled, export
item.data.materials.append(principled.material("med-gilded-bronze"))     # a Principled BSDF from the library
bronze = principled.make("bronze", (0.75, 0.45, 0.20), 0.38, metallic=1)     # or from plain values, colour linear
near, far = export.bake(objects), export.bake(objects, triangles=800)      # colour, roughness, metal and shade baked by Cycles into the corners
codes = export.matter(near)                                                # the byte for Buildings.bin; export.matter(near, unit=True) for units
draft = principled.to_json(bronze, "med-bronze", ...)                      # an entry for the library
```

What is packed with `tools/buildings3d/build.py` may say itself what it is made of: `a["role"]`, for each vertex a role such as `rail_steel`, `rail_sleeper` or `rail_ballast`, or None. The age is in the name: `switch@4`. Without an age it is era 1, where there are no rails, and the build stops. Strip and colour are then only for the look without materials.

From a file: `venv/bin/python tools/blender3d/export.py model.blend out.npz --triangles 800`. `check.py` there makes a scene, exports it and compares; it is the example, too.

| Principled BSDF | Material JSON | In the game |
|---|---|---|
| Base Color, linear | `baseColor.linear` | atlas, or colour of the corner |
| Metallic | `metallic` | 0 or 1, metal from 0.5 on. Rust, patina and paint on metal: 0 |
| Roughness | `roughness` | the same number, both square it. Steps of 1/64 on buildings, 1/16 on units |
| IOR | `ior` | kept, but all that is no metal mirrors 4%, which is IOR 1.5 |
| Normal | the patch's geometry | on patches only. Buildings and units have their form in their points |
| Coat, Sheen, Subsurface, Transmission, Anisotropic, Emission, Alpha | none | nothing; `principled.read` warns. A glaze is Roughness 0.2, not a Coat |

Left to each session: which strip of the atlas a wall takes (buildings) and which bones a point follows (units). `export` gives `uv` and `material` for that.

**A new pattern** is a function with `@pattern("name", rows, columns)` in `patterns/`, and a line in `PATTERNS`. It gets a `Patch` with the pieces above and the layouts `courses` and `cells`, and measures in metres. `height` and `color` of a `bed` are formulas of x and y; numpy's functions may be used in them, and become nodes. Whatever reaches over an edge comes in again on the other side by itself.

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
- At the closest zoom of the game (3.5, iPhone 16 Pro, 3 pixels to the point) 1 m of a house is **6.3 pixels** and 10.7 texels, a storey 19 pixels and 32 texels. So **the atlas is finer than the screen already: 1.7 texels for each pixel**. At the usual zoom it is 6.
- A real course of bricks (7.5 cm) is half a pixel. No texture can show that, however large.

**Would a finer atlas help?** Tried: the same view of two towns with an atlas of twice the texels each way. [Left as it is, right twice as fine](screenshots/pbr/density-1-and-2.jpg). The pictures are 0.6 and 1.4% sharper (mean step between neighbouring pixels), and I cannot tell them apart. So no.

**What helps is to draw the units larger**, and that is a rule now, `LEAST_TEXELS` in `format.py`: the unit named in `smallest` is drawn at least 4.3 texels large, which is **2.5 pixels** at the closest zoom. Materials keep their real measures; `enlarge` is raised where it is too little. A course of bricks comes out 40 cm high, seven to a storey instead of forty. Larger units (ashlar, logs, slabs) stay as they are.

## Towns that can be read

The first version was physically right and looked dull. What was found:

- **The chain of colours was consistent.** Worked back through the tone curve, the meadow has the colour of real grass.
- **Exposure was too low for measured colours.** A wall of limestone in the sun came out at 195 of 255, on photographs it is 215 to 235. Materials get 1.3 times the light now (207).
- **Fronts got nothing from the ground.** The sun stands behind the houses, so all walls that one sees are in the shade, and what lights them in reality is the sunny ground before them. That light was there only in proportion to the wall's own brightness: a dark wall got next to none.
- **Shade was counted twice.** A colour measured from a photograph has the shade of joints and grain in it, and the relief made it again: 8 to 20 points of L* darker than meant. Each patch is now made as much brighter as its relief darkens it (`own_shade` in `maps.py`), by shading it both ways.
- **Streets and roofs lie in the sun**, two or three times as bright as walls, so pale ones all became the same grey. They are taken back a little, and what is nearly black is lifted a little (`readable` in `format.py`).

**The rule**, checked by `tools/materials3d/legibility.py` for each culture and age, from the baked patches under the game's light: a roof has at least L* 38, a street 42, a wall 38; roof and wall, and roof and street, differ by 10 in L* or by 15 in colour and brightness together (CIE76). Streets, and only they, are made darker or brighter until that is so; the factor is in `Materials.txt`. **One of 87 cases fails: thatch on daub in the first era of northern Europe**, which really are of nearly one colour. Roofs of mud beside pale walls in Egypt and the Near East failed as well until the classical session gave them worn ones.

Thatch is drawn half way between what was measured, mostly grey and old, and straw a year old (`STRAW`).

## Patterns

Names and defaults are in `PATTERNS` in `tools/materials3d/format.py`; lengths in metres.

**Modelled in Blender**: ashlar, rubble, polygonal, brick, mudbrick, rammed_earth, timber_frame, planks, logs, wattle, thatch, shingles, slates, stone_slabs, tile_imbrex_tegula, tile_mission, tile_pantile, tile_plain, tile_tube_pan, glazed_tile_wall, sheet_seamed, corrugated, riveted_plate, cobbles, setts, flagstones, brick_paving, rail_track, gravel, dirt_road.

**Surfaces**, as there is nothing to lay, only a grid shaped by Geometry Nodes (`code` in `format.py`): plaster, packed_earth, asphalt, concrete, marble_polished, metal_plain, glass, textile, tile_roof_flat_earth (beaten earth roofs).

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

Materials with the same pattern and measures share a place, except glossy ones (roughness under 0.45): their highlights need a roughness of their own, or they fall between the pixels.

The mask is why there is no separate channel for metal: one number does for both.

Each corner of a mesh says how rough and whether metallic its material is, in the byte of the normal that was free. So many materials share a pattern and cost nothing. The vertex stays at 24 bytes, and the packs of models have both looks: 7,187 KB (`Buildings.bin`), 2,718 (`Works.bin`) and 70 (`Tracks.bin`) with all 14 cultures; the second look is some 9% of that.

**What is drawn larger than it is**, as most of it would be lost between two texels: joints at least 0.55 texels wide and deep, rail heads 1.5, slopes of the relief 1.5 times as steep (`legible` in `bake.py`, `RELIEF` in `maps.py`).

**Smaller copies** are made here, not by the GPU: each strip by itself down to the fifth, so that neighbours do not bleed into each other; edges are sharpened again; and bumps that have become too small to be seen make the surface rougher (Toksvig's idea). So from afar there is one colour for each material that is the average of what was there, and nothing changes at a switch.

## Light

`MaterialShader.physical`. For each pixel:

- **Diffuse**, less what is mirrored, so that no more light leaves than arrives.
- **The sun's highlight:** GGX in the cheap form that folds Fresnel and shadowing into the divisor (Zioma, "Optimizing PBR for Mobile", in [Moving Mobile Graphics](https://developer.arm.com/community/arm-community-blogs/b/mobile-graphics-and-gaming-blog/posts/moving-mobile-graphics), SIGGRAPH 2015). One sun and one direction of view for the whole picture, so the half vector is the same for all pixels. **Not physical: smooth things mirror three times the sun they should** (roughness under 0.45, fading out to 0.75). Glaze mirrors 4% of the light, and on a tile four texels wide a true glint is lost within its pixel. As sun and camera stand still on the map, a roof glints if it happens to face the right way, and the others do not; units and the camera's way around new cities and wonders show more of it.
- **What is mirrored otherwise:** sky, horizon and ground as a formula, blurred by roughness, weighted by Karis's fit ([Physically Based Shading on Mobile](https://www.unrealengine.com/en-US/blog/physically-based-shading-on-mobile), 2014). No cube map: it would be one more texture, and there is only one sky.
- **Hollows** keep light from the sky away, and the sun too unless it looks straight into them (known as micro shadowing).
- **Relief** by derivatives (`GL_OES_standard_derivatives`, in the strings of the app's library), as the vertex has no room for a tangent. Without the extension everything stays flat.

Karis's fit was compared with his article. The formulas for the highlight and the hollows are written from memory: the slides they are in could not be opened from here, see below.

**Colours from end to end, as the pipeline is:** all shaders of the 3D map take colours "as on the screen", square them (gamma 2.0, not the sRGB curve: at most 2% of brightness apart), add up light, and go back through a tone curve and a square root. That is consistent, and the materials fit in by storing square roots. Two things are not right, and were left, as they decide the look of everything else: textures are averaged by the GPU as square roots, which makes fine contrast a little too dark from afar (not for these two, whose copies are made from linear colours), and the light is that of a bright hazy day by eye, not in physical units. The old light takes some purity from every building's colour (0.76); materials are spared that.

**Times of day:** the game has one, and the sun never moves (shadows are baked on that). Morning and evening exist in the previews only.

## Units

**For the unit session** (`claude/unit-models`): what follows is the interface. Files written before go on working, and look as their kinds usually do.

[Eight units, above before, below after](screenshots/pbr/units.jpg), twice as large as in the game at the closest zoom, models unchanged. [A trial with armour marked as bronze](screenshots/pbr/units-bronze.jpg), three times as large: left before, right after; that model is not in the game.

**Why no atlas of baked maps for units.** At the closest zoom a soldier is some 108 pixels tall and has 7,000 to 12,000 triangles. Folds, rings, straps and shade are in the vertices already, finer than the screen, and a map baked from a finer model would hold nothing that can be seen. Counted for 127 units in up to 14 versions, it would be the largest thing in memory as well. Model in Blender as finely as you like and bake **into the vertices**, as `tools/models3d/bake.py` does. What units lacked is the answer to light, and that is two numbers for each vertex.

| In each vertex | Where | Who sets it |
|---|---|---|
| Kind: cloth, skin, leather and wood, metal, fur, paint | `a_boneWeight0.w`, as before | the class of the colour: `Skin`, `Leather`, `Metal`, `Fur` |
| **What exactly it is made of**: roughness and metal or not | `a_normal.w`, a byte that was free | `made_of(color, 'bronze')` in `tools/models3d/matter.py`, or `matter=code('bronze')` for `sculpt` with a function of colours |
| Base colour with baked shade, nation's colour | as before | as before |

```python
from matter import made_of, rgb
BRONZE = made_of(Metal(rgb('bronze')), 'bronze')
```

- In `matter.py`: iron, steel, mail, bronze, brass, copper, silver, gold, blued, silk, wool, linen, leather, boots, wood, varnish, paint, enamel, wet, stone, horn. Add others there. The code has 5 bits: 1 to 15 for roughness in 16ths, 16 to 31 the same for metal. In the file it shares a byte with the axis of the pattern; **the format and the size of a vertex (28 bytes) have not changed**.
- **Colours of metals** are those of the clean metal, brighter than armour was painted until now: take `rgb(...)`. Patina and dirt are not metal: give those faces a colour of `Leather` or `Paint`.
- `geometry.scale` keeps what a colour is made of. Code that copies `material` from one colour to another by hand (`planes.py`, `real_air.py`) has to copy `matter` as well.
- **Skin** is no metal and no plastic: rough (0.52), 4% mirrored, and light that goes a little way in comes out red where the skin turns away from the sun.
- **Cloth and fur** are rough and catch light along the edge.
- **Glints do not sparkle:** where the surface turns within a pixel, its highlight is made wider by as much (Tokuyoshi and Kaplanyan, 2019, from memory). Otherwise every triangle of a marching army would flash.
- **From farther than zoom 0.9**, in the crowd, things have only their kind: iron and bronze answer alike there, each in its own colour. A soldier is some 20 pixels tall then.
- **Economy** keeps the old, cheap look. The switch "PBR materials" turns buildings and units together.

**Memory, a budget of its own for units: 0.7 MB.** In use: `Surface.png`, 256 x 256 with four patterns in its channels, 0.35 MB. There is room for **one** more sheet like it, should patterns such as scales, rings or feathers be wanted that vertices cannot show; the shader has a kind (7) left for that. Nothing was added now.

**What a unit costs.** Memory: nothing more, neither textures nor points. Draw calls: none more. Points: a handful of steps for each. Pixels, counted by `scripts/shader-cost.py`:

| | before | with materials |
|---|---|---|
| Steps for each pixel of a unit, Balanced, in the crowd as well | 489, 4 textures | 563, 4 textures (+15%) |
| A group of three at the closest zoom, some 9,000 pixels | 4.4 million steps | 5.1 |
| The same at zoom 1.5, some 4,000 pixels | 2.0 | 2.3 |
| 40 units in view at the usual zoom, some 80,000 pixels (reckoned) | 39 | 45 |
| For comparison, the ground of one picture, 3.2 million pixels | 2,400 | 2,400 |

So a large battle costs about a quarter of a percent of a picture more, **by arithmetic; on a phone it has not been measured**. What limits big battles is what it was: animating people and their triangles, both as before.

## Hair

For the unit sessions. Hair, beards, manes and fur as cards: strips with pictures of many strands over a smooth cap. `HairShader.kt` draws them, `tools/blender3d/haircards.py` makes the pictures.

**The map has no multisampling**, so alpha-to-coverage would do nothing. Each person's cards are drawn twice instead, after all bodies: what is covered by more than 0.55 with its depth, then the soft edges blended over that without depth (after Scheuermann 2004). It is a program of its own, as one that leaves out pixels would make the GPU draw hidden parts of bodies as well.

**When:** only with the unit's pictures, so beyond zoom 3.5 and not in Economy, and only with PBR materials on. In all other cases the cap is all there is, for the crowd and the shadow as well: it has to look like hair by itself.

**Mesh** (the detailed one; the file format is the same)

- Material 4 (fur), and 0 in the low two bits of the last look, where `studio/export.py` writes 3. That marks a card. `u_hair` tints it like all fur.
- The game puts the cards of each person last when it loads them and keeps the order among them (`PackedModel.cardsLast`). So write them in the order in which they are to be painted: hairline, base, volume, breakup, flyaways, and within each from the inside out. No corner of a card may lie at exactly the place of a corner of something else, or `pack.py` mixes them up.
- Normals as of a smooth cap around the head, not of the flat card. They are seen from both sides.
- Roughness by the code of the vertex, as everywhere: 6 (0.38) is healthy hair, 10 dry fur.

**Pictures** (the two files there are, now with alpha; the same size in ASTC)

| | red, green | blue | alpha |
|---|---|---|---|
| colour, cards | the colour, with blue | | how much is covered |
| relief, cards | the way of the strand from tip to root, x to the right and y up in the picture, times 0.5 plus 0.5: (0.5, 1) for straight hair | hollows | a number for each strand: moves its highlight, and makes it lighter or darker |
| relief, all else | normal, as before | hollows, as before | a factor on the roughness of the vertex |

Roots on top, all cards turned the same way. Colours go on beyond the strands, or smaller copies of the picture get dark fringes. Each shade lies where its strand does: `haircards.sheet()` does all that, from real strands 0.09 mm thick that are groomed by Blender's own hair nodes.

**Skin:** give the vertex the roughness of the driest place and paint oily ones below 1 into the alpha of the relief. Redness that shines through belongs into the picture; the shader has its soft red edge where skin turns from the sun. Files without alpha look as they did.

**Seen** on a copy of the Warrior with cards strewn over his old hair, which is not in the game ([left at true size at zoom 7, right 6 times enlarged by the camera and then halved](screenshots/pbr/hair-cards-test.jpg)). It shows that strands, soft tips and highlights arrive; it is no hairstyle.

**What it costs:** a battle of 180, 60 units of three Warriors, with 1,224 triangles of cards on each group of three, counted in the sim:

| Zoom | Balanced: draw calls without, with | Full: without, with |
|---|---|---|
| 3.5 and below | no difference | no difference |
| 3.6 | 126, 138 | 126, 156 |
| 5 | 105, 117 | 105, 135 |
| 7 | 71, 83 | 71, 101 |

That is 2 units with pictures in Balanced and 5 in Full, at 6 calls each. Triangles do not rise, as cards count against what units may take. Steps for each pixel, by `scripts/shader-cost.py` and only to compare: hair 294, with the shadow map 380; bodies with pictures 664 and 750. Pictures are as large as before if the cards fit onto the atlas of the unit; half as much again costs 0.3 MB a unit. Not measured on a phone.

## Memory

One atlas for colour and one for relief, with all smaller copies:

| Size | ASTC | MB for both | |
|---|---|---|---|
| 512 x 4096 | 4 x 4 | 5.6 | the first stage; full with the patches of two groups |
| **512 x 8192** | **6 x 6** | **4.9** | **this is it: 30% of it is still free** |
| 512 x 8192 | 4 x 4 | 11.2 | |
| 1024 x 8192, twice as fine | 6 x 6 | 9.8 | full; no visible gain, see above |
| 1024 x 16384, twice as fine, room as now | 6 x 6 | 19.6 | over the limit of Balanced |
| For comparison: the old atlas, uncompressed | | 5.6 | not loaded while materials are on |

`ATLAS_DENSITY`, `ATLAS_BLOCK` and `ATLAS_ROWS` make the others.

MetalANGLE in the app contains `GL_KHR_texture_compression_astc_ldr` (found in its strings; **not yet seen working on a phone**), and the sim's Mesa has it. Where it is missing, or textures of 8192 are, or they are refused, the game keeps the old shading and the old atlas.

**Room for patches:** 93 patches for 258 materials, and the 56 strips of the old atlas, take 5,712 of 8,192 rows. The other 2,480 hold some 50 patches more. For the classical group that is more than enough.

## Closer than today's closest zoom

The player is to be allowed nearer than 3.5. By arithmetic, for houses and what is laid in towns (10.7 texels to the metre):

| Zoom | Pixels for a metre | Texels for a pixel | |
|---|---|---|---|
| 3.5, closest today | 6.3 | 1.7 | finer than the screen |
| 5 | 9.0 | 1.2 | finer |
| **6** | 10.8 | **1.0** | **as far as this atlas goes without loss** |
| 7 | 12.6 | 0.85 | a little soft |
| 10 | 18 | 0.6 | soft: a detail level is worth it |

**A detail level would cost some 2.3 MB for each culture in view** (reckoned: about 20 patches, twice as fine, both maps, ASTC 6 x 6, smaller copies included), loaded only beyond zoom 6 and dropped afterwards. The patches are baked four times finer than the atlas, so there is nothing to model anew: a second packing in `atlas.py`, and a second pair of textures in `Materials.kt`. Not built. For all cultures at once it would be 1024 x 16384, 19.6 MB, too much for Balanced.

Brick and tile are drawn larger than life (see above), and that shows more the closer one gets. Straight walls and eaves will show sooner than soft textures.

## Cost

Steps of arithmetic and textures read for each pixel, counted by `scripts/shader-cost.py` from cleaned-up SPIR-V, all branches included. These are **not** the steps of [Device-pass-1-performance.md](Device-pass-1-performance.md), which came from a compiler for Apple's GPU: compare them only with each other.

| Balanced | before | now | now, from high above |
|---|---|---|---|
| Buildings | 230 steps, 1 texture | 397, 2 | 201, 1 |
| Streets, roads, rails, fields | 393, 6 | 603, 7 | 406, 6 |
| For comparison, the ground (land) | 769, 12 | the same | the same |

So a pixel of a building costs 73% more than before, and half as much as one of the meadow beside it. With Rome in the middle of the view, 9% of the pixels differ from before at the closest zoom and 1.6% at the usual one. By arithmetic alone that is some 2% and 0.3% more than what the ground costs in such a view; a large late city covers more. **What that is in milliseconds on the phone is not known.**

**To find out:** Options > Display > "Run benchmark". Under `What it costs` there is a new line, "buildings without physical materials": the same picture without relief, roughness and reflections. Its difference to "all of it", divided by four, is the cost of one picture. For the old look as a whole, switch off "PBR materials" and run it again.

Economy keeps the old shading and the old atlas.

## Checks

`scripts/preflight.sh`, all of it, on 90fbe3a7a (after it only this document changed): **READY**.

- 1,876 unit tests, 25 skipped; only `LocalModTransferServerTest` fails, which depends on the machine. RoboVM knows all that is used.
- Benchmark in both orientations and all three qualities within the limits. Textures at most 26.1 / 32.2 / 56.2 MB (Economy / Balanced / Full; warning at 27 / 35 / 61), half a megabyte less than after the first stage.
- Five scenes with a warning. Four are `stress`, for 34 to 37 texture bindings (Balanced limit 37, Full 41; warning above 31 and 34), as the relief is bound twice for each picture. One is `turn-282` lying, Balanced: 191.2 MB of Java heap (warning at 188, limit 213).
- Nothing grows over four rounds. 117 of 117 shaders compile and link as GLSL ES 1.00.
- `validate.py`: 457 materials, no error. `tools/blender3d/check.py`: passes.
- In Full, with the shadow map: buildings 463 steps (296 before), streets 672 (460), units 649 (575).

## Sites that the network refused

physicallybased.info, api.physicallybased.info and en.wikipedia.org answer. Refused, and wanted for the originals of two formulas of the shader: `community.arm.com`, `www.advances.realtimerendering.com`, `realtimerendering.com`.

## What is strong, what is weak

Beside Mount Fuji, the yardstick:

- **Strong:** each culture and age has stone, roofs and streets of its own, and roofs, walls and streets can be told apart. Basalt in Rome, cobbles and timber frames in England, silvered shingles in Russia, tube tiles in China.
- **Strong:** glazed tile, sheet metal and gilding answer to the light; stone and thatch do not.
- **Weak:** farms, mines and forts have materials in the Mediterranean, the Near East, Egypt and the Sahel only. In the other ten groups they keep their old paint.
- **Weak:** wonders, many touches, squares of sand, yards and the cloth of palaces keep their old paint. It fits in, but it has no relief.
- **Weak:** ponds and fountains do not glint: water in towns is still a painted face. Wet streets, puddles and glass are not done.
- **Weak:** fronts of houses are in the shade, as the sun stands behind them, and small. Their modelling hardly shows.
- **Weak:** roofs repeat their pattern every 16 m, which shows on long ones.
- **Weak:** where the old thatch of China or the Maya was a pure gold, the new one is paler. Truer, but less of a picture.
- **Weak:** only colours of physicallybased.info's entries are measured values. Others come from photographs, their brightness is often an estimate; each material's notes say which.
- **Not seen:** any of it on a phone.
