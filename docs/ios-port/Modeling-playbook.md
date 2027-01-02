# Modelling playbook

What has worked, what has failed, and what every modelling session should use. Kept by the orchestrator from
its reviews and the owner's reactions; sessions add what they learn under "From the sessions" in their own
branch, and the orchestrator folds it in at merge. Read it before you model; re-read it after each merge of
`claude/nifty-feynman-tzh6tc`.

The bar is `screenshots/wonders/MountFuji-moment-after.jpg`: researched from references, and set into its
surroundings as if it belongs there.

## What the owner has accepted, and why it worked

| Work | What made it work |
|---|---|
| Mount Fuji and the natural wonders | Research first; one landform with its own ground, blended into the terrain; fitting trees around it |
| Blender Warrior (`tools/models3d/studio`) | A proper base body (MakeHuman, CC0) instead of built limbs; rig with IK and wrist limits; cloth simulated; three different men; actions instead of hand-set angles |
| Blender wonders: Petra, Statue of Liberty, Cristo Redentor, Colossus | One `.py` per wonder; high-poly detail baked; the wonder brings its own rock or base; four stages of building |
| First-era towns, second attempt | Dense towns; each culture differs in plan, roof shape, wall type and colour; the palace has presence; nation's colours in cloth |
| Rome in Blender | Temple on a pale podium gives value contrast; courtyard houses; worn apron around the wall |
| Railway junctions, town edges | Fixed by rule (one `Clearing` everything asks; track laid by rules for blades, frogs, check rails), with tests over every case, not case by case |
| Bridges | Pieces modelled in Blender, assembled along the way by the game; abutments in the banks |

## What was sent back, and why

| Work | What was wrong |
|---|---|
| Models from numpy vertex generation (units, buildings, wonders before 1 Jan 2027) | Owner: "not pure generations". Computed shapes look computed |
| First Blender horse | Built from tubes without reference: no anatomy landmarks, cylinder legs, rope mane, flat coat. A rig does not save a bad mesh |
| First-era towns, first attempt | Better single models, worse towns: empty yards, cultures converged on thatched huts, palace shrank, colours gone |
| PBR, first bake | Modelled patches were good; the bake to 48 rows threw the detail away; towns got darker and muddier; nothing glinted |
| Stage-1 units | Stiff straight arms, blob faces and hands, flat white cloth, plain skin |
| Close-ups through a test lens | Evidence must be at true iPhone pixels, or labelled; a man is about 100 px tall at the old closest zoom |
| Units made twice as tall at the closer zoom | Giants beside toy towns |

## Rules that follow

1. **References before geometry, and many.** Several views, plans, museum pieces, motion. Set them as image
   planes and match silhouettes. Put your render beside the photographs before showing it to anyone.
2. **Start from a sound base** for anything organic (body, horse, camel): an openly licensed anatomical base
   mesh, or a sculpt from anatomical plates. Never limbs from primitives.
3. **Model in Blender (bpy), high-poly first,** then LODs, proper UVs, Cycles bakes, Principled materials mapped
   to the game's PBR roles. numpy only for export, packing and measuring.
4. **The thing brings its own ground** and meets its neighbours: base, apron, worn earth, abutments. Ask the
   `Clearing` so nothing grows or runs through it.
5. **Readable at the default zoom on a phone outdoors:** value contrast between roof, wall and ground; nation's
   colour visible; silhouette first. Check default zoom before close zoom.
6. **Differ on purpose:** cultures by plan, roof, wall and colour; figures in a group by build, face, pose and
   timing; nations by the real thing they used.
7. **Fix by rule with a test over all cases** wherever two things meet.
8. **Alive:** no locked limbs; working parts; actions checked frame by frame against reference.
9. **Detail where it can be seen:** full meshes and textures only past the old closest zoom, for what is on
   screen; state triangles, draw calls and memory, and a battle of 180 on a Large map.
10. **Honest evidence:** true pixels, GIFs for anything that moves, old beside new, the worst case as well as
    the best, and what is still weak.
11. **One shared exporter and checker** (`tools/blender3d`); rebuild packed `.bin` files from sources, never
    pick a side of a binary in a merge.

## Sources

| Source | State |
|---|---|
| Wikimedia Commons / Wikipedia | Reachable but throttled for the shared address: standard thumbnail widths only (250, 330, 500, 960, 1280), one request at a time, honour `Retry-After`, cache everything |
| The Met open access (CC0) | Object endpoint works; search offline in `MetObjects.csv` on GitHub; rich in arms, armour, dress, ship models |
| physicallybased.info | Reachable; material values |
| Openverse | Allowed but useless without a registered key (10 anonymous searches a day for the shared address) |
| Anything else | Do not work around the network rules; list the hosts and why at the top of your report |

## Open questions

- Units at the closer zoom: same size as at other zooms, or enlarged?
- A shared reference library branch so no picture is fetched twice (not built yet).

## From the sessions

(Add what you learn here: tool, setting or trick, what it fixed, and a picture.)

**Where things meet water and ways** (`tools/ways3d`, second continuity session)
- **Measure, then assemble.** One long quay or bridge never fits a real shore. Measure where the land and the water are, smooth that line, and lay short pieces (0.10) along it, each stretched by a few per cent. No seams are seen, and one piece serves every shore.
- **Mirror the piece instead of modelling two:** a negative `scaleZ` in `BuildingBatch.add` gives the other end or the other side.
- **Let what is walked on carry the road's own texture** and be swapped at run time (`BuildingBatch.Cover`). A deck with its own paint looked like another road as soon as the materials changed.
- **The far version has to be whole.** Leaving out every second post is fine; leaving out a wall shows holes as soon as the camera moves back.
- **Say at the end of everything what it turns into.** Ends were the worst part each time: taper the pavement, lead a return wall into the land, sink it into the bank.
- **Look at a sheet before the game:** `tools/ways3d/build.py --preview sheet.png quay@1 mole@1` renders pieces in Cycles in a few seconds.
- **After every merge, test that the packs can be read.** One was merged in the old format, and no bridge was drawn; nothing failed until `CoastsTest` asked for every piece in every age.
- **Same map, same nations on both sides of a pair,** or the picture proves nothing.
