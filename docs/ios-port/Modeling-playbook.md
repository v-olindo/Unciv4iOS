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

### Mounted units (branch `claude/units-mounted`, January 2027)

- **A coat is a field of directions.** 45 places with the way hair lies there, three whorls, evened over the skin, then 1.3 million hairs of 9 mm: the plastic highlight breaks up by itself. What lies under the hair must be dark and
  matt, or it glints through. Hairs root in the finished pose, so tack can press them flat and keep them out.
- **Long hair: guides, bunches, locks.** 84 guides fall over the crest and lie on the neck; strands start at their own roots, gather into bunches, those into locks, and 5 to 10 % go astray. Ready in seconds with numpy, as Blender's hair
  curves, in any build of horse. The same function makes crests, plaits, tassels and knots.
- **For the phone a hair is far smaller than a dot of its picture, a lock is not:** 110,000 flat bands of 4 mm are baked in place of the hair. Check which way bands face: turned inwards they bake black blotches into the normals.
- **Stitches and rivets belong on the picture, never in the low mesh:** thousands of crumbs cannot be thinned, and eat up everybody else's triangles.
- **A strap is a small cross-section swept along a line** (rounded edges, creased line, uneven width), with its stitches, in one function. Everything that lies on an animal is cast onto its surface, so it fits every build.
- **Cloth over cloth:** after the simulation lift the outer sheet over the inner ones, twice while it is smoothed and once after, and count the inner one's thickness. Cloaks fall over one remeshed form of all that is beneath.
  Strips under a belt are better laid one by one along guides than simulated.
- **Weave and mail in a texture need box-mapped coordinates in metres,** or they are stretched at the sides.
- **Let a wrist choose.** A spear may roll in the fist and a round shield may hang aslant: search that free angle for what the wrist can do, and say which way the forearm must slope. To point a shaft ahead the hand stays low and the
  forearm slopes down; held high, no wrist brings it level. That took shortfalls of up to 100 degrees to none.
- **Gaits: put the frames beside the plates.** Muybridge's gallop showed at once that one hind leg ran a metre ahead of the other; the numbers alone had looked right.
- **Look at the full mesh in the extreme pose,** not only at the low one: a hip that moved like a disc and a sliver of skin between dock and thigh were invisible at rest.
- **Check that hair is above the skin.** Hairs that lay flat ran a fraction of a millimetre beneath the surface; only their tips looked out and glittered, which an independent judge called frost. Test: give the hair a loud colour and see whether the
  picture changes.
- **Measure colour, do not guess it.** Take the average of a patch in the photograph and of the same patch in the render, compare the ratios of green and blue to red, and correct the colour of the strands until they agree. Blender's hair gives back
  more colour than each strand has.
- **No coat is of one colour.** Large soft zones (smoky over shoulder, flank and lower barrel, golden on buttock and ribs) did more for it than any fine noise.
- **A mane that looks combed is bound too tightly:** let each strand give in to its lock by a share of its own, half on average, and double the number of locks.
- **The eye of a horse is an almond, and larger than sculptors make it.**
- **Reins lie along the neck and go with it; only their last hand's breadth goes with the hand.** Whoever turns a hand would otherwise swing the whole rein through the neck. In general: a long soft thing between two bones belongs to what it lies on.
- **Ask a judge who has seen nothing else,** with a photograph and the render only. Ours found in half a minute what we had stopped seeing, in the order in which it gives the picture away. Two rounds for the horse: tail, mane, frost; then eye, mane again.
- **Files that are stored as differences:** before one of them is written again, those that build on it have to be made whole, and models with pictures of their own stay whole (`share.py`, `export.same`). The test that loads every model finds it.
- **Shade between hairs is noise, not shade.** Baked hollows of 110,000 locks were salt and pepper from dot to dot, dimmed the horse by a third and made grain in the coat. Blurred over 3.5 dots within each piece and set back to
  full light where it is open, the coat is clean and straps still throw their shade (`maps.calmed`; [before and after](screenshots/unit-models/mounted/waxy-before-after.jpg)).
- **Bake locks as wide as two or three dots of the picture.** Tails of 4 mm bands came out as grains and rings, those of 16 mm as hair.
- **Short hair on a head is one closed form with a few locks standing out of it,** as a mane is (`Rider.mass`). Broad locks alone, once thinned, leave bald patches and thorns.
- **What is thin and bent needs a low mesh of its own.** A bow that was thinned kept all corners in its grip and bindings, and its limbs became planks. A rod of 19 rings has fewer triangles and its curve.
- **Share the picture by what one looks at:** face, hands and armour 1.3 to 2 times as large, floor and pole half (`Piece.small`). A chariot's faces had 23 dots across.
- **Beside a photograph from every side, not only from the best one.** The horse held its own from the side and failed at once from behind: a tail twice too wide, a pale coat, hooves like bells. None of it had been visible in the view we kept
  looking at. Take the crops the photographs offer (quarters, hoof, eye, crest from above) and put a grey pair beneath each.
- **Light from behind turns fur pale and blond,** as it shines through every hair. Compare with the sun where the photographer had it, mostly over the shoulder, before a colour is changed.
- **Another animal's part is better made anew than bent.** African ears pushed into the shape of Indian ones tore at their roots; cut off, the skin closed, and modelled as a sheet with a fold and ribs they took a quarter of an hour.
- **People are made at their own size, looking ahead, on a copy of what they sit on,** turned and scaled to them, and then put in their place by one matrix. So the same rider, clothes and hands serve a small elephant, and somebody who looks back.
- **Too broad to straddle:** thighs open 48 degrees at most. On an elephant's neck that is enough, on its back people kneel.
- **Memory:** half a million points with their weights, copied four times to cast ropes on, took 6 GB and the whole bake with them. A copy thinned to a fifth without weights serves as well: 3.3 GB.
- **A bow arm is straight, or the bow leans.** Most of an archer's pose is how far the hand is from the shoulder: at 90 % of the arm's length the elbow was at 114 degrees and the bow 35 degrees aslant, at 98 % it stood.
- **The game draws three differently dressed people unless told otherwise.** Pairs are supported since this branch (`PackedModel.stretches`, `UnitModel.outfits`).

