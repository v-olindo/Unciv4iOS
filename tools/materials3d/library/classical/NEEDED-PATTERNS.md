# Patterns of the group classical

## Written here

`tools/materials3d/patterns/classical.py`. Real measures are in the `buildUp` of each material's JSON.

| Pattern | Rows | What is modelled | Used by |
|---|---|---|---|
| `front_italian_upper`, `front_italian_ground` | 32 each | windows in stone frames with cornice and board shutters, double lights under arches; below round arches of voussoirs, barred windows, studded doors, a base of blocks | Mediterranean 2 to 3 |
| `front_persian_upper`, `front_persian_ground` | 32 each | blind walls of earth render, pointed niches, openings in threes with lattices, parapet of bricks on edge; porches of brick with benches, stalls | Near East 2 to 3 |
| `front_cairo_upper`, `front_cairo_ground` | 32 each | plaster with bays of turned wood on brackets; blocks of 390 x 600 mm below, portals striped red, pointed stalls | Egypt 2 to 3 |
| `front_iwan` | 32 | an arcade of pointed arches, with spandrels of tile (Near East) or courses of red stone (Egypt) | mosques, from 2 |
| `front_sahel_upper`, `front_sahel_ground` | 32 each | round piers of earth, rows of palm beams, pairs of small arches in a board, strokes of the hand | south of the Sahara 0 to 3 |
| `front_framed_upper`, `front_framed_ground` | 32 each | concrete posts every 6 m and slabs, red brick between, roller shutters, balconies | Egypt 7 |
| `banded` | 48 | stone courses and bands of brick, numbers and sizes as parameters | Byzantium, Ottomans, Toledo |
| `striped_ashlar` | 48 | every other course of another stone | Tuscany, Syria, Cairo |
| `reticulate` | 48 | squares of tuff set on edge, 85 mm | Rome |
| `hand_render` | 48 | mud put on with the palm: sweeps that cross, ridges where they meet, cracks, runs of rain | Sahel, Egypt, Najd, Mesopotamia |
| `bannai` | 48 | glazed bricks on end in plain brickwork, joined into a net of lines | Near East 2 to 4 |
| `ishtar` | 48 | blue glazed brick, two rows of bulls in relief (2 x 0.95 m), rosettes | Near East 0 to 1 |
| `egyptian_relief` | 48 | sandstone in courses of 690 mm, a row of figures and columns of signs, sunk 30 mm, colour left in them | Egypt 0 to 1 |

## Wanted

### calcada
- **Used by:** mo-calcada; Mediterranean 4 to 7, squares and pavements. Now `setts` with cubes of 50 mm
- **Units:** cubes of limestone, 50 mm (40 to 60), split by hammer, faces flat to 3 mm, arrises sharp
- **Laying:** in rows that bend into waves, white ground with waves of black, a wave about 1 m long and 0.5 m high; bedded in sand, rammed
- **Joints:** 5 mm, 5 mm deep, sand
- **Profile:** flat; polished by feet
- **How it wears:** cubes come loose at the edges and along roots
- **Colours:** white #C6BDA8, black basalt or limestone #3A3A3C
- **Parameters:** length of the wave, share of black
- **Nearest existing pattern:** `setts`
- **Sources:** [med_modern](../../../../docs/ios-port/materials/classical/med_modern.md)

### brick_undulating
- **Used by:** the great walls around temples; Egypt 1. Now `mudbrick`
- **Units:** sun-dried brick of Nile mud, 400 x 195 x 120 mm
- **Laying:** courses that hang like a rope in one stretch of wall and arch in the next, each stretch some 15 m long (estimated)
- **Joints:** 15 mm of mud, washed out 10 mm deep
- **How it wears:** rounded, the foot eaten by salt
- **Nearest existing pattern:** `mudbrick`
- **Sources:** [egypt](../../../../docs/ios-port/materials/classical/egypt.md)

## Real geometry that the buildings need

For the graphics session. What is under 30 cm as drawn stays in the maps. Sizes marked est. are estimates.

| Where | What | Size |
|---|---|---|
| Sahel: mosques, palaces, rich houses | bundles of palm beams out of the wall, cones on the parapet | beams 80 mm thick, 0.6 m long; the maps have them for the fronts of houses only |
| Sahel, Egypt, Near East: flat roofs | parapet with a round top, spouts | 0.3 to 0.9 m high, spouts 0.1 m wide, 0.3 to 0.5 m long (est.) |
| Cairo, Jeddah | the largest bays of turned wood as boxes | 1.8 x 1.9 m, 0.5 to 0.9 m out |
| Mesopotamia | stepped battlements; buttresses of ziggurats | 1 to 1.5 m wide in 3 steps; 2.5 m wide, 0.5 m deep, every 4 to 5 m (est.) |
| Iran | windcatchers, the frame of the great arch standing above the roof | |
| Italy | eaves on brackets, the cornice of palaces, quoins, battlements with a notch | eaves 0.8 to 1.5 m out, cornice 1 to 2.5 m high (est.) |
| Mediterranean roofs | ridge row of tubes, ends of tubes at the eaves | tubes 190 mm wide, 90 mm high, one every 230 to 250 mm |
| Greece and Turkey, from era 6 | solar water heater: panel and tank on the roof | panel 1 x 2 m, tank 0.5 m thick (est.) |
| Roman streets | kerb and stepping stones | kerb about a third of a metre high |
