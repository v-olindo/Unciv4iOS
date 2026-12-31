# Interface and flat-map textures: a proposal

119 MB, see [Benchmark.md](Benchmark.md). Nothing here is built yet.

## What was found

- `ImageGetter.loadModAtlases` creates a whole `TextureAtlas` for every file at the start, pages included.
- With the 3D map on, the 2D `WorldTileGroup`s are still there: their layers build images (terrain from `Tilesets`,
  unit sprites from `AbsoluteUnits`) and are only hidden. So no atlas can be left out without changing that.
- The 3D map itself draws from `Tilesets` (natural wonders, resources and improvements without a model:
  `TileDecorator`) and from `AbsoluteUnits` (units without a 3D model: `Map3DView`). How often that is in a real
  game has **not** been measured.
- `Flags` holds the language flags (`FlagIcons/…`), which the world map does not show.

## Proposal, in this order

| Step | What | Frees at most | Risk |
|---|---|---|---|
| 1 | Load an atlas page when one of its pictures is first asked for (names are read from the `.atlas` file at the start, so `imageExists` and mods behave as now) | `Flags` 5.3 MB, `EasterEggs` 1.3 MB, and any mod atlas nobody looks at | A first use costs a load on the GL thread: a visible hitch for a 2048 page |
| 2 | With the 3D map on, the hidden unit-sprite layer builds no images | `AbsoluteUnits` 21.3 MB, if every unit on the map has a model | The layer is also used by animations and by switching back to 2D: both need a full update |
| 3 | The same for the terrain layers | nothing by itself: `TileDecorator` still needs `Tilesets` | Larger change in upstream files, poor return |
| 4 | Release a page again on a memory warning, or when 3D is switched on | up to what steps 1 and 2 free, after playing in 2D | Drawables keep references to their texture: they have to be rebuilt |

Steps 1 and 2 together: about 28 MB of 119, if step 2's condition holds.

Not proposed: compressed textures (the iOS build's context is GLES 2, which guarantees no format with good alpha),
and removing mipmaps (saves a quarter, but icons drawn small would shimmer).

## Before building step 2

Log which regions of `AbsoluteUnits` and `Tilesets` the 3D map asks for over a long game, to know whether the pages
are ever needed.

## Trees.png

2.7 MB with mipmaps (1024 x 512), in every quality, since the detail pass ([Detail-pass-1.md](Detail-pass-1.md)). It belongs to the 3D map, so it counts for `textureMB` in the benchmark, not for the interface's atlases above. `Ground.png` was made anew at the same size.
