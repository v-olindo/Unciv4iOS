# Patterns of the group asia-americas

## Written here

`tools/materials3d/patterns/asia_americas_*.py`. Measures are in the `buildUp` of each material's JSON, with their sources.

| Pattern | Rows | What is modelled | Used by |
|---|---|---|---|
| `front_asian_upper`, `front_asian_ground` | 32 each | posts of 0.30 m a bay (3 m) apart, rails, lime panels set back, lattices before paper, sliding doors, shops under short curtains, stone sill | East Asia 1 to 3 |
| `front_asian_hall` | 32 | round columns on stone bases, four door leaves a bay, architrave in three fields, brackets in three tiers | palaces and temples of East Asia |
| `front_india_upper`, `front_india_ground` | 32 each | jharokha balconies on brackets, cusped arches, ledges against the sun, arcades, verandas, carved double doors, stone plinth | South Asia 1 to 3 |
| `front_inca` | 32 | fieldstone in clay, better stones at the openings; trapezoid doors, windows, niches, each under one lintel | Andes 0 to 3, both storeys |
| `inca_masonry` | 48 | blocks ground to fit, faces swelling like cushions, courses of unequal height, slanting head joints | Andes: Cusco, Sacsayhuaman, Machu Picchu, by colour |
| `thatch_coat` | 48 | one coat of stems, courses that hardly stand out, loose stems | all five cultures |
| `woven_mat` | 32 | flat strips over two and under two, battens | South Asia, Oceania |

With other parameters: `tile_tube_pan`, `tile_mission`, `brick` (running bond, 0.37 m), `flagstones` (0.9 m), `rubble`, `rammed_earth`, `packed_earth`. Shared with the foundation as they are: `ashlar` twice, `plaster`, `planks`, `marble_polished`, `metal_plain`, `mudbrick`, `front_mud_*`.

**25 patches, 16 of them not in the atlas before.** That is one more than the limit of 15. If rows run short, `rammed_earth` goes first (ashlar or mudbrick can stand in), then `packed_earth`.

## Wanted

### cyclopean
- **Used by:** an-limestone-cyclopean; Andes, fortification. Now `inca_masonry` in the scale of a house wall
- **Units:** limestone, 1 to 4 m wide and as high, the largest at the foot and at corners; faces swell by 5 to 15 cm (estimated from photographs)
- **Laying:** each stone cut to its neighbours, no through joints; three walls one above the other
- **Joints:** dry and hair-fine at the bottom of a valley of 5 to 10 cm
- **How it wears:** hardly; black streaks from the top, pale lichen, orange iron stains
- **Nearest existing pattern:** `polygonal` with size 1.8, sizeJitter 0.6, bulge 0.10: one patch of 48 rows

### talud_tablero
- **Used by:** temples of Mesoamerica, eras 1 to 3
- **Units:** a framed panel with a flat rim, standing out over a sloping foot by 5 to 15 cm; rim of slabs 0.3 to 0.6 m; all under lime plaster, white or red
- **Better as real geometry:** the panel and its rim are as large as a step of the pyramid

### tile_shingle_glazed
- **Used by:** sa-tile-siam-glazed. Flat tiles of 0.21 x 0.12 m with a pointed end, each row shifted by half; field orange, border green, edge white
- **Nearest existing pattern:** `tile_plain`, butt "pointed", enlarged 3 times. The borders need geometry or a second paint

### front_stucco_arcaded, front_brick_arched, front_concrete_balconies
- **Used by:** houses from era 4 on in all five cultures. Expected from europe-modern; the colours are here: sa-stucco-colonial, sa-brick-red-colonial, sa-painted-concrete, ea-brick-red, ea-brick-grey-shikumen, ea-painted-concrete, me-limewash-colonial, an-whitewash-colonial, an-brick-hollow, oc-coral-lime-plaster
- **Shophouse:** arcade (five-foot way) at least 1.5 m deep, shutters with slats above, cornices that carry the black of algae

## For the graphics session: real geometry

- **East Asia:** ridges built up 0.3 to 0.6 m high with end ornaments; eaves 0.15 m thick with a row of round tile ends; a fascia of painted rafters under them. Without these the roofs stay folded sheets.
- **Thatch everywhere:** eaves 0.35 to 0.9 m thick (Japan), 0.2 to 0.4 m elsewhere; a ridge cap 0.4 to 0.8 m wide.
- **South Asia:** chhajja ledges, domes of pavilions with a lotus base.
- **Mesoamerica:** roof combs; the overhang of tableros.
- **Andes:** walls that lean inwards by 3 to 5 degrees; gables of steep roofs; the zigzag of Sacsayhuaman.
- **Oceania:** rounded ends of fale roofs; platforms with a rim of larger stones.
