# Unit studio: units modelled in Blender

Every unit here is made the way a modeller makes it, by a script that drives Blender (`pip install bpy astc-encoder-py`, 5.3): a human with real anatomy, clothes cut from and draped over him, fur and hair
as strands, weapons turned, bevelled and lashed; then a low mesh, an unwrapped atlas and pictures baked by Cycles; then an armature with inverse kinematics and actions.
numpy only measures and packs. Units that are not here yet still come from the older generator one folder up.

    python3 tools/models3d/studio/fetch.py                     # once: the base human, CC0, 100 MB, not in the repository
    blender/bin/python tools/models3d/studio/unit.py warrior 0 # and 1 and 2, side by side if there is memory: one and a half minutes each
    blender/bin/python tools/models3d/studio/unit.py warrior join

- `human.py`: the base body of MakeHuman as a Blender character: build, age, people, 1,000 shapes of face and limbs, skin weights, 163 bones. `grip` closes a hand finger by finger around a shaft
- `human.BUILDS`, `human.somebody`: seven builds and a face of their own for everybody, by descent. Ready for the units to come
- `horse.py`: the horse of riders and chariots: sculpted from its muscles, 1.46 m at the withers, hooves, mane and tail as strands, a skeleton with IK for four feet, walk, trot and canter. Not in the game yet
- `craft.py`: modelling: garments cut from the body (`skin_of`), cloth simulation (`drape`), straps and ropes, lathe, displacement, strands (`coat`)
- `materials.py`: Principled materials: skin, hide, strands, wood, stone; roughness as in `../matter.py`
- `warrior.py`: a unit: its people, kit and low pieces. One file for each family of units
- `rig.py`: the game's 18 bones as an armature with IK for hands and feet, poles for elbows and knees. `Wrist` knows how far a real one goes: 50 degrees back and forth, 16 towards the thumb and
  32 away from it, 75 either way round, of which the forearm takes two thirds. What a pose asks beyond that is refused and printed
- `fighters.py`: poses and actions of men with a weapon for one hand and a shield
- `maps.py`, `unit.py`, `export.py`: low meshes, baking, the files of the game
- `look.py`, `proof.py`, `wrists.py`: pictures; a sheet of high mesh, low mesh, wires and maps; the wrists of all frames measured

## Units with versions for several peoples: the later foot units

    STUDIO_WORK=work blender/bin/python tools/models3d/studio/later.py pikeman.Europe 0   # and 1 and 2
    STUDIO_WORK=work blender/bin/python tools/models3d/studio/aims.py musketman.Europe    # only who aims: after the people, before joining
    STUDIO_WORK=work blender/bin/python tools/models3d/studio/later.py pikeman.Europe join
    blender/bin/python tools/models3d/studio/evidence.py clips pikeman.Europe folder      # every action from the front, the side and above

- `later.py`: runs `pikeman.py`, `crossbowman.py`, `longswordsman.py`, `musketman.py`, `rifleman.py`, each with a function per people. Bakes without the margin that eats neighbouring islands, and a mask of what keeps its own colour
- `armoury.py`: `Soldier`, who wears plate, mail, coats, hose, hats and boots. Everything is a sheet laid around the body (`Around`, `sheet_on`), cut from it (`fitted`) or let fall by the cloth simulation (`fallen`, `tails`); its low mesh is the same sheet with fewer rows
- `stuffs.py`: plate, mail, cloth, brocade, leather, felt. Cloth that is given a colour keeps it; white cloth takes the nation's
- `wear.py`: what use leaves on all of it: mud from the shoes upwards, grime in hollows, rubbed edges, sweat, bleached shoulders
- `kit_europe.py` (plate armour, brigandine, jack, mail, helmets), `kit_shot.py` (1590 to 1650), `kit_line.py` (1850 to 1900), `kit_east.py` (China and Korea: laced plates, studded coats, robes), `kit_near.py` (turbans, mail and plates, kaftans, shields)
- `longarms.py`, `blades.py`: crossbows, matchlocks and rifles of several peoples, swords and sabres for two hands
- `drills.py`: weapons held in both hands. The weapon has a bone; both hands are solved onto it in every frame. `Solid` is the shape of each person with clothes, hat and pack: the weapon is pushed out of it, no further than both arms reach. Prints every hand that misses
- `pike_drill.py`, `crossbow_drill.py`, `sword_drill.py`, `musket_drill.py`, `rifle_drill.py`: what they do with them, after de Gheyn, Fiore, Talhoffer, Hardee and the sheets in `docs/ios-port/units/refs`
- `aims.py` → `aims.json`: finds how each unit's people hold a gun or crossbow to the eye: butt on the coat, cheek on the comb, eye behind the sights
- `evidence.py`: the pictures by which a unit is judged; `film.py`: single poses

## By hand

`blend/warrior.blend` opens in Blender: the group with its pictures, the armature and all eleven actions. Move `hand.ik.R`, `foot.ik.L`, `hips` and so on, set keys, save, and
`unit.py warrior edited` puts the actions as they are in that file into the game (it needs the work folder of the builds above). Running `join` again writes the file anew from the script.

## What the game takes

Three people of 13,700 to 15,600 triangles for close-ups and some 1,360 for afar. The atlas has 512 pixels a person for colour and 256 for relief (normals in red and green, hollows in blue), in ASTC 6 x 6; near
vertices hold places on it instead of the repetition of a pattern, and the same colours, coarser, for devices that do not take it. Each person is a stretch of the indices of their own, so nobody is drawn for the others. Hair lies on a swatch of locks that is modelled and baked once per colour.
