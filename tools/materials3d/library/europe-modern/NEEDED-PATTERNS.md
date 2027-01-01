# Patterns this group needs

Done by this group: `front_timbered_*`, `front_logs`, `front_brick_*`, `front_render_*`, `bark_sheets`, `felt_cover`, `asphalt_road`.
In order of use. Numbers marked (e) are estimates; the others have their source in `docs/ios-port/materials/europe-modern/*.json`.

## front_weatherboard_upper, front_weatherboard_ground

- **Used by:** am-weatherboard, am-siding, na-clapboard; America 3 to 8, NorthAmerica 4 to 8
- **Units:** boards 3.6 m long (e), 64 to 137 mm showing, lower edge 16 mm thick (e), feathered upwards
- **Laying:** horizontal, each over the one below by some 30 mm (e), butt joints scattered; corner boards 100 mm wide (e), proud by 20 mm
- **Joints:** none filled; a line of shade under every board
- **How it wears:** paint flakes at lower edges and sills, green on the north side
- **Colours:** boards in the house's colour, trim white or the other way round; sash windows six over six, shutters dark green
- **Parameters:** exposure 0.12, trim width 0.10
- **Nearest existing pattern:** planks, horizontal
- **Sources:** america.md

## front_curtain_wall

- **Used by:** common-glass-tinted, common-glass-coated, common-aluminium; all cultures 6 to 8
- **Units:** panes 1.42 m wide (Seagram, taken from a photograph) or 1.5 (e); storey 3.65 m, of it 1.1 m opaque panel
- **Laying:** strict grid; mullions 120 mm wide and proud; every pane tilted against its neighbour by a fraction of a degree, so that each mirrors another piece of sky. That, not the colour, makes glass
- **Parameters:** module, storey, spandrel, mullion, tilt 0.3 degrees (e)
- **Shader:** mirrors 0.05 to 0.06 (tinted), 0.13 (modern), 0.25 (coated), 0.42 (mirror glass) head-on; the shader has 0.04 for all but metals
- **Nearest existing pattern:** glass
- **Sources:** modern-fabric.md

## front_panel_housing

- **Used by:** common-concrete-panels, ee; all cultures 6 to 8
- **Units:** concrete panels 2.80 m high (WBS 70), 2.6 to 3.6 m wide (deduced from the spans)
- **Laying:** grid without bond, one window or balcony each
- **Joints:** 20 mm (e), sealed with a band some 12 cm wide (e) that is lighter or darker than the panel and wanders a little
- **How it wears:** dark runs below the joints, patches of new insulation
- **Nearest existing pattern:** concrete with `panel`

## sod

- **Used by:** eu-turf; walls and ramparts, 0 to 4
- **Units:** sods 0.61 x 0.41 x 0.08 to 0.10 m, grass side down
- **Laying:** like brick, two or three deep, every third or fourth course across (e), the face leaning inwards
- **Joints:** none; roots bind them; gaps filled with earth
- **How it wears:** slumps, edges round off, grass sprouts on ledges and top
- **Nearest existing pattern:** mudbrick

## palisade

- **Used by:** am-palisade, na-palisade, steppe-larch
- **Units:** trunks 0.15 to 0.30 m thick, 3.7 to 4 m high (Ganondagan), tops hewn to points
- **Laying:** upright, side by side, gaps to 3 cm; James Fort: a thicker post every 6.1 m
- **Nearest existing pattern:** planks

## log_street

- **Used by:** ee-street-logs
- **Units:** logs split in half, 0.22 m wide (e), up to 1 m in Novgorod, 4 m long (e), flat side up, across the street on three rows of thin logs lengthways
- **How it wears:** hollow in the middle, earth in the gaps; laid anew every 20 to 25 years on top of the old one
- **Nearest existing pattern:** planks, turned by a quarter

## setts_arcs

- **Used by:** common-setts-arcs
- **Units:** cubes of 9 cm; segments of arcs 1.3 m wide, rising 0.25 m
- **Nearest existing pattern:** setts
