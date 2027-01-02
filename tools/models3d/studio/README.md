# Unit studio: units modelled in Blender

Every unit here is made the way a modeller makes it, by a script that drives Blender (`pip install bpy astc-encoder-py`, 5.3): a human with real anatomy, clothes cut from and draped over him, fur and hair
as strands, weapons turned, bevelled and lashed; then a low mesh, an unwrapped atlas and pictures baked by Cycles; then an armature with inverse kinematics and actions.
numpy only measures and packs. Units that are not here yet still come from the older generator one folder up.

    python3 tools/models3d/studio/fetch.py                     # once: the base human, CC0, 100 MB, not in the repository
    blender/bin/python tools/models3d/studio/unit.py warrior 0 # and 1 and 2, side by side if there is memory: one and a half minutes each
    blender/bin/python tools/models3d/studio/unit.py warrior join

- `human.py`: the base body of MakeHuman as a Blender character: build, age, people, 1,000 shapes of face and limbs, skin weights, 163 bones. `grip` closes a hand finger by finger around a shaft
- `human.BUILDS`, `human.somebody`: seven builds and a face of their own for everybody, by descent. Ready for the units to come
- `horse.py`: the horse, whole, in the build of a people and a coat: `Horse(coat='bay', build='steppe', mane='hogged', tail='plaited')`. Made of `horse_sculpt.py` (body from an open sculpt, `fetch_animals.py`),
  `horse_rig.py` (30 bones, IK for four hooves), `horse_coat.py` (coats as data), `horse_fur.py` (the coat as 1.3 million hairs, skin, veins, dust, sweat), `horse_hair.py` (mane, tail, whiskers, and `brush` for crests and
  tassels), `horse_gaits.py` (walk, trot, canter, gallop)
- `tack.py`, `saddlery.py`: where tack lies, and what it is made like: straps, stitches, buckles, cloth; also wool, mail, leather and paint for garments
- `rider.py`, `mounted.py`: who sits on an animal, seated by contact, and clothes for the saddle; the bones, low meshes and actions of both
- `horseman.py`, `horseman_eastasia.py`, `horseman_neareast.py`: a mounted unit, and its versions for other peoples: `unit.py horseman:EastAsia 0`
- `mounted_tests.py`: every second frame of every action: what goes through what, hooves on the ground, hands on shafts
- `daylight.py`: pictures in real daylight with every hair, to stand beside photographs
- `craft.py`: modelling: garments cut from the body (`skin_of`), cloth simulation (`drape`), straps and ropes, lathe, displacement, strands (`coat`)
- `materials.py`: Principled materials: skin, hide, strands, wood, stone; roughness as in `../matter.py`
- `warrior.py`: a unit: its people, kit and low pieces. One file for each family of units
- `rig.py`: the game's 18 bones as an armature with IK for hands and feet, poles for elbows and knees. `Wrist` knows how far a real one goes: 50 degrees back and forth, 16 towards the thumb and
  32 away from it, 75 either way round, of which the forearm takes two thirds. What a pose asks beyond that is refused and printed
- `fighters.py`: poses and actions of men with a weapon for one hand and a shield
- `maps.py`, `unit.py`, `export.py`: low meshes, baking, the files of the game
- `look.py`, `proof.py`, `wrists.py`: pictures; a sheet of high mesh, low mesh, wires and maps; the wrists of all frames measured

## By hand

`blend/warrior.blend` opens in Blender: the group with its pictures, the armature and all eleven actions. Move `hand.ik.R`, `foot.ik.L`, `hips` and so on, set keys, save, and
`unit.py warrior edited` puts the actions as they are in that file into the game (it needs the work folder of the builds above). Running `join` again writes the file anew from the script.

## What the game takes

Three people of 13,700 to 15,600 triangles for close-ups and some 1,360 for afar. The atlas has 512 pixels a person for colour and 256 for relief (normals in red and green, hollows in blue), in ASTC 6 x 6; near
vertices hold places on it instead of the repetition of a pattern, and the same colours, coarser, for devices that do not take it. Each person is a stretch of the indices of their own, so nobody is drawn for the others. Hair lies on a swatch of locks that is modelled and baked once per colour.
