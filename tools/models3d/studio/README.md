# Unit studio: units modelled in Blender

Every unit here is made the way a modeller makes it, by a script that drives Blender (`pip install bpy astc-encoder-py`, 5.3): a human with real anatomy, clothes cut from and draped over him, fur and hair
as strands, weapons turned, bevelled and lashed; then a low mesh, an unwrapped atlas and pictures baked by Cycles; then an armature with inverse kinematics and actions.
numpy only measures and packs. Units that are not here yet still come from the older generator one folder up.

    python3 tools/models3d/studio/fetch.py                     # once: the base human, CC0, 100 MB, not in the repository
    blender/bin/python tools/models3d/studio/unit.py warrior 0 # and 1 and 2, side by side if there is memory: one and a half minutes each
    blender/bin/python tools/models3d/studio/unit.py warrior join

- `human.py`: the base body of MakeHuman as a Blender character: build, age, people, 1,000 shapes of face and limbs, skin weights, 163 bones. `grip` closes a hand finger by finger around a shaft;
  `complexion` paints where skin is red, tanned, hairy, shaved or dirty. `BUILDS`, `somebody`: seven builds and a face of their own for everybody, by descent
- `craft.py`: modelling: cloth simulation (`drape`), cloth woven evenly before it falls (`evenly`), strands that were simulated (`fallen`) and the rest grown between them (`coat`), straps and ropes, lathe, displacement
- `wardrobe.py`: `Somebody`, who is dressed garment by garment: shirt, skirt, belt, mantle, scarf, wraps, shoes, hair, beard. See below
- `armour.py`: bronze and iron: helmets with crests and plumes, disc and plate cuirasses on riveted straps, mail, greaves, belts, shields, spear and sword
- `gear.py`: baskets, jars, sacks, rolls, tools, staff, hats, kerchief, braid
- `horse.py`: the horse of riders and chariots: sculpted from its muscles, 1.46 m at the withers, hooves, mane and tail as strands, walk, trot and canter
- `mounted.py`: rider and horse on one skeleton of 24 bones: saddle cloth, girth, breast strap, bridle and reins; a rider sits, and is dressed sitting
- `machine.py`: engines and ships: parts that turn as wholes, and a crew that is dressed like everybody else and then put aboard. Hands reach for the thing they hold, as the oars and the bar of the catapult do
- `warrior.py`, `archer.py`, `scout.py`, `spearman.py`, `swordsman.py`, `settler.py`, `worker.py`, `horseman.py`, `catapult.py`, `trireme.py`: a unit: its people, kit and low pieces. One file for each family of units
- `rig.py`: the game's bones as an armature with IK for hands and feet, poles for elbows and knees. `Wrist` knows how far a real one goes: 50 degrees back and forth, 16 towards the thumb and
  32 away from it, 75 either way round, of which the forearm takes two thirds. What a pose asks beyond that is refused and printed
- `fighters.py`, `archers.py`, `spearmen.py`, `swordsmen.py`, `farmers.py`, `riders.py`: poses and actions
- `materials.py`: Principled materials: skin, hide, strands, wood, woven cloth, metal, mail; worn at edges, dull in hollows, muddy below; roughness as in `../matter.py`
- `maps.py`, `unit.py`, `export.py`: low meshes, baking (colour, normal, hollows, gloss), the files of the game
- `clash.py`, `layers.py`, `together.py`: does a hand or a weapon go through anything, does one layer of clothes show through another, do the people of a group run into each other
- `look.py`, `proof.py`, `wrists.py`: pictures; a sheet of high mesh, low mesh, wires and maps; the wrists of all frames measured

## Machines and their crews (`works.py`)

Siege engines, guns and vehicles: a machine with up to some fifteen moving parts and, on skeletons of their own, up to three people who serve it. Everything ends as one model of at most 64 bones and one picture.

    blender/bin/python tools/models3d/studio/works.py onager build        # only modelled, for mproof.py
    blender/bin/python tools/models3d/studio/works.py onager body         # baked: one to two minutes
    blender/bin/python tools/models3d/studio/works.py onager man 0        # each of the crew, as unit.py makes soldiers
    blender/bin/python tools/models3d/studio/works.py onager join         # all actions, side by side, and the files of the game
    blender/bin/python tools/models3d/studio/works.py onager join open    # also blend/onager.blend, to open in Blender: the mesh of the game on its bones, all actions, and the tall machine in the collection `tall`
    blender/bin/python tools/models3d/studio/works.py onager tint         # only the colours of the far mesh anew, from the finished picture
    blender/bin/python tools/models3d/studio/mtest.py onager              # grip, clip, release and carry test. Run it after every join

- `hard.py`, `finish.py`, `matter_more.py`: modelling and materials of hard things: timber, slabs, turned parts, ropes, rivets, welds, bevels; paint that chips, rust, mud that stays below
- `cover.py`: roofs and walls of hide, wicker and planks for siege sheds
- `tank.py`: what tanks share: running gear whose links lie around the wheels at their true pitch, cast and welded armour, tools, the commander's cupola, all clips. `t34.py`, `panzer4.py`, `m4.py`, `cromwell.py`, `tank_any.py`
- `onager.py`; `trebuchet.py`, `trebuchet_crew.py`; `cannon.py`, `cannon_crew.py` (`cannon_france.py`, `cannon_england.py`); `fieldgun.py`, `fieldgun_crew.py` (`fieldgun_germany.py` and four more): one file for a family, a few lines for a nation
- `crews.py`, `uniforms.py`: who serves them, dressed for nation and time: ballistarii, engineers, gunners of 1800 and 1914, tankers
- `stage.py`: where machine and people act together. `On(bone, place, shaft, knuckles)` is a hand on a part of the machine: it goes along with it. `carry`, `lay`, `put` move what somebody carries. At the end of each clip it says
  which hand missed its grip, by how much and when
- `moves.py`: gaits, waiting, running from place to place, flinching, falling, sitting
- `mproof.py`, `film.py`, `contact.py`: pictures of the high mesh, the near and far mesh and the wires; moments of a clip; contact sheets of all clips from three sides and of every hand that holds something

A file of a machine has `build(works)`, `BONES`, `CREW`, `clips(stage)`, its `SCALE` (units of the game for a metre) and `MAN` (the same for its crew), `AHEAD`, `TOUCH` (contacts that are meant, with the reason). Lengths are metres of the real thing,
x to its left, y to its rear, z up.

## Nothing through anything

People are dressed in the order in which they would dress, and each layer is simulated on top of all that is already there:

1. A garment is cut from the body, wider than it, woven anew in faces of one size, held at belt and neckline and let fall by Blender's cloth simulation, with collisions against body and earlier
   clothes (`Somebody.collider`: one closed skin around all of it) and against its own folds. Belt ends, scarf ends, kerchiefs, aprons and capes fall the same way. What came out is kept in
   `work/cloth`, so that only what has changed is simulated again.
2. Hair and beard come last, whatever the order of the calls: about a hundred strands are simulated as ribbons that fall over shoulders, scarf and cape, and thousands grow between them the same way.
   Nothing grows under a hat, and what comes out below one stays below its rim.
3. The low mesh is made in the same spirit (`unit.beneath`, `unit.covered`): thinned out, two layers would cross between their corners, so the hidden one gives way inwards by 7 mm, and what is
   covered for good is cut away. Layers that lie on each other move with the same bones in the same shares.
4. `layers.py` looks at the finished low mesh in every clip from four sides and prints each place where something comes through what covered it, in cm2. `clash.py` does the same for hands and weapons.
5. `together.py` puts the group together as the game does, for 60 units that face eight ways, and counts how often two people touch, in any clip. With `better` it moves their places (`SLOTS`) apart until they do not.
   It knows the numbers of `Individual.kt` and of `Figure.looseFormation`: change them on both sides.

    STUDIO_DRAFT=1 blender/bin/python tools/models3d/studio/unit.py settler 1    # without pictures, a third of the time
    blender/bin/python tools/models3d/studio/layers.py settler 1
    blender/bin/python tools/models3d/studio/clash.py settler 1
    blender/bin/python tools/models3d/studio/together.py settler [better]

## By hand

`blend/warrior.blend` opens in Blender: the group with its pictures, the armature and all eleven actions. Move `hand.ik.R`, `foot.ik.L`, `hips` and so on, set keys, save, and
`unit.py warrior edited` puts the actions as they are in that file into the game (it needs the work folder of the builds above). Running `join` again writes the file anew from the script.

## What the game takes

Three people of 13,700 to 15,600 triangles for close-ups and some 1,360 for afar. The atlas has 512 pixels a person for colour and 384 for relief (normals in red and green, hollows in blue, gloss in alpha), in ASTC 6 x 6; near
vertices hold places on it instead of the repetition of a pattern, and the same colours, coarser, for devices that do not take it. Each person is a stretch of the indices of their own, so nobody is drawn for the others. Hair lies on a swatch of locks that is modelled and baked once per colour.
