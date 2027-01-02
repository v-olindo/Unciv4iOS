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

### Continuity: pieces from Blender, laid by rule

[Before and after](screenshots/continuity/stage2-junctions-zoom7.jpg), [a late game](screenshots/continuity/stage2-zoom7-true-late-materials.jpg). Files: `tools/tracks3d/track.py`, `TrackModel.kt`.

- **Model short straight pieces, let the game bend them.** 0.05 to 0.1 long, no faces at ends that go on, nothing uneven within a hair of them (a vertex group keeps the noise off). Every corner asks the curve for its place, so 57 junctions, hills and slants need no model of their own.
- **Keep the layout apart from the drawing.** Where rails, sleepers, frogs and kerbs lie is pure geometry with tests over all cases; flat strips and modelled pieces both read it, so they cannot disagree.
- **Draw close-up models over the flat ones, do not swap.** Nothing is missing while they are made, and no edge shows.
- **When triangles run out, make things simpler, never leave some out.** A flat tile beside a modelled one was the worst fault of this stage, and the totals did not show it, only a picture of a six-way junction did. Look at the heaviest case at full size.
- **Blender's y is minus the game's z.** What is at +y lies to the left of the way. Mirrored kerbs looked nearly right.
- **Draw true widths larger than life where they are under two pixels** (rails, grooves), and say so in the file.
- **A curve needs its neighbours.** On one tile a sharp bend has a radius of 8 gauges; begun on the tile before, 14.
- **Packs of all tools have one format.** After a merge run every `build.py`, also those of others: one old pack stops all buildings from loading.

### World wonders in Blender

[Machu Picchu on its mountain and in a town](screenshots/wonders/sites-Machu-Picchu.jpg), [fine model, simple model and maps](screenshots/wonders/StatueofLiberty-model.jpg). Files: `tools/wonders3d` (its README lists every setting and fault), [Built-wonders.md](Built-wonders.md), [Wonder-sites.md](Wonder-sites.md).

- **Look for a scan first.** Museums, surveyors and photographers give away scans of many monuments (CC0, CC BY). A scan as the core, cleaned and lit anew, beats hours of sculpting; what it lacks (pedestal, rock, roof) is modelled to photographs. Check who really made it: some are copies of others' work.
- **Scans come broken.** Archers as thousands of scraps do not simplify. Make a closed skin around them (voxel remesh) for the simple version, and bake the scan onto it.
- **Model the land with the monument, then choose the land.** A wonder that looked right alone looked dropped onto a flat lawn. What mended it was two things together: ground of its own that fades out in tongues, and a tile like the real place, chosen by rule.
- **A landform replaces the landform.** Machu Picchu on top of the game's own mountain is two mountains. Take the game's away and leave a foot (`Relief.Plinth`), as with Fuji.
- **Level ground hangs over a slope.** Let the ground of the model bend to the land (`o["bends"]`), and lift the wonder a little where the land would rise through its floor.
- **Simplify by what is seen, not by a round number.** At 900 triangles ground and ditches closed up into one large triangle; at 2,400 all was there. Look at the simplest version close by: some devices show it there (Economy).
- **Hundreds of copied bushes fill the memory** (11 GB, and the process is killed). Make six bushes and place instances of their mesh.
- **`matrix_world` is stale in scripts** until the scene is updated; use the matrix you set yourself.
- **Building stages cost little if all share one bake:** every face knows from which to which stage it is there, and sorting by that makes each stage a few ranges of one mesh.
