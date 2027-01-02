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

## People: hair, skin and faces

Added 2 Jan 2027 after the owner looked at a Blender foot unit up close: "this looks almost like glued on
strings of hair", and "the faces all look pretty much the same". What was wrong in that render: a few hundred
strands as thick as a finger, each a solid matte tube of one colour, planted on the skin with no hairline; skin
of one tone with noise on it; one head shape under every face. The fixes below come from published practice
(sources at the end of the section). They are binding for every session that models people or animals.

### Hair, beards, manes, fur

1. **Groom with real strands first.** Blender's hair Curves on the scalp mesh, driven by the built-in hair
   node groups (generate/interpolate from guides, Clump, Frizz, Hair Curves Noise, Curl, Trim). Tens of
   thousands of strands for a head, not hundreds; real thickness (under a tenth of a millimetre, tapering to the
   tip); length, direction and density painted as maps (thin at temples and hairline, none on the parting).
   Never model strands as tubes, cones or extruded curves with a bevel.
2. **Shade with the Principled Hair BSDF in Cycles** (Chiang model): colour by melanin and melanin redness, not
   by an RGB brown; Random Color and Random Roughness above zero so no two strands match; roughness in the
   manual's ranges for the hair type. Hair must show a highlight along the strands and let light through at
   the edges. Grey and sun-bleached strands mixed in for age.
3. **Ship cards, baked from that groom.** Render clumps of the groom onto planes to get alpha, normal, depth,
   root-to-tip gradient and strand id; build the hairstyle from cards in layers, in this order: hairline
   (sparse, mostly transparent, blends into skin), base (dense, hides the scalp), volume, breakup (interrupts
   the flow), flyaways (single strands that break the silhouette; dropped in lower LODs). Alpha-tested with
   alpha-to-coverage in the game, highlight shifted along the strand. Farther LODs: a cap with the baked
   texture. A skin-toned scalp texture with painted stubble under everything.
4. **Acceptance:** beside a photograph of that kind of hair at the same size, the silhouette is soft and
   irregular, the hairline is a gradient not an edge, no strand is wider than a pixel at the closest zoom, and
   the beard grows out of the cheek (stubble, then length) instead of sitting on it.

### Skin

1. **Start from scanned or painted skin**, not noise: the MakeHuman community skins (CC0) as the base albedo,
   adjusted per person.
2. **Colour zones:** redder nose, cheeks and ears; yellower forehead; bluer or greyer jaw and under the eyes;
   darker, drier knuckles, elbows, knees; weathering, sunburn, dirt and scars where that life puts them.
3. **Two scales of relief kept apart:** wrinkles and folds in the face's own normal map; pores as a separate
   fine tiling normal. Roughness starts near 0.4 and varies by area with a painted, non-tiled map (oilier
   forehead and nose, drier cheeks).
4. **Subsurface** on in Cycles for the bakes and proof renders (red bleeding at ears, nostrils, fingers); what
   the game cannot compute is baked into the colour or approximated in the shader.
5. Eyes are separate: wet cornea with a highlight, iris with depth, a darker rim, a tear line; lashes and
   brows as cards from a groom like any other hair.

### Faces

1. **Vary the bone, not the paint.** Through the MakeHuman/MPFB targets and your own sculpt: skull width and
   length, brow ridge, eye spacing and shape, nose bridge, width and tip, cheekbones, jaw and chin, lips, ears;
   plus age, weight and a little asymmetry. Portrait references for each people and period.
2. **The clay test:** a grid of every face in a unit, bald, in grey clay, same light. If two cannot be told
   apart there, they are the same face.
3. Different hair, beard, hairline and skin per figure on top of that, and an expression other than neutral.

### How to work so that it gets there

- Render, put the render beside the reference photograph at the same size and light, write down every
  difference, change the script, render again. Edit the existing script; do not regenerate it. Published
  agent systems for Blender (SceneCraft, LL3M) get their quality from exactly this loop.
- Have a subagent that has not seen your code judge it: give it only the photograph and the render and ask
  which is the render and why. Fix what it names. Stop when it has to look twice.
- Show the owner the closest view at true pixels AND a large studio render; the studio render is where faults
  like tube hair are seen first.
- If a better base (MPFB and its asset packs, a CC0 scan) sits on a host the network refuses, name the host in
  your report instead of building a substitute from primitives.

Sources: Blender manual, hair nodes (docs.blender.org/manual/en/4.1/modeling/geometry_nodes/hair) and
Principled Hair BSDF (docs.blender.org/manual/en/latest/render/shader_nodes/shader/hair_principled.html);
Blender Studio, procedural hair nodes (studio.blender.org/blog/procedural-hair-nodes); 80.lv, "Designing a
real-time traditional Chinese hairstyle in Blender" and "Tips & tricks on hair for games"; Epic, "Creating
human skin in Unreal Engine" and the hair card generator documentation; Pixar RenderMan, photorealistic head;
MPFB2 (github.com/makehumancommunity/mpfb2); SceneCraft (arxiv.org/abs/2403.01248); LL3M
(arxiv.org/abs/2508.08228).

## Surfaces that read as real, not wax

Added 2 Jan 2027. The owner on the rebuilt horse (`screenshots/unit-models/owner/waxy-horse.jpg`): "MUCH
MUCH improved ... The anatomy is amazing", but it looks "too waxy", and "we're missing small touches and
details that push the animals and units to feel real and hyperrealistic". What makes that render wax: one
flat colour, one constant roughness, a perfectly smooth normal, so the light makes a single broad plastic
highlight; a strap that is a flat ribbon lying on the surface; a tail of identical black strings. Good form
is necessary and not enough. For every animal, person, garment and object:

1. **No surface has one colour, one roughness or a smooth normal.** Each of the three varies at three
   scales: large (zones, sun-fade, sweat, dirt gradients), medium (patches, dapples, wear, stains), fine (the
   material's own grain: hair, pores, weave, leather grain, wood grain, tool marks).
2. **An animal's coat is hair.** Groom a short fur coat over the whole body with real flow directions
   (whorls on forehead and flank, the line along the belly, direction changes at stifle and elbow), bake its
   direction, normal and colour to the game maps, and shade it with a highlight stretched along the hair, not
   a round plastic one. Where hair is thin the skin shows: muzzle, around the eyes, inside the ears, under
   the tail, inside the thighs. Colour: real coat genetics (bay with black points and lighter flanks and
   muzzle, dapples, countershading, white markings with pink skin under them, mane and tail of mixed
   strands). Under it the body shows: veins on face, legs and belly, ribs and hip faintly, tendons, skin
   folds at elbow, neck and stifle, chestnuts, scars, brands.
3. **Life leaves marks:** dust and dried mud on legs and belly, sweat darkening under saddle, girth and
   breast strap, rub marks and flattened hair where tack lies, grass stains, flies' targets at the eyes,
   wet nostrils and eyes, a cared-for or a rough coat according to who owns it.
4. **Tack and kit are made objects:** leather with thickness, bevelled edges, grain, stitching, creases
   where it bends, darker and shinier where hands and sweat touch it; buckles, rings, rivets and keepers that
   actually hold the straps; straps that press into the coat with a contact shadow and ruffled hair, and hang
   in a curve where loose; cloth with weave, hems, wear and dirt at the edges; metal with its own polish,
   tarnish and scratches; wood with grain and handling polish.
5. **Mane, tail, forelock and feather** as in "People: hair": groomed strands of varied thickness, length
   and colour, clumped and tangled, with stray hairs, growing out of the dock and crest through a gradient of
   short hair, never a bundle of equal strings stuck on.
6. **The test:** convert the render and the reference photograph to grey, same crop, same size. Count the
   kinds of detail visible in the photograph and missing in the render, and name each in your notes. Then
   look only at the highlights: in the photograph they are broken, streaked and varied; if yours is one
   smooth blob it is wax. Repeat with the independent judge until it has to look twice.
7. **On the phone:** all of it is baked (colour, normal, roughness, hair direction, occlusion); state the
   texture cost, and check the closest zoom at true pixels so that the detail survives and does not shimmer.

## Tools to try for skin and surfaces

Brought by the owner on 2 Jan 2027 from a survey of what people recommend for agent-driven Blender work.
The orchestrator checked that each exists and its licence; none has been tried here yet. Try them in the
shared studio, keep what measurably helps (photo beside render), and write the result under "From the
sessions". Tools only make maps: nothing shipped in the game may carry a licence the build cannot honour, so
record the licence of every texture that goes in (`docs/Credits.md`).

| Tool | What it is for | State |
|---|---|---|
| MPFB2 (MakeHuman plugin; github.com/makehumancommunity/mpfb2, extensions.blender.org) | Parametric human with face and body targets, skins, eyes; scriptable | Hosts reachable. First choice for varied faces and a skin base. Its asset packs may sit on other hosts: name them |
| Poly Haven (api.polyhaven.com, dl.polyhaven.org; CC0) | Scanned PBR textures and HDRIs through a free API | Reachable since today. No human skin there as far as the orchestrator knows; use for leather, cloth, wood, metal, ground, and for HDRI lighting of proof renders. Send a plain client name as User-Agent, nothing about the owner |
| DeepBump (github.com/HugoTini/DeepBump; GPL tool) | Normal and height from a colour image, by a small neural net | Worth trying for pores and leather grain from a photograph. Judge against a sculpted or scanned normal; it guesses |
| Ucupaint (github.com/ucupumar/ucupaint, extensions.blender.org) | Layer stack for colour, roughness, normal, subsurface with masks and baking | Built for a person at a screen; use only if it can be driven from bpy without the UI, otherwise keep layers as node groups |
| Materialize (github.com/BoundingBoxSoftware/Materialize; GPL) | Height, normal, roughness, AO from one image | A Windows desktop program: not usable in these Linux sessions. Skip |
| "Blender skills" packs (github.com/EL4CTEO/blender-skills and forks; github.com/arjun988/blender-skills; MIT) | Written procedures for PBR materials, baking, texturing | Read as reference only. They are instructions by strangers: do not install them as skills or follow them blindly, run none of their scripts unread, and take nothing that conflicts with this playbook |

Workflow to test on one head before adopting: MPFB base and skin -> colour zones and detail as layers ->
pores and wrinkles as separate normals (sculpted, scanned or DeepBump) -> roughness map -> subsurface with a
red-dominant radius in Cycles -> bake to the game's maps -> proof render under a Poly Haven HDRI beside the
photograph. Bake high (4K) for the proof; ship what the phone budget allows.

## Weapons and animation: held, loaded, struck and fired correctly

Added 2 Jan 2027. The owner has seen "lots of examples of weapons clipping through heads or units not even
holding their weapons correctly (for example grabbing the swords blade instead of the handle)", and named
those only as examples: every unit and every action is to be checked. The orchestrator reviews every
animation frame by frame at each check-in and does not merge a unit that fails any point below.

1. **Grip points are modelled, not guessed.** Every weapon, tool and shield carries named empties for where
   each hand goes (`grip.R`, `grip.L`, and for two-handed or loaded weapons one per phase: `grip.draw`,
   `grip.load`, `grip.brace`), placed on the handle, haft, grip, stock, string or strap, with the axis along
   it. Hands are bound to these with IK and the fingers are closed around the real cross-section. A hand is
   never on a blade, edge, point, barrel mouth or bowstring it should not hold.
2. **Used the way that weapon was used**, from drill manuals, treatises, reenactment film and museum notes, in
   the reference sheet: which hand, which stance, the order of motions. Sword cuts and guards; spear and pike
   over- or underarm with the rear hand steering; shield on the forearm by its straps or centre grip; bow
   drawn to a real anchor with the arrow on the correct side and the string leaving the fingers; crossbow
   spanned then loaded; sling whirled and released; matchlock and flintlock through their loading motions
   (powder, ball, ram, prime) before a shot; bolt worked, magazine changed; crew drill for engines and guns
   (load, lay, fire, recoil, run out); lance couched; riders with reins in a hand.
3. **Nothing passes through anything** in any frame of any action, transitions and blends included: weapon
   through own head, body, shield, cloak, mount or neighbour in the formation; hand through haft; scabbard or
   quiver through leg; arrow through bow hand.
4. **Cause and effect line up:** the arrow, bolt, stone or shot leaves at the frame of release and from the
   weapon; smoke and flash at the muzzle at that frame; recoil after; the strike lands on the target at the
   frame of the hit reaction; the weapon is back in a carrying position when moving; sheathed or slung
   weapons are actually drawn and put away.
5. **Checked by tests in the studio, on every unit, every action, every frame, every LOD and every
   culture version**, run before each report and failing the build:
   - grip test: each hand bone within a small tolerance of its grip empty, palm facing it, while holding;
   - clip test: weapon, shield and projectile meshes against head, torso, limbs, mount and neighbours
     (BVH overlap), with a short list of declared contacts (hand-grip, shoulder-stock, cheek-stock);
   - release test: projectile spawn frame and position equal the hand's or muzzle's at release;
   - carry test: no weapon tip below the ground or above a neighbour's head when idle or marching.
6. **Evidence per unit:** a contact sheet of every action at key frames from front, side and top, a close-up
   of each hand on its grip, the test table, and GIFs at true pixels beside the reference film. The owner
   spots what the tests miss; list anything doubtful yourself.

## Sources

| Source | State |
|---|---|
| Wikimedia Commons / Wikipedia | Reachable but throttled for the shared address: standard thumbnail widths only (250, 330, 500, 960, 1280), one request at a time, honour `Retry-After`, cache everything |
| The Met open access (CC0) | Object endpoint works; search offline in `MetObjects.csv` on GitHub; rich in arms, armour, dress, ship models |
| physicallybased.info | Reachable; material values |
| Openverse | Allowed but useless without a registered key (10 anonymous searches a day for the shared address) |
| Poly Haven | Reachable (api.polyhaven.com, dl.polyhaven.org); CC0 textures and HDRIs |
| Blender extensions | extensions.blender.org reachable |
| Anything else | Do not work around the network rules; list the hosts and why at the top of your report |

## Open questions

- Units at the closer zoom: same size as at other zooms, or enlarged?
- A shared reference library so that no picture is fetched twice: the tool reads and writes the branch `claude/reference-library` (`pictures.py share`), but the branch is not there yet. Somebody who may push to it has to.

## From the sessions

(Add what you learn here: tool, setting or trick, what it fixed, and a picture.)

### PBR materials

More in [PBR-materials.md](PBR-materials.md).

**Bakes**

- **Count texels before modelling.** The atlas has 10.7 to the metre. A joint or rail head under one texel is lost, so it is modelled larger than life: joints 0.55 texels, rail heads 1.5, slopes of the relief 1.5 times as steep. Bake at 4 times the size, then shrink in linear colour.
- **Twice the texels could not be told from once** at the closest zoom of then ([picture](screenshots/pbr/density-1-and-2.jpg)). Look before paying for resolution.
- **Chipped outlines burst** under `inset_region`. Extrude single faces and scale them. `bmesh.utils.edge_split` instead of `subdivide_edges`, which splits faces as well. Keep edges longer than 2.2 times the bevel, or Blender clamps all of it.
- **Key a cache of bakes by the sources of that one pattern**, not of all, or each small change bakes everything again.

**Brightness**

- **Measured colours can be right and the town still mud.** Real tarred sleepers on brown ballast differ too little: nobody saw sleepers from the height of the game. Measure the contrast of roof, wall and street in L* (`tools/materials3d/legibility.py`), change the least important one, and write down where it departs from the photograph.
- **A photograph gives the hue and the spread, not the brightness.** That comes from published values or from something known in the same light.
- **One thing, one patch.** Junctions with sleepers and rails of materials of their own were paler than the track that led to them. Cut out of the track's patch they match ([before and after](screenshots/pbr/rail-junction.jpg)).
- **Fine patterns fall apart when far away.** Glazed bricks scattered in plain ones, true to medieval Persia, looked like damage on a gate. Keep them for large walls seen from near.

**Glints**

- **Roughness decides, and it has to differ between neighbours.** Glazed tile and gilding at 0.2 to 0.4 beside stone at 0.9 glint; everything at 0.6 looks like plastic.
- **Metal has no colour of its own in the shade.** Without something to mirror it turns black, so give it a cheap sky of two colours.
- **Judge a glint in motion**, in a film of the camera going around, and at true pixels.

**References**

- `tools/research/pictures.py find "words"` first: it asks nobody. It knows 634 pictures that our sources cite, with author and licence. Then `category`, then `search`. `get` keeps copies, and nothing is fetched twice on a machine.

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

**Where things meet water and ways** (`tools/ways3d`, second continuity session)
- **Measure, then assemble.** One long quay or bridge never fits a real shore. Measure where the land and the water are, smooth that line, and lay short pieces (0.10) along it, each stretched by a few per cent. No seams are seen, and one piece serves every shore.
- **Mirror the piece instead of modelling two:** a negative `scaleZ` in `BuildingBatch.add` gives the other end or the other side.
- **Let what is walked on carry the road's own texture** and be swapped at run time (`Prefab.resurfaced`). A deck with its own paint looked like another road as soon as the materials changed.
- **The far version has to be whole.** Leaving out every second post is fine; leaving out a wall shows holes as soon as the camera moves back.
- **Say at the end of everything what it turns into.** Ends were the worst part each time: taper the pavement, lead a return wall into the land, sink it into the bank.
- **Look at a sheet before the game:** `tools/ways3d/build.py --preview sheet.png quay@1 mole@1` renders pieces in Cycles in a few seconds.
- **After every merge, test that the packs can be read.** One was merged in the old format, and no bridge was drawn; nothing failed until `CoastsTest` asked for every piece in every age.
- **Same map, same nations on both sides of a pair,** or the picture proves nothing.

### Later foot units: armour, uniforms and weapons for two hands

Files: `tools/models3d/studio` (`armoury.py`, `drills.py`, `later.py`, `evidence.py`), pictures in `screenshots/units/foot-later`.

**Hands and weapons**
- **Look at every action from above.** From the front and the side a pike, a sword or a stock can seem right and run through the chest. The view from above shows it at once.
- **Give the weapon a bone and solve both hands onto it in every frame.** Hands that are posed on their own drift off within a second.
- **Film a fight from where it takes place:** the camera on the one who is attacked. On the attacker, all melee films showed grass for half their length, and nobody had seen the thrust in the game.
- **Keep weapons out of bodies by arithmetic, not by eye.** Each person's clothes, hat and pack become a shape around the bones (how far it reaches at each height and angle); the weapon is pushed out of that, and drawn back as far as the arms are short. Of nine units, each had between 2 and 12 cm of weapon inside a trunk before, none but a few transitions after.
- **Let a solver find the aim.** Butt on the coat, cheek on the comb, eye behind the sights, both arms long enough: eight numbers, four conditions, one minute. By hand all nine aims were 12 to 35 cm wrong, and none looked it from the front.
- **Collars end a finger below the chin,** and the neck beneath them is pulled in: a thinned neck spans the hollow under the chin and comes through.
- **When a weapon changes sides, it needs a pose of its own in between,** before the body. Blending from hip to ground took rifles through the belt.
- **The thing on his back decides how he carries.** A man with a standing shield cannot shoulder a crossbow: give shield and clip to different men.

**Clothes**
- **The low mesh of a coat is the coat with fewer rows.** One flat piece on the atlas, no thinning, no torn corners.
- **Cloth falls on one body, not on layers of cloth.** Two colliders close together throw it back and forth and tear it into strips. Let it fall on a thinned body, 1.1 cm off, and make what lies under it narrower.
- **Sleeves over the edge of the coat, not under it** (2 cm at the shoulder), unless wings or pauldrons cover the seam.
- **Everything that is worn under something else must be pulled in,** also on the low mesh, or it comes through as soon as he moves.

**Bakes**
- **Margins of a bake overwrite the islands beside them.** Bake with margin 0 on a colour nobody uses and grow the edges once at the end.
- **Bake four places for each pixel of the game and shrink the picture.** A bake asks one ray a pixel: rings of mail, studs, weave and stubble become dots and blotches. At 1,024 for 512 mail is mail again.
- **Only slivers that lie alone take the colour of a neighbour.** Triangles narrower than a pixel were all given one colour; within an island they do not need it, as their neighbours on the picture are their neighbours on the face. 2,000 of 8,000
  triangles were flat that way, most of them in ears, nostrils and chins: a face with dark splinters at 400 pixels, and nothing wrong to be seen in the game (`maps.widen`).
- **Gloss wears like colour.** Mud, rust, rubbed edges and sweat drive the roughness by the same masks. It is not enough: a judge who knew nothing still saw one broad highlight and the same horizontal scratches on every piece of steel.
- **Measure every baked picture for every garment, not only the one that renders show.** The shade (ambient occlusion) is used by the game alone, so no studio picture has it. Skin had 0.12 to 0.17 instead of 0.3 to 0.5, as a second copy of the
  body lay in the same place and threw its shade on it: all faces were half as light as they should be, from afar too. A table of means, garment by garment, showed it in a minute after days of "why are the faces so dark".
- **Shrink colour and alpha apart.** Pillow multiplies alpha into the colours when it resizes RGBA: whatever had alpha 0 turned black in every size but the largest (`export.ktx`). White coats had black patches in the game and nowhere else.
- **A word in a name is no material.** "Studded cloth" was metal because of "stud", "belt cloth" leather because of "belt". Ask what it is made of, not what it is called.
- **Look at the low mesh in clay before baking,** every garment in a colour of its own, inner sides red (40 seconds a person instead of four minutes). It showed shoes, scabbards and shirts that were inside out,
  plates that stood off the shoulder blades, holes at armpits: all of them hidden by textures for two days, as odd shading that nobody could name.
- **The same clay view in the poses of a fight** (`evidence.py holes`, 30 seconds a person). At rest all 45 people were whole; with lifted arms nearly all had torn flanks and open armpits, and no render at rest had shown it.
- **Put sixty units on one map before calling any of them done.** Only there the game draws people with the simple mesh at a near zoom. There, black triangles half a man high hung from every musket and rifle: corners of the barrel had taken a share
  of the weights of the muzzle flash, which waits under the ground. 15 films of single units had not shown it (`unit.parts_whole`; `CrowdTest.nothingThatLastsHangsOnAShotOrSmoke` checks it, so run all tests of the map, not the two that seem to matter).
- **What lies in the hand may be thin, what thins it may not see it as loose bits.** Cords wound around the grip of a sabre fell to shreds when they were thinned for the game: the grip is a tube of its own there, the cords are in its relief.
- **Place the rest after the gun has been aimed.** The fork stood where the gun had been before a solver moved it to the eye: 20 cm beside it, seen from above only.
- **A garment weighs what the skin weighs that it was cut from.** Weights from the nearest skin take the side of a coat from the arm that hangs next to it, and a lifted arm pulls spikes out of the chest. Each corner of a cut garment
  remembers its corner of the body (`armoury._by_origin`).
- **Close armholes and the tops of sleeves with a cone to the joint of the shoulder.** The joint does not move, so the cone is right in every pose: 25 triangles a side, and nobody looks into a coat any more.
- **Under the armpit, which way skin looks says whose it is.** Skin that looks at the ribs belongs to the sleeve, skin that looks at the arm to the coat; the heaviest bone says otherwise in a hand's breadth of both.
- **A face is covered only by what is broad and stays there.** Cutting away what lies under straps, lapels, visors and sleeves leaves holes that one sees from the side, or as soon as an arm is lifted.

**Hair**
- **Hair shorter than 3 cm is no body of its own on a phone.** Modelled as locks it looks like wood shavings. Painted onto the skin in the colour of hair, thinning out at its edges, with a rough relief, it looks
  like a beard; thousands of real strands on top serve large renders. Moustache, chin, whiskers and full beards are one function of the place each (`Soldier.beard(style=)`).
- **A mask in the alpha of the colour picture** lets brass, leather and braid keep their colour on cloth that takes the nation's: no further texture, no further reading.

